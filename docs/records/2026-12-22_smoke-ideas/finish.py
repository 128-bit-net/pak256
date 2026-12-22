"""Blender が描いた煙（*_raw.png）を縮め、本体の色と半透明の段に合わせて、256 のセルの並びにする（#913）。MIT License。

    python -X utf8 finish.py <raw のフォルダ> [案_煙 ...]        → <案>_<煙>.png（256px のセルが横に並ぶ）

- 縮め方は本番（tools/blender/post.py）と同じ、α を掛けた値での BOX。
- 煙は灰色だけにする。描いた明るさを、煙ごとの範囲（smoke_spec.py の tone_*）へ延ばす。全部のコマで同じ延ばし方をする。
- 半透明の画素は「32 の倍数 + 6」の灰色にする（本体が落とした後に 3 色が同じ値になる。objects/smoke/draw_smoke.py の neutral と同じ考え）。
  段が 32 と粗いので、案 A と、案 B の全体が半透明のコマは、色を 1 段だけにして陰影を不透明度で出す。案 B の縁は、段の境目だけを細かい点で混ぜる（DITHER が混ぜる幅。1 で全部、0 で混ぜない）。
- 不透明の画素は 8 の倍数の灰色にする（本体の 5 ビットの色と同じ値。特別な灰色 #4D4D4D・#6B6B6B・#9B9B9B・#B3B3B3・#C9C9C9・#DFDFDF に当たらない）。
"""
import os
import sys

import numpy as np
from PIL import Image

from smoke_spec import CELL, IDEAS, KINDS, SS

HERE = os.path.dirname(os.path.abspath(__file__))
FULL = 256
DITHER = 0.35
TOP = {"a": 0.25, "b": 0.35}     # 上を明るく下を暗くする量（明るさの範囲を 1 とする。煙の上の端と下の端の差）


VEIL = 0.35         # 色を 1 段だけにした煙の陰影で、不透明度をいちばん下げる割合


def read(path):
    """(縮めた明るさ 0〜255, 縮めた α 0〜1)"""
    v = np.asarray(Image.open(path).convert("RGBA")).astype(np.float64)
    a = v[..., 3] / 255
    y = v[..., :3].mean(-1)
    n = v.shape[0] // SS
    # 模様の偏りで寄った分を戻す（粒の重心を四角の真ん中へ。ゲームの 1px の単位でずらす）
    at = np.arange(v.shape[0]) + 0.5 - v.shape[0] / 2
    dy, dx = (int(round((a.sum(1 - k) * at).sum() / a.sum() / SS)) * SS for k in (0, 1))
    y, a = (np.roll(q, (-dy, -dx), (0, 1)) for q in (y, a))
    box = lambda q: q.reshape(n, SS, n, SS).mean((1, 3))
    sa = box(a)
    return box(y * a) / np.maximum(sa, 1e-6), sa


def grain(n):
    """隣どうしが似ない細かい乱数（0〜1）。段の境目に縞や塊を作らないため。"""
    v = np.random.default_rng(913).random((n, n))
    for _ in range(6):
        near = sum(np.roll(v, s, (0, 1)) for s in ((0, 1), (0, -1), (1, 0), (-1, 0))) / 4
        v = (v - near).ravel()
        r = np.empty(n * n)
        r[np.argsort(v, kind="stable")] = (np.arange(n * n) + 0.5) / (n * n)
        v = r.reshape(n, n)
    return v


def steps(v, size, width, g):
    """v を size 刻みの段の番号にする。境目の幅 width（段を 1 とする）の中だけ、g で混ぜる。"""
    q = v / size
    base = np.floor(q)
    part = np.clip((q - base - 0.5) / max(width, 1e-6) + 0.5, 0, 1)
    return (base + (g < part)).astype(int)


def weighted(values, weights, share):
    o = np.argsort(values)
    c = np.cumsum(weights[o])
    return values[o][np.searchsorted(c, share * c[-1])]


def frames(raw, idea, kind):
    k = KINDS[kind]
    pairs = [read(os.path.join(raw, f"{idea}_{kind}_{i}_raw.png")) for i in range(len(k["radius"]))]
    lum, al = (np.concatenate([p[j].ravel() for p in pairs]) for j in (0, 1))
    lo, hi = weighted(lum, al, 0.04), weighted(lum, al, 0.97)
    dark, light = k["tone_" + idea]
    g = grain(CELL)
    for i, (y, a) in enumerate(pairs):
        down = (np.arange(CELL)[:, None] - CELL / 2) / k["radius"][i]
        grey = dark + (light - dark) * np.clip((y - lo) / (hi - lo) - TOP[idea] / 2 * np.clip(down, -1, 1), 0, 1)
        # 色を 1 段だけにする所は、陰影を不透明度の差で出す（31 段あるので、縞も粒も出ない）。
        # 明るい煙は暗い側を、濃い煙は明るい側を、少し透かす
        share = (grey - dark) / (light - dark)
        shade = 1 - VEIL * ((1 - share) if light > 150 else share)
        if idea == "a":
            grey = np.full_like(grey, k["level_a"])
            a = np.clip(a / np.quantile(a[a > 0.05], 0.97), 0, 1) ** 0.85 * k["alpha_a"][i] * shade
            solid = np.zeros_like(a, bool)
        else:
            a = np.clip(a / 0.94, 0, 1) * k["alpha_b"][i]
            solid = a >= 0.97
            if k["alpha_b"][i] < 1:       # 全体が半透明のコマは、案 A と同じ出し方
                grey, solid = np.full_like(grey, k["level_b"]), np.zeros_like(solid)
                a = np.minimum(a * shade, 0.96)
        out = np.zeros((CELL, CELL, 4), np.uint8)
        semi = np.clip(steps(grey, 32, DITHER, g), 1, 7) * 32 + 6
        full = np.clip(steps(grey, 8, 1.0, g), 1, 31) * 8
        out[..., :3] = np.where(solid, full, semi)[..., None]
        out[..., 3] = np.where(solid, 255, np.minimum(247, np.round(a * 255)))
        out[out[..., 3] < 12] = 0
        yield out


def sheet(raw, idea, kind):
    fs = list(frames(raw, idea, kind))
    cx, cy = KINDS[kind]["center"]
    out = np.zeros((FULL, FULL * len(fs), 4), np.uint8)
    for i, f in enumerate(fs):
        x, y = i * FULL + cx - CELL // 2, cy - CELL // 2
        h = min(CELL, FULL - y)
        assert not f[h:].any(), f"{idea}_{kind}_{i}: 煙がセルの下へはみ出す"
        edge = f[[0, -1]].any() or f[:, [0, -1]].any()
        assert not edge, f"{idea}_{kind}_{i}: 煙が描く四角の端に届いている"
        out[y:y + h, x:x + CELL] = f[:h]
    return Image.fromarray(out)


def main():
    raw, want = sys.argv[1], sys.argv[2:]
    for idea in IDEAS:
        for kind in KINDS:
            if not want or f"{idea}_{kind}" in want:
                sheet(raw, idea, kind).save(os.path.join(HERE, f"{idea}_{kind}.png"), optimize=True)
                print("finish", idea, kind)


if __name__ == "__main__":
    main()
