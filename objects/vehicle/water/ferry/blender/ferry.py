"""旅客船（pak256_ferry。前の仮の絵（Pillow）を #765 で描き直した）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
置き方は前の仮の絵（objects/vehicle/water/draw_ships.py）と同じ: 胴の真ん中が基準点で水路の中心、喫水線が z = 0。
512 のセルの (256, 320) が原点。船は実物比例（docs/standards.md の 4 章。車両の拡大は掛けない）。
大きさ・位置は draw_ships.py の VEHICLES の pak256_ferry の値（下の値の注）: 長さ length_units(30) × 1.65 = 29.7m・幅 7m、
上から見た甲板の縁は hull_of の輪郭（船首のとがり 0.2 の長さ・船尾の幅 0.92）。高さは船体 1.6m・客室 4.0m・操舵室 5.8m・煙突 6.6m。
色は前の仮の絵のまま: 船体の青・喫水線の赤い帯・白い客室と窓・赤い屋根の操舵室・赤と暗い灰の煙突・茶の甲板。
屋根・甲板・船体の描き込み（#1241）は detail()。小さい船なので数を絞る。輪郭・高さ（運河のトンネルを通る）・煙の出る所・灯る窓は描き込みの前と同じ。
形の部品は船どうしで共有の objects/vehicle/water/blender/parts_ship.py。
モデルの座標（親のローカル。m）: x = 前（船首が +L/2、船尾が −L/2）、y = 右、z = 上。位置の多くは船首からの距離 b で書き、X(b) で x にする。
"""
import os
import sys

from common import box, pivot

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 上部構造の窓と甲板の縁の作り（#765 の見本の 2 案）。
# "A": 客室の窓は 1 枚ずつ（枠つき）、甲板の縁は低い白い壁（ブルワーク）。
# "B": 窓は横長のガラスの帯に縦の方立、甲板の縁は柱と横棒の手すり。
STYLE = "A"

REAL_LENGTH_M = 30.0
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ（29.7m）
HALF = 3.5                   # width_m 7.0 の半分
BOW = 0.2 * L                # hull_of の bow（とがる部分の長さ。既定 0.2）
HULL_Z = 1.6                 # hull_z
# draw_ships の house・funnel（船首からの始め・終わりの割合、幅の割合、下、上）
HOUSE = (0.30, 0.86, 0.80, 1.6, 4.0)        # 客室
BRIDGE = (0.38, 0.58, 0.56, 4.0, 5.8)       # 操舵室
FUNNEL = (0.68, 0.76, 0.30, 4.0, 6.6)

# 色（前の仮の絵の sRGB。材質は線形の値）
HULL = (44, 84, 140)
STRIPE = (206, 70, 52)
WHITE = (232, 232, 226)
DECK = (168, 142, 108)
GLASS = (58, 72, 88)
HOUSE_ROOF = (199, 198.5, 197)
BRIDGE_ROOF = (170, 60, 52)
FUNNEL_RED = (206, 70, 52)
FUNNEL_TOP = (60, 60, 64)
FUNNEL_CAP = 0.45            # 煙突の上の暗い帯の高さ
BOOT_Z = 0.45                # 喫水線の帯の上の端（前の仮の絵は船体の高さの 0.28 = 0.448m）
WIN_Z = (2.55, 3.35)         # 客室の窓（前の仮の絵は 2.61〜3.38m）
BRIDGE_WIN_Z = (4.72, 5.36)  # 操舵室の窓（前の仮の絵は 4.76〜5.33m）


def materials():
    """材質。描いた面で前の仮の絵の色になるよう、parts_ship.target で空の映り込みの分を先に濃くする
    （舷側・壁は前の仮の絵の S の面の明るさ 0.94 倍の色、屋根・甲板は上の面の色に合わせる）"""
    side = 0.74 + 0.28 * 0.707     # 前の仮の絵の、真横から見た舷側の面の明るさ（Pillow の描画の面の明るさの式）
    m = {}
    m["hull"] = S.hull_paint("f_hull", S.UNDER, S.target(STRIPE, k=side), BOOT_Z)   # 船体の側面は会社の色1（下は灰。HULL の青は使わない。#822）
    S.company_hull(m["hull"], BOOT_Z)
    m["deck"] = S.deck_planks("f_deck", S.srgb((170, 141, 102)))   # 甲板 (168,142,108) の彩度を少し上げた（描くと少し淡くなる）
    m["white"] = S.paint("f_white", (0.98, 0.96, 0.88), rough=0.5)   # 白い塗装（線形の上限に近い。縦の面は前の仮の絵より少し暗い）
    # 上の甲板の白は R・G・B をそろえ、ゲームの色の段の真ん中に置く（前の値は段の境で、薄い赤紫と緑のまだらになった。#1241）
    m["roof"] = S.paint("f_roof", S.target(HOUSE_ROOF, S.TOP), rough=0.7, noise=None, spec=0.2)
    m["bridge_roof"] = S.paint("f_broof", S.target(BRIDGE_ROOF, S.TOP), rough=0.6, spec=0.2)
    m["funnel"] = S.two_tone("f_funnel", S.UNDER, S.srgb(FUNNEL_TOP), FUNNEL[4] - FUNNEL_CAP)   # 煙突の本体は会社の色2（下は灰。#822）
    S.company_funnel(m["funnel"], FUNNEL[4] - FUNNEL_CAP)
    m["glass"] = S.glass("f_glass", S.target((52, 68, 90)))   # 窓 (58,72,88) を少し青く（描くと灰に寄る）
    m["frame"] = S.paint("f_frame", S.srgb((128, 98, 70)), rough=0.4)   # ニスを塗った木の窓枠
    m["porthole"] = S.glass("f_porthole", S.srgb((40, 48, 58)))
    m["soot"] = S.paint("f_soot", S.srgb((30, 30, 32)), rough=0.9, spec=0.1)   # 煙突の口の中
    m["dark"] = S.paint("f_dark", S.srgb((46, 46, 50)), rough=0.6)
    m["hatch"] = S.paint("f_hatch", S.srgb((70, 84, 74)), rough=0.7)
    m["ring"] = S.paint("f_ring", S.target((232, 112, 40)), rough=0.5)
    S.deck_seams(m["deck"], pitch=1.75, width=0.24, dark=0.8, length=5.0)
    S.deck_seams(m["roof"], pitch=1.9, width=0.22, dark=0.84, length=5.0)
    S.cross_seams(m["bridge_roof"], (-1.65, 0.0, 1.65), width=0.2, dark=0.66)
    S.hull_seams(m["hull"], BOOT_Z, [L / 2 - b for b in (8.3, 15.5, 22.7)], width=0.26)   # 舷窓の間
    m["bench"] = S.paint("f_bench", S.srgb((172, 92, 48)), rough=0.6, spec=0.2)   # 長椅子（板張りの甲板より赤い茶）
    m.update(S.fittings("f", vent=(180, 180, 176)))
    S.keep(m["porthole"], m["dark"])   # 舷窓・錨の穴は会社の色にしない
    return m


def detail(P, m, hull, hx0, hx1, hhw, roof_z):
    """描き込み（#1241）。場所は船首からの距離 b（m）で書く"""
    X = hull.X

    def deck(b, y=0.0):
        return S.deck_at(hull, b, y)
    # 操舵室の赤い屋根の換気箱 1（継ぎ目 3 は材質）と、上の甲板の後ろの換気筒 2
    S.vent_box("vent", X(15.0), 0.0, BRIDGE[4] + 0.12, 1.1, 1.1, 0.5, m["vent"], m["iron"], P)
    for s in (-1, 1):
        S.mushroom(f"mush{s}", X(24.2), s * 1.7, roof_z, m["fit"], m["iron"], P, r=0.42, h=0.7)
        # 客室の扉（浮き輪と後ろから 2 枚目の窓の間）
        S.door(f"door{s}", hx0 + 1.68, hhw, 1.9, 3.5, s, m["door"], m["glass"], P, width=0.62, pane=0.3)
    # 前の甲板へ出る扉（前の窓の間）
    box("door_f", hx1 - 0.05, hx1 + 0.05, 0.7, 1.1, 1.8, 3.45, m["door"], parent=P)
    # 煙突の帯と台
    a, b, w, _, ftop = FUNNEL
    f = (X(b * L), X(a * L), w * HALF, HOUSE[4], ftop)
    S.funnel_ring("fband", *f, ftop - FUNNEL_CAP - 0.6, ftop - FUNNEL_CAP - 0.3, m["band"], P, rake=0.3)
    S.funnel_ring("fbase", *f, roof_z - 0.05, roof_z + 0.22, m["fit"], P, rake=0.3, out=0.13)
    # 前の甲板の巻き上げ機・倉口・係船柱、後ろの甲板の長椅子 2
    S.winch("winch", X(2.9), 0.0, deck(2.9), m["iron"], m["fit"], m["rope"], P, r=0.26, width=1.2)
    S.hatch("hatch", X(7.4), X(6.0), -0.9, 0.9, deck(6.7), 0.42, m["hatch"], m["fit"], P, rim=0.13)
    for s in (-1, 1):
        S.bollards(f"boll{s}", X(4.9), s * 1.95, deck(4.9, 1.95), m["iron"], P, r=0.16, h=0.45, gap=0.6, base=(1.1, 0.45))
    # 長椅子は赤茶で左右に 1 つずつ、周りに甲板を残す。真後ろの絵では甲板の奥行きが 10px ほどで、2 段・3 段に並べると階段か 1 枚の板に見えた
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.4, s * 2.1))
        S.bench(f"bench{s}", X(27.3), y0, y1, deck(27.3, 1.2), m["bench"], P, seat=0.7, h=0.4)


def build(variant, style=STYLE):
    P = pivot("ferry", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = S.even_panes(S.night(materials()), "f_pane")
    hull = S.Hull(L, HALF, BOW, deck_z=HULL_Z, sheer=(0.5, 0.2), rake=0.9, counter=0.5, stern_r=0.25)
    X = hull.X
    hull.build("hull", m["hull"], m["deck"], P)
    S.portholes("port", hull, [3.6, 5.4] + [7.4 + 1.8 * i for i in range(11)], 1.02, 0.21, m["porthole"], P)
    S.hawse("hawse", hull, 1.5, 1.55, 0.24, m["dark"], P)

    # 客室（甲板の反りに埋まるよう、下は甲板より下から）
    a, b, w, _, top = HOUSE
    hx0, hx1, hhw = X(b * L), X(a * L), w * HALF
    S.deckhouse("house", hx0, hx1, hhw, 1.45, top, m["white"], m["roof"], P)
    ring_x = hx0 + 0.75
    skip = [("s", ring_x - 0.55, ring_x + 0.55), ("p", ring_x - 0.55, ring_x + 0.55)]
    mw = {"glass": m["glass"], "frame": m["frame"], "wall": m["white"]}
    lit = dict(mw, glass=m["window"])   # 客室の窓は夜に灯る（#963）
    if style == "A":
        S.windows("hw", hx0, hx1, hhw, *WIN_Z, "framed", lit, P, pitch=1.8, width=0.95, margin=0.5, skip=skip)
    else:
        S.windows("hw", hx0, hx1, hhw, *WIN_Z, "band", lit, P, pitch=1.2, margin=0.5, skip=skip)
    for s in (-1, 1):
        S.life_ring(f"ring{s}", ring_x, s * (hhw + 0.03), 2.95, "y", m["ring"], P)   # 壁から 0.03m（前後の向きで壁の外へはみ出さない）
    roof_z = top + 0.12   # 客室の屋根の板の上（上の甲板）

    # 操舵室
    a, b, w, _, btop = BRIDGE
    bx0, bx1, bhw = X(b * L), X(a * L), w * HALF
    S.deckhouse("bridge", bx0, bx1, bhw, top, btop, m["white"], m["bridge_roof"], P, eave=0.22)
    if style == "A":
        S.windows("bw", bx0, bx1, bhw, *BRIDGE_WIN_Z, "framed", mw, P, pitch=1.25, width=0.85, margin=0.35)
    else:
        S.windows("bw", bx0, bx1, bhw, *BRIDGE_WIN_Z, "band", mw, P, pitch=1.0, margin=0.35)

    # 煙突
    a, b, w, _, ftop = FUNNEL
    S.funnel("funnel", X(b * L), X(a * L), w * HALF, top, ftop, m["funnel"], P, rake=0.3, m_hole=m["soot"])

    # 救命艇（操舵室と煙突の間の上の甲板の両舷）
    boat_z = roof_z + 0.4    # 艇体の白が上の甲板の縁の上に見える高さ（台に載せる）
    m_boat = S.two_tone("f_boat", S.srgb((236, 236, 230)), S.srgb((200, 188, 160)), boat_z + 0.42)   # 白い艇体と帆布の覆い
    for s in (-1, 1):
        S.lifeboat(f"boat{s}", X(19.6), s * 1.85, boat_z, 4.0, 1.3, 0.72, m_boat, m["white"], P, deck_z=roof_z)

    detail(P, m, hull, hx0, hx1, hhw, roof_z)

    # 甲板の縁（下の甲板は船体の縁、上の甲板は客室の屋根の縁）
    upper = S.rect_edge(hx0 - 0.14, hx1 + 0.14, hhw + 0.14, roof_z, step=1.0)
    if style == "A":
        S.bulwark("bulwark", hull.edge(), 0.85, 0.16, m["white"], P)
        S.bulwark("upper", upper, 0.7, 0.14, m["white"], P, sink=0.04)
    else:
        S.railing("rail", hull.edge(), 1.0, m["white"], P, pitch=1.5)
        S.railing("urail", upper, 0.9, m["white"], P, pitch=1.4)

    # 夜の灯り（#963）: 前の灯は上の甲板の前の壁、尾灯は船尾の壁の外の面。操舵室・船橋の窓は光らせない（車両の運転台と同じ）
    S.lamp("head", hx1 + 0.13, roof_z + 0.3, 1, m["lamp"], m["dark"], P)
    S.lamp("stern", -L / 2 + 0.01, hull.zd(L) + 0.42, -1, m["tail"], m["dark"], P)   # 船尾の灯（後ろが見える向きだけ）
    litwin.align(P)
    return P
