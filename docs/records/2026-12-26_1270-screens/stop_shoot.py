"""#1270: road-vehicles 用。#914 の shoot.py の stop の場面で、バス停の升でバスが止まっている間を、金額の表示が消えるまで間を空けて何枚も撮る。MIT License。

リポジトリの直下で: python -X utf8 docs/records/2026-12-26_1270-screens/stop_shoot.py <検証環境> <ポート> <出力フォルダ>
"""
import sys
import time

sys.argv = sys.argv[:4] + ["stop"]
src = open("docs/records/2026-12-22_spec-screens/shoot.py", encoding="utf-8").read()
head, tail = src.split("with Game(")
ns = {"__name__": "shoot"}
exec(head, ns)

def stopped(g, shot):
    """場面を作るのは shoot.py のまま。撮り方だけを替える。"""
    code = ('foreach (c in world.get_convoy_list()) { local p = c.get_pos(); if (c.get_vehicles()[0].get_name() == "pak256_bus"'
            ' && p.y == 60 && p.x >= 59 && p.x <= 61 && c.get_speed() == 0) return 1 } return 0')
    got, end = 0, time.monotonic() + 420
    while got < 8 and time.monotonic() < end:
        if g.sq(code).strip() == "1":
            for i in range(4):
                shot(g, f"held_{got:02d}_{i}", 60, 60)
            got += 1
            time.sleep(8)
        time.sleep(0.2)
    print("held", got, flush=True)


text = src[src.index("def stop_scene"):src.index("# ---- scaleroad")]
setup = text[:text.index("    # バスと郵便のトラックが")]
exec(setup.replace("def stop_scene(g):", "def stop_setup(g):"), ns)


def scene(g):
    ns["stop_setup"](g)
    stopped(g, ns["shot"])


ns["GROUPS_EXTRA"] = scene
assert "GROUPS[group](g)" in tail
exec("with Game(" + tail.replace("GROUPS[group](g)", "GROUPS_EXTRA(g)"), ns)
