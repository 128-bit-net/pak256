"""1900〜1949 年の線路の駅（#1520。「木とれんが」）の Blender モデルが共有する部品。MIT License。bpy の中だけで読み込む。

場面（向き・前後の層・隣の升の影）は parts_rail.RailScene か parts_variants.Stop、木・れんが・荷の形は station/blender/parts_old.Kit をそのまま使う。
RailKit は Kit の座標に、奥のホーム（c の符号）・隣の升のずらし（neighbors）・部品の向き替え（turned）を通す。
寸法は今の駅と同じ ../layout.py。屋根だけは、平らな板の代わりに軒 EAVE・棟 RIDGE の切妻にする。
くり返す物（飾り板・屋根のスレート・敷石）は升（26.4m）を割り切る並びで、隣の升と続く。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts_rail as R  # noqa: E402（station/blender を sys.path に足す）
import parts_old as O  # noqa: E402
from common import light_mat  # noqa: E402
from parts import bmat  # noqa: E402
from parts_facade import bricks  # noqa: E402

D, SN = R.D, R.SN
T, Z = D.T, D.PLATFORM_Z
EAVE, RIDGE = 3.68, 4.80        # 旅客の屋根の軒と棟
SLAB = D.TILE / 16              # 笠石 1 枚の長さ
TOOTH = D.TILE / 12             # 飾り板の波 1 つ（画面で横 11 画素。これより細かいと等倍でちらつく）
SLATE = D.TILE / 22             # スレート 1 枚の幅
STRIP = D.TILE / 4              # 屋根の鉛の押さえの間隔（柱と同じ）。升の端から半分ずつ空けるので、隣の升とも同じ間隔で続く
OVER = R.LAP + R.BAND           # 続く側の屋根を隣の升へ出す長さ（parts_rail.joined_roof と同じ）
RIM = 0.30                      # 軒の会社の色の帯の、上から見た幅（1 画素より細いと点線になる）
SNOW_OUT = (0.20, 0.06)         # 雪を軒の外へ出す長さ（奥の軒, 手前の軒）。帯の上の面が雪の外に点線で残らない。手前は、帯の横の面（会社の色1）が線で残る量に抑える


class RailKit(O.Kit):
    turn = None      # (a, c) → (a, c)。部品の向きを替える（turned）

    def __init__(self, sc, seed=1):
        self.sc = sc
        super().__init__(sc.axis, sc.P, seed, sc.snow)
        P = sc.P

        def b(name, color, **kw):
            return bmat("p_" + name, color, P, **{**dict(rough=0.9, spec=0.15), **kw})
        self.M.update(
            oak=b("oak", (0.43, 0.255, 0.125), noise=(1.4, 0.05)),
            wallbrick=bricks(b("wallbrick", (0.27, 0.095, 0.060), noise=(0.9, 0.16), noise2=(0.35, 0.12, 0.42, 0.58)), P, 0.9, 0.38, 0.2, 1.4),
            curb=b("curb", (0.54, 0.51, 0.43), noise=(1.4, 0.05)),
            # 笠石と敷石は明るさを近づける（縁の明るい線と、石ごとの斑が目立たない）
            coping=b("coping", (0.435, 0.410, 0.350), noise=(1.4, 0.05)),
            flag0=b("flag0", (0.335, 0.315, 0.270), noise=(1.4, 0.05)),
            flag1=b("flag1", (0.360, 0.338, 0.289), noise=(1.4, 0.05)),
            flag2=b("flag2", (0.318, 0.300, 0.258), noise=(1.4, 0.05)),
            joint=b("joint", (0.200, 0.185, 0.155), noise=(1.0, 0.05)),
            # 街の家のスレートと同じ、青みの無い灰
            rslate0=b("rslate0", (0.130, 0.130, 0.133), noise=(2.4, 0.08)),
            rslate1=b("rslate1", (0.150, 0.149, 0.152), noise=(2.4, 0.08)),
            rslate2=b("rslate2", (0.172, 0.170, 0.171), noise=(2.4, 0.08)),
            rslate_d=b("rslate_d", (0.124, 0.124, 0.127)),
            lead=b("lead", (0.310, 0.315, 0.320), noise=(1.4, 0.05)),
            strip=b("strip", (0.215, 0.217, 0.222), noise=(1.4, 0.05)),
        )

    def turned(self, f):
        """座標を f（(a, c) → (a, c)）で替えて置く写し。材質は共有する。"""
        k = object.__new__(type(self))
        k.__dict__.update(self.__dict__)
        k.turn = f
        return k

    def xy(self, a, c):
        if self.turn:
            a, c = self.turn(a, c)
        return super().xy(a + self.sc.shift, -c if self.sc.far else c)

    def B(self, a0, a1, c0, c1, z0, z1, m, bevel=0.0, name="b"):
        if self.turn:
            (a0, c0), (a1, c1) = self.turn(a0, c0), self.turn(a1, c1)
        return self.sc.B(*sorted((a0, a1)), *sorted((c0, c1)), z0, z1, self.m(m), bevel, name)

    def cyl(self, a, c, z0, z1, r, m, verts=14, name="cyl"):
        g = min(self.sc.ghost_inset, r / 2) if z0 < Z + 0.3 else 0.0     # 後ろの絵で隠した物の足元を細くする（RailScene.B と同じ）
        return super().cyl(a, c, z0, z1, r - g, m, verts, name)


# ---- ホーム ----
def flags_row(k, a0, a1, end, r0, r1, z, r, n=12):
    """敷石の 1 列（目地は石の間のすき間）。並びは升で一周する。"""
    w = D.TILE / n
    for i in range(-n // 2 - 1, n // 2 + 1):
        lo, hi = max(a0, (i + r % 2 / 2) * w), min(a1, (i + 1 + r % 2 / 2) * w)
        if hi - lo < 0.1:
            continue
        q = i % n
        k.sc.B(lo, end if hi >= a1 - 1e-6 else hi - 0.07, r0, r1, z, z + 0.012, k.M[f"flag{(q * 5 + r * 7 + q * r) % 3}"], name="flag")


def platform(sc, k, kerb=None):
    """ホーム（外形は parts_rail.platform と同じ）。れんがの擁壁・石の笠石・敷石。点字ブロックは無い。
    kerb = 線路の側の笠石を付ける a の範囲（行き止まりの駅。省くと端から端まで）。"""
    c0, c1 = D.PLATFORM_C
    M = k.M
    a0 = -T + D.END_A if sc.north else -T
    a1 = T - D.END_A if sc.south else T
    sc.M["plat"], sc.M["plat_seam"] = M["flag0"], M["joint"]
    R.platform_snow(sc, a0, a1, c0, c1, Z, 2.6)
    if sc.snow:
        c = c1 - 2.6
        sc.M.update(flag1=M["flag1"], flag2=M["flag2"])
        sc.swept(("flag1", "flag2"), ((c0, 0.0), (c - 0.5, 0.0), (c + 0.2, 1.0), (c1, 1.0)))
    end = a1 + (0.0 if sc.south else sc.lap)            # 雪の変種だけ、上の面を隣の升へかぶせる
    rim = c1 + (sc.lap if not sc.far else 0.0)
    e = c0 + 0.75
    k0, k1 = kerb or (a0, a1)
    kend = end if k1 >= a1 - 1e-6 else k1
    sc.B(-T, T, c0 + 0.12, c1, 0.0, Z - 0.18, M["wallbrick"], name="body")
    sc.B(a0, end, e, rim, Z - 0.18, Z, M["flag0"], name="slab")
    sc.B(k0, kend, c0, e, Z - 0.18, Z, M["coping"], name="coping")
    for i in range(-8, 8):                              # 笠石の目地（1.65m ごと）
        a = (i + 0.5) * SLAB
        if k0 + 0.2 < a < k1 - 0.2:
            sc.B(a - 0.05, a + 0.05, c0, e, Z, Z + 0.008, M["joint"], name="joint")
    sc.B(k0, kend, e, e + 0.09, Z, Z + 0.008, M["joint"], name="joint")
    rows = [e + 0.09 + (c1 - e - 0.09) * i / 5 for i in range(6)]
    for r in range(5):
        flags_row(k, a0, a1, end, rows[r], rim if r == 4 else rows[r + 1] - 0.07, Z, r)
    for on, e0, e1 in ((sc.north, -T, a0), (sc.south, a1, T)):
        if on:
            sc.B(e0, e1, c0, c1, Z - 0.18, Z + D.END_UP, M["coping"], name="end_kerb")


# ---- 屋根 ----
def valance(k, a0, a1, c0, c1, ze, teeth=True):
    """軒の会社の色1 の帯と、その下の波形の飾り板（下のすぼまった山の並び。teeth=False は帯だけ）。波は升に固定なので、隣の升と続く。"""
    zt, zm, zb = ze + 0.10, ze - (0.17 if teeth else 0.15), ze - 0.58
    k.PB(a0, a1, c0, c1, zm, zt, name="valance")
    for i in range(-7, 7) if teeth else ():
        lo, hi = i * TOOTH, (i + 1) * TOOTH
        if lo >= a0 - 0.01 and hi <= a1 + 0.01:
            m, q = (lo + hi) / 2, TOOTH * 0.30
            k.across([(lo, zm + 0.02), (hi, zm + 0.02), (hi - 0.02, zm), (m + q, zb), (m - q, zb), (lo + 0.02, zm)], c0 + 0.02, c1 - 0.02, None, "tooth", (False, 0.0))


def slates(k, a0, a1, ce, ze, cr, zr, rows=4):
    """スレートの斜面。1 段ごとに半枚ずらし、色と重なりの位置を 1 枚ずつ少し変える（同じ高さの影が長い横筋に見えない）。並びは升で一周する。"""
    ln, at, _ = k.plane(ce, ze, cr, zr)
    dark = k.M["rslate_d"]
    quads = []
    for r in range(rows):
        s0, s1 = ln * r / rows, ln * (r + 1) / rows + 0.02
        off = (0.0, 0.5, 0.25, 0.75)[r % 4]
        for i in range(-13, 13):
            lo, hi = max(a0, (i + off) * SLATE), min(a1, (i + 1 + off) * SLATE)
            if hi - lo < 0.02:
                continue
            h = ((i % 22) * 13 + r * 29 + (i % 22) * (i % 22) * 5) % 17
            tone = k.M["rslate0" if h < 4 else "rslate2" if h > 12 else "rslate1"]
            b = s0 + (0.0 if r == 0 else 0.07 * (h % 3 - 1))
            sm = b + (0.12 if h % 4 else 0.04)
            quads += [((at(lo, b, 0), at(hi, b, 0), at(hi, b, 0.065), at(lo, b, 0.065)), dark),
                      ((at(lo, b, 0.065), at(hi, b, 0.065), at(hi, sm, 0.055), at(lo, sm, 0.055)), dark),
                      ((at(lo, sm, 0.055), at(hi, sm, 0.055), at(hi, s1 + 0.07, 0.0), at(lo, s1 + 0.07, 0.0)), tone)]
    k.sheet("slates", quads)


def gable(k, a0, a1, c0, c1, ze, zr, ends=(True, True), eaves=None, snow=None, finials=(True, True), rows=4, inset=0.2, teeth=True, low=0.0, clip=None):
    """スレートの切妻（棟は a の向き。鉛の棟と、棟から軒への押さえ）。軒に飾り板、妻に破風板（どちらも会社の色1）。

    ends = 妻を付けるか（a の小さい側, 大きい側）。eaves = 飾り板と押さえの a の範囲の並びを (c の小さい側, 大きい側) で（省くと両方とも端から端まで）。
    low = 破風板を下げる量（隣の升の屋根が重なって隠す所は、上の端をスレートより下げる）。clip = a → 雪を置く棟からの距離の上限（ほかの屋根へ差し込む所）。
    snow = 雪の a の範囲（省くと妻の外まで）。雪は四方とも縁の外まで同じ厚みで出す。"""
    M, sc = k.M, k.sc
    mid, u = (c0 + c1) / 2, (c1 - c0) / 2 - RIM + 0.06
    k.gable_under(a0 + 0.05, a1 - 0.05, mid - u, mid + u, ze, zr)
    for s in (-1, 1):
        slates(k, a0 + (0.02 if ends[0] else 0.0), a1 - (0.05 if ends[1] else 0.0), mid + s * u, ze, mid, zr, rows)
    for s, (lo, hi), spans in zip((-1, 1), ((c0, c0 + RIM), (c1 - RIM, c1)), eaves or ([(a0, a1)], [(a0, a1)])):
        for q0, q1 in spans:
            valance(k, q0, q1, lo, hi, ze, teeth)
            for i in range(-3, 3):                      # 棟から軒への鉛の押さえ。軒のある所だけ（谷や妻に当たる所には置かない）
                a = (i + 0.5) * STRIP
                if max(a0, q0) + 0.5 < a < min(a1, q1) - 0.5:
                    k.beam((a, mid + s * u, ze + 0.06), (a, mid, zr + 0.06), 0.22, 0.12, "strip", name="strip")
    k.along([(mid - 0.24, zr - 0.02), (mid - 0.10, zr + 0.20), (mid + 0.10, zr + 0.20), (mid + 0.24, zr - 0.02)], a0, a1 - 0.02, "lead", "ridge")
    for on, a, g, tip, f in zip(ends, (a0 + inset, a1), (a0 + inset, a1 - inset - 0.25), (a0 + 0.1, a1 - 0.1), finials):
        if on:
            k.barge(a, c0, c1, ze - low, zr - low, h=0.42 - low, th=inset, paint=(False, 0.0))
            k.along([(c0 + 0.3, ze - 0.02), (c1 - 0.3, ze - 0.02), (mid, zr - 0.14)], g, g + 0.12, "creamboard", "tympanum")
            k.B(g - 0.04, g + 0.18, c0 + 0.3, c1 - 0.3, ze - 0.28, ze, "oak", name="tie")
            if f:
                k.B(tip - 0.10, tip + 0.10, mid - 0.10, mid + 0.10, zr, zr + 0.55, "cream", name="finial")
    if sc.snow:
        half = (c1 - c0) / 2
        near = sum(k.xy(0.0, 1.0)) > sum(k.xy(0.0, 0.0))        # c の大きい側が画面の手前か
        lo, hi = (half + v for v in (SNOW_OUT if near else SNOW_OUT[::-1]))

        def place(v, a):
            d = v * (hi if v > 0 else lo)                       # 棟が必ず格子の線に乗る
            if clip:
                d = max(-clip(a), min(clip(a), d))
            return (*k.xy(a, mid + d), zr + 0.10 - (zr - ze) * min(abs(d), u) / u + 0.1 * max(0.0, abs(d) - u))
        s0, s1 = snow or (a0 - (0.12 if ends[0] else 0.0), a1 + (0.12 if ends[1] else 0.0))
        snow_sheet(k, place, s0, s1, 1 / rows)


def snow_sheet(k, place, s0, s1, gap):
    """屋根の雪（縁を薄くしない、同じ厚みの 1 枚）。横は -1〜1 の 48 目、縦は 0.12m ごとの格子にする。"""
    n = max(3, round((s1 - s0) / 0.12))
    SN.sheet(k.P, (-1.0, 1.0), (0.0, n / 24), lambda v, q: place(v, s0 + (s1 - s0) * q * 24 / n), 0.20,
             (False,) * 4, ribs=(gap, 0.0, gap * 0.26, 0.035), step=1 / 24, name="snowroof")


def joined_gable(sc, k):
    """旅客の駅の、隣の升とつながる屋根と柱。端の形と出は parts_rail.joined_roof と同じ。"""
    a0 = -D.TRAIN_ROOF_END if sc.north else -T + (OVER + 0.01 if sc.ghost else 0.0)
    a1 = D.TRAIN_ROOF_END if sc.south else T + (0.0 if sc.ghost else OVER)
    c0, c1 = D.ROOF_C
    # 続く側の雪: 影だけの隣の屋根の雪は 0.5m 離して始める（すき間が無いと、隣へ出した雪の端の面が真っ暗な線になる）
    snow = (a0 - 0.12 if sc.north else a0 + (0.5 if sc.ghost and sc.shift > 0 else 0.0), a1 + (0.12 if sc.south else 0.0))
    gable(k, a0, a1, c0, c1, EAVE, RIDGE, (sc.north, not sc.ghost), snow=snow, finials=(sc.north, sc.south))
    frame(k, (c0 + 0.7, c1 - 0.7), a0, a1, D.TRAIN_POST_A)


def frame(k, cc, a0, a1, posts, top=EAVE - 0.02):
    """木の柱（石の沓石）・桁・方杖・つなぎの梁。桁は屋根の端まで通す。"""
    for c in cc:
        k.B(a0 + 0.35, a1 - 0.35, c - 0.12, c + 0.12, top - 0.26, top, "oak", name="plate")
        for a in posts:
            post(k, a, c, top)
            for s in (-1, 1):
                if a0 + 0.3 < a + s * 1.45 < a1 - 0.3:
                    k.beam((a + s * 0.12, c, top - 1.65), (a + s * 1.45, c, top - 0.20), 0.24, 0.28, "oak", name="knee")
    for a in posts:
        k.beam((a, cc[0], top - 0.13), (a, cc[-1], top - 0.13), 0.17, 0.24, "oak", name="tie")


def post(k, a, c, top=EAVE - 0.02):
    k.B(a - 0.20, a + 0.20, c - 0.20, c + 0.20, Z, top, "oak", name="post")
    k.B(a - 0.32, a + 0.32, c - 0.32, c + 0.32, Z, Z + 0.30, "curb", bevel=0.03, name="foot")


# ---- ホームの上の物 ----
def bench(k, a, c, face, half=1.5):
    """鋳鉄の脚と板のベンチ。face は座る人の向く側。"""
    for d0, d1 in ((-0.28, -0.03), (0.03, 0.28)):
        k.B(a - half, a + half, c + d0, c + d1, Z + 0.42, Z + 0.53, "bench", name="seat")
    lo, hi = sorted((c - face * 0.30, c - face * 0.41))
    for z0, z1 in ((0.62, 0.84), (0.93, 1.15)):
        k.B(a - half, a + half, lo, hi, Z + z0, Z + z1, "bench", name="slat")
    for q in (-half + 0.25, half - 0.25):
        k.B(a + q - 0.08, a + q + 0.08, c - 0.26, c + 0.26, Z, Z + 0.42, "iron", name="leg")
        k.B(a + q - 0.07, a + q + 0.07, lo - 0.02, hi + 0.02, Z + 0.42, Z + 1.08, "iron", name="arm")


def name_board(sc, k, a=D.TRAIN_SIGN_A, foot=0.0, half=1.45, h=1.2):
    """木の枠と 2 本の柱の駅名の板。面が会社の色2、文字の帯は白。大きさと位置は parts_rail.name_board_side と同じ。"""
    c, top = D.TRAIN_EDGE_C, D.TRAIN_SIGN_TOP
    for q in (-half + 0.06, half - 0.06):
        k.B(a + q - 0.11, a + q + 0.11, c - 0.1, c + 0.1, Z + foot, top + 0.12, "timber", name="signpost")
    k.B(a - half - 0.12, a + half + 0.12, c - 0.1, c + 0.1, top - 0.10, top + 0.06, "timber", name="signhead")
    k.PB(a - half + 0.17, a + half - 0.17, c - 0.08, c + 0.08, top - h, top - 0.10, sub=True, name="signboard")
    k.B(a - half + 0.17, a + half - 0.17, c - 0.1, c + 0.1, top - h - 0.12, top - h, "timber", name="signsill")
    lo, hi = (c - 0.10, c - 0.08) if sc.far else (c + 0.08, c + 0.10)
    k.B(a - half + 0.62, a + half - 0.62, lo, hi, top - h + 0.38, top - h + 0.70, light_mat(sc.M["white"], "lamp"), name="signtext")
    k.cap(a - half - 0.12, a + half + 0.12, c - 0.1, c + 0.1, top + 0.06, 0.8, 0.01)


def lamp(sc, k, a=D.TRAIN_LAMP_A, foot=0.0):
    """緑の鋳鉄の柱の腕に下げた角形のガス灯。位置は今の街灯と同じ。"""
    c, h, arm = D.TRAIN_EDGE_C, 3.35, 0.95
    k.B(a - 0.10, a + 0.10, c - 0.1, c + 0.1, Z + foot, Z + h, "green", name="lamppost")
    k.B(a - 0.22, a + 0.22, c - 0.1, c + 0.1, Z + foot, Z + 0.45, "green", name="lampfoot")
    k.B(a - 0.08, a + 0.08, c - arm - 0.12, c + 0.05, Z + h - 0.14, Z + h, "green", name="lamparm")
    k.beam((a, c - 0.05, Z + h - 0.75), (a, c - 0.62, Z + h - 0.12), 0.12, 0.13, "green", name="lampbrace")
    q = c - arm
    k.B(a - 0.30, a + 0.30, q - 0.30, q + 0.30, Z + h - 0.30, Z + h - 0.16, "iron", name="lampcap")
    k.B(a - 0.22, a + 0.22, q - 0.22, q + 0.22, Z + h - 0.80, Z + h - 0.30, light_mat(k.M["lamp"], "lamp"), name="lampglass")
    k.B(a - 0.16, a + 0.16, q - 0.16, q + 0.16, Z + h - 0.88, Z + h - 0.80, "iron", name="lampbase")
    sc.glow(a, q, Z)


def clock(sc, k, c=7.4):
    """緑の鋳鉄の柱の丸い時計。"""
    a = D.TRAIN_CLOCK_A
    old, sc.M["post"] = sc.M["post"], k.M["green"]
    R.clock(sc, a, c, Z, Z + 2.15, 0.65)
    sc.M["post"] = old
    k.B(a - 0.24, a + 0.24, c - 0.24, c + 0.24, Z, Z + 0.4, "green", bevel=0.04, name="clockfoot")


def bills(k, a, c, half=1.4, h=1.25, legs=1.45):
    """木の枠の掲示の板（両面に紙。字は無い）と 2 本の脚。"""
    z0 = Z + 0.70
    k.B(a - legs - 0.1, a + legs + 0.1, c - 0.06, c + 0.06, z0 - 0.08, z0, "timber", name="noticesill")
    for q in (-legs, legs):
        k.B(a + q - 0.09, a + q + 0.09, c - 0.09, c + 0.09, Z, Z + 2.05, "timber", name="noticeleg")
    k.B(a - half, a + half, c - 0.07, c + 0.07, z0, z0 + h, "timber", name="noticeboard")
    for u0, u1, m in ((-0.84, -0.30, "paper"), (-0.20, 0.28, "door"), (0.38, 0.84, "paper")):
        k.B(a + u0 * half, a + u1 * half, c - 0.10, c + 0.10, z0 + 0.14, z0 + h - 0.14, m, name="bill")


def passenger_fixtures(sc, k, foot=0.0):
    """片側のホームの上の物の全部（屋根・柱・掲示・ベンチ・名板・灯・時計）。物の位置は今の旅客駅と同じ。"""
    c0, c1 = D.ROOF_C
    inner, outer = c0 + 0.7, c1 - 0.7
    joined_gable(sc, k)
    bills(k, 0.0, outer)
    for a in D.TRAIN_BENCH_A:
        bench(k, a, outer + 0.1, 1)
        bench(k, a, inner - 0.1, -1)
    name_board(sc, k, foot=foot)
    lamp(sc, k, foot=foot)
    if sc.south:                # 屋根の下に入ると見えないので、屋根の外に出る端だけ
        clock(sc, k)
