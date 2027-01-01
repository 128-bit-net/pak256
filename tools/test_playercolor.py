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


def packed(rgb):
    """色（最後の軸が R・G・B の 0〜255）を 1 つの整数にした配列。大きなシートは、色ごとに 3 つの値を比べるとこれの何倍も掛かる（#1762）。"""
    r, g, b = np.moveaxis(np.asarray(rgb, np.uint8), -1, 0)
    return r.astype(np.uint32) << 16 | g.astype(np.uint32) << 8 | b


def company_colors(steps):
    """(色1 の段 steps の色, AMI の後処理で 1 ずれた色)。どちらも packed の値。"""
    colors = np.array([playercolor.PC1[s] for s in steps], np.uint8)
    return packed(colors), packed(colors + 1)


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
        company, shifted = company_colors(playercolor.TINT_STEPS)
        for kind in ("rail", "narrow", "wide", "tram"):
            path = os.path.join(ROOT, "infra", kind, f"pak256_{kind}_catenary", f"pak256_{kind}_catenary.png")
            with Image.open(path) as image:
                colors = packed(image.convert("RGB"))
            tinted = np.isin(colors, company)
            self.assertGreater(int(tinted.sum()), 1000, kind)
            cell = 512  # カーソルの升は 0 行 1 列
            self.assertGreater(int(tinted[0:cell, cell:2 * cell].sum()), 100, kind)  # 腕が灰に戻ると約 60
            self.assertEqual(int(tinted[156:184, cell + 229:cell + 283].sum()), 0, kind)
            self.assertFalse(np.isin(colors, shifted).any(), kind)  # AMI の後処理で 1 ずれた色が残っていない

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

    def deck(self, size=64):
        """見本の升: 上の面 1 行・壁 12 行・床の縁 3 行が、横いっぱいにある絵とマスク。"""
        rgb, mask = np.full((size, size, 3), CLEAR, np.uint8), np.zeros((size, size, 3), np.uint8)
        mask[:] = CLEAR
        for rows, part, value in ((slice(10, 11), "top", 190), (slice(11, 23), "wall", 80), (slice(23, 26), "edge", 80)):
            rgb[rows], mask[rows] = value, playercolor.DECK_PARTS[part]
        return rgb, mask

    def test_deck_line_is_thin_on_the_wall_rim(self):
        """コンクリート: 壁の上の縁の LINE_WIDTH 画素だけが会社の色。線の下に残った上の面は横の面の色にし、ほかは変えない（#1748）。"""
        rgb, mask = self.deck()
        end = 10 + playercolor.LINE_WIDTH
        rgb[end, ::2], mask[end, ::2] = 190, playercolor.DECK_PARTS["top"]   # 線の下に、上の面が 1 列おきに残る
        out = playercolor.paint_deck(rgb, mask, "line")
        self.assertTrue((out[10:end] == playercolor.PC1[playercolor.LINE_STEP]).all())
        self.assertTrue((out[end:26] == 80).all())
        self.assertTrue((out[26:] == CLEAR).all() and (out[:10] == CLEAR).all())

    def test_deck_line_skips_a_wall_cut_by_another_part(self):
        """物に隠れて切れた壁の続きには、線を引かない（#1748）。"""
        rgb, mask = self.deck()
        mask[14:17] = 0
        out = playercolor.paint_deck(rgb, mask, "line")
        self.assertTrue((out[17] == 80).all())

    def test_deck_line_skips_dark_cover_and_short_scraps(self):
        """暗い物の下に出た壁の続きと、4 列に満たない切れ端には、線を引かない。線は段 2 の 2 画素（#1748）。"""
        self.assertEqual((playercolor.LINE_STEP, playercolor.LINE_WIDTH), (2, 2))
        rgb, mask = self.deck()
        mask[10:18] = 0
        rgb[10:18] = 190
        mask[10, 20:40], mask[11:14, 20:40] = playercolor.DECK_PARTS["top"], playercolor.DECK_PARTS["wall"]
        rgb[15:18, 20:40] = 40   # 上の壁との間に暗い物
        out = playercolor.paint_deck(rgb, mask, "line")
        self.assertTrue((out[18:20, 20:40] == 80).all())
        self.assertTrue((out[10:12, 20:40] == playercolor.PC1[2]).all())
        rgb, mask = self.deck()
        mask[:, 3:] = 0
        self.assertTrue((playercolor.paint_deck(rgb, mask, "line")[:, :3] == rgb[:, :3]).all())

    def test_deck_relief_shades_rim_ribs_and_flange(self):
        """鋼の橋: 上の縁が明るく、面の上と下に影、縦の補剛材は偶数の列、床の縁は面と違う段。日の当たる面は 1 段明るい（#1748）。"""
        r = playercolor.RELIEF
        for value, web in ((80, r["web"][1]), (120, r["web"][0])):
            rgb, mask = self.deck(512)
            rgb[11:23] = value
            lit = value == 120
            rgb[11:23, 101::16] = value * (0.7 if lit else 1.3)
            out = playercolor.paint_deck(rgb, mask, 95)
            steps = [playercolor.PC1.index(tuple(int(v) for v in out[y, 40])) for y in range(10, 26)]
            self.assertEqual(steps[:4], [*r["rim"], web + r["under"], web + r["under"]])
            self.assertEqual((steps[6], steps[11:13], steps[13]), (web, [r["foot"]] * 2, web + r["flange"]))
            columns = np.nonzero((out[16] == playercolor.PC1[web + r["rib"]]).all(axis=1))[0]
            self.assertEqual((len(columns) > 20, set((columns % 2).tolist())), (True, {0}))

    def test_deck_style_follows_kind_and_look(self):
        self.assertEqual(playercolor.deck_style("elevated", "rural"), "line")
        self.assertNotEqual(playercolor.deck_style("bridge", "slab"), playercolor.deck_style("bridge"))
        for kind in ("road_bridge", "canal_bridge", "canal_elevated", "track", "monorail"):
            self.assertIsNone(playercolor.deck_style(kind), kind)

    def test_committed_decks_have_company_color_only_on_the_listed_kinds(self):
        """高架と鉄道の橋の 11 枚は色1 を持ち、道路の橋・運河は持たない。コンクリートは線だけなので、鋼の橋より少ない。ずれた色は残らない（#1709・#1748）。"""
        company, shifted = company_colors(playercolor.DECK_STEPS)
        steel = ["rail/pak256_rail_bridge", "rail/pak256_rail_fast_bridge", "narrow/pak256_narrow_rail_bridge", "wide/pak256_wide_rail_bridge"]
        lined = ["rail/pak256_rail_elev", "rail/pak256_rail_fast_elev", "narrow/pak256_narrow_rail_elev", "wide/pak256_wide_rail_elev",
                 "road/pak256_road_elev", "monorail/pak256_monorail_track_elev", "monorail/pak256_monorail_track_bridge"]
        plain = ["road/pak256_road_bridge", "road/pak256_road_bridge_stone", "road/pak256_road_bridge_concrete_girder",
                 "road/pak256_road_bridge_timber", "road/pak256_road_bridge_concrete_open_arch",
                 "road/pak256_road_bridge_rubble", "canal/pak256_canal_bridge", "canal/pak256_canal_elev"]
        for name in steel + lined + plain:
            path = os.path.join(ROOT, "infra", *name.split("/"), name.split("/")[1] + ".png")
            with Image.open(path) as image:
                colors = packed(image.convert("RGB"))
            found = int(np.isin(colors, company).sum())
            if name in plain:
                self.assertEqual(found, 0, name)
                continue
            self.assertGreater(found, 20000 if name in steel else 1000, name)
            if name in lined:  # 面まで塗ると 2 割ほどになる
                self.assertLess(found / int((colors != packed(CLEAR)).sum()), 0.12, name)
            self.assertFalse(np.isin(colors, shifted).any(), name)  # AMI の後処理で 1 ずれた色が、アイコンとカーソルを含めて残っていない

    def test_keep_value_protects_small_lights(self):
        # 前照灯のように会社の色の面の中にある小さな物（マスクの値 KEEP）が 1 点でも映る画素は、過半が色でも塗らない（#820）
        mask = playercolor.Mask()
        mask.im = Image.new("L", (2 * SS, SS), 4)   # 全面が色1 の段 3
        mask.im.putpixel((SS, 0), playercolor.KEEP)
        out = mask.apply(Image.new("RGB", (2, 1), (10, 20, 30)), SS, CLEAR)
        self.assertEqual([out.getpixel((x, 0)) for x in range(2)], [playercolor.PC1[3], (10, 20, 30)])


if __name__ == "__main__":
    unittest.main()
