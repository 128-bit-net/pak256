"""踏切の端の線の前後を撮る（#467）。MIT License。

    python -X utf8 shoot.py <検証環境> <前の pak> <後の pak> <出力フォルダ> [ポート]

pak は、tools/build.py の build/pak/ から ami_*.pak を除き、build/pak_infra/ を足したフォルダ。リポジトリの直下で流す。
踏切は 線路 × 街の道路・街どうしの道路、道路の向き 南北・東西、温暖（x=100 台）と雪（x=300 台）の 8 つ。
開いた絵を撮ってから、踏切の次の升の駅に気動車 + 付随車を止め（後ろの車体が踏切にかかる）、閉じた絵を撮る。
"""
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, before, after, out = sys.argv[1:5]
port = int(sys.argv[5]) if len(sys.argv) > 5 else 47900

# (名前, 踏切の x, y, 道路の way, 道路が南北か)
SCENES = [(f"{climate}_{road}_{way_dir}", x + dx, y, f"pak256_road_{road}", way_dir == "ns")
          for climate, dx in (("warm", 0), ("snow", 200))
          for road, way_dir, x, y in (("city", "ns", 108, 60), ("inter", "ns", 108, 80),
                                      ("city", "ew", 140, 70), ("inter", "ew", 170, 70))]


def at(x, y, ns, k):
    """踏切から線路に沿って k 升先の座標。道路が南北なら線路は東西。"""
    return (x + k, y) if ns else (x, y + k)


def setup(g):
    for name, x, y, road, ns in SCENES:
        ax, ay = at(x, y, ns, -8)
        bx, by = at(x, y, ns, 10)
        g.road(ax, ay, bx, by, way="pak256_rail")
        if ns:
            g.road(x, y - 5, x, y + 5, way=road)
        else:
            g.road(x - 5, y, x + 5, y, way=road)
        found = g.sq(f"return square_x({x},{y}).get_ground_tile().find_object(mo_crossing) != null")
        if found != "true":
            raise SystemExit(f"踏切ができていない: {name} ({x},{y}) {found}")


def start_train(g, x, y, ns):
    sx, sy = at(x, y, ns, 1)
    wx, wy = at(x, y, ns, -5)
    dx, dy = at(x, y, ns, -8)
    code = (
        'local pl = player_x(0); '
        f'command_x(tool_build_station).work(pl, coord3d({sx},{sy},0), "pak256_train_station"); '
        f'command_x(tool_build_station).work(pl, coord3d({wx},{wy},0), "pak256_train_station"); '
        'local dd = null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) '
        'if (d.get_name() == "pak256_rail_depot") dd = d; '
        'if (dd == null) return "no depot"; '
        f'local e = command_x.build_depot(pl, coord3d({dx},{dy},0), dd); if (e != null) return "depot " + e; '
        f'local depot = depot_x({dx},{dy},0); '
        'local car = null; local tr = null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) { '
        'if (v.get_name() == "pak256_railcar") car = v; if (v.get_name() == "pak256_railcar_trailer") tr = v; } '
        'if (car == null || tr == null) return "no vehicles"; '
        'depot.append_vehicle(pl, convoy_x(0), car); local list = depot.get_convoy_list(); local c = list[list.len() - 1]; '
        'for (local k = 0; k < 3; k++) depot.append_vehicle(pl, c, tr); '  # 踏切の升にも車両が残る長さ（閉じる）
        f'c.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(coord3d({sx},{sy},0), 100, 0), '
        f'schedule_entry_x(coord3d({wx},{wy},0), 0, 0)])); '
        'depot.start_convoy(pl, c); return "ok"'
    )
    result = g.sq(code)
    if result != "ok":
        raise SystemExit(f"列車を出せない ({x},{y}): {result}")


def capture_all(g, tag, state):
    for name, x, y, _, _ in SCENES:
        g.jump(x, y, zoom=3)
        time.sleep(0.5)
        g.capture(os.path.join(out, f"{tag}_{state}_{name}.png"))


os.makedirs(out, exist_ok=True)
for tag, pak in (("before", before), ("after", after)):
    with Game(env, "flat_512_left_v64", port, pak_dir=pak, drive="right", simuconf_extra=["show_names = 0"]) as g:
        if g.sq("return settings.get_drive_on_left()") != "false":
            raise SystemExit("右側通行になっていない")
        setup(g)
        g.settle(5)
        capture_all(g, tag, "open")
        for _, x, y, _, ns in SCENES:
            start_train(g, x, y, ns)
        g.settle(30)
        states = g.sq('local s = ""; foreach (c in world.get_convoy_list()) s += c.get_state() + " "; return s')
        print(tag, "列車の状態（7 は積み込み待ち）:", states, flush=True)
        g.sq("debug.set_game_speed(1); return 1")
        capture_all(g, tag, "closed")
