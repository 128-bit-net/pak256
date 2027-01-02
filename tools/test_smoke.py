"""煙（obj=smoke）の検査（docs/smoke.md・#174）。

表が引く煙の名前が smoke.dat に無くても makeobj は組むときに気づかない（産業は必須の参照、車両は必須でない参照）。
つづりの違いは煙が出ないか読み込みの失敗になるので、ここで確かめる。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import contextlib
import glob
import importlib.util
import io
import os
import re
import sys
import unittest
from unittest import mock

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SMOKE = os.path.join(ROOT, "objects", "smoke")
sys.path[:0] = [os.path.join(ROOT, "tools"), SMOKE]
import smoke_spec as SPEC  # noqa: E402
from specialcolors import SPECIAL  # noqa: E402


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FINISH = load("smoke_finish", os.path.join(SMOKE, "blender", "finish.py"))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def defined():
    return set(re.findall(r"^name=(\S+)$", read(os.path.join(SMOKE, "smoke.dat")), re.M))


def references():
    """表の `smoke:` の値（{表の相対パス: 名前}）。"""
    out = {}
    for p in glob.glob(os.path.join(ROOT, "objects", "**", "*.yaml"), recursive=True):
        m = re.search(r"^smoke:\s*([^\s#]+)", read(p), re.M)
        if m:
            out[os.path.relpath(p, ROOT).replace(os.sep, "/")] = m.group(1)
    return out


class SmokeTest(unittest.TestCase):
    def test_references_exist(self):
        for path, name in references().items():
            self.assertIn(name, defined(), f"{path}: 煙 {name} が objects/smoke/smoke.dat に無い")

    def test_expected_objects_smoke(self):
        got = {os.path.basename(p)[: -len(".yaml")]: n for p, n in references().items()}
        self.assertEqual(got, {
            "coal_power_plant": "pak256_smoke_chimney",
            "refinery": "pak256_smoke_chimney",
            "sawmill": "pak256_smoke_chimney",
            "steel_mill": "pak256_smoke_chimney",
            "food_factory": "pak256_smoke_chimney",
            "railcar": "pak256_smoke_diesel",
            "railcar_2": "pak256_smoke_diesel",
            "diesel_loco": "pak256_smoke_diesel",
            "diesel_loco_2": "pak256_smoke_diesel",
            "diesel_loco_1995": "pak256_smoke_diesel",
            "diesel_loco_1970": "pak256_smoke_diesel",
            "railcar_1980": "pak256_smoke_diesel",
            "steam_loco": "pak256_smoke_steam",
            "steam_loco_1900": "pak256_smoke_steam",
            "ferry": "pak256_smoke_ship",
            "cargo_ship": "pak256_smoke_ship",
            "large_ferry": "pak256_smoke_ship",
            "liner": "pak256_smoke_ship",
            "push_tug": "pak256_smoke_ship",
            "tanker": "pak256_smoke_ship",
            "mail_ship": "pak256_smoke_ship",
            "freighter": "pak256_smoke_ship",
            "container_ship": "pak256_smoke_ship", "catamaran": "pak256_smoke_ship",
        })

    def test_dat_matches_script(self):
        ds = load("draw_smoke", os.path.join(SMOKE, "draw_smoke.py"))
        self.assertEqual(read(os.path.join(SMOKE, "smoke.dat")), ds.dat_text())

    def test_chimney_smoke_place(self):
        # 表の位置が、今の煙突の寸法から出した値と同じこと（煙突を動かして流し直し忘れたら落ちる）
        art = load("industry_art", os.path.join(ROOT, "objects", "industry", "industry_art.py"))
        # 産業の描くスクリプト（objects/industry/*/draw_*.py）の物の一覧（OBJECTS）を回す。煙の位置を持つ物は chimney を持つ
        found = set()
        for script_path in sorted(glob.glob(os.path.join(ROOT, "objects", "industry", "*", "draw_*.py"))):
            folder = os.path.dirname(script_path)
            module = load(os.path.basename(script_path)[:-3], script_path)
            for obj in module.OBJECTS:
                table = read(os.path.join(folder, obj["key"] + ".yaml"))
                if "chimney" not in obj:
                    self.assertNotIn("smoketile", table, f"{obj['key']}: 煙の位置があるのに chimney が無い")
                    continue
                found.add(obj["key"])
                tile, offset = art.smoke_place(obj["chimney"])
                if obj.get("layouts", 1) == 1:
                    self.assertIn(f'smoketile: {{0: "{tile}"}}', table, obj["key"])
                    self.assertIn(f'smokeoffset: {{0: "{offset}"}}', table, obj["key"])
                    continue
                # 向きのある物は、本体が使う添字 (4 - 配置) % 4 に、回した煙突の口を書く。配置 0 は回さない位置
                tiles, offsets = art.smoke_places(obj["chimney"], obj["w"], obj["layouts"])
                self.assertEqual((tiles[0], offsets[0]), (tile, offset), obj["key"])
                if obj["key"] == "sawmill":   # 回す向きと添字の対応を、ゲームで合うと確かめた値で固定する（#1418）
                    self.assertEqual(tiles, {0: "1,0", 1: "1,1", 2: "0,1", 3: "0,0"})
                for key, values in (("smoketile", tiles), ("smokeoffset", offsets)):
                    want = ", ".join(f'{i}: "{v}"' for i, v in values.items())
                    self.assertIn(f"{key}: {{{want}}}", table, obj["key"])
        self.assertTrue(found, "煙突を持つ産業が 1 つも見つからない")  # 何が煙を出すかは test_expected_objects_smoke が守る

    def test_png_frames_match_dat(self):
        # 絵の幅がコマ数と合うこと（image[N] の分だけ 256px のセルが並ぶ）
        for spec in SPEC.SMOKES:
            with Image.open(png(spec)) as im:
                self.assertEqual((im.mode, im.size), ("RGBA", (SPEC.CELL * spec["frames"], SPEC.CELL)), spec["name"])


def png(spec):
    return os.path.join(SMOKE, spec["stem"] + ".png")


def frames(spec):
    """コマごとの (不透明度の並び, 見える画素の色の集合)。"""
    with Image.open(png(spec)) as im:
        for i in range(spec["frames"]):
            cell = im.crop((i * SPEC.CELL, 0, (i + 1) * SPEC.CELL, SPEC.CELL))
            px = cell.tobytes()
            alpha = list(px[3::4])
            yield alpha, {c for c, a in zip(zip(px[0::4], px[1::4], px[2::4]), alpha) if a}


class ArtTest(unittest.TestCase):
    """コミットしてある絵（Blender で描いて finish.py で縮めた物）。Blender は使わない。"""

    @classmethod
    def setUpClass(cls):
        cls.frames = {s["stem"]: list(frames(s)) for s in SPEC.SMOKES}

    def test_only_one_grey_that_survives_343(self):
        # 半透明の色は、本体が赤 3・緑 4・青 3 ビットに落とす。落とした後に 3 色が同じ値になる灰色だけなら、緑や紫に寄らない。特別な色も出ない
        for spec in SPEC.SMOKES:
            r, g, b = FINISH.ink(spec["color"])
            self.assertEqual((r & 0xE0, g & 0xF0, b & 0xE0), spec["color"], spec["stem"])
            self.assertEqual(len(set(spec["color"])), 1, spec["stem"])
            self.assertNotIn(r << 16 | g << 8 | b, SPECIAL)
            for i, (_, colours) in enumerate(self.frames[spec["stem"]]):
                self.assertEqual(colours, {(r, g, b)}, f"{spec['stem']} の {i} 番目のコマ")

    def test_chimney_and_steam_are_darker_than_snow(self):
        # 雪の地面の絵と 32（色 1 段）以上暗さが離れていないと、煙が溶ける（#922）
        with Image.open(os.path.join(ROOT, "objects", "ground", "temperate", "texture-climate.png")) as im:
            snow = im.convert("L").crop((7 * 256, 0, 8 * 256, 256)).resize((1, 1), Image.BOX).getpixel((0, 0))
        for stem in ("chimney", "steam"):
            self.assertLess(SPEC.BY_STEM[stem]["color"][0], snow - 32, stem)

    def test_every_pixel_is_translucent(self):
        # 不透明な画素（奥の車両を隠す）と、消えるはずのごく薄い画素が無い
        for stem, fs in self.frames.items():
            for i, (alpha, _) in enumerate(fs):
                seen = [a for a in alpha if a]
                self.assertTrue(seen, f"{stem} の {i} 番目のコマが空")
                self.assertGreaterEqual(min(seen), FINISH.ALPHA_MIN, (stem, i))
                self.assertLessEqual(max(seen), FINISH.ALPHA_MAX, (stem, i))

    def test_no_alpha_that_the_game_draws_darker(self):
        """本体が 8・16・24 の段だけ別の計算で描くので、その段になる α を持たない（暗い緑の線になる）。"""
        for stem, fs in self.frames.items():
            for i, (alpha, _) in enumerate(fs):
                self.assertFalse({v for v in alpha if v and v // 8 in (8, 16, 24)}, (stem, i))

    def test_peak_alpha_follows_the_spec(self):
        """値の表の alpha を変えて、PNG を組み直し忘れたら落ちる。"""
        for spec in SPEC.SMOKES:
            for i, ((alpha, _), peak) in enumerate(zip(self.frames[spec["stem"]], SPEC.frame_values(spec, "alpha"))):
                top = min(FINISH.ALPHA_MAX, peak * 255)   # 陰影（VEIL）の分だけ、値より少し下がる
                self.assertTrue(0.78 * top <= max(alpha) <= top + 4, (spec["stem"], i, max(alpha), top))

    def test_smoke_stays_on_its_centre(self):
        # 粒の重心が、出る位置を決める中心（docs/smoke.md の表）から 2px 以内
        for spec in SPEC.SMOKES:
            for i, (alpha, _) in enumerate(self.frames[spec["stem"]]):
                total = sum(alpha)
                x = sum(a * (k % SPEC.CELL + 0.5) for k, a in enumerate(alpha)) / total
                y = sum(a * (k // SPEC.CELL + 0.5) for k, a in enumerate(alpha)) / total
                self.assertLess(max(abs(x - spec["center"][0]), abs(y - spec["center"][1])), 2, (spec["stem"], i, x, y))

    def test_grows_and_fades_without_jumps(self):
        # コマが進むほど広がり、後半は薄れるだけで、隣のコマで面積が 1.75 倍を超えて変わらない（大きさが急に飛んで見えない。前の絵は 2.5 倍まであった）
        for stem, fs in self.frames.items():
            peaks = [max(alpha) for alpha, _ in fs]
            areas = [sum(a >= 0.15 * peak for a in alpha) for (alpha, _), peak in zip(fs, peaks)]
            half = peaks[len(peaks) // 2:]
            self.assertTrue(half == sorted(half, reverse=True) and half[-1] < 0.6 * max(peaks), (stem, peaks))      # 前半は濃さがほぼ同じ。後半は薄れるだけ
            for a, b in zip(areas, areas[1:]):
                self.assertTrue(0.95 * a < b <= 1.75 * a, (stem, areas))


class SpecTest(unittest.TestCase):
    def test_frame_values_keep_both_ends(self):
        spec = {"frames": 5, "radius": (10, 20, 40)}
        self.assertEqual(SPEC.frame_values(spec, "radius"), [10, 15, 20, 30, 40])

    def test_doc_table_matches_the_spec(self):
        # docs/smoke.md の「煙の物」の表のコマ数・半径・中心・灰色が、値の表と同じこと
        doc = read(os.path.join(ROOT, "docs", "smoke.md"))
        for s in SPEC.SMOKES:
            row = next((ln for ln in doc.splitlines() if ln.startswith(f"| `{s['name']}` |")), "")
            cols = [c.strip() for c in row.strip("|").split("|")]
            self.assertEqual(cols[2:], [str(s["color"][0]), str(s["frames"]), f"{s['radius'][0]} → {s['radius'][-1]}px",
                                        f"{s['alpha'][0]:.2f} → {s['alpha'][-1]:.2f}", f"({s['center'][0]}, {s['center'][1]})"], s["name"])

    def test_marker_is_written_elsewhere(self):
        ds = load("draw_smoke", os.path.join(SMOKE, "draw_smoke.py"))
        for spec in SPEC.SMOKES:
            im = ds.marker_sheet(spec)
            self.assertEqual(im.size, (SPEC.CELL * spec["frames"], SPEC.CELL))
            self.assertEqual(im.getpixel(spec["center"]), ds.MARKER)
        with mock.patch.object(sys, "argv", ["draw_smoke.py", "--marker"]), contextlib.redirect_stderr(io.StringIO()):
            self.assertRaises(SystemExit, ds.main)


def raw(draw):
    """描いた 1 コマの代わり（3 倍、384px 四方の RGBA）。draw は (x, y) → RGBA。"""
    im = Image.new("RGBA", (FINISH.BOX * FINISH.SS,) * 2, (0, 0, 0, 0))
    for (x0, y0, x1, y1), c in draw:
        im.paste(c, (x0, y0, x1, y1))
    return im


class FinishTest(unittest.TestCase):
    """煙の縮め方（objects/smoke/blender/finish.py）。Blender は使わない。"""

    def test_translucent_edge_is_kept(self):
        # 3 画素の升の 1/3 だけが不透明なら、α は 1/3 で残り、明るさは透明の黒に引かれない
        c = FINISH.BOX * FINISH.SS // 2
        lum, al = FINISH.shrink(raw([((c - 31, c - 30, c + 31, c + 30), (90, 90, 90, 255))]))
        mid = FINISH.BOX // 2
        self.assertAlmostEqual(al[mid][mid - 11], 1 / 3)
        self.assertAlmostEqual(lum[mid][mid - 11], 90)
        self.assertEqual(al[mid][mid - 12], 0)

    def test_offset_is_moved_back_to_the_middle(self):
        c = FINISH.BOX * FINISH.SS // 2
        square = [((c - 30, c - 30, c + 30, c + 30), (90, 90, 90, 255))]
        moved = [((c - 30 + 12, c - 30 - 9, c + 30 + 12, c + 30 - 9), (90, 90, 90, 255))]
        self.assertTrue(FINISH.shrink(raw(square)) == FINISH.shrink(raw(moved)))    # assertEqual は、違うときに全画素の差を作って止まる

    def test_empty_and_odd_sizes_stop(self):
        self.assertRaises(ValueError, FINISH.shrink, raw([]))
        self.assertRaises(ValueError, FINISH.shrink, Image.new("RGBA", (10, 10), (1, 1, 1, 255)))

    def test_smoke_reaching_the_box_edge_stops(self):
        rows = [[0] * FINISH.BOX for _ in range(FINISH.BOX)]
        rows[5][FINISH.BOX - 1] = 40
        self.assertRaises(ValueError, FINISH.cell, SPEC.SMOKES[0], rows)

    def test_smoke_below_the_cell_stops(self):
        spec = dict(SPEC.BY_STEM["diesel"], center=(128, 200))      # 四角の上の端が 136 なので、120 行目から下がはみ出す
        rows = [[0] * FINISH.BOX for _ in range(FINISH.BOX)]
        rows[119][60] = 40
        self.assertEqual(FINISH.cell(spec, rows).getpixel((124, 255))[3], 40)
        rows[120][60] = 40
        self.assertRaises(ValueError, FINISH.cell, spec, rows)

    def test_colour_that_is_not_kept_stops(self):
        for color in ((170, 160, 160), (160, 168, 160), (160, 160, 176), (256, 256, 256)):
            self.assertRaises(ValueError, FINISH.ink, color)

    def test_wrong_number_of_frames_stops(self):
        self.assertRaises(ValueError, FINISH.sheet, SPEC.SMOKES[0], [raw([])])


if __name__ == "__main__":
    unittest.main()
