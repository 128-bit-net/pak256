"""大型客船（pak256_liner。前の仮の絵（Pillow）を #765 で描き直す）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS）。
置き方は前の仮の絵（objects/vehicle/water/draw_ships.py）と同じ: 胴の真ん中が基準点で水路の中心、喫水線が z = 0。
大型船は実物の 0.47 倍（site/spec/ship.md）。寸法は draw_ships.py の VEHICLES の pak256_liner の値（すでに描く値）:
長さ length_units(175 × 0.47) × 1.65 = 82.5m・幅 10.6m、船首のとがり 0.16 の長さ。高さは船体 4.2m・客室 6.4m・8.6m・10.2m・
船橋 12.0m・マスト 15.6m・煙突 14.6m。768 のセルの (384, 448) が原点（draw_ships.pad_of）。
旅客船（案 A）の作りと質感: 窓は 1 枚ずつ・木の色の枠、甲板は板目、甲板の縁は低い白い壁（ブルワーク）。
縮めた船なので、窓・壁は太く大きくして、窓の間隔を広げる（縮めても縞や点線にならない。窓は 0.9m × 1.4m、2.4m ごと）。
色は前の仮の絵のまま: 黒い船体・赤い喫水線の帯・白い客室・青灰の屋根の船橋・黄土の煙突と黒い頭・茶の甲板。
甲板・屋上・船体の描き込み（#1241）は DETAIL で選ぶ: 1 = 控えめ（継ぎ目・換気・扉・煙突）、2 = 全部（階段・係船の道具・錨・吊り柱・
レーダー・プール・寝椅子・日よけ・屋上の箱も）。輪郭・煙の出る所・灯る窓は、描き込みの前と同じ。
形の部品は船どうしで共有の objects/vehicle/water/blender/parts_ship.py。
"""
import os
import sys

from common import box, light_mat, pivot

import vehicles as V
from road_vehicle_parts import vivid

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_ship as S  # noqa: E402

DETAIL = 2   # 描き込みの細かさ（1 = 控えめ、2 = 全部。#1241）
CELL = 768
ORIGIN_Y = 448
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")

L = V.length_units(175.0 * 0.47) * V.M_PER_UNIT   # 描く長さ（82.5m）
HALF = 10.6 / 2
BOW = 0.16 * L
HULL_Z = 4.2
TIER1 = (0.14, 0.93, 0.92, 4.2, 6.4)
TIER2 = (0.20, 0.84, 0.84, 6.4, 8.6)
TIER3 = (0.24, 0.72, 0.70, 8.6, 10.2)
BRIDGE = (0.24, 0.33, 0.70, 10.2, 12.0)
MAST = (0.285, 0.291, 0.05, 12.0, 15.6)
FUNNEL = (0.50, 0.62, 0.36, 10.2, 14.6)

HULL = (26, 28, 38)
STRIPE = (150, 38, 34)
DECK = (150, 130, 104)
ROOF = (188, 192, 190)
BRIDGE_ROOF = (90, 110, 130)
GOLD = (214, 176, 96)
BLACK = (30, 30, 34)
MAST_C = (200, 200, 196)
BOOT_Z = 1.18                # 喫水線の帯の上の端（前の仮の絵は船体の高さの 0.28）
FUNNEL_CAP = 1.2             # 煙突の上の黒い帯
BOATS = (30.5, 35.5, 40.5, 45.5)   # 救命艇の真ん中（船首からの距離）
CAMBER = 0.12                # 船体の甲板の真ん中のふくらみ
RAKE = 1.0                   # 煙突の上の端の、後ろへの傾き
WIN = dict(pitch=2.4, width=1.4, margin=0.9, frame=0.16)


# 描くと空の映り込みで淡く・灰に寄るので、船体と船橋の屋根の色は先に濃く・彩度を上げる（今の絵の画素と比べて決めた）
HULL_SAT, HULL_K = 0.3, 1.0   # 黒い船体は target で 0 に切れるので、映り込み（spec）を弱めて今の絵より淡くしない


def materials():
    side = 0.74 + 0.28 * 0.707
    m = {}
    m["hull"] = S.hull_paint("li_hull", S.UNDER, S.target(STRIPE, k=side), BOOT_Z, plate=0.03, spec=0.12)   # 船体の側面は会社の色1（#822）
    S.company_hull(m["hull"], BOOT_Z)
    m["deck"] = S.deck_planks("li_deck", S.target(DECK, S.TOP))
    m["white"] = S.paint("li_white", (0.98, 0.96, 0.88), rough=0.5)
    m["roof"] = S.deck_planks("li_roof", S.target(DECK, S.TOP), plank=0.3)   # 各段の屋根は客の歩く板の甲板（船体の甲板と同じ色）
    m["bridge_roof"] = S.paint("li_broof", S.target(vivid(BRIDGE_ROOF, 0.25), S.TOP), rough=0.6, spec=0.2)
    m["funnel"] = S.two_tone("li_funnel", S.UNDER, S.srgb(BLACK), FUNNEL[4] - FUNNEL_CAP)   # 煙突の本体は会社の色2（#822）
    S.company_funnel(m["funnel"], FUNNEL[4] - FUNNEL_CAP)
    m["mast"] = S.paint("li_mast", S.srgb(MAST_C, 1.1), rough=0.5)
    m["glass"] = S.glass("li_glass", S.target((52, 68, 90)))
    m["frame"] = S.paint("li_frame", S.srgb((128, 98, 70)), rough=0.4)
    m["soot"] = S.paint("li_soot", S.srgb((26, 26, 28)), rough=0.9, spec=0.1)
    m["dark"] = S.paint("li_dark", S.srgb((46, 46, 50)), rough=0.6)
    m["hatch"] = S.paint("li_hatch", S.srgb((70, 84, 74)), rough=0.7)
    S.deck_seams(m["deck"], length=7.0)
    S.deck_seams(m["roof"], length=7.0)
    S.hull_seams(m["hull"], BOOT_Z, [L / 2 - 9.5 - 8.0 * i for i in range(9)])
    m["door"] = S.paint("li_door", S.srgb((122, 84, 54)), rough=0.5)
    m["band"] = S.paint("li_band", S.srgb((226, 222, 210)), rough=0.5)
    m["vent"] = S.paint("li_vent", S.target((206, 208, 200), S.TOP), rough=0.6, spec=0.2)   # 換気（白い客室より 1〜2 段暗い。日の当たる蓋が白く飛ばない）
    m["fit"] = S.paint("li_fit", S.srgb((150, 150, 148)), rough=0.6, spec=0.2)      # 甲板の金具・台の灰
    m["iron"] = S.paint("li_iron", S.srgb((66, 68, 70)), rough=0.6, spec=0.2)       # 係船の道具・吹き出し口
    m["rope"] = S.paint("li_rope", S.srgb((176, 152, 110)), rough=0.8, spec=0.1)
    m["water"] = S.paint("li_water", S.target((74, 154, 178), S.TOP), rough=0.3, noise=None, spec=0.3)
    m["canvas"] = S.paint("li_canvas", S.srgb((224, 216, 194)), rough=0.8, spec=0.1)
    S.keep(m["dark"])   # 錨の穴は会社の色にしない
    return m


def tier(name, X, spec, m, mw, P, win_z, faces="spfa", roof=None, eave=0.18, **win):
    """1 段の客室（箱・屋根・窓）。spec は draw_ships の house の (始め, 終わり, 幅の割合, 下, 上)。(x0, x1, 幅の半分, 屋根の上) を返す"""
    a, b, w, z0, z1 = spec
    x0, x1, hw = X(b * L), X(a * L), w * HALF
    S.deckhouse(name, x0, x1, hw, z0 - 0.1, z1, m["white"], roof or m["roof"], P, eave=eave, roof_t=0.14)
    if win_z:
        S.windows(f"{name}w", x0, x1, hw, *win_z, "framed", mw, P, faces=faces, **dict(WIN, **win))
    return x0, x1, hw, z1 + 0.14


def detail(P, m, hull, tiers):
    """描き込み（#1241）。場所は船首からの距離 b（m）で書く。灯る窓の前には、窓を隠す高さの物を置かない"""
    X = hull.X
    t1, t2, t3 = tiers
    roof1, roof2, roof3 = t1[3], t2[3], t3[3]

    # 換気箱 2 と、きのこ形の換気筒 6
    for i, b in enumerate((31.4, 38.9)):
        S.vent_box(f"vent{i}", X(b), 0.0, roof3, 1.5, 1.9, 0.8, m["vent"], m["iron"], P)
    for i, (b, y, z) in enumerate(((14.0, 3.2, roof1), (28.9, 1.3, roof3), (58.0, 2.6, roof3))):
        for s in (-1, 1):
            S.mushroom(f"mush{i}{s}", X(b), s * y, z, m["vent"], m["fit"], P)

    # 客室の扉（片側 3。1 段目の後ろの端と 2 段目の両端で、窓の列の外。1 段目の前の端は舷側の壁に隠れるので置かない）
    for k, x, hw, z0 in (("d1a", t1[0] + 0.85, t1[2], TIER1[3]), ("d2a", t2[0] + 0.85, t2[2], TIER2[3]), ("d2f", t2[1] - 0.85, t2[2], TIER2[3])):
        for s in (-1, 1):
            S.door(f"{k}{s}", x, hw, z0 + 0.2, z0 + 1.85, s, m["door"], m["glass"], P)

    # 煙突の帯・台・口の中の排気管
    a, b, w, z0, z1 = FUNNEL
    f = (X(b * L), X(a * L), w * HALF, roof3 - 0.1, z1)
    S.funnel_ring("fband", *f, z1 - FUNNEL_CAP - 0.75, z1 - FUNNEL_CAP - 0.35, m["band"], P, rake=RAKE)
    S.funnel_ring("fbase", *f, roof3 - 0.05, roof3 + 0.32, m["white"], P, rake=RAKE, out=0.2)
    S.funnel_pipes("fpipe", f[0], f[1], f[3], z1, m["fit"], m["soot"], P, rake=RAKE, r=0.6, gap=2.6)
    if DETAIL < 2:
        return

    # 階段（3 段目の屋根から 2 段目の屋根へ。後ろの壁の窓の外側）
    for s in (-1, 1):
        y0, y1 = sorted((s * 2.8, s * 3.65))
        S.stairs(f"stair{s}", t3[0] - 0.2, y0, y1, roof2, roof3, 2.3, m["white"], m["canvas"], m["iron"], P)

    # 船首と船尾の係船の道具（船首は巻き上げ機と倉口、船尾は巻き上げ機。係船柱は両舷）
    def deck(b, y=0.0):
        return S.deck_at(hull, b, y, CAMBER)
    S.winch("winch_f", X(5.6), 0.0, deck(5.6), m["iron"], m["fit"], m["rope"], P)
    S.hatch("hatch", X(10.0), X(7.9), -1.3, 1.3, deck(8.9), 0.5, m["hatch"], m["fit"], P)
    S.winch("winch_a", X(79.6), 0.0, deck(79.6), m["iron"], m["fit"], m["rope"], P)
    for s in (-1, 1):
        S.bollards(f"boll_f{s}", X(8.2), s * 3.0, deck(8.2, 3.0), m["iron"], P)
        S.bollards(f"boll_a{s}", X(79.6), s * 3.3, deck(79.6, 3.3), m["iron"], P)
    S.anchor("anchor", hull, 3.2, 3.5, m["dark"], P)

    # 救命艇の吊り柱と台
    for s in (-1, 1):
        for i, b in enumerate(BOATS):
            S.davits(f"davit{s}_{i}", X(b), 2.75, roof3, s, m["mast"], m["fit"], P)

    # 船橋の屋根のレーダーと箱
    top = BRIDGE[4] + 0.14
    S.radar("radar", X(25.6), 0.0, top, m["mast"], m["band"], P)
    S.vent_box("bbox", X(21.6), 1.9, top, 1.3, 1.3, 0.65, m["mast"], m["iron"], P)

    # 屋上の青い屋根の箱 2
    S.roof_house("house_f", X(36.6), X(33.6), 1.15, roof3, 1.25, m["white"], m["bridge_roof"], m["glass"], P)
    S.roof_house("house_a", X(56.4), X(53.8), 1.15, roof3, 1.25, m["white"], m["bridge_roof"], m["glass"], P)

    # 後ろの甲板: 2 段目の屋根にプールと両脇の寝椅子の列、1 段目の屋根に縞の日よけと長椅子
    S.pool("pool", X(67.2), X(62.9), 1.75, roof2, m["white"], m["water"], P)
    for s in (-1, 1):
        S.loungers(f"bed{s}", [X(b) for b in (63.2, 64.5, 65.8, 67.1)], [s * 3.15], roof2, m["canvas"], P, head=(0, s))
    S.awning("awning", X(75.3), X(72.3), 2.4, roof1, 2.0, m["canvas"], m["bridge_roof"], m["fit"], P)
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.4, s * 2.3))
        S.bench(f"bench{s}", X(70.1), y0, y1, roof1, m["canvas"], P)


def build(variant):
    P = pivot("liner", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = S.night(materials())
    # 光る面の下の青みの灰を、S.night の (95, 112, 126) より 1 段明るくする。後ろの甲板に物を置くと後ろの窓が陰になり、
    # 昼の色が 4D4D4D の灰に落ちて青い窓と混ざった（#1241。夜の色はどちらも同じ）
    m["window"] = light_mat(S.glass("li_pane", S.target((108, 126, 140))), "window")
    m["window"]["under"] = m["glass"].name
    hull = S.Hull(L, HALF, BOW, deck_z=HULL_Z, sheer=(1.0, 0.3), rake=2.2, counter=1.6, flare=(0.05, 0.3), stern_r=0.35,
                  n_bow=16, n_side=16, n_arc=6)
    X = hull.X
    hull.build("hull", m["hull"], m["deck"], P, camber=CAMBER)
    S.hawse("hawse", hull, 3.2, 3.6, 0.42, m["dark"], P)
    mw = {"glass": m["glass"], "frame": m["frame"], "wall": m["white"]}
    lit = dict(mw, glass=m["window"])   # 客室の窓は夜に灯る（#963）

    # 客室 3 段と船橋（窓は下の段の屋根の縁の壁より上に置く）
    t1 = tier("t1", X, TIER1, m, lit, P, (5.0, 5.9))
    t2 = tier("t2", X, TIER2, m, lit, P, (7.25, 8.15))
    t3 = tier("t3", X, TIER3, m, lit, P, (9.25, 9.85), faces="spa", width=1.3)
    tier("br", X, BRIDGE, m, mw, P, (11.0, 11.65), roof=m["bridge_roof"], eave=0.3, faces="fsp", pitch=1.6, width=1.15, margin=0.6)

    # マスト（船橋の上）と灯りの台
    a, b, w, z0, z1 = MAST
    mx0, mx1, mhw = X(b * L), X(a * L), w * HALF
    box("mast", mx0, mx1, -mhw, mhw, z0, z1, m["mast"], bevel=0.04, parent=P)
    box("mast_top", mx0 - 0.15, mx1 + 0.15, -0.8, 0.8, z1 - 1.5, z1 - 0.95, m["mast"], bevel=0.03, parent=P)

    # 煙突（黄土に黒い頭）
    a, b, w, z0, z1 = FUNNEL
    S.funnel("funnel", X(b * L), X(a * L), w * HALF, t3[3] - 0.1, z1, m["funnel"], P, rake=RAKE, n=2.4, m_hole=m["soot"])

    # 救命艇（3 段目の屋根の両舷。煙突の横に並ぶ）
    roof3 = t3[3]
    boat_z = roof3 + 0.6    # 艇体の白が屋根の縁の壁の上に見える高さ（台に載せる）
    m_boat = S.two_tone("li_boat", S.srgb((236, 236, 230)), S.srgb((226, 222, 206)), boat_z + 0.42)   # 白い艇体と白い帆布の覆い（板の甲板の上で見えるように明るく）
    for s in (-1, 1):
        for i, bc in enumerate(BOATS):
            S.lifeboat(f"boat{s}_{i}", X(bc), s * 2.75, boat_z, 3.8, 1.25, 0.8, m_boat, m["white"], P, deck_z=roof3)

    # 前の甲板: 揚錨機と倉口（DETAIL 2 は detail が巻き上げ機と枠つきの倉口に置き換える）
    if DETAIL < 2:
        box("windlass", X(6.4), X(5.0), -1.0, 1.0, HULL_Z + 0.25, HULL_Z + 0.9, m["dark"], bevel=0.06, parent=P)
        box("hatch", X(10.4), X(8.2), -1.3, 1.3, HULL_Z + 0.2, HULL_Z + 0.75, m["hatch"], bevel=0.05, parent=P)
    detail(P, m, hull, (t1, t2, t3))

    # 甲板の縁の低い白い壁（船体の縁・各段の屋根の縁）
    S.bulwark("bulwark", hull.edge(), 0.8, 0.24, m["white"], P)
    for k, t in (("u1", t1), ("u2", t2), ("u3", t3)):
        x0, x1, hw, z = t
        S.bulwark(k, S.rect_edge(x0 - 0.18, x1 + 0.18, hw + 0.18, z, step=1.5), 0.7, 0.22, m["white"], P, sink=0.05)

    # 夜の灯り（#963）: 前の灯はマストの横木、尾灯は船尾の壁の外の面。操舵室・船橋の窓は光らせない（車両の運転台と同じ）
    S.lamp("head", mx1 + 0.15, MAST[4] - 1.22, 1, m["lamp"], m["dark"], P, rim=0.06)
    S.lamp("stern", -L / 2 + 0.01, hull.zd(L) + 0.42, -1, m["tail"], m["dark"], P)   # 船尾の灯（後ろが見える向きだけ）
    # 1 段目の側の窓は、舷側の壁の反りに下の端の 1 画素が所々隠れるので、光る面の下を 1 画素上げる。もっと隠れる船首の側の 2 枚は光らせない
    bow = t1[1] - WIN["margin"] - 2 * WIN["pitch"]
    litwin.align(P, skip=lambda name, x: name.startswith(("t1wp", "t1ws")) and x > bow, low=("t1wp", "t1ws"))
    return P
