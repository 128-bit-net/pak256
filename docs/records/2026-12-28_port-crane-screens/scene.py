"""#1393 港の荷役クレーンの場面。#1391 の場面（records/2026-12-28_port-yard-screens/scene.py）の港に、クレーンを置く。MIT License。

    python -X utf8 docs/records/2026-12-28_port-crane-screens/scene.py <検証環境> <ポート> --form back|quay [--snow] [--night] [--views all:3,all:6]
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join("docs", "records", "2026-12-28_port-yard-screens"))
sys.path.insert(0, os.path.join("docs", "records", "2026-12-27_port-survey-screens"))
sys.path.insert(0, "tools")
import importlib.util  # noqa: E402
from game import Game  # noqa: E402


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


S = load("survey_scene", os.path.join("docs", "records", "2026-12-27_port-survey-screens", "scene.py"))
sys.modules["scene"] = S
Y = load("yard_scene", os.path.join("docs", "records", "2026-12-28_port-yard-screens", "scene.py"))
CRANE = "pak256_cargo_yard_crane"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("port", type=int)
    ap.add_argument("--form", choices=("back", "quay", "dirs"), required=True)
    ap.add_argument("--snow", action="store_true")
    ap.add_argument("--night", action="store_true")
    ap.add_argument("--out", default="work/port-crane")
    ap.add_argument("--views", default="all:3,all:6")
    a = ap.parse_args()
    ox, oy, flat_until, x0, x1, whole = 250, 130, 14, -18, 30, (6, -3)
    dx, z = (S.SNOW_X, S.SNOW_Z) if a.snow else (0, 0)
    if a.form == "back":
        # FRONT は x=-1 から。上屋のある岸壁の後ろ（x=1）と、上屋の無い岸壁の後ろ（x=6）
        Y.FRONT[2] = CRANE
        Y.FRONT[7] = CRANE
    elif a.form == "dirs":
        for x, d in ((2, 0), (5, 1), (7, 2), (10, 3)):   # FRONT は x=-1 から。向きを指定して、コンテナ・荷の間に置く
            Y.FRONT[x + 1] = f"{CRANE},{d}"
    else:
        Y.QUAYS[2] = "pak256_quay_crane"   # 上屋のある岸壁の間
        Y.QUAYS[6] = "pak256_quay_crane"   # 上屋の無い所（貨物船が停まる隣）
    tag = a.form + ("-snow" if a.snow else "") + ("-night" if a.night else "-day")
    os.makedirs(a.out, exist_ok=True)
    with Game(a.env, "flat_1024_left_3", a.port, night=a.night, drive="right", screensize="2560x1440",
              simuconf_extra=["show_names = 0"]) as g:
        c = S.Ctx(g, ox + dx, oy, z, flat_until)
        S.terraform(c, x0, x1, 18, flat_until)
        if a.snow:
            g.climate(c.ox + x0, c.oy - 20, c.ox + x1, c.oy - 2, "arctic", z=z)
            g.climate(c.ox + flat_until, c.oy - 1, c.ox + x1, c.oy - 1, "arctic", z=z)
        g.sq(f'return command_x(tool_add_city).work(player_x(1), coord3d({ox + dx + 150},{oy + 150},{z}))', player_nr=S.PUB)
        Y.build(c, True, False)
        g.settle(70)
        g.wait_month(0 if a.snow else 6)
        time.sleep(8)
        print("\n".join(c.log))
        if a.night:
            g.pause_at_night(c.ox + whole[0], c.oy + whole[1])
        for view in a.views.split(","):
            label, zoom = view.split(":")[:2]
            g.capture_at(os.path.join(a.out, f"{tag}-z{zoom}.png"), c.ox + whole[0], c.oy + whole[1], int(zoom))


if __name__ == "__main__":
    main()
