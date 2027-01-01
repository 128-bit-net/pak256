"""谷を渡る鉄橋（pak256_*_rail_bridge_trestle。#1445）の確かめ。MIT License。

シートは今の橋のシートに部材を重ねた物（objects/bridge/trestle/blender/render_trestle.py）。標準軌だけは、低速の線路の見た目で描いた仮の橋を
元にする（#1645。仮の橋のシートはコミットしない）ので、床の画素の比べは狭軌だけで、標準軌は低速の線路の絵とつながることを見る。
dat の値が今の橋と同じで（標準軌だけは速さと値段が低速の橋の値。#1645）、床が枕木と板で、今の橋の青い鋼が残らず、
会社の色（色1。#1710・#1748）が手すりと床の縁だけであることを見る。雪の脚だけは新しいセル（行 10）に持つ。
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
CURSOR_SIGN = 188  # カーソルのセル（0.1）のこの行より上は道具の印


def path(group, name, ext):
    return os.path.join(ROOT, "infra", group, name, f"{name}.{ext}")


def bright(p):
    """雪の明るさ（鋼の灰はここまで明るくならない）。"""
    return p != CLEAR and min(p) >= 190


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

    def test_shape_unchanged_and_no_blue(self):
        """床の描き替えで、仮の橋の絵の形（絵のある画素）は変わらない。塗り残した青い鋼は、雪の影のほかに無い（#1748）。"""
        for group, name in PAIRS:
            new = name + "_trestle"
            with Image.open(path(group, name, "png")) as a, Image.open(path(group, new, "png")) as b:
                old, got = np.array(a.convert("RGB")), np.array(b.convert("RGB"))
            self.assertEqual(old.shape, got.shape, new)
            for (row, col), _ in render_trestle.DECK_CELLS.items():
                at = np.s_[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]
                self.assertEqual(int(((old[at] != CLEAR).any(2) & (got[at] == CLEAR).all(2)).sum()), 0, f"{new}: セル {row}.{col} の床が欠けた")
                v = got[at].astype(int)
                company = (got[at][:, :, None] == np.array(playercolor.PC1, np.uint8)).all(3).any(2)
                left = (v[..., 2] - v[..., 0] >= 12) & (v.max(2) < 172) & ~company
                self.assertLess(int(left.sum()), 20, f"{new}: セル {row}.{col} に青い鋼が残る")

    def test_source_bridge_follows_the_bridge(self):
        """鉄橋の元の仮の橋は、手すりと床の縁の会社の色が付く（#1748）。部品のマスクも途中の絵に残す。狭軌は床の灰色をそろえる地上の線路を ground で指す（#1709）。"""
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
                out = os.path.join(root, "build", "ami_way", "out", written["name"], "src256")
                os.makedirs(out)
                for part in render_trestle.MASKS:
                    with open(os.path.join(out, f"{written['name']}_{part}.png"), "wb") as f:
                        f.write(b"mask")

            with tempfile.TemporaryDirectory() as root, mock.patch.object(render_trestle, "ROOT", root), \
                    mock.patch.object(render_trestle.subprocess, "run", run):
                for thing in filter(None, (source, light)):
                    os.makedirs(os.path.join(root, thing))
                    shutil.copy(os.path.join(ROOT, thing, "way.json"), os.path.join(root, thing))
                render_trestle.draw_source(key, root)
                with self.subTest(key):
                    self.assertEqual((written["name"], written.get("company_color"), written.get("ground")), (name, None, ground))
                    speed = render_trestle.VALUES.get(key, {}).get("topspeed")   # カーソルの札の速さ（#1710）
                    if speed:
                        self.assertEqual(written["dat"]["topspeed"], speed)
                    for made in (render_trestle.source_sheet(key, root), *(render_trestle.mask_sheet(key, root, m) for m in render_trestle.MASKS)):
                        self.assertTrue(os.path.isfile(made), made)

    def test_floor_has_sleepers_under_the_track_and_planks_beside_it(self):
        """床は、線路の下が暗いすき間と枕木、その外が木の板。レールの位置と枕木の幅は軌間に合わせる（#1748）。"""
        for group, name in PAIRS:
            track = render_trestle.TRACKS[group]
            self.assertGreater(track["tie"] * 2, track["rails"][1] - track["rails"][0], name)
            with Image.open(path(group, name + "_trestle", "png")) as img:
                sheet = np.array(img.convert("RGB"))
            for (row, col) in ((0, 2), (0, 3), (1, 0), (3, 2)):
                axis, rise = render_trestle.DECK_CELLS[row, col]
                picture, inside, _ = render_trestle.floor_art(group, axis, rise, False)
                cell = sheet[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]
                near = np.abs(picture.astype(int) - cell).max(2) <= 24   # 坂の床は明るさを合わせるので、少し違う
                self.assertGreater(near[inside].mean(), 0.8, f"{name}: セル {row}.{col}")
                # 線路の下だけでも比べる（板が多いので、全体だけではレールや枕木が消えても通る）
                u, _ = render_trestle.floor_plane(axis, rise)
                size = render_trestle.WINDOW[1] - render_trestle.WINDOW[0]
                bed = (np.abs(u - sum(track["rails"]) / 2) < track["tie"]).reshape(size, 4, size, 4).all(axis=(1, 3))
                bed = np.pad(bed, (render_trestle.WINDOW[0], CELL - render_trestle.WINDOW[1])) & inside
                self.assertGreater(near[bed].mean(), 0.8, f"{name}: セル {row}.{col} の線路の下")
        self.assertLess(render_trestle.TRACKS["narrow"]["tie"], render_trestle.TRACKS["rail"]["tie"])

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

    def test_company_color_is_only_on_the_railing_and_the_deck_edge(self):
        """会社の色は手すりと床の縁だけ。足した桁（今の橋で透けている画素）と脚は鋼の灰（#1748）。"""
        for group, name in PAIRS:
            new = name + "_trestle"
            with Image.open(path(group, name, "png")) as a, Image.open(path(group, new, "png")) as b:
                old, got = np.array(a.convert("RGB")), np.array(b.convert("RGB"))
            for row, col in DECKS + PILLARS:
                at = np.s_[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]
                company = (got[at][:, :, None] == np.array(playercolor.PC1, np.uint8)).all(3).any(2)
                if (row, col) in PILLARS:
                    self.assertEqual(int(company.sum()), 0, f"{new}: 脚 {row}.{col} に会社の色がある")
                    continue
                self.assertGreater(int(company.sum()), 500, f"{new}: セル {row}.{col} の手すりが会社の色でない")
                self.assertEqual(int((company & (old[at] == CLEAR).all(2)).sum()), 0, f"{new}: セル {row}.{col} の桁に会社の色がある")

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
