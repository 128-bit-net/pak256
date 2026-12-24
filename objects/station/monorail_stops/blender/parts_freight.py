"""地上のモノレールの貨物の駅（#1114）の部品: 置き場の舗装・門形のクレーン・コンテナ・事務所の小屋・荷を待つ車。MIT License。bpy の中だけで読み込む。

場面は線路の駅の RailScene（parts_rail.py）で、a = 桁に沿う向き、c = 桁に直交する向き（置き場の側が正。奥の向きは c の符号を替えて置く）。寸法は ../layout.py。
線路の駅と違い、奥の向きにも前の絵がある（クレーンの桁の側の脚と主げたが、列車より手前に来る）。
- 後ろの絵: 舗装・クレーンのレール・奥の脚。奥の向きでは、置き場の物も全部。
- 前の絵: 手前の脚・主げた・巻き上げの台車・運転室。手前の向きでは、置き場の物も全部。
コンテナは貨車の荷と同じ部品（objects/vehicle/monorail/container_wagon/blender/parts_cargo.py）で、大きさも同じ。
"""
import os
import sys

import vehicles as V
from common import light_mat, mat, pivot
from vehicle_parts import hull

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
sys.path.append(os.path.join(HERE, "..", "..", "..", "vehicle", "monorail", "container_wagon", "blender"))
import parts_cargo as C  # noqa: E402
import parts_monorail as P  # noqa: E402

R, D, SN = P.R, P.D, P.R.SN
T = D.T
LAP = 0.12                               # 舗装とレールを、南・東の隣の升へかぶせる長さ（升の境に草が点線で出ない）
BOX_H = C.BOX_H * V.RAIL_HEIGHT_SCALE    # 描くコンテナの高さ 3.1m
BOX_W = C.BOX_HW * V.RAIL_WIDTH_SCALE    # 半幅 1.71m
ROOF_BAND = 0.45                         # 小屋の屋根の縁の帯の、上から見た幅（バス停と同じ）
FLOOR = 0.03                             # 舗装の上面（レールの土台は 0.07）
PC, PC2 = (tuple((s, sub) for s in (R.STEP_TOP, R.STEP_SW, R.STEP_SE)) for sub in (False, True))


class YardScene(R.RailScene):
    """貨物の駅の 1 つの変種。b0〜b7・f0〜f7 の番号は layout.FREIGHT_COLUMNS、icon は道具の絵の元（手前の向き・南北・クレーンあり）。"""

    def __init__(self, variant):
        name, snow = SN.split(variant)
        if name == "icon":
            self.crane = True
            super().__init__(name)
        else:
            side, axis, self.crane = D.FREIGHT_COLUMNS[int(name[1:])]
            i = (8 if side == "far" else 0) + ("NS", "EW").index(axis)
            super().__init__(f"{name[0]}{i}{SN.SUFFIX if snow else ''}")
            self.whole = False
        M = self.M
        self.cargo = C.materials()
        M.update(
            pave=mat("mf_pave", (0.400, 0.388, 0.345), rough=0.95, spec=0.15, noise=(0.9, 0.05)),
            lane=mat("mf_lane", (0.200, 0.200, 0.190), rough=0.95, spec=0.15, noise=(0.9, 0.05)),       # 荷の車の通る帯（舗装より暗い）
            seam2=mat("mf_seam", (0.255, 0.248, 0.220), rough=0.95),
            line=mat("mf_line", (0.70, 0.70, 0.67), rough=0.85),
            slot=mat("mf_slot", (0.66, 0.45, 0.05), rough=0.8),
            footing=mat("mf_footing", (0.27, 0.265, 0.245), rough=0.95, spec=0.1),
            rail=mat("mf_rail", (0.085, 0.084, 0.082), rough=0.6, metal=0.3),
            crane=mat("mf_crane", (0.54, 0.55, 0.545), rough=0.55, noise=(1.0, 0.03)),
            crane_top=mat("mf_crane_top", (0.40, 0.41, 0.41), rough=0.65),
            iron=mat("mf_iron", (0.085, 0.088, 0.094), rough=0.6),
            rope=mat("mf_rope", (0.050, 0.052, 0.056), rough=0.6),
            yellow=mat("mf_yellow", (0.62, 0.42, 0.05), rough=0.6),
            yellow_dk=mat("mf_yellow_dk", (0.40, 0.26, 0.03), rough=0.6),
            tyre=mat("mf_tyre", (0.030, 0.030, 0.032), rough=0.9),
            wall=mat("mf_wall", (0.56, 0.545, 0.485), rough=0.8, spec=0.2, noise=(1.0, 0.03)),
            glass_lit=light_mat(mat("mf_glass", (0.13, 0.18, 0.23), rough=0.12, spec=0.5), "window"),
            pane=mat("mf_pane", (0.05, 0.08, 0.115), rough=0.12, spec=0.4),
            work=light_mat(mat("mf_work", (0.10, 0.10, 0.105), rough=0.6), "worklamp"),
        )

    def yard_side(self):
        """この後に置く物を、置き場の側の層に入れる（手前の向き = 前の絵、奥の向き = 後ろの絵）。"""
        self.back() if self.far else self.front()

    def beam_side(self):
        """桁の向こう側の層（手前の向き = 後ろの絵、奥の向き = 前の絵）。"""
        self.front() if self.far else self.back()

    def hull(self, name, pts, m):
        """(a, c, z) の点の凸包。"""
        return hull(name, [(*self.spot(a, c), z) for a, c, z in pts], self.M[m], self.P)

    def container(self, a, c, z, paint, length=C.BOX_L, door=1, snow=True):
        """貨車の荷と同じコンテナ（長い向きが桁に沿う）。a・c は中心、z は底。上の面の高さを返す。"""
        self._flush()
        Q = pivot("container", (*self.spot(a, c), z), (0, 1) if self.axis == "NS" else (1, 0))
        Q.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
        C.container(Q, self.cargo, 0.0, length, 0.0, paint, door)
        if not self.whole and self._side != self.layer:
            for o in Q.children:
                o.visible_camera = False
        if snow:
            self.cap(a - length / 2, a + length / 2, c - BOX_W, c + BOX_W, z + BOX_H, 0.06, 1.2)
        return z + BOX_H


CUT = (0.05, 0.05)                       # 抜く形を桁より内へ寄せる幅と高さ（m）。桁の縁の画素とぴったり合う値（0 だと草が点線で残り、0.1 だと舗装が桁に 1px 掛かる）


def beam_cut(s):
    """桁の形を後ろの絵から抜く（道の絵は後ろの絵の前に描かれるので、抜かないと奥の舗装が桁の上に出る。高架の旅客の駅と同じ手）。"""
    o = s.B(-T - 0.5, T + 0.5, -D.BEAM_W / 2 + CUT[0], D.BEAM_W / 2 - CUT[0], -0.1, D.BEAM_TOP - CUT[1], s.M["iron"], name="beam_cut")
    o.is_holdout = True
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False


def ground(s):
    """置き場の舗装。桁の側から、荷の車の帯（暗い舗装と白線）・コンテナの列・クレーンのレール。模様は升をまたいで続く。"""
    M, end = s.M, T + LAP              # 重なる物は、端の面が同じ平面に来ないように 1cm ずつ長くする
    k0, k1 = D.YARD_C
    l0, l1 = D.TRUCK_LANE
    if s.snow:       # 除雪の残り: 桁の側の縁と、外の縁に薄い雪
        s.swept(("pave",), ((k0, 0.9), (k0 + 0.5, 0.2), (k0 + 0.8, 0.0), (11.0, 0.0), (11.4, 0.5), (k1, 1.0)))
    s.B(-T, end, k0, k1, 0.0, FLOOR, M["pave"], name="pave")
    s.B(-T, end + 0.01, l0, l1, 0.0, FLOOR + 0.008, M["lane"], name="lane")
    for c in (l0 - 0.13, l1 - 0.13):
        s.B(-T, end + 0.02, c, c + 0.26, 0.0, FLOOR + 0.020, M["line"], name="laneline")
    for a in (-T / 3, T / 3):                                          # 舗装の目地（8.8m ごと。隣の升とも同じ間隔）
        s.B(a - 0.09, a + 0.09, l1 + 0.13, CRANE_IN, 0.0, FLOOR + 0.010, M["seam2"], name="joint")
    for c in D.CRANE_LEG_C:                                            # クレーンのレールと土台
        s.B(-T, end + 0.03, c - 0.60, c + 0.60, 0.0, 0.07, M["footing"], name="footing")
        s.B(-T, end + 0.04, c - 0.17, c + 0.17, 0.05, 0.20, M["rail"], name="rail")
    if s.snow:
        ends, far = (False, False, True, True), D.CRANE_LEG_C[0]
        for c0, c1, th in ((far - 1.35, far - 0.62, 0.24), (12.62, T - 0.02, 0.30), (k0 - 0.15, l0 - 0.30, 0.20)):
            s.pile(-T, end + 0.05, c0, c1, 0.0, th, ends, edge=0.22, sway=0.22, step=0.15, name="snowbank")


CRANE_IN = D.CRANE_LEG_C[1] - 0.60       # 置き場の側のレールの土台の内


def slot(s, a, c, half):
    """コンテナの置き場の四隅の印（黄の L）。"""
    for sa in (-1, 1):
        for sc in (-1, 1):
            a1, c1 = a + sa * half, c + sc * (BOX_W + 0.12)
            e0, e1 = sorted((a1, a1 - sa * 1.5))
            g0, g1 = sorted((c1, c1 - sc * 0.26))
            s.B(e0, e1, g0, g1, 0.0, FLOOR + 0.030, s.M["slot"], name="slot")
            e0, e1 = sorted((a1, a1 - sa * 0.26))
            g0, g1 = sorted((c1 - sc * 0.26, c1 - sc * 1.0))
            s.B(e0, e1, g0, g1, 0.0, FLOOR + 0.030, s.M["slot"], name="slot")


# ---- 門形のクレーン ----
def leg_frame(s, c, house=False):
    """片側の脚: レールの上の台車 2 つ、下の梁（側面が会社の色1）、傾いた脚 2 本、上のつなぎ。house は、下の梁に載る電気の箱。"""
    M, a0 = s.M, D.CRANE_A
    s.pc(a0 - 4.35, a0 + 4.35, c - 0.40, c + 0.40, 0.78, 1.42, M["crane"], None, *PC[1:], name="sill")
    s.B(a0 - 4.40, a0 + 4.40, c - 0.44, c + 0.44, 1.40, 1.52, M["crane_top"], name="silltop")
    for q in (-1, 1):
        a = a0 + q * 3.55
        s.B(a - 1.0, a + 1.0, c - 0.36, c + 0.36, 0.42, 0.82, M["iron"], name="truck")
        for da in (-0.55, 0.55):
            s.rod(a + da, c, 0.52, 0.34, 0.70, "c", M["iron"], verts=16, name="wheel")
        e0, e1 = sorted((a0 + q * 4.35, a0 + q * 4.72))
        s.B(e0, e1, c - 0.30, c + 0.30, 0.86, 1.34, M["yellow"], name="buffer")
        lo, hi, w = a0 + q * 3.15, a0 + q * 1.75, 0.38
        s.hull("leg", [(a_ + e, c + g, z) for a_, z in ((lo, 1.50), (hi, D.GIRDER_Z[0] + 0.05)) for e in (-w, w) for g in (-0.34, 0.34)], "crane")
    s.B(a0 - 2.30, a0 + 2.30, c - 0.24, c + 0.24, 4.70, 5.18, M["crane"], name="brace")
    if house:
        s.B(a0 - 1.15, a0 + 1.15, c - 0.36, c + 0.36, 1.50, 2.95, M["crane_top"], bevel=0.04, name="ehouse")
        g0, g1 = (c - 0.375, c - 0.30) if s.far else (c + 0.30, c + 0.375)      # 画面の手前の面
        for da in (-0.55, 0.55):
            s.B(a0 + da - 0.40, a0 + da + 0.40, g0, g1, 1.72, 2.66, M["crane"], name="ehousedoor")
        s.cap(a0 - 1.15, a0 + 1.15, c - 0.36, c + 0.36, 2.95)
    for q in (-1, 1):                                                  # 下の梁の雪
        e0, e1 = sorted((a0 + q * 3.55, a0 + q * 4.36))
        s.cap(e0, e1, c - 0.42, c + 0.42, 1.52, k=0.8)


def girders(s):
    """2 本の主げた（側面が会社の色1）・端のつなぎ・下の作業灯 4 つ。"""
    M, a0 = s.M, D.CRANE_A
    z0, z1 = D.GIRDER_Z
    c0, c1 = D.CRANE_LEG_C[0] - 0.82, D.CRANE_LEG_C[1] + 0.82
    for q in (-1, 1):
        a = a0 + q * 1.75
        s.pc(a - 0.36, a + 0.36, c0, c1, z0, z1, M["crane"], None, *PC[1:], name="girder")
        s.B(a - 0.41, a + 0.41, c0 - 0.03, c1 + 0.03, z1 - 0.03, z1 + 0.12, M["crane_top"], name="flange")
        s.B(a - 0.41, a + 0.41, c0 - 0.03, c1 + 0.03, z0 - 0.03, z0 + 0.13, M["crane"], name="flangelow")
        for c in (0.9, 7.3):                                           # 桁の上と、荷の車の帯の上を照らす
            s.B(a - 0.28, a + 0.30, c - 0.44, c + 0.44, z0 - 0.27, z0 - 0.02, M["iron"], name="lampcase")
            s.B(a + 0.26, a + 0.33, c - 0.36, c + 0.36, z0 - 0.24, z0 - 0.05, M["work"], name="lamp")
        s.cap(a - 0.41, a + 0.41, c0, c1, z1 + 0.12)
    for c in (c0 + 0.34, c1 - 0.34):
        s.B(a0 - 1.42, a0 + 1.42, c - 0.30, c + 0.30, z0 + 0.14, z1 - 0.08, M["crane"], name="endtie")


def trolley(s, c):
    """主げたの上を走る巻き上げの台車（機械の箱と、綱を巻く筒）。上端は DECK_UNDER より低い。"""
    M, a0 = s.M, D.CRANE_A
    s.B(a0 - 2.15, a0 + 2.15, c - 1.15, c + 1.15, 8.55, 8.70, M["iron"], name="trolley")
    s.B(a0 - 1.95, a0 - 0.10, c - 0.80, c + 0.80, 8.68, 9.02, M["crane"], bevel=0.05, name="winch")
    s.rod(a0 + 1.0, c, 8.80, 0.26, 1.6, "c", M["yellow_dk"], verts=16, name="drum")
    s.cap(a0 - 1.95, a0 - 0.10, c - 0.80, c + 0.80, 9.00, 0.06, 0.8)


def cab(s, c):
    """主げたの南（東）の側に下がる運転室。窓は夜に灯り、下の帯が会社の色2。"""
    M = s.M
    a = D.CRANE_A + 3.05
    s.B(a - 0.95, a + 0.55, c - 0.30, c + 0.30, 7.62, 8.00, M["iron"], name="cabarm")
    s.B(a - 0.84, a + 0.84, c - 0.88, c + 0.88, 5.98, 7.60, M["white"], name="cab")
    s.B(a + 0.80, a + 0.856, c - 0.70, c + 0.70, 6.58, 7.40, M["glass_lit"], name="cabwin")
    q0, q1 = (c - 0.896, c - 0.84) if s.far else (c + 0.84, c + 0.896)
    s.B(a - 0.66, a + 0.66, q0, q1, 6.58, 7.40, M["glass_lit"], name="cabside")
    s.pc(a - 0.87, a + 0.87, c - 0.91, c + 0.91, 6.05, 6.42, M["white"], None, *PC2[1:], name="cabband")
    s.B(a - 0.94, a + 0.94, c - 0.98, c + 0.98, 7.56, 7.72, M["crane_top"], name="cabroof")


def hoist(s, c, paint):
    """つり具（黄の枠）と 4 本の綱、つったコンテナ。"""
    M, a0 = s.M, D.CRANE_A
    top = s.container(a0, c, D.LIFT_Z, paint, snow=False)             # 列車から上げたばかりなので雪は無い
    s.B(a0 - 5.75, a0 + 5.75, c - 0.32, c + 0.32, top + 0.14, top + 0.50, M["yellow"], name="spreader")
    for q in (-1, 1):
        s.B(a0 + q * 5.80 - 0.26, a0 + q * 5.80 + 0.26, c - 1.60, c + 1.60, top + 0.03, top + 0.46, M["yellow"], name="spreadend")
    s.B(a0 - 1.55, a0 + 1.55, c - 0.66, c + 0.66, top + 0.44, top + 0.86, M["yellow_dk"], name="head")
    for da in (-1.25, 1.25):
        for dc in (-0.50, 0.50):
            s.B(a0 + da - 0.09, a0 + da + 0.09, c + dc - 0.09, c + dc + 0.09, top + 0.80, 8.60, M["rope"], name="rope")


# ---- 置き場だけの升の物 ----
def office(s, a0, a1, c0, c1):
    """置き場の事務所の小屋: 明るい壁、屋根の縁の帯が会社の色1、夜に灯る窓。戸と窓は、画面の手前を向く 2 面。"""
    M, z = s.M, FLOOR
    h = 2.95
    s.B(a0 + 0.3, a1 - 0.3, c0 + 0.3, c1 - 0.3, 0.0, h, M["wall"], name="wall")
    s.B(a0 + 0.24, a1 - 0.24, c0 + 0.24, c1 - 0.24, 0.0, z + 0.28, M["footing"], name="plinth")
    s.B(a0 + 0.3, a1 - 0.3, c0 + 0.3, c1 - 0.3, h, h + 0.33, M["roof"], name="roof")
    for e0, e1, g0, g1 in ((a0, a1, c0, c0 + ROOF_BAND), (a0, a1, c1 - ROOF_BAND, c1), (a0, a0 + ROOF_BAND, c0 + ROOF_BAND, c1 - ROOF_BAND), (a1 - ROOF_BAND, a1, c0 + ROOF_BAND, c1 - ROOF_BAND)):
        s.pc(e0, e1, g0, g1, h - 0.10, h + 0.36, M["roof"], *PC, name="fascia")
    s.B(a0 + 0.9, a0 + 2.0, (c0 + c1) / 2 - 0.5, (c0 + c1) / 2 + 0.5, h + 0.30, h + 0.86, M["steel_lt"], bevel=0.04, name="cooler")    # 屋根の空調
    s.pile(a0 + ROOF_BAND, a1 - ROOF_BAND, c0 + ROOF_BAND, c1 - ROOF_BAND, h + 0.33, 0.20, edge=0.25, sway=0.06, step=0.15, name="snowroof")
    s.cap(a0 + 0.9, a0 + 2.0, (c0 + c1) / 2 - 0.5, (c0 + c1) / 2 + 0.5, h + 0.86)

    def end(name, e0, e1, z0, z1, d0, d1, m):                          # a の大きい側の端の面
        s.B(a1 - 0.3 + d0, a1 - 0.3 + d1, e0, e1, z0, z1, M[m], name=name)

    def long(name, e0, e1, z0, z1, d0, d1, m):                         # 桁に沿う、画面の手前の面
        lo, hi = (c0 + 0.3 - d1, c0 + 0.3 - d0) if s.far else (c1 - 0.3 + d0, c1 - 0.3 + d1)
        s.B(e0, e1, lo, hi, z0, z1, M[m], name=name)
    mid = (c0 + c1) / 2
    end("window_frame", mid - 0.95, mid + 0.95, 1.02, 2.32, -0.05, 0.05, "door_frame")
    end("window", mid - 0.78, mid + 0.78, 1.18, 2.16, -0.02, 0.08, "glass_lit")
    long("door_frame", a0 + 0.65, a0 + 1.95, z, 2.36, -0.05, 0.05, "door_frame")
    long("door", a0 + 0.82, a0 + 1.78, z + 0.02, 2.20, -0.02, 0.08, "door")
    long("window_frame", a0 + 2.35, a1 - 0.65, 1.02, 2.32, -0.05, 0.05, "door_frame")
    long("window", a0 + 2.52, a1 - 0.82, 1.18, 2.16, -0.02, 0.08, "glass_lit")


def tractor(s, a, c):
    """荷を待つ車: 前が a の大きい側の、黄の運転台の低い引き車と、空のコンテナの台車。a は台車の前の端。"""
    M = s.M
    n = 11.4
    for dc in (-0.62, 0.62):                                           # 台車の 2 本の梁と横の梁
        s.B(a - n, a, c + dc - 0.20, c + dc + 0.20, 1.02, 1.36, M["iron"], name="chassis")
    for q in (0.4, 0.37 * n, 0.70 * n, n - 0.4):
        s.B(a - q - 0.22, a - q + 0.22, c - 1.42, c + 1.42, 1.12, 1.44, M["yellow_dk"], name="bolster")
        s.cap(a - q - 0.22, a - q + 0.22, c - 1.42, c + 1.42, 1.44, k=0.6)
    for q in (n - 1.2, n - 2.6):
        for dc in (-1.05, 1.05):
            s.rod(a - q, c + dc, 0.56, 0.53, 0.62, "c", M["tyre"], verts=18, name="tyre")
    s.B(a - 1.3, a + 3.4, c - 0.95, c + 0.95, 0.60, 1.00, M["iron"], name="tug")
    s.B(a + 1.0, a + 3.5, c - 1.36, c + 1.36, 0.62, 1.58, M["yellow"], name="tugbody")
    s.B(a + 1.12, a + 2.75, c - 1.24, c + 1.24, 1.55, 2.86, M["pane"], name="tugglass")
    for e0, e1 in ((a + 1.06, a + 1.30), (a + 2.58, a + 2.81)):
        for g0, g1 in ((c - 1.30, c - 1.06), (c + 1.06, c + 1.30)):
            s.B(e0, e1, g0, g1, 1.55, 2.88, M["yellow"], name="tugpost")
    s.B(a + 0.98, a + 2.89, c - 1.36, c + 1.36, 2.86, 3.06, M["white"], name="tugroof")
    s.cap(a + 0.98, a + 2.89, c - 1.36, c + 1.36, 3.06)
    for e in (a - 0.5, a + 2.6):
        for dc in (-1.05, 1.05):
            s.rod(e, c + dc, 0.56, 0.53, 0.64, "c", M["tyre"], verts=18, name="tyre")
