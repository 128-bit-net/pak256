"""tools/playercolor.py の段の境・面の重なり・過半の決まりと、部品への塗り（tint）。MIT License。"""
import inspect
import os
import tempfile
import unittest

import numpy as np
from PIL import Image

import ami_way
import playercolor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SS = 3
CLEAR = (231, 255, 255)


def square(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


class PlayerColorTest(unittest.TestCase):
    def test_step_boundaries(self):
        self.assertEqual([playercolor.step(k) for k in (1.06, 1.05, 0.95, 0.94, 0.8, 0.79)], [6, 5, 5, 4, 4, 3])

    def test_majority_and_occlusion(self):
        mask = playercolor.Mask()
        size = (4 * SS, SS)
        mask.polygon(size, square(0, 0, 3 * SS - 1, SS - 1), 1.0)  # 左の 3 画素
        mask.polygon(size, square(SS, 0, 2 * SS - 1, SS - 1))  # 普通の面が 2 画素目を隠す
        mask.polygon(size, square(3 * SS, 0, 3 * SS + 1, 1), 1.0)  # 4 画素目は 9 点中 4 点（過半でない）
        out = mask.apply(Image.new("RGB", (4, 1), (10, 20, 30)), SS, CLEAR)
        band = playercolor.PC1[5]
        self.assertEqual([out.getpixel((x, 0)) for x in range(4)], [band, (10, 20, 30), band, (10, 20, 30)])

    def test_keep_blend_mixes_by_the_kept_fraction(self):
        """守る面（KEEP_BLEND。舷窓・錨の穴）は、守る割合だけ暗い色を混ぜる。1 つでも映れば残す KEEP（255）とは別。"""
        mask = playercolor.Mask()
        mask.im = Image.new("L", (3 * SS, SS), 0)
        for y in range(SS):
            for x in range(SS):
                mask.im.putpixel((x, y), 5 + 1)                       # 色1 の段 5 だけ
                mask.im.putpixel((SS + x, y), 5 + 1 if x < 2 else playercolor.KEEP_BLEND)  # 3 分の 1 が守る面
                mask.im.putpixel((2 * SS + x, y), 5 + 1 if x else playercolor.KEEP)         # 1 つでも KEEP が映る
        out = mask.apply(Image.new("RGB", (3, 1), (10, 20, 30)), SS, CLEAR)
        band, dark = playercolor.PC1[5], playercolor.KEEP_COLOR
        self.assertEqual(out.getpixel((0, 0)), band)
        self.assertEqual(out.getpixel((1, 0)), tuple(round(a * 2 / 3 + b / 3) for a, b in zip(band, dark)))
        self.assertEqual(out.getpixel((2, 0)), (10, 20, 30))

    def test_color2_values_use_the_second_palette(self):
        mask = playercolor.Mask()
        mask.im = Image.new("L", (2 * SS, SS), 0)
        for y in range(SS):
            for x in range(SS):
                mask.im.putpixel((x, y), 3 + 1)        # 色1 の段 3
                mask.im.putpixel((SS + x, y), 8 + 6 + 1)  # 色2 の段 6
        out = mask.apply(Image.new("RGB", (2, 1), (10, 20, 30)), SS, CLEAR)
        self.assertEqual([out.getpixel((x, 0)) for x in range(2)], [playercolor.PC1[3], playercolor.PC2[6]])
        self.assertEqual(playercolor.PC2[0], (0x7B, 0x58, 0x03))
        self.assertEqual(playercolor.PALETTE[7], playercolor.PC1[7])  # 値 8 = 色1 の最後、9 = 色2 の最初、16 = 色2 の最後
        self.assertEqual((playercolor.PALETTE[8], playercolor.PALETTE[15]), (playercolor.PC2[0], playercolor.PC2[7]))

    def test_clear_pixels_stay_clear(self):
        mask = playercolor.Mask()
        mask.polygon((SS, SS), square(0, 0, SS - 1, SS - 1), 1.0)
        self.assertEqual(mask.apply(Image.new("RGB", (1, 1), CLEAR), SS, CLEAR).getpixel((0, 0)), CLEAR)

    def test_tint_picks_the_step_by_brightness_inside_the_mask_only(self):
        """元の明るさの境（101・126）で段 1〜3 を分け、マスクの外と透明の色は変えない（#1708）。"""
        greys = [(100, 100, 100), (101, 101, 101), (125, 125, 125), (126, 126, 126), (60, 60, 60), CLEAR]
        rgb = np.array([greys], np.uint8)
        mask = np.array([[True, True, True, True, False, True]])
        out = [tuple(int(v) for v in c) for c in playercolor.tint(rgb, mask)[0]]
        p = playercolor.PC1
        self.assertEqual(out, [p[1], p[2], p[2], p[3], (60, 60, 60), CLEAR])

    def test_committed_catenaries_have_company_color_but_not_on_the_cursor_plate(self):
        """架線柱 4 種のシートの柱と腕は色1 で、カーソル（升 0.1）の速さの札の上には塗らない（#1708）。"""
        company = np.array([playercolor.PC1[s] for s in playercolor.TINT_STEPS], np.uint8)
        for kind in ("rail", "narrow", "wide", "tram"):
            path = os.path.join(ROOT, "infra", kind, f"pak256_{kind}_catenary", f"pak256_{kind}_catenary.png")
            with Image.open(path) as image:
                rgb = np.asarray(image.convert("RGB"))
            tinted = (rgb[:, :, None, :] == company).all(axis=3).any(axis=2)
            self.assertGreater(int(tinted.sum()), 1000, kind)
            cell = 512  # カーソルの升は 0 行 1 列
            self.assertGreater(int(tinted[0:cell, cell:2 * cell].sum()), 100, kind)  # 腕が灰に戻ると約 60
            self.assertEqual(int(tinted[156:184, cell + 229:cell + 283].sum()), 0, kind)
            for s in playercolor.TINT_STEPS:  # AMI の後処理で 1 ずれた色が残っていない
                self.assertFalse((rgb == np.array(playercolor.PC1[s], np.uint8) + 1).all(axis=2).any(), kind)

    def test_finish_cursor_restores_only_the_cursor_cell_and_runs_after_the_icons(self):
        """カーソルの升だけ、1 ずれた会社の色を戻す。塗りはカーソルを描く前、戻しは後（#1708）。"""
        company = playercolor.PC1[2]
        shifted = tuple(v + 1 for v in company)
        with tempfile.TemporaryDirectory() as tmp:
            sheet, dat = os.path.join(tmp, "x.png"), os.path.join(tmp, "x.dat")
            image = Image.new("RGB", (1024, 512), CLEAR)
            image.putpixel((10, 10), shifted)   # 升 0.0
            image.putpixel((522, 10), shifted)  # 升 0.1（カーソル）
            image.save(sheet)
            with open(dat, "w", encoding="utf-8") as f:
                f.write("cursor=x.0.1,-128,-64\n")
            ami_way.finish_cursor(sheet, dat)
            with Image.open(sheet) as out:
                self.assertEqual((out.getpixel((10, 10)), out.getpixel((522, 10))), (shifted, company))
        source = inspect.getsource(ami_way.render)
        self.assertLess(source.index("tint_sheet("), source.index("icons(stage)"))
        self.assertLess(source.index("icons(stage)"), source.index("finish_cursor("))

    def test_keep_value_protects_small_lights(self):
        # 前照灯のように会社の色の面の中にある小さな物（マスクの値 KEEP）が 1 点でも映る画素は、過半が色でも塗らない（#820）
        mask = playercolor.Mask()
        mask.im = Image.new("L", (2 * SS, SS), 4)   # 全面が色1 の段 3
        mask.im.putpixel((SS, 0), playercolor.KEEP)
        out = mask.apply(Image.new("RGB", (2, 1), (10, 20, 30)), SS, CLEAR)
        self.assertEqual([out.getpixel((x, 0)) for x in range(2)], [playercolor.PC1[3], (10, 20, 30)])


if __name__ == "__main__":
    unittest.main()
