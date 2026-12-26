"""信号と標識 15 種の Blender モデル（#856）。MIT License。部品は parts_signal.py、位置と並びは ../signal_layout.py。

変種の名前は `<形>-<物>-<行>-<列>`（形は parts_signal.STYLES、行・列はシートのセル）。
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
    f"{style}-{key}-icon" for style in STYLES for key in SPECS)   # icon は道具の絵の元（大きく描く。iconsize.py）


def build(variant):
    style, key, *at = variant.split("-")
    spec = SPECS[key]
    big = 1.0
    if at == ["icon"]:
        big = 1.3   # 三角の板は、道具の絵（48px）で 3 灯の信号と見分けられる大きさにする
        state = min(1, L.states(spec) - 1)
        face = "s" if spec["shape"] == "oneway" else "n"
        at = next(c[:2] for c in L.cells(spec) if c[3] == face and c[4] == state)
    row, col = at
    _, _, (u, v), direction, state = next(c for c in L.cells(spec) if c[:2] == (int(row), int(col)))
    _, axis, _, near = next(d for d in L.DIRS if d[0] == direction)
    h = Head((u - 0.5) * TILE, (v - 0.5) * TILE, axis, near, L.FRONT[direction], style)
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
    if kind == "priority" and spec["shape"] != "arm":
        h.mark(kind, z, big)
    else:
        h.mark(kind, z)
