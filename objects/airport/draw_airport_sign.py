"""誘導路の一方通行の標識（路面の矢印）の絵と表を書き出す（docs/airport.md・#563）。MIT License。

obj: roadsign・waytype: air・single_way: 1。no_foreground: 1 で、矢印を飛行機の下に描く。
image[i] の i は標識の向き（0 = n・1 = s・2 = w・3 = e）で、通れるのはその反対の向き
（本体の roadsign_t::calc_mask が向きの側をふさぐ）。矢印は通れる向きを指す。

使い方（numpy と Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/airport/draw_airport_sign.py
"""
import importlib.util
import os
import sys

import numpy as np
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

pv = air.pv

NAME = "oneway_sign"
OUT = os.path.join(HERE, NAME)
# 矢印（単位はタイル）。中心線の両脇に 2 本（絵は自作。並べ方は #563、形と大きさは #931 の案 B、色は #940）。
# 中心線が黄色なので、矢印は白にして、細く暗い縁取りで舗装から浮かせる
COLOUR = (pv.WHITE_V, pv.WHITE_V, pv.WHITE_V - 4)
OUTLINE = (40, 40, 40)
OFFSETS = (-0.115, 0.115)  # 中心線からの矢印の中心のずれ
LENGTH, SHAFT, HEAD_W, HEAD_L = 0.48, 0.046, 0.125, 0.17
LINE = 0.009               # 縁取りの幅（約 0.24m。画面で 1〜2 画素）
# 標識の向き 0..3（n・s・w・e）ごとの、矢印が指す向き
POINTS = ["s", "n", "e", "w"]


def depth(point, u, v):
    """2 本の矢印の縁までの距離（タイル。中が正）。u・v は数か numpy の並び。"""
    a = {"s": v - 0.5, "n": 0.5 - v, "e": u - 0.5, "w": 0.5 - u}[point]   # 進む向き
    c = (u if point in "ns" else v) - 0.5
    neck, slope = LENGTH / 2 - HEAD_L, HEAD_W / 2 / HEAD_L
    out = -1.0
    for off in OFFSETS:
        x = abs(c - off)
        shaft = np.minimum(np.minimum(SHAFT / 2 - x, a + LENGTH / 2), neck + LINE / 2 - a)   # 頭と少し重ねて、付け根に縁取りを出さない
        head = np.minimum(a - neck, (slope * (LENGTH / 2 - a) - x) / np.hypot(1, slope))
        out = np.maximum(out, np.maximum(shaft, head))
    return out


def arrow_cell(point):
    """細かい点の平均で塗る。画素の半分以上が印（縁取りまで）なら塗る（半透明は作らない）。"""
    d = depth(point, pv.U, pv.V)
    on = (d > -LINE).astype(float)
    white = ((d > 0) * on)[..., None]
    cover = pv.shrink(on)
    rgb = pv.shrink((np.array(OUTLINE) * (1 - white) + np.array(COLOUR) * white) * on[..., None]) / np.maximum(cover, 1)[..., None]
    return pv.finish(rgb, cover >= pv.SS ** 2 / 2)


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
    up = tool_art.cursor_above(sheet(), [(0, i, 0, 0) for i in range(4)])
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
        f"cursor: {NAME}.1.1,0,{up}",  # 矢印に重ならないように上へ逃がす（tool_art.cursor_above。#1162）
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
