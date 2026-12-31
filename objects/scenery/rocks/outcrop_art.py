"""露岩（斜面から出た岩盤の面）の形と描き方（numpy と Pillow）。MIT License。

岩盤を、地面からの高さの面 1 枚で持つ（板や石の組み合わせにしない）。面が草の高さより上に出た所だけが岩に見え、輪郭は不定形になる。
- 岩の帯は坂を横切り、高さの違う升の辺の真ん中を、どの坂でも同じ幅と高さで通る。平地は辺に届かない丸い岩の床。雑音は升で一周するので、隣の升の帯と形も色もつながる。
- 肌の色は地形の崖の壁（ground_art.cliff）と同じ。暗い所も崖の壁の暗い所で止める。
- 光と影は ground_decor.shade と同じ向き。地面は透け、影は半透明の黒（shadow.alpha）。

使い方（書き出した表と PNG は git に入れる）:
    python -X utf8 objects/scenery/rocks/outcrop_art.py                    # シートと表
    --compare <フォルダ> は比べ用。シートだけをそこへ出す
"""
import argparse
import functools
import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "decor"))
import ground_decor as G  # noqa: E402
import ground_art  # noqa: E402
from ground_field import SUN, dither_mask, mix, smooth, to_bytes  # noqa: E402
import shadow  # noqa: E402

TILE = 26.4
CELL, SS = G.CELL, G.SS
N = 640                               # 升 1 辺の升目
M = TILE / N                          # 升目 1 つの長さ（m）
DARK, LIGHT = (104, 92, 74), (146, 134, 112)      # ground_art.cliff の 2 色
SOIL = np.array((92, 84, 58.))
SNOW_SUN, SNOW_SHADE = np.array((192, 202, 217.)), np.array((158, 172, 194.))
AMBIENT = 0.62
EDGE = 0.70                           # 升の辺での帯の太り（升の中が 1）。どの坂も同じにして隣とそろえる
COST = 500                            # 置くときと撤去のときの費用


# ---------------------------------------------------------------- 升で一周する面

@functools.lru_cache(maxsize=None)
def noise(seed, lo, hi):
    """波長 lo〜hi（m）の雑音。平均 0・標準偏差 1。"""
    f = np.fft.fftfreq(N, M)
    k = np.hypot(f[None, :], f[:, None])
    white = np.fft.fft2(np.random.default_rng(seed).standard_normal((N, N)))
    g = np.fft.ifft2(white * np.exp(-(k * lo) ** 4 * 0.5) * (1 - np.exp(-(k * hi) ** 4))).real
    return g / g.std()


def blur(a, sigma):
    """sigma は m。"""
    f = np.fft.fftfreq(len(a), M)
    k2 = f[None, :] ** 2 + f[:, None] ** 2
    return np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * np.pi ** 2 * sigma ** 2 * k2)).real


@functools.lru_cache(maxsize=None)
def grid():
    t = (np.arange(N) + 0.5) * M
    return np.meshgrid(t, t)                       # x（u の向き）, y（v の向き）


@functools.lru_cache(maxsize=None)
def facets(count, seed, lean, step, soft):
    """割れ肌。場所ごとに傾きの違う小さい面の集まり（m）。境目はゆがませ、格子や板に見せない。soft は境目の段をならす幅（m）。"""
    rng = np.random.default_rng(seed)
    x, y = grid()
    size = TILE / np.sqrt(count)
    wx = 0.12 * size * noise(seed + 1, 0.5 * size, 1.6 * size)
    wy = 0.12 * size * noise(seed + 2, 0.5 * size, 1.6 * size)
    best, out = np.full((N, N), 1e9), np.zeros((N, N))
    reach = int(min(2.8 * size / M, N // 2 - 1))        # この外の点は一番近い点にならない
    for cx, cy in rng.random((count, 2)) * TILE:
        box = np.ix_(np.arange(int(cy / M) - reach, int(cy / M) + reach) % N, np.arange(int(cx / M) - reach, int(cx / M) + reach) % N)
        dx, dy = (x[box] - cx + TILE / 2) % TILE - TILE / 2, (y[box] - cy + TILE / 2) % TILE - TILE / 2
        d, old = (dx + wx[box]) ** 2 + (dy + wy[box]) ** 2, best[box]       # ゆがみは境目だけ。面そのものは平らなまま
        a, b = rng.normal(0, lean, 2)
        out[box] = np.where(d < old, a * dx + b * dy + rng.uniform(-step, step), out[box])
        best[box] = np.minimum(old, d)
    return blur(out, soft)


# ---------------------------------------------------------------- 岩の帯の場所

def bands(slope):
    """岩の帯の (中心の線から下る向きへの距離 m, 線に沿った位置 0〜1) の並び。始めが大きい面。

    1 段の坂の帯は高さの真ん中の等高線。2 段の角がある坂は steep_bands。1 つの角だけ高さが違う坂は、その角を中心にした円の弧で、どの坂も辺の真ん中を直角に通る。"""
    sw, se, ne, nw = G.corners(slope)
    x, y = grid()
    if max(sw, se, ne, nw) > 1:
        return steep_bands((sw, se, ne, nw), x, y)
    if slope == 0:                                  # 平地の岩は丸い床（shape の patch）。ここは割れ目の向きだけに使う
        a, b = (x - y) / np.sqrt(2), (x + y - TILE) / np.sqrt(2)
        return [(b - 0.5 + 0.12 * a, a / 21 + 0.5)]
    if nw == ne and sw == se:
        return [((y - TILE / 2) * (1 if nw else -1), x / TILE)]
    if nw == sw and ne == se:
        return [((x - TILE / 2) * (1 if nw else -1), y / TILE)]
    total = sw + se + ne + nw
    odd = 1 if total in (1, 2) else 0               # 弧の中心にする角の高さ（向かい合う 2 つが高い坂は、弧も 2 つ）
    out = []
    for high, cx, cy in ((se, 1, 1), (sw, 0, 1), (ne, 1, 0), (nw, 0, 0)):
        if high == odd:
            dx, dy = np.abs(x - cx * TILE), np.abs(y - cy * TILE)
            r = np.hypot(dx, dy) - TILE / 2
            out.append((r if odd else -r, np.arctan2(dy, dx) / (np.pi / 2)))
    return out


def steep_bands(h, x, y):
    """2 段の角がある坂の bands。h は sw, se, ne, nw（隣り合う順）の高さ。

    帯は高さの違う辺の真ん中を 1 回ずつ通り、同じ高さの辺は通らない（隣の升の帯とつながる）。違う辺が 3 本の坂は帯が 2 つに分かれる。"""
    def arc(i):                                     # 角 i を中心にした円の弧。角が高ければ外へ、低ければ角へ下る
        cx, cy = ((0, 1), (1, 1), (1, 0), (0, 0))[i]
        dx, dy = np.abs(x - cx * TILE), np.abs(y - cy * TILE)
        r = np.hypot(dx, dy) - TILE / 2
        return (r if h[i] > h[i - 1] else -r), np.arctan2(dy, dx) / (np.pi / 2)

    def line(e):                                    # 辺 e（角 e と e+1）に平行な帯。低い側へ下る
        out, along = ((y - TILE / 2, x), (x - TILE / 2, y), (TILE / 2 - y, x), (TILE / 2 - x, y))[e]
        return (out if h[e] < h[e - 1] else -out), along / TILE

    same = [e for e in range(4) if h[e] == h[(e + 1) % 4]]
    if len(same) == 2:
        if same[1] - same[0] == 2:
            return [line(same[0])]
        return [arc(next(i for i in range(4) if i not in same and (i - 1) % 4 not in same))]
    if len(same) == 1:
        e = same[0]
        c, d = (e + 2) % 4, (e + 3) % 4
        if h[e] == 1:
            return [arc(c), arc(d)]
        return [line(e), arc(c if h[c] == 2 - h[e] else d)]
    first = 0 if all((h[i] - h[i - 1]) * (h[i] - h[(i + 1) % 4]) > 0 for i in (0, 2)) else 1     # 両隣より高いか低い角の対
    return [arc(first), arc(first + 2)]


def rim(h, out):
    """下の縁。out は縁から外への距離（m）。急に切れ落ちる所と、草の下へなだらかに潜る所が混ざる。"""
    drop = smooth(-0.5, 0.5, noise(16, 3.5, 10))    # 1 が切れ落ちる所
    width = 2.8 - 2.2 * drop
    return h - (h + 0.4) * smooth(-0.55, 0.45, out / width)


def body(down, along, big):
    """帯 1 本の岩の高さ（m。草に隠れる所は負）と、下の縁の位置（m）。"""
    inside = np.sin(np.pi * np.clip(along, 0, 1)) if big else 0.0     # 辺で 0、升の中で 1
    swell = EDGE + (1 - EDGE) * inside
    calm = 0.2 + 0.8 * inside                       # 辺では輪郭のうねりを抑え、どの辺もほぼ同じ幅にする
    down = down + 0.55 * calm * noise(11, 5, 14) + 0.10 * noise(12, 2.0, 5)
    lower = 1.0 + (2.8 + 0.4 * calm * noise(13, 6, 16)) * swell
    upper = -1.0 - (4.4 + 0.7 * calm * noise(14, 6, 16)) * swell
    span = lower - upper
    s = (down - upper) / span                       # 上の縁が 0、下の縁が 1
    h = (0.35 + 1.0 * swell) * (0.26 * smooth(0, 0.2, s) + 0.74 * np.clip(s, 0, 1) ** 1.1)
    h = h - np.clip(-s, 0, 1) * span * 0.30         # 上の縁は芝の下へ潜る
    return rim(h, down - lower), lower


def patch(cx, cy, r, long, turn, top, wave):
    """丸みのある低い岩の面 1 つの高さ（m）。wave は輪郭のうねり（2・3 倍の角の振れと位相）。"""
    x, y = grid()
    a = (x - cx) * np.cos(turn) + (y - cy) * np.sin(turn)
    b = (y - cy) * np.cos(turn) - (x - cx) * np.sin(turn)
    t = np.arctan2(b, a / long)
    edge = r * (1 + wave[0] * np.cos(2 * t + wave[1]) + wave[2] * np.cos(3 * t + wave[3]))
    out = np.hypot(a / long, b) - edge + 0.05 * r * noise(12, 2.0, 5)
    return rim(top * (1 - 0.35 * np.clip(1 + out / r, 0, 1) ** 2), out)


def cracks(down, along):
    """浅い割れ目（0〜1）。帯を斜めに横切る 3 本と、そのうち 2 本をつなぐ 1 本。"""
    out = np.zeros((N, N))
    bend = 0.55 * noise(21, 3.0, 9) + 0.10 * noise(22, 0.9, 2.5)
    lines = [((along - at) * TILE - lean * down + bend) / np.sqrt(1 + lean ** 2) for at, lean in ((0.22, 0.45), (0.50, -0.40), (0.76, 0.55))]
    for d, width in zip(lines, (0.24, 0.30, 0.22)):
        out = np.maximum(out, smooth(width * 1.7, width * 0.5, np.abs(d)))
    link = smooth(0.40, 0.11, np.abs(down + 0.8 - 0.16 * (along - 0.63) * TILE + bend))
    out = np.maximum(out, link * smooth(-0.1, 0.1, lines[1]) * smooth(0.1, -0.1, lines[2]))
    return out * smooth(0.02, 0.12, along) * smooth(0.98, 0.88, along)


def stone(h, base, rng, cx, cy, r):
    """崩れた石 1 つを、高さの面 h に足す（平面で欠いた低い塊）。"""
    n = int(r * 1.5 / M) + 2
    i, j = int(cx / M), int(cy / M)
    if min(i, j) < n or max(i, j) >= N - n:
        return
    box = np.s_[j - n:j + n, i - n:i + n]
    x, y = grid()
    dx, dy = x[box] - cx, y[box] - cy
    top = r * rng.uniform(0.5, 0.7) + dx * rng.normal(0, 0.22) + dy * rng.normal(0, 0.22)
    turn = rng.uniform(0, 2 * np.pi)
    for k in range(6):
        a = turn + k * np.pi / 3 + rng.normal(0, 0.22)
        top = np.minimum(top, (r * rng.uniform(0.75, 1.1) - dx * np.cos(a) - dy * np.sin(a)) * rng.uniform(1.1, 2.4))
    h[box] = np.maximum(h[box], np.where(top > 0, np.maximum(base[box], 0) + top, -1))


@functools.lru_cache(maxsize=2)
def shape(slope):
    """(割れ目を彫る前の岩の高さ m, 割れ目 0〜1)。高さが草より低い所は地面。"""
    x, y = grid()
    h, crack = np.full((N, N), -1.0), np.zeros((N, N))
    found = bands(slope)
    rng = np.random.default_rng(400 + slope)
    rough = facets(26, 31, 0.10, 0.09, 0.14) + facets(80, 35, 0.045, 0.025, 0.12) + 0.012 * noise(33, 0.9, 2.6)
    feet = []
    for k, (down, along) in enumerate(found):
        if slope == 0:
            part = patch(TILE * 0.50, TILE * 0.50, 5.6, 1.12, -np.pi / 4, 0.75, (0.07, 0.6, 0.08, 2.0))
        else:
            part, lower = body(down, along, k == 0)
            gy, gx = np.gradient(down, M)
            at = np.flatnonzero((np.abs(down - lower - 0.8) < 0.12) & (along > 0.15) & (along < 0.85) & (gx + gy > -0.2))   # 奥へ下る縁には置かない
            if len(at):
                feet += [(x.flat[i], y.flat[i]) for i in rng.choice(at, 5 if k == 0 else 2)]
        if k == 0:
            crack = cracks(down, along) * smooth(0.15, 0.55, part)
        h = np.maximum(h, part)
    # 離れた小さい面。帯から離れた所に 1〜2 つ。大きさ・長さ・向きをばらす
    close = blur((h > 0) * 1.0, 2.2)
    inner = np.minimum(np.minimum(x, TILE - x), np.minimum(y, TILE - y))
    spots = []
    for want in range(2 if len(found) == 1 else 1):
        free = (inner > 3.4) & np.all([np.hypot(x - a, y - b) > 9 for a, b in spots] or [inner > 0], 0)
        ok = np.flatnonzero(free & (close < (0.03 if want else max(0.03, close[free].min() * 1.2))))
        if len(ok):
            i = rng.choice(ok)
            spots.append((x.flat[i], y.flat[i]))
            wave = (rng.uniform(0.05, 0.14), rng.uniform(0, 6.28), rng.uniform(0.08, 0.16), rng.uniform(0, 6.28))
            h = np.maximum(h, patch(*spots[-1], (2.1, 1.35)[want] * rng.uniform(0.9, 1.1), rng.uniform(1.0, 1.4), rng.uniform(0, np.pi), (0.60, 0.48)[want], wave))
    h = h + 0.26 * np.tanh(rough / 0.26) * smooth(0.10, 0.85, h)      # 面の段は頭打ち（角や穴を作らない）
    for cx, cy in feet:                                         # 下の縁の前に崩れた石
        r = 0.45 + 0.40 * rng.random() ** 1.5
        stone(h, h.copy(), rng, cx + rng.normal(0, 0.4), cy + rng.normal(0, 0.4), r)
    return h, crack


# ---------------------------------------------------------------- 光と色

def beyond(f, h, *rest):
    """升の外へ端の高さを延ばしてから f を掛ける（反対の辺の岩の影が回り込まず、隣の升の帯とはつながる）。"""
    pad = 100
    out = f(np.pad(h, pad, "edge"), *rest)
    crop = np.s_[pad:-pad, pad:-pad]
    return tuple(o[crop] for o in out) if isinstance(out, tuple) else out[crop]


def lighting(h):
    """ground_decor.shade と同じ太陽。(岩の明るさ, 影の割合, 上を向く度合い)。"""
    z = blur(h, 0.06) / M                                      # 升目の単位
    du, dv = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / 2, (np.roll(z, -1, 0) - np.roll(z, 1, 0)) / 2
    hp, hq = (du - dv) / np.sqrt(2), (du + dv) / np.sqrt(2)
    up = 1 / np.sqrt(1 + hp ** 2 + hq ** 2)
    ndl = np.clip((-hp * SUN[0] - hq * SUN[1] + SUN[2]) * up, 0, None) / SUN[2]
    tan, step = SUN[2] / -SUN[0], np.sqrt(2)
    over = np.full(h.shape, -99.0)
    for i in range(1, int((z.max() - z.min()) / (tan * step)) + 2):
        over = np.maximum(over, np.roll(z, (-i, i), (0, 1)) - z - i * step * tan)
    dark = smooth(0, 0.18 / M, over)
    return ndl * (1 - dark), dark, up


@functools.lru_cache(maxsize=None)
def wall_dark():
    """崖の壁（日陰の側）の暗い所の明るさ。岩の陰はここで止める。"""
    return float(np.percentile(ground_art.wall_pattern("slope").mean(-1), 3) * ground_art.WALL_LIGHT[0])


def skin(field, z):
    """面の雑音を、高さでもずらして読む（切り立った面で縦に伸びない）。升で一周したまま。"""
    j, i = np.mgrid[0:N, 0:N]
    k = (z / M).astype(int)
    return field[(j + k) % N, (i + k * 2 // 3) % N]


def paint(slope, snow):
    """(色, 岩か, 地面の影の濃さ, 高さ m)。"""
    h, crack = shape(slope)
    if snow:
        crack = 0.25 * crack                         # 割れ目は雪で埋まる
    h = h - 0.28 * crack
    ground = np.maximum(h, 0)
    tuft = 0.15 + 0.025 * noise(41, 0.8, 2.0) + 0.05 * noise(42, 2.0, 5.0)       # 根元と縁に食い込む草の高さ
    rock = blur((h > np.maximum(tuft, 0.08)) * 1.0, 0.18) > 0.5                 # 1〜2px のかけらは残さない
    sun, dark, up = beyond(lighting, ground)
    hollow = np.clip(beyond(blur, ground, 0.5) - ground, 0, None)                      # くぼみ
    near = np.clip(beyond(blur, ground, 0.22) - ground, 0, None)
    light = AMBIENT * G.SKY_TINT * ((0.5 + 0.5 * up) * (1 - 0.55 * smooth(0, 0.5, hollow)))[..., None] + (1 - AMBIENT * G.SKY_TINT) * sun[..., None]
    light = np.minimum(1 + (light - 1) * 1.05, 1.25)
    # 崖の壁の肌: 2 色のむらと粗い粒、すじ
    tone = 0.56 + 0.19 * skin(noise(51, 1.2, 4.4), ground) + 0.10 * skin(noise(52, 0.5, 1.4), ground)
    v = 0.98 + 0.075 * skin(noise(53, 0.22, 0.75), ground) + 0.05 * skin(noise(54, 0.6, 2.0), ground)
    layer = np.sin(2 * np.pi * ground / 0.62 + 1.6 * noise(55, 2, 7))              # 切り立った面の、横の地層
    v = 1.05 * v + 0.10 * layer * smooth(0.85, 0.60, up) - 0.42 * crack - 0.26 * smooth(0.03, 0.16, near)
    colour = mix(DARK, LIGHT, tone) * v[..., None] * light
    edge = smooth(0.22, 0.02, h - tuft) * (0.55 + 0.25 * noise(43, 0.8, 2.4)).clip(0, 1)      # 縁は土と枯れ草の色
    colour = colour + 0.6 * edge[..., None] * (SOIL * light - colour)
    low = wall_dark()
    grey = colour.mean(-1)
    colour = colour * (np.logaddexp(grey / 6, low / 6) * 6 / np.maximum(grey, 1))[..., None]    # 暗い側をなだらかに止める
    if snow:
        soft = beyond(blur, ground, 0.20)
        gy, gx = np.gradient(soft, M)
        steep = np.hypot(gx, gy)
        bare = smooth(0.36, 0.62, blur(steep, 0.18) + 0.13 * noise(61, 1.8, 6.0) + 0.12 * smooth(0.4, 1.3, soft))
        bare = bare * smooth(0.30, -0.05, blur(gx + gy, 0.18))                    # 奥へ落ちる縁は細い線になるので雪のまま
        bare = smooth(0.38, 0.66, blur(bare, 0.42))                               # 小さい点と細い筋は雪に埋める
        lit = np.clip(0.35 + 0.65 * blur(sun, 0.12), 0, 1.05)
        white = SNOW_SHADE + (SNOW_SUN - SNOW_SHADE) * lit[..., None]
        colour = colour * 0.90 + 0.10 * SNOW_SHADE
        colour = white + bare[..., None] * (colour - white)
    veil = 1 - (1 - 0.34 * dark) * (1 - 0.42 * smooth(0.02, 0.30, hollow))
    return colour, rock, veil, ground


# ---------------------------------------------------------------- 坂に投影する

def cell(slope, snow):
    """1 マス（RGBA）。画面の列ごとに手前から奥へたどり、手前に隠れない点だけを塗る（ground_decor.project と同じ）。"""
    colour, rock, veil, height = paint(slope, snow)
    size = CELL * SS
    d = ((np.arange(size) + 0.5) / SS - 128) / 128.0
    lo, hi = np.abs(d), 2 - np.abs(d)
    pick = np.full((size, size), -1)
    rows = np.arange(size)[:, None]
    ybuf, steps = None, 1400
    for k in range(steps):
        s = hi - (hi - lo) * k / (steps - 1)
        u, v = np.clip((s + d) / 2, 0, 1 - 1e-6), np.clip((s - d) / 2, 0, 1 - 1e-6)
        ground_y = (128 + 64 * s - G.STEP * G.faces(slope, u, v)[0]) * SS
        at = (v * N).astype(int) * N + (u * N).astype(int)
        if ybuf is None:
            ybuf = np.round(ground_y).astype(int)
        top = np.clip(np.round(ground_y - height.flat[at] * G.PX_UP * SS).astype(int), 0, size)
        cols = np.flatnonzero(top < ybuf)
        if not len(cols):
            continue
        low = top[cols].min()
        block = rows[low:ybuf[cols].max()]
        r, j = np.nonzero((block >= top[cols]) & (block < ybuf[cols]))
        pick[r + low, cols[j]] = at[cols[j]]
        ybuf = np.minimum(ybuf, top)
    seen = pick >= 0
    at = np.maximum(pick, 0)
    solid = seen & rock.flat[at]
    _, gu, gv = G.faces(slope, (at % N + 0.5) / N, (at // N + 0.5) / N)
    c = np.clip(colour.reshape(-1, 3)[at] * G.light_factor(gu, gv)[..., None], 0, 250)

    def pixels(f):
        return f.reshape(CELL, SS, CELL, SS, *f.shape[2:]).sum((1, 3))

    count, open_ = pixels(solid * 1.0), pixels((seen & ~solid) * 1.0)
    rgb = pixels(c * solid[..., None]) / np.maximum(count, 1)[..., None]
    w = pixels(veil.flat[at] * (seen & ~solid)) / np.maximum(open_, SS * SS / 2)
    img = np.zeros((CELL, CELL, 4), np.uint8)
    img[..., 3] = shadow.alpha(np.where(w < 0.05, 0, np.minimum(w, shadow.CAP)))
    on_tile = ~np.isnan(G.ground_points(slope)[0])
    img[~on_tile, 3] = 0                                # 影は升の地面の上だけ
    img[img[..., 3] == 0, :3] = G.CLEAR
    opaque = count >= SS * SS / 2
    img[opaque, :3] = to_bytes(rgb, np.tile(dither_mask(), (2, 1)))[opaque]
    img[opaque, 3] = 255
    return Image.fromarray(img)


def pair(slope):
    return [cell(slope, snow) for snow in (False, True)]


def sheet():
    """夏と雪の坂の形ごと。並びは ground_decor.open_sheet と同じ。"""
    out = Image.new("RGBA", (CELL * G.COLUMNS, CELL * G.SLOPE_ROWS * 2), G.CLEAR + (0,))
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        for i, images in enumerate(pool.map(pair, G.SLOPES)):
            row, col = divmod(i, G.COLUMNS)
            for season, image in enumerate(images):
                out.paste(image, (col * CELL, (season * G.SLOPE_ROWS + row) * CELL))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare", metavar="フォルダ")
    args = ap.parse_args()
    folder = args.compare or HERE
    os.makedirs(folder, exist_ok=True)
    sheet().save(os.path.join(folder, "rock_outcrop.png"))
    if args.compare:
        return
    header = "# 斜面に置く岩（露岩）。この表と PNG は outcrop_art.py が書き出す。直すときはスクリプトを直して流し直す。"
    with open(os.path.join(HERE, "rock_outcrop.yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(G.table("pak256_rock_outcrop", "rock_outcrop", COST, header, trees_on_top=1))


if __name__ == "__main__":
    main()
