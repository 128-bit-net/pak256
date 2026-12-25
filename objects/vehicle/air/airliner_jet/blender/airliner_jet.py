"""中型ジェット旅客機（707-120 級。pak256_airliner_jet。#678 の仮の絵を #767 で描き直した）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
置き方は前の仮の絵（Pillow。#767 で外した）と同じ: 胴の真ん中が基準点で道の中心。
512 のセルの (256, 320) が原点。車両の拡大は掛けない（飛行機は実物の大きさ。docs/standards.md の 4 章）。
長さ・翼の幅・高さは draw_aircraft.py の JET の値（長さは length_units(44.07) × 1.65 = 44.55m、翼の幅 39.9m、高さ 12.93m）。
形: 丸い機首の円筒の胴、後退翼（前の縁 37 度）の低翼（上反角）、翼の下に柱で吊る 4 発の細長いナセル、後退した垂直尾翼と
低い水平尾翼、前輪式（脚は格納式なので描かない。#805）、客室の小窓の列と、その下の青の帯。胴・翼・尾翼・エンジンの位置と大きさは
前の仮の絵の値（下の値の注）。尾翼 (178, 54, 46) と帯 (36, 78, 168) の色は前の仮の絵と同じ。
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

REAL_LENGTH_M = 44.07
SPAN_M = 39.9
HEIGHT_M = 12.93

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く胴の長さ（44.55m）
HALF = SPAN_M / 2
TAIL = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: 尾翼 (178, 54, 46)（日陰の側面で今の色になるよう、線形の値を約 1.7 倍。1.4 倍では日陰が 162 だった）
STRIPE = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: 窓の下の帯 (36, 78, 168)（約 1.55 倍。1.3 倍では横向きの側面で (36, 71, 154) だった）

# 胴（前の仮の絵: 半径 1.88m、下 1.9m。円筒は a = 5.5〜31、その後ろを尾へ絞る）
R, Z0 = 1.88, 1.9
ZC, ZT = Z0 + R, Z0 + 2 * R
ZN = ZC + 0.1                    # 機首の先の高さ（前の仮の絵の箱の機首に寄せて、機首を太めに丸める。細いと w・n の外接枠の上が 4px 下がった）
NOSE, MID = 5.5, 31.0
# 主翼（前の仮の絵: 前の縁 16.0 + (|s| − r) × 0.75、弦 9.6 → 2.6、高さ z0 + 0.5 + (|s| − r) × 0.123）
LE0, SWEEP, RC, TC, DIH = 16.0, 0.75, 9.6, 2.6, 0.123
TIP_ROUND = HALF - 0.6
# エンジン（前の仮の絵: s = 7.0・12.3、ナセルの前は翼の前の縁の 3.0m 前、長さ 6.2m、幅 1.44m・高さ 1.35m、上は翼の 0.6m 下）
PODS = (7.0, 12.3)
POD_LEN, POD_R, POD_FWD = 6.2, 0.7, 3.0
FIN_T, FIN_T_HEAD = 0.24, 0.45   # 垂直尾翼の厚さ（正面・真後ろ（se・nw）は端から見て 2〜3px に読める厚さ。docs/art-style.md の 7 章）
LINE_W, BOOT_W = 0.34, 0.8
# 細部の位置（#1240。a は機首からの距離）。扉は窓の真ん中に合わせて、その窓を抜く。継ぎ目は窓と窓の間と、尾のすぼまりの始まり
DOOR_A = (6.725, 30.725)
DOOR_Z = (ZC - 0.5, ZC + 1.3)
SEAM_A = (9.225, 26.225, 32.4)


def X(a):
    return L / 2 - a


def _e(u):
    u = min(max(u, 0.0), 1.0)
    return math.sqrt(1 - (1 - u) ** 2)


def fus(x):
    """胴の断面 (cy, hw, zb, zt)。機首は楕円で丸め、後ろは尾へ絞りながら下を上げる（前の仮の絵の 31〜38〜L の 2 段の絞り）"""
    a = L / 2 - x
    if a <= MID:
        return 0.0, R * _e(a / 4.4), ZN - (ZN - Z0) * _e(a / 4.2), ZN + (ZT - ZN) * _e(a / 4.4)
    u = (a - MID) / (L - MID)
    return 0.0, R * (1 - 0.8 * u ** 1.4), Z0 + 2.43 * u ** 1.05, ZT - 0.58 * u ** 2.5


def le_a(s):
    return LE0 + max(0.0, abs(s) - R) * SWEEP


def chord(s):
    return RC + (TC - RC) * max(0.0, abs(s) - R) / (HALF - R)


def wing_z(s):
    return Z0 + 0.5 + max(0.0, abs(s) - R) * DIH


def wing_edges(s):
    le = le_a(s)
    return A.rounded_tip(s, TIP_ROUND, HALF, X(le), X(le + chord(s)), front=0.05)   # 丸めは後ろの縁から（前の外の角が w・n の外接枠の上を決める）


ST_A, ST_S0, ST_HALF, ST_RC, ST_TC, ST_SWEEP = 36.6, 0.9, 6.8, 4.6, 1.6, 0.70


def stab_edges(s):
    """水平尾翼（前の仮の絵: 付け根の前の縁 36.6、幅の半分 6.8、弦 4.6 → 1.6、前の縁の後退 0.70）"""
    t = max(0.0, abs(s) - ST_S0)
    le = ST_A + t * ST_SWEEP
    c = ST_RC + (ST_TC - ST_RC) * t / (ST_HALF - ST_S0)
    return A.rounded_tip(s, ST_HALF - 0.4, ST_HALF, X(le), X(le + c), front=0.4)


def stab_z(s):
    return ZC + 0.25 + max(0.0, abs(s) - ST_S0) * 0.123


# 垂直尾翼（前の仮の絵: 前の縁は (33.0, zt) から (39.4, 12.93) へ、後ろの縁は (L − 0.25, zc + 1.25) から (42.4, 12.93) へ）
def _fin_le(z):
    return 33.0 + (z - (ZT - 0.02)) * (39.4 - 33.0) / (HEIGHT_M - (ZT - 0.02))


def _fin_te(z):
    return (L - 0.25) + (z - (ZC + 1.25)) * (42.4 - (L - 0.25)) / (HEIGHT_M - (ZC + 1.25))


FIN_Z = (4.9, 5.3, 5.66, 6.4, 7.5, 8.6, 9.7, 10.8, 11.8, 12.4, 12.7, 12.86, HEIGHT_M)


def fin_rows():
    """(z, 前の縁 a, 後ろの縁 a)。上の端は前の縁を少し丸める"""
    rows = []
    for z in FIN_Z:
        le, te = _fin_le(z), _fin_te(z)
        if z > 12.3:   # 上の端の前の角を丸める
            u = (z - 12.3) / (HEIGHT_M - 12.3)
            le += (1 - math.sqrt(max(0.0, 1 - u * u))) * 1.0
        rows.append((z, le, te))
    return rows


def detail_marks(front):
    wing = A.wing_marks(wing_edges, flap=(2.2, 12.6), aileron=(12.6, TIP_ROUND - 0.4), boot=(2.0, TIP_ROUND),
                        flap_c=0.22, aileron_c=0.26, line_w=LINE_W, boot_w=BOOT_W)
    wing += A.stab_marks(stab_edges, 1.2, ST_HALF - 0.4, line_w=LINE_W, boot_w=BOOT_W)
    le = [(X(a), z) for z, a, _ in fin_rows()[2:10]]
    fin = A.fin_marks(le, ((X(41.9), 5.4), (X(41.7), 12.5)), LINE_W, BOOT_W, front=front)
    return wing, fin


def pylon_roots(s, w=0.55, back=1.0):
    """エンジンの柱の付け根: 翼の前の縁の帯を柱の幅で切って、翼の上まで回り込む覆いの面（横の位置 s）"""
    x0, x1 = (wing_edges(q)[0] for q in (s - w / 2, s + w / 2))
    return ([(x0 - back, s - w / 2), (x1 - back, s + w / 2), (x1 + 0.3, s + w / 2), (x0 + 0.3, s - w / 2)], (0.5, 0.51, 0.53), None, "xy")


def refine(m, head_on):
    """細部の印（#1240。A.refine_airliner）。内と外のエンジンは前後にずれているので、ナセルの材質を分ける"""
    A.refine_airliner(m, head_on, [X(a) for a in DOOR_A], DOOR_Z, [X(a) for a in SEAM_A],
                      pods=((X(le_a(PODS[0]) - POD_FWD), POD_LEN, (0.5,)),),
                      windshield=(fus, X(3.0), X(2.0)), edges=wing_edges,
                      wing=dict(fairing=R + 0.5, span=(R, TIP_ROUND), ribs=(5.6, 9.7, 14.8),
                                spoilers=((3.4, 5.0), (5.4, 7.0), (8.2, 9.8)), rails=(4.4, 7.9, 11.2)),
                      band="stripe")
    A.refine(m["skin1"], A.nacelle_marks(X(le_a(PODS[1]) - POD_FWD), POD_LEN, seams=(0.5,)))
    A.refine(m["wing"], [pylon_roots(s) for s in PODS])


def materials(front=False, head_on=False):
    m = {}
    wing_marks, fin_marks = detail_marks(front) if DETAIL else ((), ())
    m["fus"] = A.skin("b707_fus", FINISH, upper_white=ZC + 0.08)
    m["skin"] = A.skin("b707_skin", FINISH)                       # ナセル
    m["skin1"] = A.skin("b707_skin1", FINISH)                     # 外のエンジンのナセル
    m["plain"] = A.skin("b707_plain", FINISH)                     # エンジンの柱・翼の付け根の覆い（印を入れない）
    m["wing"] = A.skin("b707_wing", FINISH, marks=wing_marks)     # 主翼・水平尾翼
    m["tail"] = A.paint("b707_tail_front" if front else "b707_tail", TAIL, marks=fin_marks)
    A.company_tail(m["tail"], fin_marks)   # 尾翼は会社の色1（#822）
    m["stripe"] = A.paint("b707_stripe", STRIPE)
    A.company_band(m["stripe"])   # 窓の下の帯は会社の色1（#822）
    m["glass"] = A.glass("b707_glass", (0.022, 0.032, 0.048))
    m["cockpit"] = A.glass("b707_cockpit", (0.022, 0.032, 0.048))   # 正面の窓（桟を入れる）
    m["engine"] = mat("b707_engine", (0.03, 0.03, 0.033), rough=0.6, bump=(40, 0.3))
    m["hub"] = mat("b707_hub", (0.25, 0.25, 0.26), rough=0.35, metal=0.8)
    m["tire"] = mat("b707_tire", (0.02, 0.02, 0.022), rough=0.8)
    m["strut"] = mat("b707_strut", (0.35, 0.36, 0.37), rough=0.4, metal=0.7)
    refine(m, head_on)
    return m


def fuselage(P, m):
    nose = [NOSE * (1 - math.cos(math.pi / 2 * i / 16)) for i in range(1, 17)]
    xs = [X(a) for a in [0.03] + nose[1:] + [7.5, 10.0, 14.0, 18.0, 22.0, 26.0, MID]
          + [MID + (L - 0.05 - MID) * i / 26 for i in range(1, 27)]]
    _, hw, zb, zt = fus(X(L - 0.05))
    A.body("fus", xs, fus, m["fus"], P, tip0=(X(0.0), 0.0, ZN), tip1=(X(L), 0.0, (zb + zt) / 2))
    starts = [6.5 + i * 1.0 for i in range(25)]   # 客室の小窓（a = 6.5〜31）
    spans = A.windows_beside_doors([(X(a0 + 0.45), X(a0)) for a0 in starts], [X(a) for a in DOOR_A])   # 扉の所の窓は抜く（#1240）
    A.cabin_windows(fus, spans, ZC + 0.38, ZC + 0.85, m, P)   # 夜に灯る（#963）
    for side in (-1, 1):
        A.side_window(f"cwin{side}", fus, X(3.9), X(3.1), ZC + 0.95, ZC + 1.35, side, m["glass"], P)
        # 窓の下の青の帯（前の仮の絵: a = 5.5〜31、高さ zc − 0.25〜zc + 0.08）
        A.side_window(f"band{side}", fus, X(MID), X(NOSE), ZC - 0.25, ZC + 0.08, side, m["stripe"], P, nx=24)
    for k, (t0, t1) in enumerate(((math.pi / 2 - 0.95, math.pi / 2 - 0.1), (math.pi / 2 + 0.1, math.pi / 2 + 0.95))):
        A.body_patch(f"wsh{k}", fus, X(3.0), X(2.0), lambda x, t0=t0, t1=t1: (t0, t1), m["cockpit"], P)


def wings(P, m):
    ss = [0.9, R, 3.0, 4.5, 6.0, 7.5, 9.0, 10.5, 12.0, 13.5, 15.0, 16.5, 18.0, TIP_ROUND, HALF - 0.4, HALF - 0.2, HALF - 0.08, HALF - 0.005]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = wing_edges(s)
            t = 0.12 + (0.09 - 0.12) * min(1.0, (s - 0.9) / (HALF - 0.9))
            st.append((sign * s, le, le - te, wing_z(s), t))
        A.surface(f"wing{sign}", st, m["wing"], P, camber=0.02)
    A.wing_fillet("fair", fus, wing_edges, wing_z, 0.12, m["plain"], P, up=0.3)   # 上の端は窓の下の帯（会社の色）に掛けない


def engines(P, m):
    for sign in (-1, 1):
        for k, s in enumerate(PODS):
            y = sign * s
            le = le_a(s)
            nf = le - POD_FWD                       # ナセルの前（a）
            zc = wing_z(s) - 0.6 - POD_R          # ナセルの軸（上は翼の 0.6m 下）
            A.jet_nacelle(f"e{sign}{k}", X(nf), y, zc, POD_LEN, POD_R, dict(m, skin=m["skin1"]) if k else m, P)
            # 柱: 下はナセルの中、上は翼の中。前の縁はナセルの前から 1.4m、翼の前の縁の 0.3m 後ろへ後退する
            A.pylon(f"py{sign}{k}", y, (zc + POD_R - 0.15, X(nf + 1.4), 4.4), (wing_z(s) + 0.05, X(le + 0.3), 1.9), m["plain"], P)


def tail(P, m, head_on):
    ss = [0.3, ST_S0, 2.0, 3.2, 4.4, 5.6, ST_HALF - 0.4, ST_HALF - 0.25, ST_HALF - 0.12, ST_HALF - 0.03]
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
    P = pivot("b707", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = A.night(materials(front=variant == "se", head_on=variant in ("se", "nw")))
    fuselage(P, m)
    wings(P, m)
    engines(P, m)
    tail(P, m, variant in ("se", "nw"))
    _, _, zb, zt = fus(X(L - 0.05))
    A.nav_lights(wing_edges, wing_z, HALF, (X(L) - 0.02, (zb + zt) / 2), m, P)   # 夜の翼の端と尾の灯（#963）
    return P
