"""#931 の案の絵を数値で確かめる（numpy と Pillow。数秒）。MIT License。外れがあれば終了コード 1。

使い方（リポジトリの直下で）: python -X utf8 docs/records/2026-12-22_small-parts-ideas/check_ideas.py
- 全部: 256×256 の RGBA、α は 0 か 255 だけ、特別な色（会社の色・光る色・透明色）が無い。
- 歩道・岩肌: 形が今の絵と画素で同じ。工事中: 菱形に穴が無く、菱形の下へはみ出さない。一方通行: 菱形の中だけ。
- つなぎ目: 隣の升と接する画素どうしの明るさの差を、升の中と比べる（1.0 = 中と同じ）。比べる相手は、升の中の全部の平均と、
  升の真ん中の線（u = 0.5・v = 0.5）をまたぐ所の平均の、大きい方。歩道の案 A は升の辺も真ん中の線も目地なので、目地どうしで比べる。
- まだら: 8 の倍数へ切り捨てた後の R−G・G−B の組の数（歩道・岩肌は 1 = 色味が動かない）。
- 柵: 隣の升とつながる縁の列で、絵の上端と下端が 1px 以内で続く。
"""
import os
import sys

import numpy as np
from PIL import Image

import compose as C

sys.path.insert(0, os.path.join(C.ROOT, "tools"))
from specialcolors import SPECIAL  # noqa: E402

CELLS = os.path.join(C.HERE, "cells")
BAD = []


def load(name):
    return np.asarray(Image.open(os.path.join(CELLS, name)))


def bad(name, text):
    BAD.append(name)
    return "外れ: " + text


def seam(a):
    """升のつなぎ目の差 ÷ 升の中の差。右下（128, 64）と左下（−128, 64）の隣と並べて、縦に隣り合う画素で比べる。"""
    v = a[..., :3].astype(float).mean(-1)
    big, tile = np.full((512, 512), np.nan), np.full((512, 512), -1)
    on = a[..., 3] > 0
    for t, (dx, dy) in enumerate(((128, 0), (256, 64), (0, 64), (128, 128))):
        big[dy:dy + 256, dx:dx + 256][on] = v[on]
        tile[dy:dy + 256, dx:dx + 256][on] = t
    d = np.abs(np.diff(big, axis=0))
    ok = np.isfinite(d)
    cross = tile[1:] != tile[:-1]
    y, x = np.mgrid[0:256, 0:256]
    p, q = (x + 0.5 - 128) / 128, (y + 0.5 - 128) / 64
    part = ((p + q) / 2 > 0.5) * 2 + ((q - p) / 2 > 0.5)
    own = np.abs(np.diff(v, axis=0))
    pair = on[1:] & on[:-1]
    middle = own[pair & (part[1:] != part[:-1])].mean()
    return np.nanmean(d[ok & cross]) / max(own[pair].mean(), middle)


def rows_of(col):
    r = np.nonzero(col[:, 3])[0]
    return r[0], r[-1]


def check(name):
    a, out = load(name), []
    if a.shape != (256, 256, 4) or not set(np.unique(a[..., 3])) <= {0, 255}:
        out.append(bad(name, "大きさか半透明"))
    on = a[..., 3] > 0
    c = a[on][:, :3].astype(int)
    hit = np.isin(c[:, 0] << 16 | c[:, 1] << 8 | c[:, 2], sorted(SPECIAL)).sum()
    if hit:
        out.append(bad(name, f"特別な色 {hit} 画素"))
    what, idea, *key = name[:-4].split("_")
    flat = C.now("sidewalk", 0)[..., 3] > 0
    if what in ("sidewalk", "tunnel"):
        n = int(key[0])
        if (on != (C.now(what, n)[..., 3] > 0)).any():
            out.append(bad(name, "形が今の絵と違う"))
        q = c >> 3
        tints = len(np.unique(np.stack([q[:, 0] - q[:, 1], q[:, 1] - q[:, 2]], 1), axis=0))
        if tints != 1:
            out.append(bad(name, f"色味 {tints} 組"))
        out.append(f"平均 {tuple(int(v) for v in c.mean(0).round())} 差 {c.mean(1).std():.1f}")
        if n in (0, 1):
            s = seam(a)
            out.append(f"つなぎ目 {s:.2f}")
            if s > 1.6:
                out.append(bad(name, "つなぎ目が目立つ"))
    elif what == "construction":
        low = np.zeros((256, 256), bool)
        low[192:] = ~flat[192:]
        if (flat & ~on).any() or (on & low).any():
            out.append(bad(name, "菱形の穴かはみ出し"))
        out.append(f"上の端 {np.nonzero(on.any(1))[0][0]} 行（菱形は 129 行から）")
    elif what == "oneway":
        if (on & ~flat).any():
            out.append(bad(name, "菱形の外"))
    elif what == "fence":
        kind = key[0]
        for side, lo, hi, dy in (("left", 0, 127, -64), ("back", 128, 255, 64)):      # 隣は (128, dy) ずれる
            if kind == side:
                p, q = rows_of(a[:, lo]), rows_of(a[:, hi])
                step = [m + dy - n for m, n in zip(p, q)]
            elif kind == "both":                                    # 外の端が、片方だけの柵の同じ列と合うか
                col = 0 if side == "left" else 255
                step = [m - n for m, n in zip(rows_of(a[:, col]), rows_of(load(f"fence_{idea}_{side}.png")[:, col]))]
            else:
                continue
            out.append(f"{side} のつながりの食い違い 上 {step[0]}px・下 {step[1]}px")
            if max(map(abs, step)) > 1:
                out.append(bad(name, "柵がつながらない"))
        ys = np.nonzero(on.any(1))[0]
        out.append(f"行 {ys[0]}〜{ys[-1]}")
    else:
        out.append(f"明るさ {c.max(1).mean():.0f} 鮮やかさ {(c.max(1) - c.min(1)).mean():.0f}")
    return "・".join(out)


if __name__ == "__main__":
    names = sorted(os.listdir(CELLS))
    for f in names:
        print(f"{f[:-4]}: {check(f) or '問題なし'}")
    print(f"{len(names)} 枚・外れ {len(BAD)}")
    sys.exit(bool(BAD))
