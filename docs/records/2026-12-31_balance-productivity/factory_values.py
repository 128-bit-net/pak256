"""自然に建つ産業と、道具（tool_build_factory）が数を渡して建てた産業の生産量を比べる（#1660）。MIT License。

    python -X utf8 docs/records/2026-12-31_balance-productivity/factory_values.py --env <検証環境> --port 47800

自然の産業は、flat_512_left_v64 に街 4 つを置いて「産業を増やす」を押して建てる。道具の産業は、同じ地図の空いた所に
表の productivity（直す前に渡していた値）と、自然の平均から出した月の量（直した後の値）の 2 通りで置く。
自然の産業は、次の月を 1 か月まるごと進めて、実際に作った量（get_production の先月）も読む。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "vehicle_check"))
sys.path.insert(0, os.path.join(ROOT, "docs", "records", "2026-12-31_food-chain-balance"))
import game  # noqa: E402
import industry_count as ic  # noqa: E402  街の位置・「産業を増やす」のボタン
import production  # noqa: E402

LIST = ('local s = ""; foreach (f in factory_list_x()) s += f.get_raw_name() + ":" + f.get_base_production() + ":" '
        '+ f.get_field_count() + ":" + f.get_production()[1] + "," ; return s')


def rows(g):
    out = []
    for item in filter(None, g.sq(LIST, timeout=60).split(",")):
        name, base, fields, made = item.split(":")
        out.append((name, int(base), int(fields), int(made)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--presses", type=int, default=8)
    ap.add_argument("--pak")
    args = ap.parse_args()
    table = production.tables(ROOT)
    monthly = production.monthly(ROOT)
    with game.Game(args.env, "flat_512_left_v64", args.port, step_year=True, pak_dir=args.pak) as g:
        for x, y in ic.CITIES:
            g.sq(f"return command_x(tool_add_city).work(player_x(1), coord3d({x},{y},0))", player_nr=1, timeout=60)
        for _ in range(args.presses):
            g.sq(f"gui.click({game.STEP_YEAR_POS[0]}, {game.STEP_YEAR_POS[1]}); return 1")
            time.sleep(1.5)
        natural = rows(g)
        month = int(g.sq("local t = world.get_time(); return t.year * 12 + t.month"))
        g.sq("debug.set_game_speed(64); return 1")
        while int(g.sq("local t = world.get_time(); return t.year * 12 + t.month")) < month + 2:
            time.sleep(1)
        g.sq("debug.set_game_speed(1); return 1")
        natural = rows(g)
        print(f"[natural] {len(natural)} 件", flush=True)
        kinds = sorted({r[0] for r in natural})
        for name in kinds:
            mine = [r for r in natural if r[0] == name]
            base = [r[1] for r in mine]
            made = [r[3] for r in mine]
            t = table.get(name, {})
            print(f"[natural] {name} n={len(mine)} base={min(base)}..{max(base)} avg={sum(base) / len(base):.1f} "
                  f"fields={[r[2] for r in mine]} made_last_month={made} table={t.get('productivity')}/{t.get('range')} "
                  f"expected_monthly={monthly.get(name)}", flush=True)
        # 道具で建てる。地図の中ほど（街から離れた所）に 12 タイルおきに並べる
        names = sorted(table)
        for label, values, oy in (("old", {n: table[n]["productivity"] for n in names}, 230), ("new", monthly, 300)):
            spots = [(200 + 14 * (i % 8), oy + 14 * (i // 8)) for i in range(len(names))]
            code = ['local pl = player_x(0); local s = "";']
            code += [f's += command_x(tool_build_factory).work(pl, coord3d({x}, {y}, 0), "00{values[n]},{n}") + " ";' for n, (x, y) in zip(names, spots)]
            print(f"[{label}] place:", g.sq(" ".join(code) + " return s", timeout=90), flush=True)
            read = "".join(f'try {{ local f = factory_x({x}, {y}); s += f.get_raw_name() + ":" + f.get_base_production() + ":" + f.get_field_count() + ","; }} catch (e) {{}} ' for x, y in spots)
            for item in filter(None, g.sq('local s = ""; ' + read + "return s", timeout=60).split(",")):
                name, base, fields = item.split(":")
                print(f"[{label}] {name} passed={values[name]} base={base} fields={fields}", flush=True)


if __name__ == "__main__":
    main()
