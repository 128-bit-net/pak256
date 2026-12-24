"""tools/zoom_preview.py（縮小表示の下見）の検査。MIT License。"""
import unittest

from PIL import Image

import zoom_preview


def sprite(x0, width, color=(80, 80, 80, 255)):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for x in range(x0, x0 + width):
        for y in range(4):
            img.putpixel((x, y), color)
    return img


class RezoomTest(unittest.TestCase):
    def test_full_size_keeps_every_pixel(self):
        self.assertEqual(len(zoom_preview.rezoom(sprite(0, 5), 1, 1)), 20)

    def test_width_rounds_up_to_a_multiple(self):
        # 幅 5 を半分にすると 3 列（本体は幅を den の倍数に切り上げる）
        self.assertEqual({x for x, _ in zoom_preview.rezoom(sprite(0, 5), 1, 2)}, {0, 1, 2})

    def test_odd_position_drops_the_right_column(self):
        # 左端が奇数の位置にあると区画が 1px ずれ、右端の列が落ちる
        img = sprite(1, 4)
        for y in range(4):
            img.putpixel((4, y), (240, 240, 240, 255))
        out = zoom_preview.rezoom(img, 1, 2)
        self.assertEqual({x for x, _ in out}, {0, 1})
        self.assertEqual(set(out.values()), {(80, 80, 80, 255)})

    def test_special_color_takes_the_whole_block(self):
        img = sprite(0, 2)
        img.putpixel((1, 1), (0x57, 0x65, 0x6F, 255))
        self.assertEqual(zoom_preview.rezoom(img, 1, 2)[0, 0], (0x57, 0x65, 0x6F, 255))


class ViewTest(unittest.TestCase):
    def test_night_keeps_lamps_and_white_bright(self):
        # 本体の夜の色の表（display/simgraph16.cc）。白・前照灯・尾灯は夜も暗くならない
        for color in (0x9B9B9B, 0xC9C9C9, 0xFF211D):
            rgb = (color >> 16, color >> 8 & 255, color & 255)
            out = zoom_preview.view(sprite(0, 2, rgb + (255,)), None, 1, 1, night=True)
            self.assertEqual(out.getpixel((0, 0)), rgb)

    def test_night_turns_dark_window_color_into_warm(self):
        out = zoom_preview.view(sprite(0, 2, (0x4D, 0x4D, 0x4D, 255)), None, 1, 1, night=True)
        self.assertEqual(out.getpixel((0, 0)), (0xD3, 0xC3, 0x80))

    def test_translucent_shadow_in_back_is_mixed_with_the_ground(self):
        # 影は半透明の黒。透明度を捨てると、地面が真っ黒に写る
        shadow = sprite(0, 2, (0, 0, 0, 128))
        for night in (False, True):
            ground = zoom_preview.view(sprite(0, 2), None, 1, 1, night=night).getpixel((10, 0))
            got = zoom_preview.view(shadow, None, 1, 1, night=night).getpixel((0, 0))
            for under, mixed in zip(ground, got):
                self.assertGreater(mixed, under // 4, night)
                self.assertLess(mixed, under * 3 // 4 + 1, night)

    def test_night_darkens_ordinary_front_pixels(self):
        # front の普通の色（屋上の動くコマなど）も、夜は本体と同じく暗くする（昼の色は縮小の 5 ビットの丸め）
        back, front = sprite(0, 2), sprite(0, 2, (200, 100, 50, 255))
        self.assertEqual(zoom_preview.view(back, front, 1, 1).getpixel((0, 0)), (200, 96, 48))
        self.assertEqual(zoom_preview.view(back, front, 1, 1, night=True).getpixel((0, 0)), (60, 28, 19))

    def test_night_turns_front_light_into_warm(self):
        front = sprite(0, 2, (0x57, 0x65, 0x6F, 255))
        out = zoom_preview.view(sprite(0, 2), front, 1, 1, night=True)
        self.assertEqual(out.getpixel((0, 0)), (0xD3, 0xC3, 0x80))

    def test_tiles_are_placed_like_the_game(self):
        # x は右下へ (128, 64)、y は左下へ (-128, 64)。y のタイルがあると全体が右へ 128 ずれる
        red, blue, green = (200, 0, 0, 255), (0, 0, 200, 255), (0, 200, 0, 255)
        tiles = [(0, 0, sprite(0, 2, red), None), (1, 0, sprite(0, 2, blue), None), (0, 1, sprite(0, 2, green), None)]
        out = zoom_preview.site_view(tiles, 1, 1)
        self.assertEqual(out.getpixel((128, 0)), red[:3])
        self.assertEqual(out.getpixel((256, 64)), blue[:3])
        self.assertEqual(out.getpixel((0, 64)), green[:3])

    def test_one_tile_site_is_the_view(self):
        back = sprite(1, 5)
        self.assertEqual(zoom_preview.site_view([(0, 0, back, None)], 1, 2).tobytes(), zoom_preview.view(back, None, 1, 2).tobytes())


if __name__ == "__main__":
    unittest.main()
