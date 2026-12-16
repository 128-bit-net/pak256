"""地面の模様の検査（docs/ground.md）。

ClimateTexture（256x256 の模様 8 枚）は、斜め格子の周期（(128,64) と (128,-64)）でずらしても同じ絵にならないと、
隣のタイルと継ぎ目が出る。コミットしてある PNG を見る（描き直しはしない）。透明な画素が無いことも見る。
Water は菱形で、ずらした先が隣のタイルに当たって重ならないので、ここでは見ない（docs/ground.md）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import os
import sys
import unittest

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "objects", "ground", "temperate"))
import draw_ground  # noqa: E402

PNG = os.path.join(ROOT, "objects", "ground", "temperate", "texture-climate.png")
CELL = 256
CLIMATES = 8
SHIFTS = ((128, 64), (128, -64))  # 隣のタイルへの並びの 2 つのずれ（draw_ground.py の lattice の周期）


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


class ClimateColorTest(unittest.TestCase):
    """気候の絵は同じ lattice の座標の色を使い回すので、色の関数そのものが周期であることを見る（絵では分からない）。"""

    def test_every_color_function_is_periodic(self):
        for i, fn in enumerate(draw_ground.CLIMATE_FUNCS):
            with self.subTest(climate=i):
                for y in range(0, CELL, 17):
                    for x in range(0, CELL, 13):
                        for dx, dy in SHIFTS:
                            self.assertEqual(list(fn(x + dx, y + dy, 11)), list(fn(x, y, 11)), (x, y, dx, dy))


class CornerLightTest(unittest.TestCase):
    """丘と凹みの奥と手前の角（LightTexture の 3・27・6・54 と 13・37・26・74）は、左半分が左の隣の斜面、
    右半分が右の隣の斜面と同じ明るさ（#232・#233）。

    平らと同じ明るさ（134）が混ざると、左右の斜面の間に三角が段ごとに並んで見える。
    """

    # (角の番号, 左の隣の番号, 右の隣の番号)。左右の隣は升の全部が 1 つの明るさ
    CORNERS = ((3, 9, 1), (27, 9, 1), (6, 18, 2), (54, 18, 2),          # 丘
               (13, 4, 12), (37, 28, 36), (26, 8, 24), (74, 56, 72))    # 凹み

    @staticmethod
    def greys(sheet, number, x0, x1):
        x, y = number % 9 * CELL, number // 9 * CELL
        return {p[0] for p in (sheet.getpixel((x + i, y + j)) for i in range(x0, x1) for j in range(CELL)) if p[3]}

    def test_hill_and_pit_corners_continue_the_side_faces(self):
        with Image.open(os.path.join(os.path.dirname(PNG), "texture-lightmap.png")) as f:
            sheet = f.convert("RGBA")
        for corner, left, right in self.CORNERS:
            with self.subTest(number=corner):
                self.assertEqual(self.greys(sheet, corner, 0, 128), self.greys(sheet, left, 0, CELL))
                self.assertEqual(self.greys(sheet, corner, 128, CELL), self.greys(sheet, right, 0, CELL))


    def test_committed_sheet_matches_the_drawing_code(self):
        with Image.open(os.path.join(os.path.dirname(PNG), "texture-lightmap.png")) as f:
            sheet = f.convert("RGBA")
        for number, _, _ in self.CORNERS:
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
        # 番号 9（1 段）と 18（2 段）は、全部の画素が光の当たる面の 1 つの明るさ
        # 上限は、模様の全画素の割合（1.4%・12.9%）に余裕を足した値。雪を暗くするだけの直し（#233 の比べた案）の
        # 2 段の 18% ほどに戻っても落ちる
        for number, limit in ((9, 0.03), (18, 0.15)):
            with self.subTest(number=number):
                light = max(CornerLightTest.greys(sheet, number, 0, CELL))
                self.assertGreater(light, 134)
                self.assertLessEqual(white_share(snow, light), limit)

    def test_white_share_sees_blown_out_snow(self):
        snow = Image.new("RGB", (4, 4), (228, 236, 248))
        self.assertEqual(white_share(snow, 186), 1.0)
        self.assertEqual(white_share(snow, 134), 0.0)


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

    def test_wrong_size_fails(self):
        self.assertTrue(period_problems(Image.new("RGBA", (128, 128))))


if __name__ == "__main__":
    unittest.main()
