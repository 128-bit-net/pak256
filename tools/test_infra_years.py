"""インフラの登場年の順の検査（#1646・#1674）。MIT License。

架線は、同じ道の電気の動力車より後にしない。本体の AI は架線の登場年を見ずに架線を選ぶので、
車両が先だと AI が張る架線が無い（docs/records/2026-12-31_infra-intro-years.md の 4 章）。
種類ごとの「買える物が無い年」（信号を含む）は test_list_check.py が見る。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import glob
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def value(text, key):
    found = re.search(rf"(?m)^{key}[ \t]*[:=][ \t]*(\S+)", text)
    return found and found[1]


def read(pattern):
    for path in glob.glob(os.path.join(ROOT, pattern), recursive=True):
        with open(path, encoding="utf-8") as f:
            yield f.read()


class CatenaryYearTest(unittest.TestCase):
    def test_not_after_first_electric_vehicle(self):
        wires = {value(t, "waytype"): int(value(t, "intro_year"))
                 for t in read("infra/*/*catenary*/*.dat")}
        first = {}
        for t in read("objects/vehicle/**/*.yaml"):
            if value(t, "engine_type") == "electric":
                way = value(t, "waytype")
                first[way] = min(first.get(way, 9999), int(value(t, "intro_year")))
        self.assertTrue(set(first) & set(wires), (wires, first))
        for way, year in first.items():
            self.assertIn(way, wires, "電気の動力車がある道に架線が無い")
            self.assertLessEqual(wires[way], year, way)


class AirportWayYearTest(unittest.TestCase):
    def test_runway_taxiway_shoulders_and_crossing_share_one_year(self):
        """滑走路・誘導路と、路肩・交差（中央と隅）の登場年をそろえる（#1646 の取り込みで、交差だけ 1900 年が残りかけた。#1719）。"""
        years = {value(t, "name"): value(t, "intro_year") for t in read("objects/airport/**/*.yaml")
                 if value(t, "obj") == "way" and value(t, "name").startswith(("pak256_runway", "pak256_taxiway"))
                 and value(t, "name") != "pak256_taxiway_grass"}   # 草の踏み跡は飛行船の発着場の物で 1900 年から（#1716）
        for n in ("pak256_runway", "pak256_taxiway", "pak256_runway_large_crossing", "pak256_runway_shoulder_corner",
                  "pak256_runway_shoulder_ns_e", "pak256_taxiway_shoulder_nw"):
            self.assertIn(n, years)
        self.assertEqual(len(set(years.values())), 1, years)


if __name__ == "__main__":
    unittest.main()
