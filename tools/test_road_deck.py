"""コンクリートと土の道の道路橋 4 つ（#1695）の確かめ。MIT License。

dat の値（速さ・値段・登場年）と、本体が橋を自動で選ぶときに今の橋に勝たない維持費、絵の指定の並びが今の道路の橋と同じこと、dat が組むスクリプトと合うことを見る。
"""
import os
import shutil
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "objects", "bridge", "road_deck", "blender"))
import render_road_bridges as R  # noqa: E402
import way_icons  # noqa: E402  render_road_bridges が tools/ を sys.path に入れる

CURRENT = "pak256_road_bridge"
STONE = "pak256_road_bridge_stone"
# 手で選ぶアーチの橋（自動では選ばれない）
ARCHES = ("pak256_road_bridge_concrete_open_arch", "pak256_road_bridge_rubble")
# 名前: (登場年, 速さ, 建設費, 維持費)
VALUES = {"pak256_road_bridge_concrete_girder": ("1905", "70", "68000", "2300"),
          "pak256_road_bridge_timber": ("1900", "30", "43000", "2400"),
          "pak256_road_bridge_concrete_open_arch": ("1905", "70", "76000", "2500"),
          "pak256_road_bridge_rubble": ("1900", "30", "50000", "2600")}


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

    def test_automatic_choice_is_unchanged_except_fast_ai_before_1930(self):
        """本体の find_bridge の写し（bauer/brueckenbauer.cc）で、全部の年と速さで選ばれる橋を、足す前と比べる。

        違いが出てよいのは、1905〜1929 年に 40km/h を超える速さを求めるとき（AI の速い車）だけ。年代設定オフ（year=None）は全部の橋が候補。
        """
        old = [dat_values(n) for n in (CURRENT, STONE)]
        new = old + [dat_values(n) for n in VALUES]

        def find(bridges, min_speed, year):
            chosen = None
            for d in bridges:
                if year is not None and not int(d["intro_year"]) <= year < int(d["retire_year"]):
                    continue
                speed, upkeep = int(d["topspeed"]), int(d["maintenance"])
                if (chosen is None or (int(chosen["topspeed"]) < min_speed and int(chosen["topspeed"]) < speed)
                        or (speed >= min_speed and upkeep < int(chosen["maintenance"]))):
                    chosen = d
            return None if chosen is None else chosen["name"]

        differ = set()
        for min_speed in range(1, 131):
            for year in [None, *range(1900, 2051)]:
                # 本体の表の並び。道の橋の名前は先頭 16 文字が同じで同じ束になり、束の中は名前の順。
                # 速さが足りる橋が無いときは先に見た橋が残るので、並びで結果が変わる。
                chosen = find(sorted(new, key=lambda d: d["name"]), min_speed, year)
                self.assertNotIn(chosen, ARCHES, (min_speed, year))
                if chosen != find(sorted(old, key=lambda d: d["name"]), min_speed, year):
                    differ.add((min_speed, year))
        self.assertEqual(differ, {(s, y) for s in range(41, 131) for y in range(1905, 1930)})

    def test_dat_is_what_the_script_writes(self):
        """橋脚の間隔・長さの上限・雪の橋脚の行が崩れないこと。今の橋の dat を変えたら組み直しが要る。手本の変数は戻る。"""
        keep = R.A.TARGET, R.A.VALUES
        for style, (name, *_) in R.STYLES.items():
            with open(os.path.join(ROOT, "infra", "road", name, f"{name}.dat"), encoding="utf-8") as f:
                head, body = f.read().split("\n", 1)
            self.assertTrue(head.startswith("#"), head)
            self.assertEqual(body, R.dat_text(style), "render_road_bridges.py --assemble を流す")
        self.assertEqual((R.A.TARGET, R.A.VALUES), keep)

    def test_cursor_badge_is_the_road_badge(self):
        """カーソルの札は、床に敷く道の札と同じ絵（速さが同じ道から写す）。"""
        for name, way, values, _ in R.STYLES.values():
            road = R.load(way)
            path = os.path.join(ROOT, "infra", "road", name, name)
            r, c = way_icons.cell_of(way_icons.read_dat(path + ".dat")["cursor"])
            committed = R.load(f"infra/road/{name}/{name}")[r * R.CELL:r * R.CELL + R.A.CURSOR_SIGN, c * R.CELL:(c + 1) * R.CELL]
            badge = R.cursor_sign(way, road, values["topspeed"])[:R.A.CURSOR_SIGN]
            np.testing.assert_array_equal(committed, badge, name)

    def test_icon_is_drawn_from_the_sheet(self):
        """way.json が無く test_way_icons.py の対象外なので、アイコンがシートと合うことはここで見る。"""
        for name in VALUES:
            path = os.path.join(ROOT, "infra", "road", name, f"{name}.png")
            with tempfile.TemporaryDirectory() as work:
                copy = shutil.copy(path, work)
                way_icons.write(copy, name, {name: os.path.join(ROOT, "infra", "road", name, "way.json")})
                with Image.open(copy) as a, Image.open(path) as b:
                    box = (0, 0, R.CELL, R.CELL)
                    self.assertEqual(a.convert("RGB").crop(box).tobytes(), b.convert("RGB").crop(box).tobytes(),
                                     "アイコンが古い。render_road_bridges.py --assemble を流す")

    def test_keys_cover_current_bridge(self):
        keys = {k for k in dat_values(CURRENT) if "[" in k}
        for name in VALUES:
            self.assertEqual(sorted(keys - set(dat_values(name))), [], name)


if __name__ == "__main__":
    unittest.main()
