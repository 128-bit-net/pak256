"""郵便船（pak256_mail_ship。#1277）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Post、向きは V.DIRECTIONS）。
実物 24m の小さく細い船（実物比例）: 長さ 15 単位 = 24.75m・幅 5.6m。胴の真ん中が基準点で水路の中心、喫水線が z = 0。
船首寄りの浅い倉・真ん中の操舵室・船尾寄りの郵便室。郵便室の壁は会社の色2 に白い封筒の印で、郵便のトラック・郵便車とそろえ、
白い客室の旅客船と、押し板のある押し船から見分ける。積んだ絵は、倉に郵便の袋が積まれ、船体が SINK だけ沈む。
"""
import math
import os
import random
import sys

from common import G, box, ico, pivot, player_zone

import vehicles as V
from road_vehicle_parts import mail_mark, split_variant

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Post")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

REAL_LENGTH_M = 24.0
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ（24.75m）
HALF = 2.8                   # width_m 5.6 の半分
BOW = 0.28 * L
HULL_Z = 1.5
HOLD = (0.20, 0.41, 0.60)                 # 倉（船首からの始め・終わりの割合、幅の割合）
HOUSE = (0.60, 0.90, 0.76, 1.5, 3.7)      # 郵便室（船首からの始め・終わりの割合、幅の割合、下、上）
BRIDGE = (0.44, 0.60, 0.68, 1.5, 5.0)     # 操舵室
FUNNEL = (0.63, 0.71, 0.30, 3.7, 6.1)
BOOT_Z = 0.5
SINK = 0.2                   # 積んだ絵で船体を沈める量


class MailHull(S.Draft, S.Hull):
    pass


def materials():
    m = {}
    m["hull"] = S.hull_paint("m_hull", S.UNDER, S.target((120, 44, 38)), BOOT_Z, streak=0.06)   # 喫水線の帯は錆止めの赤
    S.company_hull(m["hull"], BOOT_Z)
    m["bulwark"] = S.paint("m_bulwark", S.UNDER, rough=0.6, noise=(4.0, 0.06))
    S.company_hull(m["bulwark"], -99.0)
    m["deck"] = S.deck_planks("m_deck", S.srgb((170, 141, 102)))
    S.deck_seams(m["deck"], pitch=1.4, width=0.22, dark=0.8)
    m["white"] = S.paint("m_white", (0.98, 0.96, 0.88), rough=0.5)
    m["mail"] = S.paint("m_mail", S.UNDER, rough=0.5)       # 郵便室の壁は会社の色2
    player_zone(m["mail"], 4, True, shade=True, k=1.0)
    m["roof"] = S.paint("m_roof", S.target((176, 178, 172), S.TOP), rough=0.7, noise=None, spec=0.2)
    m["top"] = S.paint("m_top", S.target((112, 76, 56), S.TOP), rough=0.6, noise=None, spec=0.2)   # 操舵室の屋根（木の茶）
    m["funnel"] = S.two_tone("m_funnel", S.UNDER, S.srgb((52, 52, 56)), FUNNEL[4] - 0.5, rough=0.6)
    S.company_funnel(m["funnel"], FUNNEL[4] - 0.5)
    m["glass"] = S.glass("m_glass", S.target((52, 68, 90)))
    m["frame"] = S.paint("m_frame", S.srgb((92, 94, 98)), rough=0.5)
    m["soot"] = S.paint("m_soot", S.srgb((26, 26, 28)), rough=0.9, spec=0.1)
    m["dark"] = S.paint("m_dark", S.srgb((46, 46, 50)), rough=0.6)
    m["coaming"] = S.paint("m_coaming", S.srgb((206, 198, 176)), rough=0.6)
    m["floor"] = S.paint("m_floor", S.target((84, 66, 50), S.TOP), rough=0.85, noise=(2.0, 0.1), spec=0.15)
    m["ring"] = S.paint("m_ring", S.srgb((224, 104, 44)), rough=0.5)
    for k, c in enumerate(((206, 188, 142), (176, 154, 110), (222, 210, 176))):
        m[f"sack{k}"] = S.paint(f"m_sack{k}", S.target(c, S.TOP), rough=0.95, noise=(3.0, 0.08), spec=0.1)
    m.update(S.fittings("m"))
    S.keep(m["dark"])
    return m


def sacks(x0, x1, hw, z, m, P, seed=1277):
    """郵便の袋の山（つぶれた丸い袋を 2 段。口をひもで縛った所を暗く）"""
    rnd = random.Random(seed)
    for t, (nx, ny) in enumerate(((4, 2), (3, 1))):
        for i in range(nx):
            for j in range(ny):
                pad = 0.72 + 0.6 * t
                x = x0 + pad + (x1 - x0 - 2 * pad) * i / (nx - 1) + rnd.uniform(-0.08, 0.08)
                y = (2 * j / (ny - 1) - 1 if ny > 1 else 0.0) * (hw - 0.72) + rnd.uniform(-0.06, 0.06)
                zc = z + 0.44 + 0.66 * t
                o = ico(f"sack{t}{i}{j}")
                o.scale = (0.66, 0.78, 0.5)
                o.rotation_euler = (0.0, 0.0, rnd.uniform(-0.35, 0.35))
                o.location = G(x, y, zc)
                o.data.shade_smooth()
                o.data.materials.append(m[f"sack{(i * 2 + j + t) % 3}"])
                o.parent = P
                S.post(f"tie{t}{i}{j}", x + 0.1, y + 0.1, zc + 0.4, zc + 0.68, 0.17, m["door"], P)


def build(variant):
    row, d = split_variant(variant)
    sink = 0.0 if row == "empty" else SINK
    P = pivot("mail_ship", (0.0, 0.0, -sink), V.HEADING[d])
    m = S.even_panes(S.night(materials()), "m_pane")
    hull = MailHull(L, HALF, BOW, deck_z=HULL_Z, sheer=(0.7, 0.25), rake=1.5, counter=0.8, stern_r=1.5)
    hull.sink = sink
    X = hull.X
    hull.build("hull", m["hull"], m["deck"], P)
    S.hawse("hawse", hull, 1.7, 1.6, 0.22, m["mark"], P)
    S.bulwark("bulwark", hull.edge(), 0.55, 0.17, m["bulwark"], P)

    # 船首寄りの倉
    a, b, w = HOLD
    x0, x1, hw = X(b * L), X(a * L), w * HALF
    zh = HULL_Z + 0.75
    S._band("coaming", S.rect_loop(x0, x1, hw), [HULL_Z - 0.05] * 4, [zh] * 4, 0.2, m["coaming"], P)
    box("hold_floor", x0 + 0.18, x1 - 0.18, -hw + 0.18, hw - 0.18, HULL_Z, HULL_Z + 0.3, m["floor"], parent=P)
    if row != "empty":
        sacks(x0 + 0.2, x1 - 0.2, hw - 0.2, HULL_Z + 0.32, m, P)
    # 倉の前の柱と、荷を吊る腕
    xm = x1 + 0.75
    zm = S.deck_at(hull, L / 2 - xm)
    S.post("mast", xm, 0.0, zm - S.SINK, zm + 3.5, 0.16, m["band"], P)
    S.post("mast_foot", xm, 0.0, zm - S.SINK, zm + 0.35, 0.34, m["fit"], P)

    # 郵便室: 会社の色2 の壁に封筒の印。窓は印の前後に 1 枚ずつ
    mw = {"glass": m["glass"], "frame": m["frame"], "wall": m["white"]}
    a, b, w, z0, z1 = HOUSE
    hx0, hx1, hhw = X(b * L), X(a * L), w * HALF
    S.deckhouse("house", hx0, hx1, hhw, z0 - 0.15, z1, m["mail"], m["roof"], P)
    xc = (hx0 + hx1) / 2
    S.windows("hw", hx0, hx1, hhw, 2.35, 3.15, "framed", dict(mw, glass=m["window"]), P, faces="sp", pitch=1.75, width=0.9, margin=0.5,
              skip=[(f, xc - 0.9, xc + 0.9) for f in "sp"])
    for s in (-1, 1):
        mail_mark(P, "m", f"s{s}", s, hhw, xc, 0.8, 1.95, 3.3)
    S._wall_box("adoor", "y", -0.42, 0.42, hx0, -1, -0.01, 0.05, z0 + 0.1, z0 + 1.85, m["door"], P)
    roof_z = z1 + 0.12
    S.skylight("sky", X(20.0), 0.0, roof_z, 1.7, 1.1, 0.45, m["fit"], m["glass"], P)
    S.mushroom("vent", X(18.4), 1.15, roof_z, m["vent"], m["fit"], P, r=0.4, h=0.65)
    S.mushroom("vent2", X(18.4), -1.15, roof_z, m["vent"], m["fit"], P, r=0.4, h=0.65)

    # 操舵室
    a, b, w, z0, z1 = BRIDGE
    bx0, bx1, bhw = X(b * L), X(a * L), w * HALF
    S.deckhouse("bridge", bx0 + 0.02, bx1, bhw, z0 - 0.15, z1, m["white"], m["top"], P, eave=0.22)
    S.windows("bw", bx0, bx1, bhw, 3.75, 4.6, "band", mw, P, faces="spf", pitch=1.2, margin=0.3, mullion=0.18)
    for s in (-1, 1):
        S.door(f"door{s}", bx0 + 0.75, bhw, z0 + 0.1, z0 + 1.8, s, m["door"], m["glass"], P, width=0.7, pane=0.3)
        S.life_ring(f"ring{s}", bx1 - 1.0, s * (bhw + 0.03), 2.75, "y", m["ring"], P, r=0.32, tube=0.1)
    top = z1 + 0.12

    # 煙突（郵便室の屋根の前寄り）
    a, b, w, _, z1 = FUNNEL
    f = (X(b * L), X(a * L), w * HALF, roof_z - 0.1, z1)
    S.funnel("funnel", *f, m["funnel"], P, rake=0.3, n=2.2, m_hole=m["soot"])
    S.funnel_ring("fband", *f, z1 - 1.0, z1 - 0.72, m["band"], P, rake=0.3, n=2.2)
    S.funnel_ring("fbase", *f, roof_z - 0.05, roof_z + 0.2, m["fit"], P, rake=0.3, n=2.2, out=0.12)

    # 船首と船尾の甲板
    S.winch("winch", X(3.2), 0.0, S.deck_at(hull, 3.2), m["iron"], m["fit"], m["rope"], P, r=0.26, width=1.1)
    for s in (-1, 1):
        S.bollards(f"ba{s}", X(23.4), s * 1.45, S.deck_at(hull, 23.4, 1.45), m["iron"], P, r=0.16, h=0.45, gap=0.6, base=(1.0, 0.45))

    # 夜の灯り: 前の灯は操舵室の屋根の前の低い箱、尾灯は船尾の壁の外の面。操舵室の窓は光らせない
    box("lampbox", bx1 - 0.35, bx1 + 0.1, -0.4, 0.4, top - 0.04, top + 0.5, m["white"], parent=P)
    S.lamp("head", bx1 + 0.1, top + 0.23, 1, m["lamp"], m["dark"], P, h=0.36, rim=0.08)
    S.lamp("stern", -L / 2 + 0.01, hull.zd(L) + 0.28, -1, m["tail"], m["dark"], P)
    litwin.align(P)
    return P
