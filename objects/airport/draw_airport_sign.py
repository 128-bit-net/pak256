"""誘導路の一方通行の標識（路面の矢印）の絵と表を書き出す（docs/airport.md・#563）。MIT License。

obj: roadsign・waytype: air・single_way: 1。no_foreground: 1 で、矢印を飛行機の下に描く。
image[i] の i は標識の向き（0 = n・1 = s・2 = w・3 = e）で、通れるのはその反対の向き
（本体の roadsign_t::calc_mask が向きの側をふさぐ）。矢印は通れる向きを指す。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/airport/draw_airport_sign.py
"""
import importlib.util
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, *path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


air = _load("draw_airport", "draw_airport.py")
import tool_art  # noqa: E402（tools/。道を足すのは draw_buildings）

NAME = "oneway_sign"
OUT = os.path.join(HERE, NAME)
# 矢印（単位はタイル）。pak128 の路面の矢印と同じく中心線の両脇に 2 本（絵は自作。案A。#563）
COLOUR = air.EDGE_LINE
OFFSETS = (-0.10, 0.10)  # 中心線からの矢印の中心のずれ
LENGTH, SHAFT, HEAD_W, HEAD_L = 0.40, 0.030, 0.085, 0.13
# 標識の向き 0..3（n・s・w・e）ごとの、矢印が指す向き
POINTS = ["s", "n", "e", "w"]


def inside(a, c):
    """矢印の中心を原点に、進む向き a・直交 c の点が矢印の中か。"""
    tail, tip = -LENGTH / 2, LENGTH / 2
    neck = tip - HEAD_L
    if tail <= a <= neck:
        return abs(c) <= SHAFT / 2
    return neck < a <= tip and abs(c) <= HEAD_W / 2 * (tip - a) / HEAD_L


def colour_at(point, u, v):
    a = {"s": v - 0.5, "n": 0.5 - v, "e": u - 0.5, "w": 0.5 - u}[point]
    c = (u if point in "ns" else v) - 0.5
    return COLOUR if any(inside(a, c - off) for off in OFFSETS) else None


def arrow_cell(point):
    return air.ground_cell(lambda u, v: colour_at(point, u, v))


def sheet():
    """4 列 × 2 行。0 行 = 標識の向き n・s・w・e の絵、1 行 = 道具の絵（0 列）とカーソル（1 列）。"""
    out = Image.new("RGB", (air.CELL * 4, air.CELL * 2), air.CLEAR)
    for i, point in enumerate(POINTS):
        out.paste(arrow_cell(point), (i * air.CELL, 0))
    art = arrow_cell("s")
    out.paste(tool_art.tool_icon(art, air.ICON_BG, "oneway_sign"), (0, air.CELL))
    out.paste(tool_art.raised_apart(art), (air.CELL, air.CELL))
    return out


def table():
    lines = [
        "# 誘導路の一方通行の標識（路面の矢印）。この表と PNG は ../draw_airport_sign.py が書き出す（docs/airport.md）。",
        "obj: roadsign",
        "name: pak256_taxiway_oneway",
        f"copyright: {air.COPYRIGHT}",
        "waytype: air",
        "single_way: 1",
        "no_foreground: 1",
        "offset_left: 0",
        "intro_year: 1900",
        "cost: 500",
        "maintenance: 500",
        f'icon: "> {NAME}.1.0"',
        f"cursor: {NAME}.1.1",
        "image:            # 標識の向き n・s・w・e（通れるのは反対の向き）",
    ]
    lines += [f"  {i}: {NAME}.0.{i}" for i in range(4)]
    return "\n".join(lines) + "\n"


def main():
    os.makedirs(OUT, exist_ok=True)
    sheet().save(os.path.join(OUT, NAME + ".png"), optimize=True)
    with open(os.path.join(OUT, NAME + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(table())


if __name__ == "__main__":
    main()
