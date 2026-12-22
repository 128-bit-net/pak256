"""建てた直後の工事中の敷地（Construction の 0 番）のモデル。MIT License。

tools/blender/run.py が読む（決まりは docs/blender-art.md の「モデルの決まり」）。描くのは render_construction.py。
白と橙の柵で囲った土の上に、土の山・角材・管を小さく低く置く（#941。2×2 升の敷地では同じ絵が 4 つ並ぶので、物の色を土に近づける。
1900 年からの年代に合わないので、重機は置かない）。
変種: site = 全部、things = 地面を抜いた同じ物（菱形の上へはみ出す所に使う）。座標はゲームの座標（x = 東、y = 南、z = 上。m）。
"""
import math
import random

import bpy
from common import G, box, cyl, mat

VARIANTS = ("site", "things")
TILE = 26.4                 # 升の 1 辺（m）
HALF = TILE / 2


def lin(*rgb):
    """画面の色（0〜255）→ Blender の線形の色。"""
    return tuple((v / 255 / 12.92) if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in rgb)


def mesh(name, verts, faces, m, smooth=False):
    """ゲームの座標の点と面から物を作る（面は上を向く並びで渡す）。"""
    me = bpy.data.meshes.new(name)
    me.from_pydata([G(*p) for p in verts], [], [f[::-1] for f in faces])
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    return o


def periodic(m):
    """材質のノイズを、升の 1 辺で一周するノイズに替える（隣の升との境で土の模様が切れない）。
    (x, y) を 2 つの輪に巻いて 4 次元の点にする。輪の 1 周 = 升の 1 辺なので、粒の大きさは変わらない。"""
    N, L = m.node_tree.nodes, m.node_tree.links

    def math_node(op, a, b=None):
        n = N.new("ShaderNodeMath")
        n.operation = op
        L.new(a, n.inputs[0])
        if b is not None:
            n.inputs[1].default_value = b
        return n.outputs[0]

    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(next(n for n in N if n.type == "TEX_COORD").outputs["Object"], sep.inputs["Vector"])
    ring = []
    for axis in "XY":
        turn = math_node("MULTIPLY", sep.outputs[axis], 2 * math.pi / TILE)
        ring += [math_node("MULTIPLY", math_node(op, turn), TILE / (2 * math.pi)) for op in ("COSINE", "SINE")]
    vec = N.new("ShaderNodeCombineXYZ")
    for i in range(3):
        L.new(ring[i], vec.inputs[i])
    for n in [n for n in N if n.type == "TEX_NOISE"]:
        n.noise_dimensions = "4D"
        L.new(vec.outputs[0], n.inputs["Vector"])
        L.new(ring[3], n.inputs["W"])
    return m


def soil(name, dark, light):
    """土。湿った斑と細かい凸凹。"""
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
    return periodic(m)


def ruts(p0, p1, p2, p3, gauge=1.9, w=0.62):
    """タイヤの跡（2 本の暗い帯）。4 点の曲線に沿う 1 枚ずつの面なので、重なりの黒い点が出ない。"""
    m = mat("rut", lin(118, 88, 60), rough=1.0, spec=0.1, noise=(1.8, 0.14), bump=(3, 0.6))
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
        mesh("rut", v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], m)


def barrier(inset=0.75):
    """白と橙の板の柵。升の縁から inset 内側を一回りする。板は 0.85m、しまは 1 つ 1.65m（等倍で約 8px）。
    画面の右の 2 辺（side 0・1）の影は升の外へ落ちるので出さない（隣の升には続きを描けず、縁に暗い帯だけが残る）。"""
    orange = mat("orange", lin(236, 112, 28), rough=0.5, noise=(1.2, 0.05))
    white = mat("white", lin(236, 234, 226), rough=0.5, noise=(1.2, 0.04))
    post = mat("post", lin(92, 90, 88), rough=0.6)
    a, n = HALF - inset, 15
    step = 2 * a / n
    for side in range(4):
        for k in range(n):
            p0, p1 = -a + k * step, -a + (k + 1) * step
            x0, x1, y0, y1 = [(p0, p1, -a - 0.09, -a + 0.09), (a - 0.09, a + 0.09, p0, p1),
                              (p0, p1, a - 0.09, a + 0.09), (-a - 0.09, -a + 0.09, p0, p1)][side]
            b = box("board", x0, x1, y0, y1, 1.05, 1.95, orange if (k + side) % 2 == 0 else white)
            b.visible_shadow = side >= 2
        for k in range(5):
            q = -a + 2 * a * k / 5
            x, y = [(q, -a), (a, q), (-q, a), (-a, -q)][side]
            b = box("leg", x - 0.17, x + 0.17, y - 0.17, y + 0.17, 0, 2.1, post)
            b.visible_shadow = side >= 2


def heap(cx, cy, r, h, m, seed):
    """土の山。"""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    n, verts, faces = 28, [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = (i / n * 2 - 1) * r * 1.2, (j / n * 2 - 1) * r * 1.2
            t, d = math.atan2(y, x), math.hypot(x, y) / r
            d /= 1 + 0.10 * math.sin(2 * t + ph[0]) + 0.07 * math.sin(3 * t + ph[1])
            z = h * max(0.0, 1 - d) ** 0.95
            z += 0.10 * h * math.sin(x * 2.1 + ph[2]) * math.sin(y * 1.8 + ph[3]) * min(1.0, z)
            verts.append((cx + x, cy + y, max(z, 0.0) - 0.03))
    for j in range(n):
        for i in range(n):
            q = j * (n + 1) + i
            faces.append((q, q + n + 1, q + n + 2, q + 1))
    mesh("heap", verts, faces, m, smooth=True)


def lumber(x0, x1, y0, y1, layers):
    """角材の束（層の間に桟）。"""
    tones = [mat(f"wood{i}", lin(*c), rough=0.85, noise=(1.5, 0.08)) for i, c in enumerate(((170, 134, 90), (156, 120, 80), (182, 146, 100)))]
    dark = mat("stick", lin(100, 76, 50), rough=0.9)
    rnd = random.Random(5)
    z, n = 0.0, 4
    for _ in range(layers):
        box("stick", x0 + 0.3, x1 - 0.3, y0 + 0.1, y1 - 0.1, z, z + 0.16, dark)
        z += 0.16
        for i in range(n):
            a, e = y0 + (y1 - y0) * i / n, rnd.uniform(-0.15, 0.15)
            box("timber", x0 + e, x1 + e, a + 0.03, a + (y1 - y0) / n - 0.03, z, z + 0.42, rnd.choice(tones))
        z += 0.42


def pipes(x0, x1, y, r):
    """管の俵積み（3・2 本）。+x の端に口。"""
    m, cut = mat("pipe", lin(142, 122, 100), rough=0.85, noise=(1, 0.06)), mat("mouth", lin(62, 52, 44), rough=1)
    for lv, n in enumerate((3, 2)):
        for i in range(n):
            yy, z = y + (i * 2 + lv) * r, r + lv * r * 1.73
            cyl("pipe", (x0 + x1) / 2, yy, z, r, x1 - x0, "x", m, verts=20)
            cyl("mouth", x1 + 0.01, yy, z, r * 0.66, 0.04, "x", cut, verts=20)


def build(variant):
    ground = soil("soil", (134, 102, 70), (160, 124, 86))
    o = mesh("ground", [(-15, -15, 0), (15, -15, 0), (15, 15, 0), (-15, 15, 0)], [(0, 3, 2, 1)], ground)
    o.is_holdout = variant == "things"
    if variant == "site":
        ruts((-11.8, 3.4), (-4.0, 0.4), (4.0, 3.8), (11.8, 0.6))
    heap(-6.6, -6.2, 3.5, 2.3, soil("dug", (118, 88, 60), (142, 108, 74)), 3)
    lumber(-2.6, 3.4, 7.0, 9.0, 2)
    pipes(3.6, 8.6, -7.6, 0.42)
    barrier()
