"""坑口の土の盛り上がり（#1353）に要る素材を、Blender の中で描く。MIT License。

坑口のシートを描き終えた後に、同じカメラ・光・部品で、向き × 端（1 本・l・r・m）ごとに次を out/<名前>/mound/<向き><端>.npz に書く。
- box: 今の坑口（箱の形）の、画素ごとの物の座標。どの画素が上の面・側面・口の面かを見分けるのに使う
- wall・wall_snow・wall_pos: 正面の低い壁（両端で下がる）の色（夏・雪）と座標
土の形と色は描かない（ami_way_mound.py が numpy で塗る。形も色も、描き直さずに直せる）。寸法は shape.json で渡す。
"""
import dataclasses
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

import ami_way_mound as mound
import ami_way_portal_look as look
from ami_way_concrete import snowed

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender"))
import common  # noqa: E402  描く呼び出しは common.render だけ（test_slots.py）

TILE = mound.TILE
DIRS = {k: Vector(v) for k, v in mound.DIRS.items()}
# 低い壁に使わない部品（笠石は下がる縁に沿って作り直す。土・石・草は箱の上の面の物）
DROPPED = ("portal_coping", "portal_fade", "portal_earth", "portal_stone", "portal_tuft", "deck_shade")


def _bodies():
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("clip") and not o.hide_render]


def _remove(obs):
    for ob in obs:
        bpy.data.objects.remove(ob, do_unlink=True)


def _dressed(G, name, d, seen, sides, snow, bore, rgb, dress, plate):
    """今の坑口（AMI の _tunnel_sheet と同じ躯体と、部品）を場面に作る。返すのは隣に坑口のある側（部品の横の座標の符号）。
    dress は部品を足す関数（ami_way_blender.portal_dress）、plate は口の上に道路の名板を付けるか"""
    half, height = G["TUNNEL_HOOD"]
    bore_w, bore_h = bore
    plain = G["material"](*G["_M_WALL"])
    rot, n = math.atan2(d.y, d.x), Vector((d.y, -d.x))
    G["clear_models"]()
    hood = G["mesh_object"]("hood", *G["box"](0, 0, height / 2, TILE, 2 * half, height, rot=rot), plain)
    lo, hi = -(TILE if -1 in sides else bore_w), (TILE if 1 in sides else bore_w)
    q = n * ((lo + hi) / 2)
    hole = G["mesh_object"]("bore", *G["box"](q.x, q.y, bore_h / 2 - 0.5, 30, hi - lo, bore_h + 1.0, rot=rot), plain)
    G["boolean"](hood, hole)
    _remove([hole])
    G["clip_to_tile"](hood, 0.0)
    opened, copies = tuple(-s for s in sides), []
    dress(name, d, seen, snow, bore_w, bore_h, height, rgb, half=half, **({"opened": opened, "copies": copies} if sides else {}))
    _remove(copies)
    if plate:  # 寸法と材質は AMI の tunnel_sheet の plate と同じ
        q = d * (-TILE / 2 - 0.06)
        board = G["mesh_object"]("plate", *G["box"](q.x, q.y, bore_h + 0.3, 0.12, 2.2, 0.4, rot=rot), G["material"]("tunnel_plate", (0.85, 0.55, 0.12)))
        G["clip_to_tile"](board, 0.3)
    return opened


def _prism(G, name, d, outline, s0, s1, mat):
    """(t, z) の輪を s0〜s1 に延ばした柱（輪は凸でなくてよい）"""
    import bmesh
    k = len(outline)
    verts = [((s - TILE / 2) * d.x - t * d.y, (s - TILE / 2) * d.y + t * d.x, z) for s in (s0, s1) for t, z in outline]
    faces = [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)]
    ob = G["mesh_object"](name, verts, faces, mat)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def _low_wall(G, name, d, shape, opened, snow, rgb):
    """正面の低い壁: 部品を、両端で下がる縁の下・奥行き DEEP で切り、縁に沿う薄い笠石を載せる"""
    from sheetlib.core import _apply_modifier
    _remove([o for o in _bodies() if o.name.startswith(DROPPED)])
    # 隣に坑口のある側は、境の向こうの続きまで置く（自分の絵に、屋根の厚みの分だけ続きの画素が入る）
    left, right = ([-mound.BEYOND] if -1 in opened else [-TILE / 2, -shape.wing]), ([mound.BEYOND] if 1 in opened else [shape.wing, TILE / 2])
    line = [(t, float(shape.wall_top(t, opened))) for t in left + right]

    def beyond(p, q):
        """線 p → q を、升の外へ 1 だけ延ばした点（切る形の端が、壁の端と重ならないように）"""
        t = q[0] + math.copysign(1.0, q[0] - p[0])
        return t, q[1] + (q[1] - p[1]) / (q[0] - p[0]) * (t - q[0])

    first, last = beyond(line[1], line[0]), beyond(line[-2], line[-1])
    under = [(first[0], -1.0), *[(t, z - 0.10) for t, z in (first, *line[1:-1], last)], (last[0], -1.0)]
    plain = G["material"](*G["_M_WALL"])
    for ob in _bodies():
        keep = _prism(G, "keep", d, under, -0.5, mound.DEEP, plain)
        mod = ob.modifiers.new("keep", "BOOLEAN")
        mod.operation, mod.solver, mod.object = "INTERSECT", "EXACT", keep
        _apply_modifier(ob, mod)
        _remove([keep])
    stone = look.coping(f"{name}_stone", rgb)
    if snow:
        stone = snowed(stone, f"{name}_low_snow", rgb=look.SNOW_RIM, slant=0.5)  # 下がる縁にも雪を載せる
    for i, ((t0, z0), (t1, z1)) in enumerate(zip(line, line[1:])):
        _prism(G, f"low_coping_{i}", d, [(t0, z0 - mound.COPING), (t0, z0), (t1, z1), (t1, z1 - mound.COPING)], -0.03, mound.DEEP, stone())


def _position_material():
    """物の座標をそのまま光る色にする材質（負の色は 0 に切られるので SHIFT を足す）"""
    m = bpy.data.materials.get("mound_position")
    if m is None:
        m = bpy.data.materials.new("mound_position")
        m.use_nodes = True
        tree = m.node_tree
        tree.nodes.clear()
        emit, add = tree.nodes.new("ShaderNodeEmission"), tree.nodes.new("ShaderNodeVectorMath")
        add.inputs[1].default_value = (mound.SHIFT,) * 3
        tree.links.new(tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"], add.inputs[0])
        tree.links.new(add.outputs[0], emit.inputs["Color"])
        tree.links.new(emit.outputs[0], tree.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


def _shoot(folder, position=False):
    """場面を描いて (高さ, 幅, 4) の配列（上から下）で返す。position は、画素の真ん中 1 点の座標（にじませない）。設定は元に戻す"""
    sc = bpy.context.scene
    st = sc.render.image_settings
    keep = [(sc.eevee, "taa_render_samples"), (sc.render, "filter_size"), (st, "file_format"), (st, "color_mode"), (st, "color_depth"), (sc.render, "filepath")]
    saved = [(o, k, getattr(o, k)) for o, k in keep]
    slots = [(s, s.material) for o in _bodies() for s in o.material_slots] if position else []
    path = os.path.join(folder, "shot.exr" if position else "shot.png")
    try:
        for s, _ in slots:
            s.material = _position_material()
        st.file_format, st.color_mode, st.color_depth = ("OPEN_EXR", "RGBA", "32") if position else ("PNG", "RGBA", "8")
        if position:
            sc.eevee.taa_render_samples, sc.render.filter_size = 1, 0.01
        common.render(path)
    finally:
        for s, m in slots:
            s.material = m
        for o, k, v in saved:
            setattr(o, k, v)
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    v = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(v)
    v = v.reshape(im.size[1], im.size[0], 4)[::-1].copy()
    bpy.data.images.remove(im)
    os.remove(path)
    if position:
        v[..., :3] -= mound.SHIFT
    return v


def draw(R, name, kind, bore_w, clearance, ends, dress, plates, cover):
    """坑口のシートを描いた後に呼ぶ。bore_w は穴の半幅、ends は端の添字 → 隣に坑口のある側（AMI の TUNNEL_BROAD）、
    dress は躯体に部品を足す関数、plates は口の上に名板のある端の添字、cover は way.json の mound"""
    G = R.tunnel_sheet.__globals__
    folder = os.path.join(os.getcwd(), "mound")
    os.makedirs(folder, exist_ok=True)
    half, height = G["TUNNEL_HOOD"]
    if abs(height - mound.TOP) > 1e-3 or abs(half - TILE / 2) > 1e-3:
        raise SystemExit(f"[ami_way] 土の盛り上がりの高さ・幅が、躯体と合わない（ami_way_mound.TOP）: {half} × {height}")
    shape = mound.COVERS[cover][0].around(bore_w, *clearance)
    with open(os.path.join(folder, "shape.json"), "w", encoding="utf-8") as f:
        json.dump(dataclasses.asdict(shape), f)
    rgb = tuple(G["_M_WALL"][1][1] * k for k in (1.0, 1.0, 0.90))  # ami_way_blender.tunnel_portal と同じ
    tag, bore = f"pak256_mound_{kind}", (bore_w, G["TUNNEL_BORE"][1])
    G["set_anchor"](128 * G["SCALE"])  # 坑口は地面にそろえる（ami_way_blender.lower_mouth）
    for face, d in DIRS.items():
        seen = face in G["_TUNNEL_MOUTH_SEEN"]
        for end, sides in ends.items():
            opened = _dressed(G, tag, d, seen, sides, False, bore, rgb, dress, end in plates)
            data = {"opened": np.array(opened, int), "box": _shoot(folder, True)}
            _low_wall(G, tag, d, shape, opened, False, rgb)
            data.update(wall=_shoot(folder), wall_pos=_shoot(folder, True))
            _dressed(G, tag, d, seen, sides, True, bore, rgb, dress, end in plates)
            _low_wall(G, tag, d, shape, opened, True, rgb)
            data["wall_snow"] = _shoot(folder)
            np.savez_compressed(os.path.join(folder, f"{face}{end}.npz"), **data)
    G["clear_models"]()
