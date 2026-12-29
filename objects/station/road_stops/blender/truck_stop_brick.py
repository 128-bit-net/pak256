"""れんがのトラックの荷役所（pak256_truck_stop_brick。1900〜1949 年。#1476）の Blender モデル。MIT License。

積み降ろし場の範囲と高さ（c は −12.8〜−9.0m、高さ 1.0m）・小屋と荷と標識の場所は今の荷役所（truck_stop.py）と同じで、側面と小屋がれんが。
側面は升をまたいで長く続くので、小屋の壁より暗くし、色むらと、石の柱・木の当てで区切る。小屋の屋根はスレートの切妻で、破風と軒の縁が会社の色1（色2 は無い）。
標識は黄の窓のランタンで、夜も灯る（stop_sheet.sign_colors。render_truck_stop.py の SIGN_KEYS）。道具の絵にだけ、横付けした古いトラックを足す（バス停と見分ける。#1218）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import parts_old as K  # noqa: E402
import parts_station  # noqa: E402
from parts_station import T, Scene, near_walk, walk_snow  # noqa: E402

VARIANTS = parts_station.SN.with_snow(parts_station.VARIANTS)
CELL = 256
ORIGIN_Y = 192

DZ = 1.0                        # 積み降ろし場の高さ
DC0, DC1 = -12.8, -9.0          # 積み降ろし場の c の範囲（車道の縁石の線まで）


def icon_truck(k):
    """道具の絵だけに足す、積み降ろし場に横付けした 1930 年ごろのトラック（赤い運転台・ボンネット・木の荷台と荷）。"""
    red = K.bmat("o_truckred", (0.50, 0.045, 0.02), k.P, rough=0.4)
    c0, c1, zb, a0 = -8.7, -6.2, DZ + 0.1, -7.2
    k.B(a0, a0 + 5.2, c0, c1, zb - 0.30, zb, "timber", name="truckbed")
    k.B(a0, a0 + 9.0, c0 + 0.4, c1 - 0.4, zb - 0.55, zb - 0.30, "iron", name="truckframe")
    for c in (c0, c1 - 0.12):
        k.B(a0, a0 + 5.2, c, c + 0.12, zb, zb + 0.55, "bench", name="truckside")
    for i, a in enumerate((a0 + 0.95, a0 + 2.55)):
        k.crate(a, (c0 + c1) / 2, zb, 1.5, 1.9, 1.35, i)
    k.barrel(a0 + 4.0, c1 - 0.75, zb, 0.47, 1.25)
    k.barrel(a0 + 4.0, c0 + 0.75, zb, 0.47, 1.25)
    a = a0 + 5.35                                          # 運転台
    k.B(a, a + 1.7, c0 + 0.1, c1 - 0.1, zb - 0.30, zb + 1.0, red, bevel=0.06, name="truckcab")
    k.B(a + 0.1, a + 1.6, c0 + 0.2, c1 - 0.2, zb + 0.95, zb + 1.75, "glass_hi", name="truckwin")
    for e in (a + 0.07, a + 1.48):
        for c in (c0 + 0.12, c1 - 0.27):
            k.B(e, e + 0.15, c, c + 0.15, zb + 0.95, zb + 1.75, red, name="truckpost")
    k.B(a - 0.1, a + 1.85, c0 + 0.02, c1 - 0.02, zb + 1.72, zb + 1.92, red, bevel=0.06, name="truckroof")
    k.B(a + 1.65, a + 3.3, c0 + 0.55, c1 - 0.55, zb - 0.25, zb + 0.85, red, bevel=0.10, name="truckhood")
    k.B(a + 3.28, a + 3.42, c0 + 0.62, c1 - 0.62, zb - 0.20, zb + 0.78, "hoop", name="truckgrill")
    for q in (a0 + 1.3, a + 2.5):
        k.B(q - 0.75, q + 0.75, c1 - 0.45, c1 + 0.03, zb - 0.10, zb + 0.02, "iron", bevel=0.04, name="truckfender")
        k.disc(q, c1 - 0.2, 0.58, 0.58, 0.30, "c", "iron", "truckwheel")
        k.disc(q, c1 - 0.08, 0.58, 0.30, 0.12, "c", "cream", "truckhub")


def build(variant):
    s = Scene(variant)
    if s.layer == "f":
        near_walk(s)
        return s.P
    k = K.Kit(s.axis, s.P, 7, s.snow)
    a0 = -T + (1.32 if s.north else 0.0)
    a1 = T - (1.32 if s.south else 0.0)
    e1 = a1 + (0.0 if s.south else s.lap)                  # 雪の変種だけ、床の上面を隣の升へかぶせる
    k.B(a0, a1, DC0, DC1 - 0.05, 0.0, DZ - 0.16, "dockbrick", name="dock")
    k.B(a0, e1, DC0, DC1, DZ - 0.16, DZ - 0.02, s.M["kerb"], name="dockcap")
    k.B(a0, e1, DC0, DC1 - 0.45, DZ - 0.04, DZ, s.M["walk"], name="dockfloor")
    for on, q0, q1 in ((s.north, -T, a0), (s.south, a1, T)):
        if on:
            k.B(q0, q1, DC0, DC1, 0.0, DZ + 0.2, s.M["kerb"], bevel=0.02, name="dockend")
    walk_snow(s, a0, a1, DC0, DC1 - 0.45, DZ, 0.2, -1, 1.25)
    for i in range(-4, 4):                                 # 3.1m ごと: 木の当てと石の柱を交互に
        a = i * 3.1 + 1.0
        if a0 + 0.6 < a < a1 - 0.6:
            w, m = (0.34, s.M["kerb"]) if i % 2 else (0.20, "timber")
            k.B(a - w, a + w, DC1 - 0.10, DC1 - 0.01, 0.0 if i % 2 else 0.12, DZ - 0.15, m, name="dockpier" if i % 2 else "bumper")
    # 小屋
    w0, w1, d0, d1 = -5.4, 3.3, -12.5, -10.25
    zt, ze, zr = DZ + 2.75, DZ + 2.70, DZ + 3.85
    mid = (d0 + d1) / 2
    k.B(w0, w1, d0, d1, DZ, zt, "brick", name="shed")
    k.B(w0 - 0.05, w1 + 0.05, d0, d1 + 0.05, DZ, DZ + 0.3, "plinth", name="shedbase")
    k.along([(d0, zt), (d1, zt), (mid, zr - 0.1)], w1 - 0.2, w1, "brick", "shedgable")
    for a in (w0 + 0.22, -0.45, w1 - 0.22):
        k.B(a - 0.26, a + 0.26, d1 - 0.05, d1 + 0.10, DZ + 0.3, zt - 0.02, "pier", name="pier")
    k.on("c", d1, -4.75, -0.75, -0.02, 0.04, DZ, DZ + 2.3, "dark", "opening")
    k.plank_door("c", d1 + 0.02, -3.22, DZ + 0.05, 2.9, 2.15, leafs=2)
    k.on("c", d1, -4.75, -0.75, -0.02, 0.12, DZ + 2.36, DZ + 2.56, "stone", "lintel")
    k.window("c", d1, 1.35, DZ + 1.0, 1.5, 1.1, n=3, lit=True)     # 事務所の窓は夜に点く（今の荷役所の戸のガラスと同じ数）
    k.window("a", w1, mid, DZ + 1.0, 0.85, 1.1)
    K.hut_roof(k, w0 - 0.2, w1 + 0.25, -12.75, -9.95, ze, zr)
    # 荷
    k.crate(5.4, -11.7, DZ, 1.5, 1.3, 1.0)
    k.crate(5.3, -11.57, DZ + 1.0, 1.1, 1.0, 0.8, 1)
    k.crate(5.5, -10.4, DZ, 1.3, 1.0, 0.85, 1)
    for a, q in ((7.0, -11.6), (7.9, -11.3), (7.2, -10.6)):
        k.barrel(a, q, DZ)
    k.sign(-9.3, -10.1, DZ, "yellow", 2.9)
    if variant == "icon":
        icon_truck(k)
    return s.P
