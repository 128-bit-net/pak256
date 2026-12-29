"""信号と標識の Blender モデル（#856）。MIT License。部品は parts_signal.py、位置と並びは ../signal_layout.py。

変種の名前は `<形>-<物>-<行>-<列>`（形は parts_signal.STYLES、行・列はシートのセル）と、道具の絵の元の `<形>-<物>-icon`。
左側通行用の差し替え（#1553）の腕木式は、名前に `-left` を付けた変種（腕だけが反対へ出る。parts_signal.Head の mirror）。
道具の絵の元は、札（種類の目印）の無い信号機だけ（札は ../signal_icons.py が正面の形で大きく描く。#1363）。`-amber-icon` は黄の灯を点けた物。
線路と形も位置も同じ物（モノレール・狭軌・広軌）と、状態で変わらない色灯の背中は、render_signals.py が描いた絵を使い回す。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import signal_layout as L  # noqa: E402
from parts_signal import STYLES, Head  # noqa: E402

CELL = 256
ORIGIN_Y = 192
TILE = 26.4
SPECS = {s["key"]: s for s in L.SIGNALS}
VARIANTS = tuple(f"{style}-{key}-{row}-{col}" for style in STYLES for key, s in SPECS.items() for row, col, *_ in L.cells(s)) + tuple(
    f"{style}-{name}" for style in STYLES for name in sorted({L.art_name(s) for s in SPECS.values()} - {None}))   # 道具の絵の元（大きく描く。iconsize.py）
def left(variant):
    """左用の変種の名前。道具の絵の元は `-icon` で終わるまま（iconsize.py が大きさを名前で決める）。"""
    return variant[:-len("-icon")] + "-left-icon" if variant.endswith("-icon") else variant + "-left"


ARMS = {k for k, s in SPECS.items() if s["shape"] == "arm"}
VARIANTS += tuple(left(v) for v in VARIANTS if v.split("-")[1] in ARMS)


def build(variant):
    style, key, *at = variant.split("-")
    mirror = "left" in at
    at = [a for a in at if a != "left"]
    spec = SPECS[key]
    icon = at[-1] == "icon"
    if icon:
        state = 2 if at[0] == "amber" else 1
        at = next(c[:2] for c in L.cells(spec) if c[3] == "n" and c[4] == state)
    row, col = at
    _, _, (u, v), direction, state = next(c for c in L.cells(spec) if c[:2] == (int(row), int(col)))
    _, axis, _, near = next(d for d in L.DIRS if d[0] == direction)
    h = Head((u - 0.5) * TILE, (v - 0.5) * TILE, axis, near, L.FRONT[direction], style, mirror)
    kind, lamp = spec["kind"], L.STATE_LAMP[state]
    h.foot()
    if spec["shape"] == "board":
        h.end_board()
        return
    if spec["shape"] == "oneway":
        h.one_way_board(point=L.diagonal_arrow(int(col)) if int(row) >= 2 else None)
        return
    if spec["shape"] == "arm":
        z = h.semaphore(kind, lamp)
    else:
        z = h.color_light(kind, "GYR" if L.states(spec) == 3 else "GR", lamp)
        if style == "b" and kind not in ("priority", "long", "choose"):   # 目印の板・箱と重なる種類には置かない
            h.cabinet()
    if not icon:
        h.mark(kind, z)
