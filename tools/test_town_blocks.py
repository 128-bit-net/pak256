"""敷地が 1×1・2×2 でない形の街の建物と L 字の角地（objects/city/town_blocks/・town_towers/。#1092・#1094）の表と絵の検査。MIT License。

- 表（.yaml）が draw_town_blocks.py の出力と同じ。種別・段（観光地は build_time・passengers）・登場年・大きさと、訳がある。L 字の向き違いの 2 つは、同じ絵を配置の順を入れ替えて使う。
- 長方形の建物は横長の dat だけ（縦長の dat は、建て替えで隣の建物を壊すことがある）。
- 全部の dat × 配置 × 升 × 季節の昼の後ろの絵（背景のコマ 0）が空でない。絵の無い升があると、地図を回したときに本体が「保存できないかもしれない」の扱いにする。
- 特別な色が無い（夜の灯りは front の半透明だけ。街灯の灯りは back の灯りの色）。絵が敷地の菱形より下・左右へ出ず、下の 2 辺は全部塗ってあり、穴が無い。
- 夜の灯りが、どの配置・季節の front にもあり、back の絵の上だけにある。
    python -X utf8 -m unittest tools/test_town_blocks.py
"""
import functools
import os
import sys
import unittest

import numpy as np
import yaml
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CITY = os.path.join(ROOT, "objects", "city")
sys.path[:0] = [HERE, os.path.join(HERE, "blender"),
                *[os.path.join(CITY, f, sub) for f in ("town_blocks", "town_towers") for sub in ("", "blender")]]
import cells  # noqa: E402
import draw_town_blocks as D  # noqa: E402
import draw_town_towers as W  # noqa: E402
import kept  # noqa: E402
import lights  # noqa: E402
import render_town_blocks as R  # noqa: E402
import render_town_towers as V  # noqa: E402
from specialcolors import SPECIAL, TRANSPARENT  # noqa: E402

# 種別・段（観光地は None）・chance（向きごと）・登場年・配置 0 の dims
VALUES = {"row_shops": ("com", 2, 100, 1900, "3,1,4"),
          "corner_l_s": ("com", 4, 50, 1920, "2,2,2"), "corner_l_e": ("com", 4, 50, 1920, "2,2,2"),
          "twin_towers": ("cur", None, 100, 1990, "3,3,4"),
          "slab_flats": ("com", 2, 60, 1970, "3,1,4")}
MIN_LIT = {"row_shops": 900, "corner_l": 1500, "twin_towers": 7000, "slab_flats": 2000}   # 1 つの配置・季節の front の画素の下限
MIN_LIT_TURNED = {"twin_towers": 5500, "slab_flats": 1500}   # 配置 2・3 は裏の面が手前で少ない物（#1433）
NO_LAMP = {("slab_flats", 2)}                     # 街灯が写らない向き（駐車場の側が手前）
LAMP = (0xC9, 0xC9, 0xC9)                        # 街灯の灯り（本体が夜に光らせる色）
WARM = {lights._rgb(c) for c in lights._WARM}
# dat の配置が使うシートの配置（表を書くスクリプトとは別に、ここにも書く）
ORDERS = {"row_shops": (0, 1, 2, 3), "corner_l_s": (0, 1), "corner_l_e": (1, 0),
          "twin_towers": (0, 1, 2, 3), "slab_flats": (0, 1, 2, 3)}
# 上に空ける段数（書かない物は None）。回して段が増える物は、2 向きのときの段を表に書く（#1433）
CLEARANCE = {"row_shops": 1, "slab_flats": 4}
MODULES = {"town_blocks": D, "town_towers": W}
BUILDINGS = [b for m in MODULES.values() for b in m.BUILDINGS]
FOLDER_OF = {b["key"]: f for f, m in MODULES.items() for b in m.BUILDINGS}
TABLE_OF = {b["key"]: m for m in MODULES.values() for b in m.BUILDINGS}
ITEMS = [(b, suffix, order) for m in MODULES.values() for b in m.BUILDINGS for suffix, order in m.DIRECTIONS[b["key"]]]


def view_list(b):
    """(配置, 冬) の全部。向きの数は物ごと"""
    return [(d, w) for d in range(D.layouts(b)) for w in (0, 1)]


def path_of(name, ext="yaml"):
    key = next(k for k in FOLDER_OF if name == k or name.startswith(k + "_"))
    return os.path.join(CITY, FOLDER_OF[key], f"{name}.{ext}")


def geometry(b):
    """(全体の絵の一辺, 敷地の中心の地面, セルの中の足元の菱形の中心)"""
    if FOLDER_OF[b["key"]] == "town_blocks":
        return R.FRAME, R.SITE_ORIGIN, R.origin(b)
    v = next(q for q in V.BUILDINGS if q["key"] == b["key"])
    return v["frame"], v["centre"], V.ORIGIN


def load(name):
    with open(path_of(name), encoding="utf-8") as f:
        return yaml.safe_load(f)


@functools.lru_cache(maxsize=None)
def sheet(key):
    with Image.open(path_of(key, "png")) as im:
        assert im.mode == "RGBA", im.mode
        return im.copy()


def refs(name, image):
    """{(配置, y, x, 季節): (行, 列)}。参照の形が違えば止まる"""
    d = load(name)
    out = {}
    for layout, ys in d[image].items():
        for y, xs in ys.items():
            for x, heights in xs.items():
                assert list(heights) == [0] and list(heights[0]) == [0], heights
                for s, ref in heights[0][0].items():
                    stem, r, c = ref.split(",")[0].split(".")
                    assert name.startswith(stem), ref
                    out[(layout, y, x, s)] = (int(r), int(c))
    return out


def cell_of(b, r, c):
    size = b["cell"]
    return sheet(b["key"]).crop((c * size, r * size, (c + 1) * size, (r + 1) * size))


@functools.lru_cache(maxsize=None)
def site(key, art, winter, front=False):
    """シートの配置 art の升を敷地の位置に戻した全体の絵の RGBA の配列と、画素ごとの重なりの数"""
    b = next(q for q in BUILDINGS if q["key"] == key)
    frame, centre, origin = geometry(b)
    nx, ny = D.size(b, art)
    out, count = Image.new("RGBA", (frame, frame)), np.zeros((frame, frame), int)
    for y in range(ny):
        for x in range(nx):
            cell = cell_of(b, D.row(b, art, int(winter), front), y * nx + x)
            alone = Image.new("RGBA", out.size)
            alone.paste(cell, cells.window(x, y, nx, ny, centre, b["cell"], origin))
            seen = np.asarray(alone)[..., 3] > 0
            assert seen.sum() == (np.asarray(cell)[..., 3] > 0).sum(), (key, art, y, x)   # 全体の絵の外へ出ない
            count += seen
            out.paste(alone, (0, 0), Image.fromarray(seen))
    return np.asarray(out), count


class TownBlocksTableTest(unittest.TestCase):
    def test_tables_match_the_script(self):
        for folder, module in MODULES.items():
            want = {f"{b['key']}.png" for b in module.BUILDINGS} | {f"{D.name_of(b, s)}.yaml" for b, s, _ in ITEMS if FOLDER_OF[b["key"]] == folder}
            self.assertEqual({f for f in os.listdir(os.path.join(CITY, folder)) if f.endswith((".yaml", ".png"))}, want, folder)
        for b, suffix, order in ITEMS:
            with open(path_of(D.name_of(b, suffix)), encoding="utf-8", newline="") as f:
                self.assertEqual(f.read(), TABLE_OF[b["key"]].table(b, suffix, order), (b["key"], suffix))

    def test_slab_flats_shares_the_row_shops_level(self):
        """上の段にすると、同じ 3×1 の店の列を建て替えて消す（#1094）。"""
        self.assertEqual(VALUES["slab_flats"][1], VALUES["row_shops"][1])

    def test_values(self):
        self.assertEqual({D.name_of(b, s) for b, s, _ in ITEMS}, set(VALUES))
        for name, want in VALUES.items():
            d = load(name)
            self.assertEqual((d["obj"], d["name"], d["needs_ground"]), ("building", f"pak256_{name}", 1))
            self.assertEqual((d["type"], d.get("level"), d["chance"], d["intro_year"], d["dims"]), want)
            self.assertEqual((d.get("build_time"), d.get("passengers")), (12000, 50) if want[0] == "cur" else (None, None), name)
            self.assertFalse({"retire_year", "climates"} & set(d))

    def test_every_tile_layout_and_season(self):
        """back と front の全部の参照が、シートの決まった行と列を指す。行 = 配置 × 2 + 冬、front は back の行（配置の数 × 2）の下。"""
        self.assertEqual(set(ORDERS), set(VALUES))
        for b, suffix, order in ITEMS:
            name = D.name_of(b, suffix)
            self.assertEqual(sheet(b["key"]).size, (b["cell"] * b["dims"][0] * b["dims"][1], b["cell"] * D.layouts(b) * 4), b["key"])
            for image, base in (("backimage", 0), ("frontimage", D.layouts(b) * 2)):
                want = {}
                for d, art in enumerate(ORDERS[name]):
                    w, h = D.size(b, art)
                    for y in range(h):
                        for x in range(w):
                            for s in range(2):
                                want[(d, y, x, s)] = (base + art * 2 + (s == 1), y * w + x)
                self.assertEqual(refs(name, image), want, (name, image))

    def test_height_clearance(self):
        """上に空ける段数は、2 向きのとき（配置 0・1）の絵の段と同じ。指定の無い物は、どの向きも配置 0・1 の段を超えない（#1433）。"""
        for b, suffix, order in ITEMS:
            name = D.name_of(b, suffix)
            levels = []
            for d in range(len(order)):
                tops = [cell_of(b, r, c).getchannel("A").getbbox()[1]
                        for (layout, _, _, _), (r, c) in refs(name, "backimage").items() if layout == d]
                levels.append(max(0, b["cell"] // 2 - min(tops)) // 32)
            want = CLEARANCE.get(name)
            self.assertEqual(load(name).get("height_clearance"), want, (name, levels))
            if want is None:
                self.assertEqual(max(levels), max(levels[:2]), (name, levels))
            else:
                self.assertEqual(want, max(levels[:2]), (name, levels))

    def test_no_tall_footprint(self):
        """長方形の建物の配置 0 は横長。縦長の dat は、建て替えで敷地の外の升まで使うことがある。"""
        for name in VALUES:
            w, h = (int(v) for v in load(name)["dims"].split(",")[:2])
            self.assertGreaterEqual(w, h, name)

    def test_names_are_translated(self):
        for lang in ("ja", "en"):
            with open(os.path.join(ROOT, "text", f"{lang}.tab"), encoding="utf-8") as f:
                lines = f.read().splitlines()
            for name in VALUES:
                self.assertIn(f"pak256_{name}", lines, lang)


class TownBlocksPictureTest(unittest.TestCase):
    def views(self):
        for b in BUILDINGS:
            for d, w in view_list(b):
                with self.subTest(b["key"], art=d, winter=bool(w)):
                    yield b["key"], d, w

    def test_no_empty_tile(self):
        """全部の dat・配置・升・季節で、昼の後ろの絵がある（庭の升も舗装などの絵を置く）。"""
        for b, suffix, order in ITEMS:
            name = D.name_of(b, suffix)
            got = refs(name, "backimage")
            sizes = [D.size(b, art) for art in order]
            self.assertEqual(set(got), {(d, y, x, s) for d, (w, h) in enumerate(sizes) for y in range(h) for x in range(w) for s in range(2)}, name)
            for r, c in set(got.values()):
                self.assertGreater(int((np.asarray(cell_of(b, r, c))[..., 3] > 0).sum()), 1000, (name, r, c))

    def test_views_differ(self):
        for b in BUILDINGS:
            self.assertEqual(len({site(b["key"], d, w)[0].tobytes() for d, w in view_list(b)}), len(view_list(b)), b["key"])

    def test_back_is_opaque_and_plain(self):
        """back は不透明で、街灯のほかに会社の色・光る色が無い。どの画素も 1 つの升だけが持つ。"""
        for key, d, w in self.views():
            back, count = site(key, d, w)
            self.assertEqual(set(np.unique(back[..., 3])), {0, 255})
            self.assertEqual(int(count.max()), 1)
            rgb = back[back[..., 3] > 0].astype(int)
            packed = set(np.unique(rgb[:, 0] << 16 | rgb[:, 1] << 8 | rgb[:, 2]).tolist())
            lamp = {LAMP[0] << 16 | LAMP[1] << 8 | LAMP[2]}
            found = packed & (set(SPECIAL) | {TRANSPARENT})
            self.assertEqual(found, set() if (key, d) in NO_LAMP else lamp)

    def test_footprint_and_holes(self):
        """敷地の菱形の下の 2 辺より外に絵が無く、辺の画素は全部塗ってあり、中に透明な穴（升の境の継ぎ目）が無い。"""
        for key, d, w in self.views():
            b = next(q for q in BUILDINGS if q["key"] == key)
            frame, (cx, cy), _ = geometry(b)
            nx, ny = D.size(b, d)
            seen = site(key, d, w)[0][..., 3] > 0
            x0, width = cx - 64 * (nx + ny), 128 * (nx + ny)
            south = cx + 64 * (nx - ny)
            self.assertFalse(seen[:, :x0].any() or seen[:, x0 + width:].any())
            for x in range(x0, x0 + width):
                edge = cy + 32 * (ny - nx) + (x - x0) // 2 if x < south else cy + 32 * (nx - ny) + (x0 + width - 1 - x) // 2
                column = np.flatnonzero(seen[:, x])
                self.assertTrue(len(column) and column[-1] == edge, (x, edge, column[-1:]))
            y, x = np.mgrid[0:frame, 0:frame]
            u, v = (x + 0.5 - cx) / 128 + (y + 0.5 - cy) / 64, (y + 0.5 - cy) / 64 - (x + 0.5 - cx) / 128
            inside = (np.abs(u) < nx - 0.04) & (np.abs(v) < ny - 0.04)
            self.assertEqual(int((inside & ~seen).sum()), 0)

    def test_lights(self):
        for key, d, w in self.views():
            back, (front, count) = site(key, d, w)[0], site(key, d, w, True)
            lit = front[..., 3] > 0
            floor = MIN_LIT_TURNED.get(key, MIN_LIT[key]) if d >= kept.OLD_LAYOUTS else MIN_LIT[key]
            self.assertGreater(int(lit.sum()), floor)
            self.assertEqual(int(count.max()), 1)
            self.assertEqual({tuple(c) for c in np.unique(front[lit][:, :3], axis=0).tolist()} - WARM, set())
            self.assertLess(int(front[..., 3].max()), 255)
            self.assertTrue((back[lit][:, 3] == 255).all())
            for lv in {lights.level(int(a)) for a in np.unique(front[lit][:, 3])}:
                self.assertFalse(lights.fast_path(lv), lv)


class KeptTest(unittest.TestCase):
    def test_keeps_old_rows_unless_they_differ(self):
        # 描くたびの揺れは今の PNG の画素に戻し、形が変わったら止める（#1433）
        # 2 行の古いシートの 1 行目（添字 0）を、新しいシートの 2 行目に戻す
        old = Image.new("RGBA", (32, 64), (100, 100, 100, 255))
        old.paste((10, 10, 10, 255), (0, 32, 32, 64))
        out = Image.new("RGBA", (32, 64), (101, 100, 100, 255))
        kept.restore(out, old, 32, 1, 0, "test")
        self.assertEqual(out.getpixel((0, 32)), (100, 100, 100, 255))
        self.assertEqual(out.getpixel((0, 0)), (101, 100, 100, 255))
        with self.assertRaises(SystemExit):
            kept.restore(Image.new("RGBA", (32, 64), (200, 100, 100, 255)), old, 32, 1, 0, "test")


if __name__ == "__main__":
    unittest.main()
