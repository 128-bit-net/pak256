"""今の長物用のトラック 2 形（pak256_log_truck_2）に、形鋼の積み荷の絵だけを足す案（#1171）。形は今のモデルを読むだけで変えない。MIT License。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_load as Q
import log_truck_2 as W
import vehicles as V
from truck_1960_parts import CAB_BACK, L

CELL, ORIGIN_Y = W.CELL, W.ORIGIN_Y
ROWS = ("empty", "Stahl")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)


def build(variant):
    row, d = variant.rsplit("_", 1)
    P = W.build("empty_" + d)
    if row == "Stahl":
        Q.beams(P, Q.load_mats("lts"), CAB_BACK - 0.3, -L + 0.05, 1.2, 4, 3, w=0.42, h=0.27, gap=0.06, t=0.07)
    return P
