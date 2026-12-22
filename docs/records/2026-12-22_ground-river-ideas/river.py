"""#905 の川の案を描く（中の太さ pak256_river_20 の、夏の直線・曲がり・合流・1 段の坂）。MIT License。

使い方: python -X utf8 docs/records/2026-12-22_ground-river-ideas/river.py [a|b ...]
書く物: river_<案>.png（256 のセルを 8 列 3 行。行 0・1 は ribi の番号順の 16 枚、行 2 は 1 段の坂 4 枚。今のシートと同じ並び）。

- 水は textures.py の水と同じ作り（コマ 0）なので、海の案とそろう。
- 岸の形と川の太さ・中心線は、今の draw_river.py の distance・TIERS・BANK をそのまま使う。
- 岸の凸凹は斜め格子の周期の雑音なので、辺の上でも隣の升と同じ値になり、つながる。
- 坂の岸は、地面と同じ明るさ（LightTexture の光 ÷ 16）を掛けて、まわりの地面の坂とそろえる。
"""
import functools
import sys

import numpy as np

import field as F
from field import HERE, band, mix, smooth
import textures as T

import draw_ground as gr  # noqa: E402
import draw_river as dr  # noqa: E402

HALF = next(t["half"] for t in dr.TIERS if t["name"] == "pak256_river_20")
SS = 3
#        浅い所の底   中ほど
BED = {"a": ((112, 112, 84), (52, 96, 112)), "b": ((92, 118, 108), (54, 100, 120))}


def sample(torus, x, y):
    """輪の面（細かさ F.SS）を、画面の座標 (x, y) で引く。"""
    h, w = torus.shape[:2]
    return torus[np.floor(y * F.SS).astype(int) % h, np.floor(x * F.SS).astype(int) % w]


def distance(ribi, u, v):
    """draw_river.distance の numpy 版。"""
    def seg(a, b):
        ax, ay = a
        dx, dy = b[0] - ax, b[1] - ay
        t = np.clip(((u - ax) * dx + (v - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        return np.hypot(u - ax - t * dx, v - ay - t * dy)

    def arc(c):
        return np.abs(np.hypot(u - c[0], v - c[1]) - 0.5)

    sides = [s for s in (dr.N, dr.E, dr.S, dr.W) if ribi & s]
    if not sides:
        return np.hypot(u - 0.5, v - 0.5)
    if ribi in dr.CORNER:
        return arc(dr.CORNER[ribi])
    best = np.minimum.reduce([seg(dr.MID[s], (0.5, 0.5)) for s in sides])
    for pair, c in dr.CORNER.items():
        if ribi & pair == pair:
            best = np.minimum(best, arc(c))
    return best


class Fields:
    """岸の凸凹・小石・土のむら。どれも周期つき。"""
    edge = band(81, 9, 40, tilt=0.4)
    fine = band(82, 3, 9)
    clod = band(83, 2.0, 6)
    grit = band(84, 0.8, 2.4)
    streak = {dr.N | dr.S: band(85, 2.2, 7, angle=135, stretch=7.0), dr.E | dr.W: band(86, 2.2, 7, angle=45, stretch=7.0)}


@functools.lru_cache(maxsize=None)
def place(corners):
    """地面の形ごとの、細かい画素の地面の点と、そこの雑音・水の波（川の向きによらないので使い回す）。"""
    sw, se, ne, nw = corners
    yy, xx = np.mgrid[0:256 * SS, 0:256 * SS]
    x, y = (xx + 0.5) / SS, (yy + 0.5) / SS
    # 坂は平面なので、画面の点から地面の点 (u, v) が 1 回で求まる: y = 128 + 64(u + v) - 32 × 高さ
    d, gu, gv = (x - 128) / 128, ne - nw, sw - nw
    s = (y - 128 + 32 * nw + (gu - gv) * 16 * d) / (64 - 16 * (gu + gv))
    u, v = (s + d) / 2, (s - d) / 2
    # 模様は地面の点で引く（平らなときは画面と同じ場所。坂でも隣とつながる）
    gx, gy = 128 + 128 * (u - v), 128 + 64 * (u + v)
    noise = [sample(f, gx, gy) for f in (Fields.edge, Fields.fine, Fields.clod, Fields.grit)]
    spans = gr.column_span(*corners)
    land = np.array([[gr.covered(spans, i, j) for i in range(256)] for j in range(256)])
    return u, v, gx, gy, noise, land


@functools.lru_cache(maxsize=None)
def waves(corners):
    _, _, gx, gy, _, _ = place(corners)
    return T.surface(T.wave_set(61, 8, 24, 34, 62, 42, 0.030), 0, gx, gy)


def cell(idea, ribi, corners=(0, 0, 0, 0)):
    steps = max(corners)
    u, v, gx, gy, (edge, fine, clod, grit), land = place(corners)
    wobble = (0.012 * edge + 0.006 * fine) if idea == "a" else 0.009 * edge
    dist = distance(ribi, u, v) + np.clip(wobble, -0.035, 0.035)

    # 岸: 内側（水ぎわ）へ下がる斜面。中心線から離れる向きの、画面の左右の成分で明るさを変える（太陽は左）
    eps = 1 / 256
    du = distance(ribi, u + eps, v) - distance(ribi, u - eps, v)
    dv = distance(ribi, u, v + eps) - distance(ribi, u, v - eps)
    n = np.maximum(np.hypot(du, dv), 1e-6)
    right = (du - dv) / n / np.sqrt(2)          # 正: 岸が川の右側にある（面は左の太陽を向く）
    k = np.clip((dist - HALF) / dr.BANK, 0, 1)
    if idea == "a":
        # 土と小石の岸: 水ぎわは濡れた砂利、上ほど乾いた土。小石の粒が見える
        bank = mix((92, 80, 60), (142, 126, 94), smooth(0.05, 0.75, k))
        stones = smooth(0.7, 1.3, clod) * (1 - 0.6 * k)
        bank = bank * (1 + 0.10 * clod + 0.05 * grit)[..., None]
        bank = bank + stones[..., None] * (np.array((168, 162, 146.)) - bank) * 0.55
        bank = bank * (1 + 0.20 * right * smooth(0.0, 0.3, k) * smooth(1.05, 0.6, k))[..., None]
    else:
        # なだらかな砂の岸: 色の段を付けず、水から草へゆるく変わる
        bank = mix((112, 106, 78), (134, 130, 86), k) * (1 + 0.025 * clod)[..., None]
        bank = bank * (1 + 0.10 * right)[..., None]

    deep = np.clip((HALF - dist) / HALF, 0, 1)
    shallow, mid = BED[idea]
    if idea == "a":
        body = mix(shallow, mid, smooth(0.0, 0.42, deep)) * (1 + 0.07 * clod * smooth(0.4, 0.0, deep))[..., None]
        hp, hq, _ = waves(corners)
        water = T.reflect(body, hp, hq, 1.8)
        water = water + smooth(0.030, 0.0, deep)[..., None] * smooth(-0.2, 1.2, fine)[..., None] * 34   # 水ぎわの細い白
    else:
        body = mix(shallow, mid, smooth(0.0, 0.7, deep))
        water = body + (0.13 + 0.05 * np.tanh(0.8 * sample(T._calm(0), gx, gy)))[..., None] * (T.HORIZON - body)
        shade = smooth(0.16, 0.0, deep) * np.clip(-right, 0, 1)       # 左の岸の影が水に落ちる
        water = water * (1 - 0.16 * shade)[..., None]
    if steps:
        flow = sample(Fields.streak[ribi], gx, gy)
        if idea == "a":
            foam = smooth(0.35, 1.5, flow) * smooth(0.0, 0.10, deep)
            water = water + foam[..., None] * (np.array((206, 218, 224.)) - water) * 0.72
        else:
            foam = smooth(-0.6, 2.2, flow) * smooth(0.0, 0.25, deep)
            water = water + foam[..., None] * (np.array((190, 208, 218.)) - water) * 0.38
        light = int(np.asarray(gr.lightmap(*corners))[..., 0].max()) >> 3
        bank = bank * light / 16
    wet = smooth(-0.0025, 0.0025, HALF - dist)[..., None]
    rgb = bank * (1 - wet) + water * wet
    inside = (dist < HALF + dr.BANK).astype(float)

    # 縮める。地面の形（column_span）の中で、半分以上が川の画素だけを残す
    a = F.shrink(inside, SS)
    c = F.shrink(rgb * inside[..., None], SS) / np.maximum(a, 1e-6)[..., None]
    dither = np.tile(F.dither_mask(), (2, 1))
    c = F.avoid_special(np.clip(np.round(c + (dither[..., None] - 0.5) * 8), 0, 255).astype(np.uint8))
    out = np.zeros((256, 256, 4), np.uint8)
    keep = land & (a >= 0.5)
    out[keep, :3], out[keep, 3] = c[keep], 255
    return out


def sheet(idea):
    out = np.zeros((768, 2048, 4), np.uint8)
    for ribi in range(16):
        r, c = divmod(ribi, 8)
        out[r * 256:r * 256 + 256, c * 256:c * 256 + 256] = cell(idea, ribi)
    for i, (key, corners) in enumerate(dr.SLOPES.items()):
        out[512:768, i * 256:i * 256 + 256] = cell(idea, dr.SLOPE_RIBI[key], corners)
    return out


if __name__ == "__main__":
    for idea in sys.argv[1:] or ("a", "b"):
        F.save(sheet(idea), f"{HERE}/river_{idea}.png")
        print("river", idea, flush=True)
