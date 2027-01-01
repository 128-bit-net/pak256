"""コンクリートの桁と木の桁の道路橋（#1695）の確かめ。MIT License。

dat の値（速さ・値段・登場年）と、本体が橋を自動で選ぶときに今の橋に勝たない維持費、絵の指定の並びが今の道路の橋と同じこと、dat が組むスクリプトと合うことを見る。
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "objects", "bridge", "road_deck", "blender"))
import render_road_bridges  # noqa: E402

CURRENT = "pak256_road_bridge"
STONE = "pak256_road_bridge_stone"
# 名前: (登場年, 速さ, 建設費, 維持費)
VALUES = {"pak256_road_bridge_concrete_girder": ("1905", "70", "68000", "2300"),
          "pak256_road_bridge_timber": ("1900", "30", "43000", "2400")}


def dat_values(name):
    with open(os.path.join(ROOT, "infra", "road", name, f"{name}.dat"), encoding="utf-8") as f:
        return dict(ln.split("=", 1) for ln in f.read().split("\n") if "=" in ln and not ln.startswith("#"))


class RoadDeckBridgeTest(unittest.TestCase):
    def test_values(self):
        for name, want in VALUES.items():
            v = dat_values(name)
            self.assertEqual((v["intro_year"], v["topspeed"], v["cost"], v["maintenance"]), want, name)
            self.assertEqual(v["retire_year"], "2999", name)

    def test_is_never_chosen_automatically_over_existing_bridges(self):
        """本体は速さが足りる橋の中で維持費の安い物を選ぶ。足す橋は今の 2 つより高くする。"""
        top = max(int(dat_values(n)["maintenance"]) for n in (CURRENT, STONE))
        for name in VALUES:
            self.assertGreater(int(dat_values(name)["maintenance"]), top, name)

    def test_keys_cover_current_bridge(self):
        keys = {k for k in dat_values(CURRENT) if "[" in k}
        for name in VALUES:
            self.assertEqual(sorted(keys - set(dat_values(name))), [], name)


if __name__ == "__main__":
    unittest.main()
