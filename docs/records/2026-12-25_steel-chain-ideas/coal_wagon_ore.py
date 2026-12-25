"""今の石炭の貨車（pak256_coal_wagon）に、鉱石の積み荷の絵だけを足す案（#1171）。形は今のモデルを読むだけで変えない。MIT License。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_load as Q
import coal_wagon as W
import vehicles as V

CELL, ORIGIN_Y = W.CELL, W.ORIGIN_Y
ROWS = ("empty", "Eisenerz")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)


def build(variant):
    row, d = variant.rsplit("_", 1)
    P = W.build(("Kohle_" if row == "Eisenerz" else "empty_") + d)
    q = Q.load_mats("cwo")
    for o in P.children:
        if o.name.startswith("coalheap"):
            o.data.materials[0] = q["ore"]
    return P
