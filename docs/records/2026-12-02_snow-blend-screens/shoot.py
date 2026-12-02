"""#267: 雪の付いた絵（川の岸・歩道・AMI の道・街の建物・産業の敷地）が、暗くした雪の地面になじむかを、同じ場所で撮る。MIT License。

リポジトリの直下で（先に tools/build.py を流し、前と後の pak をそれぞれ別のフォルダに写しておく）:
    python -X utf8 docs/records/2026-12-02_snow-blend-screens/shoot.py <検証環境> <ポート> <pak のフォルダ> <出力フォルダ> <前か後の名札>

地図は flat_512_left_v64 の写し（x が 256 以上は雪の気候）。左側通行なので、設定の窓で右側通行に切り替えて確かめてから撮る
（切り替え方は 2026-12-02_wood-chain-screens/shoot.py と同じ）。場面は雪の気候の区画に置く。
- river: 川（直線・曲がり）。川の way を `tool_build_way` で直に敷く（地図の拡大で川を引かせなくてよい）
- roads: 歩道つきの街の道路・AMI の生活道路・一般道（十字）
- town: 街の建物を街の道路に面して並べる
- industry: 植林地・製材所・家具工場・家具店（#248）と炭鉱・発電所
- plateau: 2 段持ち上げた台地（気候を地形の後に雪へ塗る）の上に、道路・建物・産業
出力の log.txt に、置いた物と値を書く。
"""
import os
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, pak, out, tag = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]), os.path.abspath(sys.argv[4]), sys.argv[5]
os.makedirs(out, exist_ok=True)
BOX_Y = 135  # drive_left のチェックの、設定の窓の上端からの y（x は左端から 14）
ON, OFF = (96, 144, 184), (248, 248, 248)
YELLOW = (255, 230, 0)


def log(*a):
    line = " ".join(str(v) for v in a)
    print(line, flush=True)
    with open(os.path.join(out, f"log_{tag}.txt"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def at(x, y, z=0):
    return f"coord3d({x},{y},{z})"


# ---- 右側通行への切り替え（2026-12-02_wood-chain-screens/shoot.py と同じ） ----
def open_settings(g):
    shot = os.path.join(out, "_setting.png")
    for attempt in range(8):
        if attempt % 3 == 0:
            g.sq("gui.close_all_windows(); gui.open_dialog_tool(27); return 1")
        time.sleep(2.5)
        box = g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y+","+w.bounds.h; return r')
        if not box:
            continue
        wx, wy, wh = (int(v) for v in box.split(","))
        if wh < 600:
            continue
        g.capture(shot)
        value = Image.open(shot).convert("RGB").getpixel((wx + 14, wy + BOX_Y))
        if value in (ON, OFF):
            return wx, wy, value == ON
    raise RuntimeError("設定の窓が読めない")


def drive_right(g):
    wx, wy, left = open_settings(g)
    if left:
        g.sq(f"gui.click({wx + 14}, {wy + BOX_Y}); return 1")
        time.sleep(1.5)
    g.sq("gui.close_all_windows(); return 1")  # 本体は窓を閉じたときに値を入れる
    time.sleep(1.5)
    value = g.sq("return settings.get_drive_on_left()")
    log("drive_on_left:", value)
    if value != "false":
        raise RuntimeError("右側通行に切り替わっていない")
    os.remove(os.path.join(out, "_setting.png"))


# ---- 地形 ----
def grid(g, tool, x1, y1, x2, y2, level):
    r = g.sq(f'local r = ""; for (local x = {x1}; x <= {x2}; x++) for (local y = {y1}; y <= {y2}; y++) '
             f'{{ local e = command_x.{tool}(player_x(0), coord3d(x, y, {level})); if (e) r += x + "," + y + ":" + e + " " }} return r',
             timeout=280)
    if r:
        log(tool, (x1, y1, x2, y2, level), "->", r)


def tile_z(g, x, y):
    return int(g.sq(f"return square_x({x},{y}).get_ground_tile().z"))


# ---- 置く ----
def river(g):
    """川: 東西に 296〜305（y=201）、そこから北へ（x=305、y=201〜192）。溝を 1 段掘って、その底に川の way を敷く。"""
    grid(g, "grid_lower", 296, 200, 306, 203, 0)
    grid(g, "grid_lower", 304, 191, 306, 199, 0)  # 重ねて掘ると 2 段になり、川が敷けない
    return g.sq(f'local pl=player_x(0); local s=""; '
                f's+=command_x(tool_build_way).work(pl, {at(296, 201, -1)}, {at(305, 201, -1)}, "pak256_river_30")+" "; '
                f's+=command_x(tool_build_way).work(pl, {at(305, 201, -1)}, {at(305, 192, -1)}, "pak256_river_30")+" "; return s')


def roads(g, ox, oy):
    """十字。東西は歩道つきの街の道路（oy）と生活道路（oy+6）と一般道（oy+12）、南北は歩道つきの街の道路（ox+6）。"""
    log("city ew", g.city_road(ox, oy, ox + 12, oy))
    log("city ns", g.city_road(ox + 6, oy - 6, ox + 6, oy + 6))
    log("local", g.road(ox, oy + 6, ox + 12, oy + 6, "ami_road_local"))
    log("general", g.road(ox, oy + 12, ox + 12, oy + 12, "ami_road_general"))


def houses(g, ox, oy):
    names = ("pak256_house_small", "pak256_house_wide", "pak256_shop", "pak256_apartment", "pak256_office", "pak256_store")
    for i, name in enumerate(names):
        x = ox + 1 + 2 * i
        log("house", name, g.sq(f'return command_x(tool_build_house).work(player_x(1), {at(x, oy - 1)}, "10{name}")', player_nr=1),
            g.sq(f'return command_x(tool_build_house).work(player_x(1), {at(x, oy + 1)}, "10{name}")', player_nr=1))


def industry(g, ox, oy):
    chain = (("pak256_forest_plantation", 0, 0), ("pak256_sawmill", 6, 1), ("pak256_furniture_factory", 12, 1), ("pak256_furniture_store", 18, 1),
             ("pak256_coal_mine", 0, 8), ("pak256_coal_kraftwerk", 8, 8))
    code = ['local pl=player_x(0); local s="";',
            f's+=command_x(tool_build_way).work(pl, {at(ox, oy + 3)}, {at(ox + 22, oy + 3)}, "ami_road_local")+" ";']
    for name, x, y in chain:
        code.append(f's+=command_x(tool_build_factory).work(pl, {at(ox + x, oy + y)}, "0050,{name}")+" ";')
    log("industry", g.sq(" ".join(code) + " return s", timeout=60))


def plateau(g, ox, oy):
    """台地の上に、道路・街の建物・産業を置く。"""
    z = tile_z(g, ox + 6, oy + 6)
    log("台地の高さ", z)
    log("city", g.city_road(ox + 1, oy + 6, ox + 11, oy + 6, z=z))
    for i, name in enumerate(("pak256_house_wide", "pak256_shop", "pak256_apartment")):
        x = ox + 2 + 3 * i
        log("house", name, g.sq(f'return command_x(tool_build_house).work(player_x(1), {at(x, oy + 5, z)}, "10{name}")', player_nr=1))
    log("factory", g.sq(f'return command_x(tool_build_factory).work(player_x(0), {at(ox + 8, oy + 8, z)}, "0050,pak256_sawmill")'))


# ---- 撮る ----
def shot(g, x, y, name, zoom=3, z=0):
    g.sq(f"gui.set_zoom({zoom}); gui.close_all_windows(); gui.jump(coord3d({x},{y},{z})); return 1")
    time.sleep(3)
    path = os.path.join(out, f"{name}_{tag}.png")
    for _ in range(10):  # 実機のマウスが窓に乗ると、升の黄色い印（#265）が写ることがある。黄の画素を数えて、消えるまで撮り直す
        g.capture(path)
        im = Image.open(path).convert("RGB").crop((0, 60, 1600, 878))
        n = sum(c for c, px in im.getcolors(1 << 20) if px == YELLOW)
        if n == 0:
            return
        time.sleep(3)
    log("印が残った:", name)


SCENES = (
    ("river", 300, 198, 0),
    ("roads", 306, 230, 0),
    ("town", 306, 230, 0),
    ("industry", 311, 303, 0),
    ("plateau", 306, 346, None),
)

with Game(env, "flat_512_left_v64", port, work=os.path.join(out, f"_w_{tag}"), pak_dir=pak,
          simuconf_extra=["show_names = 0"]) as g:
    log("月（0 = 1 月）:", g.sq("return world.get_time().month"))  # 保存データは 1 月（冬）から始まる。settle で進めすぎない
    drive_right(g)
    # 地形を先に作る。気候は地形の後に塗る（地形を変えると高さで決まり直る）
    log("river", river(g))
    grid(g, "grid_raise", 300, 340, 313, 353, 0)
    grid(g, "grid_raise", 300, 340, 313, 353, 1)
    log("気候 arctic ->", g.climate(280, 180, 340, 360, "arctic", timeout=120))
    # 街の建物を置く道具は、近くに街が無いと置けない（docs/game-check.md）。場面から離れた所に街を足す
    for cx, cy in ((326, 236), (326, 346)):
        log("街", (cx, cy), g.sq(f'return command_x(tool_add_city).work(player_x(1), {at(cx, cy)})', player_nr=1))
    roads(g, 300, 230)
    houses(g, 300, 230)
    industry(g, 300, 300)
    z = 2
    plateau(g, 300, 340)
    g.settle(15)
    log("月（0 = 1 月）:", g.sq("return world.get_time().month"))
    time.sleep(3)
    for name, x, y, _ in SCENES:
        if name == "plateau":
            shot(g, x, y, name, z=2)
            shot(g, x, y, name + "_far", zoom=5, z=2)
        elif name == "industry":
            shot(g, x, y, name)
            shot(g, 316, 302, name + "2")   # 家具工場と家具店（x=312・318、y=301）
            shot(g, 305, 311, name + "3")   # 炭鉱と発電所（x=300・308、y=308）
        elif name == "river":
            shot(g, 300, 201, name, z=-1)
            shot(g, 305, 197, name + "_bend", z=-1)
        elif name == "roads":
            shot(g, 306, 230, name)
            shot(g, 306, 236, name + "2")
            shot(g, 306, 242, name + "3")
        else:
            shot(g, 303, 230, name)
            shot(g, 309, 230, name + "2")
    log("drive_on_left:", g.sq("return settings.get_drive_on_left()"))
    log("done")
if g.left_over:
    sys.exit(1)
