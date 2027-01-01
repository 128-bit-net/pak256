"""谷を渡る鉄橋（pak256_*_rail_bridge_trestle。#1445）の確かめ。MIT License。

シートは今の橋のシートに部材を重ねた物（objects/bridge/trestle/blender/render_trestle.py）。標準軌だけは、低速の線路の見た目で描いた仮の橋を
元にする（#1645。仮の橋のシートはコミットしない）ので、床の画素の比べは狭軌だけで、標準軌は低速の線路の絵とつながることを見る。
床・レール・枕木の画素と dat の値が今の橋と同じで（標準軌だけは速さと値段が低速の橋の値。#1645）、
今の橋の青い鋼が残らず、桁と脚が会社の色（色1。#1710）であることを見る。雪の脚だけは新しいセル（行 10）に持つ。
"""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "objects", "bridge", "trestle", "blender"))
import ami_way_hooks  # noqa: E402
import playercolor  # noqa: E402
import render_trestle  # noqa: E402
import way_icons  # noqa: E402

CLEAR = (231, 255, 255)
CELL = 512
PAIRS = (("rail", "pak256_rail_bridge"), ("narrow", "pak256_narrow_rail_bridge"))
PILLARS = ((2, 0), (2, 1), (10, 0), (10, 1))  # 橋脚のセル（行, 列。行 10 は雪）。描き直す
DECKS = ((0, 2), (0, 3), (8, 2), (8, 3))  # 桁を足す平らな区間のセル（夏と雪の南北・東西）
VALUES = {"pak256_rail_bridge": {"intro_year": 1900, "topspeed": 80, "cost": 50000, "maintenance": 1100},  # 今の橋と違える値（#1645・#1646）
          "pak256_narrow_rail_bridge": {"intro_year": 1900}}
CURSOR_SIGN = 188  # カーソルのセル（0.1）のこの行より上は道具の印。塗り替えない


def path(group, name, ext):
    return os.path.join(ROOT, "infra", group, name, f"{name}.{ext}")


def steel(p):
    """今の橋の青い鋼（render_trestle.py の repaint が塗り替える画素）。塗り替えた会社の色も青いので、blue() で除く。"""
    return p[2] - p[0] >= 12 and max(p) < 172


def blue(p):
    """塗り残した青い鋼。会社の色（色1）も青いので除く。"""
    return steel(p) and p[2] > p[1] and p not in playercolor.PC1


def bright(p):
    """雪の明るさ（塗装の鉄はここまで明るくならない）。"""
    return p != CLEAR and min(p) >= 150


def dat_lines(group, name):
    with open(path(group, name, "dat"), encoding="utf-8") as f:
        return [ln for ln in f.read().split("\n") if ln and not ln.startswith("#")]


class TrestleTest(unittest.TestCase):
    def test_dat_matches_current_bridge(self):
        for group, name in PAIRS:
            new = name + "_trestle"
            want = [re.sub(re.escape(name) + r"(?=\.\d)", new, ln).replace(f"name={name}", f"name={new}") for ln in dat_lines(group, name)]
            want = [re.sub(r"^(backpillar\[[sw]\]\[1\]=.*\.)2(?=\.[01],)", r"\g<1>10", ln) for ln in want]  # 雪の脚
            values = VALUES.get(name, {})
            want = [f"{k}={values[k]}" if (k := ln.split("=")[0]) in values else ln for ln in want]
            self.assertEqual(sum(f"{k}={v}" in want for k, v in values.items()), len(values), f"{new}: 値の行が無い")
            self.assertEqual(sum(".10." in ln for ln in want), 2, f"{new}: 雪の脚の行が 2 つでない")
            self.assertEqual(dat_lines(group, new), want, new)

    def test_deck_pixels_unchanged_and_no_blue(self):
        """青い鋼は両方の軌間で見る。床・レールの画素が今の橋と同じかは狭軌だけ。"""
        for group, name in PAIRS:
            new = name + "_trestle"
            with Image.open(path(group, name, "png")) as a, Image.open(path(group, new, "png")) as b:
                self.assertEqual(a.size, b.size, new)
                old, got = a.convert("RGB").load(), b.convert("RGB").load()
                changed, left, cleared = [], [], 0
                for y in range(a.height):
                    for x in range(a.width):
                        if (y // CELL, x // CELL) in PILLARS:
                            continue
                        if (y < CELL and x < CELL) or (y < CURSOR_SIGN and CELL <= x < 2 * CELL):  # アイコンとカーソルの印
                            continue
                        p, q = old[x, y], got[x, y]
                        # 端の手前の絵の壁（#1556）は、足した桁の下になる画素を消してある（塗り替えで奥と同じ色になる欄干の画素も数 px）
                        wall = q == CLEAR and y // CELL in (5, 7, 13, 15) and (steel(p) or p == old[x, y - 4 * CELL])
                        cleared += wall and p != CLEAR
                        if group != "rail" and p != CLEAR and not wall and (q == CLEAR or (not steel(p) and p != q)):
                            changed.append((x, y))
                        if (p != CLEAR or y // CELL != 8) and q != CLEAR and blue(q):  # 雪の桁（行 8）の足した雪の影は青みがあってよい
                            left.append((x, y))
            self.assertEqual((len(changed), changed[:5]), (0, []), f"{new}: 今の橋の床・レールの画素が変わった")
            self.assertEqual((len(left), left[:5]), (0, []), f"{new}: 青い鋼が残る")
            self.assertLess(cleared, 200, f"{new}: 端の手前の壁が消えすぎ")  # 消えるのは桁の端の下の数 px ずつ

    def test_source_bridge_has_no_company_color(self):
        """鉄橋の元の仮の橋は、会社の色を付けない（company_color: false）。狭軌は床の灰色をそろえる地上の線路を ground で指す（#1709）。"""
        for key, name, ground in (("rail", "pak256_rail_light_bridge", None),
                                  ("narrow", "pak256_narrow_rail_plain_bridge", "pak256_narrow_rail")):
            source, light = render_trestle.THINGS[key][0], render_trestle.LIGHT.get(key)
            written = {}

            def run(cmd, **kw):
                folder = os.path.join(root, os.path.dirname(source), cmd[cmd.index("render") + 1])
                with open(os.path.join(folder, "way.json"), encoding="utf-8") as f:
                    written.update(json.load(f), name=os.path.basename(folder))
                with open(os.path.join(folder, written["name"] + ".png"), "wb") as f:
                    f.write(b"sheet")

            with tempfile.TemporaryDirectory() as root, mock.patch.object(render_trestle, "ROOT", root), \
                    mock.patch.object(render_trestle.subprocess, "run", run):
                for thing in filter(None, (source, light)):
                    os.makedirs(os.path.join(root, thing))
                    shutil.copy(os.path.join(ROOT, thing, "way.json"), os.path.join(root, thing))
                render_trestle.draw_source(key, root)
                with self.subTest(key):
                    self.assertEqual((written["name"], written["company_color"], written.get("ground")), (name, False, ground))
                    speed = render_trestle.VALUES.get(key, {}).get("topspeed")   # カーソルの札の速さ（#1710）
                    if speed:
                        self.assertEqual(written["dat"]["topspeed"], speed)
                    self.assertTrue(os.path.isfile(render_trestle.source_sheet(key, root)))

    def test_rail_deck_joins_the_light_rail(self):
        """標準軌の平らな床の線路（道床・まくらぎ・レール）は、低速の線路の地面の絵と同じ画素が多い。今の線路の絵とは違う。"""
        def cell(name, col):
            with Image.open(path("rail", name, "png")) as img:
                return list(img.convert("RGB").crop((col * CELL, 0, (col + 1) * CELL, CELL)).get_flattened_data())

        def same(deck, way):
            pairs = [(p, q) for p, q in zip(deck, way) if q != CLEAR]
            return sum(max(abs(a - b) for a, b in zip(p, q)) <= 8 for p, q in pairs) / len(pairs)

        for col in (2, 3):  # 直線の南北・東西（橋の backimage と線路の image は同じ列）
            deck = cell("pak256_rail_bridge_trestle", col)
            light = same(deck, cell("pak256_rail_light", col))
            self.assertGreater(light, 0.55, f"列 {col}: 低速の線路の絵と合わない（{light:.2f}）")
            self.assertLess(same(deck, cell("pak256_rail", col)), 0.4, f"列 {col}: 今の線路の絵のままに見える")

    def test_rail_deck_greys_are_levelled(self):
        """床の線路の灰色が、低速の線路の地面の絵にそろっている（#954。雪の行を含む）。そろえる関数を掛け直しても、ほとんど変わらない。"""
        def sheet(name):
            with Image.open(path("rail", name, "png")) as img:
                return np.array(img.convert("RGB"))

        deck = sheet("pak256_rail_bridge_trestle")
        again = ami_way_hooks.level_track_in(deck.copy(), sheet("pak256_rail_light"), ami_way_hooks.BRIDGE_CELLS)
        self.assertLess(int((again != deck).any(2).sum()), 5000)   # そろっていないシートは 65000 画素ほど変わる

    def test_truss_and_tower_are_drawn(self):
        for group, name in PAIRS:
            new = name + "_trestle"
            with Image.open(path(group, name, "png")) as a, Image.open(path(group, new, "png")) as b:
                old, got = a.convert("RGB"), b.convert("RGB")
            for row, col in DECKS + PILLARS:
                box = (col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL)
                pairs = list(zip(old.crop(box).get_flattened_data(), got.crop(box).get_flattened_data()))
                if (row, col) in DECKS:
                    drawn = sum(p == CLEAR and q != CLEAR for p, q in pairs)
                else:
                    drawn = sum(q != CLEAR and p != q for p, q in pairs)
                self.assertGreater(drawn, 1000, f"{new}: セル {row}.{col} に桁・塔が無い")

    def test_steel_takes_the_company_color(self):
        """桁・手すり・脚は色1（#1710）。持ち主の色に置き換わる画素が、夏と雪の桁と脚のセルにある。"""
        for group, name in PAIRS:
            new = name + "_trestle"
            with Image.open(path(group, new, "png")) as b:
                got = b.convert("RGB")
            for row, col in DECKS + PILLARS:
                box = (col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL)
                pixels = list(got.crop(box).get_flattened_data())
                painted = sum(p in playercolor.PC1 for p in pixels)
                self.assertGreater(painted, 500, f"{new}: セル {row}.{col} の鋼が会社の色でない")
                if (row, col) not in DECKS:
                    continue
                # 縁と手すりだけでも 500 を超えるので、足した桁（今の橋で透けている画素）の色も見る
                with Image.open(path(group, name, "png")) as a:
                    old = a.convert("RGB").crop(box).get_flattened_data()
                girder = [q for p, q in zip(old, pixels) if p == CLEAR and q != CLEAR]
                share = sum(q in playercolor.PC1 for q in girder) / len(girder)
                self.assertGreater(share, 0.9 if row == 0 else 0.4, f"{new}: セル {row}.{col} の桁が会社の色でない")

    def test_cursor_badge_shows_the_dat_speed(self):
        """カーソルの速さの札は、dat の速さと同じ速さの線路の札と同じ絵（#1710）。"""
        def badge(group, name):
            values = way_icons.read_dat(path(group, name, "dat"))
            row, col = way_icons.cell_of(values["cursor"])
            with Image.open(path(group, name, "png")) as img:
                cell = img.convert("RGB").crop((col * CELL, row * CELL, (col + 1) * CELL, row * CELL + CURSOR_SIGN))
            return values["topspeed"], cell.tobytes()

        for group, name, same in (("rail", "pak256_rail_bridge_trestle", "pak256_rail_light"),
                                  ("narrow", "pak256_narrow_rail_bridge_trestle", "pak256_narrow_rail_bridge")):
            speed, drawn = badge(group, name)
            want_speed, want = badge(group, same)
            self.assertEqual(speed, want_speed, f"{name}: 比べる先の速さが違う")
            self.assertEqual(drawn, want, f"{name}: 札が速さ {speed} の物でない")

    def test_snow_is_only_in_snow_cells(self):
        for group, name in PAIRS:
            new = name + "_trestle"
            with Image.open(path(group, name, "png")) as a, Image.open(path(group, new, "png")) as b:
                old, got = a.convert("RGB"), b.convert("RGB")
            # (夏のセル, 雪のセル): 脚 2 向き、桁 2 向き。桁は足した画素だけを数える
            for summer, snow in (((2, 0), (10, 0)), ((2, 1), (10, 1)), ((0, 2), (8, 2)), ((0, 3), (8, 3))):
                count = []
                for row, col in (summer, snow):
                    box = (col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL)
                    pairs = zip(old.crop(box).get_flattened_data(), got.crop(box).get_flattened_data())
                    count.append(sum(bright(q) and (summer[0] == 2 or p == CLEAR) for p, q in pairs))
                self.assertEqual(count[0], 0, f"{new}: 夏のセル {summer} に雪がある")
                self.assertGreater(count[1], 100, f"{new}: 雪のセル {snow} に雪が無い")

    def test_icon_is_drawn_from_the_sheet(self):
        """way.json が無く test_way_icons.py の対象外なので、アイコンがシートと合うことはここで見る。"""
        for group, name in PAIRS:
            new = name + "_trestle"
            with tempfile.TemporaryDirectory() as work:
                sheet = shutil.copy(path(group, new, "png"), work)
                way_icons.write(sheet, new, {new: os.path.join(ROOT, "infra", group, new, "way.json")})
                with Image.open(sheet) as a, Image.open(path(group, new, "png")) as b:
                    box = (0, 0, CELL, CELL)
                    self.assertEqual(a.convert("RGB").crop(box).tobytes(), b.convert("RGB").crop(box).tobytes(), f"{new}: アイコンが古い。render_trestle.py --assemble を流す")


if __name__ == "__main__":
    unittest.main()
