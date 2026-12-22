"""#931 の案のうち、数式で描く物: 歩道・トンネルの岩肌・誘導路の一方通行・送電の印の案 A。MIT License。

使い方（リポジトリの直下で。numpy と Pillow）:
    python -X utf8 docs/records/2026-12-22_small-parts-ideas/flat_ideas.py [sidewalk|tunnel|oneway|power ...]
書く物: cells/<物>_<案>_<番号など>.png（256×256、RGBA、透明は α = 0。半透明は無い）。
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import tile_art as T
from tile_art import N, M, HERE, noise, smooth

CELLS = os.path.join(HERE, "cells")
# 坂の番号（docs/gui.md の「坂の番号」）と 4 隅（南西, 南東, 北東, 北西）
SLOPES = {0: (0, 0, 0, 0), 3: (1, 1, 0, 0), 6: (0, 1, 1, 0), 9: (1, 0, 0, 1), 12: (0, 0, 1, 1)}


def save(im, name):
    os.makedirs(CELLS, exist_ok=True)
    im.save(os.path.join(CELLS, name + ".png"), optimize=True)


# ---------------------------------------------------------------- 歩道

def slabs(us, vs, joint):
    """us・vs（m。0 から 26.4 まで）で区切った敷石。(目地の強さ 0〜1, 敷石の番号)。"""
    u, v = T.metres()
    iu, iv = np.searchsorted(us, u, "right") - 1, np.searchsorted(vs, v, "right") - 1
    us, vs = np.asarray(us), np.asarray(vs)
    d = np.minimum.reduce([u - us[iu], us[iu + 1] - u, v - vs[iv], vs[iv + 1] - v])
    return d, iu * 97 + iv


def per_stone(index, seed, amount):
    """敷石ごとの明るさの差。"""
    rng = np.random.default_rng(seed)
    table = rng.uniform(-1, 1, 20000)
    return table[index % 20000] * amount


def sidewalk_a():
    """1.32m の正方形のコンクリートの平板。目地は浅く細い。升の辺も、ほかと同じ目地になる。"""
    g = np.linspace(0, 26.4, 21)
    d, index = slabs(g, g, 0)
    v = 1 + per_stone(index, 931, 0.022) + 0.014 * noise(1, 0.15, 0.6) + 0.016 * noise(2, 1.5, 5)
    return v * (1 - 0.15 * smooth(0.13, 0.05, d)), np.zeros((N, N), bool)


def sidewalk_b():
    """大小の敷石（2 段ずつ、大きい板と、2 つ割りの小さい板を組む）と、升の縁を回る縁石。"""
    kerb = 0.78                                    # 縁石の幅。隣の升と合わせて 1.5m の帯になる
    u, v = T.metres()
    inner = 26.4 - 2 * kerb
    x, y = u - kerb, v - kerb
    rows = 6                                       # 段の組の数。1 組 = 大きい板の段（2/3）と小さい板の段（1/3）
    band = inner / rows
    r = np.clip((y // band).astype(int), 0, rows - 1)
    fy = y - r * band
    small = fy > band * 0.64
    top = np.where(small, fy - band * 0.64, fy)
    height = np.where(small, band * 0.36, band * 0.64)
    n = np.where(small, 13, 8)                     # 段の中の板の数
    w = inner / n
    shift = np.where(small, 0.0, np.where(r % 2, 0.5, 0.0)) * w
    c = np.floor((x + shift) / w).astype(int)
    left = np.maximum(c * w - shift, 0)
    right = np.minimum((c + 1) * w - shift, inner)
    d = np.minimum.reduce([x - left, right - x, top, height - top])
    index = (r * 2 + small) * 131 + c
    edge = np.minimum.reduce([u, v, 26.4 - u, 26.4 - v])
    on = edge < kerb
    # 縁石は長さ 2.2m の石を縁に沿って並べる
    along = np.where(np.minimum(u, 26.4 - u) < np.minimum(v, 26.4 - v), v, u)
    k = along % 2.2
    d = np.where(on, np.where(kerb - edge < np.minimum(k, 2.2 - k), kerb - edge, np.minimum(k, 2.2 - k)), d)
    index = np.where(on, 9000 + (along // 2.2).astype(int), index)
    h = np.where(on, 0.10, 0.0) + 0.05 * smooth(0.03, 0.14, d)
    v_ = T.lit(h) * (1 + per_stone(index, 77, 0.05) * np.where(on, 0.4, 1) + 0.016 * noise(3, 0.15, 0.6) + 0.014 * noise(4, 1.5, 5))
    v_ = v_ * np.where(on, 1.07, 0.98) * (1 - 0.22 * smooth(0.15, 0.05, d))
    return v_, on


SUMMER = {"a": (170, (0, 0, -8)), "b": (170, (0, 0, -8))}       # 明るさと色味。道路の縁石（175, 175, 174）より少し暗い
WINTER = (208, (-8, 0, 8))                                    # 今の雪の歩道（212, 220, 236）に近い


def soft(tex, metres=0.12):
    """細かい所をならす（雪に埋もれた敷石。目地だけが薄く残る）。"""
    k = np.hypot(np.fft.rfftfreq(N, 1 / M)[None, :], np.fft.fftfreq(N, 1 / M)[:, None])
    return np.fft.irfft2(np.fft.rfft2(tex) * np.exp(-2 * (np.pi * metres * k) ** 2), (N, N))


def job_sidewalk():
    for idea, make in (("a", sidewalk_a), ("b", sidewalk_b)):
        tex, _ = make()
        tex = tex / tex.mean()
        snow = 1 + (soft(tex) - 1) * 0.6 + 0.008 * noise(8, 1.0, 6.0)
        for number, corners in SLOPES.items():
            k = T.slope_light(corners)
            v, mask = T.sample(tex, corners)
            base, tint = SUMMER[idea]
            save(T.grey(v * base * k, mask, tint), f"sidewalk_{idea}_{number}")
            v, mask = T.sample(snow, corners)
            save(T.grey(v * WINTER[0] * (1 + (k - 1) * 0.6), mask, WINTER[1]), f"sidewalk_{idea}_{number + 1}")


# ---------------------------------------------------------------- トンネルの岩肌

def rock_a():
    """掘ったままの静かな岩の面。ゆるい凸凹と細かいざらつきだけ。"""
    h = 0.075 * noise(21, 2.0, 6.0) + 0.012 * noise(22, 0.6, 1.8) + 0.002 * noise(23, 0.2, 0.6)
    return T.lit(h, 0.5, shadow=False) * (1 + 0.02 * noise(24, 0.15, 0.6))


def rock_b():
    """割れ目で分かれた岩の段。岩ごとに高さと傾きが違い、段の下に影が落ちる。"""
    gap, index, du, dv = T.cells(30, 40, 0.16)
    rng = np.random.default_rng(41)
    tilt = rng.uniform(-0.07, 0.07, (30, 2))
    level = rng.choice([0.0, 0.22, 0.44], 30)
    h = level[index] + tilt[index, 0] * du + tilt[index, 1] * dv
    h = h + 0.035 * noise(42, 1.2, 3.5) + 0.002 * noise(43, 0.2, 0.6) - 0.16 * smooth(0.40, 0.0, gap)
    tone = rng.uniform(0.92, 1.08, 30)[index]
    return T.lit(h, 0.46) * tone * (1 - 0.22 * smooth(0.30, 0.02, gap)) * (1 + 0.03 * noise(44, 0.15, 0.6))


def job_tunnel():
    for idea, make in (("a", rock_a), ("b", rock_b)):
        tex = make()
        tex = tex / tex.mean()
        for number, corners in SLOPES.items():
            v, mask = T.sample(tex, corners)
            save(T.grey(v * 76 * T.slope_light(corners), mask, (8, 0, -8)), f"tunnel_{idea}_{number}")


# ---------------------------------------------------------------- 誘導路の一方通行

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("draw_airport_sign", os.path.join(T.ROOT, "objects", "airport", "draw_airport_sign.py"))
sign = importlib.util.module_from_spec(_spec)
sys.modules["draw_airport_sign"] = sign
_spec.loader.exec_module(sign)
TAXI = np.array((132.0, 130, 126))        # 誘導路の舗装の色（draw_airport.py の ASPHALT_TAXI）


def arrow(point, length, shaft, head_w, head_l, off):
    """2 本の矢印の、縁までの距離（タイル。中が正）。寸法はタイル。"""
    g = (np.arange(N) + 0.5) / N
    u, v = np.meshgrid(g, g)
    a = {"s": v - 0.5, "n": 0.5 - v, "e": u - 0.5, "w": 0.5 - u}[point]
    c0 = (u if point in "ns" else v) - 0.5
    best = np.full((N, N), -9.0)
    for o in (-off, off):
        c = np.abs(c0 - o)
        neck = length / 2 - head_l
        body = np.minimum.reduce([shaft / 2 - c, a + length / 2, neck + 0.004 - a])
        slope = head_w / 2 / head_l
        head = np.minimum(a - neck, (slope * (length / 2 - a) - c) / np.hypot(1, slope))
        best = np.maximum(best, np.maximum(body, head))
    return best


def job_oneway():
    # 使われる絵は 4 向き。代表は標識の向き n（矢印は南）と w（矢印は東）
    for i, point in ((0, "s"), (2, "e")):
        d = arrow(point, sign.LENGTH, sign.SHAFT, sign.HEAD_W, sign.HEAD_L, sign.OFFSETS[1])
        wear = 0.60 * noise(51, 0.25, 1.1) + 0.55 * noise(52, 1.0, 4.0)
        paint = smooth(1.75, 0.6, wear) * 0.42 + 0.58                       # かすれ。下の舗装の色へ寄せる
        paint = paint * (0.62 + 0.38 * smooth(0.0, 0.007, d))               # 縁は塗りが薄い
        colour = TAXI + (np.array((226.0, 226, 220)) - TAXI) * paint[..., None]
        put_mark(d > 0, colour, f"oneway_a_{i}")

        d = arrow(point, 0.48, 0.046, 0.125, 0.17, 0.115)
        line = 0.0125                                                        # 黒い縁取り（約 0.33m）
        wear = 1 - 0.10 * smooth(0.6, 1.9, noise(53, 0.3, 1.4))
        black, yellow = np.array((40.0, 40, 40)), np.array((234.0, 190, 40))
        t = smooth(-0.002, 0.002, d)[..., None]
        put_mark(d > -line, (black * (1 - t) + yellow * t) * wear[..., None], f"oneway_b_{i}")


def put_mark(on, colour, name):
    """面の一部だけを塗る印。画素の半分以上が印なら塗る（半透明は作らない）。"""
    cover, mask = T.sample(on.astype(float))
    c, _ = T.sample(colour * on[..., None])
    c = c / np.maximum(cover, 1e-6)[..., None]
    save(T.cell(T.gf.avoid_special(np.clip(np.round(c), 0, 255).astype(np.uint8)), mask & (cover >= 0.5)), name)


# ---------------------------------------------------------------- 送電の印（案 A）

BOLT = [(138, 158), (108, 198), (126, 198), (116, 232), (152, 186), (132, 186), (150, 158)]     # 今の稲妻と同じ
TRI = {"source": [(168, 196), (180, 214), (156, 214)], "dest": [(168, 214), (180, 196), (156, 196)]}
POWER = {("source", 1): (255, 206, 24), ("source", 0): (136, 116, 40), ("dest", 1): (84, 190, 250), ("dest", 0): (52, 96, 128)}


def job_power():
    k = 8
    for (kind, frame), colour in POWER.items():
        shape = Image.new("L", (256 * k, 256 * k), 0)
        d = ImageDraw.Draw(shape)
        for poly in (BOLT, TRI[kind]):
            d.polygon([(x * k + k / 2, y * k + k / 2) for x, y in poly], fill=255)
        fat = shape.filter(ImageFilter.GaussianBlur(2.6 * k)).point(lambda v: 255 if v > 18 else 0)     # 角の丸い縁取り
        s = np.asarray(shape, float) / 255
        soft = np.asarray(shape.filter(ImageFilter.GaussianBlur(1.6 * k)), float) / 255
        gx, gy = np.gradient(soft, axis=1), np.gradient(soft, axis=0)
        bevel = np.clip((gx * 0.75 + gy * 0.65) * k * 3.4, -1, 1)            # 光は画面の左上から
        y = np.mgrid[0:256 * k, 0:256 * k][0] / k
        v = 1 + 0.30 * np.where(bevel > 0, bevel, bevel * 0.95) - 0.10 * (y - 195) / 37
        body = np.clip(np.array(colour, float) * v[..., None] + 38 * np.clip(bevel, 0, 1)[..., None], 0, 255)
        ink = np.array((30.0, 30, 34))
        rgb = ink + (body - ink) * s[..., None]
        on = np.asarray(fat) > 0
        cover = on.reshape(256, k, 256, k).mean((1, 3))
        c = (rgb * on[..., None]).reshape(256, k, 256, k, 3).mean((1, 3)) / np.maximum(cover, 1e-6)[..., None]
        save(T.cell(T.gf.avoid_special(np.round(c).astype(np.uint8)), cover >= 0.5), f"power_{kind}_a_{frame}")


JOBS = {"sidewalk": job_sidewalk, "tunnel": job_tunnel, "oneway": job_oneway, "power": job_power}

if __name__ == "__main__":
    for key in sys.argv[1:] or JOBS:
        t0 = time.time()
        JOBS[key]()
        print(f"{key} {time.time() - t0:.1f} 秒", flush=True)
