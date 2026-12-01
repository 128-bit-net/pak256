"""サイトの煙・音のページの dat の例を組んで、ゲームで読み込む確かめ（#212 の記録）。MIT License。

リポジトリの直下で、先に tools/build.py を流してから（Pillow が要る）:
    python -X utf8 docs/records/2026-12-01_spec-smoke-sound-screens/examples.py <検証環境> <ポート> <case>
case: good（例の組み立てと読み込み・走らせて撮る）、missing_vehicle（車両が指す煙の物が無い）、
missing_factory（産業が指す煙の物が無い。本体のエラーで止まると見込む）。
MCP のクライアントは環境変数 MCP_CLIENT（docs/game-check.md）。作業の物は work/spec212/ に置く。
"""
import os
import re
import shutil
import subprocess
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
import game  # noqa: E402
from game import Game  # noqa: E402

env, port, case = sys.argv[1], int(sys.argv[2]), sys.argv[3]
WORK = os.path.abspath(os.path.join("work", "spec212", case))
SRC, PAK = os.path.join(WORK, "src"), os.path.join(WORK, "pak")


def blocks(path):
    with open(path, encoding="utf-8") as f:
        return re.findall(r"^```\n(.*?)^```", f.read(), re.M | re.S)


smoke_obj, truck, plant = blocks("site/spec/smoke.md")
snd_vehicle, snd_factory = blocks("site/spec/sound.md")

shutil.rmtree(WORK, ignore_errors=True)
os.makedirs(SRC)
chimney = Image.open("objects/smoke/chimney.png").convert("RGBA")
sheet = Image.new("RGBA", (768, 256), (0, 0, 0, 0))
for i, frame in enumerate((0, 2, 4)):
    sheet.paste(chimney.crop((frame * 256, 0, frame * 256 + 256, 256)), (i * 256, 0))
sheet.save(os.path.join(SRC, "smoke.png"))
shutil.copyfile("objects/vehicle/road/coal_truck/coal_truck.png", os.path.join(SRC, "truck.png"))
Image.open("build/dat/industry/coal_chain/coal_power_plant.png").crop((0, 0, 256, 256)).save(os.path.join(SRC, "station.png"))

dats = {"vehicle": truck + snd_vehicle, "factory": plant + snd_factory}
if case == "good":
    dats["smoke"] = smoke_obj
    # pak256 の煙の名前を指す車両と、無い WAV を指す車両
    other = truck.replace("example_smoke_truck", "example_smoke_truck_b").replace("smoke=example_smoke", "smoke=pak256_smoke_diesel")
    dats["vehicle_b"] = other + "sound=example_missing.wav\n"
elif case == "missing_vehicle":
    del dats["factory"]
    dats["vehicle"] = truck.replace("smoke=example_smoke", "smoke=example_no_such_smoke")
elif case == "missing_factory":
    del dats["vehicle"]
    dats["factory"] = plant.replace("smoke=example_smoke", "smoke=example_no_such_smoke")

shutil.rmtree(PAK, ignore_errors=True)
game.install_pak(PAK)
shutil.copyfile("sound/pak256_truck.wav", os.path.join(PAK, "sound", "example_horn.wav"))
for name, text in dats.items():
    with open(os.path.join(SRC, name + ".dat"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    r = subprocess.run(["makeobj", "pak256", f"../pak/example.{name}.pak", name + ".dat"], cwd=SRC,
                       capture_output=True, text=True, errors="replace")
    bad = [ln for ln in (r.stdout + "\n" + r.stderr).splitlines() if ln.startswith(("Warning", "ERROR"))]
    print("makeobj", name, "exit", r.returncode, "警告・誤り", bad)
    if r.returncode or bad:
        sys.exit("makeobj が失敗")


def log_lines(g):
    out = []
    for name in ("simu.log", "game.log"):
        path = os.path.join(g.work, name)
        if os.path.exists(path):
            with open(path, "rb") as f:
                text = f.read().decode("utf-8", errors="replace")
            out += [f"{name}: {ln}" for ln in text.splitlines()
                    if re.search(r"example_|loaded sound \"pak256|no_such|[Ss]ound .* not found", ln)]
    return out


try:
    with Game(env, "flat_512_left_v64", port, pak_dir=PAK, sound="load", extra_args=("-log", "-debug", "3"),
              simuconf_extra=["show_names = 0"]) as g:
        print("起動した")
        for ln in log_lines(g):
            print(ln)
        if case in ("good", "missing_vehicle"):
            with open("tools/vehicle_check/road_stop_coal.nut", encoding="utf-8") as f:
                nut = f.read()
            nut = nut.replace('VEH <- "pak256_coal_truck"', 'VEH <- "example_smoke_truck"').replace("TRUCKS <- 2", "TRUCKS <- 1")
            if case == "good":
                nut = nut.replace('c(22, 0), "0050,pak256_coal_kraftwerk"', 'c(23, 1), "0050,example_power_station"')
                nut = nut.replace('c(22, 0), ""', 'c(23, 1), ""')
            print(g.sq(nut, timeout=120))
            if case == "good":
                g.sq("debug.set_game_speed(64); return 1")
                query = "local f=factory_x(83,61); return f.input.Kohle.get_received()[0] + f.input.Kohle.get_received()[1]"
                for _ in range(80):
                    if g.sq(query).strip() != "0":
                        break
                    time.sleep(5)
                print("石炭を受けた:", g.sq(query))
                g.sq("debug.set_game_speed(1); gui.set_zoom(3); gui.close_all_windows(); gui.jump(coord3d(84,61,0)); return 1")
                for i in range(16):
                    g.capture(os.path.join(WORK, f"plant_{i:02d}.png"))
                    time.sleep(0.6)
            else:
                g.settle(10)
                print("編成:", g.sq('local n=0; foreach (c in world.get_convoy_list()) n++; return n'))
except Exception as e:  # missing_factory は起動で止まるのが見込み
    print("例外:", str(e)[-900:])
