"""Blender の中で動く共通部品: 場面（カメラ・光・縮尺）・材質・箱・描き出し。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る）。Blender の外では tools/blender/post.py を使う。
座標は「ゲームの座標」（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）。Blender へは (x, -y, z) で渡す。
カメラは正射影（60°, 0, 45°）で、1 タイル = 26.4m の菱形が 2:1 になる。光は太陽 1 つと空（今の絵の日向 : 日陰 = 1 : 0.78 に合わせた。docs/blender-art.md）。
"""
import math
import os
import re
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import device  # noqa: E402
import slots as gpu_slots  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lights  # noqa: E402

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


def _add_mesh(name, bm, matrix):
    """bmesh の形を matrix で変えてメッシュにし、物を作って場面に置く。bpy.ops の primitive_*_add + transform_apply と同じ物を残す
    （メッシュの名前は "Cube" など呼ぶ側が決める。選んだ物・今の物は、作った物だけになる）。
    bpy.ops は呼ぶたびに場面の全部を更新し、物の数に比例して遅くなるので使わない（#1100）。
    場面を更新しないので、matrix_world を読む側は、先に bpy.context.view_layer.update() を呼ぶ。"""
    for f in bm.faces:
        f.select = True   # bpy.ops は面を選んだ印を残す。印の有無で、角を丸めた形の細部が変わり、絵がまれに 1 画素ずれる
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.transform(matrix)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    objects = bpy.context.view_layer.objects
    for other in list(objects.selected):
        if other:   # 消したばかりの物は、場面を更新するまで None で残る（bpy.ops を呼ばないので更新されない）
            other.select_set(False)
    objects.active = o
    o.select_set(True)
    return o


def box(name, x0, x1, y0, y1, z0, z1, m, bevel=0.0, parent=None, seg=2):
    """ゲーム座標の箱（x0<x1 など）。bevel>0 で角を丸める"""
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_cube(bm, size=1, calc_uvs=True)
    o = _add_mesh("Cube", bm, Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1)))
    o.name = name
    o.location = G((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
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
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=length, calc_uvs=True)
    turn = {"x": (0, math.radians(90), 0), "y": (math.radians(90), 0, 0)}.get(axis, (0, 0, 0))
    o = _add_mesh("Cylinder", bm, Euler(turn).to_matrix().to_4x4())
    o.name = name
    o.location = G(x, y, z)
    o.data.shade_smooth()
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def ico(name, radius=1.0, subdivisions=2):
    """原点の正二十面体の球（材質・位置は呼ぶ側が付ける）。bpy.ops の primitive_ico_sphere_add と同じ物"""
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius, calc_uvs=True)
    o = _add_mesh("Icosphere", bm, Matrix.Identity(4))
    o.name = name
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
    with gpu_slots.gpu_turn(report=lambda line: print(line, flush=True)):   # GPU の鍵は描く間だけ持つ（#1112）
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


# 面の向きごとの会社の色の段（docs/player-color.md の「車両の種類ごとの面」。前 5・側 4・後ろ 3・上 6。下は見えないので 2）
FACE_STEPS = {"front": 5, "side": 4, "rear": 3, "top": 6, "bottom": 2}
PLAYER_UNDER = (0.20, 0.20, 0.20)   # 会社の色の面の下に描く灰（縮めた縁に混ざる色。どの会社の色にも合う）


def _face_class(n):
    """親のローカルでの法線 n（x = 前・y = 右・z = 上）を、前・後ろ・側・上・下に分ける。"""
    ax = max(range(3), key=lambda i: abs(n[i]))
    if ax == 0:
        return "front" if n[0] > 0 else "rear"
    if ax == 1:
        return "side"
    return "top" if n[2] > 0 else "bottom"


def _bisect_z(o, T, z):
    """物 o のメッシュを、親のローカル（T = 親のローカルへの行列）の高さ z の水平な面で切る（形は変えず、辺を足すだけ）。"""
    import bmesh
    from mathutils import Vector

    Ti = T.inverted()
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5,
                           plane_co=Ti @ Vector((0.0, 0.0, z)), plane_no=(T.to_3x3().transposed() @ Vector((0.0, 0.0, 1.0))).normalized())
    bm.to_mesh(o.data)
    bm.free()


def player_paint(P, shifts, sub=False, steps=FACE_STEPS, under=PLAYER_UNDER, end_cap=None):
    """親 P の子の物の面のうち、材質が shifts（{材質: 段のずらし}）にある面を、面の向きごとの会社の色の材質に替える。

    段は steps の向きの段にずらしを足した値（0〜7 に収める）。戸のように車体より暗い面は −2 など。
    向きは P のローカル（x = 前）で決めるので、物の回転・平たい拡大があっても同じ。下の色は under（灰）。
    材質の名前は「元の材質の名前_pc<段>」（色2 は _pcs<段>）。
    end_cap = (z, 材質) を渡すと、前と後ろの向きの面（妻・運転台の前面）の、親のローカルで高さ z より上を、会社の色にせずその材質にする
    （面は z で切る。形は変えない）。連結の継ぎ目で、次の車両の屋根とのすき間から妻の上端が会社の色の点線にのぞかないようにする（#814）。"""
    from mathutils import Vector

    bpy.context.view_layer.update()
    pinv = P.matrix_world.inverted()
    names = {m.name: off for m, off in shifts.items()}
    for o in P.children:
        if o.type != "MESH":
            continue
        me = o.data
        slots = list(me.materials)
        if not any(m is not None and m.name in names for m in slots):
            continue
        T = pinv @ o.matrix_world
        if end_cap:
            _bisect_z(o, T, end_cap[0])
        nm = T.to_3x3().inverted().transposed()
        added = {}
        for p in me.polygons:
            src = slots[p.material_index]
            if src is None or src.name not in names:
                continue
            cls = _face_class((nm @ Vector(p.normal)).normalized())
            if end_cap and cls in ("front", "rear") and (T @ p.center).z > end_cap[0]:
                if "cap" not in added:
                    me.materials.append(end_cap[1])
                    added["cap"] = len(me.materials) - 1
                p.material_index = added["cap"]
                continue
            step = max(0, min(7, steps[cls] + names[src.name]))
            key = f"{src.name}_pc{'s' if sub else ''}{step}"
            if key not in added:
                me.materials.append(player_mat(mat(key, under, rough=0.45, spec=0.5), step, sub))
                added[key] = len(me.materials) - 1
            p.material_index = added[key]


ZONE_EXTRA = {}   # 材質の名前 → 段を調整する関数（player_zone の extra）。同じ Blender の中だけで有効


def player_zone(m, step=4, sub=False, z=None, x=None, shade=True, k=1.0, extra=None):
    """材質 m を、曲面の物（船体・煙突・胴・尾翼）の会社の色の面にする（マスクの描き出しで、面ごとでなく画素ごとに段を決める）。
    step: 側面の段（既定 4）。shade で段の変え方を選ぶ: True（物のローカルの法線。前 = +k・後ろ = −k・上 = +2。FACE_STEPS の前 5・側 4・後ろ 3・上 6 を
    なめらかにした物。x = 前）、"screen"（画面の左右の向きの法線。右向き = −k・左向き = +k・上 = +2。縦の円柱を画面の縦の帯にする）、False（一定）。
    z = (下, 上)・x = (後ろ, 前) を渡すと、物の座標の高さ・前後の位置がその範囲の所だけを会社の色にする。
    extra(N, L, obj, v) は、段の節点（v。段 + 1（色2 は + 8））を受け取って、直した節点を返す関数（尾翼の区切り線を 1 段下げる、など。N・L は node_tree の nodes・links、
    obj は物の座標の出力）。範囲外・材質が違う所はマスクの 0（会社の色にしない）。材質は名前で使い回されるので、色1 用と色2 用は名前を分ける。"""
    import json

    m["pc_zone"] = json.dumps({"step": step, "sub": bool(sub), "z": list(z) if z else None, "x": list(x) if x else None,
                               "shade": shade, "k": k})
    if extra:
        ZONE_EXTRA[m.name] = extra
    return m


def player_keep(m):
    """材質 m の面を、会社の色にしない所として守る（舷窓・錨の穴など、会社の色の面の上の小さな物）。マスクの値 254（`KEEP_BLEND`）。
    縮めるとき、画素のうちこの面の割合だけ暗い色（`playercolor.KEEP_COLOR`）を混ぜる（playercolor.Mask.apply）。前照灯用の `keep_color`（255 = 1 つでも映れば色にしない）とは別。"""
    m["pc_blend"] = 1
    return m


def _zone_mask_material(name, spec, extra=None):
    """player_zone の指定から、マスクを描く発光の材質を作る（値 = 段 + 1（色2 は + 8）を、決まった RGB の段差のある色にする）。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links

    def math_node(op, a, b=None, clamp=False):
        n = N.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def normal_in(space):
        geo = N.new("ShaderNodeNewGeometry")
        vt = N.new("ShaderNodeVectorTransform")
        vt.vector_type = "NORMAL"
        vt.convert_from = "WORLD"
        vt.convert_to = space
        L.new(geo.outputs["Normal"], vt.inputs["Vector"])
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(vt.outputs[0], sep.inputs["Vector"])
        return sep

    sep = normal_in("OBJECT")
    v = float(spec["step"] + 1 + (8 if spec["sub"] else 0))
    shade, k = spec.get("shade", True), float(spec.get("k", 1.0))
    if shade:
        up = math_node("MAXIMUM", sep.outputs["Z"], 0.0)
        side = sep.outputs["X"] if shade is True else math_node("MULTIPLY", normal_in("CAMERA").outputs["X"], -1.0)
        term = math_node("ADD", math_node("MULTIPLY", side, k), math_node("MULTIPLY", up, 2.0))
        v = math_node("ADD", term, v)
    else:
        v = math_node("ADD", 0.0, v)
    obj = N.new("ShaderNodeTexCoord").outputs["Object"]
    if extra:
        v = extra(N, L, obj, v)
    for axis, key in (("Z", "z"), ("X", "x")):
        if spec.get(key):
            zsep = N.new("ShaderNodeSeparateXYZ")
            L.new(obj, zsep.inputs["Vector"])
            lo = math_node("GREATER_THAN", zsep.outputs[axis], float(spec[key][0]))
            hi = math_node("LESS_THAN", zsep.outputs[axis], float(spec[key][1]))
            v = math_node("MULTIPLY", v, math_node("MULTIPLY", lo, hi))
    fac = math_node("DIVIDE", v, 17.0, clamp=True)
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    els[0].position = 0.0
    els[0].color = (0, 0, 0, 1)
    els[1].position = 0.5 / 17
    lin = _srgb_to_linear(1 / 255)
    els[1].color = (lin, lin, lin, 1)
    for kk in range(2, 17):
        e = els.new((kk - 0.5) / 17)
        lin = _srgb_to_linear(kk / 255)
        e.color = (lin, lin, lin, 1)
    L.new(fac, ramp.inputs["Fac"])
    em = N.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    L.new(ramp.outputs["Color"], em.inputs["Color"])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(em.outputs[0], out.inputs["Surface"])
    return m


def _srgb_to_linear(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


KEEP_BLEND = 254   # マスクの値: 縮めるとき、守る割合だけ暗い色を混ぜる面（舷窓・錨の穴。player_keep）
KEEP_VALUE = 255   # マスクの値: 会社の色にしない小さな物（前照灯）。この値が 1 つでも入る画素は色にしない（playercolor.Mask.apply）


def keep_color(m):
    """材質 m を「会社の色の面の中でも、縮めるときの多数決で色に塗り替えない物」にする（前照灯。数画素の小さな物が縁の画素を色に食われる）。"""
    m["pc_keep"] = 1
    return m


def render_mask(path):
    """会社の色の面だけを段の値（step + 1）で描いたマスクを path に書く。
    全部の面を発光の単色に替え（会社の色の面は (step + 1) / 255、ほかは 0）、1 サンプル・縁のぼかし無しで描く。
    1 画素が 1 つの面だけを映すので、縮めるときの多数決（playercolor.Mask.apply）にそのまま渡せる。描いた後、材質と設定を元に戻す。"""
    zone_cache = {}

    def value(m):
        if m is not None and "pc_zone" in m:
            import json
            if m.name not in zone_cache:
                zone_cache[m.name] = _zone_mask_material(f"_zone_{m.name}", json.loads(m["pc_zone"]), ZONE_EXTRA.get(m.name))
            return zone_cache[m.name]
        if m is not None and "pc_blend" in m:
            return KEEP_BLEND
        return int(m["pc_step"]) + 1 if m is not None and "pc_step" in m else (KEEP_VALUE if m is not None and "pc_keep" in m else 0)

    _render_flat(path, value)


def _render_flat(path, value_of):
    """全部の面を発光の単色に替えて path に描き、材質と設定を元に戻す。value_of(材質) は値（0〜255）か、そのまま使う材質を返す。"""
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
                v = value_of(m)
                slot.material = flat(v) if isinstance(v, int) else v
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


# ---- 夜の灯り（tools/lights.py。docs/blender-art.md の「夜の灯り」）----
def light_mat(m, name):
    """材質 m の写しに灯りの印を付けて返す（昼の見た目は m と同じ。名前は `<m>_lit_<灯り>`）。name は lights.LIGHTS の名前。
    灯りにする部品にだけ、返った材質を使う。"""
    lights.value(name)   # 知らない名前はここで止める
    key = f"{m.name}_lit_{name}"
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    c = m.copy()
    c.name = key
    c["light"] = name
    return c


def has_lights():
    return any("light" in m for m in bpy.data.materials)


def render_light_mask(path):
    """灯りの面だけを番号（lights.value）で描いたマスクを path に書く。render_mask と同じで、1 画素が 1 つの面だけを映す。"""
    _render_flat(path, lambda m: lights.value(m["light"]) if m is not None and "light" in m else 0)


# ---- 地面の目印（描いた後に粒を入れる面。objects/airport/blender/render_airport.py。#1202）----
def has_ground():
    return any("ground" in m for m in bpy.data.materials)


def render_ground_mask(path):
    """材質の "ground" の値（1〜255）の面だけを、その値で描いたマスクを path に書く。render_mask と同じで、1 画素が 1 つの面だけを映す。"""
    _render_flat(path, lambda m: int(m["ground"]) if m is not None and "ground" in m else 0)


# ---- 街灯の足元の淡い光（#1126。tools/lights.py の ground_glow）----
def glow_point(x, y, z, parent=None, paved=None, height=None, radius=None):
    """街灯の足元（ゲームの座標）に、地面の光の中心の目印を置く。parent を回せば目印も一緒に回る。
    paved は舗装の材質の名前の並び。渡すと、光は名前が `_<材質>` で終わる物（Kit の flush が作る物）の面にだけ出る。
    半径の中に芝・植え込み・車などのある敷地で使う。1 つの場面の目印は、全部に渡すか、全部に渡さない。
    height を渡すと、目印より height（m）を超えて高い面は照らさない（省くと lights.GLOW_HEIGHT）。
    radius は地面の円の半径（m。省くと lights.GLOW_RADIUS）。"""
    e = bpy.data.objects.new("glow", None)
    bpy.context.collection.objects.link(e)
    e.location = G(x, y, z)
    e.parent = parent
    e["glow"] = True
    if paved:
        e["paved"] = ",".join(paved)
    if height is not None:
        e["height"] = height
    if radius is not None:
        e["radius"] = radius
    return e


def has_glows():
    return any("glow" in o for o in bpy.data.objects)


def render_glow_mask(path):
    """目印（glow_point）を中心にした地面の円を、明るさ（中心 255・縁 0）で描いたマスクを path に書く。
    全部の面を同じ単色の式に替えて描くので、手前の建物に隠れた所は出ない。目印より lights.GLOW_HEIGHT（目印に height があればその値）を超えて高い面は 0（目印に depth があれば、それより低い面も 0）。
    1 サンプル・縁のぼかし無し・色の変換無し（Raw）。"""
    bpy.context.view_layer.update()
    marks = [o for o in bpy.data.objects if "glow" in o]
    points = [(o.matrix_world.translation.copy(), o.get("depth"), o.get("height", lights.GLOW_HEIGHT), o.get("radius", lights.GLOW_RADIUS)) for o in marks]
    paved = {k for o in marks if "paved" in o for k in o["paved"].split(",")}
    tagged = []
    if paved:
        for o in bpy.data.objects:
            name = re.sub(r"\.\d+$", "", o.name)     # 同じ名前の物に Blender が足す .001
            if any(name.endswith("_" + k) for k in paved):
                o["paved"] = 1.0
                tagged.append(o)
        if not tagged:
            raise SystemExit(f"舗装の材質の物が無い: {sorted(paved)}")
    m = bpy.data.materials.new("_glow")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()

    def math(op, a, b=None):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for k, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[k].default_value = v
            elif v is not None:
                L.new(v, n.inputs[k])
        return n.outputs[0]

    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(N.new("ShaderNodeNewGeometry").outputs["Position"], sep.inputs[0])
    val = 0.0
    for p, depth, height, radius in points:
        dx = math("SUBTRACT", sep.outputs["X"], p.x)
        dy = math("SUBTRACT", sep.outputs["Y"], p.y)
        d = math("SQRT", math("ADD", math("MULTIPLY", dx, dx), math("MULTIPLY", dy, dy)))
        near = math("MAXIMUM", math("SUBTRACT", 1.0, math("DIVIDE", d, radius)), 0.0)
        low = math("LESS_THAN", sep.outputs["Z"], p.z + height)
        if depth is not None:     # 目印より depth を超えて低い面は 0（高い台の下へ漏らさない。#1288）
            low = math("MULTIPLY", low, math("GREATER_THAN", sep.outputs["Z"], p.z - depth))
        val = math("MAXIMUM", val, math("MULTIPLY", near, low))
    if paved:     # 舗装の物（上で印を付けた物）だけを残す
        attr = N.new("ShaderNodeAttribute")
        attr.attribute_type, attr.attribute_name = "OBJECT", "paved"
        val = math("MULTIPLY", val, attr.outputs["Fac"])
    comb = N.new("ShaderNodeCombineXYZ")
    for k in range(3):
        L.new(val, comb.inputs[k])
    em = N.new("ShaderNodeEmission")
    L.new(comb.outputs[0], em.inputs["Color"])
    L.new(em.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])
    try:
        _render_data(path, m)
    finally:
        for o in tagged:
            del o["paved"]


def _render_data(path, m):
    """全部の面を材質 m に替え、値をそのまま（Raw・1 サンプル・縁のぼかし無し）path に描いて、m を消し設定を戻す。"""
    sc = bpy.context.scene
    vl = bpy.context.view_layer
    old = (sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.filter_width, sc.cycles.max_bounces,
           sc.render.dither_intensity, sc.view_settings.view_transform)
    try:
        vl.material_override = m
        sc.cycles.samples = 1
        sc.cycles.use_denoising = False
        sc.cycles.filter_width = 0.01
        sc.cycles.max_bounces = 0
        sc.render.dither_intensity = 0.0
        sc.view_settings.view_transform = "Raw"
        render(path)
    finally:
        vl.material_override = None
        (sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.filter_width, sc.cycles.max_bounces,
         sc.render.dither_intensity, sc.view_settings.view_transform) = old
        bpy.data.materials.remove(m)


# ---- 大きい物（複数のタイル）を、1 枚の絵からタイルごとのセルに切るための、タイル番号の絵（tools/blender/cells.py）----
TILE_ID_STEP = 16   # 番号 i の画素の値は (i + 1) * 16（0 は何も無い所）
PIT_DEPTH_M = 0.5   # tile_ground_z より、これより深い面だけを地面へ投影する（敷地の端の地面の板の側面は元のまま）


def render_tile_ids(path, cx, cy, nx, ny, tile=TILE_M):
    """見えている面の足元（ゲームの座標 x・y）が、nx x ny タイルのどのタイルかを、画素の値で描いた絵を path に書く。
    番号 = タイル x + タイル y * nx（敷地の北の角が (0, 0)。cx・cy は、モデルが敷地の中心をカメラの原点に置くためにずらした量 = 敷地の中心の座標）。
    全部の面を発光の単色に替え、1 サンプル・縁のぼかし無し・色の変換無し（Raw）で描く（render_mask と同じ。1 画素が 1 つの面だけを映す）。
    地面より下（掘り下げた穴）を描くモデルは、場面の値 `tile_ground_z`（地面の高さ）を置く。その高さより PIT_DEPTH_M より深い面は、
    視線が地面と交わる点でタイルを決める（穴の底は画面では手前のタイルの所に重なるので、底の位置で決めるとセルの下へはみ出す。#1185）。"""
    sc = bpy.context.scene
    vl = bpy.context.view_layer
    old = (sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.filter_width, sc.cycles.max_bounces,
           sc.render.dither_intensity, sc.view_settings.view_transform)
    m = bpy.data.materials.new("_tile_ids")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()

    def math(op, a, b=None, clamp=False):
        n = N.new("ShaderNodeMath")
        n.operation = op
        if isinstance(a, (int, float)):
            n.inputs[0].default_value = a
        else:
            L.new(a, n.inputs[0])
        if b is not None:
            if isinstance(b, (int, float)):
                n.inputs[1].default_value = b
            else:
                L.new(b, n.inputs[1])
        return n.outputs[0]

    pos = N.new("ShaderNodeNewGeometry").outputs["Position"]
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(pos, sep.inputs[0])
    bx, by = sep.outputs["X"], sep.outputs["Y"]
    ground = sc.get("tile_ground_z")
    if ground is not None:   # 地面より下の面は、カメラへ向かって地面の高さまで戻した点で決める
        view = sc.camera.matrix_world.to_quaternion() @ Vector((0.0, 0.0, 1.0))   # カメラへ向かう向き
        below = math("SUBTRACT", float(ground), sep.outputs["Z"])          # 地面からの深さ
        depth = math("MULTIPLY", below, math("GREATER_THAN", below, PIT_DEPTH_M))
        bx = math("ADD", bx, math("MULTIPLY", depth, view.x / view.z))
        by = math("ADD", by, math("MULTIPLY", depth, view.y / view.z))
    gx = math("ADD", bx, cx)                               # ゲームの x（敷地の北の角が 0）
    gy = math("SUBTRACT", cy, by)                          # ゲームの y（Blender の y は符号が逆）
    tx = math("MINIMUM", math("MAXIMUM", math("FLOOR", math("DIVIDE", gx, tile)), 0), nx - 1)
    ty = math("MINIMUM", math("MAXIMUM", math("FLOOR", math("DIVIDE", gy, tile)), 0), ny - 1)
    idx = math("ADD", tx, math("MULTIPLY", ty, nx))
    val = math("MULTIPLY", math("ADD", idx, 1), TILE_ID_STEP / 255)
    em = N.new("ShaderNodeEmission")
    comb = N.new("ShaderNodeCombineXYZ")
    for k in range(3):
        L.new(val, comb.inputs[k])
    L.new(comb.outputs[0], em.inputs["Color"])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(em.outputs[0], out.inputs["Surface"])
    try:
        vl.material_override = m
        sc.cycles.samples = 1
        sc.cycles.use_denoising = False
        sc.cycles.filter_width = 0.01
        sc.cycles.max_bounces = 0
        sc.render.dither_intensity = 0.0
        sc.view_settings.view_transform = "Raw"
        render(path)
    finally:
        vl.material_override = None
        (sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.filter_width, sc.cycles.max_bounces,
         sc.render.dither_intensity, sc.view_settings.view_transform) = old
        bpy.data.materials.remove(m)
