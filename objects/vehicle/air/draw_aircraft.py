"""旅客機の絵と表を書き出す（docs/airport.md・#155）。MIT License。
絵は仮（多角形を組んだ 3 発の単葉機と、4 発のジェット機と、双発の広胴機）で、見た目は後から描き直す。他の pak の絵は使わない。

- 大きさは実物比例（docs/standards.md の 4 章「船・飛行機」。車両の「手本の 2 倍」は当てはめない）。手本の実物は Junkers Ju 52
  （長さ 18.9m・翼の幅 29.25m・高さ 4.5m）。胴は実物の長さ ÷ 1.65（`vehicles.length_units`）× 1.65m に描く。
  翼の幅と高さも実物の値に倍率を掛けない。
- 表の `length` は、その長さ（`length_of`）を STOP_LENGTH_MAX（16 = 1 升）で頭打ちにした値（#697）。本体は停留所の長さ（升の数 × 16）
  より長い車両を積まず、`pak256_airport`・大型の駐機場の停留所は 1 升（長くする手は見つかっていない）なので、16 を超えると旅客を積めない。
  絵の大きさ・基準点は `length_of` のまま（docs/airport.md・docs/standards.md の 4 章）。
- 描画位置は、胴の真ん中を基準点に置く。飛行機は車線のずれが無いので、道の中心に描く。
  大型機（#525）は #501 の判断 342、小型機は #560 の判断 407 で、胴の真ん中にそろえた（小型機は前は機首が基準点だった）。
- 翼の幅が 1 タイルを超えるので、512 のセルに描く（cell_size と位置合わせ -128,-128）。大型機は 1024 のセル（-384,-384）。
- 影は描かない。飛んでいる間の影は、本体が同じ絵を黒の半透明で地面に描く。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/vehicle/air/draw_aircraft.py
試験の印を重ねた絵（git に入れない。`--only <名前>` で 1 台だけ）:
    python -X utf8 objects/vehicle/air/draw_aircraft.py --marker --out build/air_marker
中型ジェット機（JET。#678）だけを試しに書き出す:
    python -X utf8 objects/vehicle/air/draw_aircraft.py --only pak256_airliner_jet --out build/air_jet
プロペラの旅客機の世代 2（PROP。#697）だけを試しに書き出す:
    python -X utf8 objects/vehicle/air/draw_aircraft.py --only pak256_airliner_prop --out build/air_prop
"""
import argparse
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import vehicle_art  # noqa: E402
import vehicles as V  # noqa: E402

CELL = 512
PAD = (CELL - V.CELL) // 2
SS = vehicle_art.SS

SKIN = (196, 202, 210)
WING = (178, 186, 196)
TAIL = (60, 96, 140)
ENGINE = (88, 90, 98)
BLADE = (52, 52, 56)  # プロペラ（仕様の dict の PROP と名前を分ける）
GLASS = (58, 72, 88)
WHEEL = (38, 38, 42)

# 値は pak128 の Junkers Ju 52 の機能上の数値（docs/airport.md の表）。登場年だけ pak256 の開始年。runningcost だけ手本の 65 から 55 に下げた（#731）
SPEC = dict(
    name="pak256_airliner", dir="airliner", stem="airliner", engine_type="diesel", sound="pak256_airplane.wav",
    payload=18, speed=211, power=1599, weight=7, gear=50, cost=2110146, runningcost=55, intro_year=1930,
    retire_year=1936,  # L*（90 升）が 100% を超え始める年（1936 年 3 月。後継は 1935 年の DC-3。docs/vehicle-eras.md の 3.5。#732。#697 では 1957 年、#678 では 1965 年だった）
    real_length_m=18.9, real_span_m=29.25,  # Junkers Ju 52 の実物の長さと翼の幅
)


# 表の length の上限。1 升（16）。停留所に積めるのは、停留所の長さに収まる車両だけ（本体の convoi_t::hat_gehalten）で、
# 飛行機の停留所は 1 升（行き止まり型で、長くする手は見つかっていない）。絵は length_of の実物の長さで描く（#697）
STOP_LENGTH_MAX = 16


def length_of(spec=SPEC):
    """実物の長さ ÷ 1.65 を丸めた升の数（絵の胴の長さ。表の length ではない）。"""
    return V.length_units(spec["real_length_m"])


def table_length(spec=SPEC):
    """表の length: 絵の長さ（length_of）を 1 升（STOP_LENGTH_MAX）で頭打ちにした値。"""
    return min(length_of(spec), STOP_LENGTH_MAX)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


class Plane:
    """機首から後ろ向きの距離 a（m）・右向きの距離 s（m）・高さ z（m）で描く。基準点は機首から ref（m）後ろ。"""

    def __init__(self, direction, cell=CELL, ref=0.0):
        self.cell, self.pad, self.ref = cell, (cell - V.CELL) // 2, ref
        self.img = Image.new("RGBA", (cell * SS, cell * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.hx, self.hy = V.HEADING[direction]
        self.rx, self.ry = -self.hy, self.hx

    def ground(self, a, s):
        a -= self.ref
        x = (-self.hx * a + self.rx * s) / V.M_PER_TILE
        y = (-self.hy * a + self.ry * s) / V.M_PER_TILE
        return x, y

    def scr(self, a, s, z):
        x, y = self.ground(a, s)
        sx, sy = V.to_screen(x, y, z)
        return (sx + self.pad) * SS, (sy + self.pad) * SS

    def poly(self, pts, colour):
        self.d.polygon([self.scr(*p) for p in pts], fill=colour)

    def depth(self, a, s):
        """画面の手前ほど大きい。"""
        x, y = self.ground(a, s)
        return x + y

    def tube(self, a0, a1, w0, w1, z0, z1, colour, at=0.0):
        """前後で太さが変わる筒（a0 が前、w は幅の半分、at は中心の左右の位置）。見える側面・端の面と上の面を描く。"""
        cx, cy = self.ground((a0 + a1) / 2, at)
        ring = [(a0, at + w0), (a0, at - w0), (a1, at - w1), (a1, at + w1)]  # 前の右・前の左・後の左・後の右
        for i, k in zip(range(4), (1.0, 0.86, 0.72, 0.86)):
            (pa, ps), (qa, qs) = ring[i], ring[(i + 1) % 4]
            p, q = self.ground(pa, ps), self.ground(qa, qs)
            nx, ny = q[1] - p[1], -(q[0] - p[0])
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            if nx * (mx - cx) + ny * (my - cy) < 0:
                nx, ny = -nx, -ny
            if nx + ny <= 1e-9:
                continue
            self.poly([(pa, ps, z0), (qa, qs, z0), (qa, qs, z1), (pa, ps, z1)], shade(colour, k))
        self.poly([(a, s, z1) for a, s in ring], shade(colour, 1.08))

    def tube2(self, a0, a1, w0, w1, zf, zb, colour, at=0.0):
        """tube と同じ筒で、高さ (下, 上) を前 zf と後 zb で変えられるもの。"""
        cx, cy = self.ground((a0 + a1) / 2, at)
        ring = [(a0, at + w0, zf), (a0, at - w0, zf), (a1, at - w1, zb), (a1, at + w1, zb)]
        for i, k in zip(range(4), (1.0, 0.86, 0.72, 0.86)):
            (pa, ps, pz), (qa, qs, qz) = ring[i], ring[(i + 1) % 4]
            g, h = self.ground(pa, ps), self.ground(qa, qs)
            nx, ny = h[1] - g[1], -(h[0] - g[0])
            mx, my = (g[0] + h[0]) / 2, (g[1] + h[1]) / 2
            if nx * (mx - cx) + ny * (my - cy) < 0:
                nx, ny = -nx, -ny
            if nx + ny <= 1e-9:
                continue
            self.poly([(pa, ps, pz[0]), (qa, qs, qz[0]), (qa, qs, qz[1]), (pa, ps, pz[1])], shade(colour, k))
        self.poly([(a, s, z[1]) for a, s, z in ring], shade(colour, 1.08))

    def mark(self, length, half):
        """試験の印: 胴の長さ length（m）・翼の幅の半分 half（m）の枠と基準点。"""
        corners = [self.scr(a, s, 0.0) for a, s in ((0.0, half), (0.0, -half), (length, -half), (length, half))]
        vehicle_art.draw_marker(self.d, corners, self.scr(self.ref, 0.0, 0.0))

    def finish(self):
        return vehicle_art.finish(self.img, self.cell)


def draw_cell(direction, marker=False):
    """1 方向のセル（512x512、RGBA）。"""
    length = length_of() * V.M_PER_UNIT  # 胴の長さ（m）
    p = Plane(direction, ref=length / 2)  # 胴の真ん中が基準点（#560。大型機と同じ）
    half = SPEC["real_span_m"] / 2
    wing_z = 1.1
    # プロペラはエンジンの前にある。前が奥を向く向き（w・n・nw）ではエンジンや胴に隠れるので、先に描く
    prop_behind = p.hx + p.hy < -1e-9

    def prop(a, s, z0, z1):
        p.poly([(a, s - 1.45, z0), (a, s + 1.45, z0), (a, s + 1.45, z1), (a, s - 1.45, z1)], BLADE)

    def wing_prop(sign):
        prop(length * 0.19, sign * half * 0.30, wing_z + 0.1, wing_z + 0.4)

    if prop_behind:
        prop(-0.05, 0.0, 1.6, 1.9)  # 機首

    # 車輪（主脚 2 つと尾輪）
    for a, s in ((length * 0.30, 2.6), (length * 0.30, -2.6), (length * 0.92, 0.0)):
        p.tube(a - 0.6, a + 0.6, 0.35, 0.35, 0.0, 0.9, WHEEL, at=s)

    # 主翼（低翼）。左右を奥から
    for sign in sorted((1, -1), key=lambda s: p.depth(length * 0.36, s * half / 2)):
        if prop_behind:
            wing_prop(sign)
        p.poly([(length * 0.24, 0.0, wing_z), (length * 0.36, sign * half, wing_z),
                (length * 0.46, sign * half, wing_z), (length * 0.50, 0.0, wing_z)], shade(WING, 1.0 if sign > 0 else 0.94))
        # 翼のエンジンとプロペラ
        s = sign * half * 0.30
        p.tube(length * 0.20, length * 0.38, 0.65, 0.55, wing_z - 0.3, wing_z + 0.8, ENGINE, at=s)
        if not prop_behind:
            wing_prop(sign)

    # 胴（機首から尾まで 3 つ）。奥の部分から描く
    parts = [
        (0.0, length * 0.14, 0.7, 1.15, 0.8, 2.6),
        (length * 0.14, length * 0.66, 1.15, 1.15, 0.8, 3.0),
        (length * 0.66, length, 1.15, 0.3, 1.3, 2.6),
    ]
    for a0, a1, w0, w1, z0, z1 in sorted(parts, key=lambda q: p.depth((q[0] + q[1]) / 2, 0.0)):
        p.tube(a0, a1, w0, w1, z0, z1, SKIN)
    # 窓（見える側の列）と操縦席
    side = 1 if p.depth(length * 0.4, 1.5) > p.depth(length * 0.4, -1.5) else -1
    for i in range(6):
        a = length * (0.24 + i * 0.07)
        p.poly([(a, side * 1.17, 1.9), (a + length * 0.035, side * 1.17, 1.9),
                (a + length * 0.035, side * 1.17, 2.5), (a, side * 1.17, 2.5)], GLASS)
    p.poly([(length * 0.10, 0.9, 2.7), (length * 0.10, -0.9, 2.7), (length * 0.16, -1.0, 3.05), (length * 0.16, 1.0, 3.05)], GLASS)
    # 機首のエンジンとプロペラ
    p.tube(0.0, length * 0.06, 0.65, 0.7, 1.1, 2.3, ENGINE)
    if not prop_behind:
        prop(-0.05, 0.0, 1.6, 1.9)

    # 水平尾翼と垂直尾翼
    for sign in sorted((1, -1), key=lambda s: p.depth(length * 0.9, s * half * 0.2)):
        p.poly([(length * 0.82, 0.0, 2.3), (length * 0.90, sign * half * 0.34, 2.3),
                (length * 0.98, sign * half * 0.34, 2.3), (length * 0.99, 0.0, 2.3)], shade(WING, 0.96))
    p.poly([(length * 0.80, 0.0, 2.5), (length * 0.92, 0.0, 4.5), (length * 0.99, 0.0, 4.5), (length, 0.0, 2.5)], TAIL)
    if marker:
        p.mark(length, half)
    return p.finish()


# 大型機（#525）。777-300ER 級の実物の寸法（長さ 73.9m・翼の幅 64.8m・高さ 18.5m）。値は pak128 の Boeing 777-300 の機能上の数値（判断 381）。runningcost だけ手本の 1994 から 1440 に下げた（#731）
LARGE = dict(
    name="pak256_airliner_large", dir="airliner_large", stem="airliner_large", cell=1024,
    engine_type="diesel", sound="pak256_airplane.wav",
    payload=450, speed=905, power=30200, weight=161, gear=80, cost=170830700, runningcost=1440, intro_year=1998,
    retire_year=2021,  # L*（90 升）が 100% を超え始める年（2020 年 8 月。後継は 2018 年の A350-900。docs/vehicle-eras.md の 3.5。#732）
    real_length_m=73.9, real_span_m=64.8, real_height_m=18.5,
)
NACELLE = (150, 156, 166)

# 中型の広胴機（#732 の見本）。1974 年ごろの Airbus A300B4 級の実物の寸法（長さ 53.62m・翼の幅 44.84m・高さ 16.53m）。
# 値は pak128 の Airbus A300-B4 の機能上の数値。登場年は窓をつなぐために 1975 年にした。runningcost だけ手本の 1518 から 1060 に下げた（#731 と同じ決まり。#732）
A300 = dict(
    name="pak256_airliner_a300", dir="airliner_a300", stem="airliner_a300", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav", family="large",
    yaml_comment="# 中型の広胴機（A300B4 級・胴の真ん中が基準点。#732）。値は pak128 の Airbus A300-B4 の機能上の数値。登場年を 1975 年に、runningcost だけ 1518 → 1060 に（登場年の L*（90 升）80%。#731 と同じ決まり。docs/airport.md）。",
    payload=266, speed=913, power=13500, weight=90, gear=75, cost=115664600, runningcost=1060, intro_year=1975,
    retire_year=2004,  # L*（90 升）が 100% を超え始める年。後継は 1998 年の大型旅客機（docs/vehicle-eras.md の 3.5。#732）
    real_length_m=53.62, real_span_m=44.84, real_height_m=16.53,
    tail=(214, 128, 40), r=2.8, z0=2.0, engine_k=0.7, engine_s=6.9, chord=10.0, stab_half=8.0, stab_chord=0.8,
)


def draw_large_cell(direction, spec=LARGE, marker=False):
    """大型機の 1 方向のセル（1024x1024、RGBA）。胴の真ん中が基準点。双発・低翼・後退翼の広胴機の仮の形。"""
    length = length_of(spec) * V.M_PER_UNIT
    p = Plane(direction, cell=spec["cell"], ref=length / 2)
    half = spec["real_span_m"] / 2
    top = spec["real_height_m"]
    r, z0 = spec.get("r", 3.1), spec.get("z0", 2.4)  # 胴の半径と、胴の下の高さ
    ek = spec.get("engine_k", 1.0)  # エンジンの太さの倍率（大型機は 1.0）
    zc = z0 + r

    def near(s):
        """右（s > 0）が手前か。"""
        return p.depth(length * 0.5, s) > p.depth(length * 0.5, -s)

    order = sorted((1, -1), key=lambda s: p.depth(length * 0.5, s * 5))  # 奥の側から

    # 脚（主脚 2 つと前脚）
    for a, s in ((length * 0.54, 5.5), (length * 0.54, -5.5), (length * 0.11, 0.0)):
        p.tube(a - 1.6, a + 1.6, 0.6, 0.6, 0.0, 1.4, WHEEL, at=s)

    # 吸気口は前の面。前が手前を向く向き（s・se・e）だけ見える
    front_visible = p.hx + p.hy > 1e-9

    def engine(sign):
        """翼の下に吊るすエンジン。前の縁（横 9.8m で機首から約 31.5m）にかぶせ、上は翼の下。"""
        s = sign * spec.get("engine_s", 9.8)
        a0, a1 = length * 0.36, length * 0.45
        p.tube(a0, a1, 1.9 * ek, 1.6 * ek, z0 - 1.8 * ek, z0 + 1.0, NACELLE, at=s)
        p.tube(a0 + 1.0, a1 - 0.5, 0.35, 0.35, z0 + 1.0, z0 + 1.6, WING, at=s)  # 柱（パイロン）
        if front_visible:
            p.poly([(a0 - 0.05, s - 1.5 * ek, z0 - 1.5 * ek), (a0 - 0.05, s + 1.5 * ek, z0 - 1.5 * ek),
                    (a0 - 0.05, s + 1.5 * ek, z0 + 0.7), (a0 - 0.05, s - 1.5 * ek, z0 + 0.7)], ENGINE)

    def wing(sign):
        engine(sign)  # 翼より下にあるので、翼より先に描く
        root, tip = length * 0.37, length * 0.37 + (half - r) * 0.62
        chord = spec.get("chord", 13.5)
        p.poly([(root, sign * r, z0 + 1.0), (tip, sign * half, z0 + 3.0),
                (tip + 3.4, sign * half, z0 + 3.0), (root + chord, sign * r, z0 + 1.0)], shade(WING, 1.0 if sign > 0 else 0.94))

    def stab(sign):
        root = length * 0.85
        sh, sc = spec.get("stab_half", 10.7), spec.get("stab_chord", 1.0)
        p.poly([(root, sign * 1.2, zc + 1.0), (root + 7.0 * sc, sign * sh, zc + 2.0),
                (root + 9.5 * sc, sign * sh, zc + 2.0), (root + 8.5 * sc, sign * 1.2, zc + 1.0)], shade(WING, 0.96))

    wing(order[0])
    stab(order[0])
    # 胴（機首・胴・尾の 3 つ）。奥の部分から描く
    parts = [
        (0.0, 6.5, 1.4, r, z0 + 1.0, zc + r - 0.4),
        (6.5, length * 0.78, r, r, z0, zc + r),
        (length * 0.78, length, r, 0.7, z0 + 2.4, zc + r),
    ]
    for a0, a1, w0, w1, b, c in sorted(parts, key=lambda q: p.depth((q[0] + q[1]) / 2, 0.0)):
        p.tube(a0, a1, w0, w1, b, c, SKIN)
    # 窓の列（見える側）と操縦席
    side = 1 if near(1) else -1
    p.poly([(8.0, side * (r + 0.02), zc + 0.6), (length * 0.76, side * (r + 0.02), zc + 0.6),
            (length * 0.76, side * (r + 0.02), zc + 1.1), (8.0, side * (r + 0.02), zc + 1.1)], GLASS)
    p.poly([(3.2, 1.6, zc + r - 0.6), (3.2, -1.6, zc + r - 0.6), (5.6, -2.4, zc + r - 0.1), (5.6, 2.4, zc + r - 0.1)], GLASS)
    wing(order[1])
    stab(order[1])
    # 垂直尾翼
    p.poly([(length * 0.79, 0.0, zc + r), (length * 0.92, 0.0, top), (length * 0.97, 0.0, top), (length, 0.0, zc + r)], spec.get("tail", TAIL))
    if marker:
        p.mark(length, half)
    return p.finish()


# 中型のジェット旅客機（#678）。1958 年ごろの Boeing 707-120 級の実物の寸法（長さ 44.07m・翼の幅 39.9m・高さ 12.93m）。
# 値は pak128 の Boeing 707-120 の機能上の数値。速さだけ 972 → 880km/h に下げた（今の大型旅客機 905km/h より遅くする。issue #678）。runningcost も手本の 1945 から 1250 に下げた（#731）
JET = dict(
    name="pak256_airliner_jet", dir="airliner_jet", stem="airliner_jet", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    payload=179, speed=880, power=10500, weight=56, gear=70, cost=122154700, runningcost=1250, intro_year=1958,
    retire_year=1967,  # L*（90 升）が 100% を超え始める年（1966 年 9 月。後継は 1966 年の 727-100。docs/vehicle-eras.md の 3.5。#732）
    real_length_m=44.07, real_span_m=39.9, real_height_m=12.93,
)
JET_SKIN = (204, 209, 216)  # 銀の胴
JET_TAIL = (178, 54, 46)  # 尾翼（大型機の TAIL と分ける赤）
JET_STRIPE = (36, 78, 168)  # 窓の下の青の帯
JET_NACELLE = (166, 172, 182)


def _hull(pts):
    """点の凸包（反時計回り）。"""
    pts = sorted(set(pts))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for q in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 0:
            lower.pop()
        lower.append(q)
    for q in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 0:
            upper.pop()
        upper.append(q)
    return lower[:-1] + upper[:-1]


def draw_jet_cell(direction, spec=JET, marker=False):
    """中型ジェット機の 1 方向のセル（512x512、RGBA）。胴の真ん中が基準点。
    細めの円筒の胴・後退翼（35 度）の低翼・翼の下に吊るす 4 発・低い水平尾翼の通常尾翼の仮の形。"""
    length = length_of(spec) * V.M_PER_UNIT
    p = Plane(direction, cell=spec["cell"], ref=length / 2)
    half = spec["real_span_m"] / 2
    top = spec["real_height_m"]
    r, z0 = 1.88, 1.9  # 胴の半径（直径 3.76m）と、胴の下の高さ
    zc, zt = z0 + r, z0 + 2 * r  # 胴の中心と上の高さ

    def near(s):
        """右（s > 0）が手前か。"""
        return p.depth(length * 0.5, s) > p.depth(length * 0.5, -s)

    order = sorted((1, -1), key=lambda s: p.depth(length * 0.5, s * 5))  # 奥の側から
    sides_level = abs(p.depth(length * 0.5, 5) - p.depth(length * 0.5, -5)) < 1e-9  # 左右が同じ深さ（機首が画面の縦）
    front_visible = p.hx + p.hy > 1e-9  # 前が手前を向く向き（s・se・e）

    tube2 = p.tube2

    # 主翼: 前の縁 le(s)・弦 chord(s)・高さ wz(s)（上反角 7 度）。前の縁の後退は 37 度（1/4 弦で約 35 度）
    sweep, root_chord, tip_chord = 0.75, 9.6, 2.6
    wing_le0 = 16.0

    def le(s):
        return wing_le0 + (abs(s) - r) * sweep

    def chord(s):
        return root_chord + (tip_chord - root_chord) * (abs(s) - r) / (half - r)

    def wz(s):
        return z0 + 0.5 + (abs(s) - r) * 0.123

    # エンジン（JT3C 級の細長いナセル）。内側と外側。翼の前の縁から前へ突き出し、柱（パイロン）で翼の下に吊る
    pods = (7.0, 12.3)
    pod_len, pod_w, pod_h = 6.2, 0.72, 1.35

    def pod(s):
        nf = le(s) - 3.0  # ナセルの前
        ntop = wz(s) - 0.6
        return nf, ntop

    def engine(s):
        nf, ntop = pod(s)
        p.tube(nf, nf + pod_len, pod_w, pod_w * 0.75, ntop - pod_h, ntop, JET_NACELLE, at=s)
        if front_visible:
            p.poly([(nf - 0.02, s - pod_w * 0.7, ntop - pod_h + 0.2), (nf - 0.02, s + pod_w * 0.7, ntop - pod_h + 0.2),
                    (nf - 0.02, s + pod_w * 0.7, ntop - 0.2), (nf - 0.02, s - pod_w * 0.7, ntop - 0.2)], ENGINE)
        # 柱: ナセルの上から翼の下へ。翼の前の縁より前は斜めに下がり、翼の無い所で翼の高さに浮かない
        a_le = le(s)
        tube2(nf + 1.4, a_le, 0.2, 0.2, (ntop - 0.05, ntop + 0.1), (ntop - 0.05, wz(s)), WING, at=s)
        p.tube(a_le, a_le + 2.0, 0.2, 0.2, ntop - 0.05, wz(s), WING, at=s)

    def gear(s, a):
        top_z = wz(s) if s else z0 + 0.2
        p.tube(a - 0.12, a + 0.12, 0.12, 0.12, 0.6, top_z, WHEEL, at=s)  # 脚
        p.tube(a - 0.55, a + 0.55, 0.35 if s else 0.25, 0.35 if s else 0.25, 0.0, 1.1, WHEEL, at=s)  # 車輪

    main_a = 24.6  # 主脚（翼の付け根の後ろの縁の近く）

    def wing(sign):
        """片側の翼とエンジンと主脚。エンジンは奥から、主脚はエンジンより胴に近いので後で、翼は上にあるので最後。"""
        for s in sorted((sign * pods[0], sign * pods[1]), key=lambda q: p.depth(le(q), q)):
            engine(s)
        gear(sign * 3.2, main_a)
        tip = sign * half
        p.poly([(le(r), sign * r, wz(r)), (le(tip), tip, wz(tip)),
                (le(tip) + chord(tip), tip, wz(tip)), (le(r) + chord(r), sign * r, wz(r))],
               shade(WING, 1.0 if sign > 0 else 0.94))

    # 水平尾翼（胴の低めに付ける。後退 35 度・上反角 7 度）
    st_root, st_half, st_rc, st_tc = 36.6, 6.8, 4.6, 1.6

    def stab(sign):
        rs, ts = sign * 0.9, sign * st_half
        za, zb = zc + 0.25, zc + 0.25 + (st_half - 0.9) * 0.123
        tle = st_root + (st_half - 0.9) * 0.70
        p.poly([(st_root, rs, za), (tle, ts, zb), (tle + st_tc, ts, zb), (st_root + st_rc, rs, za)],
               shade(WING, 0.96 if sign > 0 else 0.90))

    # 胴: 丸い機首（3 つ）・円筒・上がっていく尾（2 つ）。(前, 後, 前の幅, 後の幅, 前の (下, 上), 後の (下, 上))
    parts = [
        (0.0, 1.0, 0.5, 1.15, (zc - 0.75, zc + 0.45), (z0 + 0.45, zt - 0.6)),
        (1.0, 2.8, 1.15, 1.65, (z0 + 0.45, zt - 0.6), (z0 + 0.12, zt - 0.18)),
        (2.8, 5.5, 1.65, r, (z0 + 0.12, zt - 0.18), (z0, zt)),
        (5.5, 31.0, r, r, (z0, zt), (z0, zt)),
        (31.0, 38.0, r, 1.3, (z0, zt), (z0 + 1.55, zt - 0.1)),
        (38.0, length, 1.3, 0.38, (z0 + 1.55, zt - 0.1), (zc + 0.55, zc + 1.3)),
    ]

    def fuselage():
        for a0, a1, w0, w1, zf, zb in sorted(parts, key=lambda q: p.depth((q[0] + q[1]) / 2, 0.0)):
            tube2(a0, a1, w0, w1, zf, zb, JET_SKIN)
        if not sides_level:
            side = 1 if near(1) else -1
            sw = side * (r + 0.02)
            # 窓の列と、その下の青の帯
            p.poly([(6.5, sw, zc + 0.35), (31.0, sw, zc + 0.35), (31.0, sw, zc + 0.85), (6.5, sw, zc + 0.85)], GLASS)
            p.poly([(5.5, sw, zc - 0.25), (31.0, sw, zc - 0.25), (31.0, sw, zc + 0.08), (5.5, sw, zc + 0.08)], JET_STRIPE)
        # 操縦席の窓（機首の上の斜めの面）
        p.poly([(2.7, 1.25, zt - 0.5), (2.7, -1.25, zt - 0.5), (3.9, -1.55, zt - 0.12), (3.9, 1.55, zt - 0.12)], GLASS)

    def fin():
        """垂直尾翼（後退 40 度）。厚みのある板として、両面の点の凸包を塗り、手前の面を重ねる。
        機首が画面の縦の向き（se・nw）だけは大型機（draw_large_cell）と同じく厚みの無い板にする。端から見て 1 本の細い線になり、
        仕上げ（vehicle_art.finish の半透明を切る所）でほぼ消え、胴の上に棒として立たない（ユーザーの指示。大型機と見た目をそろえる）。"""
        prof = [(33.0, zt - 0.02, 0.32), (length - 0.25, zc + 1.25, 0.18), (42.4, top, 0.1), (39.4, top, 0.1)]
        if sides_level:
            p.poly([(a, 0.0, z) for a, z, t in prof], JET_TAIL)
            return
        hull = _hull([p.scr(a, s * t, z) for a, z, t in prof for s in (1, -1)])
        p.d.polygon(hull, fill=shade(JET_TAIL, 0.78))
        sgn = 1 if near(1) else -1
        p.poly([(a, sgn * t, z) for a, z, t in prof], JET_TAIL)

    # 描く順: 奥の側の翼と水平尾翼 → 胴 → 手前の側。尾翼と主翼は、前が手前を向くときは尾翼が奥なので尾翼を先に
    gear(0.0, 5.6)  # 前脚（胴の下）
    if front_visible:
        stab(order[0])
        wing(order[0])
        fuselage()
        if not sides_level:
            fin()
        stab(order[1])
        wing(order[1])
        if sides_level:  # se: 大型機と同じく尾翼を最後に描く
            fin()
    else:
        wing(order[0])
        stab(order[0])
        fuselage()
        wing(order[1])
        fin()
        stab(order[1])
    if marker:
        p.mark(length, half)
    return p.finish()


# プロペラの旅客機の世代 2（#697）。1947 年ごろの Douglas DC-6 級の実物の寸法（長さ 32.18m・翼の幅 35.81m・高さ 8.66m）。
# 値は pak128 の Douglas DC-6 の機能上の数値（速さは手本のまま）。runningcost だけ手本の 700 から 560 に下げた（#731）
PROP = dict(
    name="pak256_airliner_prop", dir="airliner_prop", stem="airliner_prop", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    payload=102, speed=507, power=6800, weight=25, gear=65, cost=18562300, runningcost=560, intro_year=1947,
    retire_year=1953,  # L*（90 升）が 100% を超え始める年（1953 年 3 月。後継は 1952 年の Comet・1958 年の jet。docs/vehicle-eras.md の 3.5。#732。#697 では 1965 年だった）
    real_length_m=32.18, real_span_m=35.81, real_height_m=8.66,
)
PROP_SKIN = (206, 210, 216)  # 銀の胴
PROP_TAIL = (44, 122, 78)  # 尾翼（小型機・大型機の青、中型ジェットの赤と分ける緑）
PROP_STRIPE = (36, 108, 66)  # 窓の下の緑の帯
PROP_NACELLE = (170, 176, 186)


def draw_prop_cell(direction, spec=PROP, marker=False):
    """プロペラの旅客機（DC-6 級）の 1 方向のセル（512x512、RGBA）。胴の真ん中が基準点。
    円筒の胴・ほぼ真っ直ぐで先が細い低翼・翼に 4 発のレシプロエンジン（3 枚羽根）・通常尾翼・前輪式の三車輪の仮の形。"""
    length = length_of(spec) * V.M_PER_UNIT
    p = Plane(direction, cell=spec["cell"], ref=length / 2)
    half = spec["real_span_m"] / 2
    top = spec["real_height_m"]
    r, z0 = 1.7, 1.9  # 胴の半径（直径 3.4m）と、胴の下の高さ
    zc, zt = z0 + r, z0 + 2 * r

    def near(s):
        """右（s > 0）が手前か。"""
        return p.depth(length * 0.5, s) > p.depth(length * 0.5, -s)

    order = sorted((1, -1), key=lambda s: p.depth(length * 0.5, s * 5))  # 奥の側から
    sides_level = abs(p.depth(length * 0.5, 5) - p.depth(length * 0.5, -5)) < 1e-9  # 左右が同じ深さ（機首が画面の縦）
    front_visible = p.hx + p.hy > 1e-9  # 前が手前を向く向き（s・se・e）
    prop_behind = p.hx + p.hy < -1e-9  # 前が奥を向く向き（n・nw・w）。プロペラはナセルや翼に隠れるので先に描く
    edge_on = not front_visible and not prop_behind  # 機首が画面の横（sw・ne）。プロペラの円盤が真横になる

    # 主翼: 前の縁 le(s)・弦 chord(s)・高さ wz(s)（上反角 6 度）。前の縁はわずかに後退し、先が細い
    wing_le0, root_chord, tip_chord = 11.6, 5.8, 2.2

    def le(s):
        return wing_le0 + (abs(s) - r) * 0.06

    def chord(s):
        return root_chord + (tip_chord - root_chord) * (abs(s) - r) / (half - r)

    def wz(s):
        return z0 + 0.45 + (abs(s) - r) * 0.11

    # エンジン（内側と外側）。ナセルは翼の前の縁から前へ突き出し、翼を上下に貫く。翼より下を先に、上を翼の後に描く
    pods = (4.9, 9.4)
    prop_r = 1.95  # プロペラの半径（直径 3.9m）

    def nacelle(s):
        """(前, 胴の中心の高さ, 後)。"""
        nf = le(s) - 3.3
        nb = le(s) + chord(s) + (0.8 if abs(s) < 7 else -0.2)
        return nf, wz(s) - 0.15, nb

    def nacelle_part(s, upper):
        nf, zn, nb = nacelle(s)
        w = wz(s)
        if upper:
            p.tube(nf, nf + 3.0, 0.62, 0.76, w, zn + 0.7, PROP_NACELLE, at=s)
            p.tube2(nf + 3.0, nb, 0.76, 0.3, (w, zn + 0.7), (w, w + 0.12), PROP_NACELLE, at=s)
        else:
            p.tube(nf, nf + 3.0, 0.62, 0.76, zn - 0.75, w, PROP_NACELLE, at=s)
            p.tube2(nf + 3.0, nb, 0.76, 0.3, (zn - 0.75, w), (zn - 0.2, w), PROP_NACELLE, at=s)
            if front_visible:  # 星形エンジンの前の面（カウルの口）
                p.poly([(nf - 0.02, s - 0.5, zn - 0.5), (nf - 0.02, s + 0.5, zn - 0.5),
                        (nf - 0.02, s + 0.5, zn + 0.5), (nf - 0.02, s - 0.5, zn + 0.5)], ENGINE)

    def propeller(s):
        """3 枚羽根のプロペラとスピナー。羽根は機首の向きに垂直な面（a 一定）の板。
        機首が画面の横の向き（sw・ne）だけは円盤が真横になり、幅が無くなって仕上げで消えるので、ピッチ（前後の縁を ±0.15m ずらす）を付ける。"""
        nf, zn, _ = nacelle(s)
        a = nf - 0.25
        pitch = 0.15 if edge_on else 0.0
        for deg in (90, 210, 330):
            t = math.radians(deg)
            c, sn = math.cos(t), math.sin(t)
            pts = []
            for rr, ww in ((0.3, 0.16), (prop_r, 0.1)):
                pts.append((a - pitch, rr * c - ww * sn, rr * sn + ww * c))
            for rr, ww in ((prop_r, 0.1), (0.3, 0.16)):
                pts.append((a + pitch, rr * c + ww * sn, rr * sn - ww * c))
            p.poly([(pa, s + u, zn + v) for pa, u, v in pts], BLADE)
        p.tube2(nf - 0.55, nf, 0.12, 0.4, (zn - 0.12, zn + 0.12), (zn - 0.4, zn + 0.4), shade(PROP_NACELLE, 0.85), at=s)

    def gear(s, a):
        top_z = (nacelle(s)[1] - 0.7) if s else z0 + 0.2
        p.tube(a - 0.12, a + 0.12, 0.12, 0.12, 0.6, top_z, WHEEL, at=s)  # 脚
        p.tube(a - 0.55, a + 0.55, 0.35 if s else 0.25, 0.35 if s else 0.25, 0.0, 1.1, WHEEL, at=s)  # 車輪

    def wing(sign):
        """片側の翼・ナセル・プロペラ・主脚（主脚は内側のナセルの下）。"""
        pods_s = sorted((sign * pods[0], sign * pods[1]), key=lambda q: p.depth(le(q), q))
        if prop_behind:
            for s in pods_s:
                propeller(s)
        gear(sign * pods[0], le(pods[0]) + 1.8)
        for s in pods_s:
            nacelle_part(s, upper=False)
        tip = sign * half
        p.poly([(le(r), sign * r, wz(r)), (le(tip), tip, wz(tip)),
                (le(tip) + chord(tip), tip, wz(tip)), (le(r) + chord(r), sign * r, wz(r))],
               shade(WING, 1.0 if sign > 0 else 0.94))
        for s in pods_s:
            nacelle_part(s, upper=True)
        if not prop_behind:
            for s in pods_s:
                propeller(s)

    # 水平尾翼（胴の中ほどの高さ。わずかに後退し、先が細い）
    st_root, st_half, st_rc, st_tc = 27.6, 7.0, 4.0, 1.8

    def stab(sign):
        rs, ts = sign * 1.0, sign * st_half
        za, zb = zc + 0.3, zc + 0.3 + (st_half - 1.0) * 0.06
        tle = st_root + (st_half - 1.0) * 0.25
        p.poly([(st_root, rs, za), (tle, ts, zb), (tle + st_tc, ts, zb), (st_root + st_rc, rs, za)],
               shade(WING, 0.96 if sign > 0 else 0.90))

    # 胴: 丸い機首（3 つ）・円筒・絞っていく尾（2 つ）。(前, 後, 前の幅, 後の幅, 前の (下, 上), 後の (下, 上))
    parts = [
        (0.0, 0.8, 0.55, 1.15, (zc - 0.6, zc + 0.5), (z0 + 0.4, zt - 0.55)),
        (0.8, 2.2, 1.15, 1.55, (z0 + 0.4, zt - 0.55), (z0 + 0.1, zt - 0.15)),
        (2.2, 4.0, 1.55, r, (z0 + 0.1, zt - 0.15), (z0, zt)),
        (4.0, 21.5, r, r, (z0, zt), (z0, zt)),
        (21.5, 28.0, r, 1.1, (z0, zt), (z0 + 1.2, zt - 0.1)),
        (28.0, length, 1.1, 0.3, (z0 + 1.2, zt - 0.1), (zc + 0.4, zc + 1.1)),
    ]

    def fuselage():
        for a0, a1, w0, w1, zf, zb in sorted(parts, key=lambda q: p.depth((q[0] + q[1]) / 2, 0.0)):
            p.tube2(a0, a1, w0, w1, zf, zb, PROP_SKIN)
        if not sides_level:
            side = 1 if near(1) else -1
            sw = side * (r + 0.02)
            # 窓（四角の列）と、その下の緑の帯（尾の絞りに沿って細くする）
            for i in range(16):
                a = 5.6 + i * 1.0
                p.poly([(a, sw, zc + 0.2), (a + 0.5, sw, zc + 0.2), (a + 0.5, sw, zc + 0.75), (a, sw, zc + 0.75)], GLASS)
            s2 = side * (r - (r - 1.1) * 4.5 / 6.5 + 0.02)
            p.poly([(4.0, sw, zc - 0.5), (21.5, sw, zc - 0.5), (26.0, s2, zc - 0.5),
                    (26.0, s2, zc - 0.05), (21.5, sw, zc - 0.05), (4.0, sw, zc - 0.05)], PROP_STRIPE)
        # 操縦席の窓（機首の上の斜めの面）
        p.poly([(1.3, 1.1, zt - 0.45), (1.3, -1.1, zt - 0.45), (2.3, -1.45, zt - 0.13), (2.3, 1.45, zt - 0.13)], GLASS)

    def fin():
        """垂直尾翼。中型ジェット（draw_jet_cell の fin）と同じ作り: 厚みのある板として両面の点の凸包を塗り、手前の面を重ねる。
        機首が画面の縦の向き（se・nw）だけは厚みの無い板にする（端から見て細い線になり、仕上げでほぼ消える）。"""
        prof = [(23.6, zt - 0.02, 0.28), (length - 0.15, zc + 1.0, 0.15), (31.4, top, 0.1), (29.3, top, 0.1)]
        if sides_level:
            p.poly([(a, 0.0, z) for a, z, t in prof], PROP_TAIL)
            return
        hull = _hull([p.scr(a, s * t, z) for a, z, t in prof for s in (1, -1)])
        p.d.polygon(hull, fill=shade(PROP_TAIL, 0.78))
        sgn = 1 if near(1) else -1
        p.poly([(a, sgn * t, z) for a, z, t in prof], PROP_TAIL)

    # 描く順は中型ジェットと同じ: 奥の側の翼と水平尾翼 → 胴 → 手前の側
    gear(0.0, 3.2)  # 前脚（胴の下）
    if front_visible:
        stab(order[0])
        wing(order[0])
        fuselage()
        if not sides_level:
            fin()
        stab(order[1])
        wing(order[1])
        if sides_level:
            fin()
    else:
        wing(order[0])
        stab(order[0])
        fuselage()
        wing(order[1])
        fin()
        stab(order[1])
    if marker:
        p.mark(length, half)
    return p.finish()


# ---------------- 足した機（#732）の共通の描き方 ----------------
# 世代を足す機（DC-3・Constellation・Comet・727・DC-10・MD-90）の仮の絵。spec["gen"] の値で形を変える 1 つの描き方。
# 今の 4 機（SPEC・PROP・JET・LARGE）の絵は変えない。A300・A350 は大型機（draw_large_cell）の寸法違い。
GEN_SKIN = (204, 208, 214)


def draw_gen_cell(direction, spec, marker=False):
    """足した機の 1 方向のセル（512x512、RGBA）。胴の真ん中が基準点。円筒の胴・低翼・尾翼の仮の形で、
    エンジンは spec["gen"]["engines"] の並び（kind: prop 翼のレシプロ / pod 翼の下のジェット / rear 胴の後ろの横 / tail 胴の後ろの上）で置く。"""
    g = spec["gen"]
    length = length_of(spec) * V.M_PER_UNIT
    p = Plane(direction, cell=spec["cell"], ref=length / 2)
    half = spec["real_span_m"] / 2
    top = spec["real_height_m"]
    r, z0 = g["r"], g["z0"]
    zc, zt = z0 + r, z0 + 2 * r
    skin, tail = g.get("skin", GEN_SKIN), g["tail"]

    def near(s):
        return p.depth(length * 0.5, s) > p.depth(length * 0.5, -s)

    order = sorted((1, -1), key=lambda s: p.depth(length * 0.5, s * 5))
    sides_level = abs(p.depth(length * 0.5, 5) - p.depth(length * 0.5, -5)) < 1e-9
    front_visible = p.hx + p.hy > 1e-9
    prop_behind = p.hx + p.hy < -1e-9
    edge_on = not front_visible and not prop_behind

    # 主翼: 前の縁 le(s)・弦 chord(s)・高さ wz(s)
    le0, sweep, rc, tc, dih = g["wing_le0"], g["sweep"], g["root_chord"], g["tip_chord"], g["dihedral"]

    def le(s):
        return le0 + (abs(s) - r) * sweep

    def chord(s):
        return rc + (tc - rc) * (abs(s) - r) / (half - r)

    def wz(s):
        return z0 + 0.5 + (abs(s) - r) * dih

    wing_eng = [e for e in g["engines"] if e["kind"] in ("prop", "pod")]
    rear_eng = [e for e in g["engines"] if e["kind"] == "rear"]
    tail_eng = [e for e in g["engines"] if e["kind"] == "tail"]

    def nacelle_front(e, s):
        return le(s) - e.get("fwd", 3.0)

    def prop_engine(e, sign, upper):
        s = sign * e["s"]
        nf = nacelle_front(e, s)
        w, zn = wz(s), wz(s) - 0.15
        nb = le(s) + chord(s) * 0.6
        rad = e.get("rad", 0.7)
        if upper:
            p.tube(nf, nf + 3.0, rad * 0.85, rad, w, zn + rad, PROP_NACELLE, at=s)
            p.tube2(nf + 3.0, nb, rad, rad * 0.4, (w, zn + rad), (w, w + 0.12), PROP_NACELLE, at=s)
        else:
            p.tube(nf, nf + 3.0, rad * 0.85, rad, zn - rad, w, PROP_NACELLE, at=s)
            p.tube2(nf + 3.0, nb, rad, rad * 0.4, (zn - rad, w), (zn - 0.2, w), PROP_NACELLE, at=s)
            if front_visible:
                p.poly([(nf - 0.02, s - rad * 0.7, zn - rad * 0.7), (nf - 0.02, s + rad * 0.7, zn - rad * 0.7),
                        (nf - 0.02, s + rad * 0.7, zn + rad * 0.7), (nf - 0.02, s - rad * 0.7, zn + rad * 0.7)], ENGINE)

    def propeller(e, sign):
        s = sign * e["s"]
        nf = nacelle_front(e, s)
        zn = wz(s) - 0.15
        pr = e.get("prop_r", 1.95)
        a = nf - 0.25
        pitch = 0.15 if edge_on else 0.0
        for deg in (90, 210, 330):
            t = math.radians(deg)
            c, sn = math.cos(t), math.sin(t)
            pts = []
            for rr, ww in ((0.3, 0.16), (pr, 0.1)):
                pts.append((a - pitch, rr * c - ww * sn, rr * sn + ww * c))
            for rr, ww in ((pr, 0.1), (0.3, 0.16)):
                pts.append((a + pitch, rr * c + ww * sn, rr * sn - ww * c))
            p.poly([(pa, s + u, zn + v) for pa, u, v in pts], BLADE)
        p.tube2(nf - 0.55, nf, 0.12, 0.4, (zn - 0.12, zn + 0.12), (zn - 0.4, zn + 0.4), shade(PROP_NACELLE, 0.85), at=s)

    def pod_engine(e, sign):
        s = sign * e["s"]
        rad, plen = e.get("rad", 0.8), e.get("len", 5.5)
        nf = le(s) - e.get("fwd", 2.6)
        ntop = wz(s) - 0.5
        p.tube(nf, nf + plen, rad, rad * 0.8, ntop - 2 * rad, ntop, JET_NACELLE, at=s)
        if front_visible:
            p.poly([(nf - 0.02, s - rad * 0.7, ntop - 2 * rad + 0.2), (nf - 0.02, s + rad * 0.7, ntop - 2 * rad + 0.2),
                    (nf - 0.02, s + rad * 0.7, ntop - 0.2), (nf - 0.02, s - rad * 0.7, ntop - 0.2)], ENGINE)
        p.tube2(nf + 1.2, le(s), 0.2, 0.2, (ntop - 0.05, ntop + 0.1), (ntop - 0.05, wz(s)), WING, at=s)
        p.tube(le(s), le(s) + 2.0, 0.2, 0.2, ntop - 0.05, wz(s), WING, at=s)

    def rear_engine(e, sign):
        """胴の後ろの横に付くエンジン（727・MD-90）。"""
        s = sign * (r + e["rad"] + 0.15)
        a0, a1, rad = length * e["a0"], length * e["a1"], e["rad"]
        zq = zc + e.get("dz", 0.6)
        p.tube(a0, a1, rad, rad * 0.8, zq - rad, zq + rad, JET_NACELLE, at=s)
        p.tube(a0 + 1.0, a0 + 3.5, 0.25, 0.25, zq - 0.3, zq + 0.2, WING, at=sign * (r + 0.05))  # 胴への柱
        if front_visible:
            p.poly([(a0 - 0.02, s - rad * 0.7, zq - rad * 0.7), (a0 - 0.02, s + rad * 0.7, zq - rad * 0.7),
                    (a0 - 0.02, s + rad * 0.7, zq + rad * 0.7), (a0 - 0.02, s - rad * 0.7, zq + rad * 0.7)], ENGINE)

    def tail_engine(e):
        """胴の後ろの上の真ん中のエンジン（727 は胴の上の吸気、DC-10 は垂直尾翼の根元）。"""
        a0, a1, rad = length * e["a0"], length * e["a1"], e["rad"]
        zq = zt + e.get("dz", 0.4)
        p.tube(a0, a1, rad, rad * 0.8, zq - rad, zq + rad, JET_NACELLE)
        if front_visible:
            p.poly([(a0 - 0.02, -rad * 0.7, zq - rad * 0.7), (a0 - 0.02, rad * 0.7, zq - rad * 0.7),
                    (a0 - 0.02, rad * 0.7, zq + rad * 0.7), (a0 - 0.02, -rad * 0.7, zq + rad * 0.7)], ENGINE)

    def gear(s, a, topz):
        p.tube(a - 0.12, a + 0.12, 0.12, 0.12, 0.6, topz, WHEEL, at=s)
        p.tube(a - 0.55, a + 0.55, 0.35 if s else 0.25, 0.35 if s else 0.25, 0.0, 1.1, WHEEL, at=s)

    main_a = le0 + g.get("main_gear", 2.2)
    gs = g.get("gear_s", 3.0)

    def wing(sign):
        engs = sorted([(e, sign * e["s"]) for e in wing_eng], key=lambda q: p.depth(le(q[1]), q[1]))
        if prop_behind:
            for e, _ in engs:
                if e["kind"] == "prop":
                    propeller(e, sign)
        gear(sign * gs, main_a, wz(gs) if gs else z0 + 0.2)
        for e, _ in engs:
            prop_engine(e, sign, upper=False) if e["kind"] == "prop" else pod_engine(e, sign)
        for e in rear_eng:
            rear_engine(e, sign)
        tip = sign * half
        p.poly([(le(r), sign * r, wz(r)), (le(tip), tip, wz(tip)),
                (le(tip) + chord(tip), tip, wz(tip)), (le(r) + chord(r), sign * r, wz(r))],
               shade(WING, 1.0 if sign > 0 else 0.94))
        for e, _ in engs:
            if e["kind"] == "prop":
                prop_engine(e, sign, upper=True)
        if not prop_behind:
            for e, _ in engs:
                if e["kind"] == "prop":
                    propeller(e, sign)

    st = g["stab"]
    st_root, st_half, st_rc, st_tc = length * st["a"], st["half"], st["rc"], st["tc"]
    st_z = top - 0.6 if st.get("t_tail") else zc + 0.3

    def stab(sign):
        rs, ts = sign * (0.3 if st.get("t_tail") else 0.9), sign * st_half
        za, zb = st_z, st_z + (0 if st.get("t_tail") else (st_half - 0.9) * st.get("dih", 0.06))
        tle = st_root + (st_half - 0.9) * st["sweep"]
        p.poly([(st_root, rs, za), (tle, ts, zb), (tle + st_tc, ts, zb), (st_root + st_rc, rs, za)],
               shade(WING, 0.96 if sign > 0 else 0.90))
        if g.get("end_fins"):  # 端板の垂直尾翼（Constellation の 3 枚尾翼）
            h = g["end_fins"]
            p.poly([(tle, ts, zb), (tle + st_tc + 0.8, ts, zb), (tle + st_tc + 0.3, ts, zb + h), (tle + 0.4, ts, zb + h)], tail)

    # 胴: 丸い機首（3 つ）・円筒・絞っていく尾（2 つ）
    k = r / 1.8
    tail0 = length * g.get("taper", 0.72)
    parts = [
        (0.0, 0.9 * k, 0.5 * k, 1.15 * k, (zc - 0.75 * k, zc + 0.45 * k), (z0 + 0.45 * k, zt - 0.6 * k)),
        (0.9 * k, 2.6 * k, 1.15 * k, 1.65 * k, (z0 + 0.45 * k, zt - 0.6 * k), (z0 + 0.12 * k, zt - 0.18 * k)),
        (2.6 * k, 5.0 * k, 1.65 * k, r, (z0 + 0.12 * k, zt - 0.18 * k), (z0, zt)),
        (5.0 * k, tail0, r, r, (z0, zt), (z0, zt)),
        (tail0, length * 0.9, r, r * 0.55, (z0, zt), (z0 + g.get("tail_up", 1.2), zt - 0.15)),
        (length * 0.9, length, r * 0.55, 0.3, (z0 + g.get("tail_up", 1.2), zt - 0.15), (zc + 0.3, zc + 1.0)),
    ]

    def fuselage():
        for a0, a1, w0, w1, zf, zb in sorted(parts, key=lambda q: p.depth((q[0] + q[1]) / 2, 0.0)):
            p.tube2(a0, a1, w0, w1, zf, zb, skin)
        if not sides_level:
            side = 1 if near(1) else -1
            sw = side * (r + 0.02)
            p.poly([(6.0 * k, sw, zc + 0.35), (tail0, sw, zc + 0.35), (tail0, sw, zc + 0.85), (6.0 * k, sw, zc + 0.85)], GLASS)
            if g.get("stripe"):
                p.poly([(5.0 * k, sw, zc - 0.25), (tail0, sw, zc - 0.25), (tail0, sw, zc + 0.08), (5.0 * k, sw, zc + 0.08)], g["stripe"])
        p.poly([(2.4 * k, 1.2 * k, zt - 0.5 * k), (2.4 * k, -1.2 * k, zt - 0.5 * k),
                (3.4 * k, -1.5 * k, zt - 0.12 * k), (3.4 * k, 1.5 * k, zt - 0.12 * k)], GLASS)

    def fin():
        for e in tail_eng:
            tail_engine(e)
        fa, fc = length * g["fin_a"], g["fin_chord"]
        prof = [(fa, zt - 0.02, 0.3), (length - 0.2, zc + 1.0, 0.16), (fa + fc * 0.8 + g.get("fin_sweep", 2.5), top, 0.1), (fa + g.get("fin_sweep", 2.5) - 0.4, top, 0.1)]
        if sides_level:
            p.poly([(a, 0.0, z) for a, z, t in prof], tail)
            return
        hull = _hull([p.scr(a, s * t, z) for a, z, t in prof for s in (1, -1)])
        p.d.polygon(hull, fill=shade(tail, 0.78))
        sgn = 1 if near(1) else -1
        p.poly([(a, sgn * t, z) for a, z, t in prof], tail)

    gear(0.0, 3.0 * k + 1.0, z0 + 0.2)  # 前脚
    if front_visible:
        stab(order[0])
        wing(order[0])
        fuselage()
        if not sides_level:
            fin()
        stab(order[1])
        wing(order[1])
        if sides_level:
            fin()
    else:
        wing(order[0])
        stab(order[0])
        fuselage()
        wing(order[1])
        fin()
        stab(order[1])
    if marker:
        p.mark(length, half)
    return p.finish()


def yaml_text(spec=SPEC):
    length = table_length(spec)
    stem = spec["stem"]
    cell = spec.get("cell", CELL)
    pad = (cell - V.CELL) // 2
    lines = [
        "# 旅客機（絵は仮）。この表と PNG は ../draw_aircraft.py が書き出す。直すときはスクリプトを直して流し直す。",
        spec["yaml_comment"] if "yaml_comment" in spec else
        "# 値は pak128 の Junkers Ju 52 の機能上の数値。runningcost だけ 65 → 55（#731。docs/airport.md）。" if spec is SPEC else
        "# 中型ジェット機（707-120 級・胴の真ん中が基準点。#678）。値は pak128 の Boeing 707-120 の機能上の数値。速さだけ 972 → 880km/h、runningcost だけ 1945 → 1250（#731。docs/airport.md）。" if spec is JET else
        "# プロペラの旅客機の世代 2（DC-6 級・胴の真ん中が基準点。#697）。値は pak128 の Douglas DC-6 の機能上の数値。runningcost だけ 700 → 560（#731。docs/airport.md）。" if spec is PROP else
        "# 大型機（777-300ER 級・胴の真ん中が基準点。#525）。値は pak128 の Boeing 777-300 の機能上の数値。runningcost だけ 1994 → 1440（#731。docs/airport.md）。",
        "obj: vehicle",
        f"name: {spec['name']}",
        "copyright: pak256.LongScale チーム",
        "waytype: air",
        f"cell_size: {cell}",
        "freight: Passagiere",
        f"payload: {spec['payload']}",
        *vehicle_art.drive_lines(spec),
        f"power: {spec['power']}",
        f"speed: {spec['speed']}",
        f"gear: {spec['gear']}",
        f"intro_year: {spec['intro_year']}",
        *([f"retire_year: {spec['retire_year']}"] if "retire_year" in spec else []),
        f"cost: {spec['cost']}",
        f"runningcost: {spec['runningcost']}",
        f"weight: {spec['weight']}",
        f"length: {length}" + ("  # 停留所（1 升）に積める上限。絵の胴は実物の長さ（docs/standards.md の 4 章）" if length < length_of(spec) else ""),
        "constraint:       # 1 機で飛ぶ（前にも後ろにもつながない）",
        "  prev: {0: none}",
        "  next: {0: none}",
        "emptyimage:       # 向きごとの絵（画像名,x の位置合わせ,y の位置合わせ）",
    ]
    for i, direction in enumerate(V.DIRECTIONS):
        lines.append(f"  {direction}: \"{stem}.0.{i},{-pad},{-pad}\"")
    return "\n".join(lines) + "\n"


def draw_sheet(spec=SPEC, marker=False):
    cell = spec.get("cell", CELL)
    draw = (draw_cell if spec is SPEC else draw_jet_cell if spec is JET else draw_prop_cell if spec is PROP
            else draw_gen_cell if "gen" in spec else draw_large_cell)  # 足した機（#732）: gen 付きは draw_gen_cell、ほかは大型機の寸法違い
    sheet = Image.new("RGBA", (cell * len(V.DIRECTIONS), cell), (0, 0, 0, 0))
    for i, direction in enumerate(V.DIRECTIONS):
        sheet.paste(draw(direction, marker=marker) if spec is SPEC else draw(direction, spec=spec, marker=marker), (i * cell, 0))
    return sheet


# ---------------- 足した機（#732）の仕様 ----------------
# 値は pak128 の同じ機の機能上の数値。登場年は、世代の窓をつなぐために pak256 の側で決めた（docs/airport.md）。runningcost は手本から下げた
# 物がある（登場年の L*（90 升）が 80% になる値。#731 と同じ決まり。MD-90 だけ手本のまま）。絵は仮（今の機と同じ PIL）。
A350 = dict(
    name="pak256_airliner_a350", dir="airliner_a350", stem="airliner_a350", cell=1024,
    engine_type="diesel", sound="pak256_airplane.wav",
    yaml_comment="# 大型の広胴機（A350-900 級・胴の真ん中が基準点。#732）。値は pak128 の Airbus A350-900 の機能上の数値。登場年を 2018 年に、runningcost だけ 1753 → 1060 に（登場年の L*（90 升）68%（ゲームの実測では 69%）。2021 年の基準の速さの跳ねの後も 100% 以下にするため。docs/airport.md）。",
    payload=420, speed=903, power=24650, weight=118, gear=80, cost=126493200, runningcost=1060, intro_year=2018,
    real_length_m=66.8, real_span_m=64.75, real_height_m=17.05,
    tail=(112, 168, 52), r=3.2, z0=2.4, engine_k=1.1, engine_s=10.8, chord=12.5, stab_half=10.4, stab_chord=0.95,
)
MD90 = dict(
    name="pak256_airliner_md90", dir="airliner_md90", stem="airliner_md90", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    yaml_comment="# 中型ジェット機（MD-90 級・胴の真ん中が基準点。#732）。値は pak128 の McDonnell Douglas MD-90 の機能上の数値のまま（手本の値で登場年の L*（90 升）が 72%）。登場年は pak128 の 1993 年。",
    payload=172, speed=811, power=8235, weight=35, gear=80, cost=38632150, runningcost=439, intro_year=1993,
    retire_year=2021,  # L*（90 升）が 100% を超え始める年（docs/airport.md。#732）
    real_length_m=46.5, real_span_m=32.87, real_height_m=9.33,
    gen=dict(r=1.98, z0=1.9, tail=(184, 56, 120), wing_le0=17.0, sweep=0.46, root_chord=7.6, tip_chord=2.2, dihedral=0.1,
             engines=[dict(kind="rear", rad=0.95, a0=0.74, a1=0.9, dz=0.4)],
             gear_s=3.0, main_gear=4.4, stab=dict(a=0.89, half=5.6, rc=3.6, tc=1.5, sweep=0.6, t_tail=True), fin_a=0.82, fin_chord=5.0,
             fin_sweep=3.4, stripe=(150, 40, 100), taper=0.74, tail_up=1.6),
)


COMET = dict(
    name="pak256_airliner_comet", dir="airliner_comet", stem="airliner_comet", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    yaml_comment="# ジェット機の最初の世代（Comet 級・胴の真ん中が基準点。#732）。値は pak128 の De Havilland Comet の機能上の数値。runningcost だけ 580 → 421 に（登場年の L*（90 升）80%。docs/airport.md）。",
    payload=56, speed=810, power=7200, weight=34, gear=70, cost=63855460, runningcost=421, intro_year=1952,
    retire_year=1960,  # 登場年の L*（90 升）80% から、100% を超え始める年（docs/airport.md。#732）
    real_length_m=28.35, real_span_m=35.0, real_height_m=8.7,
    gen=dict(r=1.5, z0=1.5, tail=(108, 72, 150), wing_le0=9.5, sweep=0.4, root_chord=6.0, tip_chord=2.4, dihedral=0.07,
             engines=[dict(kind="pod", s=3.6, rad=0.62, len=5.2, fwd=0.6), dict(kind="pod", s=5.4, rad=0.62, len=5.2, fwd=0.6)],
             gear_s=3.2, main_gear=3.2, stab=dict(a=0.86, half=4.8, rc=3.2, tc=1.4, sweep=0.5), fin_a=0.83, fin_chord=3.4,
             fin_sweep=2.4, stripe=(60, 40, 100), taper=0.72),
)
B727 = dict(
    name="pak256_airliner_727", dir="airliner_727", stem="airliner_727", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    yaml_comment="# 中型ジェット機（727-100 級・胴の真ん中が基準点。#732）。値は pak128 の Boeing 727-100 の機能上の数値。登場年を 1966 年に、runningcost だけ 1202 → 833 に（登場年の L*（90 升）80%。docs/airport.md）。",
    payload=149, speed=861, power=8000, weight=44, gear=75, cost=76034130, runningcost=833, intro_year=1966,
    retire_year=1971,  # 登場年の L*（90 升）80% から、100% を超え始める年（docs/airport.md。#732）
    real_length_m=40.59, real_span_m=32.92, real_height_m=10.36,
    gen=dict(r=1.88, z0=1.9, tail=(34, 140, 150), wing_le0=15.0, sweep=0.62, root_chord=7.8, tip_chord=2.4, dihedral=0.1,
             engines=[dict(kind="rear", rad=0.85, a0=0.74, a1=0.88, dz=0.5), dict(kind="tail", rad=0.8, a0=0.82, a1=0.95, dz=0.1)],
             gear_s=3.0, main_gear=4.4, stab=dict(a=0.88, half=5.8, rc=3.8, tc=1.5, sweep=0.7, t_tail=True), fin_a=0.8, fin_chord=5.4,
             fin_sweep=3.6, stripe=(20, 90, 100), taper=0.7, tail_up=1.6),
)
DC10 = dict(
    name="pak256_airliner_dc10", dir="airliner_dc10", stem="airliner_dc10", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    yaml_comment="# 広胴の 3 発機（DC-10 級・胴の真ん中が基準点。#732）。値は pak128 の McDonnell Douglas DC-10 の機能上の数値。runningcost だけ 1614 → 1168 に（登場年の L*（90 升）80%。docs/airport.md）。",
    payload=250, speed=908, power=20500, weight=109, gear=80, cost=146814200, runningcost=1168, intro_year=1971,
    retire_year=1976,  # 登場年の L*（90 升）80% から、100% を超え始める年（docs/airport.md。#732）
    real_length_m=55.5, real_span_m=47.34, real_height_m=17.7,
    gen=dict(r=3.0, z0=2.2, tail=(126, 90, 56), wing_le0=19.0, sweep=0.66, root_chord=10.5, tip_chord=3.0, dihedral=0.1,
             engines=[dict(kind="pod", s=10.5, rad=1.3, len=6.5, fwd=3.2), dict(kind="tail", rad=1.3, a0=0.79, a1=0.95, dz=1.0)],
             gear_s=5.0, main_gear=5.0, stab=dict(a=0.88, half=8.2, rc=5.0, tc=2.0, sweep=0.6), fin_a=0.8, fin_chord=7.0,
             fin_sweep=3.8, stripe=(100, 70, 40), taper=0.78, tail_up=1.8),
)

DC3 = dict(
    name="pak256_airliner_dc3", dir="airliner_dc3", stem="airliner_dc3", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    yaml_comment="# プロペラの旅客機の世代（DC-3 級・胴の真ん中が基準点。#732）。値は pak128 の Douglas DC-3 の機能上の数値。登場年を 1935 年に、runningcost だけ 143 → 122 に（登場年の L*（90 升）80%。docs/airport.md）。",
    payload=32, speed=274, power=1790, weight=9, gear=55, cost=3359493, runningcost=122, intro_year=1935,
    retire_year=1942,  # 登場年の L*（90 升）80% から、100% を超え始める年（docs/airport.md。#732）
    real_length_m=19.66, real_span_m=28.96, real_height_m=5.16,
    gen=dict(r=1.15, z0=1.1, tail=(150, 30, 80), wing_le0=6.4, sweep=0.04, root_chord=4.6, tip_chord=2.0, dihedral=0.06,
             engines=[dict(kind="prop", s=3.9, rad=0.6, prop_r=1.65, fwd=2.6)], gear_s=3.9, main_gear=1.2,
             stab=dict(a=0.82, half=3.5, rc=2.6, tc=1.3, sweep=0.15), fin_a=0.8, fin_chord=3.0, fin_sweep=1.2, taper=0.6, tail_up=0.8),
)
CONSTELLATION = dict(
    name="pak256_airliner_constellation", dir="airliner_constellation", stem="airliner_constellation", cell=512,
    engine_type="diesel", sound="pak256_airplane.wav",
    yaml_comment="# プロペラの旅客機の世代（Constellation 級・胴の真ん中が基準点。#732）。値は pak128 の Lockheed Constellation の機能上の数値。登場年を 1942 年に、runningcost だけ 547 → 454 に（登場年の L*（90 升）80%。docs/airport.md）。",
    payload=62, speed=547, power=9700, weight=36, gear=60, cost=27784230, runningcost=454, intro_year=1942,
    retire_year=1948,  # 登場年の L*（90 升）80% から、100% を超え始める年（docs/airport.md。#732）
    real_length_m=29.03, real_span_m=37.49, real_height_m=7.19,
    gen=dict(r=1.65, z0=1.4, tail=(206, 170, 56), wing_le0=10.0, sweep=0.1, root_chord=5.4, tip_chord=2.2, dihedral=0.08,
             engines=[dict(kind="prop", s=4.8, rad=0.7, prop_r=1.8, fwd=3.0), dict(kind="prop", s=9.2, rad=0.7, prop_r=1.8, fwd=3.0)],
             gear_s=4.8, main_gear=1.8, stab=dict(a=0.86, half=5.4, rc=3.4, tc=1.5, sweep=0.2), fin_a=0.84, fin_chord=3.2,
             end_fins=3.0, taper=0.7, tail_up=1.0, stripe=(150, 40, 40)),
)

PRODUCTION = (SPEC, LARGE, JET, PROP, A300, A350, DC3, CONSTELLATION, COMET, B727, DC10, MD90)


def main():
    ap = argparse.ArgumentParser()
    vehicle_art.add_trial_args(ap)
    args = ap.parse_args()
    specs = vehicle_art.select(PRODUCTION, args.only)
    for spec in specs:
        out = args.out or os.path.join(HERE, spec["dir"])
        os.makedirs(out, exist_ok=True)
        draw_sheet(spec, args.marker).save(os.path.join(out, spec["stem"] + ".png"))
        with open(os.path.join(out, spec["stem"] + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(yaml_text(spec))
        print("wrote", os.path.join(out, spec["stem"] + ".png"))


if __name__ == "__main__":
    main()
