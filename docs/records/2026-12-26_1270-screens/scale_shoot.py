"""#1270: 縮尺の画面（道路・線路）。#914 の shoot.py の scaleroad・scalerail に 2 つだけ足して撮る。MIT License。

- 街が時間とともに建物を建て替えて、大きさ比べの家や店が別の建物になるので、撮る直前に確かめて建て直す。
- 道路の針葉樹は、荷役所のトラックに重ならない升 (166,102) へ移す。

リポジトリの直下で: python -X utf8 docs/records/2026-12-26_1270-screens/scale_shoot.py <検証環境> <ポート> <出力フォルダ> <scaleroad|scalerail>
"""
import sys

src = open("docs/records/2026-12-22_spec-screens/shoot.py", encoding="utf-8").read()
old = '("pak256_cedar", 163, 101)'
assert old in src
ns = {"__name__": "shoot"}
head, tail = src.replace(old, '("pak256_cedar", 166, 102)').split("with Game(")
exec(head, ns)
built, plain_house, plain_shot = [], ns["house"], ns["shot"]


def house(g, name, x, y):
    built.append((name, x, y))
    plain_house(g, name, x, y)


def wrong(g):
    return [(n, x, y) for n, x, y in built if g.sq(
        f"local b = square_x({x},{y}).get_ground_tile().find_object(mo_building); return b ? b.get_desc().get_name() : \"\"").strip() != n]


def shot(g, name, x, y, zoom=3, z=0):
    for _ in range(5):
        bad = wrong(g)
        if not bad:
            break
        for n, bx, by in bad:
            print("建て直す", n, bx, by, flush=True)
            g.sq(f"return command_x(tool_remover).work(player_x(1), coord3d({bx},{by},0))", player_nr=1)
            plain_house(g, n, bx, by)
        g.settle(25)
    print(name, "違う建物:", wrong(g), flush=True)
    plain_shot(g, name, x, y, zoom, z)


ns["house"], ns["shot"] = house, shot
exec("with Game(" + tail, ns)
