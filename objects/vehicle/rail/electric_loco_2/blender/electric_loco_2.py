"""電気機関車の世代 2（pak256_electric_loco_2。#734。1950 年代の欧州の箱形の本線用電気機関車。手本 pak128 の Renfe_276）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
世代 1（今の電気機関車 pak256_electric_loco。濃い赤茶の角ばった箱・屋根に菱形 2 基・PIL の絵）と 1 目で別の世代に見えるよう、形と色を替える:
- 色: からし色の車体（日向の側面の目安 sRGB (196,158,70)）に、濃い灰の帯（窓の下、0.4m ≒ 3px）と濃い灰の屋根。会社の色の面は無い。
- 形: 前後対称・両端に運転台。平面で角を丸めた箱（隅の半径 CORNER）で、前面は帯の上から屋根へ後ろへ傾け（SLOPE）、
  前面窓の上に庇（屋根の色）。屋根は丸い断面（超楕円）で、両端も丸めて下げる。側面の上部に通風口（よろい戸）の列。
  台車は 3 軸 2 つ（C-C）。パンタグラフは 2 基（今の電気機関車と同じ割合 0.19・0.81。形と高さは電車 emu.py の写し。先 5.08m）。
外接枠: 今の電気機関車の箱（全長 13.2m = length 8・全幅 2.4m・パンタグラフの先 5.08m = ELEC_TOP。draw_trains.py の ELEC_ROWS）。
  傾斜・丸めは腰（帯の上）より上だけで、台枠・緩衝梁は全長・全幅のまま（sw・ne の左右端と下端はそこで決まる）。
モデルは自分のフォルダで完結する決まりなので、電車（emu.py）の屋根の断面・パンタグラフ・運転台の前面の部品は写してある。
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

# 実物の大きさ（今の電気機関車と同じ。draw_trains.py の pak256_electric_loco の辞書）。HEIGHT_M は集電舟の上（ELEC_TOP）
REAL_LENGTH_M = 13.2
WIDTH_M = 2.4
HEIGHT_M = 5.08
FLOOR_M = 0.9
BOGIE_WIDTH_M = 1.8

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 13.2m
HW = WIDTH_M / 2
XE = 0.2              # 前面（腰）の、車両の端から内側への距離（ディーゼル機関車と同じ）
BODY_Z = 1.15         # 車体の下端（台枠の上面。今の電気機関車の _EZ）
H = 3.6               # 屋根の頂（電車と同じ。パンタグラフの碍子・台はこの高さが前提）
ROOF_D = 0.4          # 屋根の高さ（肩から頂まで）
ROOF_N = 4.0          # 屋根の断面の超楕円の指数（客車 2 形・電車と同じ）
EAVE = H - ROOF_D     # 肩（側面の上端）3.2m
BAND = (1.75, 2.15)   # 窓の下の濃い灰の帯（0.4m ≒ 3px）。前面にも回す
SLOPE_Z = BAND[1]     # 前面の傾斜の始まり（帯の上の端）
SLOPE = 0.38          # 肩の高さでの前面の後退（傾き約 20°）
ROOF_END = 0.3        # 屋根の頂での、端のさらなる後退（屋根の端を丸めて下げる）
CORNER = 0.45         # 平面での車体の隅の丸めの半径
VISOR = 0.2           # 前面窓の上の庇の出（肩の高さの前面から）
WIN_Z = (2.28, 3.02)  # 側窓・通風口の下端・上端
CAB_WIN = (-1.05, -1.7)        # 運転台の側窓（前から。後ろは前後対称）
CREW_DOOR = (-1.85, -2.45)     # 乗務員の戸
LOUVERS = tuple((-2.75 - i * 1.6, -2.75 - i * 1.6 - 1.3) for i in range(5))   # 側面の通風口（よろい戸）5 つ。-2.75 〜 -10.45（前後対称）
WHEEL_R = 0.5
AXLE = 1.4            # 3 軸台車の軸の間隔
BOGIE_FRONT = -1.5 * V.M_PER_UNIT   # 台車の箱の前の端（外接の決まり。前から 1.5 単位）
BOGIE_X = (BOGIE_FRONT - 0.1 - WHEEL_R - AXLE, -L - (BOGIE_FRONT - 0.1 - WHEEL_R - AXLE))   # 台車の中心（前後対称）
WHEEL_Y = 0.78        # 車輪の横の位置（台車の箱の幅 片側 0.9m の内）
WHEEL_T = 0.14
FRAME_Y = (0.86, 0.97)   # 台車の側枠（片側）

# パンタグラフ（電車 emu.py の値を写す。もとは今の電気機関車 draw_trains.py の _pantograph を m に直した値）
PANTO_XS = (-0.19 * L, -0.81 * L)   # 今の電気機関車と同じ割合（前から 0.19・0.81）
PANTO_LO, PANTO_MID, PANTO_HI = 3.83, 4.45, 5.0
PANTO_HALF = 0.095 * 13.2    # 菱形の半分の長さ 1.25m
PANTO_FRAME_Y = (0.29, 0.41)
PANTO_BAR = 0.24             # 腕の縦の太さ（約 1.7px。細いと α で点線になる）
SHOE = (0.21, 0.77, 4.9, HEIGHT_M)   # 集電舟: 前後の半分・横の半分・下・上


def _side_y(s, e, d0, d1):
    """側面 s（+1 = 右、−1 = 左）の外面 e から外へ d0..d1 の y の範囲"""
    return (e + d0, e + d1) if s > 0 else (-e - d1, -e - d0)


def _mirror(spans):
    """前の半分の (x0, x1) の並びに、前後対称の後ろの半分を足す"""
    return tuple(spans) + tuple((-L - b, -L - a) for a, b in spans)


def materials():
    m = {}
    # からし色（側面の日向の目安 sRGB (196,158,70)。描いて測って合わせた値）。塗りのむら・汚れの勾配は電車と同じ
    m["body"] = mat("el2_body", (0.61, 0.355, 0.028), rough=0.45, spec=0.55, noise=(2.5, 0.04), grime=0.12, height=3.6, coat=0.25)
    m["body_d"] = mat("el2_body_d", (0.40, 0.232, 0.018), rough=0.5, noise=(2.5, 0.04))    # 乗務員の戸（車体より 3 割強暗い）
    m["louver"] = mat("el2_louver", (0.43, 0.25, 0.02), rough=0.5, noise=(2.5, 0.04))     # 通風口の面（車体より 3 割暗い）
    m["grey"] = mat("el2_grey", (0.11, 0.113, 0.118), rough=0.55, spec=0.5, noise=(3.0, 0.04))   # 濃い灰（帯・庇）
    m["roof"] = mat("el2_roof", (0.11, 0.113, 0.118), rough=0.6, noise=(3.0, 0.05), bump=(60, 0.05))
    m["equip"] = mat("el2_equip", (0.19, 0.195, 0.2), rough=0.55, noise=(4.0, 0.05))   # 屋根の機器（屋根より明るい灰）
    m["glass"] = mat("el2_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("el2_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["beam"] = mat("el2_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))
    m["steel"] = mat("el2_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["lamp"] = mat("el2_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)        # 前照灯（光らせない淡い面）
    m["tail"] = mat("el2_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)        # 尾灯（光らせない暗い赤）
    m["plate"] = mat("el2_plate", (0.26, 0.26, 0.25), rough=0.45, metal=0.5)     # 数字板（暗い銀）
    m["frame"] = mat("el2_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("el2_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["tank"] = mat("el2_tank", (0.05, 0.05, 0.055), rough=0.6)
    m["panto"] = mat("el2_panto", (0.04, 0.042, 0.05), rough=0.5, metal=0.4)
    m["insul"] = mat("el2_insul", (0.42, 0.40, 0.36), rough=0.4, spec=0.5)
    return m


def _mesh(name, verts, faces, m, parent, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m)
    o.parent = parent
    return o


def hull(name, pts, m, parent, smooth=False):
    """点（モデルの座標）の凸包の立体"""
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


def plan(xf, xr, hw, r, z, segs=6):
    """平面で隅を丸めた長方形（前 xf・後 xr・横の半分 hw・隅の半径 r）の周の点を高さ z で"""
    r = max(0.0, min(r, hw - 1e-4))
    pts = []
    for cx, cy, a0 in ((xf - r, hw - r, 0.0), (xr + r, hw - r, 90.0), (xr + r, -hw + r, 180.0), (xf - r, -hw + r, 270.0)):
        for k in range(segs + 1):
            a = math.radians(a0 + 90.0 * k / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    return pts


def setback(z):
    """高さ z での前面（と後面）の、腰の面からの後退"""
    if z <= SLOPE_Z:
        return 0.0
    if z <= EAVE:
        return SLOPE * (z - SLOPE_Z) / (EAVE - SLOPE_Z)
    return SLOPE + ROOF_END * ((z - EAVE) / ROOF_D) ** 2


def roof_profile(segs=12):
    """屋根の断面の右半分（y, z）。肩 (HW, EAVE) から頂 (0, H) まで。超楕円 |y/HW|^n + |(z−EAVE)/D|^n = 1"""
    pts = []
    for i in range(segs + 1):
        th = math.pi / 2 * i / segs
        c, s = math.cos(th), math.sin(th)
        pts.append((HW * c ** (2 / ROOF_N), EAVE + ROOF_D * s ** (2 / ROOF_N)))
    return pts


def x_face(z, sgn, off=0.0):
    """高さ z での前面（sgn = +1）か後面（−1）の x に、外への off を足した値"""
    sb = setback(z)
    return (-XE - sb + off) if sgn > 0 else (-L + XE + sb - off)


def slant_panel(name, sgn, y0, y1, z0, z1, off0, off1, m, P):
    """前面の傾いた面に貼る板（y0..y1・z0..z1。面から外へ off0..off1）"""
    pts = [(x_face(z, sgn, o), y, z) for z in (z0, z1) for y in (y0, y1) for o in (off0, off1)]
    return hull(name, pts, m, P)


def bar(name, p0, p1, y0, y1, m, parent, t=PANTO_BAR):
    """x-z の面で p0 → p1 の斜めの腕（縦の太さ t）を y0..y1 に押し出した角柱（emu.py の写し）"""
    (xa, za), (xb, zb) = p0, p1
    quad = ((xa, za - t / 2), (xb, zb - t / 2), (xb, zb + t / 2), (xa, za + t / 2))
    verts = [G(x, y, z) for y in (y0, y1) for (x, z) in quad]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return _mesh(name, verts, faces, m, parent)


def pantograph(P, m, c, tag):
    """屋根の上のパンタグラフ 1 基（中心 x = c）: 碍子 4 つ + 台の枠、菱形の枠 2 枚（腕 4 本ずつ）、集電舟（emu.py の写し）"""
    for sx in (-0.45, 0.45):
        for sy in (-0.42, 0.42):
            cyl(f"insul{tag}{sx}{sy}", c + sx, sy, 3.66, 0.09, 0.2, "z", m["insul"], verts=12, parent=P)
    box(f"pbase{tag}", c - 0.53, c + 0.53, -0.53, 0.53, 3.75, PANTO_LO, m["panto"], parent=P)
    lo = (c, PANTO_LO + PANTO_BAR / 2)
    top = (c, SHOE[2] - 0.02)
    for s in (-1, 1):
        y0, y1 = (PANTO_FRAME_Y[0], PANTO_FRAME_Y[1]) if s > 0 else (-PANTO_FRAME_Y[1], -PANTO_FRAME_Y[0])
        for k in (-1, 1):
            knee = (c + k * PANTO_HALF, PANTO_MID)
            bar(f"plo{tag}{s}{k}", lo, knee, y0, y1, m["panto"], P)
            bar(f"phi{tag}{s}{k}", knee, top, y0, y1, m["panto"], P)
    box(f"shoe{tag}", c - SHOE[0], c + SHOE[0], -SHOE[1], SHOE[1], SHOE[2], SHOE[3], m["panto"], parent=P)
    # 屋根に落ちる影を描かない（emu.py と同じ。細い腕の影が屋根の上で灰のしみに見えた。今の電気機関車の PIL の絵にも影は無い）
    for o in P.children:
        if o.name.startswith((f"insul{tag}", f"pbase{tag}", f"plo{tag}", f"phi{tag}", f"shoe{tag}")):
            o.visible_shadow = False


def cab_face(P, m, sgn, tag):
    """運転台の前面: 傾いた面に大きな窓 2 枚、腰（帯の下）に前照灯と尾灯（暗い囲いの中）と数字板。
    腰の飾りは面から 0.03m までしか出さない（真横の向きで端に縦の筋を出さない）"""
    for sy in (-1, 1):
        ya, yb = sorted((sy * 0.07, sy * 0.70))
        slant_panel(f"fw{tag}{sy}", sgn, ya, yb, WIN_Z[0] - 0.04, WIN_Z[1] + 0.04, -0.02, 0.02, m["dark"], P)
        slant_panel(f"fwg{tag}{sy}", sgn, ya + 0.06, yb - 0.06, WIN_Z[0] + 0.02, WIN_Z[1] - 0.02, -0.01, 0.03, m["glass"], P)

    def xr(a, b):
        xf = x_face(BODY_Z, sgn)
        return (xf + a, xf + b) if sgn > 0 else (xf - b, xf - a)

    for sy in (-1, 1):
        xa, xb = xr(-0.02, 0.025)
        box(f"hlh{tag}{sy}", xa, xb, sy * 0.52 - 0.25, sy * 0.52 + 0.25, 1.24, 1.6, m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(0.0, 0.03)
        box(f"hl{tag}{sy}", xa, xb, sy * 0.6 - 0.12, sy * 0.6 + 0.12, 1.3, 1.54, m["lamp"], bevel=0.03, parent=P)
        box(f"tl{tag}{sy}", xa, xb, sy * 0.38 - 0.07, sy * 0.38 + 0.07, 1.32, 1.52, m["tail"], parent=P)
    xa, xb = xr(-0.02, 0.035)
    box(f"np{tag}", xa, xb, -0.2, 0.2, 1.3, 1.58, m["plate"], parent=P)


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("eloco2", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = materials()

    # 台枠（全長・全幅。暗い）と床下の機器箱（台車の間）
    box("frame", -L + 0.1, -0.1, -HW + 0.05, HW - 0.05, 0.85, BODY_Z + 0.02, m["frame"], parent=P)
    box("tank", -5.95, -7.25, -0.75, 0.75, 0.4, 0.85, m["tank"], bevel=0.06, parent=P)

    # 車体: 平面で隅を丸めた箱。帯の上から肩へ前後の面を傾ける（凸包）
    zs = (BODY_Z, SLOPE_Z, (SLOPE_Z + EAVE) / 2, EAVE + 0.01)
    pts = []
    for z in zs:
        pts += plan(x_face(z, 1), x_face(z, -1), HW, CORNER, z)
    hull("body", pts, m["body"], P)
    # 屋根: 丸い断面。端も肩から頂へ後ろへ丸めて下げる（凸包。なめらかに陰を付ける）
    pts = []
    for y, z in roof_profile():
        pts += plan(x_face(z, 1, 0.005), x_face(z, -1, 0.005), y + 0.005, min(CORNER, y + 0.005), z)
    pts.append((-XE - setback(H), 0.0, H))
    pts.append((-L + XE + setback(H), 0.0, H))
    hull("roof", pts, m["roof"], P, smooth=True)
    # 前面窓の上の庇（屋根の色）。前後に出る板を 1 枚の凸包で（横は車体の内に隠れる）
    pts = []
    for z in (EAVE - 0.07, EAVE + 0.02):
        pts += plan(x_face(EAVE, 1, VISOR), x_face(EAVE, -1, VISOR), HW - 0.12, CORNER - 0.1, z)
    hull("visor", pts, m["roof"], P)
    # 窓の下の濃い灰の帯（前後にも回す。面から 0.015m 出す）
    pts = []
    for z in BAND:
        pts += plan(x_face(BODY_Z, 1, 0.015), x_face(BODY_Z, -1, 0.015), HW + 0.015, CORNER + 0.015, z)
    hull("band", pts, m["grey"], P)
    # 屋根の機器（2 基のパンタグラフの間。屋根より明るい灰の低い箱）
    box("roofeq", -8.9, -4.3, -0.38, 0.38, H - 0.06, H + 0.14, m["equip"], bevel=0.05, parent=P)
    for i, c in enumerate(PANTO_XS):
        pantograph(P, m, c, i)

    for s in (-1, 1):
        e = HW
        # 運転台の側窓（前後）
        for k, (x1, x0) in enumerate(_mirror((CAB_WIN,))):
            y0, y1 = _side_y(s, e, -0.03, 0.02)
            box(f"cw{s}{k}", x0, x1, y0, y1, WIN_Z[0], WIN_Z[1], m["dark"], bevel=0.03, parent=P)
            ya, yb = _side_y(s, e, -0.03, 0.025)
            box(f"cwg{s}{k}", x0 + 0.06, x1 - 0.06, ya, yb, WIN_Z[0] + 0.06, WIN_Z[1] - 0.05, m["glass"], parent=P)
        # 乗務員の戸（車体より暗い面 + 窓。帯は戸で切る）
        for k, (x1, x0) in enumerate(_mirror((CREW_DOOR,))):
            ya, yb = _side_y(s, e, 0.0, 0.03)
            box(f"crew{s}{k}", x0, x1, ya, yb, BODY_Z + 0.03, WIN_Z[1], m["body_d"], parent=P)
            ya, yb = _side_y(s, e, -0.02, 0.04)
            box(f"crewin{s}{k}", x0 + 0.12, x1 - 0.12, ya, yb, WIN_Z[0] + 0.05, WIN_Z[1] - 0.05, m["glass"], parent=P)
        # 側面の上部の通風口（よろい戸）: 車体より暗い面に、車体の色の羽根 2 枚を 0.3m おき（ディーゼル機関車の通風口と同じ作り）
        for k, (x1, x0) in enumerate(LOUVERS):
            ya, yb = _side_y(s, e, 0.0, 0.01)
            box(f"lv{s}{k}", x0, x1, ya, yb, WIN_Z[0], WIN_Z[1], m["louver"], parent=P)
            for j in range(2):
                z = WIN_Z[0] + 0.14 + j * 0.3
                ya, yb = _side_y(s, e, 0.01, 0.03)
                box(f"lvs{s}{k}{j}", x0 + 0.05, x1 - 0.05, ya, yb, z, z + 0.1, m["body"], parent=P)
        # 3 軸台車 2 つ: 灰の側枠・軸箱 3 つ・車輪 3 軸（鋼の輪 + 暗いハブ）・真ん中のばね箱
        for bx in BOGIE_X:
            yb0, yb1 = _side_y(s, FRAME_Y[0], 0.0, FRAME_Y[1] - FRAME_Y[0])
            box(f"sf{s}{bx}", bx - AXLE - 0.55, bx + AXLE + 0.55, yb0, yb1, 0.5, 0.95, m["bogie"], bevel=0.05, parent=P)
            for k in (-AXLE, 0.0, AXLE):
                ya, yb = _side_y(s, FRAME_Y[1], -0.03, 0.02)
                box(f"ab{s}{bx}{k}", bx + k - 0.22, bx + k + 0.22, ya, yb, 0.15, 0.62, m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{bx}{k}", bx + k, s * WHEEL_Y, WHEEL_R, WHEEL_R, WHEEL_T, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{bx}{k}", bx + k, s * (WHEEL_Y + WHEEL_T / 2 + 0.01), WHEEL_R, 0.28, 0.03, "y", m["dark"], verts=16, parent=P)
            for k in (-AXLE / 2, AXLE / 2):
                ya, yb = _side_y(s, FRAME_Y[1], -0.02, 0.03)
                box(f"sp{s}{bx}{k}", bx + k - 0.3, bx + k + 0.3, ya, yb, 0.42, 0.88, m["bogie"], bevel=0.04, parent=P)

    # 両端（前後同形）: 運転台の前面、緩衝梁・連結器
    for sgn, tag in ((1, "f"), (-1, "r")):
        cab_face(P, m, sgn, tag)
        end = -XE if sgn > 0 else -L + XE

        def xr(a, b, end=end, sgn=sgn):
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        xa, xb = xr(-0.3, XE - 0.03)
        box(f"beam{tag}", xa, xb, -HW + 0.02, HW - 0.02, 0.8, 1.1, m["beam"], bevel=0.04, parent=P)
        xa, xb = xr(XE - 0.09, XE - 0.01)
        box(f"cph{tag}", xa, xb, -0.28, 0.28, 0.84, 1.0, m["dark"], bevel=0.01, parent=P)
    return P
