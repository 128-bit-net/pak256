"""前の版のリニア・狭軌の読み替え用の道（#484）の検査。MIT License。

無いと、リニア・狭軌を敷いた v0.8.0 の保存データで本体が止まる（docs/records/2026-12-11_legacy-ways.md）。
"""
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAIL = os.path.join(ROOT, "infra", "rail", "pak256_rail")
LEGACY = {"pak256_legacy_narrow": "narrowgauge_track", "pak256_legacy_maglev": "maglev_track"}


def dat_lines(name):
    with open(os.path.join(RAIL, name + ".dat"), encoding="utf-8") as f:
        return [ln.rstrip("\n") for ln in f if ln.strip() and not ln.startswith("#")]


class LegacyWaysTest(unittest.TestCase):
    def test_same_as_rail_except_name_and_waytype(self):
        """絵と値は pak256_rail のまま。描き直しでセルの並びが変わったら、読み替え用の道も直す。"""
        rail = dat_lines("pak256_rail")
        for name, waytype in LEGACY.items():
            expected = [f"name={name}" if ln.startswith("name=") else f"waytype={waytype}" if ln.startswith("waytype=") else ln
                        for ln in rail]
            self.assertEqual(dat_lines(name), expected, name)

    def test_has_icon(self):
        """本体は、icon の無い道を読み替え先に選ばない。"""
        for name in LEGACY:
            self.assertTrue(any(ln.startswith("icon=> pak256_rail.") for ln in dat_lines(name)), name)

    def test_not_in_toolbar(self):
        with open(os.path.join(ROOT, "config", "menuconf.tab"), encoding="utf-8", errors="replace") as f:
            used = "".join(ln.split("#")[0] for ln in f).replace(" ", "")
        self.assertNotIn("ways(6,", used)
        self.assertNotIn("ways(8,", used)


if __name__ == "__main__":
    unittest.main()
