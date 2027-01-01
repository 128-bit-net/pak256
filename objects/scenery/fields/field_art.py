"""畑（作物の列・麦・刈り跡）の 1 升ぶんの模様。色と高さを作り、光・坂・シートは ../decor/ground_decor.py に任せる。MIT License。

緑の畑は、8 本の幅広い畝に、丸い株が 2 列ずつ互い違いに並び、畝の間に土の通り道がある。畝の数は、升の縦 128px を割って
間隔が半端になりにくい数にする（縮小でちらつかない）。
模様は「列を横切る向き x・列に沿う向き y」で作り（どちらも 0〜1 で 1 周）、最後に画面で右上がり（rise）か右下がり（fall）に向ける。

描き方は options で切り替える（0 が最初の絵。draw_fields.py の OPTIONS が本番）。
    light 1: 2 向きとも空の光を増やして陰を薄くする / 2: 陰の側が見える右上がりだけ大きく増やし、平均を右下がりにそろえる
    join  1: 株を詰める / 2: 株の間を低い葉でつなぐ
    edge  1: 手前の辺を、手前の升の葉がかぶさる画素だけ抜く / 2: さらに、通り道の真ん中に低い草を点々と生やす
    vary  1: 株の大きさと明るさの差を増やす / 2: さらに、葉の色味（黄・青）を株ごとに変える
    snow  1: 雪から出る葉を減らして丸くする / 2: 葉を出さず、畝の筋だけにする
    leaf  1: 外葉の切れ目と明るい縁 / 2: さらに、明るい芯と暗い裾
    soil  1: 土の道に寄せた色と、湿った通り道 / 2: さらに、乾いた粒と土くれ
"""
import functools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "decor"))
import palette as P  # noqa: E402
from ground_decor import F, N  # noqa: E402

TILE_M = 26.4
BEDS = 8
DEFAULTS = {"light": 0, "join": 0, "edge": 0, "vary": 0, "snow": 0, "leaf": 0, "soil": 0}
mix, smooth = F.mix, F.smooth
# soil 0（最初の絵）の土の色。本番は palette.py の EARTH_*
SOIL_DARK, SOIL, SOIL_LIGHT = (92, 76, 57), (117, 98, 73), (136, 116, 88)


def waves(shape=(N, N)):
    """1 升あたりの波の数 (列に沿う向き, 横切る向き)。"""
    return np.fft.fftfreq(shape[0], 1 / N)[:, None], np.fft.fftfreq(shape[1], 1 / N)[None, :]


def noise(seed, lo, hi, along=1.0):
    """波長 lo〜hi（m）の、升で 1 周する雑音（平均 0・標準偏差 1）。along は列に沿って伸ばす割合。"""
    fy, fx = waves()
    k = np.hypot(fx, fy * along) / TILE_M
    gain = np.exp(-(k * lo) ** 4 * 0.5) * (1 - np.exp(-(k * hi) ** 4))
    f = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).standard_normal((N, N))) * gain).real
    return f / f.std()


def calm(f, cycles=5.0, keep=0.15):
    """升に cycles 回より少ない長い波を弱める（升ごとに同じ染みが並んで見えるのを防ぐ）。平均は変えない。"""
    fy, fx = waves()
    k = np.hypot(fx, fy)
    gain = keep + (1 - keep) * (1 - np.exp(-(k / cycles) ** 4))
    gain[0, 0] = 1
    return np.stack([np.fft.ifft2(np.fft.fft2(f[..., i]) * gain).real for i in range(f.shape[-1])], -1)


def blur(f, radius):
    """半径 radius（m）のぼかし。"""
    fy, fx = waves()
    return np.fft.ifft2(np.fft.fft2(f) * np.exp(-2 * (np.pi * radius / TILE_M) ** 2 * (fx ** 2 + fy ** 2))).real


def plants(seed, lines, count, radius, tall, jitter, lobes=5, lobe=0.16, flat=2.0):
    """株を列に並べる。lines は列の中心 x の並び、count は 1 列の株の数。返すのは面の辞書。
    high: 株の高さ（m）、tone: 株ごとの色のばらつき -1〜1、hue: 株ごとの色味 -1〜1、core: 株の中心で 1・縁で 0、
    fan: 外葉の真ん中で 1・葉と葉の切れ目で -1。"""
    rng = np.random.default_rng(seed)
    extra = np.random.default_rng(seed + 100)
    out = {k: np.zeros((N, N)) for k in ("high", "tone", "hue", "core", "fan")}
    cell = TILE_M / N
    reach = int(radius[1] * (1 + lobe) / cell) + 2
    span = np.arange(-reach, reach + 1)
    for i, x0 in enumerate(lines):
        # 列の中で大きさと色の偏りが出ないように、等間隔の値を混ぜて配る
        sizes = rng.permutation(np.linspace(radius[0], radius[1], count))
        tones = rng.permutation(np.linspace(-1, 1, count))
        hues = extra.permutation(np.linspace(-1, 1, count))
        for j in range(count):
            x = x0 * N + rng.normal(0, jitter) / cell
            y = (j + 0.5 * (i % 2) + rng.uniform(-0.2, 0.2)) / count * N
            cx, cy = int(np.floor(x)), int(np.floor(y))
            dx, dy = (span + 0.5 + cx - x)[None, :] * cell, (span + 0.5 + cy - y)[:, None] * cell
            fan = np.cos(lobes * np.arctan2(dy, dx) + rng.uniform(0, 2 * np.pi))
            r = np.hypot(dx, dy) / (sizes[j] * (1 + lobe * fan))
            body = np.clip(1 - r ** flat, 0, 1) ** 0.75
            top = body * tall * (0.75 + 0.25 * sizes[j] / radius[1]) * rng.uniform(0.92, 1.08)
            at = np.ix_((span + cy) % N, (span + cx) % N)
            win = top > out["high"][at]
            values = {"high": top, "tone": tones[j], "hue": hues[j], "core": np.clip(1 - r, 0, 1), "fan": fan}
            for k, value in values.items():
                out[k][at] = np.where(win, value, out[k][at])
    return out


def ridge(x, rows):
    """畝の断面。列の中心で 1、間で 0。"""
    return 0.5 + 0.5 * np.cos(2 * np.pi * rows * x - np.pi)


def mix_to(c, colour, t):
    return c + np.clip(t, 0, 1)[..., None] * (np.asarray(colour, float) - c)


def soil(base, seed, style):
    """耕した土の色と土くれの面。高い所は乾いて明るく、低い所は湿って暗い。base は畝の断面 0〜1。"""
    clod = noise(seed, 0.35, 1.2)
    height = base * 0.8
    if not style:
        c = mix(SOIL_DARK, SOIL, 0.25 + 0.75 * height + 0.10 * clod)
        return mix_to(c, SOIL_LIGHT, 0.55 * smooth(0.55, 1.0, height + 0.08 * clod)), clod
    c = mix(P.EARTH_DARK, P.EARTH, 0.22 + 0.80 * height + 0.16 * clod)
    c = mix_to(c, P.EARTH_LIGHT, 0.55 * smooth(0.50, 1.0, height + 0.12 * clod))
    if style == 2:
        grain = noise(seed + 1, 0.22, 0.55)
        c = mix_to(c, P.EARTH_LIGHT, 0.75 * smooth(1.0, 1.9, grain))        # 乾いた粒
        c = mix_to(c, P.EARTH_DARK, 0.60 * smooth(1.0, 1.9, -grain))        # 粒の間の湿った穴
        clod = clod + 0.8 * grain
    return c, clod


def leaves(p, tex, o):
    """葉の色。株の裾は暗く、中心ほど明るい。株ごとに少しだけ違う。"""
    core, fan = p["core"], p["fan"]
    t = 0.30 + 0.75 * core + (0.22 if o["vary"] else 0.10) * p["tone"] + 0.13 * tex
    if o["leaf"]:
        outer = smooth(0.04, 0.22, core) * (1 - smooth(0.45, 0.70, core))   # 芯の外の、開いた葉
        t = t + outer * (0.34 * smooth(0.1, 0.9, fan) - 0.40 * smooth(0.1, 0.9, -fan))
    low = P.LEAF_DARK
    if o["leaf"] == 2:
        t = t - 0.12 * (1 - smooth(0.05, 0.25, core)) + 0.30 * smooth(0.55, 0.80, core)
        low = P.LEAF_DEEP
    c = mix(low, P.LEAF, 2 * t)
    c = mix_to(c, P.LEAF_COOL, 2 * t - 1)
    if o["leaf"] == 2:
        c = mix_to(c, P.LEAF_TIP, 1.2 * (t - 0.95))
    if o["vary"] == 2:
        c = c * (1 + p["hue"][..., None] * np.array((0.07, 0.015, -0.08)))
    return c


@functools.lru_cache(maxsize=None)
def _beds(key):
    """夏の畑の (色, 高さ m, 葉の割合)。"""
    o = dict(key)
    x = (np.arange(N) + 0.5) / N
    base = np.broadcast_to(smooth(0.10, 0.42, ridge(x, BEDS)), (N, N))
    lines = np.sort(np.concatenate([(np.arange(BEDS) + 0.5 + s) / BEDS for s in (-0.165, 0.165)]))
    count, radius = (24, (0.54, 0.64)) if o["join"] == 1 else (20, (0.50, 0.62))
    if o["vary"]:
        radius = (radius[0] - 0.08, radius[1] + 0.05)
    p = plants(21, lines, count, radius, 0.42, 0.07 if o["vary"] else 0.04, lobes=6, lobe=0.10, flat=2.6)
    tex = noise(22, 0.40, 0.9)
    ground, clod = soil(base, 23, o["soil"])
    high = p["high"]
    cover = smooth(0.05, 0.16, high)
    if o["join"] == 2:
        # 株の裾の低い葉。2 列それぞれの筋に沿って続き、縁は不ぞろい
        near = np.abs((x[:, None] - lines[None, :] + 0.5) % 1 - 0.5).min(1) * TILE_M
        mat = smooth(0.0, 0.30, 0.50 - near[None, :] + 0.10 * noise(25, 0.35, 1.0))
        under = mix(P.LEAF_DARK, P.LEAF, 0.42 + 0.22 * noise(26, 0.30, 0.8))
        ground = ground * (1 - 0.9 * mat[..., None]) + under * 0.9 * mat[..., None]
        high = np.maximum(high, 0.20 * mat)
    c = ground * (1 - cover[..., None]) + leaves(p, tex, o) * cover[..., None]
    h = 0.16 * base + high + 0.03 * tex * cover + 0.018 * clod * (1 - cover)
    if o["leaf"]:
        h = h + 0.05 * p["fan"] * cover * (1 - smooth(0.45, 0.70, p["core"]))
    if o["edge"] == 2:
        path = 1 - smooth(0.02, 0.13, ridge(x, BEDS))
        tuft = path[None, :] * smooth(0.55, 0.95, noise(27, 0.5, 1.6))
        c = mix_to(c, P.GRASS, 0.95 * tuft)
        h = h + 0.28 * tuft
    return c, h, np.maximum(cover, 0)


def snowed(height, cover, style, poking=P.LEAF_WINTER, amount=None):
    """雪をかぶせる。畝と株の形は丸く残り、株の肩から葉が少し出る。poking は出る葉の色、amount はその濃さ。"""
    soft = blur(height, 0.32 if style == 0 else 0.48)
    if style == 2:
        soft = 0.25 * soft + 0.75 * soft.mean(0, keepdims=True)              # 列に沿ってならす
    level = (soft - soft.min()) / (soft.max() - soft.min())
    drift = noise(41, 0.7, 2.2)
    if amount is None:
        amount = 0.12 if style else 0.27
    c = mix(P.SNOW_HOLLOW, P.SNOW_LIGHT, (0.12 + 0.88 * level if style < 2 else 0.12 + 0.62 * level) + 0.05 * drift)
    if style < 2:
        poke = height - blur(height, 0.32) + 0.035 * noise(42, 0.45, 1.1)    # まわりより出ている所
        c = mix_to(c, poking, amount * cover * smooth(0.05, 0.14, poke))
    return c, 0.42 * soft + 0.01 * drift


@functools.lru_cache(maxsize=None)
def _build(key, snow):
    c, h, cover = _beds(key)
    if snow:
        c, h = snowed(h, cover, dict(key)["snow"])
    return calm(c), h


# 陰の側が見える右上がりの色に掛ける割合（light 2）。平地の絵の平均が右下がりと同じになる
RISE_GAIN = 1.025


def full(options):
    o = {**DEFAULTS, **(options or {})}
    if set(o) != set(DEFAULTS):
        raise ValueError(sorted(set(o) - set(DEFAULTS)))
    return o


def pattern(rows_axis, snow, options=None):
    """畑の (色, 高さ m)。rows_axis は列の走る向き: "rise" は画面で右上がり（u が一定の線）、"fall" は右下がり（v が一定の線）。"""
    o = full(options)
    c, h = _build(tuple(sorted(o.items())), bool(snow))
    if rows_axis == "fall":
        return c.transpose(1, 0, 2), h.T
    if rows_axis != "rise":
        raise ValueError(rows_axis)
    return (c * RISE_GAIN if o["light"] == 2 and not snow else c), h


def light(rows_axis, snow, options=None):
    """ground_decor.shade に渡す光の割合。light 2 は、陰の側が見える右上がりだけ空の光を多くする。"""
    style = full(options)["light"]
    if snow or not style:
        return {}
    return {"ambient": 0.80 if style == 1 else {"rise": 0.84, "fall": 0.70}[rows_axis]}


# ---------------------------------------------------------------- 熟れた麦畑・刈り跡の畑

def ears(seed, count, radius, low, high):
    """麦の株を、向きの無い密なむらで一面に置く（1 升 count × count 株）。返すのは面の辞書。
    high: 高さ（m）、tone: 株ごとの明るさ -1〜1、hue: 株ごとの色味 -1〜1、core: 穂先で 1・株の縁で 0。"""
    rng = np.random.default_rng(seed)
    out = {"high": np.full((N, N), low * 0.6), "tone": np.zeros((N, N)), "hue": np.zeros((N, N)), "core": np.zeros((N, N))}
    cell = TILE_M / N
    reach = int(radius[1] / cell) + 2
    span = np.arange(-reach, reach + 1)
    at = (np.stack(np.meshgrid(np.arange(count), np.arange(count)), -1).reshape(-1, 2) + rng.random((count ** 2, 2))) / count * N
    size = rng.uniform(*radius, count ** 2)
    tall, tone, hue = rng.uniform(low, high, count ** 2), rng.uniform(-1, 1, count ** 2), rng.uniform(-1, 1, count ** 2)
    for (x, y), r, top, t, h in zip(at, size, tall, tone, hue):
        cx, cy = int(x), int(y)
        d = np.hypot((span + 0.5 + cx - x)[None, :], (span + 0.5 + cy - y)[:, None]) * cell / r
        core = np.clip(1 - d, 0, 1)
        z = np.where(d < 1, top * (0.45 + 0.55 * np.sqrt(core)), 0)
        where = np.ix_((span + cy) % N, (span + cx) % N)
        win = z > out["high"][where]
        for k, value in (("high", z), ("tone", t), ("hue", h), ("core", core)):
            out[k][where] = np.where(win, value, out[k][where])
    return out


@functools.lru_cache(maxsize=None)
def wheat(snow):
    """熟れた麦畑の (色, 高さ m)。畝の筋は出さず、穂の粒だけで面を作る（向き違いの物が無いため）。"""
    p = ears(51, 78, (0.25, 0.38), 0.36, 0.76)
    patch = noise(52, 1.5, 3.0)                                 # 株のまとまりごとの、ゆるい明暗と青み（風に揺れた面）
    if snow:
        c, h = snowed(0.55 * p["high"] + 0.05 * patch, np.ones((N, N)), 1, P.STRAW_WINTER, 0.55)
        return calm(c), h
    t = 0.10 + 0.62 * smooth(0.2, 0.74, p["high"]) + 0.30 * p["core"] + 0.15 * p["tone"] + 0.085 * patch
    c = mix(P.WHEAT_DEEP, P.WHEAT_DARK, 3 * t)
    c = mix_to(c, P.WHEAT, 3 * t - 1)
    c = mix_to(c, P.WHEAT_TIP, 3 * t - 2)
    c = mix_to(c, P.WHEAT_GREEN, 0.04 + 0.22 * smooth(0.2, 1.0, p["hue"]) - 0.06 * patch)
    return calm(c), p["high"] + 0.04 * patch


STUBBLE_ROWS = 16             # 1 升の切り株の列。葉物の畑（8 本）より細かい縞にして、畑の種類を見分ける


@functools.lru_cache(maxsize=None)
def _stubble(snow):
    x = (np.arange(N) + 0.5) / N
    base = np.broadcast_to(ridge(x, STUBBLE_ROWS), (N, N))
    p = plants(61, (np.arange(STUBBLE_ROWS) + 0.5) / STUBBLE_ROWS, 42, (0.30, 0.50), 0.26, 0.12, lobes=4, lobe=0.22, flat=2.2)
    cover = smooth(0.03, 0.10, p["high"])
    ground, clod = soil(0.35 + 0.45 * base, 63, 2)
    h = 0.07 * base + p["high"]
    if snow:
        # 切り株の列に積もった細い雪の畝。列の間のくぼみを雪の陰の色にして、等倍で縞が分かるようにする
        drift = noise(41, 0.7, 2.2)
        level = np.clip(smooth(0.12, 0.88, base) + 0.10 * noise(67, 0.5, 1.6), 0, 1)
        c = mix(P.SNOW_HOLLOW, P.SNOW_LIGHT, 0.05 + 0.85 * level + 0.05 * drift)
        c = mix_to(c, P.STRAW_WINTER, 0.50 * cover * smooth(0.35, 0.65, p["core"]) * smooth(0.0, 0.8, p["tone"]))     # 雪から出た切り口
        return calm(c), 0.13 * level + 0.01 * drift
    chaff = smooth(-0.5, 1.5, noise(64, 0.30, 0.8) + 0.35 * noise(65, 1.0, 2.6))     # 列の間に散ったわら
    ground = mix_to(ground, P.STRAW_DARK, 0.38 + 0.45 * chaff)
    ground = mix_to(ground, P.STRAW, 0.65 * smooth(0.6, 1.6, noise(66, 0.25, 0.6)))
    t = 0.18 + 0.85 * p["core"] + 0.24 * p["tone"] + 0.12 * p["fan"]
    c = mix_to(mix(P.STRAW_DARK, P.STRAW, 2 * t), P.STRAW_TIP, 2 * t - 1)
    c = c * (1 + p["hue"][..., None] * np.array((0.04, 0.01, -0.05)))
    return calm(ground * (1 - cover[..., None]) + c * cover[..., None]), h + 0.015 * clod * (1 - cover)


def stubble(rows_axis, snow):
    """刈り跡の畑の (色, 高さ m)。rows_axis は pattern と同じ。"""
    c, h = _stubble(bool(snow))
    if rows_axis == "fall":
        return c.transpose(1, 0, 2), h.T
    if rows_axis != "rise":
        raise ValueError(rows_axis)
    return c, h * (0.65 if snow else 1)                         # 雪の右上がりは陰の側が見えるので、低くして右下がりと濃さをそろえる
