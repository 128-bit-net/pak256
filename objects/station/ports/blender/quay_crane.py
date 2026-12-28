"""岸壁の「クレーン」（pak256_quay_crane。#1393）の Blender モデル。MIT License。

舗装の岸壁（quay_plain.py）の床・縁・係船柱・防舷材・寄せた雪を使い（升の中ほどの雪の山だけは、欠けた低い塊にする）、升の真ん中に荷役のクレーン（../../cargo_yard/blender/parts_crane.py）を建てる。
腕は水の側へ向く。腕の先も升の中に収める（隣の升へ出すと、前後の描き順が崩れる）。変種は quay.py と同じ物と、上の段（セルの真上の 256px）を描く `_up`。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "cargo_yard", "blender")]
import parts_crane as CR  # noqa: E402
import quay  # noqa: E402
import quay_plain  # noqa: E402
from parts_port import SN  # noqa: E402

CELL, ORIGIN_Y, VARIANTS = quay.CELL, quay.ORIGIN_Y, CR.with_upper(quay.VARIANTS)
FACE = {"n": CR.FACES[0], "w": CR.FACES[1], "s": CR.FACES[2], "e": CR.FACES[3]}      # 水のある側 → 腕の方角


def build(variant):
    variant = CR.view(variant, CELL, ORIGIN_Y)
    P = quay_plain.build(variant, narrow=0.14, ragged=True)
    key, winter = SN.split(variant)
    if key == "icon":
        CR.chunky(P, quay.Z, FACE[quay.WATER[0]], 1.15)
    else:
        CR.crane(P, winter, quay.Z, FACE[quay.WATER[int(key)]])
    return P
