"""広軌の気動車 2 形（#726。標準軌の気動車 2 形 pak256_railcar_2 の広軌版）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形と色は標準軌の気動車 2 形（objects/vehicle/rail/railcar_2/blender/parts_dmu.py の build_car(cab=True)）と同じ作りで、大きさだけを広軌の寸法
（objects/vehicle/wide/draw_wide.py の pak256_wide_railcar と同じ値）に拡げる。標準軌のモデルは読まない（どの車両も読む共通の部品は tools/blender/vehicle_parts.py）。
見分けは大きさでつける。色は車体の側面と前面が会社の色1（#816。標準軌の気動車 2 形と同じ作り）、屋根は中くらいの灰（継ぎ目・通風器・排気筒と煤。#1029）、裾の帯は淡い灰。

拡げ方:
- 高さは、標準軌の 2 形の値に KZ（= 4.4 / 3.6 = 1.1 / 0.9。屋根の高さの比と床の比が同じ）を掛ける。運転室の前面・戸・窓・台車・車輪も同じ比で拡げ、
  前面の顔と窓の形（縦横の比）を標準軌とそろえる。外接枠や画素で決めた値（屋根の肩から頂 0.35m と次数 10、端の引っ込み 0.04m、側面の出、柱 0.3m、
  軸箱の下端 0.10m）は標準軌の値のまま。
- 長さ方向は、両端（運転室・客室の戸）を KZ で拡げ、間の窓の列を長くして窓を 12 → 13 枚に増やす（窓 1 枚の形は標準軌を KZ 倍した物）。
  屋根の通風器は間隔 2.5m のまま 6 → 8 つ。床下の機関・燃料タンクは台車の間の中ほどに置き直す。
- 床下の物の横の位置は台車の幅（BOGIE_WIDTH_M。標準軌 2.2m → 2.4m）の比 KB で拡げる。
夜の灯り（#963。docs/player-color.md「夜と灯りの色」）: 標準軌と同じ。客室の側窓（上の端の WIN_EDGE は元のガラス）と、前の端の前照灯・後ろの端の尾灯だけを光らせる。前面・運転室の側窓・戸の窓は光らせない。
外接枠は標準軌と同じ決まり（tools/test_vehicle_wide.py・test_vehicle_rail.py の check_sheet。全長 × 全幅 × 床〜屋根の箱の四隅）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import math

import bmesh
import bpy
import gap
import litwin
from common import G, PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_paint
from roof_parts import SLOT, VENT, disc, roof_mat
from vehicle_parts import side_y

import vehicles as V

PLAYER_DOOR_SHIFT = -2   # 戸・貫通幕の面の会社の色の段（車体の段からのずらし）
PLAYER_END_CAP_M = 0.15  # 妻・前面の、肩から下のこの幅を会社の色にせず灰にする（#814）

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（objects/vehicle/wide/draw_wide.py の pak256_wide_railcar と同じ。外接枠の検査はその値で決まりを出す）
REAL_LENGTH_M = 24.75
WIDTH_M = 2.78
HEIGHT_M = 4.4
FLOOR_M = 1.1
BOGIE_WIDTH_M = 2.4

KZ = HEIGHT_M / 3.6        # 標準軌の気動車 2 形（高さ 3.6m・床 0.9m）に対する高さの比（床の比 1.1 / 0.9 も同じ）
KB = BOGIE_WIDTH_M / 2.2   # 台車の幅の比（標準軌 2.2m）

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 24.75m（length 15）
HW = WIDTH_M / 2
H = HEIGHT_M
XE = 0.04              # 車体の端の、車両の端から内側への距離（標準軌と同じ。真横の向きで端に縦の筋を出さない）
BW = HW - 0.03         # 車体の側面の y（標準軌は HW − 0.01。帯・ガラスの出（0.02〜0.024m）を足しても、描く半幅が上限 1.95m を超えないよう 0.02m 内へ）
ZB = 0.98 * KZ         # 車体の下端
ROOF_RISE = 0.35       # 屋根の肩から頂までの高さ（標準軌と同じ。比で上げると外接の上端が下がる）
ROOF_P = 10            # 屋根の断面の超楕円の次数（標準軌と同じ）
BAND = (1.0 * KZ, 1.42 * KZ)     # 裾の淡い灰の帯
WIN = (1.95 * KZ, 2.78 * KZ)     # 側窓のガラスの下端・上端
WIN_EDGE = 0.12                  # 光る窓の上の端に残す、元のガラスの高さ（絵で約 1px。昼に灰色一色で平らに見えないように。#963）
LIT = (WIN[0] - 0.047, WIN[1] - WIN_EDGE + 0.047)   # 光る面の下端・上端。標本 1 つ分（0.047m）ずつ広げて画素の境にそろえる（端が画素の 2/3 だと、四隅が画素の 4/9 になって光らず、夜に角の欠けた窓になる。#963）
CREAM = (1.8 * KZ, 2.9 * KZ)     # 窓の列の後ろのクリームの帯
TOP = 2.96 * KZ                  # 戸の上端
DOOR = (-2.0 * KZ, -3.05 * KZ)   # 客室の戸（前の端の側。後ろの端の側は前後対称）
WIN_ROW = (-3.4 * KZ, -L + 3.4 * KZ)   # 客室の窓の列（戸と戸の間。16.4m）
N_WIN = 13             # 客室の窓の数（片側）。窓 1 枚が標準軌の窓の KZ 倍の形になる数（12 では横に 1 割長く、15 では縦長になる）
PILLAR = 0.3           # 窓の柱の幅（標準軌と同じ。斜めの向きで約 1.5px）
BOGIE_FRONT = -1.5 * V.M_PER_UNIT
WHEEL_R = 0.43 * KZ
HALF_WB = 1.05 * KZ    # 2 軸台車の軸距の半分
# 前の台車の前の軸が台車の箱の前の端から 0.1m 内側に来るよう置く。後ろは前後対称
BOGIE_X = (BOGIE_FRONT - 0.1 - HALF_WB, -L - (BOGIE_FRONT - 0.1 - HALF_WB))
MID = -L / 2
# 屋根の通風器は真ん中から 2.5m おき（真ん中は排気筒）。継ぎ目はその間（標準軌と同じ作り。形と色は tools/blender/roof_parts.py。#1029）
VENTS = tuple(MID + k * 2.5 for k in (-4, -3, -2, -1, 1, 2, 3, 4))
SEAMS = tuple(MID + k * 2.5 for k in (-3.5, -2.5, -1.5, -0.5, 0.5, 1.5, 2.5, 3.5))
SOOT = (MID, 3.0 * KZ, 1.25, 0.5)   # 排気筒のまわりの煤（真ん中・前後の半径・左右の半径・濃さ）


def materials():
    """標準軌の気動車 2 形（parts_dmu.py）と同じ作り（会社の色の車体・中くらいの灰の屋根・淡い灰の帯。窓の縁と柱はクリーム）"""
    m = {}
    # 車体・戸は会社の色1 の面（build の終わりの player_paint で面の向きごとの段に替える。#816）。ここの色は下に描く灰
    m["body"] = mat("wdmu2_body", PLAYER_UNDER, rough=0.42, spec=0.6)
    m["body_d"] = mat("wdmu2_body_d", PLAYER_UNDER, rough=0.5)   # 戸（車体の 2 段下）
    m["grey"] = mat("wdmu2_grey", (0.42, 0.43, 0.42), rough=0.5, spec=0.5, noise=(3.0, 0.04))   # 2 色目（裾の帯）
    m["roof"] = roof_mat("wdmu2_roof", seams=SEAMS, soot=(SOOT,))
    m["vent"] = mat("wdmu2_vent", VENT, rough=0.6, spec=0.3)     # 通風器
    m["slot"] = mat("wdmu2_slot", SLOT, rough=0.7)                # 排気筒
    m["cream"] = mat("wdmu2_cream", (0.80, 0.70, 0.46), rough=0.45, spec=0.5)               # 窓の縁と柱
    m["glass"] = mat("wdmu2_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("wdmu2_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["beam"] = mat("wdmu2_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))
    m["steel"] = mat("wdmu2_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["lamp"] = mat("wdmu2_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)                # 前照灯（淡い面。光る方は lit）
    m["plate"] = mat("wdmu2_plate", (0.26, 0.26, 0.25), rough=0.45, metal=0.5)             # 数字板（暗い銀）
    m["frame"] = mat("wdmu2_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("wdmu2_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["engine"] = mat("wdmu2_engine", (0.035, 0.035, 0.04), rough=0.6, noise=(4.0, 0.08))
    m["tank"] = mat("wdmu2_tank", (0.09, 0.09, 0.095), rough=0.5, metal=0.3)
    return m


def lit(m):
    """夜に灯る窓と灯（tools/lights.py。#963）。元の材質も残し、光らせる部品だけに window・*_lit を使う。
    尾灯は元の形に無かったので、光る面だけを後ろの端に足す。"""
    tail = mat("wdmu2_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)
    return dict(m, window=light_mat(m["glass"], "window"), lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(tail, "tail"))


def roof_profile(n=32):
    """車体の断面（y, z）。左の下 → 左の側面 → 丸い屋根 → 右の側面 → 右の下。"""
    zr = H - ROOF_RISE
    pts = [(-BW, ZB)]
    for i in range(n + 1):
        t = math.pi * (1 - i / n)   # 左（π）から右（0）へ
        c, s = math.cos(t), math.sin(t)
        pts.append((BW * math.copysign(abs(c) ** (2 / ROOF_P), c), zr + ROOF_RISE * abs(s) ** (2 / ROOF_P)))
    pts.append((BW, ZB))
    return pts


def shell(name, x0, x1, m_side, m_roof, parent):
    """断面 roof_profile を x0..x1 に押し出した車体（端は平らな面）。屋根の弧の面は m_roof、側面・端・底は m_side。"""
    prof = roof_profile()
    n = len(prof)
    verts = [G(x, y, z) for x in (x0, x1) for (y, z) in prof]
    faces, kinds = [], []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
        roof = 1 <= i < n - 2 and prof[i][1] > H - ROOF_RISE - 1e-6 and prof[j][1] > H - ROOF_RISE - 1e-6
        kinds.append(1 if roof else 0)
    faces.append(tuple(range(n)))
    kinds.append(0)
    faces.append(tuple(range(2 * n - 1, n - 1, -1)))
    kinds.append(0)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for poly, k in zip(me.polygons, kinds):
        poly.material_index = k
        poly.use_smooth = k == 1
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m_side)
    o.data.materials.append(m_roof)
    md = o.modifiers.new("b", "BEVEL")   # 端の縁だけを少し丸める
    md.width = 0.05
    md.segments = 2
    md.limit_method = "ANGLE"
    o.parent = parent
    return o


def _end(P, m, sgn):
    """運転室の前面（sgn = +1 が前の端、−1 が後ろの端。前後同形）。標準軌の前面の高さを KZ 倍。面から 0.03m までしか出さない。"""
    face = -XE if sgn > 0 else -L + XE
    tag = "f" if sgn > 0 else "r"

    def xr(a, b):
        return (face + a, face + b) if sgn > 0 else (face - b, face - a)

    # 前面窓 2 枚（暗い枠 + ガラス）。間の柱は車体の色
    for sy in (-1, 1):
        xa, xb = xr(-0.02, 0.02)
        box(f"ws{tag}{sy}", xa, xb, sy * 0.62 - 0.5, sy * 0.62 + 0.5, 2.02 * KZ, 2.94 * KZ, m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(-0.01, 0.03)
        box(f"wsg{tag}{sy}", xa, xb, sy * 0.62 - 0.44, sy * 0.62 + 0.44, 2.07 * KZ, 2.89 * KZ, m["glass"], parent=P)
    # 前照灯 2 つ（暗い囲い + 淡い面。前の端だけ夜の灯り。#963）と、間の数字板
    for sy in (-1, 1):
        xa, xb = xr(-0.02, 0.02)
        box(f"hlh{tag}{sy}", xa, xb, sy * 0.86 - 0.25, sy * 0.86 + 0.25, 1.5 * KZ, 1.88 * KZ, m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(0.0, 0.03)
        box(f"hl{tag}{sy}", xa, xb, sy * 0.86 - 0.16, sy * 0.86 + 0.16, 1.57 * KZ, 1.81 * KZ, m["lamp_lit"] if sgn > 0 else m["lamp"], bevel=0.03, parent=P)
        if sgn < 0:   # 尾灯 2 つ（裾の淡い灰の帯の左右。後ろの端だけ。約 2px 角。#963）
            xa, xb = xr(-0.01, 0.03)
            box(f"tl{tag}{sy}", xa, xb, sy * 0.92 - 0.13, sy * 0.92 + 0.13, 1.1 * KZ, 1.36 * KZ, m["tail_lit"], parent=P)
    xa, xb = xr(-0.02, 0.03)
    box(f"np{tag}", xa, xb, -0.3, 0.3, 1.52 * KZ, 1.86 * KZ, m["plate"], parent=P)
    # 緩衝梁（暗い灰）と連結器の頭（梁より 0.02m だけ前）
    xa, xb = xr(-0.3, XE - 0.03)
    box(f"beam{tag}", xa, xb, -HW + 0.05, HW - 0.05, 0.8 * KZ, 0.98 * KZ, m["beam"], bevel=0.04, parent=P)
    xa, xb = xr(XE - 0.09, XE - 0.01)
    box(f"cph{tag}", xa, xb, -0.28, 0.28, 0.82 * KZ, 0.98 * KZ, m["dark"], bevel=0.01, parent=P)


def _side(P, m, s):
    """側面 s（+1 = 右、−1 = 左）の窓・戸。前後対称に置く（前後同形）。面からの出は標準軌と同じ 0.012〜0.024m。"""
    e = BW
    ends = (lambda a, b: (a, b), lambda a, b: (-L - b, -L - a))   # 前の端の側の x の範囲を、後ろの端の側へ写す
    for fx in ends:
        # 客室の戸（少し暗い面。裾の帯の下端まで）と戸の窓
        x0, x1 = fx(DOOR[1], DOOR[0])
        ya, yb = side_y(s, e, 0.0, 0.012)
        box(f"dr{s}{x0}", x0, x1, ya, yb, BAND[0] + 0.02, TOP, m["body_d"], parent=P)
        x0, x1 = fx(DOOR[1] + 0.2 * KZ, DOOR[0] - 0.2 * KZ)
        ya, yb = side_y(s, e, 0.0, 0.024)
        box(f"drw{s}{x0}", x0, x1, ya, yb, WIN[0] + 0.1 * KZ, WIN[1], m["glass"], parent=P)
        # 運転室の側窓と運転室の戸（小窓つき）
        x0, x1 = fx(-1.0 * KZ, -0.4 * KZ)
        ya, yb = side_y(s, e, 0.0, 0.012)
        box(f"cwf{s}{x0}", x0 - 0.08, x1 + 0.08, ya, yb, CREAM[0], CREAM[1], m["cream"], parent=P)
        ya, yb = side_y(s, e, 0.0, 0.024)
        box(f"cw{s}{x0}", x0, x1, ya, yb, WIN[0], WIN[1], m["glass"], parent=P)
        x0, x1 = fx(-1.7 * KZ, -1.12 * KZ)
        ya, yb = side_y(s, e, 0.0, 0.012)
        box(f"cd{s}{x0}", x0, x1, ya, yb, BAND[1] + 0.02, TOP, m["body_d"], parent=P)
        x0, x1 = fx(-1.6 * KZ, -1.22 * KZ)
        ya, yb = side_y(s, e, 0.0, 0.024)
        box(f"cdw{s}{x0}", x0, x1, ya, yb, WIN[0] + 0.1 * KZ, WIN[1], m["glass"], parent=P)
    # 客室の窓の列: クリームの帯の箱を 1 枚置き、その前にガラスを並べる（柱と上下の縁がクリームになる）
    x_hi, x_lo = WIN_ROW
    ya, yb = side_y(s, e, 0.0, 0.012)
    box(f"cream{s}", x_lo, x_hi, ya, yb, CREAM[0], CREAM[1], m["cream"], parent=P)
    pitch = (x_hi - x_lo - PILLAR) / N_WIN
    for k in range(N_WIN):
        x1 = x_hi - PILLAR - k * pitch
        x0 = x1 - (pitch - PILLAR)
        ya, yb = side_y(s, e, 0.0, 0.024)
        box(f"w{s}{k}", x0, x1, ya, yb, LIT[0], LIT[1], m["window"], parent=P)   # 夜に灯る（上の端だけ元のガラス。#963）
        ya, yb = side_y(s, e, -0.01, 0.024)   # 内の面はクリームの帯（0.0）とずらす（同じ平面で重ねない）
        box(f"we{s}{k}", x0, x1, ya, yb, LIT[1], WIN[1], m["glass"], parent=P)


def _bogies(P, m):
    """2 軸ボギー台車 2 つ（標準軌と同じ作り。高さと軸距は KZ、横は台車の幅の比 KB で拡げる）。軸箱の下端は標準軌と同じ 0.10m。"""
    bh = BOGIE_WIDTH_M / 2
    for s in (-1, 1):
        for bx in BOGIE_X:
            yb0, yb1 = side_y(s, bh, -0.16 * KB, 0.0)
            box(f"sf{s}{bx}", bx - HALF_WB - 0.4 * KZ, bx + HALF_WB + 0.4 * KZ, yb0, yb1, 0.42 * KZ, 0.74 * KZ, m["bogie"], bevel=0.05, parent=P)
            yb0, yb1 = side_y(s, bh, -0.12 * KB, 0.02)
            box(f"sp{s}{bx}", bx - 0.32 * KZ, bx + 0.32 * KZ, yb0, yb1, 0.38 * KZ, 0.86 * KZ, m["bogie"], bevel=0.04, parent=P)
            for k in (-HALF_WB, HALF_WB):
                yb0, yb1 = side_y(s, bh, -0.1 * KB, 0.02)
                box(f"ab{s}{bx}{k}", bx + k - 0.2 * KZ, bx + k + 0.2 * KZ, yb0, yb1, 0.1, 0.6 * KZ, m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{bx}{k}", bx + k, s * 0.76 * KB, WHEEL_R, WHEEL_R, 0.13 * KB, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{bx}{k}", bx + k, s * 0.84 * KB, WHEEL_R, 0.24 * KZ, 0.04, "y", m["dark"], verts=16, parent=P)


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("wdmu2", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = lit(materials())

    # 台枠・車体（丸い屋根の 1 つの形）・裾の淡い灰の帯（車体を 1 周巻く箱。面から 0.02m だけ出す）
    box("frame", -L + 0.25, -0.25, -HW + 0.15, HW - 0.15, 0.86 * KZ, ZB + 0.02, m["frame"], parent=P)
    shell("body", -XE, -L + XE, m["body"], m["roof"], P)
    box("band", -L + XE - 0.02, -XE + 0.02, -BW - 0.02, BW + 0.02, BAND[0], BAND[1], m["grey"], bevel=0.02, parent=P)

    # 屋根の丸い通風器の列と、真ん中の排気筒（継ぎ目と煤は材質）
    for i, vx in enumerate(VENTS):
        disc(P, L, f"vb{i}", vx, 0.42 * KZ, H - 0.04, H + 0.2 * KZ, m["vent"])
    box("exh", MID - 0.42 * KZ, MID + 0.42 * KZ, -0.3, 0.3, H - 0.04, H + 0.2 * KZ, m["slot"], bevel=0.04, parent=P)

    # 床下: 機関（暗い箱）・放熱器と燃料タンク・空気だめ（横置きの円柱）。台車の間の中ほどに置き、手前の面を台車の幅の近くまで出す
    mid = -L / 2
    box("engine", mid - 1.8, mid + 1.8, -1.08 * KB, 1.08 * KB, 0.22 * KZ, 0.86 * KZ, m["engine"], bevel=0.06, parent=P)
    box("radiator", mid + 2.3, mid + 3.5, -1.05 * KB, 1.05 * KB, 0.3 * KZ, 0.86 * KZ, m["frame"], bevel=0.04, parent=P)
    cyl("fuel", mid - 4.1, 0.78 * KB, 0.52 * KZ, 0.3 * KZ, 2.2, "x", m["tank"], verts=20, parent=P)
    cyl("air", mid - 4.1, -0.86 * KB, 0.5 * KZ, 0.22 * KZ, 2.0, "x", m["tank"], verts=16, parent=P)

    for s in (-1, 1):
        _side(P, m, s)
    _end(P, m, 1)
    _end(P, m, -1)
    _bogies(P, m)
    gap.trim_ends(P, L)
    litwin.align(P, edge=False)   # 光る面を画素の境にそろえ、隣の窓との間を夜も 1px 空ける（#963）
    player_paint(P, {m["body"]: 0, m["body_d"]: PLAYER_DOOR_SHIFT}, end_cap=(H - ROOF_RISE - PLAYER_END_CAP_M, m["roof"]))
    return P
