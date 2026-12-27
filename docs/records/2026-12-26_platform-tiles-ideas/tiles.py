"""屋根の無いホームと待合室のあるホームの見本（#1341）の Blender モデルの共通部分。MIT License。bpy の中だけで読み込む。

床・柱・板・街灯・屋根は、今の旅客駅の部品（objects/station/rail_stops/blender/ の parts_rail.py・parts_variants.py）と寸法（layout.py）をそのまま使う。
座標は a = 線路に沿う向き、c = 直交する向き（m、升の中心から）。
変種の名前: near_b<向き>・near_f<向き> = 手前のホームの奥の絵・手前の絵、far_b<向き> = 奥のホーム（全部を奥の絵に入れる。#1160）。向きは 0〜7。雪は `_snow` を足す。
両側ホームの升は、奥のホームと手前のホームの絵を重ねた物と同じ（間の線路が 4.2m 空いていて、影も届かない）なので、別に描かない。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "station", "rail_stops", "blender"))
import parts_variants as V  # noqa: E402
from common import light_mat, mat  # noqa: E402

R, D, SN, Z = V.R, V.D, V.SN, V.Z
C0, C1 = D.ROOF_C
INNER, OUTER = C0 + 0.7, C1 - 0.7       # 屋根の柱の列（今の駅と同じ）
MID = (C0 + C1) / 2
RZ0, RZ1 = D.ROOF_Z
BAND = R.BAND
NAMES = tuple(f"{side}_{layer}{i}" for i in range(8) for side, layer in (("near", "b"), ("near", "f"), ("far", "b")))
VARIANTS = SN.with_snow(NAMES)

CANOPY_A = 9.3          # 屋根なし B: ガラスの庇の先の端（升の端まで 3.9m。柱は今の駅と同じ ±9.9）
OPEN_BENCH_A = (-5.4, 5.4)   # 屋根なしのベンチ（B の庇に隠れない所）
SMALL_A = 3.3           # 待合室 1 の半分の長さ（今の柱の間）
LARGE_A = 6.6           # 待合室 2 の半分の長さ
SKY_A = 4.8             # 待合室 2 の屋根のガラスの半分の長さ（屋根の筋の間）
BAY_C = 11.7            # 待合室 2 の、線路と反対の側の壁


class Tile(V.Stop):
    def __init__(self, variant):
        name, snow = SN.split(variant)
        side, rest = name.split("_")
        super().__init__(rest + (SN.SUFFIX if snow else ""))
        self.side = side == "far"
        M = self.M
        M.update(
            sky=mat("t_sky", (0.40, 0.50, 0.54), rough=0.25, spec=0.5, noise=(0.5, 0.05)),
            sky_bar=mat("t_sky_bar", (0.70, 0.71, 0.70), rough=0.6, spec=0.3),
            panel=mat("t_panel", (0.60, 0.55, 0.43), rough=0.8, spec=0.2),
            frame=mat("t_frame", (0.72, 0.70, 0.63), rough=0.7, spec=0.2),
            pane=mat("t_pane", (0.085, 0.125, 0.155), rough=0.18, spec=0.5),
            transom=mat("t_transom", (0.30, 0.39, 0.43), rough=0.2, spec=0.5),
        )

    # ---- 層 ----
    def ground(self):
        """床を描き、この後に置く物を、奥のホームなら奥の絵・手前のホームなら手前の絵に入れる。"""
        self.at(self.side, "b")
        R.platform(self)
        if not self.side:
            self.at(False, "f", 0.3)

    def board_and_lamp(self, sign=D.TRAIN_SIGN_A, lamp=D.TRAIN_LAMP_A):
        foot = self.foot if self.side else 0.0
        R.name_board_side(self, sign, D.TRAIN_EDGE_C, Z, D.TRAIN_SIGN_TOP, foot=foot)
        R.lamp_post(self, lamp, D.TRAIN_EDGE_C, Z, 3.1, -1.5, base=0.1, foot=foot)
        if self.south:
            R.clock(self, D.TRAIN_CLOCK_A, 7.4, Z, Z + 2.15, 0.65)

    def roofed(self):
        """今の駅のホームの上の物（隣の升の影のためにだけ置く）。"""
        R.joined_roof(self, C0, C1, RZ0, RZ1)
        R.posts(self, D.TRAIN_POST_A, (INNER, OUTER), Z, RZ0 - 0.06)
        for a in D.TRAIN_BENCH_A:
            R.bench(self, a, OUTER + 0.1, Z, 1)
            R.bench(self, a, INNER - 0.1, Z, -1)

    # ---- ガラスの屋根（高さ・幅・縁の帯は今の屋根と同じ） ----
    def glass_roof(self, a0, a1, bars, end_lo=False, end_hi=False, snow=None):
        """a0〜a1 のガラスの屋根。bars は桟の位置。snow = (雪の a の範囲, 縁を閉じるか)（None は雪なし。暖かい部屋の上）。"""
        M, top, sw, se = self.M, (R.STEP_TOP, False), (R.STEP_SW, False), (R.STEP_SE, False)
        b0, b1 = a0 + (BAND if end_lo else 0), a1 - (BAND if end_hi else 0)
        self.B(b0, b1, C0 + BAND, C1 - BAND, RZ0, RZ1 - 0.02, M["sky"], name="skyroof")
        for e0, e1 in ((C0, C0 + BAND), (C1 - BAND, C1)):
            self.pc(a0, a1, e0, e1, RZ0 - 0.15, RZ1, M["sky_bar"], top, sw, se, name="fascia_c")
        for on, e0, e1 in ((end_lo, a0, b0), (end_hi, b1, a1)):
            if on:
                self.pc(e0, e1, C0 + BAND, C1 - BAND, RZ0 - 0.15, RZ1, M["sky_bar"], top, sw, se, name="fascia_a")
        for a in bars:
            self.B(a - 0.12, a + 0.12, C0 + BAND, C1 - BAND, RZ1 - 0.06, RZ1 + 0.04, M["sky_bar"], name="skybar")
        self.B(b0 + 0.01, b1 - 0.01, MID - 0.11, MID + 0.11, RZ1 - 0.06, RZ1 + 0.03, M["sky_bar"], name="skyridge")
        if snow and self.snow:
            (s0, s1), ends = snow
            self.pile(s0, s1, C0 + BAND, C1 - BAND, RZ1 - 0.03, SN.AMOUNT["roof"], (*ends, True, True), edge=0.35, sway=0.12, name="snowsky")
        for c in (C0 + 0.14, C1 - 0.14):
            self.rod((a0 + a1) / 2, c, RZ0 - 0.25, 0.1, a1 - a0 - 0.1, "a", M["steel_lt"], name="gutter")

    # ---- ガラスの囲い ----
    def glass_wall(self, along, p0, p1, q, face, z1, bays, door=None, seat=False):
        """1 枚の壁。along = "a"（線路に平行。p は a、q は c）か "c"（端の壁。p は c、q は a）。face は外の向き（+1・-1）。
        腰の板・窓（夜に灯る）・上の淡い小窓・縦の桟。door は扉にする区切りの番号。"""
        M, w = self.M, (p1 - p0) / bays

        def put(lo, hi, d0, d1, z0, z2, m, name):
            e0, e1 = sorted((q + face * d0, q + face * d1))
            self.B(*((lo, hi, e0, e1) if along == "a" else (e0, e1, lo, hi)), z0, z2, m, name=name)

        lit = light_mat(M["pane"], "window")
        kick, tr = Z + 0.62, z1 - 0.5
        put(p0, p1, -0.10, 0.0, Z, z1, M["frame"], "wallback")
        for k in range(bays):
            lo, hi = p0 + k * w + 0.11, p0 + (k + 1) * w - 0.11
            is_door = door == k
            put(lo, hi, 0.0, 0.03, (Z + 0.12) if is_door else kick, tr - 0.07, lit, "window")
            put(lo, hi, 0.0, 0.03, tr + 0.07, z1 - 0.14, M["transom"], "transom")
            if is_door:
                m = (lo + hi) / 2
                put(m - 0.08, m + 0.08, 0.03, 0.06, Z + 0.12, tr - 0.07, M["frame"], "doorbar")
            else:
                put(lo - 0.1, hi + 0.1, 0.0, 0.035, Z, kick - 0.08, M["panel"], "kick")
                if seat:
                    put(lo + 0.15, hi - 0.15, 0.03, 0.05, kick, kick + 0.3, M["bench"], "seatback")

    def room(self, a0, a1, c0, c1, z1, bays_a, bays_c, inner_door, seats=()):
        """囲いの 4 つの壁。扉は線路の側と、a の大きい側（どの向きでも画面に出る端）。"""
        self.glass_wall("a", a0, a1, c1, 1, z1, bays_a, seat="outer" in seats)
        self.glass_wall("a", a0, a1, c0, -1, z1, bays_a, door=inner_door)
        self.glass_wall("c", c0, c1, a1, 1, z1, bays_c, door=0)
        self.glass_wall("c", c0, c1, a0, -1, z1, bays_c)
        for a in (a0, a1):
            for c in (c0, c1):
                self.B(a - 0.13, a + 0.13, c - 0.13, c + 0.13, Z, z1 - 0.01, self.M["frame"], name="corner")


def open_fixtures(s, canopy):
    """屋根の無いホームの上の物。真ん中の植え込みから立つ 2 灯の街灯、両側に背中合わせのベンチ、くず入れと案内の板。"""
    M = s.M
    s.board_and_lamp()
    s.planter(-2.3, 2.3, MID - 0.72, MID + 0.72, Z)
    # 2 灯の街灯
    h = 4.1
    s.B(-0.1, 0.1, MID - 0.1, MID + 0.1, Z + 0.4, Z + h, M["post"], name="lamppost2")
    s.B(-0.1, 0.1, MID - 1.5, MID + 1.5, Z + h, Z + h + 0.14, M["post"], name="lamparm2")
    for e0, e1 in ((MID - 1.52, MID - 0.55), (MID + 0.55, MID + 1.52)):
        s.B(-0.22, 0.22, e0, e1, Z + h - 0.14, Z + h - 0.001, light_mat(M["lamp"], "lamp"), name="lamphead2")
    for a in OPEN_BENCH_A:
        for face in (1, -1):
            R.bench(s, a, MID + face * 0.45, Z, face)
        s.cap(a - 1.5, a + 1.5, MID - 0.72, MID + 0.72, Z + 0.62, 0.02, 0.9)
    s.bin(2.95, MID, Z)
    s.map_board(-3.6, 12.6, Z)
    if canopy:
        post = D.TRAIN_POST_A[-1]
        if not s.north:
            s.glass_roof(-D.T, -CANOPY_A, (-D.T + 0.13, -11.4), end_hi=True, snow=((-D.T, -CANOPY_A - BAND), (False, True)))
            R.posts(s, (-post,), (INNER, OUTER), Z, RZ0 - 0.06)
        if not s.south:
            end = D.T + R.LAP + BAND        # 今の屋根と同じく、隣の升へ少し出して端の帯で閉じる（隣に屋根があれば、その下に隠れる）
            s.glass_roof(CANOPY_A, end, (11.4, D.T - 0.13), end_lo=True, end_hi=True, snow=((CANOPY_A + BAND, D.T + R.LAP), (True, False)))
            R.posts(s, (post,), (INNER, OUTER), Z, RZ0 - 0.06)


def small_room(s):
    """待合室 1: 今の屋根の下の、柱の間に収まる小さな囲い（6.6 × 3.9m）。"""
    R.joined_roof(s, C0, C1, RZ0, RZ1)
    R.posts(s, (D.TRAIN_POST_A[0], D.TRAIN_POST_A[3]), (INNER, OUTER), Z, RZ0 - 0.06)
    s.room(-SMALL_A, SMALL_A, INNER, OUTER, RZ0 - 0.07, 4, 2, 1)
    for a in D.TRAIN_BENCH_A:
        R.bench(s, a, OUTER + 0.1, Z, 1)
        R.bench(s, a, INNER - 0.1, Z, -1)
    s.board_and_lamp()


def large_room(s):
    """待合室 2: 長さ 13.2m。線路と反対の側へ低いガラスの屋根で張り出し、真ん中の屋根もガラスにする。"""
    over = R.LAP + BAND
    a0 = -D.TRAIN_ROOF_END if s.north else -D.T
    a1 = D.TRAIN_ROOF_END if s.south else D.T + over
    R.roof(s, a0, -SKY_A, C0, C1, RZ0, RZ1, end_lo=s.north, end_hi=False, snow_ends=(s.north, True))
    s.glass_roof(-SKY_A, SKY_A, (-SKY_A + 0.02, -2.4, 0.0, 2.4, SKY_A - 0.02))
    R.roof(s, SKY_A, a1, C0, C1, RZ0, RZ1, end_lo=False, end_hi=True, snow_ends=(True, s.south))
    R.posts(s, (D.TRAIN_POST_A[0], D.TRAIN_POST_A[3]), (INNER, OUTER), Z, RZ0 - 0.06)
    top = RZ0 - 0.72                        # 張り出しの壁の上端
    s.room(-LARGE_A, LARGE_A, INNER - 0.2, BAY_C, top, 8, 3, 4, seats=("outer",))
    # 本体の屋根の下から張り出す、低いガラスの屋根（外へ下がる）
    c0, c1 = OUTER, BAY_C + 0.28
    hi, lo = RZ0 - 0.32, top + 0.02
    s.ext_a(((c0, hi - 0.14), (c1, lo - 0.02), (c1, lo + 0.14), (c0, hi)), -LARGE_A - 0.2, LARGE_A + 0.2, "transom", name="leanto")
    for k in range(9):
        a = -LARGE_A + k * LARGE_A / 4
        s.ext_a(((c0, hi - 0.05), (c1 + 0.02, lo + 0.05), (c1 + 0.02, lo + 0.19), (c0, hi + 0.05)), a - 0.1, a + 0.1, "frame", name="leantobar")
    s.B(-LARGE_A - 0.22, LARGE_A + 0.22, c1 - 0.02, c1 + 0.14, lo - 0.08, lo + 0.17, s.M["frame"], name="eave")
    s.board_and_lamp(sign=D.TRAIN_POST_A[3])


def build(kind, variant):
    s = Tile(variant)
    s.ground()
    {"open_a": lambda: open_fixtures(s, False), "open_b": lambda: open_fixtures(s, True),
     "wait_1": lambda: small_room(s), "wait_2": lambda: large_room(s)}[kind]()
    if kind != "open_a":
        s.neighbors(s.roofed)
    return s.finish()
