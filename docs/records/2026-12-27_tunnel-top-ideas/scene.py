"""トンネルの口の案（#1357）を、坂の地面・線路・木と重ねる部品（numpy と Pillow）。ゲームの画面ではなく、リポジトリの絵を重ねた物。MIT License。

地面の組み立ては 2026-12-22_ground-river-redraw/compose.py の部品（坂の光・気候の模様・8 段きざみの色）を読んで使う。
升 (i, j) の i は画面の右下（東）、j は左下（南）。高さは段（1 段 32px）。
"""
import functools
import importlib.util
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "build", "tunnel_top")  # 描いたシート（git に入れない）
_spec = importlib.util.spec_from_file_location("ground_compose", os.path.join(HERE, "..", "2026-12-22_ground-river-redraw", "compose.py"))
W = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(W)

RAIL = "infra/rail/pak256_rail/pak256_rail"
TUNNEL = "infra/rail/pak256_rail_tunnel/pak256_rail_tunnel"
# 口の向き（dat のキー。高い側の方角）→ 坂の升の角の高さ (sw, se, ne, nw)
SLOPE = {"n": (0, 0, 2, 2), "s": (2, 2, 0, 0), "e": (0, 2, 2, 0), "w": (2, 0, 0, 2)}
OUTWARD = {"n": (0, 1), "s": (0, -1), "e": (-1, 0), "w": (1, 0)}  # 口の外の隣の升
DIRECTIONS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")  # 車両のシートの向きの並び（tools/vehicles.py と同じ）
COLUMN = {"n": 2, "s": 3, "e": 4, "w": 5}
# 2 本並べたとき、座標の小さい方・大きい方の升が使う端の絵（l は、口から入る向きで見て右の隣に坑口がある絵）
PAIR_ENDS = {"n": "lr", "s": "rl", "e": "lr", "w": "rl"}
ROWS = {"": 0, "l": 4, "r": 8}
CLIMATES = {"temperate": "温帯", "desert": "砂漠", "rocky": "岩", "tundra": "ツンドラ", "arctic": "雪"}
TREES = {"temperate": ("birch", "zelkova", "cedar"), "desert": ("acacia",), "rocky": ("spruce",), "tundra": ("spruce",), "arctic": ("spruce",)}


@functools.lru_cache(maxsize=None)
def refs(path):
    """dat の絵の参照: キー → (行, 列)"""
    with open(os.path.join(ROOT, path + ".dat"), encoding="utf-8") as f:
        return {k.lower(): (int(r), int(c)) for k, r, c in re.findall(r"^(\S+?)=\S+?\.(\d+)\.(\d+)", f.read(), re.M)}


@functools.lru_cache(maxsize=None)
def sheet(look):
    """look は now（置き場の絵）か、案の名前（build/tunnel_top/<案>.png）"""
    return W.load(TUNNEL + ".png" if look == "now" else os.path.relpath(os.path.join(OUT, look + ".png"), ROOT))


def mouth(look, face, end="", snow=False):
    """(奥の絵, 手前の絵)。512 の升"""
    r, c = ROWS[end] + 2 * snow, COLUMN[face]
    s = sheet(look)
    return tuple(s[(r + k) * 512:(r + k) * 512 + 512, c * 512:c * 512 + 512] for k in (0, 1))


def rail(ribi, snow=False):
    r, c = refs(RAIL)[f"image[{ribi}][{int(snow)}]"]
    return W.sheet(RAIL + ".png")[r * 512:r * 512 + 512, c * 512:c * 512 + 512]


def tree(kind, name, age=4):
    s = W.sheet(f"objects/scenery/trees/{name}.png")
    return s[256 * (kind == "arctic"):256 * (kind == "arctic") + 256, age * 256:age * 256 + 256]


class Land:
    """平らな丘（高さ 2 段）と、口・線路・木。mouths は {(i, j): (向き, 端)}"""

    def __init__(self, w, h, ox, oy, height, mouths, look="now", kind="temperate", trees=(), rails=6):
        self.c = W.Canvas(w, h, ox, oy)
        self.w, self.h, self.height, self.mouths, self.look, self.kind, self.trees = w, h, height, mouths, look, kind, trees
        self.rails = {}
        for (i, j), (face, _) in mouths.items():
            di, dj = OUTWARD[face]
            for k in range(1, rails + 1):
                self.rails[i + di * k, j + dj * k] = "ns" if di == 0 else "ew"

    def render(self, vehicles=()):
        snow = self.kind == "arctic"
        cells = []
        for i in range(-20, 30):
            for j in range(-20, 30):
                x, y = self.c.ox + (i - j) * 128, self.c.oy + (i + j) * 64
                if -200 < x < self.w + 200 and -260 < y < self.h + 260:
                    cells.append((i + j, i, j))
        cells.sort()
        for _, i, j in cells:  # 地面を先に全部
            hs = [self.height(*p) for p in ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j))]
            self.c.put(W.ground("new", self.kind, tuple(h - min(hs) for h in hs)), i, j, min(hs))
        for _, i, j in cells:
            z = min(self.height(*p) for p in ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)))
            if (i, j) in self.rails:
                self.c.put(rail(self.rails[i, j], snow), i, j, z, dx=-128, dy=-64)
            pair = mouth(self.look, *self.mouths[i, j], snow) if (i, j) in self.mouths else None
            if pair:
                self.c.put(pair[0], i, j, z, dx=-128, dy=-64)
            for im, ti, tj, dx, dy in vehicles:
                if (ti, tj) == (i, j):
                    self.c.put(im, i, j, z, dx=dx, dy=dy)
            if pair:
                self.c.put(pair[1], i, j, z, dx=-128, dy=-64)
            for ti, tj, name, age, dx, dy in self.trees:
                if (ti, tj) == (i, j):
                    self.c.put(tree(self.kind, name, age), i, j, z, dx=dx, dy=dy - round(32 * self.lift(i, j, dx, dy)))
        return self.c.im

    def lift(self, i, j, dx, dy):
        """升の中の (dx, dy) の、坂の高さ（段）"""
        a, b = dx / 128, dy / 64
        u, v = 0.5 + (a + b) / 2, 0.5 + (b - a) / 2
        nw, ne, sw, se = (self.height(*p) for p in ((i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)))
        return nw * (1 - u) * (1 - v) + ne * u * (1 - v) + sw * (1 - u) * v + se * u * v - min(nw, ne, sw, se)


def plateau(x0, y0, x1, y1, z=2):
    """格子の点 (x0..x1, y0..y1) が高さ z の丘。まわりの 1 升が坂"""
    return lambda x, y: z if x0 <= x <= x1 and y0 <= y <= y1 else 0


FONT = next((p for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf", "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf") if os.path.exists(p)), None)


def tag(img, xy, text, size=16):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, size)
    b = d.textbbox(xy, text, font=f)
    d.rectangle((b[0] - 6, b[1] - 4, b[2] + 6, b[3] + 4), fill=(20, 20, 22))
    d.text(xy, text, font=f, fill=(255, 255, 255))


def grid(panels, columns, gap=6, size=16):
    """[(名前, 配列)] を並べた 1 枚"""
    ims = [(t, Image.fromarray(p)) for t, p in panels]
    w, h = max(i.width for _, i in ims), max(i.height for _, i in ims)
    out = Image.new("RGB", (columns * (w + gap) - gap, -(-len(ims) // columns) * (h + gap) - gap), (20, 20, 22))
    for k, (t, i) in enumerate(ims):
        x, y = k % columns * (w + gap), k // columns * (h + gap)
        out.paste(i, (x, y))
        if t:
            tag(out, (x + 10, y + 8), t, size)
    return out


def shrink(im, n):
    """n × n 画素ごとに 5 ビットの平均（本体の縮小の近似）"""
    h, w = im.shape[0] // n * n, im.shape[1] // n * n
    v = (im[:h, :w] >> 3).reshape(h // n, n, w // n, n, 3).mean((1, 3)).astype(np.uint8)
    return v << 3 | v >> 2


def zoom(im, n):
    return np.repeat(np.repeat(im, n, 0), n, 1)
