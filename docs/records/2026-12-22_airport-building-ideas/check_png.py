"""描いた案の絵（#885）を見る: 会社の色のほかの特別な色が無いこと、3×3 の格納庫がタイルのセルに切れて戻ること。MIT License。

    python -X utf8 docs/records/2026-12-22_airport-building-ideas/check_png.py     # draw_ideas.py の後（build/ の途中の絵を読む）
"""
import os
import sys
from collections import Counter

from PIL import Image

import draw_ideas as d

sys.path.insert(0, os.path.join(d.ROOT, "tools"))
import cells  # noqa: E402
from specialcolors import PLAYER1, PLAYER2, SPECIAL, TRANSPARENT  # noqa: E402

for key in d.KEYS:
    n = Counter(r << 16 | g << 8 | b for r, g, b in Image.open(os.path.join(d.HERE, key + ".png")).convert("RGB").getdata())
    other = {hex(c): k for c, k in n.items() if c in SPECIAL and c not in PLAYER1 | PLAYER2 | {TRANSPARENT}}
    seen = sum(k for c, k in n.items() if c != TRANSPARENT)
    print(f"{key}: 色1 {sum(n[c] for c in PLAYER1)}px・色2 {sum(n[c] for c in PLAYER2)}px（見える画素 {seen}）・ほかの特別な色 {other or 'なし'}")
for key, oy in (("hangar3_a", 520), ("hangar3_b", 540)):
    w = os.path.join(d.WORK, key)
    full, out = cells.cut(os.path.join(w, "all_raw.png"), os.path.join(w, "all_tiles.png"), 3, 3, (384, oy))
    top = {t: im.convert("RGB") for t, im in out.items()}
    rows = {t: min(y for y in range(256) for x in range(256) if im.getpixel((x, y)) != (231, 255, 255)) for t, im in top.items()}
    print(f"{key}: {len(out)} セルに切れた。セルの上の余りは最小 {min(rows.values())}px")
