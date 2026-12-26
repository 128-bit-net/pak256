"""tools/lights.py の決まり（灯りの色・α・昼の打ち消し・置き方）の検査。MIT License。"""
import os
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "objects", "city", "town_buildings", "blender"))
import lights
import specialcolors

SS = 3
CLEAR = lights.CLEAR
# 光る色の夜の色（本体の表。同じ灯りの候補は、夜の色が同じでなければならない）
NIGHT = {0x57656F: 0xD3C380, 0x4D4D4D: 0xD3C380, 0xC1B1D1: 0xD3C380, 0xE3E3FF: 0xFFFFE3, 0x9B9B9B: 0x9B9B9B, 0xC9C9C9: 0xC9C9C9, 0xFF211D: 0xFF211D, 0xFFFF53: 0xFFFF53}
GLASS = ((105, 125, 145), (60, 78, 96), (150, 165, 180), (30, 40, 55))


def day_color(under, color, alpha):
    """back の色 under に front の光る色を重ねた昼の色（画面の値）。"""
    lv = lights.level(alpha)
    return tuple(lights._blend(u, s, lv) for u, s in zip(lights._screen(under), lights._screen_light(color)))


def mask_of(size, name, cells):
    """size の絵の SS 倍のマスク。cells の画素を灯り name で塗る。"""
    mask = Image.new("L", (size[0] * SS, size[1] * SS), 0)
    for x, y in cells:
        mask.paste(lights.value(name), (x * SS, y * SS, (x + 1) * SS, (y + 1) * SS))
    return mask


class LightsTest(unittest.TestCase):
    def test_table(self):
        self.assertEqual([lights.value(n) for n in lights.NAMES], list(range(1, len(lights.NAMES) + 1)))
        # マスクの値は描いた絵に残るので、灯りは末尾に足す
        self.assertEqual(lights.NAMES[:12], ("warm_dim", "warm", "warm_bright", "white", "entrance", "floor", "window", "lamp", "tail", "worklamp", "lamp_head", "dial"))
        for name, (colors, alpha, place, _) in lights.LIGHTS.items():
            with self.subTest(name):
                self.assertTrue(set(colors) <= set(specialcolors.SPECIAL_COLORS))
                self.assertEqual(len({NIGHT[c] for c in colors}), 1)
                self.assertIn(place, ("over", "opaque"))
                if place != "opaque":
                    self.assertFalse(lights.fast_path(lights.level(alpha)), f"α {alpha} は本体の速い経路を通り色がずれる")

    def test_level_matches_makeobj(self):
        self.assertEqual([lights.level(a) for a in (8, 64, 128, 254)], [0, 7, 15, 30])
        for lv in range(31):
            self.assertEqual(lights.level(lights.alpha_of(lv)), lv)
        self.assertEqual([lv for lv in range(31) if lights.fast_path(lv)], [7, 15, 23])

    def test_compensate_keeps_day_color(self):
        for name, (colors, alpha, place, _) in lights.LIGHTS.items():
            if place != "over":
                continue
            for rgb in GLASS:
                color, a, under = lights.compensate(rgb, colors, alpha)
                with self.subTest(name=name, rgb=rgb):
                    self.assertIn(color, colors)
                    self.assertLessEqual(lights.level(a), lights.level(alpha))
                    self.assertFalse(lights.fast_path(lights.level(a)))
                    got = day_color(under, color, a)
                    for ch, (g, t) in enumerate(zip(got, lights._screen(rgb))):
                        # 下の色を 0 にしても合わない暗い絵は、下限の段で一番近い色にするので、ずれは大きくてもよい
                        if lights.level(a) > lights.MIN_LEVEL:
                            self.assertLessEqual(abs(g - t), 2 if ch == 1 else 1)

    def test_compensate_keeps_level_on_bright_glass(self):
        """明るいガラスでは、指定に近い段のまま打ち消せる（いつも下限の段になる退行を見つける）。"""
        for name, (colors, alpha, place, _) in lights.LIGHTS.items():
            # 照り返し ember は赤いので明るいガラスでは打ち消せない。溶けた鉄のまわりの煉瓦の上にだけ置く（#1185）
            if place == "over" and name != "ember" and lights.level(alpha) > lights.MIN_LEVEL:   # 指定が下限の段の灯り（glow_dim）は、下がりようが無い
                with self.subTest(name):
                    self.assertGreater(lights.level(lights.compensate((200, 210, 220), colors, alpha)[1]), lights.MIN_LEVEL)

    def test_pick(self):
        warm, lamp = lights.value("warm"), lights.value("lamp")
        self.assertIsNone(lights.pick([0] * 9))
        self.assertIsNone(lights.pick([warm] * 4 + [0] * 5))       # 過半でない
        self.assertEqual(lights.pick([warm] * 5 + [0] * 4), "warm")
        self.assertEqual(lights.pick([lamp] + [warm] * 8), "lamp")  # 小さな灯りは 1 点で選ぶ

    def test_worklamp_is_a_small_dim_grey_point(self):
        # 作業灯は 1 点でも映れば灯りにし、昼は暗い灰の 4D4D4D（夜は暖色）の不透明の画素にする（#1004）
        img = Image.new("RGB", (4, 4), (200, 200, 200))
        mask = Image.new("L", (4 * SS, 4 * SS), 0)
        mask.putpixel((SS, SS), lights.value("worklamp"))
        back, _ = lights.apply(img, mask, SS, front=False)
        self.assertEqual(back.getpixel((1, 1)), (0x4D, 0x4D, 0x4D, 255))
        self.assertEqual(back.getpixel((0, 0)), (200, 200, 200, 255))

    def test_over_writes_front_and_keeps_corners(self):
        img = Image.new("RGBA", (8, 8), (105, 125, 145, 255))
        cells = [(x, y) for x in range(2, 6) for y in range(2, 6)]
        back, front = lights.apply(img, mask_of(img.size, "warm", cells), SS)
        self.assertEqual({(x, y) for x in range(8) for y in range(8) if front.getpixel((x, y))[3]}, set(cells))
        # 角の画素は下の色を打ち消さず元のまま、灯りを薄くする（2 倍の表示で削れた所に下の色が出る）
        self.assertEqual(back.getpixel((2, 2)), (105, 125, 145, 255))
        self.assertEqual(front.getpixel((2, 2))[3], lights.CORNER_ALPHA)
        self.assertNotEqual(back.getpixel((3, 3)), (105, 125, 145, 255))
        self.assertEqual(back.getpixel((0, 0)), (105, 125, 145, 255))

    def test_over_skips_transparent_and_needs_front(self):
        img = Image.new("RGB", (2, 1), CLEAR)
        img.putpixel((0, 0), (105, 125, 145))
        mask = mask_of(img.size, "warm", [(0, 0), (1, 0)])
        back, front = lights.apply(img, mask, SS)
        self.assertEqual((back.getpixel((1, 0))[3], front.getpixel((1, 0))[3]), (0, 0))
        with self.assertRaises(ValueError):
            lights.apply(img, mask, SS, front=False)
        with self.assertRaises(ValueError):
            lights.apply(img, Image.new("L", (4, 3)), SS)

    def test_opaque_picks_the_nearest_day_color(self):
        img = Image.new("RGBA", (2, 1), (90, 100, 112, 255))
        img.putpixel((1, 0), (50, 55, 70, 255))
        back, _ = lights.apply(img, mask_of(img.size, "window", [(0, 0), (1, 0)]), SS, front=False)
        self.assertEqual([back.getpixel((x, 0)) for x in (0, 1)], [(0x57, 0x65, 0x6F, 255), (0x4D, 0x4D, 0x4D, 255)])


class MoltenTest(unittest.TestCase):
    def test_split_takes_majority_pixels_only(self):
        v = lights.value("molten")
        mask = Image.new("L", (6, 2), 0)
        for p in ((0, 0), (1, 0), (0, 1), (2, 0)):   # 1 画素目は 4 分の 3、2 画素目は 4 分の 1
            mask.putpixel(p, v)
        rest, cells = lights.split_molten(mask, 2)
        self.assertEqual(cells, {(0, 0)})
        self.assertEqual(rest.getextrema()[1], 0)

    def test_pour_puts_red_behind_and_yellow_in_front(self):
        back = Image.new("RGBA", (5, 3), (10, 10, 10, 255))
        back.putpixel((4, 1), (0, 0, 0, 0))
        front = Image.new("RGBA", (5, 3), (0, 0, 0, 0))
        cells = {(1, 0), (0, 1), (1, 1), (2, 1), (1, 2), (4, 1)}
        lights.pour_molten(back, front, cells)
        self.assertEqual(back.getpixel((1, 1)), lights.MOLTEN_RED + (255,))
        self.assertEqual(front.getpixel((1, 1)), lights.MOLTEN_YELLOW + (lights.MOLTEN_CORE,))
        self.assertEqual(front.getpixel((0, 1)), lights.MOLTEN_YELLOW + (lights.MOLTEN_EDGE,))
        self.assertEqual(front.getpixel((4, 1))[3], 0)   # 絵の無い画素には置かない


class GroundGlowTest(unittest.TestCase):
    """街灯の足元の淡い光（#1126。lights.ground_glow）。"""

    def draw(self, color, value=255, size=8, ss=2):
        back = Image.new("RGBA", (size, size), color + (255,))
        front = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        lights.ground_glow(back, front, Image.new("L", (size * ss, size * ss), value), ss)
        return back, front

    def test_day_color_is_kept_and_fast_levels_are_skipped(self):
        for color in ((60, 60, 60), (150, 148, 140), (205, 208, 212), (236, 238, 240)):
            back, front = self.draw(color)
            src = lights._screen_light(lights.GLOW_COLOR)
            for x, y in ((x, y) for y in range(8) for x in range(8)):
                r, g, b, a = front.getpixel((x, y))
                if not a:
                    self.assertEqual(back.getpixel((x, y)), color + (255,))
                    continue
                self.assertEqual((r, g, b), (0x4D, 0x4D, 0x4D))
                lv = lights.level(a)
                self.assertFalse(lights.fast_path(lv))
                under, target = lights._screen(back.getpixel((x, y))[:3]), lights._screen(color)
                for c, allowed in enumerate((1, 2, 1)):
                    self.assertLessEqual(abs(lights._blend(under[c], src[c], lv) - target[c]), allowed, (color, x, y))

    def test_grey_under_color_does_not_turn_pink(self):
        for v in range(64, 232):
            back = self.draw((v, v, v))[0]
            for r, g, b, _ in back.get_flattened_data():
                self.assertFalse(lights._pinkish(r >> 3, g >> 3, b >> 3), v)

    def test_brightness_follows_the_mask(self):
        def total(value):
            front = self.draw((150, 148, 140), value)[1]
            return sum(lights.level(p[3]) + 1 for p in front.get_flattened_data() if p[3])

        self.assertEqual(total(0), 0)
        self.assertLess(total(100), total(255))

    def test_skips_transparent_special_and_lit_pixels(self):
        back = Image.new("RGBA", (3, 1), (150, 148, 140, 255))
        front = Image.new("RGBA", (3, 1), (0, 0, 0, 0))
        back.putpixel((0, 0), (0, 0, 0, 0))
        back.putpixel((1, 0), lights._rgb(specialcolors.SPECIAL_COLORS[0]) + (255,))   # 会社の色
        front.putpixel((2, 0), (1, 2, 3, 100))                                          # 窓の灯り
        before = back.copy(), front.copy()
        lights.ground_glow(back, front, Image.new("L", (3, 1), 255), 1)
        self.assertEqual((back.tobytes(), front.tobytes()), (before[0].tobytes(), before[1].tobytes()))


    def test_pavement_only_leaves_other_things_alone(self):
        back = Image.new("RGBA", (12, 8), (150, 148, 140, 255))
        back.paste((90, 120, 60, 255), (6, 0, 12, 8))
        front = Image.new("RGBA", (12, 8), (0, 0, 0, 0))
        mask = Image.new("L", (24, 16), 255)
        mask.paste(0, (5, 0, 6, 16))       # 絵の x = 2 は、標本の半分だけが舗装
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "glow.png")
            Image.merge("RGB", (mask, mask, mask)).save(path)
            lights.ground_glow_file(back, front, path)
        self.assertIsNotNone(front.crop((0, 0, 2, 8)).getchannel("A").getbbox())
        self.assertIsNone(front.crop((2, 0, 3, 8)).getchannel("A").getbbox())
        self.assertIsNotNone(front.crop((3, 0, 6, 8)).getchannel("A").getbbox())
        self.assertIsNone(front.crop((6, 0, 12, 8)).getchannel("A").getbbox())

    def test_glow_stays_where_the_mask_is(self):
        back = Image.new("RGBA", (12, 8), (150, 148, 140, 255))
        front = Image.new("RGBA", (12, 8), (0, 0, 0, 0))
        mask = Image.new("L", (24, 16), 0)
        mask.paste(255, (14, 2, 22, 8))   # 絵の x = 7〜10・y = 1〜3
        lights.ground_glow(back, front, mask, 2)
        lit_at = {(x, y) for y in range(8) for x in range(12) if front.getpixel((x, y))[3]}
        self.assertTrue(lit_at)
        self.assertLessEqual(lit_at, {(x, y) for y in range(1, 4) for x in range(7, 11)})

    def test_glow_layer_keeps_day_color_and_clear_pixels(self):
        """駅と港の床の光（#1288。lights.glow_layer）: 透明色は残り、重ねる絵は半透明で、重ねた後は元の色から 1 段（緑は 2）以内。"""
        clear, floor = (231, 255, 255), (150, 148, 140)
        img = Image.new("RGB", (8, 8), floor)
        img.paste(clear, (0, 0, 2, 8))
        flat, over = lights.glow_layer(img, Image.new("L", (16, 16), 255), 2)
        src = lights._screen_light(lights.GLOW_COLOR)
        target = lights._screen(floor)
        lit_count = 0
        for x, y in ((x, y) for y in range(8) for x in range(8)):
            a = over.getpixel((x, y))[3]
            if x < 2:
                self.assertEqual((flat.getpixel((x, y)), a), (clear, 0))
                continue
            if not a:
                self.assertEqual(flat.getpixel((x, y)), floor)
                continue
            lit_count += 1
            self.assertLess(a, 255)
            under, lv = lights._screen(flat.getpixel((x, y))), lights.level(a)
            for c, allowed in enumerate((1, 2, 1)):
                self.assertLessEqual(abs(lights._blend(under[c], src[c], lv) - target[c]), allowed, (x, y))
        self.assertTrue(lit_count)

    def test_layers_adds_the_glow_from_its_mask_file(self):
        sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "blender"))
        import lit  # tools/blender を道に足すので、cells より先に読む
        import cells

        origin = (128, 192)
        full = Image.new("RGB", (256, 256), lit.post.CLEAR)
        full.paste((150, 148, 140), (60, 160, 200, 220))
        wx, wy = cells.window(0, 0, 1, 1, origin)
        parts = {(0, 0): full.crop((wx, wy, wx + 256, wy + 256))}
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for name, value, box in (("light.png", 0, (0, 0, 768, 768)), ("glow.png", 255, (300, 540, 360, 600))):
                mask = Image.new("L", (768, 768), 0)
                mask.paste(value, box)
                paths.append(os.path.join(tmp, name))
                Image.merge("RGB", (mask, mask, mask)).save(paths[-1])
            without = lit.layers(full, parts, paths[0], 1, 1, origin)[1]
            with_glow = lit.layers(full, parts, paths[0], 1, 1, origin, paths[1])[1]
        self.assertIsNone(without.getchannel("A").getbbox())
        self.assertIsNotNone(with_glow.getchannel("A").getbbox())


class SaveLitTest(unittest.TestCase):
    """render_buildings.save_lit（動く部品を front に重ねる）を、Blender を流さずに確かめる。"""

    def run_save(self, light_at):
        import render_buildings as rb
        moved_at = (10, 10)

        def cell(path, size):
            img = Image.new("RGB", (size, size), (90, 90, 90))
            if path.endswith("_p1_raw.png"):
                img.putpixel(moved_at, (200, 90, 90))   # コマ 1 で動く画素
            return img

        def lit_cells(model, work, names, blender, level=None):
            got = {}
            for n in names:
                over = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
                over.putpixel(light_at, (87, 101, 111, 100))
                back = cell(n + "_raw.png", 256).convert("RGBA")
                got[n] = (back, over)
            return got

        with tempfile.TemporaryDirectory() as d, mock.patch.object(rb.render, "lit_cells", lit_cells), mock.patch.object(rb.post, "cell", cell):
            out = os.path.join(d, "a.png")
            rb.save_lit("a.py", d, out, 2, None)
            with Image.open(out) as img:
                return img.convert("RGBA")

    def test_rows_are_back_then_front_phases(self):
        sheet = self.run_save((20, 20))
        self.assertEqual(sheet.size, (512, 768))
        self.assertEqual(sheet.getpixel((10, 10)), (90, 90, 90, 255))           # back はコマ 0
        self.assertEqual(sheet.getpixel((10, 256 + 10))[3], 0)                  # front のコマ 0 は灯りだけ
        self.assertEqual(sheet.getpixel((10, 512 + 10)), (200, 90, 90, 255))    # コマ 1 は動いた画素を重ねる
        for y in (256, 512):
            self.assertEqual(sheet.getpixel((256 + 20, y + 20))[3], 100)        # 灯りはどのコマにも、冬の列にもある

    def test_light_on_moving_part_stops(self):
        with self.assertRaises(SystemExit):
            self.run_save((10, 10))


if __name__ == "__main__":
    unittest.main()
