"""トンネルの口の案（#1357）の素材を Blender で描く（draw_ideas.py が起動する。Pillow は読まない）。MIT License。

    blender -b --factory-startup --python-exit-code 1 --python top_blender.py -- <出力先> [向き ...]

AMI の道具（sheetlib）のカメラと光、pak256 の坑口の部品（tools/ami_way_deck.portal）をそのまま使い、升 1 つ × 端（1 本・l・r）ごとに次を npz に書く。
- old_pos: 今の坑口の、画面の画素ごとの物の座標（どの画素が上の面・側面・正面・穴の中かを見分ける）
- a_wall: 案 A の壁（今の躯体から笠石を外した物）の色
- c_wall・c_wall_snow・c_wall_pos: 案 C の正面の壁（両端で下がる）の色と座標
- c_earth_pos: 案 C の土の盛り上がりの座標（壁に隠れる所は抜ける）
座標の絵は 1 点だけで取り、にじませない。
"""
import json
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SPEC_PATH = os.path.join(ROOT, "infra", "rail", "pak256_rail_tunnel", "way.json")
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, FACES = argv[0], argv[1:] or ["n", "s", "e", "w"]
sys.argv = sys.argv[:1]
sys.path[:0] = [HERE, os.path.join(ROOT, "tools"), os.path.join(os.environ["AMI_ADDON"], "blender")]
os.chdir(OUT)
import ami_way_deck  # noqa: E402
import ami_way_hooks  # noqa: E402
import ami_way_portal_look as look  # noqa: E402
import shape as F  # noqa: E402

with open(SPEC_PATH, encoding="utf-8") as f:
    SPEC = json.load(f)
ami_way_hooks.pass_dims(SPEC, SPEC_PATH, OUT, os.environ)
import render  # noqa: E402,F401  AMI の描き分けの登録
from mathutils import Vector  # noqa: E402
from sheetlib.core import _apply_modifier  # noqa: E402

R = render.R
G = R.tunnel_sheet.__globals__  # sheetlib の中の部品
TILE, HALF, HEIGHT = 10.0, G["TUNNEL_HOOD"][0], G["TUNNEL_HOOD"][1]
BORE_W, BORE_H = G["TUNNEL_BORE"]
DIRS = {"n": Vector((0, 1)), "s": Vector((0, -1)), "e": Vector((1, 0)), "w": Vector((-1, 0))}
SEEN = G["_TUNNEL_MOUTH_SEEN"]
ENDS = {k: v for k, v in G["TUNNEL_BROAD"].items() if k != "m"}
RGB = tuple(G["_M_WALL"][1][1] * k for k in (1.0, 1.0, 0.90))
assert abs(HEIGHT - F.TOP) < 1e-3, HEIGHT


def world(d, s, t):
    return (s - TILE / 2) * d.x - t * d.y, (s - TILE / 2) * d.y + t * d.x


def hood(d, sides):
    """AMI の _tunnel_sheet と同じ躯体: 升いっぱいの箱に穴を抜く。隣のある側は柱を残さない"""
    rot, n = math.atan2(d.y, d.x), Vector((d.y, -d.x))
    ob = G["mesh_object"]("hood", *G["box"](0, 0, HEIGHT / 2, TILE, 2 * HALF, HEIGHT, rot=rot), G["material"](*G["_M_WALL"]))
    lo, hi = -(TILE if -1 in sides else BORE_W), (TILE if 1 in sides else BORE_W)
    q = n * ((lo + hi) / 2)
    bore = G["mesh_object"]("bore", *G["box"](q.x, q.y, BORE_H / 2 - 0.5, 30, hi - lo, BORE_H + 1.0, rot=rot), G["material"](*G["_M_WALL"]))
    G["boolean"](ob, bore)
    bpy.data.objects.remove(bore, do_unlink=True)
    G["clip_to_tile"](ob, 0.0)
    return ob


def dressed(d, face, sides, snow):
    """今の坑口（躯体と部品）を場面に作る。返すのは、隣のある側（部品の横の座標の符号）"""
    G["clear_models"]()
    hood(d, sides)
    opened, copies = tuple(-s for s in sides), []
    ami_way_deck.portal("top_ideas", d, face in SEEN, snow, BORE_W, BORE_H, HEIGHT, RGB, half=HALF, opened=opened, copies=copies, stone=True)
    for ob in copies:
        bpy.data.objects.remove(ob, do_unlink=True)
    return opened


def drop(*heads):
    for ob in list(bpy.context.scene.objects):
        if ob.type == "MESH" and ob.name.startswith(heads):
            bpy.data.objects.remove(ob, do_unlink=True)


def bodies():
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("clip") and not o.hide_render]


def prism(name, d, outline, s0, s1, mat):
    """(t, z) の輪を s0〜s1 に延ばした柱（輪は凸でなくてよい）"""
    k = len(outline)
    verts = [(*world(d, s, t), z) for s in (s0, s1) for t, z in outline]
    faces = [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)]
    ob = G["mesh_object"](name, verts, faces, mat)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def low_wall(d, opened, snow):
    """案 C の正面の壁: 部品を、両端で下がる縁の下・奥行き DEEP で切り、縁に沿う薄い笠石を載せる"""
    drop("portal_coping", "portal_fade", "portal_earth", "portal_stone", "portal_tuft", "deck_shade")
    # 隣に坑口のある側は、境の向こうの続きまで置く（自分の絵に、屋根の厚みの分だけ続きの画素が入る）
    knots = [-F.BEYOND if -1 in opened else -TILE / 2, *([] if -1 in opened else [-F.WING]), *([] if 1 in opened else [F.WING]), F.BEYOND if 1 in opened else TILE / 2]
    line = [(t, float(F.wall_top(t, opened))) for t in knots]
    plain = G["material"](*G["_M_WALL"])
    (t0, z0), (t1, z1), (t2, z2), (t3, z3) = line[0], line[1], line[-2], line[-1]  # 切る形は、縁の線を升の外まで延ばす
    first, last = (t0 - 1, z0 - (z1 - z0) / (t1 - t0)), (t3 + 1, z3 + (z3 - z2) / (t3 - t2))
    under = [(first[0], -1), *[(t, z - 0.10) for t, z in (first, *line[1:-1], last)], (last[0], -1)]
    for ob in bodies():
        keep = prism("keep", d, under, -0.5, F.DEEP, plain)
        mod = ob.modifiers.new("keep", "BOOLEAN")
        mod.operation, mod.solver, mod.object = "INTERSECT", "EXACT", keep
        _apply_modifier(ob, mod)
        bpy.data.objects.remove(keep, do_unlink=True)
    stone = look.coping("top_ideas_stone", RGB)
    if snow:
        from ami_way_concrete import snowed
        stone = snowed(stone, "top_ideas_stone_snow", rgb=look.SNOW_RIM)
    for i, ((t0, z0), (t1, z1)) in enumerate(zip(line, line[1:])):
        prism(f"low_coping_{i}", d, [(t0, z0 - 0.24), (t0, z0 + 0.0), (t1, z1 + 0.0), (t1, z1 - 0.24)], -0.03, F.DEEP, stone())


def mound(d, opened):
    s, t = np.meshgrid(np.linspace(F.DEEP * 0.55, TILE, 240), np.linspace(-F.BEYOND if -1 in opened else -TILE / 2, F.BEYOND if 1 in opened else TILE / 2, 241), indexing="ij")
    x, y = world(d, s, t)
    z, _ = F.mound(s, t, x, y, opened)
    n, m = x.shape
    k = np.arange(n * m).reshape(n, m)
    quads = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("mound")
    me.from_pydata(np.stack([x, y, z], -1).reshape(-1, 3).tolist(), [], quads.tolist())
    me.materials.append(G["material"](*G["_M_WALL"]))
    ob = bpy.data.objects.new("mound", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def shoot(name, samples=16):
    """描いて (高さ, 幅, 4) の配列で返す（上から下）。色は sRGB の 0〜1、座標の絵はそのままの数"""
    sc = bpy.context.scene
    exr = samples == 1
    sc.eevee.taa_render_samples, sc.render.filter_size = samples, 0.01 if exr else 1.0
    st = sc.render.image_settings
    st.file_format, st.color_mode = ("OPEN_EXR" if exr else "PNG"), "RGBA"
    if exr:
        st.color_depth = "32"
    path = sc.render.filepath = os.path.join(OUT, f"_{name}.{'exr' if exr else 'png'}")
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    v = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(v)
    v = v.reshape(im.size[1], im.size[0], 4)[::-1].copy()
    bpy.data.images.remove(im)
    os.remove(path)
    return v


def flat_material(kind):
    """pos: 物の座標をそのまま光る色にする。hold: 後ろごと抜く"""
    m = bpy.data.materials.get("flat_" + kind)
    if m is None:
        m = bpy.data.materials.new("flat_" + kind)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        if kind == "hold":
            node = nt.nodes.new("ShaderNodeHoldout")
        else:
            node = nt.nodes.new("ShaderNodeEmission")
            add = nt.nodes.new("ShaderNodeVectorMath")  # 負の色は 0 に切られるので、足して正の数にする
            add.inputs[1].default_value = (F.SHIFT,) * 3
            nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"], add.inputs[0])
            nt.links.new(add.outputs[0], node.inputs["Color"])
        nt.links.new(node.outputs[0], out.inputs["Surface"])
    return m


def painted(obs, kind):
    """obs の材質を差し替えて、戻す関数を返す"""
    saved = [(s, s.material) for o in obs for s in o.material_slots]
    for s, _ in saved:
        s.material = flat_material(kind)
    return lambda: [setattr(s, "material", m) for s, m in saved]


def main():
    G["setup_scene"]()
    G["set_anchor"](128 * G["SCALE"])  # 坑口は地面にそろえる（ami_way_blender.lower_mouth）
    print("[top] 端:", ENDS, flush=True)
    for face in FACES:
        d = DIRS[face]
        for end, sides in ENDS.items():
            path, opened = os.path.join(OUT, "..", f"{face}{end}.npz"), tuple(-s for s in sides)
            data = {}
            if os.environ.get("TOP_ONLY") == "c" and os.path.exists(path):
                with np.load(path) as old:
                    data = {k: old[k] for k in ("old_pos", "a_wall")}
            else:
                dressed(d, face, sides, False)
                back = painted(bodies(), "pos")
                data["old_pos"] = shoot("p", 1)
                back()
                drop("portal_coping", "portal_fade", "portal_earth", "portal_stone", "portal_tuft")
                data["a_wall"] = shoot("a")
            for snow in (False, True):
                dressed(d, face, sides, snow)
                low_wall(d, opened, snow)
                walls = bodies()
                earth = mound(d, opened)
                hold = painted([earth], "hold")
                data["c_wall" + "_snow" * snow] = shoot("c")
                if not snow:
                    pos = painted(walls, "pos")
                    data["c_wall_pos"] = shoot("p", 1)
                    pos()
                    hold()
                    hold, pos = painted(walls, "hold"), painted([earth], "pos")
                    data["c_earth_pos"] = shoot("p", 1)
            np.savez_compressed(path, opened=np.array(opened, int), **data)
            print(f"[top] {face}{end}", flush=True)


main()
