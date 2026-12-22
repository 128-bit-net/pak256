"""#931 の、数式で描く平らな物（歩道・岩肌・路面の印）の部品（numpy と Pillow）。MIT License。

- 模様は、升の面の座標 (u, v)（0〜1。u は画面の右下、v は左下）の N×N の面で作る。どの面も u・v の両方で一周するので、
  同じ絵を並べると、升のつなぎ目がそのままつながる。
- 坂は、列ごとに平らな面の上端〜下端を坂の面へ移す（draw_gui.py の on_slope と同じ写し方。平らな板を傾けた形に正しく合う）。
- ゲームは 1 色 5 ビット（8 段きざみ）で描く。R・G・B の差を 8 の倍数にそろえた色（tint）は 3 色が同時に切り替わるので、
  8 の倍数へ切り捨てても色味が変わらず、赤紫や緑のまだらが出ない。
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for p in (("objects", "ground", "temperate"), ("tools",)):
    sys.path.insert(0, os.path.join(ROOT, *p))
import draw_ground as dg  # noqa: E402
import ground_field as gf  # noqa: E402

N = 1056                    # 面の細かさ（26.4m を 1056。1 点 = 2.5cm）
M = N / 26.4                # 1m の点の数
SS = 4                      # 画面の 1px を縦横 4 つに分けて平均する
SUN = np.array((-0.5417, 0.5417, 0.643))   # 面から太陽へ (u, v, 上)。tools/blender/common.py と同じ向き


def metres():
    """各点の (u, v) の位置（m）。"""
    a = (np.arange(N) + 0.5) / M
    return a[None, :].repeat(N, 0), a[:, None].repeat(N, 1)


def noise(seed, lo, hi, tilt=0.0, stretch=(1.0, 1.0)):
    """波長 lo〜hi（m）の、升で一周する雑音。平均 0・標準偏差 1。tilt は長い波ほど強くする指数。"""
    rng = np.random.default_rng(seed)
    f = np.fft.rfft2(rng.standard_normal((N, N)))
    k = np.hypot(np.fft.rfftfreq(N, 1 / M)[None, :] * stretch[0], np.fft.fftfreq(N, 1 / M)[:, None] * stretch[1])
    k[0, 0] = 1e-9
    g = np.exp(-(k * lo) ** 4 * 0.5) * (1 - np.exp(-(k * hi) ** 4)) * k ** -tilt
    g[0, 0] = 0
    r = np.fft.irfft2(f * g, (N, N))
    return r / r.std()


def lit(h, ambient=0.42, shadow=True):
    """高さ h（m）の面の明るさ（平らな所が 1）。太陽の陰と、画面の左から落ちる影。"""
    hu = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * M / 2
    hv = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * M / 2
    n = np.sqrt(1 + hu ** 2 + hv ** 2)
    sun = np.clip((-hu * SUN[0] - hv * SUN[1] + SUN[2]) / n, 0, None) / SUN[2]
    if shadow:
        step = SUN[2] / np.hypot(SUN[0], SUN[1]) * np.sqrt(2) / M   # 斜めに 1 点進むと光が上がる量（m）
        over = np.full(h.shape, -9.0)
        for i in range(1, int(np.ptp(h) / step) + 2):
            over = np.maximum(over, np.roll(h, (-i, i), (0, 1)) - h - i * step)
        sun = sun * (1 - np.clip(over / 0.03 + 0.5, 0, 1))
    return ambient / n + (1 - ambient) * sun


def cells(count, seed, warp=0.0):
    """count 個の点に一番近い所で分けた割れ（細胞雑音）。(割れ目までの差 m, 石の番号, 点からの u, v)。"""
    rng = np.random.default_rng(seed)
    pts = rng.random((1, 2))
    while len(pts) < count:
        c = rng.random((8, 2))
        d = np.abs(c[:, None] - pts[None])
        d = np.minimum(d, 1 - d)
        pts = np.concatenate([pts, c[np.argmax((d ** 2).sum(-1).min(1))][None]])
    u, v = metres()
    if warp:
        u, v = u + warp * noise(seed + 1, 2.5, 9.0), v + warp * noise(seed + 2, 2.5, 9.0)
    d1, d2 = np.full((N, N), 1e9), np.full((N, N), 1e9)
    index, du, dv = np.zeros((N, N), int), np.zeros((N, N)), np.zeros((N, N))
    for i, (a, b) in enumerate(pts * 26.4):
        x, y = (u - a + 13.2) % 26.4 - 13.2, (v - b + 13.2) % 26.4 - 13.2
        d = np.hypot(x, y)
        new = d < d1
        d2 = np.where(new, d1, np.minimum(d2, d))
        d1 = np.where(new, d, d1)
        index = np.where(new, i, index)
        du, dv = np.where(new, x, du), np.where(new, y, dv)
    return d2 - d1, index, du, dv


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- 升の絵

FLAT = (0, 0, 0, 0)


def sample(tex, corners=FLAT):
    """N×N（か N×N×3）の面を、坂 corners = (南西, 南東, 北東, 北西) の升の絵の画素にする。(256×256 の値, 形)。"""
    flat, span = np.array(dg.column_span(*FLAT), float), np.array(dg.column_span(*corners), float)
    ys, xs = np.mgrid[0:256, 0:256]
    mask = np.array([[dg.covered(span.tolist(), x, y) for x in range(256)] for y in range(256)])
    t, b = span[xs, 0], span[xs, 1]
    total = 0
    for j in range(SS):
        for i in range(SS):
            f = np.clip((ys + (j + 0.5) / SS - t) / np.maximum(b - t, 1e-6), 0, 0.9999)
            x = xs + (i + 0.5) / SS
            y = flat[xs, 0] + f * (flat[xs, 1] - flat[xs, 0])
            a, c = (x - 128) / 128, (y - 128) / 64
            iu, iv = np.floor((c + a) / 2 * N).astype(int) % N, np.floor((c - a) / 2 * N).astype(int) % N
            total = total + tex[iv, iu]
    return total / SS ** 2, mask


def slope_light(corners):
    """坂の明るさ。建物・道路の絵の坂と同じ向きに、道路の絵（平らの 0.94〜1.06 倍）と合う強さにする。"""
    sw, se, ne, nw = corners
    if not any(corners):
        return 1.0
    return {(0, 0, 1, 1): 1.04, (0, 1, 1, 0): 1.04, (1, 0, 0, 1): 0.93, (1, 1, 0, 0): 0.93}[tuple(min(1, c) for c in corners)]


def grey(value, mask, tint):
    """明るさ value（256×256。0〜255）の 1 色の絵。tint = (R, G, B) の足す値（8 の倍数）。"""
    assert all(t % 8 == 0 for t in tint)
    v = np.clip(np.round(value + (np.tile(gf.dither_mask(), (2, 1)) - 0.5) * 6), 0, 255)
    rgb = np.clip(v[..., None] + np.array(tint), 0, 255).astype(np.uint8)
    return cell(gf.avoid_special(rgb), mask)


def cell(rgb, mask):
    out = np.zeros((256, 256, 4), np.uint8)
    out[mask, :3] = rgb[mask]
    out[mask, 3] = 255
    return Image.fromarray(out)
