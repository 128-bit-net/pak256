"""丘の斜面の光の絵（LightTexture）の案（numpy と Pillow）。今の絵・道具は変えない。MIT License。

- 案 A: 陰の面の値だけを上げる（LEVELS）。面ごとに一様。
- 案 B: 面の値はそのままで、(1) 丘と凹みの角の升の中央の線をぼかし、(2) 1 隅だけ違う升を平らな側へ薄め、
  (3) 坂の面に模様の粒ほどの細かいむらを足す（soft）。どれも升の中だけで決まる。
本体は光を各色 5 ビット（8 の倍数へ切り捨て）で読む。途中の明るさは、隣り合う 2 刻みを点で混ぜて作る。
"""
import functools
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.dont_write_bytecode = True
sys.path[:0] = [os.path.join(ROOT, "objects", "ground", "temperate"), os.path.join(ROOT, "tools")]
import draw_ground as gr  # noqa: E402
import ground_field as F  # noqa: E402

FLAT, LIT = 134, {1: 152, 2: 160}
NOW, WEAK, MID = {1: 108, 2: 90}, {1: 116, 2: 102}, {1: 122, 2: 112}
# 名前: (見出し, 陰の値, 案 B の面にするか)
IDEAS = {
    "now": ("今", NOW, False), "a1": ("案 A 弱", WEAK, False), "a2": ("案 A 中", MID, False),
    "b": ("案 B", NOW, True), "a1b": ("A 弱 ＋ B", WEAK, True), "a2b": ("A 中 ＋ B", MID, True),
}
WIDTH = 0.30        # 試して外した「辺へ寄せる」形で、辺から寄せる幅（升の 1 辺を 1）
RIDGE = 0.22        # 角の升の中央の縦の線で、左右の面を混ぜる幅の半分（升の幅の半分を 1。28px）
FADE = 0.5          # 1 隅だけ違う形で、平らな側の隅へ向けて平らの明るさに近づける割合
MOTTLE = 0.15       # 面の中の細かいむら（5 ビットの刻みの標準偏差）


def curve(tilt, shade):
    """傾き（小数）の明るさ（5 ビットの刻み。8 ビットの値を切り捨てた物）。整数の傾きの間は直線でつなぐ。"""
    return np.interp(tilt, (-2, -1, 0, 1, 2), [v >> 3 for v in (shade[2], shade[1], FLAT, LIT[1], LIT[2])])


@functools.lru_cache(maxsize=None)
def shape(corners):
    """升の形と、画素ごとの (u, v)。u は北西→北東、v は北西→南西。"""
    sw, se, ne, nw = corners
    top, bottom = np.array(gr.column_span(*corners)).T
    y, x = np.mgrid[0:256, 0:256]
    mask = (y >= top) & (y < bottom)
    d, s0 = (x + 0.5 - 128) / 128, (y - 128) / 64
    s = s0.copy()
    for _ in range(60):
        u, v = np.clip((s + d) / 2, 0, 1), np.clip((s - d) / 2, 0, 1)
        h = nw * (1 - u) * (1 - v) + ne * u * (1 - v) + sw * (1 - u) * v + se * u * v
        s = 0.5 * s + 0.5 * (s0 + h / 2)
    return mask, u, v


@functools.lru_cache(maxsize=None)
def clumps():
    """0〜1 に均した細かい点の並び（周期つき）。草や雪の粒と同じ大きさなので、模様にまぎれる。"""
    f = F.band(1358, 1.0, 7.0, ss=1)
    order = np.empty(f.size)
    order[np.argsort(f, axis=None, kind="stable")] = np.arange(f.size)
    f = (order.reshape(f.shape) + 0.5) / f.size
    return np.concatenate([f, f])


@functools.lru_cache(maxsize=None)
def mottle():
    f = F.band(1359, 5, 22, ss=1)
    return np.concatenate([f, f])


@functools.lru_cache(maxsize=None)
def soft(corners, levels, ridge=RIDGE, noise=MOTTLE, fade=FADE, pull=0.0):
    """案 B の光。pull は、試して外した物（compose.py の job_tried）。"""
    shade = dict(levels)
    sw, se, ne, nw = corners
    mask, u, v = shape(corners)
    d = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))      # 辺までの距離（0〜0.5）
    face = np.full(mask.shape, float(ne - sw))
    if sw == ne and (se == sw) != (nw == sw):       # 丘と凹みの、奥と手前の角。中央の縦の線で左右の面を混ぜる
        x = (np.arange(256) + 0.5 - 128)[None, :] / 128
        k = F.smooth(-1, 1, x / ridge)
        face = (se + nw - 2 * sw) * (1 - k) + (2 * ne - nw - se) * k
    elif fade:                                      # 1 隅だけ違う形を、平らな側の隅へ向けて平らの明るさに近づける
        bend = (ne - nw) * (1 - v) + (se - sw) * v - (sw - nw) * (1 - u) - (se - ne) * u
        face = face * (1 - fade) + np.clip(bend, min(0, ne - sw), max(0, ne - sw)) * fade
    level = curve(face, shade)
    if pull:                                        # 辺の近くを、辺の高さの差だけで決まる明るさへ寄せる
        near = total = 0.0
        for e, tilt in ((v, ne - nw), (1 - v, se - sw), (u, nw - sw), (1 - u, ne - se)):
            w = 1 / (e + 0.02) ** 2
            near, total = near + w * curve(tilt, shade), total + w
        k = pull * (1 - F.smooth(0, WIDTH, d))
        level = level * (1 - k) + near / total * k
    level = np.floor(level + noise * mottle() * np.minimum(1, np.abs(face)) + clumps())   # 小数の刻みを、隣り合う 2 刻みの点の割合にする
    return np.where(mask, np.minimum(level, LIT[2] >> 3), 0).astype(np.int32), mask     # 20 を超えると雪が白く飛ぶ


@functools.lru_cache(maxsize=None)
def light(idea, corners):
    """本体が読む光 (5 ビットの刻み, 形)。corners は (sw, se, ne, nw)。"""
    _, shade, is_soft = IDEAS[idea]
    if is_soft and any(corners) and min(corners) == 0:
        return soft(corners, tuple(shade.items()))
    v = np.asarray(gr.lightmap(*corners))            # 今の描き方のまま、陰の値だけを読み替える
    level, mask = v[..., 0].astype(np.int32) >> 3, v[..., 3] > 0
    out = level.copy()
    for tilt in (1, 2):
        out[level == NOW[tilt] >> 3] = shade[tilt] >> 3
    return np.where(mask, out, 0), mask
