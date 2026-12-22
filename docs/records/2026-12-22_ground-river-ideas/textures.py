"""#905 の地面と水の案を描く。MIT License。

使い方（リポジトリの直下で。numpy と Pillow。草の案 A だけは、先に Blender で grass_raw.png を描いておく）:
    python -X utf8 docs/records/2026-12-22_ground-river-ideas/textures.py [名前 ...]     例: grass_b water_a
書く物: ground_<物>_<案>.png（256×256。ClimateTexture の 1 枚と同じ形）、water_<案>.png（ゲームの Water と同じ 8 列 6 行）。
"""
import functools
import sys

import numpy as np
from PIL import Image

import field as F
from field import HERE, ROOT, band, mix, smooth

import draw_ground as gr  # noqa: E402

FRAMES, DEPTHS = 8, 6


# ---------------------------------------------------------------- 草（温帯）

GRASS = (93, 124, 60)


def grass_a():
    """草の房。Blender の 3 倍の絵を縮め、長い波のむらを抑え、明暗の差を弱める。"""
    raw = Image.open(f"{ROOT}/build/ground_ideas/grass_raw.png").convert("RGB").reduce(3)
    t = np.asarray(raw).astype(float)[128:256]
    t = F.flatten(F.match_mean(t, GRASS), 40, 0.3)
    return GRASS + (t - GRASS) * 0.62


def grass_b():
    """刈った草地のような静かな面。ゆるい色のむら（黄緑と青緑）と、毛羽のような細かい粒だけ。"""
    tone = band(11, 14, 60, tilt=0.5)
    hue = band(12, 18, 70, tilt=0.5)
    nap = band(13, 1.3, 5, angle=90, stretch=0.6)
    c = mix((87, 122, 58), (99, 126, 62), 0.5 + 0.15 * hue)
    return F.shrink(c * (1 + 0.020 * tone + 0.034 * nap)[..., None])


# ---------------------------------------------------------------- 砂（砂漠）

SAND = (193, 168, 118)      # 光の当たる坂（×1.19・×1.25）で赤が頭打ちにならない明るさ


def sand_a():
    """風の波（さざ波）。山の風下が急な波を、太陽の向きの陰で見せる。波はところどころで途切れて枝分かれする。"""
    x, y = F.grid()
    a, b = F.lattice(x, y)
    bend = band(21, 34, 100, tilt=0.6)
    phase = 2 * np.pi * (17 * a + 9 * b) + 1.5 * bend
    s = np.sin(phase)
    ripple = s + 0.28 * np.sin(2 * phase + 0.8)
    strength = 0.75 + 0.25 * np.clip(band(22, 16, 60), -2, 2)
    grit = band(23, 0.7, 2.2)
    h = 0.40 * strength * ripple + 0.10 * grit
    light = F.lit(h, ambient=0.5)
    c = mix((176, 150, 106), (200, 178, 132), 0.5 + 0.16 * ripple * strength + 0.12 * band(24, 12, 40))
    c = c * (1 + 0.62 * (light - light.mean()) + 0.035 * grit)[..., None]
    return F.flatten(F.match_mean(F.shrink(c), SAND), 40, 0.35)


def sand_b():
    """ならした砂。波は描かず、ゆるい色のむらと細かい粒だけ。"""
    tone = band(31, 16, 60, tilt=0.4, angle=35, stretch=1.4)
    c = mix((182, 157, 111), (199, 176, 130), 0.5 + 0.20 * tone)
    return F.match_mean(F.shrink(c * (1 + 0.034 * band(32, 0.9, 3))[..., None]), SAND)


# ---------------------------------------------------------------- 雪

SNOW = (187, 197, 212)


def snow_limit(rgb):
    """2 段の坂の明るい面で白く飛ぶ画素（赤が 200 以上）が 1 割に収まるように、明るい側だけを詰める。"""
    top = 204.0
    r = rgb[..., :1]
    return np.where(r > top - 12, rgb - (r - (top - 12)) * 0.55, rgb)


def snow_a():
    """風が削った雪（風と直角に並ぶ、うろこ状の浅い段）と、ざらめの粒。段の陰は青い。"""
    drift = band(41, 9, 32, angle=58, stretch=2.4, tilt=0.2)
    grit = band(43, 0.7, 2.4)
    h = 0.62 * np.tanh(1.2 * drift) + 0.10 * band(42, 3.5, 10, angle=62, stretch=2.0) + 0.09 * grit
    light = F.lit(h, ambient=0.55)
    c = mix((140, 160, 192), (214, 219, 226), 0.64 + 1.0 * (light - light.mean()))
    return snow_limit(F.even(F.flatten(F.match_mean(F.shrink(c), SNOW), 40, 0.4)))


def snow_b():
    """積もったばかりの雪。角の無いゆるいうねりの、淡い青い陰だけ。粒はほとんど見えない。"""
    swell = band(51, 20, 60, angle=55, stretch=1.5)
    light = F.lit(0.42 * swell, ambient=0.6, shadow=False)
    c = mix((150, 168, 198), (212, 218, 226), 0.62 + 0.06 * np.tanh(1.1 * (light - light.mean()) / light.std()))
    return snow_limit(F.match_mean(F.shrink(c * (1 + 0.012 * band(52, 1.0, 3))[..., None]), SNOW))


# ---------------------------------------------------------------- 水

#          浅い → 深い（本体が使うのは 0〜4）
BODY = [(64, 116, 142), (50, 100, 134), (40, 85, 122), (32, 71, 109), (26, 58, 95), (22, 49, 84)]
HORIZON, ZENITH = np.array((196, 212, 224.)), np.array((104, 146, 188.))


@functools.lru_cache(maxsize=None)
def wave_set(seed, lo, hi, count, wind, spread, slope):
    """さざ波の組 (m, n, コマの回数, 傾き, 位相)。m・n は斜め格子の整数の波数なので周期が合い、
    コマの回数も整数なので 8 コマで元に戻る。wind は波の進む向き（度。画面の右から手前へ）。"""
    rng = np.random.default_rng(seed)
    found = []
    while len(found) < count:
        lam = np.exp(rng.uniform(np.log(lo), np.log(hi)))
        ang = np.radians(wind + rng.normal(0, spread))
        kp, kq = np.cos(ang) / lam, np.sin(ang) / lam            # 1 / 横の px
        # x の周波数 = (m + n) / 256、y の周波数 = (m - n) / 128。q は画面の縦の 2 倍
        m, n = round((kp * 256 + kq * 2 * 128) / 2), round((kp * 256 - kq * 2 * 128) / 2)
        if (m, n) != (0, 0) and all((m, n) != f[:2] for f in found):
            found.append((m, n, 1 if lam > 11 else int(rng.integers(1, 3)), slope * rng.uniform(0.6, 1.3), rng.uniform(0, 2 * np.pi)))
    return found


def surface(waves, frame, x, y):
    """波の組の傾き (hp, hq) と高さ。"""
    a, b = F.lattice(x, y)
    hp = hq = h = 0.0
    for m, n, turns, s, ph in waves:
        kp, kq = (m + n) / 256, (m - n) / 256
        k = np.hypot(kp, kq)
        t = 2 * np.pi * (m * a + n * b - turns * frame / FRAMES) + ph
        hp, hq, h = hp + s * kp / k * np.cos(t), hq + s * kq / k * np.cos(t), h + s / (2 * np.pi * k) * np.sin(t)
    return hp, hq, h


def reflect(body, hp, hq, gain=1.0):
    """水の色に、空の映りを足す。手前へ傾いた面は水の中が見え、奥へ傾いた面は地平に近い明るい空を映す。"""
    n = np.stack([-hp, -hq, np.ones_like(hp)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    cos = np.clip(n @ F.VIEW, 0.02, 1)
    fres = np.clip(0.02 + 0.98 * (1 - cos) ** 5, 0, 1) * gain
    up = np.clip(2 * cos * n[..., 2] - F.VIEW[2], 0, 1)
    sky = HORIZON + (ZENITH - HORIZON) * np.sqrt(up)[..., None]
    fres = (0.34 * np.tanh(fres / 0.34))[..., None]        # 空の映りが白い筋にならないように頭を丸める
    return np.asarray(body, float) * (1 - fres) + sky * fres


@functools.lru_cache(maxsize=2)
def _ripples(frame, xy):
    x, y = xy
    return surface(wave_set(61, 8, 24, 34, 62, 42, 0.036), frame, x, y)


class Points(tuple):
    """画素の座標の組。同じ組を覚えておくために、中身でなく物で見分ける。"""
    __hash__ = object.__hash__
    __eq__ = object.__eq__


def water_a_colour(body, frame, xy):
    """小さな波の立つ水。波長 8〜24px の波を重ね、波の背に空が映る。"""
    hp, hq, h = _ripples(frame, xy)
    c = reflect(body, hp, hq, 2.0)
    crest = smooth(1.2, 3.2, h / h.std())
    return c + crest[..., None] * np.array((14, 15, 14.))


@functools.lru_cache(maxsize=None)
def _sheen():
    return band(71, 20, 64, angle=0, stretch=3.0, tilt=0.4), band(72, 24, 64, angle=0, stretch=2.0)


def shift(f, dx, dy):
    """周期つきの面を、小数の画素だけずらす（コマごとの動き）。"""
    fx = np.fft.fftfreq(f.shape[1], 1 / F.SS)[None, :]
    fy = np.fft.fftfreq(f.shape[0], 1 / F.SS)[:, None]
    return np.fft.ifft2(np.fft.fft2(f) * np.exp(-2j * np.pi * (fx * dx + fy * dy))).real


@functools.lru_cache(maxsize=2)
def _calm(frame):
    t = 2 * np.pi * frame / FRAMES
    f1, f2 = _sheen()
    return 0.75 * shift(f1, 4.5 * np.cos(t), 1.8 * np.sin(t)) + 0.45 * shift(f2, -4.0 * np.sin(t), 1.8 * np.cos(t))


def water_b_colour(body, frame, xy):
    """凪いだ水。空の映りの、横に長いゆるい明暗だけ。小さな円を描いてゆれ、8 コマで戻る。"""
    body = np.asarray(body, float)
    k = 0.10 + 0.045 * np.tanh(0.8 * _calm(frame))
    return body + k[..., None] * (HORIZON - body)


WATER = {"a": water_a_colour, "b": water_b_colour}


GRID = Points(F.grid())


def water_torus(idea, depth, frame):
    """水 1 コマの、輪の色（H×W×3。整数）。"""
    c = F.shrink(WATER[idea](BODY[depth], frame, GRID))
    return F.finish(F.even(c) if idea == "a" else c)


DIAMOND = np.array([[gr.covered(gr.column_span(0, 0, 0, 0), x, y) for x in range(256)] for y in range(256)])


def water_sheet(idea):
    out = np.zeros((256 * DEPTHS, 256 * FRAMES, 4), np.uint8)
    for f in range(FRAMES):
        for d in range(DEPTHS):
            cell = out[d * 256:d * 256 + 256, f * 256:f * 256 + 256]
            cell[DIAMOND, :3] = F.square(water_torus(idea, d, f))[DIAMOND]
            cell[DIAMOND, 3] = 255
    return out


GROUND = {"grass_a": grass_a, "grass_b": grass_b, "sand_a": sand_a, "sand_b": sand_b, "snow_a": snow_a, "snow_b": snow_b}


def main(names):
    for name in names or [*GROUND, "water_a", "water_b"]:
        if name in GROUND:
            F.save(F.square(F.finish(GROUND[name]())), f"{HERE}/ground_{name}.png")
        else:
            F.save(water_sheet(name[-1]), f"{HERE}/{name}.png")
        print(name, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
