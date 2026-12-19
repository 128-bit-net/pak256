"""広軌の客車（pak256_wide_passenger_coach。#733。標準軌の客車 2 形 pak256_passenger_coach_2 の広軌版）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形と色は標準軌の客車 2 形（objects/vehicle/rail/passenger_coach_2/blender/passenger_coach_2.py）と同じ作りで、大きさだけを広軌の寸法
（広軌の気動車 2 形と同じ 24.75m・幅 2.78m・高さ 4.4m・床 1.1m・台車の幅 2.4m。`length` 15）に拡げる。標準軌のファイルは読まず、このファイルの中で完結させる。
色は標準軌の客車 2 形と同じ淡い灰の車体に朱の帯（ユーザーの決定。見分けは大きさ）。前後同形（両端とも連結面）。

拡げ方（広軌の気動車 2 形 railcar_2.py と同じ考え方）:
- 高さは、標準軌の値に KZ（= 4.4 / 3.6 = 1.1 / 0.9。屋根の高さの比と床の比が同じ）を掛ける。帯・窓・戸・妻の灯り・台車・車輪も同じ比で拡げる。
  外接枠や画素で決めた値（屋根の肩から頂 0.45m、妻の引っ込み 0.25m、側面の出、通風器の大きさ）は標準軌の値のまま。
- 屋根だけ標準軌から変えた: 超楕円の次数 4 → 5（4 では sw・ne の上端が 2.0px 下がった）と、屋根の端を妻より 0.13m 外へ張り出す
  （XE_ROOF。妻と同じ位置では s・w・n・e の上端が 2.1px 下がり、許容 ±2px を外れた）。どちらも外接枠の上端を決まりに寄せるため。
- 長さ方向は、両端（戸・窓の列の端）を KZ で拡げ、間の窓の列を長くして窓を 10 → 11 枚に増やす（窓 1 枚は標準軌の窓の KZ 倍の形。
  窓と窓の間は標準軌とほぼ同じ 0.57m（標準軌 0.58m）。10 枚では間が 0.77m、12 枚では 0.41m になる）。屋根の通風器は長さの比で 8 → 10 つ、
  床下の機器箱は長さの比で置き直す。
- 床下の物と台車の横の位置は台車の幅（BOGIE_WIDTH_M。標準軌 2.2m → 2.4m）の比 KB で拡げる。
- 幅: 側面の外面を HW − 0.03 に置く（帯・窓の出を足しても、描く半幅が上限 1.95m（draw_wide.py）を超えないよう）。
外接枠は標準軌と同じ決まり（tools/test_vehicle_wide.py・test_vehicle_rail.py の check_sheet。全長 × 全幅 × 床〜屋根の箱の四隅）。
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

# 実物の大きさ（広軌の気動車 2 形 pak256_wide_railcar_2 と同じ。外接枠の検査はその値で決まりを出す）
REAL_LENGTH_M = 24.75
WIDTH_M = 2.78
HEIGHT_M = 4.4
FLOOR_M = 1.1
BOGIE_WIDTH_M = 2.4

KZ = HEIGHT_M / 3.6        # 標準軌の客車 2 形（高さ 3.6m・床 0.9m）に対する高さの比（床の比 1.1 / 0.9 も同じ）
KB = BOGIE_WIDTH_M / 2.2   # 台車の幅の比（標準軌 2.2m）

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 24.75m（length 15）
KL = L / 19.8              # 長さの比（標準軌の描く長さ 19.8m）。床下の機器箱の置き場に使う
HW = WIDTH_M / 2
BW = HW - 0.03             # 車体の側面の y（標準軌は HW。帯・窓の出（0.015〜0.025m）を足しても描く半幅が上限 1.95m を超えないよう内へ）
H = HEIGHT_M
XE = 0.25                  # 妻（端の壁）の、車両の端から内側への距離（標準軌と同じ）。幌・緩衝梁・連結器はこの外（端まで）
XE_ROOF = 0.12             # 屋根の端の、車両の端から内側への距離（妻より 0.13m 外へ張り出す。標準軌は妻と同じ 0.24m。
#                            妻と同じだと s・w・n・e の上端が 2.1px 下がり枠を外れた）
BODY_Z = 1.0 * KZ          # 車体の側面の下端
ROOF_D = 0.45              # 屋根の高さ（肩から頂まで。標準軌と同じ。比で上げると外接の上端が下がる）
ROOF_N = 5.0               # 屋根の断面の超楕円の指数（標準軌は 4。4 のままだと s・w・n・e・sw・ne の上端が 2.0〜2.1px 下がり枠を外れた）
EAVE = H - ROOF_D
BAND = (1.45 * KZ, 1.85 * KZ)    # 窓の下の朱の帯
WIN_Z = (2.05 * KZ, 2.95 * KZ)   # 側窓の下端・上端
WIN_N = 11                       # 側窓の数（片側）。窓 1 枚は標準軌の窓の KZ 倍、間は標準軌とほぼ同じになる数
WIN_W = 1.0 * KZ                 # 側窓の幅
WIN_RUN = (-2.3 * KZ, -L + 2.3 * KZ)   # 窓の列の前の端・後の端
DOOR = (-0.7 * KZ, -1.5 * KZ)    # 乗降口の戸（前の端から。後ろの端は前後対称）
BOGIE_FRONT = -1.5 * V.M_PER_UNIT
WHEEL_R = 0.43 * KZ
HALF_WB = 1.2 * KZ               # 2 軸台車の軸距の半分
BOGIE_X = (BOGIE_FRONT - 0.1 - HALF_WB, -L - (BOGIE_FRONT - 0.1 - HALF_WB))   # 台車の箱の中（前後対称）
WHEEL_Y = 0.9 * KB               # 車輪の横の位置（標準軌と同じく外に置き、台車の箱の幅の近くに下端を合わせる）
WHEEL_T = 0.16 * KB              # 車輪の厚み
FRAME_Y = (0.99 * KB, 1.12 * KB)   # 台車の側枠の横の範囲（車輪の外）
N_VENT = 10                      # 屋根の通風器（中心線に。標準軌の 8 つを長さの比で）
VENTS = tuple(-3.0 - i * (L - 6.0) / (N_VENT - 1) for i in range(N_VENT))


def _side_y(s, e, d0, d1):
    """側面 s（+1 = 右、−1 = 左）の外面 e から外へ d0..d1 の y の範囲"""
    return (e + d0, e + d1) if s > 0 else (-e - d1, -e - d0)


def _windows():
    """側窓の (x0, x1) の並び（前から）"""
    pitch = (WIN_RUN[0] - WIN_RUN[1] - WIN_W) / (WIN_N - 1)
    return tuple((WIN_RUN[0] - i * pitch - WIN_W, WIN_RUN[0] - i * pitch) for i in range(WIN_N))


def materials():
    """標準軌の客車 2 形と同じ値（淡い灰の車体・朱の帯・やや濃い灰の屋根）"""
    m = {}
    m["body"] = mat("wcoach_body", (0.42, 0.43, 0.42), rough=0.45, spec=0.55, noise=(2.5, 0.04), grime=0.12, height=H, coat=0.25)
    m["body_d"] = mat("wcoach_body_d", (0.25, 0.26, 0.25), rough=0.5, noise=(2.5, 0.04))   # 戸（車体より 4 割暗い面）
    m["band"] = mat("wcoach_band", (0.80, 0.15, 0.028), rough=0.42, spec=0.6, noise=(2.5, 0.04))  # 朱
    m["roof"] = mat("wcoach_roof", (0.20, 0.205, 0.21), rough=0.6, noise=(3.0, 0.05), bump=(60, 0.05))
    m["vent"] = mat("wcoach_vent", (0.32, 0.33, 0.335), rough=0.55, noise=(4.0, 0.05))
    m["glass"] = mat("wcoach_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("wcoach_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["bellows"] = mat("wcoach_bellows", (0.035, 0.035, 0.04), rough=0.8, bump=(40, 0.2))
    m["beam"] = mat("wcoach_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))
    m["steel"] = mat("wcoach_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["rail"] = mat("wcoach_rail", (0.55, 0.56, 0.58), rough=0.4, metal=0.8)
    m["lamp"] = mat("wcoach_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)
    m["frame"] = mat("wcoach_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("wcoach_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["tank"] = mat("wcoach_tank", (0.05, 0.05, 0.055), rough=0.6)
    return m


def roof_profile(segs=24):
    """屋根の断面（y, z）。左の肩 (−BW, EAVE) から頂 (0, H) を通って右の肩 (BW, EAVE) まで。超楕円 |y/BW|^n + |(z−EAVE)/D|^n = 1"""
    pts = []
    for i in range(2 * segs + 1):
        th = math.pi * i / (2 * segs)   # 0 = 左の肩、π/2 = 頂、π = 右の肩
        c, s = math.cos(th), math.sin(th)
        y = -BW * math.copysign(abs(c) ** (2 / ROOF_N), c)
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


def _side(P, m, s):
    """側面 s（+1 = 右、−1 = 左）の窓・戸・ステップ"""
    e = BW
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
        box(f"dwin{s}{tag}", xa + 0.17 * KZ, xb - 0.17 * KZ, ya, yb, 2.15 * KZ, 2.85 * KZ, m["glass"], parent=P)
        # 戸の下のステップ（台枠の下。踏み板だけ明るく）
        ya0, ya1 = _side_y(s, BW, -0.3, -0.05)
        box(f"stepf{s}{tag}", xa + 0.1, xb - 0.1, ya0, ya1, 0.68 * KZ, 0.86 * KZ, m["frame"], parent=P)
        box(f"stept{s}{tag}", xa + 0.1, xb - 0.1, ya0, ya1 + 0.02, 0.68 * KZ, 0.73 * KZ, m["rail"], parent=P)


def _bogies(P, m):
    """2 軸台車 2 つ（標準軌と同じ作り。高さと軸距は KZ、横は KB で拡げる）: 灰の側枠と軸箱 2 つ、車輪 2 軸（鋼の輪 + 暗いハブ）、中ほどのばね箱"""
    for s in (-1, 1):
        for bx in BOGIE_X:
            yb0, yb1 = (FRAME_Y[0], FRAME_Y[1]) if s > 0 else (-FRAME_Y[1], -FRAME_Y[0])
            box(f"sf{s}{bx}", bx - HALF_WB - 0.4 * KZ, bx + HALF_WB + 0.4 * KZ, yb0, yb1, 0.5 * KZ, 0.88 * KZ, m["bogie"], bevel=0.05, parent=P)
            for k in (-HALF_WB, HALF_WB):
                ya, yb = (FRAME_Y[1] - 0.02, FRAME_Y[1] + 0.02) if s > 0 else (-FRAME_Y[1] - 0.02, -FRAME_Y[1] + 0.02)
                box(f"ab{s}{bx}{k}", bx + k - 0.22 * KZ, bx + k + 0.22 * KZ, ya, yb, 0.3 * KZ, 0.62 * KZ, m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{bx}{k}", bx + k, s * WHEEL_Y, WHEEL_R, WHEEL_R, WHEEL_T, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{bx}{k}", bx + k, s * (WHEEL_Y + WHEEL_T / 2 + 0.01), WHEEL_R, 0.24 * KZ, 0.03, "y", m["dark"], verts=16, parent=P)
            ya, yb = (FRAME_Y[1] - 0.02, FRAME_Y[1] + 0.03) if s > 0 else (-FRAME_Y[1] - 0.03, -FRAME_Y[1] + 0.02)
            box(f"sp{s}{bx}", bx - 0.4 * KZ, bx + 0.4 * KZ, ya, yb, 0.42 * KZ, 0.85 * KZ, m["bogie"], bevel=0.04, parent=P)


def _ends(P, m):
    """両端（前後同形）: 妻の貫通戸（暗い）・幌（暗いゴム）・尾灯 2 つ・緩衝梁・連結器。横の位置は標準軌のまま、高さは KZ 倍"""
    for end, sgn in ((-XE, 1), (-L + XE, -1)):
        def xr(a, b, end=end, sgn=sgn):
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        xa, xb = xr(-0.02, 0.02)
        box(f"gdoor{end}", xa, xb, -0.42, 0.42, BODY_Z + 0.05, 2.95 * KZ, m["dark"], parent=P)
        xa, xb = xr(0.0, XE - 0.04)
        box(f"bellows{end}", xa, xb, -0.55, 0.55, BODY_Z + 0.02, 3.0 * KZ, m["bellows"], bevel=0.06, seg=2, parent=P)
        for sy in (-1, 1):
            xa, xb = xr(-0.02, 0.025)
            box(f"tlh{end}{sy}", xa, xb, sy * 1.0 - 0.17, sy * 1.0 + 0.17, 1.95 * KZ, 2.25 * KZ, m["dark"], bevel=0.02, parent=P)
            xa, xb = xr(0.0, 0.03)
            box(f"tl{end}{sy}", xa, xb, sy * 1.0 - 0.1, sy * 1.0 + 0.1, 2.02 * KZ, 2.18 * KZ, m["lamp"], parent=P)
        xa, xb = xr(-0.3, XE - 0.03)
        box(f"beam{end}", xa, xb, -HW + 0.02, HW - 0.02, 0.8 * KZ, 1.04 * KZ, m["beam"], bevel=0.04, parent=P)
        xa, xb = xr(XE - 0.09, XE - 0.01)
        box(f"cph{end}", xa, xb, -0.28, 0.28, 0.84 * KZ, 1.0 * KZ, m["dark"], bevel=0.01, parent=P)


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("wcoach", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = materials()

    # 台枠（暗い）と床下の機器箱（台車の間。標準軌の位置を長さの比で置き直す）
    box("frame", -L + 0.1, -0.1, -BW + 0.12, BW - 0.12, 0.85 * KZ, BODY_Z + 0.02, m["frame"], parent=P)
    box("tank", -7.0 * KL, -12.8 * KL, -0.95 * KB, 0.95 * KB, 0.45 * KZ, 0.85 * KZ, m["tank"], bevel=0.06, parent=P)
    box("tank2", -14.0 * KL, -15.0 * KL, -0.7 * KB, 0.7 * KB, 0.5 * KZ, 0.85 * KZ, m["tank"], bevel=0.05, parent=P)
    box("tank3", -4.8 * KL, -5.8 * KL, -0.7 * KB, 0.7 * KB, 0.5 * KZ, 0.85 * KZ, m["tank"], bevel=0.05, parent=P)

    # 車体（側面と妻。肩の高さまで）と、丸い屋根（頂が H で、決まりの箱の上の面に来る）
    box("body", -L + XE, -XE, -BW, BW, BODY_Z, EAVE + 0.01, m["body"], bevel=0.05, seg=3, parent=P)
    roof("roof", -L + XE_ROOF, -XE_ROOF, m["roof"], P)
    # 窓の下の朱の帯（車体を 1 周巻く箱。面から 0.015m だけ出し、同じ面に重ねない）
    box("band", -L + XE - 0.015, -XE + 0.015, -BW - 0.015, BW + 0.015, BAND[0], BAND[1], m["band"], parent=P)
    # 屋根の通風器（中心線に。低く、端から 3m より内側。大きさは標準軌のまま）
    for i, vx in enumerate(VENTS):
        box(f"vent{i}", vx - 0.28, vx + 0.28, -0.2, 0.2, H - 0.04, H + 0.16, m["vent"], bevel=0.07, seg=3, parent=P)

    for s in (-1, 1):
        _side(P, m, s)
    _bogies(P, m)
    _ends(P, m)
    return P
