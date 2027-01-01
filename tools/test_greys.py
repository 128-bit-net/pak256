"""灰色の面の段をそろえた絵の検査（#949・#901）。空港の建物は tools/test_air.py が見る。MIT License。"""
import glob
import importlib.util
import os
import re
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from greys import DEFAULT, EXCEPTIONS, GLOWING_GREYS, level_art, level_greys, level_steps  # noqa: E402

CLEAR = (231, 255, 255)

# 段をそろえて描く絵（objects/ からの道）。幅は tools/greys.py の表
ART = (
    "city/town_buildings/townhall", "city/town_buildings/townhall_2", "city/town_buildings/townhall_3", "city/town_buildings/factory",
    "station/ports/pier", "station/ports/quay", "station/ports/canal_wharf", "station/ports/large_berth", "station/ports/large_jetty",
    "station/ports/quay_plain", "station/ports/quay_moor", "station/ports/quay_crane", "station/ports/large_berth_busy",
    "station/ports/quay_brick", "station/ports/canal_wharf_brick",
    "station/rail_stops/train_station", "station/rail_stops/train_station_elev",
    "station/rail_stops/freight_station", "station/rail_stops/freight_station_elev",
    *(f"station/{d}_stops/{p}train_station_{k}" for d, p in (("rail", ""), ("narrow", "narrow_"), ("wide", "wide_")) for k in ("open", "open_both", "wait", "wait_both", "open_wood", "open_both_wood", "wait_wood", "wait_both_wood")),
    *(f"station/{d}_stops/{p}train_station_{k}" for d, p in (("rail", ""), ("narrow", "narrow_")) for k in ("halt", "halt_plank")),
    "station/narrow_stops/narrow_train_station", "station/narrow_stops/narrow_freight_station",
    "station/wide_stops/wide_train_station", "station/wide_stops/wide_freight_station",
    *(f"station/{d}_stops/{p}{k}" for d, p in (("rail", ""), ("narrow", "narrow_"), ("wide", "wide_")) for k in ("train_station_wood", "train_station_both_wood", "train_station_terminus_wood", "freight_station_brick")),
    "station/monorail_stops/monorail_station", "station/monorail_stops/monorail_station_elev",
    "station/monorail_stops/monorail_freight_station",
    *(f"station/{g}_stops/{p}train_station_{k}" for g, p in (("rail", ""), ("narrow", "narrow_"), ("wide", "wide_")) for k in ("terminus", "both", "bridge", "bridge_side")),
    "ground/temperate/basement",
    "power/blender/masts", "power/blender/icon", "power/blender/portals", "power/blender/conduits",
)
# 夜の灯りを置いた絵（#938）。段は灯りを置く前にそろえる（render.lit_cells・産業の lit.render_seasons の level）。灯りの下の画素は昼の打ち消しで色を変えるので、
# 書いた絵にもう一度後処理をかける比べ方（ART の test_no_step_mismatch_left）は合わない。赤紫の割合だけを見る。
LIT_INDUSTRY = ("industry/wood_chain/furniture_factory", "industry/coal_chain/coal_mine", "industry/coal_chain/coal_power_plant",
                "industry/oil_chain/oil_field", "industry/oil_chain/refinery", "industry/oil_chain/gas_station_a", "industry/oil_chain/gas_station_b",
                "industry/steel_chain/iron_mine", "industry/steel_chain/steel_mill", "industry/steel_chain/builders_yard", "industry/steel_chain/builders_yard_b",
                "industry/wood_chain/furniture_store_b", "industry/food_chain/food_factory", "industry/food_chain/grain_farm",
                "industry/food_chain/food_store", "industry/food_chain/food_store_1900")
LIT_ART = ("station/ports/quay_busy",   # 床の光（#1288）の昼の打ち消しで下の色が変わる
           "station/station_houses/station_shelter",
           "city/town_buildings/office", "city/town_buildings/shop", "city/town_buildings/store", "city/town_buildings/apartment",
           "city/town_buildings/house_small", "city/town_buildings/row_house",
           "city/town_buildings/house_porch", "city/town_buildings/house_annex",
           "city/town_buildings/apartment_tile", "city/town_buildings/apartment_gable", "city/town_buildings/store_terrace",
           "city/town_buildings/store_round", "city/town_buildings/office_stone", "city/town_buildings/office_brick",
           "city/town_buildings/house_garage", "city/town_buildings/house_split_roof", "city/town_buildings/shop_roadside",
           "city/town_buildings/shop_convenience", "city/town_buildings/workshop_vault",
           "city/town_buildings/office_campanile", "city/town_buildings/office_slant",
           "city/headquarters/hq_1", "city/headquarters/hq_2", "city/headquarters/hq_3", "city/attraction/stadium",
           "station/station_houses/station_house_small", "station/station_houses/station_house_large",
           "station/station_stairs/monorail_station_stairs_beam", "station/station_stairs/monorail_station_stairs_deck", "station/station_stairs/station_stairs", "station/station_stairs/station_stairs_old", "station/station_stairs/station_stairs_elevator",
           "airport/terminal/air_terminal", "airport/terminal/air_terminal_wing", "airport/terminal/air_terminal_pier",
           "airport/terminal/air_terminal_end_left", "airport/terminal/air_terminal_end_right",
           "city/large_buildings/department_store_arcade", "city/large_buildings/office_tower_white",
           "city/large_buildings/department_store_rooftop", "city/large_buildings/office_tower_twin",
           "city/large_buildings/department_store_corner", "city/large_buildings/office_tower_curved",
           "city/town_blocks/row_shops", "city/town_blocks/corner_l",
           "city/town_towers/twin_towers", "city/town_towers/slab_flats",
           "power/power_source", "power/power_dest", "power/blender/substations") + LIT_INDUSTRY

# 赤紫に寄る灰色の画素の割合（下の pink_ratio）の上限（%）。1% を超えて残るのは、色が赤みで正しい画素だけ（理由は右）
LIMIT = 1.0
ALLOW = {
    "station/ports/pier": 21.0,           # 杭と桁の暗い木の茶色
    "station/ports/canal_wharf": 15.0,    # 板の側面の暗い木の茶色
    "station/ports/canal_wharf_brick": 15.0,   # 同じ板（#1725）
    "city/town_buildings/store": 7.5,     # れんがの壁に接する縦どい・窓の縁の混色と、夜の灯りの昼の打ち消し（back の値。front を重ねると約 5.3%）
    "city/town_buildings/office_brick": 2.0,   # れんがの壁に接する窓の縁・帽子の石の混色と、夜の灯りの昼の打ち消し
    "city/town_buildings/factory": 2.0,   # れんがに接する縦どい・屋根の縁・ひさしの混色
    "city/town_buildings/house_small": 1.5,  # 瓦の軒先・煙突と白い縁の混色
    "city/town_buildings/house_porch": 1.5,  # こげ茶の屋根の軒先・煙突と白い縁の混色（約 1.1%。#1475）
    "city/large_buildings/office_tower_twin": 2.0,   # 赤い石の壁に接する淡い石の帯・窓枠・雪の縁の混色（#1052）
    "industry/food_chain/food_factory": 2.0,   # れんがの壁に接する窓の縁・石の帯の混色と、れんがの照り返しを受けた敷石の日陰（約 1.3%。#1605）
    "industry/coal_chain/coal_mine": 2.0,    # 赤い鉄骨の櫓・コンベヤーと背景の灰色の混色
    "city/attraction/stadium": 2.0,          # 赤い走路に、薄い雪と白い線が混ざった淡い桃色（赤紫の約 8 割は走路の中。走路の外は 0.6% 未満）
    "city/town_buildings/office_campanile": 3.0,   # 冬の寄棟屋根の、瓦の段の赤茶と白い雪の混色（約 2.7%。夏は段が赤茶のまま。#1052）
    "city/town_buildings/house_garage": 4.0,   # れんがの腰壁・瓦の屋根と白い軒・窓枠の混色（約 3.7%。#1045）
    "city/town_buildings/workshop_vault": 2.0,   # 赤みの茶色の煙突（約 1.5%。#1046）
}


def pink_ratio(img):
    """灰色の画素（RGB の差が 14 以下・最大が 64 以上）のうち、8 段に落とすと赤が緑より上で青が緑以上の割合（%）。#949 の測り方。"""
    grey = pink = 0
    for n, (r, g, b) in img.convert("RGB").getcolors(1 << 24):
        if max(r, g, b) - min(r, g, b) <= 14 and max(r, g, b) >= 64:
            grey += n
            pink += n * (r >> 3 > g >> 3 and b >> 3 >= g >> 3)
    return 100 * pink / grey if grey else 0.0


def _load(rel):
    """objects/ の描くスクリプトを読み込む（Blender は起動しない。描く物の一覧を読むだけ）。"""
    path = os.path.join(ROOT, "objects", *rel.split("/"))
    sys.path.insert(0, os.path.dirname(path))
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def back_and_front(name, image):
    """灯りのある産業のシートを、配置の塊ごとの (back の行, 同じ大きさの front の行) に分ける（塊の並びは industry_art.block_rows）。"""
    _, chain, key = name.split("/")
    scripts = glob.glob(os.path.join(ROOT, "objects", "industry", chain, "draw_*.py"))
    module, o = next((m, o) for m in (_load(f"industry/{chain}/{os.path.basename(s)}") for s in scripts) for o in m.OBJECTS if o["key"] == key)
    cell, top = o.get("cell", 256), 0
    size = o["h"] * o.get("seasons", 1) * cell
    for n in range(o.get("layouts", 1)):
        yield image[top:top + size], image[top + size:top + 2 * size]
        top += module.art.block_rows(o, n) * cell
    assert top == image.shape[0], f"{name}: 塊の行の合計がシートと違う"


def levelled_names():
    """描くスクリプトが level_art で灰色の段をそろえる絵の名前。名前を組み立てる物は、そのスクリプトの一覧から作る。"""
    names = set()
    for path in glob.glob(os.path.join(ROOT, "objects", "**", "*.py"), recursive=True):
        with open(path, encoding="utf-8") as f:
            names.update(re.findall(r'level_art\(.*?, "([a-z0-9_/]+)"\)', f.read()))
    names.update(f"city/town_buildings/{k}" for k in _load("city/town_buildings/blender/render_buildings.py").GREY_KEYS)
    names.update(f"station/ports/{k}" for k in _load("station/ports/blender/render_ports.py").PORTS)
    names.update(f"station/{folder}/{k}" for k, (_, folder, _) in _load("station/rail_stops/blender/render_rail.py").STOPS.items())
    names.update(f"station/station_houses/{k}" for k in _load("station/station_houses/house_layout.py").HOUSES)
    names.update(f"airport/terminal/{k}" for k in _load("airport/terminal/terminal_layout.py").THINGS)
    names.update(f"city/headquarters/{st['key']}" for st in _load("city/headquarters/draw_headquarters.py").STAGES)
    names.update(f"city/large_buildings/{b['key']}" for b in _load("city/large_buildings/draw_large_buildings.py").BUILDINGS)
    for folder in ("town_blocks", "town_towers"):
        names.update(f"city/{folder}/{b['key']}" for b in _load(f"city/{folder}/draw_{folder}.py").BUILDINGS)
    names.update(f"power/blender/{k}" for k in _load("power/power_layout.py").PARTS)
    names.update(f"industry/steel_chain/{k}" for k in _load("industry/steel_chain/blender/sheet.py").ORIGINS)
    names.update(_load("industry/food_chain/blender/render_food_store.py").LEVEL_NAMES.values())
    return names


class GreyArtTest(unittest.TestCase):
    def test_every_levelled_art_is_listed(self):
        """段をそろえて描く絵が、ART か LIT_ART にある（手で足す一覧の漏れ。#975・#1033）。"""
        found = levelled_names()
        for name in ("industry/coal_chain/coal_mine", "ground/temperate/basement", "city/town_buildings/office"):
            self.assertIn(name, found)   # 拾い方が壊れて空になっていないこと
        self.assertEqual(sorted(found - set(ART + LIT_ART)), [])

    def test_every_level_art_caller_is_counted(self):
        """名前を文字列で書かない呼び方をするスクリプトが増えたら、levelled_names に足すまで落ちる（#1033）。"""
        computed = {"airport/terminal/blender/render_terminal.py", "city/headquarters/blender/render_headquarters.py", "city/large_buildings/blender/render_large_buildings.py",
                    "city/town_buildings/blender/render_buildings.py",
                    "station/ports/blender/render_ports.py", "station/rail_stops/blender/render_rail.py",
                    "station/station_houses/blender/render_houses.py",
                    "city/town_blocks/blender/render_town_blocks.py",
                    "city/town_towers/blender/render_town_towers.py",
                    "industry/steel_chain/blender/sheet.py",
                    "industry/food_chain/blender/render_food_store.py",
                    "power/blender/render_power.py"}
        for path in glob.glob(os.path.join(ROOT, "objects", "**", "*.py"), recursive=True):
            rel = os.path.relpath(path, os.path.join(ROOT, "objects")).replace(os.sep, "/")
            with open(path, encoding="utf-8") as f:
                text = f.read()
            if rel not in computed:
                with self.subTest(rel):
                    self.assertEqual(text.count("level_art("), len(re.findall(r'level_art\(.*?, "[a-z0-9_/]+"\)', text)))

    def test_no_step_mismatch_left(self):
        """描いた絵に、後処理をかけると変わる画素が残っていない（描き直しでかけ忘れていない）。"""
        for name in ART:
            with self.subTest(name), Image.open(os.path.join(ROOT, "objects", *name.split("/")) + ".png") as im:
                im.load()
                self.assertTrue(level_art(im.copy(), name).tobytes() == im.tobytes(), name)

    def test_no_step_mismatch_left_outside_lights(self):
        """灯りのある産業のシート（back の夏・雪の下に front）は、front の無い back の画素に後処理をかけても変わらない。"""
        for name in LIT_INDUSTRY:
            with self.subTest(name), Image.open(os.path.join(ROOT, "objects", *name.split("/")) + ".png") as im:
                rgba = np.array(im.convert("RGBA"))
            for n, (back, front) in enumerate(back_and_front(name, rgba)):
                with self.subTest(name, layout=n):
                    levelled = np.array(level_art(Image.fromarray(back.copy()).copy(), name))
                    self.assertEqual(int(((levelled != back).any(axis=2) & (front[..., 3] == 0) & (back[..., 3] > 0)).sum()), 0)

    def test_pink_ratio(self):
        """赤紫に寄る灰色の画素の割合が、上限より少ない。"""
        for name in ART + LIT_ART:
            with self.subTest(name), Image.open(os.path.join(ROOT, "objects", *name.split("/")) + ".png") as im:
                self.assertLess(pink_ratio(im), ALLOW.get(name, LIMIT), name)

    def test_exceptions_are_art(self):
        """表の名前は、段をそろえる絵の名前で、幅が既定と違う。"""
        for name, value in EXCEPTIONS.items():
            self.assertIn(name, ART + LIT_ART)
            self.assertNotEqual(value, DEFAULT, name)

    def test_exception_widths(self):
        """表の幅が絵の名前で効く。本社の幅（差 18・R−G 7）で直る色は、表に無い絵では変わらない。"""
        img = Image.new("RGB", (1, 1), (170, 163, 152))
        self.assertEqual(level_art(img.copy(), "city/headquarters/hq_1").getpixel((0, 0)), (170, 168, 160))
        self.assertEqual(level_art(img.copy(), "city/town_buildings/apartment").getpixel((0, 0)), (170, 163, 152))

    def test_spread_and_alpha(self):
        """差の上限を超える色は変えず、RGBA の透明度は保つ。"""
        img = Image.new("RGBA", (2, 1))
        img.putpixel((0, 0), (162, 159, 146, 128))
        img.putpixel((1, 0), (162, 159, 146, 0))
        self.assertEqual(level_greys(img.copy(), 12).tobytes(), img.tobytes())
        out = level_greys(img.copy())
        self.assertEqual([out.getpixel((x, 0)) for x in (0, 1)], [(162, 160, 152, 128), (162, 160, 152, 0)])


def filled(rgb, size=9):
    return np.full((size, size, 3), rgb, np.uint8)


class LevelStepsTest(unittest.TestCase):
    def test_three_channels_share_a_step(self):
        out = level_steps(filled((104, 103, 100)))
        self.assertEqual(set(np.unique(out >> 3)), {103 >> 3})

    def test_greenish_grey_shares_a_step(self):
        """緑だけが 1 段上の灰色（level_greys では直らない）も、3 色を同じ段にする。"""
        out = level_steps(filled((103, 104, 101)))
        self.assertEqual(set(np.unique(out >> 3)), {104 >> 3})

    def test_lone_dot_is_smoothed_and_line_is_kept(self):
        image = filled((100, 100, 100))
        image[4, 4] = 108
        self.assertEqual(level_steps(image)[4, 4, 1] >> 3, 100 >> 3)
        image[4, :] = 108
        self.assertEqual(set(level_steps(image)[4, :, 1] >> 3), {108 >> 3})

    def test_tidy_puts_a_smoothed_dot_next_to_its_surroundings(self):
        """そろえた点の端数: 省くと元のまま（104 → 96 で、周りの 103 から離れる）、tidy では周りに近い側の端（103）。"""
        image = filled((103, 103, 103))
        image[4, 4] = 104
        self.assertEqual([int(level_steps(image, tidy=t)[4, 4, 1]) for t in (False, True)], [96, 103])

    def test_never_makes_a_glowing_color(self):
        for grey in GLOWING_GREYS:
            with self.subTest(hex(grey)):
                r, g, b = (int(c) for c in level_steps(filled((grey, grey, grey - 1)))[4, 4])
                self.assertFalse(r == g == b and g in GLOWING_GREYS, (r, g, b))

    def test_clear_inside_a_face_is_kept(self):
        image = filled((244, 244, 244))
        image[4, 4] = CLEAR
        self.assertEqual(tuple(int(c) for c in level_steps(image)[4, 4]), CLEAR)

    def test_leaves_colors_and_clear_untouched(self):
        for rgb in (CLEAR, (200, 60, 40), (90, 130, 96)):
            with self.subTest(rgb):
                np.testing.assert_array_equal(level_steps(filled(rgb)), filled(rgb))


if __name__ == "__main__":
    unittest.main()
