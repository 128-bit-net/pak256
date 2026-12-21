"""軌道の種類ごとの坂の確かめ（docs/balance.md の「軌道の役割」・#811）。MIT License。

1 回の起動で、1 つの軌道の種類（--gauge）の代表の編成を、平ら・坂 1 段・坂 2 段の 3 本の線（slope.nut）で往復させ、
駅の間の決まった区間（OX+14〜OX+66 の 52 升）を通る時間と、丘の上・平地での速さを読んで JSON に書く。

    python -X utf8 tools/vehicle_check/slope_run.py --env <検証環境> --port 47800 --gauge narrow --out <書き出す JSON>

編成の積み荷は空（旅客・貨物とも載せない）。載せた重さの効きは、満載の重さに近い両数の空の編成で見る（積み荷を入れる手段が無いため。客車 4 両の満載 ≒ 5 両の空、貨車 6 両の満載 ≒ 9 両の空。#811）。
ゲームの用意・起動・閉じ方は tools/game.py（docs/game-check.md）。pak は build/pak/（先に tools/build.py）。--pak で別のフォルダの pak を使える。
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import launch  # noqa: E402

OX, OY0, SPACING = 40, 30, 14
SEG_A, SEG_B = OX + 14, OX + 66  # 時間を測る区間
HUMPS = [OX + 18 + 9 * k for k in range(5)]  # 丘の西の端（角の x。4 角が上がり、上の平らは 3 升、斜面は両脇に 1 升ずつ）
RIDGE = (OX + 16, OX + 60)

# 軌道の種類ごとの設定
GAUGES = {
    "narrow": {"wt": "wt_narrowgauge", "way": "pak256_narrow_rail", "station": "pak256_narrow_train_station", "depot": "pak256_narrow_rail_depot", "catenary": 0},
    "std": {"wt": "wt_rail", "way": "pak256_rail", "station": "pak256_train_station", "depot": "pak256_rail_depot", "catenary": 0},
    "wide": {"wt": "wt_maglev", "way": "pak256_wide_rail", "station": "pak256_wide_train_station", "depot": "pak256_wide_rail_depot", "catenary": 0},
    "mono": {"wt": "wt_monorail", "way": "pak256_monorail_track", "station": "pak256_monorail_station", "depot": "pak256_monorail_depot", "catenary": 0},
}
P = "pak256_"
# 代表の編成（名前, 車両の並び, 架線）。名前は結果の表の行
CASES = {
    "narrow": [
        ("railcar", [P + "narrow_railcar"], 0),
    ] + [(f"loco+{n}wagon", [P + "narrow_diesel_loco"] + [P + "narrow_mixed_wagon"] * n, 0) for n in (2, 4, 6)],
    "std": [
        ("railcar_2", [P + "railcar_2"], 0),
        ("railcar_2+trailer", [P + "railcar_2", P + "railcar_trailer_2"], 0),
        ("diesel_2+3coach", [P + "diesel_loco_2"] + [P + "passenger_coach_2"] * 3, 0),
        ("electric_2+3coach", [P + "electric_loco_2"] + [P + "passenger_coach_2"] * 3, 1),
        ("emu_2+trailer", [P + "emu_2", P + "emu_trailer_2"], 1),
        ("diesel_2+4mixed", [P + "diesel_loco_2"] + [P + "mixed_wagon"] * 4, 0),
    ] + [(f"diesel_2+{n}coal", [P + "diesel_loco_2"] + [P + "coal_wagon"] * n, 0) for n in (4, 8, 12)],
    "wide": [
        ("railcar_2", [P + "wide_railcar_2"], 0),
        ("diesel_2+3coach", [P + "wide_diesel_loco_2"] + [P + "wide_passenger_coach"] * 3, 0),
    ] + [(f"diesel_2+{n}wagon", [P + "wide_diesel_loco_2"] + [P + "wide_mixed_wagon"] * n, 0) for n in (3, 6, 9)]
    # 満載の重さの確かめ（#811）。客車 1 両は空 43t・満載 55.75t（150 人 × 85kg）、混載貨車は空 20t・満載 29t。4 両の満載は、5 両の空とほぼ同じ重さ（機関車込みで 333t と 325t・349t と 341t）。重りに貨車を混ぜると編成が組めなかったので、客車を 1 両足す
    + [(f"{h}+4coach", [P + f"wide_{h}"] + [P + "wide_passenger_coach"] * 4, 0) for h in ("diesel_loco", "diesel_loco_2")]
    + [(f"{h}+5coach", [P + f"wide_{h}"] + [P + "wide_passenger_coach"] * 5, 0) for h in ("diesel_loco", "diesel_loco_2")]
    + [(f"diesel_loco+{n}wagon", [P + "wide_diesel_loco"] + [P + "wide_mixed_wagon"] * n, 0) for n in (6, 9)],
    "mono": [(f"{n}car", [P + "monorail"] * n, 0) for n in (1, 2, 3)],
}

QUERY = ('local t = world.get_time(); local s = t.ticks + "," + t.ticks_per_month + "|"; foreach (c in world.get_convoy_list()) { local p = c.get_pos();'
         ' s += p.x + "," + p.y + "," + c.get_speed() + ";"; } return s')


def poll(game):
    text = game.sq(QUERY, timeout=20)
    head, _, rest = text.partition("|")
    ticks, per_month = (int(v) for v in head.split(","))
    rows = []
    for item in filter(None, rest.split(";")):
        x, y, v = (int(n) for n in item.split(","))
        rows.append((x, y, v))
    return ticks, per_month, rows


def cross_times(samples, x_from, x_to):
    """samples [(ticks, x)] から、x_from を通ってから x_to を通るまでの時間（ticks）を、向きごとに集める。向き +1 は東行き、-1 は西行き。"""
    events = []  # (ticks, 縁の x, 向き)
    for (pt, px), (t, x) in zip(samples, samples[1:]):
        if x == px:
            continue
        for edge in (x_from, x_to):
            if px < edge <= x or px > edge >= x:
                events.append((pt + (t - pt) * (edge - px) / (x - px), edge, 1 if x > px else -1))
    out = []
    lo, hi = min(x_from, x_to), max(x_from, x_to)
    pending = {1: None, -1: None}
    for t, edge, d in events:
        start = lo if d > 0 else hi
        if edge == start:
            pending[d] = t
        elif pending[d] is not None:
            out.append((d, t - pending[d]))
            pending[d] = None
    return out


def main():
    ap = argparse.ArgumentParser()
    launch.add_run_arguments(ap, out=False)
    ap.add_argument("--gauge", choices=sorted(GAUGES), default="std", help="軌間（既定は標準軌）")
    ap.add_argument("--out", required=True, help="結果の JSON")
    ap.add_argument("--speed", type=int, default=8, help="ゲームの速さ")
    ap.add_argument("--timeout", type=int, default=420, help="測る時間の上限（秒）")
    ap.add_argument("--passes", type=int, default=2, help="向きごとに測る往復の数")
    ap.add_argument("--only", help="編成の名前をカンマで区切って絞る")
    args = ap.parse_args()
    launch.require_env(args)
    g = GAUGES[args.gauge]
    cases = [c for c in CASES[args.gauge] if not args.only or c[0] in args.only.split(",")]
    lines = []  # (名前, hill, OY)
    for ci, (name, names, cat) in enumerate(cases):
        for hill in (0, 1, 2):
            lines.append((name, hill, OY0 + (ci * 3 + hill) * SPACING, names, cat))
    result = {"gauge": args.gauge, "lines": []}
    with launch.open_game(args) as game:
        game.sq("debug.set_game_speed(1); return 1")
        for name, hill, oy, names, cat in lines:
            quoted = ",".join(f'"{n}"' for n in names)
            head = (f'OX <- {OX}; OY <- {oy}; HILL <- {hill}; WT <- {g["wt"]}; WAY <- "{g["way"]}"; STATION <- "{g["station"]}"; '
                    f'DEPOT <- "{g["depot"]}"; NAMES <- [{quoted}]; CATENARY <- {cat};\n')
            for k in range(hill):
                for hx in HUMPS:
                    game.sq(f"local pl = player_x(0); for (local x = {hx}; x <= {hx + 3}; x++) for (local yy = {oy - 3}; yy <= {oy + 3}; yy++) "
                            f"command_x.grid_raise(pl, coord3d(x, yy, 0)); return 1", timeout=60)
                time.sleep(0.5)
            out = game.sq(head + open(os.path.join(HERE, "slope.nut"), encoding="utf-8").read(), timeout=120)
            print(f"[{name} hill={hill}]", out.replace("\n", " "), flush=True)
            if not out.rstrip().endswith("ok"):
                sys.exit(f"{name} hill={hill}: nut が最後まで通らなかった")
        game.settle(10)
        game.sq(f"debug.set_game_speed({args.speed}); return 1")
        samples = {oy: [] for _, _, oy, _, _ in lines}
        speeds = {oy: [] for _, _, oy, _, _ in lines}
        per_month = 0
        end = time.time() + args.timeout
        while time.time() < end:
            ticks, per_month, rows = poll(game)
            for x, y, v in rows:
                for oy in samples:
                    if y in (oy,):
                        samples[oy].append((ticks, x))
                        speeds[oy].append((ticks, x, v))
            done = 0
            for oy in samples:
                found = cross_times(samples[oy], SEG_A, SEG_B)
                east = [d for dr, d in found if dr > 0]
                west = [d for dr, d in found if dr < 0]
                if len(east) >= args.passes and len(west) >= args.passes:
                    done += 1
            if done == len(samples):
                break
        game.sq("debug.set_game_speed(1); return 1")
        for name, hill, oy, names, cat in lines:
            found = cross_times(samples[oy], SEG_A, SEG_B)
            east = [d for dr, d in found if dr > 0]
            west = [d for dr, d in found if dr < 0]
            ridge = [v for _, x, v in speeds[oy] if RIDGE[0] <= x <= RIDGE[1]]
            flat = [v for _, x, v in speeds[oy] if OX + 12 <= x <= OX + 28 or OX + 52 <= x <= OX + 68]
            result["lines"].append({
                "name": name, "hill": hill, "east_ticks": east, "west_ticks": west, "ticks_per_month": per_month,
                "ridge_min": min(ridge) if ridge else None, "flat_max": max(flat) if flat else None, "consist": names,
            })
            print(name, hill, "east", [round(e) for e in east], "west", [round(w) for w in west], "ridge_min", min(ridge) if ridge else None,
                  "flat_max", max(flat) if flat else None, flush=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
    if game.left_over:
        sys.exit(1)


if __name__ == "__main__":
    main()
