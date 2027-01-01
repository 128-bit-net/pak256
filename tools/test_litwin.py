"""tools/blender/litwin.py（夜に灯る窓を画素の境にそろえる計算）の検査（#963）。Blender は使わない。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "blender")]
import litwin  # noqa: E402
from PIL import Image  # noqa: E402
from vehicle_testlib import V, VEHICLE_DIR, assert_even_windows, lit_windows  # noqa: E402


def lit_pixels(px):
    """row の 1 つ分を 3 倍の絵の標本で描き、9 つのうち 5 つ以上（tools/lights.py の過半）が入る画素の集まり。"""
    left, right, y, h, slope = px
    count = {}
    for sx in range(3 * (left - 2), 3 * (right + 2)):
        for sy in range(int(3 * (y - h - 20)), int(3 * (y + 20))):
            u, v = (sx + 0.5) / 3, (sy + 0.5) / 3
            bottom = y + slope * (u - left)
            if left < u < right and bottom - h < v < bottom:
                count[sx // 3, sy // 3] = count.get((sx // 3, sy // 3), 0) + 1
    return {p for p, n in count.items() if n >= 5}


class RowTest(unittest.TestCase):
    def check(self, slope, width, h=4):
        spans = [(i * 7.3 + 0.37, i * 7.3 + 0.37 + width) for i in range(9)]
        out = litwin.row(spans, lambda i: 40.21 + 0.013 * i, slope, h)
        for px in out:
            got = lit_pixels(px)
            xs = sorted({x for x, _ in got})
            self.assertEqual(xs, list(range(px[0], px[1])))
            self.assertEqual({sum(1 for x, _ in got if x == a) for a in xs}, {h}, (slope, width))
        return out

    def test_every_column_has_the_same_height(self):
        for slope in (0, 0.5, -0.5):
            for width in (2.4, 3.1, 4.2, 5.6):
                self.assertEqual({b - a for a, b, *_ in self.check(slope, width)}, {round(width)})

    def test_small_windows_are_rectangles(self):
        for px in self.check(0.5, 2.4, h=3):
            self.assertEqual(px[4], 0)
        for px in self.check(0.5, 4.2):
            self.assertEqual(px[4], 0.5)

    def test_close_neighbours_keep_a_dark_column(self):
        """連結のすき間で寄った真ん中の 2 枚（間がほぼ 0）の間に、光らない列が 1 つ残り、2 枚の幅の差は 1 画素まで。"""
        for order in (1, -1):
            spans = [(0.0, 4.0), (6.0, 10.0), (10.05, 14.05), (16.0, 20.0)][::order]
            out = sorted(litwin.row(spans, lambda i: 0.0, 0.5, 5))
            for a, b in zip(out, out[1:]):
                self.assertGreaterEqual(b[0] - a[1], 1)
            self.assertLessEqual(abs((out[1][1] - out[1][0]) - (out[2][1] - out[2][0])), 1)

    def test_height_keeps_the_top_pixel_of_tall_windows(self):
        self.assertEqual([litwin.height(v) for v in (1.2, 3.4, 4.0, 5.2)], [2, 3, 3, 4])
        self.assertEqual(litwin.height(5.2, edge=False), 5)

    def test_solve_finds_the_point_on_the_plane(self):
        def point(u, v):   # 東の面
            return 3.0, u, v
        u, v = litwin.solve(point, (12.0, -5.0), (0.0, 0.0))
        x, y = litwin.screen(point(u, v))
        self.assertAlmostEqual(x, 12.0, 5)
        self.assertAlmostEqual(y, -5.0, 5)


class SheetTest(unittest.TestCase):
    """`align` を使う車両の、コミットした絵。連結のすき間（gap.trim_ends）で寄った真ん中の 2 枚の窓が、夜に 1 枚につながらない。"""

    COUNT = {   # 片側の、灯る窓の数（左右で違う物は (s・w・sw の側, n・e・ne の側)）
        "rail/railcar_2": 12, "rail/railcar_trailer_2": 14, "narrow/railcar": 6, "wide/railcar_2": 13,
        # #1012
        "rail/railcar": 13, "rail/railcar_trailer": 15, "rail/passenger_coach": 14, "wide/railcar": 13,
        "rail/emu": 6, "rail/emu_trailer": 10, "rail/passenger_coach_2": 10, "rail/electric_loco": 4,
        "road/bus": 5, "road/city_bus": 6, "road/electric_bus": 5, "road/lowfloor_bus": (7, 6), "tram/tramcar": 4, "tram/city_tram": 7, "monorail/monorail": 5}
    REAR = ("road/bus", "road/city_bus", "road/electric_bus", "road/lowfloor_bus")   # 後ろの窓も灯る物（後ろの見える w・n で 1 枚増え、真後ろの nw は 1 枚だけ）

    def test_middle_windows_stay_apart(self):
        for path, count in self.COUNT.items():
            name = path.split("/")[1]
            with Image.open(os.path.join(VEHICLE_DIR, *path.split("/"), name + ".png")) as im:
                img = im.convert("RGBA")
            size = img.width // 8
            for i, d in enumerate(V.DIRECTIONS):
                rear = path in self.REAR and d in ("w", "n", "nw")
                if d in ("se", "nw") and not rear:   # 端の面。側窓は見えない
                    continue
                cell = img.crop((i * size, 0, (i + 1) * size, size))
                side = count[d in ("n", "e", "ne")] if isinstance(count, tuple) else count
                with self.subTest(path, d=d):
                    self.assertEqual(len(lit_windows(cell)), rear + (0 if d == "nw" else side))
                    assert_even_windows(self, cell, path)


if __name__ == "__main__":
    unittest.main()
