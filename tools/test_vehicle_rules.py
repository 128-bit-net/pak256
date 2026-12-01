"""車両の長さと描画位置の決まり（docs/standards.md の 4 章）の計算の検査: tools/vehicles.py の換算と横の位置が、文書の数と合うこと。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicle_testlib import ROOT, V  # noqa: E402


class TestRules(unittest.TestCase):
    def test_length_units(self):
        # 四捨五入。pak128.Japan と同じ 20m → 12、25m → 15。短くても 1
        self.assertEqual(V.length_units(12.0), 7)   # 7.27
        self.assertEqual(V.length_units(20.0), 12)  # 12.12
        self.assertEqual(V.length_units(25.0), 15)  # 15.15
        self.assertEqual(V.length_units(4.95), 3)   # 3.0
        self.assertEqual(V.length_units(5.0), 3)    # 3.03
        self.assertEqual(V.length_units(5.8), 4)    # 3.52
        self.assertEqual(V.length_units(0.5), 1)
        # 0.5 ちょうどは切り上げ（Python の round の偶数丸めではない）
        self.assertEqual(V.length_units(4.125), 3)  # 2.5

    def test_fixed_numbers(self):
        # docs/standards.md に書いた数。変えるときは文書と一緒に直す
        self.assertEqual(V.FRONT_UNITS, 0)
        self.assertEqual(V.ORIGIN, (128, 192))
        self.assertEqual(V.CELL, 256)
        self.assertEqual(V.UNITS_PER_TILE, 16)
        self.assertAlmostEqual(V.M_PER_UNIT, 1.65)
        self.assertAlmostEqual(V.PX_PER_M_Z, 5.94, places=2)
        self.assertAlmostEqual(V.PX_PER_UNIT_SIDE, 11.31, places=2)
        self.assertEqual((V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE), (1.40, 1.20))

    def test_length_from_px(self):
        # 道路の車両の length は、手本の 2 倍の横向きの長さから（バス・郵便・石炭）
        self.assertEqual([V.length_from_px(px) for px in (100, 68, 86)], [9, 6, 8])
        self.assertEqual(V.length_from_px(1), 1)

    def test_lane_offset_is_half_of_driveleft(self):
        # 右側の車線は、本体の左側通行のずれ（×4）のちょうど半分を反対に置く。軸の向きで 24,12、斜めで 24,0 か 0,12
        expect = {"n": (24, 12), "s": (-24, -12), "e": (-24, 12), "w": (24, -12),
                  "ne": (0, 12), "sw": (0, -12), "se": (-24, 0), "nw": (24, 0)}
        for d, xy in expect.items():
            self.assertEqual(V.lane_offset_px(d), xy, d)
            # 左側通行で足すずれを足すと、道路の中心に対して反対の側の同じ距離に来る
            lx, ly = V.DRIVELEFT_64[d]
            self.assertEqual((xy[0] + lx * 4, xy[1] + ly * 4), (-xy[0], -xy[1]), d)

    def test_lane_table_on_site(self):
        # サイトの「道路の車両」の「車線の位置」の表が、計算と同じ
        with open(os.path.join(ROOT, "site", "spec", "vehicle-road.md"), encoding="utf-8") as f:
            text = f.read()
        for d in V.DIRECTIONS:
            dx, dy = (int(v) for v in V.lane_offset_px(d))
            row = f"| ({dx}, {dy}) | ({V.ORIGIN[0] + dx}, {V.ORIGIN[1] + dy}) |"
            line = next(ln for ln in text.splitlines() if ln.startswith(f"| `{d}` |"))
            self.assertIn(row, line, d)

    def test_lane_is_on_the_right(self):
        # 右側の車線の点は、進む向きの右にある（外積の向き）
        for d in V.DIRECTIONS:
            hx, hy = V.HEADING[d]
            px, py = V.lane_point(d)
            self.assertGreater(hx * py - hy * px, 0, d)

    def test_footprint_length(self):
        # 車体の長さは length × 1.65m（実物の長さではない）。前の端は基準点から FRONT_UNITS 前
        for d in V.DIRECTIONS:
            fr, fl, bl, br = V.footprint(d, 7, 2.5, V.FRONT_UNITS)
            along = ((fr[0] - br[0]) ** 2 + (fr[1] - br[1]) ** 2) ** 0.5
            self.assertAlmostEqual(along * V.M_PER_TILE, 7 * V.M_PER_UNIT, places=6)
            px, py = V.lane_point(d)
            hx, hy = V.HEADING[d]
            mid_front = ((fr[0] + fl[0]) / 2 - px, (fr[1] + fl[1]) / 2 - py)
            self.assertAlmostEqual(mid_front[0] * hx + mid_front[1] * hy, V.FRONT_UNITS / V.UNITS_PER_TILE, places=6)


if __name__ == "__main__":
    unittest.main()
