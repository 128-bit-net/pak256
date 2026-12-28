"""鉄と木の産業 8 件の 4 向きを撮る台本（#1431）。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-28_iron-wood-directions-screens/shoot.py <検証環境> <ポート> <出力フォルダ> [night]
行 = 産業、列 = 置いた向き。夏と雪の 2 組を建てて 1 枚ずつ撮り、昼の実行では道のある街の中の場面と、製鉄所の煙の動く絵も撮る。
night を付けると夜の絵（夏の組だけ）。
"""
import os
import sys
import time

from PIL import Image

sys.path.insert(0, os.path.abspath("tools"))
import game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
night = len(sys.argv) > 4
tag = "night" if night else "day"
os.makedirs(out, exist_ok=True)
# (名前, 一辺のタイル, 撮る範囲)
OBJECTS = (("steel_mill", 4, (1100, 760)), ("iron_mine", 3, (860, 600)), ("builders_yard", 2, (600, 460)),
           ("builders_yard_1880", 2, (600, 460)), ("forest_plantation", 3, (860, 600)), ("furniture_factory", 2, (600, 460)),
           ("furniture_store", 2, (600, 460)), ("furniture_store_1900", 2, (600, 460)))
X0, Y0, GAP = 40, 60, 8
SNOW_DX = 40
CELL = (860, 600)       # 図の 1 升（どの産業も中央に置き、同じ倍率で並べる）
PL = "player_x(0)"


def at(x, y):
    return f"coord3d({x},{y},0)"


def pos(row, col, snow):
    return X0 + col * GAP + (SNOW_DX if snow else 0), Y0 + row * GAP


def factory(g, x, y, n, name):
    r = g.sq(f'return command_x(tool_build_factory).work({PL}, {at(x, y)}, "0{n}200,pak256_{name}")')
    if r not in ("", "null", "OK"):
        print(name, n, (x, y), "->", r)


def build(g):
    g.sq(f"return command_x(tool_add_city).work(player_x(1), {at(200, 200)})", player_nr=1)
    g.climate(X0 + SNOW_DX - 3, Y0 - 3, X0 + SNOW_DX + 4 * GAP, Y0 + len(OBJECTS) * GAP, "arctic")
    for snow in ((False,) if night else (False, True)):
        for row, (name, _, _) in enumerate(OBJECTS):
            for col in range(4):
                factory(g, *pos(row, col, snow), col, name)


def shot(g, x, y, w, box, path):
    """一辺 w の産業の真ん中を撮って box に切り出す"""
    cx, cy = g.capture_at(path, x + w // 2, y + w // 2, 3)
    with Image.open(path) as img:
        cell = img.convert("RGB").crop((cx - box[0] // 2, cy - box[1] * 3 // 5, cx + box[0] // 2, cy + box[1] * 2 // 5))
    return cell


def town(g, full):
    """道のある街の中: 店 3 種を、向きごとに道の脇へ置く"""
    names = ("builders_yard", "builders_yard_1880", "furniture_store", "furniture_store_1900")
    tx, ty = 40, 140
    for row, name in enumerate(names):
        for col in range(4):
            x, y = tx + col * 5, ty + row * 5
            g.city_road(x - 1, y - 1, x + 2, y - 1) if col == 2 else None
            g.city_road(x - 1, y + 2, x + 2, y + 2) if col == 0 else None
            g.city_road(x + 2, y - 1, x + 2, y + 2) if col == 1 else None
            g.city_road(x - 1, y - 1, x - 1, y + 2) if col == 3 else None
            factory(g, x, y, col, name)
    g.settle(5)
    sheet = Image.new("RGB", (700 * 4, 500 * len(names)), (255, 255, 255))
    for row in range(len(names)):
        for col in range(4):
            sheet.paste(shot(g, tx + col * 5, ty + row * 5, 2, (700, 500), full), (700 * col, 500 * row))
    sheet.thumbnail((2000, 2000))
    sheet.save(os.path.join(out, "town.png"))


with game.Game(env, "flat_1024_left_3", port, night=night, simuconf_extra=["show_names = 0"]) as g:
    build(g)
    g.settle(20)
    if night:
        g.pause_at_night()
    full = os.path.join(out, f"full-{port}.png")
    for snow in ((False,) if night else (False, True)):
        sheet = Image.new("RGB", (CELL[0] * 4, CELL[1] * len(OBJECTS)), (255, 255, 255))
        for row, (name, w, box) in enumerate(OBJECTS):
            for col in range(4):
                cell = shot(g, *pos(row, col, snow), w, box, full)
                cell.save(os.path.join(out, f"{tag}-{'snow' if snow else 'summer'}-{name}-{col}.png"))
                sheet.paste(cell, (CELL[0] * col + (CELL[0] - box[0]) // 2, CELL[1] * row + (CELL[1] - box[1]) // 2))
        sheet.resize((sheet.width // 2, sheet.height // 2), Image.LANCZOS).save(os.path.join(out, f"{tag}-{'snow' if snow else 'summer'}.png"))
    if not night:
        town(g, full)
        for col in range(4):                  # 製鉄所の煙（向きごと）
            x, y = pos(0, col, False)
            g.jump(x + 2, y + 2, 3)
            cx, cy = g.jump(x + 2, y + 2, 3)
            frames = []
            for _ in range(12):
                time.sleep(0.3)
                g.capture(full)
                with Image.open(full) as img:
                    frames.append(img.convert("RGB").crop((cx - 500, cy - 460, cx + 500, cy + 300)))
            frames[0].save(os.path.join(out, f"smoke-{col}.gif"), save_all=True, append_images=frames[1:], duration=300, loop=0)
    os.remove(full)
