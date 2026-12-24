"""#1076 の場面を流す。python -X utf8 run_air.py <worktree> <port> <秒> <場面の JSON ファイル>"""
import json, os, re, sys, time

wt, port, seconds, scfile = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
sys.path.insert(0, os.path.join(wt, "tools"))
from game import Game  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
scenes = json.load(open(scfile, encoding="utf-8"))
sc = "SC <- " + json.dumps(scenes) + "; "
client = os.environ["SIMUTRANS_MCP_CLIENT"]
with Game(os.environ["SIMUTRANS_CHECK"], "flat_1024_left_3", port, client=client, root=wt) as g:
    with open(os.path.join(HERE, "air.nut"), encoding="utf-8") as f:
        res = g.sq(sc + f.read(), timeout=90)
        print(res, flush=True)
    info = {int(m[0]): (m[5], int(m[1]), int(m[2]), int(m[3]), int(m[4])) for m in re.findall(r"#(\d+),(\d+),(\d+),(\d+),(\d+),([^#]+)#", res)}
    for sc_ in scenes:
        if sc_[0] == "shot-cross":
            x, y = sc_[1][1], sc_[1][2]
            code = (f'command_x(tool_add_city).work(player_x(1), coord3d({x}, {y}+9, 0)); ' 'local n=0; foreach (d in [[-3,-1],[-3,1],[-2,-1],[-2,1],[2,-1],[2,1],[3,0],[-3,0],[1,2],[-1,2]]) '
                    f'if (command_x(tool_build_house).work(player_x(1), coord3d({x}+d[0], {y}+d[1], 0), "00pak256_apartment") == null) n++; return n')
            print("houses", g.sq(code, player_nr=1, timeout=60), flush=True)
    g.sq("debug.set_game_speed(32); return 1")
    seen = {}
    Q = ('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); local t=c.get_traveled_distance(); s+=c.id+","+p.x+","+p.y+","+c.get_speed()+","+t[0]+";" } return s')
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        for row in [r for r in g.sq(Q).split(";") if r]:
            i, x, y, v, t = (int(n) for n in row.split(","))
            if i not in info:
                continue
            name, ax, ay, bx, by = info[i]
            h = seen.setdefault(name, {"seq": [], "far": 0, "pos": None, "dist": 0})
            h["pos"], h["dist"] = (x, y, v), t
            h["far"] = max(h["far"], abs(x - ax) + abs(y - ay))
            for n, sx, sy in (("A", ax, ay), ("B", bx, by)):
                if x == sx and y == sy and (not h["seq"] or h["seq"][-1] != n):
                    h["seq"].append(n)
        time.sleep(1)
    for name, h in seen.items():
        print(name, "visits=" + "".join(h["seq"]), "maxdist=" + str(h["far"]), "pos,speed=" + str(h["pos"]), "traveled=" + str(h["dist"]), flush=True)
    g.sq("gui.close_all_windows(); return 1")
    for sc_ in scenes:
        if sc_[0].startswith("shot"):
            g.capture_at(os.path.join(HERE, "1076-" + sc_[0] + ".png"), sc_[1][1], sc_[1][2], zoom=3)
    g.dialog("messages")
    time.sleep(1)
    g.capture(os.path.join(HERE, "1076-msg.png"))
