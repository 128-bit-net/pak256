"""grain_check.py の検査。MIT License。

    python -X utf8 tools/test_grain_check.py
"""
import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import grain_check  # noqa: E402

SIZE = 128


def flat(color=(120, 110, 100), alpha=255):
    """1 色の面（RGBA）。"""
    return np.tile(np.array([*color, alpha], np.uint8), (SIZE, SIZE, 1))


def grainy(base=120, spread=12):
    """粒のある面。明るさの幅は spread*2 まで。"""
    noise = np.random.default_rng(1).integers(-spread, spread + 1, (SIZE, SIZE, 1))
    a = flat()
    a[..., :3] = (base + noise).astype(np.uint8)
    return a


def on_background(face, background):
    """face を中央の 3/4 に置き、外を background にする。"""
    out = background.copy()
    edge = SIZE // 8
    out[edge:-edge, edge:-edge] = face[edge:-edge, edge:-edge]
    return out


class Shares(unittest.TestCase):
    def test_flat(self):
        summer, snow = grain_check.shares(flat())
        self.assertEqual(summer, 1.0)
        self.assertIsNone(snow)

    def test_grainy(self):
        summer, _ = grain_check.shares(grainy())
        self.assertLess(summer, 0.01)

    def test_alpha_background_is_not_a_flat_face(self):
        # アルファで抜いた背景（黒の 1 色）を面に数えると、粒のある物でも高い値になる
        summer, _ = grain_check.shares(on_background(grainy(), flat((0, 0, 0), 0)))
        self.assertLess(summer, 0.01)
        summer, _ = grain_check.shares(on_background(grainy(), flat((0, 0, 0), 128)))
        self.assertLess(summer, 0.01)

    def test_transparent_color_background_is_not_a_flat_face(self):
        summer, snow = grain_check.shares(on_background(grainy(), flat(grain_check.TRANSPARENT)))
        self.assertLess(summer, 0.01)
        self.assertIsNone(snow)

    def test_edges_are_not_faces(self):
        # 明るさの差が大きい縞の境目は面に数えない。縞の中はどれも平ら
        a = flat((60, 60, 60))
        a[:, (np.arange(SIZE) // 8) % 2 == 1, :3] = 180
        self.assertEqual(grain_check.shares(a)[0], 1.0)

    def test_snow_is_counted_apart(self):
        summer, snow = grain_check.shares(flat((230, 232, 235)))
        self.assertIsNone(summer)
        self.assertEqual(snow, 1.0)

    def test_summer_and_snow_border(self):
        self.assertEqual(grain_check.shares(flat((190, 190, 190))), (1.0, None))
        self.assertEqual(grain_check.shares(flat((191, 191, 191))), (None, 1.0))

    def test_small_face_is_not_measured(self):
        self.assertEqual(grain_check.shares(flat()[:20, :20]), (None, None))
        self.assertEqual(grain_check.shares(flat()[:3, :3]), (None, None))

    def test_blocks_give_the_same_values(self):
        a = on_background(grainy(spread=2), flat((0, 0, 0), 0))
        whole = grain_check.shares(a)
        with mock.patch.object(grain_check, "BLOCK", 7), mock.patch.object(grain_check, "MIN_WINDOWS", 1):
            self.assertAlmostEqual(grain_check.shares(a)[0], whole[0])


class Category(unittest.TestCase):
    def test_folders(self):
        for path, kind in (("objects/city/town_buildings/shop.png", "街"),
                           ("infra/road/pak256_road_city/pak256_road_city.png", "道"),
                           ("infra/rail/pak256_rail/pak256_rail.png", "線路"),
                           ("objects/station/ports/x.png", "駅と港"),
                           ("objects/industry/a/a.png", "産業"),
                           ("objects/vehicle/rail/a/a.png", "車両"),
                           ("objects/citycar/a/a.png", "車両"),
                           ("infra/crossing/a/a.png", "道"),
                           ("infra/canal/a/a.png", "道"),
                           ("infra/narrow/a/a.png", "線路"),
                           ("infra/wide/a/a.png", "線路"),
                           ("infra/monorail/a/a.png", "線路"),
                           ("infra/tram/a/a.png", "線路"),
                           ("objects/airport/apron/apron.png", "空港"),
                           ("objects/airport/terminal_a/terminal_a.png", "空港の建物"),
                           ("objects/airport/control_tower/control_tower.png", "空港の建物"),
                           ("objects/scenery/trees/oak.png", "その他")):
            self.assertEqual(grain_check.category(path), kind, path)

    def test_every_infra_folder_has_a_kind(self):
        # infra に置き場が増えたら、FOLDERS に足す（足し忘れると「その他」になり、超えても挙がらない）
        infra = os.path.join(os.path.dirname(HERE), "infra")
        for name in os.listdir(infra):
            if os.path.isdir(os.path.join(infra, name)):
                self.assertIn(f"infra/{name}", grain_check.FOLDERS)

    def test_limits_match_the_document(self):
        with open(os.path.join(os.path.dirname(HERE), "docs", "blender-art.md"), encoding="utf-8") as f:
            section = f.read().split("## のっぺりした面の検査")[1].split("\n## ")[0]
        rows = re.findall(r"^\| ([^|]+?) \|[^|]*\| ([0-9.]+|無し（値だけ）) \|", section, re.M)
        documented = {kind: None if value.startswith("無し") else float(value) for kind, value in rows}
        self.assertEqual(documented, grain_check.LIMITS)

    def test_excluded(self):
        for path in ("objects/station/road_stops/bus_stop_glow.png", "objects/station/road_stops/bus_stop_cursor.png",
                     "objects/gui/menu_general.png", "objects/industry/blender/texture.png", "site/public/a.png",
                     "objects/city/town_buildings/shop.yaml"):
            self.assertIsNone(grain_check.category(path), path)


class Report(unittest.TestCase):
    ROWS = [("objects/city/a/flat.png", 0.9, None), ("objects/city/a/ok.png", 0.1, 0.9),
            ("objects/scenery/b/flat.png", 0.9, None), ("objects/city/a/small.png", None, None)]

    def test_only_over_the_limit_is_listed(self):
        self.assertEqual([x[0] for x in grain_check.over(self.ROWS)], ["objects/city/a/flat.png"])
        text = "\n".join(grain_check.report(self.ROWS))
        self.assertIn("objects/city/a/flat.png: 街 0.90（しきい値 0.25。雪 -）", text)
        self.assertNotIn("ok.png", text)
        self.assertNotIn("::warning", text)

    def test_snow_value_is_shown(self):
        rows = [("objects/city/a/flat.png", 0.9, 0.5)]
        self.assertIn("雪 0.50", "\n".join(grain_check.report(rows)))
        text = "\n".join(grain_check.report(rows, distribution=True))
        self.assertIn("街: 1 枚 / 0.50 / 0.50 / 0.50", text.split("種類ごとの雪の値")[1])

    def test_annotation(self):
        text = "\n".join(grain_check.report(self.ROWS, annotate=True))
        self.assertIn("::warning file=objects/city/a/flat.png", text)


class Icons(unittest.TestCase):
    def test_icon_and_cursor_cells_are_not_counted(self):
        # 粒のある絵の隣の升に、1 色の四角（メニューのアイコン）がある。dat・表が指す升は数えない
        with tempfile.TemporaryDirectory() as root:
            folder = os.path.join(root, "objects", "city", "a")
            os.makedirs(folder)
            sheet = np.zeros((256, 768, 4), np.uint8)
            sheet[:SIZE, :SIZE] = grainy()
            for left in (256, 512):
                sheet[32:224, left + 32:left + 224] = (90, 90, 90, 255)
            Image.fromarray(sheet, "RGBA").save(os.path.join(folder, "a.png"))
            path = "objects/city/a/a.png"
            self.assertGreater(grain_check.measure(path, root)[1], 0.5)
            for name, text in (("a.dat", "icon=> a.0.1\ncursor=a.0.2,0,-16\n"),
                               ("a.yaml", 'icon: "> a.0.1"\ncursor: a.0.2,0,-16\n')):
                with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                    f.write(text)
                self.assertLess(grain_check.measure(path, root)[1], 0.01, name)
                os.remove(os.path.join(folder, name))

    def test_cell_size(self):
        with tempfile.TemporaryDirectory() as root:
            with open(os.path.join(root, "a.dat"), "w", encoding="utf-8") as f:
                f.write("cell_size=512\nicon=> a.0.1\n---\nicon=> a.2.0\nicon=> other.0.0\n")
            self.assertEqual(grain_check.icon_cells("a.png", root), [(0, 512, 256), (512, 0, 512)])


class SubFolder(unittest.TestCase):
    def test_table_in_the_parent_folder(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "objects", "city", "a", "img"))
            with open(os.path.join(root, "objects", "city", "a", "a.dat"), "w", encoding="utf-8") as f:
                f.write("icon=> img/a.0.1\n")
            self.assertEqual(grain_check.icon_cells("objects/city/a/img/a.png", root), [(256, 0, 256)])


class Changed(unittest.TestCase):
    def test_changed_sheets_and_exit_code(self):
        with tempfile.TemporaryDirectory() as root:
            def git(*args):
                subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=root, check=True,
                               capture_output=True)

            def put(rel, rgba):
                path = os.path.join(root, rel)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                Image.fromarray(rgba, "RGBA").save(path)

            git("init", "-q")
            put("objects/city/a/old.png", flat())
            put("objects/city/a/gone.png", flat())
            git("add", ".")
            git("commit", "-qm", "base")
            put("objects/city/a/new.png", flat())
            put("objects/city/a/new_cursor.png", flat())
            os.remove(os.path.join(root, "objects/city/a/gone.png"))
            _, files = grain_check.changed_sheets(root, "HEAD")
            self.assertEqual(files, ["objects/city/a/new.png"])
            self.assertEqual(grain_check.all_sheets(root), ["objects/city/a/new.png", "objects/city/a/old.png"])

    def test_over_the_limit_does_not_fail(self):
        row = ("objects/city/a/flat.png", 0.9, None)
        with mock.patch.object(grain_check, "changed_sheets", return_value=("0" * 40, [row[0]])), \
                mock.patch.object(grain_check, "measure", return_value=row), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(grain_check.main([]), 0)
        self.assertIn("しきい値を超えた物 1 枚", out.getvalue())


if __name__ == "__main__":
    unittest.main()
