"""電車の世代 2 の電動車（pak256_emu_2。#735。1970 年代の 20m 級・4 扉の通勤形の電車。手本 pak128 の SMC_XT-500_Hot_Duck）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
付随車（emu_trailer_2/blender/emu_trailer_2.py）と同じ作りで、2 つのファイルは MOTOR と大きさの値だけが違う
（モデルは自分のフォルダの中で完結する決まりなので、共通の部品は読み込まずに写してある。直すときは両方を同じに直す）。
世代 1（今の電車 pak256_emu・pak256_emu_trailer。#714。淡い水色に白の帯・3 扉・丸屋根に小さな通風器）と 1 目で別の世代に見えるよう、形と色を替える:
- 色: 緑がかった銀（淡い灰緑。日向の側面の目安 sRGB (150,172,160)）の車体に、窓の下の赤い帯（目安 (170,40,44)。
  ディーゼル機関車 2 形の朱 (160,80,52) と混同しない、青みのある赤）。屋根は濃い灰、冷房の箱は明るい灰。会社の色の面は無い。
- 形: 両開きの戸 4 つ（片側）、戸の間に 2 枚 1 組の広い窓。屋根の上に冷房の箱（通風器は無い）。
  電動車は両端に運転台。前面は帯の上から肩へ後ろへ傾け（窓の段）、黒い面の中に大きな窓 2 枚と貫通戸の窓・行先の表示。
  屋根（の頂の線）は端まで残すので、傾いた前面の上に屋根の端が庇として出る（外接の上端を今と変えない）。
  屋根の真ん中にパンタグラフ 1 つ（世代 1 と同じ形と高さ。先 5.08m）。
  付随車は両端が妻（幌・貫通戸・緩衝梁・連結器）。
外接枠: 世代 1 と同じ（車体は全長 × 全幅 × 床〜屋根 3.6m。電動車はパンタグラフの集電舟の上 HEIGHT_M を足した外接。
tools/test_vehicle_rail.py の check_sheet の style: electric、draw_trains.py の EMU_ROWS）。腰より下（台枠・緩衝梁・連結器・台車）は世代 1 のまま。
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

# 実物の大きさ（世代 1 の電車と同じ。docs/standards.md の 4 章）。HEIGHT_M は外接枠の上（電動車は集電舟の上 = 今の電気機関車の ELEC_TOP）
REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
HEIGHT_M = 5.08
FLOOR_M = 0.9
BOGIE_WIDTH_M = 2.2

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 19.8m（連結のすき間を出さない長さ）
HW = WIDTH_M / 2
ROOF_TOP = 3.6        # 屋根の頂（世代 1 と同じ。決まりの車体の箱の上の面）
H = ROOF_TOP
XE = 0.2 if MOTOR else 0.25   # 端の面（運転台の腰か妻）の、車両の端から内側への距離（世代 1 と同じ）
BODY_Z = 1.0          # 車体の側面の下端
ROOF_D = 0.45         # 屋根の高さ（肩から頂まで。世代 1 と同じ）
ROOF_N = 4.0          # 屋根の断面の超楕円の指数（世代 1 と同じ）
EAVE = H - ROOF_D
CORNER = 0.12         # 平面での車体の隅の丸め
BAND = (1.45, 1.85)   # 窓の下の赤い帯（0.4m ≒ 3px。世代 1 の帯と同じ高さ）
SLOPE_Z = BAND[1]     # 前面の傾斜の始まり（帯の上の端）
SLOPE = 0.3           # 肩の高さでの前面の後退（屋根の端は後退させない。外接の上端を動かさない）
WIN_Z = (1.98, 3.0)   # 側窓の下端・上端（世代 1 の 2.05〜2.95 より大きい窓）
DOOR_W = 1.3          # 乗降口（両開き）の幅
DOOR_C = (-2.7, -7.5, -L + 7.5, -L + 2.7)   # 乗降口の中心（4 つ。前後対称。戸の間隔 4.8m）
# 側窓 (x0, x1)（前の半分。後ろの半分は前後対称に写す）。2 枚 1 組の広い窓（柱 0.3m ≒ 2px）
WIN_MID = ((-3.65, -4.95), (-5.25, -6.55), (-8.45, -9.75))   # 戸 1〜2 の間の 2 枚と、戸 2〜3 の間の前の 1 枚
WIN_END = ((-0.65, -1.7),)     # 付随車の端と戸 1 の間
CAB_WIN = (-0.62, -1.08)       # 電動車の運転台の側窓
CREW_DOOR = (-1.22, -1.8)      # 電動車の乗務員の戸
BOGIE_FRONT = -1.5 * V.M_PER_UNIT
WHEEL_R = 0.43
HALF_WB = 1.2         # 2 軸台車の軸距の半分（軸距 2.4m）
BOGIE_X = (BOGIE_FRONT - 0.1 - HALF_WB, -L - (BOGIE_FRONT - 0.1 - HALF_WB))   # 台車の箱の中（前後対称）
WHEEL_Y = 0.9
WHEEL_T = 0.16
FRAME_Y = (0.99, 1.12)
# 屋根の冷房の箱 (x0, x1, 横の半分)。高さは世代 1 の通風器と同じ（頂から 0.16m。付随車の sw・ne の上端を動かさない）
if MOTOR:   # パンタグラフの前後に 1 つずつ
    AC = ((-3.4, -6.4, 0.75), (-L + 6.4, -L + 3.4, 0.75))
else:       # 屋根の真ん中に大きな箱 1 つ
    AC = ((-L / 2 + 2.1, -L / 2 - 2.1, 0.8),)
AC_TOP = H + 0.16

# パンタグラフ（世代 1 の emu.py の写し。もとは今の電気機関車 draw_trains.py の _pantograph を m に直した値）
PANTO_X = -L / 2      # 屋根の真ん中（前後同形）
PANTO_LO, PANTO_MID, PANTO_HI = 3.83, 4.45, 5.0   # 菱形の下の頂点・左右の頂点・上の頂点（機関車と同じ）
PANTO_HALF = 0.095 * 13.2    # 菱形の半分の長さ 1.25m
PANTO_FRAME_Y = (0.29, 0.41) # 菱形の枠 2 枚の横の位置（片側）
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
    # 緑がかった銀（淡い灰緑。日向の側面の目安 sRGB (150,172,160)）。金属にしない（映り込みで向きごとに色が動く）。塗りのむら・汚れの勾配は世代 1 と同じ
    m["body"] = mat("emu2_body", (0.34, 0.47, 0.38), rough=0.4, spec=0.55, noise=(2.5, 0.03), grime=0.12, height=3.6, coat=0.25)
    m["body_d"] = mat("emu2_body_d", (0.165, 0.225, 0.185), rough=0.45, noise=(2.5, 0.03))       # 戸（車体より約 5 割暗い。戸の面が読めるように）
    m["band"] = mat("emu2_band", (0.42, 0.006, 0.009), rough=0.5, spec=0.3, noise=(2.5, 0.03))   # 赤い帯（朱より青みのある赤）
    m["roof"] = mat("emu2_roof", (0.11, 0.113, 0.118), rough=0.6, noise=(3.0, 0.05), bump=(60, 0.05))
    m["ac"] = mat("emu2_ac", (0.135, 0.138, 0.143), rough=0.55, noise=(4.0, 0.04))   # 冷房の箱（屋根の濃い灰に寄せる。#735 の見本の承認で、上からの向きで明るい四角に見えないよう）
    m["fan"] = mat("emu2_fan", (0.05, 0.05, 0.055), rough=0.6, bump=(80, 0.1))       # 冷房の箱の上の送風口（暗い網）
    m["glass"] = mat("emu2_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["fglass"] = mat("emu2_fglass", (0.07, 0.10, 0.13), rough=0.1, spec=0.5)      # 前面の窓（黒い面の上で窓と読めるよう、空を映す明るめのガラス）
    m["dark"] = mat("emu2_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["mask"] = mat("emu2_mask", (0.012, 0.012, 0.014), rough=0.35, spec=0.5)      # 前面の黒い面
    m["sign"] = mat("emu2_sign", (0.75, 0.75, 0.72), rough=0.4)                    # 行先の表示（白い幕。光らせない）
    m["bellows"] = mat("emu2_bellows", (0.035, 0.035, 0.04), rough=0.8, bump=(40, 0.2))
    m["beam"] = mat("emu2_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))
    m["steel"] = mat("emu2_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["lamp"] = mat("emu2_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)        # 前照灯（光らせない淡い面）
    m["tail"] = mat("emu2_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)        # 尾灯（光らせない暗い赤）
    m["frame"] = mat("emu2_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("emu2_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["tank"] = mat("emu2_tank", (0.05, 0.05, 0.055), rough=0.6)
    m["panto"] = mat("emu2_panto", (0.04, 0.042, 0.05), rough=0.5, metal=0.4)    # パンタグラフ（暗い灰。機関車の (52,54,60)）
    m["insul"] = mat("emu2_insul", (0.42, 0.40, 0.36), rough=0.4, spec=0.5)      # 碍子（淡い灰）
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


def roof_z(y):
    """屋根の断面の、横の位置 y での高さ"""
    t = min(1.0, abs(y) / HW)
    return EAVE + ROOF_D * (1 - t ** ROOF_N) ** (1 / ROOF_N)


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


def hull(name, pts, m, parent, smooth=False):
    """点（モデルの座標）の凸包の立体（electric_loco_2.py の写し）"""
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(G(*p))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m)
    o.parent = parent
    return o


def plan(xf, xr, hw, r, z, segs=3):
    """平面で隅を丸めた長方形（前 xf・後 xr・横の半分 hw・隅の半径 r）の周の点を高さ z で（electric_loco_2.py の写し）"""
    r = max(0.0, min(r, hw - 1e-4))
    pts = []
    for cx, cy, a0 in ((xf - r, hw - r, 0.0), (xr + r, hw - r, 90.0), (xr + r, -hw + r, 180.0), (xf - r, -hw + r, 270.0)):
        for k in range(segs + 1):
            a = math.radians(a0 + 90.0 * k / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    return pts


def setback(z):
    """高さ z での前面（と後面）の、腰の面からの後退（電動車だけ。付随車の妻は平ら）"""
    if not MOTOR or z <= SLOPE_Z:
        return 0.0
    return SLOPE * min(1.0, (z - SLOPE_Z) / (EAVE - SLOPE_Z))


def x_face(z, sgn, off=0.0):
    """高さ z での前面（sgn = +1）か後面（−1）の x に、外への off を足した値"""
    sb = setback(z)
    return (-XE - sb + off) if sgn > 0 else (-L + XE + sb - off)


def slant_panel(name, sgn, y0, y1, z0, z1, off0, off1, m, P):
    """前面の傾いた面に貼る板（y0..y1・z0..z1。面から外へ off0..off1）"""
    pts = [(x_face(z, sgn, o), y, z) for z in (z0, z1) for y in (y0, y1) for o in (off0, off1)]
    return hull(name, pts, m, P)


def roof(name, x0, x1, m, parent):
    """x0..x1（x0 < x1）に断面 roof_profile を押し出した屋根（世代 1 と同じ）"""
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
    """屋根の真ん中のパンタグラフ（世代 1 の写し）: 碍子 4 つ + 台の枠、菱形の枠 2 枚（腕 4 本ずつ）、集電舟。先は今の電気機関車と同じ高さ"""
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
    # 屋根に落ちる影を描かない（世代 1 と同じ。細い腕の影が屋根の上で灰のしみに見えた）
    for o in P.children:
        if o.name.startswith(("insul", "pbase", "plo", "phi", "shoe")):
            o.visible_shadow = False


def air_conditioners(P, m):
    """屋根の冷房の箱: 明るい灰の低い箱（下は屋根の断面に沈める）と、上の面の暗い送風口 2 つ"""
    for i, (x0, x1, hw) in enumerate(AC):
        box(f"ac{i}", x1, x0, -hw, hw, roof_z(hw) - 0.03, AC_TOP, m["ac"], bevel=0.05, seg=2, parent=P)
        c = (x0 + x1) / 2
        q = (x0 - x1) / 4
        for j, fx in enumerate((c + q, c - q)):
            cyl(f"acf{i}{j}", fx, 0.0, AC_TOP - 0.005, min(0.42, hw - 0.2), 0.012, "z", m["fan"], verts=20, parent=P)


def cab_face(P, m, sgn, tag):
    """運転台の前面（sgn は外の向き）: 帯の上から肩へ傾いた黒い面に、大きな窓 2 枚・真ん中の貫通戸の窓・その上の行先の表示。
    帯の下（腰）に前照灯と尾灯（暗い囲いの中）。腰の飾りは面から 0.03m までしか出さない（真横の向きで端に縦の筋を出さない）"""
    z0, z1 = SLOPE_Z + 0.04, EAVE - 0.02
    slant_panel(f"mask{tag}", sgn, -HW + 0.15, HW - 0.15, z0, z1, -0.02, 0.012, m["mask"], P)
    for sy in (-1, 1):
        ya, yb = sorted((sy * 0.42, sy * 1.2))
        slant_panel(f"fwg{tag}{sy}", sgn, ya, yb, 2.05, 3.03, -0.01, 0.02, m["fglass"], P)
    slant_panel(f"gdw{tag}", sgn, -0.26, 0.26, 2.12, 2.82, -0.01, 0.02, m["fglass"], P)
    slant_panel(f"sign{tag}", sgn, -0.3, 0.3, 2.88, 3.06, -0.01, 0.022, m["sign"], P)

    def xr(a, b):
        xf = x_face(BODY_Z, sgn)
        return (xf + a, xf + b) if sgn > 0 else (xf - b, xf - a)

    for sy in (-1, 1):
        xa, xb = xr(-0.02, 0.025)
        box(f"hlh{tag}{sy}", xa, xb, sy * 0.95 - 0.3, sy * 0.95 + 0.3, 1.08, 1.4, m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(0.0, 0.03)
        box(f"hl{tag}{sy}", xa, xb, sy * 1.07 - 0.13, sy * 1.07 + 0.13, 1.13, 1.35, m["lamp"], bevel=0.03, parent=P)
        box(f"tl{tag}{sy}", xa, xb, sy * 0.78 - 0.09, sy * 0.78 + 0.09, 1.15, 1.33, m["tail"], parent=P)


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("emu2", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = materials()

    # 台枠（暗い）と床下の機器箱（台車の間。世代 1 と同じ）
    box("frame", -L + 0.1, -0.1, -HW + 0.12, HW - 0.12, 0.85, BODY_Z + 0.02, m["frame"], parent=P)
    if MOTOR:   # 制御器・抵抗器の大きな箱
        box("ctrl", -4.6, -8.9, -1.0, 1.0, 0.42, 0.85, m["tank"], bevel=0.06, parent=P)
        box("resist", -10.9, -15.2, -0.95, 0.95, 0.45, 0.85, m["bogie"], bevel=0.05, parent=P)
    else:
        box("tank", -7.0, -12.8, -0.95, 0.95, 0.45, 0.85, m["tank"], bevel=0.06, parent=P)
        box("tank2", -14.0, -15.0, -0.7, 0.7, 0.5, 0.85, m["tank"], bevel=0.05, parent=P)
        box("tank3", -4.8, -5.8, -0.7, 0.7, 0.5, 0.85, m["tank"], bevel=0.05, parent=P)

    # 車体: 平面で隅を少し丸めた箱。電動車は帯の上から肩へ前後の面を傾ける（凸包）
    zs = (BODY_Z, SLOPE_Z, (SLOPE_Z + EAVE) / 2, EAVE + 0.01)
    pts = []
    for z in zs:
        pts += plan(x_face(z, 1), x_face(z, -1), HW, CORNER, z)
    hull("body", pts, m["body"], P)
    # 屋根（頂の線は世代 1 と同じく端まで。電動車では傾いた前面の上に庇として出る）
    roof("roof", -L + XE - 0.01, -XE + 0.01, m["roof"], P)
    # 窓の下の赤い帯（1 周巻く。面から 0.015m 出す）
    pts = []
    for z in BAND:
        pts += plan(x_face(BODY_Z, 1, 0.015), x_face(BODY_Z, -1, 0.015), HW + 0.015, CORNER + 0.015, z)
    hull("band", pts, m["band"], P)
    air_conditioners(P, m)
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
        # 乗降口（両開き。車体より暗い面 + 縦長の戸の窓 2 枚）。戸の面は帯より 0.015m 外に出して帯を戸で切る（世代 1 と同じ）
        for k, dc in enumerate(DOOR_C):
            xa, xb = dc - DOOR_W / 2, dc + DOOR_W / 2
            ya, yb = _side_y(s, e, 0.0, 0.03)
            box(f"door{s}{k}", xa, xb, ya, yb, BODY_Z + 0.03, WIN_Z[1] + 0.02, m["body_d"], parent=P)
            ya, yb = _side_y(s, e, -0.02, 0.04)
            for j, (u0, u1) in enumerate(((xa + 0.14, dc - 0.08), (dc + 0.08, xb - 0.14))):
                box(f"dwin{s}{k}{j}", u0, u1, ya, yb, 2.0, 2.92, m["glass"], parent=P)
        if MOTOR:
            for tag, (c0, c1) in (("f", CREW_DOOR), ("r", (-L - CREW_DOOR[1], -L - CREW_DOOR[0]))):
                xa, xb = min(c0, c1), max(c0, c1)
                ya, yb = _side_y(s, e, 0.0, 0.03)
                box(f"crew{s}{tag}", xa, xb, ya, yb, BODY_Z + 0.03, WIN_Z[1], m["body_d"], parent=P)
                ya, yb = _side_y(s, e, -0.02, 0.04)
                box(f"crewin{s}{tag}", xa + 0.12, xb - 0.12, ya, yb, 2.1, 2.85, m["glass"], parent=P)
        # 台車（世代 1 と同じ）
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

    # 両端（前後同形）: 電動車は運転台の前面、付随車は妻（貫通戸・幌）。どちらも緩衝梁・連結器（世代 1 と同じ）
    for end, sgn in ((-XE, 1), (-L + XE, -1)):
        def xr(a, b, end=end, sgn=sgn):
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        if MOTOR:
            cab_face(P, m, sgn, "f" if sgn > 0 else "r")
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
