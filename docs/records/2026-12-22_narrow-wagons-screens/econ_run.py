"""#826: 狭軌の石炭・木材の貨車で炭鉱→発電所・植林地→製材所を走らせ、運んだ量と収入を読む。
    python -X utf8 docs/records/2026-12-22_narrow-wagons-screens/econ_run.py --env <検証環境> --port 47820 --out work/826/econ --minutes 12
"""
import argparse
import os
import sys

sys.path.insert(0, "tools")
sys.path.insert(0, "tools/vehicle_check")
import balance_run  # noqa: E402
import convoy_stats  # noqa: E402
import freight_run as fr  # noqa: E402
import launch  # noqa: E402

LOCO = "pak256_narrow_diesel_loco"
COAL = "pak256_narrow_coal_wagon"
LOG = "pak256_narrow_log_wagon"
MIX = "pak256_narrow_mixed_wagon"
N = 4

SPECS = (
    ("coal", fr.OX, fr.OY, ("pak256_coal_mine", 2), ("pak256_coal_kraftwerk", 3), [LOCO] + [COAL] * N, 100, "narrow"),
    ("holz", fr.OX, fr.OY - 14, ("pak256_forest_plantation", 3), ("pak256_sawmill", 2), [LOCO] + [LOG] * N, 100, "narrow"),
)

ap = argparse.ArgumentParser()
launch.add_run_arguments(ap, save=fr.SAVE)
ap.add_argument("--minutes", type=int, default=12)
ap.set_defaults(drive="right")
args = ap.parse_args()
balance_run.patch_prepare()
os.makedirs(args.out, exist_ok=True)


def stop(rows):
    # 両方の編成が 3 回目の積み降ろしまで運んだら終わる
    return len(rows) == 2 and all(r.goods and sum(r.goods) >= 2 * N * 10 and r.revenue and sum(r.revenue) > 0 for r in rows)


with launch.open_game(args, simuconf_extra=["show_names = 0"]) as g:
    print("timeline:", g.sq("return settings.get_start_time().year + ' ' + world.get_time().year"), flush=True)
    rows = fr.run_scene(g, args.out, args, SPECS, fr.lines_items(SPECS),
                        (("pak256_coal_mine", "pak256_coal_kraftwerk"), ("pak256_forest_plantation", "pak256_sawmill")),
                        "econ", (fr.OX + 6, fr.OY - 1), stop=stop, want={1, 2}, labels={1: "coal", 2: "log"})
    for r in rows:
        print("FINAL", convoy_stats.describe(r), flush=True)
    # 混載の編成: 石炭・木材・混載を混ぜて組めるか（車庫から出すまでは見ない。組めた両数と長さを読む）
    mixed = [LOCO, COAL, LOG, MIX, COAL, LOG]
    code = fr.build_consist(f"depot_x({fr.OX + 20}, {fr.OY + 1}, 0)", mixed, [(fr.OX + 5, fr.OY, 0), (fr.OX + 35, fr.OY, 0)], "wt_narrowgauge")
    code = code.replace("depot.start_convoy(pl, cnv); return out;",
                        'foreach (v in cnv.get_vehicles()) out += v.get_name() + ","; return out;')
    print("MIXED", g.sq(code), flush=True)
