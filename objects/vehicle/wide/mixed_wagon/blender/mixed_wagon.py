"""広軌の混載貨車（pak256_wide_mixed_wagon。#762）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Moebel・canned_food、向きは V.DIRECTIONS）。
形は標準軌・広軌・狭軌の混載用の貨車で共有（tools/blender/wagon_parts.py の build_mixed）。ここは大きさと家具の高さだけを持つ:
- 低い側板（床の上 0.45m）と四隅の柱の平らな板の貨車。走り装置は 2 軸台車 2 つ。
- 積んだ絵（Moebel）: 前から衣装だんす・長椅子・木箱 2 段（今の絵の 3 つの箱と同じ位置・高さ・色。道路の混載用のトラックと同じ材質）。
外接枠は今の絵の箱（draw_wide.py の辞書の大きさ）と ±2px。
"""
import vehicles as V
from wagon_parts import build_mixed

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Moebel", "canned_food")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

# 実物の大きさ（辞書と同じ値。HEIGHT_M は柱の上、FLOOR_M は床の下面）
REAL_LENGTH_M = 16.5
WIDTH_M = 2.78
HEIGHT_M = 2.9
FLOOR_M = 1.0
BOGIE_WIDTH_M = 2.3
GEAR = (0.48, 0.83, 1.15, 1.0)   # 車輪の半径・車輪の横の位置・台車の半幅・軸距の半分（None は 2 軸貨車）
# 家具（前の割合, 後の割合, 半幅の割合, 床の上の高さ m）。今の絵の MIX_ROWS の箱
LOADS = ((0.06, 0.34, 0.36, 1.2), (0.37, 0.64, 0.33, 0.85), (0.67, 0.94, 0.36, 1.35))


def build(variant):
    return build_mixed(variant, "wide_mixed_wagon", REAL_LENGTH_M, WIDTH_M, FLOOR_M, HEIGHT_M, GEAR, LOADS)
