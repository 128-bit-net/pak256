"""街の建物の Blender モデルが共有する部品: 材質・窓・屋根の段・植え込み・雪。MIT License。

tools/blender/run.py がモデルを読むときに、同じフォルダのこのファイルを import する（bpy が要る）。
座標は tools/blender/common.py と同じ「ゲームの座標」（x = 東、y = 南、z = 上。m）。材質は手続きだけ（写真のテクスチャは使わない）。
#670 の試作（work/proto670/rounds/models_r2b.py）で採った形を、切り替えを外して写した。夏の絵は試作と画素が同じになる。
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector

from common import G, box, light_mat, mat, mul, scalar_to_color

# 雪の色（線形）。Blender にする前の PIL の冬の絵の屋根 (238,242,248) と同じ明るさ帯に、描いて測って合わせた。
SNOW_COLOR = (0.75, 0.78, 0.81)


# ---------- 材質 ----------
def M_dark():
    return mat("dark", (0.02, 0.02, 0.022), rough=0.7)


def _rgbnode(N, c):
    n = N.new("ShaderNodeRGB")
    n.outputs[0].default_value = (*c, 1)
    return n.outputs[0]


def _range(N, L, src, f0, f1, t0, t1, clamp=True):
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = f0
    mr.inputs["From Max"].default_value = f1
    mr.inputs["To Min"].default_value = t0
    mr.inputs["To Max"].default_value = t1
    mr.clamp = clamp
    L.new(src, mr.inputs["Value"])
    return mr.outputs[0]


def bmat(name, color, P, rough=0.6, metal=0.0, spec=0.5, noise=None, grime=None, bump=None, streak=None,
         noise2=None, zgrad=None):
    """建物用の材質。座標は親 P（建物の原点 = 地面）で取るので、部品をまたいで模様と汚れがつながる。
    noise=(scale, amt): むら。grime=(amt, z0, z1): z0 から z1 へ、下ほど暗い。bump=(scale, strength): 細かい凹凸。
    streak=(scale, amt[, 縦の面だけ]): 縦の雨だれ（amt が負なら明るい筋）。
    noise2=(scale, amt, lo, hi): 大きな面のむら（Fac の lo〜hi を ±amt に。狭くすると境のはっきりした斑）。
    zgrad=(z0, z1, k0, k1): 高さの帯（z0 で ×k0、z1 で ×k1）。"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    tc = N.new("ShaderNodeTexCoord")
    tc.object = P
    co = tc.outputs["Object"]
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(co, sep.inputs[0])
    cur = _rgbnode(N, color)
    if noise:
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = noise[0]
        nz.inputs["Detail"].default_value = 4
        L.new(co, nz.inputs["Vector"])
        cur = mul(N, L, cur, scalar_to_color(N, L, _range(N, L, nz.outputs["Fac"], 0.3, 0.7, 1 - noise[1], 1 + noise[1])))
    if streak:
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (streak[0], streak[0], streak[0] * 0.06)
        L.new(co, mp.inputs["Vector"])
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 1.0
        nz.inputs["Detail"].default_value = 2
        L.new(mp.outputs[0], nz.inputs["Vector"])
        sfac = _range(N, L, nz.outputs["Fac"], 0.45, 0.7, 1.0, 1 - streak[1])
        if len(streak) > 2 and streak[2]:
            # 縦の面だけに筋（水平の面では筋が斑に見える）。|法線の Z| が 0.5 より大きい面は 1 に戻す
            geo = N.new("ShaderNodeNewGeometry")
            sp = N.new("ShaderNodeSeparateXYZ")
            L.new(geo.outputs["Normal"], sp.inputs[0])
            ab = N.new("ShaderNodeMath")
            ab.operation = "ABSOLUTE"
            L.new(sp.outputs["Z"], ab.inputs[0])
            mx = N.new("ShaderNodeMix")
            mx.data_type = "FLOAT"
            L.new(_range(N, L, ab.outputs[0], 0.3, 0.5, 0.0, 1.0), mx.inputs["Factor"])
            L.new(sfac, mx.inputs["A"])
            mx.inputs["B"].default_value = 1.0
            sfac = mx.outputs["Result"]
        cur = mul(N, L, cur, scalar_to_color(N, L, sfac))
    if noise2:
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = noise2[0]
        nz.inputs["Detail"].default_value = 2
        L.new(co, nz.inputs["Vector"])
        cur = mul(N, L, cur, scalar_to_color(N, L, _range(N, L, nz.outputs["Fac"], noise2[2], noise2[3], 1 + noise2[1], 1 - noise2[1])))
    if zgrad:
        cur = mul(N, L, cur, scalar_to_color(N, L, _range(N, L, sep.outputs["Z"], zgrad[0], zgrad[1], zgrad[2], zgrad[3])))
    if grime:
        cur = mul(N, L, cur, scalar_to_color(N, L, _range(N, L, sep.outputs["Z"], grime[1], grime[2], 1 - grime[0], 1.0)))
    L.new(cur, b.inputs["Base Color"])
    if bump:
        nz2 = N.new("ShaderNodeTexNoise")
        nz2.inputs["Scale"].default_value = bump[0]
        nz2.inputs["Detail"].default_value = 6
        L.new(co, nz2.inputs["Vector"])
        bp = N.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump[1]
        bp.inputs["Distance"].default_value = 0.05
        L.new(nz2.outputs["Fac"], bp.inputs["Height"])
        L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def decal_mat(name, color, a_top, a_bot, streaky=0.0, rough=0.9):
    """薄い箱に貼る半透明の材質（染み・補修跡）。箱の中の高さ（Generated の Z、下 0〜上 1）で a_bot → a_top。
    streaky>0: 縦の筋（横に細かく縦に長いむら）で α を削る"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.15
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    a = _range(N, L, sep.outputs["Z"], 0.0, 1.0, a_bot, a_top)
    if streaky:
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (9.0, 9.0, 0.6)
        L.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 1.0
        nz.inputs["Detail"].default_value = 1
        L.new(mp.outputs[0], nz.inputs["Vector"])
        k = _range(N, L, nz.outputs["Fac"], 0.35, 0.6, 1.0 - streaky, 1.0)
        mm = N.new("ShaderNodeMath")
        mm.operation = "MULTIPLY"
        L.new(a, mm.inputs[0])
        L.new(k, mm.inputs[1])
        a = mm.outputs[0]
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader")
    L.new(a, mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(b.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs["Surface"])
    return m


def snow_mat(P, name="snow", drift=False):
    """雪。白に近い、青みの少しある白。むらと細かい凹凸で、平らな白い板に見えないようにする。
    drift: 広い平らな面用に、2〜4m の吹きだまりの斑を足す。日陰の面が青く暗くなるのは空の光（common.setup の空は青み）による。"""
    return bmat(name, SNOW_COLOR, P, rough=0.85, spec=0.3, noise=(1.2, 0.04), bump=(9, 0.25),
                noise2=(0.3, 0.05, 0.4, 0.6) if drift else None)


# ---------- 形 ----------
def mesh_obj(name, verts, faces, m, P):
    """頂点（Blender の座標）と面からメッシュの物を作り、P の子にする"""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    o.parent = P
    return o


def prism(name, x0, x1, y0, y1, z0, zr, m, P):
    """切妻の三角柱（壁の上の妻）。棟は x の向き。底は z0、棟は zr"""
    ym = (y0 + y1) / 2
    v = [(x0, y0, z0), (x0, y1, z0), (x0, ym, zr), (x1, y0, z0), (x1, y1, z0), (x1, ym, zr)]
    f = [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)]
    return mesh_obj(name, [G(*p) for p in v], f, m, P)


def slab(name, x0, x1, y0, y1, zlo, zhi, thick, m, P):
    """屋根の傾いた板。(y0, zlo) = 軒、(y1, zhi) = 棟。x は x0..x1。thick は斜面に垂直な厚さ（中心線の両側に半分ずつ）"""
    dy, dz = y1 - y0, zhi - zlo
    ln = math.hypot(dy, dz)
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = (x1 - x0, ln, thick)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.location = G((x0 + x1) / 2, (y0 + y1) / 2, (zlo + zhi) / 2)
    o.rotation_euler = (-math.atan2(dz, dy), 0, 0)   # ゲームの y は Blender で反転するので、角も反転
    o.data.materials.append(m)
    o.parent = P
    return o


def wbox(P, side, p, a0, a1, d0, d1, z0, z1, m, name="w"):
    """壁の面 side（'+y'・'-y'・'+x'・'-x'）に付ける箱。壁面の位置 p、面に沿った座標 a、壁から外への深さ d"""
    if side == "+y":
        return box(name, a0, a1, p + d0, p + d1, z0, z1, m, parent=P)
    if side == "-y":
        return box(name, a0, a1, p - d1, p - d0, z0, z1, m, parent=P)
    if side == "+x":
        return box(name, p + d0, p + d1, a0, a1, z0, z1, m, parent=P)
    return box(name, p - d1, p - d0, a0, a1, z0, z1, m, parent=P)


def slope(ya, za, yb, zb):
    """軒 (ya, za) → 棟 (yb, zb) の斜面の、長さ・斜面に沿った向き・上向きの法線（ゲームの y, z）"""
    dy, dz = yb - ya, zb - za
    ln = math.hypot(dy, dz)
    uy, uz = dy / ln, dz / ln
    ny, nz = -uz, uy
    if nz < 0:
        ny, nz = -ny, -nz
    return ln, uy, uz, ny, nz


def _make_consistent(o):
    """面の向きを外向きにそろえる"""
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    o.select_set(False)


def roof_courses(name, P, x0, x1, ya, za, yb, zb, n_off, pitch, lip, m, m_butt, strip):
    """瓦の段を形で作る。軒 (ya, za) → 棟 (yb, zb) の斜面の上に、下端が lip m 浮いたくさびを pitch m ごとに並べる（ゲーム座標）。
    m_butt: 段の下端の面と、段の上面の下端 strip m の材質（段の影の線になる）"""
    ln, uy, uz, ny, nz = slope(ya, za, yb, zb)
    verts, faces, fmat = [], [], []
    n = max(1, int(ln / pitch))          # 端の短い段は作らず、最後の段を棟まで伸ばす（短い段だと暗い帯が段の外へはみ出す）
    for i in range(n):
        s0, s1 = i * pitch, (ln if i == n - 1 else (i + 1) * pitch + 0.02)
        sm = s0 + min(strip, (s1 - s0) * 0.5)
        nm = lip + (0.01 - lip) * (sm - s0) / (s1 - s0)
        prof = [(s0, n_off), (s0, n_off + lip), (sm, n_off + nm), (s1, n_off + 0.01), (s1, n_off)]
        base = len(verts)
        for x in (x0, x1):
            for s_, nn in prof:
                verts.append(G(x, ya + uy * s_ + ny * nn, za + uz * s_ + nz * nn))
        k = len(prof)
        faces.append(tuple(base + j for j in range(k)))
        fmat.append(0)
        faces.append(tuple(base + k + j for j in reversed(range(k))))
        fmat.append(0)
        for j in range(k):
            j2 = (j + 1) % k
            faces.append((base + j, base + k + j, base + k + j2, base + j2))
            fmat.append(1 if j in (0, 1) else 0)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    me.validate()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    me.materials.append(m_butt)
    for fi, poly in enumerate(me.polygons):
        poly.material_index = fmat[fi]
    o.parent = P
    _make_consistent(o)
    return o


def snow_courses(name, P, x0, x1, ya, za, yb, zb, n_base, depth, pitch, lip, over, m):
    """斜面に積もった雪の塊。瓦の段と同じ pitch で、段ごとに下端が lip 高いくさび型の塊を並べる（雪の上にも段の線が浅く残る）。
    塊は斜面の中心線から n_base 〜 n_base + depth（+ lip）。軒の側は over m だけ斜面の先へ出す（軒先で少し垂れる所は別の部品）。"""
    ln, uy, uz, ny, nz = slope(ya, za, yb, zb)
    verts, faces = [], []
    n = max(1, int(ln / pitch))
    for i in range(n):
        s0 = -over if i == 0 else i * pitch
        s1 = ln if i == n - 1 else (i + 1) * pitch + 0.02
        top0 = n_base + depth + lip
        prof = [(s0, n_base), (s0, top0), (s1, n_base + depth), (s1, n_base)]
        base = len(verts)
        for x in (x0, x1):
            for s_, nn in prof:
                verts.append(G(x, ya + uy * s_ + ny * nn, za + uz * s_ + nz * nn))
        k = len(prof)
        faces.append(tuple(base + j for j in range(k)))
        faces.append(tuple(base + k + j for j in reversed(range(k))))
        for j in range(k):
            j2 = (j + 1) % k
            faces.append((base + j, base + k + j, base + k + j2, base + j2))
    o = mesh_obj(name, verts, faces, m, P)
    o.data.validate()
    _make_consistent(o)
    return o


def snow_edge(name, P, x0, x1, y, z, r, m):
    """軒先の雪の垂れ（x の向きの丸い棒。中心 (y, z)、半径 r）"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=1.0, depth=x1 - x0)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = (0, math.radians(90), 0)
    o.scale = (r, r * 1.25, 1.0)     # 局所の軸: Z = 長さ（回すと世界の x）、X = 高さ、Y = 横（ゲームの y）。上下につぶれた楕円
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.location = G((x0 + x1) / 2, y, z)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    o.parent = P
    return o


def snow_cap(name, P, x0, x1, y0, y1, z0, t, m, inset=0.03, bevel=0.05):
    """平らな上面に載った雪（角を丸めた薄い箱）。縁から inset m 内側に置いて、下の物の縁を少し見せる"""
    return box(name, x0 + inset, x1 - inset, y0 + inset, y1 - inset, z0, z0 + t, m, bevel=bevel, parent=P, seg=2)


# ---------- 窓・飾り ----------
def window_sash(P, side, p, a, z, w, h, frame, glass, glass_hi, sill):
    """引き違いの窓。枠 0.12m（256 で 0.6px → 輪郭として残る太さ）。ガラスは下を濃く上を空の映りで明るく（2 段）。sill: 薄い水切り"""
    fw = 0.12
    # ガラスの前面は壁の外 0.01m（壁の箱の中に入れると隠れる）。枠は 0.08m 出す
    wbox(P, side, p, a - w / 2, a + w / 2, -0.1, 0.01, z, z + h * 0.62, glass)
    wbox(P, side, p, a - w / 2, a + w / 2, -0.1, 0.01, z + h * 0.62, z + h, glass_hi)
    wbox(P, side, p, a - w / 2 - fw, a - w / 2, -0.04, 0.08, z - fw, z + h + fw, frame)
    wbox(P, side, p, a + w / 2, a + w / 2 + fw, -0.04, 0.08, z - fw, z + h + fw, frame)
    wbox(P, side, p, a - w / 2, a + w / 2, -0.04, 0.08, z - fw, z, frame)
    wbox(P, side, p, a - w / 2, a + w / 2, -0.04, 0.08, z + h, z + h + fw, frame)
    wbox(P, side, p, a - 0.05, a + 0.05, -0.05, 0.06, z, z + h, frame)          # 召し合わせ（引き違いの縦の桟）
    wbox(P, side, p, a - w / 2 - 0.1, a + w / 2 + 0.1, -0.02, 0.12, z - fw - 0.06, z - fw + 0.01, sill)


def window_cur(P, side, p, a, z, w, h, frame, glass, glass_hi, sill, kind, cmat):
    """引き違いの窓に、窓ごとのカーテンを掛ける。kind: open（開け）/ left・right（片側）/ both（両側）/ top（上だけ）"""
    window_sash(P, side, p, a, z, w, h, frame, glass, glass_hi, sill)

    def cb(c0, c1, z0, z1):
        wbox(P, side, p, c0, c1, -0.1, 0.02, z0, z1, cmat, name="cur")
    if kind == "left":
        cb(a - w / 2, a - 0.05, z + h * 0.15, z + h)
    elif kind == "right":
        cb(a + 0.05, a + w / 2, z + h * 0.15, z + h)
    elif kind == "both":
        cb(a - w / 2, a - w / 2 + 0.24, z + h * 0.1, z + h)
        cb(a + w / 2 - 0.24, a + w / 2, z + h * 0.1, z + h)
    elif kind == "top":
        cb(a - w / 2, a + w / 2, z + h * 0.55, z + h)


# 夜の灯りを置く範囲を、ガラスの縁から内側へ縮める幅（m）。256 の絵で、壁に沿って 1px = 約 0.21m、高さ 1px = 約 0.17m
LIT_IN_A, LIT_IN_Z, LIT_IN_TOP = 0.26, 0.17, 0.27    # 上は、明るい上枠とカーテンの裾に接するので広く取る


def light_inside(P, before, side, a0, a1, z0, z1, lights_of, d0=None, d1=None):
    """before（部品を作る前の set(P.children)）より後に作った部品のうち、材質が lights_of（{材質: 灯りの名前}）にある物の面を、
    範囲（面 side に沿った a0〜a1・高さ z0〜z1。d0〜d1 は壁と直交する座標）で切り、範囲の中の面だけを灯りの材質（common.light_mat）にする。
    形と昼の見た目は変わらない。縁まで光らせると、縮小で隣の窓枠・カーテン・看板まで灯りの色が掛かる（光る画素が 1 つでもある区画は、
    全体がその画素になる。docs/player-color.md の「本体の描き方の癖」。#962）。"""
    along, across = (0, 1) if side in ("+y", "-y") else (1, 0)
    cuts = [(ax, v) for ax, v in ((along, a0), (along, a1), (2, z0), (2, z1), (across, d0), (across, d1)) if v is not None]
    limits = [(ax, lo, hi) for ax, lo, hi in ((along, a0, a1), (2, z0, z1), (across, d0, d1)) if lo is not None]
    by_name = {m.name: (m, name) for m, name in lights_of.items()}
    for o in set(P.children) - before:
        if len(o.data.materials) != 1 or o.data.materials[0].name not in by_name:
            continue
        o.data.materials.append(light_mat(*by_name[o.data.materials[0].name]))
        move = o.matrix_basis            # 親は原点に置いてあるので、これがそのまま世界の座標
        back = move.inverted()
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for ax, v in cuts:
            at = Vector((0, 0, 0))
            at[ax] = -v if ax == 1 else v    # ゲームの y は Blender で反転（common.G）
            no = Vector((0, 0, 0))
            no[ax] = 1
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=back @ at,
                                   plane_no=(move.to_3x3().transposed() @ no).normalized())
        for f in bm.faces:
            c = move @ f.calc_center_median()
            c.y = -c.y
            if all(lo < c[ax] < hi for ax, lo, hi in limits):
                f.material_index = 1
        bm.to_mesh(o.data)
        bm.free()


def light_window(P, before, side, a, z, w, h, kind, lights_of):
    """window_cur の窓を点ける（kind はカーテンの掛け方）。カーテンの無いガラスの内側だけが光り、カーテンと窓枠は光らない。"""
    a0, a1, z1 = a - w / 2, a + w / 2, z + h
    if kind == "left":
        a0 = a
    elif kind == "right":
        a1 = a
    elif kind == "both":
        a0, a1 = a0 + 0.24, a1 - 0.24
    elif kind == "top":
        z1 = z + h * 0.55
    light_inside(P, before, side, a0 + LIT_IN_A, a1 - LIT_IN_A, z + LIT_IN_Z, z1 - LIT_IN_TOP, lights_of)


def shrub(P, x, y, r, h, m, seed):
    """低い植え込み（つぶした球）。大きさの揺れは seed で決める"""
    rnd = random.Random(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
    o = bpy.context.active_object
    o.name = "shrub"
    o.scale = (r * (0.9 + 0.2 * rnd.random()), r * (0.9 + 0.2 * rnd.random()), h / 2)
    o.location = G(x, y, h / 2 - 0.05)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    o.parent = P
    return o


def ac_unit(P, side, p, a, m_body, m_fan):
    """室外機（0.8×0.3×0.6m）。壁から 0.08m 離して地面に置く。前面に暗い吹き出しを誇張"""
    wbox(P, side, p, a - 0.42, a + 0.42, 0.08, 0.42, 0.0, 0.62, m_body, name="ac")
    wbox(P, side, p, a - 0.22, a + 0.18, 0.42, 0.44, 0.1, 0.52, m_fan, name="acfan")


def flat_shade_caps(objs):
    """円柱の上下の面を平らな陰影にする（滑らかだと上の面が球のように見える）。側面だけ滑らかに"""
    for o in objs:
        for poly in o.data.polygons:
            poly.use_smooth = abs(poly.normal.z) < 0.5
