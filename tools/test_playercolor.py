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

    def test_top_line_picks_the_bright_edge_pixels_over_painted_ones(self):
        """壁の上の 1 画素の線: 上が透明・下が塗る所の明るい画素は、マスクの内外を問わず拾う。暗い画素と面の中は拾わない（#1709）。"""
        rgb = np.full((4, 6, 3), CLEAR, np.uint8)
        rgb[1:, :] = (110, 110, 110)
        rgb[1, :3] = (190, 190, 190)
        rgb[1, 3] = CLEAR                # 透明は、下が塗る所でも拾わない
        rgb[1, 4] = (190, 190, 190)      # 下が塗らない所の明るい画素は拾わない
        mask = np.zeros((4, 6), bool)
        mask[2:, :] = True
        mask[2, 4] = False
        mask[1, 0] = True
        found = playercolor.top_line(rgb, mask, 165, np.s_[0:4, 0:6])
        self.assertEqual(np.argwhere(found).tolist(), [[1, 0], [1, 1], [1, 2]])

    def test_deck_cuts_follow_kind_and_look(self):
        self.assertEqual(playercolor.deck_cuts("elevated", "rural"), playercolor.deck_cuts("elevated"))
        self.assertNotEqual(playercolor.deck_cuts("elevated", "slab"), playercolor.deck_cuts("elevated"))
        for kind in ("road_bridge", "canal_bridge", "canal_elevated", "track", "monorail"):
            self.assertIsNone(playercolor.deck_cuts(kind), kind)

    def test_committed_decks_have_company_color_only_on_the_listed_kinds(self):
        """高架と鉄道の橋の 11 枚は色1 の 4 段を持ち、道路の橋・運河は持たない。ずれた色は残らない（#1709）。"""
        company = np.array([playercolor.PC1[s] for s in playercolor.DECK_STEPS], np.uint8)
        painted = ["rail/pak256_rail_elev", "rail/pak256_rail_bridge", "rail/pak256_rail_fast_elev", "rail/pak256_rail_fast_bridge",
                   "narrow/pak256_narrow_rail_elev", "narrow/pak256_narrow_rail_bridge", "wide/pak256_wide_rail_elev",
                   "wide/pak256_wide_rail_bridge", "road/pak256_road_elev", "monorail/pak256_monorail_track_elev",
                   "monorail/pak256_monorail_track_bridge"]
        plain = ["road/pak256_road_bridge", "road/pak256_road_bridge_stone", "road/pak256_road_bridge_concrete_girder",
                 "road/pak256_road_bridge_timber", "canal/pak256_canal_bridge", "canal/pak256_canal_elev"]
        for name in painted + plain:
            path = os.path.join(ROOT, "infra", *name.split("/"), name.split("/")[1] + ".png")
            with Image.open(path) as image:
                rgb = np.asarray(image.convert("RGB"))
            found = int((rgb[:, :, None, :] == company).all(axis=3).any(axis=2).sum())
            if name in plain:
                self.assertEqual(found, 0, name)
                continue
            self.assertGreater(found, 20000, name)
            for s in playercolor.DECK_STEPS:  # AMI の後処理で 1 ずれた色が、アイコンとカーソルを含めて残っていない
                self.assertFalse((rgb == np.array(playercolor.PC1[s], np.uint8) + 1).all(axis=2).any(), name)

    def test_keep_value_protects_small_lights(self):
        # 前照灯のように会社の色の面の中にある小さな物（マスクの値 KEEP）が 1 点でも映る画素は、過半が色でも塗らない（#820）
        mask = playercolor.Mask()
        mask.im = Image.new("L", (2 * SS, SS), 4)   # 全面が色1 の段 3
        mask.im.putpixel((SS, 0), playercolor.KEEP)
        out = mask.apply(Image.new("RGB", (2, 1), (10, 20, 30)), SS, CLEAR)
        self.assertEqual([out.getpixel((x, 0)) for x in range(2)], [playercolor.PC1[3], (10, 20, 30)])


if __name__ == "__main__":
    unittest.main()
