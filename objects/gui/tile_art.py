"""升に敷く絵（歩道・トンネルの岩肌・建物を隠したときの区画）と送電の印の部品（numpy と Pillow）。MIT License。

draw_gui.py が読む。決まりと選んだ案は docs/gui.md の「升に敷く絵」。
- 模様は、升の面の座標 (u, v)（0〜1。u は画面の右下、v は左下）の N×N の面で作る。どの面も u・v の両方で一周するので、
  同じ絵を並べると、升のつなぎ目がそのままつながる。
- 坂は、列ごとに平らな面の上端〜下端を坂の面へ移す（平らな板を傾けた形に正しく合う）。角の高さを渡すので、1 段も 2 段も同じ関数。
- ゲームは 1 色 5 ビット（8 段きざみ）で描く。R・G・B の差を 8 の倍数にそろえた色（tint）は 3 色が同時に切り替わるので、
  8 の倍数へ切り捨てても色味が変わらず、赤紫や緑のまだらが出ない。
"""
import functools
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ground", "temperate"))
import draw_ground as dg  # noqa: E402
import ground_field as gf  # noqa: E402

TILE = 256
METRES = 26.4               # 升の 1 辺（m）
N = 1056                    # 面の細かさ（1 点 = 2.5cm）
M = N / METRES              # 1m の点の数
SS = 4                      # 画面の 1px を縦横 4 つに分けて平均する
SUN = np.array((-0.5417, 0.5417, 0.643))   # 面から太陽へ (u, v, 上)。tools/blender/common.py と同じ向き
FLAT = (0, 0, 0, 0)


# ---------------------------------------------------------------- 面（どれも升で一周する）

def metres():
    """各点の (u, v) の位置（m）。"""
    a = (np.arange(N) + 0.5) / M
    return a[None, :].repeat(N, 0), a[:, None].repeat(N, 1)


def wave_number():
    """rfft2 の周波数（1 / m）。"""
    return np.hypot(np.fft.rfftfreq(N, 1 / M)[None, :], np.fft.fftfreq(N, 1 / M)[:, None])


def noise(seed, lo, hi):
    """波長 lo〜hi（m）の雑音。平均 0・標準偏差 1。"""
    f = np.fft.rfft2(np.random.default_rng(seed).standard_normal((N, N)))
    k = wave_number()
    gain = np.exp(-(k * lo) ** 4 * 0.5) * (1 - np.exp(-(k * hi) ** 4))
    r = np.fft.irfft2(f * gain, (N, N))
    return r / r.std()


def soft(tex, radius):
    """半径 radius（m）でならす。"""
    return np.fft.irfft2(np.fft.rfft2(tex) * np.exp(-2 * (np.pi * radius * wave_number()) ** 2), (N, N))


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def even(tex, radius=2.2, keep=0.45):
    """radius（m）より大きなむらを keep 倍に弱め、明暗の強い所と弱い所をならす。1 か所だけ目立つ斑や粒があると、
    升ごとに並んで見えるため。平均が 1。"""
    tex = tex / tex.mean()
    d = tex - 1 - (1 - keep) * (soft(tex, radius) - 1)
    local = np.sqrt(np.clip(soft(d * d, radius), 1e-9, None))
    return 1 + d * (d.std() / local) ** 0.8


def lit(h, ambient, shadow=True):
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


def cracks(count, seed, warp):
    """count 個の点に一番近い所で分けた岩。(割れ目からの遠さ m, 岩の番号, 点からの u, v)。"""
    rng = np.random.default_rng(seed)
    pts = rng.random((1, 2))
    while len(pts) < count:                         # 前の点から一番遠い候補を取る（岩の大きさをそろえる）
        c = rng.random((8, 2))
        d = np.abs(c[:, None] - pts[None])
        d = np.minimum(d, 1 - d)
        pts = np.concatenate([pts, c[np.argmax((d ** 2).sum(-1).min(1))][None]])
    u, v = metres()
    u, v = u + warp * noise(seed + 1, 2.5, 9.0), v + warp * noise(seed + 2, 2.5, 9.0)
    d1, d2 = np.full((N, N), 1e9), np.full((N, N), 1e9)
    index, du, dv = np.zeros((N, N), int), np.zeros((N, N)), np.zeros((N, N))
    half = METRES / 2
    for i, (a, b) in enumerate(pts * METRES):
        x, y = (u - a + half) % METRES - half, (v - b + half) % METRES - half
        d = np.hypot(x, y)
        new = d < d1
        d2 = np.where(new, d1, np.minimum(d2, d))
        d1 = np.where(new, d, d1)
        index = np.where(new, i, index)
        du, dv = np.where(new, x, du), np.where(new, y, dv)
    return d2 - d1, index, du, dv


# ---------------------------------------------------------------- 升の絵

@functools.lru_cache(maxsize=None)
def shape(corners=FLAT):
    """坂 corners = (南西, 南東, 北東, 北西) の升の画素（256×256 の真偽）。"""
    span = np.array(dg.column_span(*corners))
    y = np.arange(TILE)[:, None]
    return (span[None, :, 0] <= y) & (y < span[None, :, 1])


def sample(tex, corners=FLAT):
    """N×N（か N×N×3）の面を、坂 corners の升の絵の画素にする（256×256 の値）。"""
    flat, span = np.array(dg.column_span(*FLAT)), np.array(dg.column_span(*corners))
    ys, xs = np.mgrid[0:TILE, 0:TILE]
    t, b = span[xs, 0], span[xs, 1]
    total = 0
    for j in range(SS):
        for i in range(SS):
            f = np.clip((ys + (j + 0.5) / SS - t) / np.maximum(b - t, 1e-6), 0, 0.9999)
            x = xs + (i + 0.5) / SS
            y = flat[xs, 0] + f * (flat[xs, 1] - flat[xs, 0])
            a, c = (x - 128) / 128, (y - 128) / 64
            total = total + tex[np.floor((c - a) / 2 * N).astype(int) % N, np.floor((c + a) / 2 * N).astype(int) % N]
    return total / SS ** 2


SLOPE_LIGHT = {0: 1.0, 1: 1.04, 2: 1.07, -1: 0.93, -2: 0.87}     # 街の道路の絵の坂（1 段 1.05・0.94、2 段 1.08・0.87）に合わせる


def slope_light(corners):
    """坂の明るさ。手前（画面の下）を向く坂のうち、画面の左から光の当たる面が明るく、反対の面が暗い。
    角だけが上がる坂（道は乗らない）は、分かれる 2 つの面の平均。"""
    sw, se, ne, nw = corners
    faces = [(ne - nw) + (nw - sw), (se - sw) + (ne - se)]       # 東へ上る量 + 北へ上る量。面を北西と南東の 2 つに分ける
    return sum(SLOPE_LIGHT[max(-2, min(2, f))] for f in faces) / 2


def paint(value, tint, corners=FLAT):
    """明るさ value（256×256。0〜255）の 1 色の絵。tint = (R, G, B) に足す値（8 の倍数）。"""
    assert all(t % 8 == 0 for t in tint)
    v = np.clip(np.round(value + (np.tile(gf.dither_mask(), (2, 1)) - 0.5) * 6), 0, 255)
    return cell(np.clip(v[..., None] + np.array(tint), 0, 255), shape(corners))


def cell(rgb, mask):
    """色と形を、特別な色を避けた RGBA の絵にする（半透明は作らない）。"""
    out = np.zeros((TILE, TILE, 4), np.uint8)
    out[mask, :3] = gf.avoid_special(rgb.astype(np.uint8))[mask]
    out[mask, 3] = 255
    return Image.fromarray(out)


# ---------------------------------------------------------------- 歩道（案 A）

SLABS = 20                                  # 升の 1 辺の平板の数（1 枚 1.32m）。升の辺も、ほかと同じ目地になる
SUMMER = (170, (0, 0, -8))                  # 平らな升の明るさと色味。街の道路の縁石（175, 175, 174）より少し暗い
WINTER = (208, (-8, 0, 8))
SNOW_JOINT = 1.0                            # 雪に埋もれた目地の濃さ（夏の濃さに対する倍率。案は 0.6 で、ほとんど見えなかった）
SNOW_SOFT = 0.09                            # 雪で目地がなまる半径（m）


@functools.lru_cache(maxsize=None)
def slabs():
    """正方形のコンクリートの平板。目地は浅く細い。平均が 1 の (夏, 雪)。"""
    u, v = metres()
    w = METRES / SLABS
    d = np.minimum.reduce([u % w, w - u % w, v % w, w - v % w])
    index = (u // w).astype(int) * 97 + (v // w).astype(int)
    stone = np.random.default_rng(931).uniform(-1, 1, 20000)[index] * 0.022
    joint = 1 - 0.15 * smooth(0.13, 0.05, d)
    grain = 1 + stone + 0.014 * noise(1, 0.15, 0.6) + 0.016 * noise(2, 1.5, 5)
    summer = grain * joint
    summer = summer / summer.mean()
    snow = 1 + (soft(grain, 0.12) - 1) * 0.6 + (soft(joint, SNOW_SOFT) - 1) * SNOW_JOINT + 0.008 * noise(8, 1.0, 6.0)
    return summer, snow / snow.mean()


def sidewalk(corners, snow):
    """歩道の升。雪は坂の明るさの差を 6 割にする（雪は陰でも明るい）。"""
    (base, tint), k = WINTER if snow else SUMMER, slope_light(corners)
    if snow:
        k = 1 + (k - 1) * 0.6
    return paint(sample(slabs()[int(snow)], corners) * base * k, tint, corners)


# ---------------------------------------------------------------- トンネルの岩肌（案 A に、案 B の割れ目を薄く）

ROCK = (76, (8, 0, -8))
BUMP = 0.7                                  # 凸凹の濃さ（案 A を 1 とする）
CRACK = 0.3                                 # 割れ目の濃さ（案 B を 1 とする）


@functools.lru_cache(maxsize=None)
def rock(crack=CRACK):
    """掘ったままの岩の面（ゆるい凸凹とざらつき）に、割れ目で分かれた岩の段を crack の濃さで重ねる。平均が 1。"""
    h = 0.075 * noise(21, 2.0, 6.0) + 0.012 * noise(22, 0.6, 1.8) + 0.002 * noise(23, 0.2, 0.6)
    a = lit(h, 0.5, shadow=False) * (1 + 0.02 * noise(24, 0.15, 0.6))
    gap, index, du, dv = cracks(30, 40, 0.16)
    rng = np.random.default_rng(41)
    tilt = rng.uniform(-0.07, 0.07, (30, 2))
    level = rng.choice([0.0, 0.22, 0.44], 30)
    h = level[index] + tilt[index, 0] * du + tilt[index, 1] * dv
    h = h + 0.035 * noise(42, 1.2, 3.5) + 0.002 * noise(43, 0.2, 0.6) - 0.16 * smooth(0.40, 0.0, gap)
    tone = rng.uniform(0.92, 1.08, 30)[index]
    b = lit(h, 0.46) * tone * (1 - 0.22 * smooth(0.30, 0.02, gap)) * (1 + 0.03 * noise(44, 0.15, 0.6))
    return even((1 + (a / a.mean() - 1) * BUMP) * (1 + (b / b.mean() - 1) * crack))


def tunnel(corners, crack=CRACK):
    return paint(sample(rock(crack), corners) * ROCK[0] * slope_light(corners), ROCK[1], corners)


# ---------------------------------------------------------------- 建物を隠したときの区画（Construction の 1〜9 番）

# 番号: 明るさと色味。前の絵の色を、差が 8 の倍数になるように 2 まで動かした
PLOTS = {1: (140, (32, 0, 40)), 2: (160, (-32, 0, -64)), 3: (178, (0, 0, -8)), 4: (138, (0, 0, 0)), 5: (128, (48, 0, -16)),
         6: (116, (24, 0, -24)), 7: (164, (-32, 0, -56)), 8: (136, (-24, 0, 32)), 9: (148, (24, 0, -48))}


@functools.lru_cache(maxsize=None)
def plot_ground():
    """ならした地面と、升の縁から 1.3m 内側を一回りする区画の線。平均が 1。"""
    u, v = metres()
    edge = np.minimum.reduce([u, v, METRES - u, METRES - v])
    line = smooth(0.30, 0.16, np.abs(edge - 1.3))
    tex = (1 + 0.022 * noise(61, 0.15, 0.6) + 0.028 * noise(62, 0.6, 2.4)) * (1 - 0.16 * line)
    return tex / tex.mean()


def plot(number):
    base, tint = PLOTS[number]
    return paint(sample(plot_ground()) * base, tint)


# ---------------------------------------------------------------- 送電の印（案 A）

BOLT = [(138, 158), (108, 198), (126, 198), (116, 232), (152, 186), (132, 186), (150, 158)]
TRIANGLE = {True: [(168, 196), (180, 214), (156, 214)], False: [(168, 214), (180, 196), (156, 196)]}
POWER = {(True, 1): (255, 206, 24), (True, 0): (136, 116, 40), (False, 1): (84, 190, 250), (False, 0): (52, 96, 128)}
INK = np.array((30.0, 30, 34))


def power_mark(frame, source):
    """稲妻の印。source は発電所（右下の三角が上向き）、違えば使う側（下向き）。frame 0 は止まっている（くすんだ色）。
    角の丸い濃い縁取りと、左上からの光のふくらみを付ける。"""
    k = 8
    im = Image.new("L", (TILE * k, TILE * k), 0)
    d = ImageDraw.Draw(im)
    for poly in (BOLT, TRIANGLE[source]):
        d.polygon([(x * k + k / 2, y * k + k / 2) for x, y in poly], fill=255)
    on = np.asarray(im.filter(ImageFilter.GaussianBlur(2.6 * k))) > 18
    face = np.asarray(im, float) / 255
    round_ = np.asarray(im.filter(ImageFilter.GaussianBlur(1.6 * k)), float) / 255
    gy, gx = np.gradient(round_)
    bevel = np.clip((gx * 0.75 + gy * 0.65) * k * 3.4, -1, 1)
    y = (np.arange(TILE * k) / k)[:, None]
    v = 1 + 0.30 * np.where(bevel > 0, bevel, bevel * 0.95) - 0.10 * (y - 195) / 37
    body = np.clip(np.array(POWER[source, frame], float) * v[..., None] + 38 * np.clip(bevel, 0, 1)[..., None], 0, 255)
    rgb = (INK + (body - INK) * face[..., None]) * on[..., None]
    cover = on.reshape(TILE, k, TILE, k).mean((1, 3))
    c = rgb.reshape(TILE, k, TILE, k, 3).mean((1, 3)) / np.maximum(cover, 1e-6)[..., None]
    return cell(np.round(c), cover >= 0.5)
