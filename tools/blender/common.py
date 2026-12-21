"""Blender の中で動く共通部品: 場面（カメラ・光・縮尺）・材質・箱・描き出し。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る）。Blender の外では tools/blender/post.py を使う。
座標は「ゲームの座標」（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）。Blender へは (x, -y, z) で渡す。
カメラは正射影（60°, 0, 45°）で、1 タイル = 26.4m の菱形が 2:1 になる。光は太陽 1 つと空（今の絵の日向 : 日陰 = 1 : 0.78 に合わせた。docs/blender-art.md）。
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import device  # noqa: E402

TILE_M = 26.4
PXM = 256 / (TILE_M * math.sqrt(2))   # 画面で水平の 1m の px（約 6.86）


def G(x, y, z):
    return (x, -y, z)


def setup(cell=256, origin_y=192, ss=3, samples=48):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    r = sc.render
    r.engine = "CYCLES"
    device.apply(sc)   # GPU（OptiX・ノイズ除去も GPU）か CPU。環境変数 PAK256_BLENDER_DEVICE（device.py）
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    r.resolution_x = r.resolution_y = cell * ss
    r.resolution_percentage = 100
    r.film_transparent = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.92, 0.96, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.65
    sc.world = w
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cd.ortho_scale = cell / PXM
    cam = bpy.data.objects.new("cam", cd)
    cam.rotation_euler = (math.radians(60), 0, math.radians(45))
    fwd = cam.rotation_euler.to_matrix() @ Vector((0, 0, -1))
    cam.location = -fwd * 120
    cd.clip_end = 400
    cd.shift_y = (origin_y - cell / 2) / cell
    sc.collection.objects.link(cam)
    sc.camera = cam
    sd = bpy.data.lights.new("sun", "SUN")
    sd.energy = 2.0
    sd.angle = math.radians(4)
    sun = bpy.data.objects.new("sun", sd)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-45))   # 画面の左上から（AMI の sheetlib と同じ）
    sc.collection.objects.link(sun)
    return sc


def principled(m):
    m.use_nodes = True
    nt = m.node_tree
    return nt, nt.nodes, nt.links, next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")


def scalar_to_color(N, L, out):
    c = N.new("ShaderNodeCombineColor")
    for k in ("Red", "Green", "Blue"):
        L.new(out, c.inputs[k])
    return c.outputs[0]


def mul(N, L, a, b):
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 1.0
    L.new(a, mx.inputs["A"])
    L.new(b, mx.inputs["B"])
    return mx.outputs["Result"]


def mat(name, color, rough=0.6, metal=0.0, spec=0.5, emit=None, noise=None, grime=0.0, height=4.0, bump=None, coat=0.0,
        base_node=None):
    """Principled の材質。noise=(scale, amount): 塗りのむら。grime: 下ほど暗い汚れ(0〜1)。bump=(scale, strength): 細かい凹凸。
    base_node(N, L, tc, sep) -> 色の出力 を渡すと基本色をそれで置き換える（模様の材質用）"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    nt, N, L, b = principled(m)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.1
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs["Vector"])
    if base_node:
        cur = base_node(N, L, tc, sep)
    else:
        rgb = N.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = (*color, 1)
        cur = rgb.outputs[0]
    if noise:
        sc_, amt = noise
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = sc_
        nz.inputs["Detail"].default_value = 4
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = 1 - amt
        mr.inputs["To Max"].default_value = 1 + amt
        L.new(nz.outputs["Fac"], mr.inputs["Value"])
        cur = mul(N, L, cur, scalar_to_color(N, L, mr.outputs[0]))
    if grime:
        mr2 = N.new("ShaderNodeMapRange")
        mr2.inputs["From Min"].default_value = 0.0
        mr2.inputs["From Max"].default_value = height * 0.25
        mr2.inputs["To Min"].default_value = 1 - grime
        mr2.inputs["To Max"].default_value = 1.0
        mr2.clamp = True
        L.new(sep.outputs["Z"], mr2.inputs["Value"])
        cur = mul(N, L, cur, scalar_to_color(N, L, mr2.outputs[0]))
    L.new(cur, b.inputs["Base Color"])
    if bump:
        sc_, st = bump
        nz2 = N.new("ShaderNodeTexNoise")
        nz2.inputs["Scale"].default_value = sc_
        nz2.inputs["Detail"].default_value = 6
        L.new(tc.outputs["Object"], nz2.inputs["Vector"])
        bp = N.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = st
        bp.inputs["Distance"].default_value = 0.05
        L.new(nz2.outputs["Fac"], bp.inputs["Height"])
        L.new(bp.outputs["Normal"], b.inputs["Normal"])
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    return m


def box(name, x0, x1, y0, y1, z0, z1, m, bevel=0.0, parent=None, seg=2):
    """ゲーム座標の箱（x0<x1 など）。bevel>0 で角を丸める"""
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    o.location = G((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        md = o.modifiers.new("b", "BEVEL")
        md.width = bevel
        md.segments = seg
        md.limit_method = "ANGLE"
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def cyl(name, x, y, z, r, length, axis, m, verts=24, parent=None):
    """軸 axis('x'|'y'|'z') の円柱。中心 (x,y,z)"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=length)
    o = bpy.context.active_object
    o.name = name
    if axis == "x":
        o.rotation_euler = (0, math.radians(90), 0)
    elif axis == "y":
        o.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    o.location = G(x, y, z)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def pivot(name, loc_game, heading_game):
    """向き (hx, hy)（ゲーム座標）に前（ローカル +x）を向ける親。ローカルは x=前、y=右（ゲーム座標と同じ向きの符号）"""
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.rotation_euler = (0, 0, math.atan2(-heading_game[1], heading_game[0]))
    e.location = G(*loc_game)
    return e


def render(path):
    if os.path.isfile(path):   # 前回の絵が残っていると、描き出しに失敗しても通ってしまう（下の確かめが効かない）ので先に消す
        os.remove(path)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    if not os.path.isfile(path):   # GPU のエラー（メモリ不足など）で絵が書かれないときも、終了コード 0 で済ませない
        raise RuntimeError(f"絵が書かれなかった: {path}（描き出しの失敗。ログの上のエラーを見る）")


# ---- 会社の色のマスク（docs/player-color.md）----
def player_mat(m, step, sub=False):
    """材質 m を会社の色の面にする。step は会社の色の段（0〜7。暗い方から。tools/playercolor.py の PC1）。
    sub=True なら色2（補助色。PC2）、既定は色1（基調色）。
    面の向きで明るさが変わる（日向・日陰）面は、段が違うので、材質を分けて渡す。"""
    if not 0 <= step <= 7:
        raise ValueError(f"step は 0〜7: {step}")
    m["pc_step"] = step + 8 if sub else step   # playercolor.PALETTE の添字（0〜7 が色1、8〜15 が色2）。材質は名前で使い回されるので、色1 用と色2 用は名前を分ける
    return m


def _srgb_to_linear(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def render_mask(path):
    """会社の色の面だけを段の値（step + 1）で描いたマスクを path に書く。
    全部の面を発光の単色に替え（会社の色の面は (step + 1) / 255、ほかは 0）、1 サンプル・縁のぼかし無しで描く。
    1 画素が 1 つの面だけを映すので、縮めるときの多数決（playercolor.Mask.apply）にそのまま渡せる。描いた後、材質と設定を元に戻す。"""
    sc = bpy.context.scene
    saved = [(o, [s.material for s in o.material_slots]) for o in bpy.data.objects if o.type == "MESH"]
    old = (sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.filter_width, sc.cycles.max_bounces, sc.render.dither_intensity)
    cache = {}

    def flat(value):
        if value not in cache:
            m = bpy.data.materials.new(f"_mask{value}")
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            em = nt.nodes.new("ShaderNodeEmission")
            lin = _srgb_to_linear(value / 255)
            em.inputs["Color"].default_value = (lin, lin, lin, 1)
            em.inputs["Strength"].default_value = 1.0
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            nt.links.new(em.outputs[0], out.inputs["Surface"])
            cache[value] = m
        return cache[value]

    try:
        for o, mats in saved:
            for slot, m in zip(o.material_slots, mats):
                slot.material = flat(int(m["pc_step"]) + 1 if m is not None and "pc_step" in m else 0)
        sc.cycles.samples = 1
        sc.cycles.use_denoising = False
        sc.cycles.filter_width = 0.01
        sc.cycles.max_bounces = 0
        sc.render.dither_intensity = 0.0   # 値にノイズを足さない
        render(path)
    finally:
        for o, mats in saved:
            for slot, m in zip(o.material_slots, mats):
                slot.material = m
        sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.filter_width, sc.cycles.max_bounces, sc.render.dither_intensity = old
        for m in cache.values():
            bpy.data.materials.remove(m)
