"""狭軌の石炭の貨車（pak256_narrow_coal_wagon。#826）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle・Eisenerz・grain、向きは V.DIRECTIONS）。
形は標準軌の石炭車と共有（tools/blender/wagon_parts.py の build_coal）。ここは大きさだけを持つ:
- 上の開いた鋼の 2 軸の無蓋車。縦の補強・上の縁・側面の真ん中の下ろし戸。走り装置は狭軌の混載貨車と同じ寸法。
- 長さと幅は狭軌の混載貨車と同じ。壁の上は 1.8m（中に石炭 10t = 約 11 立方 m が入る高さ。混載貨車の柱 1.9m より低い）。
- 積んだ絵（Kohle）: 石炭の山。壁の上から 0.35m 盛る。
外接枠は draw_narrow.py の COAL_ROWS・辞書の大きさと ±2px。
"""
import vehicles as V
from wagon_parts import build_coal

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Kohle", "Eisenerz", "grain")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

# 実物の大きさ（辞書と同じ値。HEIGHT_M は壁の上、FLOOR_M は床の下面 = 端ばりの下の端）
REAL_LENGTH_M = 6.6
WIDTH_M = 1.8
HEIGHT_M = 1.8
FLOOR_M = 0.5
BOGIE_WIDTH_M = 1.2
GEAR = (0.26, 0.32, 0.6, None)   # 混載貨車と同じ（車輪の半径・車輪の横の位置・台車の半幅・None は 2 軸貨車）
SOLE = 0.18                      # 側ばりの高さ（車体の下端から）
BODY_Z = 0.66                    # 車体（側ばり）の下端。車輪（径 0.52m）を車体の下に見せる。連結器の頭は 0.52〜0.68m で、混載貨車（0.50〜0.66m）とほぼ同じ高さ


def build(variant):
    return build_coal(variant, "narrow_coal_wagon", "ncoalw", REAL_LENGTH_M, WIDTH_M, FLOOR_M, BODY_Z, HEIGHT_M, GEAR, SOLE, 0.38)
