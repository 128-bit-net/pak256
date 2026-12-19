"""旅客車の世代 2 ③ 電車の電動車（pak256_emu。#714。1950 年代の 20m 級の通勤形の電車）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
付随車（emu_trailer/blender/emu_trailer.py）と同じ作り（車体の断面・窓・戸・台車）で、2 つのファイルは MOTOR と大きさの値だけが違う
（モデルは自分のフォルダの中で完結する決まりなので、共通の部品は読み込まずに写してある。直すときは両方を同じに直す）。
- 色: 淡い水色の車体に、窓の下の白の帯。屋根はやや濃い灰、床下は暗い灰（客車 2 形と同じ考え）。会社の色の面は無い。
- 形: 客車 2 形と同じ丸い屋根（超楕円）。両側面に両開きの戸 3 つ、戸の間に等間隔の窓。
  電動車は両端に運転台（前面に大きな窓 2 枚・前照灯と尾灯・数字板）と、運転台の後ろに窓の無い機器の面（よろい戸）。前後同形。
  屋根の真ん中にパンタグラフ 1 つ（菱形の枠 + 集電舟。今の電気機関車の PIL の絵と同じ高さ。台（碍子）を高くして先を合わせる）。
  付随車は両端が妻（幌・貫通戸・緩衝梁・連結器。客車 2 形と同じ作り）。
外接枠: 車体は今の客車と同じ箱（全長 × 全幅 × 床〜屋根 3.6m）、電動車はそれにパンタグラフの箱（集電舟の上 HEIGHT_M）を足した外接
（電気機関車の検査と同じ考え。tools/test_vehicle_rail.py の check_sheet の style: electric）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import math

import bmesh
import bpy

from common import G, box, cyl, mat, pivot

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

MOTOR = True          # 電動車（両端に運転台・屋根にパンタグラフ）。付随車のファイルは False

# 実物の大きさ（今の客車・気動車と同じ。docs/standards.md の 4 章の「気動車・付随車」の行）。
# HEIGHT_M は外接枠の上（電動車は集電舟の上。今の電気機関車の ELEC_TOP と同じ 5.08m）。屋根の頂は ROOF_TOP
REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
HEIGHT_M = 5.08
FLOOR_M = 0.9
BOGIE_WIDTH_M = 2.2

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 19.8m（連結のすき間を出さない長さ）
HW = WIDTH_M / 2
ROOF_TOP = 3.6        # 屋根の頂（客車 2 形の H と同じ。決まりの車体の箱の上の面）
H = ROOF_TOP
XE = 0.2 if MOTOR else 0.25   # 端の面（運転台の前面か妻）の、車両の端から内側への距離
BODY_Z = 1.0          # 車体の側面の下端
ROOF_D = 0.45         # 屋根の高さ（肩から頂まで。客車 2 形と同じ）
ROOF_N = 4.0          # 屋根の断面の超楕円の指数（客車 2 形と同じ）
EAVE = H - ROOF_D
BAND = (1.45, 1.85)   # 窓の下の白の帯（0.4m ≒ 3px。客車 2 形の帯と同じ高さ）
WIN_Z = (2.05, 2.95)  # 側窓の下端・上端（客車 2 形と同じ）
DOOR_W = 1.1          # 乗降口（両開き）の幅
DOOR_C = (-3.65, -L / 2, -L + 3.65)   # 乗降口の中心（前から。前後対称）
# 側窓 (x0, x1)（前の半分。後ろの半分は前後対称に写す）。柱は 0.4〜0.6m（2〜4px）でモアレを出さない
WIN_MID = ((-4.6, -5.65), (-6.25, -7.3), (-7.9, -8.95))   # 戸 1 と真ん中の戸の間（電動車・付随車で同じ）
WIN_END = ((-0.6, -1.5), (-1.9, -2.8))                    # 付随車の端と戸 1 の間
CAB_WIN = (-0.45, -1.1)        # 電動車の運転台の側窓
CREW_DOOR = (-1.25, -1.85)     # 電動車の乗務員の戸
EQUIP = (-2.05, -2.9)          # 電動車の機器の面（窓の無い、よろい戸の面）
BOGIE_FRONT = -1.5 * V.M_PER_UNIT
WHEEL_R = 0.43
HALF_WB = 1.2         # 2 軸台車の軸距の半分（軸距 2.4m）
BOGIE_X = (BOGIE_FRONT - 0.1 - HALF_WB, -L - (BOGIE_FRONT - 0.1 - HALF_WB))   # 台車の箱の中（前後対称）
WHEEL_Y = 0.9
WHEEL_T = 0.16
FRAME_Y = (0.99, 1.12)
if MOTOR:   # 屋根の通風器（中心線。パンタグラフの前後を空ける）
    VENTS = (-3.0, -5.0, -7.0, -12.8, -14.8, -16.8)
else:
    VENTS = tuple(-3.0 - i * (L - 6.0) / 7 for i in range(8))

# パンタグラフ（今の電気機関車 draw_trains.py の _pantograph を m に直した値。機関車は長さ 13.2m・幅 2.4m の割合で書いてある）
PANTO_X = -L / 2      # 屋根の真ん中（前後同形）
PANTO_LO, PANTO_MID, PANTO_HI = 3.83, 4.45, 5.0   # 菱形の下の頂点・左右の頂点・上の頂点（機関車と同じ）
PANTO_HALF = 0.095 * 13.2    # 菱形の半分の長さ 1.25m
PANTO_FRAME_Y = (0.29, 0.41) # 菱形の枠 2 枚の横の位置（片側。機関車の 0.33〜0.38 の割合 × 2.4m）
PANTO_BAR = 0.24             # 腕の縦の太さ（約 1.7px。細いと α で点線になる）
SHOE = (0.21, 0.77, 4.9, HEIGHT_M)   # 集電舟: 前後の半分・横の半分・下・上


def _side_y(s, e, d0, d1):
    """側面 s（+1 = 右、−1 = 左）の外面 e から外へ d0..d1 の y の範囲"""
    return (e + d0, e + d1) if s > 0 else (-e - d1, -e - d0)


def _mirror(spans):
    """前の半分の (x0, x1) の並びに、前後対称の後ろの半分を足す"""
    return tuple(spans) + tuple((-L - b, -L - a) for a, b in spans)


def windows():
    """側窓の (x0, x1)（x0 > x1）の並び"""
    return _mirror(WIN_MID + (() if MOTOR else WIN_END))


def materials():
    m = {}
    # 淡い水色（側面の日向の目安 (96,150,170)）。塗りのむら・汚れの勾配は客車 2 形と同じ
    m["body"] = mat("emu_body", (0.16, 0.50, 0.66), rough=0.45, spec=0.55, noise=(2.5, 0.04), grime=0.12, height=3.6, coat=0.25)
    m["body_d"] = mat("emu_body_d", (0.064, 0.20, 0.264), rough=0.5, noise=(2.5, 0.04))      # 戸（車体より 6 割暗い。4 割では水色の上で戸の面が読めず、戸の窓 2 枚だけが小窓に見えた）
    m["louver"] = mat("emu_louver", (0.136, 0.425, 0.56), rough=0.5, noise=(2.5, 0.04))      # 機器の面（車体より 1 割強暗い。ディーゼル機関車の通風口と同じ）
    m["band"] = mat("emu_band", (0.90, 0.91, 0.89), rough=0.42, spec=0.5, noise=(2.5, 0.03))   # 白に近い帯
    m["roof"] = mat("emu_roof", (0.20, 0.205, 0.21), rough=0.6, noise=(3.0, 0.05), bump=(60, 0.05))
    m["vent"] = mat("emu_vent", (0.32, 0.33, 0.335), rough=0.55, noise=(4.0, 0.05))
    m["glass"] = mat("emu_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("emu_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["bellows"] = mat("emu_bellows", (0.035, 0.035, 0.04), rough=0.8, bump=(40, 0.2))
    m["beam"] = mat("emu_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))
    m["steel"] = mat("emu_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["lamp"] = mat("emu_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)        # 前照灯（光らせない淡い面）
    m["tail"] = mat("emu_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)        # 尾灯（光らせない暗い赤）
    m["plate"] = mat("emu_plate", (0.26, 0.26, 0.25), rough=0.45, metal=0.5)     # 数字板（暗い銀）
    m["frame"] = mat("emu_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("emu_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["tank"] = mat("emu_tank", (0.05, 0.05, 0.055), rough=0.6)
    m["panto"] = mat("emu_panto", (0.04, 0.042, 0.05), rough=0.5, metal=0.4)    # パンタグラフ（暗い灰。機関車の (52,54,60)）
    m["insul"] = mat("emu_insul", (0.42, 0.40, 0.36), rough=0.4, spec=0.5)      # 碍子（淡い灰）
    return m


def roof_profile(segs=24):
    """屋根の断面（y, z）。左の肩 (−HW, EAVE) から頂 (0, H) を通って右の肩 (HW, EAVE) まで。超楕円 |y/HW|^n + |(z−EAVE)/D|^n = 1"""
    pts = []
    for i in range(2 * segs + 1):
        th = math.pi * i / (2 * segs)
        c, s = math.cos(th), math.sin(th)
        y = -HW * math.copysign(abs(c) ** (2 / ROOF_N), c)
        z = EAVE + ROOF_D * abs(s) ** (2 / ROOF_N)
        pts.append((y, z))
    return pts


def _mesh(name, verts, faces, m, parent, smooth=()):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for k, p in enumerate(me.polygons):
        p.use_smooth = k in smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m)
    o.parent = parent
    return o


def roof(name, x0, x1, m, parent):
    """x0..x1（x0 < x1）に断面 roof_profile を押し出した屋根（客車 2 形と同じ）"""
    prof = roof_profile()
    n = len(prof)
    verts = [G(x, y, z) for x in (x0, x1) for (y, z) in prof]
    faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    faces.append((n - 1, 0, n, 2 * n - 1))
    faces.append(tuple(range(n)))
    faces.append(tuple(range(2 * n - 1, n - 1, -1)))
    return _mesh(name, verts, faces, m, parent, smooth=range(n - 1))


def bar(name, p0, p1, y0, y1, m, parent, t=PANTO_BAR):
    """x-z の面で p0 → p1 の斜めの腕（縦の太さ t）を y0..y1 に押し出した角柱"""
    (xa, za), (xb, zb) = p0, p1
    quad = ((xa, za - t / 2), (xb, zb - t / 2), (xb, zb + t / 2), (xa, za + t / 2))
    verts = [G(x, y, z) for y in (y0, y1) for (x, z) in quad]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return _mesh(name, verts, faces, m, parent)


def pantograph(P, m):
    """屋根の真ん中のパンタグラフ: 碍子 4 つ + 台の枠、菱形の枠 2 枚（腕 4 本ずつ）、集電舟。先は今の電気機関車と同じ高さ"""
    c = PANTO_X
    for sx in (-0.45, 0.45):
        for sy in (-0.42, 0.42):
            cyl(f"insul{sx}{sy}", c + sx, sy, 3.66, 0.09, 0.2, "z", m["insul"], verts=12, parent=P)
    box("pbase", c - 0.53, c + 0.53, -0.53, 0.53, 3.75, PANTO_LO, m["panto"], parent=P)
    lo = (c, PANTO_LO + PANTO_BAR / 2)
    top = (c, SHOE[2] - 0.02)
    for s in (-1, 1):
        y0, y1 = (PANTO_FRAME_Y[0], PANTO_FRAME_Y[1]) if s > 0 else (-PANTO_FRAME_Y[1], -PANTO_FRAME_Y[0])
        for k in (-1, 1):
            knee = (c + k * PANTO_HALF, PANTO_MID)
            bar(f"plo{s}{k}", lo, knee, y0, y1, m["panto"], P)
            bar(f"phi{s}{k}", knee, top, y0, y1, m["panto"], P)
    box("shoe", c - SHOE[0], c + SHOE[0], -SHOE[1], SHOE[1], SHOE[2], SHOE[3], m["panto"], parent=P)
    # 屋根に落ちる影を描かない（細い腕の影が屋根の上で灰のしみに見えた。今の電気機関車の PIL の絵にも影は無い）
    for o in P.children:
        if o.name.startswith(("insul", "pbase", "plo", "phi", "shoe")):
            o.visible_shadow = False


def cab_face(P, m, x_face, sgn, tag):
    """運転台の前面（x_face は面の x、sgn は外の向き）: 大きな窓 2 枚・前照灯と尾灯（暗い囲いの中）・数字板（帯の上）。
    飾りは面から 0.03m までしか出さない（ディーゼル機関車 2 形と同じ。真横の向きで端に縦の筋を出さない）"""
    def xr(a, b):
        return (x_face + a, x_face + b) if sgn > 0 else (x_face - b, x_face - a)

    for sy in (-1, 1):
        xa, xb = xr(-0.02, 0.025)
        box(f"fw{tag}{sy}", xa, xb, sy * 0.62 - 0.48, sy * 0.62 + 0.48, 2.12, 3.05, m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(-0.01, 0.03)
        box(f"fwg{tag}{sy}", xa, xb, sy * 0.62 - 0.42, sy * 0.62 + 0.42, 2.18, 2.99, m["glass"], parent=P)
        xa, xb = xr(-0.02, 0.025)
        box(f"hlh{tag}{sy}", xa, xb, sy * 0.95 - 0.27, sy * 0.95 + 0.27, 1.06, 1.42, m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(0.0, 0.03)
        box(f"hl{tag}{sy}", xa, xb, sy * 1.05 - 0.13, sy * 1.05 + 0.13, 1.12, 1.36, m["lamp"], bevel=0.03, parent=P)
        box(f"tl{tag}{sy}", xa, xb, sy * 0.79 - 0.08, sy * 0.79 + 0.08, 1.14, 1.34, m["tail"], parent=P)
    xa, xb = xr(-0.02, 0.035)
    box(f"np{tag}", xa, xb, -0.28, 0.28, 1.5, 1.8, m["plate"], parent=P)


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("emu", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = materials()

    # 台枠（暗い）と床下の機器箱（台車の間）
    box("frame", -L + 0.1, -0.1, -HW + 0.12, HW - 0.12, 0.85, BODY_Z + 0.02, m["frame"], parent=P)
    if MOTOR:   # 制御器・抵抗器の大きな箱
        box("ctrl", -4.6, -8.9, -1.0, 1.0, 0.42, 0.85, m["tank"], bevel=0.06, parent=P)
        box("resist", -10.9, -15.2, -0.95, 0.95, 0.45, 0.85, m["bogie"], bevel=0.05, parent=P)
    else:
        box("tank", -7.0, -12.8, -0.95, 0.95, 0.45, 0.85, m["tank"], bevel=0.06, parent=P)
        box("tank2", -14.0, -15.0, -0.7, 0.7, 0.5, 0.85, m["tank"], bevel=0.05, parent=P)
        box("tank3", -4.8, -5.8, -0.7, 0.7, 0.5, 0.85, m["tank"], bevel=0.05, parent=P)

    # 車体と丸い屋根（頂が ROOF_TOP）、窓の下の白の帯（1 周巻く箱。面から 0.015m 出す）
    box("body", -L + XE, -XE, -HW, HW, BODY_Z, EAVE + 0.01, m["body"], bevel=0.05, seg=3, parent=P)
    roof("roof", -L + XE - 0.01, -XE + 0.01, m["roof"], P)
    box("band", -L + XE - 0.015, -XE + 0.015, -HW - 0.015, HW + 0.015, BAND[0], BAND[1], m["band"], parent=P)
    for i, vx in enumerate(VENTS):
        box(f"vent{i}", vx - 0.28, vx + 0.28, -0.2, 0.2, H - 0.04, H + 0.16, m["vent"], bevel=0.07, seg=3, parent=P)
    if MOTOR:
        pantograph(P, m)

    for s in (-1, 1):
        e = HW
        wins = windows() + (_mirror((CAB_WIN,)) if MOTOR else ())
        for k, (x1, x0) in enumerate(wins):   # (前の端, 後の端) → x0 < x1
            y0, y1 = _side_y(s, e, -0.03, 0.02)
            box(f"w{s}{k}", x0, x1, y0, y1, WIN_Z[0], WIN_Z[1], m["dark"], bevel=0.03, parent=P)
            ya, yb = _side_y(s, e, -0.03, 0.025)
            box(f"wg{s}{k}", x0 + 0.06, x1 - 0.06, ya, yb, WIN_Z[0] + 0.06, WIN_Z[1] - 0.05, m["glass"], parent=P)
        # 乗降口（両開き。車体より暗い面 + 戸の窓 2 枚）。戸の面は帯より 0.015m 外に出して帯を戸で切る（帯が戸の上を通ると、
        # 水色の上では戸の面が 1px しか見えず、戸の窓 2 枚が小窓に見えた）
        for k, dc in enumerate(DOOR_C):
            xa, xb = dc - DOOR_W / 2, dc + DOOR_W / 2
            ya, yb = _side_y(s, e, 0.0, 0.03)
            box(f"door{s}{k}", xa, xb, ya, yb, BODY_Z + 0.03, WIN_Z[1], m["body_d"], parent=P)
            ya, yb = _side_y(s, e, -0.02, 0.04)
            for j, (u0, u1) in enumerate(((xa + 0.16, dc - 0.09), (dc + 0.09, xb - 0.16))):
                box(f"dwin{s}{k}{j}", u0, u1, ya, yb, 2.15, 2.85, m["glass"], parent=P)
        if MOTOR:
            for tag, (c0, c1) in (("f", CREW_DOOR), ("r", (-L - CREW_DOOR[1], -L - CREW_DOOR[0]))):
                xa, xb = min(c0, c1), max(c0, c1)
                ya, yb = _side_y(s, e, 0.0, 0.03)
                box(f"crew{s}{tag}", xa, xb, ya, yb, BODY_Z + 0.03, WIN_Z[1], m["body_d"], parent=P)
                ya, yb = _side_y(s, e, -0.02, 0.04)
                box(f"crewin{s}{tag}", xa + 0.12, xb - 0.12, ya, yb, 2.15, 2.85, m["glass"], parent=P)
            # 機器の面（車体より 1 割強暗い面に、車体の色の羽根 3 枚を 0.3m おき。ディーゼル機関車の通風口と同じ作り）
            for tag, (c0, c1) in (("f", EQUIP), ("r", (-L - EQUIP[1], -L - EQUIP[0]))):
                xa, xb = min(c0, c1), max(c0, c1)
                ya, yb = _side_y(s, e, 0.0, 0.01)
                box(f"eq{s}{tag}", xa, xb, ya, yb, 2.0, 2.95, m["louver"], parent=P)
                for j in range(3):
                    z = 2.12 + j * 0.3
                    ya, yb = _side_y(s, e, 0.01, 0.03)
                    box(f"eqs{s}{tag}{j}", xa + 0.05, xb - 0.05, ya, yb, z, z + 0.1, m["body"], parent=P)
        # 台車（客車 2 形と同じ）
        for bx in BOGIE_X:
            yb0, yb1 = (FRAME_Y[0], FRAME_Y[1]) if s > 0 else (-FRAME_Y[1], -FRAME_Y[0])
            box(f"sf{s}{bx}", bx - HALF_WB - 0.4, bx + HALF_WB + 0.4, yb0, yb1, 0.5, 0.88, m["bogie"], bevel=0.05, parent=P)
            for k in (-HALF_WB, HALF_WB):
                ya, yb = (FRAME_Y[1] - 0.02, FRAME_Y[1] + 0.02) if s > 0 else (-FRAME_Y[1] - 0.02, -FRAME_Y[1] + 0.02)
                box(f"ab{s}{bx}{k}", bx + k - 0.22, bx + k + 0.22, ya, yb, 0.3, 0.62, m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{bx}{k}", bx + k, s * WHEEL_Y, WHEEL_R, WHEEL_R, WHEEL_T, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{bx}{k}", bx + k, s * (WHEEL_Y + WHEEL_T / 2 + 0.01), WHEEL_R, 0.24, 0.03, "y", m["dark"], verts=16, parent=P)
            ya, yb = (FRAME_Y[1] - 0.02, FRAME_Y[1] + 0.03) if s > 0 else (-FRAME_Y[1] - 0.03, -FRAME_Y[1] + 0.02)
            box(f"sp{s}{bx}", bx - 0.4, bx + 0.4, ya, yb, 0.42, 0.85, m["bogie"], bevel=0.04, parent=P)

    # 両端（前後同形）: 電動車は運転台の前面、付随車は妻（貫通戸・幌）。どちらも緩衝梁・連結器
    for end, sgn in ((-XE, 1), (-L + XE, -1)):
        def xr(a, b, end=end, sgn=sgn):
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        if MOTOR:
            cab_face(P, m, end, sgn, "f" if sgn > 0 else "r")
        else:
            xa, xb = xr(-0.02, 0.02)
            box(f"gdoor{end}", xa, xb, -0.42, 0.42, BODY_Z + 0.05, 2.95, m["dark"], parent=P)
            xa, xb = xr(0.0, XE - 0.04)
            box(f"bellows{end}", xa, xb, -0.55, 0.55, BODY_Z + 0.02, 3.0, m["bellows"], bevel=0.06, seg=2, parent=P)
        xa, xb = xr(-0.3, XE - 0.03)
        box(f"beam{end}", xa, xb, -HW + 0.02, HW - 0.02, 0.8, 1.04, m["beam"], bevel=0.04, parent=P)
        xa, xb = xr(XE - 0.09, XE - 0.01)
        box(f"cph{end}", xa, xb, -0.28, 0.28, 0.84, 1.0, m["dark"], bevel=0.01, parent=P)
    return P
