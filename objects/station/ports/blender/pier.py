"""桟橋（pak256_pier）の Blender モデル（#849）。MIT License。

形・高さ・位置は#849 の前の数式の絵と同じ: 水に面した 1 段の坂に建て、坂の上の端（s = 0）から板の斜路で下り（s = 0.55 で平らな板の高さ 2.4m）、
水の側（s 0.55〜1.0）は杭の上の平らな板。幅は t 0.22〜0.78。待合の小屋（s 0.60〜0.74、t 0.26〜0.42。板の上 2.6m）と標識は前の絵と同じ位置。
質感: 板を 1 枚ずつ（幅 0.62m）、桁と杭と筋かい、係船柱、水の側の縁の板、防舷材のタイヤ、はしご。
会社の色: 小屋があるので案 B（ユーザーの決定、2026-12-22）。小屋の屋根 = 色1、屋根の下の帯 = 色2。縁の板と係船柱は会社の色にしない。
変種は向きの番号 0〜3（水が南・東・北・西）と、道具の絵の元の icon（向き 0。会社の色にしない）。雪の変種は `_snow` を足した名前（#1026）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from common import box, cyl, light_mat  # noqa: E402
from parts_port import (SLOPE_M, SN, Snow, bollard, materials, pcbox, plank_mat, set_player, stop_sign, wbox, wslab, xy)  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = SN.with_snow(("0", "1", "2", "3", "icon"))
WATER = ("s", "e", "n", "w")
DECK = 2.4          # 平らな板の高さ（m。水面から）
RAMP_END = 0.55
T0, T1 = 0.22, 0.78
PLANK = 0.62        # 板の幅（m）。細かすぎると等倍でちらつく
GAP = 0.05


def snow_deck(snow, M, z0):
    """桟橋の雪。中央の通る所は除雪し、両脇に寄せる（斜路から平らな板まで続く）。水の側の縁の板と係船柱には載せない。"""
    if not snow:
        return

    def top(s):                                       # 板の上面
        return DECK if s >= RAMP_END else z0 + (DECK - z0) * s / RAMP_END

    w = 0.07
    snow.swept((M["timber"], M["timber2"], M["timber3"], M["cleat"]),
               ((T0, 1.0), (T0 + w - 0.01, 1.0), (T0 + w + 0.025, 0.0), (T1 - w - 0.025, 0.0), (T1 - w + 0.01, 1.0), (T1, 1.0)), along="t")
    for a, b, ends in ((T0 + 0.001, T0 + w, (False, True, False, True)), (T1 - w, T1 - 0.001, (False, True, True, False))):
        snow.sheet(0.0, 0.955, a, b, top, SN.AMOUNT["bank"], ends, edge=0.4, sway=0.45, name="snowbank")


def build(variant):
    variant, on = SN.split(variant)
    set_player(variant != "icon")
    layout = 0 if variant == "icon" else int(variant)
    water = WATER[layout]
    P = bpy.data.objects.new("pier", None)
    bpy.context.scene.collection.objects.link(P)
    M = materials()
    M["cleat"] = M["beam"]
    W = 26.4
    snow = Snow(water, on, P)
    if snow:                       # 横桟だけに雪の斑を付ける（桁・縁の板と材質を分ける）
        M["cleat"] = M["beam"].copy()
        M["cleat"].name = "cleat_snow"
    snow_deck(snow, M, SLOPE_M + 0.1)

    # 杭（水の側の板の下）と桁・筋かい
    for s in (0.62, 0.80, 0.98):
        for t in (T0 + 0.03, (T0 + T1) / 2, T1 - 0.03):
            x, y = xy(water, s, t)
            cyl("pile", x, y, (DECK - 0.4) / 2 - 0.2, 0.5, DECK - 0.4 + 0.4, "z", M["pile"], verts=14, parent=P)
    for s in (0.62, 0.80, 0.98):
        wbox(water, s - 0.012, s + 0.012, T0 + 0.01, T1 - 0.01, DECK - 0.75, DECK - 0.4, M["beam"], P, "girder")
    for t in (T0 + 0.03, T1 - 0.03):
        wbox(water, RAMP_END, 1.0, t - 0.01, t + 0.01, DECK - 0.7, DECK - 0.4, M["beam"], P, "stringer")
    # 筋かい（斜め材は細い箱で近似せず、水平の梁で水際の杭をつなぐ）
    for t in (T0 + 0.03, T1 - 0.03):
        wbox(water, 0.62, 0.98, t - 0.006, t + 0.006, DECK - 1.2, DECK - 1.0, M["beam"], P, "brace")

    # 斜路: 桁 2 本の上に、s の向きに走る板（幅 PLANK）
    z0 = SLOPE_M + 0.1
    for t in (T0 + 0.02, T1 - 0.02):
        wslab(water, 0.0, RAMP_END, t - 0.012, t + 0.012, z0 - 0.2, DECK - 0.2, 0.3, M["beam"], P, "ramp_stringer")
    n = int((T1 - T0) * W / (PLANK + GAP))
    tw = (T1 - T0) / n
    for i in range(n):
        ta = T0 + i * tw
        wslab(water, 0.0, RAMP_END, ta + GAP / W / 2, ta + tw - GAP / W / 2, z0, DECK, 0.12, plank_mat(M, i), P, "ramp_plank")
    # 斜路の滑り止めの横桟
    for k in range(1, 9):
        s = RAMP_END * k / 9
        z = z0 + (DECK - z0) * k / 9
        wslab(water, s, s + 0.008, T0, T1, z + 0.08, z + 0.08, 0.04, M["cleat"], P, "cleat")

    # 水の側の平らな板（t の向きに走る板）
    m = int((1.0 - RAMP_END) * W / (PLANK + GAP))
    sw_ = (1.0 - RAMP_END) / m
    for i in range(m):
        sa = RAMP_END + i * sw_
        wbox(water, sa + GAP / W / 2, sa + sw_ - GAP / W / 2, T0, T1, DECK - 0.12, DECK, plank_mat(M, i + 1), P, "plank")

    # 縁の板（水の側）
    wbox(water, 0.965, 1.0, T0, T1, DECK - 0.35, DECK + 0.1, M["beam"], P, "edge")
    # 防舷材（古タイヤ。水の側の縁に吊る）
    for t in (T0 + 0.10, (T0 + T1) / 2, T1 - 0.10):
        x, y = xy(water, 1.0, t)
        dx, dy = {"s": (0, 0.25), "n": (0, -0.25), "e": (0.25, 0), "w": (-0.25, 0)}[water]
        ax = "y" if dx == 0 else "x"
        cyl("tyre", x + dx, y + dy, DECK - 0.55, 0.42, 0.36, ax, M["rubber"], verts=16, parent=P)

    # はしご（水の側の縁。縦木 2 本と踏み木。等倍で線として読める太さ）
    ladder_t = T1 - 0.06 if water in ("s", "n") else T0 + 0.06
    ex, ey = {"s": (0, 0.1), "n": (0, -0.1), "e": (0.1, 0), "w": (-0.1, 0)}[water]
    lx, ly = xy(water, 1.0, ladder_t)
    along = (1, 0) if water in ("s", "n") else (0, 1)   # 縁に沿う向き
    for sg in (-0.35, 0.35):
        cx, cy = lx + ex + along[0] * sg, ly + ey + along[1] * sg
        box("ladder_rail", cx - 0.07, cx + 0.07, cy - 0.07, cy + 0.07, -0.6, DECK + 0.4, M["steel"], parent=P)
    z = -0.3
    while z < DECK - 0.2:
        cx, cy = lx + ex, ly + ey
        box("rung", cx - (0.35 if along[0] else 0.05), cx + (0.35 if along[0] else 0.05),
            cy - (0.35 if along[1] else 0.05), cy + (0.35 if along[1] else 0.05), z, z + 0.1, M["steel"], parent=P)
        z += 0.7

    # 係船柱（水の側。高さ 0.7m）。小屋があるので会社の色にしない
    for t in (T0 + 0.12, T1 - 0.14):
        bollard(water, 0.945, t, DECK, M, False, parent=P)

    # 待合の小屋（位置と大きさは前の絵と同じ）。屋根が色1・屋根の下の帯が色2
    hs0, hs1, ht0, ht1 = 0.60, 0.74, T0 + 0.04, T0 + 0.20
    hz = DECK
    wbox(water, hs0, hs1, ht0, ht1, hz, hz + 2.3, M["wall_hut"], P, "hut_wall", bevel=0.02)
    # 戸と窓（水の側の面と、岸に沿う面）
    wbox(water, hs1, hs1 + 0.002, ht0 + 0.012, ht0 + 0.045, hz, hz + 1.9, M["beam"], P, "hut_door")
    wbox(water, hs1, hs1 + 0.002, ht0 + 0.06, ht1 - 0.012, hz + 1.0, hz + 1.8, light_mat(M["glass"], "window"), P, "hut_win")   # 小屋の窓は夜に点く（#964）
    wbox(water, hs0 + 0.015, hs1 - 0.015, ht1, ht1 + 0.002, hz + 1.0, hz + 1.8, light_mat(M["glass"], "window"), P, "hut_win2")
    # 屋根（色1。上と見える面）と、屋根の下の帯（色2。切れ目の無い 0.25m。屋根の縁に沿って回す）
    roof = (hs0 - 0.012, hs1 + 0.012, ht0 - 0.012, ht1 + 0.012)
    pcbox(water, *roof, hz + 2.3, hz + 2.6, M["roof_hut"], parent=P, name="hut_roof")
    snow.hut_roof(*roof, hz + 2.6)
    pcbox(water, *roof, hz + 2.05, hz + 2.3, M["roof_hut"], sub=True, top=False, parent=P, name="hut_band")

    # 標識（黄。会社の色にしない。位置は前の絵と同じ）
    stop_sign(water, 0.9375, T1 - 0.052, DECK, M, P)
    return P
