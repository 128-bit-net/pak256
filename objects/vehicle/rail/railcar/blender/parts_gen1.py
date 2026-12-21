"""旅客車の世代 1 の 5 両（気動車・付随車・客車・広軌の気動車・狭軌の気動車。#761）が共有する車体の部品。MIT License。

1930 年ごろの半鋼製の旅客車。今の Pillow の絵（draw_trains.py・draw_wide.py・draw_narrow.py の coach の描き方）の色の系統と大きさ・外接枠を保ち、
世代 2（parts_dmu.py。朱と淡い灰・前面が平らな 2 枚窓・連続窓の帯）と 1 目で別に見える古い形にする:
- 角ばった箱の車体（隅の丸めは小さい）。屋根は側面より少し外へ張り出した、丸みの強い（超楕円の指数 4）低い屋根で、灰。
  窓の上に車体の色の幕板（約 3px）を残し、窓は低い位置に、車体の色の太い柱（約 2〜3px）で分けた 1 枚ずつの窓を並べる。
- 腰（車体の下端から窓の下 0.45m）は今の絵の帯の色（気動車はクリームに緑、客車は暗い緑に黄土）。
- 気動車の前面は 3 枚窓で、前照灯は屋根の前の端の上に 1 つ（世代 2 は 2 枚窓・腰に 2 灯）。付随車・客車の端は貫通戸だけ（幌は無い）。
- 台車は黒い（世代 2 は灰）。狭軌の気動車は台車を持たない 2 軸。屋根の真ん中に小さな通風器の列。
会社の色の面は無い（今の絵にも無い）。大きさは各モデルの定数（今の辞書の値）から作り、標準軌の 20m の車体の値（下の z の値）を、
床より下は床の比、床より上は「床〜屋根」の比で拡げ縮める（広軌は 1.22 倍、狭軌は 0.67 倍・0.85 倍）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import math

from common import box, cyl, mat, pivot
from vehicle_parts import extrude_roof, roof_profile, side_y

import vehicles as V

# 標準軌の 20m の車体での高さ（m）。zf() で各車両の高さに直す
STD_FLOOR = 0.9
STD_H = 3.6
ZB = 0.98            # 車体の下端
WAIST = 1.55         # 腰の帯の上端（今の絵の帯 0.9〜1.5m を、車体の下端から）
WIN = (2.0, 2.85)    # 側窓の下端・上端（上の幕板 2.85〜屋根の肩 3.28 が約 3px）
XE = 0.06            # 車体の端の、車両の端から内側への距離


class Car:
    """1 両の大きさと形の値。dims は各モデルの定数（実物の m）"""

    def __init__(self, length_m, width_m, height_m, floor_m, bogie_width_m, max_half_m=None, two_axle=False, waist_m=None, end_out=0.03):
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

    def z(self, z):
        """標準軌の車体の高さ z を、この車両の高さに直す"""
        return z * self.kf if z <= STD_FLOOR else self.F + (z - STD_FLOOR) * self.ka


def materials(colors):
    """colors: body・waist・roof（線形の RGB。palette_gen1.py の値）"""
    m = {}
    m["body"] = mat("g1_body", colors["body"], rough=0.5, spec=0.45, noise=(2.5, 0.04))
    m["waist"] = mat("g1_waist", colors["waist"], rough=0.5, spec=0.45, noise=(2.5, 0.04))
    m["door"] = mat("g1_door", tuple(c * 0.55 for c in colors["body"]), rough=0.55, noise=(2.5, 0.04))
    m["roof"] = mat("g1_roof", colors["roof"], rough=0.75, noise=(3.0, 0.05), bump=(60, 0.05))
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

    def window(tag, x0, x1, z0, z1):
        ya, yb = side_y(s, e, -0.03, 0.02)
        box(f"wf{tag}", x0, x1, ya, yb, z0, z1, m["dark"], bevel=0.02, parent=P)
        ya, yb = side_y(s, e, -0.03, 0.025)
        box(f"wg{tag}", x0 + 0.06, x1 - 0.06, ya, yb, z0 + 0.06, z1 - 0.05, m["glass"], parent=P)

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
            window(f"{s}e{x0:.2f}", x0, x1, z(WIN[0]), z(WIN[1]))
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
        for i, yc in enumerate((-0.59 * bw, 0.0, 0.59 * bw)):
            hw = 0.215 * bw
            xa, xb = xr(-0.02, c.end_out - 0.01)
            box(f"ws{tag}{i}", xa, xb, yc - hw, yc + hw, z(2.05), z(2.85), m["dark"], bevel=0.02, parent=P)
            xa, xb = xr(-0.01, c.end_out)
            box(f"wsg{tag}{i}", xa, xb, yc - hw + 0.05, yc + hw - 0.05, z(2.1), z(2.8), m["glass"], parent=P)
        # 前照灯 1 つ。屋根の前の端の上に載せた筒（暗い）と、前を向く淡い面（発光なし）。1930 年ごろの屋根の上の前照灯で、
        # 世代 2（腰に 2 灯）と前面で分かれる。幕板に貼った案は、3 倍でも灯りと読めなかった
        r = 0.17 * min(1.0, c.ka)
        xa, xb = xr(-0.45, -0.06)
        cyl(f"hlh{tag}", (xa + xb) / 2, 0, c.H + 0.05, r, xb - xa, "x", m["lamph"], verts=16, parent=P)
        xa, xb = xr(-0.07, -0.03)
        cyl(f"hl{tag}", (xa + xb) / 2, 0, c.H + 0.05, r * 0.65, xb - xa, "x", m["lamp"], verts=16, parent=P)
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
    m = materials(colors)
    z = c.z
    L, bw = c.L, c.BW
    rise = min(0.3, 0.3 * c.ka)   # 屋根の肩から頂。指数 4（世代 2 の 10 より丸い）。指数 3 は真横の向きで外接の上端が 2px 下がった

    # 台枠・車体（角ばった箱）・腰の帯（車体を 1 周巻く箱。面から 0.015m）・屋根（側面より 0.03m、端より c.end_out 張り出す。肩の段）
    box("frame", -L + 0.2, -0.2, -c.HW + 0.15, c.HW - 0.15, z(0.84), z(ZB) + 0.02, m["frame"], parent=P)
    eave = c.H - rise
    box("body", -L + XE, -XE, -bw, bw, z(ZB), eave + 0.01, m["body"], bevel=0.03, parent=P)
    wo = min(0.015, c.end_out)
    box("waist", -L + XE - wo, -XE + wo, -bw - 0.015, bw + 0.015, z(ZB), c.waist, m["waist"], bevel=0.01, parent=P)
    extrude_roof("roof", roof_profile(bw + 0.03, eave, rise, 4.0), -L + XE - c.end_out, -XE + c.end_out, m["roof"], P)
    box("roofedge", -L + XE - c.end_out, -XE + c.end_out, -bw - 0.03, bw + 0.03, eave - 0.08, eave + 0.005, m["roof"], parent=P)

    # 屋根の通風器（中心線の上の小さな円柱。屋根より少し暗い灰）
    n_vent = max(2, int(L // 3.3))
    for i in range(n_vent):
        vx = -2.5 * c.ka - i * (L - 5.0 * c.ka) / (n_vent - 1)
        cyl(f"vent{i}", vx, 0, c.H + 0.02, 0.2 * min(1.0, c.ka), 0.16, "z", m["vent"], verts=16, parent=P)

    # 床下: 気動車は機関・燃料タンク、付随車・客車は水タンクと蓄電池の箱（台車の間）
    mid = -L / 2
    span = L * 0.18
    if kind == "railcar":
        box("engine", mid - span * 0.2, mid + span, -0.9 * c.kf, 0.9 * c.kf, z(0.3), z(0.84), m["engine"], bevel=0.05, parent=P)
        cyl("fuel", mid - span * 0.75, 0.6 * c.kf, z(0.55), 0.26 * c.kf, span * 0.8, "x", m["engine"], verts=16, parent=P)
    else:
        cyl("water", mid + span * 0.4, 0.55 * c.kf, z(0.55), 0.28 * c.kf, span * 0.9, "x", m["engine"], verts=16, parent=P)
        box("battery", mid - span, mid - span * 0.2, -0.9 * c.kf, -0.2 * c.kf, z(0.4), z(0.84), m["engine"], bevel=0.04, parent=P)

    for s in (-1, 1):
        _side(c, P, m, s, kind)
    _end(c, P, m, 1, kind == "railcar")
    _end(c, P, m, -1, kind == "railcar")
    _running_gear(c, P, m)
    return P
