"""案の絵（cells/。#1075）を数で確かめる。MIT License。numpy と Pillow。render_ideas.py の後に流す。

- 特別な色は会社の色と、置いた灯りの色だけ。α は 0 か 255 だけ（回転翼を重ねる前の絵）。離れた小さなかたまり（3 画素以下）の数。
- セルの端に触れていないこと（切れていない）。外接枠と、基準点の升の菱形の中心から見た上の端の高さ。
- 灰色の面のうち、8 の倍数へ切り捨てると赤紫（赤と青が緑より 1 段以上高い）になる画素の割合。
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
from specialcolors import PLAYER1, PLAYER2, SPECIAL, TRANSPARENT  # noqa: E402

LIGHT = {0x57656F, 0x4D4D4D, 0xC9C9C9, 0xFF211D}
bad = 0
for path in sorted(glob.glob(os.path.join(HERE, "cells", "*.png"))):
    a = np.asarray(Image.open(path).convert("RGBA")).astype(int)
    on = a[..., 3] > 0
    code = (a[..., 0] << 16 | a[..., 1] << 8 | a[..., 2])[on]
    odd = sorted({f"{int(c):06X}" for c in np.unique(code) if int(c) in SPECIAL and int(c) not in PLAYER1 | PLAYER2 | LIGHT | {TRANSPARENT}})
    semi = int(((a[..., 3] > 0) & (a[..., 3] < 255)).sum())
    p1, p2 = (int(np.isin(code, list(s)).sum()) for s in (PLAYER1, PLAYER2))
    lit = int(np.isin(code, list(LIGHT)).sum())
    ys, xs = np.nonzero(on)
    box = (xs.min(), ys.min(), xs.max(), ys.max())
    # 離れたかたまり（8 近傍）
    left, small = set(zip(ys.tolist(), xs.tolist())), 0
    while left:
        todo, n = [left.pop()], 0
        while todo:
            y, x = todo.pop()
            n += 1
            for q in ((y + j, x + i) for j in (-1, 0, 1) for i in (-1, 0, 1)):
                if q in left:
                    left.remove(q)
                    todo.append(q)
        small += n <= 3
    rgb = a[..., :3][on]
    grey = rgb[(rgb.max(1) - rgb.min(1)) <= 16] >> 3
    purple = int(((grey[:, 0] > grey[:, 1]) & (grey[:, 2] > grey[:, 1])).sum())
    foot = xs[ys == 255]                                  # 升の端まで塗る舗装は、菱形の手前の角（x = 128）がセルの下の端に来る
    cut = box[0] == 0 or box[1] == 0 or box[2] == 255 or bool(((foot < 124) | (foot > 131)).any())
    wrong = bool(odd or semi or cut)
    bad += wrong
    print(f"{os.path.basename(path)[:-4]:28} 枠 {tuple(int(v) for v in box)} 色1 {p1} 色2 {p2} 灯り {lit} 半透明 {semi} 小さなかたまり {small} 赤紫 {purple}/{len(grey)}"
          f"{' ほかの特別な色 ' + ' '.join(odd) if odd else ''}{' 端に触れる' if cut else ''}{'  ← 要確認' if wrong else ''}")
print("要確認", bad)
sys.exit(bool(bad))
