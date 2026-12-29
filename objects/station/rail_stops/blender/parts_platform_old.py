"""1900〜1949 年の、屋根の無いホームと、待合室のあるホームの駅（#1524。「木とれんが」）の Blender モデルが共有する部品。MIT License。bpy の中だけで読み込む。

台・上屋・名板・ガス灯・ベンチは parts_rail_old.py（#1520）、向き・前後の層・奥のホームの扱いは parts_platform.py（今の駅）をそのまま使う。
屋根なし = 花の植え込みと丸い株・ベンチ・掲示の板、長さと明るさをまちまちにした敷石。待合 = 上屋に短い差し掛けを足した、れんが積みの待合室と煙突。
値は精細化のラウンドで選んだ物（docs/art-style.md の 15 章）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts_platform as P  # noqa: E402
import parts_rail_old as W  # noqa: E402
from common import light_mat  # noqa: E402
from parts import bmat  # noqa: E402

V, R, D, SN, T, Z = P.V, P.R, P.D, P.SN, W.T, W.Z
C0, C1 = D.ROOF_C
INNER, OUTER, MID = P.INNER, P.OUTER, P.MID

ROOM_A = 6.35                # 待合室の壁の半分の長さ
ROOM_C = (INNER - 0.2, 10.95)
LEAN_A = 6.6                 # 差し掛けの屋根の半分の長さ（飾り板の波 3 つ分。上屋の飾り板が波の切れ目で終わる）
LEAN_C = (9.80, 11.25)       # 差し掛けの屋根の、上屋の軒の下の端・軒の先（短く急にして、奥の向きで軒の線が上屋の軒に重なる）
LEAN_Z = (3.50, 2.72)        # その高さ
base = W.flags_row


# ---- 屋根なしの敷石 ----
def mixed_flags(k, a0, a1, end, r0, r1, z, r, n=12):
    """升の端の石は上屋のある駅と同じ並びのまま、中の石の長さ・明るさをまちまちにし、所々を細い 2 枚に割る（目地はどの列も続く）。"""
    h = D.TILE / n / 2
    if "flag3" not in k.M:
        k.M["flag3"] = bmat("p_flag3", (0.390, 0.365, 0.310), k.sc.P, rough=0.9, spec=0.15, noise=(1.4, 0.05))
        k.M["flag4"] = bmat("p_flag4", (0.290, 0.272, 0.234), k.sc.P, rough=0.9, spec=0.15, noise=(1.4, 0.05))
        if k.sc.snow:
            k.sc.M.update(flag3=k.M["flag3"], flag4=k.M["flag4"])
            c = D.PLATFORM_C[1] - 2.6
            k.sc.swept(("flag3", "flag4"), ((D.PLATFORM_C[0], 0.0), (c - 0.5, 0.0), (c + 0.2, 1.0), (D.PLATFORM_C[1], 1.0)))
    odd = r % 2
    lim = 11 if odd else 10                       # 中の範囲（h の数。外の石は W.flags_row のまま）
    lens = ((3, 2, 4, 2, 3, 2, 4), (2, 4, 3, 2, 3, 4, 2, 2), (4, 2, 2, 3, 2, 4, 3), (2, 3, 4, 2, 4, 2, 3, 2), (3, 4, 2, 3, 2, 2, 4))[r]
    base(k, a0, min(a1, -lim * h), -lim * h - 0.07, r0, r1, z, r, n)
    base(k, max(a0, lim * h), a1, end, r0, r1, z, r, n)
    at = -lim
    for i, w in enumerate(lens):
        lo, hi = at * h, (at + w) * h
        at += w
        if lo >= a1 or hi <= a0:
            continue
        lo, hi = max(lo, a0), min(hi, a1)
        q = (i * 7 + r * 11 + i * r * 3) % 9
        m = ("flag0", "flag3", "flag1", "flag2", "flag4", "flag0", "flag1", "flag3", "flag2")[q]
        cut = (r0 + r1) / 2 if (i + 2 * r) % 4 == 1 and r < 4 else None
        for e0, e1, mm in (((r0, cut - 0.035, m), (cut + 0.035, r1, "flag1" if m != "flag1" else "flag4")) if cut else ((r0, r1, m),)):
            k.sc.B(lo, hi - 0.10, e0, e1, z, z + 0.012, k.M[mm], name="flag")
    assert at == lim, (r, at)


def platform(s, k, kind):
    if kind == "open":
        W.flags_row = mixed_flags
    W.platform(s, k)
    W.flags_row = base


# ---- 屋根なし ----
def bench(k, a, c, face, half=1.5):
    W.bench(k, a, c, face, half)
    lo, hi = sorted((c - face * 0.28, c - face * 0.43))        # 雪: 座る所は払ってあり、背の上にだけ残る
    k.cap(a - half, a + half, lo, hi, Z + 1.15, 0.7, 0.0)


def lamp(s, k, a, foot):
    W.lamp(s, k, a, foot)
    q = D.TRAIN_EDGE_C - 0.95
    k.cap(a - 0.30, a + 0.30, q - 0.30, q + 0.30, Z + 3.35, 0.7, 0.0)


def planter(s, k):
    """長い花の植え込みと、真ん中の丸く刈った株。雪の日は株ごとに丸く載り（葉の緑が下に残る）、縁石にも載る。"""
    h = 2.5
    old, s.M["coping"] = s.M["coping"], k.M["curb"]
    s.planter(-h, h, MID - 0.72, MID + 0.72, Z)
    s.M["coping"] = old
    if not s.snow:                                  # 花は両側に（奥のホームでは c の小さい側が見える）
        for i, a in enumerate((-2.1, -1.3, 1.3, 2.1)):
            for j, c in enumerate((MID - 0.46, MID + 0.46)):
                k.B(a - 0.17, a + 0.17, c - 0.15, c + 0.15, Z + 0.46, Z + 0.86, s.M["flower_r" if (i + j) % 2 else "flower_y"], bevel=0.08, name="flower")
    s.leaf(0.0, MID, Z + 0.62, 0.66, 1.25)
    k.cap(-0.42, 0.42, MID - 0.42, MID + 0.42, Z + 1.62, 0.9, 0.0)
    if s.snow:
        for a in (-1.2, -0.4, 0.4, 1.2):
            k.ball(a, MID, Z + 0.94, 0.33, SN.material(k.P))
        for e in (MID - 0.63, MID + 0.63):
            k.cap(-h, h, e - 0.10, e + 0.10, Z + 0.42, 0.6, 0.0)


def open_fixtures(s, k):
    foot = s.foot if s.far else 0.0
    W.name_board(s, k, -3.3, foot)
    for a in (D.TRAIN_LAMP_A, D.TRAIN_LAMP_A + D.TILE / 2):     # 13.2m ごと
        lamp(s, k, a, foot)
    planter(s, k)
    for a in (-4.6, 4.6):
        for face in (1, -1):
            bench(k, a, MID + face * 0.45, face)
    W.bills(k, 7.5, 12.6, 0.75, 1.2, 0.85)
    k.cap(6.7, 8.3, 12.53, 12.67, Z + 2.05, 0.7, -0.03)


# ---- 待合室 ----
def lean_z(c):
    (cr, ce), (zr, ze) = LEAN_C, LEAN_Z
    return zr + (ze - zr) * (c - cr) / (ce - 0.24 - cr)


def lean_roof(k):
    """上屋の軒から外へ続く、差し掛けのスレートの屋根。軒の帯と両端の破風板は会社の色1。"""
    (cr, c1), (zr, ze), L = LEAN_C, LEAN_Z, LEAN_A
    ce = c1 - 0.24
    k.along([(cr, zr - 0.10), (ce, ze - 0.10), (ce, ze), (cr, zr)], -L + 0.05, L - 0.05, "soffit", "leandeck")
    W.slates(k, -L + 0.05, L - 0.05, ce, ze, cr, zr, 3)
    W.valance(k, -L, L, c1 - W.RIM, c1, ze, teeth=False)
    for a0, a1 in ((-L, -L + W.RIM), (L - W.RIM, L)):
        k.along([(c1 - 0.02, ze - 0.14), (c1 - 0.02, ze + 0.09), (cr - 0.05, zr + 0.11), (cr - 0.05, zr - 0.20)], a0 + 0.01, a1 - 0.01, None, "leanbarge", (False, 0.0))
    k.B(-L + W.RIM, L - W.RIM, cr - 0.03, cr + 0.22, zr - 0.10, max(zr + 0.06, 3.70), "strip", name="flashing")
    u = (C1 - C0) / 2 - W.RIM + 0.06
    for a in (-W.STRIP / 2, W.STRIP / 2):           # 棟から軒への鉛の押さえ（上屋の並びのまま、差し掛けの軒まで）
        k.beam((a, MID + u, W.EAVE + 0.06), (a, MID, W.RIDGE + 0.06), 0.22, 0.12, "strip", name="strip")
        k.beam((a, ce, ze + 0.06), (a, cr, zr + 0.06), 0.22, 0.12, "strip", name="strip")
    if k.snow:
        SN.sheet(k.P, (cr + 0.02, c1 + 0.06), (-L - 0.10, L + 0.10), lambda c, a: (*k.xy(a, c), lean_z(c) + 0.08), 0.20, (False,) * 4, step=0.12, name="snowlean")


def shed_roof(s, k):
    """上屋（parts_rail_old.joined_gable と同じ形とつなぎ）に、待合室の差し掛けを足した屋根と柱。"""
    a0 = -D.TRAIN_ROOF_END if s.north else -T
    a1 = D.TRAIN_ROOF_END if s.south else T + W.OVER
    snow = (a0 - (0.12 if s.north else 0.0), a1 + (0.12 if s.south else 0.0))
    W.gable(k, a0, a1, C0, C1, W.EAVE, W.RIDGE, (s.north, True), snow=snow, finials=(s.north, s.south),
            eaves=([(a0, a1)], [(a0, -LEAN_A), (LEAN_A, a1)]))
    W.frame(k, (INNER, OUTER), a0, a1, (D.TRAIN_POST_A[0], D.TRAIN_POST_A[3]))
    lean_roof(k)


def sash(k, face, p, u, z, w, h, lit=(False, True), stone=True):
    """白い枠の上げ下げ窓（上下 2 枚のガラス）と石のまぐさ・敷居。lit = 夜に灯すか（下・上の段）。"""
    f = 0.21
    l, r = u - w / 2, u + w / 2
    k.on(face, p, l, r, -0.05, 0.02, z, z + h * 0.52, light_mat(k.M["glass"], "window") if lit[0] else "glass", "glass")
    k.on(face, p, l, r, -0.05, 0.02, z + h * 0.52, z + h, light_mat(k.M["glass_hi"], "window") if lit[1] else "glass_hi", "glass")
    for q in (l - f, r):
        k.on(face, p, q, q + f, -0.04, 0.08, z, z + h, "cream", "frame")
    k.on(face, p, l, r, -0.04, 0.06, z + h * 0.52 - 0.09, z + h * 0.52 + 0.09, "cream", "meeting")
    k.on(face, p, l - f, r + f, -0.04, 0.09, z + h, z + h + 0.20, "stone" if stone else "cream", "head")
    k.on(face, p, l - f - 0.06, r + f + 0.06, -0.04, 0.17, z - 0.20, z, "stone" if stone else "cream", "sill")
    k.on(face, p, u - 0.08, u + 0.08, -0.04, 0.05, z, z + h, "cream", "bar")


def door(k, face, p, u, w, h, leafs=1):
    """白い枠の板戸。"""
    f = 0.21
    k.plank_door(face, p, u, Z + 0.04, w, h, rail=False, leafs=leafs)
    for q in (u - w / 2 - f, u + w / 2):
        k.on(face, p, q, q + f, -0.04, 0.16, Z, Z + h + 0.04, "cream", "doorframe")
    k.on(face, p, u - w / 2 - f, u + w / 2 + f, -0.04, 0.17, Z + h + 0.04, Z + h + 0.25, "cream", "doorhead")


def room(s, k):
    L, (c0, c1) = ROOM_A, ROOM_C
    k.B(-L - 0.07, L + 0.07, c0 - 0.07, c1 + 0.07, Z, Z + 0.30, "curb", name="plinth")
    zo = lean_z(c1) - 0.08
    k.along([(c0, Z + 0.30), (c1, Z + 0.30), (c1, zo), (LEAN_C[0], LEAN_Z[0] - 0.12), (c0, W.EAVE - 0.16)], -L, L, "brick", "roomwall")
    near = k.turned(lambda a, c: (a, -c))           # 線路の側の壁（c の小さい側を向く）
    # 線路と反対の側・線路の側の窓と戸（a の位置）。線路の側の戸は 2 つ。夜は窓の上の段と戸の上の明かり窓だけ灯す
    for u in (-4.65, -1.55, 1.55, 4.65):
        sash(k, "c", c1, u, Z + 0.48, 1.15, 0.80)
    for u in (-5.0, 0.0, 5.0):
        sash(near, "c", -c0, u, Z + 0.72, 1.15, 1.10)
    for u in (-2.5, 2.5):
        door(near, "c", -c0, u, 1.5, 1.85, 2)
        near.on("c", -c0, u - 0.75, u + 0.75, -0.04, 0.06, Z + 2.10, Z + 2.42, light_mat(k.M["glass_hi"], "window"), "fanlight")
        near.on("c", -c0, u - 0.96, u + 0.96, -0.04, 0.12, Z + 2.42, Z + 2.56, "cream", "fanhead")
    s.glow(0.0, INNER - 0.9, Z)                     # 扉の前の床の灯り（2 つの戸の間に 1 つ）
    door(k, "a", L, 7.0, 1.15, 1.80)                # a の大きい側の妻（どの向きでも画面に出る）
    sash(k, "a", L, 9.6, Z + 0.72, 1.15, 0.90)
    chimney(k, 1.65, 8.9)


def chimney(k, a, c, h=0.42, top=5.75):
    k.B(a - h, a + h, c - h, c + h, W.EAVE, top, "pier", name="chimney")
    k.B(a - h - 0.10, a + h + 0.10, c - h - 0.10, c + h + 0.10, top - 0.10, top + 0.14, "stone", name="chimneycap")
    k.cyl(a, c, top + 0.14, top + 0.52, 0.20, "crate2", name="pot")
    k.cap(a - h - 0.10, a + h + 0.10, c - h - 0.10, c + h + 0.10, top + 0.14, 0.8, 0.03)


def wait_fixtures(s, k):
    foot = s.foot if s.far else 0.0
    shed_roof(s, k)
    room(s, k)
    W.name_board(s, k, D.TRAIN_POST_A[3], foot)     # 今の待合と同じ所（待合室の窓の前を空ける）
    W.lamp(s, k, foot=foot)
    for a in (-8.2, 8.2):
        W.bench(k, a, OUTER + 0.1, 1, 1.0)
        W.bench(k, a, INNER - 0.1, -1, 1.0)
    if s.south:
        W.clock(s, k)


# ---- 組み立て ----
def side(s, k, kind, far):
    """片側のホームと上の物（層の分け方は parts_platform.side と同じ）。"""
    s.at(far, "b")
    platform(s, k, kind)
    if not far:
        s.at(False, "f", 0.3)
    if kind == "open":
        open_fixtures(s, k)
        s.neighbors(lambda: open_fixtures(s, k))     # 屋根が無いので、隣の升の影も屋根の無い物にする
    else:
        wait_fixtures(s, k)
        s.neighbors(lambda: W.joined_gable(s, k))


def build_one(kind, variant):
    s = P.OneSide(variant)
    side(s, W.RailKit(s), kind, s.one_far)
    return s.finish()


def build_both(kind, variant):
    s = P.Tile(variant)
    k = W.RailKit(s)
    side(s, k, kind, True)
    side(s, k, kind, False)
    return s.finish()
