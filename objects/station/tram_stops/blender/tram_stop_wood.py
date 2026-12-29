"""木造の路面電車の停留所（pak256_tram_stop_wood。1900〜1949 年。#1476）の Blender モデル。MIT License。

歩道・待合 2 つの範囲・標識の場所は今の停留所（tram_stop.py）と同じで、待合が、れんがの腰と板壁の小屋（スレートの切妻。正面が広く開く）。
破風と軒の縁が会社の色1（色2 は無い）。標識は緑の箱。架線の柱の列（a = −11.5）を空ける。
向き 8〜15 は、待合が手前の側（壁の無い待合。parts_old.open_shelter）。待合の反対の側には何も置かない。変種の名前は tram_stop.py と同じ。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import parts_near  # noqa: E402
import parts_old as K  # noqa: E402
import parts_station  # noqa: E402
from parts_station import RC0, RC1, WZ, Scene, far_walk  # noqa: E402

LAYOUTS = 16
VARIANTS = parts_station.SN.with_snow(tuple(f"{k}{i}" for k in "bf" for i in range(LAYOUTS)) + ("icon",))
CELL = 256
ORIGIN_Y = 192

ROOFS = parts_near.TRAM_ROOFS   # 屋根の沿う向きの範囲（今の停留所と同じ）


def near(variant):
    """手前の待合の絵: 歩道・待合 2 つ・間の標識と植え込み。"""
    s = parts_near.Near(variant)
    k = K.Kit(s.axis, s.P, 7, s.snow)
    s.low_walk(bank=0.95)
    for a0, a1 in ROOFS:
        ze = K.open_shelter(k, a0, a1, 9.75, 12.80, WZ)
        mid = (a0 + a1) / 2
        k.eave_lamp(mid, 12.72, ze - 0.24)
        s.glow(mid, 12.9, WZ, height=0.2)
    k.sign(1.0, parts_near.SIGN_C, WZ, "sgreen")
    s.planter(-2.4, -0.2)
    return s.finish()


def build(variant):
    base, snow = parts_station.SN.split(variant)
    if base != "icon" and int(base[1:]) >= 8:  # 待合が手前の向き
        v = f"{base[0]}{int(base[1:]) - 8}" + (parts_station.SN.SUFFIX if snow else "")
        return Scene(v).P if base[0] == "b" else near(v)
    s = Scene(variant)
    if s.layer == "f":
        return s.P
    k = K.Kit(s.axis, s.P, 7, s.snow)
    far_walk(s)
    ze, zr = WZ + 2.42, WZ + 3.62
    for a0, a1 in ROOFS:
        mid = (a0 + a1) / 2
        K.hut_walls(k, a0 + 0.3, a1 - 0.3, RC0 + 0.25, RC1 - 0.28, WZ, ze + 0.12, zr, (a0 + 1.35, a1 - 1.35))
        K.hut_roof(k, a0, a1, RC0, RC1, ze, zr)
        k.bench(mid, -11.5, WZ + 0.06, 1.5)
        k.eave_lamp(mid, RC1 - 0.04, ze - 0.24)
        s.glow(mid, -9.5, WZ)
    k.sign(0.1, RC1 - 0.05, WZ, "sgreen")
    return s.P
