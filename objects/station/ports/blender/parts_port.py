"""港の Blender モデルが共有する部品（#849）。MIT License。bpy の中だけで読み込む。

座標は draw_ports.py と同じ「水の向き water・陸の端 0 → 水の端 1 の s・岸に沿う t（どちらもタイルの幅を 1）」と、水面からの高さ z（m）。
water は "s"（+y。画面の左下）・"e"（+x。右下）・"n"（-y）・"w"（-x）。会社の色の面は pcbox・pccyl で、面の向き（上・左下・右下）ごとに段を決める。
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "tools", "blender"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import parts_snow as SN  # noqa: E402
from common import G, box, cyl, light_mat, mat, player_mat  # noqa: E402

TILE = 26.4
SLOPE_M = 32 / 5.94                    # 坂の 1 段の高さ（m。draw_ports.py の SLOPE_M）
STEP_TOP, STEP_SW, STEP_SE = 6, 5, 4   # 会社の色の面の段（上・左下の面・右下の面）
UNDER = (0.20, 0.20, 0.20)


def to_uv(water, s, t):
    if water == "s":
        return t, s
    if water == "n":
        return t, 1 - s
    if water == "e":
        return s, t
    return 1 - s, t


def xy(water, s, t):
    u, v = to_uv(water, s, t)
    return (u - 0.5) * TILE, (v - 0.5) * TILE


def hexa(name, bottom, top, m, parent=None):
    """8 点の立体。bottom・top は (x, y, z)（ゲーム座標）4 点ずつ（同じ順の輪）。"""
    me = bpy.data.meshes.new(name)
    verts = [G(*p) for p in list(bottom) + list(top)]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    me.from_pydata(verts, [], faces)
    me.update()
    me.validate()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    # 面の向きを外向きにそろえる
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    if parent:
        o.parent = parent
    return o


def wbox(water, s0, s1, t0, t1, z0, z1, m, parent=None, name="b", bevel=0.0):
    """(s, t) の範囲の箱。"""
    x0, y0 = xy(water, s0, t0)
    x1, y1 = xy(water, s1, t1)
    return box(name, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), z0, z1, m, bevel=bevel, parent=parent)


def wslab(water, s0, s1, t0, t1, z_s0, z_s1, thick, m, parent=None, name="slab"):
    """上面の高さが s の向きに z_s0 → z_s1 と変わる板（斜路）。"""
    def ring(z_a, z_b, dz):
        return [(*xy(water, s0, t0), z_a + dz), (*xy(water, s1, t0), z_b + dz),
                (*xy(water, s1, t1), z_b + dz), (*xy(water, s0, t1), z_a + dz)]
    return hexa(name, ring(z_s0, z_s1, -thick), ring(z_s0, z_s1, 0.0), m, parent)


def recolor_faces(o, spec_for_normal):
    """面の向きで材質を切り替える。spec_for_normal(n) は (段, 色2 か) か None（None は元の材質 0）。"""
    me = o.data
    slots = {}
    for p in me.polygons:
        spec = spec_for_normal(p.normal)
        if spec is None:
            continue
        if spec not in slots:
            me.materials.append(pc_mat(*spec))
            slots[spec] = len(me.materials) - 1
        p.material_index = slots[spec]
    return o


PLAYER = True                          # False なら道具の絵: 会社の色にせず、描いた色（paint_mat）で描く
ICON_PAINT = (0.40, 0.045, 0.035)      # 道具の絵の、色1 の面の描いた色（停留所の道具の絵と同じ）


def set_player(flag):
    global PLAYER
    PLAYER = flag


def pc_mat(step, sub=False):
    if not PLAYER:
        k = {6: 1.0, 5: 0.92, 4: 0.78, 3: 0.65}.get(step, 0.8)
        if sub:
            return mat(f"paints{step}", (0.45 * k, 0.33 * k, 0.04 * k), rough=0.5)
        return mat(f"paint{step}", tuple(c * k for c in ICON_PAINT), rough=0.5)
    return player_mat(mat(f"pc{'s' if sub else ''}{step}", UNDER, rough=0.5, spec=0.4), step, sub)


def face_step(n, sub=False, top=True):
    """法線から会社の色の段を決める（Blender の -y = ゲームの +y = 画面の左下の面）。"""
    if n.z > 0.5:
        return (STEP_TOP, sub) if top else None
    if n.y < -0.5:
        return (STEP_SW, sub)
    if n.x > 0.5:
        return (STEP_SE, sub)
    return None


def pcbox(water, s0, s1, t0, t1, z0, z1, base, sub=False, top=True, parent=None, name="pc", bevel=0.0):
    """会社の色の箱（見える 3 面だけ。top=False なら上を除く）。"""
    o = wbox(water, s0, s1, t0, t1, z0, z1, base, parent, name, bevel)
    return recolor_faces(o, lambda n: face_step(n, sub, top))


def pccyl(x, y, z, r, length, base, sub=False, parent=None, name="pccyl", verts=20):
    """軸が z の円柱。上の面は段 6、側面は法線の向きで段 5・4・3（円柱は面が曲がっているので、向きで分ける）。"""
    o = cyl(name, x, y, z, r, length, "z", base, verts=verts, parent=parent)

    def spec(n):
        if n.z > 0.5:
            return (STEP_TOP, sub)
        if abs(n.z) > 0.5:
            return None
        if n.y < -0.2:
            return (STEP_SW, sub)
        if n.x > 0.2:
            return (STEP_SE, sub)
        return (3, sub)
    return recolor_faces(o, spec)


class Snow:
    """港の雪（#1026）。on が False（夏）なら何も置かない。位置は s・t（タイルの幅を 1）。"""

    def __init__(self, water, on, P):
        self.water, self.on, self.P = water, on, P
        self.lap = SN.LAP / TILE if on else 0.0       # 床の上面を、t の大きい側（南・東）の隣の升へかぶせる長さ

    def __bool__(self):
        return self.on

    def sheet(self, s0, s1, t0, t1, z, th, ends=(True, True, True, True), ribs=None, **kw):
        """高さ z（数か、s の関数）の面に積もった雪。ends は (s の小さい側, 大きい側, t の小さい側, 大きい側) の縁を潜らせるか。
        ribs は、t の向きに並ぶ筋の (間隔, 1 本の位置, 半幅, 足す厚み)（m。位置は t × TILE）。"""
        if not self:
            return
        height = z if callable(z) else (lambda s: z)
        e = (ends[2], ends[3], ends[0], ends[1])       # sheet の u = t、v = s（筋の並ぶ向きが u）
        SN.sheet(self.P, (t0 * TILE, t1 * TILE), (s0 * TILE, s1 * TILE),
                 lambda u, v: (*xy(self.water, v / TILE, u / TILE), height(v / TILE)), th, e, ribs=ribs, **kw)

    def swept(self, mats, stops, along="s"):
        """寄せた雪のすそ。材質 mats に、along（s か t）の位置ごとの残る量 stops（parts_snow.dust）で雪を混ぜる。"""
        if not self:
            return
        (x0, y0), (x1, y1) = xy(self.water, 0, 0), xy(self.water, *((1, 0) if along == "s" else (0, 1)))
        k = ((x1 - x0) / TILE, (y1 - y0) / TILE)
        for m in mats:
            SN.dust(m, self.P, [(k[0] * x0 + k[1] * y0 + q * TILE, v) for q, v in stops], k)

    def cap(self, s0, s1, t0, t1, z, k=1.0, inset=0.10):
        """荷の上の雪。縁は inset m だけ空けて、下の物の縁を見せる。"""
        i = inset / TILE
        self.sheet(s0 + i, s1 - i, t0 + i, t1 - i, z, SN.AMOUNT["cap"] * k, edge=0.22, sway=0.18, step=0.12, name="snowcap")

    def hut_roof(self, s0, s1, t0, t1, z):
        """待合の小屋の平らな屋根の雪。縁は会社の色1 の屋根を残す。"""
        k = 0.42 / TILE
        self.sheet(s0 + k, s1 - k, t0 + k, t1 - k, z, SN.AMOUNT["roof"], edge=0.35, sway=0.15, step=0.12, name="snowroof")


def materials():
    return dict(
        timber=mat("timber", (0.26, 0.17, 0.10), rough=0.85, noise=(9, 0.12), bump=(60, 0.15)),
        timber2=mat("timber2", (0.24, 0.157, 0.092), rough=0.85, noise=(11, 0.12), bump=(60, 0.15)),
        timber3=mat("timber3", (0.28, 0.185, 0.108), rough=0.85, noise=(7, 0.12), bump=(60, 0.15)),
        pile=mat("pile", (0.10, 0.075, 0.055), rough=0.9, noise=(6, 0.25), grime=0.5, height=3.0, bump=(30, 0.3)),
        beam=mat("beam", (0.12, 0.09, 0.065), rough=0.9, noise=(5, 0.2)),
        iron=mat("iron", (0.035, 0.037, 0.042), rough=0.55, metal=0.6, noise=(8, 0.15)),
        steel=mat("steel", (0.28, 0.29, 0.31), rough=0.4, metal=0.6),
        rubber=mat("rubber", (0.015, 0.015, 0.017), rough=0.9, spec=0.15),
        concrete=mat("concrete", (0.40, 0.39, 0.37), rough=0.9, spec=0.2, noise=(1.0, 0.08), bump=(40, 0.12)),
        concrete_wall=mat("concrete_wall", (0.30, 0.295, 0.28), rough=0.92, spec=0.15, noise=(1.2, 0.10), grime=0.55, height=SLOPE_M, bump=(35, 0.14)),
        coping=mat("coping", (0.58, 0.57, 0.53), rough=0.85, noise=(2, 0.06), bump=(50, 0.1)),
        joint=mat("joint", (0.14, 0.14, 0.14), rough=0.95),
        line=mat("line", (0.62, 0.48, 0.05), rough=0.7),
        wall_hut=mat("wall_hut", (0.50, 0.44, 0.34), rough=0.8, noise=(6, 0.1)),
        roof_hut=mat("roof_hut", (0.17, 0.045, 0.03), rough=0.6, noise=(5, 0.06)),
        glass=mat("glass", (0.12, 0.17, 0.22), rough=0.08, spec=0.6),
        post=mat("post", (0.10, 0.11, 0.12), rough=0.5, metal=0.4),
        red=mat("red", (0.45, 0.03, 0.02), rough=0.4),
        yellow=mat("yellow", (0.70, 0.50, 0.02), rough=0.6),
        wall_shed=mat("wall_shed", (0.52, 0.46, 0.36), rough=0.8, noise=(5, 0.1), grime=0.3, height=4.0),
        crate=mat("crate", (0.30, 0.18, 0.09), rough=0.8, noise=(10, 0.15)),
        door=mat("door", (0.04, 0.045, 0.05), rough=0.7),
        white=mat("white", (0.80, 0.80, 0.78), rough=0.5),
        lamp=mat("lamp", (0.9, 0.85, 0.6), rough=0.3, emit=((0.9, 0.85, 0.6), 1.0)),
    )


def plank_mat(M, i):
    return (M["timber"], M["timber2"], M["timber3"])[(i * 7 + i // 3) % 3]


def bollard(water, s, t, z, M, head_player, sub=False, parent=None):
    """鋳鉄の係船柱（台・首・頭）。頭は head_player なら会社の色。"""
    x, y = xy(water, s, t)
    cyl("boll_base", x, y, z + 0.09, 0.40, 0.18, "z", M["iron"], verts=18, parent=parent)
    cyl("boll_neck", x, y, z + 0.32, 0.24, 0.40, "z", M["iron"], verts=18, parent=parent)
    if head_player:
        pccyl(x, y, z + 0.60, 0.40, 0.20, M["iron"], sub, parent, "boll_head")
    else:
        cyl("boll_head", x, y, z + 0.60, 0.40, 0.20, "z", M["iron"], verts=18, parent=parent)


def stop_sign(water, s, t, z, M, parent=None):
    """停留所の標識（今の絵と同じ黄。会社の色にしない）。丸板は、停留所の標識と同じ決まりで夜に灯る（stop_sheet.sign_colors。#1028）。"""
    x, y = xy(water, s, t)
    ring, disc = light_mat(M["white"], "lamp"), light_mat(M["yellow"], "lamp")
    box("signpole", x - 0.06, x + 0.06, y - 0.06, y + 0.06, z, z + 3.3, M["steel"], parent=parent)
    for ax in ("x", "y"):
        cyl("sign_" + ax, x, y, z + 3.0, 0.6, 0.1, ax, ring, verts=26, parent=parent)
        cyl("signin_" + ax, x + (0.06 if ax == "x" else 0), y + (0.06 if ax == "y" else 0), z + 3.0, 0.43, 0.02, ax, disc, verts=26, parent=parent)


# ---- 道路の軸 a・c（運河の船着き場。draw_stops.py の box_a_c と同じ考え方）----
def axy(axis, a, c):
    """a・c（タイルの幅を 1）→ (x, y)（m）。NS は a = v（y）・c = u（x）、EW は a = u・c = v。"""
    u, v = (c, a) if axis == "NS" else (a, c)
    return (u - 0.5) * TILE, (v - 0.5) * TILE


def abox(axis, a0, a1, c0, c1, z0, z1, m, parent=None, name="b", player=None, top=True):
    x0, y0 = axy(axis, a0, c0)
    x1, y1 = axy(axis, a1, c1)
    o = box(name, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), z0, z1, m, parent=parent)
    if player is not None:
        recolor_faces(o, lambda n: face_step(n, player, top))
    return o
