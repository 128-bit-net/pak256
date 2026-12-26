"""運河のトンネルの、坑口の中の水面（Blender の中で使う。#1222）。MIT License。

坑口の躯体・部品・奥と手前の分け方は道路の坑口（AMI の tunnel_sheet の "expressway"。地面の高さにそろう）をそのまま使い、路面の代わりに
運河の水面を置く。穴の半幅は水面の半幅と同じなので、護岸と笠石は口の脇の壁の中に隠れる。ここでは水面だけを作る。
水面は口の面では地上の運河と同じ色で、奥へ行くほど暗くする（明るいままだと、広い口が屋根だけの覆いに見える）。
"""
import bpy
from mathutils import Vector

import ami_way_surface

DEPTH = (0.30, 5.0)  # 水面のいちばん奥の明るさの倍率（線形）と、そこまでの奥行き（描く単位。升の 1 辺 = 10）
HIGH = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}  # 坑口の向き → 高い側


def _dim(mat, face):
    """水面の材質の写しを、口の面（低い側の辺）から奥へ暗くした物"""
    name = f"{mat.name}_in_{face}"
    found = bpy.data.materials.get(name)
    if found:
        return found
    out = mat.copy()
    out.name = name
    nodes, links = out.node_tree.nodes, out.node_tree.links
    end = next(n for n in nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    lit = end.inputs["Surface"].links[0].from_socket
    geo, dot, ramp = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeVectorMath"), nodes.new("ShaderNodeMapRange")
    black, mix = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeMixShader")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (*HIGH[face], 0)
    links.new(geo.outputs["Position"], dot.inputs[0])
    links.new(dot.outputs["Value"], ramp.inputs["Value"])
    for key, v in (("From Min", -5.0), ("From Max", DEPTH[1] - 5.0), ("To Min", 1.0), ("To Max", DEPTH[0])):
        ramp.inputs[key].default_value = v
    black.inputs["Strength"].default_value = 0.0
    links.new(ramp.outputs["Result"], mix.inputs[0])
    links.new(black.outputs[0], mix.inputs[1])
    links.new(lit, mix.inputs[2])
    links.new(mix.outputs[0], end.inputs["Surface"])
    return out


def install(R, look, cell_face):
    """差し替え: tunnel_sheet の中の路面（build_road）を運河の水面にし、奥の絵で奥へ暗くする。坑口のほかの差し替えより先に呼ぶ。
    look は運河の way.json の look。返す関数は、描いた後に呼んで、4 つの向き × 夏・雪に当たったことを確かめる。"""
    ami_way_surface.install_canal(R, look)  # 水面の材質。当たりの確かめは地上の運河の全部の形が要るので、ここでは使わない
    canal, scope = R.canal_sheet.__globals__, R.tunnel_sheet.__globals__
    render_cell, hits = scope["render_cell"], set()

    def water(paths, lines, *args, **kw):
        d = Vector(paths[0][-1]) - Vector(paths[0][0])
        obs = canal["canal_build"]("ns" if abs(d.y) > abs(d.x) else "ew", None, False, canal["ROAD_STYLE"], None)
        kept = []
        for ob in obs:
            if ob.name.startswith("canal_water"):
                kept.append(ob)
            else:
                bpy.data.objects.remove(ob, do_unlink=True)
        return kept

    def dimmed(cell, *args, **kw):
        face = cell_face(cell)[0]
        if cell.endswith("_back"):
            dark = bpy.data.objects.get("dark")  # 穴の中の暗い壁の影は、水面に口の境で切れる三角の影を落とすので消す
            if dark is not None:
                dark.visible_shadow = False
            for ob in bpy.context.scene.objects:
                if ob.type == "MESH" and ob.name.startswith("canal_water"):
                    for slot in ob.material_slots:
                        slot.material = _dim(slot.material, face)
                    hits.add(cell)
        return render_cell(cell, *args, **kw)

    scope.update(build_road=water, render_cell=dimmed)

    def check():
        if len(hits) != 8:
            raise SystemExit(f"[ami_way] 坑口の中の水面の差し替えが当たらない（AMI の tunnel_sheet の呼び方が変わった）: {sorted(hits)}")
    return check
