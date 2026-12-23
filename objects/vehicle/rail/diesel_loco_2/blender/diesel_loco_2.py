"""ディーゼル機関車の世代 2（pak256_diesel_loco_2。#698。1960 年ごろの本線・入換兼用の電気式ディーゼル機関車）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
世代 1（diesel_loco.py。青の箱形・前後同形・両端に運転室・3 軸台車）と 1 目で分けるため、形を変える:
- 前の端にだけ全幅の運転室。後ろへは幅の細い機関室（ボンネット）を後ろの端まで伸ばし、両脇に全幅の歩み板を出す（前後非対称）。
- 台車は 2 軸 2 つ（B-B）。屋根のファンは機関室の後ろ（放熱器の上）に 2 つ。
- 色は朱 + 淡い灰の 2 色塗り（車体は朱、屋根・機関室の上面と、車体の裾を巻く帯（0.42m。約 3px）は淡い灰）。車体（運転室・機関室。戸・点検扉は 2 段下、放熱器の格子は 1 段下の 1 色）は #818 で会社の色1 になった（旧の朱は置き換わった。common.player_paint）。連結のすき間は gap.trim_ends と、機関室の後ろの端を縮める gap.trim_rear。
夜の灯り（#963。docs/player-color.md「夜と灯りの色」）: 運転室の前面の前照灯と、機関室の後面の尾灯（裾の帯の左右）だけを光らせる。運転室の窓は光らせない（機関室の窓は無い）。
外接枠は世代 1 と同じ決まり（tools/test_vehicle_rail.py の check_sheet。全長 × 全幅 × 床〜屋根の箱の四隅）に合わせる:
- どの向きでも、前後どちらかの端の屋根の角が枠の上端を決めるので、運転室も機関室も高さは H のまま。機関室は幅だけ絞る（片側 HOOD_IN）。
- 枠の左右は床の高さの全幅の歩み板・台枠が決める。床より下の物は世代 1 と同じ台車の箱（前から 1.5 単位・長さ − 3 単位）の中。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import gap
from common import FACE_STEPS, PLAYER_UNDER, box, cyl, keep_color, light_mat, mat, mul, pivot, player_paint, scalar_to_color
from vehicle_parts import side_y

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）。tools/test_blender_art.py が同じ値か見る

# 実物の大きさ（世代 1 と同じ。docs/standards.md の 4 章の「ディーゼル機関車」の行）
REAL_LENGTH_M = 13.2
WIDTH_M = 2.2
HEIGHT_M = 3.5
FLOOR_M = 0.9
BOGIE_WIDTH_M = 1.7   # 外接枠の検査の決まり（draw_trains.py の辞書の bogie_width_m）。この絵の台車の側枠は幅 WIDTH_M の中

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ（連結のすき間を出さない長さ）
HW = WIDTH_M / 2
H = HEIGHT_M
XE = 0.2              # 運転室の前面・機関室の後面の、車両の端から内側への距離（世代 1 と同じ）
DECK = 1.2            # 歩み板の上面
BAND = (DECK, 1.62)   # 車体の裾を巻く淡い灰の帯（0.42m。高さ 1m ≒ 7.1px なので約 3px。art-style.md 1.3 の「1px 未満は誇張」）
CAB_BACK = -3.3       # 運転室の後ろの面（運転室の長さ 3.1m）
HOOD_IN = 0.38        # 機関室の幅を片側で絞る量（枠の上端が s・e で約 1.3px 下がる。0.4 を超えると ±2px を外れる見込み）
HHW = HW - HOOD_IN    # 機関室の幅の半分
BOGIE_FRONT = -1.5 * V.M_PER_UNIT
BOGIE_BACK = BOGIE_FRONT - (V.length_units(REAL_LENGTH_M) - 3) * V.M_PER_UNIT
WHEEL_R = 0.5
HALF_WB = 1.2         # 2 軸台車の軸距の半分（軸距 2.4m）
# 前の台車の前の軸が台車の箱の前の端から 0.1m 内側に来るよう置く。後ろは前後対称
BOGIE_X = (BOGIE_FRONT - 0.1 - HALF_WB, -L - (BOGIE_FRONT - 0.1 - HALF_WB))
FANS = (-10.3, -11.8)   # 機関室の屋根の放熱器のファン（後ろ寄り）
RADIATOR = (-12.75, -9.55)   # 機関室の側面の放熱器の格子（x の範囲）
PLAN = "A"   # 屋根と側面の案（#1029 の見本）。"A" = よろい戸が主役 + ファン・継ぎ目・煤、"B" = 点検の戸と手すり・機器 + 放熱の箱の並びと点検の蓋
ROOF = (0.253, 0.250, 0.243)   # 屋根の灰。空の青みを打ち消し、描いた色が R・G・B とも 8 段の真ん中（140 前後）に来る値（まだらが出ない）。気動車 2 と同じ。裾の帯は淡い灰のまま
EXH_X = -5.8                  # 排気筒の真ん中
A_SEAMS = (-4.3, -7.4, -9.2)  # 案 A の機関室の上面の継ぎ目
A_LOUVRES = ((-3.95, -6.2), (-7.35, -9.25), (-9.6, -12.7))   # 案 A のよろい戸（後ろの 1 つは放熱器）
A_DOOR = (-6.45, -7.1)        # 案 A の点検の戸（よろい戸の間）
SLAT = 3 / (V.PX_PER_M_Z * V.RAIL_HEIGHT_SCALE)   # よろい戸の羽根の間隔 = 3px（明るい 2px・暗い 1px）。2px にすると、斜めの向きで暗い線が段ごとに切れて水玉に見えた
B_DOORS = (-3.95, -9.25, 5)   # 案 B の点検の戸の列（前の端・後ろの端・枚数）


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


def materials():
    m = {}
    m["body"] = mat("loco2_body", PLAYER_UNDER, rough=0.42, spec=0.6)   # 車体は会社の色1 の面（末尾の player_paint で面の向きごとの段に替える。ここの色は下に描く灰。#818）
    m["body_d"] = mat("loco2_body_d", PLAYER_UNDER, rough=0.5)   # 戸・点検扉（会社の色1 の、車体より 2 段下の面。#818）
    m["slat"] = mat("loco2_slat", PLAYER_UNDER, rough=0.5)  # よろい戸の羽根。どの向きの面も同じ段にする（面の向きで段が違うと縦の点々に見えた。#818）
    m["grey"] = mat("loco2_grey", (0.42, 0.43, 0.42), rough=0.5, spec=0.5, noise=(3.0, 0.04))   # 2 色目（屋根・機関室の上面・帯）
    marks = roof_marks(A_SEAMS, ((EXH_X, 2.3, 0.95, 0.5),), origin=(-L + XE + CAB_BACK - 0.01) / 2) if PLAN == "A" else roof_marks()
    m["roof"] = mat("loco2_roof", ROOF, rough=0.7, spec=0.3)                                       # 運転室の屋根
    m["hoodroof"] = mat("loco2_hoodroof", ROOF, rough=0.7, spec=0.3, base_node=marks(ROOF))        # 機関室の上面（継ぎ目と煤つき）
    m["vent"] = mat("loco2_vent", (0.40, 0.39, 0.383) if PLAN == "A" else (0.35, 0.341, 0.336), rough=0.6, spec=0.3)      # 屋根の上の箱・通風器（屋根より明るい灰。広い箱は控えめに）
    m["rim"] = mat("loco2_rim", (0.13, 0.129, 0.125), rough=0.7, spec=0.3)        # 点検の蓋の縁（暗い灰。約 1px）
    m["lid"] = mat("loco2_lid", (0.31, 0.306, 0.298), rough=0.65, spec=0.3)       # 点検の蓋
    m["slot"] = mat("loco2_slot", (0.05, 0.05, 0.055), rough=0.7)                 # 送風口・ファン
    m["slit"] = mat("loco2_slit", PLAYER_UNDER, rough=0.5)                         # よろい戸の羽根のすき間（会社の色1 の段 2。段 1 にすると、1/2 の縮小で濃い市松に見えた。本体は会社の色を平均せず 1 画素を選ぶ）
    m["gap"] = mat("loco2_gap", PLAYER_UNDER, rough=0.5)                           # 戸の合わせ目（会社の色1 の 2 段下）
    m["leaf"] = mat("loco2_leaf", PLAYER_UNDER, rough=0.45, spec=0.5)              # 案 B の戸の板（車体と同じ段）
    m["bar"] = keep_color(mat("loco2_bar", (0.50, 0.51, 0.52), rough=0.5))         # 手すり（淡い灰。会社の色に食われないように）
    m["hrail"] = mat("loco2_hrail", PLAYER_UNDER, rough=0.45)                      # 案 B の通しの手すり（会社の色1 の明るい段。灰にすると、縮小で会社の色に負けて点線になる）
    m["gear"] = mat("loco2_gear", (0.17, 0.172, 0.177), rough=0.6)                # 歩み板の上の箱・床下の機器
    m["deck"] = mat("loco2_deck", (0.10, 0.10, 0.105), rough=0.6, noise=(4.0, 0.06), bump=(60, 0.08))   # 歩み板の上面
    m["glass"] = mat("loco2_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["eave"] = mat("loco2_eave", (0.10, 0.045, 0.03), rough=0.7)   # 屋根の縁の暗い帯（決まった暗い色。会社の色に塗り替えても変わらない。#799）
    m["dark"] = mat("loco2_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["beam"] = mat("loco2_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06))     # 緩衝梁（暗い灰。世代 1 と同じ）
    m["steel"] = mat("loco2_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["rail"] = mat("loco2_rail", (0.55, 0.56, 0.58), rough=0.4, metal=0.8)
    m["lamp"] = mat("loco2_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)                # 前照灯（淡い面。光る方は lit。世代 1 と同じ）
    m["plate"] = mat("loco2_plate", (0.26, 0.26, 0.25), rough=0.45, metal=0.5)             # 数字板（暗い銀）
    m["frame"] = mat("loco2_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("loco2_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1))
    m["tank"] = mat("loco2_tank", (0.05, 0.05, 0.055), rough=0.6)
    m["fanmesh"] = mat("loco2_fanmesh", (0.15, 0.16, 0.17), rough=0.6, metal=0.3, bump=(120, 0.3))
    return m


def lit(m):
    """夜に灯る灯（tools/lights.py。#963）。元の材質も残し、光らせる部品だけに *_lit を使う。
    尾灯は元の形に無かったので、光る面だけを後ろの端に足す。"""
    tail = mat("loco2_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)
    return dict(m, lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(tail, "tail"))


def _front_face(P, m, x_face, sgn, tag, half, windows):
    """端の面（運転室の前面か機関室の後面）の飾り。x_face は面の x、sgn は外の向き（+1 = 前）。half は面の幅の半分。
    飾りは面から 0.03m までしか出さない（真横の向き sw・ne で、端に 1px の縦の筋にならないように。世代 1 と同じ）"""
    def xr(a, b):
        return (x_face + a, x_face + b) if sgn > 0 else (x_face - b, x_face - a)

    if windows:   # 運転室の前面窓 2 枚
        for sy in (-1, 1):
            xa, xb = xr(-0.02, 0.02)   # 前の面はガラス（0.03）より 1cm 内（#799）
            box(f"ws{tag}{sy}", xa, xb, sy * 0.52 - 0.45, sy * 0.52 + 0.45, 2.2, 3.15, m["dark"], bevel=0.03, parent=P)
            xa, xb = xr(-0.01, 0.03)
            box(f"wsg{tag}{sy}", xa, xb, sy * 0.52 - 0.4, sy * 0.52 + 0.4, 2.27, 3.08, m["glass"], parent=P)
    # 前照灯 2 つ（暗い囲い + 淡い面）と数字板
    lx = min(0.72, half - 0.3)
    for sy in (-1, 1):
        xa, xb = xr(-0.02, 0.02)   # 前の面は灯り（0.03）より 1cm 内（同じ平面で近づけない。#799）
        box(f"hlh{tag}{sy}", xa, xb, sy * lx - 0.24, sy * lx + 0.24, 1.68, 2.08, m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(0.0, 0.03)
        box(f"hl{tag}{sy}", xa, xb, sy * lx - 0.15, sy * lx + 0.15, 1.76, 2.0, m["lamp_lit"] if sgn > 0 else m["lamp"], bevel=0.03, parent=P)
        if sgn < 0:   # 尾灯 2 つ（裾の淡い灰の帯の左右。後ろの端だけ。約 2px 角。#963）
            xa, xb = xr(-0.01, 0.03)
            box(f"tl{tag}{sy}", xa, xb, sy * lx - 0.13, sy * lx + 0.13, 1.28, 1.54, m["tail_lit"], parent=P)
    xa, xb = xr(-0.02, 0.03)
    if windows:
        box(f"np{tag}", xa, xb, -0.3, 0.3, 1.7, 2.06, m["plate"], parent=P)
    else:   # 機関室の後面: 数字板は灯りの上
        box(f"np{tag}", xa, xb, -0.3, 0.3, 2.5, 2.86, m["plate"], parent=P)


def _roof_a(P, m):
    """案 A の屋根: 灰の輪のファン 2 つ・排気筒（台つき）・運転室の丸い通風器。継ぎ目と煤は材質の roof_marks。"""
    for i, fx in enumerate(FANS):
        cyl(f"fan{i}", fx, 0, H + 0.02, 0.55, 0.12, "z", m["vent"], verts=20, parent=P)
        cyl(f"fanh{i}", fx, 0, H + 0.08, 0.48, 0.04, "z", m["fanmesh"], verts=20, parent=P)
    xa, xb = hold(EXH_X - 0.24, EXH_X + 0.24)
    box("exh", xa, xb, -0.2, 0.2, H - 0.02, H + 0.35, m["dark"], parent=P)
    for i, x in enumerate((-8.3,)):
        xa, xb = hold(x - 0.4, x + 0.4)
        o = cyl(f"vent{i}", (xa + xb) / 2, 0, H + 0.06, 0.4, 0.2, "z", m["vent"], verts=24, parent=P)
        o.scale = (1.0, 1 / V.RAIL_WIDTH_SCALE, 1.0)
    xa, xb = hold(-1.75 - 0.42, -1.75 + 0.42)
    o = cyl("cabvent", (xa + xb) / 2, 0, H + 0.02, 0.42, 0.2, "z", m["vent"], verts=24, parent=P)
    o.scale = (1.0, 1 / V.RAIL_WIDTH_SCALE, 1.0)


def _roof_b(P, m):
    """案 B の屋根: 後ろから、ファン 2 つの放熱器の箱・送風口の箱・排気筒の台・点検の蓋。運転室の上に冷房の箱。"""
    xa, xb = hold(-12.6, -9.6)
    box("radbox", xa, xb, -0.6, 0.6, H - 0.03, H + 0.1, m["vent"], bevel=0.05, parent=P)
    for i, x in enumerate((-11.85, -10.35)):
        c = sum(hold(x - 0.1, x + 0.1)) / 2
        o = cyl(f"fan{i}", c, 0, H + 0.08, 0.6, 0.08, "z", m["slot"], verts=24, parent=P)
        o.scale = (1.0, 1 / V.RAIL_WIDTH_SCALE, 1.0)
    xa, xb = hold(-9.0, -7.3)
    box("airbox", xa, xb, -0.52, 0.52, H - 0.03, H + 0.12, m["vent"], bevel=0.05, parent=P)
    box("airslot", xa + 0.35, xb - 0.35, -0.27, 0.27, H + 0.05, H + 0.13, m["slot"], parent=P)
    xa, xb = hold(EXH_X - 0.65, EXH_X + 0.65)
    box("exhbase", xa, xb, -0.42, 0.42, H - 0.03, H + 0.08, m["gear"], bevel=0.03, parent=P)
    xa, xb = hold(EXH_X - 0.24, EXH_X + 0.24)
    box("exh", xa, xb, -0.2, 0.2, H - 0.02, H + 0.35, m["dark"], parent=P)
    xa, xb = hold(-4.65, -3.85)
    box("lidr", xa - 0.06, xb + 0.06, -0.5, 0.5, H - 0.03, H + 0.03, m["rim"], parent=P)
    box("lid", xa + 0.1, xb - 0.1, -0.35, 0.35, H, H + 0.06, m["lid"], parent=P)
    xa, xb = hold(-2.5, -1.0)
    box("cabbox", xa, xb, -0.55, 0.55, H - 0.03, H + 0.12, m["vent"], bevel=0.06, parent=P)
    box("cabslot", xa + 0.4, xb - 0.4, -0.27, 0.27, H + 0.05, H + 0.13, m["slot"], parent=P)


def _louvre(P, m, s, eh, tag, x0, x1):
    """よろい戸 1 枚: 車体の 1 段下の面に、暗い 1px の羽根のすき間を 3px おきに 4 本（面から前へ出して、同じ面で重ねない）。"""
    x0, x1 = hold(x0, x1)
    ya, yb = side_y(s, eh, 0.0, 0.03)
    box(f"lv{tag}{s}", x0, x1, ya, yb, 1.7, 3.22, m["slat"], parent=P)
    ya, yb = side_y(s, eh, 0.02, 0.045)
    for k in range(4):
        z = 1.8 + k * SLAT
        box(f"ls{tag}{s}{k}", x0 + 0.15, x1 - 0.15, ya, yb, z, z + SLAT / 3, m["slit"], parent=P)


def _hood_a(P, m, s, eh):
    """案 A の機関室の側面: 横の羽根のよろい戸 3 枚（後ろの 1 枚は放熱器）と、その間の点検の戸 1 枚。床下は燃料タンク。"""
    for i, (x0, x1) in enumerate(A_LOUVRES):
        _louvre(P, m, s, eh, i, x0, x1)
    xa, xb = hold(*A_DOOR)
    ya, yb = side_y(s, eh, 0.0, 0.03)
    box(f"hd{s}", xa, xb, ya, yb, BAND[1] + 0.03, 3.1, m["body_d"], parent=P)
    ya, yb = side_y(s, HW, -0.3, -0.06)
    box(f"fuel{s}", -7.45, -5.75, ya, yb, 0.36, 0.84, m["gear"], bevel=0.06, parent=P)


def _hood_b(P, m, s, eh):
    """案 B の機関室の側面: 合わせ目だけが暗い点検の戸 5 枚と、通しの手すり、後ろの放熱器。歩み板の上の箱 2 つ、床下に蓄電池の箱と空気だめ。"""
    x_hi, x_lo, n = B_DOORS
    ya, yb = side_y(s, eh, 0.0, 0.02)
    xa, xb = hold(x_hi, x_lo)
    box(f"hdb{s}", xa, xb, ya, yb, BAND[1] + 0.03, 3.12, m["gap"], parent=P)
    joint = 0.3   # 真横で約 2px（1px だと 1/2 の縮小で線が点になる）
    pitch = (x_hi - x_lo - joint) / n
    ya, yb = side_y(s, eh, 0.01, 0.035)   # 奥の面も下の板とそろえない
    for k in range(n):
        x1 = x_hi - joint - k * pitch
        xa, xb = hold(x1 - (pitch - joint), x1)
        box(f"hd{s}{k}", xa, xb, ya, yb, BAND[1] + 0.03, 3.14, m["leaf"], parent=P)
    ya, yb = side_y(s, eh, 0.025, 0.045)   # 0.06 まで出すと、正面の向き（se・nw）で機関室の両脇に明るい 1px の筋が出た
    xa, xb = hold(x_hi - 0.1, x_lo + 0.1)
    box(f"hrail{s}", xa, xb, ya, yb, 2.3, 2.44, m["hrail"], parent=P)
    _louvre(P, m, s, eh, "r", -9.6, -12.7)
    for i, (x0, x1) in enumerate(((-3.55, -4.45), (-11.9, -12.8))):   # 歩み板の上の箱（砂箱・道具箱）
        xa, xb = hold(x0, x1)
        ya, yb = side_y(s, HHW, 0.0, 0.3)
        box(f"sand{s}{i}", xa, xb, ya, yb, DECK - 0.02, BAND[1] + 0.02, m["gear"], bevel=0.03, parent=P)
    ya, yb = side_y(s, HW, -0.3, -0.06)
    box(f"batt{s}", -6.5, -5.72, ya, yb, 0.36, 0.84, m["gear"], bevel=0.03, parent=P)
    cyl(f"air{s}", -7.05, s * (HW - 0.27), 0.6, 0.21, 0.8, "x", m["gear"], verts=16, parent=P)


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("loco2", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = lit(materials())

    # 台枠（全幅）・歩み板（上面は暗い灰の板）・歩み板の縁の淡い灰の帯（2 色目。両端にも回す）
    box("frame", -L + 0.1, -0.1, -HW + 0.12, HW - 0.12, 0.85, 1.05, m["frame"], parent=P)
    box("sill", -L + 0.15, -0.15, -HW, HW, 1.05, DECK - 0.03, m["grey"], bevel=0.02, parent=P)
    box("deck", -L + 0.17, -0.17, -HW + 0.02, HW - 0.02, DECK - 0.04, DECK, m["deck"], parent=P)
    box("tank", -5.55, -7.65, -0.8, 0.8, 0.35, 0.85, m["tank"], bevel=0.08, parent=P)

    # 運転室（全幅・全高）と屋根（淡い灰。上面が H で、前の角が決まりの箱の角に来る）。屋根の板は 0.32m の厚さにして、
    # 機関室の丸めた縁の上に見える運転室の後ろの面の上端（1 画素）が、会社の色の点でなく屋根の灰になるようにする
    box("cab", CAB_BACK, -XE - 0.02, -HW + 0.07, HW - 0.07, DECK - 0.02, H - 0.1, m["body"], bevel=0.08, seg=3, parent=P)   # 屋根の面より 2cm 内（前と両脇。同じ平面で重ねない。#799）
    # 屋根の縁の暗い帯（高さ 0.16m ≒ 1px。屋根の下の縁の 1 画素）。以前は運転室と屋根の同じ面が重なって偶然出ていた暗い線を、帯として明示する（#799）。
    # 外の面は屋根の面より 1cm 外（窓などの飾りと同じ 0.03m 以内。どの面とも同じ平面にならない）。色は決まった暗い色（会社の色に塗り替えても変わらない）
    box("eave", CAB_BACK + 0.02, -XE + 0.01, -HW + 0.04, HW - 0.04, H - 0.32, H - 0.16, m["eave"], parent=P)
    box("cabroof", CAB_BACK - 0.005, -XE, -HW + 0.05, HW - 0.05, H - 0.32, H, m["roof"], bevel=0.04, parent=P)
    # 機関室（幅を絞る。高さは H のまま、後ろの端まで）と上面の淡い灰の板
    box("hood", -L + XE, CAB_BACK + 0.05, -HHW, HHW, DECK - 0.02, H - 0.1, m["body"], bevel=0.06, seg=3, parent=P)
    box("hoodtop", -L + XE, CAB_BACK - 0.01, -HHW, HHW, H - 0.2, H, m["hoodroof"], bevel=0.05, parent=P)   # 運転室の屋根と同じ面で重ねない
    # 車体の裾の淡い灰の帯（運転室と機関室を 1 つずつ巻く箱。面から 0.02m だけ出し、同じ面に重ねない）
    box("cabband", CAB_BACK + 0.01, -XE + 0.02, -HW + 0.03, HW - 0.03, BAND[0], BAND[1], m["grey"], bevel=0.02, parent=P)
    box("hoodband", -L + XE - 0.02, CAB_BACK + 0.03, -HHW - 0.02, HHW + 0.02, BAND[0], BAND[1], m["grey"], bevel=0.02, parent=P)
    (_roof_a if PLAN == "A" else _roof_b)(P, m)

    for s in (-1, 1):
        e = HW - 0.04       # 運転室の側面
        eh = HHW + 0.01     # 機関室の側面
        # 運転室の側窓 2 枚（前寄りの大きい窓と、後ろ寄りの戸の窓）
        for cx, half in ((-1.15, 0.6), (-2.6, 0.35)):
            y0, y1 = side_y(s, e, -0.02, 0.04)
            box(f"cw{s}{cx}", cx - half, cx + half, y0, y1, 2.15, 3.1, m["dark"], bevel=0.03, parent=P)
            ya, yb = side_y(s, e, -0.02, 0.05)
            box(f"cwg{s}{cx}", cx - half + 0.07, cx + half - 0.07, ya, yb, 2.22, 3.03, m["glass"], parent=P)
        # 運転室の戸（後ろ寄りの窓の下まで。少し暗い面）
        ya, yb = side_y(s, e, 0.0, 0.03)
        box(f"cdo{s}", -2.6 - 0.42, -2.6 + 0.42, ya, yb, BAND[1] + 0.03, 2.1, m["body_d"], parent=P)
        (_hood_a if PLAN == "A" else _hood_b)(P, m, s, eh)
        # 運転室の戸の両脇の縦の手すり（約 1px。車体の前なので、縮めても点線にならない）
        for gx in ((-2.0, -3.13) if PLAN == "A" else (-2.0,)):
            ya, yb = side_y(s, e, 0.0, 0.05)
            box(f"grab{s}{gx}", gx - 0.08, gx + 0.08, ya, yb, 1.75, 2.95, m["bar"], parent=P)
        # 台車: 灰の側枠と軸箱 2 つ、車輪 2 軸（鋼の輪 + 暗いハブ）
        for bx in BOGIE_X:
            yb0, yb1 = side_y(s, HW, -0.22, -0.06)
            box(f"sf{s}{bx}", bx - HALF_WB - 0.45, bx + HALF_WB + 0.45, yb0, yb1, 0.6, 0.98, m["bogie"], bevel=0.05, parent=P)
            for k in (-HALF_WB, HALF_WB):
                yb0, yb1 = side_y(s, HW, -0.12, -0.05)
                box(f"ab{s}{bx}{k}", bx + k - 0.24, bx + k + 0.24, yb0, yb1, 0.35, 0.72, m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{bx}{k}", bx + k, s * (HW - 0.45), WHEEL_R, WHEEL_R, 0.14, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{bx}{k}", bx + k, s * (HW - 0.37), WHEEL_R, 0.28, 0.04, "y", m["dark"], verts=16, parent=P)
            # 台車の中ほどの、灰のばね箱（2 軸台車の目印）
            yb0, yb1 = side_y(s, HW, -0.2, -0.04)
            box(f"sp{s}{bx}", bx - 0.35, bx + 0.35, yb0, yb1, 0.45, 0.9, m["bogie"], bevel=0.04, parent=P)
        # 両端のステップ（台枠の下。踏み板だけ明るく。世代 1 と同じ）
        for sx in (-0.5, -L + 0.5):
            ya0, ya1 = side_y(s, HW, -0.3, -0.04)
            box(f"stepf{s}{sx}", sx - 0.25, sx + 0.25, ya0, ya1, 0.72, 0.86, m["frame"], parent=P)
            box(f"stept{s}{sx}", sx - 0.24, sx + 0.24, ya0 + 0.01, ya1 + 0.02, 0.72, 0.77, m["rail"], parent=P)   # 踏み板は台の端より 1cm 内（同じ平面で重ねない。#799）

    # 運転室の後ろの面（機関室の両脇に出る所）: 歩み板へ出る戸（暗い面）
    for s in (-1, 1):
        yc = s * (HHW + (HW - 0.05 - HHW) / 2)
        box(f"cbd{s}", CAB_BACK - 0.03, CAB_BACK + 0.01, yc - 0.12, yc + 0.12, 1.3, 2.9, m["body_d"], parent=P)

    # 前面（運転室）と後面（機関室）の飾り
    _front_face(P, m, -XE, 1, "f", HW - 0.05, True)
    _front_face(P, m, -L + XE, -1, "r", HHW, False)

    # 両端の緩衝梁（暗い灰）と連結器（世代 1 と同じ寸法）
    for end, sgn in ((-XE, 1), (-L + XE, -1)):
        def xr(a, b):
            return (end + a, end + b) if sgn > 0 else (end - b, end - a)

        xa, xb = xr(-0.3, XE - 0.03)
        box(f"beam{end}", xa, xb, -HW + 0.02, HW - 0.02, 0.8, 1.04, m["beam"], bevel=0.04, parent=P)
        xa, xb = xr(XE - 0.09, XE - 0.01)
        box(f"cph{end}", xa, xb, -0.28, 0.28, 0.84, 1.0, m["dark"], bevel=0.01, parent=P)
    gap.trim_ends(P, L)   # 連結のすき間（#818）。車体を前後で GAP_TRIM_M ずつ短くする
    gap.trim_rear(P, L, ("hood", "hoodtop", "hoodband"))   # 機関室は後ろの端だけに届くので、後ろの端を縮める
    player_paint(P, {m["body"]: 0, m["body_d"]: -2, m["gap"]: -2, m["leaf"]: 0}, end_cap=(H - 0.47, m["grey"]))
    player_paint(P, {m["slat"]: -1, m["slit"]: -2, m["hrail"]: 1}, steps={c: 4 for c in FACE_STEPS})   # よろい戸は向きによらず同じ段（面の向きで段が違うと点々に見える）
    return P
