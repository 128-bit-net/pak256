"""production.py（道具が tool_build_factory に渡す生産量の換算）の検査。ゲームは起動しない。MIT License。"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "vehicle_check"))
import balance_run  # noqa: E402
import production  # noqa: E402
import wood_run  # noqa: E402

FARM = "name: farm\nproductivity: 225\nrange: 80\nproduction_per_field: 5\nmin_fields: 8\nstart_fields: 12\n"
MINE = "name: mine\nproductivity: 80\nrange: 50\n"


def fake_root(folder, bits):
    for name, text in (("farm", FARM), ("mine", MINE)):
        os.makedirs(os.path.join(folder, "objects", "industry", name))
        with open(os.path.join(folder, "objects", "industry", name, name + ".yaml"), "w", encoding="utf-8") as f:
            f.write(text)
    os.makedirs(os.path.join(folder, "config"))
    with open(os.path.join(folder, "config", "simuconf.tab"), "w", encoding="utf-8") as f:
        f.write(f"# bits_per_month = 99\nbits_per_month = {bits}\n")


class MonthlyTest(unittest.TestCase):
    """月の量 = 自然に建つ産業の基本の生産量の平均 × 2^(bits_per_month - 18)（本体の simfab.cc・simworld.h。#1660）。"""

    def test_mean_of_range_and_fields_scaled_by_month_length(self):
        for bits, expected in ((19, {"farm": 624, "mine": 209}), (18, {"farm": 312, "mine": 104})):
            with tempfile.TemporaryDirectory() as folder:
                fake_root(folder, bits)
                self.assertEqual(production.monthly(folder), expected, bits)

    def test_tools_pass_the_monthly_amount(self):
        monthly = production.monthly(balance_run.ROOT)
        # 2026-12-31 に pak_dev で、自然に建つ炭鉱の基本の生産量（月の量はその 2 倍）が 80〜129 になるのを確かめた
        self.assertEqual(monthly["pak256_coal_mine"], 209)
        self.assertEqual(wood_run.TABLE_PRODUCTIVITY["pak256_forest_plantation"], monthly["pak256_forest_plantation"])
        for name, amount in wood_run.TABLE_PRODUCTIVITY.items():
            self.assertEqual(amount, monthly[name], name)
        self.assertEqual(len(wood_run.TABLE_PRODUCTIVITY), 5)


if __name__ == "__main__":
    unittest.main()
