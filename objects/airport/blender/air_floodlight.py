"""駐機場の照明塔（pak256_airport_floodlight）のモデル: 先細りの 1 本柱の上に、横長の灯具の枠を載せた物（#1449）。MIT License。
灯具の下の端（18.9m）は大型機の尾翼の上端（18.5m）より高い。灯具は枠の両面にあり、どの向きでも手前の面が見える。会社の色は柱の帯（色1）だけ。
"""
import math

import bpy
from mathutils import Vector

from common import G, glow_point, mat
from parts_airport import PLACE_EDGE, Site, _make_consistent, apron_full, mesh_obj, variants

CELL, ORIGIN_Y = 256, 192
VARIANTS = variants("a")
Z0, Z1 = 0.7, 20.9                  # 柱の下と上（m）
R0, R1 = 0.50, 0.27                 # 柱の半径（下と上）
HALF = 2.75                         # 灯具の枠の半分の幅
ROWS = (18.9, 20.1)                 # 灯具の段の下の端
LAMPS = (-2.1, -0.7, 0.7, 2.1)      # 灯具の真ん中（光る所の間は 2px 以上空ける。詰めると 1 枚の白い板に見える）
SHIFT = 3.5                          # 柱と足元の物を、升の真ん中からずらす量（m。東へ・北へ）。真ん中だと、斜め手前の大型の駐機場の灯の柱と縦に重なる（#1494）


def radius(z):
    return R0 + (R1 - R0) * (z - Z0) / (Z1 - Z0)


def tube(sc, z0, z1, r0, r1, m, name, n=12):
    """縦の n 角の筒（上と下の半径が違ってよい）。"""
    ring = [(math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n)) for i in range(n)]
    v = [G(r * c, r * s, z) for z, r in ((z0, r0), (z1, r1)) for c, s in ring]
    f = [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = mesh_obj(name, v, f, sc.M[m] if isinstance(m, str) else m, sc.P)
    _make_consistent(o)
    return o


def build(variant):
    sc = Site(variant, PLACE_EDGE)
    B = sc.B
    galv = mat("galv", (0.50, 0.52, 0.54), rough=0.5, spec=0.4)
    apron_full(sc)
    paved = set(bpy.context.scene.objects)
    # 足元: 2 段の基礎・柱の根元の板・点検口・配電の箱・黄色い車止め
    B(-1.35, 1.35, -1.35, 1.35, 0, 0.32, "curb", name="base")
    B(-0.95, 0.95, -0.95, 0.95, 0.32, Z0, "conc", name="base2")
    tube(sc, Z0 - 0.02, Z0 + 0.22, 0.74, 0.70, "steel", "flange")
    B(1.75, 2.65, -0.75, 0.75, 0, 0.2, "conc", name="boxfoot")
    B(1.82, 2.58, -0.68, 0.68, 0.2, 1.75, "door", name="cabinet")
    B(1.74, 2.66, -0.76, 0.76, 1.75, 1.9, "steel_lt", name="cabinettop")
    B(2.58, 2.63, -0.5, 0.5, 0.45, 1.5, "coping", name="cabinetdoor")
    for x, y in ((-2.0, 2.0), (2.0, 2.0), (2.0, -2.0), (-2.0, -2.0)):
        sc.C(x, y, 0.55, 0.19, 1.1, "z", "yellow", verts=12, name="bollard")
    # 柱: 先細りの筒と、継ぎ目の輪
    tube(sc, Z0 + 0.2, Z1, radius(Z0), R1, galv, "mast")
    for z in (7.2, 13.0):
        tube(sc, z, z + 0.3, radius(z) + 0.09, radius(z) + 0.09, "steel_lt", "joint")
    sc.company(tube(sc, 3.0, 4.3, radius(3.0) + 0.07, radius(4.3) + 0.07, "under", "band"))
    # 灯具の枠: 上下と間の 3 本の横木・両端と間の縦木・下の点検の足場
    lo, hi = ROWS[0] - 0.42, ROWS[1] + 0.98
    for z in (lo, ROWS[1] - 0.38, hi - 0.26):
        B(-HALF, HALF, -0.16, 0.16, z, z + 0.26, "steel", name="rail")
    for x in (-HALF + 0.13, -1.4, 1.4, HALF - 0.13):
        B(x - 0.13, x + 0.13, -0.14, 0.14, lo + 0.02, hi - 0.02, "steel", name="post")
    tube(sc, lo - 0.45, lo + 0.02, R1 + 0.06, 0.55, "steel", "collar")
    B(-HALF, HALF, -0.85, 0.85, lo - 0.14, lo + 0.02, "steel_lt", name="deck")
    for z in ROWS:                       # 灯具（両面）: 暗い箱・光る面・上の庇
        for x in LAMPS:
            for s in (-1, 1):
                def slab(a, b, half, z0, z1, m, name):
                    B(x - half, x + half, min(s * a, s * b), max(s * a, s * b), z0, z1, m, name=name)
                slab(0.12, 0.50, 0.50, z - 0.08, z + 0.72, "steel", "housing")
                slab(0.50, 0.56, 0.43, z - 0.02, z + 0.66, sc.lit("lamp", "lamp"), "lamp")
                slab(0.12, 0.72, 0.52, z + 0.72, z + 0.82, "steel_lt", "hood")
    # 雪
    sc.cap(-HALF, HALF, -0.16, 0.16, hi, 0.24, inset=0.0)
    for s in (-1, 1):
        for x in LAMPS:
            for z in ROWS:
                sc.cap(x - 0.52, x + 0.52, min(s * 0.16, s * 0.72), max(s * 0.16, s * 0.72), z + 0.82, 0.16, inset=0.0)
    sc.cap(1.74, 2.66, -0.76, 0.76, 1.9, 0.2, inset=0.02)
    if not sc.icon:                      # 道具の絵は真ん中のまま
        for o in set(bpy.context.scene.objects) - paved:
            o.location += Vector(G(SHIFT, -SHIFT, 0))
    # 足元の光は駐機場の床と同じ作り（中央 13m と四隅寄り 9m。升の縁の手前で消える）
    for x, y, r in ((0.0, 0.0, 13.0), (-4.0, -4.0, 9.0), (-4.0, 4.0, 9.0), (4.0, -4.0, 9.0), (4.0, 4.0, 9.0)):
        glow_point(x, y, 0.05, parent=sc.P, radius=r)
    return sc.finish()
