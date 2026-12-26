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


def soil_fraction(image, column):
    """マスの中の透明でない画素のうち、土の色（赤が青より 28 以上高い明るさ中くらいの茶色）の割合"""
    cell = image.crop((column * CELL, 0, (column + 1) * CELL, CELL)).convert("RGB")
    colors = [(count, color) for count, color in cell.getcolors(CELL * CELL) if color != CLEAR]
    soil = sum(count for count, (r, g, b) in colors if r - b >= 28 and 90 <= r <= 200 and r >= g > b)
    return soil / sum(count for count, _ in colors)


class TunnelSoilTest(unittest.TestCase):
    def test_summer_roof_has_soil(self):
        """坑口の上の面の土（#1027）。コンクリートの屋根のままだと、割合は 0.01 未満。"""
        for sheet in TUNNELS:
            with Image.open(os.path.join(ROOT, sheet)) as image:
                for column in range(2, 6):
                    with self.subTest(sheet=sheet, column=column):
                        self.assertGreater(soil_fraction(image, column), 0.3)

    def test_look_is_a_tool_file(self):
        """坑口の見た目の部品が変わったら描き直す。"""
        self.assertIn("ami_way_portal_look.py", ami_way.TOOL_FILES)


if __name__ == "__main__":
    unittest.main()
