"""旅客機の絵と表を書き出す（docs/airport.md・#155）。MIT License。
絵は仮（多角形を組んだ 3 発の単葉機と、双発の広胴機）で、見た目は後から描き直す。他の pak の絵は使わない。

- 大きさは実物比例（docs/standards.md の 4 章「船・飛行機」。車両の「手本の 2 倍」は当てはめない）。手本の実物は Junkers Ju 52
  （長さ 18.9m・翼の幅 29.25m・高さ 4.5m）。`length` は実物の長さ ÷ 1.65（`vehicles.length_units`）で、胴は `length` × 1.65m に描く。
  翼の幅と高さも実物の値に倍率を掛けない。
- 描画位置は、胴の真ん中を基準点に置く。飛行機は車線のずれが無いので、道の中心に描く。
  大型機（#525）は #501 の判断 342、小型機は #560 の判断 407 で、胴の真ん中にそろえた（小型機は前は機首が基準点だった）。
- 翼の幅が 1 タイルを超えるので、512 のセルに描く（cell_size と位置合わせ -128,-128）。大型機は 1024 のセル（-384,-384）。
- 影は描かない。飛んでいる間の影は、本体が同じ絵を黒の半透明で地面に描く。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/vehicle/air/draw_aircraft.py
試験の印を重ねた絵（git に入れない。`--only <名前>` で 1 台だけ）:
    python -X utf8 objects/vehicle/air/draw_aircraft.py --marker --out build/air_marker
"""
import argparse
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
PROP = (52, 52, 56)
GLASS = (58, 72, 88)
WHEEL = (38, 38, 42)

# 値は pak128 の Junkers Ju 52 の機能上の数値（docs/airport.md の表）。登場年だけ pak256 の開始年
SPEC = dict(
    name="pak256_airliner", dir="airliner", stem="airliner", engine_type="diesel", sound="pak256_airplane.wav",
    payload=18, speed=211, power=1599, weight=7, gear=50, cost=2110146, runningcost=65, intro_year=1930,
    real_length_m=18.9, real_span_m=29.25,  # Junkers Ju 52 の実物の長さと翼の幅
)


def length_of(spec=SPEC):
    return V.length_units(spec["real_length_m"])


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
        p.poly([(a, s - 1.45, z0), (a, s + 1.45, z0), (a, s + 1.45, z1), (a, s - 1.45, z1)], PROP)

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


# 大型機（#525）。777-300ER 級の実物の寸法（長さ 73.9m・翼の幅 64.8m・高さ 18.5m）。値は pak128 の Boeing 777-300 の機能上の数値（判断 381）
LARGE = dict(
    name="pak256_airliner_large", dir="airliner_large", stem="airliner_large", cell=1024,
    engine_type="diesel", sound="pak256_airplane.wav",
    payload=450, speed=905, power=30200, weight=161, gear=80, cost=170830700, runningcost=1994, intro_year=1998,
    real_length_m=73.9, real_span_m=64.8, real_height_m=18.5,
)
NACELLE = (150, 156, 166)


def draw_large_cell(direction, spec=LARGE, marker=False):
    """大型機の 1 方向のセル（1024x1024、RGBA）。胴の真ん中が基準点。双発・低翼・後退翼の広胴機の仮の形。"""
    length = length_of(spec) * V.M_PER_UNIT
    p = Plane(direction, cell=spec["cell"], ref=length / 2)
    half = spec["real_span_m"] / 2
    top = spec["real_height_m"]
    r, z0 = 3.1, 2.4  # 胴の半径と、胴の下の高さ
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
        s = sign * 9.8
        a0, a1 = length * 0.36, length * 0.45
        p.tube(a0, a1, 1.9, 1.6, z0 - 1.8, z0 + 1.0, NACELLE, at=s)
        p.tube(a0 + 1.0, a1 - 0.5, 0.35, 0.35, z0 + 1.0, z0 + 1.6, WING, at=s)  # 柱（パイロン）
        if front_visible:
            p.poly([(a0 - 0.05, s - 1.5, z0 - 1.5), (a0 - 0.05, s + 1.5, z0 - 1.5),
                    (a0 - 0.05, s + 1.5, z0 + 0.7), (a0 - 0.05, s - 1.5, z0 + 0.7)], ENGINE)

    def wing(sign):
        engine(sign)  # 翼より下にあるので、翼より先に描く
        root, tip = length * 0.37, length * 0.37 + (half - r) * 0.62
        p.poly([(root, sign * r, z0 + 1.0), (tip, sign * half, z0 + 3.0),
                (tip + 3.4, sign * half, z0 + 3.0), (root + 13.5, sign * r, z0 + 1.0)], shade(WING, 1.0 if sign > 0 else 0.94))

    def stab(sign):
        root = length * 0.85
        p.poly([(root, sign * 1.2, zc + 1.0), (root + 7.0, sign * 10.7, zc + 2.0),
                (root + 9.5, sign * 10.7, zc + 2.0), (root + 8.5, sign * 1.2, zc + 1.0)], shade(WING, 0.96))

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
    p.poly([(length * 0.79, 0.0, zc + r), (length * 0.92, 0.0, top), (length * 0.97, 0.0, top), (length, 0.0, zc + r)], TAIL)
    if marker:
        p.mark(length, half)
    return p.finish()


def yaml_text(spec=SPEC):
    length = length_of(spec)
    stem = spec["stem"]
    cell = spec.get("cell", CELL)
    pad = (cell - V.CELL) // 2
    lines = [
        "# 旅客機（絵は仮）。この表と PNG は ../draw_aircraft.py が書き出す。直すときはスクリプトを直して流し直す。",
        "# 値は pak128 の Junkers Ju 52 の機能上の数値（docs/airport.md）。" if spec is SPEC else
        "# 大型機（777-300ER 級・胴の真ん中が基準点。#525）。値は pak128 の Boeing 777-300 の機能上の数値（docs/airport.md）。",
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
        f"cost: {spec['cost']}",
        f"runningcost: {spec['runningcost']}",
        f"weight: {spec['weight']}",
        f"length: {length}",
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
    draw = draw_cell if spec is SPEC else draw_large_cell
    sheet = Image.new("RGBA", (cell * len(V.DIRECTIONS), cell), (0, 0, 0, 0))
    for i, direction in enumerate(V.DIRECTIONS):
        sheet.paste(draw(direction, marker=marker), (i * cell, 0))
    return sheet


def main():
    ap = argparse.ArgumentParser()
    vehicle_art.add_trial_args(ap)
    args = ap.parse_args()
    for spec in vehicle_art.select((SPEC, LARGE), args.only):
        out = args.out or os.path.join(HERE, spec["dir"])
        os.makedirs(out, exist_ok=True)
        draw_sheet(spec, args.marker).save(os.path.join(out, spec["stem"] + ".png"))
        with open(os.path.join(out, spec["stem"] + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(yaml_text(spec))
        print("wrote", os.path.join(out, spec["stem"] + ".png"))


if __name__ == "__main__":
    main()
