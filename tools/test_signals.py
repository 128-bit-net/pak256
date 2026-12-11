"""信号の表の検査（docs/signals.md）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import glob
import os
import re
import unittest

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATES = 2
DIRS = 4  # n・s・w・e
DIAGONALS = 8  # 曲がり NE・SE・NW・SW × 中の 2 向き（roadsign_t::calc_diagonal_index の順）
# 名前: (waytype, offset_left, 直線の中心から柱までの距離, 奥の側の c)。路面電車は架線柱の列（9.4m。#482）
SPECS = {
    "pak256_rail_signal": ("track", 6, 0.18, 0.30),
    "pak256_tram_signal": ("tram_track", 11, 9.4 / 26.4, 0.5 - 9.4 / 26.4),
    "pak256_monorail_signal": ("monorail_track", 6, 0.18, 0.30),
}


def signals():
    for p in sorted(glob.glob(os.path.join(ROOT, "objects", "signal", "**", "*.yaml"), recursive=True)):
        with open(p, encoding="utf-8") as f:
            yield p, yaml.safe_load(f)


class SignalTest(unittest.TestCase):
    def test_found(self):
        self.assertEqual(sorted(d["name"] for _, d in signals()), sorted(SPECS), "信号の表がそろわない")

    def test_costs(self):
        """pak128 の信号と同じ建設費と維持費（#349）。"""
        for p, d in signals():
            self.assertEqual((int(d["cost"]), int(d["maintenance"])), (500, 500), p)

    def test_shape(self):
        from PIL import Image
        for p, d in signals():
            key = os.path.basename(p)[:-5]
            self.assertEqual(d["obj"], "roadsign", p)
            waytype, offset_left, _, _ = SPECS[d["name"]]
            self.assertEqual(d["waytype"], waytype, p)
            self.assertEqual(int(d["is_signal"]), 1, p)
            self.assertEqual(int(d["offset_left"]), offset_left, f"{p}: offset_left（絵は右に描き、信号を左に立てる地図で反対の脇へ移す）")
            self.assertEqual(sorted(d["image"]), list(range(STATES * DIRS)), f"{p}: 絵が 状態 × 向き の数にならない")
            sheet = os.path.join(os.path.dirname(p), key + ".png")
            with Image.open(sheet) as im:
                im = im.convert("RGB")
                self.assertEqual(im.size, (256 * STATES * DIRS, 256 * 4), f"{sheet}: シートの大きさ")

                def has_art(row, col):
                    cell = im.crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256))
                    return len(set(cell.get_flattened_data())) > 1

                for i in range(STATES * DIRS):
                    self.assertEqual(str(d["image"][i]), f"{key}.0.{i}", f"{p}: image[{i}]")
                    self.assertTrue(has_art(0, i), f"{sheet}: 0 行 {i} 列が空")
                self.assertEqual(sorted(d["diagonal"]), list(range(STATES * DIAGONALS)), f"{p}: 斜めの絵の数")
                for i in range(STATES * DIAGONALS):
                    row, col = 2 + i // DIAGONALS, i % DIAGONALS
                    self.assertEqual(str(d["diagonal"][i]), f"{key}.{row}.{col}", f"{p}: diagonal[{i}]")
                    self.assertTrue(has_art(row, col), f"{sheet}: {row} 行 {col} 列が空")
                self.assertEqual(str(d["icon"]).lstrip("> "), f"{key}.1.0", f"{p}: icon")
                self.assertEqual(str(d["cursor"]), f"{key}.1.1", f"{p}: cursor")
                self.assertTrue(has_art(1, 0), f"{sheet}: 道具の絵が空")
                self.assertTrue(has_art(1, 1), f"{sheet}: カーソルの絵が空")
                # 道具の絵は、192px の四角を左上の角から隙間なく置く（駅と同じ。#71）
                px = im.crop((0, 256, 256, 512)).load()
                for y in range(192):
                    for x in range(192):
                        corner = (x < 24 or x > 167) and (y < 24 or y > 167)
                        self.assertTrue(corner or px[x, y] != (231, 255, 255), f"{sheet}: 道具の絵の四角に透明色 ({x}, {y})")

    def test_red_and_green_differ(self):
        """赤と青の絵が、同じ向きで違う絵になっている（状態の取り違えを防ぐ）。"""
        from PIL import Image
        for p, d in signals():
            key = os.path.basename(p)[:-5]
            with Image.open(os.path.join(os.path.dirname(p), key + ".png")) as im:
                im = im.convert("RGB")
                def colors(col):
                    return set(im.crop((col * 256, 0, col * 256 + 256, 256)).get_flattened_data())

                def has_hue(col, pred):
                    return any(pred(r, g, b) for r, g, b in colors(col))

                red = lambda r, g, b: r > 150 and g < 90 and b < 90  # noqa: E731
                green = lambda r, g, b: g > 120 and r < 90 and b < 140  # noqa: E731
                for i in range(DIRS):
                    # 本体は状態 0 を赤、1 を青として読む（0〜3 列が赤、4〜7 列が青）
                    self.assertTrue(has_hue(i, red) and not has_hue(i, green), f"{key}: 状態 0（赤）の向き {i} に赤が無い")
                    self.assertTrue(has_hue(DIRS + i, green) and not has_hue(DIRS + i, red), f"{key}: 状態 1（青）の向き {i} に青が無い")
                for i in range(STATES * DIAGONALS):
                    cell = set(im.crop((i % DIAGONALS * 256, (2 + i // DIAGONALS) * 256, (i % DIAGONALS + 1) * 256, (3 + i // DIAGONALS) * 256)).get_flattened_data())
                    want, other = (red, green) if i < DIAGONALS else (green, red)
                    self.assertTrue(any(want(*c) for c in cell) and not any(other(*c) for c in cell), f"{key}: diagonal[{i}] の色")
                for state in range(STATES):
                    cells = [im.crop(((state * DIRS + i) * 256, 0, (state * DIRS + i) * 256 + 256, 256)).tobytes() for i in range(DIRS)]
                    self.assertEqual(len(set(cells)), DIRS, f"{key}: 状態 {state} の向き 4 つの絵が重なる")

    def test_stands_on_the_right(self):
        """絵は進む向きの右の、出口の側の端に立つ。本体が n・e を車両の手前に描く順に合わせる（#221）。

        PNG の一番下の画素（土台の手前の角）から、タイルの中の位置を逆に求める。タイルの座標 (u, v) は画面で
        x = 128 + (u - v) × 128、y = 128 + (u + v) × 64。土台の角は中心から u・v とも +0.07。
        NS の線路は軸に沿う位置 a = v・直交する位置 c = u、EW は a = u・c = v。
        """
        from PIL import Image
        # 向き: (軸, a, 手前の側か)。n・e は手前の側、s・w は奥の側。c は SPECS
        want = (("n", "NS", 0.14, True), ("s", "NS", 0.86, False), ("w", "EW", 0.14, False), ("e", "EW", 0.86, True))
        for p, d in signals():
            _, _, side, far = SPECS[d["name"]]
            with Image.open(p[:-5] + ".png") as im:
                im = im.convert("RGB")
                for i in range(STATES * DIRS):
                    name, axis, a, near = want[i % DIRS]
                    c = 0.5 + side if near else far
                    px = im.crop((i * 256, 0, i * 256 + 256, 256)).load()
                    ys = [y for y in range(256) if any(px[x, y] != (231, 255, 255) for x in range(256))]
                    xs = [x for x in range(256) if px[x, ys[-1]] != (231, 255, 255)]
                    dx, dy = (sum(xs) / len(xs) + 0.5 - 128) / 128, (ys[-1] + 1 - 128) / 64
                    u, v = (dy + dx) / 2 - 0.07, (dy - dx) / 2 - 0.07
                    got_a, got_c = (v, u) if axis == "NS" else (u, v)
                    self.assertAlmostEqual(got_a, a, delta=0.04, msg=f"image[{i}]（{name}）の軸に沿う位置")
                    self.assertAlmostEqual(got_c, c, delta=0.04, msg=f"image[{i}]（{name}）の立つ側")

    def test_diagonal_stands_beside_the_line(self):
        """斜めの絵の柱は、斜めの線（辺の中点どうし）の進む向きの右、直線の脇の距離 / √2 の所に立つ（#372）。"""
        from PIL import Image
        # 添字の順（曲がり, 進む向き）の、線の上の点 (u, v) と、右へ寄せる向き。寄せる量は u・v とも side / 2
        base = (
            (0.656, 0.156, 1, -1), (0.844, 0.344, -1, 1),  # NE: n, e
            (0.844, 0.656, 1, 1), (0.656, 0.844, -1, -1),  # SE: e, s
            (0.344, 0.156, 1, 1), (0.156, 0.344, -1, -1),  # NW: n, w
            (0.344, 0.844, -1, 1), (0.156, 0.656, 1, -1),  # SW: s, w
        )
        for p, d in signals():
            side = SPECS[d["name"]][2]
            want = [(u + su * side / 2, v + sv * side / 2) for u, v, su, sv in base]
            with Image.open(p[:-5] + ".png") as im:
                im = im.convert("RGB")
                for i in range(STATES * DIAGONALS):
                    col, row = i % DIAGONALS, 2 + i // DIAGONALS
                    px = im.crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256)).load()
                    ys = [y for y in range(256) if any(px[x, y] != (231, 255, 255) for x in range(256))]
                    xs = [x for x in range(256) if px[x, ys[-1]] != (231, 255, 255)]
                    dx, dy = (sum(xs) / len(xs) + 0.5 - 128) / 128, (ys[-1] + 1 - 128) / 64
                    u, v = (dy + dx) / 2 - 0.07, (dy - dx) / 2 - 0.07
                    self.assertAlmostEqual(u, want[col][0], delta=0.015, msg=f"diagonal[{i}] の u")
                    self.assertAlmostEqual(v, want[col][1], delta=0.015, msg=f"diagonal[{i}] の v")

    def test_traffic_side_defaults(self):
        """pak の既定は右側通行で、信号も右（#221）。行が無いと、本体や利用者の値のままになる。"""
        with open(os.path.join(ROOT, "config", "simuconf.tab"), encoding="utf-8") as f:
            text = f.read()
        for key in ("drive_left", "signals_on_left"):
            self.assertEqual(re.findall(r"(?m)^\s*%s\s*=\s*(\d+)" % key, text), ["0"], key)

    def test_menuconf_removal_tool(self):
        """信号の撤去（general_tool[46]）の定義と、線路のツールバーの並びがある。"""
        with open(os.path.join(ROOT, "config", "menuconf.tab"), encoding="utf-8") as f:
            text = f.read()
        self.assertRegex(text, r"(?m)^general_tool\[46\]\s*=")
        self.assertRegex(text, r"(?m)^toolbar\[3\]\[\d+\]=general_tool\[46\],\d+,,2\s*$")
        self.assertRegex(text, r"(?m)^toolbar\[3\]\[\d+\]=signs\(2\)\s*$")
        # 路面電車（信号は線路の waytype で並ぶ）とモノレールにも、信号と撤去がある（#482）
        for bar, signs, param in ((5, 2, 2), (8, 5, 5)):
            self.assertRegex(text, r"(?m)^toolbar\[%d\]\[\d+\]=signs\(%d\)\s*$" % (bar, signs))
            self.assertRegex(text, r"(?m)^toolbar\[%d\]\[\d+\]=general_tool\[46\],\d+,,%d\s*$" % (bar, param))

    def test_listed_in_docs_and_text(self):
        with open(os.path.join(ROOT, "docs", "signals.md"), encoding="utf-8") as f:
            doc = f.read()
        for p, d in signals():
            row = [ln for ln in doc.splitlines() if re.match(r"\|\s*`%s`\s*\|" % re.escape(d["name"]), ln)]
            self.assertEqual(len(row), 1, f"{p}: signals.md の表に無い")
            cells = [c.strip() for c in row[0].strip("|").split("|")]
            self.assertEqual(cells[1:3], [f"`{d['obj']}`", f"`{d['waytype']}`"], p)
            for lang in ("ja", "en"):
                with open(os.path.join(ROOT, "text", f"{lang}.tab"), encoding="utf-8") as f:
                    lines = f.read().splitlines()
                self.assertIn(d["name"], lines, f"text/{lang}.tab に {d['name']} が無い")


if __name__ == "__main__":
    unittest.main()
