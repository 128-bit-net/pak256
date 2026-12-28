"""岸壁の「舗装」（pak256_quay_plain。#1289）の Blender モデル。MIT License。

上屋・木箱・灯の無い、舗装だけの升。上屋のある岸壁（quay.py・quay_busy.py）の列に混ぜて、長い岸の繰り返しを減らす。
床・縁・目地・係船柱・防舷材・黄色の線は quay.py の関数をそのまま呼ぶので、升の境で切れない。
コンクリートの板のうち、升の境に触れない真ん中の 2 列の 4 枚だけ、色をわずかに変える（境の板は隣の升と 1 枚に見えるので変えない）。
雪は、水の側と陸の端は quay.py と同じ。上屋の跡の山は、升の境で隣の岸壁の「上屋の間の山」に合わせ、真ん中を細くする（quay_moor.py は真ん中を広めにして、並べたときに波がそろわないようにする）。
座標は quay.py と同じ: s = 陸の端 0 → 水の端 1、t = 岸に沿う（どちらもタイルの幅を 1）。変種も同じ。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import quay  # noqa: E402
from common import mat  # noqa: E402
from parts_port import SN, TILE, Snow, materials, wbox, xy  # noqa: E402

CELL, ORIGIN_Y, VARIANTS = quay.CELL, quay.ORIGIN_Y, quay.VARIANTS
Z = quay.Z
# 打ち継ぎの板ごとの色（元の床の明るさに掛ける）。ゲームの 8 段の色では、暗い板だけが 1 段下がって見える。
# 明るい板は 1.03 まで。青は少し引く（引かないと、8 段の色で暗い板が青みに寄り、明るい板に青い点が散った。#1316）
TONES = ((0.93, 1.00), (1.00, 1.03), (1.03, 0.93), (1.00, 1.00))      # [s の列 0〜3][t の板。0.25〜0.5 と 0.5〜0.75]


def build(variant, narrow=0.27, ragged=False):
    """narrow は、上屋の跡の雪の、升の真ん中での水の側の端（s）。升の境の端は変えない（どの岸壁の隣でもつながる）。"""
    variant, on = SN.split(variant)
    water = quay.WATER[0 if variant == "icon" else int(variant)]
    P = bpy.data.objects.new("quay_plain", None)
    bpy.context.scene.collection.objects.link(P)
    M = materials()
    snow = Snow(water, on, P)
    snow_floor(water, snow, M, narrow, ragged)
    quay.deck(water, snow, M, P)
    slabs(water, P)
    quay.water_side(water, snow, M, P)
    return P


def slabs(water, P):
    g = 0.003 + 0.0002                                  # 目地の幅の半分（面を重ねない）
    for i, row in enumerate(TONES):
        for t0, k in zip((0.25, 0.5), row):
            if k == 1.0:
                continue
            m = mat(f"pq_slab{k:.2f}", (0.40 * k, 0.39 * k, 0.355 * k), rough=0.9, spec=0.2, noise=(1.0, 0.08), bump=(40, 0.12))
            s0, s1 = 0.25 * i, min(0.25 * (i + 1), 0.8719)
            wbox(water, s0 + g, s1 - (g if i < 3 else 0), t0 + g, t0 + 0.25 - g, Z - 0.02, Z + 0.006, m, P, "slab")


def snow_floor(water, snow, M, narrow, ragged=False):
    if not snow:
        return
    th, end = SN.AMOUNT["bank"], 1.0 + snow.lap
    snow.swept((M["concrete"], M["joint"]), ((0.0, 1.0), (0.05, 1.0), (0.08, 0.0), (0.822, 0.0), (0.858, 1.0), (0.885, 1.0), (0.90, 0.0), (1.0, 0.0)))
    snow.sheet(0.0004, 0.074, 0.0, end, Z, th, (False, True, False, False), edge=0.5, sway=0.3, name="snowbank")
    snow.sheet(0.826, 0.899, 0.0, end, Z, th, (True, True, False, False), edge=0.5, sway=0.75, name="snowbank")
    snow.sheet(0.03, 0.43, 0.0, end, Z, th * 1.4, (True, True, False, False), field=land_heap(water, th, narrow=narrow, ragged=ragged), name="snowside")


def land_heap(water, th, wide=0.43, narrow=0.27, edge=1.0, sway=0.25, dip=0.05, ragged=False):
    """上屋の跡の雪の高さ (u, v) → m。式は parts_snow.sheet と同じで、水の側の端だけを、升の境の wide（岸壁の山の端）から真ん中の narrow へ引く。"""
    def height(u, v):
        t = u / TILE
        near = 0.5 + 0.5 * math.cos(2 * math.pi * t)           # 升の境で 1、真ん中で 0
        x, y = xy(water, v / TILE, t)
        far = min(v - 0.03 * TILE, (narrow + (wide - narrow) * near) * TILE - v)
        k = min(1.0, max(0.0, (far - sway * (0.5 + 0.5 * SN.wave(x, y))) / edge))
        k = k * k * (3 - 2 * k)
        if ragged:                                                  # 升の中ほどの山は、ふぞろいに欠けて低い塊にする（境の近くは隣とつながる）
            hole = max(0.0, SN.wave(x, y, 2.4) * 0.6 + SN.wave(y, x, 4.1) * 0.4 + 0.25)
            k = max(0.0, k - 3.0 * hole * (1.0 - near * near))
        return -dip + (th * (1.15 + 0.25 * near) * (1 + 0.12 * SN.wave(x, y, 0.9)) + dip) * k
    return height
