"""産業（発電所・製材所）の Blender モデルが共有する部品（#790 の案の部品 parts_ideas.py を本番に移した物。#831）。MIT License。

モデル（coal_chain/blender/coal_power_plant.py など）が sys.path に objects/industry/blender を足して import する（bpy が要る）。
街の建物の部品（objects/city/town_buildings/blender/ の parts*.py）を sys.path に足して読む（そちらは変えない）。
座標は「ゲームの座標」（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）。敷地の北の角を (0, 0) に取り、
親の空オブジェクトを敷地の中心が原点に来るようにずらす（カメラの原点は敷地の中心）。
材質は手続きだけ（写真・質感の画像は使わない）。
"""
import os
import random
import sys

import math

import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "city", "town_buildings", "blender"))

from common import G, box, cyl, light_mat, mat, mul, scalar_to_color  # noqa: E402,F401
from parts import _make_consistent, _range, bmat, decal_mat, light_inside, mesh_obj, snow_mat, wbox  # noqa: E402,F401
from parts_industrial import steel_window  # noqa: E402


# 雪の地面（敷地の舗装・砂利が雪に覆われた色）。製材所（#832）と同じ値にそろえる。屋根の雪は街の建物と同じ parts.snow_mat(P, name, drift=True)
SNOW_GROUND = (213, 218, 224)   # sRGB 0〜255（今の雪の絵の地面と同じ。#233）


def _lin(v):
    v /= 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def snow_ground_mat(P, name="snow_ground"):
    """雪の地面の材質（敷地の地面の箱・砂利の箱に使う）。屋根の雪より少しならす（細かい凹凸を弱く）"""
    return bmat(name, tuple(_lin(c) for c in SNOW_GROUND), P, rough=0.9, spec=0.2, noise=(3.8, 0.03), bump=(14.0, 0.12))


def site(name, cx, cy):
    """敷地の親。敷地の座標 (cx, cy) がカメラの原点（画面の中心の地面）に来る"""
    P = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(P)
    P.location = G(-cx, -cy, 0)
    return P


def turned_variants(names):
    """向き 4 通りの変種の名前。配置 0 は名前のまま、配置 1〜3 は末尾に _1〜_3（blender/lit.py の render_layouts）。"""
    return tuple(v + (f"_{n}" if n else "") for n in range(4) for v in names)


def split_layout(variant):
    """変種の名前を (向きの無い名前, 配置) に分ける。"""
    head, _, tail = variant.rpartition("_")
    return (head, int(tail)) if tail in ("1", "2", "3") else (variant, 0)


def turn_site(P, layout):
    """site() の親 P を、敷地の中心（カメラの原点）の回りに配置 layout の向きへ回す。光とカメラは回さない。
    向きは街の建物の blender/turns.py と同じ（industry_art.turn_point と合う）。配置 0 は何もしない。"""
    if layout % 4:
        pivot = bpy.data.objects.new("turn", None)
        bpy.context.scene.collection.objects.link(pivot)
        pivot.rotation_euler = (0.0, 0.0, math.radians(90 * (layout % 4)))
        P.parent = pivot
    return P


# ---------- 夜の灯り（tools/lights.py。#975） ----------
def lit_window(P, lit, side, p, a, z, w, h, nx, ny, sash, g_lo, g_hi, sill=None, inset=(0.2, 0.17, 0.2)):
    """鋼製の窓。lit（灯りの名前か None）があれば、ガラスの内側だけを点ける（inset は、残す縁の左右・下・上）。
    桟も光らせる（消すと、点の並びに見える。街の工場と同じ）。縦の桟は弱い灯りにして割りを残し、横の桟はガラスと同じ灯りにする
    （弱くすると、斜めの細い線が 1 画素おきの点線になった）"""
    before = set(P.children)
    steel_window(P, side, p, a, z, w, h, nx, ny, sash, g_lo, g_hi, sill)
    if lit:
        rows = {o for o in set(P.children) - before if o.name.startswith("tran")}
        a0, a1, z0, z1 = a - w / 2 + inset[0], a + w / 2 - inset[0], z + inset[1], z + h - inset[2]
        light_inside(P, before | rows, side, a0, a1, z0, z1, {g_lo: lit, g_hi: lit, sash: "floor"})
        light_inside(P, set(P.children) - rows, side, a0 + 0.04, a1 + 0.04, z0, z1, {sash: lit})   # ガラスより 0.04m 前にある分をずらし、画面で端をそろえる


def work_lamp_mat():
    """作業灯の灯具の材質。昼の色は、光る色 4D4D4D と同じ暗い灰"""
    return light_mat(mat("p_worklamp", (0.074, 0.074, 0.074), rough=0.5), "worklamp")


def work_lamp(P, x, y, z):
    """作業灯（暗い灰の小さな灯具。夜だけ暖色に光る。中心 x・y・z）。白い灯具は、昼も点に見え、縮小で白い塊になった（#1004）。worklamp は 1 点でも映った画素を灯りにするので、約 2px に見えるよう 0.2m にする"""
    m = work_lamp_mat()
    box("worklamp", x - 0.09, x + 0.09, y - 0.09, y + 0.09, z - 0.08, z + 0.08, m, parent=P)


# ---------- 材質の汚れ（使い込んだ案） ----------
def weather(m, P, dirt, amt, scale=0.35, lo=0.45, hi=0.7, streak=0.0, low=0.0, low_h=2.0):
    """材質 m（bmat が返した物）の基本色に、汚れの色 dirt を斑で混ぜる（amt は混ぜる最大の割合）。
    streak>0: 縦の面に、上から垂れる筋で dirt を混ぜる。low>0: 地面から low_h m までを dirt に寄せる（泥はね・炭の粉）。
    模様は親 P の座標で取る（部品をまたいでつながる）。水平の面にも斑は出るが、平均の色を大きく変えない強さにする。"""
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    lk = next(lk for lk in L if lk.to_socket == b.inputs["Base Color"])
    cur = lk.from_socket
    L.remove(lk)
    tc = N.new("ShaderNodeTexCoord")
    tc.object = P
    co = tc.outputs["Object"]
    rgb = N.new("ShaderNodeRGB")
    rgb.outputs[0].default_value = (*dirt, 1)

    def mix(src, fac):
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        L.new(fac, mx.inputs["Factor"])
        L.new(src, mx.inputs["A"])
        L.new(rgb.outputs[0], mx.inputs["B"])
        return mx.outputs["Result"]

    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 5
    nz.inputs["Roughness"].default_value = 0.6
    L.new(co, nz.inputs["Vector"])
    cur = mix(cur, _range(N, L, nz.outputs["Fac"], lo, hi, 0.0, amt))
    if streak:
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.6, 1.6, 0.08)
        L.new(co, mp.inputs["Vector"])
        nz2 = N.new("ShaderNodeTexNoise")
        nz2.inputs["Scale"].default_value = 1.0
        nz2.inputs["Detail"].default_value = 2
        L.new(mp.outputs[0], nz2.inputs["Vector"])
        f = _range(N, L, nz2.outputs["Fac"], 0.5, 0.72, 0.0, streak)
        # 縦の面だけ
        geo = N.new("ShaderNodeNewGeometry")
        sp = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Normal"], sp.inputs[0])
        ab = N.new("ShaderNodeMath")
        ab.operation = "ABSOLUTE"
        L.new(sp.outputs["Z"], ab.inputs[0])
        vert = _range(N, L, ab.outputs[0], 0.3, 0.5, 1.0, 0.0)
        mm = N.new("ShaderNodeMath")
        mm.operation = "MULTIPLY"
        L.new(f, mm.inputs[0])
        L.new(vert, mm.inputs[1])
        cur = mix(cur, mm.outputs[0])
    if low:
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(co, sep.inputs[0])
        cur = mix(cur, _range(N, L, sep.outputs["Z"], 0.2, low_h, low, 0.0))
    L.new(cur, b.inputs["Base Color"])
    return m


def ground_mat(name, color, P, worn=False, dust=None):
    """敷地の地面（舗装・砂利）。worn: 大きな斑と油の染み。dust=(色, 量): 炭の粉・おがくずの斑"""
    m = bmat(name, color, P, rough=0.95, noise=(0.9, 0.05), bump=(40, 0.25), noise2=(0.12, 0.04, 0.35, 0.65))
    if worn:
        weather(m, P, tuple(c * 0.55 for c in color), 0.35, scale=0.22, lo=0.5, hi=0.75)
    if dust:
        weather(m, P, dust[0], dust[1], scale=0.08, lo=0.45, hi=0.65)
    return m


# ---------- 形 ----------
def seg_cyl(name, P, a, b, r, m, verts=16):
    """2 点 a・b（ゲームの座標）を結ぶ円柱（配管・斜めの柱）"""
    A, B = Vector(G(*a)), Vector(G(*b))
    d = B - A
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d.length)
    o = bpy.context.active_object
    o.name = name
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    o.location = (A + B) / 2
    for poly in o.data.polygons:
        poly.use_smooth = True
    o.data.materials.append(m)
    o.parent = P
    return o


def beam(name, P, a, b, w, h, m):
    """2 点 a・b（ゲームの座標。断面の下の辺の中心）を結ぶ、幅 w・高さ h の四角い梁（傾いたコンベヤーの覆い）"""
    A, B = Vector(a), Vector(b)
    d = B - A
    side = Vector((-d.y, d.x, 0)).normalized() * (w / 2)
    up = Vector((0, 0, h))
    v = [A - side, A + side, A + side + up, A - side + up, B - side, B + side, B + side + up, B - side + up]
    f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    o = mesh_obj(name, [G(*p) for p in v], f, m, P)
    _make_consistent(o)
    return o


def log_pile(P, x0, x1, y0, n, rows, bark, cut, r=0.42, seed=1):
    """x の向きに寝かせた丸太の山。下の段に n 本、上の段ほど 1 本ずつ減らす（俵積み）。+x の端（画面の右）に切り口"""
    rnd = random.Random(seed)
    d = 2 * r
    for lv in range(rows):
        for i in range(n - lv):
            y = y0 + r + lv * r + i * d
            z = 0.2 + r + lv * d * 0.866
            rr = r * rnd.uniform(0.88, 1.0)
            a = x0 + rnd.uniform(-0.25, 0.25)
            b = x1 + rnd.uniform(-0.3, 0.3)
            cyl("log", (a + b) / 2, y, z, rr, b - a, "x", bark, verts=12, parent=P)
            cyl("logcut", b + 0.015, y, z, rr * 0.86, 0.04, "x", cut, verts=12, parent=P)


def lumber(P, x0, x1, y0, y1, layers, board, stick, lh=0.55, gap=0.12):
    """板の束（桟積み）。lh の板の層と、gap の桟の層（少し内側の暗い箱）を重ねる"""
    z = 0.2
    for i in range(layers):
        box("bd", x0, x1, y0, y1, z, z + lh, board, parent=P)
        z += lh
        if i < layers - 1:
            box("stk", x0 + 0.15, x1 - 0.15, y0 + 0.12, y1 - 0.12, z, z + gap, stick, parent=P)
            z += gap
    return z


def ladder(P, side, p, a, z0, z1, m_rail, m_rung, t=1.0, step=0.6):
    """壁の梯子（幅 0.6m を 0.7m に誇張）。2 本の縦の材と、横の段の縞（段は 0.6m ごとの帯）"""
    for s in (-0.35, 0.29):
        wbox(P, side, p, a + s, a + s + 0.08 * t, 0.05, 0.3, z0, z1, m_rail, name="lrail")
    z = z0 + 0.3
    while z < z1 - 0.1:
        wbox(P, side, p, a - 0.3, a + 0.3, 0.12, 0.22, z, z + 0.08 * t, m_rung, name="lrung")
        z += step


def tank(P, x, y, r, h, m, m_roof, m_ring=None):
    """縦の円筒のタンク（浅い円錐の屋根・上の縁の輪）"""
    cyl("tank", x, y, 0.2 + h / 2, r, h, "z", m, verts=40, parent=P)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=r + 0.05, radius2=0.4, depth=r * 0.22)
    o = bpy.context.active_object
    o.location = G(x, y, 0.2 + h + r * 0.11)
    o.data.materials.append(m_roof)
    for poly in o.data.polygons:
        poly.use_smooth = abs(poly.normal.z) < 0.95
    o.parent = P
    if m_ring is not None:
        for z in (0.2 + h * 0.34, 0.2 + h * 0.67):
            cyl("tring", x, y, z, r + 0.04, 0.16, "z", m_ring, verts=40, parent=P)


def transformer(P, x, y, m_body, m_fin, m_bush, m_dark):
    """変圧器（本体・両脇の放熱器・上の碍子）。4×2.6×3.4m"""
    box("tr_base", x - 2.4, x + 2.4, y - 1.8, y + 1.8, 0.2, 0.5, m_dark, parent=P)
    box("tr_body", x - 2.0, x + 2.0, y - 1.3, y + 1.3, 0.5, 3.6, m_body, parent=P)
    box("tr_lid", x - 2.1, x + 2.1, y - 1.4, y + 1.4, 3.6, 3.8, m_body, parent=P)
    for s in (-1, 1):
        box("tr_fin", x - 1.6, x + 1.6, y + s * 1.3, y + s * 2.0, 0.8, 3.2, m_fin, parent=P)
    for i in (-1.2, 0.0, 1.2):
        cyl("tr_bush", x + i, y - 0.4, 4.5, 0.2, 1.4, "z", m_bush, verts=10, parent=P)


def gantry(P, xs, y0, y1, h, m, t=1.0):
    """開閉所の鉄構（柱 0.45m 角・梁 0.45m 角に誇張）。xs の位置に、y0・y1 の 2 本の柱と上の梁"""
    c, b, tw = 0.2 * t, 0.22 * t, 0.18 * t   # t: 材の太さの倍率（細い材を太くして数を減らすとき。既定 1）
    for x in xs:
        for y in (y0, y1):
            box("g_col", x - c, x + c, y - c, y + c, 0.2, h - 0.52 * t, m, parent=P)   # 梁の下で止める（同じ面の頭が黒い点になった）
        box("g_beam", x - b, x + b, y0 - b, y1 + b, h - 0.5 * t, h, m, parent=P)
    for y in (y0, y1):
        for xa, xb in zip(xs, xs[1:]):
            box("g_tie", xa + b + 0.01, xb - b - 0.01, y - tw, y + tw, h - 0.44 * t, h - 0.08 * t, m, parent=P)


def fence(P, x0, x1, y0, y1, h, m, sides=("+y", "+x", "-y", "-x"), t=1.0, gap=4.0, bottom=True):
    """低い柵（網の柵を、半透明でない細い帯と柱で）。上の横材 0.12m と柱 4m ごと。
    t: 材の太さの倍率、gap: 柱の間隔（m）、bottom: 下の横材を付けるか（細い線を減らすとき t を上げ、gap を広げ、bottom を False に）"""
    r, pw = 0.12 * t, 0.08 * t
    segs = {"+y": ((x0 - 0.06, x1 + 0.06), y1, "x"), "-y": ((x0 - 0.06, x1 + 0.06), y0, "x"),
            "+x": ((y0 + r / 2 + 0.01, y1 - r / 2 - 0.01), x1, "y"), "-x": ((y0 + r / 2 + 0.01, y1 - r / 2 - 0.01), x0, "y")}
    for s in sides:
        (a0, a1), p, ax = segs[s]
        if ax == "x":
            box("fn_top", a0, a1, p - r / 2, p + r / 2, h - r, h, m, parent=P)
            if bottom:
                box("fn_bot", a0, a1, p - 0.06, p + 0.06, 0.2, 0.35, m, parent=P)
        else:
            box("fn_top", p - r / 2, p + r / 2, a0, a1, h - r, h, m, parent=P)
            if bottom:
                box("fn_bot", p - 0.06, p + 0.06, a0, a1, 0.2, 0.35, m, parent=P)
        n = max(1, round((a1 - a0) / gap))
        for k in range(n + 1):
            a = a0 + (a1 - a0) * k / n
            if ax == "x":
                box("fn_post", a - pw, a + pw, p - pw, p + pw, 0.35, h - r, m, parent=P)
            else:
                box("fn_post", p - pw, p + pw, a - pw, a + pw, 0.35, h - r, m, parent=P)


def ruts(P, pts, m, w=0.7, gauge=2.0, z=0.205):
    """地面のわだち（2 本の暗い帯の半透明の板）。pts は折れ線の点 (x, y)"""
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        d = Vector((bx - ax, by - ay))
        nrm = Vector((-d.y, d.x)).normalized()
        for s in (-gauge / 2, gauge / 2):
            o = nrm * s
            beam("rut", P, (ax + o.x, ay + o.y, z), (bx + o.x, by + o.y, z), w, 0.012, m)


def dust_mat(name, color, alpha, scale=7.0, edge=0.22):
    """地面に敷く半透明の斑（炭の粉・おがくず）。箱の中の位置（Generated）で、雲の形のむらと、縁に向けて 0 へ消える α。
    edge: 縁から何割の所で消し始めるか（矩形の縁がまっすぐな線に見えないように）"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 0.95
    b.inputs["Specular IOR Level"].default_value = 0.1
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])

    def edge_f(comp):
        a = N.new("ShaderNodeMath")
        a.operation = "PINGPONG"          # 0〜1 を 0〜0.5〜0 の山にする
        a.inputs[1].default_value = 0.5
        L.new(sep.outputs[comp], a.inputs[0])
        return _range(N, L, a.outputs[0], 0.0, edge, 0.0, 1.0)
    ex = N.new("ShaderNodeMath")
    ex.operation = "MULTIPLY"
    L.new(edge_f("X"), ex.inputs[0])
    L.new(edge_f("Y"), ex.inputs[1])
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 3
    L.new(tc.outputs["Generated"], nz.inputs["Vector"])
    k = _range(N, L, nz.outputs["Fac"], 0.38, 0.62, 0.0, alpha)
    mm = N.new("ShaderNodeMath")
    mm.operation = "MULTIPLY"
    L.new(ex.outputs[0], mm.inputs[0])
    L.new(k, mm.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader")
    L.new(mm.outputs[0], mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(b.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs["Surface"])
    return m
