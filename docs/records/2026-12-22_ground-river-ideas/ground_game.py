"""本体の地面の組み立てを手元でまねる部品（numpy と Pillow）。ゲームの画面ではない。MIT License。

- 坂の絵: ClimateTexture を LightTexture の形に切り、各色 5 ビットで「光 × 模様 // 16」（31 で頭打ち）にする
  （tools/test_ground.py の white_share と同じ計算）。
- 海岸: ShoreTrans と同じ式（draw_ground.py の _field）の赤い所に、深さ 0 の水を出す。
- 壁: 左と奥の、高さの違う辺に 1 段の壁を置く。
- 絵は全部 5 ビットに落としてから並べる。
"""
import functools
import os

import numpy as np
from PIL import Image

import field as F
from field import HERE, ROOT
import draw_ground as gr

OBJ = os.path.join(ROOT, "objects")
CLIMATE = {"grass": 4, "sand": 1, "snow": 7}


def five(rgb):
    return np.asarray(rgb).astype(np.int32) >> 3


def eight(c5):
    return (c5 << 3 | c5 >> 2).astype(np.uint8)


def load(*path):
    """絵を RGBA の配列にする（透明色 #E7FFFF は α 0、色は 5 ビット）。"""
    v = np.asarray(Image.open(os.path.join(*path)).convert("RGBA")).copy()
    v[(v[..., 0] == 231) & (v[..., 1] == 255) & (v[..., 2] == 255), 3] = 0
    v[..., :3] = eight(five(v[..., :3]))
    return v


@functools.lru_cache(maxsize=None)
def light(corners):
    """(灰色の 5 ビットの値, 形)。corners は (sw, se, ne, nw)。"""
    v = np.asarray(gr.lightmap(*corners))
    return v[..., 0].astype(np.int32) >> 3, v[..., 3] > 0


@functools.lru_cache(maxsize=None)
def ground_texture(idea, kind):
    """idea は now・a・b。256×256 の模様（5 ビット）。"""
    if idea == "now":
        i = CLIMATE[kind]
        return five(Image.open(f"{OBJ}/ground/temperate/texture-climate.png").convert("RGB").crop((i * 256, 0, i * 256 + 256, 256)))
    return five(Image.open(f"{HERE}/ground_{kind}_{idea}.png").convert("RGB"))


def cell_of(rgb5, mask):
    out = np.zeros((256, 256, 4), np.uint8)
    out[..., :3][mask] = eight(rgb5)[mask]
    out[..., 3] = mask * 255
    return out


def lit5(tex5, corners):
    g, mask = light(corners)
    return np.minimum(31, g[..., None] * tex5 // 16), mask


@functools.lru_cache(maxsize=None)
def ground(idea, kind, corners=(0, 0, 0, 0)):
    return cell_of(*lit5(ground_texture(idea, kind), corners))


@functools.lru_cache(maxsize=None)
def _water_sheet(idea):
    return load(OBJ, "ground", "temperate", "water.png") if idea == "now" else load(HERE, f"water_{idea}.png")


@functools.lru_cache(maxsize=None)
def water(idea, depth=0, frame=0):
    return _water_sheet(idea)[depth * 256:depth * 256 + 256, frame * 256:frame * 256 + 256]


def water_square(idea, depth=0, frame=0):
    """菱形の水を、周期を使って 256×256 に広げる（海岸の坂に重ねるため）。"""
    c = water(idea, depth, frame)
    out = np.zeros((256, 256, 3), np.uint8)
    for dx, dy in ((0, 0), (128, 64), (128, -64), (0, 128)):
        r = np.roll(c, (dy, dx), (0, 1))
        out[r[..., 3] > 0] = r[r[..., 3] > 0][:, :3]
    return out


@functools.lru_cache(maxsize=None)
def shore(idea, corners, land, frame=0):
    """海岸の坂に重ねる水。land は (sw, se, ne, nw) の陸の隅（1 が陸）。"""
    h = np.array(gr._field(land, wiggle=0.22, seed=17, radial=(1.6, 0.5))).reshape(256, 256)
    sw, se, ne, nw = corners
    _, mask = light(corners)
    ys, xs = np.nonzero(mask)
    out = np.zeros((256, 256, 4), np.uint8)
    sq = water_square(idea, 0, frame)
    for x, y in zip(xs, ys):
        u, v = gr.solve_uv(x, y, lambda u, v: nw * (1 - u) * (1 - v) + ne * u * (1 - v) + sw * (1 - u) * v + se * u * v)
        if h[min(255, int(u * 256)), min(255, int((1 - v) * 256))] < 0.3:
            out[y, x] = (*sq[y, x], 255)
    return out


class Canvas:
    """升 (i, j) と高さ（段）で絵を置く。i は画面の右下、j は左下へ進む。"""

    def __init__(self, w, h, ox, oy, bg=(28, 32, 44)):
        self.im = np.zeros((h, w, 3), np.uint8)
        self.im[:] = bg
        self.ox, self.oy = ox, oy

    def put(self, cell, i, j, z=0, dx=0, dy=0):
        """cell の左上を、升の 256×256 のセルの左上（＋ dx, dy）に置く。"""
        x, y = self.ox + int((i - j) * 128) + dx - 128, self.oy + int((i + j) * 64) - 32 * z + dy - 128
        x0, y0, x1, y1 = max(0, x), max(0, y), min(self.im.shape[1], x + cell.shape[1]), min(self.im.shape[0], y + cell.shape[0])
        if x0 >= x1 or y0 >= y1:
            return
        src = cell[y0 - y:y1 - y, x0 - x:x1 - x]
        m = src[..., 3] >= 128
        self.im[y0:y1, x0:x1][m] = src[..., :3][m]


def plain(cell, w, h):
    """平らな所を一面に並べた絵。cell は菱形の 1 マス。"""
    c = Canvas(w, h, w // 2, -128)
    n = (w // 128 + h // 64) // 2 + 4
    for i in range(-n, 2 * n):
        for j in range(-n, 2 * n):
            c.put(cell, i, j)
    return c.im


def square_field(cell, n=20):
    """n × n 升の菱形の島（まわりは地図の外の色）。"""
    c = Canvas(n * 256, n * 128, n * 128, 0)
    for i in range(n):
        for j in range(n):
            c.put(cell, i, j)
    return c.im
