"""食料品店の 2 形をゲームで撮る台本（#1606）。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-30_food-store-art/shoot.py <検証環境> <ポート> <出力フォルダ> [年...]
年は省くと 1955・1965。年ごとに、昼（通りの場面・雪の台地・4 向き・1/2 の表示）と夜（通りの場面）を撮る。右側通行。
通りの場面は、南の道の北側に、街の建物・食料品店・街の建物・家具店・街の建物を並べる。
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.abspath("tools"))
import game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
years = [int(a) for a in sys.argv[4:]] or [1955, 1965]
os.makedirs(out, exist_ok=True)
PL = "player_x(0)"
# 年ごとの (食料品店, 家具店, 通りの街の建物)
SETS = {
    1955: ("pak256_food_store_1900", "pak256_furniture_store_1900",
           ("pak256_shop", "pak256_store", "pak256_house_small", "pak256_shop", "pak256_row_house")),
    1965: ("pak256_food_store", "pak256_furniture_store",
           ("pak256_shop", "pak256_store_round", "pak256_house_small", "pak256_shop", "pak256_house_flat_roof")),
}
# 温帯と雪の台地の通りの場面の左上
TEMPERATE, SNOW = (100, 100, 0), (612, 100, 8)
DIRS_Y = 116      # 4 向きの場面の行（温帯）


def street(g, origin, food, furniture, houses):
    ox, oy, z = origin
    at = lambda x, y: f"coord3d({x},{y},{z})"
    for y in (oy - 1, oy + 2):
        g.city_road(ox - 4, y, ox + 9, y, z=z)
    for x in (ox - 4, ox + 9):
        g.city_road(x, oy - 1, x, oy + 4, z=z)
    g.city_road(ox - 4, oy + 4, ox + 9, oy + 4, z=z)
    for name, x in ((food, ox), (furniture, ox + 3)):
        print("factory", name, g.sq(f'return command_x(tool_build_factory).work({PL}, {at(x, oy)}, "00200,{name}")', timeout=90))
    i = 0
    cells = [(x, y) for x in (ox - 3, ox - 2, ox - 1, ox + 2, ox + 5, ox + 6, ox + 7, ox + 8) for y in (oy, oy + 1)]
    cells += [(x, oy + 3) for x in range(ox - 3, ox + 9)]
    for x, y in cells:
        # 道の南の列は、店の前を隠さない低い戸建てだけ
        name = "pak256_house_small" if y == oy + 3 else houses[i % len(houses)]
        i += 1
        r = g.sq(f'return command_x(tool_build_house).work(player_x(1), {at(x, y)}, "1A{name}")', player_nr=1)
        if r != "None":
            print("house", name, x, y, r)


def directions(g, food):
    """食料品店を向き 0〜3 で並べる。まわりは道で囲む。"""
    for r in range(4):
        x = TEMPERATE[0] + 5 * r
        for y in (DIRS_Y - 1, DIRS_Y + 2):
            g.city_road(x - 1, y, x + 2, y)
        for dx in (x - 1, x + 2):
            g.city_road(dx, DIRS_Y - 1, dx, DIRS_Y + 2)
        print("dir", r, g.sq(f'return command_x(tool_build_factory).work({PL}, coord3d({x},{DIRS_Y},0), "0{r}200,{food}")', timeout=90))


def shot(g, name, x, y, zoom=3, box=(1200, 760)):
    path = os.path.join(out, "full.png")
    cx, cy = g.capture_at(path, x, y, zoom)
    with Image.open(path) as img:
        im = img.convert("RGB")
        left, top = max(0, cx - box[0] // 2), max(0, cy - box[1] // 2)
        im.crop((left, top, min(im.width, left + box[0]), min(im.height, top + box[1]))).save(os.path.join(out, name + ".png"))
    os.remove(path)


def build(g, year):
    food, furniture, houses = SETS[year]
    print("city", g.sq("return command_x(tool_add_city).work(player_x(1), coord3d(150,160,0))", player_nr=1))
    street(g, TEMPERATE, food, furniture, houses)
    street(g, SNOW, food, furniture, houses)
    directions(g, food)
    g.settle(30)


for year in years:
    for night in (False, True):
        print("==", year, "night" if night else "day", flush=True)
        with game.Game(env, "flat_1024_left_3", port, simuconf_extra=["show_names = 0"], drive="right",
                       start_year=year, night=night, port_range="47840-47859") as g:
            build(g, year)
            ox, oy, _ = TEMPERATE
            if night:
                g.pause_at_night()
                shot(g, f"{year}-street-night", ox + 2, oy + 1)
                continue
            shot(g, f"{year}-street-day", ox + 2, oy + 1)
            shot(g, f"{year}-street-snow", SNOW[0] + 2, SNOW[1] + 1)
            shot(g, f"{year}-street-half", ox + 2, oy + 1, zoom=6)
            for r in range(4):
                shot(g, f"{year}-dir{r}", ox + 5 * r, DIRS_Y, box=(640, 440))
