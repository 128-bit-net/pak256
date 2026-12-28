#!/usr/bin/env python3
"""駅・停留所・港・空港の建物のカーソル（<物>_cursor.png）を、置き場のシートから組む。MIT License。

建物の dat に `cursor=` が無いと、その道具を選んでも地図にカーソルの絵が出ない（#1162）。
カーソルは、表（.yaml）の夏の絵（backimage・frontimage）の、向き 1 つ・升 1 つ（layout_of・tile_of）を、置く絵と同じ順に重ね、
置き場の表には `cursor: <物>_cursor.0.0,0,-16`（値は cursor_value） と書き、道具のカーソルが下へ 16px ずれる分を位置指定で打ち消す（site/spec/gui.md の「カーソル」）。Blender は使わない。
シート（描き直した PNG）や表を直したら流し直す（流し忘れは tools/test_station_cursors.py が落ちる）。

    python -X utf8 tools/station_cursors.py          全部
    python -X utf8 tools/station_cursors.py --check  書かずに、今の PNG と違う物を一覧にする
"""
import argparse
import functools
import glob
import os
import re
import sys

import yaml
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import specialcolors  # noqa: E402
CELL = 256
CLEAR = (231, 255, 255)  # makeobj の透明の色
DOWN = 16  # 道具のカーソルは地面の位置より 16px 下に描かれる
TYPES = ("stop", "extension", "depot", "dock", "habour")  # 道具で建てる建物の type
DIRS = ("objects/station", "objects/airport")
# 向き。まわりに何も無い所に建てた形にする。向きが 8 通り以上の停留所・駅（道路・線路など。貨物の駅も）は 6（両端）、
# 向きが 16 通りの港（large_berth）は 15（水が南で、両脇が開く。ports/layout.py）、ほかは 0
ALONE = 6
ALONE_HARBOUR = 15
REF_RE = re.compile(r"^(?:>\s*)?([\w\-]+)\.(\d+)\.(\d+)(?:,\s*(-?\d+)\s*,\s*(-?\d+))?$")


def tables():
    """(表のパス, 物) の並び。道具で建てる建物だけ。"""
    for base in DIRS:
        for path in sorted(glob.glob(os.path.join(ROOT, base, "*", "*.yaml"))):
            with open(path, encoding="utf-8") as f:
                data = yaml.safe_load(f)
            for obj in data if isinstance(data, list) else [data]:
                if obj.get("obj") == "building" and obj.get("type") in TYPES:
                    yield path, obj


def name_of(path):
    return os.path.splitext(os.path.basename(path))[0]


def layout_of(path, obj):
    layouts = int(str(obj["dims"]).split(",")[2])
    if obj.get("type") == "stop" and layouts >= 8:
        return ALONE
    if name_of(path) == "cargo_yard_crane":  # 腕が奥を向く 0・1 は上の段にはみ出し、カーソルのセルに収まらない。手前を向く 2 を使う
        return 2
    return ALONE_HARBOUR if obj.get("type") == "habour" and layouts == 16 else 0


def tile_of(obj):
    """絵を出す升 (x, y)。付属の建物は、向きが自動のとき本体が最初に試す置き方で押した升になる (0, 奥行き-1)
    （simtool.cc の tool_build_station_t）。ほかは (0, 0)。"""
    return (0, int(str(obj["dims"]).split(",")[1]) - 1) if obj.get("type") == "extension" else (0, 0)


def cursor_value(path, obj):
    """表に書く `cursor:` の値。絵の元の位置指定（高架の駅の ,0,12 など）に、道具のカーソルが下がる 16px を打ち消す分を足す。"""
    x, y = compose(path, obj)[1]
    return f"{name_of(path)}_cursor.0.0,{x},{y - DOWN}"


def compose(path, obj):
    """(絵, 元の絵の位置指定)。カーソルの絵（RGBA。透明はアルファ 0）。"""
    folder = os.path.dirname(path)
    out = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    layout = layout_of(path, obj)
    x, y = tile_of(obj)
    base = None  # 最初に重ねる絵の位置指定。ほかの層はこれとの差で重ね、差し引いた分は dat の位置指定に残す
    for key in ("backimage", "frontimage"):
        heights = obj.get(key, {}).get(layout, {}).get(y, {}).get(x, {})
        for height in sorted(heights):
            ref = heights[height][0]
            ref = ref[0] if isinstance(ref, dict) else ref  # 季節があれば夏（0）
            if ref == "-":
                continue
            m = REF_RE.match(ref)
            stem, row, col = m[1], int(m[2]), int(m[3])
            cell = _sheet(os.path.join(folder, stem + ".png")).crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
            off = (int(m[4] or 0), int(m[5] or 0) - height * CELL)
            base = off if base is None else base
            dx, dy = off[0] - base[0], off[1] - base[1]
            box = cell.getbbox(alpha_only=True)
            if not box:
                continue
            if box[0] + dx < 0 or box[1] + dy < 0 or box[2] + dx > CELL or box[3] + dy > CELL:
                raise ValueError(f"{path}: {ref} がカーソルのセル {CELL}px からはみ出す（{box}、ずらし {dx},{dy}）")
            before = out.copy() if stem.endswith("_glow") else None
            out.alpha_composite(cell, (dx, dy)) if dx >= 0 and dy >= 0 else out.alpha_composite(
                cell.crop((max(-dx, 0), max(-dy, 0), CELL, CELL)), (max(dx, 0), max(dy, 0)))
            if before:
                _keep_plain(out, before)
    return out, base or (0, 0)


def _keep_plain(im, before):
    """床の光（半透明。#1288）を重ねた色が、たまたま特別な色になった画素を 1 だけずらす（カーソルは光らせない）。
    光を重ねる前の絵 before から変わった画素だけを見る（下の絵の会社の色・光る色は残す）。"""
    special = set(specialcolors.SPECIAL_COLORS)
    hit = {(v >> 16, v >> 8 & 255, v & 255) for v in special}
    px, old = im.load(), before.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a and (r, g, b) in hit and px[x, y] != old[x, y]:
                px[x, y] = (r, g, b - 1 if b else 1, a)


@functools.lru_cache(maxsize=None)
def _sheet(png):
    """シートを RGBA で読み、makeobj の透明の色もアルファ 0 にする（切り出すだけで、書き換えない）。"""
    im = Image.open(png).convert("RGBA")
    r, g, b = ImageChops.difference(im.convert("RGB"), Image.new("RGB", im.size, CLEAR)).split()
    drawn = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v else 0)
    alpha = ImageChops.multiply(im.getchannel("A"), drawn)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im, mask=alpha.point(lambda a: 255 if a else 0))
    return out


def png_path(path):
    return os.path.join(os.path.dirname(path), name_of(path) + "_cursor.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    stale = []
    for path, obj in tables():
        im = compose(path, obj)[0]
        out = png_path(path)
        if args.check:
            if not os.path.isfile(out) or Image.open(out).convert("RGBA").tobytes() != im.tobytes():
                stale.append(out)
        else:
            im.save(out)
    if stale:
        print("\n".join(stale))
        sys.exit(1)


if __name__ == "__main__":
    main()
