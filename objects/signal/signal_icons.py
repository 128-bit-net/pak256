"""信号と標識の道具の絵（48px のボタン）を組む部品。MIT License。Pillow と numpy で動く（docs/signals.md の「道具の絵」。#1363）。

並んだボタンの中で種類が読めるように、種類の目印（札）は置いた物の絵ではなく、正面から見た形を大きく描く。

- 札のある信号（優先・長閉塞・選択）: 札の無い信号機を左へ寄せ、札を右に大きく置く。
- 札の無い信号（閉塞・先行）: 信号機の頭を真ん中に大きく置く（柱の下は地の縁で切れる）。色灯の先行は、点いた灯が黄の絵を使う。
- 標識（選択の終わり・一方通行）: 柱の上に、札そのものを大きく置く。

信号機の絵は、blender/signals.py が描いた札の無い道具の絵の元（`-icon` の変種。どれを使うかは signal_layout.art_name）。線路と形の同じ物は、地の色だけが違う。
座標は画面の 48px。
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "objects", "gui")]
import icon_parts as ip  # noqa: E402
import specialcolors  # noqa: E402
import tool_art  # noqa: E402

WHITE, SHADE = (244, 244, 240), (206, 210, 216)     # 札の白い面と、その陰
BLACK, EDGE = (28, 30, 35), (66, 70, 79)            # 札の黒と縁（blender/parts_signal.py の black・edge）
BLUE = (24, 88, 200)
MACHINE_SIZE = 44    # 信号機の長い辺（画面の px）の元。倍率は PLACE・HEAD
MARK_WIDTH = {"priority": 25, "long": 23, "choose": 26}   # 札の幅。腕木式の優先は、腕にかからないように 2 だけ狭める


def cut_out(art):
    """透明色の所を透かして、絵のある範囲を切り出す（RGBA）。"""
    rgb = np.asarray(art.convert("RGB"))
    alpha = np.where((rgb != tool_art.CLEAR).any(-1), 255, 0).astype(np.uint8)
    out = Image.fromarray(np.dstack([rgb, alpha]), "RGBA")
    return out.crop(out.getbbox())


def put(c, part, x, y, size):
    """part を長い辺が画面の size px になるように縮め、左上が (x, y) に来るように置く。x が None なら横の真ん中。"""
    k = size * ip.U / max(part.size)
    w, h = (round(v * k) for v in part.size)
    pic = part.convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA")
    c.im.alpha_composite(pic, (round((24 - w / ip.U / 2 if x is None else x) * ip.U), round(y * ip.U)))


def mark_height(kind, w):
    return {"priority": round(w * 1.5 / 1.9), "choose": round(w * 1.75 / 2.3)}.get(kind, w)


def mark(c, kind, x, y, w):
    """札 kind を、左上 (x, y)・幅 w の大きさで描く。形は置いた物の札を正面から見た物（寸法の比は blender/parts_signal.py の
    mark・end_board・one_way_board。一方通行の矢印の頭だけ少し太い）。高さは mark_height。"""
    h = mark_height(kind, w)
    if kind == "priority":      # 白い下向きの三角に、黒い三角
        s = w / 1.9

        def tri(half, top, bottom):
            return [(x + w / 2 - half * s, y + top * s), (x + w / 2 + half * s, y + top * s), (x + w / 2, y + bottom * s)]
        c.poly([(x - 1.5, y - 1), (x + w + 1.5, y - 1), (x + w / 2, y + h + 1.8)], EDGE)
        c.spoly(tri(0.95, 0, 1.5), WHITE, SHADE, 0.9)
        c.poly(tri(0.5, 0.25, 1.0), BLACK)
    elif kind == "long":        # 白地に黒い帯
        c.rect(x - 1, y - 1, x + w + 1, y + h + 1, EDGE)
        c.srect(x, y, x + w, y + h, WHITE, SHADE, 1)
        band = round(h * 0.33)
        top = y + round((h - band) / 2)
        c.rect(x - 1, top, x + w + 1, top + band, BLACK)
    elif kind == "choose":      # 黒い箱に、白い灯が「∧」に並ぶ
        c.rect(x - 1, y - 1, x + w + 1, y + h + 1, EDGE)
        c.rect(x, y, x + w, y + h, BLACK)
        s = w / 2.3
        for dx, dy in ((0, 0.45), (-0.42, 0.85), (0.42, 0.85), (-0.8, 1.30), (0.8, 1.30)):
            c.sell(x + w / 2 + dx * s, y + dy * s, 0.25 * s, (255, 255, 255), SHADE, 0.6)
    elif kind == "end":         # 白い角板に黒い ×
        c.rect(x, y, x + w, y + h, BLACK)
        c.srect(x + 2, y + 2, x + w - 2, y + h - 2, WHITE, SHADE, 0.9)
        m = w * 0.2
        for p, q in (((x + m, y + m), (x + w - m, y + h - m)), ((x + w - m, y + m), (x + m, y + h - m))):
            c.line([p, q], w * 0.125, BLACK)
    else:                       # 一方通行: 青地に白い上向きの矢印
        c.srect(x, y, x + w, y + h, WHITE, SHADE, 0.9)
        c.rect(x + 2, y + 2, x + w - 2, y + h - 2, BLUE)
        pts = [(-0.11, 0.38), (-0.11, 0.02), (-0.33, 0.02), (0, -0.38), (0.33, 0.02), (0.11, 0.02), (0.11, 0.38)]
        c.poly([(x + w / 2 + a * w, y + h / 2 + b * h) for a, b in pts], (255, 255, 255))


def post(c, y0, x=24):
    """標識の柱と台座（正面）。"""
    c.srect(x - 2, y0, x + 2, 42, ip.STN, ip.STN2, 1.2)
    c.srect(x - 6, 41, x + 6, 45, (168, 166, 160), (130, 128, 122), 1.2, 0.8)


def plate(draw, bg):
    """地の色 bg の角の丸い地に draw(cv) の絵を重ねた、道具の絵のセル（地・縁・影は tool_art.tool_icon と同じ）。"""
    big = np.array(ip.shrink(ip.compose(draw, tool_art.ground(bg)), tool_art.ICON_SIZE))
    rgb, a = big[..., :3], big[..., 3]
    code = (rgb[..., 0].astype(np.int32) << 16) | (rgb[..., 1].astype(np.int32) << 8) | rgb[..., 2]
    for y, x in zip(*np.nonzero(np.isin(code, list(specialcolors.SPECIAL)) & (a > 0))):
        rgb[y, x] = specialcolors.safe(tuple(rgb[y, x]))
    cell = np.full((tool_art.CELL, tool_art.CELL, 3), tool_art.CLEAR, np.uint8)
    inner = cell[:tool_art.ICON_SIZE, :tool_art.ICON_SIZE]
    inner[a > 0] = rgb[a > 0]
    return Image.fromarray(cell, "RGB")


def tool_icon(spec, art):
    """信号・標識 spec の道具の絵。art は art_name(spec) の変種を描いた絵（標識は None）。"""
    kind, arm = spec["kind"], spec["shape"] == "arm"

    def draw(c):
        if kind in ("end", "oneway"):
            post(c, 30)
            mark(c, kind, 9, 3, 30)
        elif kind in ("block", "pre"):
            put(c, cut_out(art), None, 3, MACHINE_SIZE * (1.25 if arm else 1.45))   # 灯の数と色が読める大きさ
        else:
            w = MARK_WIDTH[kind] - (2 if arm and kind == "priority" else 0)
            h = mark_height(kind, w)
            put(c, cut_out(art), 3, 4, MACHINE_SIZE * 0.92)
            mark(c, kind, 44 - w, (42 - h) if arm else 24 - h // 2, w)   # 腕は右へ出るので、腕木式の札は下
    return plate(draw, spec["bg"])
