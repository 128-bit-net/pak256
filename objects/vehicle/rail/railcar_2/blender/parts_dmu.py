"""気動車の世代 2（pak256_railcar_2）と付随車の世代 2（pak256_railcar_trailer_2）が共有する車体の部品（#713）。MIT License。

1953 年ごろの全金属の 2 軸ボギーの気動車（前面が平らな 2 枚窓の湘南形）。気動車と付随車は同じ車体・色・窓と戸の割りで、
違いは両端（運転室か、貫通幕の面か）と床下（機関と燃料タンクか、小さな水タンクか）だけ。屋根・連結面の高さ・外接枠がそろうよう、
形は全部この `build_car` で作り、2 つのモデル（railcar_2.py・railcar_trailer_2.py）は大きさの定数と呼び出しだけを持つ。

- 色: 車体の側面と前面は会社の色1（#816。段は面の向きで前 5・側 4・後ろ 3、戸・貫通幕の面は 2 段下。common.player_paint）。屋根と裾の帯は淡い灰（帯は会社の色にしない）。
  窓の列はクリームの帯の箱の前にガラスを並べ、柱と窓の上下の縁をクリームにする。連結のすき間（#816）: 車体を前後で gap.GAP_TRIM_M ずつ短く描く（gap.trim_ends。L は変えない）。
- 車体は、丸い肩の屋根（超楕円の断面）を長手に押し出した 1 つの形（屋根と側面の継ぎ目が出ない。端は平ら）。
  長手の肩だけを丸め、端の角は丸めない（外接枠の上端は、奥の端の屋根の角で決まる。tools/test_vehicle_rail.py の check_sheet）。
- 夜の灯り（#963。docs/player-color.md「夜と灯りの色」）: 客室の側窓（付随車は端の窓も。上の端の WIN_EDGE は元のガラス）と、気動車の前の端の前照灯・
  後ろの端の尾灯だけを光らせる。前面・運転室の側窓・戸の窓・貫通幕の小窓は光らせない。
- 床より下の物は、世代 1 の PIL の台車の箱（前から 1.5 単位・長さ − 3 単位・台車の幅）の中に置く（diesel_loco_2.py と同じ作法）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import math

import bmesh
import bpy
import gap
import litwin
from common import G, PLAYER_UNDER, box, cyl, light_mat, mat, mul, pivot, player_paint, scalar_to_color
from vehicle_parts import side_y

import vehicles as V

PLAYER_DOOR_SHIFT = -2   # 戸・貫通幕の面の会社の色の段（車体の段からのずらし。docs/player-color.md の決定）
PLAYER_END_CAP_M = 0.15  # 妻・前面の、肩から下のこの幅を会社の色にせず灰にする（連結の継ぎ目で、すき間から会社の色の点線がのぞかないように。#814）

# 大きさ（世代 1 の気動車・付随車と同じ。draw_trains.py の既定の値。各モデルにも同じ値を書く）
REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
HEIGHT_M = 3.6
FLOOR_M = 0.9
BOGIE_WIDTH_M = 2.2

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 19.8m（連結のすき間を出さない長さ）
HW = WIDTH_M / 2
H = HEIGHT_M
XE = 0.04              # 車体の端（前面・連結面）の、車両の端から内側への距離。0.1m では真横の向き（sw・ne）で端の列が半分だけ覆われ、
                       # 端の面の丸めが淡い桃色の 1px の縦の筋になった（0.2m の diesel_loco_2 は上端の余裕が足りない）
BW = HW - 0.01         # 車体の側面の y
ZB = 0.98              # 車体の下端
ROOF_RISE = 0.35       # 屋根の肩から頂までの高さ（肩 = 側面の上端 3.25m）
ROOF_P = 10            # 屋根の断面の超楕円の次数（大きいほど肩が角ばる）。5（肩 0.38m）では外接の上端が約 1.4px 下がり、
                       # sw の縦が足りず高さの検査（test_screen_size_is_twice_the_reference。目標 24 ±2）で 21 になった
BAND = (1.0, 1.42)     # 裾の淡い灰の帯（0.42m。約 3px。diesel_loco_2 と同じ）
WIN = (1.95, 2.78)     # 側窓のガラスの下端・上端（0.83m。上下に車体の色が約 2.5px ずつ残る）
WIN_EDGE = 0.12        # 光る窓の上の端に残す、元のガラスの高さ（絵で約 1px。昼に灰色一色で平らに見えないように。#963）
CREAM = (1.8, 2.9)     # 窓の列の後ろのクリームの帯（ガラスの下 0.15m・上 0.12m がクリームの縁になる）
DOOR = (-2.0, -3.05)   # 客室の戸（前の端の側。後ろの端の側は前後対称）
WIN_ROW = (-3.4, -L + 3.4)   # 客室の窓の列（戸と戸の間）
N_WIN = 12             # 客室の窓の数（片側）
PILLAR = 0.3           # 窓の柱の幅（クリーム。斜めの向きで約 1.5px）
BOGIE_FRONT = -1.5 * V.M_PER_UNIT
WHEEL_R = 0.43
HALF_WB = 1.05         # 2 軸台車の軸距の半分（軸距 2.1m）
# 前の台車の前の軸が台車の箱の前の端から 0.1m 内側に来るよう置く。後ろは前後対称
BOGIE_X = (BOGIE_FRONT - 0.1 - HALF_WB, -L - (BOGIE_FRONT - 0.1 - HALF_WB))
PLAN = "A"             # 屋根の案（#1029 の見本）。"A" = 丸い通風器の列 + 継ぎ目 + 排気筒と煤、"B" = 冷房と放熱器の箱の並び + 点検の蓋
MID = -L / 2
ROOF = (0.253, 0.250, 0.243)   # 屋根の灰。空の青みを打ち消し、描いた色が R・G・B とも 8 段の真ん中（140 前後）に来る値（まだらが出ない）
# 案 A: 通風器は真ん中から 2.5m おき（真ん中は、気動車は排気筒、付随車は通風器）。継ぎ目はその間
A_VENTS = tuple(MID + k * 2.5 for k in (-3, -2, -1, 1, 2, 3))
A_SEAMS = tuple(MID + k * 2.5 for k in (-2.5, -1.5, -0.5, 0.5, 1.5, 2.5))
# 案 B: 分散式の冷房の箱 4 つ（真ん中は、気動車は放熱器、付随車は同じ冷房の箱）。蓋はその間
B_BOXES = tuple(MID + k * 3.5 for k in (-2, -1, 1, 2))
B_LIDS = tuple(MID + k * 3.5 for k in (-1.5, 1.5))


def hold(x0, x1):
    """gap.trim_ends が前後の半分の部品を寄せる分を先に戻した x の範囲（描いた絵で x0..x1 に来る。並びの間隔を真ん中で詰めない）。"""
    x0, x1 = min(x0, x1), max(x0, x1)
    d = gap.GAP_TRIM_M if x0 >= -L / 2 else -gap.GAP_TRIM_M if x1 <= -L / 2 else 0.0
    return x0 + d, x1 + d


def roof_marks(seams=(), soot=(), origin=0.0, seam_k=0.72, half=0.14):
    """屋根の材質の模様（mat の base_node に渡す）。屋根の面に塗るので、肩の丸みに沿い、縁で途切れない。
    seams: 継ぎ目の x（幅 half × 2。真横で約 2px、正面で約 1px）。soot: 煤 (x, 前後の半径, 左右の半径, 真ん中の濃さ)。origin は物の原点の x。"""
    def paint(color):
        def node(N, L_, tc, sep):
            def calc(op, a, b):
                n = N.new("ShaderNodeMath")
                n.operation = op
                for i, v in enumerate((a, b)):
                    if isinstance(v, (int, float)):
                        n.inputs[i].default_value = v
                    else:
                        L_.new(v, n.inputs[i])
                return n.outputs[0]

            x, y = calc("ADD", sep.outputs["X"], origin), sep.outputs["Y"]
            k = calc("ADD", 1.0, 0.0)
            for c in seams:
                on = calc("LESS_THAN", calc("ABSOLUTE", calc("SUBTRACT", x, c), 0.0), half)
                k = calc("MULTIPLY", k, calc("SUBTRACT", 1.0, calc("MULTIPLY", on, 1 - seam_k)))
            for c, rx, ry, dark in soot:   # 楕円の中心からなだらかに薄くなる 1 つの汚れ（むらや筋にしない）
                u, v = calc("DIVIDE", calc("SUBTRACT", x, c), rx), calc("DIVIDE", y, ry)
                r2 = calc("ADD", calc("MULTIPLY", u, u), calc("MULTIPLY", v, v))
                fade = calc("MAXIMUM", calc("SUBTRACT", 1.0, r2), 0.0)
                k = calc("MULTIPLY", k, calc("SUBTRACT", 1.0, calc("MULTIPLY", fade, dark)))
            rgb = N.new("ShaderNodeRGB")
            rgb.outputs[0].default_value = (*color, 1)
            return mul(N, L_, rgb.outputs[0], scalar_to_color(N, L_, k))
        return node
    return paint


def materials(cab):
    m = {}
    # 車体・戸は会社の色1 の面（build_car の終わりの player_paint で面の向きごとの段に替える。#816）。ここの色は下に描く灰
    m["body"] = mat("dmu2_body", PLAYER_UNDER, rough=0.42, spec=0.6)
    m["body_d"] = mat("dmu2_body_d", PLAYER_UNDER, rough=0.5)   # 戸・貫通幕の面（車体の 2 段下）
    m["grey"] = mat("dmu2_grey", (0.42, 0.43, 0.42), rough=0.5, spec=0.5, noise=(3.0, 0.04))   # 2 色目（屋根・裾の帯）
    marks = roof_marks(A_SEAMS, ((MID, 3.0, 1.25, 0.5),) if cab else ()) if PLAN == "A" else roof_marks(())
    m["roof"] = mat("dmu2_roof", ROOF, rough=0.7, spec=0.3, base_node=marks(ROOF))
    m["vent"] = mat("dmu2_vent", (0.40, 0.39, 0.383) if PLAN == "A" else (0.35, 0.341, 0.336), rough=0.6, spec=0.3)     # 通風器・冷房の箱（屋根より明るい灰。広い箱は控えめに）
    m["lid"] = mat("dmu2_lid", (0.31, 0.306, 0.298), rough=0.65, spec=0.3)     # 点検の蓋・放熱器の箱（屋根より少し明るい）
    m["rim"] = mat("dmu2_rim", (0.13, 0.129, 0.125), rough=0.7, spec=0.3)      # 点検の蓋の縁（暗い灰。約 1px）
    m["grid"] = mat("dmu2_grid", (0.10, 0.099, 0.097), rough=0.7, spec=0.3)    # 冷房の箱の送風口（黒くしない。並ぶと点の列に見える）
    m["slot"] = mat("dmu2_slot", (0.05, 0.05, 0.055), rough=0.7)                # 送風口・ファン・蓋の縁
    m["cream"] = mat("dmu2_cream", (0.80, 0.70, 0.46), rough=0.45, spec=0.5)               # 窓の縁と柱
    m["glass"] = mat("dmu2_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("dmu2_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["beam"] = mat("dmu2_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))
    m["steel"] = mat("dmu2_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["lamp"] = mat("dmu2_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)                # 前照灯（淡い面。光る方は lit）
    m["plate"] = mat("dmu2_plate", (0.26, 0.26, 0.25), rough=0.45, metal=0.5)             # 数字板（暗い銀）
    m["frame"] = mat("dmu2_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("dmu2_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["engine"] = mat("dmu2_engine", (0.035, 0.035, 0.04), rough=0.6, noise=(4.0, 0.08))
    m["tank"] = mat("dmu2_tank", (0.09, 0.09, 0.095), rough=0.5, metal=0.3)
    return m


def lit(m):
    """夜に灯る窓と灯（tools/lights.py。#963）。元の材質も残し、光らせる部品だけに window・*_lit を使う。
    尾灯は元の形に無かったので、光る面だけを後ろの端に足す。"""
    tail = mat("dmu2_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)
    return dict(m, window=light_mat(m["glass"], "window"), lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(tail, "tail"))


def roof_profile(n=32):
    """車体の断面（y, z）。左の下 → 左の側面 → 丸い屋根 → 右の側面 → 右の下。屋根の点かどうかも返す。"""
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
        # 弧の上の区間（両端の点が肩より上）だけが屋根。側面の縦の区間と底は車体の色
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
    md = o.modifiers.new("b", "BEVEL")   # 端の縁だけを少し丸める（断面の弧の折れは角度が小さいので丸まらない）
    md.width = 0.05
    md.segments = 2
    md.limit_method = "ANGLE"
    o.parent = parent
    return o


def _end(P, m, sgn, cab):
    """車体の端の面（sgn = +1 が前の端、−1 が後ろの端）の飾り。面から 0.03m までしか出さない（真横の向きで端に縦の筋を出さない）。"""
    face = -XE if sgn > 0 else -L + XE
    tag = "f" if sgn > 0 else "r"

    def xr(a, b):
        return (face + a, face + b) if sgn > 0 else (face - b, face - a)

    if cab:
        # 前面窓 2 枚（暗い枠 + ガラス）。間の柱は車体の色
        for sy in (-1, 1):
            xa, xb = xr(-0.02, 0.02)
            box(f"ws{tag}{sy}", xa, xb, sy * 0.62 - 0.5, sy * 0.62 + 0.5, 2.02, 2.94, m["dark"], bevel=0.03, parent=P)
            xa, xb = xr(-0.01, 0.03)
            box(f"wsg{tag}{sy}", xa, xb, sy * 0.62 - 0.44, sy * 0.62 + 0.44, 2.07, 2.89, m["glass"], parent=P)
        # 前照灯 2 つ（暗い囲い + 淡い面。前の端だけ夜の灯り。#963）と、間の数字板
        for sy in (-1, 1):
            xa, xb = xr(-0.02, 0.02)
            box(f"hlh{tag}{sy}", xa, xb, sy * 0.86 - 0.25, sy * 0.86 + 0.25, 1.5, 1.88, m["dark"], bevel=0.03, parent=P)
            xa, xb = xr(0.0, 0.03)
            box(f"hl{tag}{sy}", xa, xb, sy * 0.86 - 0.16, sy * 0.86 + 0.16, 1.57, 1.81, m["lamp_lit"] if sgn > 0 else m["lamp"], bevel=0.03, parent=P)
            if sgn < 0:   # 尾灯 2 つ（裾の淡い灰の帯の左右。後ろの端だけ。約 2px 角。#963）
                xa, xb = xr(-0.01, 0.03)
                box(f"tl{tag}{sy}", xa, xb, sy * 0.92 - 0.13, sy * 0.92 + 0.13, 1.1, 1.36, m["tail_lit"], parent=P)
        xa, xb = xr(-0.02, 0.03)
        box(f"np{tag}", xa, xb, -0.3, 0.3, 1.52, 1.86, m["plate"], parent=P)
    else:
        # 貫通幕の面: 暗い枠（幌と手すりの枠）の中に、少し暗い（会社の色の 2 段下）平らな面と小窓
        xa, xb = xr(-0.02, 0.025)
        box(f"gw{tag}", xa, xb, -0.55, 0.55, 1.08, 3.0, m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(0.0, 0.03)
        box(f"gp{tag}", xa, xb, -0.4, 0.4, 1.2, 2.88, m["body_d"], parent=P)
        xa, xb = xr(0.0, 0.035)
        box(f"gpw{tag}", xa, xb, -0.25, 0.25, 2.1, 2.7, m["glass"], parent=P)
    # 緩衝梁（暗い灰）と連結器の頭（梁より 0.02m だけ前）。世代 1 と同じ作り
    xa, xb = xr(-0.3, XE - 0.03)
    box(f"beam{tag}", xa, xb, -HW + 0.05, HW - 0.05, 0.8, 0.98, m["beam"], bevel=0.04, parent=P)
    xa, xb = xr(XE - 0.09, XE - 0.01)
    box(f"cph{tag}", xa, xb, -0.28, 0.28, 0.82, 0.98, m["dark"], bevel=0.01, parent=P)


def _side(P, m, s, cab):
    """側面 s（+1 = 右、−1 = 左）の窓・戸。前後対称に置く（前後同形）。
    面からの出は 0.012〜0.024m（幅の拡大込みで 0.25px 以下）。0.035〜0.05m 出すと、真正面の向き（se・nw）で側面が真横になり、
    出た帯とガラスだけが屋根の両脇に 1px の縦の筋として残った"""
    e = BW

    def cabin(tag, x0, x1):   # 客室の窓（夜に灯る。上の端だけ元のガラス。#963）
        ya, yb = side_y(s, e, 0.0, 0.024)
        box(f"{tag}", x0, x1, ya, yb, WIN[0], WIN[1] - WIN_EDGE, m["window"], parent=P)
        box(f"{tag}e", x0, x1, ya, yb, WIN[1] - WIN_EDGE, WIN[1], m["glass"], parent=P)

    ends = ((1, lambda a, b: (a, b)), (-1, lambda a, b: (-L - b, -L - a)))   # 前の端の側の x の範囲を、後ろの端の側へ写す
    for _, fx in ends:
        # 客室の戸（少し暗い面。裾の帯の下端まで）と戸の窓
        x0, x1 = fx(DOOR[1], DOOR[0])
        ya, yb = side_y(s, e, 0.0, 0.012)
        box(f"dr{s}{x0}", x0, x1, ya, yb, BAND[0] + 0.02, 2.96, m["body_d"], parent=P)
        x0, x1 = fx(DOOR[1] + 0.2, DOOR[0] - 0.2)
        ya, yb = side_y(s, e, 0.0, 0.024)
        box(f"drw{s}{x0}", x0, x1, ya, yb, WIN[0] + 0.1, WIN[1], m["glass"], parent=P)
        if cab:
            # 運転室の側窓と運転室の戸（小窓つき）
            x0, x1 = fx(-1.0, -0.4)
            ya, yb = side_y(s, e, 0.0, 0.012)
            box(f"cwf{s}{x0}", x0 - 0.08, x1 + 0.08, ya, yb, CREAM[0], CREAM[1], m["cream"], parent=P)
            ya, yb = side_y(s, e, 0.0, 0.024)
            box(f"cw{s}{x0}", x0, x1, ya, yb, WIN[0], WIN[1], m["glass"], parent=P)
            x0, x1 = fx(-1.7, -1.12)
            ya, yb = side_y(s, e, 0.0, 0.012)
            box(f"cd{s}{x0}", x0, x1, ya, yb, BAND[1] + 0.02, 2.96, m["body_d"], parent=P)
            x0, x1 = fx(-1.6, -1.22)
            ya, yb = side_y(s, e, 0.0, 0.024)
            box(f"cdw{s}{x0}", x0, x1, ya, yb, WIN[0] + 0.1, WIN[1], m["glass"], parent=P)
        else:
            # 運転室の無い端: 客室の窓 1 枚（窓の列と同じ作り）
            x0, x1 = fx(-1.75, -0.5)
            ya, yb = side_y(s, e, 0.0, 0.012)
            box(f"ewf{s}{x0}", x0 - 0.15, x1 + 0.15, ya, yb, CREAM[0], CREAM[1], m["cream"], parent=P)
            cabin(f"ew{s}{x0}", x0, x1)
    # 客室の窓の列: クリームの帯の箱を 1 枚置き、その前にガラスを並べる（柱と上下の縁がクリームになる。同じ面で重ねない）
    x_hi, x_lo = WIN_ROW
    ya, yb = side_y(s, e, 0.0, 0.012)
    box(f"cream{s}", x_lo, x_hi, ya, yb, CREAM[0], CREAM[1], m["cream"], parent=P)
    pitch = (x_hi - x_lo - PILLAR) / N_WIN
    for k in range(N_WIN):
        x1 = x_hi - PILLAR - k * pitch
        x0 = x1 - (pitch - PILLAR)
        cabin(f"w{s}{k}", x0, x1)


def _bogies(P, m):
    """2 軸ボギー台車 2 つ: 灰の側枠・軸箱・ばね、車輪（鋼の輪 + 暗いハブ）。側枠は台車の幅（BOGIE_WIDTH_M）の中。"""
    bh = BOGIE_WIDTH_M / 2
    for s in (-1, 1):
        for bx in BOGIE_X:
            yb0, yb1 = side_y(s, bh, -0.16, 0.0)
            box(f"sf{s}{bx}", bx - HALF_WB - 0.4, bx + HALF_WB + 0.4, yb0, yb1, 0.42, 0.74, m["bogie"], bevel=0.05, parent=P)
            yb0, yb1 = side_y(s, bh, -0.12, 0.02)
            box(f"sp{s}{bx}", bx - 0.32, bx + 0.32, yb0, yb1, 0.38, 0.86, m["bogie"], bevel=0.04, parent=P)
            for k in (-HALF_WB, HALF_WB):
                yb0, yb1 = side_y(s, bh, -0.1, 0.02)
                box(f"ab{s}{bx}{k}", bx + k - 0.2, bx + k + 0.2, yb0, yb1, 0.1, 0.6, m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{bx}{k}", bx + k, s * 0.76, WHEEL_R, WHEEL_R, 0.13, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{bx}{k}", bx + k, s * 0.84, WHEEL_R, 0.24, 0.04, "y", m["dark"], verts=16, parent=P)


def _disc(name, x, r, z0, z1, m, P):
    """屋根の上の丸い物。親の幅の拡大（RAIL_WIDTH_SCALE）を戻して、上から見て円にする。"""
    xa, xb = hold(x - r, x + r)
    o = cyl(name, (xa + xb) / 2, 0, (z0 + z1) / 2, r, z1 - z0, "z", m, verts=24, parent=P)
    o.scale = (1.0, 1 / V.RAIL_WIDTH_SCALE, 1.0)


def _roof_a(P, m, cab):
    """案 A: 丸い通風器の列（継ぎ目と煤は材質の roof_marks）。気動車は真ん中に排気筒、付随車はそこも通風器。"""
    for i, x in enumerate(A_VENTS if cab else A_VENTS + (MID,)):
        _disc(f"vb{i}", x, 0.42, H - 0.04, H + 0.2, m["vent"], P)
    if cab:
        box("exh", MID - 0.42, MID + 0.42, -0.3, 0.3, H - 0.04, H + 0.2, m["slot"], bevel=0.04, parent=P)


def _roof_b(P, m, cab):
    """案 B: 冷房の箱の並びと点検の蓋。気動車は真ん中に、長い格子の放熱器の箱と、その両脇の排気筒。"""
    for i, x in enumerate(B_BOXES if cab else B_BOXES + (MID,)):
        xa, xb = hold(x - 0.95, x + 0.95)
        box(f"ac{i}", xa, xb, -0.7, 0.7, H - 0.04, H + 0.17, m["vent"], bevel=0.07, parent=P)
        box(f"acs{i}", xa + 0.45, xb - 0.45, -0.36, 0.36, H + 0.1, H + 0.18, m["grid"], parent=P)
    for i, x in enumerate(B_LIDS if cab else B_LIDS + (MID - 1.75, MID + 1.75)):
        xa, xb = hold(x - 0.5, x + 0.5)
        box(f"lidr{i}", xa, xb, -0.56, 0.56, H - 0.04, H + 0.03, m["rim"], parent=P)
        box(f"lid{i}", xa + 0.16, xb - 0.16, -0.4, 0.4, H, H + 0.06, m["lid"], parent=P)
    if cab:
        box("rad", MID - 1.42, MID + 1.42, -0.75, 0.75, H - 0.04, H + 0.17, m["lid"], bevel=0.05, parent=P)
        box("radg", MID - 1.0, MID + 1.0, -0.42, 0.42, H + 0.1, H + 0.18, m["slot"], parent=P)   # 丸いファン 2 つにすると、排気筒と並んで縮小で点の列に見えた
        for i, x in enumerate((MID - 2.0, MID + 2.0)):
            xa, xb = hold(x - 0.2, x + 0.2)
            box(f"exh{i}", xa, xb, -0.22, 0.22, H - 0.04, H + 0.2, m["grid"], parent=P)


def build_car(variant, cab):
    """1 方向（variant）の車両を作る。cab=True が気動車（両端に運転室・床下に機関）、False が付随車。"""
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("dmu2", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = lit(materials(cab))

    # 台枠・車体（丸い屋根の 1 つの形）・裾の淡い灰の帯（車体を 1 周巻く箱。面から 0.02m だけ出す）
    box("frame", -L + 0.25, -0.25, -HW + 0.15, HW - 0.15, 0.86, ZB + 0.02, m["frame"], parent=P)
    shell("body", -XE, -L + XE, m["body"], m["roof"], P)
    box("band", -L + XE - 0.02, -XE + 0.02, -BW - 0.02, BW + 0.02, BAND[0], BAND[1], m["grey"], bevel=0.02, parent=P)

    (_roof_a if PLAN == "A" else _roof_b)(P, m, cab)

    # 床下: 気動車は機関（暗い箱）・放熱器と燃料タンク・空気だめ（横置きの円柱）、付随車は水タンクと蓄電池の箱。
    # どちらも台車の間で、手前の面を台車の幅（BOGIE_WIDTH_M）の近くまで出す（内側に寄せると、真横の向きで車体の裾に隠れて見えない）
    if cab:
        box("engine", -11.3, -8.3, -1.08, 1.08, 0.22, 0.86, m["engine"], bevel=0.06, parent=P)
        box("radiator", -7.9, -6.9, -1.05, 1.05, 0.3, 0.86, m["frame"], bevel=0.04, parent=P)
        cyl("fuel", -13.3, 0.78, 0.52, 0.3, 1.8, "x", m["tank"], verts=20, parent=P)
        cyl("air", -13.3, -0.86, 0.5, 0.22, 1.6, "x", m["tank"], verts=16, parent=P)
    else:
        cyl("water", -9.9, 0.78, 0.52, 0.3, 1.8, "x", m["tank"], verts=20, parent=P)
        box("battery", -12.6, -11.2, -1.08, -0.3, 0.26, 0.86, m["engine"], bevel=0.04, parent=P)

    for s in (-1, 1):
        _side(P, m, s, cab)
    _end(P, m, 1, cab)
    _end(P, m, -1, cab)
    _bogies(P, m)
    gap.trim_ends(P, L)
    litwin.align(P, edge=False)   # 光る面を画素の境にそろえる（すき間の分だけ寄せて柱の消えた真ん中の 2 枚も、夜は 1px 空ける。#963）
    player_paint(P, {m["body"]: 0, m["body_d"]: PLAYER_DOOR_SHIFT}, end_cap=(H - ROOF_RISE - PLAYER_END_CAP_M, m["roof"]))
    return P
