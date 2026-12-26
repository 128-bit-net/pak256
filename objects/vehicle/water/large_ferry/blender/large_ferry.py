"""大型フェリー（pak256_large_ferry。前の仮の絵（Pillow）を #765 で描き直す）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS）。
置き方は前の仮の絵（objects/vehicle/water/draw_ships.py）と同じ: 胴の真ん中が基準点で水路の中心、喫水線が z = 0。
大型船は実物の 0.47 倍（site/spec/ship.md）。寸法は draw_ships.py の VEHICLES の pak256_large_ferry の値（すでに描く値）:
長さ length_units(224.5 × 0.47) × 1.65 = 105.6m・幅 12.7m、船首のとがり 0.152 の長さ。高さは船体 5.0m・1 段目 7.8m・2 段目 10.4m・
船橋 12.4m・上の小屋 11.6m・マスト 17.0m・煙突 15.0m（頭 15.8m）。
768 のセルの (384, 448) が原点（256 のセルの基準点 (128, 192) を真ん中に置いた位置。draw_ships.pad_of）。
旅客船（案 A）の作りと質感: 窓は 1 枚ずつ・木の色の枠、甲板の縁は低い白い壁（ブルワーク）。
縮めた船なので、窓・壁は太く大きくして、窓の間隔を広げる（縮めても縞や点線にならない。窓は 1.0m × 1.5m、2.6m ごと）。
屋上・甲板・船体の描き込み（#1241）は detail()。輪郭・煙の出る所・灯る窓は描き込みの前と同じ。プールは置かない（大型客船との見分け）。
形の部品は船どうしで共有の objects/vehicle/water/blender/parts_ship.py。
"""
import os
import sys

from common import box, pivot

import vehicles as V
from road_vehicle_parts import vivid

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 768
ORIGIN_Y = 448
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")

L = V.length_units(224.5 * 0.47) * V.M_PER_UNIT   # 描く長さ（105.6m）
HALF = 12.7 / 2
BOW = 0.152 * L
HULL_Z = 5.0
# draw_ships の house（船首からの始め・終わりの割合、幅の割合、下、上）
TIER1 = (0.123, 0.947, 0.94, 5.0, 7.8)
TIER2 = (0.161, 0.795, 0.86, 7.8, 10.4)
BRIDGE = (0.180, 0.265, 0.96, 10.4, 12.4)
TOP = (0.379, 0.587, 0.60, 10.4, 11.6)
MAST = (0.270, 0.277, 0.06, 10.4, 17.0)
HEAD = (0.653, 0.710, 0.36, 15.0, 15.8)      # 煙突の頭
FUNNEL = (0.644, 0.720, 0.40, 10.4, 15.0)

HULL = (28, 76, 84)
STRIPE = (224, 140, 40)
DECK = (150, 154, 150)
ROOF_PAINT = (199, 198.5, 197)
BRIDGE_ROOF = (90, 110, 130)
ORANGE = (224, 140, 40)
DARK = (40, 42, 46)
MAST_C = (200, 200, 196)
BOOT_Z = 1.4                 # 喫水線の帯の上の端（前の仮の絵は船体の高さの 0.28）
WIN = dict(pitch=2.6, width=1.5, margin=1.0, frame=0.16)   # 客室の窓（縮めても点線にならない大きさ）


CAMBER = 0.15                # 船体の甲板の真ん中のふくらみ
RAKE = 0.6                   # 煙突の傾き
BOATS = (43.5, 49.0, 54.5, 60.0)   # 救命艇の真ん中（船首からの距離）
# 描くと空の映り込みで淡く・灰に寄るので、船体と船橋の屋根の色は先に濃く・彩度を上げる（今の絵の画素と比べて決めた）
HULL_SAT, HULL_K = 0.25, 1.0


def materials():
    side = 0.74 + 0.28 * 0.707
    m = {}
    m["hull"] = S.hull_paint("lf_hull", S.UNDER, S.target(STRIPE, k=side), BOOT_Z, plate=0.05, spec=0.15)   # 船体の側面は会社の色1（#822）
    S.company_hull(m["hull"], BOOT_Z)
    m["deck"] = S.paint("lf_deck", S.target(DECK, S.TOP), rough=0.8, noise=(1.5, 0.05), spec=0.2)   # 車の甲板の塗装（灰）
    m["white"] = S.paint("lf_white", (0.98, 0.96, 0.88), rough=0.5)
    # 屋上の白は R・G・B をそろえ、ゲームの色の段の真ん中に置く（前の値は段の境で、薄い赤紫と緑のまだらになった。#1241）
    m["roof"] = S.paint("lf_roof", S.target(ROOF_PAINT, S.TOP), rough=0.7, noise=None, spec=0.2)
    m["bridge_roof"] = S.paint("lf_broof", S.target(vivid(BRIDGE_ROOF, 0.25), S.TOP), rough=0.6, spec=0.2)
    m["funnel"] = S.two_tone("lf_funnel", S.UNDER, S.srgb(DARK), FUNNEL[4] - 0.5)   # 煙突の本体は会社の色2（#822）
    S.company_funnel(m["funnel"], FUNNEL[4] - 0.5)
    m["head"] = S.paint("lf_head", S.srgb(DARK), rough=0.6)
    m["mast"] = S.paint("lf_mast", S.srgb(MAST_C, 1.1), rough=0.5)
    m["glass"] = S.glass("lf_glass", S.target((52, 68, 90)))
    m["frame"] = S.paint("lf_frame", S.srgb((128, 98, 70)), rough=0.4)
    m["soot"] = S.paint("lf_soot", S.srgb((26, 26, 28)), rough=0.9, spec=0.1)
    m["dark"] = S.paint("lf_dark", S.srgb((46, 46, 50)), rough=0.6)
    S.deck_seams(m["deck"], pitch=2.1, width=0.26, dark=0.8, length=6.0)
    S.deck_seams(m["roof"], pitch=2.6, width=0.26, dark=0.82, length=7.0)
    S.hull_seams(m["hull"], BOOT_Z, [L / 2 - 20.5 - 9.0 * i for i in range(9)])   # 船首のとがる所には入れない（正面で点に割れる）
    m.update(S.fittings("lf", vent=(180, 180, 176)))
    m["hatch"] = S.paint("lf_hatch", S.srgb((70, 84, 74)), rough=0.7)
    m["sky"] = S.paint("lf_sky", S.target((92, 128, 146), S.TOP), rough=0.3, noise=None, spec=0.3)   # 天窓のガラス
    m["leaf"] = S.paint("lf_leaf", S.srgb((206, 206, 202)), rough=0.6, spec=0.2)                      # 船尾の車の扉
    S.keep(m["dark"])   # 灯の囲いなどの暗い物は会社の色にしない（錨・錨の穴は m["mark"] で会社の色の暗い段）
    return m


def tier(name, X, spec, m, mw, P, win_z, faces="spfa", roof=None, eave=0.18, **win):
    """1 段の客室（箱・屋根・窓）。spec は draw_ships の house の (始め, 終わり, 幅の割合, 下, 上)。(x0, x1, 幅の半分, 屋根の上) を返す"""
    a, b, w, z0, z1 = spec
    x0, x1, hw = X(b * L), X(a * L), w * HALF
    S.deckhouse(name, x0, x1, hw, z0 - 0.1, z1, m["white"], roof or m["roof"], P, eave=eave, roof_t=0.14)
    if win_z:
        S.windows(f"{name}w", x0, x1, hw, *win_z, "framed", mw, P, faces=faces, **dict(WIN, **win))
    return x0, x1, hw, z1 + 0.14


def detail(P, m, hull, t1, t2, top):
    """描き込み（#1241）。場所は船首からの距離 b（m）で書く。灯る窓の前には、窓を隠す高さの物を置かない"""
    X = hull.X
    roof1, roof2, roof3 = t1[3], t2[3], top[3]
    both = (-1, 1)

    # 上の小屋の屋上: 天窓 4 と空調 4
    for i, b in enumerate((43.2, 48.4, 53.6, 58.8)):
        S.skylight(f"sky{i}", X(b), 0.0, roof3, 2.6, 1.9, 0.62, m["vent"], m["sky"], P)
    for i, b in enumerate((45.8, 56.2)):
        for s in both:
            S.aircon(f"ac{i}{s}", X(b), s * 2.45, roof3, 1.9, 1.7, 0.75, m["vent"], m["iron"], P)

    # 2 段目の屋上: 船橋の後ろに階段室と換気箱、煙突の前後に換気筒と換気箱
    S.roof_house("house", X(36.2), X(33.0), 1.35, roof2, 1.25, m["white"], m["bridge_roof"], m["glass"], P)
    S.vent_box("vent_c", X(80.0), 0.0, roof2, 1.7, 2.4, 0.8, m["vent"], m["iron"], P)
    for s in both:
        S.vent_box(f"vent_f{s}", X(34.6), s * 3.4, roof2, 1.6, 1.6, 0.75, m["vent"], m["iron"], P)
        for i, (b, y, z) in enumerate(((15.0, 3.8, roof1), (65.0, 3.6, roof2), (80.0, 3.6, roof2))):
            S.mushroom(f"mush{i}{s}", X(b), s * y, z, m["fit"], m["iron"], P)

    # 煙突の帯・台・頭の口の中の排気管
    a, b, w, z0, z1 = FUNNEL
    f = (X(b * L), X(a * L), w * HALF, roof2 - 0.1, z1)
    S.funnel_ring("fband", *f, z1 - 1.3, z1 - 0.9, m["band"], P, rake=RAKE, n=3.2)
    S.funnel_ring("fbase", *f, roof2 - 0.05, roof2 + 0.32, m["fit"], P, rake=RAKE, n=3.2, out=0.2)
    a, b, w, z0, z1 = HEAD
    S.funnel_pipes("fpipe", X(b * L) - RAKE, X(a * L) - RAKE, z1, m["fit"], m["soot"], P, rake=0.15, r=0.6, gap=2.2, depth=0.4)

    # 扉（片側 3。2 段目の両端と 1 段目の後ろの端で、窓の列の外）
    for k, x, hw, z0, w in (("d1a", t1[0] + 0.5, t1[2], TIER1[3], 0.6), ("d2a", t2[0] + 0.7, t2[2], TIER2[3], 0.72), ("d2f", t2[1] - 0.7, t2[2], TIER2[3], 0.72)):
        for s in both:
            S.door(f"{k}{s}", x, hw, z0 + 0.2, z0 + 2.1, s, m["door"], m["glass"], P, width=w)

    # 救命艇の吊り柱（艇の前後の端。内側は上の小屋の壁で置けない）と台
    for s in both:
        for i, b in enumerate(BOATS):
            S.davits(f"davit{s}_{i}", X(b), 4.65, roof2, s, m["mast"], m["fit"], P, span=4.5, y_in=0.42, h=1.15, reach=0.1)

    # 船橋の屋根のレーダーと箱
    bt = BRIDGE[4] + 0.14
    S.radar("radar", X(24.6), 0.0, bt, m["mast"], m["band"], P)
    S.vent_box("bbox", X(21.6), 3.0, bt, 1.5, 1.5, 0.7, m["mast"], m["iron"], P)

    # 上の小屋の屋上へ上がる階段 2（小屋の後ろの端。2 段目から後ろの甲板へ下ろすと、灯る窓を隠すか輪郭から出る）
    for s in both:
        y0, y1 = sorted((s * 2.6, s * 3.5))
        S.stairs(f"stair{s}", top[0] - 0.02, y0, y1, roof2, roof3 - 0.22, 1.6, m["fit"], m["white"], m["fit"], P, n=4)
    # 後ろの甲板: 長椅子 8（2 列 4 段。船尾を向く）
    for s in both:
        y0, y1 = sorted((s * 0.9, s * 4.1))
        for i, b in enumerate((88.6, 91.2, 93.8, 96.4)):
            S.bench(f"bench{i}{s}", X(b), y0, y1, roof1, m["door"], P, seat=0.7)

    # 船首と船尾の係船の道具、錨、船尾の車の扉
    def deck(b, y=0.0):
        return S.deck_at(hull, b, y, CAMBER)
    S.winch("winch_f", X(6.6), 0.0, deck(6.6), m["iron"], m["fit"], m["rope"], P)
    S.hatch("hatch", X(11.4), X(9.2), -1.4, 1.4, deck(10.3), 0.5, m["hatch"], m["fit"], P)
    S.winch("winch_a", X(102.9), 0.0, deck(102.9), m["iron"], m["fit"], m["rope"], P)
    for s in both:
        S.bollards(f"boll_f{s}", X(9.6), s * 3.6, deck(9.6, 3.6), m["iron"], P)
        S.bollards(f"boll_a{s}", X(102.9), s * 3.9, deck(102.9, 3.9), m["iron"], P)
    S.anchor("anchor", hull, 4.0, 4.2, m["mark"], P)
    S.stern_door("cardoor", hull, 2.2, 1.95, 4.45, m["leaf"], m["mark"], m["fit"], P)


def build(variant):
    P = pivot("large_ferry", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = S.even_panes(S.night(materials()), "lf_pane")
    hull = S.Hull(L, HALF, BOW, deck_z=HULL_Z, sheer=(1.0, 0.25), rake=2.6, counter=0.3, flare=(0.04, 0.3), stern_r=0.5,
                  n_bow=16, n_side=16)
    X = hull.X
    hull.build("hull", m["hull"], m["deck"], P, camber=CAMBER)
    S.hawse("hawse", hull, 4.0, 4.3, 0.5, m["mark"], P)
    mw = {"glass": m["glass"], "frame": m["frame"], "wall": m["white"]}
    lit = dict(mw, glass=m["window"])   # 客室の窓は夜に灯る（#963）

    # 客室 2 段・船橋・上の小屋（窓は下の段の屋根の縁の壁より上に置く）
    t1 = tier("t1", X, TIER1, m, lit, P, (5.95, 6.95))
    t2 = tier("t2", X, TIER2, m, lit, P, (8.65, 9.65))
    tier("br", X, BRIDGE, m, mw, P, (11.25, 12.0), roof=m["bridge_roof"], eave=0.3, faces="fsp", pitch=1.9, width=1.4, margin=0.7)
    top = tier("top", X, TOP, m, lit, P, (10.85, 11.4), faces="fa", pitch=2.6, width=1.5)   # 両舷は救命艇に隠れるので窓を置かない

    # マスト（船橋の後ろ）と、上の見張りの台
    a, b, w, z0, z1 = MAST
    mx0, mx1, mhw = X(b * L), X(a * L), w * HALF
    box("mast", mx0, mx1, -mhw, mhw, z0, z1, m["mast"], bevel=0.04, parent=P)
    box("mast_top", mx0 - 0.2, mx1 + 0.2, -0.9, 0.9, z1 - 2.3, z1 - 1.75, m["mast"], bevel=0.03, parent=P)   # 灯りの台（横木）

    # 煙突（オレンジに上の暗い帯）と、その上の暗い頭
    a, b, w, z0, z1 = FUNNEL
    rake = RAKE
    S.funnel("funnel", X(b * L), X(a * L), w * HALF, t2[3] - 0.1, z1, m["funnel"], P, rake=rake, n=3.2, mouth=0.86, m_hole=m["soot"])
    a, b, w, z0, z1 = HEAD
    S.funnel("head", X(b * L) - rake, X(a * L) - rake, w * HALF, z0 - 0.15, z1, m["head"], P, rake=0.15, n=3.2, depth=0.4,
             m_hole=m["soot"])

    # 救命艇（2 段目の屋根の、上の小屋の両舷）
    roof2 = t2[3]
    boat_z = roof2 + 0.6    # 艇体の白が屋根の縁の壁の上に見える高さ（台に載せる）
    m_boat = S.two_tone("lf_boat", S.srgb((236, 236, 230)), S.target(ORANGE, S.TOP), boat_z + 0.45)
    for s in (-1, 1):
        for i, bc in enumerate(BOATS):
            S.lifeboat(f"boat{s}_{i}", X(bc), s * 4.65, boat_z, 4.0, 1.3, 0.85, m_boat, m["white"], P, deck_z=roof2)

    detail(P, m, hull, t1, t2, top)

    # 甲板の縁の低い白い壁（船体の縁・1 段目と 2 段目の屋根の縁）
    S.bulwark("bulwark", hull.edge(), 0.8, 0.24, m["white"], P)
    for k, t in (("u1", t1), ("u2", t2)):
        x0, x1, hw, z = t
        S.bulwark(k, S.rect_edge(x0 - 0.18, x1 + 0.18, hw + 0.18, z, step=1.5), 0.7, 0.22, m["white"], P, sink=0.05)

    # 夜の灯り（#963）: 前の灯はマストの横木、尾灯は船尾の壁の外の面。操舵室・船橋の窓は光らせない（車両の運転台と同じ）
    S.lamp("head", mx1 + 0.2, MAST[4] - 2.02, 1, m["lamp"], m["dark"], P, rim=0.06)
    S.lamp("stern", -L / 2 + 0.01, hull.zd(L) + 0.42, -1, m["tail"], m["dark"], P)   # 船尾の灯（後ろが見える向きだけ）
    # 船首の側の舷側の壁に下が隠れる 1 段目の先の 4 枚と、煙突の陰から細くのぞく上の小屋の後ろの窓は光らせない
    bow = t1[1] - WIN["margin"] - 4 * WIN["pitch"]
    litwin.align(P, skip=lambda name, x: name.startswith("topwa") or (name.startswith(("t1wp", "t1ws")) and x > bow))
    return P
