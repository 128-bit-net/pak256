"""#1692 前の版（v0.26.0）の pak で空港の物を置いて保存し、今の pak で読んで、置いた物が残ることを見る台本。MIT License。

    python -X utf8 docs/records/2027-01-01_airport-small-fixes/oldmap.py <検証環境> <ポート> <v0.26.0 の build/pak> [--out work/1692]
"""
import argparse
import glob
import os
import shutil
import sys
import time

sys.path.insert(0, "tools")
import game  # noqa: E402

O = (100, 100)
AT = {(x, y) for x in range(-1, 11) for y in range(-1, 6)}
NAMES = """local s = ""; for (local y = %d; y < %d; y++) for (local x = %d; x < %d; x++) { local b = tile_x(x, y, 0).find_object(mo_building); local d = tile_x(x, y, 0).find_object(mo_depot_air); local w = tile_x(x, y, 0).find_object(mo_way); if (b != null) s += x + "," + y + "=" + b.get_desc().get_name() + ";"; if (d != null) s += x + "," + y + "=depot;" } return s"""


def names(g):
    return sorted(g.sq(NAMES % (O[1] - 1, O[1] + 6, O[0] - 1, O[0] + 11), timeout=60).split(";"))


def place(g, log):
    c = lambda x, y: f"coord3d({O[0] + x},{O[1] + y},0)"

    def run(label, body):
        out = g.sq(f'local e = {body}; return e == null ? "ok" : ("ERR " + e)', timeout=120)
        if out != "ok":
            log.append(f"失敗 {label}: {out}")

    def way(a, b):
        run("way", f'command_x(tool_build_way).work(player_x(0), {c(*a)}, {c(*b)}, "pak256_taxiway")')

    def stop(x, y, name):
        run(name, f'command_x(tool_build_station).work(player_x(0), {c(x, y)}, "{name}")')

    way((0, 4), (9, 4))
    for x in (1, 2):
        way((x, 3), (x, 4))
    for x in (1, 2):
        stop(x, 3, "pak256_airport")
    for x in (1, 2):
        stop(x, 2, "pak256_airport_terminal_wing,0")
    stop(3, 3, "pak256_airport_terminal,0")
    stop(5, 0, "pak256_hangar_3x3,0")   # 口の升 (6, 2) が空のうちに建てて、後から誘導路と車庫を入れる
    way((6, 2), (6, 4))
    out = g.sq('local d = null; foreach (b in building_desc_x.get_building_list(building_desc_x.depot)) '
               'if (b.get_name() == "pak256_hangar_3x3_bay") d = b; '
               f'return command_x.build_depot(player_x(0), {c(6, 2)}, d)', timeout=60)
    if out != "None":
        log.append(f"失敗 車庫: {out}")


def env_copy(env, sve, dest):
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(os.path.join(dest, "save"))
    shutil.copyfile(os.path.join(env, game.EXE), os.path.join(dest, game.EXE))
    for dll in glob.glob(os.path.join(env, "*.dll")):
        shutil.copyfile(dll, os.path.join(dest, os.path.basename(dll)))
    for d in game.ENV_DIRS:
        if os.path.isdir(os.path.join(env, d)):
            shutil.copytree(os.path.join(env, d), os.path.join(dest, d))
    shutil.copyfile(sve, os.path.join(dest, "save", "old1692.sve"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("port", type=int)
    ap.add_argument("oldpak")
    ap.add_argument("--out", default="work/1692")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    log = []
    work = os.path.abspath(os.path.join(a.out, "oldmap-prev"))
    with game.Game(a.env, "flat_1024_left_3", a.port, work=work, keep=True, pak_dir=a.oldpak) as g:
        place(g, log)
        before = names(g)
        g.capture_at(os.path.join(a.out, "oldmap-before.png"), O[0] + 5, O[1] + 2, 3)
        print("[save]", g.sq('world.save_game("old1692"); return 1', timeout=90))
        time.sleep(8)
    dest = os.path.abspath(os.path.join(a.out, "oldmap-env"))
    env_copy(a.env, os.path.join(work, "save", "old1692.sve"), dest)
    with game.Game(dest, "old1692", a.port) as g:
        after = names(g)
        g.capture_at(os.path.join(a.out, "oldmap-after.png"), O[0] + 5, O[1] + 2, 3)
    print("\n".join(log))
    print("前:", len(before), before)
    print("後:", len(after), after)
    print("同じ" if before == after else "違う")


if __name__ == "__main__":
    main()
