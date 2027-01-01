"""草の発着場の格納庫（pak256_airfield_hangar）のモデル: 小型の飛行船（胴の直径 9m・全高 13m）が出入りする、木の骨に布を張った小屋（#1716）。MIT License。
切妻の骨・骨の間でたるむ布と縫い目・外の斜めの控え・左右へ絞った幕の口。屋根の垂木と中ほどの横木は布の下にあり、布の盛り上がりとして描く（濃い木の桟で区切ると、ガラスの温室に見える）。
飛行船（46m）は 1 升に収まらない。口の大きさだけを合わせてある。会社の色（色1）は、妻の角の小旗だけ。夜の灯りは、右の壁と奥の妻の小さい窓だけ。
後ろの絵 = 床（口が手前の向きは、口の中に見える奥の壁・左の壁の内側も）、前の絵 = ほかの全部（air_depot.py と同じ 2 層）。
敷地の地面（踏み跡）と影は、render_airport.py が後ろの絵に足す（../grass_field.py・tools/blender/shadow.py）。
"""
import math

from parts_airfield import barrel, beam, begin, billow, pad, pennant
from parts_airport import FOOT, PLACE_OPEN, extrude_xz, rect, snow_sheet

CELL, ORIGIN_Y = 256, 192
VARIANTS = tuple(f"{k}{i}" for k in "bfs" for i in range(4)) + tuple(f"f{i}w" for i in range(4)) + ("ref", "icon")
YB, YF = -12.0, 11.2                # 奥・前
W, ZE, ZR = 9.6, 10.4, 16.2         # 壁の外・軒・棟
K = (ZR - ZE) / W                   # 屋根の勾配
EAVE = 0.55                         # 軒の出
MW = 6.9                            # 口の半幅
MOUTH = ((-MW, 0), (-MW, 9.7), (-1.1, 13.7), (1.1, 13.7), (MW, 9.7), (MW, 0))
BAYS = 6
CLOTH = ("canvas", "canvas3", "canvas2")
SKIRT = 1.5                         # 腰板の高さ


def roof_z(x):
    return ZR - K * abs(x)


def roof_dip(u, v):
    """屋根の布の、骨の面からのふくらみ（m。負がたるみ）。u は骨の並ぶ向き、v は軒 0 → 棟 1。
    骨の間でたるみ、垂木（両端は妻の縁の木）と中ほどの横木の上では、布が細く盛り上がる。"""
    t = u * BAYS % 1.0
    bay = math.floor(u * BAYS - 1e-9)
    near = min(t, 1 - t) * (YF - YB) / BAYS                 # いちばん近い垂木までの距離（m）
    rib = math.exp(-(near / 0.20) ** 2)
    beam_ = math.exp(-((v - 0.5) * 11.9 / 0.24) ** 2)
    sag = math.sin(math.pi * t) ** 0.9 * max(0.0, math.sin(math.pi * v)) ** 0.4
    crease = 0.07 * math.sin(11 * t + 9 * v * (1 if bay % 2 else -1)) * math.sin(math.pi * t) * math.sin(math.pi * v)
    return -0.80 * sag * (1 - 0.16 * beam_) - crease + 0.12 * rib + 0.05 * beam_ * (1 - rib)


def window(sc, side, p, a, z0):
    """小さい窓（夜は暖色に灯る）。side = "+x" か "-y"。"""
    def slab(half, lo, hi, out, m, name):
        if side == "+x":
            sc.B(p - 0.3, p + out, a - half, a + half, lo, hi, m, name=name)
        else:
            sc.B(a - half, a + half, p - out, p + 0.3, lo, hi, m, name=name)
    slab(0.80, z0, z0 + 1.65, 0.12, "timber", "winframe")
    slab(0.60, z0 + 0.2, z0 + 1.45, 0.18, sc.lit("glass_hi", "window"), "window")


def interior(sc, y0, y1, ys):
    """口の中に見える、奥の壁・左の壁の柱と、中の道具。"""
    B = sc.B
    for y in ys[1:-1]:
        beam(sc, (-W + 0.4, y, 0), (-W + 0.4, y, ZE - 0.3), 0.38, "timber", "inpost")
    for x in (-4.8, 0, 4.8):
        beam(sc, (x, y0 + 0.4, 0), (x, y0 + 0.4, roof_z(x) - 1.0), 0.38, "timber", "inpost")
    for x, y in ((-7.9, 4.6), (-7.9, 3.4), (-7.2, 4.0)):
        barrel(sc, x, y)
    B(-8.6, -6.9, -2.0, 1.2, 0.8, 1.0, "timber_lt", name="bench")
    for y in (-1.8, 1.0):
        B(-8.5, -7.0, y - 0.1, y + 0.1, 0, 0.8, "timber", name="benchleg")
    for s in (-1, 1):                      # ゴンドラを載せる木の架台
        beam(sc, (s * 1.6, -7.5, 0.35), (s * 1.6, 6.5, 0.35), 0.36, "timber_lt", "skid")
    for y in (-7, -4, -1, 2, 5):
        beam(sc, (-1.9, y, 0.2), (1.9, y, 0.2), 0.32, "timber", "sleeper")


def right_wall(sc, y0, y1, ys):
    """右の壁: 柱の間でたるむ布・腰板・1 本おきの斜めの控え・戸・窓。"""
    B = sc.B
    billow(sc, "wallright", lambda u, v: ((W + 0.02, y0 + (y1 - y0) * u, SKIRT - 0.1 + (ZE - SKIRT + 0.1) * v), (1, 0, 0)), BAYS, -0.70, CLOTH)
    B(W - 0.35, W + 0.10, y0, y1, FOOT, SKIRT, "planks", name="skirt")
    B(W - 0.35, W + 0.18, y0 - 0.05, y1 + 0.05, SKIRT, SKIRT + 0.2, "timber", name="skirtcap")
    for i, y in enumerate(ys):
        beam(sc, (W + 0.08, y, FOOT), (W + 0.08, y, ZE), 0.34, "timber", "post")
        if i % 2 == 0:
            beam(sc, (W + 2.55, y, FOOT), (W + 0.1, y, 7.3), 0.32, "timber_lt", "rake")
            B(W + 2.2, W + 2.95, y - 0.35, y + 0.35, FOOT, 0.25, "conc", name="rakefoot")
    y = ys[2] + 1.55                       # 控えと柱に隠れない所
    B(W - 0.3, W + 0.22, y - 1.0, y + 1.0, FOOT, 2.8, "timber", name="doorframe")
    B(W - 0.3, W + 0.28, y - 0.76, y + 0.76, FOOT, 2.55, "timber_lt", name="door")
    window(sc, "+x", W + 0.06, ys[4] + 1.5, 2.6)


def roof(sc, y0, y1):
    """屋根: 骨の間でたるむ 1 枚の布。木が見えるのは棟木・妻の縁・軒先の細い線だけ。"""
    ya, yb = y0 - 0.35, y1 + 0.40
    for s in (-1, 1):
        billow(sc, "roof", lambda u, v: ((s * (W + EAVE) * (1 - v), ya + (yb - ya) * u, roof_z((W + EAVE) * (1 - v)) + 0.05), (s * K, 0, 1)),
               BAYS, 0, ("canvas",), nu=36, nv=72, dip=roof_dip)
        for y in (ya, yb):                 # 妻の縁
            beam(sc, (s * (W + EAVE), y, roof_z(W + EAVE) + 0.10), (0, y, ZR + 0.10), 0.28, "timber", "rafter")
        beam(sc, (s * (W + EAVE), y0 - 0.4, roof_z(W + EAVE)), (s * (W + EAVE), y1 + 0.45, roof_z(W + EAVE)), 0.18, "timber", "eave")
    beam(sc, (0, y0 - 0.45, ZR + 0.2), (0, y1 + 0.5, ZR + 0.2), 0.42, "timber", "ridge")
    # 雪: 棟をまたいで屋根の上の方に載る（裾は滑り落ちて布が出る）。布のたるみに沿わせ、裾で宙に浮かせない
    x1 = 7.9

    def snow_z(x, y):
        top = math.exp(-(x / 0.9) ** 2)    # 棟の近く: たるみに沿わせず厚くして、棟木を切れ目なく覆う
        return roof_z(x) + 0.13 + 0.8 * roof_dip((y - ya) / (yb - ya), 1 - abs(x) / (W + EAVE)) * (1 - top) + 0.50 * top
    snow_sheet(sc, "sn_roof", 2 * x1, yb - ya - 0.2, lambda u, v, h: (u - x1, ya + 0.1 + v, snow_z(u - x1, ya + 0.1 + v) + h), 0.42, edge=0.9, wave=1.1, dip=0.75, k=0.8)


def front_gable(sc, y1):
    """口のある妻。"""
    extrude_xz(sc, "gable", list(MOUTH) + [(W, 0), (W, ZE), (0, ZR), (-W, ZE), (-W, 0)], y1 - 0.15, y1 + 0.05, "canvas3")
    yf = y1 + 0.18
    for p, q in zip(MOUTH, MOUTH[1:]):
        beam(sc, (p[0], yf, p[1]), (q[0], yf, q[1]), 0.42, "timber", "mouth")
    for s in (-1, 1):
        billow(sc, "flank", lambda u, v: ((s * (MW + (W - MW) * u), y1 + 0.06, FOOT + (roof_z(MW + (W - MW) * u) - FOOT) * v), (0, 1, 0)), 1, 0.30, ("canvas",), seams=1)
        beam(sc, (s * W, yf, FOOT), (s * W, yf, ZE), 0.40, "timber", "corner")
        beam(sc, (s * (W + EAVE), yf + 0.1, roof_z(W + EAVE) - 0.1), (0, yf + 0.1, ZR - 0.05), 0.24, "timber_lt", "barge", 0.50)
        a, b = sorted((s * MW, s * (W + 0.05)))
        sc.B(a, b, y1, y1 + 0.36, FOOT, SKIRT, "planks", name="skirt")
        if sc.near:                        # 左右へ絞った幕
            curtain(sc, s, y1)
    beam(sc, (0, yf, 13.7), (0, yf, ZR), 0.28, "timber", "kingpost")


def curtain(sc, s, y1):
    """口の横の柱へ寄せた、厚いひだの幕。真ん中を綱で絞る。"""
    def at(u, v):
        w = 1.05 + 1.35 * max(0.0, (v - 0.38) / 0.62) ** 1.5 + 0.35 * max(0.0, (0.38 - v) / 0.38)
        return (s * (6.75 - w * u), y1 - 0.25, min(0.15 + 10.1 * v, 9.55 + 0.69 * (w * u))), (0, 1, 0)
    billow(sc, "curtain", at, 4, 0.45, ("canvas", "canvas2"), seams=0, nu=8)
    a, b = sorted((s * 5.6, s * 6.8))
    sc.B(a, b, y1 - 0.2, y1 + 0.3, 3.85, 4.15, "timber_lt", name="tieback")


def back_gable(sc, y0):
    """奥の妻の外側（向き 2・3 で手前に見える）: 柱の間でふくらむ布・腰板・戸と窓・小旗。"""
    B = sc.B
    p, n = y0 - 0.05, 4
    x = lambda u: -W + 2 * W * u
    billow(sc, "backcloth", lambda u, v: ((x(u), p, SKIRT - 0.1 + (roof_z(x(u)) - SKIRT + 0.1) * v), (0, 1, 0)), n, -0.45, CLOTH, seams=2, nu=30)
    q = p - 0.40
    B(-W, W, q - 0.02, p + 0.3, FOOT, SKIRT, "planks", name="skirt")
    B(-W - 0.05, W + 0.05, q - 0.10, p + 0.3, SKIRT, SKIRT + 0.2, "timber", name="skirtcap")
    for i in range(n + 1):
        beam(sc, (x(i / n), q + 0.1, FOOT), (x(i / n), q + 0.1, roof_z(x(i / n)) - 0.1), 0.36, "timber", "post")
    for s in (-1, 1):
        beam(sc, (s * (W + EAVE), q - 0.1, roof_z(W + EAVE) - 0.1), (0, q - 0.1, ZR - 0.05), 0.24, "timber_lt", "barge", 0.50)
        pennant(sc, s * (W + 0.1), q - 0.1, ZE - 1.2, ZE + 3.3)
    B(1.4, 3.6, q - 0.14, q + 0.3, FOOT, 2.85, "timber", name="doorframe")
    B(1.68, 3.32, q - 0.20, q + 0.3, FOOT, 2.58, "timber_lt", name="door")
    window(sc, "-y", q, -2.4, 2.6)


def build(variant):
    sc = begin(variant, PLACE_OPEN)
    if sc is None:
        return None
    y0, y1 = YB, YF - 0.3
    ys = [y0 + (y1 - y0) * i / BAYS for i in range(BAYS + 1)]
    # ---- 後ろの絵: 土の床と、口の中 ----
    if sc.layer != "s":                    # 影の元には置かない（床の板の影が、口の敷居に暗い線で出る）
        rect(sc, -W + 0.2, W - 0.2, y0 + 0.1, YF, 0.03, "earth", "floor")
    if sc.icon:
        pad(sc, -11.5, 13.2, -13.0, 13.2, (-MW, MW, YF, 13.2))
    if not sc.near:
        sc.side("f")
    d = 1.1                                # 屋根と壁の布がたるむ分だけ内側に置く
    extrude_xz(sc, "backwall", [(W - d, 0), (W - d, ZE - 0.7), (0, ZR - 1.1), (-W + d, ZE - 0.7), (-W + d, 0)], y0 + 0.05, y0 + 0.25, "canvas2")
    sc.B(-W, -W + 0.2, y0, y1, 0, ZE - 0.9, "canvas2", name="wallleft")
    if sc.near:
        interior(sc, y0, y1, ys)
    sc.lights([(-4, -7), (4, -7), (0, 1)], 2.5, 9.0, 9.0)
    # ---- 前の絵 ----
    sc.side("f")
    right_wall(sc, y0, y1, ys)
    roof(sc, y0, y1)
    front_gable(sc, y1)
    if sc.near:
        for s in (-1, 1):
            pennant(sc, s * (W + 0.1), y1 + 0.3, ZE - 1.2, ZE + 3.3)
    else:
        back_gable(sc, y0)
    return sc.finish()
