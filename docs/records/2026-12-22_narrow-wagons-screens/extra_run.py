"""#826: 坂・路線の色・夜・板の積み荷を撮る。
    python -X utf8 docs/records/2026-12-22_narrow-wagons-screens/extra_run.py --env <検証環境> --port 47825 --out <撮る場所> --part hill|color|night|planks
"""
import argparse
import os
import sys
import time

sys.path.insert(0, "tools")
sys.path.insert(0, "tools/vehicle_check")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import freight_run as fr  # noqa: E402
import launch  # noqa: E402
import look_run as L  # noqa: E402

NAMES = ["pak256_narrow_diesel_loco", "pak256_narrow_coal_wagon", "pak256_narrow_log_wagon", "pak256_narrow_coal_wagon"]


def hill(g, out):
    ox, oy = 40, 60
    head = (f'OX <- {ox}; OY <- {oy}; HILL <- 2; WT <- wt_narrowgauge; WAY <- "{L.WAY}"; STATION <- "pak256_narrow_train_station"; '
            f'DEPOT <- "{L.DEPOT}"; NAMES <- ["{NAMES[0]}","{NAMES[1]}","{NAMES[2]}","{NAMES[1]}"]; CATENARY <- 0;\n')
    for k in range(2):
        for hx in (ox + 18, ox + 27, ox + 36, ox + 45, ox + 54):
            g.sq(f"local pl = player_x(0); for (local x = {hx}; x <= {hx + 3}; x++) for (local yy = {oy - 3}; yy <= {oy + 3}; yy++) "
                 f"command_x.grid_raise(pl, coord3d(x, yy, 0)); return 1", timeout=60)
        time.sleep(0.5)
    print(g.sq(head + open("tools/vehicle_check/slope.nut", encoding="utf-8").read(), timeout=120), flush=True)
    g.settle(10)
    g.sq("debug.set_game_speed(1); return 1")
    # 丘の上り・下りの升を通る所を撮る（東行き・西行き）
    seen = set()
    last = None
    end = time.time() + 300
    while time.time() < end and len(seen) < 14:
        x, y, v = L.head(g)
        d = None if last is None or x == last else ("e" if x > last else "w")
        last = x
        spot = (d, x) if d and x in (67, 68, 69, 70, 71, 72, 73) else None
        if spot and spot not in seen and v > 0:
            g.sq("debug.pause(); return 1")
            x, y, v = L.head(g)
            g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d({x},{y},square_x({x},{y}).get_ground_tile().z)); return 1")
            time.sleep(0.6)
            g.capture(os.path.join(out, f"slope_{spot[0]}_{spot[1]}.png"))
            print("[shot] hill", spot, x, y, flush=True)
            seen.add(spot)
            g.sq("debug.set_game_speed(1); return 1")
        time.sleep(0.02)


def color(g, out):
    pts = L.octagon(100, 100)
    L.lay(g, pts)
    L.station_depot(g, 108, 100, 114)
    L.lay(g, L.octagon(140, 100))
    L.station_depot(g, 148, 100, 154)
    g.settle(25)
    for ox in (100, 140):
        L.consist(g, ox + 14, 100, NAMES, [(ox + 9, 100, 0), (ox + 21, 109, 0), (ox + 10, 118, 0), (ox + 1, 109, 0)])
    print("line:", g.sq(
        'local pl = player_x(0); pl.create_line(wt_narrowgauge); local lines = pl.get_line_list(); local line = null; foreach (l in lines) line = l; '
        'local cnv = null; foreach (c in world.get_convoy_list()) if (c.get_pos().x < 130) cnv = c; '
        'line.change_schedule(pl, cnv.get_schedule()); cnv.set_line(pl, line); return "ok"', timeout=60), flush=True)
    g.sq("gui.open_dialog_tool(10); return 1")
    time.sleep(0.5)
    g.sq("gui.click(67, 167, false); gui.click(139, 237, false); return 1")
    time.sleep(1)
    g.capture(os.path.join(out, "color_dialog.png"))
    g.sq("gui.close_all_windows(); return 1")
    g.settle(3)
    for i, c in enumerate((("line", "x < 130"), ("noline", "x >= 130"))):
        label, cond = c
        t = g.sq(f'foreach (c in world.get_convoy_list()) {{ local p = c.get_pos(); if (p.{cond}) return p.x + "," + p.y; }} return "0,0"')
        x, y = (int(v) for v in t.split(","))
        g.sq("debug.pause(); return 1")
        t = g.sq(f'foreach (c in world.get_convoy_list()) {{ local p = c.get_pos(); if (p.{cond}) return p.x + "," + p.y; }} return "0,0"')
        x, y = (int(v) for v in t.split(","))
        L.shot(g, out, f"color_{label}", x, y, 3)
        print("[shot] color", label, x, y, flush=True)
        g.sq("debug.set_game_speed(1); return 1")


def night(g, out):
    L.lay(g, L.octagon(100, 100))
    L.station_depot(g, 108, 100, 114)
    g.settle(25)
    L.consist(g, 114, 100, NAMES, [(109, 100, 100), (110, 118, 0)])
    g.settle(5)
    g.sq("debug.set_game_speed(16); return 1")
    for i in range(24):
        time.sleep(8)
        g.sq("debug.set_game_speed(1); return 1")
        x, y, v = L.head(g)
        L.shot(g, out, f"night_{i:02d}", 109, 100, 3)
        g.sq("debug.set_game_speed(16); return 1")
    g.sq("debug.set_game_speed(1); return 1")


def planks(g, out):
    ox, oy = fr.OX, fr.OY
    narrow = lambda n, c: [n] + [c] * 3
    specs = (
        ("holz", ox, oy, ("pak256_forest_plantation", 3), ("pak256_sawmill", 2), narrow(L.LOCO, L.LOG), 0, "narrow"),
        ("bretter", ox + fr.FX, oy + 3, ("pak256_sawmill", 2), ("pak256_furniture_factory", 2), narrow(L.LOCO, L.LOG), 100, "narrow"),
        ("moebel", ox + 2 * fr.FX, oy + 6, ("pak256_furniture_factory", 2), ("pak256_furniture_store", 2), narrow(L.LOCO, L.MIX), 0, "narrow"),
    )

    def done(rows):
        c = {r.number: r for r in rows}.get(2)
        return bool(c and c.goods and sum(c.goods) > 0 and c.revenue and sum(c.revenue) > 0)

    class A:
        minutes = 14

    rows = fr.run_scene(g, out, A, specs, fr.furniture_items(specs), fr.FURNITURE_LINKS, "planks", (ox + fr.FX + 6, oy + 1),
                        stop=done, want={2}, labels={2: "bretter"})
    print(fr.report(rows, {1: "丸太", 2: "板"}, 14), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    launch.add_run_arguments(ap, save=fr.SAVE)
    ap.add_argument("--part", choices=("hill", "color", "night", "planks"), required=True)
    ap.set_defaults(drive="right")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    kw = {"simuconf_extra": ["show_names = 0"]}
    if args.part == "night":
        kw["night"] = True
    with launch.open_game(args, **kw) as g:
        globals()[args.part](g, args.out)
