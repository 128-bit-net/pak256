"""プロペラの旅客機（Constellation 級。pak256_airliner_constellation。前の仮の絵を #766 で描き直した）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
置き方は前の仮の絵（Pillow。#766 で外した）と同じ: 胴の真ん中が基準点で道の中心。
512 のセルの (256, 320) が原点。車両の拡大は掛けない（飛行機は実物の大きさ。docs/standards.md の 4 章）。
長さ・翼の幅・高さは draw_aircraft.py の CONSTELLATION の値（長さは length_units(29.03) × 1.65 = 29.7m、翼の幅 37.49m、高さ 7.19m）。
形: 機首が下がり尾が上がる胴、先の細い低翼、翼の 4 発の星型エンジン（3 枚のプロペラ）、3 枚の垂直尾翼（真ん中と水平尾翼の両端）、
前輪式（脚は格納式なので描かない。#805）、客室の小窓の列と、その下の赤の帯。前の仮の絵の値に寄せた（下の値の注）。
尾翼 (206, 170, 56) と帯 (150, 40, 40) の色は前の仮の絵と同じ。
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

REAL_LENGTH_M = 29.03
SPAN_M = 37.49
HEIGHT_M = 7.19

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く胴の長さ（29.7m）
HALF = SPAN_M / 2
TAIL = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: 尾翼 (206, 170, 56)（DC-3 と同じく、日陰で今の色になるよう線形の値を約 1.4 倍）
STRIPE = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: 窓の下の帯 (150, 40, 40)（約 1.3 倍）

# 胴（前の仮の絵: 半径 1.65m、下 1.4m。円筒は 0.7L まで）。機首の先を下げ（ZN）、尾を上げる（実物のいるかの形に寄せる）
R, Z0, ZT, ZN = 1.65, 1.4, 4.7, 2.75
MID = 0.7 * L
# 主翼（前の仮の絵: 前の縁 10.0 + (|s| − r) × 0.1、弦 5.4 → 2.2、高さ 1.9 + (|s| − r) × 0.08）
LE0, SWEEP, RC, TC = 10.0, 0.1, 5.4, 2.2
WZ0, DIH = 1.9, 0.08
TIP_ROUND = HALF - 0.9
# エンジン（前の仮の絵: s = 4.8・9.2、前は翼の前の縁の 3.0m 前、半径 0.7m、プロペラの半径 1.8m）
PODS = (4.8, 9.2)
PROP_R = 1.8
FIN_T, FIN_T_HEAD = 0.22, 0.42   # 垂直尾翼の厚さ（正面・真後ろ（se・nw）は端から見て 2〜3px に読める厚さ）
LINE_W, BOOT_W = 0.34, 0.8
# 細部の位置（#1240。a は機首からの距離）。扉は窓の列の前と後ろに置くので、窓は減らない。継ぎ目は主翼の付け根の前と後ろ・尾のすぼまり
DOOR_A, DOOR_Z = (4.95, 21.2), (Z0 + R - 0.5, Z0 + R + 1.15)
SEAM_A = (8.55, 16.55, 23.0)
RIBS = (7.0, 11.6, 15.2)


def X(a):
    return L / 2 - a


def _e(u):
    u = min(max(u, 0.0), 1.0)
    return math.sqrt(1 - (1 - u) ** 2)


def fus(x):
    """胴の断面 (cy, hw, zb, zt)。機首は下がった楕円、後ろは尾へ絞りながら下を大きく上げる"""
    a = L / 2 - x
    if a <= MID:
        return 0.0, R * _e(a / 4.6), ZN - (ZN - Z0) * _e(a / 4.0), ZN + (ZT - ZN) * _e(a / 6.0)
    u = (a - MID) / (L - MID)
    return 0.0, R * (1 - 0.82 * u ** 1.5), Z0 + 2.0 * u ** 1.3, ZT - 0.65 * u ** 2.5


def le_a(s):
    return LE0 + max(0.0, abs(s) - R) * SWEEP


def chord(s):
    return RC + (TC - RC) * max(0.0, abs(s) - R) / (HALF - R)


def wing_z(s):
    return WZ0 + max(0.0, abs(s) - R) * DIH


def wing_edges(s):
    le = le_a(s)
    return A.rounded_tip(s, TIP_ROUND, HALF, X(le), X(le + chord(s)), front=0.3)


ST_A, ST_HALF, ST_RC, ST_TC, ST_SWEEP = 0.86 * L, 5.4, 3.4, 1.5, 0.2


def stab_edges(s):
    """水平尾翼（前の仮の絵: 付け根の前の縁 0.86L、幅の半分 5.4、弦 3.4 → 1.5、前の縁の後退 0.2）。端は端の尾翼に付くので丸めない"""
    t = max(0.0, abs(s) - 0.9)
    le = ST_A + t * ST_SWEEP
    return X(le), X(le + ST_RC + (ST_TC - ST_RC) * t / (ST_HALF - 0.9))


def stab_z(s):
    return Z0 + R + 0.3 + max(0.0, abs(s) - 0.9) * 0.06


# 真ん中の垂直尾翼（前の仮の絵: 前の縁 (0.84L, 胴の上) から (27.05, 7.19) へ、後ろの縁は (29.5, 4.05) から (30.0, 7.19) へ）。z, 前の縁 a, 後ろの縁 a
FIN = ((4.0, 23.9, 29.5), (4.6, 24.9, 29.6), (5.2, 25.4, 29.7), (5.8, 25.9, 29.8), (6.4, 26.4, 29.86), (6.85, 26.75, 29.9),
       (7.05, 26.95, 29.82), (7.15, 27.15, 29.68), (HEIGHT_M, 27.45, 29.4))
# 端の垂直尾翼（前の仮の絵: 水平尾翼の端の上へ 3.0m。実物に寄せて下へも少し出し、上下を丸める）。z, 前の縁 a, 後ろの縁 a
_TZ = stab_z(ST_HALF)
_TLE = ST_A + (ST_HALF - 0.9) * ST_SWEEP
END_FIN = ((_TZ - 0.85, _TLE + 0.45, _TLE + 1.95), (_TZ - 0.6, _TLE + 0.12, _TLE + 2.25), (_TZ, _TLE, _TLE + 2.3),
           (_TZ + 1.0, _TLE + 0.06, _TLE + 2.2), (_TZ + 2.0, _TLE + 0.2, _TLE + 2.05), (_TZ + 2.6, _TLE + 0.35, _TLE + 1.9),
           (_TZ + 2.88, _TLE + 0.55, _TLE + 1.72), (_TZ + 3.0, _TLE + 0.85, _TLE + 1.45))


def detail_marks(front):
    wing = A.wing_marks(wing_edges, flap=(1.9, 11.5), aileron=(11.5, TIP_ROUND), boot=(1.9, TIP_ROUND),
                        flap_c=0.22, aileron_c=0.26, line_w=LINE_W, boot_w=BOOT_W)
    wing += A.stab_marks(stab_edges, 0.9, ST_HALF - 0.1, line_w=LINE_W, boot_w=BOOT_W)
    fin = A.fin_marks([(X(a), z) for z, a, _ in FIN[1:7]], ((X(28.55), 4.4), (X(28.85), 6.95)), LINE_W, BOOT_W, front=front)
    end = A.fin_marks([(X(a), z) for z, a, _ in END_FIN[2:7]], ((X(_TLE + 1.55), _TZ - 0.5), (X(_TLE + 1.45), _TZ + 2.75)),
                      LINE_W, BOOT_W, front=front)
    end.append((A.LINE, [((X(_TLE + 0.3), _TZ), (X(_TLE + 2.05), _TZ))], 0.24, "xz"))   # 水平尾翼が付く所の線（会社の色の 1 段下。#1240）
    return wing, fin, end


def cowl(s):
    """横 s のエンジンの、カウリングの輪と排気管の印"""
    a = le_a(s) - 3.0 + 1.2
    return A.cowl_marks(X(a)) + A.exhaust_marks(X(a + 0.1), 1.3, wing_z(s) + 0.15)


def refine(m, head_on):
    """細部の印（#1240。A.refine_prop）。内と外のエンジンは前後にずれているので、ナセルの材質を分ける"""
    A.refine_prop(m, head_on, [X(a) for a in DOOR_A], DOOR_Z, [X(a) for a in SEAM_A],
                  pods={"skin": cowl(PODS[0]), "skin1": cowl(PODS[1])}, band="stripe", windshield=(fus, X(3.0), X(2.0)),
                  wing_marks=A.fairing_marks(wing_edges, R + 0.5)
                  + A.wing_panel_marks(wing_edges, (R, TIP_ROUND), RIBS, front=0.78, rear=0.4))


def materials(front=False, head_on=False):
    m = {}
    wing_marks, fin_marks, end_marks = detail_marks(front) if DETAIL else ((), (), ())
    m["fus"] = A.skin("con_fus", FINISH, upper_white=Z0 + R + 0.1)
    m["skin"] = A.skin("con_skin", FINISH)                       # ナセル
    m["skin1"] = A.skin("con_skin1", FINISH)                     # 外のエンジンのナセル
    m["plain"] = A.skin("con_plain", FINISH)                     # 翼の付け根の覆い（印を入れない）
    m["wing"] = A.skin("con_wing", FINISH, marks=wing_marks)     # 主翼・水平尾翼
    sfx = "_front" if front else ""
    m["tail"] = A.paint("con_tail" + sfx, TAIL, marks=fin_marks)
    A.company_tail(m["tail"], fin_marks)   # 尾翼は会社の色1（#822）
    m["tail_end"] = A.paint("con_tail_end" + sfx, TAIL, marks=end_marks)   # 端の尾翼は印の位置が違うので材質を分ける
    A.company_tail(m["tail_end"], end_marks)   # 端の尾翼も会社の色1（#822）
    m["stripe"] = A.paint("con_stripe", STRIPE)
    A.company_band(m["stripe"])   # 窓の下の帯は会社の色1（#822）
    m["glass"] = A.glass("con_glass", (0.022, 0.032, 0.048))
    m["cockpit"] = A.glass("con_cockpit", (0.022, 0.032, 0.048))   # 正面の窓（桟を入れる）
    m["engine"] = mat("con_engine", (0.03, 0.03, 0.033), rough=0.6, bump=(40, 0.3))
    m["blade"] = mat("con_blade", (0.035, 0.035, 0.04), rough=0.45, metal=0.3)
    m["hub"] = mat("con_hub", (0.25, 0.25, 0.26), rough=0.35, metal=0.8)
    m["tire"] = mat("con_tire", (0.02, 0.02, 0.022), rough=0.8)
    m["strut"] = mat("con_strut", (0.35, 0.36, 0.37), rough=0.4, metal=0.7)
    refine(m, head_on)
    return m


def fuselage(P, m):
    nose = [5.2 * (1 - math.cos(math.pi / 2 * i / 14)) for i in range(1, 15)]
    xs = [X(a) for a in [0.03] + nose[1:] + [6.2, 7.6, 9.5, 12.0, 15.0, 18.0, MID]
          + [MID + (L - 0.05 - MID) * i / 22 for i in range(1, 23)]]
    _, hw, zb, zt = fus(X(L - 0.05))
    A.body("fus", xs, fus, m["fus"], P, tip0=(X(0.0), 0.0, ZN), tip1=(X(L), 0.0, (zb + zt) / 2))
    zc = Z0 + R
    starts = [5.8 + i * 1.0 for i in range(15)]   # 客室の小窓（前の仮の絵の窓の帯の範囲 5.5〜0.7L）
    A.cabin_windows(fus, [(X(a0 + 0.5), X(a0)) for a0 in starts], zc + 0.35, zc + 0.85, m, P)   # 夜に灯る（#963）
    for side in (-1, 1):
        A.side_window(f"cwin{side}", fus, X(3.3), X(2.5), zc + 0.55, zc + 0.95, side, m["glass"], P)
        # 窓の下の赤の帯（前の仮の絵: 5.0k〜0.7L、高さ zc − 0.25〜zc + 0.08）
        A.side_window(f"band{side}", fus, X(MID), X(4.6), zc - 0.25, zc + 0.08, side, m["stripe"], P, nx=24)
    for k, (t0, t1) in enumerate(((math.pi / 2 - 0.95, math.pi / 2 - 0.1), (math.pi / 2 + 0.1, math.pi / 2 + 0.95))):
        A.body_patch(f"wsh{k}", fus, X(3.0), X(2.0), lambda x, t0=t0, t1=t1: (t0, t1), m["cockpit"], P)


def wings(P, m):
    ss = [1.2, 2.0, 3.0, 4.2, 5.6, 7.0, 8.6, 10.2, 11.8, 13.4, 15.0, 16.4, TIP_ROUND, HALF - 0.6, HALF - 0.32, HALF - 0.14, HALF - 0.005]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = wing_edges(s)
            t = 0.15 + (0.10 - 0.15) * min(1.0, (s - 1.2) / (HALF - 1.2))
            st.append((sign * s, le, le - te, wing_z(s), t))
        A.surface(f"wing{sign}", st, m["wing"], P, camber=0.02)
    A.wing_fillet("fair", fus, wing_edges, wing_z, 0.15, m["plain"], P, up=0.3)   # 上の端は会社の色の帯に掛けない


def engines(P, m):
    for sign in (-1, 1):
        for k, s in enumerate(PODS):
            y, le = sign * s, le_a(s)
            zn = wing_z(s) - 0.15
            nf = le - 3.0
            nb = le + chord(s) * (0.65 if k == 0 else 0.6)   # 内側のナセルは主脚を収めるので少し長い
            nac = ((nf + 0.15, 0.62, zn - 0.62, zn + 0.62), (nf + 1.1, 0.7, zn - 0.7, zn + 0.68),
                   (le + 0.5, 0.68, zn - 0.7, zn + 0.55), (le + (nb - le) * 0.6, 0.45, zn - 0.55, zn + 0.3), (nb - 0.2, 0.16, zn - 0.2, zn + 0.2))
            A.radial_engine(f"e{sign}{k}", X, y, zn, nf, lambda a, nac=nac: A.interp(nac, a), [r[0] for r in nac],
                            (nb, zn), m if k == 0 else dict(m, skin=m["skin1"]), P, PROP_R, cowl_r=0.58)


def tail_fairings(P, m):
    """3 枚の垂直尾翼の付け根の覆い（#1240）: 真ん中は胴の背に沿う低い畝、端の 2 枚は水平尾翼との交わりを包む紡錘形。
    どれも前後の端を尾翼の縁の内側で細らせるので、輪郭に出ない"""
    A.spindle("tfair", X(24.6), X(29.3), 0.0, 0.3, 0.34, lambda x: fus(x)[3], m["plain"], P)
    for sign in (-1, 1):   # 尾翼の内側だけに出す（外の面に出すと、小さな銀の点に見える。外の面は end_marks の線）
        A.spindle(f"efair{sign}", X(_TLE + 0.1), X(_TLE + 1.6), sign * (ST_HALF - 0.28), 0.3, 0.15, lambda x: _TZ, m["plain"], P)


def tail(P, m, head_on):
    ss = [0.3, 0.9, 2.0, 3.0, 4.0, 4.8, ST_HALF]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = stab_edges(s)
            st.append((sign * s, le, le - te, stab_z(s), 0.1))
        A.surface(f"stab{sign}", st, m["wing"], P)
    tail_fairings(P, m)
    t = FIN_T_HEAD if head_on else FIN_T

    def fin(name, rows, y, mm):
        st = [(z, X(le), te - le, y, min(0.24 if head_on else 0.12, t / (te - le))) for z, le, te in rows]
        f = A.surface(name, st, mm, P, vertical=True)
        f.visible_diffuse = False
        f.visible_glossy = False
    fin("fin", FIN, 0.0, m["tail"])
    for sign in (-1, 1):
        fin(f"efin{sign}", END_FIN, sign * ST_HALF, m["tail_end"])


def build(variant):
    P = pivot("con", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = A.night(materials(front=variant == "se", head_on=variant in ("se", "nw")))
    fuselage(P, m)
    wings(P, m)
    engines(P, m)
    tail(P, m, variant in ("se", "nw"))
    _, _, zb, zt = fus(X(L - 0.05))
    A.nav_lights(wing_edges, wing_z, HALF, (X(L) - 0.02, (zb + zt) / 2), m, P)   # 夜の翼の端と尾の灯（#963）
    return P
