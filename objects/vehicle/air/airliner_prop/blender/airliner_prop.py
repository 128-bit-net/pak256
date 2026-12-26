"""プロペラの旅客機（DC-6 級。pak256_airliner_prop。前の仮の絵を #766 で描き直した）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
置き方は前の仮の絵（Pillow。#766 で外した）と同じ: 胴の真ん中が基準点で道の中心。
512 のセルの (256, 320) が原点。車両の拡大は掛けない（飛行機は実物の大きさ。docs/standards.md の 4 章）。
長さ・翼の幅・高さは draw_aircraft.py の PROP の値（長さは length_units(32.18) × 1.65 = 33.0m、翼の幅 35.81m、高さ 8.66m）。
形: 丸い機首の円筒の胴、上反角の付いた先の細い低翼、翼の 4 発の星型エンジン（3 枚のプロペラ）、後ろへ長い背びれから立つ垂直尾翼と
水平尾翼、前輪式（脚は格納式なので描かない。#805）、客室の小窓の列と、その下の緑の帯。前の仮の絵の値に寄せた（下の値の注）。
尾翼 (44, 122, 78) と帯 (36, 108, 66) の色は前の仮の絵と同じ。
地肌と細部は DC-3 級（airliner_dc3.py）と同じ: 胴の上が白の塗装、下と翼は銀（FINISH "C"）、細部あり（DETAIL）。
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

FINISH = "C"     # 地肌の仕上げ（parts_air.skin）。DC-3 級の見本で決めた
DETAIL = True    # 細部: 補助翼・フラップ・昇降舵・方向舵の区切り線と、主翼・尾翼の前の縁の黒い防氷の帯

REAL_LENGTH_M = 32.18
SPAN_M = 35.81
HEIGHT_M = 8.66

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く胴の長さ（33.0m）
HALF = SPAN_M / 2
TAIL = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: 尾翼 (44, 122, 78)（DC-3 と同じく、日陰で今の色になるよう線形の値を約 1.4 倍）
STRIPE = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: 窓の下の帯 (36, 108, 66)（胴の側面は日陰が多いので約 1.3 倍）

# 胴（前の仮の絵: 半径 1.7m、下 1.9m）
R, Z0, ZT, ZN = 1.7, 1.9, 5.3, 3.5
MID = 21.5                       # 円筒の後ろの端（a）
# 主翼（前の仮の絵: 前の縁 11.6 + (|s| − r) × 0.06、弦 5.8 → 2.2、高さ 2.35 + (|s| − r) × 0.11）
LE0, SWEEP, RC, TC = 11.6, 0.06, 5.8, 2.2
WZ0, DIH = 2.35, 0.11
TIP_ROUND = HALF - 0.8
# エンジン（前の仮の絵: s = 4.9・9.4、前は翼の前の縁の 3.3m 前、軸は翼の 0.15m 下、プロペラの半径 1.95m）
PODS = (4.9, 9.4)
PROP_R = 1.95
FIN_T, FIN_T_HEAD = 0.24, 0.45   # 垂直尾翼の厚さ（正面・真後ろ（se・nw）は端から見て 2〜3px に読める厚さ）
LINE_W, BOOT_W = 0.34, 0.8
# 細部の位置（#1240。a は機首からの距離）。扉は窓の列の前と後ろに置くので、窓は減らない。継ぎ目は主翼の付け根の前と後ろ・尾のすぼまり
DOOR_A, DOOR_Z = (4.8, 22.0), (Z0 + R - 0.7, Z0 + R + 1.05)
SEAM_A = (9.35, 18.35, 24.0)
RIBS = (7.1, 11.6, 14.6)
POD_TAIL_K = 0.7                  # 内側のナセルの尾（翼の後ろの出っ張り）の明るさの倍率


def X(a):
    return L / 2 - a


def _e(u):
    u = min(max(u, 0.0), 1.0)
    return math.sqrt(1 - (1 - u) ** 2)


def fus(x):
    """胴の断面 (cy, hw, zb, zt)。機首は楕円で丸め、後ろは尾へ絞りながら下を上げる"""
    a = L / 2 - x
    if a <= MID:
        return 0.0, R * _e(a / 4.0), ZN - (ZN - Z0) * _e(a / 3.4), ZN + (ZT - ZN) * _e(a / 4.6)
    u = (a - MID) / (L - MID)
    return 0.0, R * (1 - 0.82 * u ** 1.5), Z0 + 2.1 * u ** 1.3, ZT - 0.6 * u ** 3


def le_a(s):
    return LE0 + max(0.0, abs(s) - R) * SWEEP


def chord(s):
    return RC + (TC - RC) * max(0.0, abs(s) - R) / (HALF - R)


def wing_z(s):
    return WZ0 + max(0.0, abs(s) - R) * DIH


def wing_edges(s):
    le = le_a(s)
    return A.rounded_tip(s, TIP_ROUND, HALF, X(le), X(le + chord(s)), front=0.3)


ST_A, ST_HALF, ST_RC, ST_TC, ST_SWEEP = 27.6, 7.0, 4.0, 1.8, 0.25


def stab_edges(s):
    """水平尾翼（前の仮の絵: 付け根の前の縁 27.6、幅の半分 7.0、弦 4.0 → 1.8、前の縁の後退 0.25）"""
    t = max(0.0, abs(s) - 1.0)
    le = ST_A + t * ST_SWEEP
    c = ST_RC + (ST_TC - ST_RC) * t / (ST_HALF - 1.0)
    return A.rounded_tip(s, ST_HALF - 0.5, ST_HALF, X(le), X(le + c), front=0.4)


def stab_z(s):
    return Z0 + R + 0.3 + max(0.0, abs(s) - 1.0) * 0.06


# 垂直尾翼（前の仮の絵: 前の縁は背びれ (23.6, 5.3) から (29.3, 8.66) へ、後ろの縁は (32.85, 4.6) から (31.4, 8.66) へ）。z, 前の縁 a, 後ろの縁 a
FIN = ((4.6, 22.6, 32.85), (5.3, 23.65, 32.6), (5.8, 24.5, 32.43), (6.4, 25.5, 32.22), (7.0, 26.5, 32.02), (7.6, 27.5, 31.8),
       (8.1, 28.35, 31.62), (8.45, 28.95, 31.48), (8.6, 29.3, 31.38), (HEIGHT_M, 29.8, 31.1))


def detail_marks(front):
    wing = A.wing_marks(wing_edges, flap=(1.9, 11.0), aileron=(11.0, TIP_ROUND), boot=(1.9, TIP_ROUND),
                        flap_c=0.22, aileron_c=0.26, line_w=LINE_W, boot_w=BOOT_W)
    wing += A.stab_marks(stab_edges, 1.0, ST_HALF - 0.5, line_w=LINE_W, boot_w=BOOT_W)
    le = [(X(a), z) for z, a, _ in FIN[1:8]]
    fin = A.fin_marks(le, ((X(31.4), 5.0), (X(30.35), 8.35)), LINE_W, BOOT_W, front=front)
    return wing, fin


def cowl(s):
    """横 s のエンジンの、カウリングの輪と排気管の印"""
    a = le_a(s) - 3.3 + 1.3
    return A.cowl_marks(X(a)) + A.exhaust_marks(X(a + 0.1), 1.4, wing_z(s) + 0.15)


def refine(m, head_on):
    """細部の印（#1240。A.refine_prop）。内と外のエンジンは前後にずれているので、ナセルの材質を分ける"""
    A.refine_prop(m, head_on, [X(a) for a in DOOR_A], DOOR_Z, [X(a) for a in SEAM_A],
                  pods={"skin": cowl(PODS[0]) + [A.x_band(X(L), wing_edges(PODS[0])[1] + 0.1, POD_TAIL_K)], "skin1": cowl(PODS[1])}, band="stripe", windshield=(fus, X(2.4), X(1.4)),
                  wing_marks=A.fairing_marks(wing_edges, R + 0.5)
                  + A.wing_panel_marks(wing_edges, (R, TIP_ROUND), RIBS, front=0.78, rear=0.4))


def materials(front=False, head_on=False):
    m = {}
    wing_marks, fin_marks = detail_marks(front) if DETAIL else ((), ())
    m["fus"] = A.skin("dc6_fus", FINISH, upper_white=Z0 + R - 0.05)
    m["skin"] = A.skin("dc6_skin", FINISH)                       # ナセル
    m["skin1"] = A.skin("dc6_skin1", FINISH)                     # 外のエンジンのナセル
    m["plain"] = A.skin("dc6_plain", FINISH)                     # 翼の付け根の覆い（印を入れない）
    m["wing"] = A.skin("dc6_wing", FINISH, marks=wing_marks)     # 主翼・水平尾翼
    m["tail"] = A.paint("dc6_tail_front" if front else "dc6_tail", TAIL, marks=fin_marks)
    A.company_tail(m["tail"], fin_marks)   # 尾翼は会社の色1（#822）
    m["stripe"] = A.paint("dc6_stripe", STRIPE)
    A.company_band(m["stripe"])   # 窓の下の帯は会社の色1（#822）
    m["glass"] = A.glass("dc6_glass", (0.022, 0.032, 0.048))
    m["pod_tail"] = A.refine(A.skin("dc6_pod_tail", FINISH), [A.x_band(X(L), X(0.0), POD_TAIL_K)])   # 翼の上に続く、ナセルの尾
    m["cockpit"] = A.glass("dc6_cockpit", (0.022, 0.032, 0.048))   # 正面の窓（桟を入れる）
    m["engine"] = mat("dc6_engine", (0.03, 0.03, 0.033), rough=0.6, bump=(40, 0.3))
    m["blade"] = mat("dc6_blade", (0.035, 0.035, 0.04), rough=0.45, metal=0.3)
    m["hub"] = mat("dc6_hub", (0.25, 0.25, 0.26), rough=0.35, metal=0.8)
    m["tire"] = mat("dc6_tire", (0.02, 0.02, 0.022), rough=0.8)
    m["strut"] = mat("dc6_strut", (0.35, 0.36, 0.37), rough=0.4, metal=0.7)
    refine(m, head_on)
    return m


def fuselage(P, m):
    nose = [4.6 * (1 - math.cos(math.pi / 2 * i / 14)) for i in range(1, 15)]
    xs = [X(a) for a in [0.03] + nose[1:] + [5.5, 7.0, 9.0, 12.0, 15.0, 18.0, MID]
          + [MID + (L - 0.05 - MID) * i / 24 for i in range(1, 25)]]
    _, hw, zb, zt = fus(X(L - 0.05))
    A.body("fus", xs, fus, m["fus"], P, tip0=(X(0.0), 0.0, ZN), tip1=(X(L), 0.0, (zb + zt) / 2))
    zc = Z0 + R
    starts = [5.6 + i * 1.0 for i in range(16)]   # 客室の小窓（前の仮の絵の 16 個）
    A.cabin_windows(fus, [(X(a0 + 0.5), X(a0)) for a0 in starts], zc + 0.2, zc + 0.72, m, P)   # 夜に灯る（#963）
    for side in (-1, 1):
        A.side_window(f"cwin{side}", fus, X(3.2), X(2.4), zc + 0.75, zc + 1.15, side, m["glass"], P)
        # 窓の下の緑の帯（胴の絞りに沿う）
        A.side_window(f"band{side}", fus, X(26.0), X(4.0), zc - 0.5, zc - 0.05, side, m["stripe"], P, nx=24)
    for k, (t0, t1) in enumerate(((math.pi / 2 - 0.95, math.pi / 2 - 0.1), (math.pi / 2 + 0.1, math.pi / 2 + 0.95))):
        A.body_patch(f"wsh{k}", fus, X(2.4), X(1.4), lambda x, t0=t0, t1=t1: (t0, t1), m["cockpit"], P)


def wings(P, m):
    ss = [1.2, 2.0, 3.0, 4.2, 5.6, 7.0, 8.6, 10.2, 11.8, 13.4, 15.0, TIP_ROUND, HALF - 0.5, HALF - 0.28, HALF - 0.12, HALF - 0.005]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = wing_edges(s)
            t = 0.15 + (0.10 - 0.15) * min(1.0, (s - 1.2) / (HALF - 1.2))
            st.append((sign * s, le, le - te, wing_z(s), t))
        A.surface(f"wing{sign}", st, m["wing"], P, camber=0.02)
    A.wing_fillet("fair", fus, wing_edges, wing_z, 0.15, m["plain"], P, up=0.2)   # 上の端は会社の色の帯に掛けない


def engines(P, m):
    for sign in (-1, 1):
        for k, s in enumerate(PODS):
            y, le = sign * s, le_a(s)
            zn = wing_z(s) - 0.15
            nf = le - 3.3
            nb = le + chord(s) + (0.8 if k == 0 else -0.2)   # 内側のナセルは翼の後ろへ出る（主脚を収める）
            nac = ((nf + 0.15, 0.66, zn - 0.66, zn + 0.66), (nf + 1.2, 0.76, zn - 0.76, zn + 0.72),
                   (le + 0.6, 0.74, zn - 0.76, zn + 0.6), (le + (nb - le) * 0.6, 0.5, zn - 0.6, zn + 0.35), (nb - 0.2, 0.18, zn - 0.25, zn + 0.2))
            A.radial_engine(f"e{sign}{k}", X, y, zn, nf, lambda a, nac=nac: A.interp(nac, a), [r[0] for r in nac],
                            (nb, zn), m if k == 0 else dict(m, skin=m["skin1"]), P, PROP_R, cowl_r=0.62)


def pod_tails(P, m):
    """内側のナセルの尾を、翼の後ろの縁の上へ続ける（#1240）。翼の後ろに出る端だけでは 1〜2px の棘に見えるので、翼の上から続く 1 つの形に見せる。
    後ろの端はナセルの中に収める（輪郭に出ない）"""
    s = PODS[0]
    te = wing_edges(s)[1]
    for sign in (-1, 1):
        A.spindle(f"pt{sign}", te + 1.9, te - 0.4, sign * s, 0.3, 0.16, lambda x: wing_z(s) - 0.02 + 0.09 * (x - te), m["pod_tail"], P)


def tail(P, m, head_on):
    ss = [0.3, 1.0, 2.2, 3.4, 4.6, 5.8, ST_HALF - 0.5, ST_HALF - 0.3, ST_HALF - 0.14, ST_HALF - 0.03]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = stab_edges(s)
            st.append((sign * s, le, le - te, stab_z(s), 0.1))
        A.surface(f"stab{sign}", st, m["wing"], P)
    t = FIN_T_HEAD if head_on else FIN_T
    st = [(z, X(le), te - le, 0.0, min(0.24 if head_on else 0.12, t / (te - le))) for z, le, te in FIN]
    f = A.surface("fin", st, m["tail"], P, vertical=True)
    f.visible_diffuse = False
    f.visible_glossy = False


def build(variant):
    P = pivot("dc6", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = A.night(materials(front=variant == "se", head_on=variant in ("se", "nw")))
    fuselage(P, m)
    wings(P, m)
    engines(P, m)
    pod_tails(P, m)
    tail(P, m, variant in ("se", "nw"))
    _, _, zb, zt = fus(X(L - 0.05))
    A.nav_lights(wing_edges, wing_z, HALF, (X(L) - 0.02, (zb + zt) / 2), m, P)   # 夜の翼の端と尾の灯（#963）
    return P
