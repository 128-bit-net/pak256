"""モノレールのコンテナの貨車（#1114）の Blender モデル。MIT License。tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。

跨座式の桁をまたぐ台車 2 つの上に、平らな台枠とコンテナ 1 つ（40 フィート）。自分では走らない。長さは旅客の車両と同じ length 9。
部品（台車・コンテナ・材質）は parts_cargo.py（動力車 cargo_motor・貨物の駅と共有）。
- 変種は "<行>_<向き>"。行は空（empty）と、家具を積んだ絵（Moebel。コンテナは赤茶）。灯りは置かない（編成の途中に出る。docs/player-color.md）。
- 会社の色1: 台枠の側面と端、台車の覆い（1 段下）。コンテナは荷物の色。
- 連結のすき間は gap.trim_ends（台枠と台車）。コンテナは縮めない。
"""
import os
import sys

import gap
import vehicles as V
from common import box, player_paint

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import parts_cargo as C  # noqa: E402

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Moebel")   # シートの行（0 行 = 空、続いて積んだ絵。表の freightimagetype の順）
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

REAL_LENGTH_M = 15.0
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 14.85m（length 9）
BOGIE_X = 2.35                                     # 台車の中心の、車両の端からの距離
LOCK_X = 0.25                                      # コンテナの隅を留める台の、コンテナの端からの距離


def frame(P, m):
    """台枠: 側面が会社の色の細長い梁、上に床、下に暗い中ばりと端ばり。"""
    x0, x1 = -L + C.XE, -C.XE
    box("sill", x0, x1, -C.HW, C.HW, C.FLOOR, C.DECK - 0.06, m["pc"], parent=P)
    # 床は梁の上の面を端まで覆う（梁の上の面が残ると、明るい段の会社の色が縁に点線で出た）
    box("deck", x0 + 0.01, x1 - 0.01, -C.HW + 0.01, C.HW - 0.01, C.DECK - 0.10, C.DECK - 0.01, m["deck"], parent=P)
    for tag, a, b in (("f", x1 - 0.40, x1 - 0.12), ("r", x0 + 0.12, x0 + 0.40)):
        box(f"endsill{tag}", a, b, -C.HW + 0.06, C.HW - 0.06, 1.76, C.FLOOR + 0.02, m["gap"], parent=P)
    box("belly", -L + 4.3, -4.3, -C.HW + 0.05, C.HW - 0.05, 1.66, C.FLOOR + 0.02, m["gap"], parent=P)   # 台車の間の低い梁（桁の上の空きを締める）


def empty_deck(P, m):
    """空の床: 中ほどの明るい板、横の梁、コンテナの隅を留める黄の台 4 つ。"""
    c, half = -L / 2, C.BOX_L / 2
    box("walk", c - half, c + half, -0.42, 0.42, C.DECK - 0.03, C.DECK + 0.012, m["walk"], parent=P)
    n = 6
    for i in range(n):
        x = c - half + 2 * half * (i + 0.5) / n
        box(f"cross{i}", x - 0.14, x + 0.14, -C.HW + 0.10, C.HW - 0.10, C.DECK - 0.03, C.DECK + 0.03, m["frame"], parent=P)
    for i, x in enumerate((c - half + LOCK_X, c + half - LOCK_X)):
        for j, y in enumerate((-C.BOX_HW + 0.12, C.BOX_HW - 0.12)):
            box(f"lock{i}{j}", x - 0.24, x + 0.24, y - 0.17, y + 0.17, C.DECK - 0.03, C.DECK + 0.17, m["yellow"], parent=P)


def build(variant):
    load, direction = variant.split("_")
    P = C.car(direction)
    m = C.materials()
    C.channel(P, L)
    for i, x in enumerate((BOGIE_X, L - BOGIE_X)):
        C.bogie(P, m, i, -x)
    frame(P, m)
    gap.trim_ends(P, L)
    if load == "empty":        # 荷と床の金具は縮めない（箱の角の柱だけが寄ってしまう）ので、縮めた後に置く
        empty_deck(P, m)
    else:
        C.container(P, m, -L / 2, C.BOX_L)
    player_paint(P, {m["pc"]: 0, m["pc2"]: -1})
    return P
