"""#1239: ../2026-12-24_site-screens/smoke_screens.py の出力先を work/1239/s/smoke/ にした写し。#922 のサイトの画面（smoke-screen-rail.png・smoke-screen-truck.png）の撮り直し。

#1048: ../2026-12-22_smoke-check/screens.py の出力先を work/1239/s/smoke/ にし、--marker（draw_smoke.py --marker の印の絵に差し替える）を足した物。MIT License。
検証環境は環境変数 SIM_ENV で渡す。撮った画面は同じフォルダの crop.py で切り抜いて組む。

2026-12-01_spec-smoke-sound-screens/shoot.py の発車の撮り方を、今の地図と自前の道に合わせた。
リポジトリの直下で: python -X utf8 docs/records/2026-12-24_site-screens/smoke_screens.py <ポート>
"""
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, "tools")
import game  # noqa: E402

ENV = os.environ["SIM_ENV"]
MARKER = "--marker" in sys.argv
OUT = os.path.abspath("work/1239/s/smoke/screens" + ("_marker" if MARKER else ""))
PAK = os.path.abspath("work/1239/s/smoke/pak" + ("_marker" if MARKER else ""))
port = int(sys.argv[1])
os.makedirs(OUT, exist_ok=True)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


# 試しのトラック（仕様の頁の例の dat に、pak256 の気動車の煙を付ける）
truck = re.findall(r"^```\n(.*?)^```", read("site/spec/smoke.md"), re.M | re.S)[1]
truck = truck.replace("example_smoke_truck", "example_smoke_truck_b").replace("smoke=example_smoke", "smoke=pak256_smoke_diesel")
src = os.path.abspath("work/1239/s/smoke/src_truck")
os.makedirs(src, exist_ok=True)
shutil.copyfile("objects/vehicle/road/coal_truck/coal_truck.png", os.path.join(src, "truck.png"))
with open(os.path.join(src, "truck.dat"), "w", encoding="utf-8", newline="\n") as f:
    f.write(truck)
shutil.rmtree(PAK, ignore_errors=True)
game.install_pak(PAK)
r = subprocess.run(["makeobj", "pak256", os.path.join(PAK, "example.truck.pak"), "truck.dat"], cwd=src, capture_output=True)
print((r.stdout + r.stderr).decode(errors="replace")[-400:])
assert r.returncode == 0
if MARKER:
    mk = os.path.abspath("work/1239/s/smoke/marker_src")
    subprocess.run([sys.executable, "-X", "utf8", "objects/smoke/draw_smoke.py", "--marker", "--out", mk], check=True)
    names = [n for n in os.listdir(PAK) if n.endswith("smoke.pak")]
    assert len(names) == 1, names
    r = subprocess.run(["makeobj", "pak256", os.path.join(PAK, names[0]), "smoke.dat"], cwd=mk, capture_output=True)
    print((r.stdout + r.stderr).decode(errors="replace")[-300:])
    assert r.returncode == 0

with game.Game(ENV, "flat_1024_left_3", port, drive="right", pak_dir=PAK, simuconf_extra=["show_names = 0"]) as g:
    def view(x, y, z=0):
        g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d({x},{y},{z})); return 1")

    def convoy(index):
        r = g.sq('local n=0; foreach (c in world.get_convoy_list()) { if (n == %d) { local p=c.get_pos(); '
                 'return p.x+" "+p.y+" "+p.z+" "+c.get_speed(); } n++; } return ""' % index)
        return tuple(int(v) for v in r.split())

    def wait(cond, timeout=300, step=0.15):
        end = time.time() + timeout
        while time.time() < end:
            if cond():
                return
            time.sleep(step)
        raise RuntimeError("待ちが時間切れ")

    def departures(index, label, heading, wanted, frames=10, step=0.4):
        done = set()
        for _ in range(8):
            if done >= wanted:
                return
            g.sq("debug.set_game_speed(8); return 1")
            wait(lambda: convoy(index)[3] == 0, 400, 0.1)
            g.sq("debug.set_game_speed(1); return 1")
            x, y, z, _s = convoy(index)
            d = heading(x, y)
            view(x, y, z)
            wait(lambda: convoy(index)[3] > 0, 300, 0.05)
            if d in wanted and d not in done:
                for i in range(frames):
                    x, y, z, _s = convoy(index)
                    view(x, y, z)
                    g.capture(os.path.join(OUT, f"{label}_{d}_{i:02d}.png"))
                    time.sleep(step)
                done.add(d)
                print(label, d, "撮った", x, y, flush=True)
            else:
                wait(lambda: convoy(index)[3] > 0 and (convoy(index)[0], convoy(index)[1]) != (x, y), 100)
                time.sleep(3)
        print("撮れなかった向き", wanted - done)

    print(g.sq('OX <- 40; OY <- 130; WAY <- "pak256_rail"; CITIES <- 0; CARS <- 1; TRAILER <- 1;\n'
               + read("tools/vehicle_check/rail.nut"), timeout=120))
    if MARKER:
        with open("tools/vehicle_check/ship.nut", encoding="utf-8") as f:
            print(g.sq(f.read(), timeout=200))
    ns = read("docs/records/2026-12-01_spec-smoke-sound-screens/rail_ns.nut")
    ns = ns.replace("ami_rail_ballast", "pak256_rail").replace("ami_rail_depot", "pak256_rail_depot")
    print(g.sq("OX <- 200; OY <- 40;\n" + ns, timeout=120))
    nut = read("tools/vehicle_check/road_stop_coal.nut")
    nut = nut.replace('VEH <- "pak256_coal_truck"', 'VEH <- "example_smoke_truck_b"').replace("TRUCKS <- 2", "TRUCKS <- 1")
    print(g.sq(nut, timeout=120))
    g.settle(30)
    if MARKER:
        departures(0, "rail", lambda x, y: "e" if x < 70 else "w", {"e", "w"})
        departures(5, "truck", lambda x, y: "e" if x < 73 else "w", {"e", "w"})
        departures(3, "ferry", lambda x, y: "e" if x < 85 else "w", {"e", "w"}, frames=12, step=0.25)
    else:
        departures(0, "rail", lambda x, y: "e" if x < 70 else "w", {"e", "w"})
        departures(1, "rail", lambda x, y: "s" if y < 70 else "n", {"s", "n"})
        departures(2, "truck", lambda x, y: "e" if x < 73 else "w", {"e", "w"})
if g.left_over:
    sys.exit(1)
