"""船（旅客船・貨物船・大型フェリー）の絵と表を書き出す（docs/vehicles.md の「船」・#154）。MIT License。絵は仮（多角形を押し出した物）。

長さと描画位置は tools/vehicles.py の決まりと site/spec/ship.md で決める。船は水路の中心に描く（本体の左側通行のずれは
道路の車両だけ）。喫水線は地面の高さ（水面）。船は大きいセル（512・768）の真ん中に 256 のセルの絵を置く形で描く。
基準点は中型船も大型船も胴の真ん中で、船体はそこから前と後ろへ半分ずつ伸びる（大型船は #538、中型船は #559）。
- 中型船: 実物比例で `length` = 実物の長さ（m）÷ 1.65。512 のセル（-128,-128）。
- 大型船: 長さ・幅・高さとも実物の 0.47 倍。768 のセル（-256,-256）。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/vehicle/water/draw_ships.py
試験の印を重ねた絵（git に入れない。`--only <名前>` で 1 台だけ）:
    python -X utf8 objects/vehicle/water/draw_ships.py --marker --out build/ship_marker
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import vehicle_art  # noqa: E402
import vehicles as V  # noqa: E402
from specialcolors import safe  # noqa: E402

SS = vehicle_art.SS
VIEW = (1.0, 1.0)  # 見る側（画面の手前 = x + y の大きい側）

WHITE = (232, 232, 226)
DECK = (168, 142, 108)
GLASS = (58, 72, 88)
COAL = (34, 34, 38)
HOLD = (96, 74, 62)

# 船の表。値は pak128 の同じ種類を手本にした（docs/vehicles.md の「船」）。ただし旅客船 3 種の runningcost は収支のレンジに合わせて下げた（#720）。
# hull: 船体の色と高さ（m）。house: 甲板の上の箱。(船首からの始め, 終わり（長さに対する割合）, 幅の割合, 下, 上（m）, 壁の色, 屋根の色, 窓)
# 大型船の width_m・高さは描く値（実物の 0.47 倍）。real_length_m は実物の長さで、scale を掛けて描く。
# ほかの項目: cell（セルの大きさ。既定 512）、bow（とがる部分の長さの割合。既定 0.2）、deck（甲板の色）。
VEHICLES = [
    {
        "name": "pak256_ferry", "dir": "ferry", "stem": "ferry", "title": "旅客船",
        "real_length_m": 30.0, "width_m": 7.0,
        "engine_type": "diesel", "sound": "pak256_ship.wav", "smoke": "pak256_smoke_ship",
        "freight": "Passagiere", "payload": 310, "power": 510, "speed": 26, "gear": 200,
        "weight": 345, "cost": 1507848, "runningcost": 676, "fixed_cost": 200, "intro_year": 1930, "retire_year": 1958,
        "hull_z": 1.6, "hull": (44, 84, 140), "stripe": (206, 70, 52),
        "house": [
            (0.30, 0.86, 0.80, 1.6, 4.0, WHITE, (190, 192, 186), True),
            (0.38, 0.58, 0.56, 4.0, 5.8, WHITE, (170, 60, 52), True),  # 操舵室
        ],
        "funnel": (0.68, 0.76, 0.30, 4.0, 6.6, (206, 70, 52), (60, 60, 64)),
    },
    {
        "name": "pak256_cargo_ship", "dir": "cargo_ship", "stem": "cargo_ship", "title": "貨物船",
        "real_length_m": 36.0, "width_m": 8.0,
        "engine_type": "diesel", "sound": "pak256_ship.wav", "smoke": "pak256_smoke_ship",
        "freight": "Kohle", "payload": 200, "power": 3800, "speed": 20, "gear": 100,
        "weight": 680, "cost": 3438700, "runningcost": 764, "intro_year": 1930,
        "hull_z": 1.8, "hull": (86, 48, 44), "stripe": (40, 40, 44),
        "hold": (0.16, 0.72, 0.74),  # (始め, 終わり, 幅の割合)。積んだ絵は石炭の山
        "house": [
            (0.75, 0.94, 0.78, 1.8, 4.2, WHITE, (118, 124, 132), True),
        ],
        "funnel": (0.88, 0.93, 0.22, 4.2, 6.0, (40, 40, 44), (60, 60, 64)),
        "freight_image": True,
    },
    {
        # 値の手本は pak128 の RMS_Baltic（docs/vehicles.md の「値の手本」）。幅は実物 27m の 0.47 倍
        "name": "pak256_large_ferry", "dir": "large_ferry", "stem": "large_ferry", "title": "大型フェリー",
        "real_length_m": 224.5, "scale": 0.47, "width_m": 12.7, "cell": 768, "bow": 0.152,
        "engine_type": "diesel", "sound": "pak256_ship.wav", "smoke": "pak256_smoke_ship",
        "freight": "Passagiere", "payload": 1200, "power": 2400, "speed": 29, "gear": 100,
        "weight": 990, "cost": 12070600, "runningcost": 3170, "fixed_cost": 3000, "intro_year": 1930, "retire_year": 1958,
        "hull_z": 5.0, "hull": (28, 76, 84), "stripe": (224, 140, 40), "deck": (150, 154, 150),
        "house": [
            (0.123, 0.947, 0.94, 5.0, 7.8, WHITE, (188, 192, 190), True),
            (0.161, 0.795, 0.86, 7.8, 10.4, WHITE, (188, 192, 190), True),
            (0.180, 0.265, 0.96, 10.4, 12.4, WHITE, (90, 110, 130), True),  # 船橋
            (0.379, 0.587, 0.60, 10.4, 11.6, WHITE, (188, 192, 190), True),
            (0.270, 0.277, 0.06, 10.4, 17.0, (200, 200, 196), (200, 200, 196), False),  # マスト
            (0.653, 0.710, 0.36, 15.0, 15.8, (40, 42, 46), (40, 42, 46), False),  # 煙突の頭
        ],
        "funnel": (0.644, 0.720, 0.40, 10.4, 15.0, (224, 140, 40), (40, 42, 46)),
    },
    {
        # 値の手本は pak128 の Gripsholm（1925〜1966。docs/vehicles.md の「値の手本」）。実物 175m・幅 22.6m の 0.47 倍
        "name": "pak256_liner", "dir": "liner", "stem": "liner", "title": "大型客船（世代 2）",
        "real_length_m": 175.0, "scale": 0.47, "width_m": 10.6, "cell": 768, "bow": 0.16,
        "engine_type": "diesel", "sound": "pak256_ship.wav", "smoke": "pak256_smoke_ship",
        "freight": "Passagiere", "payload": 1900, "power": 6800, "speed": 32, "gear": 100,
        "weight": 1075, "cost": 33826100, "runningcost": 4910, "fixed_cost": 4000, "intro_year": 1950,
        "hull_z": 4.2, "hull": (26, 28, 38), "stripe": (150, 38, 34), "deck": (150, 130, 104),
        "house": [
            (0.14, 0.93, 0.92, 4.2, 6.4, WHITE, (188, 192, 190), True),
            (0.20, 0.84, 0.84, 6.4, 8.6, WHITE, (188, 192, 190), True),
            (0.24, 0.72, 0.70, 8.6, 10.2, WHITE, (188, 192, 190), True),
            (0.24, 0.33, 0.70, 10.2, 12.0, WHITE, (90, 110, 130), True),  # 船橋
            (0.285, 0.291, 0.05, 12.0, 15.6, (200, 200, 196), (200, 200, 196), False),  # マスト
        ],
        "funnel": (0.50, 0.62, 0.36, 10.2, 14.6, (214, 176, 96), (30, 30, 34)),
    },
]


def length_of(spec):
    return V.length_units(spec["real_length_m"] * spec.get("scale", 1))


def cell_of(spec):
    return spec.get("cell", 512)


def pad_of(spec):
    """256 のセルの座標を大きいセルの真ん中へ置くときのずれ。"""
    return (cell_of(spec) - 256) // 2


def shift_of(spec):
    """基準点（胴の真ん中）が船首の先から後ろへ何 m か。"""
    return length_of(spec) * V.M_PER_UNIT / 2


def hull_of(spec):
    length = length_of(spec) * V.M_PER_UNIT
    return outline(0.0, length, spec["width_m"] / 2, bow=length * spec.get("bow", 0.2))


class Frame:
    """船の座標（前からの長さ m, 右への距離 m, 高さ m）を、セルの画面の座標にする。"""

    def __init__(self, spec, direction):
        self.h = V.HEADING[direction]
        self.r = (-self.h[1], self.h[0])
        self.pad = pad_of(spec)
        self.shift = shift_of(spec)

    def ground(self, back_m, side_m):
        hx, hy = self.h
        rx, ry = self.r
        back_m -= self.shift
        return (-hx * back_m + rx * side_m) / V.M_PER_TILE, (-hy * back_m + ry * side_m) / V.M_PER_TILE

    def P(self, pt, z):
        x, y = self.ground(*pt)
        sx, sy = V.to_screen(x, y, z)
        return (sx + self.pad) * SS, (sy + self.pad) * SS

    def depth(self, pt):
        x, y = self.ground(*pt)
        return x + y


def outline(back0, back1, half, bow=0.0):
    """上から見た輪郭（前からの長さ, 右への距離）。bow（m）> 0 なら、前の端をとがらせる。右回り。"""
    if bow:
        return [(back0, 0.0), (back0 + bow * 0.5, half * 0.7), (back0 + bow, half), (back1, half * 0.92),
                (back1, -half * 0.92), (back0 + bow, -half), (back0 + bow * 0.5, -half * 0.7)]
    return [(back0, half), (back1, half), (back1, -half), (back0, -half)]


def extrude(dr, fr, pts, z0, z1, wall, top, stripe=None, windows=False):
    """多角形を z0〜z1 に押し出す。見える側面（外向きの法線が手前を向く面）を奥から塗り、最後に上の面。"""
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    cg = fr.ground(cx, cy)
    faces = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        ga, gb = fr.ground(*a), fr.ground(*b)
        ex, ey = gb[0] - ga[0], gb[1] - ga[1]
        nx, ny = ey, -ex
        mx, my = (ga[0] + gb[0]) / 2, (ga[1] + gb[1]) / 2
        if nx * (mx - cg[0]) + ny * (my - cg[1]) < 0:
            nx, ny = -nx, -ny
        norm = (nx * nx + ny * ny) ** 0.5 or 1.0
        nx, ny = nx / norm, ny / norm
        if nx * VIEW[0] + ny * VIEW[1] <= 0:
            continue
        # 光は左上から。左下（+y）を向く面は明るく、右下（+x）を向く面は暗く
        k = 0.74 + 0.28 * max(0.0, ny) - 0.0 * max(0.0, nx)
        faces.append((mx + my, a, b, k))
    for _, a, b, k in sorted(faces):
        quad = [fr.P(a, z0), fr.P(b, z0), fr.P(b, z1), fr.P(a, z1)]
        dr.polygon(quad, fill=safe(c * k for c in wall) + (255,))
        if stripe:
            zm = z0 + (z1 - z0) * 0.28
            dr.polygon([fr.P(a, z0), fr.P(b, z0), fr.P(b, zm), fr.P(a, zm)], fill=safe(c * k for c in stripe) + (255,))
        if windows:
            n = max(1, int(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 / 2.0))
            zl, zh = z0 + (z1 - z0) * 0.42, z0 + (z1 - z0) * 0.74
            for i in range(n):
                p0 = tuple(a[j] + (b[j] - a[j]) * (i + 0.2) / n for j in (0, 1))
                p1 = tuple(a[j] + (b[j] - a[j]) * (i + 0.8) / n for j in (0, 1))
                dr.polygon([fr.P(p0, zl), fr.P(p1, zl), fr.P(p1, zh), fr.P(p0, zh)], fill=GLASS + (255,))
    dr.polygon([fr.P(p, z1) for p in pts], fill=safe(top) + (255,))


def boxes(spec, loaded):
    """甲板より上の物。(輪郭, 下, 上, 壁の色, 上の色, 窓)。"""
    length = length_of(spec) * V.M_PER_UNIT
    half = spec["width_m"] / 2
    z = spec["hull_z"]
    out = []
    if "hold" in spec:
        a, b, w = spec["hold"]
        out.append((outline(a * length, b * length, half * w), z, z + 0.6, spec["hull"], HOLD, False))
        if loaded:
            out.append((outline(a * length + 1.0, b * length - 1.0, half * w * 0.8), z + 0.6, z + 1.5, COAL, COAL, False))
    for a, b, w, z0, z1, wall, roof, win in spec["house"]:
        out.append((outline(a * length, b * length, half * w), z0, z1, wall, roof, win))
    a, b, w, z0, z1, wall, roof = spec["funnel"]
    out.append((outline(a * length, b * length, half * w), z0, z1, wall, roof, False))
    return out


def draw_cell(spec, direction, loaded=False, marker=False):
    cell = cell_of(spec)
    im = Image.new("RGBA", (cell * SS, cell * SS), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    fr = Frame(spec, direction)
    extrude(dr, fr, hull_of(spec), 0.0, spec["hull_z"], spec["hull"], spec.get("deck", DECK), stripe=spec["stripe"])

    def key(box):
        pts, z0 = box[0], box[1]
        c = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        return z0, fr.depth(c)

    # 下の段（甲板に載る物）から上の段へ、同じ段は奥から描く
    for pts, z0, z1, wall, roof, win in sorted(boxes(spec, loaded), key=key):
        extrude(dr, fr, pts, z0, z1, wall, roof, windows=win)

    if marker:
        back, half = length_of(spec) * V.M_PER_UNIT, spec["width_m"] / 2
        corners = [fr.P(p, 0.0) for p in ((0.0, half), (0.0, -half), (back, -half), (back, half))]
        vehicle_art.draw_marker(dr, corners, fr.P((shift_of(spec), 0.0), 0.0))
    return vehicle_art.finish(im, cell, channel=2)


def sheet_rows(spec):
    return 2 if spec.get("freight_image") else 1


def draw_sheet(spec, marker=False):
    cell = cell_of(spec)
    sheet = Image.new("RGBA", (cell * len(V.DIRECTIONS), cell * sheet_rows(spec)), (0, 0, 0, 0))
    for row in range(sheet_rows(spec)):
        for i, direction in enumerate(V.DIRECTIONS):
            sheet.paste(draw_cell(spec, direction, loaded=bool(row), marker=marker), (i * cell, row * cell))
    return sheet


def yaml_lines(spec):
    stem = spec["stem"]
    length = length_of(spec)
    pad = pad_of(spec)
    scale = f"大型船は実物の {spec['scale']:g} 倍" if "scale" in spec else "船は実物比例"
    lines = [
        f"# {spec['title']}（絵は仮）。この表と PNG は draw_ships.py が書き出す。直すときはスクリプトを直して流し直す。",
        f"# 実物 {spec['real_length_m']:g}m。{scale}で、length {length}（docs/standards.md の 4 章「船・飛行機」）。",
        "# 値は pak128 の同じ種類の船の機能上の数値に合わせた（docs/vehicles.md の「船」）。",
        "obj: vehicle",
        f"name: {spec['name']}",
        "copyright: pak256.LongScale チーム",
        "waytype: water",
        f"freight: {spec['freight']}",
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
        *([f"fixed_cost: {spec['fixed_cost']}"] if "fixed_cost" in spec else []),
        f"length: {length}",
        f"cell_size: {cell_of(spec)}",
        "emptyimage:       # 向きごとの絵" + ("（0 行 = 空）" if spec.get("freight_image") else ""),
    ]
    for i, direction in enumerate(V.DIRECTIONS):
        lines.append(f"  {direction}: {stem}.0.{i},-{pad},-{pad}")
    lines += vehicle_art.freight_lines(lambda row, i: f"{stem}.{row}.{i},-{pad},-{pad}", has_image=spec.get("freight_image"))
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    vehicle_art.add_trial_args(ap)
    args = ap.parse_args()
    for spec in vehicle_art.select(VEHICLES, args.only):
        out = args.out or os.path.join(HERE, spec["dir"])
        os.makedirs(out, exist_ok=True)
        draw_sheet(spec, args.marker).save(os.path.join(out, spec["stem"] + ".png"))
        with open(os.path.join(out, spec["stem"] + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(yaml_lines(spec))
        print("wrote", spec["name"])


if __name__ == "__main__":
    main()
