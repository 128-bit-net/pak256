"""#922 の撮影（開いたままのゲームへ命令を送る）。

（作業フォルダの work/922/ に置いて、リポジトリの直下で流した。）

python -X utf8 work/922/shoot.py <ポート> <出力> <組> <名札>
組: fact（発電所・製材所） / move（蒸気・ディーゼル・船を追って撮る）
"""
import os
import sys
import time

sys.path.insert(0, os.path.abspath("tools"))
import game  # noqa: E402

port, out, what, tag = int(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3], sys.argv[4]
ZOOMS = [int(v) for v in sys.argv[5].split(",")] if len(sys.argv) > 5 else [3, 6]
inbox = os.path.join(game.default_work(port), game.INBOX)
os.makedirs(out, exist_ok=True)


def send(text, timeout=120):
    ok, body = game.send_command(inbox, text, timeout)
    if not ok:
        raise RuntimeError(body)
    return body


def convoys():
    r = send('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s += c.get_name().slice(0,4) + "," + p.x '
             '+ "," + p.y + "," + p.z + "," + c.get_speed() + "," + c.get_waytype() + ";"; } return s')
    return [(a[0], int(a[1]), int(a[2]), int(a[3]), int(a[4]), int(a[5]))
            for a in (p.split(",") for p in r.strip().strip('"').split(";") if p)]


def view(x, y, z, zoom):
    send(f"gui.close_all_windows(); gui.set_zoom({zoom}); gui.jump(coord3d({x},{y},{z})); return 1")


def burst(prefix, n, gap, follow=None, zoom=3):
    for i in range(n):
        if follow is not None:
            c = convoys()[follow]
            view(c[1], c[2], c[3], zoom)
        send(f"@capture {os.path.join(out, f'{prefix}_{i:02d}.png')}")
        time.sleep(gap)


print(convoys(), flush=True)
if what == "fact":
    for name, x, y in (("plant", 136, 147), ("sawmill", 183, 129)):
        for zoom in ZOOMS:
            view(x, y, 0, zoom)
            send("debug.set_game_speed(1); return 1")
            burst(f"{tag}_{name}_z{zoom}", 40, 0.15)
else:
    wts = [c[5] for c in convoys()]
    # ship.nut の 3 隻、freight の列車とトラック、最後に蒸気の列車
    steam = len(wts) - 1
    for zoom in ZOOMS:
        for label, idx in [("steam", steam), ("diesel", 3), ("ship", 0), ("ferry", 2)]:
            send("debug.set_game_speed(4); return 1")
            end = time.time() + 120
            while convoys()[idx][4] != 0 and time.time() < end:  # 次の発車を待つ
                time.sleep(0.2)
            while convoys()[idx][4] == 0 and time.time() < end:
                time.sleep(0.1)
            send("debug.set_game_speed(1); return 1")
            burst(f"{tag}_{label}_z{zoom}", 10, 0.3, follow=idx, zoom=zoom)
            print(label, zoom, convoys()[idx], flush=True)
send("gui.close_all_windows(); gui.set_zoom(3); debug.set_game_speed(1); return 1")
