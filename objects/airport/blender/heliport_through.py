"""ヘリポートの通り抜けの乗り場（pak256_heliport_through）のモデル。MIT License。
小屋・吹き流し・照明の柱・消火の箱は、行き止まりの乗り場（heliport_stop.py）と同じ。違うのは地面だけ: 誘導の線を升の端から端まで通す（停まる円は同じく升の中央に 1 つ。#1168）。
向きは 2 通り（0 = 南北・1 = 東西）で、どちらも手前（+y）が南・東。
"""
from parts_airport import PLACE_EDGE, T, Site, bag_cart, rect, uv
from heliport_stop import CELL, ORIGIN_Y, PAINT, R0, R1, STOP, disc, firebox, flood, hut, ring, walkway, windsock
from parts import bmat

VARIANTS = ("a0", "a1", "a0w", "a1w", "icon")


def ground(sc):
    lo, hi = (uv(0.02), uv(0.98)) if sc.icon else (-T, T)
    sc.M["spot"] = bmat("hp_spot", (0.300, 0.288, 0.254), sc.P, rough=0.95, spec=0.15, noise=(0.5, 0.04))
    rect(sc, lo, hi, lo, hi, 0.0, "pave", "pave")
    for t in (1 / 3, 2 / 3):
        rect(sc, uv(t) - 0.1, uv(t) + 0.1, -hi, hi, 0.012, "pavejoint")
        rect(sc, -hi, hi, uv(t) - 0.1, uv(t) + 0.1, 0.018, "pavejoint")
    cy = uv(1 - STOP)
    disc(sc, cy, R1 - 0.1, 0.006, "spot", lo)
    ring(sc, cy, R0, R1, 0.030, "yellow", lo)
    disc(sc, cy, 0.8, 0.030, "yellow", lo)
    rect(sc, -0.42, 0.42, lo, hi, 0.038, "yellow", "lead")


def build(variant):
    sc = Site(variant, PLACE_EDGE, PAINT)
    ground(sc)
    walkway(sc)
    hut(sc)
    windsock(sc)
    flood(sc, -11.8, 11.6)
    firebox(sc, -9.5, -2.4)
    bag_cart(sc, -11.5, -4.6)
    return sc.finish()
