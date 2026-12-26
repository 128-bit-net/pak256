"""プロペラの旅客機（Ju 52 級。pak256_airliner。前の仮の絵を #766 で描き直した）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
置き方は前の仮の絵（Pillow。#766 で外した）と同じ: 胴の真ん中が基準点で道の中心。
512 のセルの (256, 320) が原点。車両の拡大は掛けない（飛行機は実物の大きさ。docs/standards.md の 4 章）。
長さ・翼の幅は draw_aircraft.py の SPEC の値（長さは length_units(18.9) × 1.65 = 18.15m、翼の幅 29.25m）。高さは前の仮の絵の 4.5m。
形: 機首と両翼の 3 発の星型エンジン（3 枚のプロペラ）、角張った断面の胴と波板の地肌、厚い低翼（翼の後ろに補助翼・フラップの区切り）、
台形の垂直尾翼と水平尾翼、固定の主脚と尾輪、客室の小窓の列。前の仮の絵の値（エンジン・脚・尾翼の位置）に寄せた（下の値の注）。
尾翼の色 (60, 96, 140) は前の仮の絵と同じ。前の仮の絵に帯は無い。
地肌と細部は DC-3 級（airliner_dc3.py）と同じ: 胴の上が白の塗装、下と翼は銀（FINISH "C"）、細部あり（DETAIL）。
モデルの座標（親のローカル。m）: x = 前（機首が +L/2、尾が −L/2）、y = 右、z = 上。値の多くは機首から後ろへの距離 a で書き、X(a) で x にする。
"""
import math
import os
import sys

from common import mat, pivot
from vehicle_parts import bar

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import parts_air as A  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

FINISH = "C"     # 地肌の仕上げ（parts_air.skin）。DC-3 級の見本で決めた
DETAIL = True    # 細部: 補助翼・フラップ・昇降舵・方向舵の区切り線と、主翼・尾翼の前の縁の黒い帯

REAL_LENGTH_M = 18.9
SPAN_M = 29.25
HEIGHT_M = 4.5                   # 前の仮の絵の垂直尾翼の上の端

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く胴の長さ（18.15m）
HALF = SPAN_M / 2
TAIL = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: 尾翼 (60, 96, 140)（DC-3 と同じく、日陰で今の色になるよう線形の値を約 1.4 倍）

# 胴（前の仮の絵: 幅 2.3m、下 0.8m・上 3.0m。尾で下が 1.3m・上が 2.6m へ）。角張った断面（超楕円の次数 N_FUS）
HW, ZB, ZT = 1.15, 0.8, 3.0
N_FUS = 3.2
NOSE_A = 0.9                     # 胴の前の端（その前は機首のエンジン）
MID = 11.0                       # 胴の太さが一定の所の後ろの端（a）
CORR = (0.62, 0.05)              # 波板の畝の間隔（m。3px ほど）と明暗の強さ。細かいと縞・むらに見える
# 主翼（前の仮の絵: 付け根の前の縁 0.24L・後ろの縁 0.50L、端の前の縁 0.36L・後ろの縁 0.46L。真っ直ぐな台形）
LE_ROOT, TE_ROOT = 0.24 * L, 0.50 * L
LE_TIP, TE_TIP = 0.36 * L, 0.46 * L
WING_Z0, DIH = 1.15, 0.03
TIP_ROUND = HALF - 0.7
# エンジン（前の仮の絵: 翼のエンジンは s = 0.3 × 翼の幅の半分、前は 0.19L。機首のエンジンの軸は 1.75m。プロペラの半径 1.45m）
ENG_S, ENG_Z, ENG_COWL = 0.30 * HALF, 1.45, 0.19 * L + 0.25
NOSE_Z, NOSE_COWL = 1.75, 0.25
PROP_R = 1.4
# 脚（前の仮の絵: 主脚は 0.30L・s = 2.6、尾輪は 0.92L）。主輪は翼の前の縁の少し前（前の仮の絵の 0.30L は翼の下で、上から見て翼に隠れる。DC-3 で確かめた）
GEAR_A, GEAR_S, GEAR_R = 4.25, 2.9, 0.55
GEAR_LEG_W = 0.40               # 主脚の太い支柱の幅・厚さ（絵で 2px 以上。gear_braces）
TAIL_WHEEL_A = 0.92 * L
FIN_T, FIN_T_HEAD = 0.2, 0.42    # 垂直尾翼の厚さ（正面・真後ろ（se・nw）は端から見て 2〜3px に読める厚さ）
LINE_W, BOOT_W = 0.34, 0.8
# 細部の位置（#1240）。扉は窓の列と帯の後ろに置くので、窓は減らない。胴の枠は機首の後ろと、扉の後ろ
DOOR_A, DOOR_Z = 12.5, (1.15, 2.5)
SEAM_A = (3.5, 13.9)


def X(a):
    return L / 2 - a


def _e(u):
    u = min(max(u, 0.0), 1.0)
    return math.sqrt(1 - (1 - u) ** 2)


def fus(x):
    """胴の断面 (cy, hw, zb, zt)。前はエンジンの後ろから広がり（上は操縦席の窓へ上がる）、後ろは尾へ絞りながら下を上げる"""
    a = L / 2 - x
    if a <= MID:
        u = (a - NOSE_A) / (3.0 - NOSE_A)
        return 0.0, 0.74 + (HW - 0.74) * _e(u), 1.05 - (1.05 - ZB) * _e(u), 2.45 + (ZT - 2.45) * _e(u * 0.9)
    u = (a - MID) / (L - MID)
    return 0.0, HW * (1 - 0.74 * u ** 1.3), ZB + 0.55 * u ** 1.3, ZT - 0.4 * u ** 1.5


def wing_z(s):
    return WING_Z0 + abs(s) * DIH


def wing_edges(s):
    t = abs(s) / HALF
    le, te = X(LE_ROOT + (LE_TIP - LE_ROOT) * t), X(TE_ROOT + (TE_TIP - TE_ROOT) * t)
    return A.rounded_tip(s, TIP_ROUND, HALF, le, te, front=0.3)


def stab_edges(s):
    """水平尾翼（前の仮の絵: 付け根 0.82L〜0.99L、端 (幅の半分 0.34 × 翼の幅の半分) 0.90L〜0.98L）"""
    half = 0.34 * HALF
    t = abs(s) / half
    le, te = X(0.82 * L + 0.08 * L * t), X(0.99 * L - 0.01 * L * t)
    return A.rounded_tip(s, half - 0.4, half, le, te, front=0.4)


STAB_HALF, STAB_Z = 0.34 * HALF, 2.3
# 垂直尾翼（前の仮の絵: 前の縁 0.80L・高さ 2.5 から 0.92L・4.5 へ後退、上の弦は 0.92L〜0.99L、後ろの縁はほぼ縦）。z, 前の縁 a, 後ろの縁 a
FIN = ((2.4, 0.775 * L, L - 0.02), (2.7, 0.80 * L, L - 0.02), (3.1, 0.835 * L, L - 0.05), (3.5, 0.865 * L, L - 0.08),
       (3.9, 0.895 * L, L - 0.11), (4.2, 0.912 * L, L - 0.14), (4.38, 0.925 * L, L - 0.2), (4.46, 0.94 * L, L - 0.3),
       (HEIGHT_M, 0.955 * L, L - 0.45))


def detail_marks(front):
    wing = A.wing_marks(wing_edges, flap=(1.4, 9.6), aileron=(9.6, TIP_ROUND), boot=(1.5, TIP_ROUND),
                        flap_c=0.2, aileron_c=0.24, line_w=LINE_W, boot_w=BOOT_W)
    wing += A.stab_marks(stab_edges, 0.4, STAB_HALF - 0.4, line_w=LINE_W, boot_w=BOOT_W)
    le = [(X(a), z) for z, a, _ in FIN[1:6]]
    fin = A.fin_marks(le, ((X(0.975 * L), 2.75), (X(0.968 * L), 4.3)), LINE_W, BOOT_W, front=front)
    return wing, fin


def refine(m, head_on):
    """細部の印（#1240。A.refine_prop）: 機首覆いの輪 1・排気管 3（機首は胴の側面、両翼はナセル）・胴の枠 2・扉"""
    A.refine_prop(m, head_on, [X(DOOR_A)], DOOR_Z, [X(a) for a in SEAM_A],
                  pods={"skin": A.cowl_marks(X(NOSE_COWL + 0.6)) + A.exhaust_marks(X(ENG_COWL + 0.5), 1.1, ENG_Z + 0.3, h=0.24)},
                  fus_marks=A.exhaust_marks(X(0.95), 0.9, 1.68, h=0.24))   # 正面の窓は小さく、桟を入れると黒い点に割れるので入れない


def materials(front=False, head_on=False):
    m = {}
    wing_marks, fin_marks = detail_marks(front) if DETAIL else ((), ())
    m["fus"] = A.skin("ju_fus", FINISH, upper_white=1.75, corrugation=CORR)
    A.company_fus_band(m["fus"], (1.62, 1.92), (X(11.8), X(3.8)))   # 窓の下の帯は会社の色1（#822。元の絵に帯は無い）
    m["skin"] = A.skin("ju_skin", FINISH, corrugation=CORR)                      # エンジンのナセル
    m["wing"] = A.skin("ju_wing", FINISH, marks=wing_marks, corrugation=CORR)    # 主翼・水平尾翼
    m["tail"] = A.paint("ju_tail_front" if front else "ju_tail", TAIL, marks=fin_marks)
    A.company_tail(m["tail"], fin_marks)   # 尾翼は会社の色1（#822）
    m["glass"] = A.glass("ju_glass", (0.022, 0.032, 0.048))
    m["engine"] = mat("ju_engine", (0.03, 0.03, 0.033), rough=0.6, bump=(40, 0.3))
    m["blade"] = mat("ju_blade", (0.035, 0.035, 0.04), rough=0.45, metal=0.3)
    m["hub"] = mat("ju_hub", (0.25, 0.25, 0.26), rough=0.35, metal=0.8)
    m["tire"] = mat("ju_tire", (0.02, 0.02, 0.022), rough=0.8)
    m["strut"] = mat("ju_strut", (0.35, 0.36, 0.37), rough=0.4, metal=0.7)
    m["leg"] = mat("ju_leg", (0.035, 0.035, 0.04), rough=0.5, metal=0.3)            # 主脚の太い支柱（羽根に近い暗い灰）
    refine(m, head_on)
    return m


def fuselage(P, m):
    xs = [X(a) for a in [NOSE_A + 0.02, 1.1, 1.4, 1.7, 2.0, 2.4, 2.8, 3.2, 4.0, 6.0, 8.0, 10.0, MID]
          + [MID + (L - 0.04 - MID) * i / 18 for i in range(1, 19)]]
    _, hw, zb, zt = fus(X(L - 0.04))
    A.body("fus", xs, fus, m["fus"], P, n=N_FUS, tip0=(X(NOSE_A - 0.1), 0.0, 1.75), tip1=(X(L), 0.0, (zb + zt) / 2))
    starts = [0.24 * L + i * 0.07 * L for i in range(6)]   # 客室の小窓（前の仮の絵の 6 つ）
    A.cabin_windows(fus, [(X(a0 + 0.6), X(a0)) for a0 in starts], 1.95, 2.5, m, P, n=N_FUS)   # 夜に灯る（#963）
    for side in (-1, 1):
        A.side_window(f"cwin{side}", fus, X(2.6), X(2.0), 2.45, 2.85, side, m["glass"], P, n=N_FUS)
    # 操縦席の前の窓（上がっていく胴の上の斜めの面。左右 2 枚）
    for k, (t0, t1) in enumerate(((math.pi / 2 - 0.9, math.pi / 2 - 0.08), (math.pi / 2 + 0.08, math.pi / 2 + 0.9))):
        A.body_patch(f"wsh{k}", fus, X(2.3), X(1.55), lambda x, t0=t0, t1=t1: (t0, t1), m["glass"], P, n=N_FUS)


def wings(P, m):
    ss = [0.9, 1.6, 2.6, 3.6, 4.6, 5.8, 7.2, 8.6, 10.0, 11.4, 12.6, TIP_ROUND, HALF - 0.45, HALF - 0.25, HALF - 0.1, HALF - 0.005]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = wing_edges(s)
            t = 0.17 + (0.11 - 0.17) * min(1.0, (s - 0.9) / (HALF - 0.9))   # 厚い翼
            st.append((sign * s, le, le - te, wing_z(s), t))
        A.surface(f"wing{sign}", st, m["wing"], P, camber=0.02)


def engines(P, m):
    # 機首のエンジン: タウネンド環のカウリングから胴へつなぐ
    A.radial_engine("ne", X, 0.0, NOSE_Z, NOSE_COWL, lambda a: (0.7, NOSE_Z - 0.7, NOSE_Z + 0.7), [0.4, 0.7, 1.0, 1.3], (1.4, NOSE_Z),
                    m, P, PROP_R, cowl_r=0.66)
    # 翼のエンジン: 翼の前の縁から前へ出て、翼の下へ細る
    nac = ((ENG_COWL + 0.15, 0.62, ENG_Z - 0.62, ENG_Z + 0.62), (ENG_COWL + 0.6, 0.62, ENG_Z - 0.62, ENG_Z + 0.62),
           (ENG_COWL + 1.4, 0.55, ENG_Z - 0.6, ENG_Z + 0.48), (ENG_COWL + 2.4, 0.4, ENG_Z - 0.5, ENG_Z + 0.2),
           (ENG_COWL + 3.1, 0.2, ENG_Z - 0.35, ENG_Z))
    for sign in (-1, 1):
        A.radial_engine(f"we{sign}", X, sign * ENG_S, ENG_Z, ENG_COWL, lambda a: A.interp(nac, a), [r[0] for r in nac],
                        (ENG_COWL + 3.25, ENG_Z - 0.15), m, P, PROP_R, cowl_r=0.6)
        A.gear_leg(f"mg{sign}", X(GEAR_A), sign * GEAR_S, GEAR_R, 0.42, wing_z(GEAR_S) - 0.05, m, P)   # 太いタイヤ（正面から 2px で細かった）
        gear_braces(f"mg{sign}", sign * GEAR_S, m, P)


def gear_braces(name, y, m, P, w=GEAR_LEG_W):
    """主脚の太い支柱。車軸は翼の前の縁（a≈4.79）より前で、gear_leg の細い柱の上の端が何にも届かず、車輪が浮いて見えた（#766）。
    車輪の上の端（上の半分は車輪の内に隠れる）から後ろへ、翼の前の縁の帯を越えて翼の中まで入る、
    暗い色の角柱（幅・厚さ w。絵で 2px 以上。上から見て車輪と前の縁の帯の間をふさぐ）を足す。
    カメラにだけ写し、影・照り返しには出さない（影・照り返しでほかの所の画素を変えない。
    雑音取り（denoise）のため、脚の近くの画素が 1〜数段だけ変わるのは残る）"""
    le = wing_edges(GEAR_S)[0]
    z1 = wing_z(GEAR_S) - 0.08
    o = bar(f"{name}leg", (X(GEAR_A), 2 * GEAR_R - w / 2 + 0.04), (le - 0.35, z1), y - w / 2, y + w / 2, m["leg"], P, t=w)
    o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_volume_scatter = o.visible_shadow = False


def tail(P, m, head_on):
    ss = [0.15, 0.9, 1.8, 2.8, 3.6, STAB_HALF - 0.4, STAB_HALF - 0.25, STAB_HALF - 0.12, STAB_HALF - 0.03]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = stab_edges(s)
            st.append((sign * s, le, le - te, STAB_Z, 0.1))
        A.surface(f"stab{sign}", st, m["wing"], P)
    t = FIN_T_HEAD if head_on else FIN_T
    st = [(z, X(le), te - le, 0.0, min(0.24 if head_on else 0.12, t / (te - le))) for z, le, te in FIN]
    f = A.surface("fin", st, m["tail"], P, vertical=True)
    f.visible_diffuse = False
    f.visible_glossy = False
    _, _, zb, _ = fus(X(TAIL_WHEEL_A))
    A.gear_leg("tw", X(TAIL_WHEEL_A), 0.0, 0.28, 0.16, zb + 0.15, m, P)


def build(variant):
    P = pivot("ju52", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = A.night(materials(front=variant == "se", head_on=variant in ("se", "nw")))
    fuselage(P, m)
    wings(P, m)
    engines(P, m)
    tail(P, m, variant in ("se", "nw"))
    _, _, zb, zt = fus(X(L - 0.05))
    A.nav_lights(wing_edges, wing_z, HALF, (X(L) - 0.02, (zb + zt) / 2), m, P)   # 夜の翼の端と尾の灯（#963）
    return P
