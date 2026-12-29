"""木造のバス停（pak256_bus_stop_wood。1900〜1949 年。#1476）の Blender モデル。MIT License。

歩道・縁石の線・屋根の占める範囲（c は −12.7〜−9.7m、沿う向きに ±5.3m）・標識と時刻表の場所は今のバス停（bus_stop.py）と同じで、待合が
れんがの腰と板壁の小屋（スレートの切妻。入口の上に小さい妻）。破風と軒の縁が会社の色1（色2 は無い）。標識の赤は会社の色にしない。
向き 8〜15 は、待合が手前の側（木の柱と屋根だけの、壁の無い待合。parts_old.open_shelter）。変種の名前は bus_stop.py と同じ。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import parts_near  # noqa: E402
import parts_old as K  # noqa: E402
import parts_station  # noqa: E402
from parts_station import RC0, RC1, WZ, Scene, far_walk, near_walk  # noqa: E402

LAYOUTS = 16
VARIANTS = parts_station.SN.with_snow(tuple(f"{k}{i}" for k in "bf" for i in range(LAYOUTS)) + ("icon",))
CELL = 256
ORIGIN_Y = 192

RA = 5.3                       # 屋根の沿う向きの半長


def near(variant):
    """手前の待合の絵: 歩道・待合・標識・時刻表・植え込み。標識は奥の待合の標識と点対称の側。"""
    s = parts_near.Near(variant)
    k = K.Kit(s.axis, s.P, 7, s.snow)
    s.low_walk(bank=0.95)
    ze = K.open_shelter(k, -RA, RA, 9.75, 12.80, WZ)
    for a in (-3.0, 3.0):      # カメラの側の軒の下の灯。光は床の高さの面だけに掛ける（parts_near.bus_near と同じ）
        k.eave_lamp(a, 12.72, ze - 0.24)
    s.glow(0.0, 12.9, WZ, height=0.2)
    k.sign(8.7, parts_near.SIGN_C, WZ, "red")
    K.timetable(k, 6.7, 11.1, 12.3, WZ, "red")
    s.planter(-10.2, -6.6)
    return s.finish()


def build(variant):
    base, snow = parts_station.SN.split(variant)
    if base != "icon" and int(base[1:]) >= 8:  # 待合が手前の向き
        v = f"{base[0]}{int(base[1:]) - 8}" + (parts_station.SN.SUFFIX if snow else "")
        return parts_near.far_walk_only(v) if base[0] == "b" else near(v)
    s = Scene(variant)
    if s.layer == "f":
        near_walk(s)
        return s.P
    k = K.Kit(s.axis, s.P, 7, s.snow)
    far_walk(s)
    ze, zr = WZ + 2.42, WZ + 3.62
    K.hut_walls(k, -RA + 0.3, RA - 0.3, RC0 + 0.25, RC1 - 0.28, WZ, ze + 0.12, zr, (-1.75, 1.75))
    K.hut_roof(k, -RA, RA, RC0, RC1, ze, zr, porch=(0.0, 2.15, zr - 0.06))
    k.bench(0.0, -11.7, WZ + 0.06, 1.45)
    for a in (-2.12, 2.12):
        k.eave_lamp(a, RC1 - 0.04, ze - 0.24)
    s.glow(0.0, -9.5, WZ)
    k.sign(-RA - 3.4, RC1 - 0.05, WZ, "red")
    K.timetable(k, -RA - 1.5, -10.95, -9.75, WZ, "red")
    return s.P
