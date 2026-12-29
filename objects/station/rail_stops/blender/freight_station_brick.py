"""1900〜1949 年の貨物駅（pak256_freight_station_brick。#1520）の Blender モデル。MIT License。

旅客駅と同じホームに、れんがの貨物小屋（スレートの切妻・緑の板の引き戸・板のひさし）と、木箱・樽・袋の荷。戸と荷は荷役所の古い姿（truck_stop_brick.py）と同じ部品。
小屋と荷の範囲・名板・灯の位置は今の貨物駅（freight_station.py）と同じで、隣の升とはつながない。
会社の色: 小屋の軒の帯・破風板 = 色1、駅名の板の面 = 色2。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_rail_old as W  # noqa: E402

D, Z = W.D, W.Z
VARIANTS = W.SN.with_snow(W.R.VARIANTS)
CELL, ORIGIN_Y = 256, 192


def shed(k):
    a0, a1 = D.HOUSE_A
    c0, c1 = D.HOUSE_C
    ze, zr = 3.72, 4.74
    w0, w1, d0, d1 = a0 + 0.45, a1 - 0.45, c0 + 0.45, c1 - 0.45
    mid, zt = (d0 + d1) / 2, ze - 0.02
    k.B(w0, w1, d0, d1, Z, zt, "brick", name="shed")
    k.B(w0 - 0.07, w1 + 0.07, d0 - 0.07, d1 + 0.07, Z, Z + 0.32, "plinth", name="shedbase")
    k.along([(d0, zt), (d1, zt), (mid, zr - 0.1)], w1 - 0.2, w1, "brick", "shedgable")
    centre = (w0 + w1) / 2
    for f in (None, lambda a, c: (a, 2 * mid - c)):         # 線路の側と反対の側に同じ物
        q = k.turned(f)
        for a in (w0 + 0.24, centre, w1 - 0.24):
            q.B(a - 0.26, a + 0.26, d1 - 0.05, d1 + 0.11, Z + 0.32, zt, "pier", name="pier")
        for a in (centre - 2.6, centre + 2.6):
            q.on("c", d1, a - 1.6, a + 1.6, -0.02, 0.05, Z, Z + 2.08, "dark", "opening")
            q.plank_door("c", d1 + 0.03, a, Z + 0.05, 2.9, 1.95, leafs=2)
            q.along([(d1, Z + 2.52), (d1 + 0.95, Z + 2.24), (d1 + 0.95, Z + 2.14), (d1, Z + 2.40)], a - 1.85, a + 1.85, "oak", "canopy")
            for b in (a - 1.7, a + 1.7):
                q.beam((b, d1 + 0.05, Z + 1.47), (b, d1 + 0.80, Z + 2.16), 0.24, 0.24, "timber", name="bracket")
            if k.snow:
                q.along([(d1, Z + 2.50), (d1, Z + 2.64), (d1 + 1.02, Z + 2.36), (d1 + 1.02, Z + 2.22)], a - 1.9, a + 1.9, W.SN.material(k.P), "snowcanopy")
    # 妻: 事務所の戸と、夜に点く窓
    k.on("a", w1, mid - 1.25, mid - 0.15, -0.02, 0.06, Z, Z + 2.12, "cream", "frame")
    k.plank_door("a", w1 + 0.02, mid - 0.70, Z + 0.03, 0.90, 1.95, rail=False)
    k.window("a", w1, mid + 0.80, Z + 0.95, 0.78, 1.05, lit=True)
    W.gable(k, a0, a1, c0, c1, ze, zr, rows=3, teeth=False)
    # 事務所の煙突
    e, h = mid - 0.95, zr + 0.75
    k.B(0.1, 0.85, e - 0.36, e + 0.36, ze, h, "pier", name="chimney")
    k.B(0.0, 0.95, e - 0.46, e + 0.46, h, h + 0.16, "stone", name="chimneycap")
    k.cap(0.0, 0.95, e - 0.46, e + 0.46, h + 0.16)


def goods(k):
    """荷（LOAD_A・LOAD_C・LOAD_H の範囲の中）。"""
    a0, a1 = D.LOAD_A
    c0, c1 = D.LOAD_C
    k.crate(a0 + 0.80, c0 + 0.62, Z, 1.55, 1.2, 0.95)
    k.crate(a0 + 0.72, c1 - 0.60, Z, 1.35, 1.1, 0.72, 1)
    k.crate(a0 + 2.22, c1 - 0.55, Z, 1.10, 1.0, 0.90)
    for a, c in ((a0 + 2.15, c0 + 0.50), (a0 + 3.05, c0 + 0.62), (a0 + 2.65, c0 + 1.36)):
        k.barrel(a, c, Z, 0.42, 0.96)
    k.sacks(a1 - 0.80, c1 - 0.55, Z, 2, 2, 0.78, 1.0)


def build(variant):
    s = W.R.RailScene(variant)
    k = W.RailKit(s, 7)
    k.M["timber"] = W.bmat("p_timber", (0.36, 0.21, 0.10), k.P, rough=0.9, spec=0.15, noise=(1.4, 0.05))     # 腕木が影に沈まない明るさ
    s.back()
    W.platform(s, k)
    s.front(inset=0.3)
    shed(k)
    goods(k)
    W.name_board(s, k, foot=s.foot)
    W.lamp(s, k, foot=s.foot)
    return s.finish()
