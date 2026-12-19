"""旅客車の世代 2 ① 客車（pak256_passenger_coach_2。#699。1950 年代の鋼製の旅客客車）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
今の客車（pak256_passenger_coach。暗い緑の車体にクリームの帯。draw_trains.py の多角形の絵）と 1 目で分け、
ディーゼル機関車 2 形（diesel_loco_2.py。朱 + 淡い灰）と並べて一体に見えるよう、色は機関車 2 形の材質の値をそのまま使う:
- 車体は淡い灰（機関車 2 形の 2 色目と同じ）、窓の下に朱の帯（機関車 2 形の車体と同じ朱。0.4m ≒ 3px）。屋根はやや濃い灰、床下は暗い灰。
- 形: 丸みのある屋根（断面は超楕円。肩を丸め、上はほぼ平ら）、側面に等間隔の大きな窓 10 枚、両端に乗降口の戸と貫通路の幌、
  2 軸台車 2 つ、連結器、屋根の中心線に通風器の列。前後同形（どちらの端も同じ）。会社の色の面は無い。
外接枠は今の客車と同じ決まり（tools/test_vehicle_rail.py の check_sheet。全長 × 全幅 × 床〜屋根の箱の四隅に ±2px）に合わせる:
- 屋根の頂は H のまま。肩を丸めた分だけ、横から見える向き（s・w・n・e・sw・ne）で枠の上端が約 1.4px 下がる（se・nw は 0.5〜0.7px）（超楕円の指数 ROOF_N と高さ ROOF_D で決まる）。
- 床より下の物（台車・ステップ）は、今の客車と同じ台車の箱（前から 1.5 単位・長さ − 3 単位）と床の高さの全幅の箱の中。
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

# 実物の大きさ（今の客車と同じ。docs/standards.md の 4 章の「気動車・付随車」の行と draw_trains.py の既定の値）
REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
HEIGHT_M = 3.6
FLOOR_M = 0.9
BOGIE_WIDTH_M = 2.2

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 19.8m（連結のすき間を出さない長さ）
HW = WIDTH_M / 2
H = HEIGHT_M
XE = 0.25             # 妻（端の壁）の、車両の端から内側への距離。幌・緩衝梁・連結器はこの外（端まで）
BODY_Z = 1.0          # 車体の側面の下端
ROOF_D = 0.45         # 屋根の高さ（肩から頂まで）。肩（側面の上端）は H − ROOF_D
ROOF_N = 4.0          # 屋根の断面の超楕円の指数（2 = 楕円。大きいほど肩が角ばり、上が平ら）。sw・ne の上端は 1.4px 下がる（6・0.40 と同じ画素。
#                       丸みは 4 の方が読める）。3・0.45 は 2.4px 下がり枠を外れた。画面の高さ（sw の縦 − 幅の半分）は 22（目標 24 ± 2）
EAVE = H - ROOF_D
BAND = (1.45, 1.85)   # 窓の下の朱の帯（0.4m ≒ 3px。art-style.md 1.3 の「1px 未満は誇張」）
WIN_Z = (2.05, 2.95)  # 側窓の下端・上端（帯との間は 0.2m ≒ 1.4px の灰）
WIN_N = 10            # 側窓の数（20m 級の客車の、等間隔の大きな窓）
WIN_W = 1.0           # 側窓の幅（約 5px（s・w）〜 7px（sw・ne））
WIN_RUN = (-2.3, -L + 2.3)   # 窓の列の前の端・後の端
DOOR = (-0.7, -1.5)   # 乗降口の戸（前の端から。後ろの端は前後対称）
BOGIE_FRONT = -1.5 * V.M_PER_UNIT
WHEEL_R = 0.43
HALF_WB = 1.2         # 2 軸台車の軸距の半分（軸距 2.4m）
BOGIE_X = (BOGIE_FRONT - 0.1 - HALF_WB, -L - (BOGIE_FRONT - 0.1 - HALF_WB))   # 台車の箱の中（前後対称）
WHEEL_Y = 0.9         # 車輪の横の位置。外の面（0.98）が台車の箱の幅（片側 1.1）の近くに来るよう、機関車 2 形（0.65）より外に置く。
#                       0.65 だと sw・ne で枠の下端（台車の箱の地面の角）が 2.3px 足りなかった
WHEEL_T = 0.16        # 車輪の厚み
FRAME_Y = (0.99, 1.12)   # 台車の側枠の横の範囲（車輪の外）
VENTS = tuple(-3.0 - i * (L - 6.0) / 7 for i in range(8))   # 屋根の通風器（中心線に 8 つ、約 2m おき）


def _side_y(s, e, d0, d1):
    """側面 s（+1 = 右、−1 = 左）の外面 e から外へ d0..d1 の y の範囲"""
    return (e + d0, e + d1) if s > 0 else (-e - d1, -e - d0)


def _windows():
    """側窓の (x0, x1) の並び（前から）"""
    pitch = (WIN_RUN[0] - WIN_RUN[1] - WIN_W) / (WIN_N - 1)
    return tuple((WIN_RUN[0] - i * pitch - WIN_W, WIN_RUN[0] - i * pitch) for i in range(WIN_N))


def materials():
    # 色は機関車 2 形（diesel_loco_2.py の materials）と同じ値。編成で並べて一体に見えるように
    m = {}
    m["body"] = mat("coach2_body", (0.42, 0.43, 0.42), rough=0.45, spec=0.55, noise=(2.5, 0.04), grime=0.12, height=3.6, coat=0.25)
    # 戸（車体より 4 割暗い面）。0.33（2 割暗い）は縮めると車体と 4% しか違わず、戸の窓だけが小窓に見えた
    m["body_d"] = mat("coach2_body_d", (0.25, 0.26, 0.25), rough=0.5, noise=(2.5, 0.04))
    m["band"] = mat("coach2_band", (0.80, 0.15, 0.028), rough=0.42, spec=0.6, noise=(2.5, 0.04))  # 朱（機関車 2 形の車体）
    # 屋根は車体よりやや濃い灰。0.11 は編成で機関車 2 形の淡い灰の屋根と並べると、客車だけ黒い板が載って重く見えた
    m["roof"] = mat("coach2_roof", (0.20, 0.205, 0.21), rough=0.6, noise=(3.0, 0.05), bump=(60, 0.05))
    m["vent"] = mat("coach2_vent", (0.32, 0.33, 0.335), rough=0.55, noise=(4.0, 0.05))
    m["glass"] = mat("coach2_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("coach2_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["bellows"] = mat("coach2_bellows", (0.035, 0.035, 0.04), rough=0.8, bump=(40, 0.2))
    m["beam"] = mat("coach2_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))
    m["steel"] = mat("coach2_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["rail"] = mat("coach2_rail", (0.55, 0.56, 0.58), rough=0.4, metal=0.8)
    m["lamp"] = mat("coach2_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)
    m["frame"] = mat("coach2_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("coach2_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["tank"] = mat("coach2_tank", (0.05, 0.05, 0.055), rough=0.6)
    return m


def roof_profile(segs=24):
    """屋根の断面（y, z）。左の肩 (−HW, EAVE) から頂 (0, H) を通って右の肩 (HW, EAVE) まで。超楕円 |y/HW|^n + |(z−EAVE)/D|^n = 1"""
    pts = []
    for i in range(2 * segs + 1):
        th = math.pi * i / (2 * segs)   # 0 = 左の肩、π/2 = 頂、π = 右の肩
        c, s = math.cos(th), math.sin(th)
        y = -HW * math.copysign(abs(c) ** (2 / ROOF_N), c)
        z = EAVE + ROOF_D * abs(s) ** (2 / ROOF_N)
        pts.append((y, z))
    return pts


def roof(name, x0, x1, m, parent):
    """x0..x1（x0 < x1）に断面 roof_profile を押し出した屋根。上の面はなめらかに（丸みの陰を出す）、両端の面と下の面は平ら"""
    prof = roof_profile()
    n = len(prof)
    verts = [G(x, y, z) for x in (x0, x1) for (y, z) in prof]
    faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]   # 上の面
    faces.append((n - 1, 0, n, 2 * n - 1))                          # 下の面（肩と肩を結ぶ）
    faces.append(tuple(range(n)))                                   # 後ろの端の面
    faces.append(tuple(range(2 * n - 1, n - 1, -1)))                # 前の端の面
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for k, p in enumerate(me.polygons):
        p.use_smooth = k < n - 1
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m)
    o.parent = parent
    return o


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("coach2", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = materials()

    # 台枠（暗い）と床下の機器箱（台車の間）
    box("frame", -L + 0.1, -0.1, -HW + 0.12, HW - 0.12, 0.85, BODY_Z + 0.02, m["frame"], parent=P)
    box("tank", -7.0, -12.8, -0.95, 0.95, 0.45, 0.85, m["tank"], bevel=0.06, parent=P)
    box("tank2", -14.0, -15.0, -0.7, 0.7, 0.5, 0.85, m["tank"], bevel=0.05, parent=P)
    box("tank3", -4.8, -5.8, -0.7, 0.7, 0.5, 0.85, m["tank"], bevel=0.05, parent=P)

    # 車体（側面と妻。肩の高さまで）と、丸い屋根（頂が H で、決まりの箱の上の面に来る）
    box("body", -L + XE, -XE, -HW, HW, BODY_Z, EAVE + 0.01, m["body"], bevel=0.05, seg=3, parent=P)
    roof("roof", -L + XE - 0.01, -XE + 0.01, m["roof"], P)
    # 窓の下の朱の帯（車体を 1 周巻く箱。面から 0.015m だけ出し、同じ面に重ねない）
    box("band", -L + XE - 0.015, -XE + 0.015, -HW - 0.015, HW + 0.015, BAND[0], BAND[1], m["band"], parent=P)
    # 屋根の通風器（中心線に 8 つ。低く、端から 3m より内側）
    for i, vx in enumerate(VENTS):
        box(f"vent{i}", vx - 0.28, vx + 0.28, -0.2, 0.2, H - 0.04, H + 0.16, m["vent"], bevel=0.07, seg=3, parent=P)

    for s in (-1, 1):
        e = HW
        # 側窓（暗い窓の穴 + ガラス）
        for k, (x0, x1) in enumerate(_windows()):
            y0, y1 = _side_y(s, e, -0.03, 0.02)
            box(f"w{s}{k}", x0, x1, y0, y1, WIN_Z[0], WIN_Z[1], m["dark"], bevel=0.03, parent=P)
            ya, yb = _side_y(s, e, -0.03, 0.025)
            box(f"wg{s}{k}", x0 + 0.06, x1 - 0.06, ya, yb, WIN_Z[0] + 0.06, WIN_Z[1] - 0.05, m["glass"], parent=P)
        # 両端の乗降口の戸（車体より暗い面 + 戸の窓）。帯は戸の上も通る（帯の箱が手前）
        for tag, (d0, d1) in (("f", DOOR), ("r", (-L - DOOR[1], -L - DOOR[0]))):
            xa, xb = min(d0, d1), max(d0, d1)
            ya, yb = _side_y(s, e, 0.0, 0.01)
            box(f"door{s}{tag}", xa, xb, ya, yb, BODY_Z + 0.03, WIN_Z[1], m["body_d"], parent=P)
            ya, yb = _side_y(s, e, -0.02, 0.025)
            box(f"dwin{s}{tag}", xa + 0.17, xb - 0.17, ya, yb, 2.15, 2.85, m["glass"], parent=P)
            # 戸の下のステップ（台枠の下。踏み板だけ明るく。機関車 2 形と同じ作り）
            ya0, ya1 = _side_y(s, HW, -0.3, -0.05)
            box(f"stepf{s}{tag}", xa + 0.1, xb - 0.1, ya0, ya1, 0.68, 0.86, m["frame"], parent=P)
            box(f"stept{s}{tag}", xa + 0.1, xb - 0.1, ya0, ya1 + 0.02, 0.68, 0.73, m["rail"], parent=P)
        # 台車: 灰の側枠と軸箱 2 つ、車輪 2 軸（鋼の輪 + 暗いハブ）、中ほどのばね箱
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

    # 両端（前後同形）: 妻の貫通戸（暗い）・幌（暗いゴム）・尾灯 2 つ・緩衝梁・連結器
    for end, sgn in ((-XE, 1), (-L + XE, -1)):
        def xr(a, b, end=end, sgn=sgn):
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        xa, xb = xr(-0.02, 0.02)
        box(f"gdoor{end}", xa, xb, -0.42, 0.42, BODY_Z + 0.05, 2.95, m["dark"], parent=P)
        xa, xb = xr(0.0, XE - 0.04)
        box(f"bellows{end}", xa, xb, -0.55, 0.55, BODY_Z + 0.02, 3.0, m["bellows"], bevel=0.06, seg=2, parent=P)
        for sy in (-1, 1):
            xa, xb = xr(-0.02, 0.025)
            box(f"tlh{end}{sy}", xa, xb, sy * 1.0 - 0.17, sy * 1.0 + 0.17, 1.95, 2.25, m["dark"], bevel=0.02, parent=P)
            xa, xb = xr(0.0, 0.03)
            box(f"tl{end}{sy}", xa, xb, sy * 1.0 - 0.1, sy * 1.0 + 0.1, 2.02, 2.18, m["lamp"], parent=P)
        xa, xb = xr(-0.3, XE - 0.03)
        box(f"beam{end}", xa, xb, -HW + 0.02, HW - 0.02, 0.8, 1.04, m["beam"], bevel=0.04, parent=P)
        xa, xb = xr(XE - 0.09, XE - 0.01)
        box(f"cph{end}", xa, xb, -0.28, 0.28, 0.84, 1.0, m["dark"], bevel=0.01, parent=P)
    return P
