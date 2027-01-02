"""狭軌の気動車 2 形（pak256_narrow_railcar_1980。#1804）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
11.55m の 2 軸ボギー車。前後の端は上へ行くほど引っ込む傾いた顔と大きな前面窓、側面は黒い窓の帯に大きな側窓、屋根に放熱器の箱。
寸法は objects/vehicle/narrow/draw_narrow.py の pak256_narrow_railcar_1980 と同じ値。屋根の部品は tools/blender/roof_parts.py
（放熱器の箱とファンの灰は、標準軌・広軌の 3 形の機関車と同じ FANBOX・SLOT）。
車体は会社の色1（末尾の player_paint）、屋根・裾は灰。連結のすき間は gap.trim_ends。
夜の灯りは、前の端の前照灯・後ろの端の尾灯・客室の側窓。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import math

import gap
from common import PLAYER_UNDER, G, box, cyl, light_mat, mat, pivot, player_paint
from roof_parts import FANBOX, ROOF, SLOT, VENT, disc, hold, roof_marks
from vehicle_parts import hull, mesh, side_y

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（draw_narrow.py の表と同じ）
REAL_LENGTH_M = 11.55
WIDTH_M = 2.0
HEIGHT_M = 3.1                 # 放熱器の箱の上面（屋根の板は TOP）
FLOOR_M = 0.6                  # 床の高さ（表の値）
BOGIE_WIDTH_M = 1.5            # 台車の幅（表の値）

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 11.55m（length 7）
HW = WIDTH_M / 2
EAVE, TOP = 2.56, 2.76         # 軒・屋根の上面
BOGIE_C = 2.475 + 0.1 + 0.6    # 台車の中心の、端からの距離
GREY = (0.55, 0.55, 0.53)      # 裾の淡い灰


def mats(seams=(), origin=0.0, soot=()):
    m = {}
    for k in ("body", "body_d"):
        m[k] = mat("nr80_" + k, PLAYER_UNDER, rough=0.45, spec=0.5)
    m["rooftop"] = mat("nr80_rooftop", ROOF, rough=0.7, spec=0.3,
                       base_node=roof_marks(ROOF, seams=seams, soot=soot, origin=origin, seam_k=0.8))
    m["fanbox"] = mat("nr80_fanbox", FANBOX, rough=0.6, spec=0.3)
    m["vent"] = mat("nr80_vent", VENT, rough=0.6, spec=0.3)
    m["slot"] = mat("nr80_slot", SLOT, rough=0.7)
    m["grey"] = mat("nr80_grey", GREY, rough=0.5)
    m["beam"] = mat("nr80_beam", (0.06, 0.06, 0.065), rough=0.6)
    m["glass"] = mat("nr80_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["dark"] = mat("nr80_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["steel"] = mat("nr80_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9)
    m["lamp"] = mat("nr80_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)
    m["bogie"] = mat("nr80_bogie", (0.14, 0.14, 0.145), rough=0.6)
    m["tank"] = mat("nr80_tank", (0.05, 0.05, 0.055), rough=0.6)
    tail = mat("nr80_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)
    return dict(m, lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(tail, "tail"),
                win_lit=light_mat(m["glass"], "window"))


def root(variant):
    h = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    P = pivot("nr80", (h[0] * front, h[1] * front, -V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z), h)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    return P


def wheels(P, m, axles, r, y=0.5, fy=(0.56, 0.68), ext=0.5):
    """側枠 1 枚・軸箱・車輪。axles は 1 組の軸の x（前から）。"""
    t = f"{axles[0]:.2f}"
    for s in (-1, 1):
        ya, yb = side_y(s, fy[0], 0.0, fy[1] - fy[0])
        box(f"sf{t}{s}", min(axles) - ext, max(axles) + ext, ya, yb, r - 0.02, r + 0.24, m["bogie"], bevel=0.04, parent=P)
        for ax in axles:
            ya, yb = side_y(s, fy[1], -0.03, 0.02)
            box(f"ab{ax:.2f}{s}", ax - 0.17, ax + 0.17, ya, yb, r - 0.2, r + 0.16, m["bogie"], bevel=0.03, parent=P)
            cyl(f"wh{ax:.2f}{s}", ax, s * y, r, r, 0.12, "y", m["steel"], verts=24, parent=P)
            cyl(f"whh{ax:.2f}{s}", ax, s * (y + 0.07), r, r * 0.55, 0.03, "y", m["dark"], verts=16, parent=P)


def panel(P, name, s, e, x0, x1, z0, z1, off, m, bevel=0.0):
    """側面 s（外面 e）に貼る板。"""
    ya, yb = side_y(s, e, -0.02, off)
    return box(name, min(x0, x1), max(x0, x1), ya, yb, z0, z1, m, bevel=bevel, parent=P)


def endbox(P, name, x, sgn, y0, y1, z0, z1, off, m, back=-0.02, bevel=0.0):
    """端の面 x（外の向き sgn）に貼る板。"""
    xa, xb = sorted((x + sgn * back, x + sgn * off))
    return box(name, xa, xb, min(y0, y1), max(y0, y1), z0, z1, m, bevel=bevel, parent=P)


class Nose:
    """前後の端の形。face(z) は真ん中（y = 0）の端からの引っ込み、d は角の丸みの奥行き、n は超楕円の指数。"""

    def __init__(self, face, d, n):
        self.face, self.d, self.n = face, d, n

    def x(self, y, z, hw=HW):
        k = min(1.0, abs(y) / hw)
        return -self.face(z) - self.d * (1 - (1 - k ** self.n) ** (1 / self.n))

    def outline(self, z, hw, back=0.0, seg=16):
        pts = []
        for i in range(seg + 1):
            t = math.pi * (i / seg - 0.5)
            y = hw * math.copysign(abs(math.sin(t)) ** (2 / self.n), math.sin(t))
            pts.append((self.x(y, z, hw) - back, y))
        return pts + [(-L - x, y) for x, y in reversed(pts)]


def loft(P, name, nose, levels, m):
    """levels = (z, 幅の半分, 端の引っ込み) の輪を積んだ立体。"""
    rings = [nose.outline(z, hw, back) for z, hw, back in levels]
    n = len(rings[0])
    verts = [G(x, y, lv[0]) for r, lv in zip(rings, levels) for x, y in r]
    faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i)
             for k in range(len(rings) - 1) for i in range(n)]
    faces += [tuple(range(n)), tuple(range((len(rings) - 1) * n, len(rings) * n))]
    return mesh(name, verts, faces, m, P)


def patch(P, name, nose, sgn, y0, y1, z0, z1, off, m, seg=8):
    """端の面（傾き・丸み）に沿う板。"""
    pts = []
    for z in [z0 + (z1 - z0) * k / 4 for k in range(5)]:   # 縦にも丸い面に沿わせる（2 段だと車体が板を突き抜けた）
        for i in range(seg + 1):
            y = y0 + (y1 - y0) * i / seg
            for o in (-0.06, off):
                x = nose.x(y, z) + o
                pts.append((x if sgn > 0 else -L - x, y, z))
    return hull(name, pts, m, P)


def bogies(P, m, r=0.33, y=0.52, fy=(0.6, 0.74)):
    for x in (-BOGIE_C, -L + BOGIE_C):
        wheels(P, m, (x + 0.6, x - 0.6), r, y=y, fy=fy, ext=0.42)


def couplers(P, m, z=0.5):
    for end, sgn in ((-0.1, 1), (-L + 0.1, -1)):
        endbox(P, f"beam{sgn}", end, sgn, -0.3, 0.3, z - 0.1, z + 0.12, 0.0, m["beam"], back=-0.5)
        endbox(P, f"cph{sgn}", end, sgn, -0.17, 0.17, z - 0.08, z + 0.08, 0.09, m["dark"], back=0.02)


def panes(P, m, xs, z0, z1):
    """客室の光る側窓（上の端の約 1px は元のガラス）。"""
    for a, b in xs:
        a, b = hold(L, a, b)
        for s in (-1, 1):
            panel(P, f"pg{a:.2f}{s}", s, HW, a, b, z0, z1, 0.03, m["glass"])
            panel(P, f"pl{a:.2f}{s}", s, HW, a, b, z0, z1 - 0.14, 0.036, m["win_lit"])


def split(x0, x1, n, gapw):
    w = (x1 - x0 - gapw * (n - 1)) / n
    return [(x0 + i * (w + gapw), x0 + i * (w + gapw) + w) for i in range(n)]


def build(variant):
    nose = Nose(lambda z: 0.06 + max(0.0, z - 1.35) * 0.62, 0.16, 3.2)
    P, m = root(variant), mats(seams=(-2.9, -L + 2.9))
    bogies(P, m, y=0.78, fy=(0.84, 0.95))   # 車体の側面の近くに置く（内側だと車体に隠れて浮いて見えた）
    couplers(P, m, 0.6)
    box("tankb", -7.2, -4.5, -0.8, 0.8, 0.25, 0.62, m["tank"], bevel=0.05, parent=P)
    loft(P, "body", nose, ((0.62, HW, 0), (1.35, HW, 0), (EAVE, HW, 0)), m["body"])
    loft(P, "skirt", nose, ((0.6, HW + 0.015, -0.015), (0.9, HW + 0.015, -0.015)), m["grey"])
    loft(P, "roof", nose, ((EAVE - 0.03, HW + 0.015, -0.015), (EAVE + 0.08, HW - 0.02, 0.03), (TOP, HW - 0.22, 0.2)), m["rooftop"])
    z0, z1 = 1.42, 2.42
    for s in (-1, 1):
        panel(P, f"rib{s}", s, HW, -L + 0.95, -0.95, z0, z1, 0.02, m["dark"])
        for k, (a, b) in enumerate(((-2.75, -1.95), (-L + 1.95, -L + 2.75))):   # 客用の戸（両端寄り）
            panel(P, f"dr{k}{s}", s, HW, a, b, 0.68, z1 + 0.02, 0.028, m["body_d"])
            panel(P, f"drg{k}{s}", s, HW, a + 0.16, b - 0.16, z0 + 0.02, z1 - 0.08, 0.04, m["glass"])
        for k, (a, b) in enumerate(((-1.8, -1.05), (-L + 1.05, -L + 1.8))):
            panel(P, f"cs{k}{s}", s, HW, a, b, z0 + 0.06, z1 - 0.06, 0.03, m["glass"])
    panes(P, m, split(-L + 2.95, -2.95, 4, 0.24), z0 + 0.07, z1 - 0.05)
    for sgn in (1, -1):
        patch(P, f"wsd{sgn}", nose, sgn, -0.9, 0.9, 1.36, 2.46, 0.02, m["dark"])
        patch(P, f"wsg{sgn}", nose, sgn, -0.78, 0.78, 1.5, 2.36, 0.03, m["glass"])
        for sy in (-1, 1):
            c = sy * 0.6
            patch(P, f"hlh{sgn}{sy}", nose, sgn, c - 0.24, c + 0.24, 0.92, 1.28, 0.018, m["dark"])
            patch(P, f"hl{sgn}{sy}", nose, sgn, c - 0.15, c + 0.15, 0.98, 1.22, 0.027, m["lamp_lit"] if sgn > 0 else m["tail_lit"])
    # 屋根の放熱器の箱（真ん中より後ろ）・排気筒・前寄りの通風器
    xa, xb = hold(L, -8.9, -6.0)
    box("rad", xa, xb, -0.62, 0.62, TOP - 0.06, HEIGHT_M, m["fanbox"], bevel=0.05, parent=P)
    for s in (-1, 1):
        panel(P, f"radg{s}", s, 0.62, xa + 0.2, xb - 0.2, TOP + 0.02, TOP + 0.24, 0.02, m["slot"])
    for i, x in enumerate((-8.15, -6.75)):
        disc(P, L, f"fan{i}", x, 0.48, TOP + 0.3, TOP + 0.38, m["slot"])
    xa, xb = hold(L, -5.6, -5.3)
    box("exh", xa, xb, -0.17, 0.17, TOP - 0.03, TOP + 0.34, m["dark"], parent=P)
    disc(P, L, "vent", -3.9, 0.36, TOP - 0.05, TOP + 0.12, m["vent"])
    gap.trim_ends(P, L)   # 連結のすき間
    player_paint(P, {m["body"]: 0, m["body_d"]: -2})
    return P
