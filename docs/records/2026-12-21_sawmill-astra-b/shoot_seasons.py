"""#832 産業 5 つの季節の確かめ（作業用）。草の土地の冬・夏と雪の土地の冬を撮る。MIT License。"""
import os, sys, time
from PIL import Image
sys.path.insert(0, "tools")
from game import Game
env, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
os.makedirs(out, exist_ok=True)
SAVE = "flat_1024_left_3"
OY = 100
# (名前, x, y, 一辺, 3x3 なら中心へ +1)
FACT = (("pak256_forest_plantation", 0, 0, 3), ("pak256_sawmill", 6, 1, 2), ("pak256_furniture_factory", 12, 1, 2),
        ("pak256_furniture_store", 18, 1, 2), ("pak256_coal_kraftwerk", 24, 0, 3))
def at(x, y, z=0): return f"coord3d({x},{y},{z})"
def p(n): return os.path.join(out, n + ".png")
def place(g, ox, z):
    code = ['local pl=player_x(0); local s="";',
            f's+=command_x(tool_build_way).work(pl, {at(ox-2,OY+4,z)}, {at(ox+30,OY+4,z)}, "pak256_road_city")+"|";']
    for n, x, y, _ in FACT:
        code.append(f's+=command_x(tool_build_factory).work(pl, {at(ox+x,OY+y,z)}, "0050,{n}")+"|";')
    code.append(f's+=command_x(tool_add_city).work(pl, {at(ox+14,OY+12,z)})+"|";')
    for i, n in enumerate(("pak256_house_small", "pak256_apartment") * 3):
        code.append(f's+=command_x(tool_build_house).work(pl, {at(ox+2+i*5,OY+6,z)}, "00{n}")+"|";')
    print("place:", g.sq(" ".join(code) + " return s", timeout=60))
def shoot(g, ox, z, tag):
    print(tag, "month", g.month())
    g.sq(f"gui.close_all_windows(); gui.set_zoom(7); gui.jump({at(ox+14,OY+4,z)}); return 1"); time.sleep(1.5)
    g.capture(p(tag + "_overview"))
    files = []
    for i, (n, x, y, s) in enumerate(FACT):
        d = 1 if s == 3 else 0
        g.sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump({at(ox+x+d,OY+y+d,z)}); return 1"); time.sleep(1.2)
        f = p(f"{tag}_c{i}"); g.capture(f)
        box = (496, 274, 1296, 780) if s == 3 else (496, 354, 1296, 860)
        Image.open(f).convert("RGB").crop(box).resize((400, 253)).save(f); files.append(f)
    o = Image.new("RGB", (1200, 506), (255, 255, 255))
    for i, f in enumerate(files): o.paste(Image.open(f), ((i % 3) * 400, (i // 3) * 253)); os.remove(f)
    o.save(p(tag + "_closeups"))
with Game(env, SAVE, port, simuconf_extra=["show_names = 0"]) as g:
    place(g, 100, 0); place(g, 612, 8)
    g.settle(10)
    shoot(g, 100, 0, "grass_winter"); shoot(g, 612, 8, "snow_winter")
    g.wait_month(6)  # 7 月
    time.sleep(3)
    shoot(g, 100, 0, "grass_summer"); shoot(g, 612, 8, "snow_summer")
