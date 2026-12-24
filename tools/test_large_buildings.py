"""2x2 升の大きな市内建築物（objects/city/large_buildings/。#1052）の表と絵の検査。MIT License。

- 表（.yaml）が draw_large_buildings.py の出力と同じ。種別・段・登場年・大きさと、訳がある。
- 段 4 の商業の建物が 1 種も建てられない年が無い（最初の登場の年より後）。
- 4 つの配置 × 4 升 × 季節 4 枚の参照がそろい、引くセルが空でない。4 つの配置・夏と雪の絵が互いに違う。
- 特別な色が無い（夜の灯りは front の半透明だけ）。絵が敷地の菱形より下・左右へ出ず、下の 2 辺は全部塗ってある。
- 夜の灯りが、どの配置・季節の front にもあり、back の絵の上だけにある。升に切って戻すと、元の絵と同じになる（灯りが升の境で切れない）。
    python -X utf8 -m unittest tools/test_large_buildings.py
"""
import functools
import glob
import os
import sys
import unittest

import numpy as np
import yaml
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FOLDER = os.path.join(ROOT, "objects", "city", "large_buildings")
sys.path[:0] = [HERE, os.path.join(HERE, "blender"), FOLDER, os.path.join(FOLDER, "blender")]
import cells  # noqa: E402
import draw_large_buildings as D  # noqa: E402
import lights  # noqa: E402
import render_large_buildings as R  # noqa: E402
from specialcolors import SPECIAL, TRANSPARENT  # noqa: E402

VALUES = {"department_store_arcade": (4, 100, 1936, 1965), "office_tower_white": (4, 100, 1970, 2000),
          "department_store_rooftop": (4, 100, 1956, None), "office_tower_twin": (4, 100, 1988, None),
          "department_store_corner": (4, 100, 1932, 1960), "office_tower_curved": (4, 100, 2003, None)}   # level・chance・登場年・引退年
MIN_LIT = {"department_store_arcade": 3000, "office_tower_white": 900, "department_store_rooftop": 6000, "office_tower_twin": 1500,
           "department_store_corner": 1200, "office_tower_curved": 1500}   # 1 つの配置・季節の front の画素の下限
WARM = {lights._rgb(c) for c in lights._WARM}
CELL, N = D.CELL, D.N
VIEWS = [(d, w) for d in range(D.LAYOUTS) for w in (0, 1)]


def load(b):
    with open(os.path.join(FOLDER, f"{b['key']}.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


@functools.lru_cache(maxsize=None)
def sheet(key):
    with Image.open(os.path.join(FOLDER, f"{key}.png")) as im:
        assert im.mode == "RGBA", im.mode
        return im.copy()


def refs(b, image):
    """{(配置, y, x, 季節): (行, 列)}。参照の形が違えば止まる"""
    out = {}
    for d, ys in load(b)[image].items():
        for y, xs in ys.items():
            for x, heights in xs.items():
                assert list(heights) == [0] and list(heights[0]) == [0], heights
                for s, ref in heights[0][0].items():
                    name, *offset = ref.split(",")
                    stem, r, c = name.split(".")
                    assert (stem, offset) == (b["key"], ["-128", "-128"]), ref
                    out[(d, y, x, s)] = (int(r), int(c))
    return out


@functools.lru_cache(maxsize=None)
def site(key, layout, winter, front=False):
    """シートの 4 升を敷地の位置に戻した 768 四方の RGBA の配列と、画素ごとの重なりの数"""
    b = next(q for q in D.BUILDINGS if q["key"] == key)
    out, count = Image.new("RGBA", (768, 768)), np.zeros((768, 768), int)
    for (d, y, x, s), (r, c) in refs(b, "frontimage" if front else "backimage").items():
        if (d, s) != (layout, 2 if winter else 0):
            continue
        cell = sheet(key).crop((c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL))
        at = cells.window(x, y, N, N, R.SITE_ORIGIN, CELL, R.ORIGIN)
        alone = Image.new("RGBA", (768, 768))
        alone.paste(cell, at)
        seen = np.asarray(alone)[..., 3] > 0
        assert seen.sum() == (np.asarray(cell)[..., 3] > 0).sum(), (key, layout, y, x)   # 全体の絵の外へ出ない
        count += seen
        out.paste(alone, (0, 0), Image.fromarray(seen))
    return np.asarray(out), count


class LargeBuildingsTableTest(unittest.TestCase):
    def test_tables_match_the_script(self):
        self.assertEqual({f for f in os.listdir(FOLDER) if f.endswith((".yaml", ".png"))}, {f"{b['key']}{e}" for b in D.BUILDINGS for e in (".yaml", ".png")})
        for b in D.BUILDINGS:
            with open(os.path.join(FOLDER, f"{b['key']}.yaml"), encoding="utf-8", newline="") as f:
                self.assertEqual(f.read(), D.table(b), b["key"])

    def test_values(self):
        self.assertEqual({b["key"] for b in D.BUILDINGS}, set(VALUES))
        for b in D.BUILDINGS:
            d = load(b)
            self.assertEqual((d["obj"], d["type"], d["name"]), ("building", "com", f"pak256_{b['key']}"))
            self.assertEqual((d["level"], d["chance"], d["intro_year"], d.get("retire_year")), VALUES[b["key"]])
            self.assertEqual((d["dims"], d["cell_size"], d["needs_ground"]), ("2,2,4", 512, 1))
            self.assertFalse({"climates", "passengers"} & set(d))

    def test_level_4_is_always_buildable(self):
        """段 4 の商業（com）は、最初の種類が登場した後のどの年も、1 種以上が建てられる（引退年の年にはもう建たない）。"""
        spans = []
        for path in glob.glob(os.path.join(ROOT, "objects", "city", "*", "*.yaml")):
            with open(path, encoding="utf-8") as f:
                d = yaml.safe_load(f)
            if (d.get("obj"), d.get("type"), d.get("level")) == ("building", "com", 4):
                spans.append((d["intro_year"], d.get("retire_year", 9999)))
        self.assertGreaterEqual(len(spans), len(D.BUILDINGS))
        years = range(min(a for a, _ in spans), max(b if b < 9999 else a for a, b in spans) + 2)
        self.assertEqual([y for y in years if not any(a <= y < b for a, b in spans)], [])

    def test_every_tile_layout_and_season(self):
        for b in D.BUILDINGS:
            self.assertEqual(sheet(b["key"]).size, (CELL * N * 4, CELL * N * 4))
            for image, base in (("backimage", 0), ("frontimage", 2 * N)):
                want = {(d, y, x, s): (base + (N if s == 2 else 0) + y, d * N + x) for d in range(4) for y in range(N) for x in range(N) for s in range(4)}
                self.assertEqual(refs(b, image), want, (b["key"], image))

    def test_names_are_translated(self):
        for lang in ("ja", "en"):
            with open(os.path.join(ROOT, "text", f"{lang}.tab"), encoding="utf-8") as f:
                lines = f.read().splitlines()
            for b in D.BUILDINGS:
                self.assertIn(f"pak256_{b['key']}", lines, lang)


class LargeBuildingsPictureTest(unittest.TestCase):
    def views(self):
        for b in D.BUILDINGS:
            for d, w in VIEWS:
                with self.subTest(b["key"], layout=d, winter=bool(w)):
                    yield b["key"], d, w

    def test_views_differ_and_no_empty_cell(self):
        for b in D.BUILDINGS:
            self.assertEqual(len({site(b["key"], d, w)[0].tobytes() for d, w in VIEWS}), len(VIEWS), b["key"])
            for r, c in set(refs(b, "backimage").values()):
                box = sheet(b["key"]).crop((c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL))
                self.assertGreater(len(box.getcolors(1 << 20)), 50, (b["key"], r, c))

    def test_back_is_opaque_and_plain(self):
        """back は不透明で、会社の色・光る色が無い。どの画素も 1 つの升だけが持つ。"""
        for key, d, w in self.views():
            back, count = site(key, d, w)
            self.assertEqual(set(np.unique(back[..., 3])), {0, 255})
            self.assertEqual(int(count.max()), 1)
            rgb = back[back[..., 3] > 0].astype(int)
            packed = set(np.unique(rgb[:, 0] << 16 | rgb[:, 1] << 8 | rgb[:, 2]).tolist())
            self.assertEqual(packed & (set(SPECIAL) | {TRANSPARENT}), set())

    def test_footprint(self):
        """敷地の菱形の下の 2 辺より外に絵が無く、辺の画素は全部塗ってある（影と敷地は足跡の中だけ）。"""
        x0 = R.SITE_ORIGIN[0] - 128 * N
        for key, d, w in self.views():
            seen = site(key, d, w)[0][..., 3] > 0
            self.assertFalse(seen[:, :x0].any() or seen[:, x0 + 256 * N:].any())
            for x in range(256 * N):
                edge = R.SITE_ORIGIN[1] + min(x, 256 * N - 1 - x) // 2
                column = np.flatnonzero(seen[:, x0 + x])
                self.assertTrue(len(column) and column[-1] == edge, (x, edge, column[-1:]))

    def test_no_holes(self):
        """敷地の菱形の中に、透明な画素の穴（升の境の継ぎ目）が無い。"""
        cx, cy = R.SITE_ORIGIN
        y, x = np.mgrid[0:768, 0:768]
        inside = np.abs(x + 0.5 - cx) / 2 + np.abs(y + 0.5 - cy) < 64 * N - 2
        for key, d, w in self.views():
            self.assertEqual(int((inside & (site(key, d, w)[0][..., 3] == 0)).sum()), 0)

    def test_lights(self):
        for key, d, w in self.views():
            back, (front, count) = site(key, d, w)[0], site(key, d, w, True)
            lit = front[..., 3] > 0
            self.assertGreater(int(lit.sum()), MIN_LIT[key])
            self.assertEqual(int(count.max()), 1)
            self.assertEqual({tuple(c) for c in np.unique(front[lit][:, :3], axis=0).tolist()} - WARM, set())
            self.assertLess(int(front[..., 3].max()), 255)
            self.assertTrue((back[lit][:, 3] == 255).all())
            for lv in {lights.level(int(a)) for a in np.unique(front[lit][:, 3])}:
                self.assertFalse(lights.fast_path(lv), lv)

    def test_roof_lights_are_weak(self):
        """百貨店のガラスの屋根（1 階の戸より上の灯り）は、窓の灯りより薄い。"""
        for d, w in VIEWS:
            front = site("department_store_arcade", d, w, True)[0]
            roof = front[:300, :, 3]
            self.assertGreater(int((roof > 0).sum()), 1000)
            self.assertLessEqual(int(roof.max()), lights.LIGHTS["glow_dim"][1])


class CuttingTest(unittest.TestCase):
    def test_cut_and_join(self):
        """敷地の全体の絵を升に切って戻すと、升の境をまたぐ所も同じ絵になる。"""
        full = Image.new("RGB", (768, 768), R.post.CLEAR)
        full.paste((90, 100, 110), (184, 348, 584, 548))
        parts = {}
        for ty in range(2):
            for tx in range(2):
                part = Image.new("RGB", (CELL, CELL), R.post.CLEAR)
                wx, wy = cells.window(tx, ty, N, N, R.SITE_ORIGIN, CELL, R.ORIGIN)
                part.paste((90, 100, 110), (184 + 200 * tx - wx, 348 + 100 * ty - wy, 384 + 200 * tx - wx, 448 + 100 * ty - wy))
                parts[(tx, ty)] = part
        layer = Image.new("RGBA", (768, 768))
        layer.paste((87, 101, 111, 140), (300, 400, 500, 500))
        self.assertEqual(R.join(R.split(layer, parts)).tobytes(), layer.tobytes())

    def test_soft_corners(self):
        """明るい面の灯りの角だけが薄くなり、暗い窓の角と、角でない画素は変わらない。"""
        for grey, want in ((200, R.SOFT_ALPHA), (60, 79)):
            back = Image.new("RGBA", (8, 8), (grey, grey, grey, 255))
            front = Image.new("RGBA", (8, 8))
            front.paste((87, 101, 111, 79), (2, 2, 6, 6))
            R.soften_corners(back, front)
            self.assertEqual([front.getpixel(q)[3] for q in ((2, 2), (3, 2), (3, 3))], [want, 79, 79])
        self.assertFalse(lights.fast_path(lights.level(R.SOFT_ALPHA)))


if __name__ == "__main__":
    unittest.main()
