"""今の長物用の貨車（pak256_log_wagon）に、形鋼の積み荷の絵だけを足す案（#1171）。形は今のモデルを読むだけで変えない。MIT License。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_load as Q
import log_wagon as W
import vehicles as V
from wagon_parts import SLAB, length_m

CELL, ORIGIN_Y = W.CELL, W.ORIGIN_Y
ROWS = ("empty", "Stahl")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)


def build(variant):
    row, d = variant.rsplit("_", 1)
    P = W.build("empty_" + d)
    if row == "Stahl":
        L = length_m(W.REAL_LENGTH_M)
        Q.beams(P, Q.load_mats("lws"), -0.06 * L, -0.94 * L, W.FLOOR_M + SLAB, 4, 3, w=0.37, h=0.36, gap=0.06, t=0.08)
    return P
