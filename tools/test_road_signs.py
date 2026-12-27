"""道路の信号機と標識の表と絵の検査（docs/signals.md・#1278）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import os
import sys
import unittest

import yaml
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "objects", "signal"))
import road_sign_layout as L  # noqa: E402
import signal_layout  # noqa: E402

FOLDER = os.path.join(ROOT, "objects", "signal", "road_sign")
CLEAR = (231, 255, 255)
# 名前: (本体の働きのキー, 建設費と維持費, 登場年)
SPECS = {
    "pak256_road_traffic_light": ({}, 500, 1900),
    "pak256_road_oneway": ({"single_way": 1}, 500, 1900),
    "pak256_road_choose": ({"free_route": 1}, 1500, 1900),
    "pak256_road_end_of_choose": ({"end_of_choose": 1}, 1500, 1900),
    "pak256_road_min_speed_60": ({"min_speed": 60}, 500, 1957),
    "pak256_road_private": ({"is_private": 1}, 8000, 1900),
}
FLAGS = ("single_way", "free_route", "end_of_choose", "min_speed", "is_private", "is_signal")
# 信号機の番号ごとに面が見える腕と、組 0〜3 のときの色（実装の表を使わず、ここに書く）
SEEN_ARMS = {0: "s", 1: "", 2: "e", 3: "", 4: "se", 5: "", 6: "e", 7: "s"}
ARM_COLOURS = {"s": "RGRY", "e": "GRYR"}
# 一方通行の diagonal[0..7] で、手前から見える面の色（画面の縦の斜め道の 0・7 は逆の向きの車の面）
ONEWAY_DIAGONAL = "赤青青青青青青赤"


def tables():
    for spec in L.SIGNS:
        with open(os.path.join(FOLDER, spec["key"] + ".yaml"), encoding="utf-8") as f:
            yield spec, yaml.safe_load(f)


def sheet(spec):
    with Image.open(os.path.join(FOLDER, spec["key"] + ".png")) as im:
        return im.convert("RGB")


def cell(im, row, col):
    return im.crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256))


class RoadSignTest(unittest.TestCase):
    def test_found(self):
        self.assertEqual(sorted(d["name"] for _, d in tables()), sorted(SPECS))
        self.assertEqual(sorted(f for f in os.listdir(FOLDER) if f.endswith(".yaml")), sorted(s["key"] + ".yaml" for s in L.SIGNS))

    def test_keys_cost_and_year(self):
        for spec, d in tables():
            keys, cost, intro = SPECS[d["name"]]
            self.assertEqual({k: int(d[k]) for k in FLAGS if k in d}, keys, d["name"])
            self.assertEqual((int(d["cost"]), int(d["maintenance"])), (cost, cost), d["name"])
            self.assertEqual((d["intro_year"], d.get("retire_year")), (intro, None), d["name"])
            self.assertEqual((d["obj"], d["waytype"]), ("roadsign", "road"), d["name"])
            # 私道の門は本体がずらさない
            self.assertEqual(d.get("offset_left"), None if spec["kind"] == "private" else 13, d["name"])

    def test_images(self):
        """絵の数と並び（本体は絵が 5 枚以上の道路の標識を信号機にするので、信号機は 組 4 × 番号 8）。"""
        counts = {"light": (32, 0), "private": (4, 0)}
        for spec, d in tables():
            straight, diagonal = counts.get(spec["kind"], (4, 8))
            self.assertEqual(sorted(d["image"]), list(range(straight)), d["name"])
            self.assertEqual(sorted(d.get("diagonal", {})), list(range(diagonal)), d["name"])
            key = spec["key"]
            # 添字ごとのセル。信号機は 組 × 8 + 番号、私道の門は 1 行、標識は直線が 0 行・斜めが 2 行
            row_col = (lambda i: (i // 8, i % 8)) if spec["kind"] == "light" else (lambda i: (0, i))
            for i, v in d["image"].items():
                self.assertEqual(v, "%s.%d.%d" % ((key,) + row_col(i)), d["name"])
            for i, v in d.get("diagonal", {}).items():
                self.assertEqual(v, "%s.2.%d" % (key, i), d["name"])
            icon_row = 4 if spec["kind"] == "light" else 1
            self.assertEqual(d["icon"], "> %s.%d.0" % (key, icon_row), d["name"])
            self.assertTrue(d["cursor"].startswith("%s.%d.1" % (key, icon_row)), d["name"])
            im = sheet(spec)
            cols, rows = L.size(spec)
            self.assertEqual(im.size, (256 * cols, 256 * rows), d["name"])
            for row, col, _ in L.cells(spec):
                self.assertGreater(len(set(cell(im, row, col).get_flattened_data())), 1, f"{d['name']}: {row},{col} が空")
            for where in L.icon_cells(spec):
                self.assertGreater(len(set(cell(im, *where).get_flattened_data())), 1, f"{d['name']}: 道具の絵かカーソルが空")

    def test_lamps(self):
        """信号機は、面の見える腕（s・e）の灯が、組ごとの色で夜も光る。背中だけの番号には光る色が無い。"""
        spec, _ = next(tables())
        self.assertEqual(spec["kind"], "light")
        im = sheet(spec)
        for group, number, _ in L.cells(spec):
            row, col = group, number
            colors = set(cell(im, row, col).get_flattened_data())
            found = {c for c, rgb in signal_layout.NIGHT_RGB.items() if tuple(rgb) in colors}
            want = {ARM_COLOURS[arm][group] for arm in SEEN_ARMS[number]}
            self.assertEqual(found, want, f"組 {group} の番号 {number}")

    def test_directions_differ(self):
        """向きの絵が互いに違う（矢印の向きの取り違えを防ぐ）。"""
        for spec, d in tables():
            if spec["kind"] == "light":
                continue
            im = sheet(spec)
            cells = [(r, c) for r, c, w in L.cells(spec) if spec["kind"] == "private" or w[0] == "straight"]
            self.assertEqual(len({cell(im, r, c).tobytes() for r, c in cells}), len(cells), d["name"])

    def test_plate_facing(self):
        """板の正面は走ってくる車の方（道と直角。画面を横に走る斜めの道は手前へ 45 度）で、矢印は進む向きを指す。"""
        h, q = 0.5 ** 0.5, 2 ** 0.5
        cases = {(0, -1): ((0, 1), "up"), (0, 1): ((0, -1), "up"), (1, 0): ((-1, 0), "up"), (-1, 0): ((1, 0), "up"),
                 (1, 1): ((-h, -h), "up"), (-1, -1): ((h, h), "up"),
                 (1, -1): ((0, q), "right"), (-1, 1): ((q, 0), "left")}
        for go, (normal, way) in cases.items():
            got, arrow = L.facing(go)
            self.assertEqual(arrow, way, go)
            for a, b in zip(got, normal):
                self.assertAlmostEqual(a, b, msg=str(go))

    def test_oneway_front_and_back(self):
        """一方通行の絵は、手前から見えるのが通れる向きの車の面なら青、逆の向きの車の面なら赤。"""
        spec, _ = next((s, d) for s, d in tables() if s["kind"] == "oneway")
        im = sheet(spec)
        found = []
        for row, col, _ in L.cells(spec):
            rgb = [p[:3] for p in cell(im, row, col).get_flattened_data() if tuple(p[:3]) != CLEAR]
            blue = sum(b > r + 60 for r, g, b in rgb)
            red = sum(r > b + 60 and r > g + 60 for r, g, b in rgb)
            found.append("青" if blue > red else "赤")
        # 直線は n・s・w・e、斜めは diagonal[0..7] の順
        self.assertEqual(found, ["赤", "青", "赤", "青"] + list(ONEWAY_DIAGONAL))

    def test_toolbar_and_document(self):
        """道路のツールバーに信号と標識が並び、docs/signals.md の表の値が yaml と合う。"""
        with open(os.path.join(ROOT, "config", "menuconf.tab"), encoding="utf-8") as f:
            self.assertIn("toolbar[4][9]=signs(1)", f.read().split())
        with open(os.path.join(ROOT, "docs", "signals.md"), encoding="utf-8") as f:
            rows = [line for line in f.read().splitlines() if line.startswith("| `pak256_road_")]
        found = {r.split("`")[1]: [c.strip() for c in r.strip("|").split("|")][-2:] for r in rows}
        self.assertEqual(found, {n: [str(cost), str(year)] for n, (_, cost, year) in SPECS.items()})


if __name__ == "__main__":
    unittest.main()
