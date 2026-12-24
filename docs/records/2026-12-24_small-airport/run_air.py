"""#1079 の小さい空港。python -X utf8 run_air.py <worktree> <port> <向きごとの秒> <場面の JSON> [回す回数]
場面を作って飛ばし、地図を回しながら（上のツールバーの回転のボタン）、向きごとに着いた空港の並びを出す。"""
import json, os, re, sys, time

wt, port, seconds, scfile = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
turns = int(sys.argv[5]) if len(sys.argv) > 5 else 3
sys.path.insert(0, os.path.join(wt, "tools"))
from game import Game  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
client = os.environ["SIMUTRANS_MCP_CLIENT"]
scenes = json.load(open(scfile, encoding="utf-8"))
Q = ('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s+=c.id+","+p.x+","+p.y+";" } return s')

with Game(os.environ["SIMUTRANS_CHECK"], "flat_1024_left_3", port, client=client, root=wt) as g:
    with open(os.path.join(HERE, "air.nut"), encoding="utf-8") as f:
        res = g.sq("SC <- " + json.dumps(scenes) + "; " + f.read(), timeout=90)
    print(res, flush=True)
    info = {int(m[0]): (m[5], int(m[1]), int(m[2]), int(m[3]), int(m[4])) for m in re.findall(r"#(\d+),(\d+),(\d+),(\d+),(\d+),([^#]+)#", res)}
    g.sq("debug.set_game_speed(32); return 1")
    for turn in range(turns + 1):
        if turn:
            g.sq("gui.click(1511, 24); return 1")
            time.sleep(3)
            g.sq("debug.set_game_speed(32); return 1")
        seen = {info[i][0]: "" for i in info}
        moved = {info[i][0]: set() for i in info}
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            for row in [r for r in g.sq(Q).split(";") if r]:
                i, x, y = (int(n) for n in row.split(","))
                if i not in info:
                    continue
                name, ax, ay, bx, by = info[i]
                moved[name].add((x, y))
                for n, sx, sy in (("A", ax, ay), ("B", bx, by)):
                    if x == sx and y == sy and not seen[name].endswith(n):
                        seen[name] += n
            time.sleep(1)
        print(f"[turn {turn}]", " ".join(f"{n}={v or '-'}({len(moved[n])})" for n, v in seen.items()), flush=True)
        g.capture(os.path.join(HERE, f"1079-turn{turn}.png"))
    g.dialog("messages")
    time.sleep(1)
    g.capture(os.path.join(HERE, "1079-msg.png"))
