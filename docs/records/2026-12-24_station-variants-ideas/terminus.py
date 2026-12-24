"""行き止まりの駅の案（#1072）: 線路の終わりの 1 升。両側のホームを、線路の先を回り込む床と屋根でつなぐ。MIT License。

向きは本体の `tool_station_aux`（向きの数 4 = 行き止まりの駅）の順: 0 = 線路が南へつながる、1 = 東、2 = 北、3 = 西。
0・1 は線路の終わりが画面の奥（回り込みの床・車止めは奥の絵）、2・3 は手前（手前の絵）。
e = 升の中心から線路の終わりの側へ測った a。車止めは、線路の絵が持つ車止めを覆う位置と大きさ。変種は b0〜b3・f0〜f3 と雪（`_snow`）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_variants as V  # noqa: E402
from both_b import NARROW  # noqa: E402

VARIANTS = V.SN.with_snow(tuple(f"{k}{i}" for i in range(4) for k in "bf"))
CELL, ORIGIN_Y = 256, 192
T, Z, D, R = V.T, V.Z, V.D, V.R
HEAD = 7.2                  # 回り込みの床の、線路の側の端（e）
BAR = (8.0, 12.9)           # 回り込みの屋根（e の範囲。c は升の端から端まで）
GABLE, APEX = 2.9, 5.85     # 真ん中の切妻の半幅・棟の高さ（トロリ線 6.0m より下）


def e_box(s, e0, e1, *a, **k):
    return s.B(*sorted((s.head * e0, s.head * e1)), *a, **k)


def side_floor(s):
    """片側のホームの床。線路の側の笠石と点字ブロックは、回り込みの角まで。"""
    M, h = s.M, s.head
    c0, c1 = D.PLATFORM_C
    lap = s.lap
    a_top = T + lap
    s.B(-T, T, c0 + 0.12, c1, 0.0, Z - 0.16, M["plat_side"], name="body")
    s.B(-T, a_top, c0 + 0.5, c1 + (lap if not s.far else 0.0), Z - 0.16, Z, M["plat"], name="slab")
    lo, hi = sorted((h * HEAD, -h * T))
    s.B(lo, hi + (lap if h < 0 else 0.0), c0, c0 + 0.5, Z - 0.16, Z, M["coping"], name="coping")
    lo, hi = sorted((h * (HEAD + 0.8), -h * T))
    s.B(lo, hi + (lap if h < 0 else 0.0), c0 + 0.8, c0 + 1.2, Z, Z + 0.02, M["tactile"], name="tactile")
    for k in range(-6, 6):
        a = k * 2.2 + 1.1
        s.B(a - 0.05, a + 0.05, c0 + (1.2 if h * a < HEAD + 0.8 else 0.5), c1, Z, Z + 0.008, M["plat_seam"], name="joint")
    if s.snow:
        c = c1 - 2.3
        s.swept(("plat", "plat_seam"), ((c0, 0.0), (c - 0.5, 0.0), (c + 0.2, 1.0), (c1, 1.0)))
        s.pile(-T, a_top, c, c1 - 0.01 + (0.0 if s.far else lap), Z, V.SN.AMOUNT["bank"], (False, False, True, False), edge=0.55, sway=0.35, name="snowbank")


def head_floor(s):
    M, h = s.M, s.head
    q = D.PLATFORM_C[0] + 0.5
    e_box(s, HEAD + 0.12, T, -q + 0.4, q - 0.4, 0.0, Z - 0.16, M["plat_side"], name="body")
    e_box(s, HEAD + 0.3, T - 0.01, -3.3, 3.3, -0.2, 0.0, M["plat_side"], name="skirt")       # 線路の絵の道床の端が、床の下に点で出ないように
    e_box(s, HEAD + 0.5, T, -q, q, Z - 0.16, Z, M["plat"], name="slab")
    e_box(s, HEAD, HEAD + 0.5, -q, q, Z - 0.16, Z, M["coping"], name="coping")
    e_box(s, HEAD + 0.8, HEAD + 1.2, -q - 0.7, q + 0.7, Z, Z + 0.021, M["tactile"], name="tactile")
    for k in range(-6, 6):
        a = k * 2.2 + 1.1
        if h * a > HEAD + 1.3:
            s.B(a - 0.05, a + 0.05, -q, q, Z, Z + 0.008, M["plat_seam"], name="joint")


def buffer_stop(s):
    """車止め: コンクリートの台・赤白のはり・2 つの受け・赤い灯。"""
    M, h = s.M, s.head
    e_box(s, 5.55, 6.95, -1.5, 1.5, -0.3, 1.05, M["coping"], bevel=0.05, name="bufferblock")
    e_box(s, 5.75, 6.75, -1.3, 1.3, 1.05, 1.25, M["plat_side"], name="buffertop")
    n = 6
    for k in range(n):
        c0 = -1.65 + 3.3 * k / n
        e_box(s, 5.25, 5.55, c0, c0 + 3.3 / n, 0.85, 1.6, M["red" if k % 2 == 0 else "white"], name="bufferbeam")
        e_box(s, 6.95, 7.02, c0 * 0.9, (c0 + 3.3 / n) * 0.9, 0.55, 1.0, M["red" if k % 2 == 0 else "white"], name="bufferback")
    for c in (-0.78, 0.78):
        s.rod(h * 5.12, c, 1.2, 0.18, 0.4, "a", M["steel"], verts=16, name="bufferrod")
        s.rod(h * 4.96, c, 1.2, 0.36, 0.14, "a", M["steel"], verts=20, name="bufferhead")
    e_box(s, 6.05, 6.35, -0.16, 0.16, 1.2, 2.15, M["steel"], name="lamppost")
    e_box(s, 5.95, 6.45, -0.42, 0.42, 1.95, 2.75, M["dark"], bevel=0.05, name="lampbox")
    s.rod(6.46 * h if h > 0 else -5.94, 0.0, 2.35, 0.27, 0.06, "a", V.light_mat(M["red"], "tail"), verts=20, name="redlamp")
    s.cap(*sorted((h * 5.7, h * 6.8)), -1.35, 1.35, 1.25, 0.05, 0.8)
    s.cap(*sorted((h * 5.95, h * 6.45)), -0.42, 0.42, 2.75, 0.02, 0.6)


def leg_roof(s, c0, c1, posts, cantilever):
    """ホームに沿う屋根。開いた側（線路の来る側）は今の駅と同じ継ぎ方、反対の側は回り込みの屋根に突き当てる。"""
    h = s.head
    over = R.LAP + R.BAND
    if h < 0:
        a0, a1, lo, hi = -BAR[0], T + over, False, True
    else:
        a0, a1, lo, hi = -T, BAR[0], False, False
    R.roof(s, a0, a1, c0, c1, *D.ROOF_Z, end_lo=lo, end_hi=hi, snow_ends=(False, False))
    aa = [a for a in D.TRAIN_POST_A if h * a < BAR[0]]
    R.posts(s, aa, posts, Z, D.ROOF_Z[0] - 0.06, beam=not cantilever)
    if cantilever:
        for a in aa:
            s.B(a - 0.1, a + 0.1, c0 + 0.35, c1 - 0.25, D.ROOF_Z[0] - 0.32, D.ROOF_Z[0] - 0.06, s.M["post"], name="arm")


def head_roof(s):
    """回り込みの屋根（升の幅いっぱい。隣の行き止まりの駅とつながる）と、真ん中の時計のある切妻。"""
    M, h = s.M, s.head
    z0, z1 = D.ROOF_Z
    e0, e1 = BAR
    b = R.BAND
    e_box(s, e0 + b, e1 - b, -T, T - 0.05, z0, z1 - 0.03, M["roof"], name="roof")
    e_box(s, e0 + b, e1 - b, -T, T - 0.05, z0 - 0.06, z0, M["soffit"], name="soffit")
    for q0, q1 in ((e0, e0 + b), (e1 - b, e1)):
        V.paint(e_box(s, q0, q1, -T, T, z0 - 0.15, z1, M["roof"], name="fascia"))
    V.paint(e_box(s, e0 + b, e1 - b, T - 0.05, T, z0 - 0.15, z1 - 0.035, M["roof"], name="fascia_end"))
    n = 22
    for k in range(n):
        c = -T + (k + 0.5) * 1.2
        if abs(c) > GABLE + 0.2:
            e_box(s, e0 + b, e1 - b, c - 0.13, c + 0.13, z1 - 0.03, z1 + 0.05, M["roof_rib"], name="rib")
    lo, hi = sorted((h * e0, h * e1))
    for c0, c1, ends in ((-T, -GABLE + 0.1, (True, True, False, False)), (GABLE - 0.1, T, (True, True, False, False))):
        s.pile(lo + b + 0.1, hi - b + 0.1, c0, c1, z1 - 0.03, V.SN.AMOUNT["roof"], ends, edge=0.22, sway=0.04, step=0.15, name="snowroof")
    # 切妻（棟は線路に沿う）。手前の面（+a）に時計
    lo, hi = lo + 0.02, hi - 0.02
    s.ext_a([(-GABLE + 0.25, z1 - 0.1), (GABLE - 0.25, z1 - 0.1), (0.0, APEX - 0.22)], lo + 0.25, hi - 0.2, "wall", "gablewall")
    slope = (APEX - z1 + 0.05) / GABLE
    for k in (-1, 1):
        s.ext_a([(k * GABLE, z1 - 0.05), (0.0, APEX), (0.0, APEX - 0.24), (k * (GABLE - 0.2), z1 - 0.13)], lo + 0.28, hi - 0.28, "roof", "gableroof")
        for g0, g1 in ((lo, lo + 0.3), (hi - 0.3, hi)):
            V.paint(s.ext_a([(k * (GABLE + 0.08), z1 - 0.06), (0.0, APEX + 0.09), (0.0, APEX - 0.30), (k * (GABLE - 0.42), z1 - 0.06)], g0, g1, "roof", "bargeboard"))
        for i in range(4):
            a = lo + 0.75 + i * 1.12
            s.ext_a([(k * (GABLE - 0.1), z1 + 0.05), (0.0, APEX + 0.07), (0.0, APEX - 0.05), (k * (GABLE - 0.1), z1 - 0.05)], a - 0.12, a + 0.12, "roof_rib", "gablerib")
        if s.snow:
            s.ext_a([(k * (GABLE - 0.1), z1 + 0.02), (k * (GABLE - 0.25), z1 + 0.10 * slope + 0.26), (0.0, APEX + 0.24), (0.0, APEX - 0.05)], lo + 0.32, hi - 0.32, "snow", "gablesnow")
    zc = 4.78
    s.rod(hi - 0.02, 0.0, zc, 0.92, 0.12, "a", M["post"], verts=32, name="clockrim")
    s.rod(hi + 0.02, 0.0, zc, 0.74, 0.12, "a", V.light_mat(M["white"], "lamp_head"), verts=32, name="clockface")
    s.B(hi + 0.08, hi + 0.10, -0.07, 0.07, zc - 0.05, zc + 0.56, M["dark"], name="hand_m")
    q = sorted((0.0, 0.42 if s.axis == "NS" else -0.42))
    s.B(hi + 0.08, hi + 0.10, q[0], q[1], zc - 0.08, zc + 0.06, M["dark"], name="hand_h")
    # 柱
    for c in (-9.33, -3.3, 3.3, 9.33):
        for e in (e0 + 0.8, e1 - 0.8):
            a = h * e
            s.B(a - 0.17, a + 0.17, c - 0.17, c + 0.17, Z, z0 - 0.06, M["post"], name="post")
            s.B(a - 0.3, a + 0.3, c - 0.3, c + 0.3, Z, Z + 0.16, M["coping"], name="base")


def kiosk(s, c0, c1):
    """屋根の下の小さい売店（クリームの箱・売り台・縞の日よけ・並んだ品）。売り台は手前（+a）を向く。"""
    M, h = s.M, s.head
    a0, a1 = sorted((h * 9.6, h * 11.6))
    B = s.B
    B(a0, a1, c0, c1, Z, Z + 2.45, M["wall"], name="kiosk")
    B(a1, a1 + 0.04, c0 + 0.3, c1 - 0.3, Z + 1.0, Z + 2.0, V.light_mat(M["pane"], "window"), name="kioskopen")
    B(a1, a1 + 0.45, c0 + 0.15, c1 - 0.15, Z + 0.85, Z + 1.0, M["trim"], name="counter")
    B(a1, a1 + 0.08, c0 + 0.1, c1 - 0.1, Z + 0.1, Z + 0.85, M["girder_lt"], name="kioskfront")
    n = 5
    for k in range(n):
        q0, q1 = c0 + 0.1 + (c1 - c0 - 0.2) * k / n, c0 + 0.1 + (c1 - c0 - 0.2) * (k + 1) / n
        s.ext_c([(a1, Z + 2.35), (a1 + 0.8, Z + 1.98), (a1 + 0.8, Z + 1.88), (a1, Z + 2.2)], q0, q1, "red" if k % 2 == 0 else "white", "awning")
        if k < n - 1:
            B(a1 + 0.1, a1 + 0.36, q0 + 0.25, q1 + 0.05, Z + 1.0, Z + 1.24, M[("flower_y", "brick", "leaf1", "flower_r")[k]], name="goods")


def build(variant):
    s = V.Stop(variant, terminal=True)
    h = s.head
    near = "b" if h < 0 else "f"         # 線路の終わりの側の層
    rail = V.R
    for far in (True, False):
        s.at(far, "b")
        side_floor(s)
    s.at(False, "b")
    head_floor(s)                        # 床は、手前のホームの床と同じ奥の絵（層を分けると、継ぎ目に点が出る）
    s.at(False, near, 0.3)
    buffer_stop(s)
    aa = [a for a in D.TRAIN_BENCH_A if h * a < 0]
    # 奥のホーム
    s.at(True, "b")
    c0, c1 = D.ROOF_C
    leg_roof(s, c0, c1, (c0 + 0.7, c1 - 0.7), False)
    rail.screen(s, -3.15, 3.15, c1 - 0.7, Z, 2.1)
    for a in (*aa, 0.0):
        rail.bench(s, a, c0 + 0.6, Z, -1)
    rail.name_board_side(s, D.TRAIN_SIGN_A * -h, D.TRAIN_EDGE_C, Z, D.TRAIN_SIGN_TOP, foot=s.foot)
    rail.lamp_post(s, 11.9 * -h, D.TRAIN_EDGE_C, Z, 3.1, -1.5, base=0.1, foot=s.foot)
    # 手前のホーム
    s.at(False, "f", 0.3)
    leg_roof(s, *NARROW, (9.2,), True)
    for a in (*aa, 0.0):
        rail.bench(s, a, 9.35, Z, 1)
    rail.name_board_side(s, D.TRAIN_SIGN_A * -h, D.TRAIN_EDGE_C, Z, D.TRAIN_SIGN_TOP)
    rail.lamp_post(s, 11.9 * -h, D.TRAIN_EDGE_C, Z, 3.1, -1.5, base=0.1)
    s.planter(*sorted((h * 0.5, h * 5.5)), 11.75, 12.95, Z)
    # 回り込み（手前の角まで。奥の向きの手前の角は、車両より手前だが線路の終わりの先なので奥の絵でよい）
    s.at(False, near, 0.3)
    head_roof(s)
    kiosk(s, 4.4, 8.2)
    for c in (-6.4,):
        a = h * 10.6
        s.B(a - 0.27, a + 0.27, c - 1.6, c + 1.6, Z + 0.42, Z + 0.54, s.M["bench"], name="seat")
        s.B(a - 0.41, a - 0.27, c - 1.6, c + 1.6, Z + 0.42, Z + 1.1, s.M["bench"], name="backrest")
        for d in (-1.2, 1.2):
            s.B(a - 0.2, a + 0.2, c + d - 0.1, c + d + 0.1, Z, Z + 0.42, s.M["steel"], name="leg")
    s.bin(h * 10.6, -3.9, Z)
    s.trolley(h * 10.8, 11.2, Z)
    return s.finish()
