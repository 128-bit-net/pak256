"""8 向きの街の建物を、道が南・東・北・西と角 4 通りの升に 1 棟ずつ建て（向きは本体が選ぶ）、1 枚の図にする。MIT License。#1051。

    python -X utf8 tools/build.py
    python -X utf8 tools/layout_shot.py <検証環境> pak256_row_house pak256_house_small [--out 図.png] [--port 47878]

本体が選んだ番号を保存データ（xml）から読み、各コマに期待する番号と並べて書く。食い違いがあれば終了コード 1。
建物の正面（戸・通路）が道の側に出ているかは、図で見る。Pillow が要る。Windows の手元の検証環境だけで動く。
"""
import argparse
import os
import re
import shutil
import sys
import tempfile
import time

from PIL import Image, ImageDraw, ImageFont

import game

DIR = {"南": (0, 1), "東": (1, 0), "北": (0, -1), "西": (-1, 0)}
# 道の位置。順に配置の番号 0〜7 が選ばれる（tools/test_building_turns.py）
CASES = ("南", "東", "北", "西", "南東", "北東", "北西", "南西")
SAVE_SIZE = 1024   # flat_1024_left_3 の 1 辺
BUILDING = re.compile(rb"<gebaeude_t>.*?<!\[CDATA\[(.*?)\]\]>\s*<i16>(\d+)</i16>", re.S)
FONT = "C:/Windows/Fonts/meiryo.ttc"
W, H = 420, 400    # 1 コマ


def layouts_in_save(path, size=SAVE_SIZE):
    """xml の保存データから、建物の升 (x, y) → (名前, 配置の番号)（1×1 の建物）。"""
    with open(path, "rb") as f:
        parts = f.read().split(b"<planquadrat_t>")[1:]
    if len(parts) != size * size:
        raise RuntimeError(f"保存データの升の数が {len(parts)}（{size}×{size} でない）")
    out = {}
    for i, part in enumerate(parts):
        if b"<gebaeude_t>" in part:
            m = BUILDING.search(part)
            out[(i % size, i // size)] = (m.group(1).decode(), int(m.group(2)))
    return out


def plot(row, n):
    return 120 + n * 8, 120 + row * 8


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("env", help="検証環境のフォルダ")
    ap.add_argument("names", nargs="+", help="建物の dat の name（1×1 の 8 向きの物）")
    ap.add_argument("--out", default=os.path.join("build", "layout_shot.png"))
    ap.add_argument("--port", type=int, default=47878)
    a = ap.parse_args(argv)
    work = tempfile.mkdtemp(prefix="layout_shot_")
    shots = {}
    with game.Game(a.env, "flat_1024_left_3", a.port, simuconf_extra=["saveformat = xml", "show_names = 0"]) as g:
        g.sq("return command_x(tool_add_city).work(player_x(1), coord3d(200,200,0))", player_nr=1)
        for row, name in enumerate(a.names):
            for n, case in enumerate(CASES):
                x, y = plot(row, n)
                for c in case:
                    dx, dy = DIR[c]
                    if dx:
                        g.city_road(x + dx, y - 1, x + dx, y + 1)
                    else:
                        g.city_road(x - 1, y + dy, x + 1, y + dy)
                r = g.sq(f'local e = command_x(tool_build_house).work(player_x(1), coord3d({x},{y},0), "1A{name}"); '
                         'return e == null ? "ok" : e', player_nr=1)
                if r != "ok":
                    raise RuntimeError(f"{name} を建てられない（道が{case}）: {r}")
        g.wait_built()
        g.wait_month(6, speed=game.SHOT_MONTH_SPEED)  # 撮るのは自分で建てた建物だけ（街は撮る所から離れた升に作る）
        for row in range(len(a.names)):
            for n in range(len(CASES)):
                path = os.path.join(work, f"{row}_{n}.png")
                cx, cy = g.capture_at(path, *plot(row, n), 3)
                shots[row, n] = (path, cx, cy)
        g.sq('world.save_game("layout_shot"); return 1', timeout=120)
        time.sleep(10)
        layouts = layouts_in_save(os.path.join(g.work, "save", "layout_shot.sve"))

    font = ImageFont.truetype(FONT, 18)
    sheet = Image.new("RGB", (W * 4, (H + 8) * 2 * len(a.names)), (255, 255, 255))
    wrong = []
    for (row, n), (path, cx, cy) in shots.items():
        with Image.open(path) as img:
            cell = img.convert("RGB").crop((cx - W // 2, cy - 250, cx + W // 2, cy + 150))
        d = ImageDraw.Draw(cell)
        name, got = layouts.get(plot(row, n), (None, None))
        if (name, got) != (a.names[row], n):
            wrong.append(f"{a.names[row]} 道が{CASES[n]}: {name} の番号 {got}（期待 {n}）")
        d.rectangle((0, 0, W, 28), fill=(0, 0, 0))
        d.text((8, 2), f"道が{CASES[n]}・番号 {got}（期待 {n}）", font=font, fill=(255, 255, 255))
        # 画面の道の位置: 南 = 左下、東 = 右下、北 = 右上、西 = 左上
        for c, (pos, label) in {"南": ((20, 340), "道↙南"), "東": ((W - 90, 340), "道↘東"),
                                "北": ((W - 90, 40), "道↗北"), "西": ((20, 40), "道↖西")}.items():
            if c in CASES[n]:
                d.text(pos, label, font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        sheet.paste(cell, (W * (n % 4), (H + 8) * (2 * row + n // 4)))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    sheet.save(a.out)
    shutil.rmtree(work, ignore_errors=True)
    print(f"[layout_shot] {a.out} を書いた（{len(a.names)} 種）")
    for w in wrong:
        print("[layout_shot] 食い違い:", w)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
