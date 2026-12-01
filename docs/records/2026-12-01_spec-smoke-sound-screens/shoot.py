"""煙の画面を撮る（#212 の記録）。MIT License。右側通行の地図。

リポジトリの直下で、先に tools/build.py と examples.py の good を流してから（Pillow が要る）:
    python -X utf8 docs/records/2026-12-01_spec-smoke-sound-screens/shoot.py <検証環境> <ポート> <scene> [--marker]
scene: plant（発電所。温帯と雪）・rail_ew・rail_ns（気動車の発車）・ship（運河と海の旅客船・貨物船）・truck（煙を付けた試しのトラック）。
--marker は、pak256 の煙を桃色の印（draw_smoke.py --marker）に入れ替えて撮る。
撮った連番は work/spec212/shots/ に置く。煙の出ているコマを開いて選ぶ（crop.py）。
右側通行にする操作は 2026-12-01_spec-gui-screens/shoot.py と同じ（設定の窓の座標は OTRP の最新版・画面 1600x900）。
MCP のクライアントは環境変数 MCP_CLIENT（docs/game-check.md）。
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
import game  # noqa: E402
from game import Game  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BOXES = {"drive_left": 135, "signals_on_left": 157}
ON, OFF = (96, 144, 184), (248, 248, 248)

ap = argparse.ArgumentParser()
ap.add_argument("env")
ap.add_argument("port", type=int)
ap.add_argument("scene", choices=("plant", "rail_ew", "rail_ns", "ship", "truck"))
ap.add_argument("--marker", action="store_true")
a = ap.parse_args()
OUT = os.path.abspath(os.path.join("work", "spec212", "shots"))
os.makedirs(OUT, exist_ok=True)
TAG = "_marker" if a.marker else ""


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def make_pak():
    """入れる pak のフォルダ。truck は examples.py の試しの車両を足す。--marker は煙の pak を印に入れ替える。"""
    pak = os.path.abspath(os.path.join("work", "spec212", "pak_" + a.scene + TAG))
    shutil.rmtree(pak, ignore_errors=True)
    game.install_pak(pak)
    if a.scene == "truck":
        shutil.copyfile("work/spec212/good/pak/example.vehicle_b.pak", os.path.join(pak, "example.vehicle_b.pak"))
    if a.marker:
        src = os.path.abspath(os.path.join("work", "spec212", "marker"))
        subprocess.run([sys.executable, "-X", "utf8", "objects/smoke/draw_smoke.py", "--marker", "--out", src], check=True)
        smoke = [n for n in os.listdir(pak) if "smoke" in n and n.endswith(".pak")]
        assert len(smoke) == 1, smoke
        subprocess.run(["makeobj", "pak256", os.path.join(pak, smoke[0]), "smoke.dat"], cwd=src, check=True)
    return pak


with Game(a.env, "flat_512_left_v64", a.port, pak_dir=make_pak(), simuconf_extra=["show_names = 0"]) as g:
    def cap(name):
        g.capture(os.path.join(OUT, name + ".png"))

    def right_hand():
        def settings():
            for attempt in range(8):
                if attempt % 3 == 0:
                    g.sq("gui.close_all_windows(); gui.open_dialog_tool(27); return 1")
                    time.sleep(2)
                time.sleep(1)
                box = g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y+","+w.bounds.h; return r')
                if not box:
                    continue
                wx, wy, wh = (int(v) for v in box.split(","))
                if wh < 600:
                    continue
                cap("setting")
                im = Image.open(os.path.join(OUT, "setting.png")).convert("RGB")
                if all(im.getpixel((wx + 14, wy + y)) in (ON, OFF) for y in BOXES.values()):
                    return im, wx, wy
            raise RuntimeError("設定の窓が読めない")

        im, wx, wy = settings()
        for y in BOXES.values():
            if im.getpixel((wx + 14, wy + y)) == ON:
                g.sq(f"gui.click({wx + 14}, {wy + y}); return 1")
                time.sleep(1.5)
        g.sq("gui.close_all_windows(); return 1")  # 本体は窓を閉じたときに値を入れる
        time.sleep(1.5)
        value = g.sq("return settings.get_drive_on_left()")
        print("drive_on_left", value)
        if value != "false":
            raise RuntimeError("右側通行に切り替わっていない")

    right_hand()

    def view(x, y, z=0):
        g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d({x},{y},{z})); return 1")

    def convoy(index):
        """index 番目の編成の (x, y, z, 速さ)。"""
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
        """編成の発車を、向き（heading(x, y)）ごとに 1 回ずつ、先頭を追いながら撮る。"""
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
                    cap(f"{label}_{d}{TAG}_{i:02d}")
                    time.sleep(step)
                done.add(d)
                print(label, d, "撮った（位置", x, y, z, "）")
            else:
                wait(lambda: convoy(index)[3] > 0 and (convoy(index)[0], convoy(index)[1]) != (x, y), 100)
                time.sleep(3)
        print("撮れなかった向き", wanted - done)

    def run(speed_seconds):
        g.settle(speed_seconds)
        g.sq("debug.set_game_speed(1); return 1")

    if a.scene == "plant":
        for label, ox in (("temperate", 60), ("snow", 300)):
            nut = read("tools/vehicle_check/road_stop_coal.nut").replace("OX <- 60;", f"OX <- {ox};")
            print(g.sq(nut, timeout=120))
            query = f"local f=factory_x({ox + 22},60); return f.input.Kohle.get_received()[0] + f.input.Kohle.get_received()[1]"
            g.sq("debug.set_game_speed(64); return 1")
            wait(lambda: g.sq(query).strip() != "0", 400, 5)
            g.sq("debug.set_game_speed(1); return 1")
            view(ox + 23, 61)
            for i in range(24):
                cap(f"plant_{label}{TAG}_{i:02d}")
                time.sleep(0.6)
    elif a.scene == "rail_ew":
        print(g.sq('OX <- 40; OY <- 130; WAY <- "ami_rail_ballast"; CITIES <- 0; CARS <- 1; TRAILER <- 1;\n'
                   + read("tools/vehicle_check/rail.nut"), timeout=120))
        run(10)
        departures(0, "rail", lambda x, y: "e" if x < 70 else "w", {"e", "w"})
    elif a.scene == "rail_ns":
        print(g.sq("OX <- 130; OY <- 40;\n" + read(os.path.join(HERE, "rail_ns.nut")), timeout=120))
        run(10)
        departures(0, "rail", lambda x, y: "s" if y < 70 else "n", {"s", "n"})
    elif a.scene == "ship":
        print(g.sq(read("tools/vehicle_check/ship.nut"), timeout=200))
        # 4 番目は運河の貨物船（ship.nut の船は 0 海の旅客船・1 海の貨物船・2 運河の旅客船）
        g.sq('local pl=player_x(0); local v=null; foreach (d in vehicle_desc_x.get_available_vehicles(wt_water)) '
             'if (d.get_name() == "pak256_cargo_ship") v=d; local depot=depot_x(85,105,0); '
             'depot.append_vehicle(pl, convoy_x(0), v); local l=depot.get_convoy_list(); local c=l[l.len()-1]; '
             'c.change_schedule(pl, schedule_x(wt_water, [schedule_entry_x(coord3d(74,104,0), 0, 0), '
             'schedule_entry_x(coord3d(97,104,0), 0, 0)])); depot.start_convoy(pl, c); return 1')
        run(10)
        departures(2, "ferry", lambda x, y: "e" if x < 85 else "w", {"e", "w"}, frames=12, step=0.25)
        departures(0, "ferry", lambda x, y: "s" if y < 86 else "n", {"s", "n"}, frames=12, step=0.25)
        departures(1, "cargo", lambda x, y: "s" if y < 86 else "n", {"s", "n"}, frames=12, step=0.25)
        departures(3, "cargo", lambda x, y: "e" if x < 85 else "w", {"e", "w"}, frames=12, step=0.25)
    else:
        nut = read("tools/vehicle_check/road_stop_coal.nut")
        nut = nut.replace('VEH <- "pak256_coal_truck"', 'VEH <- "example_smoke_truck_b"').replace("TRUCKS <- 2", "TRUCKS <- 1")
        print(g.sq(nut, timeout=120))
        run(10)
        departures(0, "truck", lambda x, y: "e" if x < 73 else "w", {"e", "w"}, frames=10, step=0.4)
