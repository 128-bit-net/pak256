"""線路・道路の高架・橋・坑口の絵に、灰色のまだら（#953）が無いことの検査（加工そのものの検査は test_greys.py）。MIT License。

本体は色を 8 段きざみに落とす。灰色の赤が緑より 1 段上に出る画素が散ると、まだらに見える（test_monorail_art.py と同じ）。
この絵には、段をそろえない床の線路・路面も入る（そろえるのは部品だけ。ami_way.level_sheet のマスク）。部品の灰色は赤と緑が同じ値なので、
赤と緑の差が 1 以下の灰色だけを数える。まくらぎと砕石の茶色寄りの灰色は、差が大きいので数えない。
道路の床の舗装（#988 から赤・緑・青が同じ暗い灰色）も、まだらになる画素ではないので分母に入れない（入れると部品のまだらが薄まる）。
舗装そのもののまだらは test_way_surface.py が見る。
"""
import os
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_way  # noqa: E402
from ami_way_hooks import RED_AT_NIGHT  # noqa: E402
from test_monorail_art import CLEAR, GREY_RANGE, LIMIT, ROOT  # noqa: E402

SHEETS = [f"infra/{folder}/pak256_{way}_{part}/pak256_{way}_{part}.png"
          for folder, way in (("rail", "rail"), ("narrow", "narrow_rail"), ("wide", "wide_rail"), ("road", "road")) for part in ("elev", "bridge", "tunnel")]
SHEETS += [f"infra/canal/{name}/{name}.png" for name in ("pak256_canal_elev", "pak256_canal_bridge")]


def reddish(colors):
    """(赤が緑より上の段にある中立な灰色の画素の数, 中立な灰色の画素の数)。colors は (画素の数, 色) の並び"""
    bad = total = 0
    for count, (r, g, b) in colors:
        if (r, g, b) == CLEAR or max(r, g, b) - min(r, g, b) > GREY_RANGE or abs(r - g) > 1:
            continue
        if r == g == b and r >> 3 < RED_AT_NIGHT:
            continue
        total += count
        if r >> 3 > g >> 3:
            bad += count
    return bad, total


def colors_of(sheet):
    with Image.open(os.path.join(ROOT, sheet)) as image:
        rgb = image.convert("RGB")
    return rgb.getcolors(rgb.width * rgb.height)


class DeckArtTest(unittest.TestCase):
    def test_grey_is_not_mottled(self):
        for sheet in SHEETS:
            with self.subTest(sheet):
                bad, total = reddish(colors_of(sheet))
                self.assertGreater(total, 10000, "灰色の画素が少なすぎる（読む絵が違う）")
                self.assertLess(bad / total, LIMIT, f"赤が緑より 1 段上の灰色が {bad}/{total}")

    def test_check_finds_mottle(self):
        """そろえる前の絵のように、部品の灰色の半分で赤を 1 だけ上げ、緑を段の上の端に置くと、割合に出る"""
        for sheet in SHEETS:
            with self.subTest(sheet):
                broken = []
                for count, (r, g, b) in colors_of(sheet):
                    if r == g > b:
                        g = r = g | 7
                        broken += [(count // 2, (r + 1, g, b)), (count - count // 2, (r, g, b))]
                    else:
                        broken.append((count, (r, g, b)))
                bad, total = reddish(broken)
                self.assertGreater(bad / total, 10 * LIMIT)


TUNNELS = [f"infra/{folder}/pak256_{name}_tunnel/pak256_{name}_tunnel.png"
           for folder, name in (("rail", "rail"), ("narrow", "narrow_rail"), ("wide", "wide_rail"), ("road", "road"), ("monorail", "monorail_track"))]
CELL = 512  # 坑口のシートの 1 マス。0 行目の 2〜5 列目が、夏の 1 マスの口の奥の絵（backimage[n・s・e・w][0]）


def soil_fraction(image, column, grass=False):
    """マスの中の透明でない画素のうち、土の色（赤が青より 28 以上高い明るさ中くらいの茶色）の割合。grass なら、黄緑の草の色（#1615。緑も青より
    28 以上高く、赤が緑より 24 を超えて低くない）も数える"""
    cell = image.crop((column * CELL, 0, (column + 1) * CELL, CELL)).convert("RGB")
    colors = [(count, color) for count, color in cell.getcolors(CELL * CELL) if color != CLEAR]
    soil = sum(count for count, (r, g, b) in colors if r - b >= 28 and 90 <= r <= 200 and r >= g > b or grass and g - b >= 28 and g - r <= 24 and 80 <= g <= 180)
    return soil / sum(count for count, _ in colors)


class TunnelSoilTest(unittest.TestCase):
    def test_summer_roof_is_soil_or_concrete(self):
        """坑口の上の面は、草地（way.json の mound が grass）なら草と土（#1027・#1615）、コンクリートの覆いなら土の色はほぼ無い（#1615。線路・広軌の正面の石積みの壁の黄土色が、0.09 ほど数えられる）。"""
        specs = ami_way.specs()
        for sheet in TUNNELS:
            cover = ami_way.load_spec(specs[os.path.splitext(os.path.basename(sheet))[0]])["mound"]
            with Image.open(os.path.join(ROOT, sheet)) as image:
                for column in range(2, 6):
                    with self.subTest(sheet=sheet, column=column):
                        check = self.assertGreater if cover == "grass" else self.assertLess
                        check(soil_fraction(image, column, cover == "grass"), 0.3 if cover == "grass" else 0.15)
                        if cover == "grass":  # 茶色の土に戻っていない（黄緑の草。#1615）
                            self.assertGreater(soil_fraction(image, column, True) - soil_fraction(image, column), 0.3)

    def test_look_is_a_tool_file(self):
        """坑口の見た目の部品が変わったら描き直す。"""
        self.assertIn("ami_way_portal_look.py", ami_way.TOOL_FILES)


# 橋の平地側の坂（backramp・backramp2）の下に鋼の桁が出ないこと（#1416: 躯体に鋼の色の帯がにじみ、道路の橋は下の縁が 2px 折れていた）
RAMP_BRIDGES = [f"infra/{folder}/pak256_{way}_bridge/pak256_{way}_bridge.png"
                for folder, way in (("rail", "rail"), ("narrow", "narrow_rail"), ("wide", "wide_rail"), ("road", "road"))]
RAMP_CELLS = [(row, col) for row in (1, 9) for col in (0, 1, 5, 6)]  # 行 1 は夏、9 は雪。列 0・1 と 5・6 は 1 段と 2 段の、壁が手前に見える向き
BEND_PX = 1.0  # 直した後は 0.81 以下、直す前の道路の橋は 1.4 以上（線路の橋は直す前も 0.81 以下で、下の色の検査が守る）
GIRDER_DEPTH = 20  # 下の端からこの px までの、鋼の色（青・緑）の画素を数える
GIRDER_PIXELS = 250  # 夏の 1 段の坂（行 1 の列 0・1）で、直した後は 188 以下、直す前は 312 以上


def bottom_bend(sheet_image, row, col):
    """マスの絵の、列ごとの一番下の画素を、一番下の角の左右で直線に当てたときの、ずれの最大（px）"""
    pixels = np.asarray(sheet_image.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL)).convert("RGB"))
    opaque = (pixels != CLEAR).any(axis=2)
    xs = np.flatnonzero(opaque.any(axis=0))
    ys = CELL - 1 - np.argmax(opaque[::-1, xs], axis=0)
    corner = int(np.argmax(ys))
    worst = 0.0
    for part in (slice(3, corner - 3), slice(corner + 3, len(xs) - 3)):
        if len(xs[part]) > 20:
            line = np.polyfit(xs[part], ys[part], 1)
            worst = max(worst, float(np.abs(ys[part] - np.polyval(line, xs[part])).max()))
    return worst


def steel_near_bottom(sheet_image, row, col):
    """マスの絵の、列ごとの一番下の画素から GIRDER_DEPTH px 以内にある、鋼の色の画素の数"""
    pixels = np.asarray(sheet_image.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL)).convert("RGB")).astype(int)
    opaque = (pixels != CLEAR).any(axis=2)
    steel = opaque & (pixels[..., 2] - pixels[..., 0] > 8) & (pixels[..., 1] - pixels[..., 0] > 4)
    bottom = CELL - 1 - np.argmax(opaque[::-1], axis=0)
    depth = bottom - np.arange(CELL)[:, None]
    return int((steel & opaque.any(axis=0) & (depth >= 0) & (depth < GIRDER_DEPTH)).sum())


class BridgeRampEdgeTest(unittest.TestCase):
    def test_no_girder_colour_along_the_foot_of_ramps(self):
        for sheet in RAMP_BRIDGES:
            with Image.open(os.path.join(ROOT, sheet)) as image:
                for col in (0, 1):
                    with self.subTest(sheet=sheet, col=col):
                        self.assertLess(steel_near_bottom(image, 1, col), GIRDER_PIXELS)

    def test_bottom_edge_of_ramps_is_straight(self):
        for sheet in RAMP_BRIDGES:
            with Image.open(os.path.join(ROOT, sheet)) as image:
                for row, col in RAMP_CELLS:
                    with self.subTest(sheet=sheet, cell=(row, col)):
                        self.assertLess(bottom_bend(image, row, col), BEND_PX)

    def test_check_finds_a_bend(self):
        with Image.open(os.path.join(ROOT, RAMP_BRIDGES[0])) as image:
            broken = image.convert("RGB")
        broken.paste((128, 128, 128), (CELL // 2 + 60, CELL + 250, CELL // 2 + 80, CELL + 320))  # 1 行 0 列の壁の下に出っ張りを足す
        self.assertGreater(bottom_bend(broken, 1, 0), BEND_PX)


if __name__ == "__main__":
    unittest.main()
