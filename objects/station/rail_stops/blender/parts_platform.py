"""屋根の無いホームと、待合室のあるホームの駅（#1303）の Blender モデルが共有する部品。MIT License。bpy の中だけで読み込む。

床・柱・駅名の板・街灯・屋根は、今の旅客駅の部品（parts_rail.py・parts_variants.py）と寸法（../layout.py）をそのまま使うので、床の外形と屋根の帯が今の駅とそろう。
片側の駅の変種は今の駅と同じ（b0〜b7・f0〜f7・b8〜b15・icon。8〜15 は線路の奥のホームで、全部を奥の絵に入れる。#1160）。両側の駅は parts_variants.variants(8)。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts_variants as V  # noqa: E402
from common import light_mat, mat  # noqa: E402

R, D, SN, Z = V.R, V.D, V.SN, V.Z
C0, C1 = D.ROOF_C
INNER, OUTER = C0 + 0.7, C1 - 0.7       # 屋根の柱の列（今の駅と同じ）
MID = (C0 + C1) / 2
RZ0, RZ1 = D.ROOF_Z
BAND = R.BAND

CANOPY_A = 9.3               # 屋根の無い駅: ガラスの庇の先の端（升の端まで 3.9m。柱は今の駅と同じ ±9.9）
OPEN_BENCH_A = (-4.8, 4.8)   # 屋根の無い駅のベンチ。庇の下に端が隠れないよう中へ寄せる
LARGE_A = 6.6                # 待合室の半分の長さ
SKY_A = 4.8                  # 待合室の屋根のガラスの半分の長さ（屋根の筋の間）
BAY_C = 11.7                 # 待合室の、線路と反対の側の壁


class Tile(V.Stop):
    """V.Stop に、ガラスの屋根と囲いを足した物。片側の駅の向き 8〜15 は、0〜7 の場面を作って奥のホームに置く（one_far）。"""

    def __init__(self, variant):
        base, snow = SN.split(variant)
        self.one_far = base != "icon" and int(base[1:]) >= 8
        if self.one_far:
            variant = f"{base[0]}{int(base[1:]) - 8}" + (SN.SUFFIX if snow else "")
        super().__init__(variant)
        self.M.update(
            sky=mat("t_sky", (0.40, 0.50, 0.54), rough=0.25, spec=0.5, noise=(0.5, 0.05)),
            sky_bar=mat("t_sky_bar", (0.70, 0.71, 0.70), rough=0.6, spec=0.3),
            panel=mat("t_panel", (0.60, 0.55, 0.43), rough=0.8, spec=0.2),
            frame=mat("t_frame", (0.72, 0.70, 0.63), rough=0.7, spec=0.2),
            pane=mat("t_pane", (0.085, 0.125, 0.155), rough=0.18, spec=0.5),
            transom=mat("t_transom", (0.30, 0.39, 0.43), rough=0.2, spec=0.5),
        )

    def board_and_lamp(self, sign=D.TRAIN_SIGN_A, lamp=D.TRAIN_LAMP_A):
        foot = self.foot if self.far else 0.0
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


def open_fixtures(s):
    """屋根の無いホームの上の物。真ん中の植え込みから立つ 2 灯の街灯、両側に背中合わせのベンチ、くず入れと案内の板。
    隣へ続く側には、ガラスの短い庇を置く（屋根の端と床の影が、切り口に見えないようにする）。"""
    M = s.M
    s.board_and_lamp()
    s.planter(-2.3, 2.3, MID - 0.72, MID + 0.72, Z)
    h = 4.1                                       # 2 灯の街灯
    s.B(-0.1, 0.1, MID - 0.1, MID + 0.1, Z + 0.4, Z + h, M["post"], name="lamppost2")
    s.B(-0.1, 0.1, MID - 1.5, MID + 1.5, Z + h, Z + h + 0.14, M["post"], name="lamparm2")
    for e0, e1 in ((MID - 1.52, MID - 0.55), (MID + 0.55, MID + 1.52)):
        s.B(-0.22, 0.22, e0, e1, Z + h - 0.14, Z + h - 0.001, light_mat(M["lamp"], "lamp"), name="lamphead2")
        s.glow(0.0, (e0 + e1) / 2, Z)              # 灯具の下の床の光（#1288）
    for a in OPEN_BENCH_A:
        for face in (1, -1):
            R.bench(s, a, MID + face * 0.45, Z, face)
        s.cap(a - 1.5, a + 1.5, MID - 0.72, MID + 0.72, Z + 0.62, 0.02, 0.9)
    s.bin(2.95, MID, Z)
    s.map_board(-3.6, 12.6, Z)
    post = D.TRAIN_POST_A[-1]
    if not s.north:
        s.glass_roof(-D.T, -CANOPY_A, (-D.T + 0.13, -11.4), end_hi=True, snow=((-D.T, -CANOPY_A - BAND), (False, True)))
        R.posts(s, (-post,), (INNER, OUTER), Z, RZ0 - 0.06)
    if not s.south:
        end = D.T + R.LAP + BAND        # 今の屋根と同じく、隣の升へ少し出して端の帯で閉じる（隣に屋根があれば、その下に隠れる）
        s.glass_roof(CANOPY_A, end, (11.4, D.T - 0.13), end_lo=True, end_hi=True, snow=((CANOPY_A + BAND, D.T + R.LAP), (True, False)))
        R.posts(s, (post,), (INNER, OUTER), Z, RZ0 - 0.06)


def wait_fixtures(s):
    """待合室: 長さ 13.2m。線路と反対の側へ低いガラスの屋根で張り出し、真ん中の屋根もガラスにする。"""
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
    for a in (-3.6, 3.6):                     # 窓の下の床の光（#1288）。線路の側の扉の前
        s.glow(a, INNER - 0.9, Z)


FIXTURES = {"open": open_fixtures, "wait": wait_fixtures}


class OneSide(Tile):
    """片側の駅。今の片側の駅と同じく、道具の絵に線路は描かない。"""

    def track(self):
        pass


def side(s, kind, far):
    """片側のホームと上の物。奥の物は全部、奥の絵に入れる（手前の絵に入れると、手前の隣の升の屋根の上に突き抜ける。#1160）。"""
    s.at(far, "b")
    R.platform(s)
    if not far:
        s.at(False, "f", 0.3)
    FIXTURES[kind](s)
    s.neighbors(s.roofed)


def build_one(kind, variant):
    s = OneSide(variant)
    side(s, kind, s.one_far)
    return s.finish()


def build_both(kind, variant):
    s = Tile(variant)
    side(s, kind, True)
    side(s, kind, False)
    return s.finish()
