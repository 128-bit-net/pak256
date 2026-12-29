"""砂利の線路の絵の灰色のまだら取り（#954）の検査。加工そのもの（ami_way_hooks.level_track）と、コミット済みの PNG を見る。MIT License。

本体は色を 8 段きざみに落とす。石 1 個ごとに明るさと色味が違う砂利では、赤だけが 1 段上の画素が散ると赤紫のまだらに見える。
"""
import os
import re
import sys
import tempfile
import unittest

from PIL import Image

try:
    import numpy as np
except ImportError:
    np = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ami_way  # noqa: E402
import ami_way_hooks  # noqa: E402

CLEAR = (231, 255, 255)
CELL = 512
WAYS = {"pak256_rail": "infra/rail", "pak256_rail_light": "infra/rail", "pak256_narrow_rail": "infra/narrow", "pak256_wide_rail": "infra/wide"}


def pinkish(colors):
    """(赤紫の画素の数, 灰色の画素の数)。赤紫は、8 段きざみで赤が緑より上、青が緑以上。colors は [(数, (r, g, b)), ...]"""
    bad = total = 0
    for count, (r, g, b) in colors:
        if (r, g, b) == CLEAR or max(r, g, b) - min(r, g, b) > 24:
            continue
        total += count
        if r >> 3 > g >> 3 and b >> 3 >= g >> 3:
            bad += count
    return bad, total


def colors(image):
    return image.getcolors(image.width * image.height)


class LevelTrackTest(unittest.TestCase):
    """level_track と level_track_in（numpy が要る）。"""

    def setUp(self):
        if np is None:
            self.skipTest("numpy が無い")

    def gravel(self):
        """明るさと色味が 1 画素ごとに違う灰色の面（左の列は透明の色、右の列はさびの茶色）"""
        rng = np.random.default_rng(954)
        base = rng.integers(90, 170, (40, 40, 1))
        rgb = (base + rng.integers(-7, 8, (40, 40, 3))).astype(np.uint8)
        rgb[:, 0] = CLEAR
        rgb[:, -1] = (110, 70, 50)
        return rgb

    def test_pink_goes_and_rust_and_clear_stay(self):
        rgb = self.gravel()
        self.assertGreater(pinkish(colors(Image.fromarray(rgb)))[0], 50)
        out = ami_way_hooks.level_track(rgb)
        self.assertEqual(pinkish(colors(Image.fromarray(out)))[0], 0)
        self.assertTrue((out[:, 0] == CLEAR).all())
        self.assertTrue((out[:, -1] == (110, 70, 50)).all())

    def test_deck_and_walls_stay(self):
        """高架の絵では、地上の線路の画素がある所だけが変わる"""
        rgb = self.gravel()
        rgb = np.concatenate([rgb] * 4)
        # 地上の線路のセルは、行と列を取り違えると別の場所になる位置に置く
        ground = np.full((80, 80, 3), CLEAR, dtype=np.uint8)
        ground[40 + 2:40 + 12, 40 + 20:40 + 30] = 0  # セル (1, 1)
        ground[20:35, 40 + 5:40 + 15] = 0  # セル (0, 1)
        out = ami_way_hooks.level_track_in(rgb, ground, [((0, 0), (1, 1)), ((3, 0), (0, 1))], size=40)
        changed = (out != rgb).any(axis=2)
        self.assertTrue(changed[2:12, 20:30].any())
        self.assertTrue(changed[140:155, 5:15].any())
        self.assertEqual(pinkish(colors(Image.fromarray(out[2:12, 20:30])))[0], 0)
        self.assertEqual(pinkish(colors(Image.fromarray(out[140:155, 5:15])))[0], 0)
        changed[2:12, 20:30] = changed[140:155, 5:15] = False
        self.assertFalse(changed.any())

    def test_mask_splits_parts_and_track(self):
        """床の絵は、部品のマスクの中を level_steps、外を outside（線路の処理）でそろえる"""
        with tempfile.TemporaryDirectory() as folder:
            sheet, mask = (os.path.join(folder, n) for n in ("a.png", "a_deck.png"))
            Image.new("RGB", (8, 4), (104, 103, 98)).save(sheet)
            own = Image.new("RGB", (8, 4), (0, 0, 0))
            own.paste((255, 255, 255), (0, 0, 4, 4))
            own.save(mask)
            ami_way.level_sheet(sheet, mask, outside=lambda rgb: rgb // 2)
            with Image.open(sheet) as out:
                r, g, _ = out.getpixel((1, 1))
                self.assertEqual(r >> 3, g >> 3)
                self.assertEqual(out.getpixel((6, 1)), (52, 51, 49))


class CommittedRailTest(unittest.TestCase):
    def assert_no_pink(self, bad, total, least=10000):
        self.assertGreater(total, least, "灰色の画素が少なすぎる（読む絵が違う）")
        self.assertLess(bad / total, 0.005, f"赤紫が {bad}/{total}")

    def test_ground_tracks_have_no_pink(self):
        overlay = {"pak256_rail_overlay": "infra/rail"}  # 重ね敷き（レールだけ）
        for name, folder in {**WAYS, **overlay}.items():
            with self.subTest(name), Image.open(os.path.join(ROOT, folder, name, name + ".png")) as image:
                sheet = image.convert("RGB")
                sheet.paste(CLEAR, (0, 0, 2 * CELL, CELL))  # 0 行の 0・1 列はアイコンとカーソル（2 列から後は直線などのコマ）
                self.assert_no_pink(*pinkish(colors(sheet)))

    def test_floor_tracks_have_no_pink(self):
        """高架・橋・坑口の絵のうち、地上の線路の画素がある所（level_track_in をかける所）"""
        found = ami_way.specs()
        checked = []
        for name, path in found.items():
            way = ami_way.level_ground(name, found)
            if way is None:
                continue
            folder, way_folder = os.path.dirname(path), os.path.dirname(found[way])
            kind = ami_way.load_spec(path)["kind"]
            cells = ami_way_hooks.BRIDGE_CELLS if kind == "bridge" else ami_way_hooks.ELEVATED_CELLS
            if kind == "tunnel":
                dats = os.path.join(folder, name + ".dat"), os.path.join(way_folder, way + ".dat")
                cells = [(ami_way.dat_cell(dats[0], f"backimage[{face}][{season}]"), ami_way.dat_cell(dats[1], f"image[{direction}][0]"))
                         for face, (direction, _, _) in ami_way_hooks.MOUTH_FACES.items() for season in (0, 1)]
            with self.subTest(name), Image.open(os.path.join(folder, name + ".png")) as deck, \
                    Image.open(os.path.join(way_folder, way + ".png")) as ground:
                deck, ground = deck.convert("RGB"), ground.convert("RGB")
                bad = total = 0
                for (row, col), (grow, gcol) in cells:
                    part = deck.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
                    way_cell = ground.crop((gcol * CELL, grow * CELL, (gcol + 1) * CELL, (grow + 1) * CELL))
                    inside = np.asarray(part)[(np.asarray(way_cell) != CLEAR).any(axis=2)]    # 地上の線路の画素がある所
                    kinds, counts = np.unique(inside, axis=0, return_counts=True)
                    b, t = pinkish((int(n), tuple(map(int, c))) for n, c in zip(counts, kinds))
                    bad, total = bad + b, total + t
                # 土の盛り上がる坑口（#1353）は、灰色の側面と縁が土に替わった分だけ少ない（標準軌で 9,058 画素）
                self.assert_no_pink(bad, total, 8000 if ami_way.load_spec(path).get("mound") else 10000)
            checked.append(name)
        self.assertEqual(len(checked), 12, checked)  # 3 つの軌間と高速の線路（#1522）の高架・橋・坑口

    def test_part_names_differ_from_the_deck(self):
        """線路の部品の材質は名前で効く（profile の skin）ので、床まわりの部品（ami_way_deck.py）と同じ名前だと、壁の部品の色まで替わる"""
        names = []
        for tool, pattern in (("ami_way_rail.py", r'\badd\("(\w+)"|\bswap\("(\w+)"'), ("ami_way_deck.py", r'\bflat\("(\w+)"|\bname="(\w+)"')):
            with open(os.path.join(ROOT, "tools", tool), encoding="utf-8") as f:
                names.append({a or b for a, b in re.findall(pattern, f.read())})
        self.assertIn("tie_plate", names[0])
        self.assertIn("plate", names[1])
        self.assertEqual(names[0] & names[1], set())

    def test_every_gravel_track_uses_known_look(self):
        """look は ami_way_rail.LOOKS の名前（Blender の外では読めないので、ソースの表の名前で見る）"""
        with open(os.path.join(ROOT, "tools", "ami_way_rail.py"), encoding="utf-8") as f:
            text = f.read()
        looks = text[text.index("\nLOOKS = {"):text.index("\n}\n", text.index("\nLOOKS = {"))]
        for name, path in ami_way.specs().items():
            spec = ami_way.load_spec(path)
            if spec["kind"] not in ami_way.RAIL_KINDS:  # 別の表（tools/test_crossing_art.py・test_way_surface.py が見る）
                continue
            look = spec.get("look", "standard")
            self.assertIn(f'\n    "{look}": dict(', looks, name)


if __name__ == "__main__":
    unittest.main()
