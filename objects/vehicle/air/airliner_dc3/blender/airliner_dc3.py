"""プロペラの旅客機の世代（DC-3 級。pak256_airliner_dc3。#732 の仮の絵を #766 で描き直した）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
置き方は前の仮の絵（Pillow。#766 で外した）と同じ: 胴の真ん中が基準点で道の中心（車線のずれが無い）。
512 のセルの (256, 320) が原点。車両の拡大は掛けない（飛行機は実物の大きさ。docs/standards.md の 4 章）。
長さ・翼の幅・高さは draw_aircraft.py の DC3 の値（長さは length_units(19.66) × 1.65 = 19.8m、翼の幅 28.96m、高さ 5.16m）。
胴の太さ・翼の平面形・エンジン・尾輪の位置も、外接枠が前の仮の絵と合うよう 前の仮の絵の値に寄せた（下の値の注）。
形: 丸い機首と操縦席の窓、楕円に近い断面の胴、低翼で外翼が後退気味に細る主翼（上反角）、翼の前に出る 2 発の星型エンジンの
カウリング（前面は暗いエンジンの面）、3 枚のプロペラ、尾輪（固定。主脚は格納式なので描かない。#805）、丸みのある垂直尾翼と水平尾翼、客室の窓の列。
尾翼の色 (150, 30, 80) は前の仮の絵と同じ。会社の色の面は無い（前の仮の絵にも無い）。
地肌の仕上げは FINISH（"A" 磨いたアルミ・"B" つや消しの銀・"C" 胴の上半分が白の塗装）。見本で比べるときは、包みのモデルが
このモジュールを読んで FINISH を書き換える（モデルは環境変数を読まない決まり）。
モデルの座標（親のローカル。m）: x = 前（機首が +L/2、尾が −L/2）、y = 右、z = 上。値の多くは機首から後ろへの距離 a で書き、X(a) で x にする。
"""
import math
import os
import sys

from common import box, mat, pivot

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import parts_air as A  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

FINISH = "C"   # 地肌の仕上げ（parts_air.skin）。#766 の見本の 3 案から、胴の上半分が白の塗装（下と翼は控えめな銀）を既定にした
DETAIL = True    # 細部: 補助翼・フラップ・昇降舵・方向舵の区切り線と、主翼・尾翼の前の縁の黒い防氷の帯（#766 で付けると決めた）

# 実物の大きさ（draw_aircraft.py の DC3）
REAL_LENGTH_M = 19.66
SPAN_M = 28.96
HEIGHT_M = 5.16

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く胴の長さ（19.8m）
HALF = SPAN_M / 2
TAIL = A.UNDER   # 会社の色の面の下の灰（#822）。前の色: 尾翼 (150, 30, 80) に描けるよう線形の値を上げた（側面の日陰で 117 → 140 前後、日向で 160 前後）

# 胴（前の仮の絵の gen の r = 1.15・z0 = 1.1 の太さ。上は 3.4m）
R, Z0, ZT, ZN = 1.15, 1.1, 3.4, 2.1   # 幅の半分・下・上・機首の先の高さ
MID = 9.5                              # 胴の太さが一定の所の後ろの端（a）
# 主翼（前の仮の絵の付け根の前の縁 6.4・弦 4.6、端の弦 2.0、上反角 0.06。外翼の前の縁を後ろへ、後ろの縁を前へ寄せて細くする）
CENTER = 5.0                     # 中央翼の端（ここまでは前後の縁がまっすぐ）
LE_ROOT, TE_ROOT = 6.4, 11.0     # a
LE_TIP, TE_TIP = 7.0, 9.0        # a（端の手前。前の外の角が s・w・n・e の外接枠の左右を決めるので、前の仮の絵の端（6.93〜8.93）から大きく下げない）
TIP_ROUND = 13.3                 # ここから端を丸める
# エンジン（前の仮の絵の s = 3.9・半径 0.6・プロペラの半径 1.65。カウリングの前は a = 3.91、プロペラは 0.25m 前）
ENG_S, ENG_Z = 3.9, 1.615
COWL_A, PROP_A, PROP_R = 3.91, 3.66, 1.65
TAIL_WHEEL_A = 17.4
FIN_T = 0.2                      # 垂直尾翼の厚さ（m）
FIN_T_HEAD = 0.42                # 正面・真後ろ（se・nw）で描く垂直尾翼の厚さ（端から見て尾翼の色の 2〜3px の線に読める太さ）
# 細部の値（a は機首からの距離、s は横）
AILERON = (8.3, 13.3)            # 補助翼の横の範囲
AILERON_C, FLAP_C, ELEV_C = 0.28, 0.2, 0.35   # 後ろの縁から舵・フラップの区切りまでの弦の割合
LINE_W, BOOT_W = 0.34, 0.8       # 区切り線の幅（約 2px）と、防氷の帯の幅（前の縁を中心に。翼の上で 0.4m・約 3px）
# 細部の位置（#1240）。扉は窓の列と帯の後ろに置くので、窓は減らない。継ぎ目は機首の後ろと、扉の後ろ
DOOR_A, DOOR_Z = 12.4, (1.7, 3.0)
SEAM_A = (4.2, 13.8)
GILL_A = COWL_A + 1.15           # カウリングの後ろの輪


def X(a):
    return L / 2 - a


def fus(x):
    """胴の断面 (cy, hw, zb, zt)。機首は楕円で丸め（上は操縦席の窓へゆるく、下は短く）、後ろは尾へ絞りながら下を上げる"""
    a = L / 2 - x

    def e(u):
        u = min(max(u, 0.0), 1.0)
        return math.sqrt(1 - (1 - u) ** 2)

    if a <= MID:
        return 0.0, R * e(a / 2.9), ZN - (ZN - Z0) * e(a / 2.6), ZN + (ZT - ZN) * e(a / 3.6)
    u = (a - MID) / (L - MID)
    return 0.0, R * (1 - 0.88 * u ** 1.4), Z0 + 1.62 * u ** 1.5, ZT - 0.38 * u ** 2


def wing_z(s):
    return 1.6 + (abs(s) - R) * 0.06


def wing_edges(s):
    """主翼の (前の縁, 後ろの縁) の x"""
    t = max(0.0, (abs(s) - CENTER) / (HALF - CENTER))
    le, te = X(LE_ROOT + (LE_TIP - LE_ROOT) * t), X(TE_ROOT + (TE_TIP - TE_ROOT) * t)
    return A.rounded_tip(s, TIP_ROUND, HALF, le, te, front=0.35)   # 丸めは後ろの縁から多く取る（前の外の角を残す）


def stab_edges(s):
    """水平尾翼の (前の縁, 後ろの縁) の x"""
    t = max(0.0, (abs(s) - 0.9) / (3.5 - 0.9))
    le, te = X(16.1 + (16.75 - 16.1) * t), X(18.9 + (18.05 - 18.9) * t)
    return A.rounded_tip(s, 3.15, 3.5, le, te, front=0.5)   # 丸めは端の 0.35m だけ（大きく丸めると楕円に見えた）


FIN = ((3.0, 13.8, 19.62), (3.35, 14.9, 19.66), (3.6, 15.9, 19.66), (3.9, 16.7, 19.62), (4.3, 17.25, 19.55),
       (4.7, 17.7, 19.45), (4.95, 18.0, 19.35), (5.07, 18.25, 19.2), (5.13, 18.45, 19.02), (HEIGHT_M, 18.62, 18.82))   # z, 前の縁 a, 後ろの縁 a


def _at(edges, s, k):
    """後ろの縁から弦の k の割合の所の x"""
    le, te = edges(s)
    return te + k * (le - te)


def detail_marks():
    """細部の印（parts_air._marks）。主翼・水平尾翼は (x, |y|)、垂直尾翼は (x, z) の面"""
    a0, a1 = AILERON
    wing = [
        # 補助翼の区切り（前の線と両端）
        (A.LINE, [((_at(wing_edges, a0, AILERON_C), a0), (_at(wing_edges, a1, AILERON_C), a1)),
                  ((_at(wing_edges, a0, AILERON_C), a0), (_at(wing_edges, a0, 0.0) - 0.2, a0)),
                  ((_at(wing_edges, a1, AILERON_C), a1), (_at(wing_edges, a1, 0.0) - 0.2, a1))], LINE_W, "xy"),
        # フラップの区切り（付け根から補助翼の内側の端まで。中央翼の端で折れる）
        (A.LINE, [((_at(wing_edges, 1.2, FLAP_C), 1.2), (_at(wing_edges, CENTER, FLAP_C), CENTER)),
                  ((_at(wing_edges, CENTER, FLAP_C), CENTER), (_at(wing_edges, a0, FLAP_C), a0))], LINE_W, "xy"),
        # 前の縁の防氷の帯（付け根の外から補助翼の外の端まで）
        (A.BOOT, [((wing_edges(1.3)[0], 1.3), (wing_edges(CENTER)[0], CENTER)),
                  ((wing_edges(CENTER)[0], CENTER), (wing_edges(a1)[0], a1))], BOOT_W, "xy"),
        # 水平尾翼: 昇降舵の区切りと防氷の帯
        (A.LINE, [((_at(stab_edges, 0.4, ELEV_C), 0.4), (_at(stab_edges, 3.15, ELEV_C), 3.15))], LINE_W, "xy"),
        (A.BOOT, [((stab_edges(0.35)[0], 0.35), (stab_edges(0.9)[0], 0.9)),
                  ((stab_edges(0.9)[0], 0.9), (stab_edges(3.15)[0], 3.15))], BOOT_W, "xy"),
    ]
    fin_le = [(X(a), z) for z, a, _ in FIN[3:7]]   # 立った前の縁だけ（背びれの浅い縁まで巻くと、付け根に明るい点が囲まれて残った）
    fin = [
        (A.LINE, [((X(18.15), 3.25), (X(18.3), 5.02))], LINE_W, "xz"),   # 方向舵の区切り
        (A.BOOT, list(zip(fin_le[:-1], fin_le[1:])), BOOT_W, "xz"),
    ]
    return wing, fin


def refine(m, head_on):
    """細部の印（#1240。A.refine_prop）"""
    A.refine_prop(m, head_on, [X(DOOR_A)], DOOR_Z, [X(a) for a in SEAM_A],
                  pods={"skin": A.cowl_marks(X(GILL_A)) + A.exhaust_marks(X(GILL_A + 0.1), 1.2, ENG_Z + 0.25)},
                  windshield=(fus, X(1.8), X(1.0)),
                  wing_marks=A.wing_panel_marks(wing_edges, (R, TIP_ROUND), (CENTER,), front=0.78, rear=0.2, kinks=(CENTER,)))


def materials(front=False, head_on=False):
    """front: 正面（se）。垂直尾翼の前の縁が正面を向くので、防氷の帯を付けると尾翼が黒い線に見える（尾翼の色の画素が 52 → 11。#766）。
    正面では垂直尾翼の帯を付けない"""
    m = {}
    wing_marks, fin_marks = detail_marks() if DETAIL else ((), ())
    if front:
        fin_marks = [k for k in fin_marks if k[0] != A.BOOT]
    m["fus"] = A.skin("dc3_fus", FINISH, upper_white=2.3)
    A.company_fus_band(m["fus"], (2.0, 2.3), (X(11.6), X(4.4)))   # 窓の下の帯は会社の色1（#822。元の絵に帯は無い）
    m["skin"] = A.skin("dc3_skin", FINISH)                       # ナセル
    m["wing"] = A.skin("dc3_wing", FINISH, marks=wing_marks)     # 主翼・水平尾翼
    m["tail"] = A.paint("dc3_tail_front" if front else "dc3_tail", TAIL, marks=fin_marks)       # 映り込みの少ない塗装（つやのある塗りは茶紫にくすみ、下が白く抜けた）
    A.company_tail(m["tail"], fin_marks)   # 尾翼は会社の色1（#822）
    m["glass"] = A.glass("dc3_glass", (0.022, 0.032, 0.048))
    m["cockpit"] = A.glass("dc3_cockpit", (0.022, 0.032, 0.048))   # 正面の窓（桟を入れる）
    m["engine"] = mat("dc3_engine", (0.03, 0.03, 0.033), rough=0.6, bump=(40, 0.3))
    m["blade"] = mat("dc3_blade", (0.035, 0.035, 0.04), rough=0.45, metal=0.3)
    m["hub"] = mat("dc3_hub", (0.25, 0.25, 0.26), rough=0.35, metal=0.8)
    m["tire"] = mat("dc3_tire", (0.02, 0.02, 0.022), rough=0.8)
    m["strut"] = mat("dc3_strut", (0.35, 0.36, 0.37), rough=0.4, metal=0.7)
    refine(m, head_on)
    return m


def fuselage(P, m):
    nose = [3.6 * (1 - math.cos(math.pi / 2 * i / 14)) for i in range(1, 15)]
    xs = [X(a) for a in [0.03] + nose[1:] + [4.4, 5.3, 6.2, 7.1, 8.0, 8.8, MID]
          + [MID + (L - 0.04 - MID) * i / 22 for i in range(1, 23)]]
    tip_front = (X(0.0), 0.0, ZN)
    _, hw, zb, zt = fus(X(L - 0.04))
    tip_back = (X(L), 0.0, (zb + zt) / 2)
    A.body("fus", xs, fus, m["fus"], P, tip0=tip_front, tip1=tip_back)

    # 客室の窓（片側 7 つ。前の仮の絵の窓の帯と同じ色の、四角の列）
    starts = [4.9 + i * 0.95 for i in range(7)]
    A.cabin_windows(fus, [(X(a0 + 0.5), X(a0)) for a0 in starts], 2.5, 2.95, m, P)   # 夜に灯る（#963）
    for side in (-1, 1):
        # 操縦席の横の窓
        A.side_window(f"cwin{side}", fus, X(2.55), X(1.95), 2.78, 3.12, side, m["glass"], P)
    # 操縦席の前の窓（左右 2 枚。真ん中に柱）
    for k, (t0, t1) in enumerate(((math.pi / 2 - 0.95, math.pi / 2 - 0.1), (math.pi / 2 + 0.1, math.pi / 2 + 0.95))):
        A.body_patch(f"wsh{k}", fus, X(1.8), X(1.0), lambda x, t0=t0, t1=t1: (t0, t1), m["cockpit"], P)


def wings(P, m):
    ss = [0.95, 1.6, 2.4, 3.2, 3.9, 4.6, CENTER, 6.2, 7.6, 9.0, 10.4, 11.8, TIP_ROUND, 13.75, 14.05, 14.25, 14.38, 14.45, HALF - 0.005]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = wing_edges(s)
            t = 0.16 + (0.10 - 0.16) * min(1.0, (s - 0.95) / (HALF - 0.95))
            st.append((sign * s, le, le - te, wing_z(s), t))
        A.surface(f"wing{sign}", st, m["wing"], P, camber=0.02)


NACELLE = (   # a, 幅の半分, 下, 上（エンジンの s = 3.9 の断面。前はカウリング、翼の下を後ろへ細り、主脚を収める）
    (COWL_A, 0.57, ENG_Z - 0.57, ENG_Z + 0.57),
    (4.05, 0.64, ENG_Z - 0.64, ENG_Z + 0.64),
    (4.6, 0.66, ENG_Z - 0.66, ENG_Z + 0.66),
    (5.6, 0.64, 0.97, 2.24),
    (7.0, 0.56, 1.0, 2.1),
    (8.5, 0.46, 1.1, 1.98),
    (9.6, 0.32, 1.3, 1.88),
    (10.6, 0.14, 1.58, 1.82),   # 尾は翼の後ろの縁（11.0）の手前で閉じる（後ろへ出すと 1px の棘になった）
)


def engines(P, m):
    for sign in (-1, 1):
        y = sign * ENG_S

        def prof(x):
            hw, zb, zt = A.interp(NACELLE, L / 2 - x)
            return y, hw, zb, zt

        # カウリング: 口の内側の輪 → 口の縁 → 外の面 → 翼の下を後ろへ
        rings = [A.ring(X(COWL_A + 0.1), y, ENG_Z, 0.47, 0.47), A.ring(X(COWL_A), y, ENG_Z, 0.55, 0.55)]
        for a in [COWL_A + 0.06, 4.05, 4.3, 4.6, 5.1, 5.6, 6.3, 7.0, 7.8, 8.5, 9.1, 9.6, 10.1, 10.6]:
            cy, hw, zb, zt = prof(X(a))
            rings.append(A.ring(X(a), cy, (zb + zt) / 2, hw, (zt - zb) / 2))
        A.loft(f"nac{sign}", rings, m["skin"], P, tip1=(X(10.75), y, 1.72))
        # 星型エンジンの暗い前の面（口の奥）
        A.loft(f"eng{sign}", [A.ring(X(COWL_A + 0.09), y, ENG_Z, 0.5, 0.5), A.ring(X(COWL_A + 0.2), y, ENG_Z, 0.5, 0.5)], m["engine"], P)
        # プロペラのハブと 3 枚の羽根
        hub = ((PROP_A - 0.26, 0.02), (PROP_A - 0.21, 0.11), (PROP_A - 0.13, 0.17), (PROP_A - 0.02, 0.2), (PROP_A + 0.14, 0.21), (COWL_A + 0.12, 0.21))
        A.loft(f"hub{sign}", [A.ring(X(a), y, ENG_Z, r, r, 2.0, 16) for a, r in hub], m["hub"], P)
        # 羽根は太らせ（斜めの向きで点線にならない）、傾きは小さく、断面は丸みに近く（弦 0.42・厚さ 0.3。どの向きでも 3 枚が同じ幅に見える）
        A.propeller(f"prop{sign}", X(PROP_A), y, ENG_Z, PROP_R, m["blade"], P, chord=0.42, thick=0.3, pitch=(15, 5))


def tail(P, m, head_on):
    # 水平尾翼（前の縁が後退し、端を丸める）
    ss = [0.15, 0.9, 1.6, 2.3, 2.9, 3.15, 3.3, 3.4, 3.46, 3.495]
    for sign in (-1, 1):
        st = []
        for s in ss:
            le, te = stab_edges(s)
            st.append((sign * s, le, le - te, 2.55 + max(0.0, s - 0.9) * 0.02, 0.11))
        A.surface(f"stab{sign}", st, m["wing"], P)
    # 垂直尾翼（背びれから立ち上がり、上を丸める。上の端が HEIGHT_M）。正面・真後ろ（se・nw）では端から見た板になるので、
    # 厚くして（FIN_T_HEAD）尾翼の色の 2〜3px の線として読めるようにする（薄いと 1px の淡い線、描かないと尾翼が無くなった。#766）
    t = FIN_T_HEAD if head_on else FIN_T
    st = [(z, X(le), te - le, 0.0, min(0.24 if head_on else 0.12, t / (te - le))) for z, le, te in FIN]
    f = A.surface("fin", st, m["tail"], P, vertical=True)
    # 赤の照り返し・映り込みを周りに出さない（水平尾翼が桃色の楕円に見えた）
    f.visible_diffuse = False
    f.visible_glossy = False
    # 尾輪（胴の下に短い柱で）
    _, _, zb, _ = fus(X(TAIL_WHEEL_A))
    A.wheel("tw", X(TAIL_WHEEL_A), 0.0, 1.62, 0.24, 0.16, m["tire"], m["hub"], P)
    for dy in (-0.13, 0.13):
        box(f"tws{dy}", X(TAIL_WHEEL_A + 0.06), X(TAIL_WHEEL_A - 0.06), dy - 0.04, dy + 0.04, 1.6, zb + 0.15, m["strut"], parent=P)


def build(variant):
    P = pivot("dc3", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = A.night(materials(front=variant == "se", head_on=variant in ("se", "nw")))
    fuselage(P, m)
    wings(P, m)
    engines(P, m)
    tail(P, m, variant in ("se", "nw"))
    _, _, zb, zt = fus(X(L - 0.05))
    A.nav_lights(wing_edges, wing_z, HALF, (X(L) - 0.02, (zb + zt) / 2), m, P)   # 夜の翼の端と尾の灯（#963）
    return P
