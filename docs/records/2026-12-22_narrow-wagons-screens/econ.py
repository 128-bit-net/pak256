"""狭軌の石炭・木材の貨車（#826）の値の案の収支を、標準軌の同じ貨車と並べて出す。MIT License。

    python -X utf8 docs/records/2026-12-22_narrow-wagons-screens/econ.py

運賃・出せる速さ・L* は tools/lstar.py の式（docs/balance.md の 5 章）。ゲームで測った収支ではない。
月の升は、平らな線で止まらずに走り続けたときの値（狭軌の 60km/h で 384.9 升/月の実測（docs/records/2026-12-21_track-roles.md）を速さに比例させる）。
行きは満載・帰りは空なので、乗車率は平均 50%。駅で積む・待つ時間と、線路・駅の維持費は入れない。
"""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lstar  # noqa: E402

P = "pak256_"
YM = 1930 * 12
TILES_60 = 384.9
SETS = [("narrow_diesel_loco", c, n) for c in ("narrow_coal_wagon", "narrow_log_wagon", "narrow_mixed_wagon") for n in (3, 4, 8)]
SETS += [("diesel_loco", c, 4) for c in ("coal_wagon", "log_wagon", "mixed_wagon")]


def main():
    vehicles, goods, bonus = lstar.load_vehicles(ROOT), lstar.load_goods(ROOT), lstar.load_speedbonus(ROOT)
    print("| 編成 | 定員 | 購入費（クレジット） | 重さ 空・満載 t | 満載で出せる速さ km/h | 費用/升 | 満載の収入/升 | `L*`（1930） | 月の運行益（行き満載・帰り空） | 元が取れる年 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for head, car, n in SETS:
        h, c = vehicles[P + head], vehicles[P + car]
        good = goods[c["freight"]]
        members = [(h, 1), (c, n)]
        cap = c["payload"] * n
        price = (h["cost"] + c["cost"] * n) / 100
        run = (h["runningcost"] + c["runningcost"] * n) / 100
        empty = h["weight"] + c["weight"] * n
        full = empty + cap * good["weight_per_unit"] / 1000
        v = lstar.speed_kmh(goods, members, 1.0)
        base = lstar.v_ref(bonus[h["waytype"]], YM)
        fare = good["value"] * max(125, 1000 + (100 * v // base - 100) * good["speed_bonus"]) / 3000 / 100
        star = lstar.lstar(vehicles, goods, bonus, P + head, P + car, n, YM)
        month = TILES_60 * v / 60 * (cap * fare * 0.5 - run)
        print(f"| {head} + {car}×{n} | {cap} | {price:,.0f} | {empty:g}・{full:g} | {v} | {run:.2f} | {cap * fare:.2f} | {star:.0%} | {month:,.0f} | {price / month / 12:.1f} |")


if __name__ == "__main__":
    main()
