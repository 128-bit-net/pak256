"""曲面の灰色の斑をならす後処理（#1087）。MIT License。

even_faces は、AMI（https://github.com/128na/simutrans-addon-dev の tools/blender/level_greys.py。#1222）の写し。
平らな面の描画のむら（1〜2 段の揺れ）を、まわりの近い色の平均でならす。むらが本体の 8 段の境をまたぐ面（タンク・塔の曲面）は、
tools/greys.py の打ち消しだけだと斑が残るので、その前に掛ける。縁・線・面の境は動かない。

weak_snow は、地面に落ちる光（lights の floor）を雪の絵だけ弱くする（雪は明るく、同じ濃さだと夜に白く浮く）。
"""
import os

import numpy as np

from specialcolors import SPECIAL, safe

SNOW_FLOOR_ALPHA = 52   # floor（α110）の 0.4 倍は灯りが出る下限を下回るので、下限の段にする


def weak_snow(lit):
    """objects/industry/blender/lit.py の読み込み済みのモジュール lit を、このプロセスの中だけ差し替える（tools/lights.py は変えない）。"""
    table = lit.lights.LIGHTS

    def wrap(fn, winter):
        def run(*args, **kw):
            old = table["floor"]
            if winter(args):
                table["floor"] = (old[0], SNOW_FLOOR_ALPHA) + old[2:]
            try:
                return fn(*args, **kw)
            finally:
                table["floor"] = old
        return run

    lit.layers = wrap(lit.layers, lambda a: os.path.basename(a[2]).startswith("winter"))     # a[2] = マスクのパス
    lit.moving_layers = wrap(lit.moving_layers, lambda a: a[2] == "winter")                  # a[2] = 季節


def even_faces(rgb, fixed, radius=3, near=3, passes=2):
    """rgb は (高さ, 幅, 3) の uint8、fixed は変えない画素（真偽。平均にも入れない）。"""
    ys, xs = np.nonzero(~fixed)
    if not len(ys):
        return rgb.copy()
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    v = rgb[y0:y1, x0:x1].astype(np.float32)
    out_of = fixed[y0:y1, x0:x1]
    h, w = out_of.shape
    for _ in range(passes):
        pad = np.pad(np.where(out_of[..., None], -999, v), ((radius, radius), (radius, radius), (0, 0)), constant_values=-999)
        total, count = np.zeros_like(v), np.zeros((h, w, 1), np.float32)
        for dy in range(2 * radius + 1):
            for dx in range(2 * radius + 1):
                q = pad[dy:dy + h, dx:dx + w]
                ok = (np.abs(q - v) <= near).all(axis=-1, keepdims=True)
                total += np.where(ok, q, 0)
                count += ok
        v = np.where(count > 0, total / np.maximum(count, 1), v)
    out = rgb.copy()
    out[y0:y1, x0:x1] = np.where(out_of[..., None], rgb[y0:y1, x0:x1], np.floor(v + 0.5)).astype(np.uint8)
    return out


def level(img, clear=(231, 255, 255)):
    """PIL の RGB・RGBA の絵を書き換える。透明な画素は変えない。"""
    from PIL import Image

    a = np.array(img)
    rgb = a[..., :3]
    fixed = (rgb == clear).all(axis=2)
    if a.shape[2] == 4:
        fixed |= a[..., 3] == 0
    a[..., :3] = even_faces(rgb, fixed)
    for c in SPECIAL:  # ならした平均が本体の特別な色（夜も明るい灰など）に当たった画素は、青を 1 ずらす
        hit = ~fixed & (a[..., 0] == c >> 16) & (a[..., 1] == (c >> 8 & 255)) & (a[..., 2] == (c & 255))
        if hit.any():
            a[..., :3][hit] = safe((c >> 16, c >> 8 & 255, c & 255))
    img.paste(Image.fromarray(a, img.mode))
    return img
