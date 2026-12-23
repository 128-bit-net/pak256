"""道路と運河の質感（ami_way_surface.py。#988）の検査。Blender は使わない。MIT License。"""
import json
import os
import unittest

import numpy as np

import ami_way
import ami_way_surface as surface

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HALF_ROAD, BANK = 9.0 * surface.M, 5 - 9.5 * surface.M
P = 6.5
NS, EW = [(0, -P), (0, P)], [(-P, 0), (P, 0)]
CORNERS = ((5, 5), (5, -5), (-5, 5), (-5, -5))
STEP = 1.6 / 255  # 目で分からない差（線形の値）


def band(image, side):
    """升の辺（"n" など）の線の上の色"""
    lo, hi = (int((v + surface.REACH) * surface.DENSITY) for v in (-5, 5))
    return {"s": image[lo, lo:hi], "n": image[hi, lo:hi], "w": image[lo:hi, lo], "e": image[lo:hi, hi]}[side]


class WaySurfaceTest(unittest.TestCase):
    def test_changing_the_tool_redraws(self):
        self.assertIn("ami_way_surface.py", ami_way.TOOL_FILES)

    def test_way_json_uses_a_known_look(self):
        for group, names in (("road", surface.ROADS), ("canal", surface.CANALS)):
            for folder in os.listdir(os.path.join(ROOT, "infra", group)):
                path = os.path.join(ROOT, "infra", group, folder, "way.json")
                if os.path.exists(path):
                    with open(path, encoding="utf-8") as f:
                        spec = json.load(f)
                    if spec["kind"] == group and "look" in spec:
                        self.assertIn(spec["look"], names, folder)

    def test_road_tiles_join(self):
        """直線・十字・斜めの、隣り合う升の辺の色が同じ"""
        for name, look in surface.ROADS.items():
            draw = lambda paths, corners=(), half=HALF_ROAD: surface.road_image(look, paths, corners, half, paths, 1.0, False)
            straight, cross = draw([NS]), draw([NS, EW], CORNERS)
            for a, b in ((band(straight, "n"), band(straight, "s")), (band(straight, "n"), band(cross, "s")), (band(cross, "n"), band(straight, "s"))):
                road = slice(int((5 - HALF_ROAD + 0.1) * surface.DENSITY), int((5 + HALF_ROAD - 0.1) * surface.DENSITY))
                self.assertLess(np.abs(a - b)[road].mean(), STEP, name)

    def test_canal_tiles_join(self):
        for name, look in surface.CANALS.items():
            def draw(cell, arms):
                edge = surface.canal_edge(cell, arms, BANK, look["stone"][1])
                bank = np.where((edge.into > -0.5 * surface.M)[..., None], surface.coping_image(look, edge), surface.bank_image(look, edge))
                return np.where((edge.into > 0)[..., None], surface.water_image(look, edge), bank)
            straight, tee, side = draw("ns", "ns"), draw("nse", "nse"), draw("ew", "ew")
            for a, b in ((band(straight, "n"), band(straight, "s")), (band(straight, "n"), band(tee, "s")), (band(side, "w"), band(tee, "e"))):
                self.assertLess(np.abs(a - b).mean(), STEP, name)

    def test_manholes_only_where_ways_meet(self):
        """直線の升にはマンホールを置かない（同じ絵が並んで列に見える）"""
        at = int((1.0 + surface.REACH) * surface.DENSITY)
        for name, look in surface.ROADS.items():
            ring = lambda paths, corners=(): surface.road_image(look, paths, corners, HALF_ROAD, paths, 1.0, False)[at, at + int(0.22 * surface.DENSITY)].mean()
            self.assertGreater(ring([NS, EW], CORNERS), 1.2 * ring([NS]), name)


if __name__ == "__main__":
    unittest.main()
