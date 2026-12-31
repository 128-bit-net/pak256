"""地面の飾り（ground_obj）の検査（docs/scenery.md）。MIT License。

- config/menuconf.tab の地面の飾りの道具（general_tool[44]）の名前が、objects/ の表に全部あること。
  無い名前の行を押すと本体が落ちうるので、欄に書いた名前は pak にある物にする。
- 地面の飾りの表が、地図に散らばらず（distributionweight 0）、夏と雪の両方で本体で作れる坂 65 種の絵を持つこと。
  畑（pak256_field_*）は木が生えないこと（trees_on_top 0）。茂みや岩は 1 でもよい。
- 表が指す絵の上下の端が、その坂の形の地面に合うこと（行と列の取り違えを見つける）。
"""
import glob
import os
import re
import sys
import unittest

import numpy as np
import yaml
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# general_tool[44],<アイコン>,<説明>,<引数>,<名前>。引数の 2 文字（気候・向き）の後が名前
TOOL_LINE = re.compile(r"^\s*toolbar\[\d+\]\[\d+\]\s*=\s*general_tool\[44\]((?:,[^,#]*)*)")
sys.path.insert(0, os.path.join(ROOT, "objects", "scenery", "decor"))
sys.path.insert(0, os.path.join(ROOT, "objects", "scenery", "rocks"))
import ground_decor as G  # noqa: E402

# 本体は引数の 1 文字目を 0 か 1 と読み、4 文字目からを名前にする
PARAM = re.compile(r"^[01]\d,(.+)$")
# 絵のある坂の番号（sw + 3*se + 9*ne + 27*nw。各隅 0〜2 で、全部の角が上がる形は使わない）。本体で作れる 65 種
SLOPES = {sw + 3 * se + 9 * ne + 27 * nw
          for sw in range(3) for se in range(3) for ne in range(3) for nw in range(3) if min(sw, se, ne, nw) == 0}


def tool_names(menuconf):
    """menuconf.tab の地面の飾りの欄の名前。引数の無い行（地面の飾りの一覧の道具）は数えない。
    引数の書き方が違う行はボタンが効かないので、「引数の書き方: …」を返して「名前が無い」に数える。"""
    names = []
    for line in menuconf.splitlines():
        m = TOOL_LINE.match(line)
        if not m:
            continue
        parts = m.group(1).split(",")[1:]
        param = ",".join(parts[2:]).strip()
        if param:
            ok = PARAM.match(param)
            names.append(ok.group(1) if ok else f"引数の書き方: {param}")
    return names


def ground_objects():
    """{name: 表}。objects/ の表（.yaml）のうち obj が ground_obj の物。"""
    found = {}
    for path in glob.glob(os.path.join(ROOT, "objects", "**", "*.yaml"), recursive=True):
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        for d in data if isinstance(data, list) else [data]:
            if isinstance(d, dict) and d.get("obj") == "ground_obj":
                found[d["name"]] = d
    return found


def missing_slopes(table, season):
    """表の image で、絵の無い坂の番号（'-' か行が無い物）。"""
    return sorted(n for n in SLOPES if table["image"].get(n, {}).get(season, "-") == "-")


def missing(menuconf, names):
    return sorted(set(tool_names(menuconf)) - set(names))


class SceneryTest(unittest.TestCase):
    def test_menu_names_are_in_the_pak(self):
        with open(os.path.join(ROOT, "config", "menuconf.tab"), encoding="utf-8") as f:
            menuconf = f.read()
        self.assertTrue(tool_names(menuconf), "menuconf.tab に地面の飾りの欄が無い")
        self.assertEqual(missing(menuconf, ground_objects()), [], "欄の名前が objects/ の地面の飾りに無い")

    def test_menu_places_without_climate_check(self):
        """飾りの気候は hidden なので、引数の先頭が 00（気候を見る）だと、どこにも置けない。"""
        with open(os.path.join(ROOT, "config", "menuconf.tab"), encoding="utf-8") as f:
            lines = f.read().splitlines()
        params = [",".join(m.group(1).split(",")[3:]).strip() for m in map(TOOL_LINE.match, lines) if m]
        params = [p for p in params if p]
        self.assertTrue(params)
        self.assertEqual([p for p in params if not p.startswith("1")], [])

    def test_broken_name_is_found(self):
        line = "toolbar[11][0]=general_tool[44],10,,00,pak256_no_such_field"
        self.assertEqual(missing(line, ground_objects()), ["pak256_no_such_field"])

    def test_broken_param_is_found(self):
        line = "toolbar[11][0]=general_tool[44],10,,pak256_field_greens_rise"
        self.assertEqual(missing(line, ground_objects()), ["引数の書き方: pak256_field_greens_rise"])

    def test_tables(self):
        objects = ground_objects()
        self.assertTrue(objects)
        for name, d in objects.items():
            with self.subTest(name=name):
                self.assertEqual(d["distributionweight"], 0)
                # 本体に無い気候の名前だけ。どの気候のくじにも入らない（重みのある飾りのアドオンを足しても生えない）
                self.assertEqual(d["climates"], "hidden")
                self.assertIn(d["trees_on_top"], (0, 1))
                if name.startswith("pak256_field_"):
                    self.assertEqual(d["trees_on_top"], 0)
                self.assertEqual(d["seasons"], 2)
                images = d["image"]
                self.assertEqual(sorted(images), list(range(max(SLOPES) + 1)))
                for season in (0, 1):
                    self.assertEqual(missing_slopes(d, season), [])
                    self.assertEqual({n for n, v in images.items() if v[season] != "-"}, SLOPES)

    def test_missing_slope_is_found(self):
        name, d = sorted(ground_objects().items())[0]
        self.assertEqual(len(SLOPES), 65)
        for slope in (0, 39, 72, 78):
            broken = {**d, "image": {**d["image"], slope: {0: "-", 1: "-"}}}
            self.assertEqual(missing_slopes(broken, 0), [slope], name)

    def test_open_tables_point_at_their_own_sheet(self):
        """地面が透ける飾りは、表が自分の名前の PNG を指し、夏が上の段・雪が下の段で、木も生える（site/play.md の説明）。"""
        for name, d in ground_objects().items():
            if not name.startswith(("pak256_bush_", "pak256_undergrowth_", "pak256_rock_")):
                continue
            with self.subTest(name=name):
                self.assertEqual(d["trees_on_top"], 1)
                for slope in SLOPES:
                    for season in (0, 1):
                        png, row, _ = d["image"][slope][season].rsplit(".", 2)
                        self.assertEqual(png, name.removeprefix("pak256_"))
                        self.assertEqual(int(row) // G.SLOPE_ROWS, season)

    def test_rock_tables_point_at_their_slope(self):
        """岩の表は、坂の番号の順にシートのマスを指す（別の坂の絵を指すと、絵の上下だけでは見つからないことがある）。"""
        rocks = {name: d for name, d in ground_objects().items() if name.startswith("pak256_rock_")}
        self.assertTrue(rocks)
        for name, d in rocks.items():
            for i, slope in enumerate(G.SLOPES):
                for season in (0, 1):
                    with self.subTest(name=name, slope=slope, season=season):
                        _, row, col = d["image"][slope][season].rsplit(".", 2)
                        self.assertEqual((int(row), int(col)), (season * G.SLOPE_ROWS + i // G.COLUMNS, i % G.COLUMNS))

    def test_images_fit_their_slope(self):
        for path in glob.glob(os.path.join(ROOT, "objects", "scenery", "fields", "*.yaml")):
            with open(path, encoding="utf-8") as f:
                d = yaml.safe_load(f)
            sheet = np.asarray(Image.open(path[:-len("yaml")] + "png").convert("RGB"))
            for slope in SLOPES:
                for season in (0, 1):
                    with self.subTest(name=d["name"], slope=slope, season=season):
                        _, row, col = d["image"][slope][season].rsplit(".", 2)
                        cell = sheet[int(row) * G.CELL:, int(col) * G.CELL:][:G.CELL, :G.CELL]
                        opaque = (cell != np.array(G.CLEAR)).any(-1)
                        spans = np.ceil(G.draw_ground.column_span(*G.corners(slope))).astype(int)
                        top = opaque.argmax(0)
                        bottom = G.CELL - opaque[::-1].argmax(0)
                        # 上は葉が少し出て、下は手前の辺を抜くので、REACH px までのずれは許す。
                        # 菱形の左右の端は地面が数 px しか無く全部抜けることがあるので、見ない
                        inner = slice(16, G.CELL - 16)
                        self.assertLessEqual(np.abs(top - spans[:, 0])[inner].max(), G.REACH)
                        self.assertLessEqual(np.abs(bottom - spans[:, 1])[inner].max(), G.REACH)

    def test_open_images_fit_their_slope(self):
        """地面が透ける飾り（畑でない物）は、影がその坂の地面の上だけに落ち、株が地面の下へはみ出さない。"""
        for name, d in ground_objects().items():
            if name.startswith("pak256_field_"):
                continue
            png = d["image"][0][0].rsplit(".", 2)[0] + ".png"
            path, = glob.glob(os.path.join(ROOT, "objects", "**", png), recursive=True)
            sheet = np.asarray(Image.open(path).convert("RGBA"))
            for slope in SLOPES:
                inside = ~np.isnan(G.ground_points(slope)[0])
                bottom = np.ceil(G.draw_ground.column_span(*G.corners(slope))).astype(int)[:, 1]
                for season in (0, 1):
                    with self.subTest(name=name, slope=slope, season=season):
                        _, row, col = d["image"][slope][season].rsplit(".", 2)
                        alpha = sheet[int(row) * G.CELL:, int(col) * G.CELL:][:G.CELL, :G.CELL, 3]
                        opaque = alpha == 255
                        self.assertTrue(opaque.any())
                        self.assertFalse(((alpha > 0) & ~opaque & ~inside).any())
                        lowest = G.CELL - opaque[::-1].argmax(0)
                        low = np.where(opaque.any(0), lowest - bottom, 0)
                        # 辺をまたぐ株は下へ出る。高さ 1 段の半分まで（行と列の取り違えは 1 段ずれる）
                        self.assertLessEqual(low[16:G.CELL - 16].max(), G.STEP // 2)


class OutcropBandTest(unittest.TestCase):
    """露岩の帯（outcrop_art.bands）は、高さの違う辺の真ん中だけを通る。隣の升の帯とつながるのは、この決まりだけが理由。"""

    def test_bands_cross_only_sloping_edges(self):
        import outcrop_art as O  # noqa: E402

        n, mid = O.N, O.N // 2
        # 辺の真ん中の点（行, 列）と、その辺の両端の角。角は sw, se, ne, nw の順
        edges = (((n - 1, mid), 0, 1), ((mid, n - 1), 1, 2), ((0, mid), 2, 3), ((mid, 0), 3, 0))
        for slope in sorted(SLOPES - {0}):              # 平地の岩は辺に届かない丸い床
            h = G.corners(slope)
            bands = O.bands(slope)
            for at, a, b in edges:
                with self.subTest(slope=slope, edge=(a, b)):
                    crossing = any(abs(down[at]) < 0.6 for down, _ in bands)
                    self.assertEqual(crossing, h[a] != h[b])


class ProjectTest(unittest.TestCase):
    """面の模様を坂へ倒す部品 ground_decor.project。"""

    def test_flat_pattern_lands_on_the_ground_of_each_slope(self):
        at = (np.arange(G.N) + 0.5) / G.N
        colour = np.stack([*np.meshgrid(at, at), np.ones((G.N, G.N))], -1) * 150      # 赤が u、緑が v、青が明るさ
        for slope in G.SLOPES[::8]:
            with self.subTest(slope=slope):
                rgb, cover = G.project(colour, np.zeros((G.N, G.N)), slope)
                u, v = G.ground_points(slope)
                whole = cover == G.SS * G.SS
                self.assertGreater(int(whole.sum()), 4000)
                self.assertFalse(np.isnan(u[whole]).any())
                for channel, want in ((0, u), (1, v)):
                    off = np.abs(rgb[whole][:, channel] / rgb[whole][:, 2] - want[whole])
                    self.assertLess(float(off.max()), 0.02)

    def test_high_part_hides_what_is_behind_and_rises_above_the_tile(self):
        colour, height = np.zeros((G.N, G.N, 3)), np.zeros((G.N, G.N))
        colour[..., 1] = 100
        mid = slice(G.N // 2 - 40, G.N // 2 + 40)
        colour[mid, mid], height[mid, mid] = (100, 0, 0), 4.0
        rgb, cover = G.project(colour, height, 0)
        top = 192 - 4.0 * G.PX_UP                         # 升の真ん中の柱の上の面の中心
        self.assertEqual(tuple(np.round(rgb[int(top), 128])), (100, 0, 0))
        self.assertEqual(tuple(np.round(rgb[196, 128])), (100, 0, 0))            # 柱の手前の側面
        self.assertEqual(tuple(np.round(rgb[int(top) - 20, 128])), (0, 100, 0))   # 柱の奥の地面
        rgb, cover = G.project(colour, np.full((G.N, G.N), 4.0), 0)
        self.assertEqual(int(np.nonzero(cover[:, 128])[0][0]), round(128 - 4.0 * G.PX_UP))


class OpenDecorTest(unittest.TestCase):
    """地面が透ける飾り（茂み・下草）の部品 ground_decor.open_cell・open_sheet。"""

    RED, GREEN = (200.0, 40.0, 40.0), (40.0, 200.0, 40.0)

    def points(self, *items):
        """items は (u, v, z, 根元, 半径, 色)。"""
        u, v, z, root, r, colour = zip(*items)
        return {"u": np.array(u), "v": np.array(v), "z": np.array(z), "root": np.array(root), "r": np.array(r),
                "colour": np.array(colour)}

    def centre(self, img):
        """不透明な画素の中心 (x, y)。"""
        y, x = np.nonzero(img[..., 3] == 255)
        return x.mean(), y.mean()

    def cell(self, items, slope=0, dark=None):
        dark = np.zeros((8, 8)) if dark is None else dark
        return np.asarray(G.open_cell(self.points(*items), dark, slope))

    def test_only_the_point_is_painted(self):
        img = self.cell([(0.5, 0.5, 0.0, (0.5, 0.5), 6.0, self.GREEN)])
        opaque = img[..., 3] == 255
        self.assertTrue(opaque.any())
        self.assertLess(int(opaque.sum()), 140)          # 半径 6px の円の面積ほど。菱形は塗らない
        self.assertTrue((img[~opaque][:, 3] == 0).all())
        self.assertTrue((img[~opaque][:, :3] == np.array(G.CLEAR)).all())

    def test_u_goes_down_right_and_v_goes_down_left(self):
        x, y = self.centre(self.cell([(0.8, 0.3, 0.0, (0.8, 0.3), 5.0, self.GREEN)]))
        self.assertAlmostEqual(x, 128 + 128 * 0.5, delta=2)
        self.assertAlmostEqual(y, 128 + 64 * 1.1, delta=2)

    def test_height_comes_from_the_root_not_from_the_point(self):
        # 点 (0.5, 0.5) の根元は (0.9, 0.9)。sw・se・ne が高い坂 13 で、根元と点の地面の高さが違う
        root, at = (0.9, 0.9), (0.5, 0.5)
        flat = self.centre(self.cell([(*at, 0.0, root, 5.0, self.GREEN)]))
        high = self.centre(self.cell([(*at, 0.0, root, 5.0, self.GREEN)], 13))
        g = float(G.faces(13, np.array(root[0]), np.array(root[1]))[0])
        self.assertAlmostEqual(flat[1] - high[1], G.STEP * g, delta=2)

    def test_nearer_point_is_on_top_whatever_the_order(self):
        far = (0.45, 0.45, 0.0, (0.45, 0.45), 8.0, self.RED)
        near = (0.5, 0.5, 0.0, (0.5, 0.5), 8.0, self.GREEN)
        for items in ([far, near], [near, far]):
            img = self.cell(items)
            x, y = self.centre(self.cell([near]))
            self.assertGreater(int(img[int(y), int(x), 1]), int(img[int(y), int(x), 0]))

    def test_points_of_any_size_match_painting_one_by_one_even_across_the_cell_edge(self):
        # 平地に高さ 0 の点を置き、1 点ずつ奥から全部の細かい画素に塗った絵と比べる
        rng = np.random.default_rng(1664)
        u, v = rng.uniform(-0.2, 1.2, (2, 60))
        r, colour = rng.uniform(0.3, 7.0, 60), rng.uniform(0, 250, (60, 3))
        x, y = 128 + 128 * (u - v), 128 + 64 * (u + v)
        self.assertTrue((x + r > G.CELL).any() and (x - r < 0).any() and (y + r > G.CELL).any())
        at = (np.arange(G.CELL * G.SS) + 0.5) / G.SS
        fine, done = np.zeros((len(at), len(at), 3)), np.zeros((len(at), len(at)), bool)
        for n in np.argsort(u + v):
            hit = (at - x[n]) ** 2 + (at[:, None] - y[n]) ** 2 <= r[n] ** 2
            fine[hit], done[hit] = colour[n], True
        block = (G.CELL, G.SS, G.CELL, G.SS)
        cover = done.reshape(block).sum((1, 3))
        expected = fine.reshape(*block, 3).sum((1, 3)) / np.maximum(cover, 1)[..., None]
        points = {"u": u, "v": v, "z": np.zeros(60), "root": np.full((60, 2), 0.5), "r": r, "colour": colour}
        rgb, opaque = G.stand(points, 0)
        self.assertTrue((opaque == (cover >= G.SS * G.SS / 2)).all())
        self.assertTrue(np.allclose(rgb, expected))

    def test_shadow_follows_u_and_v_and_stays_in_the_tile(self):
        dark = np.zeros((8, 8))
        dark[:, 6:] = 0.4                                  # u の大きい側（画面の右下）だけ
        img = self.cell([(0.1, 0.1, 0.0, (0.1, 0.1), 3.0, self.GREEN)], dark=dark)
        shade = (img[..., 3] > 0) & (img[..., 3] < 255)
        y, x = np.nonzero(shade)
        self.assertGreater(x.mean(), 128 + 32)
        inside = ~np.isnan(G.ground_points(0)[0])
        self.assertFalse((shade & ~inside).any())

    def test_no_points_and_slope_light(self):
        empty = {"u": np.array([]), "v": np.array([]), "z": np.array([]), "root": np.zeros((0, 2)), "r": np.array([]),
                 "colour": np.zeros((0, 3))}
        self.assertFalse(G.stand(empty, 0)[1].any())
        point = self.points((0.5, 0.5, 0.0, (0.5, 0.5), 5.0, self.GREEN))
        flat, lit = (G.stand(point, s) for s in (0, 9 + 27))   # ne・nw が高い坂は、平地と明るさが違う
        self.assertNotAlmostEqual(float(flat[0][flat[1]].mean()), float(lit[0][lit[1]].mean()), delta=1)

    def test_sheet_places_summer_over_snow_in_slope_order(self):
        def pattern(snow):
            colour = self.RED if snow else self.GREEN
            return self.points((0.5, 0.5, 0.0, (0.5, 0.5), 6.0, colour)), np.zeros((8, 8))

        sheet = np.asarray(G.open_sheet(pattern))
        for season, snow in enumerate((False, True)):
            for i, slope in enumerate(G.SLOPES):
                row, col = divmod(i, G.COLUMNS)
                top, left = (season * G.SLOPE_ROWS + row) * G.CELL, col * G.CELL
                expected = np.asarray(G.open_cell(*pattern(snow), slope))
                self.assertTrue((sheet[top:top + G.CELL, left:left + G.CELL] == expected).all(), (season, slope))
        self.assertGreater(int(sheet[..., 0][sheet[..., 3] == 255].max()), 100)
        summer = sheet[: G.SLOPE_ROWS * G.CELL]
        opaque = summer[summer[..., 3] == 255]
        self.assertGreater(float(opaque[:, 1].mean()), float(opaque[:, 0].mean()))

    def test_table_can_allow_trees(self):
        self.assertIn("trees_on_top: 1", G.table("x", "x", 1, "#", trees_on_top=1))
        self.assertIn("trees_on_top: 0", G.table("x", "x", 1, "#"))


if __name__ == "__main__":
    unittest.main()
