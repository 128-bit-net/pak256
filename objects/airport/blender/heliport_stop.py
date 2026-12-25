"""ヘリポートの乗り場（pak256_heliport_stop）のモデル: 待合の小屋・吹き流し・照明の柱・消火の箱と、停まる円（#1075 の案。#1081）。MIT License。
会社の色は、小屋の屋根の縁と妻の H の看板（色1）と、戸の上のひさし（色2。段を下げて控えめに）。変種は parts_airport.py（ヘリの上に描く物は無いので、層は全部 = 後ろの絵）。
建物は駅の決まりどおり脇の奥の辺に寄せる（向き 0 と 2、1 と 3 で同じ）。停まる円と誘導の線だけが、向きごとに違う。
夜の灯り: 小屋の窓と戸（重ねる灯り）と、照明の灯具と吹き流しの柱の頭（不透明の置き換え）。地面に光は落とさない。
"""
import math

from common import G, light_mat, mat
from parts_airport import PLACE_EDGE, T, Site, bag_cart, extrude_xz, flat, rect, snow_sheet, uv, variants
from parts import _make_consistent, bmat, mesh_obj

CELL, ORIGIN_Y = 256, 192
VARIANTS = variants("a")
PAINT = (0.045, 0.115, 0.26)        # 道具の絵の、会社の色の面の色（空港の駅と同じ青）
HOLD = (0.50, 0.50, 0.984, 0.984)  # 機体の基準点（胴の真ん中）が止まる所（つながる辺からの距離。升。ゲームの画面で測った）
AHEAD = 2.16                       # 基準点から、そりの中心（2.47m）と回転翼の軸（1.85m）の間までの、前への距離（m）
STOP = tuple(h + AHEAD / 26.4 for h in HOLD)   # 停まる円の中心（つながる辺からの距離。1 を超えると升の外。案 B）
R0, R1 = 5.0, 5.6                  # 停まる円の線の内側・外側の半径（m）
X0, X1, Y0, Y1 = -12.8, -9.3, -0.6, 9.4   # 待合の小屋（奥行き 3.5m・長さ 10m）。軒の先まで、回転翼（半径 7m）の外に置く
EAVE = 1.25                        # 乗り場の側の軒の出（m）
PAD, FILLET, KERB = 6.6, 1.8, 0.30   # 升の外へ張り出す舗装: 半径・升の辺とのすみの丸み・縁石の幅（m）
BAYS = 5                           # 正面のガラスの区切り
DOOR = 2                           # 戸のある区切り（北から数えて 0 始まり）
SOCK = (-10.9, -9.9, 7.4)          # 吹き流しの柱 (x, y, 高さ)
WIND = (math.cos(math.radians(-20)), math.sin(math.radians(-20)))   # 吹き流しのなびく向き（ゲームの x・y。どの向きの駅でも同じ）
# 光るガラス: (材質の名前, 元のガラス, 灯り)
LIT = (("lit_low", "glass", "warm_dim"), ("lit_high", "glass_hi", "warm_dim"), ("lit_door", "glass_hi", "warm"))


# ---------- 地面 ----------
def clipped(pts, y0):
    """多角形 pts の y >= y0 の部分（円の、升からはみ出す分を切る）。"""
    out = []
    for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
        if ya >= y0:
            out.append((xa, ya))
        if (ya >= y0) != (yb >= y0):
            out.append((xa + (xb - xa) * (y0 - ya) / (yb - ya), y0))
    return out


def circle(cy, r, n=96):
    return [(r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def pad_outline(cy, r, f, n=64):
    """升の手前の辺（y = -T）から張り出す丸い舗装の輪郭。中心 (0, cy)・半径 r で、升の辺とのすみは半径 f で丸める。"""
    fy = -T - f                                        # すみの丸みの中心の y
    fx = math.sqrt((r + f) ** 2 - (fy - cy) ** 2)
    a0 = math.atan2(fy - cy, fx)                       # 丸い舗装と、すみの丸みの接する向き
    k = n // 4
    right = [(fx + f * math.cos(t), fy + f * math.sin(t)) for t in (math.pi / 2 + (math.pi / 2 + a0) * i / k for i in range(k + 1))]
    arc = [(r * math.cos(t), cy + r * math.sin(t)) for t in (a0 - (math.pi + 2 * a0) * i / n for i in range(1, n))]
    return right + arc + [(-x, y) for x, y in reversed(right)]


def bulge(sc, cy):
    """升の外へはみ出す円の下の舗装。縁石で縁を締め、目地は升の中の目地の続きに引く。"""
    out, inn = pad_outline(cy, PAD, FILLET), pad_outline(cy, PAD - KERB, FILLET + KERB)
    flat(sc, out, 0.0, "curb", "kerb")
    flat(sc, inn, 0.004, "pave", "pave")
    for (xa, ya), (xb, yb), (xc, yc), (xd, yd) in zip(inn, inn[1:], pad_outline(cy, PAD - KERB - 0.14, FILLET + KERB + 0.14)[1:], pad_outline(cy, PAD - KERB - 0.14, FILLET + KERB + 0.14)):
        flat(sc, [(xa, ya), (xb, yb), (xc, yc), (xd, yd)], 0.010, "pavejoint", "kerbjoint")
    for x in (uv(1 / 3), uv(2 / 3)):                   # 升の中の縦の目地の続き
        rect(sc, x - 0.1, x + 0.1, cy - math.sqrt((PAD - KERB) ** 2 - x * x), -T, 0.012, "pavejoint")


def disc(sc, cy, r, z, m, lo):
    flat(sc, clipped(circle(cy, r), lo), z, m, "disc")


def ring(sc, cy, r0, r1, z, m, lo):
    a, b = circle(cy, r0), circle(cy, r1)
    n = len(a)
    for i in range(n):
        j = (i + 1) % n
        pts = clipped([a[i], b[i], b[j], a[j]], lo)
        if len(pts) >= 3:
            flat(sc, pts, z, m, "ring")


def ground(sc):
    """升の端までの舗装・目地と、停まる円・つながる辺からの誘導の線。"""
    lo, hi = (uv(0.02), uv(0.98)) if sc.icon else (-T, T)
    sc.M["spot"] = bmat("hp_spot", (0.300, 0.288, 0.254), sc.P, rough=0.95, spec=0.15, noise=(0.5, 0.04))
    rect(sc, lo, hi, lo, hi, 0.0, "pave", "pave")
    cy = uv(1 - STOP[sc.layout])
    if cy - R1 < -T:                                   # 出口の辺で止まる向き: 円を切らずに、升の外へ舗装を張り出す
        bulge(sc, cy)
        lo = cy - PAD
    disc(sc, cy, R1 - 0.1, 0.006, "spot", lo)          # 円の中は少し暗い舗装（明るい舗装の上で黄色の線を読ませる）
    for t in (1 / 3, 2 / 3):
        rect(sc, uv(t) - 0.1, uv(t) + 0.1, -hi, hi, 0.012, "pavejoint")
        rect(sc, -hi, hi, uv(t) - 0.1, uv(t) + 0.1, 0.018, "pavejoint")
    ring(sc, cy, R0, R1, 0.028, "yellow", lo)
    disc(sc, cy, 0.8, 0.028, "yellow", lo)             # 基準点の止まる所
    rect(sc, -0.42, 0.42, cy + R1 - 0.05, hi, 0.036, "yellow", "lead")


def on_site(sc, *a):
    """建物と一緒に回す地面の印。"""
    rect(sc, *a).parent = sc.P


def walkway(sc):
    """小屋の前の歩く所と、停まる円の側への横断の印。"""
    sc.M["walk"] = bmat("hp_walk", (0.42, 0.25, 0.15), sc.P, rough=0.9, spec=0.15, noise=(1.2, 0.05))
    sc.M["paint"] = mat("hp_white", (0.74, 0.74, 0.72), rough=0.8)
    on_site(sc, X1 + 0.35, X1 + 1.95, Y0 - 0.1, Y1 + 0.1, 0.030, "walk", "walkway")
    on_site(sc, X1 + 1.95, X1 + 2.13, Y0 - 0.1, Y1 + 0.1, 0.034, "paint", "walkedge")
    y = door_y() if sc.layout < 2 else Y1 - 1.6        # 出口の辺で止まる向きは、円に近い端へ寄せる
    for k in range(4):
        on_site(sc, X1 + 2.4, X1 + 3.7, y - 1.75 + k * 0.98, y - 1.19 + k * 0.98, 0.030, "paint", "zebra")


# ---------- 待合の小屋 ----------
def bay(k):
    """正面の区切り k の柱の y。"""
    return Y0 + 0.2 + k * (Y1 - Y0 - 0.4) / BAYS


def door_y():
    return (bay(DOOR) + bay(DOOR + 1)) / 2


def zt(x):
    """屋根の上面（奥が低く、乗り場の側へ跳ね上がる。空港の駅と同じ系統）。"""
    t = (max(x, X0) - X0) / (X1 + EAVE - X0)
    return 3.3 + 1.15 * t ** 1.5


def hut(sc):
    B, pc = sc.B, sc.pc
    for name, glass, light in LIT:
        sc.M[name] = sc.M[glass] if sc.icon else light_mat(sc.M[glass], light)
    B(X0 - 0.05, X1 + 0.33, Y0 - 0.15, Y1 + 0.15, 0, 0.22, "conc", name="plinth")
    xs = [X0 - 0.3 + (X1 + EAVE - X0 + 0.3) * i / 12 for i in range(13)]
    top = [(x, zt(x)) for x in xs]
    wall = [(X0, 0.2), (X1 - 0.12, 0.2), (X1 - 0.12, zt(X1) - 0.25)] + [(x, z - 0.25) for x, z in reversed(top) if X0 < x < X1 - 0.12] + [(X0, zt(X0) - 0.25)]
    extrude_xz(sc, "hall", wall, Y0, Y1, "offwhite")
    extrude_xz(sc, "roof", [(x, z - 0.24) for x, z in top] + list(reversed(top)), Y0 - 0.45, Y1 + 0.45, "silver")
    for k in range(0 if sc.winter else 6):             # 屋根の筋（冬は雪の下）
        y = Y0 + 0.55 + k * 1.78
        extrude_xz(sc, "rib", [(x, z - 0.02) for x, z in top] + [(x, z + 0.07) for x, z in reversed(top)], y - 0.13, y + 0.13, "rib")
    # 屋根の縁 = 色1（乗り場の側と、手前の妻）
    ex, ez = top[-1]
    pc(ex - 0.02, ex + 0.16, Y0 - 0.48, Y1 + 0.60, ez - 0.46, ez + 0.08, name="fascia")
    sc.company(extrude_xz(sc, "gable", [(x, z - 0.46) for x, z in top[:-1] + [(ex - 0.03, ez)]] + [(x, z + 0.07) for x, z in [(ex - 0.03, ez)] + top[-2::-1]],
                          Y1 + 0.45, Y1 + 0.58, "under"), faces=("+y",))
    # 正面: 腰の壁・2 段のガラス・桟
    gz, mid = zt(X1) - 0.28, 2.62
    d0, d1 = bay(DOOR), bay(DOOR + 1)
    for a, b in ((Y0 + 0.2, d0), (d1, Y1 - 0.2)):
        B(X1 - 0.12, X1 + 0.02, a, b, 0.2, 0.75, "silver2", name="sill")
        B(X1 - 0.12, X1 - 0.02, a, b, 0.75, mid, "lit_low", name="glasslow")
    B(X1 - 0.12, X1 - 0.02, Y0 + 0.2, Y1 - 0.2, mid, gz, "lit_high", name="glasshigh")
    B(X1 - 0.12, X1 + 0.05, Y0 + 0.2, Y1 - 0.2, mid - 0.10, mid + 0.10, "white", name="transom")
    for k in range(BAYS + 1):
        B(X1 - 0.12, X1 + 0.08, bay(k) - 0.12, bay(k) + 0.12, 0.2, gz, "white", name="mullion")
    # 出入口: 銀の枠にガラスの戸 2 枚。上に小さいひさし = 色2
    y = door_y()
    B(X1 - 0.10, X1 + 0.16, d0 + 0.02, d1 - 0.02, 0.2, mid - 0.02, "silver", name="doorframe")
    for a, b in ((y - 0.80, y - 0.08), (y + 0.08, y + 0.80)):
        B(X1 + 0.10, X1 + 0.20, a, b, 0.26, mid - 0.16, "lit_door", name="doorglass")
    pc(X1 + 0.03, X1 + 0.65, y - 1.25, y + 1.25, mid + 0.02, mid + 0.36, sub=True, shift=-2, name="canopy")
    # 手前の妻: 色1 の板に白い H
    pc(X0 + 0.35, X1 - 0.35, Y1, Y1 + 0.13, 0.55, 2.95, faces=("+y",), base="offwhite", name="sign")
    cx = (X0 + X1) / 2
    for x in (cx - 0.62, cx + 0.62):
        B(x - 0.18, x + 0.18, Y1 + 0.10, Y1 + 0.19, 0.90, 2.60, "white", name="signH")
    B(cx - 0.44, cx + 0.44, Y1 + 0.10, Y1 + 0.18, 1.57, 1.93, "white", name="signHbar")
    # 屋根の空調
    zb = zt(X0 + 1.1)
    B(X0 + 0.5, X0 + 1.7, Y0 + 1.0, Y0 + 2.6, zb - 0.2, zb + 0.75, "coping", bevel=0.05, name="ac")
    if not sc.winter:
        sc.C(X0 + 1.1, Y0 + 1.8, zb + 0.77, 0.42, 0.06, "z", "dark", name="acfan")
    sc.cap(X0 + 0.5, X0 + 1.7, Y0 + 1.0, Y0 + 2.6, zb + 0.76, 0.2)
    # 腰掛け（戸の両側の窓の下）
    for a in (bay(0) + 0.35, bay(BAYS - 1) - 1.35):
        B(X1 + 0.36, X1 + 0.80, a, a + 2.1, 0.40, 0.55, "wood", name="bench")
        for q in (a + 0.25, a + 1.85):
            B(X1 + 0.42, X1 + 0.74, q - 0.08, q + 0.08, 0.0, 0.40, "steel", name="benchleg")
    snow_sheet(sc, "sn_roof", xs[-1] - xs[0] - 0.06, Y1 - Y0 + 0.86, lambda u, v, h: (xs[0] + u, Y0 - 0.43 + v, zt(xs[0] + u) + h), 0.28, edge=0.45, wave=0.3, dip=0.06)


# ---------- 外の物 ----------
def windsock(sc):
    """吹き流し: 白い柱と、橙と白の 5 段の筒。柱の頭に赤い灯。"""
    x, y, h = SOCK
    sc.M["sock_o"] = mat("hp_orange", (0.80, 0.20, 0.025), rough=0.8)
    sc.M["sock_w"] = mat("hp_sockw", (0.80, 0.80, 0.78), rough=0.8)
    sc.C(x, y, 0.15, 0.55, 0.3, "z", "conc", name="sockfoot")
    sc.C(x, y, h / 2, 0.14, h, "z", "white", verts=12, name="sockpole")
    d = WIND if sc.layout % 2 == 0 else WIND[::-1]     # 向き 1・3 は x と y を入れ替えて置くので、先に入れ替えておく
    n, m, ln = 5, 18, 3.9

    def hoop(t):
        r = 0.66 - 0.30 * t
        cx, cy, cz = x + d[0] * (0.25 + ln * t), y + d[1] * (0.25 + ln * t), h - 0.50 - 0.8 * t * t
        return [(cx - d[1] * r * math.cos(a), cy + d[0] * r * math.cos(a), cz + r * math.sin(a)) for a in (2 * math.pi * k / m for k in range(m))]
    for i in range(n):
        v = [G(*p) for p in hoop(i / n) + hoop((i + 1) / n)]
        f = [(k, (k + 1) % m, m + (k + 1) % m, m + k) for k in range(m)] + [tuple(range(m)), tuple(reversed(range(m, 2 * m)))]
        o = mesh_obj("sock", v, f, sc.M["sock_o" if i % 2 == 0 else "sock_w"], sc.P)
        _make_consistent(o)
        for p in o.data.polygons:
            p.use_smooth = len(p.vertices) == 4
    sc.M["beacon"] = mat("hp_red", (0.45, 0.035, 0.03), rough=0.5)
    sc.C(x, y, h + 0.2, 0.27, 0.42, "z", sc.lit("beacon", "tail"), verts=12, name="beacon")


def flood(sc, x, y, h=6.8):
    """照明の柱（灯具 2 つが乗り場を向く）。"""
    B = sc.B
    B(x - 0.4, x + 0.4, y - 0.4, y + 0.4, 0, 0.35, "conc", name="floodfoot")
    sc.C(x, y, h / 2, 0.15, h, "z", "steel_lt", verts=12, name="floodpole")
    B(x - 0.12, x + 0.12, y - 1.2, y + 1.2, h - 0.12, h + 0.10, "steel_lt", name="floodbar")
    for s in (-0.8, 0.8):
        B(x - 0.10, x + 0.42, y + s - 0.48, y + s + 0.48, h - 0.50, h + 0.22, "steel", name="floodcase")
        B(x + 0.40, x + 0.46, y + s - 0.36, y + s + 0.36, h - 0.40, h + 0.12, sc.lit("lamp", "lamp"), name="floodface")
        sc.cap(x - 0.08, x + 0.40, y + s - 0.46, y + s + 0.46, h + 0.22, 0.16)


def firebox(sc, x, y):
    """赤い消火の箱（白い印と、上の笠）。"""
    B = sc.B
    B(x - 0.5, x + 0.5, y - 0.75, y + 0.75, 0.0, 0.14, "conc", name="firefoot")
    B(x - 0.45, x + 0.45, y - 0.68, y + 0.68, 0.14, 1.45, "red", name="firebox")
    B(x - 0.52, x + 0.52, y - 0.76, y + 0.76, 1.45, 1.60, "red", name="firelid")
    B(x + 0.43, x + 0.49, y - 0.40, y + 0.40, 0.55, 1.10, "white", name="firemark")
    B(x - 0.28, x + 0.28, y + 0.66, y + 0.72, 0.55, 1.10, "white", name="firemark")
    sc.cap(x - 0.52, x + 0.52, y - 0.76, y + 0.76, 1.60, 0.18)


def build(variant):
    sc = Site(variant, PLACE_EDGE, PAINT)
    ground(sc)
    walkway(sc)
    hut(sc)
    windsock(sc)
    flood(sc, -11.8, 11.6)
    firebox(sc, -9.5, -2.4)
    bag_cart(sc, -11.5, -4.6)
    return sc.finish()
