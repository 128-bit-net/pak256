"""鉄と木の産業 8 件の 4 向きを撮る台本（#1431）。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-28_iron-wood-directions-screens/shoot.py <検証環境> <ポート> <出力フォルダ> [night]
行 = 産業、列 = 置いた向き。夏と雪の 2 組を建てて 1 枚ずつ撮り、昼の実行では道のある街の中の場面も撮る。製鉄所の煙は smoke.py。
night を付けると夜の絵（夏の組だけ）。
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.abspath("tools"))
import game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
night = len(sys.argv) > 4
tag = "night" if night else "day"
os.makedirs(out, exist_ok=True)
# (名前, 一辺のタイル, 撮る範囲の高さ, 範囲の中の足元の位置)
OBJECTS = (("steel_mill", 4, 900, 0.68), ("iron_mine", 3, 640, 0.6), ("builders_yard", 2, 500, 0.6),
           ("builders_yard_1880", 2, 500, 0.6), ("forest_plantation", 3, 640, 0.6), ("furniture_factory", 2, 500, 0.6),
           ("furniture_store", 2, 500, 0.6), ("furniture_store_1900", 2, 500, 0.6))
X0, Y0, GAP = 40, 60, 8
SNOW_DX = 40
WIDTH = 1100      # 図の 1 升の幅（どの産業も同じ倍率で並べる）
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
        for row, (name, _, _, _) in enumerate(OBJECTS):
            for col in range(4):
                factory(g, *pos(row, col, snow), col, name)


def shot(g, x, y, w, size, ratio, path):
    """一辺 w の産業の真ん中を撮って size に切り出す（ratio は切り出しの中の足元の高さ）"""
    cx, cy = g.capture_at(path, x + w // 2, y + w // 2, 3)
    top = cy - int(size[1] * ratio)
    with Image.open(path) as img:
        return img.convert("RGB").crop((cx - size[0] // 2, top, cx + size[0] // 2, top + size[1]))


def town(g, full):
    """街の中の十字路: 同じ店を四つ角に、道を向く 4 通りで置き、まわりに街の建物を建てる"""
    pages = []
    for i, name in enumerate(("builders_yard", "builders_yard_1880", "furniture_store", "furniture_store_1900")):
        cx, cy = 50 + i * 20, 150
        g.city_road(cx - 6, cy, cx + 6, cy)
        g.city_road(cx, cy - 6, cx, cy + 6)
        # (左上の升, 向き)。向き 0 は +y、1 は +x、2 は -y、3 は -x の道を向く
        for dx, dy, n in ((-2, -2, 0), (-2, 1, 1), (1, 1, 2), (1, -2, 3)):
            factory(g, cx + dx, cy + dy, n, name)
        houses = ("shop", "store", "office", "warehouse", "shop", "store_round")
        spots = [(cx + d, cy + e) for d in (-5, -4, -3, 3, 4, 5) for e in (-1, 1)]
        spots += [(cx + e, cy + d) for d in (-5, -4, -3, 3, 4, 5) for e in (-1, 1)]
        for k, (x, y) in enumerate(spots):
            g.sq(f'return command_x(tool_build_house).work(player_x(1), {at(x, y)}, "1Apak256_{houses[k % len(houses)]}")', player_nr=1)
        pages.append((cx, cy))
    g.settle(5)
    sheet = Image.new("RGB", (1400 * 2, 720 * 2), (255, 255, 255))
    for i, (cx, cy) in enumerate(pages):
        px, py = g.capture_at(full, cx, cy, 3)
        with Image.open(full) as img:
            sheet.paste(img.convert("RGB").crop((px - 700, py - 420, px + 700, py + 300)), (1400 * (i % 2), 720 * (i // 2)))
    sheet.resize((2000, 1029), Image.LANCZOS).save(os.path.join(out, "town.png"))


with game.Game(env, "flat_1024_left_3", port, night=night, simuconf_extra=["show_names = 0"]) as g:
    build(g)
    g.settle(20)
    if night:
        g.pause_at_night()
    full = os.path.join(out, f"full-{port}.png")
    for snow in ((False,) if night else (False, True)):
        season = 'snow' if snow else 'summer'
        sheet = Image.new("RGB", (WIDTH * 4, sum(o[2] for o in OBJECTS)), (255, 255, 255))
        top = 0
        for row, (name, w, height, ratio) in enumerate(OBJECTS):
            for col in range(4):
                cell = shot(g, *pos(row, col, snow), w, (WIDTH, height), ratio, full)
                cell.save(os.path.join(out, f"{tag}-{season}-{name}-{col}.png"))
                sheet.paste(cell, (WIDTH * col, top))
            top += height
        sheet = sheet.resize((sheet.width // 2, sheet.height // 2), Image.LANCZOS)
        sheet.crop((0, 55, sheet.width, sheet.height)).save(os.path.join(out, f"{tag}-{season}.png"))   # 上端は道具バー
    if not night:
        town(g, full)
    os.remove(full)
