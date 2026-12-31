"""インフラの登場年の順の検査（#1646）。MIT License。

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


if __name__ == "__main__":
    unittest.main()
