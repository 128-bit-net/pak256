"""1900〜1949 年の行き止まりの駅（pak256_train_station_terminus_wood。#1520）の Blender モデル。MIT License。

向き 0〜3・前後の層・車止めと建物（hall）の場所・列車の先頭を隠す作りは、今の駅（train_station_terminus.py）と同じ。
屋根は、ホームに沿う 2 本の切妻が、回り込みの切妻（棟は線路に直交。升の幅いっぱいで、隣の行き止まりの駅とつながる）に谷でぶつかり、真ん中に時計のある妻が立つ。
e = 升の中心から線路の終わりの側へ測った a。寸法は layout.py の TERM_*。部品は parts_rail_old.py。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_variants as V  # noqa: E402
import parts_rail_old as W  # noqa: E402

VARIANTS = V.variants(4)
CELL, ORIGIN_Y = 256, 192
T, Z, D = V.T, V.Z, V.D
HEAD, BAR = D.TERM_HEAD, D.TERM_ROOF_E
HALL, HALL_C = D.TERM_HALL_E, D.TERM_HALL_C
GABLE = D.TERM_GABLE[0]
APEX = D.TERM_GABLE[1] - 0.24       # 棟の鉛の上端が、今の切妻の棟の高さに収まる
EAVE, RIDGE = W.EAVE, W.RIDGE
CREST = sum(BAR) / 2                # 回り込みの屋根の棟の e


def head_floor(s, k):
    """線路の終わりを回り込む床。両側のホームの敷石の内側の端までを埋める。"""
    M, e_box = k.M, k.turned(lambda e, c: (s.head * e, c)).B
    q = D.PLATFORM_C[0] + 0.75
    e_box(HEAD + 0.12, T, -q + 0.6, q - 0.6, 0.0, Z - 0.18, "wallbrick", name="body")
    e_box(HEAD + 0.3, T - 0.01, -3.3, 3.3, -0.2, 0.0, s.M["plat_side"], name="skirt")      # 線路の絵の道床の端が、床の下に点で出ないように
    e_box(HEAD + 0.7, T, -q, q, Z - 0.18, Z, "flag0", name="slab")
    e_box(HEAD, HEAD + 0.75, -q, q, Z - 0.18, Z, "curb", name="coping")
    e_box(HEAD + 0.75, HEAD + 0.84, -q, q, Z, Z + 0.008, "joint", name="joint")
    e0, n = HEAD + 0.84, 5
    w = (T - e0) / n
    for i in range(n):
        for j in range(-1, 3):
            c0, c1 = max(-q, (j - 1 + i % 2 / 2) * 2.2), min(q, (j + i % 2 / 2) * 2.2)
            if c1 - c0 > 0.1:
                e_box(e0 + i * w, e0 + (i + 1) * w - (0.07 if i < n - 1 else 0.0), c0, c1 - 0.07, Z, Z + 0.012, f"flag{(i * 2 + j) % 3}", name="flag")


def buffer_stop(s, k):
    """木の車止め: 枕木を積んだ枠に土を詰めた台・赤い梁・鉄の受け・赤い灯。線路の絵の車止めを覆う大きさ。"""
    M, h = k.M, s.head
    e_box = k.turned(lambda e, c: (h * e, c)).B
    e_box(5.62, 6.88, -1.42, 1.42, -0.3, 1.02, "plinth", name="bufferfill")
    for i in range(4):                                  # 積んだ枕木
        z = -0.02 + i * 0.29
        e_box(5.55, 5.80, -1.5, 1.5, z, z + 0.24, "timber", name="bufferlog")
        e_box(6.70, 6.95, -1.5, 1.5, z, z + 0.24, "timber", name="bufferlog")
        for c0, c1 in ((-1.5, -1.25), (1.25, 1.5)):
            e_box(5.82, 6.68, c0, c1, z, z + 0.24, "oak", name="bufferlog")
    e_box(5.82, 6.68, -1.23, 1.23, 1.02, 1.12, "batten", name="buffertop")
    e_box(5.25, 5.55, -1.65, 1.65, 0.85, 1.6, s.M["red"], name="bufferbeam")
    for c in (-1.45, 0.0, 1.45):
        e_box(5.22, 5.58, c - 0.09, c + 0.09, 0.82, 1.63, "iron", name="bufferstrap")
    for c in (-1.15, 1.15):                             # 梁を支える斜めの木
        k.beam((h * 5.65, c, 1.30), (h * 6.80, c, 0.95), 0.2, 0.22, "timber", name="bufferstay")
    for c in (-0.78, 0.78):
        s.rod(h * 5.12, c, 1.2, 0.18, 0.4, "a", M["iron"], verts=16, name="bufferrod")
        s.rod(h * 4.96, c, 1.2, 0.36, 0.14, "a", s.M["steel"], verts=20, name="bufferhead")
    e_box(6.05, 6.35, -0.14, 0.14, 1.1, 2.0, "timber", name="lamppost")
    e_box(5.95, 6.45, -0.36, 0.36, 1.95, 2.65, "iron", bevel=0.05, name="lampbox")
    e_box(6.02, 6.38, -0.24, 0.24, 2.65, 2.80, "iron", name="lampcap")
    s.rod(6.46 * h if h > 0 else -5.94, 0.0, 2.30, 0.25, 0.06, "a", V.light_mat(s.M["red"], "tail"), verts=20, name="redlamp")
    s.cap(*sorted((h * 5.7, h * 6.8)), -1.35, 1.35, 1.12, 0.05, 0.8)
    s.cap(*sorted((h * 5.95, h * 6.45)), -0.36, 0.36, 2.78, 0.02, 0.6)


def leg_roof(s, k):
    """ホームに沿う屋根。開いた側（線路の来る側）は片側の駅と同じ継ぎ方、反対の側は回り込みの屋根の棟の下まで差し込む（斜面の交わりが谷になる）。"""
    h = s.head
    c0, c1 = D.ROOF_C
    if h < 0:
        a0, a1, ends = -CREST, T + W.OVER, (False, True)
        eave = (-BAR[0] - 0.1, a1)
    else:
        a0, a1, ends = -T, CREST, (False, False)
        eave = (a0, BAR[0] + 0.1)
    if h < 0 and not s.far and s.layer == "b" and not s.whole:
        a0 = -BAR[0]                # 奥の絵で隠した手前の屋根は、差し込まない（下の暗い屋根が、手前の絵の縁から点線で覗く）
    snow = (a0, a1 + 0.12) if h < 0 else (a0, a1)
    W.gable(k, a0, a1, c0, c1, EAVE, RIDGE, ends, eaves=([eave], [eave]), snow=snow, finials=(False, False))
    posts = [a for a in D.TRAIN_POST_A if h * a < BAR[0]]
    W.frame(k, (c0 + 0.7, c1 - 0.7), eave[0], eave[1], posts)


def head_roof(s, k):
    """回り込みの屋根と、真ん中の時計のある妻。"""
    h = s.head
    t = k.turned(lambda c, e: (h * e, c))               # t の a = 升の c、t の c = e
    c0, c1 = D.ROOF_C
    wing = ((-T, -c1 + 0.14), (-c0 - 0.21, -GABLE + 0.1), (GABLE - 0.1, c0 + 0.21), (c1 - 0.14, T))
    outer = ((-T, -GABLE + 0.1), (GABLE - 0.1, T))
    def clip(c):
        """真ん中の妻へ差し込む所の、雪の棟からの距離の上限（谷の少し内側まで。妻の面から雪が突き出ない）。"""
        if abs(c) >= GABLE:
            return 9.0
        z = EAVE + (APEX - EAVE) * (1 - abs(c) / GABLE)
        return max(0.05, (BAR[1] - BAR[0]) / 2 * (RIDGE - z) / (RIDGE - EAVE) + 0.12)

    spans = [(-T, -1.55, (False, False)), (1.55, T, (False, True))]
    if h > 0 and s.layer == "b" and not s.whole:        # 奥の絵で隠した回り込みの屋根は、奥のホームの屋根が差し込む所を空ける（同じ理由）
        spans[:1] = [(-T, -c1 + 0.3, (False, False)), (-c0 - 0.3, -1.55, (False, False))]
    for a0, a1, ends in spans:
        W.gable(t, a0, a1, *BAR, EAVE, RIDGE, ends, inset=0.06, low=0.13, clip=clip, finials=(False, False), snow=(a0, a1),
                eaves=([q for q in wing if q[0] * a0 > 0 and a0 - 0.5 < q[1] and q[0] < a1], [(max(a0, q[0]), min(a1, q[1])) for q in outer if q[0] * a0 > 0]))
    W.frame(t, (BAR[0] + 0.8, BAR[1] - 0.8), -T, T, (-9.33, 9.33))
    for c in (-3.3, 3.3):
        W.post(t, c, BAR[0] + 0.8)
    # 真ん中の妻（棟は線路に沿う）。手前の面（+a）に時計
    a0, a1 = sorted((h * (BAR[0] + 0.02), h * (HALL[1] + 0.15)))
    W.gable(k, a0, a1, -GABLE, GABLE, EAVE, APEX, (True, True), eaves=([], []), finials=(False, False), rows=5, snow=(a0 - 0.05, a1 + 0.04))
    for a in (a0 + 0.12, a1 - 0.30):                    # 妻の下の梁
        k.B(a, a + 0.18, -GABLE + 0.2, GABLE - 0.2, EAVE - 0.34, EAVE - 0.02, "oak", name="lintel")
    f, zc = a1 - 0.33, 4.46
    s.rod(f + 0.13, 0.0, zc, 0.74, 0.30, "a", k.M["green"], verts=32, name="clockrim")
    s.rod(f + 0.17, 0.0, zc, 0.58, 0.30, "a", V.light_mat(s.M["white"], "lamp_head"), verts=32, name="clockface")
    s.B(f + 0.32, f + 0.35, -0.06, 0.06, zc - 0.05, zc + 0.46, k.M["dark"], name="hand_m")
    q = sorted((0.0, 0.36 if s.axis == "NS" else -0.36))
    s.B(f + 0.32, f + 0.35, *q, zc - 0.07, zc + 0.06, k.M["dark"], name="hand_h")


def hall(s, k):
    """車止めの後ろの、れんがの改札の小屋（地面から立てる）。線路の側と外の側に、同じ切符売り場の窓と売り台・掲示。横に戸。"""
    h = s.head
    e0, e1 = HALL
    w, top = HALL_C, EAVE
    e = k.turned(lambda e_, c: (h * e_, c))
    e.B(e0, e1, -w, w, 0.0, top, "brick", name="hall")
    e.B(e0 - 0.07, e1 + 0.07, -w - 0.07, w + 0.07, 0.0, Z + 0.40, "plinth", name="hallplinth")
    for c in (-w + 0.2, w - 0.2):                       # 角の柱型
        for p in (e0 + 0.2, e1 - 0.2):
            e.B(p - 0.29, p + 0.29, c - 0.29, c + 0.29, Z + 0.40, top - 0.02, "pier", name="hallcorner")
    if h > 0:                                           # 建物の前の床の縁も手前の絵に入れ、列車の下の側（高さ 0〜0.9m）を隠す。後ろの絵の床より 0.02m だけ外（くり抜きに負けないように）
        e.B(e0, T + 0.02, -w, w, 0.0, Z - 0.18, "wallbrick", name="hallbase")
        e.B(e0, T + 0.02, -w, w, Z - 0.18, Z + 0.014, "flag1", name="hallslab")
    glass = V.light_mat(k.M["glass"], "window")
    for p, d in ((e0, -1), (e1, 1)):
        def face(c0, c1, d0, d1, z0, z1, m, name):
            """壁の面から外へ d0〜d1 の箱（z は床から）。"""
            e.B(p + d * d0, p + d * d1, c0, c1, Z + z0, Z + z1, m, name=name)
        for c in (-0.80, 0.80):                         # 窓 2 つ（桟で 4 つに割る）
            face(c - 0.70, c + 0.70, 0.0, 0.06, 0.98, 2.38, "cream", "ticketframe")
            for q in (c - 0.29, c + 0.29):
                face(q - 0.24, q + 0.24, 0.0, 0.08, 1.10, 1.78, glass, "ticketglass")
                face(q - 0.24, q + 0.24, 0.0, 0.08, 1.88, 2.26, "glass_hi", "ticketglass_hi")
        face(-1.70, 1.70, 0.0, 0.17, 0.82, 0.98, "timber", "ticketcounter")
        face(-1.70, 1.70, 0.0, 0.12, 2.38, 2.58, "stone", "tickethead")
        for c, m in ((-2.30, "door"), (2.30, "red")):   # 掲示（色の面だけ。字は無い）
            face(c - 0.44, c + 0.44, 0.0, 0.07, 0.80, 2.14, "timber", "posterframe")
            face(c - 0.33, c + 0.33, 0.0, 0.09, 0.92, 2.02, "paper", "poster")
            face(c - 0.24, c + 0.24, 0.0, 0.10, 1.48, 1.86, m if m == "door" else s.M["brick"], "posterband")
    for d in (-1, 1):                                   # 横の戸
        q = e.turned(lambda e_, c, d=d: (h * e_, d * c))
        q.on("c", w, 11.0, 12.2, -0.02, 0.06, Z, Z + 2.2, "cream", "halldoorframe")
        q.plank_door("c", w + 0.02, 11.6, Z + 0.03, 1.0, 2.05, rail=False)


def kiosk(s, k, c0, c1):
    """屋根の下の小さい売店（終わりの建物の脇。板張りの箱・売り台・縞の日よけ・並んだ品）。売り台は手前（+a）を向く。"""
    M, h = s.M, s.head
    a0, a1 = sorted((h * 9.6, h * 11.6))
    B = k.B
    B(a0, a1, c0, c1, Z, Z + 2.45, "creamboard", name="kiosk")
    B(a1, a1 + 0.04, c0 + 0.3, c1 - 0.3, Z + 1.0, Z + 2.0, V.light_mat(k.M["glass"], "window"), name="kioskopen")
    B(a1, a1 + 0.45, c0 + 0.15, c1 - 0.15, Z + 0.85, Z + 1.0, "timber", name="counter")
    B(a1, a1 + 0.08, c0 + 0.1, c1 - 0.1, Z + 0.1, Z + 0.85, "door", name="kioskfront")
    n = 5
    for i in range(n):
        q0, q1 = c0 + 0.1 + (c1 - c0 - 0.2) * i / n, c0 + 0.1 + (c1 - c0 - 0.2) * (i + 1) / n
        s.ext_c([(a1, Z + 2.35), (a1 + 0.8, Z + 1.98), (a1 + 0.8, Z + 1.88), (a1, Z + 2.2)], q0, q1, k.M["brace"] if i % 2 == 0 else k.M["paper"], "awning")
        if i < n - 1:
            B(a1 + 0.1, a1 + 0.36, q0 + 0.25, q1 + 0.05, Z + 1.0, Z + 1.24, M[("flower_y", "brick", "leaf1", "flower_r")[i]], name="goods")


def build(variant):
    s = V.Stop(variant, terminal=True, icon=0)
    k = W.RailKit(s)
    h = s.head
    near = "b" if h < 0 else "f"         # 線路の終わりの側の層
    kerb = (-HEAD, T) if h < 0 else (-T, HEAD)
    for far in (True, False):
        s.at(far, "b")
        W.platform(s, k, kerb)
    s.at(False, "b")
    head_floor(s, k)                     # 床は、手前のホームの床と同じ奥の絵（層を分けると、継ぎ目に点が出る）
    s.at(False, near, 0.3)
    buffer_stop(s, k)
    c0, c1 = D.ROOF_C
    aa = [a for a in D.TRAIN_BENCH_A if h * a < 0]
    # 奥のホーム
    s.at(True, "b")
    leg_roof(s, k)
    for a in (*aa, 0.0):
        W.bench(k, a, c0 + 0.6, -1)
    W.name_board(s, k, D.TRAIN_SIGN_A * -h, s.foot)
    W.lamp(s, k, 11.9 * -h, s.foot)
    # 手前のホーム
    s.at(False, "f", 0.3)
    leg_roof(s, k)
    for a in (*aa, 0.0):
        W.bench(k, a, c1 - 0.6, 1)
    W.name_board(s, k, D.TRAIN_SIGN_A * -h)
    W.lamp(s, k, 11.9 * -h)
    s.planter(*sorted((h * 0.5, h * 5.5)), 11.75, 12.95, Z)
    # 回り込み（奥の向きの手前の角は、車両より手前だが線路の終わりの先なので奥の絵でよい）
    s.at(False, near, 0.3)
    head_roof(s, k)
    hall(s, k)
    kiosk(s, k, 5.8, 8.8)
    k.turned(lambda a, c: (h * 10.6 + c, a)).bench(-6.9, 0.0, Z, 1.6)
    k.barrel(h * 10.6, -4.6, Z)
    s.trolley(h * 10.8, 11.2, Z)
    return s.finish()
