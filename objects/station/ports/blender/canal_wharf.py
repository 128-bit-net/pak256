"""運河の船着き場（pak256_canal_wharf）の Blender モデル（#849）。MIT License。

形・高さ・位置は#849 の前の数式の絵と同じ: 運河の両脇の板（奥の側 c 0〜0.14・手前の側 c 0.86〜1。高さ 0.5m）、
奥の側の待合の小屋（a 0.36〜0.60・c 0.015〜0.11・板の上 2.4m）、標識、係船柱 2 つ。連なりの端では端の手前で止め、端に小さな縁を上げる。
会社の色: 小屋があるので案 B（ユーザーの決定、2026-12-22）。小屋の屋根 = 色1、屋根の下の帯 = 色2。
変種は b0〜b7（後ろ）・f0〜f7（前）・icon（道具の絵の元。会社の色にしない）。向きは draw_stops.py の LAYOUT と同じ。雪の変種は `_snow` を足した名前（#1026）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from common import box, cyl, light_mat  # noqa: E402
from parts_port import SN, Snow, abox, axy, materials, plank_mat, set_player  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = SN.with_snow(tuple(f"{k}{i}" for k in "bf" for i in range(8)) + ("icon",))
LAYOUT = (("NS", False, False), ("EW", False, False), ("NS", True, False), ("EW", True, False),
          ("NS", False, True), ("EW", False, True), ("NS", True, True), ("EW", True, True))
Z = 0.5
PLANK = 0.62
GAP = 0.05
W = 26.4


def snow_bank(snow, M, a0, a1, south_end, north_end, band, kerb_up):
    """船着き場の雪。水の側の通る所は除雪し、水と反対の縁に寄せる。連なりの端の縁の上にも積もる。s = c・t = a。"""
    if not snow:
        return
    c0, c1 = band
    far = c0 < 0.5                                    # 奥の側（水と反対の縁が c の小さい側）
    w, e, end = 0.045, 0.0004, a1 + (0.0 if south_end else snow.lap)
    planks = (M["timber"], M["timber2"], M["timber3"])
    if far:
        lo, hi = c0 + e, c0 + w
        snow.swept(planks, ((c0, 1.0), (hi - 0.006, 1.0), (hi + 0.018, 0.0), (c1, 0.0)))
    else:
        lo, hi = c1 - w, c1 - e
        snow.swept(planks, ((c0, 0.0), (lo - 0.018, 0.0), (lo + 0.006, 1.0), (c1, 1.0)))
    snow.sheet(lo, hi, a0, end, Z, SN.AMOUNT["bank"] * 0.8, (not far, far, False, False), edge=0.35, sway=0.25, name="snowbank")
    k = 0.12 / W
    for on, b0, b1 in ((north_end, 0.0, a0), (south_end, a1, 1.0)):
        if on:                                        # 水の側 0.6m は空けて、縁の木を残す
            g = (c0 + k, c1 - 5 * k) if far else (c0 + 5 * k, c1 - k)
            snow.sheet(*g, b0 + k, b1 - k, Z + kerb_up, SN.AMOUNT["cap"], edge=0.25, sway=0.15, step=0.12, name="snowend")


def platform(P, M, axis, south_end, north_end, band, kerb_up, snow):
    a0 = 0.05 if north_end else 0.0
    a1 = 0.95 if south_end else 1.0
    c0, c1 = band
    snow_bank(snow, M, a0, a1, south_end, north_end, band, kerb_up)
    abox(axis, a0, a1, c0, c1, 0.0, Z - 0.12, M["pile"], P, "wharf_base")
    n = int((a1 - a0) * W / (PLANK + GAP))
    pw = (a1 - a0) / n
    for i in range(n):   # 運河を横切る向きの板
        aa = a0 + i * pw
        abox(axis, aa + GAP / W / 2, aa + pw - GAP / W / 2 + (snow.lap if i == n - 1 and not south_end else 0.0), c0, c1, Z - 0.12, Z, plank_mat(M, i), P, "wharf_plank")
    for ae in ((0.0, 0.05) if north_end else None, (0.95, 1.0) if south_end else None):
        if ae:
            abox(axis, ae[0], ae[1], c0, c1, 0.0, Z + kerb_up, M["beam"], P, "wharf_kerb")


def build(variant):
    variant, on = SN.split(variant)
    set_player(variant != "icon")
    layer = "f" if variant.startswith("f") else "b"
    axis, south_end, north_end = LAYOUT[int(variant[1]) if variant != "icon" else 0]
    P = bpy.data.objects.new("wharf", None)
    bpy.context.scene.collection.objects.link(P)
    M = materials()
    snow = Snow("e" if axis == "NS" else "s", on, P)   # s = c・t = a になる向き
    if layer == "f":
        platform(P, M, axis, south_end, north_end, (0.86, 1.0), 0.05, snow)
        return P
    platform(P, M, axis, south_end, north_end, (0.0, 0.14), 0.2, snow)
    # 待合の小屋。屋根 = 色1、屋根の下の帯 = 色2
    a0, a1, c0, c1 = 0.36, 0.60, 0.015, 0.11
    abox(axis, a0, a1, c0, c1, Z, Z + 2.1, M["wall_hut"], P, "hut_wall")
    for a in (0.42, 0.54):
        abox(axis, a, a + 0.05, c1, c1 + 0.002, Z + 0.9, Z + 1.7, light_mat(M["glass"], "window"), P, "hut_win")   # 小屋の窓は夜に点く（#964）
    abox(axis, a0 - 0.012, a1 + 0.012, c0 - 0.012, c1 + 0.012, Z + 2.1, Z + 2.4, M["roof_hut"], P, "hut_roof", player=False)
    snow.hut_roof(c0 - 0.012, c1 + 0.012, a0 - 0.012, a1 + 0.012, Z + 2.4)
    abox(axis, a0 - 0.012, a1 + 0.012, c0 - 0.012, c1 + 0.012, Z + 1.85, Z + 2.1, M["roof_hut"], P, "hut_band", player=True, top=False)
    # 標識（今の位置: a 0.14・c 0.10〜0.115）と係船柱
    x, y = axy(axis, 0.1425, 0.1075)
    box("signpole", x - 0.06, x + 0.06, y - 0.06, y + 0.06, Z, Z + 3.0, M["steel"], parent=P)
    ring, disc = light_mat(M["white"], "lamp"), light_mat(M["yellow"], "lamp")   # 丸板は停留所の標識と同じ決まりで夜に灯る（#1028）
    for ax in ("x", "y"):
        cyl("sign_" + ax, x, y, Z + 2.7, 0.55, 0.1, ax, ring, verts=26, parent=P)
        cyl("signin_" + ax, x + (0.06 if ax == "x" else 0), y + (0.06 if ax == "y" else 0), Z + 2.7, 0.4, 0.02, ax, disc, verts=26, parent=P)
    for a in (0.24, 0.76):
        x, y = axy(axis, a, 0.125)
        for k, (r, h, zc) in enumerate(((0.4, 0.14, 0.07), (0.24, 0.3, 0.29), (0.4, 0.15, 0.5))):
            cyl("boll", x, y, Z + zc * 0.9, r * 0.9, h * 0.9, "z", M["iron"], verts=16, parent=P)
    return P
