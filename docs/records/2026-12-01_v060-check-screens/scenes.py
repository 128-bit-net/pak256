"""#178 の場面の置き方。MIT License。flat_512_left_v64 の温帯（x<256）に、運び方ごとに y をずらして置く。

land: 飛行機（y=360〜368）→ バス・石炭のトラック・気動車（α0.3 の setup.nut。y=57〜110）→ 路面電車（y=150〜164）→
信号の周回（y=200〜208）→ モノレール（y=240〜322）。ship: tools/vehicle_check/ship.nut（x=40〜102、y=72〜105）。
"""
import re
import sys

from common import SETUP, SETUP_HEAD, VC, nut

sys.path.insert(0, VC)
import air_run  # noqa: E402

TREES = [(62, "pak256_zelkova"), (64, "pak256_birch"), (66, "pak256_cedar")]
AIR = {"AX": 60, "AY": 360, "BX": 150, "BY": 360, "LEN": 18}
TRAM = {"OX": 60, "OY": 150}


def air(g):
    head = "".join(f"{k} <- {v}; " for k, v in AIR.items()) + "\n"
    nut(g, f"{VC}/air.nut", head=head)
    # 空港ごとの街と住宅（air_run.HOUSES と同じ物。この 2 つの街だけがある時に流すので、change_size はほかの街に掛からない）
    print("[air cities]", g.sq(head + air_run.HOUSES, player_nr=1, timeout=90), flush=True)


def road_rail(g):
    print("[setup]", g.sq_file(SETUP, head=SETUP_HEAD, timeout=120).replace("\n", " | "), flush=True)
    for x, name in TREES:
        code = f'return command_x(tool_plant_tree).work(player_x(1), coord3d({x},66,0), "11,{name}")'
        print("[tree]", name, g.sq(code, player_nr=1), flush=True)


def tram(g, catenary):
    head = f"OX <- {TRAM['OX']}; OY <- {TRAM['OY']}; CARS <- 1; CATENARY <- {catenary};\n"
    nut(g, f"{VC}/tram.nut", head=head)
    nut(g, f"{VC}/tram_cities.nut", head=head, player_nr=1, ok=False)


def signal(g):
    with open(f"{VC}/signal.nut", encoding="utf-8") as f:
        code = f.read()
    code, n = re.subn(r"^OX <- 40; OY <- 60;.*$", 'OX <- 40; OY <- 200; WAY <- "ami_rail_ballast"; CARS <- 2; SIGNALS <- 1;',
                      code, count=1, flags=re.M)
    assert n == 1
    result = str(g.sq(code, timeout=120))
    print("[signal.nut]", result.replace("\n", " | "), flush=True)
    assert result.rstrip().endswith("ok")


def monorail(g):
    head = "OX <- 40; OY <- 240;\n"
    nut(g, f"{VC}/monorail.nut", head=head)
    nut(g, f"{VC}/monorail_city.nut", head=head, player_nr=1, ok=False)


def land(g, catenary):
    air(g)
    road_rail(g)
    tram(g, catenary)
    signal(g)
    monorail(g)


def ship(g):
    nut(g, f"{VC}/ship.nut")
