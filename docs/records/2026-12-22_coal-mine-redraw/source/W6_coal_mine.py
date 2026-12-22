"""炭鉱（pak256_coal_mine）の Blender モデルの案 W6。MIT License。

2x2 タイル（52.8m 四方）の立坑の炭鉱。夏だけ。描くのは render_coal_mine.py。
座標は敷地の北の角が原点（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）。site() が敷地の中心を原点に移す。

石炭の流れ: 立坑の櫓 → 坑口の建屋 → 覆いつきのコンベヤー → 積込み小屋（選炭と漏斗）→ 下の線路の貨車。
余りは、積込み小屋の右の桁のコンベヤーから石炭の山へ落とす。
材質は手続きだけ（写真・質感の画像は使わない）。共有の部品は読むだけで変えない。
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector, noise

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "blender"))
from parts_industry import (G, beam, bmat, box, cyl, ground_mat, ladder, mat, mesh_obj,  # noqa: E402
                            seg_cyl, site, wbox, weather)
from parts import _make_consistent  # noqa: E402
from parts_industrial import (downpipe, gutter, plate, roller_shutter, roof_sheet, steel_door, steel_window,  # noqa: E402
                              stripe)
from parts_town_a import cone, ventilator  # noqa: E402

CELL = 512
ORIGIN_Y = 256
VARIANTS = ("summer",)
S = 52.8
TILES = (S / 2, S / 2, 2, 2)
GR = 0.2                                 # 地面の高さ

# 櫓
TOWER_B = (11.6, 18.2, 10.6, 17.4)       # 脚の下（x0, x1, y0, y1）
TOWER_T = (12.6, 18.2, 11.4, 16.6)       # 脚の上
DECK = 12.7                              # 滑車の台
WHEEL_R = 2.0
WHEEL_X, WHEEL_Z = 15.6, 17.0 - WHEEL_R - 0.02
WHEEL_Y = (12.7, 15.3)
STAY_X = 25.0                            # 斜めの控えの脚の下
SHAFT = (9.0, 20.4, 8.8, 19.0)           # 坑口の建屋
# 巻上げ小屋
WIND = (28.0, 41.5, 7.0, 19.0)
WIND_E, WIND_R = 6.2, 8.6                # 軒・棟
# 積込み小屋
TIP = (7.5, 29.0, 32.0, 45.8)
TIP_BAY = 40.2                           # ここより手前は脚の上（下を貨車が通る）
TIP_F, TIP_E, TIP_R = 4.9, 7.9, 9.7      # 床・軒・棟
TRACK_Y = 43.2
ROAD = (47.0, 51.4)
PILE = (43.0, 32.0, 8.6, 7.6, 6.5)       # 石炭の山の中心・半径・高さ


# ---------- 小さな部品 ----------
def poly(name, P, pts, m, smooth=False):
    """(頂点の並び, 面) からメッシュ"""
    o = mesh_obj(name, [G(*p) for p in pts[0]], pts[1], m, P)
    _make_consistent(o)
    if smooth:
        for f in o.data.polygons:
            f.use_smooth = True
    return o


def extrude(name, P, axis, a0, a1, prof, m):
    """断面 prof（(b, z) の並び。凸でなくてもよい）を axis の向きに a0〜a1 まで伸ばした塊"""
    n = len(prof)
    v = [((a, b, z) if axis == "x" else (b, a, z)) for a in (a0, a1) for b, z in prof]
    f = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return poly(name, P, (v, f), m)


def bar(name, P, a, b, t, m, t2=None):
    """2 点を結ぶ四角い鋼材（中心線が a-b。太さ t）。立った材にも使える"""
    A, B = Vector(G(*a)), Vector(G(*b))
    d = B - A
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = (t, t2 or t, d.length)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    o.location = (A + B) / 2
    o.data.materials.append(m)
    o.parent = P
    return o


def lerp(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def arch_pts(w, h, n=10):
    """上が半円のアーチの輪郭（中心 0、下端 0）"""
    r = w / 2
    pts = [(-r, 0.0), (r, 0.0)]
    pts += [(r * math.cos(math.pi * k / n), h - r + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    return pts


def arch_window(P, side, p, a, z, w, h, frame, glass, sky, trim, sill):
    """アーチの高い窓。白っぽい迫石の縁・枠・ガラス・桟"""
    def panel(nm, ww, hh, zz, d0, d1, m):
        prof = [(a + q, zz + s) for q, s in arch_pts(ww, hh)]
        n = len(prof)
        if side == "+y":
            v = [(b, p + d, q) for d in (d0, d1) for b, q in prof]
        else:
            v = [(p + d, b, q) for d in (d0, d1) for b, q in prof]
        f = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
        f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        poly(nm, P, (v, f), m)
    panel("arch_trim", w + 0.75, h + 0.38, z, -0.1, 0.06, trim)
    panel("arch_frame", w + 0.24, h + 0.12, z, -0.1, 0.09, frame)
    panel("arch_glass", w, h, z + 0.1, -0.1, 0.11, glass)
    wbox(P, side, p, a - w / 2 + 0.02, a + w / 2 - 0.02, 0.0, 0.118, z + h * 0.55, z + h * 0.72, sky, name="arch_sky")
    wbox(P, side, p, a - 0.06, a + 0.06, 0.0, 0.15, z + 0.1, z + h, frame, name="arch_mid")
    for k in (0.36, 0.72):
        wbox(P, side, p, a - w / 2, a + w / 2, 0.0, 0.14, z + h * k - 0.05, z + h * k + 0.05, frame, name="arch_bar")
    wbox(P, side, p, a - w / 2 - 0.35, a + w / 2 + 0.35, 0.0, 0.24, z - 0.2, z, sill, name="arch_sill")


def handrail(P, pts, m, h=1.05, t=0.13, posts=1.9):
    """手すり（上の横材と柱だけ。太さは等倍で約 1px）"""
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        L = math.dist(a, b)
        bar("hr_top", P, (a[0], a[1], a[2] + h), (b[0], b[1], b[2] + h), t, m)
        n = max(1, round(L / posts))
        for k in range(1 if i else 0, n + 1):     # 角の柱は 1 本だけ（同じ面で重ねると黒くなる）
            q = lerp(a, b, k / n)
            bar("hr_post", P, q, (q[0], q[1], q[2] + h - t * 0.4), t - 0.02, m)


def coal_lumps(P, pts, m, seed, r0=0.18, r1=0.42):
    """石炭の塊（面の荒い小さな石）を 1 つのメッシュにまとめて散らす"""
    rnd = random.Random(seed)
    v, f = [], []
    for x, y, z in pts:
        r = rnd.uniform(r0, r1)
        b = len(v)
        ang = rnd.uniform(0, math.pi)
        for dx, dy, dz in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0.1, 0.1, 0.8), (0, 0, -0.6)):
            k = r * rnd.uniform(0.75, 1.15)
            v.append((x + k * (dx * math.cos(ang) - dy * math.sin(ang)), y + k * (dx * math.sin(ang) + dy * math.cos(ang)),
                      z + k * dz))
        for i in range(4):
            j = (i + 1) % 4
            f += [(b + i, b + j, b + 4), (b + j, b + i, b + 5)]
    return poly("lumps", P, (v, f), m)


# ---------- 材質 ----------
def dusty(m, P, spots, color=(0.05, 0.048, 0.047)):
    """材質 m の基本色に、場所の決まった炭の粉を混ぜる。縁は細かいむらで崩す（半透明の板を重ねない）"""
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    lk = next(k for k in L if k.to_socket == b.inputs["Base Color"])
    cur = lk.from_socket
    L.remove(lk)

    def op(kind, a, c, clamp=False):
        n = N.new("ShaderNodeMath")
        n.operation, n.use_clamp = kind, clamp
        for i, q in enumerate((a, c)):
            if isinstance(q, (int, float)):
                n.inputs[i].default_value = q
            else:
                L.new(q, n.inputs[i])
        return n.outputs[0]
    tc = N.new("ShaderNodeTexCoord")
    tc.object = P
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    total = None
    for x, y, rx, ry, amt in spots:
        dx = op("DIVIDE", op("SUBTRACT", sep.outputs["X"], x), rx)       # 親の座標は敷地の座標（y は符号が逆）
        dy = op("DIVIDE", op("ADD", sep.outputs["Y"], y), ry)
        d = op("SQRT", op("ADD", op("MULTIPLY", dx, dx), op("MULTIPLY", dy, dy)), 0)
        f = op("MULTIPLY", op("MULTIPLY", op("SUBTRACT", 1.0, d), 2.2, True), amt)
        total = f if total is None else op("MAXIMUM", total, f)
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.55
    nz.inputs["Detail"].default_value = 6
    nz.inputs["Roughness"].default_value = 0.65
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    brk = op("MULTIPLY", op("SUBTRACT", nz.outputs["Fac"], 0.24), 3.0, True)
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    L.new(op("MULTIPLY", total, brk), mx.inputs["Factor"])
    L.new(cur, mx.inputs["A"])
    mx.inputs["B"].default_value = (*color, 1)
    L.new(mx.outputs["Result"], b.inputs["Base Color"])


def materials(P):
    m = {}

    def add(k, color, **kw):
        m[k] = bmat("cm_" + k, color, P, **kw)
        return m[k]

    m["ground"] = ground_mat("cm_ground", (0.30, 0.26, 0.205), P)
    weather(m["ground"], P, (0.15, 0.135, 0.115), 0.4, scale=0.25, lo=0.45, hi=0.68)
    # 炭の粉: 山・積込み小屋の下・坑口の前（中心 x・y・半径 x・y・濃さ）
    dusty(m["ground"], P, ((43.0, 32.0, 13.0, 11.5, 0.95), (22.0, 43.0, 25.0, 5.5, 0.75), (26.0, 27.0, 11.0, 9.0, 0.5)))
    add("road", (0.20, 0.185, 0.165), rough=0.95, noise=(1.0, 0.07), noise2=(0.35, 0.08, 0.35, 0.65), bump=(35, 0.25))
    # 積込みの所の粉と、わだち 2 本（縁のぼけた薄い帯）
    dusty(m["road"], P, ((20.0, 49.2, 11.0, 3.2, 0.8), (26.4, 48.2, 60.0, 0.75, 0.42), (26.4, 50.2, 60.0, 0.75, 0.42)))
    add("ballast", (0.17, 0.16, 0.15), rough=0.95, noise=(5, 0.18), bump=(26, 0.5))
    add("conc", (0.33, 0.32, 0.295), rough=0.93, spec=0.15, noise=(4, 0.08), bump=(55, 0.2), streak=(1.2, 0.12, True))
    add("apron", (0.30, 0.29, 0.27), rough=0.93, spec=0.15, noise=(1.2, 0.07), noise2=(0.3, 0.07, 0.35, 0.65))
    add("brick", (0.43, 0.165, 0.10), rough=0.92, spec=0.12, noise=(2.2, 0.08), noise2=(0.6, 0.06, 0.35, 0.65),
        bump=(80, 0.3), streak=(1.4, 0.10, True), grime=(0.28, 0.3, 1.8))
    add("coping", (0.44, 0.41, 0.35), rough=0.82, noise=(3, 0.06), streak=(1.2, 0.15, True))
    add("roof", (0.115, 0.125, 0.14), rough=0.58, spec=0.36, noise=(0.9, 0.08))
    add("tin", (0.255, 0.285, 0.30), rough=0.62, spec=0.32, metal=0.1, noise=(1.2, 0.05))
    stripe(m["tin"], P, "xy", 1.05, 0.085)
    weather(m["tin"], P, (0.21, 0.095, 0.045), 0.42, scale=0.33, lo=0.52, hi=0.74, streak=0.5)
    add("tinroof", (0.135, 0.147, 0.158), rough=0.6, spec=0.33, noise=(1.0, 0.07))
    weather(m["tinroof"], P, (0.20, 0.09, 0.045), 0.55, scale=0.26, lo=0.5, hi=0.7)
    add("trim", (0.29, 0.30, 0.31), rough=0.5, spec=0.4)
    add("frame", (0.215, 0.285, 0.28), rough=0.55, metal=0.2, spec=0.35, noise=(1.6, 0.06))
    weather(m["frame"], P, (0.23, 0.10, 0.05), 0.5, scale=0.55, lo=0.5, hi=0.72)
    add("lattice", (0.185, 0.245, 0.24), rough=0.6, metal=0.2, spec=0.3)
    add("deck", (0.33, 0.31, 0.27), rough=0.85, spec=0.2, noise=(2.0, 0.08))
    add("sky", (0.30, 0.40, 0.46), rough=0.35, spec=0.4, noise=(4, 0.045))
    add("wheel", (0.42, 0.085, 0.045), rough=0.5, spec=0.35, noise=(2.0, 0.06))
    add("rope", (0.04, 0.04, 0.043), rough=0.7, spec=0.25)
    add("steel", (0.115, 0.135, 0.145), rough=0.56, metal=0.25, spec=0.32, noise=(2.0, 0.05))
    add("rail", (0.36, 0.35, 0.33), rough=0.4, metal=0.45, spec=0.4)
    add("handrail", (0.46, 0.38, 0.13), rough=0.55, spec=0.3)
    add("sleeper", (0.125, 0.085, 0.055), rough=0.9, noise=(3, 0.15))
    add("sash", (0.17, 0.21, 0.20), rough=0.45, metal=0.4)
    add("glass_lo", (0.06, 0.09, 0.12), rough=0.08)
    add("glass_hi", (0.18, 0.24, 0.30), rough=0.08)
    add("door", (0.12, 0.17, 0.16), rough=0.5, metal=0.25)
    add("shutter", (0.115, 0.135, 0.155), rough=0.48, spec=0.42, noise=(3, 0.045))
    add("coal", (0.024, 0.023, 0.025), rough=0.62, spec=0.45, noise=(1.3, 0.25), bump=(5, 1.0))
    add("coal_hi", (0.034, 0.034, 0.037), rough=0.6, spec=0.4)
    add("wagon", (0.265, 0.095, 0.055), rough=0.7, spec=0.25, noise=(1.8, 0.09), streak=(1.6, 0.18, True))
    add("wagon2", (0.20, 0.205, 0.20), rough=0.7, spec=0.25, noise=(1.8, 0.09), streak=(1.6, 0.18, True))
    add("rib", (0.17, 0.065, 0.04), rough=0.7, spec=0.25)
    add("rib2", (0.12, 0.125, 0.125), rough=0.7, spec=0.25)
    add("plaster", (0.60, 0.55, 0.45), rough=0.86, noise=(1.5, 0.05), streak=(1.2, 0.08, True), grime=(0.25, 0.3, 1.3))
    add("prop", (0.38, 0.235, 0.115), rough=0.88, spec=0.14, noise=(2.4, 0.11), bump=(28, 0.2))
    add("propcut", (0.78, 0.56, 0.30), rough=0.87, spec=0.15, noise=(2.5, 0.07))
    add("wood", (0.27, 0.19, 0.11), rough=0.85, spec=0.15, noise=(2.2, 0.1))
    add("cab", (0.13, 0.25, 0.235), rough=0.45, spec=0.4)
    m["dark"] = mat("cm_dark", (0.02, 0.02, 0.022), rough=0.75)
    return m


# ---------- 建物 ----------
def ground(P, m):
    box("ground", 0, S, 0, S, 0, GR, m["ground"], parent=P)
    # 積出しの道
    box("road", 0.0, S, *ROAD, GR, GR + 0.03, m["road"], parent=P)
    # 巻上げ小屋の前の舗装
    box("apron", 26.4, 43.0, 5.6, 21.0, GR, GR + 0.08, m["apron"], parent=P)


def track(P, m, y, x0, x1, gauge=1.5, pitch=1.15, slp=2.7, bed=3.7, rw=0.2, z=GR):
    v = [(x, y + s * w, zz) for x in (x0, x1) for s, w, zz in ((-1, bed / 2, z), (-1, slp / 2 + 0.05, z + 0.16),
                                                              (1, slp / 2 + 0.05, z + 0.16), (1, bed / 2, z))]
    f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    poly("ballast", P, (v, f), m["ballast"])
    n = int((x1 - x0) / pitch)
    for k in range(n):
        x = x0 + (k + 0.5) * (x1 - x0) / n
        box("sleeper", x - 0.22, x + 0.22, y - slp / 2, y + slp / 2, z + 0.1, z + 0.24, m["sleeper"], parent=P)
    for s in (-1, 1):
        c = y + s * gauge / 2
        box("rail", x0 + 0.02, x1 - 0.02, c - rw / 2, c + rw / 2, z + 0.2, z + 0.42, m["rail"], parent=P)
    return z + 0.42


def load(P, m, x0, x1, y0, y1, z, h, seed):
    """積んだ石炭（縁で 0・中央で h の盛り上がり）"""
    nx, ny = 14, 6
    v, f = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, w = i / nx, j / ny
            e = min(1, min(u, 1 - u) * 5) * math.sin(math.pi * w) ** 0.6 if 0 < w < 1 else 0
            zz = z + h * e * (0.85 + 0.35 * noise.noise(Vector((u * 5 + seed, w * 2.5, 0.3))))
            v.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * w, zz))
    for j in range(ny):
        for i in range(nx):
            k = j * (nx + 1) + i
            f.append((k, k + nx + 1, k + nx + 2, k + 1))
    o = mesh_obj("load", [G(*p) for p in v], f, m["coal"], P)
    _make_consistent(o)


def wagon(P, m, x, y, z, seed, body="wagon", rib="rib", L=6.8, W=2.7, full=True):
    """石炭の貨車（2 軸の無蓋車）。x が中心、z はレールの上"""
    x0, x1, y0, y1 = x - L / 2, x + L / 2, y - W / 2, y + W / 2
    zb = z + 0.95
    zt = zb + 1.45
    for ax in (-1.9, 1.9):
        for s in (-1, 1):
            cyl("wh", x + ax, y + s * 0.85, z + 0.46, 0.46, 0.16, "y", m["steel"], verts=20, parent=P)
        for s in (-1,1):
            box("axlebox", x + ax - 0.28, x + ax + 0.28, y + s * 1.02 - 0.1, y + s * 1.02 + 0.1, z + 0.35, z + 0.8, m["dark"], parent=P)
    box("solebar", x0 + 0.03, x1 - 0.03, y0 + 0.22, y1 - 0.22, zb - 0.28, zb + 0.01, m["steel"], parent=P)
    for s, xe in ((-1, x0), (1, x1)):
        for dy in (-0.75, 0.75):
            cyl("buffer", xe + s * 0.22, y + dy, zb - 0.13, 0.17, 0.44, "x", m["steel"], verts=12, parent=P)
    t = 0.14
    box("w_floor", x0 + 0.02, x1 - 0.02, y0 + 0.02, y1 - 0.02, zb, zb + 0.14, m[body], parent=P)
    box("w_side", x0, x1, y1 - t, y1, zb, zt, m[body], parent=P)
    box("w_side", x0, x1, y0, y0 + t, zb, zt, m[body], parent=P)
    box("w_end", x0, x0 + t, y0 + t, y1 - t, zb, zt - 0.005, m[body], parent=P)
    box("w_end", x1 - t, x1, y0 + t, y1 - t, zb, zt - 0.005, m[body], parent=P)
    for k in range(5):     # 側の柱（中央の 2 本の間が戸）
        a = x0 + 0.12 + (L - 0.24) * k / 4
        box("w_rib", a - 0.11, a + 0.11, y1, y1 + 0.09, zb - 0.1, zt - 0.02, m[rib], parent=P)
    for dy in (-0.8, 0.8):
        box("w_ribx", x1, x1 + 0.09, y + dy - 0.1, y + dy + 0.1, zb - 0.1, zt - 0.02, m[rib], parent=P)
    box("w_rim", x0 - 0.03, x1 + 0.1, y1 - 0.02, y1 + 0.11, zt - 0.02, zt + 0.1, m[rib], parent=P)
    box("w_rimx", x1 - 0.02, x1 + 0.1, y0, y1 - 0.03, zt - 0.02, zt + 0.095, m[rib], parent=P)
    if full:
        load(P, m, x0 + t, x1 - t, y0 + t, y1 - t, zt - 0.15, 0.85, seed)
    else:
        box("w_in", x0 + t, x1 - t, y0 + t, y1 - t, zb + 0.14, zb + 0.3, m["coal"], parent=P)


def headframe(P, m):
    fr, lt = m["frame"], m["lattice"]
    bx0, bx1, by0, by1 = TOWER_B
    tx0, tx1, ty0, ty1 = TOWER_T
    zt = DECK - 0.35

    def leg(i, j, z):
        t = (z - GR) / (zt - GR)
        return ((bx0 + (tx0 - bx0) * t) if i == 0 else (bx1 + (tx1 - bx1) * t),
                (by0 + (ty0 - by0) * t) if j == 0 else (by1 + (ty1 - by1) * t), z)
    for i in (0, 1):
        for j in (0, 1):
            bar("leg", P, leg(i, j, GR), leg(i, j, zt), 0.42, fr)
    levels = (4.6, 7.4, 10.0, zt)
    faces = (((0, 1), (1, 1)), ((1, 0), (1, 1)), ((0, 0), (1, 0)), ((0, 0), (0, 1)))
    for n, z in enumerate(levels):
        for (a, b) in faces:
            bar("hor", P, leg(*a, z), leg(*b, z), 0.28, fr)
            if n < 3:      # 筋かい（手前の 2 面だけ X。奥の面は省き、重なって網にならないようにする）
                z2 = levels[n + 1]
                front = (a, b) in faces[:2]
                if front:
                    bar("dia", P, leg(*a, z), leg(*b, z2), 0.19, lt)
                    bar("dia", P, leg(*b, z), leg(*a, z2), 0.16, lt)
    # 斜めの控えの脚（巻上げ小屋の側。綱の引きを受ける）
    for y, yb in ((ty0, by0 - 0.4), (ty1, by1 + 0.4)):
        bar("stay", P, (tx1 + 0.1, y, zt), (STAY_X, yb, GR + 0.3), 0.46, fr)
        box("stayfoot", STAY_X - 0.8, STAY_X + 0.8, yb - 0.8, yb + 0.8, GR, GR + 0.75, m["conc"], parent=P)

    def st(j, t):
        a = (tx1 + 0.1, (ty0, ty1)[j], zt)
        b = (STAY_X, (by0 - 0.4, by1 + 0.4)[j], GR + 0.3)
        return lerp(a, b, t)
    ts = (0.26, 0.52, 0.78)
    for t in ts:
        bar("stay_h", P, st(0, t), st(1, t), 0.26, fr)
    for k, (t0, t1) in enumerate(((0.0, 0.26), (0.26, 0.52), (0.52, 0.78))):
        bar("stay_d", P, st(k % 2, t0), st(1 - k % 2, t1), 0.2, lt)
    # 控えと塔をつなぐ水平の材
    for j in (0, 1):
        t = (zt - 7.4) / (zt - GR - 0.3)
        bar("tie", P, leg(1, j, 7.4), st(j, t), 0.24, fr)
    # 滑車の台（縁の梁・床・手すり）
    dx0, dx1, dy0, dy1 = tx0 - 0.9, tx1 + 1.0, ty0 - 0.9, ty1 + 0.9
    box("deck", dx0, dx1, dy0, dy1, DECK - 0.36, DECK, fr, parent=P)
    box("deckfl", dx0 + 0.2, dx1 - 0.2, dy0 + 0.2, dy1 - 0.2, DECK, DECK + 0.03, m["deck"], parent=P)
    r = 0.1
    handrail(P, [(dx0 + r, dy1 - r, DECK), (dx1 - r, dy1 - r, DECK), (dx1 - r, dy0 + r, DECK)], m["handrail"], h=1.1, posts=2.4)
    # 滑車 2 つ（x-z の面で回る）と軸受の台
    for wy in WHEEL_Y:
        sheave(P, m, WHEEL_X, wy, WHEEL_Z)
        for s in (-1, 1):
            yb = wy + s * 0.62
            bar("bear", P, (WHEEL_X - 1.1, yb, DECK), (WHEEL_X, yb, WHEEL_Z), 0.24, fr)
            bar("bear", P, (WHEEL_X + 1.1, yb, DECK), (WHEEL_X, yb, WHEEL_Z), 0.24, fr)
            box("bearbox", WHEEL_X - 0.32, WHEEL_X + 0.32, yb - 0.16, yb + 0.16, WHEEL_Z - 0.25, WHEEL_Z + 0.25, fr, parent=P)
        ropes(P, m, wy)
    # 塔の中の案内の材と昇るかご（スキップ）
    box("skip", 12.95, 14.3, 13.2, 14.8, 7.9, 10.6, m["steel"], parent=P)
    # 梯子（手前の面の右寄り）
    x = tx1 - 1.3
    yy = by1 + 0.12
    for s in (-0.38, 0.38):
        bar("lad", P, (x + s, yy - 0.10, 5.2), (x + s, ty1 + 0.95, DECK), 0.12, m["handrail"])
    for k in range(9):
        t = (k + 0.5) / 9
        y = yy - 0.1 + (ty1 + 0.95 - yy + 0.1) * t
        z = 5.2 + (DECK - 5.2) * t
        box("rung", x - 0.38, x + 0.38, y - 0.05, y + 0.05, z - 0.06, z + 0.06, m["handrail"], parent=P)


def sheave(P, m, x, y, z):
    R, r = WHEEL_R - 0.17, 0.17
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=48, minor_segments=10)
    o = bpy.context.active_object
    o.name = "rim"
    o.scale = (1, 1, 1.35)
    o.rotation_euler = (math.radians(90), 0, 0)
    o.location = G(x, y, z)
    o.data.materials.append(m["wheel"])
    for f in o.data.polygons:
        f.use_smooth = True
    o.parent = P
    for k in range(6):
        a = math.pi * (k + 0.5) / 3
        bar("spoke", P, (x, y, z), (x + R * math.cos(a), y, z + R * math.sin(a)), 0.17, m["wheel"])
    cyl("hub", x, y, z, 0.38, 0.6, "y", m["wheel"], verts=20, parent=P)
    cyl("axle", x, y, z, 0.16, 1.7, "y", m["steel"], verts=14, parent=P)


def ropes(P, m, wy):
    r = 0.105
    # 立坑へ下がる綱
    cyl("rope_v", WHEEL_X - WHEEL_R + 0.08, wy, (WHEEL_Z + 4.0) / 2, r, WHEEL_Z - 4.0, "z", m["rope"], verts=8, parent=P)
    # 滑車の上の接点から、巻上げ小屋の屋根の口へ
    q = rope_port()
    dx, dz = q[0] - WHEEL_X, q[1] - WHEEL_Z
    d = math.hypot(dx, dz)
    a = math.atan2(dz, dx) + math.acos((WHEEL_R - 0.05) / d)
    t = (WHEEL_X + WHEEL_R * math.cos(a), wy, WHEEL_Z + WHEEL_R * math.sin(a))
    seg_cyl("rope", P, t, (q[0] + 0.3, wy, q[1]), r, m["rope"], verts=8)


def rope_port():
    """巻上げ小屋の綱の口（x, z）"""
    return WIND[0] + 1.3, WIND_R + 0.35


def shaft_house(P, m):
    """坑口の建屋（トタン）。塔の脚が屋根を抜ける"""
    x0, x1, y0, y1 = SHAFT
    zb, zf = 5.5, 4.6
    box("s_base", x0 - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05, GR, 0.9, m["conc"], parent=P)
    extrude("s_wall", P, "x", x0, x1, [(y0, 0.85), (y1, 0.85), (y1, zf), (y0, zb)], m["tin"])
    plate("s_roofb", "x", x0 - 0.25, x1 + 0.25, y1 + 0.35, zf, y0 - 0.2, zb + 0.05, 0.0, 0.1, m["tinroof"], P)
    roof_sheet("s_roof", "x", x0 - 0.25, x1 + 0.25, y1 + 0.35, zf, y0 - 0.2, zb + 0.05, 0.11, 0.75, 0.08, m["tinroof"], P)
    gutter("x", x0 - 0.2, x1 + 0.2, y1 + 0.45, zf - 0.02, m["trim"], P)
    for a in (x0 + 0.15, x1 - 0.15):
        wbox(P, "+y", y1, a - 0.18, a + 0.18, 0.0, 0.12, 0.9, zf - 0.05, m["steel"], name="corner")
    wbox(P, "+x", x1, y0 + 0.02, y0 + 0.36, 0.0, 0.12, 0.9, zb - 0.1, m["steel"], name="corner")
    steel_window(P, "+y", y1, x0 + 2.0, 2.0, 2.2, 1.4, 3, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["coping"])
    steel_window(P, "+x", x1, y0 + 2.2, 2.2, 2.2, 1.5, 3, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["coping"])
    roller_shutter(P, "+x", x1, y0 + 6.6, 3.4, 3.2, m["shutter"], m["trim"], m["trim"], m["dark"], period=0.55, amp=0.05)


def gallery(P, m, a, b, w, h, supports, windows=True):
    """覆いつきのコンベヤー（y の向きに上る）。a・b は底の中心の線"""
    beam("gal", P, a, b, w, h, m["tin"])
    a2 = (a[0], a[1], a[2] + h)
    b2 = (b[0], b[1], b[2] + h)
    beam("galroof", P, a2, b2, w + 0.45, 0.2, m["tinroof"])
    beam("galchord", P, (a[0] + w / 2 + 0.03, a[1], a[2] - 0.05), (b[0] + w / 2 + 0.03, b[1], b[2] - 0.05),
         0.16, 0.3, m["steel"])   # 下の弦の材（手前の側）
    if windows:
        n = 5
        for k in range(n):
            t = (k + 0.6) / (n + 0.2)
            c = lerp(a, b, t)
            d = lerp(a, b, t + 0.09)
            x = c[0] + w / 2 + 0.02
            beam("galwin", P, (x, c[1], c[2] + h * 0.45), (x, d[1], d[2] + h * 0.45), 0.1, h * 0.32, m["glass_hi"])
    for t in supports:
        c = lerp(a, b, t)
        for s in (-1, 1):
            bar("tre", P, (c[0] + s * (w / 2 + 0.5), c[1], GR), (c[0] + s * (w / 2 - 0.1), c[1], c[2]), 0.3, m["steel"])
        bar("tre_h", P, (c[0] - w / 2 - 0.2, c[1], c[2] * 0.55), (c[0] + w / 2 + 0.2, c[1], c[2] * 0.55), 0.22, m["steel"])


def winding_house(P, m):
    """巻上げ小屋（煉瓦。アーチの高い窓・切妻の屋根・綱の口）"""
    x0, x1, y0, y1 = WIND
    E, R = WIND_E, WIND_R
    ym = (y0 + y1) / 2
    br, cp = m["brick"], m["coping"]
    box("w_base", x0 - 0.08, x1 + 0.08, y0 - 0.08, y1 + 0.08, GR, 0.95, m["conc"], parent=P)
    extrude("w_wall", P, "x", x0, x1, [(y0, 0.9), (y1, 0.9), (y1, E), (ym, R), (y0, E)], br)
    # 付け柱と軒の帯
    n = 4
    for k in range(n + 1):
        a = x0 + (x1 - x0) * k / n
        lo, hi = max(x0, a - 0.32), min(x1 + (0.14 if k == n else 0), a + 0.32)
        wbox(P, "+y", y1, lo, hi, 0.0, 0.14, 0.95, E - 0.45, br, name="pil")
    wbox(P, "+y", y1, x0, x1 + 0.16, 0.0, 0.18, E - 0.5, E - 0.12, cp, name="corn")
    for a in (y0 + 0.3, y1 - 0.3):
        wbox(P, "+x", x1, a - 0.3, a + 0.3 if a < ym else y1, 0.0, 0.14, 0.95, E - 0.5, br, name="pil")
    wbox(P, "+x", x1, y0, y1, 0.0, 0.12, E - 0.5, E - 0.2, cp, name="corn")
    for k in range(n):
        a = x0 + (x1 - x0) * (k + 0.5) / n
        if k == 0:
            steel_door(P, "+y", y1, a, 1.3, 2.5, m["sash"], m["door"], m["glass_hi"], hood=m["trim"], step=m["conc"])
            steel_window(P, "+y", y1, a, 3.7, 1.3, 1.1, 2, 1, m["sash"], m["glass_lo"], m["glass_hi"], cp)
        else:
            arch_window(P, "+y", y1, a, 1.6, 1.7, 3.7, m["sash"], m["glass_lo"], m["glass_hi"], cp, cp)
    for a in (y0 + 2.6, ym, y1 - 2.6):
        arch_window(P, "+x", x1, a, 1.6, 1.7, 3.7, m["sash"], m["glass_lo"], m["glass_hi"], cp, cp)
    # 妻の丸窓
    cyl("ocT", x1, ym, E + 0.95, 0.72, 0.14, "x", cp, verts=28, parent=P)
    cyl("ocG", x1, ym, E + 0.95, 0.46, 0.22, "x", m["glass_lo"], verts=28, parent=P)
    # 屋根。+x の妻は笠石つきの立ち上がり
    for e, s in ((y0, -1), (y1, 1)):
        e2 = e + s * 0.4
        ze = E - 0.4 * (R - E) / (ym - y0)
        plate("w_roofb", "x", x0 - 0.25, x1 - 0.3, e2, ze, ym, R, 0.02, 0.12, m["roof"], P)
        roof_sheet("w_roof", "x", x0 - 0.25, x1 - 0.3, e2, ze, ym, R, 0.13, 0.75, 0.08, m["roof"], P)
        plate("w_cop", "x", x1 - 0.34, x1 + 0.16, e2, ze, ym, R, -0.12, 0.36, cp, P)
    box("w_ridge", x0 - 0.28, x1 - 0.34, ym - 0.3, ym + 0.3, R + 0.06, R + 0.32, m["trim"], parent=P)
    gutter("x", x0 - 0.25, x1 - 0.1, y1 + 0.52, E - 0.18, m["trim"], P)
    downpipe(P, "+y", y1, x1 - 0.75, GR, E - 0.1, m["trim"], 0.5)
    # 綱の口（屋根の上の小さな覆い）
    px, pz = rope_port()
    lo, hi = WHEEL_Y[0] - 0.9, WHEEL_Y[1] + 0.9
    extrude("port", P, "y", lo, hi, [(px, R - 1.4), (px, pz + 0.75), (px + 3.6, R - 0.2), (px + 3.6, R - 1.4)], m["tin"])
    extrude("portroof", P, "y", lo - 0.2, hi + 0.2,
            [(px - 0.35, pz + 0.83), (px - 0.35, pz + 1.0), (px + 3.9, R - 0.1), (px + 3.9, R - 0.27)], m["tinroof"])
    for wy in WHEEL_Y:
        box("porthole", px - 0.03, px + 0.1, wy - 0.4, wy + 0.4, pz - 0.35, pz + 0.4, m["dark"], parent=P)
    for vx in (35.2, 38.6):
        ventilator(P, vx, ym + 2.9, R - 1.4, m["trim"], m["trim"], m["dark"], r=0.42, h=0.8)


def tipple(P, m):
    """積込み小屋。奥は地面まで、手前は脚の上。床の漏斗から、下の線路の貨車へ石炭を落とす"""
    x0, x1, y0, y1 = TIP
    F, E, R = TIP_F, TIP_E, TIP_R
    ym = (y0 + y1) / 2
    tin, st = m["tin"], m["steel"]
    box("t_base", x0 - 0.06, x1 + 0.06, y0 - 0.06, TIP_BAY + 0.06, GR, 1.5, m["conc"], parent=P)
    box("t_low", x0 + 0.02, x1 - 0.02, y0 + 0.02, TIP_BAY, 1.45, F + 0.1, m["conc"], parent=P)
    extrude("t_wall", P, "x", x0, x1, [(y0, F), (y1, F), (y1, E), (ym, R), (y0, E)], tin)
    # 床の縁の桁
    wbox(P, "+y", y1, x0 - 0.1, x1 + 0.12, 0.0, 0.14, F - 0.35, F + 0.25, st, name="girder")
    wbox(P, "+x", x1, y0, y1, 0.0, 0.12, F - 0.35, F + 0.25, st, name="girder")
    box("t_floor", x0 + 0.05, x1 - 0.05, TIP_BAY, y1 - 0.02, F - 0.35, F, m["dark"], parent=P)
    # 脚（3 間）と方杖
    n = 3
    cols = [x0 + 0.3 + (x1 - x0 - 0.6) * k / n for k in range(n + 1)]
    for k, x in enumerate(cols):
        box("t_foot", x - 0.5, x + 0.5, y1 - 0.8, y1 + 0.2, GR, 0.75, m["conc"], parent=P)
        box("t_col", x - 0.22, x + 0.22, y1 - 0.5, y1 - 0.06, 0.7, F - 0.3, m["frame"], parent=P)
        wbox(P, "+y", y1, x - 0.17, x + 0.17, 0.0, 0.12, F + 0.25, E - 0.1, st, name="mull")
        for s in (-1, 1):
            if 0 <= k + s <= n:
                bar("knee", P, (x, y1 - 0.28, F - 1.5), (x + s * 1.3, y1 - 0.28, F - 0.35), 0.2, m["frame"])
    # 窓の帯・漏斗
    for k in range(n):
        a = (cols[k] + cols[k + 1]) / 2
        steel_window(P, "+y", y1, a, F + 1.15, 4.4, 1.2, 5, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["trim"])
        hopper(P, m, a, TRACK_Y, F - 0.3)
    steel_window(P, "+x", x1, y1 - 2.7, F + 1.15, 2.8, 1.2, 3, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["trim"])
    for a in (y0 + 0.17, y1 - 0.17):
        wbox(P, "+x", x1, a - 0.17, a + 0.17, 0.0, 0.13, F + 0.25, E - 0.1, st, name="corner")
    # 屋根
    for e, s in ((y0, -1), (y1, 1)):
        e2 = e + s * 0.4
        ze = E - 0.4 * (R - E) / (ym - y0)
        plate("t_roofb", "x", x0 - 0.3, x1 + 0.3, e2, ze, ym, R, 0.02, 0.12, m["tinroof"], P)
        roof_sheet("t_roof", "x", x0 - 0.3, x1 + 0.3, e2, ze, ym, R, 0.13, 0.75, 0.08, m["tinroof"], P)
    box("t_ridge", x0 - 0.33, x1 + 0.33, ym - 0.3, ym + 0.3, R + 0.06, R + 0.32, m["trim"], parent=P)
    gutter("x", x0 - 0.3, x1 + 0.3, y1 + 0.52, E - 0.16, m["trim"], P)
    # コンベヤーの頭の小屋（屋根の上）
    hx0, hx1, hy0, hy1 = 12.6, 18.6, 31.2, 37.6
    box("h_wall", hx0, hx1, hy0, hy1, 6.4, 10.9, tin, parent=P)
    plate("h_roofb", "x", hx0 - 0.3, hx1 + 0.3, hy1 + 0.4, 11.0, hy0 - 0.3, 11.7, 0.0, 0.12, m["tinroof"], P)
    roof_sheet("h_roof", "x", hx0 - 0.3, hx1 + 0.3, hy1 + 0.4, 11.0, hy0 - 0.3, 11.7, 0.13, 0.75, 0.08, m["tinroof"], P)
    extrude("h_up", P, "x", hx0, hx1, [(hy0, 10.9), (hy1, 10.9), (hy1, 11.02), (hy0, 11.66)], tin)
    steel_window(P, "+x", hx1, (hy0 + hy1) / 2, 9.4, 3.0, 1.0, 3, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["trim"])
    steel_window(P, "+y", hy1, (hx0 + hx1) / 2, 9.75, 3.2, 0.8, 3, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["trim"])
    # 手前の屋根の明かり取り（2 枚）
    for a0, a1 in ((10.2, 15.4), (21.0, 26.2)):
        skylight(P, m, a0, a1, y1, E, ym, R)
    for vx in (18.2, 27.6):
        ventilator(P, vx, ym + 2.0, R - 0.7, m["trim"], m["trim"], m["dark"], r=0.42, h=0.8)
    # 外の階段（+x の面）と踊り場・戸
    sx0, sx1 = x1 + 0.15, x1 + 1.45
    ya, yb = 33.4, 38.0
    zl = F + 0.1
    for x in (sx0 + 0.08, sx1 - 0.08):
        beam("string", P, (x, ya, GR), (x, yb - 0.02, zl - 0.33), 0.16, 0.34, st)
    k = 11
    for i in range(k):
        t = (i + 0.7) / k
        y, z = ya + (yb - ya) * t, GR + (zl - GR) * t
        box("step", sx0 + 0.03, sx1 - 0.03, y - 0.2, y + 0.2, z, z + 0.1, m["trim"], parent=P)
    box("landing", sx0 - 0.1, sx1, yb, yb + 2.0, zl - 0.18, zl, m["trim"], parent=P)
    for y in (yb + 0.2, yb + 1.8):
        box("landleg", sx1 - 0.22, sx1, y - 0.11, y + 0.11, GR, zl - 0.18, st, parent=P)
    handrail(P, [(sx1 - 0.06, ya + 0.3, GR + 0.3), (sx1 - 0.06, yb, zl), (sx1 - 0.06, yb + 1.94, zl), (sx0, yb + 1.94, zl)],
             m["handrail"], h=1.0, posts=2.0)
    wbox(P, "+x", x1, yb + 0.4, yb + 1.5, 0.0, 0.1, zl, zl + 2.1, m["door"], name="door")


def skylight(P, m, a0, a1, ye, ze, yr, zr):
    """波板の屋根に載る明かり取り（低い枠と 4 枚のガラス）"""
    plate("sky_fr", "x", a0 - 0.15, a1 + 0.15, ye, ze, yr, zr, 0.1, 0.3, m["trim"], P, s0=2.0, s1=4.7)
    n = 4
    w = (a1 - a0) / n
    for k in range(n):
        plate("sky_gl", "x", a0 + w * k + 0.08, a0 + w * (k + 1) - 0.08, ye, ze, yr, zr, 0.2, 0.33, m["sky"], P, s0=2.18, s1=4.52)


def chute(P, m, x):
    """手前の壁から道へ出る、トラックに落とす樋。石炭が流れている"""
    y0, z0, y1, z1 = TIP[3], TIP_F + 0.55, 48.9, 3.75
    w = 1.5
    box("ch_box", x - 1.15, x + 1.15, y0, y0 + 0.9, z0 - 0.35, z0 + 1.55, m["frame"], parent=P)
    beam("ch_bed", P, (x, y0 + 0.5, z0), (x, y1 - 0.03, z1), w, 0.12, m["frame"])
    beam("ch_coal", P, (x, y0 + 0.8, z0 + 0.0), (x, y1 - 0.13, z1 + 0.06), w - 0.3, 0.3, m["coal"])
    for s in (-1, 1):
        beam("ch_side", P, (x + s * w / 2, y0 + 0.5, z0 - 0.05), (x + s * w / 2, y1, z1 - 0.05), 0.14, 0.62, m["frame"])
        bar("ch_strut", P, (x + s * w / 2, y0, TIP_F - 0.1), (x + s * w / 2, y0 + 1.9, z0 - 0.95), 0.16, m["steel"])
    box("ch_fall", x - 0.42, x + 0.42, y1 - 0.12, y1 + 0.3, 2.6, z1 + 0.2, m["coal"], parent=P)


def truck(P, m, x, y):
    """石炭のトラック（ボンネット型。前は +x）。x は荷台の中心"""
    z = GR + 0.03
    box("tk_frame", x - 2.0, x + 4.3, y - 0.5, y + 0.5, z + 0.55, z + 0.85, m["dark"], parent=P)
    for ax in (-1.1, 3.45):
        for s in (-1, 1):
            cyl("tk_wh", x + ax, y + s * 0.98, z + 0.48, 0.48, 0.34, "y", m["dark"], verts=22, parent=P)
            cyl("tk_hub", x + ax, y + s * 1.16, z + 0.48, 0.2, 0.05, "y", m["trim"], verts=14, parent=P)
    # 荷台
    bx0, bx1, by0, by1, b0, b1 = x - 2.2, x + 1.75, y - 1.2, y + 1.2, z + 0.95, z + 1.95
    box("tk_bed", bx0 + 0.03, bx1 - 0.03, by0 + 0.03, by1 - 0.03, b0 - 0.06, b0 + 0.1, m["wood"], parent=P)
    for nm, q in (("a", (bx0, bx1, by1 - 0.1, by1)), ("b", (bx0, bx1, by0, by0 + 0.1)),
                  ("c", (bx0, bx0 + 0.1, by0 + 0.1, by1 - 0.1)), ("d", (bx1 - 0.1, bx1, by0 + 0.1, by1 - 0.1))):
        box("tk_side" + nm, *q, b0 + 0.05, b1, m["wood"], parent=P)
    for k in range(4):
        a = bx0 + 0.1 + (bx1 - bx0 - 0.2) * k / 3
        box("tk_post", a - 0.08, a + 0.08, by1, by1 + 0.07, b0 - 0.05, b1 + 0.02, m["steel"], parent=P)
    load(P, m, bx0 + 0.1, bx1 - 0.1, by0 + 0.1, by1 - 0.1, b1 - 0.15, 0.8, 31)
    # 運転台とボンネット
    c0, c1 = x + 1.95, x + 3.2
    box("tk_cab", c0, c1, y - 1.05, y + 1.05, z + 0.7, z + 2.2, m["cab"], bevel=0.08, parent=P)
    box("tk_roof", c0 - 0.05, c1 + 0.1, y - 1.1, y + 1.1, z + 2.2, z + 2.34, m["cab"], bevel=0.05, parent=P)
    box("tk_win", c0 + 0.28, c1 - 0.2, y + 0.9, y + 1.07, z + 1.42, z + 2.02, m["glass_hi"], parent=P)
    box("tk_ws", c1 - 0.1, c1 + 0.02, y - 0.88, y + 0.88, z + 1.5, z + 2.05, m["glass_hi"], parent=P)
    box("tk_hood", c1 - 0.05, x + 4.35, y - 0.62, y + 0.62, z + 0.75, z + 1.42, m["cab"], bevel=0.1, parent=P)
    box("tk_grille", x + 4.33, x + 4.4, y - 0.45, y + 0.45, z + 0.8, z + 1.3, m["trim"], parent=P)
    for s in (-1, 1):
        box("tk_fender", x + 2.95, x + 4.1, y + s * 0.92 - 0.27, y + s * 0.92 + 0.27, z + 0.95, z + 1.06, m["cab"], parent=P)


def hopper(P, m, x, y, z):
    """床の下の漏斗（四角い錐）と、口"""
    a, b, c = 1.75, 0.55, 1.15
    v = [(x - a, y - 1.4, z), (x + a, y - 1.4, z), (x + a, y + 1.4, z), (x - a, y + 1.4, z),
         (x - b, y - 0.5, z - c), (x + b, y - 0.5, z - c), (x + b, y + 0.5, z - c), (x - b, y + 0.5, z - c)]
    f = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    poly("hopper", P, (v, f), m["frame"])


def stacker(P, m):
    """石炭の山へ落とす桁のコンベヤー（ベルト・側の桁・端の頭・支え）"""
    cx, cy, _, _, h = PILE
    a, b = (TIP[1] - 0.3, cy + 0.0, 6.2), (cx - 0.2, cy, h + 1.75)
    w = 1.7
    beam("st_belt", P, (a[0], a[1], a[2] + 0.35), (b[0], b[1], b[2] + 0.35), w - 0.5, 0.12, m["coal"])
    for s in (-1, 1):
        o = s * (w / 2)
        A, B = (a[0], a[1] + o, a[2]), (b[0], b[1] + o, b[2])
        bar("st_lo", P, A, B, 0.2, m["frame"])
        A2, B2 = (A[0], A[1], A[2] + 0.95), (B[0], B[1], B[2] + 0.95)
        bar("st_hi", P, A2, B2, 0.2, m["frame"])
        n = 6
        for k in range(n):
            p, q = lerp(A, B, k / n), lerp(A2, B2, (k + 1) / n)
            if s > 0:
                bar("st_d", P, p, q, 0.15, m["frame"])
            bar("st_v", P, lerp(A, B, (k + 1) / n), q, 0.15, m["frame"])
    # 頭のプーリーと落とし口、落ちる石炭
    cyl("st_pul", b[0], b[1], b[2] + 0.45, 0.36, w - 0.25, "y", m["steel"], verts=20, parent=P)
    cone("st_fall", P, b[0] + 0.45, b[1], h - 0.5, b[2] + 0.4, 0.75, 0.3, m["coal"], verts=14)
    # 支え（門形）
    t = 0.36
    c = lerp(a, b, t)
    for s in (-1, 1):
        bar("st_leg", P, (c[0], c[1] + s * 1.6, GR), (c[0], c[1] + s * 0.8, c[2]), 0.3, m["frame"])
    bar("st_legh", P, (c[0], c[1] - 1.25, c[2] * 0.5), (c[0], c[1] + 1.25, c[2] * 0.5), 0.22, m["frame"])


def pile_z(x, y):
    """石炭の山の高さ。安息角の円錐を少し丸め、崩れた筋と塊のむらを足す"""
    cx, cy, rx, ry, h = PILE
    dx, dy = (x - cx) / rx, (y - cy) / ry
    r = math.hypot(dx, dy)
    a = math.atan2(dy, dx)
    edge = 1 + 0.07 * noise.noise(Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, 4.0)))
    r /= edge
    if r >= 1:
        return 0.0
    base = h * (1 - (r * r + 0.012) ** 0.5) * 1.09
    base = min(base, h)
    gully = noise.noise(Vector((math.cos(a) * 4.5, math.sin(a) * 4.5, 1.7))) * 0.55 * math.sin(math.pi * min(1, r))
    lump = noise.noise(Vector((x * 0.9, y * 0.9, 2.0))) * 0.30 + noise.noise(Vector((x * 2.1, y * 2.1, 5.0))) * 0.20
    return max(0.0, base + gully + lump * min(1, (1 - r) * 5))


def coal_pile(P, m):
    cx, cy, rx, ry, _ = PILE
    n = 72
    v, f = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x = cx + rx * 1.1 * (2 * i / n - 1)
            y = cy + ry * 1.1 * (2 * j / n - 1)
            z = pile_z(x, y)
            v.append(G(x, y, GR - 0.05 + z))
    for j in range(n):
        for i in range(n):
            k = j * (n + 1) + i
            f.append((k, k + n + 1, k + n + 2, k + 1))
    o = mesh_obj("coalpile", v, f, m["coal"], P)
    _make_consistent(o)
    rnd = random.Random(68)
    foot, face = [], []
    for _ in range(110):       # 裾にこぼれた塊
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0.93, 1.14)
        x, y = cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)
        if x < S - 0.6:
            foot.append((x, y, GR + pile_z(x, y) + 0.08))
    for _ in range(230):       # 斜面の塊（光る面が見える）
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0.1, 0.95) ** 0.6
        x, y = cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)
        face.append((x, y, GR + pile_z(x, y)))
    coal_lumps(P, foot, m["coal"], 1)
    coal_lumps(P, face, m["coal_hi"], 2, 0.16, 0.36)


def props(P, m, x0, x1, y0, count, rows, seed):
    """坑木の山（細い丸太の俵積み）"""
    rnd = random.Random(seed)
    r, pitch = 0.33, 0.68
    for lv in range(rows):
        for i in range(count - lv):
            y = y0 + r + pitch * (i + lv / 2)
            z = GR + r + lv * 0.58
            e = rnd.uniform(-0.12, 0.12)
            cyl("prop", (x0 + x1) / 2 + e, y, z, r, x1 - x0, "x", m["prop"], verts=12, parent=P)
            cyl("propcut", x1 + e, y, z, r - 0.05, 0.05, "x", m["propcut"], verts=12, parent=P)


def lamp_room(P, m):
    """事務所と灯具室（漆喰の壁・平らな屋根の縁・煙出し）"""
    x0, x1, y0, y1 = 44.4, 51.0, 3.0, 10.4
    E, R = 3.7, 5.4
    ym = (y0 + y1) / 2
    box("l_base", x0 - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05, GR, 0.7, m["conc"], parent=P)
    extrude("l_wall", P, "x", x0, x1, [(y0, 0.65), (y1, 0.65), (y1, E), (ym, R), (y0, E)], m["plaster"])
    for e, s in ((y0, -1), (y1, 1)):
        e2 = e + s * 0.4
        ze = E - 0.4 * (R - E) / (ym - y0)
        plate("l_roofb", "x", x0 - 0.3, x1 + 0.3, e2, ze, ym, R, 0.02, 0.12, m["roof"], P)
        roof_sheet("l_roof", "x", x0 - 0.3, x1 + 0.3, e2, ze, ym, R, 0.13, 0.75, 0.08, m["roof"], P)
    box("l_ridge", x0 - 0.33, x1 + 0.33, ym - 0.25, ym + 0.25, R + 0.06, R + 0.3, m["trim"], parent=P)
    for a in (x0 + 1.3, x0 + 5.2):
        steel_window(P, "+y", y1, a, 1.5, 1.4, 1.4, 2, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["coping"])
    steel_door(P, "+y", y1, x0 + 3.3, 1.0, 2.2, m["sash"], m["door"], m["glass_hi"], hood=m["trim"], step=m["conc"])
    for a in (y0 + 2.0, y1 - 2.0):
        steel_window(P, "+x", x1, a, 1.5, 1.5, 1.4, 2, 1, m["sash"], m["glass_lo"], m["glass_hi"], m["coping"])
    box("l_stack", x0 + 1.4, x0 + 2.2, ym - 1.7, ym - 0.9, R - 0.9, R + 1.0, m["brick"], parent=P)
    box("l_stackc", x0 + 1.3, x0 + 2.3, ym - 1.8, ym - 0.8, R + 1.0, R + 1.2, m["coping"], parent=P)


def fan(P, m):
    """通気の送風機（坑口の建屋の左）。渦巻きの胴と、上へ開く吐き口、坑口への風の道"""
    x, y = 4.6, 13.2
    box("f_base", x - 2.4, x + 2.4, y - 2.0, y + 2.2, GR, 0.8, m["conc"], parent=P)
    cyl("f_case", x, y, 2.75, 2.0, 1.9, "y", m["frame"], verts=36, parent=P)
    cyl("f_rim", x, y + 0.95, 2.75, 1.25, 0.16, "y", m["steel"], verts=28, parent=P)
    cyl("f_hub", x, y + 1.05, 2.75, 0.45, 0.3, "y", m["frame"], verts=20, parent=P)
    v = [(x - 2.0, y - 0.9, 2.7), (x - 0.5, y - 0.9, 2.7), (x - 0.5, y + 0.9, 2.7), (x - 2.0, y + 0.9, 2.7),
         (x - 2.6, y - 1.3, 5.9), (x - 0.2, y - 1.3, 5.9), (x - 0.2, y + 1.3, 5.9), (x - 2.6, y + 1.3, 5.9)]
    f = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    poly("f_evase", P, (v, f), m["frame"])
    box("f_mouthr", x - 2.7, x - 0.1, y - 1.4, y + 1.4, 5.8, 6.02, m["trim"], parent=P)
    box("f_mouth", x - 2.45, x - 0.35, y - 1.15, y + 1.15, 5.9, 6.04, m["dark"], parent=P)
    box("f_duct", x + 1.2, SHAFT[0] + 0.1, y - 1.0, y + 1.0, 1.4, 3.6, m["conc"], parent=P)


def tubs(P, m):
    """坑内の炭車（トロッコ）の細い線路。坑口の建屋の前から坑木置き場へ"""
    y = 22.9
    z = track(P, m, y, 19.6, 42.0, gauge=0.95, pitch=0.95, slp=1.6, bed=2.1, rw=0.17)
    xs = (22.6, 24.85, 27.1, 36.0, 38.25, 40.5)
    for k, x in enumerate(xs):
        box("tub", x - 0.9, x + 0.9, y - 0.62, y + 0.62, z + 0.3, z + 1.3, m["wagon2"], parent=P)
        box("tubrim", x - 0.97, x + 0.97, y - 0.69, y + 0.69, z + 1.2, z + 1.34, m["rib2"], parent=P)
        load(P, m, x - 0.85, x + 0.85, y - 0.6, y + 0.6, z + 1.3, 0.45, 20 + k)
        for ax in (-0.5, 0.5):
            cyl("tubwh", x + ax, y + 0.5, z + 0.24, 0.24, 0.12, "y", m["steel"], verts=14, parent=P)
        if k not in (2, 5):
            box("tublink", x + 0.9, x + 1.35, y - 0.08, y + 0.08, z + 0.42, z + 0.56, m["steel"], parent=P)


def build(variant):
    P = site("coal_mine", S / 2, S / 2)
    m = materials(P)
    ground(P, m)
    shaft_house(P, m)
    headframe(P, m)
    winding_house(P, m)
    gallery(P, m, (15.6, 18.6, 5.2), (15.6, 31.6, 7.9), 2.5, 2.3, (0.36, 0.72))
    tipple(P, m)
    zr = track(P, m, TRACK_Y, 0.0, S)
    for k, (body, full) in enumerate((("wagon", False), ("wagon", False), ("wagon", True), ("wagon", True), ("wagon2", True))):
        wagon(P, m, 4.6 + 7.9 * k + (2.0 if k > 2 else 0), TRACK_Y, zr, k + 1, body=body, rib="rib2" if body == "wagon2" else "rib", full=full)
    cx = TIP[0] + (TIP[1] - TIP[0]) / 2
    chute(P, m, cx)
    truck(P, m, cx, sum(ROAD) / 2)
    stacker(P, m)
    coal_pile(P, m)
    tubs(P, m)
    props(P, m, 45.6, 50.2, 13.2, 8, 4, 5)
    lamp_room(P, m)
    fan(P, m)
    return P
