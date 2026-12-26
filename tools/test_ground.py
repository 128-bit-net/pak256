"""地面の模様の検査（docs/ground.md）。

ClimateTexture（256x256 の模様 8 枚）は、斜め格子の周期（(128,64) と (128,-64)）でずらしても同じ絵にならないと、
隣のタイルと継ぎ目が出る。コミットしてある PNG を見る（描き直しはしない）。透明な画素が無いことも見る。
Water は菱形で、ずらした先が隣のタイルに当たって重ならないので、菱形に切る前の模様の周期と、並べたときの境の差を見る。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "objects", "ground", "temperate"))
import draw_ground  # noqa: E402
import ground_art  # noqa: E402

PNG = os.path.join(ROOT, "objects", "ground", "temperate", "texture-climate.png")
CELL = 256
CLIMATES = 8
SHIFTS = ((128, 64), (128, -64))  # 隣のタイルへの並びの 2 つのずれ（ground_field.py の lattice の周期）


def period_problems(cell):
    """256x256 の模様 cell が、斜め格子の周期でつながらない所・透明な所を、文字列の一覧で返す。"""
    problems = []
    if cell.size != (CELL, CELL):
        return [f"大きさが {cell.size}（{CELL}x{CELL} のはず）"]
    rgba = cell.convert("RGBA")
    if rgba.getchannel("A").getextrema()[0] != 255:
        problems.append("透明な画素がある")
    px = list(rgba.get_flattened_data())
    for dx, dy in SHIFTS:
        bad = sum(1 for y in range(CELL) for x in range(CELL)
                  if px[y * CELL + x] != px[((y + dy) % CELL) * CELL + (x + dx) % CELL])
        if bad:
            problems.append(f"({dx},{dy}) ずらすと {bad} 画素が違う")
    return problems


class ClimateTextureTest(unittest.TestCase):
    def test_every_climate_tiles_on_the_diagonal_lattice(self):
        with Image.open(PNG) as f:
            sheet = f.convert("RGBA")
        self.assertEqual(sheet.size, (CELL * CLIMATES, CELL))
        for i in range(CLIMATES):
            with self.subTest(climate=i):
                self.assertEqual(period_problems(sheet.crop((i * CELL, 0, (i + 1) * CELL, CELL))), [])


def torus_gap(rgb):
    """128 行 × 256 列の輪の色（小数）を (128, 64) ずらしたときの、差の最大。(256, 0) と (0, 128) は輪なので元から合う。"""
    return float(np.abs(rgb - np.roll(rgb, (64, 128), (0, 1))).max())


class ClimateColorTest(unittest.TestCase):
    """整数の絵は半分の輪をもう半分に写して作る（ground_field.py の finish）ので、写す前の色そのものが周期であることを見る
    （絵では分からない）。"""

    def test_every_climate_is_periodic_before_the_copy(self):
        self.assertEqual(len(ground_art.CLIMATES), CLIMATES)
        for i, fn in enumerate(ground_art.CLIMATES):
            with self.subTest(climate=i):
                rgb = fn()
                self.assertEqual(rgb.shape, (128, 256, 3))
                self.assertLess(torus_gap(rgb), 1e-6)

    def test_blender_grass_is_periodic_up_to_render_noise(self):
        """草の元の絵は 2 つの半分の平均を取って使うので、元の絵がずれていると上の検査では分からない。
        半分どうしの差は描画の粒だけ（平均 1.1）。草 1 つ分ずれていれば 10 を超える。"""
        with Image.open(os.path.join(os.path.dirname(PNG), "blender", "grass_base.png")) as f:
            base = np.asarray(f.convert("RGB")).astype(float)
        self.assertEqual(base.shape, (128, 256, 3))
        self.assertLess(np.abs(base - np.roll(base, (64, 128), (0, 1))).mean(), 2)
        self.assertGreater(np.abs(base - np.roll(base, (64, 126), (0, 1))).mean(), 10)


def unfold(cell):
    """菱形の絵を、周期のずれで 256×256 に広げる。(絵, 画素ごとに菱形が覆った回数) を返す。"""
    out, count = np.zeros((CELL, CELL, 3), int), np.zeros((CELL, CELL), int)
    for dx, dy in ((0, 0), *SHIFTS, (0, 128)):
        r = np.roll(cell, (dy, dx), (0, 1))
        on = r[..., 3] > 0
        out[on] = r[on][:, :3]
        count += on
    return out, count


def seam_ratio(cell):
    """菱形を並べたときの、菱形の境をまたぐ左右の画素の差の平均 ÷ 中の左右の画素の差の平均。つながっていれば 1 に近い。"""
    square, _ = unfold(cell)
    step = np.abs(square - np.roll(square, -1, 1)).mean(-1)
    owner = cell[..., 3] > 0                       # 境: 片方だけが元の菱形の画素
    border = owner != np.roll(owner, -1, 1)
    return float(step[border].mean() / step[~border].mean())


class WaterTest(unittest.TestCase):
    """水の模様の周期（#911）と、コマの動き。コミットしてある PNG を見る。"""

    @classmethod
    def setUpClass(cls):
        with Image.open(os.path.join(os.path.dirname(PNG), "water.png")) as f:
            cls.sheet = np.asarray(f.convert("RGBA")).astype(int)

    def cell(self, depth, frame):
        return self.sheet[depth * CELL:(depth + 1) * CELL, frame * CELL:(frame + 1) * CELL]

    def test_pattern_is_periodic_and_is_what_is_committed(self):
        for depth, frame in ((0, 0), (1, 3), (4, 7)):
            with self.subTest(depth=depth, frame=frame):
                self.assertLess(torus_gap(ground_art.water_raw(depth, frame)), 1e-6)
                square = Image.fromarray(ground_art.F.square(ground_art.water_torus(depth, frame)))
                self.assertEqual(period_problems(square), [])
                cell = self.cell(depth, frame)
                on = cell[..., 3] > 0
                self.assertTrue((np.asarray(square)[on] == cell[on][:, :3]).all())

    def test_diamonds_join_without_gap_or_seam(self):
        self.assertEqual(self.sheet.shape[:2], (draw_ground.WATER_DEPTHS * CELL, draw_ground.WATER_FRAMES * CELL))
        for depth in range(draw_ground.WATER_DEPTHS):
            for frame in range(draw_ground.WATER_FRAMES):
                with self.subTest(depth=depth, frame=frame):
                    cell = self.cell(depth, frame)
                    self.assertTrue((unfold(cell)[1] == 1).all())
                    self.assertLess(seam_ratio(cell), 1.25)

    def test_last_frame_returns_to_the_first(self):
        """最後 → 最初の動きが、ほかのコマの間と同じくらい（そこだけ飛ばない・止まらない）。"""
        for depth in range(draw_ground.WATER_DEPTHS):
            frames = [self.cell(depth, f) for f in range(draw_ground.WATER_FRAMES)]
            steps = [np.abs(a - b).sum() for a, b in zip(frames, frames[1:] + frames[:1])]
            self.assertGreater(min(steps), 0)
            self.assertLessEqual(steps[-1], 1.15 * max(steps[:-1]), depth)
            self.assertGreaterEqual(steps[-1], 0.85 * min(steps[:-1]), depth)


class WallTest(unittest.TestCase):
    """壁の絵の形と、光の向き（奥の壁が日なた、左の壁が日陰。建物と同じ。#911）。"""

    def test_shape_and_light(self):
        for name in ("slope", "basement"):
            with Image.open(os.path.join(os.path.dirname(PNG), name + ".png")) as f:
                sheet = np.asarray(f.convert("RGBA")).astype(int)
            mean = {}
            for kind in (0, 1):
                for n, (h1, h2) in enumerate(draw_ground.WALL_SHAPES[1:], 1):
                    with self.subTest(name=name, kind=kind, h1=h1, h2=h2):
                        cell = sheet[kind * CELL:(kind + 1) * CELL, n * CELL:(n + 1) * CELL]
                        shape = np.asarray(draw_ground.wall_shape(kind, h1, h2))
                        self.assertTrue((cell[..., 3] == shape).all())
                        mean[kind] = cell[shape > 0][:, :3].mean()
            self.assertTrue(0.7 < mean[0] / mean[1] < 0.9, (name, mean))

    def test_tundra_is_greener_than_rocky(self):
        """ツンドラは緑の苔の色むらで岩の地面と見分ける（#911 のユーザーの決定）。"""
        green = {i: ground_art.climate(i).astype(float)[..., 1] - ground_art.climate(i)[..., 0] for i in (5, 6)}
        self.assertGreater(green[5].mean() - green[6].mean(), 8)
        self.assertGreater(green[5].std(), 1.5 * green[6].std())

    def test_no_shade_along_the_top_edge(self):
        """上の縁に陰を付けない。2 段を超える壁は 2 段の絵を積むので、陰があると壁の途中に暗い線が出る（#911）。"""
        for name in ("slope", "basement"):
            for kind in (0, 1):
                shape = np.asarray(draw_ground.wall_shape(kind, 2, 2)) > 0
                lit = ground_art.wall(name, kind, shape)
                depth = np.arange(256)[:, None] - np.argmax(shape, 0)[None, :]
                top = lit[shape & (depth < 4)][:, :3].mean()
                body = lit[shape & (depth >= 4)][:, :3].mean()
                self.assertGreater(top / body, 0.97, (name, kind))


class CornerLightTest(unittest.TestCase):
    """丘と凹みの奥と手前の角（LightTexture の 3・27・6・54 と 13・37・26・74）は、左側が左の斜面、
    右側が右の斜面の明るさ（#232・#233）。中央の縦の線の近くは、左右をなだらかに混ぜる（#1354）。

    平らと同じ明るさ（134）が面になって混ざると、左右の斜面の間に三角が段ごとに並んで見える。
    """
    EDGE = 100          # 中央の線からぼかしの幅（28px）より外の列

    # (角の番号, 左側の明るさ, 右側の明るさ)
    CORNERS = ((3, 152, 116), (27, 152, 116), (6, 160, 102), (54, 160, 102),        # 丘
               (13, 116, 152), (37, 116, 152), (26, 102, 160), (74, 102, 160))      # 凹み

    @staticmethod
    def greys(sheet, number, x0, x1):
        x, y = number % 9 * CELL, number // 9 * CELL
        return {p[0] for p in (sheet.getpixel((x + i, y + j)) for i in range(x0, x1) for j in range(CELL)) if p[3]}

    @staticmethod
    def column_mean(sheet, number, x0, x1):
        x, y = number % 9 * CELL, number // 9 * CELL
        v = [p[0] for p in (sheet.getpixel((x + i, y + j)) for i in range(x0, x1) for j in range(CELL)) if p[3]]
        return sum(v) / len(v)

    def test_hill_and_pit_corners_continue_the_side_faces(self):
        with Image.open(os.path.join(os.path.dirname(PNG), "texture-lightmap.png")) as f:
            sheet = f.convert("RGBA")
        for corner, left, right in self.CORNERS:
            with self.subTest(number=corner):
                self.assertEqual(self.greys(sheet, corner, 0, self.EDGE), {left})
                self.assertEqual(self.greys(sheet, corner, CELL - self.EDGE, CELL), {right})
                # 中央の列は左右の間の明るさで、縦の線にならない
                low, high = sorted((left, right))
                middle = self.column_mean(sheet, corner, 126, 130)
                self.assertGreater(middle, low + (high - low) * 0.25)
                self.assertLess(middle, high - (high - low) * 0.25)

    def test_faces_keep_their_values(self):
        """一方の面に続く坂は、決めた 1 つの明るさ（#1354。陰は 108・90 から 116・102）。"""
        with Image.open(os.path.join(os.path.dirname(PNG), "texture-lightmap.png")) as f:
            sheet = f.convert("RGBA")
        for number, value in ((36, 152), (72, 160), (28, 116), (56, 102)):
            with self.subTest(number=number):
                self.assertEqual(self.greys(sheet, number, 0, CELL), {value})

    def test_committed_sheet_matches_the_drawing_code(self):
        with Image.open(os.path.join(os.path.dirname(PNG), "texture-lightmap.png")) as f:
            sheet = f.convert("RGBA")
        for number in range(81):
            with self.subTest(number=number):
                x, y = number % 9 * CELL, number // 9 * CELL
                drawn = draw_ground.lightmap(number % 3, number // 3 % 3, number // 9 % 3, number // 27)
                self.assertEqual(sheet.crop((x, y, x + CELL, y + CELL)).tobytes(), drawn.tobytes())


def white_share(snow, light):
    """雪の模様 snow に光の値 light を掛けたとき、真っ白になる画素の割合。

    本体の掛け算（simutrans の ground_desc.cc の create_textured_tile）と同じく、各色 5 ビットで
    光 × 模様 // 16 を 31 で頭打ちにする。
    """
    g = light >> 3
    pixels = list(snow.convert("RGB").get_flattened_data())
    return sum(1 for p in pixels if all(g * (c >> 3) // 16 >= 31 for c in p)) / len(pixels)


class SnowLightTest(unittest.TestCase):
    """雪の坂の光の当たる面が真っ白にならない（#233）。コミットしてある雪の模様と光の絵で見る。"""

    def test_lit_snow_slopes_keep_the_pattern(self):
        ground = os.path.dirname(PNG)
        with Image.open(PNG) as f:
            snow = f.convert("RGB").crop((7 * CELL, 0, 8 * CELL, CELL))
        with Image.open(os.path.join(ground, "texture-lightmap.png")) as f:
            sheet = f.convert("RGBA")
        # 升の中で明るさが変わる形もある（#1354）ので、シートに出る明るい値の全部で数える
        # 今の模様は 1 段・2 段とも 0%（#911）。わずかな余裕だけを持たせる
        lit = {p[0] for p in sheet.get_flattened_data() if p[3] and p[0] > draw_ground.FLAT_LIGHT}
        self.assertEqual(max(lit), draw_ground.LIT[2])
        for light in lit:
            with self.subTest(light=light):
                self.assertLessEqual(white_share(snow, light), 0.001)

    def test_other_climates_never_turn_white(self):
        with Image.open(PNG) as f:
            sheet = f.convert("RGB")
        for i in range(1, 7):
            for light in draw_ground.LIT.values():
                with self.subTest(climate=i, light=light):
                    self.assertEqual(white_share(sheet.crop((i * CELL, 0, (i + 1) * CELL, CELL)), light), 0)

    def test_white_share_sees_blown_out_snow(self):
        snow = Image.new("RGB", (4, 4), (228, 236, 248))
        self.assertEqual(white_share(snow, 186), 1.0)
        self.assertEqual(white_share(snow, 134), 0.0)


class FenceTest(unittest.TestCase):
    """崖の縁の柵（fences.png。blender/render_fence.py が描く。#941）。升の並び: 左・奥・両方、上の行が自然（木）、下の行が建物（石）。"""

    def setUp(self):
        with Image.open(os.path.join(os.path.dirname(PNG), "fences.png")) as f:
            v = np.asarray(f.convert("RGBA")).astype(int)
        self.assertEqual(v.shape, (512, 768, 4))
        self.cells = {(k, e): v[r * 256:r * 256 + 256, c * 256:c * 256 + 256]
                      for r, k in enumerate(("natural", "built")) for c, e in enumerate(("left", "back", "both"))}

    @staticmethod
    def ends(column):
        rows = np.nonzero(column[:, 3])[0]
        return np.array((rows[0], rows[-1]))

    def test_opaque_and_on_its_own_side(self):
        for key, cell in self.cells.items():
            self.assertEqual(set(np.unique(cell[..., 3])), {0, 255}, key)
            drawn = np.nonzero(cell[..., 3].any(0))[0]
            self.assertEqual((drawn[0], drawn[-1]), {"left": (0, 127), "back": (128, 255), "both": (0, 255)}[key[1]], key)

    def test_fences_join_the_next_tile(self):
        """隣の升の柵と、上下の端の行が 1px 以内でつながる。両方の柵の外の端は、片方だけの柵の同じ列と合う。"""
        for kind in ("natural", "built"):
            left, back, both = (self.cells[kind, e] for e in ("left", "back", "both"))
            pairs = {"左": (self.ends(left[:, 0]) - 64, self.ends(left[:, 127])), "奥": (self.ends(back[:, 128]) + 64, self.ends(back[:, 255])),
                     "両方の左": (self.ends(both[:, 0]), self.ends(left[:, 0])), "両方の奥": (self.ends(both[:, 255]), self.ends(back[:, 255]))}
            for label, (a, b) in pairs.items():
                self.assertLessEqual(np.abs(a - b).max(), 1, f"{kind} {label}: {a} {b}")

    def test_stands_on_the_edge_and_is_low(self):
        """柵の足元は升の奥の辺（高さ 0 の菱形）の上（辺より内側は地面の絵に隠れるので 1px まで。石の壁は浮くのも 2px まで）。高さは 22px まで。"""
        edge = np.array([t for t, _ in draw_ground.column_span(0, 0, 0, 0)])
        for key, cell in self.cells.items():
            for x in np.nonzero(cell[..., 3].any(0))[0]:
                top, bottom = self.ends(cell[:, x])
                self.assertLessEqual(bottom, edge[x] + 1, f"{key} 列 {x}")
                self.assertGreaterEqual(top, edge[x] - 22, f"{key} 列 {x}")
                if key[0] == "built":                       # 石の壁は切れ目が無いので、足元が浮けば全部の列で分かる
                    self.assertGreaterEqual(bottom, edge[x] - 2, f"{key} 列 {x}")

    def test_natural_is_wood_and_built_is_stone(self):
        """0〜2 番は茶色の木、3〜5 番は灰色の石。"""
        for (kind, edge), cell in self.cells.items():
            r, g, b = cell[cell[..., 3] > 0][:, :3].mean(0)
            (self.assertGreater if kind == "natural" else self.assertLess)(r - b, 25, f"{kind} {edge}")

    def test_dat_order(self):
        with open(os.path.join(os.path.dirname(PNG), "fences.dat"), encoding="utf-8") as f:
            lines = [ln.strip() for ln in f if ln.startswith("Image")]
        self.assertEqual(lines, [f"Image[{i}][0]=fences.{i // 3}.{i % 3}" for i in range(6)])


class CheckerSelfTest(unittest.TestCase):
    """検査そのものが、誤った入力で失敗することの確かめ。"""

    @staticmethod
    def periodic():
        img = Image.new("RGBA", (CELL, CELL))
        img.putdata([(((x + 2 * y) % 256), ((x - 2 * y) % 256), 40, 255) for y in range(CELL) for x in range(CELL)])
        return img

    def test_periodic_passes(self):
        self.assertEqual(period_problems(self.periodic()), [])

    def test_non_periodic_fails(self):
        img = self.periodic()
        img.putpixel((3, 5), (0, 0, 0, 255))
        self.assertTrue(period_problems(img))
        grad = Image.new("RGBA", (CELL, CELL))
        grad.putdata([(x, y, 0, 255) for y in range(CELL) for x in range(CELL)])
        self.assertTrue(period_problems(grad))

    def test_transparent_pixel_fails(self):
        img = self.periodic()
        img.putpixel((0, 0), (0, 0, 40, 0))
        self.assertIn("透明な画素がある", period_problems(img))

    def test_torus_and_seam_checks_see_a_break(self):
        y, x = np.mgrid[0:128, 0:256]
        wave = np.stack([128 + 40 * np.sin(2 * np.pi * (x + 2 * y) / 256)] * 3, -1)
        self.assertLess(torus_gap(wave), 1e-6)
        self.assertGreater(torus_gap(np.stack([x.astype(float)] * 3, -1)), 1)
        spans = draw_ground.column_span(0, 0, 0, 0)
        on = np.array([[draw_ground.covered(spans, i, j) for i in range(CELL)] for j in range(CELL)])
        good = np.dstack([np.concatenate([wave, wave]).astype(int), on * 255])
        self.assertLess(seam_ratio(good), 1.25)
        bad = good.copy()
        bad[:, 128:, :3] += 30                       # 菱形の右半分だけ明るい: 隣と段が付く
        self.assertGreater(seam_ratio(bad), 1.25)

    def test_wrong_size_fails(self):
        self.assertTrue(period_problems(Image.new("RGBA", (128, 128))))


def component_sizes(mask):
    """True の画素の、上下左右でつながった塊ごとの画素数。"""
    left = set(zip(*(a.tolist() for a in np.nonzero(mask))))
    sizes = []
    while left:
        stack, size = [left.pop()], 0
        while stack:
            y, x = stack.pop()
            size += 1
            for n in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if n in left:
                    left.remove(n)
                    stack.append(n)
        sizes.append(size)
    return sizes


class GroundTransitionEdgeTest(unittest.TestCase):
    """境の型（SlopeTrans・ShoreTrans）は本体が回して使うので、辺の画素は両端の高さだけで決まり、
    向きを逆にしても同じでないと、隣のタイルと境がつながらない（#970）。"""

    def check(self, name, corners, channel):
        with Image.open(os.path.join(os.path.dirname(os.path.abspath(draw_ground.__file__)), name + ".png")) as f:
            sheet = np.asarray(f.convert("RGBA"), int)[:, :, channel]
        seen = {}
        for i, (sw, se, ne, nw) in enumerate(corners):
            c = sheet[i // 4 * CELL:(i // 4 + 1) * CELL, i % 4 * CELL:(i % 4 + 1) * CELL]
            # 絵の左上が南西、右上が北西、左下が南東、右下が北東
            for a, b, line in ((sw, nw, c[0]), (se, ne, c[-1]), (sw, se, c[:, 0]), (nw, ne, c[:, -1])):
                for pair, edge in (((a, b), line), ((b, a), line[::-1])):
                    want = seen.setdefault(pair, edge)
                    # 端の画素の中心は辺から半画素内側なので、切り替わりの所の 1〜2px は違ってよい
                    self.assertLessEqual(int((np.abs(edge - want) > 64).sum()), 3, (name, i, pair))
        return seen

    def test_slope_edges(self):
        for channel, full in ((1, 1), (2, 2)):      # G は 1 段目、B は 2 段目
            seen = self.check("texture-slope", draw_ground.SLOPE_TRANS_CORNERS[:14], channel)
            self.assertEqual(int(seen[(0, 0)].max()), 0)
            self.assertEqual(int(seen[(full, full)].min()), 248)

    def test_shore_edges(self):
        seen = self.check("texture-shore", draw_ground.SHORE_TRANS_CORNERS, 0)
        self.assertEqual(int(seen[(0, 0)].min()), 255)      # 両端とも水の辺は、海と筋なくつながる
        self.assertEqual(int(seen[(1, 1)].max()), 0)
        with Image.open(os.path.join(os.path.dirname(os.path.abspath(draw_ground.__file__)), "texture-shore.png")) as f:
            c = np.asarray(f.convert("RGBA"), int)[2 * CELL:3 * CELL, 3 * CELL:4 * CELL, 0]     # 11 番: 四隅とも水
        for edge in (c[0], c[-1], c[:, 0], c[:, -1]):
            self.assertEqual(int(edge.min()), 255)

    def test_shore_has_one_shallow_and_few_islands(self):
        """浅瀬は 1 段で、岸から離れた草の小さい島は少ない（#1021。直す前は島が 2485px、直した後は 410px）。"""
        with Image.open(os.path.join(os.path.dirname(os.path.abspath(draw_ground.__file__)), "texture-shore.png")) as f:
            sheet = np.asarray(f.convert("RGBA"), int)[:, :, 0]
        self.assertEqual(len(draw_ground.SHORE_SHALLOWS), 1)    # 2 段は、雪と砂漠で灰色の縁に見えた
        depth = draw_ground.SHORE_SHALLOWS[0][2]
        self.assertGreater(int((sheet == int(depth * 255)).sum()), 5000, depth)
        islands = 0
        for i in range(11):                                   # 11 番は中央の陸だけの絵
            land = sheet[i // 4 * CELL:(i // 4 + 1) * CELL, i % 4 * CELL:(i % 4 + 1) * CELL] < 128
            islands += sum(sorted(component_sizes(land))[:-1])    # いちばん大きい陸（岸）を除く
        self.assertLess(islands, 1000)


if __name__ == "__main__":
    unittest.main()
