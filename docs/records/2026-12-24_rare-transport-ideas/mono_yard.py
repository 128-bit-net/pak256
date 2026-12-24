"""モノレールの貨物の駅（コンテナを上げ下ろしする門形の設備）の案（#1075）の Blender モデル。MIT License。tools/blender/run.py が読む。

- 桁は南北。near = 荷の置き場が手前（東）、far = 奥（西）。旅客の駅の「手前の向き・奥の向き」と同じ分け方。
- b = 後ろの絵（車両の下に描く）、f = 前の絵（車両の上に描く）。相手の層はカメラからだけ隠し、影は残す。_snow は雪。
- 門形のクレーンは桁と置き場をまたぐ。一番高い所は 9.15m（線路と道路の高架の床の下面 9.18m より低くする車庫の決まりにそろえた）。
  積んだコンテナの車両（上端 6.0m）の上に、梁の下面 7.55m まで 1.5m の余り。
- 会社の色1: 梁の側面・走る台車の横の板。色2: 運転室の帯。コンテナは荷物の色（決まった色）。
- 夜に光る所: 運転室の窓・梁の下の作業灯 4 つ。
座標: a = 桁に沿う向き（南が +）、c = 桁に直交する向き（置き場の側が +）、z = 道の高さから。コンテナの大きさは貨車の荷と同じ（mono_cargo.container）。
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "..")
sys.path[:0] = [HERE, os.path.join(ROOT, "objects", "airport", "blender")]
from common import box, light_mat, mat, pivot  # noqa: E402
import mono_cargo as MC  # noqa: E402
import parts_airport as Q  # noqa: E402
import vehicles as V  # noqa: E402
from vehicle_parts import hull  # noqa: E402

CELL, ORIGIN_Y = 256, 192
VARIANTS = tuple(f"{s}_{k}{w}" for s in ("near", "far") for k in "bf" for w in ("", "_snow"))
T = Q.T
BEAM_W, BEAM_TOP = 2.24, 1.85
LEG_C = (-3.75, 12.15)                   # 脚の中心（桁の向こう側・置き場の外側）。車両の半幅 2.1
CRANE_A = 5.2                            # クレーンの中心（沿う向き）
GIRDER_Z = (7.55, 8.45)
LANE_IN, LANE_OUT = 5.55, 9.35           # 置き場の 2 列の中心
PAINTS = {"rust": None, "teal": ((0.030, 0.155, 0.150), (0.016, 0.088, 0.086), (0.022, 0.115, 0.112), (0.050, 0.205, 0.198)),
          "sand": ((0.52, 0.40, 0.20), (0.33, 0.25, 0.125), (0.42, 0.32, 0.16), (0.60, 0.48, 0.27))}


class Yard:
    def __init__(self, variant):
        side, layer, *snow = variant.split("_")
        self.far, self.layer = side == "far", layer
        self.s = -1 if self.far else 1
        self.sc = Q.Site(f"{layer}0{'w' if snow else ''}", Q.PLACE_OPEN, (0.045, 0.115, 0.26))
        self.snow = bool(snow)
        self.M = self.sc.M
        self.now = "b"

    def side(self, name):
        self.sc.side(name)
        self.now = name

    def cc(self, c0, c1):
        return sorted((self.s * c0, self.s * c1))

    def B(self, a0, a1, c0, c1, z0, z1, m, **k):
        x0, x1 = self.cc(c0, c1)
        return self.sc.B(x0, x1, a0, a1, z0, z1, m, **k)

    def pc(self, a0, a1, c0, c1, z0, z1, **k):
        x0, x1 = self.cc(c0, c1)
        return self.sc.pc(x0, x1, a0, a1, z0, z1, **k)

    def rect(self, a0, a1, c0, c1, z, m):
        x0, x1 = self.cc(c0, c1)
        return Q.rect(self.sc, x0, x1, a0, a1, z, m)

    def cap(self, a0, a1, c0, c1, z, t=0.18):
        x0, x1 = self.cc(c0, c1)
        self.sc.cap(x0, x1, a0, a1, z, t)

    def hull(self, name, pts, m):
        return hull(name, [(self.s * c, a, z) for a, c, z in pts], self.M[m], self.sc.P)

    def container(self, a, c, z, paint):
        """貨車の荷と同じ大きさのコンテナ（長い向きが桁に沿う）。a は中心。"""
        P = pivot(f"cont{a}{c}{z}", (self.s * c, a, z), (0, 1))
        P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
        m = dict(self.box_m)
        if PAINTS[paint]:
            for key, rgb in zip(("box", "rib", "edge", "top"), PAINTS[paint]):
                m[key] = mat(f"my_{paint}_{key}", rgb, rough=0.62, noise=(1.0, 0.05))
        MC.container(P, m, 0.0, MC.BOX_L, z=0.0)
        if self.now != self.layer:
            for o in P.children:
                o.visible_camera = False
        h, w, half = MC.BOX_H * V.RAIL_HEIGHT_SCALE, MC.BOX_HW * V.RAIL_WIDTH_SCALE, MC.BOX_L / 2
        self.cap(a - half + 0.05, a + half - 0.05, c - w + 0.05, c + w - 0.05, z + h, 0.22)
        return z + h


def ground(y):
    """置き場の舗装・列の線・クレーンのレール。"""
    M = y.M
    y.rect(-T, T, 2.95, T, 0.0, "pave")
    for a in (-T / 3, T / 3):
        y.rect(a - 0.1, a + 0.1, 2.95, T, 0.008, "pavejoint")
    y.rect(-T, T, 7.35, 7.55, 0.014, "pavejoint")
    M["slot"] = mat("my_slot", (0.72, 0.72, 0.70), rough=0.85)
    for c in (LANE_IN - 1.95, LANE_IN + 1.72):                        # 積み下ろしの列（車の入る所）の白線
        y.rect(-T, T, c, c + 0.26, 0.022, "slot")
    for a in (-0.35, 0.10):
        y.rect(a, a + 0.25, LANE_OUT - 1.75, LANE_OUT + 1.75, 0.022, "yellow")
    M["footing"] = mat("my_footing", (0.27, 0.265, 0.245), rough=0.95, spec=0.1)
    M["rail"] = mat("my_rail", (0.10, 0.098, 0.095), rough=0.6, metal=0.3)
    for c in LEG_C:                                                   # レールの土台とレール
        y.B(-T, T, c - 0.62, c + 0.62, -0.05, 0.07, "footing", name="footing")
        y.B(-T, T, c - 0.16, c + 0.16, 0.07, 0.20, "rail", name="rail")
    if y.snow:
        x0, x1 = y.cc(LEG_C[1] + 0.45, T - 0.02)
        Q.snow_sheet(y.sc, "bank", x1 - x0, 2 * T, lambda u, v, h: (x0 + u, -T + v, 0.05 + h), 0.36, edge=0.35, wave=0.25, dip=0.1, step=0.2)
        for c0, c1 in ((LEG_C[0] - 1.3, LEG_C[0] - 0.55), (3.0, 3.75)):
            q0, q1 = y.cc(c0, c1)
            Q.snow_sheet(y.sc, "bank", q1 - q0, 2 * T, lambda u, v, h, q0=q0: (q0 + u, -T + v, 0.04 + h), 0.22, edge=0.3, wave=0.3, dip=0.1, step=0.2)


def leg_frame(y, c):
    """片側の脚: 下の走る梁と車輪の箱、2 本の傾いた脚、上のつなぎ。"""
    a0 = CRANE_A
    y.B(a0 - 4.5, a0 + 4.5, c - 0.42, c + 0.42, 0.75, 1.35, "crane", name="sillbeam")
    y.pc(a0 - 3.2, a0 + 3.2, c - 0.45, c + 0.45, 0.86, 1.24, faces=("+x", "+y"), base="crane", name="sillpc")
    for s in (-1, 1):
        y.B(a0 + s * 3.7 - 0.85, a0 + s * 3.7 + 0.85, c - 0.5, c + 0.5, 0.22, 0.78, "bogie", name="truck")
        y.B(a0 + s * 4.62 - 0.14, a0 + s * 4.62 + 0.14, c - 0.34, c + 0.34, 0.8, 1.3, "gsey", name="buffer")
        lo, hi, w = a0 + s * 3.1, a0 + s * 1.75, 0.36
        pts = [(a, c + e, z) for a_, z in ((lo, 1.3), (hi, GIRDER_Z[0] + 0.05)) for a in (a_ - w, a_ + w) for e in (-0.34, 0.34)]
        y.hull("leg", pts, "crane")
    y.B(a0 - 2.35, a0 + 2.35, c - 0.26, c + 0.26, 4.6, 5.05, "crane", name="brace")
    if y.snow:
        y.cap(a0 - 4.45, a0 + 4.45, c - 0.40, c + 0.40, 1.35, 0.12)


def girders(y):
    """2 本の主げた（側面が会社の色）と端のつなぎ、下の作業灯。"""
    a0 = CRANE_A
    c0, c1 = LEG_C[0] - 0.85, LEG_C[1] + 0.85
    y.M["work"] = light_mat(mat("my_work", (0.10, 0.10, 0.105), rough=0.6), "worklamp")
    for s in (-1, 1):
        a = a0 + s * 1.75
        y.pc(a - 0.36, a + 0.36, c0, c1, *GIRDER_Z, faces=("+x", "+y"), base="crane", name="girder")
        y.B(a - 0.40, a + 0.40, c0 - 0.02, c1 + 0.02, GIRDER_Z[1] - 0.04, GIRDER_Z[1] + 0.10, "crane_top", name="flange")
        y.B(a - 0.41, a + 0.41, c0 - 0.02, c1 + 0.02, GIRDER_Z[0] - 0.02, GIRDER_Z[0] + 0.12, "crane", name="flangelow")
        for c in (1.2, LANE_IN + 0.4):
            y.B(a - 0.30, a + 0.30, c - 0.42, c + 0.42, GIRDER_Z[0] - 0.24, GIRDER_Z[0] + 0.0, "bogie", name="lampcase")
            y.B(a + 0.28, a + 0.33, c - 0.34, c + 0.34, GIRDER_Z[0] - 0.22, GIRDER_Z[0] - 0.02, "work", name="lamp")
        y.cap(a - 0.38, a + 0.38, c0, c1, GIRDER_Z[1] + 0.10, 0.14)
    for c in (c0 + 0.35, c1 - 0.35):
        y.B(a0 - 1.45, a0 + 1.45, c - 0.3, c + 0.3, GIRDER_Z[0] + 0.12, GIRDER_Z[1] - 0.1, "crane", name="endtie")


def trolley(y, c):
    """梁の上を走る巻き上げの台車と、梁の下の運転室。"""
    a0 = CRANE_A
    y.B(a0 - 2.2, a0 + 2.2, c - 1.15, c + 1.15, 8.54, 8.72, "bogie", name="trolley")
    y.B(a0 - 1.25, a0 + 0.75, c - 0.80, c + 0.80, 8.70, 9.12, "coping", bevel=0.05, name="winch")
    y.sc.C(y.s * c, a0 + 1.4, 8.86, 0.27, 1.5, "x", "bogie", name="drum")
    y.cap(a0 - 1.2, a0 + 0.7, c - 0.76, c + 0.76, 9.00, 0.13)


def cab(y, c):
    a0 = CRANE_A
    a = a0 + 2.95
    y.M["cabglass"] = light_mat(y.M["glass_hi"], "window")
    y.B(a - 0.80, a + 0.80, c - 0.85, c + 0.85, 5.95, 7.62, "white", bevel=0.05, name="cab")
    y.B(a - 0.66, a + 0.815, c - 0.70, c + 0.70, 6.52, 7.34, "cabglass", name="cabwin")
    q0, q1 = (c + 0.80, c + 0.865) if y.s > 0 else (c - 0.865, c - 0.80)
    y.B(a - 0.62, a + 0.62, q0, q1, 6.52, 7.34, "cabglass", name="cabside")
    y.pc(a - 0.82, a + 0.82, c - 0.87, c + 0.87, 6.02, 6.36, sub=True, shift=-1, faces=("+x", "+y"), base="white", name="cabband")
    y.B(a - 0.9, a + 0.9, c - 0.95, c + 0.95, 7.58, 7.74, "coping", name="cabroof")


def hoist(y, c, z):
    """つり具と、つったコンテナ。z はコンテナの底。"""
    a0 = CRANE_A
    top = y.container(a0, c, z, "sand")
    y.B(a0 - 5.9, a0 + 5.9, c - 0.34, c + 0.34, top + 0.10, top + 0.46, "gsey", name="spreader")
    for s in (-1, 1):
        y.B(a0 + s * 5.75 - 0.28, a0 + s * 5.75 + 0.28, c - 1.62, c + 1.62, top + 0.02, top + 0.42, "gsey", name="spreadend")
    y.B(a0 - 1.5, a0 + 1.5, c - 0.62, c + 0.62, top + 0.40, top + 0.78, "bogie", name="head")
    for da in (-1.2, 1.2):
        for dc in (-0.45, 0.45):
            y.B(a0 + da - 0.09, a0 + da + 0.09, c + dc - 0.09, c + dc + 0.09, top + 0.7, 8.6, "bogie", name="rope")


def build(variant):
    y = Yard(variant)
    M = y.M
    y.box_m = MC.materials()
    M["crane"] = mat("my_crane", (0.52, 0.53, 0.53), rough=0.55, noise=(1.0, 0.03))
    M["crane_top"] = mat("my_crane_top", (0.40, 0.41, 0.42), rough=0.65)
    M["bogie"] = mat("my_bogie", (0.085, 0.088, 0.096), rough=0.6)
    y.side("b")
    ground(y)
    if y.layer == "b":                   # 桁より奥の物が桁の上に出ないように、桁の形を透明に抜く（高架の駅と同じ手）
        o = box("beam_cut", -BEAM_W / 2, BEAM_W / 2, -T, T, -0.1, BEAM_TOP, M["bogie"], parent=y.sc.G)
        o.is_holdout = True
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
    near_leg, far_leg = (LEG_C[1], LEG_C[0]) if not y.far else (LEG_C[0], LEG_C[1])
    leg_frame(y, far_leg)
    y.side("b" if y.far else "f")
    y.container(-6.75, LANE_OUT, 0.03, "teal")
    if y.far:
        y.container(-6.75, LANE_OUT, 0.03 + MC.BOX_H * V.RAIL_HEIGHT_SCALE + 0.02, "rust")
    hoist(y, LANE_OUT - 0.1, 3.05)
    y.side("f")
    leg_frame(y, near_leg)
    girders(y)
    trolley(y, LANE_OUT - 0.1)
    cab(y, 4.6)
    y.side("none")
    return y.sc.finish()
