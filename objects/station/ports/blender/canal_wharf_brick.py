"""れんがの運河の船着き場（pak256_canal_wharf_brick。1900〜1949 年。#1725）の Blender モデル。MIT License。

両脇の板・小屋の占める範囲・標識と係船柱の位置・変種・雪の寄せ方は今の船着き場（canal_wharf.py）と同じで、小屋・標識・荷が古い姿（部品は parts_old.py）。
小屋はれんがの荷役所（truck_stop_brick.py）と同じ造り。会社の色は、破風と軒の縁の帯だけ（色1）。色2 は無い。
荷は 2 通り: 連なりの途中（麻袋と木箱）と、端（積んだ木箱と樽）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "blender")]
import bpy  # noqa: E402
import canal_wharf as CW  # noqa: E402
import parts_old as K  # noqa: E402
from common import cyl, light_mat  # noqa: E402
from parts_port import SN, TILE, Snow, axy, materials  # noqa: E402

CELL, ORIGIN_Y, VARIANTS, Z = CW.CELL, CW.ORIGIN_Y, CW.VARIANTS, CW.Z


def m_(q):
    """タイルの幅を 1 とした位置 → 升の中心からの m。"""
    return (q - 0.5) * TILE


A0, A1, C0, C1 = m_(0.36), m_(0.60), m_(0.015), m_(0.11)       # 小屋の壁（今の小屋と同じ）
OUT = 0.30                                                     # 屋根の張り出し（今の屋根と同じくらい）
ZE, ZR = Z + 2.45, Z + 3.50                                    # 軒と棟
REAR = 0.32                                                    # 奥の破風の上の面の幅（約 1.5 画素）


def hut(k):
    """れんが積みの待合: 板の戸と両脇の窓、石のまぐさと敷居、角の柱形。"""
    mid, a = (C0 + C1) / 2, (A0 + A1) / 2
    zt = ZE + 0.05
    k.B(A0, A1, C0, C1, Z, zt, "brick", name="hut")
    k.B(A0 - 0.05, A1 + 0.05, C0, C1 + 0.05, Z, Z + 0.28, "plinth", name="hutbase")
    k.along([(C0, zt), (C1, zt), (mid, ZR - 0.1)], A1 - 0.2, A1, "brick", "hutgable")
    for q in (A0 + 0.20, A1 - 0.20):
        k.B(q - 0.24, q + 0.24, C1 - 0.05, C1 + 0.10, Z + 0.28, zt - 0.02, "pier", name="pier")
    k.B(a - 0.95, a + 0.95, C1, C1 + 0.34, Z, Z + 0.12, "stone", name="doorstep")
    k.plank_door("c", C1 + 0.02, a, Z + 0.12, 1.35, 1.85, rail=False)
    k.on("c", C1, a - 0.90, a + 0.90, -0.02, 0.12, Z + 1.97, Z + 2.19, "stone", "lintel")
    for s in (-1, 1):
        k.window("c", C1, a + s * 1.88, Z + 0.85, 1.10, 1.0, n=2, lit=True)
    k.window("a", A1, mid, Z + 0.85, 0.95, 1.05)
    roof(k, A0 - OUT, A1 + OUT, C0 - OUT + 0.02, C1 + OUT, ZE, ZR)


def roof(k, a0, a1, c0, c1, ze, zr):
    """スレートの切妻。形は停留所の屋根（parts_old.hut_roof）と同じで、違うのは 2 つ。
    - 奥の破風は上の端しか見えず、幅が 1 画素に足りないと斜めの所が点線になる。上の面を広げて、途切れない線にする。
    - 雪は軒の先まで同じ厚みで載せる（縁を薄くしたりスレートの先を出したりすると、軒の帯の上に暗い線が残る）。"""
    mid = (c0 + c1) / 2
    k.gable_under(a0 + 0.1, a1 - 0.1, c0 + 0.06, c1 - 0.06, ze, zr)
    tuck = 0.10 if k.snow else 0.0                             # 雪の変種は、スレートの先を軒の帯の裏へ引っ込める
    for e in (c0 + tuck, c1 - tuck):
        k.slates(a0 + 0.06, a1 - 0.10, e, ze + tuck * (zr - ze) / (mid - c0), mid, zr, pitch=0.52, col=0.95, tones=K.SLATES)
    k.barge(a1, c0, c1, ze, zr, h=0.40, paint=(False, 0.0))
    k.barge(a0 + 0.14, c0, c1, ze, zr, h=0.40, paint=(False, 0.0))
    k.along([(c1 + 0.01, ze - 0.24), (c1 + 0.01, ze + 0.16), (mid, zr + 0.16), (mid, zr - 0.24)], a0 - 0.01, a0 + REAR, "under", "rearbarge", (False, 0.0))   # 手前の斜面だけ
    k.PB(a0 + 0.02, a1 - 0.02, c1 - 0.10, c1 + 0.02, ze - 0.26, ze + 0.09, name="fascia")
    k.along([(mid - 0.17, zr + 0.02), (mid, zr + 0.22), (mid + 0.17, zr + 0.02)], a0 + REAR, a1 - 0.02, "ridge", "ridge")
    for a in (a0 + 0.07, a1 - 0.07):
        k.B(a - 0.09, a + 0.09, mid - 0.09, mid + 0.09, zr, zr + 0.40, "cream", name="finial")
    if k.snow:
        half = mid - c0
        SN.sheet(k.P, (c0 + 0.02, c1 - 0.01), (a0 + REAR - 0.02, a1 - 0.12), lambda c, a: (*k.xy(a, c), zr + 0.07 - (zr - ze) * abs(c - mid) / half), 0.18,
                 (False, False, False, False), ribs=(half / 3, mid, half / 3 * 0.26, 0.06), step=half / 14, name="snowroof")


def sign(k, a, c, z, h=2.7):
    """標識: 木の柱の鉄の灯籠。parts_old.Kit.sign の頭を約 7 割にし、小さくしても黒い塊に見えないように、枠を細くして窓の割合を広げる。窓は夜に暖色に灯る。"""
    face = light_mat(k.M["glass_hi"], "window")
    iron = K.bmat("cw_iron", (0.085, 0.092, 0.092), k.P, rough=0.5)
    k.B(a - 0.10, a + 0.10, c - 0.10, c + 0.10, z, z + h, "timber", name="signpost")
    k.B(a - 0.18, a + 0.18, c - 0.18, c + 0.18, z, z + 0.25, "timber", name="signfoot")
    w, z0, z1 = 0.29, z + h - 0.88, z + h - 0.02
    k.B(a - w, a + w, c - w, c + w, z0, z1, iron, name="signbox")
    k.B(a - w - 0.04, a + w + 0.04, c - w - 0.04, c + w + 0.04, z0 - 0.04, z0 + 0.06, iron, name="signbase")
    k.B(a - w - 0.06, a + w + 0.06, c - w - 0.06, c + w + 0.06, z1 - 0.08, z1 + 0.03, iron, name="signcap")
    k.across([(a - 0.21, z1 + 0.02), (a, z1 + 0.20), (a + 0.21, z1 + 0.02)], c - 0.21, c + 0.21, iron, "signtop")
    u, v0, v1 = 0.20, z0 + 0.12, z1 - 0.13
    k.B(a, a + w + 0.02, c - u, c + u, v0, v1, face, name="signface")
    k.B(a - u, a + u, c, c + w + 0.02, v0, v1, face, name="signface")


def cargo(k, end, icon):
    """小屋と南の係船柱の間の、陸の側の荷。水の側は通れるように空け、画面で係船柱と重ならない所に置く。"""
    if end or icon:
        k.crate(4.50, -11.85, Z, 1.5, 1.2, 1.0)
        k.crate(4.40, -11.85, Z + 1.0, 1.05, 0.9, 0.72, 1)
        if not icon:                                           # 道具の絵では枠の端で切れる
            k.barrel(5.90, -12.20, Z, 0.44, 1.05)
            k.barrel(6.90, -12.05, Z, 0.44, 1.05)
        return
    k.sacks(4.75, -12.00, Z, 3, 2, w=0.85, d=1.0)
    k.crate(6.95, -12.10, Z, 1.2, 1.0, 0.85, 1)


def build(variant):
    variant, on = SN.split(variant)
    axis, south_end, north_end = CW.LAYOUT[int(variant[1]) if variant != "icon" else 0]
    P = bpy.data.objects.new("wharf", None)
    bpy.context.scene.collection.objects.link(P)
    M = materials()
    snow = Snow("e" if axis == "NS" else "s", on, P)
    k = K.Kit(axis, P, 7, on)
    front = variant.startswith("f")
    band, kerb_up = ((0.86, 1.0), 0.05) if front else ((0.0, 0.14), 0.2)
    CW.platform(P, M, axis, south_end, north_end, band, kerb_up, snow)
    if front:
        return P
    hut(k)
    sign(k, m_(0.1425), m_(0.1075), Z)
    for q in (0.24, 0.76):                                     # 係船柱（今の船着き場と同じ形と位置）
        x, y = axy(axis, q, 0.125)
        for r, h, zc in ((0.4, 0.14, 0.07), (0.24, 0.3, 0.29), (0.4, 0.15, 0.5)):
            cyl("boll", x, y, Z + zc * 0.9, r * 0.9, h * 0.9, "z", M["iron"], verts=16, parent=P)
    cargo(k, south_end or north_end, variant == "icon")
    return P
