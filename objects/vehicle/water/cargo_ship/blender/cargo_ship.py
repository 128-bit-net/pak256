"""貨物船（pak256_cargo_ship。前の仮の絵（Pillow）を #765 で描き直す）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle・Eisenerz・grain、向きは V.DIRECTIONS）。
シートは 0 行 = 空（開いた倉）、1〜3 行 = 積んだ絵（倉の中の石炭・鉄鉱石・穀物の山。鉱石の材質は tools/blender/bulk_loads.py。dat の freightimage）。
置き方は前の仮の絵（objects/vehicle/water/draw_ships.py）と同じ: 胴の真ん中が基準点で水路の中心、喫水線が z = 0。
512 のセルの (256, 320) が原点。船は実物比例（docs/standards.md の 4 章）。
大きさ・位置は draw_ships.py の VEHICLES の pak256_cargo_ship の値: 長さ length_units(36) × 1.65 = 36.3m・幅 8m、
船首のとがり 0.2 の長さ・船尾の幅 0.92。高さは船体 1.8m・倉の縁 2.4m・石炭の山 3.3m・船尾の船楼 4.2m・煙突 6.0m。
働く船なので、旅客船（案 A）の質感（板目の甲板・枠つきの窓・低い壁のブルワーク）を使いつつ、
前の仮の絵の暗い赤茶の船体・暗い喫水線の帯・灰の屋根・暗い煙突を保つ。ブルワークは船体の色（白くしない）。
倉の縁・屋上・甲板・船体の描き込み（#1241）は detail()。高さ（運河のトンネルを通る）・煙の出る所・灯る窓は描き込みの前と同じ。
形の部品は船どうしで共有の objects/vehicle/water/blender/parts_ship.py。
"""
import math
import os
import random
import sys

from bulk_loads import bulk_mat
from common import box, mat, pivot

import vehicles as V
from road_vehicle_parts import split_variant

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Kohle", "Eisenerz", "grain")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

REAL_LENGTH_M = 36.0
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ（36.3m）
HALF = 4.0                   # width_m 8.0 の半分
BOW = 0.2 * L
HULL_Z = 1.8
HOLD = (0.16, 0.72, 0.74)                   # 倉（船首からの始め・終わりの割合、幅の割合）
HOLD_TOP = HULL_Z + 0.6                     # 倉の縁の上（前の仮の絵の倉の箱の上）
COAL_TOP = HULL_Z + 1.5                     # 石炭の山の上（前の仮の絵の石炭の箱の上）
HOUSE = (0.75, 0.94, 0.78, 1.8, 4.2)        # 船尾の船楼（操舵室）
FUNNEL = (0.88, 0.93, 0.22, 4.2, 6.0)

HULL = (86, 48, 44)
STRIPE = (40, 40, 44)
HOLD_C = (96, 74, 62)
COAL = (34, 34, 38)
ROOF = (118, 124, 132)
FUNNEL_C = (40, 40, 44)
FUNNEL_TOP = (60, 60, 64)
BOOT_Z = 0.5                 # 喫水線の帯の上の端（前の仮の絵は船体の高さの 0.28 = 0.504m）
WIN_Z = (2.75, 3.5)          # 船楼の窓


def materials():
    side = 0.74 + 0.28 * 0.707   # 前の仮の絵の、真横から見た舷側の面の明るさ
    m = {}
    m["hull"] = S.hull_paint("c_hull", S.UNDER, S.target(STRIPE, k=side), BOOT_Z, streak=0.1)   # 船体の側面は会社の色1（#822）
    S.company_hull(m["hull"], BOOT_Z)
    m["coaming"] = S.paint("c_coaming", S.target(HULL, k=side), rough=0.6, noise=(4.0, 0.06))   # 倉の縁は元の暗い色（ユーザーの決定、2026-12-22。会社の色にしない）
    m["bulwark"] = S.paint("c_bulwark", S.UNDER, rough=0.6, noise=(4.0, 0.06))   # 甲板の縁の低い壁は船体の側面の続きで会社の色1
    S.company_hull(m["bulwark"], -99.0)
    m["deck"] = S.deck_planks("c_deck", S.srgb((170, 141, 102)))
    m["hold"] = S.deck_planks("c_hold", S.target(HOLD_C, S.TOP), plank=0.4, tint=0.1, seam=0.8, rough=0.85)
    m["lining"] = S.paint("c_lining", S.target(HOLD_C, k=0.8), rough=0.85, noise=(5.0, 0.08))
    m["white"] = S.paint("c_white", (0.98, 0.96, 0.88), rough=0.5)
    m["roof"] = S.paint("c_roof", S.target(ROOF, S.TOP), rough=0.7, spec=0.2)
    m["funnel"] = S.two_tone("c_funnel", S.UNDER, S.srgb(FUNNEL_TOP), FUNNEL[4] - 0.4, rough=0.6)   # 煙突の本体は会社の色2（#822）
    S.company_funnel(m["funnel"], FUNNEL[4] - 0.4)
    m["glass"] = S.glass("c_glass", S.target((52, 68, 90)))
    m["frame"] = S.paint("c_frame", S.srgb((92, 94, 98)), rough=0.5)   # 鉄の窓枠（働く船は木の枠にしない）
    m["soot"] = S.paint("c_soot", S.srgb((26, 26, 28)), rough=0.9, spec=0.1)
    m["dark"] = S.paint("c_dark", S.srgb((46, 46, 50)), rough=0.6)
    S.deck_seams(m["deck"], pitch=1.75, width=0.24, dark=0.8, length=5.0)
    S.deck_seams(m["roof"], pitch=2.1, width=0.24, dark=0.78, length=4.6)
    hold0, hold1 = L / 2 - HOLD[1] * L, L / 2 - HOLD[0] * L
    S.cross_seams(m["hold"], [hold0 + (hold1 - hold0) * k / 4 for k in (1, 2, 3)], width=0.3, dark=0.55)   # 底の板の境 3
    S.hull_seams(m["hull"], BOOT_Z, [L / 2 - b for b in (9.0, 17.5, 26.0)], width=0.26)
    m.update(S.fittings("c"))
    m["sky"] = S.paint("c_sky", S.target((92, 128, 146), S.TOP), rough=0.3, noise=None, spec=0.3)   # 天窓のガラス
    m["mast"] = S.paint("c_mast", S.srgb((200, 200, 196), 1.1), rough=0.5)
    S.keep(m["dark"])   # 錨の穴は会社の色にしない
    m["coal"] = mat("c_coal", (0.004, 0.004, 0.005), rough=0.7, spec=0.12, noise=(14.0, 0.5), bump=(18, 0.8))
    return m


def grid(name, x0, x1, hw, zf, m, P, nx=48, ny=16):
    """倉の中の格子の面（x0 < x1、幅の半分 hw）。zf(x, y) が高さ。面は上を向く（中の点は 5m 下）"""
    verts = [(x0 + (x1 - x0) * i / nx, -hw + 2 * hw * j / ny, 0.0) for i in range(nx + 1) for j in range(ny + 1)]
    verts = [(x, y, zf(x, y)) for x, y, _ in verts]
    faces = [(i * (ny + 1) + j, i * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j) for i in range(nx) for j in range(ny)]
    return S.solid(name, verts, faces, m, P, lambda c: (c[0], c[1], c[2] - 5.0))


def coal_heap(x0, x1, hw, floor, z_top, m, P, piles=5, seed=765):
    """石炭の山: 樋で落とした piles 個の円錐の山（斜面は 20° ほど）（頂は少し丸く、裾は倉の床まで）。縁の 1 列は床の高さ（倉の縁の内に隠れる）。
    floor(x, y) は床の高さ。面は平ら（粒の陰を出す）。むらは固定の種"""
    rnd = random.Random(seed)
    span = x1 - x0
    tops = [x0 + span * (k + 0.5) / piles for k in range(piles)]
    r = span / piles * 0.8

    def z(x, y):
        z_floor = floor(x, y) + 0.02
        if min(x - x0, x1 - x, hw - abs(y)) < 1e-6:
            return z_floor
        h = 0.0
        for c in tops:
            d = math.hypot((x - c) / r, y / (hw * 1.25))
            h = max(h, (1 - min(1.0, d)) ** 1.1)
        edge = min(1.0, (x - x0) / 0.8, (x1 - x) / 0.8, (hw - abs(y)) / 0.6)
        return z_floor + 0.3 * edge + (z_top - z_floor - 0.3) * h * edge + rnd.uniform(-0.07, 0.07) * edge
    return grid("coal", x0, x1, hw, z, m, P, nx=72, ny=22)


def detail(P, m, hull, hold, house, roof_z):
    """描き込み（#1241）。場所は船首からの距離 b（m）で書く。倉の中と上には何も置かない（積み荷を隠さない）"""
    X = hull.X
    both = (-1, 1)

    def deck(b, y=0.0):
        return S.deck_at(hull, b, y)
    # 倉の縁の外の補強（片側 7）
    x0, x1, hw = hold
    for i in range(7):
        x = x0 + (x1 - x0) * (i + 0.5) / 7
        for s in both:
            y0, y1 = sorted((s * (hw - 0.05), s * (hw + 0.34)))
            box(f"rib{i}{s}", x - 0.17, x + 0.17, y0, y1, HULL_Z - 0.05, HOLD_TOP - 0.04, m["coaming"], parent=P)
    # 船楼の屋上: 天窓 1・救命艇 1・換気筒 2
    S.skylight("sky", X(29.6), 1.35, roof_z, 2.0, 1.4, 0.5, m["fit"], m["sky"], P)
    m_boat = S.two_tone("c_boat", S.srgb((236, 236, 230)), S.srgb((200, 188, 160)), roof_z + 0.25 + 0.4)
    S.lifeboat("boat", X(29.7), -1.6, roof_z + 0.25, 3.4, 1.3, 0.7, m_boat, m["fit"], P, deck_z=roof_z)
    for s in both:
        S.mushroom(f"mush{s}", X(32.8), s * 2.1, roof_z, m["vent"], m["fit"], P, r=0.44, h=0.7)
    # 船楼の扉（前の端。窓の列の外）
    hx1, hhw = house
    for s in both:
        S.door(f"door{s}", hx1 - 0.6, hhw, HULL_Z + 0.2, HULL_Z + 1.85, s, m["door"], m["glass"], P, width=0.64, pane=0.3)
    # 煙突の帯と台
    a, b, w, _, ftop = FUNNEL
    f = (X(b * L), X(a * L), w * HALF, roof_z - 0.1, ftop)
    S.funnel_ring("fband", *f, ftop - 0.95, ftop - 0.68, m["band"], P, rake=0.25, n=2.2)
    S.funnel_ring("fbase", *f, roof_z - 0.05, roof_z + 0.2, m["fit"], P, rake=0.25, n=2.2, out=0.13)
    # 前の甲板の巻き上げ機・前マスト、係船柱（船首・船尾の両舷）、錨
    S.winch("winch", X(4.5), 0.0, deck(4.5), m["iron"], m["fit"], m["rope"], P, r=0.27, width=1.3)
    # マストは船首寄り・低めに置く（正面の絵で倉の積み荷に掛からず、輪郭からも出ない）
    S.post("mast", X(2.7), 0.0, deck(2.7) - S.SINK, deck(2.7) + 1.55, 0.17, m["mast"], P)
    S.post("mast_foot", X(2.7), 0.0, deck(2.7) - S.SINK, deck(2.7) + 0.3, 0.36, m["fit"], P)
    for s in both:
        for k, b, y in (("f", 4.7, 2.1), ("a", 35.2, 2.6)):
            S.bollards(f"boll_{k}{s}", X(b), s * y, deck(b, y), m["iron"], P, r=0.16, h=0.45, gap=0.6, base=(1.1, 0.45))
    S.anchor("anchor", hull, 1.7, 1.7, m["mark"], P, h=0.75, w=1.1, t=0.22)


def build(variant):
    row, d = split_variant(variant)
    P = pivot("cargo_ship", (0.0, 0.0, 0.0), V.HEADING[d])
    m = S.even_panes(S.night(materials()), "c_pane")
    hull = S.Hull(L, HALF, BOW, deck_z=HULL_Z, sheer=(0.55, 0.25), rake=1.0, counter=0.5, stern_r=0.3)
    X = hull.X
    hull.build("hull", m["hull"], m["deck"], P)
    S.hawse("hawse", hull, 1.6, 1.75, 0.26, m["dark"], P)

    # 倉: 船体の色の縁（コーミング）と、内の暗い板の床。床は甲板より 0.12m 上（甲板の反りの上）
    a, b, w = HOLD
    x0, x1, hw = X(b * L), X(a * L), w * HALF
    S._band("coaming", S.rect_loop(x0, x1, hw), [HULL_Z - 0.05] * 4, [HOLD_TOP] * 4, 0.25, m["coaming"], P)
    S._band("lining", S.rect_loop(x0, x1, hw), [HULL_Z + 0.1] * 4, [HOLD_TOP - 0.03] * 4, 0.04, m["lining"], P, out=0.25)
    ix0, ix1, ihw = x0 + 0.29, x1 - 0.29, hw - 0.29
    # 床は甲板の反りに沿わせる（船首寄りで甲板が床の上に出ない）
    floor = lambda x, y: hull.zd(L / 2 - x) + 0.14   # noqa: E731
    grid("hold_floor", ix0 + 0.01, ix1 - 0.01, ihw - 0.01, floor, m["hold"], P, ny=4)
    if row != "empty":
        # 縁は床の高さで、倉の縁の内に収める（どの向きでも船体とずれない）
        coal_heap(ix0 + 0.02, ix1 - 0.02, ihw - 0.02, floor, COAL_TOP, m["coal"] if row == "Kohle" else bulk_mat("c", row), P)

    # 船尾の船楼と窓（前の面は操舵室の窓）
    a, b, w, _, top = HOUSE
    hx0, hx1, hhw = X(b * L), X(a * L), w * HALF
    S.deckhouse("house", hx0, hx1, hhw, HULL_Z - 0.15, top, m["white"], m["roof"], P)
    mw = {"glass": m["glass"], "frame": m["frame"], "wall": m["white"]}
    S.windows("hw", hx0, hx1, hhw, *WIN_Z, "framed", dict(mw, glass=m["window"]), P, faces="spa", pitch=1.7, width=0.9, margin=0.55)
    S.windows("hf", hx0, hx1, hhw, 2.9, 3.75, "framed", mw, P, faces="f", pitch=1.35, width=1.0, margin=0.5)
    roof_z = top + 0.12
    S.bulwark("upper", S.rect_edge(hx0 - 0.14, hx1 + 0.14, hhw + 0.14, roof_z, step=1.0), 0.6, 0.14, m["white"], P, sink=0.04)

    # 煙突（船楼の屋根の後ろ寄り）
    a, b, w, _, ftop = FUNNEL
    S.funnel("funnel", X(b * L), X(a * L), w * HALF, roof_z - 0.1, ftop, m["funnel"], P, rake=0.25, n=2.2, m_hole=m["soot"])

    detail(P, m, hull, (x0, x1, hw), (hx1, hhw), roof_z)

    # 甲板の縁の低い壁（船体の色）
    S.bulwark("bulwark", hull.edge(), 0.75, 0.18, m["bulwark"], P)

    # 夜の灯り（#963）: 前の灯は船楼の屋根の前の壁、尾灯は船尾の壁の外の面。操舵室・船橋の窓は光らせず、横と後ろの船室の窓だけを灯す（車両の運転台と同じ）
    S.lamp("head", hx1 + 0.13, roof_z + 0.27, 1, m["lamp"], m["dark"], P, rim=0.08)
    S.lamp("stern", -L / 2 + 0.01, hull.zd(L) + 0.40, -1, m["tail"], m["dark"], P)   # 船尾の灯（後ろが見える向きだけ）
    litwin.align(P)
    return P
