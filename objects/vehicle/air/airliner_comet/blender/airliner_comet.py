"""初期ジェット旅客機（Comet 級。pak256_airliner_comet。#732 の仮の絵を #767 で描き直した）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
置き方は前の仮の絵（Pillow。#767 で外した）と同じ: 胴の真ん中が基準点で道の中心。
512 のセルの (256, 320) が原点。車両の拡大は掛けない（飛行機は実物の大きさ。docs/standards.md の 4 章）。
長さ・翼の幅・高さは draw_aircraft.py の COMET の値（長さは length_units(28.35) × 1.65 = 28.05m、翼の幅 35.0m、高さ 8.7m）。
形: 丸い機首の細い円筒の胴、浅い後退翼の低翼、翼の付け根の下に左右 2 発ずつのエンジン（前の仮の絵の配置。実機は翼の付け根に
埋め込みなので、柱で吊らずに翼の下面に抱かせる）、通常の尾翼、前輪式（脚は格納式なので描かない。#805）、客室の窓の列と帯。
胴・翼・尾翼・エンジンの位置と大きさは前の仮の絵の値（下の値の注）。尾翼 (108, 72, 150) と帯 (60, 40, 100) の色は前の仮の絵と同じ。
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

REAL_LENGTH_M = 28.35
SPAN_M = 35.0
HEIGHT_M = 8.7

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く胴の長さ（28.05m）
HALF = SPAN_M / 2
TAIL = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: 尾翼 (108, 72, 150)（日陰の側面で今の色になるよう、線形の値を約 1.7 倍）
STRIPE = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: 窓の下の帯 (60, 40, 100)（約 1.55 倍）

# 胴（前の仮の絵: r = 1.5、z0 = 1.5。円筒は a = 5.0k〜0.72L、0.9L まで絞り、尾へ）
R, Z0 = 1.5, 1.5
ZC, ZT = Z0 + R, Z0 + 2 * R
K = R / 1.8
ZN = ZC + 0.1      # 機首の先の高さ（前の仮の絵の箱の機首に寄せて、機首を太めに丸める。細いと w・n の外接枠の上が 4px 下がった）
NOSE, MID, TAIL1 = 5.0 * K, 0.72 * L, 0.9 * L
# 主翼（前の仮の絵: 前の縁 9.5 + (|s| − r) × 0.4、弦 6.0 → 2.4、高さ z0 + 0.5 + (|s| − r) × 0.07）
LE0, SWEEP, RC, TC, DIH = 9.5, 0.4, 6.0, 2.4, 0.07
TIP_ROUND = HALF - 0.6
# エンジン（前の仮の絵: s = 3.6・5.4、半径 0.62、長さ 5.2、前は翼の前の縁の 0.6m 前）
PODS = (3.6, 5.4)
POD_LEN, POD_R, POD_FWD = 5.2, 0.62, 0.6
FIN_T, FIN_T_HEAD = 0.22, 0.42
LINE_W, BOOT_W = 0.34, 0.8
# 細部の位置（#1240。a は機首からの距離）。扉は窓の真ん中に合わせて、その窓を抜く。継ぎ目は窓と窓の間（主翼の付け根の前と後ろ）
WIN_A = 6.0 * K                              # 客室の窓の列の始まり
DOOR_A = (WIN_A + 0.225, WIN_A + 14.225)
DOOR_Z = (ZC - 0.45, ZC + 1.1)
SEAM_A = (WIN_A + 3.725, WIN_A + 11.725)


def X(a):
    return L / 2 - a


def _e(u):
    u = min(max(u, 0.0), 1.0)
    return math.sqrt(1 - (1 - u) ** 2)


def fus(x):
    """胴の断面 (cy, hw, zb, zt)。機首は楕円で丸め、後ろは 0.72L から尾へ絞りながら下を上げる"""
    a = L / 2 - x
    if a <= MID:
        return 0.0, R * _e(a / (NOSE * 0.8)), ZN - (ZN - Z0) * _e(a / (NOSE * 0.8)), ZN + (ZT - ZN) * _e(a / (NOSE * 0.8))
    u = (a - MID) / (L - MID)
    return 0.0, R * (1 - 0.8 * u ** 1.4), Z0 + 1.85 * u ** 1.1, ZT - 0.55 * u ** 2.5


def le_a(s):
    return LE0 + max(0.0, abs(s) - R) * SWEEP


def chord(s):
    return RC + (TC - RC) * max(0.0, abs(s) - R) / (HALF - R)


def wing_z(s):
    return Z0 + 0.5 + max(0.0, abs(s) - R) * DIH


def wing_edges(s):
    le = le_a(s)
    return A.rounded_tip(s, TIP_ROUND, HALF, X(le), X(le + chord(s)), front=0.05)


ST_A, ST_S0, ST_HALF, ST_RC, ST_TC, ST_SWEEP = 0.86 * L, 0.9, 4.8, 3.2, 1.4, 0.5


def stab_edges(s):
    t = max(0.0, abs(s) - ST_S0)
    le = ST_A + t * ST_SWEEP
    c = ST_RC + (ST_TC - ST_RC) * t / (ST_HALF - ST_S0)
    return A.rounded_tip(s, ST_HALF - 0.35, ST_HALF, X(le), X(le + c), front=0.4)


def stab_z(s):
    return ZC + 0.3 + max(0.0, abs(s) - ST_S0) * 0.06


# 垂直尾翼（前の仮の絵: 前の縁は (0.83L, zt) から (0.83L + 2.0, 高さ) へ、後ろの縁は (L − 0.2, zc + 1.0) から (0.83L + 5.12, 高さ) へ）
FIN_A, FIN_C, FIN_SWEEP = 0.83 * L, 3.4, 2.4
FIN_LE = ((ZT - 0.02, FIN_A), (HEIGHT_M, FIN_A + FIN_SWEEP - 0.4))
FIN_TE = ((ZC + 1.0, L - 0.2), (HEIGHT_M, FIN_A + FIN_C * 0.8 + FIN_SWEEP))
FIN_Z = (3.7, 4.1, 4.48, 5.0, 5.6, 6.2, 6.8, 7.4, 7.9, 8.25, 8.45, 8.6, HEIGHT_M)


def _lerp(p, z):
    (z0, a0), (z1, a1) = p
    return a0 + (z - z0) * (a1 - a0) / (z1 - z0)


def fin_rows():
    rows = []
    for z in FIN_Z:
        le, te = _lerp(FIN_LE, z), _lerp(FIN_TE, z)
        if z > 8.15:   # 上の端の前の角を丸める
            u = (z - 8.15) / (HEIGHT_M - 8.15)
            le += (1 - math.sqrt(max(0.0, 1 - u * u))) * 0.8
        rows.append((z, le, te))
    return rows


def detail_marks(front):
    wing = A.wing_marks(wing_edges, flap=(1.8, 10.5), aileron=(10.5, TIP_ROUND - 0.4), boot=(6.2, TIP_ROUND),
                        flap_c=0.22, aileron_c=0.26, line_w=LINE_W, boot_w=BOOT_W)
    wing += A.stab_marks(stab_edges, 1.1, ST_HALF - 0.35, line_w=LINE_W, boot_w=BOOT_W)
    le = [(X(a), z) for z, a, _ in fin_rows()[2:10]]
    rows = fin_rows()
    fin = A.fin_marks(le, ((X(rows[2][2] - 1.0), 4.4), (X(rows[-3][2] - 0.8), 8.3)), LINE_W, BOOT_W, front=front)
    return wing, fin


def refine(m, head_on):
    """細部の印（#1240。A.refine_airliner）。内と外のエンジンは前後にずれているので、ナセルの材質を分ける"""
    A.refine_airliner(m, head_on, [X(a) for a in DOOR_A], DOOR_Z, [X(a) for a in SEAM_A],
                      pods=((X(le_a(PODS[0]) - POD_FWD), POD_LEN, ()),),
                      windshield=(fus, X(3.0 * K), X(2.1 * K)), edges=wing_edges,
                      wing=dict(fairing=R + 0.5, span=(R, TIP_ROUND), ribs=(6.6, 10.0, 13.8),
                                spoilers=((6.9, 8.2), (8.6, 9.9)), rails=(7.5, 9.6)),
                      band="stripe")
    A.refine(m["skin1"], A.nacelle_marks(X(le_a(PODS[1]) - POD_FWD), POD_LEN, seams=()))


def materials(front=False, head_on=False):
    m = {}
    wing_marks, fin_marks = detail_marks(front) if DETAIL else ((), ())
    m["fus"] = A.skin("comet_fus", FINISH, upper_white=ZC + 0.08)
    m["skin"] = A.skin("comet_skin", FINISH)                       # ナセル
    m["skin1"] = A.skin("comet_skin1", FINISH)                     # 外のエンジンのナセル
    m["plain"] = A.skin("comet_plain", FINISH)                     # 翼の付け根の覆い（印を入れない）
    m["wing"] = A.skin("comet_wing", FINISH, marks=wing_marks)
    m["tail"] = A.paint("comet_tail_front" if front else "comet_tail", TAIL, marks=fin_marks)
    A.company_tail(m["tail"], fin_marks)   # 尾翼は会社の色1（#822）
    m["stripe"] = A.paint("comet_stripe", STRIPE)
    A.company_band(m["stripe"])   # 窓の下の帯は会社の色1（#822）
    m["glass"] = A.glass("comet_glass", (0.022, 0.032, 0.048))
    m["cockpit"] = A.glass("comet_cockpit", (0.022, 0.032, 0.048))   # 正面の窓（桟を入れる）
    m["engine"] = mat("comet_engine", (0.03, 0.03, 0.033), rough=0.6, bump=(40, 0.3))
    m["hub"] = mat("comet_hub", (0.25, 0.25, 0.26), rough=0.35, metal=0.8)
    m["tire"] = mat("comet_tire", (0.02, 0.02, 0.022), rough=0.8)
    m["strut"] = mat("comet_strut", (0.35, 0.36, 0.37), rough=0.4, metal=0.7)
    refine(m, head_on)
    return m


def fuselage(P, m):
    nose = [NOSE * (1 - math.cos(math.pi / 2 * i / 16)) for i in range(1, 17)]
    xs = [X(a) for a in [0.03] + nose[1:] + [6.5, 9.0, 12.0, 15.0, 18.0, MID]
          + [MID + (L - 0.05 - MID) * i / 22 for i in range(1, 23)]]
    _, hw, zb, zt = fus(X(L - 0.05))
    A.body("fus", xs, fus, m["fus"], P, tip0=(X(0.0), 0.0, ZN), tip1=(X(L), 0.0, (zb + zt) / 2))
    n = int(MID - 6.0 * K)
    starts = [WIN_A + i * 1.0 for i in range(n)]   # 客室の窓（a = 6.0k〜0.72L）
    spans = A.windows_beside_doors([(X(a0 + 0.45), X(a0)) for a0 in starts], [X(a) for a in DOOR_A])   # 扉の所の窓は抜く（#1240）
    A.cabin_windows(fus, spans, ZC + 0.36, ZC + 0.83, m, P)   # 夜に灯る（#963）
    for side in (-1, 1):
        A.side_window(f"cwin{side}", fus, X(3.2 * K + 0.7), X(3.2 * K), ZC + 0.82, ZC + 1.15, side, m["glass"], P)
        A.side_window(f"band{side}", fus, X(MID), X(NOSE), ZC - 0.25, ZC + 0.08, side, m["stripe"], P, nx=20)
    for k, (t0, t1) in enumerate(((math.pi / 2 - 0.95, math.pi / 2 - 0.1), (math.pi / 2 + 0.1, math.pi / 2 + 0.95))):
        A.body_patch(f"wsh{k}", fus, X(3.0 * K), X(2.1 * K), lambda x, t0=t0, t1=t1: (t0, t1), m["cockpit"], P)


def wings(P, m):
    ss = [0.7, R, 2.6, 3.6, 4.6, 5.6, 6.8, 8.4, 10.0, 11.6, 13.2, 14.8, 16.0, TIP_ROUND, HALF - 0.4, HALF - 0.2, HALF - 0.08, HALF - 0.005]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = wing_edges(s)
            t = 0.13 + (0.09 - 0.13) * min(1.0, (s - 0.7) / (HALF - 0.7))
            st.append((sign * s, le, le - te, wing_z(s), t))
        A.surface(f"wing{sign}", st, m["wing"], P, camber=0.02)
    A.wing_fillet("fair", fus, wing_edges, wing_z, 0.13, m["plain"], P, up=0.2)   # 上の端は窓の下の帯（会社の色）に掛けない


def engines(P, m):
    for sign in (-1, 1):
        for k, s in enumerate(PODS):
            # 翼の下面に抱かせる（上の 1/3 は翼の中。柱は無い）
            A.jet_nacelle(f"e{sign}{k}", X(le_a(s) - POD_FWD), sign * s, wing_z(s) - 0.42, POD_LEN, POD_R,
                          dict(m, skin=m["skin1"]) if k else m, P, back=0.66)


def tail(P, m, head_on):
    ss = [0.3, ST_S0, 1.8, 2.7, 3.6, ST_HALF - 0.35, ST_HALF - 0.2, ST_HALF - 0.1, ST_HALF - 0.03]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = stab_edges(s)
            st.append((sign * s, le, le - te, stab_z(s), 0.1))
        A.surface(f"stab{sign}", st, m["wing"], P)
    t = FIN_T_HEAD if head_on else FIN_T
    st = [(z, X(le), te - le, 0.0, min(0.24 if head_on else 0.12, t / (te - le))) for z, le, te in fin_rows()]
    f = A.surface("fin", st, m["tail"], P, vertical=True)
    f.visible_diffuse = False
    f.visible_glossy = False


def build(variant):
    P = pivot("comet", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = A.night(materials(front=variant == "se", head_on=variant in ("se", "nw")))
    fuselage(P, m)
    wings(P, m)
    engines(P, m)
    tail(P, m, variant in ("se", "nw"))
    _, _, zb, zt = fus(X(L - 0.05))
    A.nav_lights(wing_edges, wing_z, HALF, (X(L) - 0.02, (zb + zt) / 2), m, P)   # 夜の翼の端と尾の灯（#963）
    return P
