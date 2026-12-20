"""中型三発ジェット旅客機（727-100 級。pak256_airliner_727。#732 の仮の絵を #767 で描き直した）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
置き方は前の仮の絵（Pillow。#767 で外した）と同じ: 胴の真ん中が基準点で道の中心。
512 のセルの (256, 320) が原点。車両の拡大は掛けない（飛行機は実物の大きさ。docs/standards.md の 4 章）。
長さ・翼の幅・高さは draw_aircraft.py の B727 の値（長さは length_units(40.59) × 1.65 = 41.25m、翼の幅 32.92m、高さ 10.36m）。
形: 丸い機首の円筒の胴、後退翼の低翼、胴の後ろの左右に短い横の柱で付く 2 発と、胴の後ろの上の 3 発目（前の吸気口は垂直尾翼の
付け根の前。排気は胴の尾の上）、T 字の尾翼、前輪式（主脚は 2 輪）、客室の窓の列と帯。位置と大きさは前の仮の絵の値（下の値の注）。
垂直尾翼の前の縁は、3 発目の吸気口より下だけ口の後ろから立てる（吸気口の前に尾翼の板が出ないように。上は前の仮の絵の線のまま）。
尾翼 (34, 140, 150) と帯 (20, 90, 100) の色は前の仮の絵と同じ。
地肌と細部はプロペラの 4 機（#766）と同じ: 胴の上が白の塗装、下と翼は銀（FINISH "C"）、細部あり（DETAIL）。docs/art-style.md の 7 章。
モデルの座標（親のローカル。m）: x = 前（機首が +L/2、尾が −L/2）、y = 右、z = 上。値の多くは機首から後ろへの距離 a で書き、X(a) で x にする。
"""
import math
import os
import sys

from common import mat, pivot

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import parts_air as A  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

FINISH = "C"
DETAIL = True

REAL_LENGTH_M = 40.59
SPAN_M = 32.92
HEIGHT_M = 10.36

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く胴の長さ（41.25m）
HALF = SPAN_M / 2
TAIL = (0.027, 0.44, 0.52)       # 尾翼 (34, 140, 150)（日陰の側面で今の色になるよう、線形の値を約 1.7 倍）
STRIPE = (0.011, 0.159, 0.197)   # 窓の下の帯 (20, 90, 100)（約 1.55 倍）

# 胴（前の仮の絵: r = 1.88、z0 = 1.9。円筒は a = 5.0k〜0.7L、0.9L まで絞り（下を 1.6m 上げる）、尾へ）
R, Z0 = 1.88, 1.9
ZC, ZT = Z0 + R, Z0 + 2 * R
K = R / 1.8
ZN = ZC + 0.1      # 機首の先の高さ（前の仮の絵の箱の機首に寄せて、機首を太めに丸める。細いと w・n の外接枠の上が 4px 下がった）
NOSE, MID = 5.0 * K, 0.7 * L
# 主翼（前の仮の絵: 前の縁 15.0 + (|s| − r) × 0.62、弦 7.8 → 2.4、高さ z0 + 0.5 + (|s| − r) × 0.1）
LE0, SWEEP, RC, TC, DIH = 15.0, 0.62, 7.8, 2.4, 0.1
TIP_ROUND = HALF - 0.6
# 胴の後ろの横の 2 発（前の仮の絵: 半径 0.85、a = 0.74L〜0.88L、軸は zc + 0.5、横は r + 半径 + 0.15）
SIDE_R, SIDE_A0, SIDE_A1, SIDE_Z = 0.85, 0.74 * L, 0.88 * L, ZC + 0.5
SIDE_S = R + SIDE_R + 0.15
# 胴の後ろの上の 3 発目（前の仮の絵: 半径 0.8、a = 0.82L〜0.95L、軸は zt + 0.1）
TOP_R, TOP_A0, TOP_A1, TOP_Z = 0.8, 0.82 * L, 0.95 * L, ZT + 0.1
# 脚（前の仮の絵: 主脚は s = 3.0・a = le0 + 4.4、前脚は a = 3.0k + 1.0）
MAIN_S, MAIN_A, NOSE_A = 3.0, LE0 + 4.4, 3.0 * K + 1.0
FIN_T, FIN_T_HEAD = 0.24, 0.45
LINE_W, BOOT_W = 0.34, 0.8


def X(a):
    return L / 2 - a


def _e(u):
    u = min(max(u, 0.0), 1.0)
    return math.sqrt(1 - (1 - u) ** 2)


def fus(x):
    """胴の断面 (cy, hw, zb, zt)。機首は楕円で丸め、後ろは 0.7L から尾へ絞りながら下を上げる"""
    a = L / 2 - x
    if a <= MID:
        return 0.0, R * _e(a / (NOSE * 0.8)), ZN - (ZN - Z0) * _e(a / (NOSE * 0.8)), ZN + (ZT - ZN) * _e(a / (NOSE * 0.8))
    u = (a - MID) / (L - MID)
    return 0.0, R * (1 - 0.82 * u ** 1.3), Z0 + 2.45 * u ** 1.0, ZT - 0.85 * u ** 2.2


def le_a(s):
    return LE0 + max(0.0, abs(s) - R) * SWEEP


def chord(s):
    return RC + (TC - RC) * max(0.0, abs(s) - R) / (HALF - R)


def wing_z(s):
    return Z0 + 0.5 + max(0.0, abs(s) - R) * DIH


def wing_edges(s):
    le = le_a(s)
    return A.rounded_tip(s, TIP_ROUND, HALF, X(le), X(le + chord(s)), front=0.05)


# T 字の水平尾翼（前の仮の絵: 付け根の前の縁 0.88L・幅の半分 5.8・弦 3.8 → 1.5・後退 0.7、高さは尾翼の上の 0.6m 下）
ST_A, ST_S0, ST_HALF, ST_RC, ST_TC, ST_SWEEP = 0.88 * L, 0.3, 5.8, 3.8, 1.5, 0.7
ST_Z = HEIGHT_M - 0.6


def stab_edges(s):
    t = max(0.0, abs(s) - ST_S0)
    le = ST_A + t * ST_SWEEP
    c = ST_RC + (ST_TC - ST_RC) * t / (ST_HALF - ST_S0)
    return A.rounded_tip(s, ST_HALF - 0.35, ST_HALF, X(le), X(le + c), front=0.4)


# 垂直尾翼（前の仮の絵: 前の縁は (0.8L, zt) から (0.8L + 3.2, 高さ) へ、後ろの縁は (L − 0.2, zc + 1.0) から (0.8L + 7.92, 高さ) へ）
FIN_A, FIN_C, FIN_SWEEP = 0.8 * L, 5.4, 3.6
FIN_LE = ((ZT - 0.02, FIN_A), (HEIGHT_M, FIN_A + FIN_SWEEP - 0.4))
FIN_TE = ((ZC + 1.0, L - 0.2), (HEIGHT_M, FIN_A + FIN_C * 0.8 + FIN_SWEEP))
INTAKE_TOP = TOP_Z + TOP_R          # 3 発目の吸気口の上。ここより下の前の縁は吸気口の後ろへ
FIN_Z = (4.9, 5.4, 6.0, INTAKE_TOP - 0.1, INTAKE_TOP + 0.15, 7.4, 8.2, 9.0, 9.6, 9.95, 10.15, 10.28, HEIGHT_M)


def _lerp(p, z):
    (z0, a0), (z1, a1) = p
    return a0 + (z - z0) * (a1 - a0) / (z1 - z0)


def fin_rows():
    rows = []
    for z in FIN_Z:
        le, te = _lerp(FIN_LE, z), _lerp(FIN_TE, z)
        if z < INTAKE_TOP:   # 吸気口より下は口の後ろから立てる（口の前に尾翼の板が出ない。上は前の仮の絵の線のまま、口の上にかぶさる）
            le = max(le, TOP_A0 + 0.4)
        if z > 9.8:   # 上の端の前の角を丸める（T 字の水平尾翼の上の膨らみ）
            u = (z - 9.8) / (HEIGHT_M - 9.8)
            le += (1 - math.sqrt(max(0.0, 1 - u * u))) * 1.2
        rows.append((z, le, te))
    return rows


def detail_marks(front):
    wing = A.wing_marks(wing_edges, flap=(2.0, 10.0), aileron=(10.0, TIP_ROUND - 0.4), boot=(2.0, TIP_ROUND),
                        flap_c=0.22, aileron_c=0.26, line_w=LINE_W, boot_w=BOOT_W)
    wing += A.stab_marks(stab_edges, 0.6, ST_HALF - 0.35, line_w=LINE_W, boot_w=BOOT_W)
    rows = fin_rows()
    le = [(X(a), z) for z, a, _ in rows[4:10]]
    fin = A.fin_marks(le, ((X(rows[1][2] - 1.2), 5.4), (X(rows[8][2] - 1.0), ST_Z - 0.2)), LINE_W, BOOT_W, front=front)
    return wing, fin


def materials(front=False):
    m = {}
    wing_marks, fin_marks = detail_marks(front) if DETAIL else ((), ())
    m["fus"] = A.skin("b727_fus", FINISH, upper_white=ZC + 0.08)
    m["skin"] = A.skin("b727_skin", FINISH)
    m["wing"] = A.skin("b727_wing", FINISH, marks=wing_marks)
    m["tail"] = A.paint("b727_tail_front" if front else "b727_tail", TAIL, marks=fin_marks)
    m["stripe"] = A.paint("b727_stripe", STRIPE)
    m["glass"] = A.glass("b727_glass", (0.022, 0.032, 0.048))
    m["engine"] = mat("b727_engine", (0.03, 0.03, 0.033), rough=0.6, bump=(40, 0.3))
    m["hub"] = mat("b727_hub", (0.25, 0.25, 0.26), rough=0.35, metal=0.8)
    m["tire"] = mat("b727_tire", (0.02, 0.02, 0.022), rough=0.8)
    m["strut"] = mat("b727_strut", (0.35, 0.36, 0.37), rough=0.4, metal=0.7)
    return m


def fuselage(P, m):
    nose = [NOSE * (1 - math.cos(math.pi / 2 * i / 16)) for i in range(1, 17)]
    xs = [X(a) for a in [0.03] + nose[1:] + [7.5, 10.0, 14.0, 18.0, 22.0, 26.0, MID]
          + [MID + (L - 0.05 - MID) * i / 24 for i in range(1, 25)]]
    _, hw, zb, zt = fus(X(L - 0.05))
    A.body("fus", xs, fus, m["fus"], P, tip0=(X(0.0), 0.0, ZN), tip1=(X(L), 0.0, (zb + zt) / 2))
    n = int(MID - 6.0 * K)
    for side in (-1, 1):
        for i in range(n):   # 客室の窓（a = 6.0k〜0.7L）
            a0 = 6.0 * K + i * 1.0
            A.side_window(f"win{side}{i}", fus, X(a0 + 0.45), X(a0), ZC + 0.38, ZC + 0.85, side, m["glass"], P)
        A.side_window(f"cwin{side}", fus, X(3.2 * K + 0.8), X(3.2 * K), ZC + 0.95, ZC + 1.35, side, m["glass"], P)
        A.side_window(f"band{side}", fus, X(MID), X(NOSE), ZC - 0.25, ZC + 0.08, side, m["stripe"], P, nx=24)
    for k, (t0, t1) in enumerate(((math.pi / 2 - 0.95, math.pi / 2 - 0.1), (math.pi / 2 + 0.1, math.pi / 2 + 0.95))):
        A.body_patch(f"wsh{k}", fus, X(3.0 * K), X(2.0 * K), lambda x, t0=t0, t1=t1: (t0, t1), m["glass"], P)


def wings(P, m):
    ss = [0.9, R, 3.0, 4.4, 5.8, 7.2, 8.6, 10.0, 11.4, 12.8, 14.2, TIP_ROUND, HALF - 0.4, HALF - 0.2, HALF - 0.08, HALF - 0.005]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = wing_edges(s)
            t = 0.12 + (0.09 - 0.12) * min(1.0, (s - 0.9) / (HALF - 0.9))
            st.append((sign * s, le, le - te, wing_z(s), t))
        A.surface(f"wing{sign}", st, m["wing"], P, camber=0.02)


def engines(P, m):
    for sign in (-1, 1):
        y = sign * SIDE_S
        A.jet_nacelle(f"e{sign}", X(SIDE_A0), y, SIDE_Z, SIDE_A1 - SIDE_A0, SIDE_R, m, P, back=0.76)
        # 胴とナセルをつなぐ横の短い柱（胴の中からナセルの軸まで）
        A.stub(f"st{sign}", X(SIDE_A0 + 1.3), 3.0, sign * 0.6, y, SIDE_Z, SIDE_Z, m["skin"], P)
        A.twin_leg(f"mg{sign}", X(MAIN_A), sign * MAIN_S, 0.55, 0.3, wing_z(MAIN_S), m, P, twin=0.66)
    # 3 発目: 胴の上に半分埋めたナセル（前の口が吸気口、後ろの口が尾の上の排気）
    A.jet_nacelle("e0", X(TOP_A0), 0.0, TOP_Z, TOP_A1 - TOP_A0, TOP_R, m, P, back=0.8)
    A.twin_leg("ng", X(NOSE_A), 0.0, 0.48, 0.24, Z0 + 0.3, m, P, twin=0.5)


def tail(P, m, head_on):
    ss = [ST_S0 - 0.25, ST_S0, 1.4, 2.5, 3.6, 4.7, ST_HALF - 0.35, ST_HALF - 0.2, ST_HALF - 0.1, ST_HALF - 0.03]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = stab_edges(s)
            st.append((sign * s, le, le - te, ST_Z, 0.1))
        A.surface(f"stab{sign}", st, m["wing"], P)
    t = FIN_T_HEAD if head_on else FIN_T
    st = [(z, X(le), te - le, 0.0, min(0.24 if head_on else 0.12, t / (te - le))) for z, le, te in fin_rows()]
    f = A.surface("fin", st, m["tail"], P, vertical=True)
    f.visible_diffuse = False
    f.visible_glossy = False


def build(variant):
    P = pivot("b727", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = materials(front=variant == "se")
    fuselage(P, m)
    wings(P, m)
    engines(P, m)
    tail(P, m, variant in ("se", "nw"))
    return P
