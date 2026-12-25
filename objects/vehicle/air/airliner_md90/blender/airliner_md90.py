"""中型後部エンジンジェット旅客機（MD-90 級。pak256_airliner_md90。#732 の仮の絵を #767 で描き直した）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
置き方は前の仮の絵（Pillow。#767 で外した）と同じ: 胴の真ん中が基準点で道の中心。
512 のセルの (256, 320) が原点。車両の拡大は掛けない（飛行機は実物の大きさ。docs/standards.md の 4 章）。
長さ・翼の幅・高さは draw_aircraft.py の MD90 の値（長さは length_units(46.5) × 1.65 = 46.2m、翼の幅 32.87m、高さ 9.33m）。
形: 丸い機首の細長い円筒の胴、浅い後退翼の低翼、胴の後ろの左右に短い横の柱で付く 2 発の太いナセル、T 字の尾翼、前輪式（脚は格納式なので描かない。#805）、
客室の窓の列と帯。位置と大きさは前の仮の絵の値（下の値の注）。尾翼 (184, 56, 120) と帯 (150, 40, 100) の色は前の仮の絵と同じ。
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

REAL_LENGTH_M = 46.5
SPAN_M = 32.87
HEIGHT_M = 9.33

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く胴の長さ（46.2m）
HALF = SPAN_M / 2
TAIL = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: 尾翼 (184, 56, 120)（日陰の側面で今の色になるよう、線形の値を約 1.7 倍）
STRIPE = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: 窓の下の帯 (150, 40, 100)（約 1.55 倍）

# 胴（前の仮の絵: r = 1.98、z0 = 1.9。円筒は a = 5.0k〜0.74L、0.9L まで絞り（下を 1.6m 上げる）、尾へ）
R, Z0 = 1.98, 1.9
ZC, ZT = Z0 + R, Z0 + 2 * R
K = R / 1.8
ZN = ZC + 0.1      # 機首の先の高さ（前の仮の絵の箱の機首に寄せて、機首を太めに丸める。細いと w・n の外接枠の上が 4px 下がった）
NOSE, MID = 5.0 * K, 0.74 * L
# 主翼（前の仮の絵: 前の縁 17.0 + (|s| − r) × 0.46、弦 7.6 → 2.2、高さ z0 + 0.5 + (|s| − r) × 0.1）
LE0, SWEEP, RC, TC, DIH = 17.0, 0.46, 7.6, 2.2, 0.1
TIP_ROUND = HALF - 0.6
# 胴の後ろの横の 2 発（前の仮の絵: 半径 0.95、a = 0.74L〜0.9L、軸は zc + 0.4、横は r + 半径 + 0.15）
SIDE_R, SIDE_A0, SIDE_A1, SIDE_Z = 0.95, 0.74 * L, 0.9 * L, ZC + 0.4
SIDE_S = R + SIDE_R + 0.15
FIN_T, FIN_T_HEAD = 0.24, 0.45
LINE_W, BOOT_W = 0.34, 0.8
# 細部の位置（#1240。a は機首からの距離）。扉は窓の真ん中に合わせて、その窓を抜く。継ぎ目は窓と窓の間（尾のすぼまりの始まりはエンジンの陰なので引かない）
WIN_A = 6.0 * K                              # 客室の窓の列の始まり
DOOR_A = (WIN_A + 0.225, WIN_A + 26.225)
DOOR_Z = (ZC - 0.5, ZC + 1.35)
SEAM_A = (WIN_A + 2.725, WIN_A + 8.725, WIN_A + 18.725)


def X(a):
    return L / 2 - a


def _e(u):
    u = min(max(u, 0.0), 1.0)
    return math.sqrt(1 - (1 - u) ** 2)


def fus(x):
    """胴の断面 (cy, hw, zb, zt)。機首は楕円で丸め、後ろは 0.74L から尾へ絞りながら下を上げる"""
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


# T 字の水平尾翼（前の仮の絵: 付け根の前の縁 0.89L・幅の半分 5.6・弦 3.6 → 1.5・後退 0.6、高さは尾翼の上の 0.6m 下）
ST_A, ST_S0, ST_HALF, ST_RC, ST_TC, ST_SWEEP = 0.89 * L, 0.3, 5.6, 3.6, 1.5, 0.6
ST_Z = HEIGHT_M - 0.6


def stab_edges(s):
    t = max(0.0, abs(s) - ST_S0)
    le = ST_A + t * ST_SWEEP
    c = ST_RC + (ST_TC - ST_RC) * t / (ST_HALF - ST_S0)
    return A.rounded_tip(s, ST_HALF - 0.35, ST_HALF, X(le), X(le + c), front=0.4)


# 垂直尾翼（前の仮の絵: 前の縁は (0.82L, zt) から (0.82L + 3.0, 高さ) へ、後ろの縁は (L − 0.2, zc + 1.0) から (0.82L + 7.4, 高さ) へ）
FIN_A, FIN_C, FIN_SWEEP = 0.82 * L, 5.0, 3.4
FIN_LE = ((ZT - 0.02, FIN_A), (HEIGHT_M, FIN_A + FIN_SWEEP - 0.4))
FIN_TE = ((ZC + 1.0, L - 0.2), (HEIGHT_M, FIN_A + FIN_C * 0.8 + FIN_SWEEP))
FIN_Z = (5.0, 5.5, 5.84, 6.4, 7.0, 7.6, 8.2, 8.6, 8.9, 9.1, 9.25, HEIGHT_M)


def _lerp(p, z):
    (z0, a0), (z1, a1) = p
    return a0 + (z - z0) * (a1 - a0) / (z1 - z0)


def fin_rows():
    rows = []
    for z in FIN_Z:
        le, te = _lerp(FIN_LE, z), _lerp(FIN_TE, z)
        if z > 8.75:   # 上の端の前の角を丸める（T 字の水平尾翼の上の膨らみ）
            u = (z - 8.75) / (HEIGHT_M - 8.75)
            le += (1 - math.sqrt(max(0.0, 1 - u * u))) * 1.2
        rows.append((z, le, te))
    return rows


def detail_marks(front):
    wing = A.wing_marks(wing_edges, flap=(2.1, 10.2), aileron=(10.2, TIP_ROUND - 0.4), boot=(2.1, TIP_ROUND),
                        flap_c=0.22, aileron_c=0.26, line_w=LINE_W, boot_w=BOOT_W)
    wing += A.stab_marks(stab_edges, 0.6, ST_HALF - 0.35, line_w=LINE_W, boot_w=BOOT_W)
    rows = fin_rows()
    le = [(X(a), z) for z, a, _ in rows[2:9]]
    fin = A.fin_marks(le, ((X(rows[1][2] - 1.2), 5.5), (X(rows[7][2] - 1.0), ST_Z - 0.2)), LINE_W, BOOT_W, front=front)
    return wing, fin


def refine(m, head_on):
    """細部の印（#1240。A.refine_airliner）"""
    A.refine_airliner(m, head_on, [X(a) for a in DOOR_A], DOOR_Z, [X(a) for a in SEAM_A],
                      pods=((X(SIDE_A0), SIDE_A1 - SIDE_A0, (0.36, 0.64)),),
                      windshield=(fus, X(3.0 * K), X(2.0 * K)), edges=wing_edges,
                      wing=dict(fairing=R + 0.5, span=(R, TIP_ROUND), ribs=(5.0, 8.6, 12.4),
                                spoilers=((3.4, 5.2), (5.7, 7.5)), rails=(4.4, 7.2, 9.8)),
                      band="stripe")
    A.refine(m["pylon"], [A.x_band(X(L), X(0.0), 0.62)])   # 柱の面を 1 段暗くして、同じ銀のナセルと胴から分ける


def materials(front=False, head_on=False):
    m = {}
    wing_marks, fin_marks = detail_marks(front) if DETAIL else ((), ())
    m["fus"] = A.skin("md90_fus", FINISH, upper_white=ZC + 0.08)
    m["skin"] = A.skin("md90_skin", FINISH)                       # ナセル
    m["pylon"] = A.skin("md90_pylon", FINISH)                     # 後ろのエンジンの横の柱
    m["plain"] = A.skin("md90_plain", FINISH)                     # 翼の付け根の覆い（印を入れない）
    m["wing"] = A.skin("md90_wing", FINISH, marks=wing_marks)
    m["tail"] = A.paint("md90_tail_front" if front else "md90_tail", TAIL, marks=fin_marks)
    A.company_tail(m["tail"], fin_marks)   # 尾翼は会社の色1（#822）
    m["stripe"] = A.paint("md90_stripe", STRIPE)
    A.company_band(m["stripe"])   # 窓の下の帯は会社の色1（#822）
    m["glass"] = A.glass("md90_glass", (0.022, 0.032, 0.048))
    m["cockpit"] = A.glass("md90_cockpit", (0.022, 0.032, 0.048))   # 正面の窓（桟を入れる）
    m["engine"] = mat("md90_engine", (0.03, 0.03, 0.033), rough=0.6, bump=(40, 0.3))
    m["hub"] = mat("md90_hub", (0.25, 0.25, 0.26), rough=0.35, metal=0.8)
    m["tire"] = mat("md90_tire", (0.02, 0.02, 0.022), rough=0.8)
    m["strut"] = mat("md90_strut", (0.35, 0.36, 0.37), rough=0.4, metal=0.7)
    refine(m, head_on)
    return m


def fuselage(P, m):
    nose = [NOSE * (1 - math.cos(math.pi / 2 * i / 16)) for i in range(1, 17)]
    xs = [X(a) for a in [0.03] + nose[1:] + [7.5, 10.0, 14.0, 18.0, 22.0, 26.0, MID]
          + [MID + (L - 0.05 - MID) * i / 24 for i in range(1, 25)]]
    _, hw, zb, zt = fus(X(L - 0.05))
    A.body("fus", xs, fus, m["fus"], P, tip0=(X(0.0), 0.0, ZN), tip1=(X(L), 0.0, (zb + zt) / 2))
    n = int(MID - 6.0 * K)
    starts = [WIN_A + i * 1.0 for i in range(n)]   # 客室の窓（a = 6.0k〜0.74L）
    spans = A.windows_beside_doors([(X(a0 + 0.45), X(a0)) for a0 in starts], [X(a) for a in DOOR_A])   # 扉の所の窓は抜く（#1240）
    A.cabin_windows(fus, spans, ZC + 0.38, ZC + 0.85, m, P)   # 夜に灯る（#963）
    for side in (-1, 1):
        A.side_window(f"cwin{side}", fus, X(3.2 * K + 0.8), X(3.2 * K), ZC + 0.95, ZC + 1.35, side, m["glass"], P)
        A.side_window(f"band{side}", fus, X(MID), X(NOSE), ZC - 0.25, ZC + 0.08, side, m["stripe"], P, nx=24)
    for k, (t0, t1) in enumerate(((math.pi / 2 - 0.95, math.pi / 2 - 0.1), (math.pi / 2 + 0.1, math.pi / 2 + 0.95))):
        A.body_patch(f"wsh{k}", fus, X(3.0 * K), X(2.0 * K), lambda x, t0=t0, t1=t1: (t0, t1), m["cockpit"], P)


def wings(P, m):
    ss = [0.9, R, 3.0, 4.4, 5.8, 7.2, 8.6, 10.0, 11.4, 12.8, 14.2, TIP_ROUND, HALF - 0.4, HALF - 0.2, HALF - 0.08, HALF - 0.005]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = wing_edges(s)
            t = 0.12 + (0.09 - 0.12) * min(1.0, (s - 0.9) / (HALF - 0.9))
            st.append((sign * s, le, le - te, wing_z(s), t))
        A.surface(f"wing{sign}", st, m["wing"], P, camber=0.02)
    A.wing_fillet("fair", fus, wing_edges, wing_z, 0.12, m["plain"], P)


def engines(P, m):
    for sign in (-1, 1):
        y = sign * SIDE_S
        A.jet_nacelle(f"e{sign}", X(SIDE_A0), y, SIDE_Z, SIDE_A1 - SIDE_A0, SIDE_R, m, P, back=0.76)
        # 胴とナセルをつなぐ横の短い柱（胴の中からナセルの軸まで）
        A.stub(f"st{sign}", X(SIDE_A0 + 1.3), 3.0, sign * 0.6, y, SIDE_Z, SIDE_Z, m["pylon"], P)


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
    P = pivot("md90", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = A.night(materials(front=variant == "se", head_on=variant in ("se", "nw")))
    fuselage(P, m)
    wings(P, m)
    engines(P, m)
    tail(P, m, variant in ("se", "nw"))
    _, _, zb, zt = fus(X(L - 0.05))
    A.nav_lights(wing_edges, wing_z, HALF, (X(L) - 0.02, (zb + zt) / 2), m, P)   # 夜の翼の端と尾の灯（#963）
    return P
