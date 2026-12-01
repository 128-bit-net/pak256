"""#236: shoot.py の画面で、絵のセルの不透明な画素がどこに出ているかを探す。MIT License。

リポジトリの直下で（Pillow が要る）:
    python -X utf8 docs/records/2026-12-02_cursor-offset-screens/measure.py <shoot.py の出力> [<絵の元にする objects フォルダ>]
照らすときは、各色の下 3 ビットを落とす（pak の色は 5 ビット）。出力の dx・dy は、セルを地面の菱形の位置に置いた所
（gui.jump で飛んだタイルが中央のとき、左上が (768, 384)）からのずれ（px。下と右が正）。「一致」はセルの不透明な画素のうち合った割合。
"""
import os
import sys

from PIL import Image

SRC = os.path.abspath(sys.argv[1])
OBJECTS = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.abspath("objects")
CLEAR = (231, 255, 255)
BASE = (768, 384)  # 置いた物の画素が合う位置（飛んだタイルの菱形の中心 (896, 576) から (-128, -192)）
SHEETS = {
    "signal": os.path.join("signal", "rail_signal", "rail_signal.png"),
    "taxiway": os.path.join("airport", "taxiway", "taxiway.png"),
    "runway": os.path.join("airport", "runway", "runway.png"),
}


def opaque(kind, row, col):
    cell = Image.open(os.path.join(OBJECTS, SHEETS[kind])).convert("RGB").crop((col * 256, row * 256, (col + 1) * 256, (row + 1) * 256))
    px = cell.load()
    return [(x, y, tuple(v >> 3 for v in px[x, y])) for y in range(256) for x in range(256) if px[x, y] != CLEAR]


def find(shot, pixels, dx_range):
    im = Image.open(os.path.join(SRC, shot + ".png")).convert("RGB")
    scr = im.load()
    sample = pixels[::7]

    def score(dx, dy, pts):
        hit = 0
        for x, y, c in pts:
            if tuple(v >> 3 for v in scr[BASE[0] + dx + x, BASE[1] + dy + y]) == c:
                hit += 1
        return hit / len(pts)

    best = max(((score(dx, dy, sample), -abs(dy), -abs(dx), dx, dy) for dx in dx_range for dy in range(-80, 81)))
    _, _, _, dx, dy = best
    return dx, dy, score(dx, dy, pixels)


# (画面, 絵, セルの行, 列, dx を探す範囲)
# カーソルは、置く絵のセル（信号は 0 行 5 列の青の南向き、道は 1 行 1 列の南北の直線）で照らす。dy が 0 なら置いた物に重なる
CASES = [
    ("cursor_signal", "signal", 0, 5, range(-4, 5)),
    ("cursor_slope", "signal", 0, 5, range(-4, 5)),
    ("cursor_taxiway", "taxiway", 1, 1, range(-4, 5)),
    ("cursor_runway", "runway", 1, 1, range(-4, 5)),
    ("placed_signal_n", "signal", 0, 0, range(-4, 5)),
    ("placed_signal_s", "signal", 0, 1, range(-4, 5)),
    ("placed_signal_w", "signal", 0, 2, range(-4, 5)),
    ("placed_signal_e", "signal", 0, 3, range(-4, 5)),
    ("placed_slope_w", "signal", 0, 2, range(-4, 5)),
    ("placed_slope_e", "signal", 0, 3, range(-4, 5)),
    ("placed_taxiway", "taxiway", 1, 1, range(1)),  # 道は長いので横はずらして探さない
    ("placed_runway", "runway", 1, 1, range(1)),
]

for shot, kind, row, col, dxs in CASES:
    dx, dy, rate = find(shot, opaque(kind, row, col), dxs)
    print(f"{shot:18s} cell {row}.{col}  dx={dx:+d} dy={dy:+d}  一致 {rate:.0%}")
