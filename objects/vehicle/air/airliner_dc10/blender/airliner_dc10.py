"""広胴の三発ジェット旅客機（DC-10 級。pak256_airliner_dc10。#732 の仮の絵を #767 で描き直した）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
置き方は前の仮の絵（Pillow。#767 で消した）の DC10 の値と同じ: 胴の真ん中が基準点で道の中心。
512 のセルの (256, 320) が原点。車両の拡大は掛けない（飛行機は実物の大きさ。docs/standards.md の 4 章）。
長さ・翼の幅・高さは draw_aircraft.py の DC10 の値（長さは length_units(55.5) × 1.65 = 56.1m、翼の幅 47.34m、高さ 17.7m）。
形: 丸い機首の太い円筒の胴、後退翼の低翼、翼の下に柱で吊る 2 発と、垂直尾翼の根元を貫く 3 発目（尾翼はナセルの上へ立ち、
ナセルの後ろは尾の上に浮く。実物と同じ）、後退した水平尾翼、前輪式（脚は格納式なので描かない。#805）、客室の窓の列と帯。
位置と大きさは前の仮の絵の値（下の値の注）。尾翼 (126, 90, 56) と帯 (100, 70, 40) の色は前の仮の絵と同じ。
地肌と細部は狭胴のジェット 4 機（#767）と同じ: 胴の上が白の塗装、下と翼は銀（FINISH "C"）、細部あり（DETAIL）。docs/art-style.md の 7 章。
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

REAL_LENGTH_M = 55.5
SPAN_M = 47.34
HEIGHT_M = 17.7

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く胴の長さ（56.1m）
HALF = SPAN_M / 2
TAIL = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: 尾翼 (126, 90, 56)（日陰の側面で今の色になるよう、線形の値を約 1.7 倍。描いて測り、青を少し下げた）
STRIPE = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: 窓の下の帯 (100, 70, 40)（約 1.55 倍。描いて測り、青を下げた）

# 胴（前の仮の絵: r = 3.0、z0 = 2.2。機首は 5.0k（k = r / 1.8）まで、円筒は 0.78L まで、0.9L まで絞り（下を 1.8m 上げる）、
# 尾の端は zc + 0.3〜zc + 1.0）
R, Z0 = 3.0, 2.2
ZC, ZT = Z0 + R, Z0 + 2 * R
K = R / 1.8
ZN = ZC - 0.1      # 機首の先の高さ（前の仮の絵の機首の先は zc − 0.25 が中心）
NOSE, MID = 5.0 * K, 0.78 * L
# 主翼（前の仮の絵: 前の縁 19.0 + (|s| − r) × 0.66、弦 10.5 → 3.0、高さ z0 + 0.5 + (|s| − r) × 0.1）
LE0, SWEEP, RC, TC, DIH = 19.0, 0.66, 10.5, 3.0, 0.1
TIP_ROUND = HALF - 0.6
# 翼の下の 2 発（前の仮の絵: s = 10.5、ナセルの前は翼の前の縁の 3.2m 前、長さ 6.5m、半径 1.3m、上は翼の 0.5m 下）
POD_S, POD_LEN, POD_R = 10.5, 6.5, 1.25
# 尾の 3 発目（前の仮の絵: 半径 1.3、a = 0.79L〜0.95L、軸は zt + 1.0）
TOP_R, TOP_A0, TOP_A1, TOP_Z = 1.3, 0.79 * L, 0.95 * L, ZT + 1.0
FIN_T, FIN_T_HEAD = 0.24, 0.45   # 垂直尾翼の厚さ（se・nw は端から見て 2〜3px に読める厚さ。docs/art-style.md の 7 章）
LINE_W, BOOT_W = 0.34, 0.8
# 細部の位置（#1240。a は機首からの距離）。扉は窓の真ん中に合わせて、その窓を抜く。継ぎ目は窓と窓の間: 機首の後ろ・主翼の付け根の前と後ろ・尾のすぼまりの始まり
DOOR_A = (8.3, 17.225, 31.225, 42.225)
DOOR_Z = (ZC - 0.5, ZC + 1.4)
SEAM_A = (11.725, 18.725, 29.725, 44.6)


def X(a):
    return L / 2 - a


def _e(u):
    u = min(max(u, 0.0), 1.0)
    return math.sqrt(1 - (1 - u) ** 2)


def fus(x):
    """胴の断面 (cy, hw, zb, zt)。機首は楕円で丸め、0.78L から尾へ絞りながら下を上げる（前の仮の絵の 0.9L で下 + 1.8m・幅 0.55r、
    尾の端で zc + 0.3〜zc + 1.0・幅 0.3m）"""
    a = L / 2 - x
    if a <= MID:
        return 0.0, R * _e(a / (NOSE * 0.8)), ZN - (ZN - Z0) * _e(a / (NOSE * 0.8)), ZN + (ZT - ZN) * _e(a / (NOSE * 0.75))
    u = (a - MID) / (L - MID)
    return 0.0, R * (1 - 0.9 * u ** 1.3), Z0 + 3.3 * u, ZT - 2.0 * u ** 4


def le_a(s):
    return LE0 + max(0.0, abs(s) - R) * SWEEP


def chord(s):
    return RC + (TC - RC) * max(0.0, abs(s) - R) / (HALF - R)


def wing_z(s):
    return Z0 + 0.5 + max(0.0, abs(s) - R) * DIH


def wing_edges(s):
    le = le_a(s)
    return A.rounded_tip(s, TIP_ROUND, HALF, X(le), X(le + chord(s)), front=0.05)


# 水平尾翼（前の仮の絵: 付け根の前の縁 0.88L、s = 0.9 から幅の半分 8.2、弦 5.0 → 2.0、前の縁の後退 0.6、高さ zc + 0.3 から上反角 0.06）
ST_A, ST_S0, ST_HALF, ST_RC, ST_TC, ST_SWEEP = 0.88 * L, 0.9, 8.2, 5.0, 2.0, 0.6


def stab_edges(s):
    t = max(0.0, abs(s) - ST_S0)
    le = ST_A + t * ST_SWEEP
    c = ST_RC + (ST_TC - ST_RC) * t / (ST_HALF - ST_S0)
    return A.rounded_tip(s, ST_HALF - 0.4, ST_HALF, X(le), X(le + c), front=0.4)


def stab_z(s):
    return ZC + 0.3 + max(0.0, abs(s) - ST_S0) * 0.06


# 垂直尾翼（前の仮の絵: 前の縁は (0.8L, zt) から (0.8L + 3.4, 高さ) へ、後ろの縁は (L − 0.2, zc + 1.0) から (0.8L + 9.4, 高さ) へ）
FIN_A = 0.8 * L
FIN_LE = ((ZT - 0.02, FIN_A), (HEIGHT_M, FIN_A + 3.8 - 0.4))
FIN_TE = ((ZC + 1.0, L - 0.2), (HEIGHT_M, FIN_A + 7.0 * 0.8 + 3.8))
# 尾翼の板は 3 発目のナセルの中（軸の上下 0.9m）で切る（真後ろ（nw）で、板が排気の口を横切って見えた）。下の板は胴とナセルをつなぎ、上の板はナセルの上から立つ
FIN_Z_LOW = (ZC + 1.05, 7.0, 7.8, TOP_Z - 0.9)
FIN_Z_HIGH = (TOP_Z + 0.9, 10.6, 11.2, 12.0, 13.5, 15.0, 16.2, 16.9, 17.3, 17.55, HEIGHT_M)
FIN_Z = FIN_Z_LOW + FIN_Z_HIGH


def _lerp(p, z):
    (z0, a0), (z1, a1) = p
    return a0 + (z - z0) * (a1 - a0) / (z1 - z0)


def fin_rows(zs=FIN_Z):
    """(z, 前の縁 a, 後ろの縁 a)。下の段は胴とナセルの中。上の端は前の縁を少し丸める"""
    rows = []
    for z in zs:
        le, te = _lerp(FIN_LE, z), _lerp(FIN_TE, z)
        # ナセルの近くは後ろの縁を排気の口にそろえる（前の仮の絵の線は口の約 2m 後ろで、真後ろ（nw）で板が口を横切り、
        # 南（s）で口の下に板が出た）。下の板は尾の上の線に沿って口の下へ、上の板は口の上から前の仮の絵の線へ戻す
        if z < TOP_Z:
            te = min(te, _lerp(((ZC + 1.05, L - 0.2), (TOP_Z - 0.9, TOP_A1 - 0.3)), z))
        else:
            te = min(te, TOP_A1 + 0.3 + (z - (TOP_Z + 0.9)) * 1.0)
        if z > HEIGHT_M - 1.0:
            u = (z - (HEIGHT_M - 1.0)) / 1.0
            le += (1 - math.sqrt(max(0.0, 1 - u * u))) * 1.3
        rows.append((z, le, te))
    return rows


def detail_marks(front):
    wing = A.wing_marks(wing_edges, flap=(2.4, 14.0), aileron=(14.0, TIP_ROUND - 0.5), boot=(2.4, TIP_ROUND),
                        flap_c=0.22, aileron_c=0.26, line_w=LINE_W, boot_w=BOOT_W)
    wing += A.stab_marks(stab_edges, ST_S0 + 0.3, ST_HALF - 0.4, line_w=LINE_W, boot_w=BOOT_W)
    rows = fin_rows()
    le = [(X(a), z) for z, a, _ in rows[4:12]]   # ナセルより上だけ
    fin = A.fin_marks(le, ((X(rows[7][2] - 1.6), rows[7][0]), (X(rows[11][2] - 1.2), rows[11][0])), LINE_W, BOOT_W, front=front)
    return wing, fin


def refine(m, head_on, front):
    """できた材質に細部の印を重ねる（#1240。A.refine）。形は足さないので輪郭は変わらない"""
    # 正面・真後ろでは扉の面が縁の線になり、枠が胴の縁の点に見えるので描かない
    doors = [] if head_on else A.door_marks([X(a) for a in DOOR_A], *DOOR_Z)
    lines = A.seam_marks([A.line_x(X(a)) for a in SEAM_A]) + doors
    A.refine(m["fus"], lines)
    A.lines_on_company(m["stripe"], lines)
    A.refine(m["skin"], A.nacelle_marks(X(le_a(POD_S) - 3.2), POD_LEN) + A.nacelle_marks(X(TOP_A0), TOP_A1 - TOP_A0, seams=(0.33, 0.62)))
    A.refine(m["cockpit"], A.windshield_post(fus, X(3.2 * K), X(2.2 * K), 0.52, front))
    A.refine(m["wing"], A.fairing_marks(wing_edges, 3.5) + A.wing_panel_marks(wing_edges, (R, TIP_ROUND), (7.6, 12.2, 17.6), front=0.78, rear=0.4)
             + A.spoiler_marks(wing_edges, ((4.4, 6.0), (6.3, 7.9), (8.6, 10.2), (10.5, 12.1)), 0.25, 0.37)
             + A.flap_rail_marks(wing_edges, (5.2, 8.2, 11.4)))


def materials(front=False, head_on=False):
    m = {}
    wing_marks, fin_marks = detail_marks(front) if DETAIL else ((), ())
    m["fus"] = A.skin("dc10_fus", FINISH, upper_white=ZC + 0.08)
    m["skin"] = A.skin("dc10_skin", FINISH)                       # ナセル・柱
    m["wing"] = A.skin("dc10_wing", FINISH, marks=wing_marks)     # 主翼・水平尾翼
    m["tail"] = A.paint("dc10_tail_front" if front else "dc10_tail", TAIL, marks=fin_marks)
    A.company_tail(m["tail"], fin_marks)   # 尾翼は会社の色1（#822）
    m["stripe"] = A.paint("dc10_stripe", STRIPE)
    A.company_band(m["stripe"])   # 窓の下の帯は会社の色1（#822）
    m["glass"] = A.glass("dc10_glass", (0.022, 0.032, 0.048))
    m["cockpit"] = A.glass("dc10_cockpit", (0.022, 0.032, 0.048))   # 正面の窓（桟を入れる）
    m["fair"] = A.skin("dc10_fair", FINISH)   # 翼の付け根の覆い
    m["engine"] = mat("dc10_engine", (0.03, 0.03, 0.033), rough=0.6, bump=(40, 0.3))
    m["hub"] = mat("dc10_hub", (0.25, 0.25, 0.26), rough=0.35, metal=0.8)
    m["tire"] = mat("dc10_tire", (0.02, 0.02, 0.022), rough=0.8)
    m["strut"] = mat("dc10_strut", (0.35, 0.36, 0.37), rough=0.4, metal=0.7)
    refine(m, head_on, front)
    return m


def fuselage(P, m):
    nose = [NOSE * (1 - math.cos(math.pi / 2 * i / 18)) for i in range(1, 19)]
    xs = [X(a) for a in [0.03] + nose[1:] + [11.0, 14.0, 18.0, 22.0, 26.0, 30.0, 34.0, 38.0, MID]
          + [MID + (L - 0.05 - MID) * i / 26 for i in range(1, 27)]]
    _, hw, zb, zt = fus(X(L - 0.05))
    A.body("fus", xs, fus, m["fus"], P, tip0=(X(0.0), 0.0, ZN), tip1=(X(L), 0.0, (zb + zt) / 2))
    n = int(MID - 6.0 * K)
    starts = [6.0 * K + i * 1.0 for i in range(n)]   # 客室の窓（a = 6.0k〜0.78L。前の仮の絵の窓の範囲）
    spans = A.windows_beside_doors([(X(a0 + 0.45), X(a0)) for a0 in starts], [X(a) for a in DOOR_A])   # 扉の所の窓は抜く（#1240）
    A.cabin_windows(fus, spans, ZC + 0.38, ZC + 0.85, m, P)   # 夜に灯る（#963）
    for side in (-1, 1):
        A.side_window(f"cwin{side}", fus, X(3.4 * K + 0.9), X(3.4 * K), ZC + 1.1, ZC + 1.55, side, m["glass"], P)
        # 窓の下の帯（前の仮の絵: a = 5.0k〜0.78L、高さ zc − 0.25〜zc + 0.08）
        A.side_window(f"band{side}", fus, X(MID), X(NOSE), ZC - 0.25, ZC + 0.08, side, m["stripe"], P, nx=24)
    for k, (t0, t1) in enumerate(((math.pi / 2 - 0.95, math.pi / 2 - 0.1), (math.pi / 2 + 0.1, math.pi / 2 + 0.95))):
        A.body_patch(f"wsh{k}", fus, X(3.2 * K), X(2.2 * K), lambda x, t0=t0, t1=t1: (t0, t1), m["cockpit"], P)


def wings(P, m):
    ss = [0.9, R] + [R + (TIP_ROUND - R) * i / 12 for i in range(1, 13)] + [HALF - 0.4, HALF - 0.2, HALF - 0.08, HALF - 0.005]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = wing_edges(s)
            t = 0.12 + (0.09 - 0.12) * min(1.0, (s - 0.9) / (HALF - 0.9))
            st.append((sign * s, le, le - te, wing_z(s), t))
        A.surface(f"wing{sign}", st, m["wing"], P, camber=0.02)
    A.wing_fillet("fair", fus, wing_edges, wing_z, 0.12, m["fair"], P)


def engines(P, m):
    le = le_a(POD_S)
    nf = le - 3.2                              # ナセルの前（a）
    zc = wing_z(POD_S) - 0.5 - 1.3             # ナセルの軸（前の仮の絵: 上は翼の 0.5m 下、高さ 2 × 1.3m）
    for sign in (-1, 1):
        y = sign * POD_S
        A.jet_nacelle(f"e{sign}", X(nf), y, zc, POD_LEN, POD_R, m, P, back=0.66, cone=0.45)
        # 柱: 下はナセルの中、上は翼の中。前の縁はナセルの前から 1.2m、翼の前の縁の 0.3m 後ろへ後退する
        A.pylon(f"py{sign}", y, (zc + POD_R - 0.15, X(nf + 1.2), POD_LEN - 1.9), (wing_z(POD_S) + 0.05, X(le + 0.3), 2.6),
                m["skin"], P, t=0.3)
    # 3 発目: 垂直尾翼の根元を貫くナセル（前の口は尾翼の前、後ろの排気は尾の上。間は尾翼の板がつなぐ）
    A.jet_nacelle("e0", X(TOP_A0), 0.0, TOP_Z, TOP_A1 - TOP_A0, TOP_R, m, P, back=0.8)


def tail(P, m, head_on):
    ss = [0.3, ST_S0] + [ST_S0 + (ST_HALF - 0.4 - ST_S0) * i / 5 for i in range(1, 6)] + [ST_HALF - 0.25, ST_HALF - 0.12, ST_HALF - 0.03]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = stab_edges(s)
            st.append((sign * s, le, le - te, stab_z(s), 0.1))
        A.surface(f"stab{sign}", st, m["wing"], P)
    t = FIN_T_HEAD if head_on else FIN_T
    for k, zs in enumerate((FIN_Z_LOW, FIN_Z_HIGH)):
        # 上の端の 0.6m は厚さを細らせる（南西・北東では横の厚さが画面の縦に出て、上の縁の真ん中（翼型の一番厚い所）が 1px 出っ張った）。
        # 正面・真後ろ（se・nw）は厚さで尾翼を見せるので細らせない
        st = [(z, X(le), te - le, 0.0, min(0.24 if head_on else 0.12, t / (te - le)) * (1.0 if head_on else min(1.0, 0.15 + (HEIGHT_M - z) / 0.6)))
              for z, le, te in fin_rows(zs)]
        f = A.surface(f"fin{k}", st, m["tail"], P, vertical=True)
        f.visible_diffuse = False
        f.visible_glossy = False


def build(variant):
    P = pivot("dc10", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = A.night(materials(front=variant == "se", head_on=variant in ("se", "nw")))
    fuselage(P, m)
    wings(P, m)
    engines(P, m)
    tail(P, m, variant in ("se", "nw"))
    _, _, zb, zt = fus(X(L - 0.05))
    A.nav_lights(wing_edges, wing_z, HALF, (X(L) - 0.02, (zb + zt) / 2), m, P)   # 夜の翼の端と尾の灯（#963）
    return P
