"""空港の駅（pak256_airport）のモデル: 跳ね上がる屋根のガラスのロビーと、8 角の高い管制塔（#885 の案 B。#901）。MIT License。
会社の色は、塔の胴の帯と妻の大きな看板の面（色1）と、出入口のひさしの縁（色2。段を下げて控えめに）。変種は parts_airport.py（飛行機の上に描く物は無いので、層は全部 = 後ろの絵）。
夜の灯り（#964）: 塔のガラスの部屋・ロビーのガラス・出入口の戸。昼の見た目は変えない（tools/lights.py。描くスクリプトが後ろの絵に重ねる）。
"""
import math

from common import G, glow_point, light_mat
from parts_airport import PLACE_EDGE, Site, bag_cart, extrude_xz, plane_icon, snow_sheet, stand_small, variants
from parts import _make_consistent, bmat, mesh_obj

CELL, ORIGIN_Y = 256, 192
GLOW_R = 9.0                     # 床の光の円の半径（m）
VARIANTS = variants("a")
STOP = 0.50                       # 停止の線（つながる辺からの距離。どの向きも升の中央。draw_airport.py の STOP_AT と同じ。tools/test_air.py が見る）
X0, X1 = -12.94, -9.24            # 建物の足元は今の絵と同じ帯（奥行き 3.7m）
Y0, Y1 = -6.2, 10.56              # ロビー（塔は北の端に別に建つ）
# 光るガラス: (材質の名前, 元のガラス, 灯り)。暗いガラスは、昼の打ち消しで自動的に薄くなる
LIT = (("lit_low", "glass", "warm_dim"), ("lit_high", "glass_hi", "warm_dim"), ("lit_door", "glass", "entrance"), ("lit_cab", "glass_hi", "warm_dim"))
TX, TY, TR = -10.76, -8.80, 1.75   # 管制の塔の中心・半径
SHAFT = TR * 0.86                  # 塔の胴の半径（角まで。面までは × cos(π/8)）
BAND = (6.65, 8.15)                # 胴の会社の色の帯（下端・上端 m）。1/4 の表示でも 2px 残る太さ。これより下はロビーの屋根に隠れるので、1 本にまとめる
JOINTS = (1.9, 3.3)                # 打ち継ぎの目地の高さ（下端 m）


def prism8(sc, name, r0, r1, z0, z1, m, rot=math.pi / 8):
    """8 角の柱（下の半径 r0・上の半径 r1）。"""
    v = [G(TX + r * math.cos(rot + k * math.pi / 4), TY + r * math.sin(rot + k * math.pi / 4), z)
         for r, z in ((r0, z0), (r1, z1)) for k in range(8)]
    f = [tuple(range(8)), tuple(reversed(range(8, 16)))] + [(k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k) for k in range(8)]
    o = mesh_obj(name, v, f, sc.M[m], sc.P)
    _make_consistent(o)
    return o


def panel(sc, name, k, half, z0, z1, m, out, back=0.05):
    """塔の胴の面 k（0 = 東、1 = 南東 = 画面の手前、2 = 南）に貼る板（幅 half × 2、面から out だけ出る）。"""
    c, s = math.cos(k * math.pi / 4), math.sin(k * math.pi / 4)
    d = SHAFT * math.cos(math.pi / 8)
    v = [G(TX + (d + r) * c - a * s, TY + (d + r) * s + a * c, z) for z in (z0, z1) for r, a in ((-back, -half), (out, -half), (out, half), (-back, half))]
    o = mesh_obj(name, v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], sc.M[m], sc.P)
    _make_consistent(o)
    return o


def tower_shaft(sc):
    """塔の胴: コンクリート・打ち継ぎの目地・会社の色の帯・階段室の窓（光らせない）・足元の戸。"""
    sc.M["tower"] = bmat("tower", (0.47, 0.48, 0.475), sc.P, rough=0.9, spec=0.2, noise=(1.2, 0.05), streak=(1.0, 0.07, True))
    sc.M["towerjoint"] = bmat("towerjoint", (0.30, 0.308, 0.305), sc.P, rough=0.95, spec=0.15, noise=(1.2, 0.03))
    prism8(sc, "shaft", SHAFT, SHAFT, 0.5, 8.4, "tower")
    for z in JOINTS:
        prism8(sc, "shaftjoint", SHAFT + 0.02, SHAFT + 0.02, z, z + 0.3, "towerjoint")
    sc.company(prism8(sc, "shaftband", SHAFT + 0.05, SHAFT + 0.05, *BAND, "under"), faces=("+x", "+y", "-y"))
    for k in (0, 1, 2):
        panel(sc, "shaftframe", k, 0.42, 5.05, 6.35, "white", 0.05)
        panel(sc, "shaftglass", k, 0.29, 5.23, 6.2, "glass", 0.09)
    panel(sc, "shaftdoor", 0, 0.42, 0.5, 2.6, "door", 0.07)


def build_tower(sc):
    """管制の塔: 胴（コンクリートに色1 の帯）・持ち送り・ガラスの部屋・屋根・赤い灯。"""
    B = sc.B
    prism8(sc, "tbase", TR + 0.12, TR + 0.12, 0, 0.5, "conc")
    tower_shaft(sc)
    prism8(sc, "corbel", TR * 0.9, TR * 1.35, 8.4, 9.3, "offwhite")
    prism8(sc, "deck", TR * 1.45, TR * 1.45, 9.3, 9.55, "white")
    prism8(sc, "cab", TR * 1.12, TR * 1.32, 9.55, 11.35, "lit_cab")
    prism8(sc, "cabroof", TR * 1.5, TR * 1.42, 11.35, 11.75, "white")
    prism8(sc, "cabtop", TR * 1.2, TR * 1.1, 11.75, 11.95, "roof")
    for k in range(8):                                  # ガラスの部屋の柱
        t = math.pi / 8 + k * math.pi / 4
        r0, r1 = TR * 1.14, TR * 1.34
        a, b = (TX + r0 * math.cos(t), TY + r0 * math.sin(t)), (TX + r1 * math.cos(t), TY + r1 * math.sin(t))
        w = 0.09
        v = [G(x + dx, y + dy, z) for (x, y), z in ((a, 9.55), (b, 11.35)) for dx, dy in ((-w, -w), (w, -w), (w, w), (-w, w))]
        o = mesh_obj("cabpost", v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], sc.M["white"], sc.P)
        _make_consistent(o)
    B(TX - 0.13, TX + 0.13, TY - 0.13, TY + 0.13, 11.95, 13.2, "red", name="beacon")


def build(variant, tower=True):
    """tower=False は塔を置かない姿（air_stop_no_tower.py。#1692）。床・ロビー・看板・光は同じ。"""
    sc = Site(variant, PLACE_EDGE)
    B, pc = sc.B, sc.pc
    if not sc.icon:                    # 光るガラス（道具の絵は光らせない）
        for name, glass, light in LIT:
            sc.M[name] = light_mat(sc.M[glass], light)
    else:
        for name, glass, _ in LIT:
            sc.M[name] = sc.M[glass]
    stand_small(sc, STOP, full=not sc.icon)
    for x, y, r in ((0.0, 0.0, 13.0), (-4.0, -4.0, GLOW_R), (-4.0, 4.0, GLOW_R), (4.0, -4.0, GLOW_R), (4.0, 4.0, GLOW_R)):              # 駐機場の床の淡い光（#1449）
        glow_point(x, y, 0.05, parent=sc.P, radius=r)
    B(X0 - 0.03, X1 + 0.06, Y0 - 0.06, Y1 + 0.06, 0, 0.3, "conc", name="plinth")
    # 屋根の形（奥が低く、乗り場の側へ跳ね上がって、外へ 2m 出る）
    def zt(x):
        t = (x - X0) / (X1 + 2.1 - X0)
        return 4.5 + 1.9 * t ** 1.6
    xs = [X0 - 0.15 + (X1 + 2.25 - X0) * i / 14 for i in range(15)]
    top = [(x, zt(max(x, X0))) for x in xs]
    # 壁: 妻（白）と奥。乗り場の側は全面のガラス
    body = [(X0, 0.2), (X1 - 0.12, 0.2), (X1 - 0.12, zt(X1) - 0.30)] + [(x, z - 0.30) for x, z in reversed(top) if X0 < x < X1 - 0.12] + [(X0, zt(X0) - 0.30)]
    extrude_xz(sc, "hall", body, Y0, Y1, "offwhite")
    extrude_xz(sc, "roof", [(x, z - 0.28) for x, z in top] + [(x, z) for x, z in reversed(top)], Y0 - 0.3, Y1 + 0.35, "silver")
    for k in range(0 if sc.winter else 9):              # 屋根の筋（奥から乗り場へ。冬は雪の下。置くと雪の縁から点になって出る）
        y = Y0 + 0.5 + k * 1.95
        extrude_xz(sc, "rib", [(x, z - 0.02) for x, z in top] + [(x, z + 0.07) for x, z in reversed(top)], y - 0.13, y + 0.13, "rib")
    ex = top[-1]
    B(ex[0] - 0.02, ex[0] + 0.16, Y0 - 0.32, Y1 + 0.37, ex[1] - 0.42, ex[1] + 0.06, "white", name="roofedge")
    # ガラスの正面（柱 7 本・横桟 1 本）
    gz = zt(X1) - 0.32
    B(X1 - 0.12, X1 - 0.02, Y0 + 0.25, Y1 - 0.25, 0.3, 2.75, "lit_low", name="glasslow")
    B(X1 - 0.12, X1 - 0.02, Y0 + 0.25, Y1 - 0.25, 2.75, gz, "lit_high", name="glasshigh")
    B(X1 - 0.12, X1 + 0.06, Y0 + 0.2, Y1 - 0.2, 2.65, 2.9, "white", name="transom")
    for k in range(8):
        y = Y0 + 0.2 + k * (Y1 - Y0 - 0.4) / 7
        B(X1 - 0.12, X1 + 0.10, y - 0.13, y + 0.13, 0.25, gz, "white", name="mullion")
    # 屋根を支える斜めの柱
    for y in (Y0 + 2.6, Y0 + 7.4, Y0 + 12.2):
        extrude_xz(sc, "strut", [(X1 + 0.9, 0), (X1 + 1.2, 0), (X1 + 1.85, zt(X1 + 1.7) - 0.3), (X1 + 1.5, zt(X1 + 1.5) - 0.3)], y - 0.15, y + 0.15, "white")
    # 出入口の箱（灰）と、そのひさしの前の縁（色2 を 2 段下げる。広い面を明るい段で塗ると、最初の会社の黄色が目立ちすぎる）
    for y in (Y0 + 4.95, Y0 + 9.8):
        B(X1 - 0.02, X1 + 0.75, y - 1.30, y + 1.30, 0.0, 2.36, "silver", name="porch")
        B(X1 - 0.02, X1 + 0.40, y - 1.35, y + 1.35, 2.36, 2.75, "silver", name="porchtop")
        pc(X1 + 0.40, X1 + 0.80, y - 1.35, y + 1.35, 2.36, 2.75, sub=True, shift=-2, name="porchedge")
        B(X1 + 0.75, X1 + 0.79, y - 0.95, y + 0.95, 0.05, 2.25, "lit_door", name="porchglass")
        B(X1 + 0.75, X1 + 0.82, y - 0.09, y + 0.09, 0.03, 2.26, "white", name="porchmull")
    # 妻の看板（色1 の大きな面に白い飛行機）
    pc(X0 + 0.25, X1 - 0.35, Y1, Y1 + 0.14, 0.75, 4.15, faces=("+y",), base="offwhite", name="endsign")   # 上の面まで色にすると、向き 1・3 で縁が点線になる
    plane_icon(sc, "+y", Y1 + 0.14, (X0 + X1) / 2 - 0.05, 2.45, 1.35)
    if tower:
        build_tower(sc)
    # 雪: 屋根・塔の屋根と縁・出入口の箱・笠（会社の色の面の縁は出しておく）
    lx = xs[-1] - xs[0]
    snow_sheet(sc, "sn_roof", lx, Y1 - Y0 + 0.5, lambda u, v, h: (xs[0] + u, Y0 - 0.2 + v, zt(max(xs[0] + u, X0)) + h), 0.26, edge=0.5, wave=0.35, dip=0.06)
    if sc.winter and tower:
        prism8(sc, "sn_cab", TR * 1.12, TR * 1.0, 11.93, 12.13, "snow")
        prism8(sc, "sn_cabroof", TR * 1.38, TR * 1.28, 11.73, 11.87, "snow")
    for y in (Y0 + 4.95, Y0 + 9.8):
        sc.cap(X1 + 0.12, X1 + 0.75, y - 1.35, y + 1.35, 2.75, 0.14)
    # 外の物
    bag_cart(sc, -7.5, 9.7)
    return sc.finish()
