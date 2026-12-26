"""トラックの荷役所（pak256_truck_stop）の Blender モデル（#846）。MIT License。

道路の奥の側に、荷台の高さ（1.0m）の積み降ろし場（c は −12.8〜−9.0m）と、小屋・木箱・標識。手前の側は低い歩道だけ（前の絵）。大きさと位置は
前の絵（draw_stops.py の truck_back）を元にした: 小屋は a −5.3〜3.2・c −12.6〜−10.1・床から 3.2m、木箱は a 4.6〜7.6・c −11.8〜−10.1。
バス停と形で見分ける（高い積み降ろし場・壁のある小屋・シャッター・木箱・四角い標識）。小屋の屋根は灰の折板で、縁の帯が会社の色（バス停と同じ作り）。
変種は parts_station.VARIANTS と、その雪の変種（`_snow`。#1026）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
from common import cyl, light_mat, mat  # noqa: E402
import parts_station  # noqa: E402
from parts_station import Scene, near_walk, player_roof, walk_snow  # noqa: E402,F401

VARIANTS = parts_station.SN.with_snow(parts_station.VARIANTS)
CELL = 256
ORIGIN_Y = 192

DZ = 1.0                        # 積み降ろし場の高さ
DC0, DC1 = -12.8, -9.0          # 積み降ろし場の c の範囲（車道の縁石の線まで）
SA0, SA1, SC0, SC1, SH = -5.3, 3.2, -12.6, -10.1, 4.2   # 小屋（a・c の範囲と屋根の上端）
WALL_TOP = 4.0                  # 壁の上端（屋根の板は 4.0〜4.2）


def icon_truck(s, crate, crate2):
    """道具の絵だけに足す、積み降ろし場に横付けしたトラック（荷台に木箱）。バス停の道具の絵と 48px で見分ける（#1218）。地図に置く絵には出ない。"""
    cab = mat("truck_cab", (0.50, 0.05, 0.02), rough=0.4, metal=0.2)
    bed = mat("truck_bed", (0.14, 0.15, 0.16), rough=0.6, metal=0.3)
    glass = mat("truck_glass", (0.10, 0.20, 0.30), rough=0.1, spec=0.6)
    tyre = mat("truck_tyre", (0.015, 0.015, 0.017), rough=0.9)
    c0, c1, zb = -8.7, -6.0, DZ + 0.1   # 車道の奥の側。荷台の上面は積み降ろし場の高さのほぼ同じ
    a0, a1 = -7.0, 2.6                  # 荷台は a0 の側、運転台は a1 の側
    s.B(a0, a1 - 2.6, c0, c1, zb - 0.35, zb, bed, name="truckbed")
    for c in (c0, c1 - 0.12):
        s.B(a0, a1 - 2.8, c, c + 0.12, zb, zb + 0.55, bed, name="truckside")
    s.B(a0, a0 + 0.12, c0, c1, zb, zb + 0.55, bed, name="trucktail")
    for k, m in enumerate((crate, crate2, crate, crate2)):
        a = a0 + 1.0 + 1.75 * k
        s.B(a - 0.75, a + 0.75, c0 + 0.25, c1 - 0.25, zb, zb + 1.5, m, bevel=0.04, name="truckload")
    s.B(a1 - 2.4, a1, c0, c1, zb - 0.35, zb + 2.1, cab, bevel=0.15, name="truckcab")
    s.B(a1 - 1.5, a1 + 0.02, c0 - 0.02, c1 + 0.02, zb + 0.9, zb + 1.8, glass, name="truckwin")
    for a in (a0 + 1.2, a0 + 2.6, a1 - 1.0):   # 道具の絵は向き 0（NS）だけ
        cyl("truckwheel", c1 - 0.15, a, 0.55, 0.55, 0.35, "x", tyre, verts=20, parent=s.P)


def build(variant):
    s = Scene(variant)
    M = s.M
    if s.layer == "f":
        near_walk(s)
        return s.P
    a0, a1 = s.walk(DC0, DC1, DZ, "hi", 0.2, "dock")
    walk_snow(s, a0, a1, DC0, DC1, DZ, 0.2, -1, 1.25)
    wall = mat("shed_wall", (0.30, 0.34, 0.38), rough=0.7, metal=0.2, noise=(2, 0.05), bump=(60, 0.1))
    door = mat("shed_door", (0.22, 0.24, 0.26), rough=0.5, metal=0.4)
    bump = mat("bumper", (0.02, 0.02, 0.022), rough=0.9)
    crate = mat("crate", (0.34, 0.20, 0.09), rough=0.8, noise=(10, 0.2))
    crate2 = mat("crate2", (0.42, 0.27, 0.13), rough=0.8, noise=(10, 0.2))
    # 荷台の高さの縁に、ゴムの当て（3m ごと）
    for k in range(-4, 4):
        a = k * 3.1 + 1.0
        if a0 + 0.6 < a < a1 - 0.6:
            s.B(a - 0.35, a + 0.35, DC1 - 0.06, DC1 + 0.0, 0.25, 0.75, bump, name="bumper")
    # 小屋: 壁・足もと・道路の側のシャッターと戸
    s.B(SA0, SA1, SC0, SC1, DZ, WALL_TOP, wall, name="shed")
    s.B(SA0 - 0.05, SA1 + 0.05, SC0 - 0.05, SC1 + 0.05, DZ, DZ + 0.3, M["steel_lt"], name="shed_base")
    s.B(SA0 + 0.8, SA0 + 5.2, SC1, SC1 + 0.08, DZ + 0.3, DZ + 3.0, door, name="shutter")
    for k in range(7):                                   # シャッターの横の筋
        z = DZ + 0.55 + k * 0.35
        s.B(SA0 + 0.8, SA0 + 5.2, SC1 + 0.08, SC1 + 0.1, z, z + 0.05, M["steel"], name="slat")
    s.B(SA0 + 6.0, SA0 + 7.1, SC1, SC1 + 0.07, DZ + 0.3, DZ + 2.3, M["steel_lt"], name="door")
    s.B(SA0 + 6.2, SA0 + 6.9, SC1 + 0.07, SC1 + 0.09, DZ + 1.0, DZ + 1.9, light_mat(M["glass"], "window"), name="door_glass")   # 事務所の戸のガラスは夜に点く（#964）
    # シャッターの枠（両脇の柱。上は屋根の縁の帯に隠れる）と、妻の小窓（#1244）。小窓は夜も灯さない（灯りの数を変えない）
    frame = mat("shed_frame", (0.52, 0.53, 0.52), rough=0.6, spec=0.3)
    for a in (SA0 + 0.8, SA0 + 5.2):
        s.B(a - 0.16, a + 0.16, SC1 - 0.02, SC1 + 0.16, DZ + 0.29, WALL_TOP - 0.21, frame, name="shutrail")
    wc, w = (SC0 + SC1) / 2, 0.6
    s.B(SA1 - 0.02, SA1 + 0.08, wc - w - 0.2, wc + w + 0.2, DZ + 1.15, DZ + 2.55, frame, name="winframe")
    s.B(SA1 + 0.02, SA1 + 0.10, wc - w, wc + w, DZ + 1.35, DZ + 2.35, mat("shed_glass", (0.07, 0.11, 0.15), rough=0.15, spec=0.5), name="winglass")
    # 屋根（灰の折板。縁の帯が会社の色）。小屋より少し大きく、c は −12.7〜−10.0
    player_roof(s, SA0 - 0.2, SA1 + 0.2, -12.7, SC1 + 0.1, WALL_TOP, SH, gutter=False)
    # 木箱（積み重ね。a 4.6〜7.6・c −11.8〜−10.1）
    for a, c, z, m in ((5.3, -11.4, 0, crate), (6.9, -11.4, 0, crate2), (5.3, -10.5, 0, crate2), (6.9, -10.5, 0, crate),
                       (5.3, -11.0, 0.8, crate), (6.9, -10.9, 0.8, crate2)):
        s.B(a - 0.7, a + 0.7, c - 0.42, c + 0.42, DZ + z, DZ + z + 0.8, m, bevel=0.02, name="crate")
        if z:
            s.cap(a - 0.7, a + 0.7, c - 0.42, c + 0.42, DZ + 1.6, 0.07)
            s.cap(a - 0.7, a + 0.7, c + 0.42, -10.08, DZ + 0.8, 0.05, 0.6)      # 下の段の、手前に出た所
    # 標識（四角い黄の板）
    sa, sc = -9.5, -10.1
    s.B(sa - 0.06, sa + 0.06, sc - 0.06, sc + 0.06, DZ, DZ + 3.0, M["steel_lt"], name="signpole")
    s.B(sa - 0.06, sa + 0.06, sc - 0.7, sc + 0.7, DZ + 2.4, DZ + 3.3, M["yellow"], name="signplate")
    s.cap(sa - 0.1, sa + 0.1, sc - 0.7, sc + 0.7, DZ + 3.3, 0.02, 0.6)
    s.B(sa - 0.075, sa + 0.075, sc - 0.5, sc + 0.5, DZ + 2.6, DZ + 3.1, M["dark"], name="signmark")
    if variant == "icon":
        icon_truck(s, crate, crate2)
    return s.P
