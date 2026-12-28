"""跨線橋のある駅（pak256_train_station_bridge。#1086）の Blender モデル: 両側ホームの駅の升に、線路をまたぐ屋根つきの橋と、両側のホームへ下りる階段を足した物。MIT License。

橋は升の奥の端から手前の端（c = ±13.2m）まで通す。手前の端は妻の壁で閉じる。隣（手前）の線路にも同じ駅を並べると、後から描く隣の橋が妻の壁を隠し、ひと続きに見える。
寸法は layout.py の BRIDGE_*・STAIR_*。下端は架線の柱のふた（7.1m）より上。階段は手前も奥も屋根つきで、ホームの屋根の幅の中へ下り、升の中で終わる。奥の階段は奥の絵に入れる（parts_variants.roofed_platform の説明。#1160）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_variants as V  # noqa: E402

VARIANTS = V.variants(8)
CELL, ORIGIN_Y = 256, 192

D = V.D
UNDER, FLOOR, HALF = D.BRIDGE_UNDER, D.BRIDGE_FLOOR, D.BRIDGE_HALF
EAVE, RIDGE = D.BRIDGE_ROOF
SC, FOOT_A = D.STAIR_C, D.STAIR_FOOT_A
STEPS = 14


def deck(s, sides=(-1, 1), barge=False):
    """橋（全部手前の絵）。sides は階段の口を開ける側（c の符号。片側ホームの駅は片方だけ。#1505）。barge は手前の端に破風板と端の梁を付ける（隣に橋が続くと隠れる）。"""
    M, B, T = s.M, s.B, V.T
    s.at(False, "f", 0.3)
    for a in (-HALF, HALF - 0.3):                                   # 橋げた（板げたと、縦の補剛材）
        B(a, a + 0.3, -T, T, UNDER, FLOOR, M["girder"], name="girder")
        B(a - 0.09, a + 0.39, -T, T, UNDER, UNDER + 0.12, M["girder_lt"], name="flange")
    B(-HALF + 0.3, HALF - 0.3, -T, T, UNDER + 0.2, FLOOR, M["girder"], name="deck")
    n = 16
    step = 2 * T / n                                                 # 1.65m。升を割り切るので、隣の橋と間隔がそろう
    for side in (-1, 1):
        w0, w1 = sorted((side * (HALF - 0.16), side * HALF))
        op = SC if side > 0 else None
        for k in range(n):
            c0, c1 = max(-T + 0.02, -T + k * step), min(T - 0.02, -T + (k + 1) * step)      # 端の面は方立だけにする（同じ平面で重ねない）
            if op and any(op[0] - 0.1 < q * (c0 + c1) / 2 < op[1] + 0.1 for q in sides):
                B(w0 + 0.02, w1 - 0.02, c0, c1, FLOOR + 2.15, EAVE, M["trim"], name="lintel")    # 階段の口の上
                lo, hi = op if c0 > 0 else (-op[1], -op[0])
                for q0, q1 in ((c0, min(c1, lo)), (max(c0, hi), c1)):                              # 階段の幅より広い口の残りを、壁で閉じる
                    if q1 - q0 > 0.02:
                        B(w0, w1, q0, q1, FLOOR, FLOOR + 2.15, M["wall"], name="jamb")
                continue
            B(w0, w1, c0, c1, FLOOR, FLOOR + 0.95, M["wall"], name="panel")
            B(w0 + 0.05, w1 - 0.05, c0, c1, FLOOR + 0.95, FLOOR + 1.65, V.light_mat(M["pane"], "window"), name="glass")
            B(w0 + 0.05, w1 - 0.05, c0, c1, FLOOR + 1.65, EAVE - 0.3, M["pane_hi"], name="glass_hi")
            B(w0 + 0.01, w1 - 0.01, c0, c1, EAVE - 0.3, EAVE, M["trim"], name="head")
        for k in range(n + 1):                                       # 方立
            c = min(T - 0.09, max(-T + 0.09, -T + k * step))
            if op and any(op[0] + 0.3 < q * c < op[1] - 0.3 for q in sides):      # 階段の口の中には立てない
                continue
            e0, e1 = sorted((side * (HALF - 0.18), side * (HALF + 0.05)))
            B(e0, e1, c - 0.09, c + 0.09, FLOOR + 0.01, EAVE - 0.01, M["trim"], name="mullion")
        e0, e1 = sorted((side * (HALF - 0.17), side * (HALF + 0.09)))
        cuts = [q for k in sorted(sides) for q in sorted((k * SC[0], k * SC[1]))] if op else []      # 窓台は階段の口で切る
        ends = [-T, *cuts, T]
        for q0, q1 in zip(ends[::2], ends[1::2]):
            B(e0, e1, q0, q1, FLOOR + 0.88, FLOOR + 1.02, M["trim"], name="sill")
    # 屋根（浅い切妻。棟は橋に沿う）と、軒の帯（会社の色1）
    ov = 0.42
    te = T + 0.2                                                     # 手前の隣の橋へ少しかぶせる（隣の橋が上に描かれて、升の境に点線が出ない）
    e = HALF + ov
    for side in (-1, 1):
        s.ext_c([(0.0, RIDGE), (side * (e - 0.28), EAVE + 0.1), (side * (e - 0.28), EAVE + 0.02), (0.0, RIDGE - 0.2)], -T, te, "roof", "bridgeroof")
        o = B(*sorted((side * (e - 0.3), side * e)), -T, te, EAVE - 0.16, EAVE + 0.2, M["roof"], name="bridgefascia")
        s.paint(o)
        m = 22
        for k in range(m):                                           # 立ちはぜの筋（1.2m ごと）
            c = -T + (k + 0.5) * 1.2
            sl = (RIDGE - EAVE - 0.1) / (e - 0.28)
            s.ext_c([(side * 0.05, RIDGE + 0.05), (side * (e - 0.32), RIDGE + 0.06 - sl * (e - 0.32)), (side * (e - 0.32), RIDGE - 0.04 - sl * (e - 0.32)), (side * 0.05, RIDGE - 0.05)],
                    c - 0.13, c + 0.13, "roof_rib", "bridgerib")
        if s.snow:
            sl = (RIDGE - EAVE - 0.1) / (e - 0.28)
            s.ext_c([(0.0, RIDGE + 0.24), (side * (e - 0.5), RIDGE + 0.22 - sl * (e - 0.5)), (side * (e - 0.32), RIDGE - 0.02 - sl * (e - 0.32)), (0.0, RIDGE - 0.02)], -T, te, "snow", "bridgesnow")
    B(-0.16, 0.16, -T, te, RIDGE - 0.06, RIDGE + 0.09, M["roof_rib"], name="ridgecap") if not s.snow else None
    # 手前の端の妻の壁（隣に橋が続くと隠れる）
    h = HALF - 0.16
    B(-h, h, T - 0.22, T - 0.03, FLOOR, FLOOR + 0.95, M["wall"], name="endpanel")
    B(-h, h, T - 0.18, T - 0.08, FLOOR + 0.95, EAVE - 0.3, V.light_mat(M["pane"], "window"), name="endglass")
    B(-h, h, T - 0.22, T - 0.03, EAVE - 0.3, EAVE + 0.02, M["trim"], name="endhead")
    s.ext_c([(-HALF, EAVE), (HALF, EAVE), (0.0, RIDGE - 0.1)], T - 0.24, T - 0.04, "wall", "gable")
    for a in (-0.62, 0.62):
        B(a - 0.09, a + 0.09, T - 0.2, T - 0.02, FLOOR + 0.95, EAVE - 0.3, M["trim"], name="endmull")
    B(-h, h, T - 0.2, T - 0.01, FLOOR + 0.88, FLOOR + 1.02, M["trim"], name="endsill")
    if barge:
        b, slope = D.BRIDGE_BARGE, (RIDGE - EAVE - 0.1) / (e - 0.28)
        lo = RIDGE + 0.02 - slope * (e - 0.02)                       # 屋根の勾配に沿わせ、軒の帯の端に突き当てる
        for side in (-1, 1):
            s.paint(s.ext_c([(0.0, RIDGE + 0.02), (side * (e - 0.02), lo), (side * (e - 0.02), lo - b), (0.0, RIDGE + 0.02 - b)], te - 0.12, te + 0.02, "roof", "barge"))
        B(-HALF - 0.09, HALF + 0.09, T - 0.14, T - 0.005, UNDER, UNDER + 0.12, M["girder_lt"], name="endflange")


def columns(s, far, rows=D.BRIDGE_COLUMN_C, ground=False):
    """橋の柱（ホームの上。線路の側は車両から 2.2m 離す）と、頭をつなぐ梁。ground はホームの無い側: 地面から立て、土台を大きくし、中ほどにも梁を渡す（#1505）。"""
    M = s.M
    s.at(far, "b" if far else "f", 0.0)
    z = 0.0 if ground else V.Z
    r, h = D.BRIDGE_FOOTING if ground else (0.36, 0.22)
    w = D.BRIDGE_GROUND_POST if ground else 0.2
    for c in rows:
        for a in (-1.55, 1.55):
            s.B(a - w, a + w, c - w, c + w, z, UNDER, M["girder_lt"], name="column")
            s.B(a - r, a + r, c - r, c + r, z, z + h, M["coping"], name="columnbase")
            if ground:
                s.cap(a - r, a + r, c - r, c + r, z + h)
        s.B(-1.35, 1.35, c - 0.14, c + 0.14, UNDER - 0.36, UNDER, M["girder"], name="crossbeam")
        if ground:
            portal(s, c, r)


def portal(s, c, r):
    """地面の柱 2 本を門形に組む物: 中ほどの梁・土台をつなぐ地中梁・橋げたを受ける方杖（橋の向き。#1505）。"""
    M = s.M
    s.B(-1.35, 1.35, c - 0.17, c + 0.17, *D.BRIDGE_TIE_Z, M["girder_lt"], name="tiebeam")
    q, h = D.BRIDGE_STRIP
    s.B(-1.55 + r, 1.55 - r, c - q, c + q, 0.0, h, M["coping"], name="footbeam")
    s.cap(-1.55 + r, 1.55 - r, c - q, c + q, h)
    out, z, d = D.BRIDGE_BRACE
    for a in (-1.55, 1.55):
        for k in (-1, 1):
            c0, c1 = c + k * (D.BRIDGE_GROUND_POST - 0.05), c + k * out
            top = D.BRIDGE_UNDER + 0.02
            s.ext_a([(c0, z), (c0, z + d), (c1 - k * d, top), (c1, top)], a - 0.15, a + 0.15, "girder_lt", "brace")


def stairs(s, far):
    """橋の +a の側の口から、ホームへ下りる屋根つきの階段。"""
    M, B, Z = s.M, s.B, V.Z
    s.at(far, "b" if far else "f", 0.0 if far else 0.3)
    c0, c1 = SC
    a0, a1 = HALF - 0.05, FOOT_A
    rise, run = (FLOOR - Z) / STEPS, (a1 - a0) / STEPS
    for k in range(STEPS - 1):                                       # 段（踏み面は明るく、けこみは暗い）
        a, z = a0 + k * run, FLOOR - (k + 1) * rise
        B(a, a + run + 0.02, c0 + 0.16, c1 - 0.16, z - 0.34, z - 0.07, M["riser"], name="riser")
        B(a, a + run + 0.10, c0 + 0.16, c1 - 0.16, z - 0.07, z, M["tread"], name="tread")

    def line(a, up):
        return Z + (a1 - a) * (FLOOR - Z) / (a1 - a0) + up

    end = a1 - 0.35
    for c in (c0, c1 - 0.16):
        s.ext_c([(a0, line(a0, -0.62)), (a0, line(a0, 0.12)), (end, line(end, 0.12)), (end, Z), (a1 - 1.55, Z)], c, c + 0.16, "girder", "stringer")
        s.ext_c([(a0 + 0.02, line(a0, 0.12)), (a0 + 0.02, line(a0, 1.0)), (end, line(end, 1.0)), (end, line(end, 0.12))], c + 0.03, c + 0.13, "wall", "balustrade")
        s.ext_c([(a0 + 0.02, line(a0, 1.0)), (a0 + 0.02, line(a0, 1.14)), (end + 0.08, line(end + 0.08, 1.14)), (end + 0.08, line(end + 0.08, 1.0))], c - 0.02, c + 0.18, "trim", "handrail")
        B(end - 0.1, end + 0.12, c - 0.03, c + 0.19, Z, line(end, 1.2), M["trim"], name="newel")
    # 下の方は、階段の下を床まで壁で閉じる（屋根の軒の下に見える足が、ホームに立って見える）
    b = D.STAIR_BASE_A
    s.ext_c([(b, Z), (b, line(b, -0.6)), (end, line(end, -0.05)), (end, Z)], c0 + 0.04, c1 - 0.04, "wall", "stairbase")
    B(b - 0.06, end + 0.06, c0 - 0.06, c1 + 0.06, Z, Z + 0.24, M["coping"], name="stairplinth")
    top = 2.32
    for c in (c0, c1 - 0.16):                                        # ガラスの壁と柱
        s.ext_c([(a0 + 0.02, line(a0, 1.14)), (a0 + 0.02, line(a0, top - 0.25)), (end, line(end, top - 0.25)), (end, line(end, 1.14))], c + 0.05, c + 0.11, V.light_mat(M["pane"], "window"), "stairglass")
        s.ext_c([(a0 + 0.02, line(a0, top - 0.25)), (a0 + 0.02, line(a0, top)), (end, line(end, top)), (end, line(end, top - 0.25))], c + 0.02, c + 0.14, "trim", "stairhead")
        for k in range(6):
            a = a0 + 0.1 + (end - a0 - 0.1) * k / 5
            B(a - 0.09, a + 0.09, c, c + 0.16, line(a, 0.9), line(a, top - 0.05), M["trim"], name="stairmull")
    # 上屋は、自分の升のホームの屋根の上面で終わる。屋根との取り合いに水切りの縁を回す
    z1, slope = D.ROOF_Z[1], (a1 - a0) / (FLOOR - Z)
    lo, hi = a0 + 0.42, a1 - (z1 + 0.02 - 0.27 - top - Z) * slope
    B(a1 - (z1 + 0.62 - Z) * slope - 0.2, hi + 0.42, c0 - 0.42, c1 + 0.42, z1 - 0.1, z1 + 0.12, M["roof_rib"], name="flashing")
    s.ext_c([(lo, line(lo, top)), (lo, line(lo, top + 0.2)), (hi, line(hi, top + 0.2)), (hi, line(hi, top))], c0 + 0.05, c1 - 0.05, "roof", "stairroof")
    for c in (c0 - 0.22, c1 - 0.05):
        s.paint(s.ext_c([(lo, line(lo, top - 0.08)), (lo, line(lo, top + 0.27)), (hi, line(hi, top + 0.27)), (hi, line(hi, top - 0.08))], c, c + 0.27, "roof", "stairfascia"))
    s.paint(B(hi - 0.02, hi + 0.2, c0 - 0.22, c1 + 0.22, line(hi, top - 0.1), line(hi, top + 0.25), M["roof"], name="stairend"))
    for k in range(9):
        a = a0 + 1.1 + k * 1.2
        if a + 0.3 > hi:
            break
        s.ext_c([(a - 0.13, line(a - 0.13, top + 0.16)), (a - 0.13, line(a - 0.13, top + 0.26)), (a + 0.13, line(a + 0.13, top + 0.26)), (a + 0.13, line(a + 0.13, top + 0.16))], c0 + 0.05, c1 - 0.05, "roof_rib", "stairrib")
    if s.snow:
        s.ext_c([(lo + 0.1, line(lo + 0.1, top + 0.1)), (lo + 0.1, line(lo + 0.1, top + 0.42)), (hi - 0.35, line(hi - 0.35, top + 0.42)), (hi - 0.1, line(hi - 0.1, top + 0.1))], c0 + 0.12, c1 - 0.12, "snow", "stairsnow")


def build(variant):
    s = V.Stop(variant)

    def extra():
        s.map_board(-3.4, 12.7, V.Z, 0.75)
        s.planter(-10.4, -8.7, 10.9, 12.1, V.Z)

    V.roofed_platform(s, True, bridge=True)
    columns(s, True)
    V.roofed_platform(s, False, bridge=True, extra=extra)
    columns(s, False)
    stairs(s, True)
    stairs(s, False)
    deck(s)
    return s.finish()
