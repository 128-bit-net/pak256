"""旅客車の世代 1 の 5 両（気動車・付随車・客車・広軌の気動車・狭軌の気動車。#761）が共有する車体の部品。MIT License。

1930 年ごろの半鋼製の旅客車。今の Pillow の絵（draw_trains.py・draw_wide.py・draw_narrow.py の coach の描き方）の色の系統と大きさ・外接枠を保ち、
世代 2（parts_dmu.py。朱と淡い灰・前面が平らな 2 枚窓・連続窓の帯）と 1 目で別に見える古い形にする:
- 角ばった箱の車体（隅の丸めは小さい）。屋根は側面より少し外へ張り出した、丸みの強い（超楕円の指数 4）低い屋根で、灰。
  窓の上に車体の色の幕板（約 3px）を残し、窓は低い位置に、車体の色の太い柱（約 2〜3px）で分けた 1 枚ずつの窓を並べる。
- 色: 車体の側面と前面（妻）は会社の色1（#815。段は面の向きで前 5・側 4・後ろ 3、戸・貫通戸は 2 段下。common.player_paint。
  下に描く色は灰）。腰（車体の下端から窓の下 0.45m）は淡い灰の決まった色（#761 の見本は、気動車はクリームに緑、客車は暗い緑に黄土）。
  世代の見分けは帯の色でなく、屋根・窓・前面・黒い台車で付ける（docs/player-color.md）。
- 気動車の前面は 3 枚窓で、前照灯は屋根の前の端の上に 1 つ（夜に光るのは前の端の腰の小さい 2 灯。屋根の灯具は光らせない。#963。世代 2 は 2 枚窓・腰に 2 灯）。付随車・客車の端は貫通戸だけ（幌は無い）。
- 台車は黒い（世代 2 は灰）。狭軌の気動車は台車を持たない 2 軸。屋根の真ん中に小さな通風器の列。
夜の灯り（#963。Car(lights=True)。5 両とも）: 客室の側窓（上の端の WIN_EDGE は元のガラス）と、気動車の前の端の前照灯・
  後ろの端の尾灯を光らせる。前面・運転室の側窓・戸の窓は光らせない。
連結のすき間（#815）: 車体を前後で gap.GAP_TRIM_M ずつ短く描く（gap.trim_ends。連結器の頭は端に残す）。L（length × 1.65m）は変えない。
大きさは各モデルの定数（今の辞書の値）から作り、標準軌の 20m の車体の値（下の z の値）を、
床より下は床の比、床より上は「床〜屋根」の比で拡げ縮める（広軌は 1.22 倍、狭軌は 0.67 倍・0.85 倍）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""

import gap
import litwin
from common import PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_paint
from roof_parts import SLOT, disc, roof_marks
from vehicle_parts import extrude_roof, roof_profile, side_y

import vehicles as V

# 標準軌の 20m の車体での高さ（m）。zf() で各車両の高さに直す
STD_FLOOR = 0.9
STD_H = 3.6
ZB = 0.98            # 車体の下端
WAIST = 1.55         # 腰の帯の上端（今の絵の帯 0.9〜1.5m を、車体の下端から）
WIN = (2.0, 2.85)    # 側窓の下端・上端（上の幕板 2.85〜屋根の肩 3.28 が約 3px）
WIN_EDGE = 0.14      # 光る窓の上の端に残す、元のガラスの高さ（絵で約 1px。昼に灰色一色で平らに見えないように。#963）
XE = 0.06            # 車体の端の、車両の端から内側への距離
WAIST_GRAY = (0.62, 0.62, 0.60)   # 腰の淡い灰（決まった色。電車 2 形の帯と同じ値。#815）
PLAYER_DOOR_SHIFT = -2   # 戸・貫通戸の会社の色の段（車体の段からのずらし。docs/player-color.md の決定）
# 二重屋根（客車だけ。Car(clerestory=True)。#815）: 屋根の真ん中を一段高くして、同じ色の付随車と遠くから見分ける。
# 外接の上端（屋根の頂 c.H）は変えない。下の屋根は今の丸い屋根を CLERE_LOW_M の高さで平らに切った形（肩の近くの丸みは今のまま。
# 真横の向きの外接の上端は、奥の肩の近くの屋根で決まるので、丸みを全部低くすると上端が下がって検査の許容を外れた）。
# 段の側面は暗い面（明かり取りの窓は描かない。1px の点々になるので、段の陰だけ）。値は標準軌の 20m の車体での m
CLERE_HW = 0.70          # 段の半幅（車体の半幅 1.37m の約半分）
CLERE_LOW_M = 0.10       # 下の屋根を平らに切る高さ（肩から。今の屋根の頂は肩から rise = 0.3m）
CLERE_WALL = 0.08        # 段の側面の下端の、肩からの高さ（下の屋根に埋める）
CLERE_TOP_RISE = 0.04    # 段の上の屋根の、段の肩から頂までの高さ（頂は c.H。段の側面の見える高さは rise − CLERE_TOP_RISE − CLERE_LOW_M = 0.3 − 0.04 − 0.10 = 0.16m）
CLERE_END_M = 1.25       # 段の端の、車体の端からの距離（両端のデッキの上は下の屋根だけ）
PLAYER_END_CAP_M = 0.15  # 妻・前面の、肩（eave）から下のこの幅を会社の色にせず屋根の色にする（連結の継ぎ目で、すき間から会社の色の点線がのぞかないように。#814）

# 描き込み（#1243。Car(detail=(...)) に名前を渡した車だけに付く。省くと今までの絵のまま）
DETAILS = ("seams", "vents", "exhaust", "boxes", "sill", "gangway")
ROOF_PITCH = 3.0         # 通風器の間隔（標準軌の 20m の車体での m）。継ぎ目はその間
SEAM_K = 0.82            # 継ぎ目の濃さ（屋根の色の倍率）
VENT2 = (0.392, 0.391, 0.377)   # 大きい通風器の灰（roof_parts.VENT は、この暗い屋根の上で桃色に 1 段転ぶ画素があった）
VENT_R = 0.40            # 通風器の半径（約 5.5px）
SOOT = (1.7, 1.15, 0.5)  # 排気筒のまわりの煤（前後の半径・左右の半径・真ん中の濃さ。見える所は約 10px）


class Car:
    """1 両の大きさと形の値。dims は各モデルの定数（実物の m）"""

    def __init__(self, length_m, width_m, height_m, floor_m, bogie_width_m, max_half_m=None, two_axle=False, waist_m=None, end_out=0.03,
                 clerestory=False, lights=False, lit_grow=0.0, detail=()):
        self.L = V.length_units(length_m) * V.M_PER_UNIT
        self.HW = width_m / 2
        hw = self.HW if max_half_m is None else min(self.HW, max_half_m)
        self.BW = hw - 0.03                 # 側面の外面（腰の帯・窓の枠の出 0.02〜0.03m を足して決まりの幅に収める）
        self.H = height_m
        self.F = floor_m
        self.BGW = bogie_width_m
        self.kf = floor_m / STD_FLOOR                       # 床より下の比
        self.ka = (height_m - floor_m) / (STD_H - STD_FLOOR)  # 床〜屋根の比
        self.two_axle = two_axle
        self.waist = waist_m if waist_m is not None else self.z(WAIST)   # 腰の帯の上端（今の絵の帯の太さに寄せる車両は値を渡す）
        # 端の面から長さの向きに出す部品（屋根・前面の窓・梁・連結器）の出。真横の向き（sw・ne）で、出した端が 3 倍の絵の画素の半ばに
        # 乗ると、縮めたときの α が 0.5 の境で行ごとに揺れ、端に 1px のまばらな出っ張りが出る。広軌の気動車は 0.03 でそうなった（0.01 にする）
        self.end_out = end_out
        self.clerestory = clerestory   # 二重屋根（客車。#815）
        self.lights = lights           # 夜の灯り（#963）
        # 光る窓の上下の端を外へ広げる量（m）。端が画素の 2/3 だけを覆う高さの車両は、四隅が画素の 4/9 になって光らず、夜に角の欠けた窓になるので、標本 1 つ分（0.047m）広げて画素の境にそろえる
        self.lit_grow = lit_grow
        unknown = set(detail) - set(DETAILS)
        if unknown:
            raise ValueError(f"知らない描き込み: {sorted(unknown)}")
        self.detail = frozenset(detail)   # 描き込み（#1243。DETAILS の名前）

    def z(self, z):
        """標準軌の車体の高さ z を、この車両の高さに直す"""
        return z * self.kf if z <= STD_FLOOR else self.F + (z - STD_FLOOR) * self.ka


def materials(colors):
    """colors: roof（線形の RGB。palette_gen1.py の値）。車体・戸は会社の色、腰は淡い灰（#815）"""
    m = {}
    # 車体・戸は会社の色1 の面（build_car の終わりの player_paint で面の向きごとの段に替える）。ここの色は下に描く灰
    m["body"] = mat("g1_body", PLAYER_UNDER, rough=0.45, spec=0.5)
    m["door"] = mat("g1_door", PLAYER_UNDER, rough=0.45, spec=0.5)   # 戸・貫通戸（車体の 2 段下。#761 では車体の色の 0.55 倍）
    m["waist"] = mat("g1_waist", WAIST_GRAY, rough=0.45, spec=0.5)   # 腰の淡い灰（#761 では今の絵の帯の色）
    m["roof"] = mat("g1_roof", colors["roof"], rough=0.75, noise=(3.0, 0.05), bump=(60, 0.05))
    m["clere"] = mat("g1_clere", (0.035, 0.035, 0.035), rough=0.7)   # 二重屋根の段の側面（暗い。段の陰に見せる。#815）
    m["vent"] = mat("g1_vent", tuple(c * 1.2 for c in colors["roof"]), rough=0.6)   # 屋根より少し明るい（暗いと屋根のしみに見える）
    m["glass"] = mat("g1_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("g1_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["beam"] = mat("g1_beam", (0.03, 0.03, 0.033), rough=0.6, noise=(4.0, 0.06))
    m["steel"] = mat("g1_steel", (0.40, 0.41, 0.43), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["lamph"] = mat("g1_lamph", (0.06, 0.06, 0.065), rough=0.5, metal=0.4)   # 前照灯の筒（真っ黒だと狭軌の小さな屋根で穴に見えた）
    m["lamp"] = mat("g1_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)
    m["frame"] = mat("g1_frame", (0.03, 0.03, 0.033), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("g1_bogie", (0.035, 0.035, 0.038), rough=0.6, noise=(5.0, 0.1))
    m["engine"] = mat("g1_engine", (0.04, 0.04, 0.045), rough=0.6, noise=(4.0, 0.08))
    return m


def detail_materials(c, m, colors):
    """描き込みの材質（#1243）。継ぎ目と煤は屋根の丸い面だけに塗る（軒の縁と妻の上端は無地の m["roof"] のまま）"""
    d = {}
    exhaust, _, seams = roof_layout(c)
    soot = ((exhaust, SOOT[0] * c.ka, SOOT[1] * c.HW / 1.4, SOOT[2]),) if "exhaust" in c.detail else ()
    marks = roof_marks(colors["roof"], seams=seams if "seams" in c.detail else (), soot=soot, seam_k=SEAM_K)
    d["roof_top"] = mat("g1_roof_top", colors["roof"], rough=0.75, noise=(3.0, 0.05), bump=(60, 0.05), base_node=marks)
    d["vent2"] = mat("g1_vent2", VENT2, rough=0.6, spec=0.3)
    d["slot"] = mat("g1_slot", SLOT, rough=0.7)
    d["case"] = mat("g1_case", (0.13, 0.13, 0.13), rough=0.6)               # 床下の機器の箱（黒い台車・機関より明るい）
    d["line"] = mat("g1_line", PLAYER_UNDER, rough=0.45, spec=0.5)          # 窓の下の線・貫通扉（会社の色。車体の 1 段下）
    return dict(m, **d)


def roof_layout(c):
    """屋根の並び（描いた絵での x）: 排気筒の x、通風器の x の列、継ぎ目の x の列。通風器は真ん中から前後対称で、
    排気筒は機関の上（真ん中のすぐ前）の 1 つと置き換える。継ぎ目は通風器の間"""
    mid, pitch = -c.L / 2, ROOF_PITCH * c.ka
    n = max(1, int((c.L / 2 - 1.2 * c.ka) / pitch + 0.5))   # 片側の通風器の数
    vents = [mid + sgn * (k + 0.5) * pitch for sgn in (1, -1) for k in range(n)]
    exhaust = vents[0]
    return exhaust, [x for x in vents if "exhaust" not in c.detail or x != exhaust], [mid + k * pitch for k in range(-n + 1, n)]


def lit(m):
    """夜に灯る窓と灯（tools/lights.py。#963）。元の材質も残し、光らせる部品だけに *_lit・window を使う。
    尾灯は元の形に無かったので、光る面だけを後ろの端に足す（_end）。"""
    tail = mat("g1_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)
    return dict(m, window=light_mat(m["glass"], "window"), lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(tail, "tail"))


def _windows(x_hi, x_lo, w, pillar):
    """x_hi..x_lo（x_hi > x_lo）に、幅 w の窓を柱 pillar 以上の間で等間隔に並べた (x0, x1) の並び"""
    run = x_hi - x_lo
    n = max(1, int((run - pillar) // (w + pillar)))
    gap = (run - n * w) / (n + 1)
    return tuple((x_hi - gap - k * (w + gap) - w, x_hi - gap - k * (w + gap)) for k in range(n))


def _side(c, P, m, s, kind):
    """側面 s（+1 = 右、−1 = 左）の窓と戸。前後対称"""
    e = c.BW
    k = c.ka            # 長さの向きの端の部品も、床〜屋根の比で拡げ縮める
    z = c.z
    ends = (lambda a, b: (a, b), lambda a, b: (-c.L - b, -c.L - a))

    def window(tag, x0, x1, z0, z1, cabin=True):
        ya, yb = side_y(s, e, -0.03, 0.02)
        box(f"wf{tag}", x0, x1, ya, yb, z0, z1, m["dark"], bevel=0.02, parent=P)
        ya, yb = side_y(s, e, -0.03, 0.025)
        g0, g1 = z0 + 0.06, z1 - 0.05
        if c.lights and cabin:   # 客室の窓は夜に灯る（上の端だけ元のガラス）
            box(f"wl{tag}", x0 + 0.06, x1 - 0.06, ya, yb, g0 - c.lit_grow, g1 - WIN_EDGE + c.lit_grow, m["window"], parent=P)
            g0 = g1 - WIN_EDGE + c.lit_grow
        box(f"wg{tag}", x0 + 0.06, x1 - 0.06, ya, yb, g0, g1, m["glass"], parent=P)

    if kind == "coach":
        door = (-0.35 * k, -1.15 * k)     # 両端の乗降口（デッキ）
        first = -1.5 * k
    else:
        door = (-1.05 * k, -1.85 * k)     # 運転室（付随車は端の窓）の内の客室の戸
        first = -2.2 * k
    for fx in ends:
        x0, x1 = fx(door[1], door[0])
        ya, yb = side_y(s, e, 0.0, 0.025)
        box(f"dr{s}{x0:.2f}", x0, x1, ya, yb, z(ZB) + 0.03, z(2.95), m["door"], parent=P)
        ya, yb = side_y(s, e, 0.0, 0.03)
        box(f"drw{s}{x0:.2f}", x0 + 0.13 * k, x1 - 0.13 * k, ya, yb, z(2.1), z(2.75), m["glass"], parent=P)
        if kind != "coach":
            x0, x1 = fx(-0.85 * k, -0.3 * k)   # 運転室の側窓（付随車は客室の端の窓）
            window(f"{s}e{x0:.2f}", x0, x1, z(WIN[0]), z(WIN[1]), cabin=kind == "trailer")
    for i, (x0, x1) in enumerate(_windows(first, -c.L - first, 0.72 * k, 0.4 * k)):
        window(f"{s}{i}", x0, x1, z(WIN[0]), z(WIN[1]))


def _end(c, P, m, sgn, cab):
    """車体の端（sgn = +1 が前、−1 が後ろ）。面から c.end_out（既定 0.03m）までしか出さない（真横の向きで端に縦の筋・1px の出っ張りを出さない）"""
    face = -XE if sgn > 0 else -c.L + XE
    tag = "f" if sgn > 0 else "r"
    z = c.z
    bw = c.BW

    def xr(a, b):
        return (face + a, face + b) if sgn > 0 else (face - b, face - a)

    if cab:
        # 前面の 3 枚窓（暗い枠 + ガラス。間の柱は車体の色）
        # 枠は車体の面から 0.01m、ガラスは枠から 0.01m 以上前（広軌は端の出が 0.01m で、枠が車体と同じ平面になり、正面の窓が欠けた。#963）
        wf = max(c.end_out - 0.01, 0.01)
        wg = max(c.end_out, wf + 0.01)
        for i, yc in enumerate((-0.59 * bw, 0.0, 0.59 * bw)):
            hw = 0.215 * bw
            xa, xb = xr(-0.02, wf)
            box(f"ws{tag}{i}", xa, xb, yc - hw, yc + hw, z(2.05), z(2.85), m["dark"], bevel=0.02, parent=P)
            xa, xb = xr(-0.01, wg)
            box(f"wsg{tag}{i}", xa, xb, yc - hw + 0.05, yc + hw - 0.05, z(2.1), z(2.8), m["glass"], parent=P)
        if "gangway" in c.detail:   # 真ん中の窓を貫通扉に見せる（窓の上下の、窓と同じ幅の 1 段暗い面。窓に桟は足さない。面は車体・腰の帯・窓の枠のどれとも同じ平面にしない）
            xa, xb = xr(-0.02, wf * 0.4)
            box(f"gw{tag}", xa, xb, -0.215 * bw, 0.215 * bw, c.waist - 0.02, z(3.0), m["line"], parent=P)
        # 前照灯 1 つ。屋根の前の端の上に載せた筒（暗い）と、前を向く淡い面（発光なし）。1930 年ごろの屋根の上の前照灯で、
        # 世代 2（腰に 2 灯）と前面で分かれる。幕板に貼った案は、3 倍でも灯りと読めなかった
        r = 0.17 * min(1.0, c.ka)
        xa, xb = xr(-0.45, -0.06)
        cyl(f"hlh{tag}", (xa + xb) / 2, 0, c.H + 0.05, r, xb - xa, "x", m["lamph"], verts=16, parent=P)
        xa, xb = xr(-0.07, -0.03)
        cyl(f"hl{tag}", (xa + xb) / 2, 0, c.H + 0.05, r * 0.65, xb - xa, "x", m["lamp"], verts=16, parent=P)
        # 光る灯の高さ（腰の淡い灰の中）。広軌は腰の帯が細いので、帯の上端から 0.07m 下に収まるまで下げる。
        # 灯の前の面は、腰の帯の前の面より 0.01m 以上前（広軌は帯も端の部品も 0.01m の出で、同じ平面になるため）
        down = max(0.0, z(1.42) - (c.waist - 0.07))
        lz = (z(1.16) - down, z(1.42) - down)
        lout = max(c.end_out, min(0.015, c.end_out) + 0.01)
        # 光る前照灯は屋根でなく腰の左右に置く（屋根の灯りは、後ろの動力車のものが編成の途中で白く浮く。腰なら隣の車両に隠れる。#963）
        if c.lights and sgn > 0:
            xa, xb = xr(-0.01, lout)
            for sy in (-1, 1):
                box(f"hll{tag}{sy}", xa, xb, sy * 0.68 * bw - 0.13, sy * 0.68 * bw + 0.13, *lz, m["lamp_lit"], parent=P)
        if c.lights and sgn < 0:   # 尾灯 2 つ（腰の淡い灰の左右。後ろの端だけ。約 2px 角）
            xa, xb = xr(-0.01, lout)
            for sy in (-1, 1):
                box(f"tl{tag}{sy}", xa, xb, sy * 0.68 * bw - 0.13, sy * 0.68 * bw + 0.13, *lz, m["tail_lit"], parent=P)
    else:
        # 貫通戸（車体より暗い面）と戸の窓
        gw = 0.4 * c.ka
        xa, xb = xr(-0.02, c.end_out - 0.01)
        box(f"gd{tag}", xa, xb, -gw, gw, z(ZB) + 0.05, z(2.95), m["door"], parent=P)
        xa, xb = xr(0.0, c.end_out)
        box(f"gdw{tag}", xa, xb, -gw + 0.1, gw - 0.1, z(2.1), z(2.75), m["glass"], parent=P)
    # 緩衝梁（暗い）と連結器の頭
    xa, xb = xr(-0.3, c.end_out)
    box(f"beam{tag}", xa, xb, -c.HW + 0.05, c.HW - 0.05, z(0.8), z(ZB), m["beam"], bevel=0.03, parent=P)
    xa, xb = xr(c.end_out - 0.08, c.end_out)
    box(f"cph{tag}", xa, xb, -0.25, 0.25, z(0.82), z(0.98), m["dark"], bevel=0.01, parent=P)


def _running_gear(c, P, m):
    """走り装置。標準軌・広軌は 2 軸ボギー台車 2 つ（黒い側枠・軸箱・枕ばね）、狭軌は台車の無い 2 軸（黒い側枠に軸箱と板ばね）。
    台車の箱（前から 1.5 単位・長さ − 3 単位・台車の幅）の中に置き、車輪の下端は地面"""
    bh = c.BGW / 2
    r = 0.43 * c.kf
    wy = bh - 0.34 * c.kf       # 車輪の中心の横の位置（標準軌 0.76）
    front = -1.5 * V.M_PER_UNIT
    if c.two_axle:
        axles = (front - 0.25, -c.L - front + 0.25)
        for s in (-1, 1):
            ya, yb = side_y(s, bh, -0.14, 0.0)
            box(f"sf{s}", axles[1] - 0.55, axles[0] + 0.55, ya, yb, c.z(0.5), c.z(0.78), m["bogie"], bevel=0.03, parent=P)
            for ax in axles:
                ya, yb = side_y(s, bh, -0.1, 0.02)
                box(f"ab{s}{ax:.2f}", ax - 0.18, ax + 0.18, ya, yb, 0.08, c.z(0.62), m["bogie"], bevel=0.02, parent=P)
                box(f"lf{s}{ax:.2f}", ax - 0.6, ax + 0.6, ya, yb, c.z(0.62), c.z(0.72), m["bogie"], parent=P)   # 板ばね
                cyl(f"wh{s}{ax:.2f}", ax, s * wy, r, r, 0.12, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{ax:.2f}", ax, s * (wy + 0.07), r, r * 0.55, 0.03, "y", m["dark"], verts=16, parent=P)
        return
    hwb = 1.05 * c.kf
    bx = (front - 0.1 - hwb, -c.L - (front - 0.1 - hwb))
    for s in (-1, 1):
        for b in bx:
            ya, yb = side_y(s, bh, -0.16, 0.0)
            box(f"sf{s}{b:.2f}", b - hwb - 0.35, b + hwb + 0.35, ya, yb, c.z(0.44), c.z(0.74), m["bogie"], bevel=0.04, parent=P)
            ya, yb = side_y(s, bh, -0.12, 0.02)
            box(f"sp{s}{b:.2f}", b - 0.35, b + 0.35, ya, yb, c.z(0.36), c.z(0.84), m["bogie"], bevel=0.03, parent=P)
            for k in (-hwb, hwb):
                ya, yb = side_y(s, bh, -0.1, 0.02)
                box(f"ab{s}{b:.2f}{k:.2f}", b + k - 0.2, b + k + 0.2, ya, yb, 0.1, c.z(0.6), m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{b:.2f}{k:.2f}", b + k, s * wy, r, r, 0.13, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{s}{b:.2f}{k:.2f}", b + k, s * (wy + 0.08), r, r * 0.55, 0.04, "y", m["dark"], verts=16, parent=P)


def build_car(variant, c, kind, colors):
    """1 方向（variant）の車両を作る。c は Car、kind は railcar（両端に運転室）・trailer（気動車の付随車）・coach（客車）"""
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("gen1", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = lit(materials(colors)) if c.lights else materials(colors)
    if c.detail:
        m = detail_materials(c, m, colors)
    roof_top = m["roof_top"] if c.detail & {"seams", "exhaust"} else m["roof"]
    z = c.z
    L, bw = c.L, c.BW
    rise = min(0.3, 0.3 * c.ka)   # 屋根の肩から頂。指数 4（世代 2 の 10 より丸い）。指数 3 は真横の向きで外接の上端が 2px 下がった

    # 台枠・車体（角ばった箱）・腰の帯（車体を 1 周巻く箱。面から 0.015m）・屋根（側面より 0.03m、端より c.end_out 張り出す。肩の段）
    box("frame", -L + 0.2, -0.2, -c.HW + 0.15, c.HW - 0.15, z(0.84), z(ZB) + 0.02, m["frame"], parent=P)
    eave = c.H - rise
    box("body", -L + XE, -XE, -bw, bw, z(ZB), eave + 0.01, m["body"], bevel=0.03, parent=P)
    wo = min(0.015, c.end_out)
    box("waist", -L + XE - wo, -XE + wo, -bw - 0.015, bw + 0.015, z(ZB), c.waist, m["waist"], bevel=0.01, parent=P)
    if c.clerestory:
        # 二重屋根（#815）: 下の屋根は今の屋根を肩から CLERE_LOW_M で平らに切った形。真ん中に暗い側面の段と、その上の丸い屋根（頂は c.H）
        low = [(y, min(z, eave + CLERE_LOW_M)) for y, z in roof_profile(bw + 0.03, eave, rise, 4.0)]
        extrude_roof("roof", low, -L + XE - c.end_out, -XE + c.end_out, m["roof"], P)
        cx0, cx1 = -L + XE + CLERE_END_M, -XE - CLERE_END_M
        ctop = c.H - CLERE_TOP_RISE
        box("clere", cx0, cx1, -CLERE_HW, CLERE_HW, eave + CLERE_WALL, ctop + 0.005, m["clere"], parent=P)
        extrude_roof("clereroof", roof_profile(CLERE_HW + 0.03, ctop, CLERE_TOP_RISE, 4.0), cx0 - 0.03, cx1 + 0.03, m["roof"], P)
    else:
        extrude_roof("roof", roof_profile(bw + 0.03, eave, rise, 4.0), -L + XE - c.end_out, -XE + c.end_out, roof_top, P)
    box("roofedge", -L + XE - c.end_out, -XE + c.end_out, -bw - 0.03, bw + 0.03, eave - 0.08, eave + 0.005, m["roof"], parent=P)

    # 屋根の通風器（中心線の上の小さな円柱。屋根より少し暗い灰）
    exhaust, vents, _ = roof_layout(c)
    if "vents" in c.detail:
        for i, vx in enumerate(vents):
            disc(P, L, f"vent{i}", vx, VENT_R * min(1.0, c.ka), c.H - 0.04, c.H + 0.14, m["vent2"])
    else:
        n_vent = max(2, int(L // 3.3))
        for i in range(n_vent):
            vx = -2.5 * c.ka - i * (L - 5.0 * c.ka) / (n_vent - 1)
            cyl(f"vent{i}", vx, 0, c.H + 0.02, 0.2 * min(1.0, c.ka), 0.16, "z", m["vent"], verts=16, parent=P)
    if "exhaust" in c.detail:
        disc(P, L, "exh", exhaust, 0.3 * min(1.0, c.ka), c.H - 0.04, c.H + 0.14, m["slot"])

    # 床下: 気動車は機関・燃料タンク、付随車・客車は水タンクと蓄電池の箱（台車の間）
    mid = -L / 2
    span = L * 0.18
    if kind == "railcar":
        box("engine", mid - span * 0.2, mid + span, -0.9 * c.kf, 0.9 * c.kf, z(0.3), z(0.84), m["engine"], bevel=0.05, parent=P)
        cyl("fuel", mid - span * 0.75, 0.6 * c.kf, z(0.55), 0.26 * c.kf, span * 0.8, "x", m["engine"], verts=16, parent=P)
    else:
        cyl("water", mid + span * 0.4, 0.55 * c.kf, z(0.55), 0.28 * c.kf, span * 0.9, "x", m["engine"], verts=16, parent=P)
        box("battery", mid - span, mid - span * 0.2, -0.9 * c.kf, -0.2 * c.kf, z(0.4), z(0.84), m["engine"], bevel=0.04, parent=P)

    if "boxes" in c.detail:   # 機器の箱 片側 2 つ（長さ約 10px。車体の裾から見えるのは約 2px）。機関の前に重ね、輪郭からはみ出さない
        for s in (-1, 1):
            for i, bx in enumerate((mid + span * 0.72, mid + span * 0.08)):
                ya, yb = side_y(s, 1.04 * c.kf, -0.4 * c.kf, 0.0)
                box(f"case{s}{i}", bx - 0.72 * c.ka, bx + 0.72 * c.ka, ya, yb, z(0.42), z(0.86), m["case"], bevel=0.03, parent=P)
    if "sill" in c.detail:    # 窓の下の線（約 1px）。戸の面より内側なので、戸の所で切れる
        for s in (-1, 1):
            ya, yb = side_y(s, bw, -0.02, 0.012)
            box(f"sill{s}", -L + XE + 0.05, -XE - 0.05, ya, yb, z(1.85), z(1.99), m["line"], parent=P)

    for s in (-1, 1):
        _side(c, P, m, s, kind)
    _end(c, P, m, 1, kind == "railcar")
    _end(c, P, m, -1, kind == "railcar")
    _running_gear(c, P, m)
    gap.trim_ends(P, L)
    if c.lights:
        litwin.align(P, edge=False)   # 光る面を向きごとに画素の境にそろえる（斜めの向きで窓の列ごとの高さがそろわず、角が欠けていた。#1012）
    shifts = {m["body"]: 0, m["door"]: PLAYER_DOOR_SHIFT}
    if c.detail:
        shifts[m["line"]] = -1
    player_paint(P, shifts, end_cap=(eave - PLAYER_END_CAP_M, m["roof"]))
    return P
