"""見本（#1160）の部品: 両側のホームの駅と跨線橋の駅の、手前と奥をそろえる 2 つの案。MIT License。bpy の中だけで読み込む。

環境変数 PAK256_STATION_PLAN が A か B のときだけ使う（無ければ今の絵のまま）。
- A: 手前も片側の駅と同じ全幅の屋根。跨線橋の階段は、上屋が自分の升の屋根の中へ下りる。
- B: 外形と縁の帯は片側の駅の屋根と同じ線のまま、線路の側は屋根板を張らず垂木だけ。跨線橋の階段は、折り返しの階段室。
奥の物は全部、奥の絵に入れる（手前の絵に入れると、手前の隣の升の奥のホームの屋根の上に描かれる）。
"""
import os

import parts_variants as V

R, D, T, Z = V.R, V.D, V.T, V.Z
PLAN = os.environ.get("PAK256_STATION_PLAN", "")
if PLAN not in ("", "A", "B"):
    raise SystemExit(f"PAK256_STATION_PLAN は A か B: {PLAN}")

# ---- 案 A の階段（屋根の幅 4.75〜10.03m の内側へ下りる） ----
A_STAIR_C = (6.75, 9.45)
A_FOOT = 9.7
# ---- 案 B ----
SPLIT = 6.9                      # ここから外が屋根板、線路の側は垂木だけ
RAFTER = 0.17                    # 垂木の半幅（屋根の筋と同じ位置）
B_STAIR_C = (10.35, 12.95)
B_LAND = (5.5, 8.6)              # 踊り場の a（階段室の低い所）
B_TOPS = (9.95, 6.75)            # 屋根の上面（橋の側・踊り場）


def slat_roof(s):
    """案 B の屋根。端の決まり（隣の升へのかぶせ）は parts_rail.joined_roof と同じ。"""
    M, B = s.M, s.B
    c0, c1 = D.ROOF_C
    z0, z1 = D.ROOF_Z
    band = R.BAND
    over = R.LAP + band
    lo_end, hi_end = s.north, not s.ghost
    a0 = -D.TRAIN_ROOF_END if s.north else -T + (over + 0.01 if s.ghost else 0.0)
    a1 = D.TRAIN_ROOF_END if s.south else T + (0.0 if s.ghost else over)
    b0, b1 = a0 + (band if lo_end else 0), a1 - (band if hi_end else 0)
    top, sw, se = (R.STEP_TOP, False), (R.STEP_SW, False), (R.STEP_SE, False)
    B(b0, b1, SPLIT, c1 - band, z0, z1 - 0.03, M["roof"], name="roof")
    B(b0, b1, SPLIT, c1 - band, z0 - 0.06, z0, M["soffit"], name="soffit")
    for e0, e1 in ((c0, c0 + band), (c1 - band, c1)):
        s.pc(a0, a1, e0, e1, z0 - 0.15, z1, M["roof"], top, sw, se, name="fascia_c")
    for on, closed, e0, e1 in ((lo_end, True, a0, b0), (hi_end, s.south, b1, a1)):
        if on:                   # つながる側の端の帯は、隣の屋根板に隠れる所だけ（垂木の間からは見える）
            s.pc(e0, e1, c0 + band if closed else SPLIT, c1 - band, z0 - 0.15, z1, M["roof"], top, sw, se, name="fascia_a")
    B(b0, b1, SPLIT - 0.2, SPLIT, z0 - 0.1, z1 + 0.05, M["roof_rib"], name="purlin")
    n = int(T / R.RIB_GAP) + 1
    for k in range(-n, n):
        a = (k + 0.5) * R.RIB_GAP
        if b0 + 0.3 < a < b1 - 0.3:
            B(a - 0.13, a + 0.13, SPLIT, c1 - band, z1 - 0.03, z1 + 0.05, M["roof_rib"], name="rib")
            if k % 2 == 0:
                B(a - RAFTER, a + RAFTER, c0 + band, SPLIT - 0.2, z0 - 0.02, z1 - 0.02, M["roof_rib"], name="rafter")
    s.roof_snow(b0, b1, SPLIT, c1 - band, z1 - 0.03, (R.RIB_GAP, R.RIB_GAP / 2), (s.north, s.south, True, True))
    for c in (c0 + 0.14, c1 - 0.14):
        s.rod((a0 + a1) / 2, c, z0 - 0.25, 0.1, a1 - a0 - 0.1, "a", M["steel_lt"], name="gutter")


def side(s, far, bridge=False, extra=None):
    """1 つの側のホームと、その上の物。手前も奥も同じ形にする。bridge は跨線橋の升。"""
    c0, c1 = D.ROOF_C
    inner, outer = c0 + 0.7, c1 - 0.7
    s.at(far, "b")
    R.platform(s)
    if not far:
        s.at(False, "f", 0.3)

    def fixtures():
        own = bridge and not s.ghost
        if PLAN == "A":
            R.joined_roof(s, c0, c1, *D.ROOF_Z)
        else:
            slat_roof(s)
        z1 = D.ROOF_Z[0] - 0.06
        plunge = own and PLAN == "A"
        if plunge:                                    # 階段の足に掛かる外の列の柱 1 本は、階段の壁が受ける
            R.posts(s, D.TRAIN_POST_A[:3], (inner, outer), Z, z1)
            R.posts(s, D.TRAIN_POST_A[3:], (inner,), Z, z1, beam=False)
        else:
            R.posts(s, D.TRAIN_POST_A, (inner, outer), Z, z1)
        R.screen(s, D.TRAIN_POST_A[1] + 0.15, D.TRAIN_POST_A[2] - 0.15, outer, Z, 2.1)
        for a in D.TRAIN_BENCH_A:
            if not (plunge and a > 0):
                R.bench(s, a, outer + 0.1, Z, 1)
            R.bench(s, a, inner - 0.1, Z, -1)
        foot = s.foot if far else 0.0
        sign, lamp = (-7.0, -11.2) if own else (D.TRAIN_SIGN_A, D.TRAIN_LAMP_A)
        R.name_board_side(s, sign, D.TRAIN_EDGE_C, Z, D.TRAIN_SIGN_TOP, foot=foot)
        R.lamp_post(s, lamp, D.TRAIN_EDGE_C, Z, 3.1, -1.5, base=0.1, foot=foot)
        if s.south:
            R.clock(s, D.TRAIN_CLOCK_A, 7.4, Z, Z + 2.15, 0.65)
        if extra:
            extra()

    fixtures()
    s.neighbors(fixtures)


def tower(s, far, floor, half, eave):
    """案 B の階段室: 橋の口から踊り場まで下り、下で折り返してホームへ出る。壁は地面まで通し、升の中で終わる。"""
    M, B = s.M, s.B
    s.at(far, "b" if far else "f", 0.0 if far else 0.3)
    c0, c1 = B_STAIR_C
    a0 = half - 0.05
    m, a1 = B_LAND
    hi, lo = B_TOPS

    def top(a):
        return hi + (lo - hi) * min(1.0, max(0.0, (a - a0) / (m - a0)))

    glass = V.light_mat(M["pane"], "window")
    b = 1.95                     # 橋の柱の台（a = 1.91）のすぐ外から、壁を地面まで立てる
    s.ext_c([(a0, floor), (a0, top(a0) - 0.25), (m, lo - 0.25), (a1, lo - 0.25), (a1, Z), (b, Z), (b, floor)], c0 + 0.08, c1 - 0.08, "wall", "stairhouse")
    s.ext_c([(b, Z), (a1 + 0.08, Z), (a1 + 0.08, Z + 0.55), (b, Z + 0.55)], c0, c1, "girder_lt", "stairbase")
    # 傾いた窓の帯と踊り場の窓（両面）
    for q0, q1 in ((c0 + 0.03, c0 + 0.12), (c1 - 0.12, c1 - 0.03)):
        n = 3
        w = (m - a0 - 0.5) / n
        for k in range(n):
            p0, p1 = a0 + 0.35 + k * w, a0 + 0.35 + (k + 1) * w - 0.3
            s.ext_c([(p0, top(p0) - 1.75), (p0, top(p0) - 0.6), (p1, top(p1) - 0.6), (p1, top(p1) - 1.75)], q0, q1, glass, "stairglass")
        for k in range(2):
            p0 = m + 0.25 + k * 1.4
            B(p0, p0 + 1.1, q0, q1, lo - 1.75, lo - 0.6, glass, name="landglass")
        # ホームへの口
        B(m - 0.4, m + 1.5, q0 - 0.03, q1 + 0.03, Z + 0.02, Z + 2.35, M["trim"], name="doorframe")
        B(m - 0.2, m + 1.3, q0 - 0.06, q1 + 0.06, Z + 0.02, Z + 2.15, M["riser"], name="doorway")
    # 窓の下の水切り（踊り場の 3 面）と、踊り場の端の窓
    B(m, a1 + 0.05, c0 - 0.0, c1 + 0.0, lo - 1.95, lo - 1.75, M["trim"], name="landsill")
    B(a1 - 0.12, a1 - 0.03 + 0.06, c0 + 0.55, c1 - 0.55, lo - 1.75, lo - 0.6, glass, name="endglass")
    # 屋根（板・縁の帯・筋）
    line = [(a0 + 0.42, top(a0 + 0.42)), (m, lo), (a1 + 0.3, lo)]

    def slab(d0, d1):
        return [(a, z + d0) for a, z in line] + [(a, z + d1) for a, z in reversed(line)]

    s.ext_c(slab(-0.28, 0.0), c0 - 0.05, c1 + 0.05, "roof", "stairroof")
    for q in (c0 - 0.25, c1 - 0.02):
        s.paint(s.ext_c(slab(-0.34, 0.07), q, q + 0.27, "roof", "stairfascia"))
    s.paint(B(a1 + 0.28, a1 + 0.55, c0 - 0.25, c1 + 0.25, lo - 0.34, lo + 0.07, M["roof"], name="stairend"))
    for k in range(6):
        a = a0 + 1.0 + k * 1.2
        if abs(a - m) > 0.3 and a < a1:
            s.ext_c([(a - 0.13, top(a - 0.13) - 0.02), (a - 0.13, top(a - 0.13) + 0.06), (a + 0.13, top(a + 0.13) + 0.06), (a + 0.13, top(a + 0.13) - 0.02)], c0 + 0.02, c1 - 0.02, "roof_rib", "stairrib")
    if s.snow:
        pts = [(a0 + 0.5, top(a0 + 0.5)), (m, lo), (a1 + 0.15, lo)]
        s.ext_c([(a, z - 0.02) for a, z in pts] + [(a, z + 0.24) for a, z in reversed(pts)], c0 + 0.08, c1 - 0.08, "snow", "stairsnow")
