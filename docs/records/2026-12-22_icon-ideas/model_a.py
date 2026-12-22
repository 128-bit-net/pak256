"""案 A（実物の絵）の、記号・地面・乗り物の Blender モデル（#912）。MIT License。tools/blender/run.py が読む。流すのは plan_a.py。

絵は 768px（CELL 256 の 3 倍）で、画面の 48px が 1 枚になる。光とカメラの向きは pak256 の物と同じ（common.setup）で、写す広さだけを変える。
- 記号（虫めがね・×・歯車など）は、カメラに正対する板で作り、1 = 画面の 1px。角を丸めて、同じ太陽の光で立体にする。
- 地面・電車・飛行機・停留所・木は、ゲームの座標（m）のまま、写す広さ（scale）で大きさを決める。
"""
import importlib.util
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.join(ROOT, "build", "icon-ideas")
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
from common import G, box, mat  # noqa: E402

CELL = 256
ORIGIN_Y = 128
CAM = Euler((math.radians(60), 0, math.radians(45)))


def lin(rgb):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (c / 255 for c in rgb))


def view(width, dx=0.0, dy=0.0):
    """写す広さ（画面の横幅。m か、記号なら 48）と、原点を画面の真ん中からずらす量（48px の座標。右・下が正）。"""
    cd = bpy.context.scene.camera.data
    cd.ortho_scale = width
    cd.shift_x, cd.shift_y = -dx / 48, dy / 48
    bpy.context.scene.camera.location = CAM.to_matrix() @ Vector((0, 0, 150))


# ---------------------------------------------------------------- 記号（カメラに正対する板。座標は 48px の画面の位置）

def face(z=0.0):
    """カメラに正対する親。子の座標は (右, 上, 手前)。"""
    e = bpy.data.objects.new("face", None)
    bpy.context.scene.collection.objects.link(e)
    e.rotation_euler = CAM
    e.location = CAM.to_matrix() @ Vector((0, 0, z))
    return e


def at(x, y):
    return x - 24, 24 - y


def plate(polys, m, depth=2.0, bevel=0.6, z=0.0, parent=None):
    """多角形（48px の座標。2 つめからは穴）を、角の丸い板にする。depth は厚み。"""
    cu = bpy.data.curves.new("plate", "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = max(0.0, depth / 2 - bevel)
    cu.bevel_depth = bevel
    cu.bevel_resolution = 4
    cu.offset = -bevel
    for pts in polys:
        s = cu.splines.new("POLY")
        s.points.add(len(pts) - 1)
        for p, (x, y) in zip(s.points, pts):
            p.co = (*at(x, y), 0, 1)
        s.use_cyclic_u = True
    o = bpy.data.objects.new("plate", cu)
    bpy.context.scene.collection.objects.link(o)
    o.location = (0, 0, z)
    o.parent = parent or face()
    cu.materials.append(m)
    return o


def ring(cx, cy, r, n=64):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def bar(x0, y0, x1, y1, w, n=10):
    """丸い端の太い線。"""
    a = math.atan2(y1 - y0, x1 - x0)
    r = w / 2
    return ([(x1 + r * math.cos(a - math.pi / 2 + math.pi * i / n), y1 + r * math.sin(a - math.pi / 2 + math.pi * i / n)) for i in range(n + 1)]
            + [(x0 + r * math.cos(a + math.pi / 2 + math.pi * i / n), y0 + r * math.sin(a + math.pi / 2 + math.pi * i / n)) for i in range(n + 1)])


def cross(cx, cy, r, w):
    """× の形（1 枚の多角形）。r は腕の長さ、w は太さ。"""
    h = w / 2
    pts = [(h, -r), (h, -h), (r, -h), (r, h), (h, h), (h, r), (-h, r), (-h, h), (-r, h), (-r, -h), (-h, -h), (-h, -r)]
    c = math.sqrt(0.5)
    return [(cx + (x - y) * c, cy + (x + y) * c) for x, y in pts]


def text(ch, x, y, size, m, z=0.0, depth=1.0, fat=0.03, parent=None):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body = ch
    cu.size = size
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.extrude = depth / 2 / size
    cu.offset = fat
    o = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent or face()
    o.location = (*at(x, y), z)
    cu.materials.append(m)
    return o


def white():
    return mat("sym_white", lin((252, 252, 250)), rough=0.45, spec=0.4, emit=((1, 1, 1), 0.12))


def question(cx, cy, r=4.6, w=3.5):
    """? の形（弧と短い軸で 1 枚・点で 1 枚）。"""
    y = cy - 3.6
    a = [math.radians(t) for t in range(-190, 91, 10)]
    out = [(cx + (r + w / 2) * math.cos(t), y + (r + w / 2) * math.sin(t)) for t in a]
    inn = [(cx + (r - w / 2) * math.cos(t), y + (r - w / 2) * math.sin(t)) for t in a]
    h, foot = w / 2, y + r + w / 2 + 1.7
    # 弧の終わり（真下）から、軸を下へ伸ばす
    hook = [p for p in out if not (p[1] > y and p[0] < cx + h)] + [(cx + h, y + r + 0.6), (cx + h, foot), (cx - h, foot), (cx - h, y + r - w / 2)]
    return [hook + inn[::-1], ring(cx, foot + 3.0, 2.0)]


def query():
    view(48)
    P = face()
    steel = mat("steel", lin((232, 236, 242)), rough=0.35, metal=0.15, spec=0.6)
    plate([bar(34, 34, 41.5, 41.5, 7.5)], mat("grip", lin((206, 120, 48)), rough=0.4), depth=6, bevel=2.6, z=-1, parent=P)
    plate([bar(31.5, 31.5, 34, 34, 4.6)], steel, depth=4, bevel=1.4, z=-1.5, parent=P)
    plate([ring(19.5, 19.5, 16.2), ring(19.5, 19.5, 12.2)], steel, depth=5, bevel=1.7, parent=P)
    plate([ring(19.5, 19.5, 12.6)], mat("glass", lin((214, 238, 250)), rough=0.4, spec=0.3), depth=0.6, bevel=0.1, z=-0.5, parent=P)
    ink = mat("ink", lin((18, 40, 76)), rough=0.8, spec=0.1)
    for q in question(19.6, 19.8):
        plate([q], ink, depth=0.8, bevel=0.1, z=0.6, parent=P)


def remove(m=None):
    view(48)
    plate([cross(24, 24, 19.5, 9.5)], m or white(), depth=6, bevel=1.8)


def remove_red():
    """カーソルの × （赤）。"""
    remove(mat("red", lin((248, 74, 60)), rough=0.45, spec=0.4))


def map_():
    """折り目のある地図。絵（plan_a.py が描く map.png）を 4 枚の面に貼る。"""
    view(48)
    P = face()
    m = bpy.data.materials.new("map")
    m.use_nodes = True
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(WORK, "map.png"))
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7
    xs = [3.5, 13.75, 24, 34.25, 44.5]
    zs = [0, 4.5, 0, 4.5, 0]
    slant = [0, 3.2, 0, 3.2, 0]
    v, f = [], []
    for x, z, s in zip(xs, zs, slant):
        v += [(*at(x, 38.5 + s - 1.6), z), (*at(x, 8.5 + s - 1.6), z)]
    for i in range(4):
        f.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    me = bpy.data.meshes.new("map")
    me.from_pydata(v, [], f)
    uv = me.uv_layers.new()
    for i in range(4):
        for k, (a, t) in enumerate(((i / 4, 0), ((i + 1) / 4, 0), ((i + 1) / 4, 1), (i / 4, 1))):
            uv.data[4 * i + k].uv = (a, t)
    me.materials.append(m)
    o = bpy.data.objects.new("map", me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = P


# ---------------------------------------------------------------- 置いた物を画面の決まった所に収める

def frame(objs, width, cx=24.0, cy=24.0):
    """objs の見える範囲の横幅を width（48px の座標）にし、真ん中を (cx, cy) に置く（カメラだけを動かす）。"""
    bpy.context.view_layer.update()
    inv = CAM.to_matrix().transposed()
    xs, ys = [], []
    dep = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type not in ("MESH", "CURVE", "FONT"):
            continue
        e = o.evaluated_get(dep)
        me = e.to_mesh()
        for v in me.vertices:
            q = inv @ (o.matrix_world @ v.co)
            xs.append(q.x)
            ys.append(q.y)
        e.to_mesh_clear()
    k = (max(xs) - min(xs)) / width      # 48px の座標の 1 あたりの長さ
    cam = bpy.context.scene.camera
    cam.data.ortho_scale = 48 * k
    cam.data.shift_x = cam.data.shift_y = 0
    mx, my = (max(xs) + min(xs)) / 2 - (cx - 24) * k, (max(ys) + min(ys)) / 2 + (cy - 24) * k
    cam.location = CAM.to_matrix() @ Vector((mx, my, 150))


def load(rel, name):
    path = rel if os.path.isabs(rel) else os.path.join(ROOT, rel)
    sys.path.insert(0, os.path.dirname(path))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def made(fn):
    """fn が作った物の並び。"""
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def livery(rgb):
    """会社の色の面（pc_step・pc_zone の材質）を、ふつうの塗りにする（起動のロゴと同じ考え）。"""
    for m in bpy.data.materials:
        if not ("pc_step" in m or "pc_zone" in m) or not m.use_nodes:
            continue
        k = 0.8 + 0.05 * (int(m["pc_step"]) % 8 - 4) if "pc_step" in m else 0.8
        for n in m.node_tree.nodes:
            if n.type == "RGB" and "_fus" not in m.name:     # 飛行機の胴（窓の下の帯だけが会社の色）は白のまま
                n.outputs[0].default_value = (*lin(tuple(min(255, c * k * 1.25) for c in rgb)), 1)
        for key in ("pc_step", "pc_zone"):
            if key in m:
                del m[key]


# ---------------------------------------------------------------- 地面の塊（1 = 画面の 1px）

def grass():
    return mat("grass", lin((104, 158, 70)), rough=0.9, spec=0.1, noise=(0.35, 0.16))


def soil():
    return mat("soil", lin((158, 112, 74)), rough=0.95, spec=0.05, noise=(0.4, 0.12))


def ground(h, height, base, m_top=None):
    """1 辺 2h の地面の塊。height(u, v) は上の面の高さ（u = 東、v = 南。0〜1）、base は底の高さ。升目は 1 辺 n = 2。"""
    n = 2
    def V(i, j, z):
        return G(-h + 2 * h * i / n, -h + 2 * h * j / n, z)
    v = [V(i, j, height(i / n, j / n)) for j in range(n + 1) for i in range(n + 1)]
    k = lambda i, j: j * (n + 1) + i  # noqa: E731
    f, mi = [], []
    for j in range(n):
        for i in range(n):
            f.append((k(i, j + 1), k(i + 1, j + 1), k(i + 1, j), k(i, j)))
            mi.append(0)
    for a in range(n):      # 南（左下）と東（右下）の側面
        for (i0, j0), (i1, j1) in (((a, n), (a + 1, n)), ((n, a + 1), (n, a))):
            b = len(v)
            v += [V(i0, j0, base), V(i1, j1, base)]
            f.append((k(i0, j0), b, b + 1, k(i1, j1)))
            mi.append(1)
    me = bpy.data.meshes.new("ground")
    me.from_pydata(v, [], f)
    me.materials.append(m_top or grass())
    me.materials.append(soil())
    for p, m in zip(me.polygons, mi):
        p.material_index = m
    o = bpy.data.objects.new("ground", me)
    bpy.context.scene.collection.objects.link(o)
    return o


def arrow_pts(cx, cy, length, w, head, head_len):
    """上向きの矢印。"""
    t, b = cy - length / 2, cy + length / 2
    return [(cx, t), (cx + head, t + head_len), (cx + w / 2, t + head_len), (cx + w / 2, b), (cx - w / 2, b), (cx - w / 2, t + head_len), (cx - head, t + head_len)]


H = 14.8     # 画面で横 42px の菱形になる、1 辺の半分


def raise_():
    """真ん中の角が 1 つ上がった地面と、上向きの矢印。"""
    view(48, 0, 11)
    ground(H, lambda u, v: 10.5 if (u, v) == (0.5, 0.5) else 0.0, -6)
    P = face(40)
    plate([arrow_pts(24, 4, 22, 7, 8.2, 9)], white(), depth=5, bevel=1.4, parent=P)


def slope():
    """南（画面の左下）へ下る坂。高さは道具が作る 1 段の坂と同じ割合。面に、下る向きの矢印。"""
    view(48, 0, 3)
    step = 2 * H * math.sqrt(2) / 8 / math.sin(math.radians(60)) * 1.35
    ground(H, lambda u, v: step * (1 - v), -5)
    y0, y1, w, hw, hl = -9.5, 9.5, 2.9, 7.0, 8.5
    z = lambda y: step * (1 - (y + H) / (2 * H)) + 0.25  # noqa: E731
    pts = [(-w, y0), (w, y0), (w, y1 - hl), (hw, y1 - hl), (0, y1), (-hw, y1 - hl), (-w, y1 - hl)]
    me = bpy.data.meshes.new("arrow")
    me.from_pydata([G(x, y, z(y)) for x, y in pts], [], [tuple(range(len(pts)))[::-1]])
    me.materials.append(white())
    o = bpy.data.objects.new("arrow", me)
    bpy.context.scene.collection.objects.link(o)


def under():
    """手前の半分を切り取った地面。奥は草の面、切り口は土の壁、下の段に線路。"""
    view(48, 0, -5.5)
    cut, floor, base = -3.0, -15.0, -19.0
    steel = mat("railhead", lin((240, 242, 244)), rough=0.4)
    wood = mat("sleeper", lin((92, 66, 48)), rough=0.9)
    box("back", -H, H, -H, cut, base, -1.6, soil())
    box("lawn", -H, H, -H, cut, -1.6, 0, grass())
    box("low", -H, H, cut, H, base, floor, soil())
    box("bed", -H, H, cut + 1.5, H - 2.0, floor, floor + 0.5, mat("ballast", lin((150, 148, 146)), rough=0.95, noise=(1.5, 0.2)))
    mid = (cut + 1.5 + H - 2.0) / 2
    for i in range(7):
        x = -H + 2.1 + i * 4.23
        box("sleeper", x - 0.95, x + 0.95, mid - 6.2, mid + 6.2, floor + 0.5, floor + 1.0, wood)
    for s in (-1, 1):
        box("rail", -H, H, mid + s * 3.7 - 0.8, mid + s * 3.7 + 0.8, floor + 1.0, floor + 2.2, steel)


def money():
    """正面を向いた金貨。"""
    view(48)
    gold = mat("gold", lin((255, 214, 84)), rough=0.4, metal=0.0, spec=0.5)
    deep = mat("gold2", lin((250, 190, 56)), rough=0.5)
    P = face()
    plate([ring(24, 24, 18.6), ring(24, 24, 15.2)], gold, depth=4.5, bevel=1.2, parent=P)
    plate([ring(24, 24, 15.6)], deep, depth=2.4, bevel=0.2, parent=P)
    text("$", 24, 24.3, 30, mat("cut", lin((92, 50, 6)), rough=0.8, spec=0.1), z=1.6, depth=0.8, fat=0.045, parent=P)


def gear():
    view(48)
    n, pts = 8, []
    for i in range(n):
        a = 2 * math.pi * i / n + math.pi / 8 * 0
        for r, d in ((14.6, -0.27), (19.8, -0.17), (19.8, 0.17), (14.6, 0.27)):
            pts.append((24 + r * math.sin(a + d), 24 - r * math.cos(a + d)))
    steel = mat("gearsteel", lin((240, 243, 248)), rough=0.4, metal=0.0, spec=0.6)
    P = face()
    plate([pts, ring(24, 24, 6.8)], steel, depth=6, bevel=1.3, parent=P)
    plate([ring(24, 24, 11.6), ring(24, 24, 10.0)], mat("groove", lin((128, 136, 150)), rough=0.5), depth=6.4, bevel=0.2, parent=P)


def pause():
    view(48)
    P = face()
    for x in (12.5, 27.5):
        plate([[(x, 9.5), (x + 8, 9.5), (x + 8, 38.5), (x, 38.5)]], white(), depth=6, bevel=1.7, parent=P)


def badge(mark):
    """右下の丸（+・×）。白い縁・色の面・白い印。"""
    view(48)
    P = face()
    cx = cy = 35.8
    col = {"x": (222, 62, 50), "plus": (70, 172, 76)}[mark]
    plate([ring(cx, cy, 11.2)], white(), depth=2.5, bevel=0.7, parent=P)
    plate([ring(cx, cy, 9.4)], mat("badge", lin(col), rough=0.45), depth=2.5, bevel=0.5, z=0.8, parent=P)
    shape = cross(cx, cy, 6.6, 3.6)
    if mark == "plus":
        c = math.sqrt(0.5)
        shape = [(cx + ((x - cx) - (y - cy)) * c, cy + ((x - cx) + (y - cy)) * c) for x, y in shape]
    plate([shape], white(), depth=2, bevel=0.4, z=2.2, parent=P)


def tree():
    """ケヤキ（PR 902 の木のモデル。plan_a.py が build/icon-ideas/trees/ に取り出す）。"""
    path = os.path.join(ROOT, "objects", "scenery", "trees", "blender", "trees.py")
    if not os.path.isfile(path):
        path = os.path.join(WORK, "trees", "blender", "trees.py")
    mod = load(path, "m_trees")
    frame(made(lambda: mod.build("zelkova_summer_4")), 31, 21, 23)


def halt():
    """バス停の待合（道具の絵の元と同じ、会社の色にしない色）。歩道は縁の外まで続ける。"""
    sys.path.insert(0, os.path.join(ROOT, "objects", "station", "blender"))
    import parts_station as ps
    s = ps.Scene("icon")
    ps.far_walk(s)
    objs = made(lambda: ps.shelter(s, -5.3, 5.3, post_inset=0.6))
    ps.sign_post(s, 7.4, ps.RC1, ps.WZ, s.M["red"], s.M["white"])
    frame(objs, 40, 25, 21)


def tram():
    """路面電車。道路に埋めた線路の上。"""
    mod = load("objects/vehicle/tram/tramcar/blender/tramcar.py", "m_tram")
    objs = made(lambda: mod.build("s"))
    livery((244, 176, 40))
    frame(objs, 42, 24, 22.5)
    asphalt = mat("asphalt", lin((112, 114, 120)), rough=0.95, spec=0.1, noise=(1.0, 0.08))
    steel = mat("tramrail", lin((214, 218, 224)), rough=0.4)
    P = next(o for o in objs if o.type == "EMPTY")
    x, z = P.location.x, P.location.z
    box("street", x - 3.4, x + 3.4, -60, 60, z - 0.5, z - 0.05, asphalt)
    for s in (-1, 1):
        box("rail", x + s * 1.0 - 0.16, x + s * 1.0 + 0.16, -60, 60, z - 0.06, z + 0.0, steel)


def plane():
    mod = load("objects/vehicle/air/airliner_a300/blender/airliner_a300.py", "m_plane")
    objs = made(lambda: mod.build("n"))
    livery((222, 62, 50))
    P = next(o for o in objs if o.type == "EMPTY")
    P.rotation_euler.x = math.radians(26)       # 上の面がカメラを向くように傾けて、翼の形を見せる（旋回しながら上がる姿勢）
    frame(objs, 43, 24, 24)


SCENES = {"query": query, "remove": remove, "remove_red": remove_red, "map": map_, "raise": raise_, "slope": slope, "under": under, "money": money, "gear": gear,
          "pause": pause, "badge_x": lambda: badge("x"), "badge_plus": lambda: badge("plus"), "tree": tree, "halt": halt, "tram": tram, "plane": plane}
VARIANTS = tuple(SCENES)


def build(variant):
    cy = bpy.context.scene.cycles      # 16 分の 1 に縮めて使うので、点の数を減らし、ノイズ除去も切る（1 枚 数秒になる）
    cy.samples, cy.use_denoising = 16, False
    SCENES[variant]()
