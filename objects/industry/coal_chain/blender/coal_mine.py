"""炭鉱（pak256_coal_mine）の Blender モデル（#866。10 案から選ばれた案 T7 を土台に、石炭を案 W6 の粒の作りに替えた物）。MIT License。
石炭の粒・材質・雪のまだらは、発電所と共有の部品（objects/industry/blender/parts_coal.py。#881）。

夏（変種 summer）と雪（winter）。櫓の滑車が回る（輻だけが動く 4 コマ。#1018。変種の名前は VARIANTS の所）。2x2 タイル（52.8m 四方）の敷地を 1 枚で描き、tools/blender/cells.py でタイルごとのセルに切る。
tools/blender/run.py が読む形（CELL・ORIGIN_Y・VARIANTS・TILES・build）。描くのは同じフォルダの render_coal_mine.py。会社の色は無い。
夜の灯り（tools/lights.py。#975）: 櫓の頭の床のまわりと坑口・積込みの作業灯（暖色。lamps）、詰所・巻上げ小屋・積込み小屋・運搬廊の窓（暖色）。

石炭の流れがそのまま形になるように置いた（座標は敷地の北の角が原点。x = 画面の右下、y = 画面の左下、z = 上。m）:
  立坑の櫓（滑車の上端 17m） → 坑口の建屋・積替え塔 → 斜めの運搬廊 → 積込み小屋（下で貨車に落とす） → 張り出しコンベヤー → 石炭の山
  櫓の滑車 → 綱 2 本 → 巻上げ小屋（煉瓦）
まわりに、坑内の小さな炭車・坑木の束・変圧器・詰所・トラックを置く。
敷地は 4 向きに回す（#1418）。配置 1〜3 で手前に来る -x・-y の面の戸・窓・灯りは、配置 0 の絵を変えないよう、壁の端から出張りの分だけ内側に置く。
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "blender"))
from parts_coal import (Batch, coal_heap, coal_lumps, coal_materials, coal_snow, face_points, foot_points, heap_lumps, pile_lumps, snowy)  # noqa: E402
from parts_industry import (bmat, box, cyl, light_mat, lit_window, mat, seg_cyl, site, snow_ground_mat, snow_mat, split_layout, transformer, turn_site, turned_variants, weather, work_lamp)  # noqa: E402
from parts_industrial import (downpipe, gable, gutter, plate, roller_shutter, roof_sheet, steel_door, steel_window, wall_sheet)  # noqa: E402
from parts_town_a import ventilator  # noqa: E402
from parts import _range, slope  # noqa: E402

CELL = 512
ORIGIN_Y = 256
# 雪の変種は、夏の経路を変えない（材質に雪を混ぜ、屋根に雪の板を足し、棟の笠を置かない）。
# 動き（#1018）: 季節だけの名前がコマ 0、_p1〜_p3 がコマ 1〜3、_base は動く部品（滑車の輻）の無い絵
VARIANTS = turned_variants(("summer", "summer_base", "summer_p1", "summer_p2", "summer_p3",
                            "winter", "winter_base", "winter_p1", "winter_p2", "winter_p3"))   # 配置 1〜3 は末尾に _1〜_3
PHASES = 4
SPOKES = 8

S = 52.8
TILES = (S / 2, S / 2, 2, 2)                # run.py がタイル番号の絵も描く（tools/blender/cells.py）
Z0 = 0.2                                   # 地面の高さ

# 櫓
LEG_BOT = (11.0, 16.8, 10.9, 17.1)         # 脚の下（x0, x1, y0, y1）
LEG_TOP = (11.9, 16.9, 11.6, 16.4)         # 脚の上
DECK_Z = 12.3
WHEEL = (15.7, 14.9, 2.1)                  # 滑車の中心 x・z と外の半径（上端 17.0m）
WHEEL_Y = (12.75, 15.25)
STAY_FOOT_X = 24.6

HOUSE = (27.0, 40.0, 8.5, 19.5, 5.7, 7.9)  # 巻上げ小屋 x0, x1, y0, y1, 軒, 棟
LOAD = (6.0, 24.0, 32.5, 42.5, 4.4, 9.0, 10.9)  # 積込み小屋 x0, x1, y0, y1, 床下, 軒, 棟
GAL_X = 13.6                               # 運搬廊の中心
TRACK_Y = 46.7                             # 貨車の線路の中心
PILE = (43.0, 35.4, 8.4, 6.5)              # 石炭の山の中心 x・y、半径、高さ
BOOM_Y = 35.4


def lerp(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


# ---------- 材質 ----------
def dusted_ground(name, color, P, blobs, dust=(0.040, 0.038, 0.037)):
    """作業の地面。砂利の色に、設備のまわりほど濃い炭の粉を混ぜる。
    blobs: (x, y, rx, ry, 量)。楕円の中心で量、縁で 0。境はノイズで崩す。"""
    m = bmat(name, color, P, rough=0.95, spec=0.12, noise=(3.2, 0.09), noise2=(0.30, 0.06, 0.34, 0.66), bump=(18, 0.22))
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    lk = next(k for k in L if k.to_socket == b.inputs["Base Color"])
    src = lk.from_socket
    L.remove(lk)
    tc = N.new("ShaderNodeTexCoord")
    tc.object = P
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])

    def op(kind, a, c=None):
        n = N.new("ShaderNodeMath")
        n.operation = kind
        for i, v in enumerate((a, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    total = None
    for x, y, rx, ry, amt in blobs:
        dx = op("DIVIDE", op("SUBTRACT", sep.outputs["X"], x), rx)
        dy = op("DIVIDE", op("ADD", sep.outputs["Y"], y), ry)          # Blender の y は符号が逆
        r = op("SQRT", op("ADD", op("MULTIPLY", dx, dx), op("MULTIPLY", dy, dy)))
        f = _range(N, L, r, 0.52, 1.0, amt, 0.0)
        total = f if total is None else op("MAXIMUM", total, f)
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.42
    nz.inputs["Detail"].default_value = 5
    nz.inputs["Roughness"].default_value = 0.62
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    fac = op("MULTIPLY", total, _range(N, L, nz.outputs["Fac"], 0.32, 0.62, 0.62, 1.0))
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    L.new(fac, mx.inputs["Factor"])
    L.new(src, mx.inputs["A"])
    mx.inputs["B"].default_value = (*dust, 1)
    L.new(mx.outputs["Result"], b.inputs["Base Color"])
    return m


def winter_materials(P, m):
    """冬: 地面を雪にし、上を向く面に雪を混ぜる。道・巻上げ小屋の前の土間は除雪されて夏のまま。m["snow"] は屋根の雪"""
    m["snow"] = snow_mat(P, "cm_snow", drift=True)
    m["ground"] = m["ballast"] = snow_ground_mat(P, "cm_snow_ground")
    for key, amt in (("concrete", 0.95), ("coping", 0.9), ("trim", 0.85), ("steel", 0.7), ("deck", 0.15), ("tower", 0.75), ("wheel", 0.2),
                     ("sleeper", 0.8), ("wagon", 0.7), ("tub", 0.7), ("ladder", 0.6), ("tread", 0.9), ("trans", 0.9), ("cab", 0.85)):
        snowy(m[key], P, amt)
    for k in m["bark"]:
        snowy(k, P, 0.92, 0.45, 0.8)
    coal_snow(m, P)


def roof_snow(name, axis, a0, a1, bE, zE, bR, zR, m, P, base, ridge=True):
    """冬: 波板の屋根の上の雪（板と浅い波。発電所・街の工場と同じ作り）。引数は plate と同じ。base は波の山の上端。
    ridge: 切妻の棟で、反対の斜面の雪と合わさる所まで延ばす"""
    if "snow" not in m:
        return
    top = base + 0.04
    ln, ub, uz, nb, nz = slope(bE, zE, bR, zR)
    ext = top * abs(nb) / nz if ridge else -0.05
    d = 0.015 if ridge and bE < bR else 0.0                 # 棟で重なる 2 枚の、端の面をそろえない（同じ平面で重ねない）
    a0, a1 = a0 + d, a1 - d
    bR, zR = bR + ub * ext, zR + uz * ext
    plate(name, axis, a0, a1, bE, zE, bR, zR, base - 0.10, top, m["snow"], P, s0=-0.06)
    roof_sheet(name + "W", axis, a0 + 0.01, a1 - 0.01, bE, zE, bR, zR, top + 0.006, 0.75, 0.03, m["snow"], P, over=0.05)


def materials(P):
    m = {}

    def add(key, color, **kw):
        m[key] = bmat("cm_" + key, color, P, **kw)

    m["ground"] = dusted_ground("cm_ground", (0.325, 0.290, 0.225), P, [
        (15.0, 43.5, 19.0, 12.5, 0.92), (43.0, 35.5, 16.0, 15.0, 0.95), (30.0, 42.0, 18.0, 10.0, 0.82),
        (15.0, 22.0, 12.0, 11.0, 0.70), (25.0, 24.0, 13.0, 8.0, 0.66), (42.0, 23.0, 15.0, 6.0, 0.55)])
    add("concrete", (0.32, 0.31, 0.285), rough=0.93, spec=0.15, noise=(4.0, 0.08), noise2=(0.5, 0.05, 0.35, 0.65), bump=(50, 0.2))
    weather(m["concrete"], P, (0.07, 0.066, 0.062), 0.35, scale=0.5, lo=0.48, hi=0.72, streak=0.25)
    add("apron", (0.32, 0.31, 0.285), rough=0.93, spec=0.15, noise=(4.0, 0.08), noise2=(0.5, 0.05, 0.35, 0.65), bump=(50, 0.2))
    weather(m["apron"], P, (0.07, 0.066, 0.062), 0.35, scale=0.5, lo=0.48, hi=0.72, streak=0.25)   # 巻上げ小屋の前の土間（concrete と同じ。冬に除雪するので分ける）
    add("coping", (0.43, 0.405, 0.355), rough=0.82, spec=0.2, noise=(3, 0.05))
    add("brick", (0.43, 0.170, 0.108), rough=0.92, spec=0.12, noise=(2.2, 0.08), noise2=(0.6, 0.05, 0.35, 0.65),
        bump=(80, 0.3), streak=(1.4, 0.10, True), grime=(0.22, 0.3, 1.8))
    add("brick_hi", (0.47, 0.21, 0.14), rough=0.92, spec=0.12, noise=(2.2, 0.06))
    add("slate", (0.120, 0.128, 0.142), rough=0.6, spec=0.36, noise=(0.9, 0.08))
    add("plaster", (0.60, 0.555, 0.46), rough=0.86, spec=0.2, noise=(1.5, 0.05), streak=(1.2, 0.08, True), grime=(0.22, 0.3, 1.5))
    # 積込み小屋・運搬廊の波板: 退色した青灰。下と筋に錆
    add("clad", (0.315, 0.360, 0.375), rough=0.62, spec=0.32, metal=0.1, noise=(1.2, 0.06))
    weather(m["clad"], P, (0.20, 0.105, 0.055), 0.30, scale=0.45, lo=0.52, hi=0.74, streak=0.42)
    add("clad_roof", (0.185, 0.205, 0.220), rough=0.6, spec=0.34, noise=(0.9, 0.07))
    weather(m["clad_roof"], P, (0.17, 0.095, 0.055), 0.40, scale=0.30, lo=0.54, hi=0.76)
    add("trim", (0.27, 0.285, 0.29), rough=0.5, spec=0.4)
    # 櫓: 錆止めの赤茶の鉄骨
    add("tower", (0.270, 0.078, 0.046), rough=0.6, spec=0.32, metal=0.05, noise=(1.8, 0.07))
    weather(m["tower"], P, (0.12, 0.055, 0.035), 0.4, scale=0.7)
    add("wheel", (0.215, 0.232, 0.240), rough=0.45, spec=0.45, metal=0.3)
    add("steel", (0.155, 0.175, 0.185), rough=0.56, metal=0.25, spec=0.35, noise=(2.0, 0.05))
    add("deck", (0.050, 0.052, 0.054), rough=0.8, spec=0.2, noise=(2.0, 0.1))
    add("rail", (0.33, 0.30, 0.275), rough=0.42, metal=0.45, spec=0.4)
    add("sleeper", (0.115, 0.085, 0.062), rough=0.92, spec=0.12, noise=(2.6, 0.14))
    add("ballast", (0.150, 0.142, 0.132), rough=0.96, spec=0.1, noise=(5.0, 0.16), bump=(22, 0.5))
    add("rope", (0.045, 0.045, 0.048), rough=0.6)
    m.update(coal_materials("cm_", P))
    add("wagon", (0.235, 0.105, 0.062), rough=0.66, spec=0.28, noise=(2.0, 0.08))
    weather(m["wagon"], P, (0.06, 0.045, 0.04), 0.5, scale=0.8, streak=0.35)
    add("tub", (0.215, 0.235, 0.230), rough=0.6, spec=0.3, metal=0.15, noise=(2.0, 0.1))
    add("sash", (0.17, 0.21, 0.20), rough=0.45, metal=0.4)
    add("sash_w", (0.50, 0.485, 0.43), rough=0.6, spec=0.3)
    add("glass_lo", (0.060, 0.090, 0.118), rough=0.08, spec=0.5)
    add("glass_hi", (0.175, 0.235, 0.290), rough=0.08, spec=0.5)
    add("shutter", (0.125, 0.150, 0.150), rough=0.48, spec=0.42, noise=(3, 0.05))
    add("door", (0.085, 0.150, 0.130), rough=0.5, spec=0.35, noise=(4, 0.06))
    add("ladder", (0.315, 0.305, 0.260), rough=0.55, metal=0.2, spec=0.3)
    add("tread", (0.300, 0.292, 0.250), rough=0.75, metal=0.1, spec=0.25)
    add("trans", (0.150, 0.200, 0.165), rough=0.5, spec=0.4, metal=0.2)
    add("porc", (0.40, 0.25, 0.18), rough=0.3)
    m["bark"] = [bmat(f"cm_bark_{i}", c, P, rough=0.9, spec=0.12, noise=(2.8, 0.1), bump=(28, 0.2))
                 for i, c in enumerate(((0.225, 0.120, 0.055), (0.27, 0.150, 0.070), (0.19, 0.098, 0.045)))]
    add("cut", (0.76, 0.54, 0.28), rough=0.87, spec=0.15, noise=(2.5, 0.07))
    add("asphalt", (0.135, 0.128, 0.118), rough=0.95, spec=0.12, noise=(1.6, 0.10), noise2=(0.35, 0.08, 0.35, 0.65), bump=(26, 0.3))
    add("cab", (0.52, 0.335, 0.075), rough=0.45, spec=0.4, noise=(2, 0.04))
    m["dark"] = mat("cm_dark", (0.018, 0.018, 0.020), rough=0.8)
    return m


# ---------- 櫓 ----------
def leg(ix, iy, z):
    """櫓の脚の芯の位置（ix・iy は 0/1）。下から上へ少しすぼむ"""
    t = (z - Z0) / (DECK_Z - Z0)
    return (LEG_BOT[ix] + (LEG_TOP[ix] - LEG_BOT[ix]) * t, LEG_BOT[2 + iy] + (LEG_TOP[2 + iy] - LEG_BOT[2 + iy]) * t, z)


def sheave(P, m, y, phase):
    """滑車。外の輪（溝のある太い輪）・輻 8 本・胴。phase はコマの番号で、輻だけを回す（None は輻を作らない）。
    4 コマで輻 1 本ぶん（45 度）回って継ぎ目なく続く。向きは、上の側が巻上げ小屋（+x）へ動く向き = 小屋が綱を巻き取り、立坑の側の綱が上がる"""
    cx, cz, R = WHEEL
    b = Batch()
    n = 40
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        pts = [(cx + r * math.cos(a), y + d, cz + r * math.sin(a))
               for d in (-0.17, 0.17) for r, a in ((R - 0.36, a0), (R, a0), (R, a1), (R - 0.36, a1))]
        b.convex(pts, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    for k in range(SPOKES) if phase is not None else ():
        a = 2 * math.pi * (k + 0.5 - phase / PHASES) / SPOKES
        b.bar((cx + 0.2 * math.cos(a), y, cz + 0.2 * math.sin(a)),
              (cx + (R - 0.3) * math.cos(a), y, cz + (R - 0.3) * math.sin(a)), 0.17, 0.17)
    b.done("sheave", m["wheel"], P)
    cyl("hub", cx, y, cz, 0.42, 0.6, "y", m["wheel"], verts=20, parent=P)


def headframe(P, m, phase, layout):
    t = Batch()
    # 脚
    for ix in (0, 1):
        for iy in (0, 1):
            t.bar(leg(ix, iy, Z0 + 0.3), leg(ix, iy, DECK_Z), 0.52)
    # 横材と筋かい。その配置で手前に来る 2 面（配置 0 は +y・+x）だけ X にする
    zs = (3.6, 6.5, 9.4, DECK_Z - 0.3)
    faces = (((0, 1), (1, 1), layout in (0, 1)), ((1, 1), (1, 0), layout in (0, 3)), ((0, 0), (1, 0), layout in (2, 3)), ((0, 1), (0, 0), layout in (1, 2)))
    for (a, b_, front) in faces:
        for i, z in enumerate(zs):
            t.bar(leg(*a, z), leg(*b_, z), 0.34)
            if i:
                if front:                      # 奥の面は横材だけ（透けて重なる線を減らす）
                    t.bar(leg(*a, zs[i - 1]), leg(*b_, z), 0.24)
                    t.bar(leg(*b_, zs[i - 1]), leg(*a, z), 0.24)
    # 後ろの控え脚（巻上げ小屋の側へ斜めに突っ張る）
    top = [(16.7, 11.9, DECK_Z - 0.1), (16.7, 16.1, DECK_Z - 0.1)]
    foot = [(STAY_FOOT_X, 10.4, 0.9), (STAY_FOOT_X, 17.6, 0.9)]
    for a, b_ in zip(top, foot):
        t.bar(a, b_, 0.56, 0.62)
    marks = (0.30, 0.62, 0.92)
    for i, k in enumerate(marks):
        t.bar(lerp(top[0], foot[0], k), lerp(top[1], foot[1], k), 0.32)
        if i:
            t.bar(lerp(top[0], foot[0], marks[i - 1]), lerp(top[1], foot[1], k), 0.22)
            t.bar(lerp(top[1], foot[1], marks[i - 1]), lerp(top[0], foot[0], k), 0.22)
    # 上の床の梁
    x0, x1, y0, y1 = 11.2, 18.3, 10.9, 17.1
    for y in (y0 + 0.2, 14.0, y1 - 0.2):
        t.bar((x0, y, DECK_Z), (x1, y, DECK_Z), 0.36, 0.5)
    for x in (x0 + 0.2, x1 - 0.2):
        t.bar((x, y0 + 0.4, DECK_Z), (x, y1 - 0.4, DECK_Z), 0.36, 0.48)
    # 滑車の受け（A 形の架台 3 つ）
    cx, cz, _ = WHEEL
    for y in (11.45, 14.0, 16.55):
        t.bar((cx - 1.55, y, DECK_Z + 0.3), (cx - 0.1, y, cz - 0.2), 0.30)
        t.bar((cx + 1.55, y, DECK_Z + 0.3), (cx + 0.1, y, cz - 0.2), 0.30)
        t.box(cx - 0.42, cx + 0.42, y - 0.24, y + 0.24, cz - 0.34, cz + 0.32)
    # 床の手すり（太らせた横材 1 本と、まばらな柱）
    zr = DECK_Z + 1.35
    for a, b_ in (((x0, y1), (x1, y1)), ((x1, y1), (x1, y0)), ((x0, y0), (x0, y1))):
        t.bar((*a, zr), (*b_, zr), 0.17)
        n = 3
        for k in range(n + (b_ == (x1, y0))):   # 角の柱は 1 本だけ（重ねると黒い線になる）
            q = lerp(a, b_, k / n)
            t.bar((*q, DECK_Z + 0.2), (*q, zr), 0.17)
    t.done("tower", m["tower"], P)
    box("deck", x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, DECK_Z + 0.24, DECK_Z + 0.34, m["deck"], parent=P)
    cyl("axle", cx, 14.0, cz, 0.17, 5.5, "y", m["steel"], verts=12, parent=P)
    for y in WHEEL_Y:
        sheave(P, m, y, phase)
    for y in (10.4, 17.6):
        box("stay_base", STAY_FOOT_X - 0.9, STAY_FOOT_X + 0.9, y - 0.85, y + 0.85, Z0, 1.05, m["concrete"], bevel=0.06, parent=P)

    # 綱: 滑車の上から巻上げ小屋の綱の口へ斜めに、反対の側は真下に、床の口まで
    # （床から下の綱は描かない。筋かいの間で必ず切れて、短い黒い線の並びに見える。太くする・明るくするのも試して、消えなかった。#866）
    R = WHEEL[2]
    d = Vector((33.0 - cx, 0, 1.2 - cz)).normalized()
    n = Vector((-d.z, 0, d.x))
    for y in WHEEL_Y:
        a = Vector((cx, y, cz)) + n * (R - 0.02)
        tt = (HOUSE[0] + 0.6 - a.x) / d.x
        e = a + d * tt
        seg_cyl("rope", P, tuple(a), tuple(e), 0.105, m["rope"], verts=8)
        seg_cyl("rope_v", P, (cx - R + 0.06, y, cz), (cx - R + 0.06, y, DECK_Z + 0.3), 0.105, m["rope"], verts=8)

    # 坑口の建屋（櫓の足もと）
    x0, x1, y0, y1, h = 9.4, 18.2, 9.4, 18.6, 3.7
    box("bank_base", x0 - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05, Z0, 0.8, m["concrete"], parent=P)
    box("bank", x0, x1, y0, y1, 0.7, h, m["clad"], parent=P)
    wall_sheet("bank_sx", P, "+x", x1, y0, y1, 0.8, h - 0.05, 0.01, 0.75, 0.07, m["clad"])
    wall_sheet("bank_sy", P, "+y", y1, x0, x1, 0.8, h - 0.05, 0.01, 0.75, 0.07, m["clad"])
    plate("bank_roof", "y", y0 - 0.25, y1 + 0.25, x1 + 0.4, h - 0.02, x0 - 0.3, h + 0.75, 0.0, 0.12, m["clad_roof"], P)
    roof_sheet("bank_roofw", "y", y0 - 0.25, y1 + 0.25, x1 + 0.4, h - 0.02, x0 - 0.3, h + 0.75, 0.13, 0.75, 0.08, m["clad_roof"], P)
    roof_snow("sn_bank", "y", y0 - 0.2, y1 + 0.2, x1 + 0.4, h - 0.02, x0 - 0.3, h + 0.75, m, P, 0.21, ridge=False)
    roller_shutter(P, "+x", x1 + 0.08, 14.0, 3.4, 2.7, m["shutter"], m["steel"], m["steel"], m["dark"], period=0.55)
    # 隅の見切り（波板の端が光って縦の筋に見えないように）
    box("bank_c", x1 - 0.12, x1 + 0.13, y1 - 0.12, y1 + 0.13, 0.82, h - 0.06, m["steel"], parent=P)
    # -x・-y の面: 波板、片流れの屋根の下のすき間をふさぐ板、坑口の通用口と窓
    wall_sheet("bank_nx", P, "-x", x0, y0, y1 - 0.12, 0.8, h - 0.02, 0.01, 0.75, 0.07, m["clad"])
    wall_sheet("bank_ny", P, "-y", y0, x0, x1 - 0.12, 0.8, h - 0.02, 0.01, 0.75, 0.07, m["clad"])
    f = Batch()
    f.prism("-x", x0, [(y0, h - 0.05), (y1 - 0.8, h - 0.05), (y1 - 0.8, h + 0.70), (y0, h + 0.70)], -0.1, 0.0)
    f.prism("-y", y0, [(x0 + 0.1, h - 0.05), (x1 - 0.3, h - 0.05), (x1 - 0.3, h + 0.01), (x0 + 0.1, h + 0.69)], -0.1, 0.0)
    f.done("bank_fill", m["clad"], P)
    box("bank_c2", x0 - 0.13, x0 + 0.12, y0 - 0.13, y0 + 0.12, 0.82, h - 0.02, m["steel"], parent=P)
    steel_door(P, "-y", y0 - 0.08, 12.0, 1.2, 2.3, m["sash"], m["door"], m["glass_hi"], hood=m["trim"], step=m["concrete"])
    lit_window(P, "warm", "-y", y0 - 0.08, 15.2, 1.6, 2.1, 1.2, 3, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["trim"])
    # 積替え塔（スキップの石炭を受けて、運搬廊へ送る）
    x0, x1, y0, y1, h = GAL_X - 2.1, GAL_X + 2.1, 17.35, 20.6, 5.7      # 奥の壁は、櫓の脚と筋かいに当たらない所まで（#866）
    box("skip", x0, x1, y0, y1, Z0, h, m["clad"], parent=P)
    wall_sheet("skip_sx", P, "+x", x1, y0, y1, 0.8, h - 0.05, 0.01, 0.75, 0.07, m["clad"])
    wall_sheet("skip_sy", P, "+y", y1, x0, x1, 0.8, h - 0.05, 0.01, 0.75, 0.07, m["clad"])
    box("skip_c", x1 - 0.12, x1 + 0.13, y1 - 0.12, y1 + 0.13, Z0, h - 0.06, m["steel"], parent=P)
    plate("skip_roof", "x", x0 - 0.25, x1 + 0.25, y1 + 0.3, h - 0.02, y0 - 0.2, h + 0.7, 0.0, 0.12, m["clad_roof"], P)
    roof_sheet("skip_roofw", "x", x0 - 0.25, x1 + 0.25, y1 + 0.3, h - 0.02, y0 - 0.2, h + 0.7, 0.13, 0.75, 0.08, m["clad_roof"], P)
    roof_snow("sn_skip", "x", x0 - 0.2, x1 + 0.2, y1 + 0.3, h - 0.02, y0 - 0.2, h + 0.7, m, P, 0.21, ridge=False)
    steel_window(P, "+x", x1 + 0.08, 19.72, 3.7, 1.0, 1.1, 2, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["trim"])
    wall_sheet("skip_nx", P, "-x", x0, y0, y1 - 0.12, 0.8, h - 0.02, 0.01, 0.75, 0.07, m["clad"])
    f = Batch()
    f.prism("-y", y0, [(x0, h - 0.05), (x1 - 0.8, h - 0.05), (x1 - 0.8, h + 0.63), (x0, h + 0.63)], -0.1, 0.0)
    f.prism("-x", x0, [(y0 + 0.1, h - 0.05), (y1 - 0.3, h - 0.05), (y1 - 0.3, h + 0.08), (y0 + 0.1, h + 0.61)], -0.1, 0.0)
    f.done("skip_fill", m["clad"], P)
    lit_window(P, "warm", "-x", x0 - 0.08, 19.5, 3.6, 1.3, 1.2, 2, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["trim"])


# ---------- 運搬廊（坑口 → 積込み小屋） ----------
def gallery(P, m):
    x, w, h = GAL_X, 2.5, 2.3
    a, b = (20.4, 2.9), (33.7, 7.1)       # (y, 床の z)

    def zf(y):
        return a[1] + (b[1] - a[1]) * (y - a[0]) / (b[0] - a[0])
    g = Batch()
    g.convex([(x + sx * w / 2, y, z + dz) for y, z in (a, b) for sx in (-1, 1) for dz in (0, h)],
             [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)])
    g.done("gal", m["clad"], P)
    # 屋根の板（少し張り出す）と、床の両側の桁
    r = Batch()
    r.bar((x, a[0], zf(a[0]) + h + 0.06), (x, b[0], zf(b[0]) + h + 0.06), w + 0.5, 0.16)
    r.done("gal_roof", m["clad_roof"], P)
    if "snow" in m:
        r = Batch()
        r.bar((x, a[0], zf(a[0]) + h + 0.20), (x, b[0] - 1.7, zf(b[0] - 1.7) + h + 0.20), w + 0.42, 0.14)   # 積込み小屋の軒の手前まで
        r.done("sn_gal", m["snow"], P)
    s = Batch()
    for sx in (-1, 1):
        s.bar((x + sx * (w / 2 + 0.06), a[0], zf(a[0]) + 0.15), (x + sx * (w / 2 + 0.06), b[0] - 1.3, zf(b[0] - 1.3) + 0.15), 0.2, 0.42)
    y = a[0] + 1.6
    while y < b[0] - 1.6:                 # 廊の外の縦の押さえ（2.2m ごと）
        for sx in (-1, 1):
            s.bar((x + sx * (w / 2 + 0.05), y, zf(y) + 0.3), (x + sx * (w / 2 + 0.05), y, zf(y) + h), 0.18)
        y += 2.2
    # 中ほどの架台
    yt = 27.4
    for sx in (-1, 1):
        s.bar((x + sx * 1.7, yt, Z0), (x + sx * 1.0, yt, zf(yt)), 0.36)
    s.bar((x - 1.4, yt, 2.6), (x + 1.4, yt, 2.6), 0.26)
    s.done("gal_steel", m["steel"], P)
    gl = Batch()
    y = a[0] + 2.1
    while y < b[0] - 2.4:                 # 廊の窓（勾配に沿う平行四辺形）
        for side, sx in (("+x", 1), ("-x", -1)):
            gl.prism(side, x + sx * w / 2, [(y, zf(y) + 1.15), (y + 1.2, zf(y + 1.2) + 1.15), (y + 1.2, zf(y + 1.2) + 1.8), (y, zf(y) + 1.8)], -0.05, 0.04)
        y += 2.2
    gl.done("gal_glass", m["glass_hi"], P)
    lit = Batch()                         # 夜は廊の窓が続けて点く（縁は残す）
    y = a[0] + 2.1
    while y < b[0] - 2.4:
        for side, sx in (("+x", 1), ("-x", -1)):
            lit.prism(side, x + sx * w / 2, [(y + 0.1, zf(y + 0.1) + 1.25), (y + 1.1, zf(y + 1.1) + 1.25), (y + 1.1, zf(y + 1.1) + 1.7), (y + 0.1, zf(y + 0.1) + 1.7)], 0.03, 0.042)
        y += 2.2
    lit.done("gal_lit", light_mat(m["glass_hi"], "warm_dim"), P)


# ---------- 積込み小屋 ----------
def _lift(P, z):
    """部品の地面を高さ z に持ち上げる親（上の階の戸のため）"""
    e = bpy.data.objects.new("lift", None)
    bpy.context.scene.collection.objects.link(e)
    e.parent = P
    e.location = (0, 0, z)
    return e


def loading_back(P, m):
    """積込み小屋の -y（運搬廊が入る面）と -x の妻。波板・床の桁の帯・窓・樋、下の階の控え柱と通用口"""
    x0, x1, y0, y1, zb, H, R = LOAD
    ym = (y0 + y1) / 2
    wall_sheet("ld_ny", P, "-y", y0, x0, x1 - 0.12, zb + 0.24, H - 0.05, 0.01, 0.75, 0.08, m["clad"])
    wall_sheet("ld_nx", P, "-x", x0, y0, y1 - 0.12, zb + 0.24, H, 0.01, 0.75, 0.08, m["clad"])
    st = Batch()
    st.box(x0 - 0.12, x1 - 0.25, y0 - 0.15, y0 + 0.2, zb - 0.26, zb + 0.24)
    st.box(x0 - 0.13, x0 + 0.2, y0 + 0.21, y1 - 0.22, zb - 0.27, zb + 0.23)
    st.box(x0 - 0.17, x0 + 0.17, y0 - 0.17, y0 + 0.17, zb + 0.25, H - 0.1)
    st.done("ld_steel2", m["steel"], P)
    for a, lit in ((7.9, None), (10.7, "warm"), (16.7, "warm_dim"), (19.5, "warm"), (22.2, None)):   # 13.6 は運搬廊
        lit_window(P, lit, "-y", y0 - 0.09, a, 6.7, 2.0, 1.25, 3, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["trim"])
    for a, lit in ((ym - 2.4, "warm"), (ym + 2.4, None)):
        lit_window(P, lit, "-x", x0 - 0.09, a, 6.7, 2.1, 1.25, 3, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["trim"])
    box("ld_louver2", x0 - 0.2, x0 - 0.02, ym - 0.8, ym + 0.8, 9.05, 9.75, m["steel"], parent=P)
    steel_window(P, "-y", ym - 1.35, (x0 + x1) / 2, R - 0.12, x1 - x0 - 7.0, 0.62, 9, 1, m["sash"], m["glass_hi"], m["glass_hi"])
    gutter("x", x0 - 0.2, x1 - 0.3, y0 - 0.45, H - 0.36, m["trim"], P)
    downpipe(P, "-y", y0 - 0.09, x0 + 0.65, zb + 0.24, H - 0.4, m["trim"], 0.36)
    # 下の階
    c = Batch()
    for k in range(5):
        x = x0 + 0.62 + (x1 - x0 - 1.24) * k / 4
        c.box(x - 0.36, x + 0.36, y0 - 0.08, y0 + 0.12, Z0, zb - 0.3)
    c.done("ld_conc2", m["concrete"], P)
    steel_door(P, "-y", y0 + 0.1, 17.2, 1.3, 2.4, m["sash"], m["door"], m["glass_hi"], hood=m["trim"], step=m["concrete"])
    steel_window(P, "-y", y0 + 0.1, 21.2, 1.7, 2.0, 1.1, 3, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["coping"])


def loading_house(P, m):
    x0, x1, y0, y1, zb, H, R = LOAD
    ym = (y0 + y1) / 2
    # 下の階: コンクリートの奥の壁・柱と、貨車へ落とすホッパー
    c = Batch()
    c.box(x0 + 0.2, x1 - 0.2, y0 + 0.1, y0 + 0.5, Z0, zb)
    cols = [x0 + 0.45 + (x1 - x0 - 0.9) * k / 4 for k in range(5)]
    for x in cols:
        for y in (y0 + 0.9, y1 - 0.45):
            c.box(x - 0.42, x + 0.42, y - 0.42, y + 0.42, Z0, zb - 0.02)
    c.done("ld_conc", m["concrete"], P)
    hp = Batch()
    for a, b in zip(cols, cols[1:]):
        cx = (a + b) / 2
        hp.frustum((cx - 0.6, cx + 0.6, ym + 0.6, ym + 2.0), 2.2, (a + 0.5, b - 0.5, y0 + 1.6, y1 - 1.0), zb - 0.02)
    hp.done("ld_hop", m["steel"], P)
    # 床の桁（まわりの帯）
    st = Batch()
    st.box(x0 - 0.12, x1 + 0.12, y1 - 0.2, y1 + 0.16, zb - 0.28, zb + 0.24)
    st.box(x1 - 0.2, x1 + 0.13, y0 - 0.02, y1 - 0.21, zb - 0.27, zb + 0.23)
    for x in (x0 + 0.1, x1 - 0.1):        # 隅の見切り
        st.box(x - 0.17, x + 0.17, y1 + 0.02, y1 + 0.17, zb + 0.24, H - 0.1)
    st.box(x1 + 0.02, x1 + 0.17, y0 + 0.03, y0 + 0.36, zb + 0.24, H - 0.1)
    st.done("ld_steel", m["steel"], P)
    # 上の階（波板張り）
    box("ld_body", x0, x1, y0, y1, zb, H, m["clad"], parent=P)
    wall_sheet("ld_sy", P, "+y", y1, x0, x1, zb + 0.24, H - 0.05, 0.01, 0.75, 0.08, m["clad"])
    wall_sheet("ld_sx", P, "+x", x1, y0, y1, zb + 0.24, H, 0.01, 0.75, 0.08, m["clad"])
    gable("ld_gable", "x", x0, x1 + 0.05, y0, y1, H, R, m["clad"], P)
    for ye in (y0, y1):
        e = ye + (-0.4 if ye == y0 else 0.4)
        plate("ld_rb", "x", x0 - 0.3, x1 + 0.35, e, H - 0.12, ym, R, 0.0, 0.1, m["clad_roof"], P)
        roof_sheet("ld_rw", "x", x0 - 0.3, x1 + 0.35, e, H - 0.12, ym, R, 0.11, 0.75, 0.09, m["clad_roof"], P)
        roof_snow("sn_ld", "x", x0 - 0.25, x1 + 0.27, e, H - 0.12, ym, R, m, P, 0.20)
    box("ld_fascia", x0 - 0.31, x1 + 0.36, y1 + 0.33, y1 + 0.43, H - 0.40, H - 0.02, m["trim"], parent=P)
    for xa, xb in ((x0 - 0.32, x0 + 3.0), (x1 - 3.0, x1 + 0.37)) if "snow" not in m else ():   # 冬は雪の下（置くと雪の間から点線に見える）
        box("ld_ridge", xa, xb, ym - 0.26, ym + 0.26, R + 0.02, R + 0.24, m["trim"], parent=P)
    box("ld_louver", x1 + 0.06, x1 + 0.2, ym - 0.8, ym + 0.8, 9.05, 9.75, m["steel"], parent=P)
    # 屋根の上の明かり取り兼換気の越屋根
    rx0, rx1, hw = x0 + 3.2, x1 - 3.2, 1.35
    box("ld_mon", rx0, rx1, ym - hw, ym + hw, R - 0.7, R + 0.75, m["clad"], parent=P)
    steel_window(P, "+y", ym + hw, (rx0 + rx1) / 2, R - 0.12, rx1 - rx0 - 0.6, 0.62, 9, 1, m["sash"], m["glass_hi"], m["glass_hi"])
    for s_ in (-1, 1):
        e = ym + s_ * (hw + 0.35)
        plate("ld_mr", "x", rx0 - 0.25, rx1 + 0.25, e, R + 0.68, ym, R + 1.15, 0.0, 0.1, m["clad_roof"], P)
        roof_sheet("ld_mw", "x", rx0 - 0.25, rx1 + 0.25, e, R + 0.68, ym, R + 1.15, 0.11, 0.75, 0.07, m["clad_roof"], P)
        roof_snow("sn_mon", "x", rx0 - 0.2, rx1 + 0.2, e, R + 0.68, ym, R + 1.15, m, P, 0.18)
    if "snow" not in m:
        box("ld_mridge", rx0 - 0.27, rx1 + 0.27, ym - 0.22, ym + 0.22, R + 1.18, R + 1.38, m["trim"], parent=P)
    gable("ld_mg", "x", rx0 + 0.012, rx1 - 0.012, ym - hw, ym + hw, R + 0.74, R + 1.14, m["clad"], P)
    # 窓（+y の上の列・+x の妻）
    for k in range(5):
        a = x0 + 1.9 + k * (x1 - x0 - 3.8) / 4
        lit_window(P, {2: "warm_dim", 3: "warm"}.get(k), "+y", y1 + 0.09, a, 6.7, 2.1, 1.25, 3, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["trim"])
    gutter("x", x0 - 0.3, x1 + 0.3, y1 + 0.54, H - 0.16, m["trim"], P, r=0.14)
    loading_back(P, m)
    # +x の妻の外階段（戸 → 踊り場 → 手前の地面へ下りる）
    sa, sb = x1 + 0.2, x1 + 1.45
    ly0, ly1, ye = y1 - 3.9, y1 - 2.3, y1 + 1.5
    steel_door(_lift(P, zb), "+x", x1 + 0.09, (ly0 + ly1) / 2, 1.0, 2.1, m["sash"], m["door"], m["glass_hi"], hood=m["trim"])
    w, d = Batch(), Batch()
    d.box(sa, sb, ly0, ly1, zb - 0.02, zb + 0.16)                              # 踊り場
    n = 7                                  # 段は、踏み面と蹴込みをつないだ折れ板（離れた踏み板だと、等倍で点の並びに見える。#866）
    for k in range(n):
        ya, yb = ly1 + (ye - ly1) * k / n, ly1 + (ye - ly1) * (k + 1) / n
        zt = zb + (Z0 - zb) * (k + 1) / n + 0.12
        d.box(sa + 0.16, sb - 0.16, ya, yb, max(Z0, zt - 0.62), zt)
    for x in (sa + 0.09, sb - 0.09):       # 側の桁。段と近い色にする（明るい細い線にすると、斜めの 1px が破線に見えた）
        d.bar((x, ly1 - 0.05, zb - 0.02), (x, ye + 0.05, Z0 + 0.14), 0.15, 0.46)
    for y in (ly0 + 0.12, ly1 - 0.12):    # 踊り場の支柱
        w.box(sb - 0.25, sb - 0.05, y - 0.1, y + 0.1, Z0, zb - 0.02)
    w.bar((sb - 0.1, ly0, zb + 1.15), (sb - 0.1, ly1, zb + 1.15), 0.15)
    w.bar((sb - 0.1, ly1, zb + 1.15), (sb - 0.1, ye, Z0 + 1.2), 0.15)
    for y, z in ((ly0 + 0.08, zb), (ly1, zb), ((ly1 + ye) / 2, (zb + Z0) / 2), (ye - 0.08, Z0)):
        w.box(sb - 0.17, sb - 0.03, y - 0.07, y + 0.07, z, z + 1.12)
    w.done("stair", m["ladder"], P)
    d.done("stair_steps", m["tread"], P)
    # 貨車の上へ張り出すシュート 2 本
    ch, fl = Batch(), Batch()
    for x in (8.6, 17.4):                  # 1 両目と 2 両目の真ん中
        ch.bar((x, y1 - 0.2, 5.7), (x, TRACK_Y - 0.55, 4.55), 1.5, 0.95)
        for k in (0.12, 0.42, 0.72):      # 継ぎ目のつば
            c, d = lerp((x, y1, 5.65), (x, TRACK_Y - 0.55, 4.55), k), lerp((x, y1, 5.65), (x, TRACK_Y - 0.55, 4.55), k + 0.055)
            fl.bar(c, d, 1.78, 1.2)
        ch.frustum((x - 0.5, x + 0.5, TRACK_Y - 0.95, TRACK_Y + 0.05), 4.22, (x - 0.74, x + 0.74, TRACK_Y - 1.25, TRACK_Y + 0.3), 4.85)
    ch.done("chute", m["trim"], P)
    fl.done("chute_fl", m["steel"], P)


# ---------- 張り出しコンベヤーと石炭の山 ----------
def boom(P, m):
    y = BOOM_Y
    a, b = (LOAD[1] - 0.3, 5.7), (PILE[0] - 0.4, 8.35)     # (x, 桁の下の z)

    def z(x):
        return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
    s = Batch()
    for sy in (-0.85, 0.85):
        s.bar((a[0], y + sy, z(a[0]) + 0.16), (b[0], y + sy, z(b[0]) + 0.16), 0.24, 0.3)          # 下弦
        s.bar((a[0], y + sy, z(a[0]) + 1.5), (b[0], y + sy, z(b[0]) + 1.5), 0.24, 0.26)           # 上弦
        n = 9
        for k in range(n + 1):
            x = a[0] + 0.4 + (b[0] - a[0] - 0.55) * k / n
            s.bar((x, y + sy, z(x) + 0.2), (x, y + sy, z(x) + 1.5), 0.19)
            if k < n:
                xn = a[0] + 0.4 + (b[0] - a[0] - 0.55) * (k + 1) / n
                p, q = ((x, 0.2), (xn, 1.45)) if k % 2 else ((x, 1.45), (xn, 0.2))
                s.bar((p[0], y + sy, z(p[0]) + p[1]), (q[0], y + sy, z(q[0]) + q[1]), 0.17)
    # 架台
    xt = 31.0
    for sx in (-1.0, 1.0):
        for sy in (-1, 1):
            s.bar((xt + sx * 1.1, y + sy * 1.5, Z0), (xt + sx * 0.35, y + sy * 0.85, z(xt) + 0.1), 0.32)
    for h in (2.4, 4.6):
        q = 1.5 - 0.65 * h / z(xt)
        r = 1.1 - 0.75 * h / z(xt)
        for sx in (-r, r):
            s.bar((xt + sx, y - q, h), (xt + sx, y + q, h), 0.22)
        for sy in (-q, q):
            s.bar((xt - r, y + sy, h), (xt + r, y + sy, h), 0.22)
    s.done("boom", m["tower"], P)
    belt = Batch()
    belt.bar((a[0], y, z(a[0]) + 0.62), (b[0] + 0.25, y, z(b[0] + 0.25) + 0.62), 1.4, 0.2)
    belt.done("belt", m["steel"], P)
    c = Batch()
    c.bar((a[0], y, z(a[0]) + 0.80), (b[0] + 0.1, y, z(b[0] + 0.1) + 0.80), 0.95, 0.2)
    c.frustum((PILE[0] - 0.42, PILE[0] + 0.42, y - 0.42, y + 0.42), PILE[3] - 0.5, (PILE[0] - 0.1, PILE[0] + 0.3, y - 0.36, y + 0.36), z(b[0]) + 0.55)
    c.done("belt_coal", m["coal_lump"], P)
    cyl("pulley", b[0] + 0.12, y, z(b[0]) + 0.62, 0.38, 1.5, "y", m["wheel"], verts=16, parent=P)


def pile_z(x, y):
    """石炭の山の高さ（地面から）。案 W6 の作り: 安息角の円錐を少し丸め、崩れた筋と塊のむらを足す。
    場所と大きさは案 T7 の山（大きい円錐と、左下の低い円錐をなめらかにつないだ形）。0 より下は山の外"""
    def one(cx, cy, rr, h, seed):
        d = math.hypot(x - cx, y - cy)
        a = math.atan2(y - cy, x - cx)
        r = d / rr / (1 + 0.07 * noise.noise(Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, 4.0 + seed))))
        gully = noise.noise(Vector((math.cos(a) * 4.5, math.sin(a) * 4.5, 1.7 + seed))) * 0.55 * math.sin(math.pi * min(1, r))
        return h * (1 - (r * r + 0.012) ** 0.5) * 1.09 + gully, r
    px, py, r, h = PILE
    (a, ra), (b, rb) = one(px, py, r, h, 0.0), one(px - 5.6, py + 3.4, 5.3, 3.4, 2.0)
    k = 0.8
    t = max(0.0, min(1.0, 0.5 + 0.5 * (a - b) / k))
    v = min(h, b + (a - b) * t + k * t * (1 - t) * 0.5)
    lump = noise.noise(Vector((x * 0.9, y * 0.9, 2.0))) * 0.30 + noise.noise(Vector((x * 2.1, y * 2.1, 5.0))) * 0.20
    return v + lump * max(0.0, min(1.0, (1 - min(ra, rb)) * 5))


def coal_pile(P, m):
    px, py, r, _ = PILE
    x0, x1, y0, y1 = px - 12.5, px + 9.6, py - 9.6, py + 9.6
    coal_heap(P, "pile", pile_z, x0, x1, y0, y1, Z0, 0.26, m["coal"])
    rnd = random.Random(68)
    foot = foot_points(rnd, pile_z, x0, min(x1, S - 0.6), y0, 44.3, Z0, 135)
    face = face_points(rnd, pile_z, x0, x1, y0, y1, Z0, 300)
    spill = []
    while len(spill) < 35:                 # 積込み小屋の下の線路ぎわにこぼれた塊
        spill.append((rnd.uniform(7, 24), rnd.gauss(44.1, 0.3), Z0 + 0.06))
    pile_lumps(P, m, foot, face, "snow" in m)
    coal_lumps(P, spill, m["coal_lump"], 3, 0.10, 0.22)


# ---------- 巻上げ小屋 ----------
def arch(a, z, w, h, n=10):
    """上が半円の窓の輪郭（幅 w、全体の高さ h）"""
    r = w / 2
    return [(a - r, z), (a + r, z)] + [(a + r * math.cos(math.pi * k / n), z + h - r + r * math.sin(math.pi * k / n)) for k in range(n + 1)]


def arch_window(bs, side, p, a, z, w, h, lit=False):
    """半円アーチの鋼の窓。bs は材質ごとの Batch。lit: 夜に点ける（ガラスの内側と横の桟。横の桟を残すと点線に見える）"""
    r = w / 2
    bs["brick_hi"].prism(side, p, arch(a, z - 0.02, w + 0.72, h + 0.38), -0.05, 0.05)      # 縁の煉瓦
    bs["sash_w"].prism(side, p, arch(a, z, w + 0.26, h + 0.13), -0.05, 0.075)
    bs["glass_lo"].prism(side, p, [(a - r, z + 0.13), (a + r, z + 0.13), (a + r, z + h * 0.55), (a - r, z + h * 0.55)], -0.05, 0.095)
    bs["glass_hi"].prism(side, p, arch(a, z + h * 0.55, w, h * 0.45), -0.05, 0.095)
    for c in (a - w / 6, a + w / 6):
        bs["sash_w"].prism(side, p, [(c - 0.055, z + 0.13), (c + 0.055, z + 0.13), (c + 0.055, z + h - 0.12), (c - 0.055, z + h - 0.12)], 0.0, 0.125)
    for q in (0.30, 0.58):
        zz = z + h * q
        bs["sash_w"].prism(side, p, [(a - r, zz - 0.055), (a + r, zz - 0.055), (a + r, zz + 0.055), (a - r, zz + 0.055)], 0.0, 0.115)
    if lit:
        s = r - 0.2
        bs["glass_lo_lit"].prism(side, p, [(a - s, z + 0.3), (a + s, z + 0.3), (a + s, z + h * 0.55), (a - s, z + h * 0.55)], 0.08, 0.097)
        bs["glass_hi_lit"].prism(side, p, [(u, max(v, z + h * 0.55)) for u, v in arch(a, z + h * 0.55, 2 * s, h * 0.45 - 0.2)], 0.08, 0.097)
        for q in (0.30, 0.58):
            zz = z + h * q
            bs["sash_w_lit"].prism(side, p, [(a - s, zz - 0.055), (a + s, zz - 0.055), (a + s, zz + 0.055), (a - s, zz + 0.055)], 0.1, 0.117)
        for c in (a - w / 6, a + w / 6):      # 縦の桟は弱く（消すと、窓が 3 本の細い筋に割れて見える）
            bs["sash_w_bar"].prism(side, p, [(c - 0.055, z + 0.3), (c + 0.055, z + 0.3), (c + 0.055, z + h - 0.3), (c - 0.055, z + h - 0.3)], 0.1, 0.127)
    bs["coping"].prism(side, p, [(a - r - 0.42, z - 0.2), (a + r + 0.42, z - 0.2), (a + r + 0.42, z + 0.02), (a - r - 0.42, z + 0.02)], -0.03, 0.2)


def winding_house(P, m):
    x0, x1, y0, y1, H, R = HOUSE
    ym = (y0 + y1) / 2
    box("wh_plinth", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, Z0, 0.9, m["concrete"], parent=P)
    box("wh_wall", x0, x1, y0, y1, 0.8, H, m["brick"], parent=P)
    gable("wh_gable", "x", x0, x1, y0, y1, H - 0.01, R, m["brick"], P)
    bs = {k: Batch() for k in ("brick", "brick_hi", "sash_w", "glass_lo", "glass_hi", "coping", "door", "dark", "glass_lo_lit", "glass_hi_lit", "sash_w_lit", "sash_w_bar")}
    # 付け柱・軒の蛇腹
    n = 4
    for k in range(n + 1):
        a = x0 + (x1 - x0) * k / n
        lo, hi = max(x0, a - 0.36), min(x1, a + 0.36)
        bs["brick"].prism("+y", y1, [(lo, 0.9), (hi, 0.9), (hi, H - 0.45), (lo, H - 0.45)], -0.02, 0.17)
    for k in range(4):
        a = y0 + (y1 - y0) * k / 3
        lo, hi = max(y0, a - 0.36), min(y1 + 0.17, a + 0.36)
        if k in (0, 3):
            bs["brick"].prism("+x", x1, [(lo, 0.9), (hi, 0.9), (hi, H - 0.45), (lo, H - 0.45)], -0.02, 0.17)
    bs["coping"].prism("+y", y1, [(x0 - 0.05, H - 0.45), (x1 + 0.24, H - 0.45), (x1 + 0.24, H - 0.12), (x0 - 0.05, H - 0.12)], -0.02, 0.24)
    bs["coping"].prism("+x", x1, [(y0, H - 0.45), (y1 - 0.03, H - 0.45), (y1 - 0.03, H - 0.12), (y0, H - 0.12)], -0.02, 0.23)
    # 窓: +y に 4 つ、+x の妻に 2 つと搬入の大戸、妻の丸窓
    for k in range(n):
        arch_window(bs, "+y", y1, x0 + (x1 - x0) * (k + 0.5) / n, 1.75, 1.7, 3.1, lit=k in (1, 2))
    for a in (y0 + 1.95, y1 - 1.95):
        arch_window(bs, "+x", x1, a, 1.75, 1.55, 3.1)
    bs["brick_hi"].prism("+x", x1, arch(ym, 0.5, 3.7, 4.3), -0.05, 0.05)
    bs["dark"].prism("+x", x1, arch(ym, 0.3, 3.1, 4.2), -0.05, 0.07)
    for s_ in (-1, 1):
        c = ym + s_ * 0.75
        bs["door"].prism("+x", x1, [(c - 0.68, 0.32), (c + 0.68, 0.32), (c + 0.68, 2.95), (c - 0.68, 2.95)], -0.05, 0.11)
    bs["glass_hi"].prism("+x", x1, arch(ym, 3.1, 2.8, 1.25), -0.05, 0.10)
    # 欄間の下の横木。戸と欄間の隙間の奥の面だけだと 1px ほどの線になり、GPU の描きでは消える
    bs["dark"].prism("+x", x1, [(ym - 1.4, 2.95), (ym + 1.4, 2.95), (ym + 1.4, 3.1), (ym - 1.4, 3.1)], -0.05, 0.115)
    # -y の面（窓 3 つと通用口）と、綱の来る -x の妻（窓 2 つ・通用口・丸窓）
    for k in range(n + 1):
        a = x0 + (x1 - x0) * k / n
        lo, hi = max(x0, a - 0.36), min(x1 - 0.2, a + 0.36)
        bs["brick"].prism("-y", y0, [(lo, 0.9), (hi, 0.9), (hi, H - 0.45), (lo, H - 0.45)], -0.02, 0.17)
    for lo, hi in ((y0 - 0.17, y0 + 0.36), (y1 - 0.56, y1 - 0.2)):
        bs["brick"].prism("-x", x0, [(lo, 0.9), (hi, 0.9), (hi, H - 0.45), (lo, H - 0.45)], -0.02, 0.17)
    bs["coping"].prism("-y", y0, [(x0 - 0.24, H - 0.45), (x1 - 0.27, H - 0.45), (x1 - 0.27, H - 0.12), (x0 - 0.24, H - 0.12)], -0.02, 0.24)
    bs["coping"].prism("-x", x0, [(y0 + 0.03, H - 0.45), (y1 - 0.27, H - 0.45), (y1 - 0.27, H - 0.12), (y0 + 0.03, H - 0.12)], -0.02, 0.23)
    for k in (0, 2, 3):
        arch_window(bs, "-y", y0, x0 + (x1 - x0) * (k + 0.5) / n, 1.75, 1.7, 3.1, lit=k in (0, 2))
    for a in (y0 + 1.95, y1 - 1.95):
        arch_window(bs, "-x", x0, a, 1.75, 1.55, 3.1, lit=a > ym)
    da = x0 + (x1 - x0) * 1.5 / n
    bs["brick_hi"].prism("-y", y0, arch(da, 0.5, 2.3, 3.75), -0.05, 0.05)
    bs["glass_hi"].prism("-y", y0, arch(da, 2.75, 1.5, 1.1), -0.05, 0.08)
    steel_door(P, "-y", y0 - 0.06, da, 1.4, 2.5, m["sash"], m["door"], m["glass_hi"], step=m["concrete"])
    steel_door(P, "-x", x0 - 0.06, ym, 1.4, 2.5, m["sash"], m["door"], m["glass_hi"], hood=m["trim"], step=m["concrete"])
    circ = [(ym + 0.55 * math.cos(2 * math.pi * k / 16), 6.55 + 0.55 * math.sin(2 * math.pi * k / 16)) for k in range(16)]
    circ2 = [(ym + (a - ym) * 1.5, 6.55 + (z - 6.55) * 1.5) for a, z in circ]
    bs["coping"].prism("+x", x1, circ2, -0.05, 0.06)
    bs["glass_lo"].prism("+x", x1, circ, -0.05, 0.09)
    bs["coping"].prism("-x", x0, circ2, -0.05, 0.06)
    bs["glass_lo"].prism("-x", x0, circ, -0.05, 0.09)
    for k, b in bs.items():
        b.done("wh_" + k, light_mat(m[k[:-4]], "warm") if k.endswith("_lit") else light_mat(m[k[:-4]], "floor") if k.endswith("_bar") else m[k], P)
    # 屋根（波板）と、妻の笠石・棟
    for ye in (y0, y1):
        e = ye + (-0.35 if ye == y0 else 0.35)
        zE = H - 0.13
        plate("wh_rb", "x", x0 + 0.05, x1 - 0.05, e, zE, ym, R + 0.02, 0.0, 0.12, m["slate"], P)
        roof_sheet("wh_rw", "x", x0 + 0.05, x1 - 0.05, e, zE, ym, R + 0.02, 0.13, 0.75, 0.08, m["slate"], P)
        roof_snow("sn_wh", "x", x0 + 0.24, x1 - 0.24, e, zE, ym, R + 0.02, m, P, 0.21)
        for xa, xb in ((x0 - 0.12, x0 + 0.26), (x1 - 0.26, x1 + 0.12)):
            d = 0.012 if ye == y0 else 0.0
            plate("wh_cope", "x", xa + d, xb - d, e, zE, ym, R + 0.02, -0.12, 0.40, m["coping"], P)
    if "snow" not in m:
        box("wh_ridge", x0 + 0.27, x1 - 0.27, ym - 0.28, ym + 0.28, R + 0.05, R + 0.30, m["trim"], parent=P)
    gutter("x", x0, x1, y1 + 0.45, H - 0.12, m["trim"], P)
    gutter("x", x0, x1 - 0.5, y0 - 0.4, H - 0.34, m["trim"], P)   # 配置 0 で屋根の軒の上に出ないよう、少し低い
    for vx in (34.3, 37.2):
        ventilator(P, vx, ym + 2.4, R - 1.05, m["trim"], m["coping"], m["dark"], r=0.5, h=0.75)
    # 綱の口（屋根の櫓の側の小さな小屋。綱はその向こうの面から入る）
    hx0, hx1, hy0, hy1, hz = x0 + 0.35, x0 + 3.9, 11.7, 16.3, 9.45
    hb = Batch()                          # 上の面は屋根の勾配に合わせて斜め（平らだと軒の側で屋根を突き抜ける）
    hb.convex([(x, y, z) for x, zt in ((hx0, hz + 0.2), (hx1, hz - 0.52)) for y in (hy0, hy1) for z in (6.0, zt)],
              [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)])
    hb.done("hood", m["clad"], P)
    wall_sheet("hood_sy", P, "+y", hy1, hx0, hx1, 6.4, hz - 0.5, 0.01, 0.6, 0.07, m["clad"])
    wall_sheet("hood_sx", P, "+x", hx1, hy0, hy1, 6.9, hz - 0.5, 0.01, 0.6, 0.07, m["clad"])
    plate("hood_r", "y", hy0 - 0.25, hy1 + 0.25, hx1 + 0.3, hz - 0.55, hx0 - 0.25, hz + 0.32, 0.0, 0.12, m["clad_roof"], P)
    roof_sheet("hood_rw", "y", hy0 - 0.25, hy1 + 0.25, hx1 + 0.3, hz - 0.55, hx0 - 0.25, hz + 0.32, 0.13, 0.75, 0.07, m["clad_roof"], P)
    roof_snow("sn_hood", "y", hy0 - 0.2, hy1 + 0.2, hx1 + 0.3, hz - 0.55, hx0 - 0.25, hz + 0.32, m, P, 0.20, ridge=False)


# ---------- 線路・貨車・炭車 ----------
def track(P, m, x0, x1, y, gauge=1.5, sl=2.7, pitch=1.3, bed=True, z=Z0):
    if bed:
        b = Batch()
        b.frustum((x0 - 0.6, x1 + 0.6, y - sl / 2 - 0.7, y + sl / 2 + 0.7), z - 0.02, (x0 - 0.2, x1 + 0.2, y - sl / 2 - 0.2, y + sl / 2 + 0.2), z + 0.22)
        b.done("bed", m["ballast"], P)
        z += 0.2
    s = Batch()
    n = round((x1 - x0) / pitch)
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n
        s.box(x - 0.24, x + 0.24, y - sl / 2, y + sl / 2, z - 0.05, z + 0.11)
    s.done("sleepers", m["sleeper"], P)
    r = Batch()
    for sy in (-gauge / 2, gauge / 2):
        r.box(x0 - 0.1, x1 + 0.1, y + sy - 0.09, y + sy + 0.09, z + 0.1, z + 0.28)
    r.done("rails", m["rail"], P)
    return z + 0.28


def wagon(P, m, x0, x1, y, zr, fill, seed):
    """無蓋の石炭車（長さ約 8m）。縦のリブ・上の縁・下の台枠・車輪・石炭"""
    w, zb, zt = 1.4, zr + 0.95, zr + 2.75
    f = Batch()
    f.box(x0 + 0.1, x1 - 0.1, y - 1.05, y + 1.05, zb - 0.32, zb)
    for x in (x0 - 0.25, x1 + 0.05):
        f.box(x, x + 0.2, y - 0.2, y + 0.2, zb - 0.3, zb - 0.05)
    f.done("wg_frame", m["dark"], P)
    b = Batch()
    t = 0.14
    b.box(x0, x1, y + w - t, y + w, zb, zt)
    b.box(x0, x1, y - w, y - w + t, zb, zt)
    b.box(x0, x0 + t, y - w + t, y + w - t, zb, zt - 0.01)
    b.box(x1 - t, x1, y - w + t, y + w - t, zb, zt - 0.01)
    n = 6
    for k in range(n + 1):
        x = x0 + 0.1 + (x1 - x0 - 0.2) * k / n
        b.box(x - 0.09, x + 0.09, y + w - 0.01, y + w + 0.1, zb + 0.02, zt - 0.17)
        b.box(x - 0.09, x + 0.09, y - w - 0.1, y - w + 0.01, zb + 0.02, zt - 0.17)
    for yy in (y - 0.5, y + 0.5):
        b.box(x1 - 0.01, x1 + 0.09, yy - 0.09, yy + 0.09, zb + 0.02, zt - 0.17)
        b.box(x0 - 0.09, x0 + 0.01, yy - 0.09, yy + 0.09, zb + 0.02, zt - 0.17)
    b.box(x0 - 0.06, x1 + 0.1, y + w - 0.05, y + w + 0.12, zt - 0.18, zt + 0.03)
    b.box(x1 - 0.05, x1 + 0.11, y - w, y + w - 0.06, zt - 0.17, zt + 0.02)
    b.done("wg_body", m["wagon"], P)
    for x in (x0 + 1.2, x0 + 2.6, x1 - 2.6, x1 - 1.2):
        for sy in (-0.8, 0.8):
            cyl("wheel", x, y + sy, zr + 0.42, 0.44, 0.16, "y", m["steel"], verts=16, parent=P)

    def h(px, py):
        u = min(px - x0, x1 - px) / 1.5
        v = (w - abs(py - y)) / 1.2
        e = min(1, max(0, u)) ** 0.7 * min(1, max(0, v)) ** 0.7
        return 0.05 + fill * e + 0.22 * noise.noise(Vector((px * 1.3, py * 1.3, seed)))
    coal_heap(P, "wg_coal", h, x0 + 0.1, x1 - 0.1, y - w + 0.1, y + w - 0.1, zt - 0.35, 0.22, m["coal"])
    heap_lumps(P, m, h, x0 + 0.45, x1 - 0.45, y - w + 0.45, y + w - 0.45, zt - 0.35, 44, int(seed) * 10, 0.13, 0.27)


def tubs(P, m, xs, y, zr):
    """坑内の炭車（長さ 1.9m）。下がすぼんだ箱と、山盛りの石炭"""
    b, w, c = Batch(), Batch(), Batch()
    for x in xs:
        b.frustum((x - 0.7, x + 0.7, y - 0.45, y + 0.45), zr + 0.35, (x - 0.95, x + 0.95, y - 0.75, y + 0.75), zr + 1.35)
        c.frustum((x - 0.84, x + 0.84, y - 0.64, y + 0.64), zr + 1.33, (x - 0.35, x + 0.35, y - 0.22, y + 0.22), zr + 1.68)
        w.box(x - 0.85, x + 0.85, y - 0.42, y + 0.42, zr + 0.1, zr + 0.36)
        heap_lumps(P, m, lambda px, py, x=x: 0.33 * (1 - max(0.0, max(abs(px - x) - 0.35, 0) / 0.49, max(abs(py - y) - 0.22, 0) / 0.42)),
                   x - 0.62, x + 0.62, y - 0.45, y + 0.45, zr + 1.34, 9, int(x * 10), 0.12, 0.22)
    b.done("tub", m["tub"], P)
    c.done("tub_coal", m["coal"], P)
    w.done("tub_frame", m["dark"], P)


# ---------- まわりの物 ----------
def lamp_house(P, m):
    """詰所（安全灯と着替えの小屋）。漆喰の壁・波板の切妻"""
    x0, x1, y0, y1, H, R = 1.8, 7.6, 4.6, 15.4, 3.5, 4.9
    box("lh_plinth", x0 - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05, Z0, 0.6, m["concrete"], parent=P)
    box("lh_wall", x0, x1, y0, y1, 0.55, H, m["plaster"], parent=P)
    gable("lh_gable", "y", y0 + 0.012, y1 - 0.012, x0, x1, H - 0.01, R, m["plaster"], P)
    xm = (x0 + x1) / 2
    for xe in (x0, x1):
        e = xe + (-0.35 if xe == x0 else 0.35)
        plate("lh_rb", "y", y0 - 0.25, y1 + 0.3, e, H - 0.15, xm, R, 0.0, 0.1, m["slate"], P)
        roof_sheet("lh_rw", "y", y0 - 0.25, y1 + 0.3, e, H - 0.15, xm, R, 0.11, 0.75, 0.08, m["slate"], P)
        roof_snow("sn_lh", "y", y0 - 0.2, y1 + 0.25, e, H - 0.15, xm, R, m, P, 0.19)
    if "snow" not in m:
        box("lh_ridge", xm - 0.22, xm + 0.22, y0 - 0.27, y1 + 0.32, R + 0.03, R + 0.23, m["trim"], parent=P)
    for a in (y0 + 1.6, y0 + 4.0, y0 + 8.9):
        lit_window(P, "warm", "+x", x1, a, 1.5, 1.4, 1.3, 2, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["coping"])
    steel_door(P, "+x", x1, y0 + 6.5, 1.0, 2.2, m["sash"], m["door"], m["glass_hi"], hood=m["trim"], step=m["concrete"])
    lit_window(P, "warm", "+y", y1, xm, 1.5, 2.2, 1.3, 3, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["coping"])
    # -x の面（窓 4 つ）と -y の妻（通用口と窓）
    for a, lit in ((y0 + 1.6, "warm"), (y0 + 4.1, None), (y0 + 6.6, "warm"), (y0 + 9.1, "warm")):
        lit_window(P, lit, "-x", x0, a, 1.5, 1.4, 1.3, 2, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["coping"])
    steel_door(P, "-y", y0, x0 + 1.5, 1.0, 2.2, m["sash"], m["door"], m["glass_hi"], hood=m["trim"], step=m["concrete"])
    lit_window(P, "warm", "-y", y0, x0 + 3.8, 1.5, 1.8, 1.3, 2, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["coping"])


def back_yard(P, m):
    """巻上げ小屋の裏の置き場（配置 0 では小屋に隠れる）。綱の巻き枠 2 つと、予備の枕木"""
    y = 6.3
    for x in (33.9, 35.9):
        for d in (-0.5, 0.5):
            cyl("reel", x, y + d, Z0 + 0.85, 0.85, 0.14, "y", m["bark"][1], verts=24, parent=P)
        cyl("reel_rope", x, y, Z0 + 0.85, 0.62, 0.86, "y", m["rope"], verts=20, parent=P)
        cyl("reel_hub", x, y, Z0 + 0.85, 0.16, 1.24, "y", m["steel"], verts=12, parent=P)
    sleeper_stack(P, m, 27.6, 5.0)


def props(P, m, x0, x1, y0, n, rows, r=0.27, seed=3):
    """坑木の束（切りそろえた細い丸太）"""
    rnd = random.Random(seed)
    for lv in range(rows):
        for i in range(n - lv):
            y = y0 + r + (i + lv / 2) * 2 * r
            z = Z0 + 0.22 + r + lv * r * 1.74
            e = x1 + rnd.uniform(-0.12, 0.12)
            cyl("prop", (x0 + e) / 2, y, z, r * 0.98, e - x0, "x", m["bark"][rnd.randrange(3)], verts=10, parent=P)
            cyl("propcut", e + 0.01, y, z, r * 0.82, 0.05, "x", m["cut"], verts=10, parent=P)
    b = Batch()
    for x in (x0 + 0.6, x1 - 0.7):
        b.box(x - 0.15, x + 0.15, y0 - 0.1, y0 + n * 2 * r + 0.1, Z0, Z0 + 0.23)
    for x in (x0 + 0.6, x1 - 0.7):        # 端の止め杭
        for y in (y0 - 0.12, y0 + n * 2 * r + 0.12):
            b.box(x - 0.1, x + 0.1, y - 0.1, y + 0.1, Z0, Z0 + 0.3 + rows * r * 1.5)
    b.done("prop_rack", m["sleeper"], P)


def sleeper_stack(P, m, x, y):
    """予備の枕木の井桁積み（線路の手前）"""
    b = Batch()
    for lv in range(4):
        z = Z0 + lv * 0.27
        for k in range(5):
            if lv % 2:
                b.box(x + 0.02, x + 2.58, y + 0.03 + k * 0.56, y + 0.33 + k * 0.56, z, z + 0.262)
            else:
                b.box(x + k * 0.56, x + 0.32 + k * 0.56, y, y + 2.6, z, z + 0.262)
    b.done("sleeper_stack", m["sleeper"], P)


def truck(P, m, x, y):
    """石炭を積んだダンプ（長さ 6.6m。前は +x）"""
    z = Z0 + 0.03
    d = Batch()
    d.box(x, x + 6.3, y - 0.75, y + 0.75, z + 0.62, z + 0.95)
    d.done("tk_frame", m["dark"], P)
    for wx in (x + 1.0, x + 2.2, x + 5.3):
        for sy in (-0.98, 0.98):
            cyl("tk_wheel", wx, y + sy, z + 0.48, 0.48, 0.4, "y", m["dark"], verts=16, parent=P)
    b = Batch()
    b.frustum((x - 0.1, x + 4.0, y - 1.1, y + 1.1), z + 0.98, (x - 0.35, x + 4.15, y - 1.28, y + 1.28), z + 2.1)
    b.done("tk_bed", m["tub"], P)

    def h(px, py):
        e = min(1, max(0, min(px - x + 0.2, x + 4.0 - px) / 1.6)) * min(1, max(0, (1.14 - abs(py - y)) / 1.0))
        return 0.04 + 0.75 * e ** 0.7 + 0.2 * noise.noise(Vector((px * 1.6, py * 1.6, 5.0)))
    coal_heap(P, "tk_coal", h, x - 0.2, x + 4.0, y - 1.14, y + 1.14, z + 2.06, 0.2, m["coal"])
    heap_lumps(P, m, h, x + 0.15, x + 3.65, y - 0.8, y + 0.8, z + 2.06, 24, 500, 0.13, 0.27)
    r = Batch()                            # 荷台の縦のリブ
    for k in range(5):
        a = x + 0.05 + k * 0.95
        r.bar((a, y + 1.12, z + 1.0), (a, y + 1.31, z + 2.1), 0.14, 0.12)
        r.bar((a, y - 1.12, z + 1.0), (a, y - 1.31, z + 2.08), 0.14, 0.12)
    r.done("tk_rib", m["steel"], P)
    box("tk_cab", x + 4.4, x + 6.1, y - 1.15, y + 1.15, z + 0.7, z + 2.5, m["cab"], bevel=0.12, parent=P)
    box("tk_hood", x + 6.05, x + 6.6, y - 1.0, y + 1.0, z + 0.7, z + 1.5, m["cab"], bevel=0.1, parent=P)
    box("tk_ws", x + 6.02, x + 6.13, y - 0.95, y + 0.95, z + 1.6, z + 2.25, m["glass_lo"], parent=P)
    box("tk_sw", x + 4.75, x + 5.85, y + 1.08, y + 1.17, z + 1.6, z + 2.25, m["glass_lo"], parent=P)
    box("tk_sw2", x + 4.75, x + 5.85, y - 1.17, y - 1.08, z + 1.6, z + 2.25, m["glass_lo"], parent=P)


def lamps(P):
    """夜の作業灯 6 つと、配置 1〜3 で手前に来る通用口の 3 つ。櫓の頭の床の手すり（手前の 2 辺に 1 つずつ）と、人の出入りと積み下ろしのある所だけに置く。
    縮小では 1 つが区画 1 つに太るので、近くに並べない（櫓の頭の並びと控え脚の灯は、1/4・1/8 で塊と点線になった。#1004）"""
    zr = DECK_Z + 1.35
    work_lamp(P, 12.6, 17.25, zr)                        # 櫓の頭の床
    work_lamp(P, 18.38, 12.6, zr)
    work_lamp(P, 18.7, 15.8, 3.72)                       # 坑口の建屋の軒先
    work_lamp(P, 8.6, LOAD[3] + 0.3, 6.35)               # 貨車へ落とすシュートの付け根の上
    work_lamp(P, LOAD[1] + 0.3, LOAD[3] - 3.1, 7.1)      # 外階段の戸の上
    work_lamp(P, PILE[0] - 0.5, BOOM_Y + 1.05, 9.85)     # 石炭の山の上（コンベヤーの先）
    work_lamp(P, 13.4, 9.1, 3.1)                         # 坑口の建屋の裏の通用口
    work_lamp(P, 17.2, LOAD[2] - 0.12, 3.3)              # 積込み小屋の下の階の通用口
    work_lamp(P, HOUSE[0] - 0.2, 14.0, 3.5)              # 巻上げ小屋の、櫓の側の通用口


def build(variant):
    variant, layout = split_layout(variant)
    season, _, part = variant.partition("_")
    phase = None if part == "base" else int(part[1:] or 0)
    P = site("mine", S / 2, S / 2)
    m = materials(P)
    if season == "winter":
        winter_materials(P, m)
    box("ground", 0, S, 0, S, 0, Z0, m["ground"], parent=P)
    # 道（トラックの通り道。巻上げ小屋の前から東の縁へ）と、巻上げ小屋・櫓の土間
    box("road", 30.8, S, 20.9, 24.9, Z0, Z0 + 0.03, m["asphalt"], parent=P)
    box("apron", 40.1, 44.2, 9.2, 20.9, Z0, Z0 + 0.04, m["apron"], parent=P)
    headframe(P, m, phase, layout)
    winding_house(P, m)
    gallery(P, m)
    loading_house(P, m)
    boom(P, m)
    coal_pile(P, m)
    zr = track(P, m, 2.4, 50.2, TRACK_Y)
    wagon(P, m, 4.6, 12.6, TRACK_Y, zr, 0.35, 1.0)
    wagon(P, m, 13.4, 21.4, TRACK_Y, zr, 0.75, 2.0)
    wagon(P, m, 22.2, 30.2, TRACK_Y, zr, 0.75, 3.0)
    zt = track(P, m, 17.6, 29.4, 22.4, gauge=0.8, sl=1.5, pitch=1.0, bed=False)
    tubs(P, m, (19.2, 21.3, 23.4, 25.5), 22.4, zt)
    for x in (2.0, 50.6):                  # 車止め
        for sy in (-0.75, 0.75):
            box("stop_post", x - 0.22, x + 0.22, TRACK_Y + sy - 0.2, TRACK_Y + sy + 0.2, Z0 + 0.2, 1.75, m["sleeper"], parent=P)
        box("stop_beam", x - 0.3, x + 0.3, TRACK_Y - 1.35, TRACK_Y + 1.35, 1.15, 1.6, m["tower"], parent=P)
    lamp_house(P, m)
    lamps(P)
    props(P, m, 46.0, 50.6, 3.4, 8, 4, seed=3)
    props(P, m, 46.0, 50.6, 9.2, 7, 3, seed=4)
    box("tr_pad", 45.3, 51.3, 14.2, 19.2, Z0, 0.32, m["concrete"], parent=P)
    transformer(P, 48.3, 16.7, m["trans"], m["trans"], m["porc"], m["steel"])
    for x in (6.0, 9.6):
        sleeper_stack(P, m, x, 49.4)
    back_yard(P, m)
    truck(P, m, 36.0, 23.0)
    return turn_site(P, layout)
