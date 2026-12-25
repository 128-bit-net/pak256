"""大型の広胴ジェット旅客機（A350-900 級。pak256_airliner_a350。#732 の仮の絵を #767 で描き直した）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
置き方は前の仮の絵（Pillow。#767 で消した）の A350 の値と同じ: 胴の真ん中が基準点で道の中心。
1024 のセルの (512, 576) が原点（位置合わせ -384,-384）。車両の拡大は掛けない（飛行機は実物の大きさ。docs/standards.md の 4 章）。
長さ・翼の幅・高さは draw_aircraft.py の A350 の値（長さは length_units(66.8) × 1.65 = 66.0m、翼の幅 64.75m、高さ 17.05m）。
形: 丸い機首の太い円筒の胴、後退翼の低翼（上反角）、翼の下に柱で吊る 2 発の太いナセル、後退した垂直尾翼と上反角のある水平尾翼、
前輪式（脚は格納式なので描かない。#805）、客室の小窓の列。胴・翼・尾翼・エンジンの位置と大きさは前の仮の絵の値（下の値の注）。
尾翼 (112, 168, 52) の色は前の仮の絵と同じ（前の仮の絵に帯は無い）。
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

CELL = 1024
ORIGIN_Y = 576   # 1024 のセルの原点 (512, 576)。位置合わせ -384,-384（docs/airport.md）
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

FINISH = "C"
DETAIL = True

REAL_LENGTH_M = 66.8
SPAN_M = 64.75
HEIGHT_M = 17.05

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く胴の長さ（66.0m）
HALF = SPAN_M / 2
# 尾翼 (112, 168, 52)。線形の値を約 1.7 倍（狭胴のジェットと同じ）。描いて測り、青を少し下げた（#822 で会社の色1 にした。下地は灰）
TAIL = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: (0.276, 0.667, 0.047)

# 胴（前の仮の絵: 半径 3.2m、下 2.4m。円筒は a = 6.5〜0.78L、その後ろは下を 2.4m 上げながら尾へ絞る）
R, Z0 = 3.2, 2.4
ZC, ZT = Z0 + R, Z0 + 2 * R
ZN = ZC + 1.0                    # 機首の先の高さ（前の仮の絵の箱の機首（下 z0 + 1.0・上 zt − 0.4）に寄せて、機首を太く高く丸める。細いと w・n・nw の外接枠の上が 8〜9px 下がった）
NOSE, MID = 6.5, 0.78 * L
# 主翼（前の仮の絵: 前の縁 0.37L + (|s| − r) × 0.62、弦 12.5 → 翼の端で 3.4（後ろの縁は直線）、高さ z0 + 1.0 → 翼の端で z0 + 3.0）
LE0, SWEEP, RC, TC = 0.37 * L, 0.62, 12.5, 3.4
WZ0, DIH = Z0 + 1.0, 2.0 / (HALF - R)
TIP_ROUND = HALF - 0.7
# エンジン（前の仮の絵: 横 10.8m、a = 0.36L〜0.45L、幅の半分 2.09m、下 z0 − 1.98m・上 z0 + 1.0m（翼の下））
ENG_S, ENG_A0, ENG_A1 = 10.8, 0.36 * L, 0.45 * L
POD_R = 1.65
POD_ZC = Z0 - 1.98 + POD_R + 0.04         # ナセルの軸（下は前の仮の絵の下の端）
FIN_T, FIN_T_HEAD = 0.24, 0.45   # 垂直尾翼の厚さ（se・nw は端から見て 2〜3px に読める厚さ。docs/art-style.md の 7 章）
LINE_W, BOOT_W = 0.34, 0.8
# 細部の位置（#1240。a は機首からの距離）。扉は窓の列の外か、窓の真ん中に合わせて、その窓を抜く。継ぎ目は窓と窓の間: 機首の後ろ・主翼の付け根の前と後ろ・尾のすぼまりの始まり
DOOR_A = (7.2, 21.225, 39.225, 50.5)
DOOR_Z = (ZC - 0.5, ZC + 1.5)
SEAM_A = (12.725, 23.725, 37.725, 52.2)


def X(a):
    return L / 2 - a


def _e(u):
    u = min(max(u, 0.0), 1.0)
    return math.sqrt(1 - (1 - u) ** 2)


def fus(x):
    """胴の断面 (cy, hw, zb, zt)。機首は楕円で丸め、0.78L から尾へ絞りながら下を上げる（前の仮の絵の尾の下の 2.4m 上げ）"""
    a = L / 2 - x
    if a <= MID:
        return 0.0, R * _e(a / 4.5), ZN - (ZN - Z0) * _e(a / 6.4), ZN + (ZT - ZN) * _e(a / 3.4)
    u = (a - MID) / (L - MID)
    return 0.0, R * (1 - 0.8 * u ** 1.4), Z0 + 2.6 * u ** 1.05, ZT - 0.5 * u ** 2.5


def le_a(s):
    return LE0 + max(0.0, abs(s) - R) * SWEEP


def chord(s):
    return RC + (TC - RC) * max(0.0, abs(s) - R) / (HALF - R)


def wing_z(s):
    return WZ0 + max(0.0, abs(s) - R) * DIH


def wing_edges(s):
    le = le_a(s)
    return A.rounded_tip(s, TIP_ROUND, HALF, X(le), X(le + chord(s)), front=0.05)


# 水平尾翼（前の仮の絵: 付け根 0.85L・s = 1.2 から幅の半分 10.4、前の縁は 7.0 × 0.95 後退、弦 8.5 × 0.95 → 2.5 × 0.95、高さ zc + 1.0 → zc + 2.0）
ST_A, ST_S0, ST_HALF, ST_K = 0.85 * L, 1.2, 10.4, 0.95


def stab_edges(s):
    f = max(0.0, abs(s) - ST_S0) / (ST_HALF - ST_S0)
    le = ST_A + 7.0 * ST_K * f
    te = ST_A + 8.5 * ST_K + 1.0 * ST_K * f
    return A.rounded_tip(s, ST_HALF - 0.4, ST_HALF, X(le), X(te), front=0.4)


def stab_z(s):
    return ZC + 1.0 + max(0.0, abs(s) - ST_S0) / (ST_HALF - ST_S0) * 1.0


# 垂直尾翼（前の仮の絵: 前の縁は (0.79L, zt) から (0.92L, 高さ) へ、後ろの縁は (L, zt) から (0.97L, 高さ) へ）
FIN_LE = ((ZT, 0.79 * L), (HEIGHT_M, 0.92 * L))
FIN_TE = ((ZT, L), (HEIGHT_M, 0.97 * L))
FIN_Z = (ZT - 0.6, ZT - 0.2, ZT + 0.3, 10.0, 11.4, 12.8, 14.2, 15.4, 16.1, 16.5, 16.8, 16.97, HEIGHT_M)


def _lerp(p, z):
    (z0, a0), (z1, a1) = p
    return a0 + (z - z0) * (a1 - a0) / (z1 - z0)


def fin_rows():
    """(z, 前の縁 a, 後ろの縁 a)。下の端は胴の中（後ろの縁は尾の端の 0.3m 前まで）。上の端は前の縁を少し丸める"""
    rows = []
    for z in FIN_Z:
        le, te = _lerp(FIN_LE, z), min(L - 0.3, _lerp(FIN_TE, z))
        if z > HEIGHT_M - 0.9:
            u = (z - (HEIGHT_M - 0.9)) / 0.9
            le += (1 - math.sqrt(max(0.0, 1 - u * u))) * 1.2
        rows.append((z, le, te))
    return rows


# 操縦席の窓のまわりの暗い縁（#1240）。横から見た形で書く（上から見た形だと、胴の下の面にも出る）: 正面の窓は下の端から背中まで、横の窓は 5 角
MASK = (0.05, 0.053, 0.06)
MASK_MARKS = [([(X(4.2), ZC + 1.88), (X(2.42), ZC + 1.88), (X(2.42), ZT + 1.0), (X(4.2), ZT + 1.0)], MASK, None, "xz"),
              ([(X(5.38), ZC + 1.3), (X(4.0), ZC + 1.3), (X(3.3), ZC + 1.88), (X(3.3), ZC + 2.1), (X(5.38), ZC + 2.1)], MASK, None, "xz")]


def detail_marks(front):
    wing = A.wing_marks(wing_edges, flap=(2.6, 19.5), aileron=(19.5, TIP_ROUND - 0.5), boot=(2.4, TIP_ROUND),
                        flap_c=0.22, aileron_c=0.26, line_w=LINE_W, boot_w=BOOT_W)
    wing += A.stab_marks(stab_edges, ST_S0 + 0.3, ST_HALF - 0.4, line_w=LINE_W, boot_w=BOOT_W)
    rows = fin_rows()
    le = [(X(a), z) for z, a, _ in rows[2:10]]
    fin = A.fin_marks(le, ((X(rows[2][2] - 1.8), ZT + 0.3), (X(rows[8][2] - 1.3), rows[8][0])), LINE_W, BOOT_W, front=front)
    return wing, fin


def refine(m, head_on, front):
    """できた材質に細部の印を重ねる（#1240。A.refine）。形は足さないので輪郭は変わらない"""
    # 正面・真後ろでは扉の面が縁の線になり、枠が胴の縁の点に見えるので描かない
    doors = [] if head_on else A.door_marks([X(a) for a in DOOR_A], *DOOR_Z)
    lines = A.seam_marks([A.line_x(X(a)) for a in SEAM_A]) + doors
    A.refine(m["fus"], lines + A.tail_exhaust_marks(X(L)) + MASK_MARKS)
    A.lines_on_company(m["fus"], lines)
    A.refine(m["cockpit"], A.windshield_post(fus, X(4.0), X(2.6), 0.52, front))
    A.refine(m["skin"], A.nacelle_marks(X(ENG_A0), ENG_A1 - ENG_A0))
    A.refine(m["wing"], A.fairing_marks(wing_edges, 3.7) + A.wing_panel_marks(wing_edges, (R, TIP_ROUND), (10.8, 17.0, 23.8), front=0.78, rear=0.4)
             + A.spoiler_marks(wing_edges, ((4.8, 7.2), (7.7, 10.1), (12.0, 14.4), (14.9, 17.3)), 0.25, 0.37)
             + A.flap_rail_marks(wing_edges, (6.2, 11.2, 17.0)))


def materials(front=False, head_on=False):
    m = {}
    wing_marks, fin_marks = detail_marks(front) if DETAIL else ((), ())
    m["fus"] = A.skin("a350_fus", FINISH, upper_white=ZC + 0.08)
    A.company_fus_band(m["fus"], (ZC - 0.5, ZC + 0.08), (X(MID), X(NOSE)))   # 窓の下の帯は会社の色1（#822。元の絵に帯は無い）
    m["skin"] = A.skin("a350_skin", FINISH)                       # ナセル
    m["plain"] = A.skin("a350_plain", FINISH)                     # エンジンの柱・翼の付け根の覆い（印を入れない）
    m["wing"] = A.skin("a350_wing", FINISH, marks=wing_marks)     # 主翼・水平尾翼
    m["tail"] = A.paint("a350_tail_front" if front else "a350_tail", TAIL, marks=fin_marks)
    A.company_tail(m["tail"], fin_marks)   # 尾翼は会社の色1（#822）
    m["glass"] = A.glass("a350_glass", (0.022, 0.032, 0.048))
    m["cockpit"] = A.glass("a350_cockpit", (0.022, 0.032, 0.048))   # 正面の窓（桟を入れる）
    m["engine"] = mat("a350_engine", (0.03, 0.03, 0.033), rough=0.6, bump=(40, 0.3))
    m["hub"] = mat("a350_hub", (0.25, 0.25, 0.26), rough=0.35, metal=0.8)
    m["tire"] = mat("a350_tire", (0.02, 0.02, 0.022), rough=0.8)
    m["strut"] = mat("a350_strut", (0.35, 0.36, 0.37), rough=0.4, metal=0.7)
    refine(m, head_on, front)
    return m


def fuselage(P, m):
    nose = [NOSE * (1 - math.cos(math.pi / 2 * i / 18)) for i in range(1, 19)]
    xs = [X(a) for a in [0.03] + nose[1:] + [9.0, 12.0, 16.0, 20.0, 24.0, 28.0, 32.0, 36.0, MID]
          + [MID + (L - 0.05 - MID) * i / 26 for i in range(1, 27)]]
    _, hw, zb, zt = fus(X(L - 0.05))
    A.body("fus", xs, fus, m["fus"], P, tip0=(X(0.0), 0.0, ZN), tip1=(X(L), 0.0, (zb + zt) / 2))
    n = int(0.76 * L - 8.0)
    starts = [8.0 + i * 1.0 for i in range(n)]   # 客室の小窓（a = 8〜0.76L。前の仮の絵の窓の線の範囲）
    spans = A.windows_beside_doors([(X(a0 + 0.45), X(a0)) for a0 in starts], [X(a) for a in DOOR_A])   # 扉の所の窓は抜く（#1240）
    A.cabin_windows(fus, spans, ZC + 0.6, ZC + 1.05, m, P)   # 夜に灯る（#963）
    for side in (-1, 1):
        A.side_window(f"cwin{side}", fus, X(5.2), X(4.2), ZC + 1.45, ZC + 1.95, side, m["glass"], P)
    for k, (t0, t1) in enumerate(((math.pi / 2 - 0.95, math.pi / 2 - 0.1), (math.pi / 2 + 0.1, math.pi / 2 + 0.95))):
        A.body_patch(f"wsh{k}", fus, X(4.0), X(2.6), lambda x, t0=t0, t1=t1: (t0, t1), m["cockpit"], P)


def wings(P, m):
    ss = [0.9, R] + [R + (TIP_ROUND - R) * i / 12 for i in range(1, 13)] + [HALF - 0.45, HALF - 0.22, HALF - 0.08, HALF - 0.005]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = wing_edges(s)
            t = 0.12 + (0.09 - 0.12) * min(1.0, (s - 0.9) / (HALF - 0.9))
            st.append((sign * s, le, le - te, wing_z(s), t))
        A.surface(f"wing{sign}", st, m["wing"], P, camber=0.02)
    A.wing_fillet("fair", fus, wing_edges, wing_z, 0.12, m["plain"], P)


def engines(P, m):
    le = le_a(ENG_S)
    plen = ENG_A1 - ENG_A0
    for sign in (-1, 1):
        y = sign * ENG_S
        A.jet_nacelle(f"e{sign}", X(ENG_A0), y, POD_ZC, plen, POD_R, m, P, back=0.66, cone=0.45)
        # 柱: 下はナセルの中、上は翼の中。前の縁はナセルの前から 1.0m、翼の前の縁の 0.3m 後ろへ後退する
        A.pylon(f"py{sign}", y, (POD_ZC + POD_R - 0.15, X(ENG_A0 + 1.0), plen - 1.3), (wing_z(ENG_S) + 0.05, X(le + 0.3), 2.8),
                m["plain"], P, t=0.9)   # 太い柱（0.3m では南（s）・東（e）で柱が 1〜2px の線になり、エンジンが翼から離れて見えた）


def tail(P, m, head_on):
    ss = [0.3, ST_S0] + [ST_S0 + (ST_HALF - 0.4 - ST_S0) * i / 5 for i in range(1, 6)] + [ST_HALF - 0.25, ST_HALF - 0.12, ST_HALF - 0.03]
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
    P = pivot("a350", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = A.night(materials(front=variant == "se", head_on=variant in ("se", "nw")))
    fuselage(P, m)
    wings(P, m)
    engines(P, m)
    tail(P, m, variant in ("se", "nw"))
    _, _, zb, zt = fus(X(L - 0.05))
    A.nav_lights(wing_edges, wing_z, HALF, (X(L) - 0.02, (zb + zt) / 2), m, P)   # 夜の翼の端と尾の灯（#963）
    return P
