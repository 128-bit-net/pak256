"""灰色の面の段をそろえた絵の検査（#949・#901）。空港の建物は tools/test_air.py が見る。MIT License。"""
import os
import sys
import unittest

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from greys import level_greys  # noqa: E402

# 段をそろえて描く絵（objects/ からの道）。値は (差の上限, R−G の上限)（描くスクリプトが level_greys に渡す値。理由はそこに書く）
ART = {name: (16, 5) for name in (
    "city/town_buildings/row_house", "city/town_buildings/store", "city/town_buildings/shop",
    "city/town_buildings/townhall", "city/town_buildings/apartment", "city/town_buildings/house_small",
    "city/town_buildings/factory",
    "city/headquarters/hq_1", "city/headquarters/hq_2", "city/headquarters/hq_3",
    "station/ports/pier", "station/ports/canal_wharf", "station/ports/large_berth", "station/ports/large_jetty",
    "station/rail_stops/train_station", "station/rail_stops/train_station_elev",
    "station/rail_stops/freight_station", "station/rail_stops/freight_station_elev",
    "station/narrow_stops/narrow_train_station", "station/narrow_stops/narrow_freight_station",
    "station/wide_stops/wide_train_station", "station/wide_stops/wide_freight_station",
    "station/monorail_stops/monorail_station", "station/monorail_stops/monorail_station_elev",
    "industry/wood_chain/furniture_factory", "industry/coal_chain/coal_mine", "industry/coal_chain/coal_power_plant",
    "ground/temperate/basement",
)}
ART.update({"city/town_buildings/townhall": (12, 5), "industry/coal_chain/coal_mine": (12, 5),
            "city/headquarters/hq_1": (18, 7), "city/headquarters/hq_2": (18, 7), "city/headquarters/hq_3": (18, 7),
            "station/ports/quay": (12, 5), "station/ports/pier": (4, 5), "station/ports/canal_wharf": (4, 5)})

# 赤紫に寄る灰色の画素の割合（下の pink_ratio）の上限（%）。1% を超えて残るのは、色が赤みで正しい画素だけ（理由は右）
LIMIT = 1.0
ALLOW = {
    "station/ports/pier": 21.0,           # 杭と桁の暗い木の茶色
    "station/ports/canal_wharf": 15.0,    # 板の側面の暗い木の茶色
    "city/town_buildings/store": 5.0,     # れんがの壁に接する縦どい・窓の縁の混色
    "city/town_buildings/factory": 2.0,   # れんがに接する縦どい・屋根の縁・ひさしの混色
    "city/town_buildings/house_small": 1.5,  # 瓦の軒先・煙突と白い縁の混色
    "industry/coal_chain/coal_mine": 2.0,    # 赤い鉄骨の櫓・コンベヤーと背景の灰色の混色
}


def pink_ratio(img):
    """灰色の画素（RGB の差が 14 以下・最大が 64 以上）のうち、8 段に落とすと赤が緑より上で青が緑以上の割合（%）。#949 の測り方。"""
    grey = pink = 0
    for n, (r, g, b) in img.convert("RGB").getcolors(1 << 24):
        if max(r, g, b) - min(r, g, b) <= 14 and max(r, g, b) >= 64:
            grey += n
            pink += n * (r >> 3 > g >> 3 and b >> 3 >= g >> 3)
    return 100 * pink / grey if grey else 0.0


class GreyArtTest(unittest.TestCase):
    def test_no_step_mismatch_left(self):
        """描いた絵に、後処理をかけると変わる画素が残っていない（描き直しでかけ忘れていない）。"""
        for name, (spread, rg) in ART.items():
            with self.subTest(name), Image.open(os.path.join(ROOT, "objects", *name.split("/")) + ".png") as im:
                im.load()
                self.assertTrue(level_greys(im.copy(), spread, rg).tobytes() == im.tobytes(), name)

    def test_pink_ratio(self):
        """赤紫に寄る灰色の画素の割合が、上限より少ない。"""
        for name in ART:
            with self.subTest(name), Image.open(os.path.join(ROOT, "objects", *name.split("/")) + ".png") as im:
                self.assertLess(pink_ratio(im), ALLOW.get(name, LIMIT), name)

    def test_spread_and_alpha(self):
        """差の上限を超える色は変えず、RGBA の透明度は保つ。"""
        img = Image.new("RGBA", (2, 1))
        img.putpixel((0, 0), (162, 159, 146, 128))
        img.putpixel((1, 0), (162, 159, 146, 0))
        self.assertEqual(level_greys(img.copy(), 12).tobytes(), img.tobytes())
        out = level_greys(img.copy())
        self.assertEqual([out.getpixel((x, 0)) for x in (0, 1)], [(162, 160, 152, 128), (162, 160, 152, 0)])


if __name__ == "__main__":
    unittest.main()
