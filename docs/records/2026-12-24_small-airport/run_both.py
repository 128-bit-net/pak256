"""#1079 両側にホームのある駅に旅客の編成を止める。python -X utf8 run_both.py <worktree> <port> <秒> <仮の pak>
tools/vehicle_check/rail.nut の場面を 3 本並べる。駅 A（西）/駅 B（東）が、今の駅どうし・両側と今の駅・両側どうし。"""
import os, sys, time

wt, port, seconds, pak = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
sys.path.insert(0, os.path.join(wt, "tools"))
from game import Game  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
client = os.environ["SIMUTRANS_MCP_CLIENT"]
rail = open(os.path.join(wt, "tools", "vehicle_check", "rail.nut"), encoding="utf-8").read()
OLD = "work(pl, coord3d(x0 + i, OY, 0), STATION)"
assert rail.count(OLD) == 1
rail = rail.replace(OLD, "work(pl, coord3d(x0 + i, OY, 0), x0 == A ? STA : STB)")
N, B = "pak256_train_station", "poc_both_station"
CASES = [("norm-norm", 80, N, N), ("both-norm", 170, B, N), ("both-both", 260, B, B)]
OX = 100

with Game(os.environ["SIMUTRANS_CHECK"], "flat_1024_left_3", port, client=client, root=wt, extra_paks=(pak,)) as g:
    ids = {}
    for name, y, a, b in CASES:
        head = (f'OX <- {OX}; OY <- {y}; WAY <- "pak256_rail"; CITIES <- 1; CARS <- 1; TRAILER <- 1; '
                f'STA <- "{a}"; STB <- "{b}"; ')
        print(name, g.sq(head + rail, timeout=120), flush=True)
        ids[name] = int(g.sq("local m = 0; foreach (c in world.get_convoy_list()) if (c.id > m) m = c.id; return m"))
    g.sq("debug.set_game_speed(32); return 1")
    Q = ('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); local t=0; foreach (v in c.get_transported_goods()) t+=v; '
         'local r=0; foreach (v in c.get_revenue()) r+=v; s+=c.id+","+p.x+","+c.get_speed()+","+c.get_loading_level()+","+t+","+r+";" } return s')
    log = {n: [] for n in ids}  # 駅ごとの停車: [駅, 着いた時の (積載率, 輸送量), 出る時の (積載率, 輸送量)]
    last = {}
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        for row in [r for r in g.sq(Q).split(";") if r]:
            f = row.split(",")
            i, x, v = int(f[0]), int(f[1]), int(f[2])
            for name, num in ids.items():
                if num != i:
                    continue
                at = "A" if OX + 6 <= x <= OX + 8 else "B" if OX + 52 <= x <= OX + 54 else None
                val = (int(float(f[3])), int(float(f[4])), int(float(f[5])))
                if at and (not log[name] or log[name][-1][0] != at):
                    log[name].append([at, val, val])
                elif at:
                    log[name][-1][2] = val
                last[name] = val
        time.sleep(0.5)
    for name in ids:
        print(name, "停車", len(log[name]), "最後の(積載率,輸送量,収入)=", last.get(name))
        for row in log[name][:12]:
            print("   ", row)
    g.sq("debug.set_game_speed(2); return 1")
    for name, y, a, b in CASES[1:]:
        for _ in range(120):
            row = [r for r in g.sq(Q).split(";") if r and int(r.split(",")[0]) == ids[name]][0].split(",")
            if OX + 6 <= int(row[1]) <= OX + 8 and int(row[2]) == 0:
                break
            g.sq("debug.set_game_speed(8); return 1")
            time.sleep(0.3)
        g.sq("debug.pause(); return 1")
        g.capture_at(os.path.join(HERE, f"1079-{name}.png"), OX + 7, y, zoom=3)
        g.sq("debug.set_game_speed(8); return 1")
    g.dialog("messages")
    time.sleep(1)
    g.capture(os.path.join(HERE, "1079-bmsg.png"))
