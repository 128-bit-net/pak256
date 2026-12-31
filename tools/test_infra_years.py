"""インフラの登場年の順の検査（#1646・#1674）。MIT License。

架線は、同じ道の電気の動力車より後にしない。本体の AI は架線の登場年を見ずに架線を選ぶので、
車両が先だと AI が張る架線が無い（docs/records/2026-12-31_infra-intro-years.md の 4 章）。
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


class SignalYearTest(unittest.TestCase):
    def test_every_kind_is_buyable_from_1900(self):
        """線路・狭軌・広軌の 5 種の信号は、1900 年からどの年にも建てられる物がある（#1674。色灯式は 1950 年からで、その前は腕木式）。"""
        spans = {}
        for t in read("objects/signal/*/*.yaml"):
            kind = tuple(k for k in ("is_signal", "is_presignal", "is_prioritysignal", "is_longblocksignal", "free_route")
                         if value(t, k) == "1")
            if not kind or value(t, "waytype") not in ("track", "narrowgauge_track", "maglev_track"):
                continue
            retire = value(t, "retire_year")
            spans.setdefault((value(t, "waytype"), kind), []).append((int(value(t, "intro_year")), int(retire or 9999)))
        self.assertEqual(len(spans), 15, spans)
        for key, found in spans.items():
            reach = 1900
            for intro, retire in sorted(found):
                self.assertLessEqual(intro, reach, (key, found))
                reach = max(reach, retire)
            self.assertEqual(reach, 9999, (key, found))


class AirportWayYearTest(unittest.TestCase):
    def test_runway_taxiway_shoulders_and_crossing_share_one_year(self):
        """滑走路・誘導路と、路肩・交差（中央と隅）の登場年をそろえる（#1646 の取り込みで、交差だけ 1900 年が残りかけた。#1719）。"""
        years = {value(t, "name"): value(t, "intro_year") for t in read("objects/airport/**/*.yaml")
                 if value(t, "obj") == "way" and value(t, "name").startswith(("pak256_runway", "pak256_taxiway"))}
        for n in ("pak256_runway", "pak256_taxiway", "pak256_runway_large_crossing", "pak256_runway_shoulder_corner",
                  "pak256_runway_shoulder_ns_e", "pak256_taxiway_shoulder_nw"):
            self.assertIn(n, years)
        self.assertEqual(len(set(years.values())), 1, years)


if __name__ == "__main__":
    unittest.main()
