"""線路の駅の Blender モデルが共有する部品（#847）。MIT License。bpy の中だけで読み込む。

座標と会社の色の面は parts_station.py と同じ（a = 線路に沿う向き、c = 直交する向き。メートル、タイルの中心から）。
変種の名前: b0〜b7 = 後ろの絵（ホームだけ）、f0〜f7 = 前の絵（ホームの上の物）、b8〜b15 = 線路の奥のホーム（c の符号を替えて全部を後ろの絵に描く）、
icon = 道具の絵の元（向き 0 の全部）。雪の変種は `_snow` を足した名前（parts_snow.py。#1026）。
後ろの絵と前の絵は、どちらも全部の物を置いて、相手の側の物をカメラからだけ隠す。屋根の影がホームに落ち、柱や壁にホームの照り返しが入る。
"""
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import layout as D  # noqa: E402
import parts_snow as SN  # noqa: E402
from common import cyl, light_mat, mat  # noqa: E402
from parts_station import LAYOUT, STEP_SE, STEP_SW, STEP_TOP, Scene, materials, pbox, sbox  # noqa: E402

VARIANTS = (tuple(f"b{i}" for i in range(8)) + tuple(f"f{i}" for i in range(8))
            + tuple(f"b{i}" for i in range(8, 16)) + ("icon",))
RIB_GAP = 1.2                    # 屋根の筋の間隔。タイル（26.4m）を割り切るので、隣のマスの屋根と間隔がそろう
LAP = 0.2                        # 屋根を隣のマスへ重ねる長さ（joined_roof）
BAND = 0.3                       # 屋根の縁の帯の、上から見た幅（1 画素より細いと点線になる）


class RailScene(Scene):
    """1 つの変種の場面。back()・front() で、この後に置く物の側を決め、最後に finish() を呼ぶ。"""

    ghost_inset = 0.0   # 後ろの絵で、カメラから隠した「ホームに立つ物」の足元を細くする量（m。front() が決める）
    shift = 0.0         # 物を置く a のずらし（neighbors() が使う）
    ghost = False       # True の間に置いた物は、カメラから隠す（影と照り返しだけが残る）
    wall = None         # 高架の駅は layout.ELEV_WALL。finish() が、全部の物の c がこの内側にあることを確かめる

    def __init__(self, variant):
        variant, self.snow = SN.split(variant)
        self.icon = variant == "icon"
        self.layer = "b" if self.icon else variant[0]
        i = 0 if self.icon else int(variant[1:])
        self.far = i >= 8
        self.i = i % 8
        self.axis, self.south, self.north = LAYOUT[self.i]
        self.whole = self.icon or self.far      # 全部を 1 枚に描く
        self.P = bpy.data.objects.new("station", None)
        bpy.context.scene.collection.objects.link(self.P)
        self.M = rail_materials()
        self.start_snow()
        self.foot = 0.24 if self.snow else 0.0         # ホームの裏に寄せた雪に埋まる高さ
        self._side = None
        self._seen = set()

    # ---- 前後の側 ----
    def back(self):
        self._flush()
        self._side = "b"

    def front(self, inset=0.0):
        """inset は、後ろの絵の中で物の足元を細くする量。0 だと、物の下の真っ暗な床が、前の絵の足元の縁から黒い点線になって覗く（広い壁で目立つ）。"""
        self._flush()
        self.ghost_inset = inset if self.layer == "b" and not self.whole else 0.0
        self._side = "f"

    def _flush(self):
        for o in self.P.children:
            if o.name not in self._seen:
                self._seen.add(o.name)
                if self.ghost or (not self.whole and self._side != self.layer):
                    o.visible_camera = False

    def neighbors(self, place):
        """隣のマスへ続く側に、隣の駅の物をカメラから隠して置く（#850）。マスごとに描くので、無いと境目の所だけ日が差す。

        place は 1 マス分の物を置く関数。続く側が両側とも開いた（連なりの中間の）マスとして呼ぶ。
        """
        self._flush()
        ends = self.south, self.north
        self.ghost, self.south, self.north = True, False, False
        for closed, d in zip(ends, (1, -1)):
            if not closed:
                self.shift = d * D.TILE
                place()
        self._flush()
        self.shift, self.ghost, (self.south, self.north) = 0.0, False, ends

    def finish(self):
        self._flush()
        if self.wall is not None:
            self._check_wall()
        return self.P

    def _check_wall(self):
        bpy.context.view_layer.update()
        for o in self.P.children:
            for v in o.bound_box:
                p = o.matrix_world @ Vector(v)
                c = p.x if self.axis == "NS" else -p.y     # ゲームの y は Blender の -y
                if abs(c) > self.wall + 0.01:
                    raise AssertionError(f"{o.name}: 欄干（{self.wall}m）の外（c = {c:.2f}）")

    # ---- 箱と円柱（奥の向きは c の符号を替える） ----
    def cc(self, c0, c1):
        return (-c1, -c0) if self.far else (c0, c1)

    def spot(self, a, c):
        return super().spot(a + self.shift, -c if self.far else c)

    def swept(self, names, stops):
        super().swept(names, tuple((-c, v) for c, v in reversed(stops)) if self.far else stops)

    def B(self, a0, a1, c0, c1, z0, z1, m, bevel=0.0, name="b"):
        a0, a1 = a0 + self.shift, a1 + self.shift
        if self.ghost_inset and z0 < D.PLATFORM_Z + 0.3:
            da, dc = (min(self.ghost_inset, max(0.0, w / 2 - 0.05)) for w in (a1 - a0, c1 - c0))
            a0, a1, c0, c1 = a0 + da, a1 - da, c0 + dc, c1 - dc
            if min(a1 - a0, c1 - c0) < 0.15:            # 扉の枠など、細くしても足元が残る薄い物は、床から浮かせる
                z0 = min(z0 + 0.4, z1 - 0.01)
        return sbox(self.axis, a0, a1, *self.cc(c0, c1), z0, z1, m, bevel, self.P, name)

    def pc(self, a0, a1, c0, c1, z0, z1, base, top=None, sw=None, se=None, bevel=0.0, name="p"):
        a0, a1 = a0 + self.shift, a1 + self.shift
        return pbox(self, a0, a1, *self.cc(c0, c1), z0, z1, base, top, sw, se, bevel, name)

    def rod(self, a, c, z, r, length, along, m, verts=12, name="rod"):
        """円柱。along は "a"・"c"・"z"（軸の向き）。"""
        a, c = a + self.shift, -c if self.far else c
        x, y = (c, a) if self.axis == "NS" else (a, c)
        ax = "z" if along == "z" else ("y" if (along == "a") == (self.axis == "NS") else "x")
        return cyl(name, x, y, z, r, length, ax, m, verts=verts, parent=self.P)


def rail_materials():
    M = materials()
    M.update(
        plat=mat("plat", (0.37, 0.36, 0.325), rough=0.95, spec=0.15, noise=(0.9, 0.05)),
        plat_side=mat("plat_side", (0.29, 0.28, 0.255), rough=0.95, spec=0.15, noise=(0.9, 0.07)),
        coping=mat("coping", (0.52, 0.51, 0.46), rough=0.9, spec=0.15),
        plat_seam=mat("plat_seam", (0.21, 0.20, 0.175), rough=0.95),
        tactile=mat("tactile", (0.62, 0.43, 0.05), rough=0.8),
        roof=mat("roof", (0.235, 0.245, 0.26), rough=0.7, spec=0.3),
        roof_rib=mat("roof_rib", (0.36, 0.37, 0.385), rough=0.7, spec=0.3),
        post=mat("post", (0.20, 0.215, 0.23), rough=0.5, spec=0.4),
        bench=mat("bench", (0.46, 0.25, 0.10), rough=0.7),
        screen=mat("screen", (0.24, 0.33, 0.39), rough=0.25, spec=0.4),
        lamp=mat("lamp", (0.72, 0.69, 0.58), rough=0.5),
        brick=mat("brick", (0.33, 0.155, 0.10), rough=0.9, spec=0.2, noise=(1.5, 0.08)),
        door=mat("door", (0.50, 0.46, 0.36), rough=0.7),
        door_frame=mat("door_frame", (0.27, 0.25, 0.20), rough=0.7),
        crate=mat("crate", (0.50, 0.31, 0.14), rough=0.8),
        crate_dk=mat("crate_dk", (0.27, 0.155, 0.065), rough=0.8),
        tarp=mat("tarp", (0.13, 0.22, 0.17), rough=0.8),
    )
    return M


# ---- ホーム ----
def platform(sc, c0=D.PLATFORM_C[0], c1=D.PLATFORM_C[1], z=D.PLATFORM_Z, z0=0.0, tactile=True, snow_back=2.6):
    """線路の脇のホーム（下面 z0・上面 z）。笠石・点字ブロック・目地。連なりの端では手前で止め、端に縁を上げる。
    snow_back は、雪の変種で線路と反対の縁に寄せる雪の幅（m。屋根の縁の外まで）。"""
    M = sc.M
    a0 = -D.T + D.END_A if sc.north else -D.T
    a1 = D.T - D.END_A if sc.south else D.T
    lip = 0.12                                      # 笠石が線路の側へ出る長さ（c0 が笠石の端）
    platform_snow(sc, a0, a1, c0, c1, z, snow_back)
    top = a1 + (0.0 if sc.south else sc.lap)        # 雪の変種だけ、上の面を隣のマスへかぶせる（境に点線を残さない）
    rim = c1 + (sc.lap if snow_back and not sc.far else 0.0)       # 背中合わせのホームの側も同じ
    sc.B(-D.T, D.T, c0 + lip, c1, z0, z - 0.16, M["plat_side"], name="body")
    sc.B(a0, top, c0 + 0.5, rim, z - 0.16, z, M["plat"], name="slab")
    sc.B(a0, top, c0, c0 + 0.5, z - 0.16, z, M["coping"], name="coping")
    if tactile:
        sc.B(a0, top, c0 + 0.8, c0 + 1.2, z, z + 0.02, M["tactile"], name="tactile")
    for k in range(-6, 6):                          # 目地（2.2m ごと。点字ブロックの帯で切る）
        a = k * 2.2 + 1.1
        if a0 + 0.2 < a < a1 - 0.2:
            sc.B(a - 0.05, a + 0.05, c0 + (1.2 if tactile else 0.5), c1, z, z + 0.008, M["plat_seam"], name="joint")
    for on, e0, e1 in ((sc.north, -D.T, a0), (sc.south, a1, D.T)):
        if on:
            sc.B(e0, e1, c0, c1, z - 0.16, z + D.END_UP, M["coping"], name="end_kerb")


def platform_snow(sc, a0, a1, c0, c1, z, back):
    """ホームの雪。線路の側（笠石・点字ブロック）と人の歩く所は除雪し、線路と反対の縁の幅 back（m。0 で無し）と、連なりの端の縁に寄せる。"""
    if not sc.snow:
        return
    if back:
        c = c1 - back
        sc.swept(("plat", "plat_seam"), ((c0, 0.0), (c - 0.5, 0.0), (c + 0.2, 1.0), (c1, 1.0)))
        sc.pile(a0, a1 + (0.0 if sc.south else sc.lap), c, c1 - 0.01 + (0.0 if sc.far else sc.lap), z, SN.AMOUNT["bank"], (False, False, True, False), edge=0.55, sway=0.35, name="snowbank")
    for on, e0, e1 in ((sc.north, -D.T, a0), (sc.south, a1, D.T)):
        if on:      # 線路の側 0.7m は空けて、笠石の角を残す
            sc.pile(e0 + 0.12, e1 - 0.12, c0 + 0.7, c1 - 0.12, z + D.END_UP, SN.AMOUNT["cap"], edge=0.25, sway=0.18, step=0.12, name="snowend")


# ---- 屋根 ----
def roof(sc, a0, a1, c0, c1, z0, z1, end_lo=True, end_hi=True, gutters=True, snow_ends=(True, True)):
    """灰の金属の屋根（案 B）。縁の帯が会社の色1。

    end_lo・end_hi を False にすると、a の小さい・大きい側の端の帯を付けない（隣のマスの屋根とつなぐとき。#850。a0・a1 はタイルの端まで伸ばす）。
    筋の位置はタイルに固定なので、つないでも間隔が乱れない。
    snow_ends は、雪の a の小さい・大きい側の縁を薄くして閉じるか。隣の屋根へ続く側は False（同じ厚みのまま切る。#1026）。
    """
    M = sc.M
    top, sw, se = (STEP_TOP, False), (STEP_SW, False), (STEP_SE, False)
    b0 = a0 + BAND if end_lo else a0
    b1 = a1 - BAND if end_hi else a1
    sc.B(b0, b1, c0 + BAND, c1 - BAND, z0, z1 - 0.03, M["roof"], name="roof")
    sc.B(b0, b1, c0 + BAND, c1 - BAND, z0 - 0.06, z0, M["soffit"], name="soffit")
    # 縁の帯（板の下 0.15m まで下げて厚みを見せる）。長い辺は端から端まで、端の帯はその間
    for e0, e1 in ((c0, c0 + BAND), (c1 - BAND, c1)):
        sc.pc(a0, a1, e0, e1, z0 - 0.15, z1, M["roof"], top, sw, se, name="fascia_c")
    for on, e0, e1 in ((end_lo, a0, b0), (end_hi, b1, a1)):
        if on:
            sc.pc(e0, e1, c0 + BAND, c1 - BAND, z0 - 0.15, z1, M["roof"], top, sw, se, name="fascia_a")
    # 立ちはぜの筋（屋根の灰より明るい灰）
    n = int(D.T / RIB_GAP) + 1
    for k in range(-n, n):
        a = (k + 0.5) * RIB_GAP
        if b0 + 0.3 < a < b1 - 0.3:
            sc.B(a - 0.13, a + 0.13, c0 + BAND, c1 - BAND, z1 - 0.03, z1 + 0.05, M["roof_rib"], name="rib")
    sc.roof_snow(b0, b1, c0 + BAND, c1 - BAND, z1 - 0.03, (RIB_GAP, RIB_GAP / 2), (*snow_ends, True, True))
    if gutters:                                     # 雨どい（長い辺の帯の下）
        for c in (c0 + 0.14, c1 - 0.14):
            sc.rod((a0 + a1) / 2, c, z0 - 0.25, 0.1, a1 - a0 - 0.1, "a", M["steel_lt"], name="gutter")


def joined_roof(sc, c0, c1, z0, z1):
    """旅客の駅の、隣のマスとつながる屋根（#850）。端の形は sc.north・sc.south（連なりの端か）で決まる。

    つながる南・東の側は、板を LAP、その先に端の帯を隣のマスへ出す。後から描く隣の屋根が上に重なって隠れ、境目に端の面の暗い色が出ない。
    本体は隣の駅の種類を見ないので、屋根の無い貨物の駅が隣のときは、この帯で屋根が閉じて見える。
    """
    over = LAP + BAND
    a0 = -D.TRAIN_ROOF_END if sc.north else -D.T + (over + 0.01 if sc.ghost else 0.0)
    a1 = D.TRAIN_ROOF_END if sc.south else D.T + (0.0 if sc.ghost else over)
    roof(sc, a0, a1, c0, c1, z0, z1, end_lo=sc.north, end_hi=not sc.ghost, snow_ends=(sc.north, sc.south))


def posts(sc, aa, cc, z, z1, beam=True):
    """屋根の柱（a の並び aa・c の並び cc）。根元の台と、柱の頭をつなぐ梁。"""
    M = sc.M
    for c in cc:
        for a in aa:
            sc.B(a - 0.15, a + 0.15, c - 0.15, c + 0.15, z, z1, M["post"], name="post")
            sc.B(a - 0.27, a + 0.27, c - 0.27, c + 0.27, z, z + 0.14, M["coping"], name="base")
    if beam:
        for a in aa:
            sc.B(a - 0.1, a + 0.1, min(cc) + 0.15, max(cc) - 0.15, z1 - 0.3, z1, M["post"], name="beam")


# ---- ホームの上の物 ----
def bench(sc, a, c, z, face, half=1.5, back=True):
    """木のベンチ。face は座る人の向く側（+1 = c の大きい側、-1 = 小さい側）。back=False は背もたれなし（背中合わせの 2 つ目）。"""
    M = sc.M
    sc.B(a - half, a + half, c - 0.27, c + 0.27, z + 0.42, z + 0.54, M["bench"], name="seat")
    lo, hi = sorted((c - face * 0.27, c - face * 0.41))
    if back:
        sc.B(a - half, a + half, lo, hi, z + 0.42, z + 1.1, M["bench"], name="backrest")
    for da in (-half + 0.35, half - 0.35):
        sc.B(a + da - 0.1, a + da + 0.1, c - 0.2, c + 0.2, z, z + 0.42, M["steel"], name="leg")


def screen(sc, a0, a1, c, z, h):
    """風よけのガラスの壁（腰は鋼の板）。時刻表と案内の板を両面に付ける。"""
    M = sc.M
    sc.B(a0, a1, c - 0.08, c + 0.08, z, z + 0.55, M["steel_lt"], name="kick")
    sc.B(a0, a1, c - 0.04, c + 0.04, z + 0.55, z + h - 0.12, M["screen"], name="glass")
    sc.B(a0, a1, c - 0.08, c + 0.08, z + h - 0.12, z + h, M["post"], name="rail")
    mid = (a0 + a1) / 2
    sc.B(mid - 0.09, mid + 0.09, c - 0.08, c + 0.08, z + 0.55, z + h - 0.12, M["post"], name="mullion")
    sc.B(mid + 0.5, mid + 1.6, c - 0.11, c + 0.11, z + 0.7, z + 1.55, M["white"], name="timetable")


def name_board_side(sc, a, c, z, top, half=1.45, h=1.2, foot=0.0):
    """線路に平行な駅名の板（2 本の柱に載せる。#850）。板の面が会社の色2、文字の帯は白（会社の色にしない）。
    foot は、寄せた雪に埋まる脚の長さ（ホームを別の層に描く変種では雪が写らないので、埋まる所を作らない）。"""
    M = sc.M
    for da in (-half + 0.3, half - 0.3):
        sc.B(a + da - 0.1, a + da + 0.1, c - 0.1, c + 0.1, z + foot, top - h, M["post"], name="signpost")
    sc.pc(a - half, a + half, c - 0.1, c + 0.1, top - h, top, M["post"], (STEP_TOP, True), (STEP_SW, True), (STEP_SE, True), name="signboard")
    lo, hi = (c - 0.12, c - 0.1) if sc.far else (c + 0.1, c + 0.12)     # 見える側（画面の手前）の面
    sc.B(a - half + 0.45, a + half - 0.45, lo, hi, top - h + 0.34, top - h + 0.86, light_mat(M["white"], "lamp"), name="signtext")   # 夜は名板の文字の帯が白く残る（#964）
    sc.cap(a - half, a + half, c - 0.1, c + 0.1, top, 0.01, 0.8)


def clock(sc, a, c, z, zc, r=0.72):
    """柱に載せた時計（白い文字盤と針）。文字盤は a の大きい側（どちらの軸でも見える面）を向く。"""
    M = sc.M
    sc.B(a - 0.1, a + 0.1, c - 0.1, c + 0.1, z, zc - r + 0.05, M["post"], name="clockpost")
    sc.rod(a, c, zc, r, 0.24, "a", M["post"], verts=32, name="clockrim")
    sc.rod(a + 0.02, c, zc, r * 0.8, 0.24, "a", M["white"], verts=32, name="clockface")
    sc.B(a + 0.14, a + 0.16, c - 0.08, c + 0.08, zc - 0.08, zc + 0.44, M["dark"], name="hand_m")
    lo, hi = (c + 0.08, c + 0.36) if (sc.axis == "NS") != sc.far else (c - 0.36, c - 0.08)
    sc.B(a + 0.14, a + 0.16, lo, hi, zc - 0.08, zc + 0.08, M["dark"], name="hand_h")


def lamp_post(sc, a, c, z, h, arm, base=0.2, foot=0.0):
    """街灯。腕は c の向きへ arm（符号つき）。base は根元の台の、c の向きの半幅（台がタイルの外へ出る位置では細くする）。foot は name_board_side と同じ。"""
    M = sc.M
    sc.B(a - 0.1, a + 0.1, c - 0.1, c + 0.1, z + foot, z + h, M["post"], name="lamppost")
    sc.B(a - 0.2, a + 0.2, c - base, c + base, z + foot, z + 0.25, M["post"], name="lampbase")
    lo, hi = sorted((c, c + arm))
    sc.B(a - 0.1, a + 0.1, lo, hi, z + h, z + h + 0.14, M["post"], name="lamparm")
    e0, e1 = sorted((c + arm, c + arm * 0.35))
    sc.B(a - 0.22, a + 0.22, e0 - 0.02, e1, z + h - 0.14, z + h - 0.001, light_mat(M["lamp"], "lamp"), name="lamphead")   # 街灯の頭は夜に点く
    sc.glow(a, c + arm * 0.7, z)   # 灯具の下の床の光（#1288）。光の絵を書く駅だけが使う（render_rail.py の GLOWS）


# ---- 貨物の駅の物 ----
def warehouse(sc, a0, a1, c0, c1, z, z0, z1, awning):
    """れんがの壁の倉庫。a0〜a1・c0〜c1 は屋根の縁まで（壁は 0.3m 内側）、屋根の板は z0〜z1。

    線路の側と反対の側の両方に、引き戸 2 つと荷さばきの庇（壁から awning だけ出る）。端の壁（a の大きい側）に通用口と窓。
    """
    M = sc.M
    wa0, wa1, wc0, wc1 = a0 + 0.3, a1 - 0.3, c0 + 0.3, c1 - 0.3
    roof(sc, a0, a1, c0, c1, z0, z1)
    sc.B(wa0, wa1, wc0, wc1, z, z0 - 0.06, M["brick"], name="wall")
    sc.B(wa0 - 0.06, wa1 + 0.06, wc0 - 0.06, wc1 + 0.06, z, z + 0.25, M["coping"], name="plinth")
    mid = (wa0 + wa1) / 2
    for side, w in ((-1, wc0), (1, wc1)):
        def face(da0, da1, d0, d1, e0, e1, m, name):
            """壁の面から外へ d0〜d1 の箱。"""
            lo, hi = sorted((w + side * d0, w + side * d1))
            sc.B(da0, da1, lo, hi, e0, e1, m, name=name)
        for a in (mid - 2.7, mid + 2.7):
            face(a - 1.6, a + 1.6, 0.0, 0.10, z + 0.02, z + 2.1, M["door_frame"], "door_frame")
            for e0, e1 in ((a - 1.4, a - 0.1), (a + 0.1, a + 1.4)):
                face(e0, e1, 0.10, 0.14, z + 0.04, z + 1.9, M["door"], "door")
        face(wa0 + 0.4, wa1 - 0.4, 0.0, awning, z + 2.1, z + 2.26, M["roof_rib"], "awning")
        lo, hi = sorted((w + side * 0.05, w + side * awning))
        sc.cap(wa0 + 0.4, wa1 - 0.4, lo, hi, z + 2.26, 0.05, 0.8)       # 庇の雪
        for a in (wa0 + 0.12, wa1 - 0.12):              # 縦どい
            face(a - 0.12, a + 0.12, 0.0, 0.2, z + 0.25, z0 - 0.3, M["steel_lt"], "downpipe")
    cm, wide = (wc0 + wc1) / 2, wc1 - wc0 > 3.0
    dc = cm - 0.8 if wide else cm
    sc.B(wa1, wa1 + 0.1, dc - 0.6, dc + 0.6, z + 0.02, z + 2.0, M["door_frame"], name="side_frame")
    sc.B(wa1 + 0.1, wa1 + 0.14, dc - 0.42, dc + 0.42, z + 0.04, z + 1.82, M["door"], name="side_door")
    if wide:
        sc.B(wa1, wa1 + 0.08, cm + 0.35, cm + 1.45, z + 0.9, z + 2.0, M["door_frame"], name="window_frame")
        sc.B(wa1 + 0.08, wa1 + 0.11, cm + 0.52, cm + 1.28, z + 1.07, z + 1.83, light_mat(M["screen"], "window"), name="window")   # 倉庫の事務所の窓


def pallet_load(sc, a0, a1, c0, c1, z, h, kind):
    """パレットに載せた荷（床から h まで）。kind は "crate"（縁と桟のある木箱）・"tarp"（覆いを掛けた荷）。"""
    M = sc.M
    sc.B(a0, a1, c0, c1, z + 0.06, z + 0.18, M["crate_dk"], name="pallet")
    for a in (a0 + 0.12, a1 - 0.12):
        sc.B(a - 0.1, a + 0.1, c0 + 0.03, c1 - 0.03, z, z + 0.06, M["dark"], name="skid")
    a0, a1, c0, c1 = a0 + 0.08, a1 - 0.08, c0 + 0.08, c1 - 0.08
    if kind == "tarp":
        sc.B(a0, a1, c0, c1, z + 0.18, z + h, M["tarp"], bevel=0.12, name="tarp")
        sc.cap(a0, a1, c0, c1, z + h, 0.12)
        return
    sc.B(a0 + 0.04, a1 - 0.04, c0 + 0.04, c1 - 0.04, z + 0.18, z + h - 0.03, M["crate"], name="crate")
    sc.B(a0, a1, c0, c1, z + 0.18, z + 0.32, M["crate_dk"], name="crate_foot")
    for e0, e1 in ((c0, c0 + 0.16), (c1 - 0.16, c1)):   # ふたの桟
        sc.B(a0, a1, e0, e1, z + h - 0.16, z + h, M["crate_dk"], name="crate_batten")
    sc.cap(a0, a1, c0, c1, z + h, 0.10)


def loads(sc, a0, a1, c0, c1, z, h, rows):
    """荷の置き場（a0〜a1・c0〜c1・高さ h まで）に、パレットの荷を 3 つずつ rows 列に並べる。"""
    w, d, gap = (a1 - a0 - 0.5) / 3, (c1 - c0 - 0.3 * (rows - 1)) / rows, 0.25
    plan = ((("crate", 0.75), ("crate", 1.0), ("tarp", 0.8)), (("tarp", 0.95), ("crate", 0.7), ("crate", 0.9)))
    for r in range(rows):
        for k in range(3):
            kind, q = plan[r][k]
            e0, f0 = a0 + k * (w + gap), c0 + r * (d + 0.3)
            pallet_load(sc, e0, e0 + w, f0, f0 + d, z, h * q, kind)
