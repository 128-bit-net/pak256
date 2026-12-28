"""岸壁の「舗装」（pak256_quay_plain。#1289）の Blender モデル。MIT License。

上屋・木箱・灯の無い、舗装だけの升。上屋のある岸壁（quay.py・quay_busy.py）の列に混ぜて、長い岸の繰り返しを減らす。
床・縁・目地・係船柱・防舷材・黄色の線は quay.py の関数をそのまま呼ぶので、升の境で切れない。
床の板の明るさの違いと薄い雪は、舗装の材質（quay.paved）にある。
座標は quay.py と同じ: s = 陸の端 0 → 水の端 1、t = 岸に沿う（どちらもタイルの幅を 1）。変種も同じ。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import quay  # noqa: E402
from parts_port import SN, Snow, materials  # noqa: E402

CELL, ORIGIN_Y, VARIANTS = quay.CELL, quay.ORIGIN_Y, quay.VARIANTS


def build(variant):
    variant, on = SN.split(variant)
    water = quay.WATER[0 if variant == "icon" else int(variant)]
    P = bpy.data.objects.new("quay_plain", None)
    bpy.context.scene.collection.objects.link(P)
    M = materials()
    snow = Snow(water, on, P)
    quay.deck(water, snow, M, P, 2.4 if variant == "icon" else 0)
    quay.water_side(water, snow, M, P, variant == "icon")
    return P
