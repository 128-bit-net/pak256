"""連結のすき間（#808）の量の検査: コミット済みの絵の画素で、2 両を並べた時のすき間を測る。MIT License。

真横（sw・ne）の 1 両の絵を length だけずらして並べた時の、車体の行の透明な列の数（中央値）を、車両ごとの表と比べる。
すき間は車体の端の面の引っ込みや床下の出で車両ごとに違うので、辞書の値からは出せない。表は今の絵を測った値。
車体を短く描くのをやめると 2px 狭くなって落ちる。線路・軌道の車両を足したら、ここに 1 行足す（値は失敗の文に出る）。
"""
import glob
import os
import statistics
import sys
import unittest

import yaml
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicle_testlib import ROOT, V  # noqa: E402

GROUPS = ("rail", "wide", "narrow", "tram", "monorail")   # 会社の色の描き直しで、すき間を入れた車両の置き場（objects/vehicle/）
TOL_PX = 0.9   # 描き直しの 1px 未満の揺れは通し、すき間をやめた 2px の差は落とす
# 車両ごとのすき間（px。2026-12-22 に測った値）
JOINT_GAP_PX = {
    # 標準軌の 1980 年より後の貨車（#1791）
    "pak256_rail_container_wagon": 2.1,
    "pak256_rail_hopper_wagon": 2.5,
    "pak256_rail_oil_wagon_1980": 2.1,
    "pak256_coal_wagon": 2.6, "pak256_diesel_loco": 4.5, "pak256_diesel_loco_2": 4.5, "pak256_electric_loco": 3.5,
    "pak256_electric_loco_2": 4.5, "pak256_emu": 3.8, "pak256_emu_2": 3.8, "pak256_emu_trailer": 2.8,
    "pak256_emu_trailer_2": 2.8, "pak256_express_emu_lead": 8.8, "pak256_express_emu_middle": 2.8, "pak256_express_emu_tail": 8.3,
    "pak256_super_express_emu_lead": 7.8, "pak256_super_express_emu_middle": 2.8, "pak256_super_express_emu_tail": 6.8,
    "pak256_lowfloor_tram_front": 1.6, "pak256_lowfloor_tram_middle": -0.1, "pak256_lowfloor_tram_rear": 2.1,
    "pak256_tram_battery_front": 2.3, "pak256_tram_battery_middle": -0.1, "pak256_tram_battery_rear": 2.8, "pak256_tram_car_1982_front": 1.9,
    "pak256_tram_car_1982_rear": 1.9, "pak256_log_wagon": 1.5, "pak256_mail_van": 2.5, "pak256_mixed_wagon": 1.5,
    "pak256_passenger_coach": 1.8, "pak256_passenger_coach_2": 2.8, "pak256_railcar": 1.8, "pak256_railcar_2": 1.8,
    "pak256_railcar_trailer": 1.8, "pak256_railcar_trailer_2": 1.8, "pak256_steam_loco": 2.1, "pak256_steam_loco_1900": 1.9,
    "pak256_wide_diesel_loco": 4.1, "pak256_wide_diesel_loco_2": 4.1, "pak256_wide_mixed_wagon": 2.1,
    "pak256_wide_coal_wagon": 1.9, "pak256_wide_log_wagon": 2.1, "pak256_wide_oil_wagon": 2.1, "pak256_wide_steel_wagon": 2.1,
    "pak256_wide_passenger_coach": 2.7, "pak256_wide_steam_loco_1900": 2.3, "pak256_wide_wooden_coach": 3.7, "pak256_wide_railcar": 2.7, "pak256_wide_railcar_2": 1.7,
    "pak256_wide_hopper_wagon": 2.1, "pak256_wide_double_stack_wagon": 2.1, "pak256_wide_diesel_loco_1995": 4.1, "pak256_wide_double_deck_coach": 2.7, "pak256_wide_hydrogen_loco": 4.1,
    "pak256_narrow_diesel_loco": 4.3, "pak256_narrow_mixed_wagon": 2.3, "pak256_narrow_coal_wagon": 2.3, "pak256_narrow_log_wagon": 2.3,
    "pak256_narrow_railcar": 1.9, "pak256_narrow_passenger_coach": 2.3, "pak256_narrow_steam_loco": 2.3,
    "pak256_narrow_diesel_loco_1970": 2.3, "pak256_narrow_railcar_1980": 2.7, "pak256_oil_wagon": 2.5, "pak256_steel_wagon": 2.5,
    "pak256_tram": 2.2, "pak256_tram_1900": 1.6, "pak256_city_tram": 2.2, "pak256_monorail": 1.8,
    "pak256_monorail_emu_1960": 7.8, "pak256_monorail_emu_1985": 3.8, "pak256_monorail_emu_2015": 5.8,  # 1960・2015 年は丸い端（#1808）
    "pak256_monorail_cargo_motor": 1.9, "pak256_monorail_cargo_motor_1985": 3.9, "pak256_monorail_container_wagon": 1.8,
    "pak256_monorail_coal_wagon": 1.8, "pak256_monorail_oil_wagon": 2.3,
    "pak256_rail_diesel_loco_1995": 4.5, "pak256_rail_electric_loco_2000": 2.5, "pak256_rail_emu_2005": 3.8, "pak256_rail_emu_trailer_2005": 1.8,
    "pak256_rail_hydrogen_loco": 3.5,
}


def joint_gap(cell, length):
    """length（単位）だけずらした 2 両の間の、車体の行のすき間（px）の中央値。車体の行は、幅が全長の 8 割を超える行。"""
    offset = length * V.PX_PER_UNIT_SIDE
    alpha = cell.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
    gaps = []
    for y in range(alpha.height):
        box = alpha.crop((0, y, alpha.width, y + 1)).getbbox()
        if box:
            gaps.append(offset - (box[2] - box[0]))
    return statistics.median(g for g in gaps if g < offset * 0.2)


class TestCouplingGap(unittest.TestCase):
    def test_gap_amount_is_two_px(self):
        # ユーザーの決定（2026-12-21）: 真横の向きで 2px（車体を前後で 1px ずつ）
        self.assertAlmostEqual(2 * V.GAP_TRIM_M * V.PX_PER_UNIT_SIDE / V.M_PER_UNIT, 2.0, places=1)

    def test_every_vehicle_keeps_its_gap(self):
        seen = {}
        for group in GROUPS:
            for path in glob.glob(os.path.join(ROOT, "objects", "vehicle", group, "*", "*.yaml")):
                with open(path, encoding="utf-8") as f:
                    spec = yaml.safe_load(f)
                size = spec.get("cell_size", V.CELL)
                with Image.open(path[:-len("yaml")] + "png") as im:
                    sheet = im.convert("RGBA")
                got = []
                for d in ("sw", "ne"):
                    i = V.DIRECTIONS.index(d)
                    got.append(joint_gap(sheet.crop((i * size, 0, (i + 1) * size, size)), spec["length"]))
                seen[spec["name"]] = got
        measured = {name: [round(float(g), 1) for g in got] for name, got in sorted(seen.items()) if name not in JOINT_GAP_PX}
        self.assertEqual(set(seen), set(JOINT_GAP_PX), f"表に無い車両の今のすき間（sw, ne）: {measured}")
        for name, got in sorted(seen.items()):
            for d, gap in zip(("sw", "ne"), got):
                self.assertLessEqual(abs(gap - JOINT_GAP_PX[name]), TOL_PX,
                                     f"{name} {d}: すき間 {gap:.2f}px（表は {JOINT_GAP_PX[name]}px）")


if __name__ == "__main__":
    unittest.main()
