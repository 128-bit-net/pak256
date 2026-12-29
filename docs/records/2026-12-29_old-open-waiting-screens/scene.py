"""#1524 の場面（1930 年の街。1900 年の屋根なしのホームと待合室つきのホーム、列車、1950 年の替わり目、道具の並び、前の版との互換）。

リポジトリの直下から流す。先に `python -X utf8 tools/build.py`。
python -X utf8 docs/records/2026-12-29_old-open-waiting-screens/scene.py <検証環境> <ポート> <出力フォルダ> \
    <day|night|snow|stop|year1950|toolbar|toolbaroff|compat-save|compat-load> [前の版の pak]
"""
import glob
import os
import shutil
import sys
import time

ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "docs", "records", "2026-12-27_port-survey-screens"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import scene as S  # noqa: E402
from game import Game  # noqa: E402

ENV, PORT, OUT, MODE = os.path.abspath(sys.argv[1]), int(sys.argv[2]), os.path.abspath(sys.argv[3]), sys.argv[4]
OX, OY = 250, 140
HOMES = ["pak256_house_small", "pak256_house_porch", "pak256_house_wide", "pak256_house_veranda",
         "pak256_shop", "pak256_house_hip", "pak256_row_house", "pak256_house_annex"]
# 軌間ごと: (名前の頭, 線路, 車庫, waytype, 列車, 先頭の行 y)
GAUGES = (("", "pak256_rail", "pak256_rail_depot", "wt_rail",
           ["pak256_steam_loco_1900", "pak256_passenger_coach", "pak256_passenger_coach"], 0),
          ("narrow_", "pak256_narrow_rail", "pak256_narrow_rail_depot", "wt_narrowgauge",
           ["pak256_narrow_railcar", "pak256_narrow_railcar"], 9),
          ("wide_", "pak256_wide_rail", "pak256_wide_rail_depot", "wt_maglev",
           ["pak256_wide_railcar", "pak256_wide_railcar"], 18))
OLD = ("train_station_open_wood", "train_station_wait_wood")
NEW = ("train_station_open", "train_station_wait")


def both(kind, roof_both):
    return roof_both if kind == "ROOF" else kind.replace("_wood", "_both_wood") if kind.endswith("_wood") else kind + "_both"


def line(c, p, way, y, kinds):
    """y の線路に、屋根のホーム → 屋根なし → 屋根 → 待合 → 屋根 の 12 枚を並べる。"""
    op, wt = kinds
    seq = ["ROOF"] * 2 + [op] * 4 + ["ROOF"] + [wt] * 4 + ["ROOF"]
    c.way(-12, y, 12, y, way)
    return [(x, f"pak256_{p}{'train_station_wood' if k == 'ROOF' else k}") for x, k in zip(range(-6, 6), seq)]


def build(c, kinds, depots=True):
    for p, way, depot, wt, pax, y in GAUGES:
        for yy in (y, y + 2, y + 3):              # 片側、背中合わせの島
            for x, st in line(c, p, way, yy, kinds):
                c.stop(x, yy, st)
        c.way(-12, y + 5, 12, y + 5, way)         # 両側のホーム
        op, wait = (both(k, "") for k in kinds)
        roof = "train_station_both_wood"
        for x, k in zip(range(-6, 6), [roof] * 2 + [op] * 4 + [roof] + [wait] * 4 + [roof]):
            c.stop(x, y + 5, f"pak256_{p}{k}")
        if depots:
            for yy in (y, y + 2, y + 3, y + 5):
                c.depot(-12, yy, depot)
    # 南北の向き（標準軌）: 片側と両側
    for x, kindset, roof in ((15, kinds, "train_station_wood"),
                             (18, tuple(both(k, "") for k in kinds), "train_station_both_wood")):
        c.way(x, 0, x, 11, "pak256_rail")
        seq = [roof] + [kindset[0]] * 4 + [roof] + [kindset[1]] * 4 + [roof]
        for yy, k in zip(range(0, 11), seq):
            c.stop(x, yy, f"pak256_{k}")
    for y in (-3, -2, 8, 17, 26):
        for x in range(-9, 10):
            c.house(x, y, HOMES[(x * 3 + y) % len(HOMES)])


def trains(c):
    """片側・島の奥と手前・両側のそれぞれに、屋根なし（西側）と待合（東側）へ交互に止まる列車。"""
    for p, way, depot, wt, pax, y in GAUGES:
        for yy in (y, y + 2, y + 3, y + 5):
            c.convoy(f"{p}{yy}", (-12, yy), wt, pax, [(-2, yy, 0), (3, yy, 0)])


VIEWS = (("std-side", -3, 0, 3), ("std-side-wait", 3, 0, 3), ("std-island", -3, 3, 3), ("std-island-wait", 3, 3, 3),
         ("std-both", -3, 5, 3), ("std-both-wait", 3, 5, 3), ("std-end", 6, 2, 3),
         ("narrow", -3, 12, 3), ("narrow-wait", 3, 12, 3), ("wide", -3, 21, 3), ("wide-wait", 3, 21, 3),
         ("ns-open", 16, 3, 3), ("ns-wait", 16, 8, 3), ("all", 2, 8, 2))


def stopping(c):
    """屋根なし（西側）と待合（東側）に、西と東の車庫から来た列車を止めたままにする（満載を待つ）。"""
    for p, way, depot, wt, pax, y in GAUGES:
        for yy, x, start in ((y, -2, -12), (y + 2, 3, -12), (y + 3, -2, 12), (y + 5, 3, 12)):
            c.depot(start, yy, depot)
            c.convoy(f"{p}{yy}", (start, yy), wt, pax, [(x, yy, 100), (-x, yy, 0)])


def game(**kw):
    kw.setdefault("start_year", 1930)
    return Game(ENV, "flat_1024_left_3", PORT, drive="right", screensize="2560x1440", lang="ja",
                simuconf_extra=["show_names = 0"], **kw)


def shoot(g, ox, prefix):
    for label, x, y, zoom in VIEWS:
        g.capture_at(os.path.join(OUT, f"{prefix}-{label}.png"), ox + x, OY + y, zoom)


def toolbars(g, tag):
    for x in (216, 264, 312, 360, 408, 456, 504):
        g.sq(f"gui.click({x}, 24); return 1")
        time.sleep(3)
        g.capture(os.path.join(OUT, f"toolbar-{x}-{tag}.png"))
        g.sq(f"gui.click({x}, 24); return 1")
        time.sleep(2)


def ctx(g, ox, z):
    c = S.Ctx(g, ox, OY, z, 99)
    c.zz = lambda x, y: z
    g.sq(f'return command_x(tool_add_city).work(player_x(1), coord3d({ox - 60},{OY - 60},{z}))', player_nr=S.PUB)
    return c


def main():
    os.makedirs(OUT, exist_ok=True)
    if MODE == "toolbaroff":
        with game(start_year=None) as g:
            toolbars(g, "off")
        return
    if MODE == "toolbar":
        with game(start_year=1949, step_year=True) as g:
            toolbars(g, "1949")
            g.step_years(1)
            toolbars(g, "1950")
        return
    if MODE == "compat-save":
        with game(pak_dir=sys.argv[5], start_year=1900, work=os.path.join(OUT, "_compat"), keep=True) as g:
            c = S.Ctx(g, OX, OY, 0, 99)
            c.zz = lambda x, y: 0
            for p, way, depot, wt, pax, y in GAUGES:
                c.way(-12, y, 12, y, way)
                for x in range(-6, 6):
                    c.stop(x, y, f"pak256_{p}{NEW[0] if x < 0 else NEW[1]}")
                c.way(-12, y + 5, 12, y + 5, way)
                for x in range(-6, 6):
                    c.stop(x, y + 5, f"pak256_{p}{NEW[0] if x < 0 else NEW[1]}_both")
            g.settle(60)
            print("\n".join(c.log))
            shoot(g, OX, "compat-before")
            print(g.sq('world.save_game("c1524"); return 1', timeout=120))
        return
    if MODE == "compat-load":
        work = os.path.join(OUT, "_compat")
        env2 = os.path.join(OUT, "_env2")
        shutil.rmtree(env2, ignore_errors=True)
        os.makedirs(os.path.join(env2, "save"))
        for n in os.listdir(ENV):
            src = os.path.join(ENV, n)
            if n == "addons" or n.startswith(("pak", "save")):
                continue
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(env2, n))
            elif not n.endswith(".xml"):
                shutil.copy(src, env2)
        shutil.copy(glob.glob(os.path.join(work, "save", "c1524*"))[0], os.path.join(env2, "save", "c1524.sve"))
        with Game(env2, "c1524", PORT, screensize="2560x1440", lang="ja", rewrite_roads=False,
                  simuconf_extra=["show_names = 0"]) as g:
            time.sleep(5)
            shoot(g, OX, "compat-after")
        return

    snow, night = MODE == "snow", MODE == "night"
    ox, z = (OX + S.SNOW_X, S.SNOW_Z) if snow else (OX, 0)
    kw = {"night": night}
    if MODE == "year1950":
        kw.update(start_year=1949, step_year=True)
    with game(**kw) as g:
        c = ctx(g, ox, z)
        build(c, OLD, depots=MODE != "stop")
        if MODE == "year1950":
            g.step_years(1)
            c.way(-4, 30, 6, 30, "pak256_rail")
            for x, k in zip(range(-4, 6), [NEW[0]] * 3 + [NEW[1]] * 3 + ["train_station_open_both"] * 2 + ["train_station_wait_both"] * 2):
                c.stop(x, 30, f"pak256_{k}")
            g.settle(60)
            print("\n".join(c.log))
            g.capture_at(os.path.join(OUT, "year1950-new.png"), ox, OY + 30, 3)
            g.capture_at(os.path.join(OUT, "year1950-kept.png"), ox - 3, OY + 1, 3)
            return
        g.settle(90)
        stopping(c) if MODE == "stop" else trains(c)
        g.wait_month(0 if snow else 6)
        g.settle(45)
        time.sleep(5)
        print("\n".join(c.log))
        if night:
            g.pause_at_night(ox, OY + 4)
        shoot(g, ox, MODE)


if __name__ == "__main__":
    main()
