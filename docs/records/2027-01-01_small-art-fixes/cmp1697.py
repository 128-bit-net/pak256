"""前後を並べる。python cmp1697.py 出力 切り抜き幅 切り抜き高さ サフィックス 名前..."""
import sys
import numpy as np
from PIL import Image, ImageDraw
S = __file__.rsplit("/", 1)[0] if "/" in __file__ else __file__.rsplit("\\", 1)[0]
out, w, h, suf, names = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5:]
G = Image.new("RGB", (w * 2 + 10, (h + 10) * len(names)), "white")
for i, n in enumerate(names):
    a = Image.open(f"{S}/art_before/{n}_{suf}.png").convert("RGB")
    b = Image.open(f"{S}/art_after/{n}_{suf}.png").convert("RGB")
    d = (np.abs(np.array(a).astype(int) - np.array(b).astype(int)).max(-1) > 0)[60:-40]
    full = np.zeros((a.height, a.width), bool); full[60:-40] = d
    ys, xs = np.nonzero(full)
    cx, cy = (int(np.median(xs)), int(np.median(ys))) if len(xs) else (a.width // 2, a.height // 2)
    cx = min(max(cx, w // 2), a.width - w // 2); cy = min(max(cy, h // 2), a.height - h // 2)
    box = (cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2)
    for k, im in enumerate((a.crop(box), b.crop(box))):
        ImageDraw.Draw(im).text((3, 3), f"{'before' if k == 0 else 'after'} {n}", fill="red")
        G.paste(im, (k * (w + 10), i * (h + 10)))
    print(n, suf, int(d.sum()))
G.save(out)
