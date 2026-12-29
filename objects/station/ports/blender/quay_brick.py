"""れんがの上屋の岸壁（pak256_quay_brick。1900〜1949 年。#1476）の Blender モデル。MIT License。

床・縁石・係船柱・黄色の線・防舷材は今の岸壁（quay.py）をそのまま使い（列に混ぜて並べられる）、上屋・荷・灯だけを替える。上屋の屋根の範囲は今の上屋と同じ。
会社の色も今の岸壁と同じ所: 屋根 = 色1、屋根の下の帯 = 色2。屋根は面が広いので、どちらも暗い段だけを使う（塗ったスレートに見せ、明るい一色の面にしない）。
荷は木箱・樽・麻袋。変種は quay.py と同じ（0〜3 = 水が南・東・北・西、icon、雪は _snow）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "blender")]
import bpy  # noqa: E402
import parts_old as K  # noqa: E402
import quay as Q  # noqa: E402
from common import glow_point  # noqa: E402
from parts_port import SN, TILE, Snow, materials  # noqa: E402

CELL, ORIGIN_Y, VARIANTS, Z = Q.CELL, Q.ORIGIN_Y, Q.VARIANTS, Q.Z
T0, T1 = (0.12 - 0.012 - 0.5) * TILE, (0.88 + 0.012 - 0.5) * TILE      # 屋根の範囲（今の上屋と同じ）
S0, S1 = (0.08 - 0.012 - 0.5) * TILE, (0.38 + 0.012 - 0.5) * TILE
BAND_D = -2.9                          # 帯の会社の色の段のずらし（段 2・1 になる）


def shed(k, c0, c1, front, icon=False):
    """れんがの上屋: 切妻の屋根（色1 の暗い段の、塗ったスレート）・妻の壁の笠石・軒の下の細い帯（色2 の暗い段）・板の引き戸。
    front は見える長い面が水の側か（戸の上の灯は水の側だけ）。icon は道具の絵（色2 の帯が 48px で消えないように太くする）。"""
    band = 0.52 if icon else 0.24
    w0, w1, d0, d1 = T0 + 0.12, T1 - 0.12, c0 + 0.32, c1 - 0.32
    mid, zt, ze = (c0 + c1) / 2, Z + 3.75, Z + 3.72
    zr = ze + 2.75
    k.B(w0, w1, d0, d1, Z, zt, "brick", name="wall")
    k.B(w0 - 0.04, w1 + 0.05, d0, d1 + 0.05, Z, Z + 0.45, "plinth", name="base")
    # 妻の壁（屋根より 0.3m 高い）と笠石
    for a in (w0, w1 - 0.5):
        k.along([(c0 + 0.1, zt - 0.3), (c1 - 0.1, zt - 0.3), (c1 - 0.1, ze + 0.30), (mid, zr + 0.36), (c0 + 0.1, ze + 0.30)], a, a + 0.5, "brick", "gablewall")
        for e in (c0 + 0.02, c1 - 0.02):
            k.along([(e, ze + 0.28), (e, ze + 0.52), (mid, zr + 0.60), (mid, zr + 0.34)], a - 0.07, a + 0.57, "stone", "coping")
        k.slope_snow(a + 0.02, a + 0.40, [(c0 + 0.12, ze + 0.52 + 0.01), (mid, zr + 0.60), (c1 - 0.12, ze + 0.52 + 0.01)])
        k.B(a - 0.09, a + 0.59, mid - 0.64, mid + 0.64, zr + 0.36, zr + 0.86, "stone", name="apex")   # 幅 1.28m。狭いと、右に奥の斜面の端が 1 画素だけ浮いて見える
        k.B(a - 0.09, a + 0.59, c1 - 0.55, c1, ze - 0.12, ze + 0.52, "stone", name="kneeler")
    # 奥の妻の壁の、屋根より上に出る内側の面を鉛の水切りで覆う（棟の向こうにれんがの赤茶の帯が出ない）
    k.along([(c0 + 0.12, ze - 0.05), (mid, zr - 0.05), (c1 - 0.12, ze - 0.05), (c1 - 0.12, ze + 0.30), (mid, zr + 0.36), (c0 + 0.12, ze + 0.30)], w0 + 0.48, w0 + 0.54, "ridge", "flashing")
    # 屋根
    r0, r1 = w0 + 0.5, w1 - 0.5
    k.gable_under(r0, r1, c0 + 0.1, c1 - 0.1, ze, zr)
    for e in (c0, c1):
        k.slates(r0, r1, e, ze, mid, zr, pitch=0.92, col=1.9)
    k.along([(mid - 0.25, zr), (mid, zr + 0.26), (mid + 0.25, zr)], r0, r1, "ridge", "ridge")
    k.roof_snow(r0 + 0.02, r1 - 0.02, c0 + 0.22, c1 - 0.22, ze + 0.22 * (zr - ze) / (mid - c0), zr, 5, lift=0.10, th=0.24)
    for q in (-0.5, 0.5):                              # 棟の換気の小屋根
        a = q * (r1 - r0) * 0.5
        k.B(a - 0.8, a + 0.8, mid - 0.5, mid + 0.5, zr - 0.5, zr + 0.62, "creamboard", name="vent")
        for z in (0.12, 0.38):
            k.B(a - 0.7, a + 0.7, mid - 0.53, mid + 0.53, zr + z, zr + z + 0.12, "timber", name="louver")
        k.along([(mid - 0.72, zr + 0.58), (mid + 0.72, zr + 0.58), (mid, zr + 1.12)], a - 1.0, a + 1.0, "lead", "ventroof")
        k.slope_snow(a - 0.92, a + 0.92, [(mid - 0.64, zr + 0.64), (mid, zr + 1.12), (mid + 0.64, zr + 0.64)], 0.13)
    # 軒の下の帯（色2）
    k.PB(w0 + 0.5, w1 - 0.5, d1 - 0.02, c1 - 0.06, ze - 0.10 - band, ze - 0.10, sub=True, d=BAND_D, name="band")
    k.PB(w1 - 0.02, w1 + 0.09, d0 + 0.35, d1 - 0.35, ze - 0.10 - band, ze - 0.10, sub=True, d=BAND_D, name="band")
    # 手前の面: 5 つの柱間。戸・窓・戸・窓・戸
    n = 5
    w = (w1 - w0) / n
    for i in range(n + 1):
        a = max(w0 + 0.3, min(w1 - 0.3, w0 + i * w))
        k.B(a - 0.32, a + 0.32, d1 - 0.05, d1 + 0.16, Z, ze - 0.11 - band, "pier", name="pier")
    for i in range(n):
        a = w0 + (i + 0.5) * w
        if i % 2:
            k.window("c", d1, a, Z + 1.25, 1.9, 1.3, n=3, lit=i == 1)     # 夜も点かない窓を残す
            k.on("c", d1, a - 1.2, a + 1.2, -0.02, 0.09, Z + 2.74, Z + 2.96, "stone", "lintel")
            continue
        k.on("c", d1, a - 1.45, a + 1.45, -0.02, 0.10, Z + 2.66, Z + 2.96, "stone", "lintel")
        if front:
            k.door_lamp(a, d1, Z + 2.98 if not icon else Z + 2.80)
        if i == 2:                                 # 真ん中は片方が開いて、中が暗い
            k.on("c", d1, a - 1.3, a + 1.3, -0.02, 0.07, Z, Z + 2.66, "dark", "opening")
            k.plank_door("c", d1 + 0.04, a - 0.72, Z + 0.04, 1.3, 2.4, rail=False)
        else:
            k.plank_door("c", d1 + 0.02, a, Z + 0.04, 2.6, 2.45, leafs=2)
    # 妻: 戸・両脇の窓・丸窓
    k.plank_door("a", w1, mid, Z + 0.04, 2.4, 2.45, leafs=2)
    k.on("a", w1, mid - 1.4, mid + 1.4, -0.02, 0.10, Z + 2.68, Z + 2.94, "stone", "lintel")
    for q in (-2.65, 2.65):
        k.window("a", w1, mid + q, Z + 1.25, 1.1, 1.3, lit=q < 0)
    k.disc(w1, mid, ze + 1.35, 0.72, 0.16, "a", "stone", "oculus")
    k.disc(w1 + 0.05, mid, ze + 1.35, 0.50, 0.12, "a", "glass", "oculusglass")
    k.B(w1, w1 + 0.13, mid - 0.06, mid + 0.06, ze + 0.85, ze + 1.85, "cream", name="oculusbar")
    k.B(w1, w1 + 0.125, mid - 0.5, mid + 0.5, ze + 1.29, ze + 1.41, "cream", name="oculusbar")


def build(variant):
    variant, on = SN.split(variant)
    icon = variant == "icon"
    water = Q.WATER[0 if icon else int(variant)]
    P = bpy.data.objects.new("quay", None)
    bpy.context.scene.collection.objects.link(P)
    M = materials()
    snow = Snow(water, on, P)
    Q.deck(water, snow, M, P, 1.5 if icon else 0)
    Q.water_side(water, snow, M, P, icon)
    near = water in "se"                               # 水がカメラの側
    k = K.Kit("EW" if water in "sn" else "NS", P, 11, on)
    c0, c1 = (S0, S1) if near else (-S1, -S0)
    shed(k, c0, c1, near, icon)

    def light(a, c):
        glow_point(*k.xy(a, c), Z, parent=P)
    if near:                                           # 戸の前の床の光。水が奥の向きは、戸の灯も光も上屋の裏なので置かない
        w = (T1 - T0 - 0.24) / 5
        for i in (0, 2, 4):
            light(T0 + 0.12 + (i + 0.5) * w, c1 + 0.7)

    # 岸の荷と灯（今の岸壁と同じ所）
    def c(s):
        return (s - 0.5) * TILE * (1 if near else -1)

    def a(t):
        return (t - 0.5) * TILE
    k.crate(a(0.27), c(0.58), Z, 2.6, 2.2, 1.2)
    k.crate(a(0.255), c(0.57), Z + 1.2, 1.7, 1.5, 0.9, 1)
    k.barrel(a(0.345), c(0.60), Z)
    k.barrel(a(0.355), c(0.565), Z)
    k.sacks(a(0.665), c(0.62), Z, 3, 2)
    k.sacks(a(0.665), c(0.575), Z, 3, 2)
    k.barrel(a(0.745), c(0.60), Z)
    k.lantern(a(0.9075), c(0.8075), Z)
    light(a(0.9075), c(0.8075))
    return P
