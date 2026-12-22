"""#931 の案のうち、Blender で描く物: 工事中（A・B）・地面の柵（A・B）・送電の印の案 B。MIT License。

tools/blender/run.py が読む（決まりは docs/blender-art.md の「モデルの決まり」）。描くのは render_ideas.py。
変種の名前: site_<案>（工事中）・site_<案>_things（同じ物の、地面を抜いた絵。菱形の上にはみ出す所に使う）・
fence_<案>_<left|back|both>・power_<source|dest>_<0|1>。座標はゲームの座標（x = 東、y = 南、z = 上。m）。
"""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
from common import G, box, cyl, mat, pivot  # noqa: E402

VARIANTS = ([f"site_{i}{t}" for i in "ab" for t in ("", "_things")]
            + [f"fence_{i}_{k}" for i in "ab" for k in ("left", "back", "both")]
            + [f"power_{k}_{f}" for k in ("source", "dest") for f in (0, 1)])
HALF = 13.2                 # 升の半分（m）


def lin(*rgb):
    """画面の色（0〜255）→ Blender の線形の色。"""
    return tuple((v / 255 / 12.92) if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in rgb)


def mesh(name, verts, faces, m, parent=None, smooth=False):
    """ゲームの座標の点と面から物を作る（面の表裏はそろえる）。"""
    import bmesh
    me = bpy.data.meshes.new(name)
    me.from_pydata([G(*p) for p in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    if parent:
        o.parent = parent
    return o


def beam(name, a, b, w, h, m, parent=None):
    """2 点 a・b を中心の線にする、幅 w・高さ h の四角い棒。"""
    d = [q - p for p, q in zip(a, b)]
    n = math.hypot(d[0], d[1]) or 1
    side = (-d[1] / n * w / 2, d[0] / n * w / 2, 0) if math.hypot(d[0], d[1]) > 1e-6 else (w / 2, 0, 0)
    length = math.sqrt(sum(v * v for v in d))
    f = [v / length for v in d]
    up = (side[1] * f[2] - side[2] * f[1], side[2] * f[0] - side[0] * f[2], side[0] * f[1] - side[1] * f[0])
    k = h / w
    up = tuple(v * k for v in up)
    v = [tuple(p[i] + s * side[i] + u * up[i] for i in range(3)) for p in (a, b) for s, u in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return mesh(name, v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, parent)


# ---------------------------------------------------------------- 工事中

def soil_mat(name="soil", dark=(134, 102, 70), light=(160, 124, 86)):
    """土。大きな湿った斑・細かい凸凹。"""
    def base(N, L, tc, sep):
        n1 = N.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = 0.22
        n1.inputs["Detail"].default_value = 5
        L.new(tc.outputs["Object"], n1.inputs["Vector"])
        r = N.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.38, 0.62
        r.color_ramp.elements[0].color = (*lin(*dark), 1)
        r.color_ramp.elements[1].color = (*lin(*light), 1)
        L.new(n1.outputs["Fac"], r.inputs["Fac"])
        return r.outputs[0]
    m = mat(name, None, rough=1.0, spec=0.1, base_node=base, noise=(3.0, 0.10), bump=(2.2, 0.9))
    next(n for n in m.node_tree.nodes if n.type == "BUMP").inputs["Distance"].default_value = 0.22
    return m


def ground(holdout):
    m = soil_mat()
    o = mesh("ground", [(-15, -15, 0), (15, -15, 0), (15, 15, 0), (-15, 15, 0)], [(0, 1, 2, 3)], m)
    o.is_holdout = holdout


def ruts(m, p0, p1, p2, p3, gauge=1.9, w=0.62):
    """タイヤの跡（2 本の暗い帯）。4 点の曲線に沿う 1 枚ずつの面なので、重なりの黒い点が出ない。"""
    n, pts = 24, []
    for i in range(n + 1):
        t = i / n
        k = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
        pts.append([sum(c * p[a] for c, p in zip(k, (p0, p1, p2, p3))) for a in (0, 1)])
    for s in (-gauge / 2, gauge / 2):
        v = []
        for i, (x, y) in enumerate(pts):
            (ax, ay), (bx, by) = pts[max(0, i - 1)], pts[min(n, i + 1)]
            q = math.hypot(bx - ax, by - ay)
            px, py = -(by - ay) / q, (bx - ax) / q
            v += [(x + px * (s - w / 2), y + py * (s - w / 2), 0.02), (x + px * (s + w / 2), y + py * (s + w / 2), 0.02)]
        mesh("rut", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], m)


def barrier(inset=0.75):
    """白と橙の板の柵。升の縁から inset 内側を一回りする。板は 0.85m、しまは 1 つ 1.65m（等倍で約 8px）。"""
    orange = mat("orange", lin(236, 112, 28), rough=0.5, noise=(1.2, 0.05))
    white = mat("white", lin(236, 234, 226), rough=0.5, noise=(1.2, 0.04))
    post = mat("post", lin(92, 90, 88), rough=0.6)
    a = HALF - inset
    n = 15
    step = 2 * a / n
    for side in range(4):
        for k in range(n):
            p0, p1 = -a + k * step, -a + (k + 1) * step
            m = orange if (k + side) % 2 == 0 else white
            x0, x1, y0, y1 = [(p0, p1, -a - 0.09, -a + 0.09), (a - 0.09, a + 0.09, p0, p1),
                              (p0, p1, a - 0.09, a + 0.09), (-a - 0.09, -a + 0.09, p0, p1)][side]
            box("board", x0, x1, y0, y1, 1.05, 1.95, m)
        for k in range(5):
            q = -a + 2 * a * k / 5
            x, y = [(q, -a), (a, q), (-q, a), (-a, -q)][side]
            box("leg", x - 0.17, x + 0.17, y - 0.17, y + 0.17, 0, 2.1, post)


def heap(cx, cy, r, h, m, seed):
    """土の山。"""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    n, verts, faces = 28, [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = (i / n * 2 - 1) * r * 1.15, (j / n * 2 - 1) * r * 1.15
            t, d = math.atan2(y, x), math.hypot(x, y) / r
            d /= 1 + 0.10 * math.sin(2 * t + ph[0]) + 0.07 * math.sin(3 * t + ph[1])
            z = h * max(0.0, 1 - d) ** 0.95
            z += 0.10 * h * math.sin(x * 2.1 + ph[2]) * math.sin(y * 1.8 + ph[3]) * min(1.0, z)
            verts.append((cx + x, cy + y, max(z, 0.0) - 0.03))
    for j in range(n):
        for i in range(n):
            q = j * (n + 1) + i
            faces.append((q, q + 1, q + n + 2, q + n + 1))
    mesh("heap", verts, faces, m, smooth=True)


def excavator(x, y, heading):
    """小さな油圧ショベル（約 6m。実物の小型を 1.3 倍に誇張）。"""
    P = pivot("exc", (x, y, 0), heading)
    yel = mat("exc_yellow", lin(238, 178, 30), rough=0.45, noise=(1.5, 0.05))
    dark = mat("exc_dark", lin(52, 52, 54), rough=0.8)
    glass = mat("exc_glass", lin(70, 96, 112), rough=0.2)
    steel = mat("exc_steel", lin(112, 110, 106), rough=0.5)
    for s in (-1, 1):
        box("track", -2.1, 2.1, s * 1.25 - 0.42, s * 1.25 + 0.42, 0, 1.0, dark, bevel=0.35, parent=P, seg=3)
    box("deck", -1.2, 1.2, -0.8, 0.8, 0.6, 1.1, dark, parent=P)
    box("body", -2.3, 1.2, -1.45, 1.45, 1.1, 2.3, yel, bevel=0.15, parent=P)
    box("weight", -2.6, -1.9, -1.35, 1.35, 1.15, 2.1, dark, bevel=0.15, parent=P)
    box("cab", -0.7, 1.15, -1.4, -0.15, 2.3, 3.7, glass, bevel=0.05, parent=P)
    box("roof", -0.8, 1.25, -1.5, -0.05, 3.7, 3.95, yel, parent=P)
    for cx, cy in ((-0.7, -1.4), (1.15, -1.4), (-0.7, -0.15), (1.15, -0.15)):
        box("pillar", cx - 0.12, cx + 0.12, cy - 0.12, cy + 0.12, 2.3, 3.7, yel, parent=P)
    beam("boom", (0.9, 0.55, 2.0), (3.1, 0.55, 4.7), 0.5, 0.62, yel, P)
    beam("arm", (2.8, 0.55, 4.75), (5.1, 0.55, 2.3), 0.42, 0.5, yel, P)
    beam("ram", (1.2, 0.55, 1.7), (2.7, 0.55, 3.4), 0.24, 0.24, steel, P)
    mesh("bucket", [(4.6, 0.0, 2.3), (5.6, 0.0, 2.2), (5.5, 0.0, 1.0), (4.5, 0.0, 0.9), (4.1, 0.0, 1.5),
                    (4.6, 1.1, 2.3), (5.6, 1.1, 2.2), (5.5, 1.1, 1.0), (4.5, 1.1, 0.9), (4.1, 1.1, 1.5)],
         [(0, 1, 2, 3, 4), (5, 6, 7, 8, 9), (0, 1, 6, 5), (1, 2, 7, 6), (2, 3, 8, 7), (3, 4, 9, 8), (4, 0, 5, 9)], steel, P)


def lumber(x0, x1, y0, y1, layers):
    """角材の束（層の間に桟）。"""
    tones = [mat(f"wood{i}", lin(*c), rough=0.8, noise=(1.5, 0.08)) for i, c in enumerate(((206, 164, 104), (188, 146, 90), (218, 180, 122)))]
    dark = mat("stick", lin(96, 72, 46), rough=0.9)
    rnd = random.Random(5)
    z = 0.0
    for _ in range(layers):
        box("stick", x0 + 0.3, x1 - 0.3, y0 + 0.1, y1 - 0.1, z, z + 0.18, dark)
        z += 0.18
        n = 4
        for i in range(n):
            a = y0 + (y1 - y0) * i / n
            e = rnd.uniform(-0.15, 0.15)
            box("timber", x0 + e, x1 + e, a + 0.03, a + (y1 - y0) / n - 0.03, z, z + 0.5, rnd.choice(tones))
        z += 0.5


def pipes(x0, x1, y, m, cut):
    """管の俵積み（3・2 本）。+x の端に口。"""
    r = 0.55
    for lv, n in enumerate((3, 2)):
        for i in range(n):
            yy, z = y + (i * 2 + lv) * r, r + lv * r * 1.73
            cyl("pipe", (x0 + x1) / 2, yy, z, r, x1 - x0, "x", m, verts=20)
            cyl("mouth", x1 + 0.01, yy, z, r * 0.68, 0.04, "x", cut, verts=20)


def bricks(x, y, m, m2):
    """煉瓦の荷 2 つ。"""
    for dx, h, q in ((0, 1.5, m), (2.3, 1.0, m2)):
        box("pallet", x + dx, x + dx + 1.9, y, y + 1.9, 0, 0.2, mat("stick", lin(96, 72, 46), rough=0.9))
        box("bricks", x + dx + 0.05, x + dx + 1.85, y + 0.05, y + 1.85, 0.2, 0.2 + h, q)


def site(idea, things):
    ground(things)
    track = mat("rutm", lin(118, 88, 60), rough=1.0, spec=0.1, noise=(1.8, 0.14), bump=(3, 0.6))
    if idea == "a":
        if not things:
            ruts(track, (-11.8, 6.0), (-4.0, 2.2), (4.0, 6.2), (11.8, 2.6))
        heap(-7.2, -7.4, 1.5, 0.55, soil_mat(), 3)
        heap(6.0, -3.5, 1.2, 0.45, soil_mat(), 8)
        heap(1.5, 9.0, 1.1, 0.4, soil_mat(), 12)
    else:
        if not things:
            ruts(track, (-3.2, 11.8), (-3.0, 5.0), (-0.6, 0.8), (3.4, -2.6))
        heap(-6.4, -5.8, 4.7, 4.6, soil_mat("dug", (104, 76, 50), (128, 96, 64)), 3)
        excavator(3.6, -3.4, (-1.0, 0.12))
        lumber(3.0, 10.4, 5.2, 7.9, 3)
        pipes(-10.4, -4.8, 4.0, mat("pipe", lin(150, 152, 150), rough=0.6, noise=(1, 0.05)), mat("mouth", lin(48, 46, 44), rough=1))
        bricks(6.2, -10.8, mat("brick", lin(168, 88, 62), rough=0.9, noise=(3, 0.12)), mat("brick2", lin(186, 104, 74), rough=0.9, noise=(3, 0.12)))
    barrier()


# ---------------------------------------------------------------- 地面の柵

def run(kind):
    """柵の置き方: (向き, 始め, 終わり) の並び。向き left は x が一定（南西→北西の辺）、back は y が一定（北西→北東の辺）。
    片方だけの柵は、隣の升の分まで続けて描いてから、升の列で切る（つなぎ目が隣の絵と画素で合う）。"""
    return {"left": [("left", -1, 2)], "back": [("back", -1, 2)], "both": [("left", 0, 2), ("back", 0, 2)]}[kind]


def place(side, inner, s0, s1, z0, z1, t0, t1, m, bevel=0.0, name="p"):
    """辺に沿った位置 s（升の角 0〜26.4）と、縁から内側への位置 t（m）で箱を置く。奥の辺だけ 0.02m 上げて、角で同じ面が重ならないようにする。"""
    if side == "back":
        z0, z1 = z0 + 0.02, z1 + 0.02
    a0, a1, b0, b1 = s0 - HALF, s1 - HALF, inner + t0 - HALF, inner + t1 - HALF
    if side == "left":
        return box(name, b0, b1, a0, a1, z0, z1, m, bevel=bevel)
    return box(name, a0, a1, b0, b1, z0, z1, m, bevel=bevel)


def grain(name, colour):
    """木目のある材（木目は長い辺に沿う。x と y のどちらに長くても同じ見え方になるよう、高さの向きだけ細かくする）。"""
    m = mat(name, lin(*colour), rough=0.85, spec=0.2, noise=(1.0, 0.22))
    nz = next(n for n in m.node_tree.nodes if n.type == "TEX_NOISE")
    tc = next(n for n in m.node_tree.nodes if n.type == "TEX_COORD")
    mp = m.node_tree.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.5, 0.5, 6.0)
    m.node_tree.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    m.node_tree.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    return m


def fence_wood(kind):
    """案 A: 質感のある木の柵。柱 6 本（4.4m おき）と、横板 2 段。"""
    boards = [grain(f"board{i}", c) for i, c in enumerate(((150, 112, 72), (136, 100, 64), (164, 126, 84)))]
    posts = [grain(f"fpost{i}", c) for i, c in enumerate(((122, 90, 58), (134, 100, 66)))]
    rnd = random.Random(931)
    n, bay = 6, 26.4 / 6
    jit = [[rnd.uniform(-0.07, 0.07) for _ in range(4)] for _ in range(n)]
    pick = [[rnd.randrange(3) for _ in range(2)] for _ in range(n)]
    for side, u0, u1 in run(kind):
        for k in range(u0 * n, u1 * n):
            i, s = k % n, (k + 0.5) * bay
            place(side, 0.35, s - 0.21, s + 0.21, 0, 2.55 + jit[i][0], 0, 0.42, posts[i % 2], bevel=0.05)
            for lv, z in enumerate((0.75, 1.72)):
                dz = jit[i][1 + lv]
                b0 = 0.35 if kind == "both" and k == 0 else s           # 角の柱から始める
                place(side, 0.35, b0, s + bay, z + dz, z + 0.46 + dz, 0.42, 0.58, boards[pick[i][lv]])
        if kind == "both" and side == "left":
            place(side, 0.35, 0.35, 0.80, 0, 2.6, 0, 0.45, posts[0], bevel=0.05)


def fence_stone(kind):
    """案 B: 石の低い壁（2 段と笠石）に、鉄の手すり。"""
    stones = [mat(f"stone{i}", lin(*c), rough=0.9, spec=0.2, noise=(1.6, 0.10), bump=(5, 0.4))
              for i, c in enumerate(((152, 146, 132), (134, 128, 116), (166, 160, 146), (144, 134, 118)))]
    cap = mat("cap", lin(178, 174, 162), rough=0.85, spec=0.2, noise=(1.2, 0.06))
    gap = mat("gap", lin(84, 80, 72), rough=1)
    iron = mat("iron", lin(50, 56, 60), rough=0.5, metal=0.0)
    rnd = random.Random(17)
    rows = []
    for _ in range(2):                                # 升で一回りする石の並び
        n = 15
        w = [rnd.uniform(0.75, 1.3) for _ in range(n)]
        cut = [0.0]
        for v in w:
            cut.append(cut[-1] + v / sum(w) * 26.4)
        shift = rnd.uniform(0, 1.5)
        rows.append([(a + shift, b + shift, rnd.randrange(4), rnd.uniform(-0.03, 0.03)) for a, b in zip(cut, cut[1:])])
    for side, u0, u1 in run(kind):
        corner = kind == "both"
        lo = 0.2 if corner else -26.4
        place(side, 0.2, lo, u1 * 26.4, 0, 1.2, 0.06, 0.60, gap)
        for r, row in enumerate(rows):
            for t in range(u0 - 1, u1):
                for a, b, c, e in row:
                    a_, b_ = max(a + t * 26.4 + 0.05, lo), b + t * 26.4 - 0.05
                    if b_ - a_ > 0.25:
                        place(side, 0.2, a_, b_, 0.02 + r * 0.62, 0.58 + r * 0.62, 0.0, 0.70 + e, stones[c], bevel=0.05)
        for t in range(u0 * 8, u1 * 8):               # 笠石は 3.3m ずつ
            a, b = t * 3.3 + 0.04, (t + 1) * 3.3 - 0.04
            place(side, 0.2, max(a, 0.12) if corner else a, b, 1.22, 1.44, -0.08, 0.80, cap, bevel=0.03)
        for k in range(u0 * 6, u1 * 6):
            s = (k + 0.5) * 4.4
            place(side, 0.2, s - 0.15, s + 0.15, 1.44, 2.62, 0.2, 0.5, iron)
        place(side, 0.2, lo + 0.2, u1 * 26.4, 2.55, 2.83, 0.17, 0.53, iron)
        place(side, 0.2, lo + 0.2, u1 * 26.4, 1.92, 2.12, 0.25, 0.45, iron)


# ---------------------------------------------------------------- 送電の印（案 B）

# 今の稲妻と三角の形（升の中心からの px。x は右、y は上）
BOLT = [(10, 34), (-20, -6), (-2, -6), (-12, -40), (24, 6), (4, 6), (22, 34)]
TRI = {"source": [(0, 9), (12, -9), (-12, -9)], "dest": [(0, -9), (12, 9), (-12, 9)]}
COLOUR = {("source", 1): (255, 200, 20), ("source", 0): (128, 112, 60), ("dest", 1): (60, 172, 250), ("dest", 0): (66, 98, 122)}


def plate(name, pts, cx, z, front, thick, k, m):
    """目の方を向いて立つ、厚みのある板。pts は px、cx は右へのずれ（m）、front は手前へのずれ（m）。"""
    q = math.sqrt(0.5)
    v = []
    for t in (front, front - thick):
        for x, y in pts:
            s = x * k / 6.857 + cx
            v.append((s * q + t * q, -s * q + t * q, z + y * k / 5.94))
    n = len(pts)
    o = mesh(name, v, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m)
    md = o.modifiers.new("b", "BEVEL")
    md.width, md.segments, md.limit_method = 0.16, 2, "ANGLE"
    return o


def power(kind, frame):
    col = COLOUR[kind, frame]
    face = mat("face", lin(*col), rough=0.35, spec=0.5, emit=(lin(*col), 0.35 if frame else 0.05))
    ink = mat("ink", lin(34, 34, 38), rough=0.6)
    stone = mat("base", lin(150, 150, 142), rough=0.85, noise=(1.0, 0.05))
    ring = mat("ring", lin(*(int(v * 0.86) for v in col)), rough=0.5)
    cyl("foot", 0, 0, 0.3, 5.3, 0.6, "z", stone, verts=64)
    cyl("ring", 0, 0, 0.75, 4.9, 0.34, "z", ring, verts=64)
    cyl("top", 0, 0, 1.0, 4.3, 0.36, "z", ink, verts=64)
    # 縁取り（少し大きい黒い板）を奥に、色の板を手前に
    grown = {"bolt": (BOLT, -1.3, 7.5, 0.0, 0.92), "tri": (TRI[kind], 3.55, 2.55, 1.6, 0.86)}
    for name, (pts, cx, z, front, k) in grown.items():
        plate(name + "_ink", grow(pts, 3.2), cx, z, front, 1.3, k, ink)
        plate(name, pts, cx, z, front + 0.45, 0.5, k, face)


def grow(pts, d):
    """多角形を d（px）だけ外へ広げる。"""
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    s = 1 if area > 0 else -1
    out = []
    for i, p in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        n = []
        for q, r in ((a, p), (p, b)):
            ln = math.hypot(r[0] - q[0], r[1] - q[1])
            n.append((s * (r[1] - q[1]) / ln, -s * (r[0] - q[0]) / ln))
        k = 1 + n[0][0] * n[1][0] + n[0][1] * n[1][1]
        k = max(k, 0.55)                              # とがった角が伸びすぎないように
        out.append((p[0] + d * (n[0][0] + n[1][0]) / k, p[1] + d * (n[0][1] + n[1][1]) / k))
    return out


def build(variant):
    what, *rest = variant.split("_")
    if what == "site":
        site(rest[0], len(rest) > 1)
    elif what == "fence":
        {"a": fence_wood, "b": fence_stone}[rest[0]](rest[1])
    else:
        power(rest[0], int(rest[1]))
