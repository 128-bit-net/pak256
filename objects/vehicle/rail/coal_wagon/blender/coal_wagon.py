"""石炭の貨車（pak256_coal_wagon。#762）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle・Eisenerz・grain）。
形は狭軌の石炭車と共有（tools/blender/wagon_parts.py の build_coal。#826）。ここは大きさだけを持つ:
- 上の開いた鋼の 2 軸の無蓋車（灰。今の絵の色）。壁の下に暗い側ばり。側面と妻に縦の補強、上の縁、側面の真ん中に下ろし戸。中の床は暗い。
- 走り装置は 2 軸（軸箱守・軸箱・重ね板ばね）。軸の間は暗い下回り（ブレーキの装置）。
- 積んだ絵（Kohle）: 石炭の山（道路の石炭のトラックと同じ mound と材質）。壁の上から 0.35m 盛る（頂 2.45m。今の絵の箱は 2.25m）。
外接枠は今の絵の箱（draw_trains.py の COAL_ROWS・辞書の大きさ）と ±2px。
"""
import vehicles as V
from wagon_parts import build_coal

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Kohle", "Eisenerz", "grain")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

# 実物の大きさ（draw_trains.py の辞書と同じ値。HEIGHT_M は壁の上、FLOOR_M は床の下面）
REAL_LENGTH_M = 8.25
WIDTH_M = 2.6
HEIGHT_M = 2.1
FLOOR_M = 0.7
BOGIE_WIDTH_M = 2.0
GEAR = (0.43, 0.72, 1.0, None)   # 車輪の半径・車輪の横の位置・台車の半幅・軸距の半分（None は 2 軸貨車）
SOLE = 0.22               # 側ばりの高さ（車体の下端から）
BODY_Z = 0.95             # 車体（側ばり）の下端。辞書の床の下面 0.7m より上げ、車輪（径 0.86m）を車体の下に見せる。
#                           0.7m だと車輪は車体の下に 2〜3px の点しか出ず、箱が小さな足で浮いて見えた。外接の下の端は車輪と軸箱で決まる


def build(variant):
    return build_coal(variant, "coal_wagon", "coalw", REAL_LENGTH_M, WIDTH_M, FLOOR_M, BODY_Z, HEIGHT_M, GEAR, SOLE, 0.55)
