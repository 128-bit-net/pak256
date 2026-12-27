"""街の店・事務所・倉庫・市役所の 4 向きを撮る台本（#1432）。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-28_town-directions-screens/shoot.py <検証環境> <ポート> <出力フォルダ> [night]
行 = 建物、列 = 道の向き（南・東・北・西）。夏と雪の 2 組を建て、1 枚ずつ撮る。night を付けると夜の絵。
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
NAMES = ("office", "office_brick", "office_stone", "store", "store_round", "store_terrace", "factory", "warehouse", "townhall")
SIDES = (("s", 0, 1), ("e", 1, 0), ("n", 0, -1), ("w", -1, 0))
X0, Y0, GAP = 60, 100, 5
SNOW_DX = 30                        # 雪の組は右へ
BOX = (460, 420)


def pos(row, col, snow):
    return X0 + col * GAP + (SNOW_DX if snow else 0), Y0 + row * GAP


def build(g):
    g.sq("return command_x(tool_add_city).work(player_x(1), coord3d(200,200,0))", player_nr=1)   # 街が無いと住宅・商業・工業を置けない
    g.climate(X0 + SNOW_DX - 2, Y0 - 2, X0 + SNOW_DX + 4 * GAP, Y0 + len(NAMES) * GAP, "arctic")
    for snow in (False, True):
        for row, name in enumerate(NAMES):
            for col, (_, dx, dy) in enumerate(SIDES):
                x, y = pos(row, col, snow)
                if dx:
                    g.city_road(x + dx, y - 1, x + dx, y + 1)
                else:
                    g.city_road(x - 1, y + dy, x + 1, y + dy)
                r = g.sq(f'return command_x(tool_build_house).work(player_x(1), coord3d({x},{y},0), "1Apak256_{name}")', player_nr=1)
                if r not in ("", "null", "OK"):
                    print(name, col, snow, "->", r)


with game.Game(env, "flat_1024_left_3", port, night=night, simuconf_extra=["show_names = 0"]) as g:
    build(g)
    g.settle(10)
    if night:
        g.pause_at_night()
    full = os.path.join(out, f"full-{port}.png")
    for snow in (False, True):
        sheet = Image.new("RGB", (BOX[0] * 4, BOX[1] * len(NAMES)), (255, 255, 255))
        for row in range(len(NAMES)):
            for col in range(4):
                x, y = pos(row, col, snow)
                cx, cy = g.capture_at(full, x, y, 3)
                with Image.open(full) as img:
                    cell = img.convert("RGB").crop((cx - BOX[0] // 2, cy - BOX[1] * 3 // 4, cx + BOX[0] // 2, cy + BOX[1] // 4))
                sheet.paste(cell, (BOX[0] * col, BOX[1] * row))
        sheet.save(os.path.join(out, f"{tag}-{'snow' if snow else 'summer'}.png"))
    os.remove(full)
