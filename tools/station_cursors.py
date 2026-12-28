#!/usr/bin/env python3
"""駅・停留所・港・空港の建物のカーソル（<物>_cursor.png）を、置き場のシートから組む。MIT License。

建物の dat に `cursor=` が無いと、その道具を選んでも地図にカーソルの絵が出ない（#1162）。
カーソルは、表（.yaml）の夏の絵（backimage・frontimage）の、向き 1 つ（layout_of）を、置く絵と同じ順に重ね、
2 升以上の物は全部の升を置いた並びで重ねてから、敷地を囲む四角の幅と底が 1 升の菱形を囲む四角に合う大きさに縮める（#1503）。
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

import numpy as np
import yaml
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import specialcolors  # noqa: E402
CELL = 256
CLEAR = (231, 255, 255)  # makeobj の透明の色
DOWN = 16  # 道具のカーソルは地面の位置より 16px 下に描かれる
# 細い物だけでできていて、縮めると灯が地面に紛れる物（#1503）。灯を LIGHT px 四方の点に打ち直し、ほかの部分も濃くする
THIN = ("approach_lights",)
LIGHT = 3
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


def size_of(path, obj):
    """選んだ向きでの敷地の (幅 x, 奥行き y)。向きが奇数なら dims の 2 つが入れ替わる。"""
    width, depth = (int(v) for v in str(obj["dims"]).split(",")[:2])
    return (depth, width) if layout_of(path, obj) & 1 else (width, depth)


def tile_of(obj):
    """1 升の物の絵の升。"""
    return 0, 0


def tiles_of(path, obj):
    """絵のある升 (x, y) を、奥から手前の順（置いた絵が重なる順）に。"""
    layout = layout_of(path, obj)
    found = {(x, y) for key in ("backimage", "frontimage") for y, row in obj.get(key, {}).get(layout, {}).items() for x in row}
    return sorted(found, key=lambda t: (t[0] + t[1], t[0]))


def cursor_value(path, obj):
    """表に書く `cursor:` の値。絵の元の位置指定（高架の駅の ,0,12 など）に、道具のカーソルが下がる 16px を打ち消す分を足す。"""
    x, y = compose(path, obj)[1]
    return f"{name_of(path)}_cursor.0.0,{x},{y - DOWN}"


def compose(path, obj):
    """(絵, 元の絵の位置指定)。カーソルの絵（RGBA。透明はアルファ 0）。"""
    width, depth = size_of(path, obj)
    if width * depth == 1:
        layers, base = _layers(path, obj, tile_of(obj))
        out = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
        for stem, ref, cell, dx, dy in layers:
            box = cell.getbbox(alpha_only=True)
            if box[0] + dx < 0 or box[1] + dy < 0 or box[2] + dx > CELL or box[3] + dy > CELL:
                raise ValueError(f"{path}: {ref} がカーソルのセル {CELL}px からはみ出す（{box}、ずらし {dx},{dy}）")
            _put(out, stem, cell, dx, dy)
        return out, base or (0, 0)
    return _whole(path, obj, width, depth)


def _layers(path, obj, tile):
    """升 1 つの層の並び [(シート名, 参照, セル, ずれ x, ずれ y)] と、最初の層の位置指定。"""
    folder = os.path.dirname(path)
    layout = layout_of(path, obj)
    x, y = tile
    out, base = [], None  # base は最初に重ねる絵の位置指定。ほかの層はこれとの差で重ね、差し引いた分は dat の位置指定に残す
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
            if cell.getbbox(alpha_only=True):
                out.append((stem, ref, cell, off[0] - base[0], off[1] - base[1]))
    return out, base


def _put(out, stem, cell, dx, dy):
    """絵 out の (dx, dy) に層を重ねる（はみ出す分は切る）。"""
    before = out.copy() if stem.endswith("_glow") or stem == "air_floodlight" else None
    out.alpha_composite(cell, (max(dx, 0), max(dy, 0)), (max(-dx, 0), max(-dy, 0)))
    if before:
        _keep_plain(out, before, cell if stem == "air_floodlight" else None, dx, dy)


def _whole(path, obj, width, depth):
    """2 升以上の物。全部の升を置いた並びで重ね、敷地（升の下半分の 2:1 の菱形を並べた形）を囲む四角が、
    押した升の菱形を囲む四角（256×128px）と同じ幅・底になるように縮める。正方形でない敷地は、角が菱形の外へ少し出る。"""
    placed, base = [], None
    for x, y in tiles_of(path, obj):
        layers, first = _layers(path, obj, (x, y))
        base = base or first
        for stem, ref, cell, dx, dy in layers:
            dx, dy = dx + (first[0] - base[0]), dy + (first[1] - base[1])
            placed.append((stem, cell, (x - y) * CELL // 2 + dx, (x + y) * CELL // 4 + dy))
    left = -(depth - 1) * CELL // 2  # 敷地の菱形の左の端（升 (0,0) のセルの左上が原点）
    scale = 2 / (width + depth)  # 敷地の幅 (width + depth) * CELL/2 を CELL にする
    x0 = min([left] + [x for _, _, x, _ in placed])
    y0 = min([0] + [y for _, _, _, y in placed])
    x1 = max([x + CELL for _, _, x, _ in placed])
    y1 = max([y + CELL for _, _, _, y in placed])
    big = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    for stem, cell, x, y in placed:
        _put(big, stem, cell, x - x0, y - y0)
    # 敷地の左の端を出力の x=0、奥の角（原点の升の菱形の上の端 y=CELL/2）を y=CELL/2 に合わせる。底は y=CELL になる
    ox, oy = (x0 - left) * scale, CELL / 2 + (y0 - CELL / 2) * scale
    out = _shrink(big, scale, ox, oy)
    if out is not None and name_of(path) in THIN:
        _bold_lights(out, big, scale, ox, oy)
    if out is None:
        raise ValueError(f"{path}: 縮めた絵がカーソルのセル {CELL}px からはみ出す")
    return out, base or (0, 0)


def _bold_lights(out, big, scale, ox, oy):
    """細い物の絵 out を読めるようにする。薄く残った画素を不透明にし、元の絵 big の黄色い灯のかたまりを、
    その中心に LIGHT px 四方の不透明な点として打ち直す。"""
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a >= 64:
                px[x, y] = (r, g, b, 255)
    src = np.asarray(big).astype(np.int16)
    r, g, b, a = (src[..., i] for i in range(4))
    yellow = (a > 128) & (r > 180) & (g > 130) & (b < 120) & (r - b > 90)
    left = set(zip(*(i.tolist() for i in np.nonzero(yellow))))
    while left:
        group, todo = [], [left.pop()]
        while todo:
            y, x = todo.pop()
            group.append((y, x))
            near = {(y + i, x + j) for i in (-1, 0, 1) for j in (-1, 0, 1)} & left
            left -= near
            todo.extend(near)
        colour = tuple(int(np.median([src[y, x, i] for y, x in group])) for i in range(3))
        colour = specialcolors.safe(colour)
        cx = (sum(x for _, x in group) / len(group) + 0.5) * scale + ox
        cy = (sum(y for y, _ in group) / len(group) + 0.5) * scale + oy
        x, y = int(round(cx - LIGHT / 2)), int(round(cy - LIGHT / 2))
        out.paste(colour + (255,), (x, y, x + LIGHT, y + LIGHT))


def _weights(size, scale, origin):
    """縮めた後の画素 CELL 個 × 元の画素 size 個の、重なる面積（元の画素の数え方）。"""
    edges = (np.arange(CELL + 1) - origin) / scale  # 出力の画素の境目を、元の座標にした物
    lo = np.arange(size)
    return np.clip(np.minimum(edges[1:, None], lo + 1) - np.maximum(edges[:-1, None], lo), 0, None)


def _shrink(big, scale, ox, oy):
    """元の絵の (0, 0) が出力の (ox, oy) に来るように、面積の平均で縮める。はみ出す画素があれば None。

    色は透明度を掛けて平均するので、透ける縁に背景の色が混ざらない。特別な色（不透明な画素だけ）は、覆う面積の半分を
    超える組があれば、組の中でいちばん広い色をそのまま置く。組は会社の色 1 の 8 段、会社の色 2 の 8 段と、ほかの色 1 つずつ。
    平均がたまたま特別な色か透明の色になったら 1 ずらす。
    """
    box = big.getbbox(alpha_only=True)
    if box and (box[0] * scale + ox < -0.5 or box[1] * scale + oy < -0.5
                or box[2] * scale + ox > CELL + 0.5 or box[3] * scale + oy > CELL + 0.5):
        return None
    wx, wy = _weights(big.width, scale, ox), _weights(big.height, scale, oy)
    area = 1 / (scale * scale)  # 出力の 1 画素が覆う元の面積
    src = np.asarray(big, dtype=np.float64)
    a = src[..., 3] / 255
    cover = wy @ a @ wx.T
    colour = np.stack([wy @ (src[..., i] * a) @ wx.T for i in range(3)], axis=-1) / np.maximum(cover, 1e-9)[..., None]
    alpha = np.clip(np.rint(cover / area * 255), 0, 255).astype(np.uint8)
    rgb = np.clip(np.rint(colour), 0, 255).astype(np.uint8)
    code = rgb[..., 0].astype(np.int32) << 16 | rgb[..., 1].astype(np.int32) << 8 | rgb[..., 2]
    for y, x in zip(*np.nonzero(np.isin(code, list(specialcolors.SPECIAL)))):
        rgb[y, x] = specialcolors.safe(rgb[y, x])
    source = src[..., 0].astype(np.int32) << 16 | src[..., 1].astype(np.int32) << 8 | src[..., 2].astype(np.int32)
    groups = [sorted(specialcolors.PLAYER1), sorted(specialcolors.PLAYER2)]
    groups += [[c] for c in specialcolors.SPECIAL_COLORS if c not in specialcolors.PLAYER1 | specialcolors.PLAYER2]
    best = np.zeros(cover.shape)
    for group in groups:
        total = np.zeros(cover.shape)
        top, colour = np.zeros(cover.shape), np.zeros(cover.shape + (3,), dtype=np.uint8)
        for v in group:
            mine = (source == v) & (src[..., 3] == 255)
            if not mine.any():
                continue
            share = wy @ mine.astype(np.float64) @ wx.T
            total += share
            more = share > top
            top[more] = share[more]
            colour[more] = (v >> 16, v >> 8 & 255, v & 255)
        take = (total > area / 2) & (total > best)
        best[take] = total[take]
        rgb[take] = colour[take]
        alpha[take] = 255
    rgb[alpha == 0] = 0
    return Image.fromarray(np.dstack([rgb, alpha]), "RGBA").copy()


def _keep_plain(im, before, cell, dx, dy):
    """床の光（半透明。#1288）や照明塔の灯り（#1494）を重ねた色が、たまたま特別な色になった画素を 1 だけずらす（カーソルは光らせない）。
    光を重ねる前の絵 before から変わり、層の絵 cell（out の (dx, dy) に置いた物）の色のままでもない画素だけを見る（下の絵と層の会社の色・光る色は残す）。"""
    special = set(specialcolors.SPECIAL_COLORS)
    hit = {(v >> 16, v >> 8 & 255, v & 255) for v in special}
    px, old, top = im.load(), before.load(), cell.convert("RGBA").load() if cell else None
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            kept = cell is not None and 0 <= x - dx < cell.width and 0 <= y - dy < cell.height and top[x - dx, y - dy] == px[x, y]
            if a and (r, g, b) in hit and px[x, y] != old[x, y] and not kept:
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
