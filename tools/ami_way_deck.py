"""高架・橋の床まわり（壁・床の縁・桁・橋脚）と坑口の、部品と材質（Blender の中で使う。#953）。MIT License。

AMI の部品の外形（壁の位置・幅・高さ、床と桁の厚み、柱の太さ）は変えない。壁は外形の内側をくぼませて、笠木・柱型・裾を作る。
外へ出るのは橋脚の桁受けと基礎だけで、床の下と升の中に収める。床の上の線路と路面には触らない。
長さは描く単位（1 = 2.64m、タイルの 1 辺 = 10）。縦の 1 は画面で約 16px。

案は環境変数 PAK256_DECK（a・b・c。見本の間だけの仕組み。無ければ今の絵のまま）:
  a 打ち放しの平らな壁。型枠の継ぎ目・笠木・雨だれ。橋は床の縁と桁が青い鋼
  b 柱型のある壁（くぼんだ面を柱型・笠木・裾が囲む）。床の下に持ち送り。線路の橋は、壁を青い鋼の主桁にする
  c 低いコンクリートの地覆に、鋼の柱と目隠し板。床の縁を太い帯に見せる。線路の橋は b と同じ主桁で、色は灰緑
"""
import dataclasses
import math
import os

import bpy
from mathutils import Vector

from ami_way_concrete import Nodes, concrete

VARIANT = os.environ.get("PAK256_DECK", "")
TILE = 10.0
WARM = (1.0, 1.0, 0.90)  # 赤と緑をそろえ、青を少し下げた灰（8 段きざみで割れない。モノレールの桁と同じ）
JOINT = dict(inset=0.22, width=0.11, dark=0.60, dirt=0.13, reach=0.8)  # 桁の継ぎ目（升に 1 つ。橋脚の真上）
STEEL = {"a": (0.18, 0.31, 0.47), "b": (0.18, 0.31, 0.47), "c": (0.21, 0.31, 0.27)}


def grey(v):
    return tuple(v * t for t in WARM)


# ---------------------------------------------------------------- 材質
def marked(make, name, marks):
    """make の材質の写しに、marks(N, 座標) が返す倍率を掛けた材質を返す関数。座標は dict(along=面に沿う横, x, y, z, side, up)。"""
    def made():
        found = bpy.data.materials.get(name)
        if found:
            return found
        from sheetlib.core import SLOPE_DZ
        m = make().copy()
        m.name = name
        m[SLOPE_DZ] = True
        tree = m.node_tree
        N = Nodes(tree)
        color = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
        pos = tree.nodes.new("ShaderNodeSeparateXYZ")
        tree.links.new(tree.nodes.new("ShaderNodeTexCoord").outputs["Object"], pos.inputs[0])
        nor = tree.nodes.new("ShaderNodeSeparateXYZ")
        tree.links.new(tree.nodes.new("ShaderNodeNewGeometry").outputs["Normal"], nor.inputs[0])
        dz = tree.nodes.new("ShaderNodeAttribute")
        dz.attribute_name = SLOPE_DZ
        z = N.sub(pos.outputs[2], dz.outputs["Fac"])
        fx = N.math("GREATER_THAN", N.math("ABSOLUTE", nor.outputs[0]), 0.72)
        along = N.add(N.mul(pos.outputs[0], N.sub(1.0, fx)), N.mul(pos.outputs[1], fx))
        side = N.math("LESS_THAN", N.math("ABSOLUTE", nor.outputs[2]), 0.5)
        k = marks(N, dict(along=along, x=pos.outputs[0], y=pos.outputs[1], z=z, side=side))
        vec = tree.nodes.new("ShaderNodeVectorMath")
        vec.operation = "SCALE"
        tree.links.new(color.links[0].from_socket, vec.inputs[0])
        N.put(vec.inputs["Scale"], k)
        tree.links.new(vec.outputs[0], color)
        return m
    return made


def every(N, v, pitch, at=0.0):
    """v から、pitch おきの線（at だけずらす）までの距離"""
    f = N.math("FRACT", N.math("DIVIDE", N.add(v, TILE + at + pitch / 2), pitch))
    return N.mul(N.math("ABSOLUTE", N.sub(f, 0.5)), pitch)


def drains(make, name, pitch, z, low, dark=0.62, size=0.075, trail=0.20):
    """横の面に、排水の穴（pitch おき、高さ z）と、low まで垂れた跡を描く"""
    def marks(N, p):
        d = every(N, p["along"], pitch, pitch / 2)
        hole = N.mul(N.step(d, size + 0.02, size - 0.02), N.step(N.math("ABSOLUTE", N.sub(p["z"], z)), size, size - 0.03))
        run = N.mul(N.step(d, size + 0.03, 0.0), N.mul(N.step(p["z"], z + 0.02, z - 0.02), N.step(p["z"], low, low + 0.10)))
        return N.mul(N.dark(dark, N.mul(p["side"], hole)), N.dark(trail, N.mul(p["side"], run)))
    return marked(make, name, marks)


def steel(name, rgb, z0, z1):
    """塗装した鋼の横の面: 升に 1 つの添接板と継ぎ目・上下の縁の明暗。上の面（フランジ）は明るい"""
    height = z1 - z0
    base = concrete(name + "_paint", rgb, cloud=0.0, rough=0.7,
                    bands=[(z0, 0.66), (z0 + 0.12 * height, 0.84), (z0 + 0.5 * height, 0.94), (z1 - 0.16 * height, 1.0), (z1 - 0.12 * height, 1.18), (z1, 1.22)])

    def marks(N, p):
        side = p["side"]
        near = every(N, p["along"], TILE, TILE / 2)
        k = N.add(1.0, N.mul(N.mul(side, N.step(near, 0.38, 0.34)), 0.14))
        k = N.mul(k, N.dark(0.50, N.mul(side, N.step(near, 0.08, 0.04))))
        return N.mul(k, N.add(1.0, N.mul(N.sub(1.0, side), 0.30)))
    return marked(base, name, marks)


def capped(make, name, top=1.18, post=None):
    """上の面（笠木の上）を明るくし、post = (間隔, 幅) なら、柱型の所の横の面をくぼんだ面より明るくする"""
    def marks(N, p):
        k = N.add(1.0, N.mul(N.sub(1.0, p["side"]), top - 1.0))
        if post:
            d = every(N, p["along"], post[0], post[0] / 2)
            k = N.mul(k, N.add(1.0, N.mul(N.mul(p["side"], N.step(d, post[1] / 2 + 0.02, post[1] / 2 - 0.02)), 0.16)))
        return k
    return marked(make, name, marks)


# ---------------------------------------------------------------- 壁
class Look:
    """案ごとの形と材質。wall_h は壁の高さ、base_h・body_d は床の板と桁の厚み、road は道路か、bridge は橋か（どれも描く単位）"""

    def __init__(self, sizes, road, bridge):
        self.road, self.bridge, self.v = road, bridge, VARIANT
        self.wu, self.ww, self.wh, self.base_h, self.body_d = sizes
        self.tag = f"pak256_deck_{self.v}_{'road' if road else 'rail'}{'_bridge' if bridge else ''}"
        self.girder_wall = bridge and not road and self.v in ("b", "c")  # 線路の橋の壁を、鋼の主桁にする（下路の桁橋）
        self.coping = 0.15 if self.wh > 0.5 else 0.12
        self.pitch = TILE / 4

    # 壁の断面。(外の面からの引っ込み, 内の面からの引っ込み, 下, 上)
    def wall_shape(self, s, sweep, box, merge):
        wu, ww, h, c = self.wu, self.ww, self.wh, self.coping

        def outline(rows, w0, w1):
            """rows: 下から順の (高さ, 外の引っ込み, 内の引っ込み)"""
            outer = [(s * (w1 - a), z) for z, a, _ in rows]
            inner = [(s * (w0 + b), z) for z, _, b in reversed(rows)]
            return (outer + inner)[::s]

        def shape(path, k):
            w0, w1 = wu * k, (wu + ww) * k
            if self.v == "a" and not self.girder_wall:
                d = 0.03
                return sweep(path, outline([(0.0, d, 0.015), (h - c, d, 0.015), (h - c, 0, 0), (h, 0, 0)], w0, w1))
            if self.v == "c" and not self.girder_wall:
                low = 0.36 * h if self.wh > 0.5 else 0.42 * h
                rows = [(0.0, 0, 0), (low, 0, 0), (low, 0.045, 0.045), (h - 0.09, 0.045, 0.045), (h - 0.09, 0.01, 0.01), (h, 0.01, 0.01)]
                deep, post, bottom, top = 0.04, 0.12, low + 0.003, h - 0.093
            else:
                d = 0.055
                foot = 0.13 if self.wh > 0.5 else 0.09
                if self.girder_wall:
                    foot, c = 0.08, 0.09
                e = 0.03 if self.girder_wall else 0.02
                rows = [(0.0, 0, 0), (foot, 0, 0), (foot, d, e), (h - c, d, e), (h - c, 0, 0), (h, 0, 0)]
                deep, post, bottom, top = d - 0.003, 0.09 if self.girder_wall else 0.34, foot + 0.003, h - c - 0.003
            geo = [sweep(path, outline(rows, w0, w1))]
            # 柱型（主桁では補剛材）: くぼみの中に収め、外の面を越えない。端は升の辺に掛けない
            pitch = TILE / 8 if self.girder_wall else self.pitch
            for q, t in spots(path, pitch):
                n = Vector((t.y, -t.x)) * s
                at = q + n * (w1 - deep / 2)
                geo.append(box(at.x, at.y, (bottom + top) / 2, post, deep - 0.004, top - bottom, rot=math.atan2(t.y, t.x)))
                if self.girder_wall:  # 主桁の内の面の補剛材（奥の壁で見える）
                    at = q + n * (w0 + 0.014)
                    geo.append(box(at.x, at.y, (bottom + top) / 2, post, 0.024, top - bottom, rot=math.atan2(t.y, t.x)))
            return merge(geo)
        return shape

    # ------------------------------------------------------------ 材質
    def wall(self):
        h, c, n, road = self.wh, self.coping, self.tag + "_wall", self.road
        if self.girder_wall:
            return steel(n, STEEL[self.v], 0.0, h)
        rgb = grey(0.60 if road else 0.66)
        if self.v == "a":
            fine = dict(panel=dict(length=TILE / 4, tone=0.0, line=0.16, width=0.09)) if road else dict(
                panel=dict(length=TILE / 6, tone=0.045, line=0.20, width=0.09), streak=dict(top=h - c, length=0.75 * h, dark=0.13, scale=2.2, cover=0.32))
            made = concrete(n + "_c", rgb, cloud=0.0 if road else 0.03, joint=dict(JOINT, dirt=0.0 if road else 0.13),
                            bands=[(0.0, 0.80), (0.10, 0.90), (h - c - 0.09, 0.96), (h - c - 0.03, 0.70), (h - c, 0.70), (h - c + 0.005, 1.10), (h, 1.14)], **fine)
            return capped(made if road else drains(made, n + "_d", TILE / 3, 0.14 * h + 0.03, 0.0), n)
        if self.v == "b":
            f = 0.13 if h > 0.5 else 0.09
            made = concrete(n + "_c", rgb, cloud=0.0, joint=dict(JOINT, dirt=0.0),
                            bands=[(0.0, 0.90), (f - 0.005, 1.04), (f, 0.74), (f + 0.06, 0.80), (h - c - 0.10, 0.78), (h - c - 0.02, 0.62), (h - c, 0.62),
                                   (h - c + 0.005, 1.12), (h, 1.16)])
            return capped(made, n, post=(self.pitch, 0.34))
        low = (0.36 if h > 0.5 else 0.42) * h
        made = concrete(n + "_c", rgb, cloud=0.0, joint=dict(JOINT, dirt=0.0),
                        bands=[(0.0, 0.86), (low - 0.02, 1.10), (low, 0.40), (low + 0.04, 0.46), (h - 0.10, 0.48), (h - 0.09, 1.0), (h, 1.06)])
        return capped(made, n, top=1.12, post=(self.pitch, 0.12))

    def edge(self):
        """床の板の横の面（床の縁）"""
        b, n = self.base_h, self.tag + "_edge"
        if self.bridge:
            return steel(n, STEEL[self.v], -b, 0.0)
        k = {"a": 0.58, "b": 0.72, "c": 0.74}[self.v]
        # 上の縁（壁との境）に影の線、下の縁に水切りの暗い線
        bands = [(-b, 0.62), (-b + 0.035, 0.66), (-b + 0.045, 0.96), (-0.07, 1.0), (-0.05, 0.62), (0.0, 0.58)]
        return concrete(n, grey(k), cloud=0.03, joint=dict(JOINT, dirt=0.0), bands=bands)

    def body(self):
        """床の下の桁の横の面。床の張り出しの影の中"""
        z1, z0 = -self.base_h, -self.base_h - self.body_d
        n = self.tag + "_body"
        if self.bridge:
            return steel(n, tuple(v * 0.92 for v in STEEL[self.v]), z0, z1)
        d = z1 - z0
        return concrete(n, grey(0.52), cloud=0.0, joint=dict(JOINT, dirt=0.0), panel=dict(length=TILE / 4, tone=0.0, line=0.22, width=0.09),
                        bands=[(z0, 0.80), (z0 + 0.06, 0.96), (z1 - 0.55 * d, 0.92), (z1 - 0.15 * d, 0.62), (z1, 0.50)])

    def floor(self):
        """床の板の上の面（線路の道床の外）。目地と、大きなむら"""
        return concrete(self.tag + "_floor", grey(0.53), cloud=0.015, cloud_scale=0.6, joint=dict(JOINT, dark=0.42, dirt=0.0), top_grid=(2.5, 0.08, 0.10))

    def gutter(self):
        """壁の足元の、排水の溝と影"""
        return concrete(self.tag + "_gutter", grey(0.27), cloud=0.0)

    def lip(self):
        """壁の外の足元の細い線（床の板の上の面が 1px のぞくのを、影の線にする）"""
        rgb = tuple(v * 0.45 for v in STEEL[self.v]) if self.bridge else grey(0.28)
        return concrete(self.tag + "_lip", rgb, cloud=0.0)

    def pier(self, top, ground=0.0):
        """高架の橋脚。ground は柱の下端、top は桁の下の面の高さ"""
        g, n = ground, self.tag + "_pier"
        third = (top - g) / 3
        made = concrete(n + "_c", grey(0.44), cloud=0.012, lifts=(g + third, g + 2 * third), lift_dark=0.20,
                        bands=[(g, 0.62), (g + 0.30, 0.78), (g + 1.1, 0.97), (top - 1.0, 1.02), (top - 0.35, 0.90), (top, 0.70)],
                        streak=dict(top=top - 0.2, length=2.0, dark=0.11, scale=1.5, cover=0.28))
        return self.slit(made, n)

    def slit(self, made, name):
        if self.v == "a":
            return marked(made, name, lambda N, p: 1.0)
        width = 0.10 if self.v == "b" else 0.055

        def marks(N, p):
            c = N.math("ABSOLUTE", p["along"])
            d = N.math("MINIMUM", c, N.math("ABSOLUTE", N.sub(c, TILE / 2)))
            return N.dark(0.34, N.mul(p["side"], N.step(d, width + 0.02, width - 0.02)))
        return marked(made, name, marks)

    def bridge_pier(self):
        """橋の柱。本体が 1 段（H）の絵を積むので、高さで変わる模様は段ごとに同じになる物だけ"""
        made = concrete(self.tag + "_column_c", grey(0.46), cloud=0.0, lifts=(0.05,), lift_dark=0.26,
                        panel=dict(length=2.5, tone=0.0, line=0.0, width=0.05))
        return self.slit(made, self.tag + "_column")

    def seat(self):
        return concrete(self.tag + "_seat", grey(0.58), cloud=0.0)


def spots(path, pitch):
    """経路のうち升の中の、pitch おきの (点, 向き)。升の辺からは半分ずらす"""
    out = []
    for a, b in zip(path, path[1:]):
        a, b = Vector((a.x, a.y)), Vector((b.x, b.y))
        d = b - a
        if d.length < 1e-6:
            continue
        t = d.normalized()
        axis = 0 if abs(t.x) >= abs(t.y) else 1
        n = round(TILE / pitch)
        for i in range(n):
            v = -TILE / 2 + pitch * (i + 0.5)
            f = (v - a[axis]) / d[axis]
            if 0 <= f < 1:
                out.append((a + d * f, t))
    return out


# ---------------------------------------------------------------- AMI へ入れる
def install(R, profile, road, bridge, sidewalk=None):
    """差し替え: 高架・橋の壁の形と材質、床の縁・桁・床の上の面の材質を替え、床の下の持ち送りと壁の足元の溝を足す。
    sidewalk は道路の床の歩道の材質 (夏, 雪)。deck_curb の後に呼ぶ。返す関数は、描いた後に呼んで、差し替えが当たったことを確かめる。"""
    if not VARIANT:
        return lambda: None
    scope = (R.road_sheet if road else R.track_sheet).__globals__
    from sheetlib import core, road_parts, wall_parts
    sizes = ((road_parts.EXPWY_WALL_U, road_parts.EXPWY_WALL_W, road_parts.EXPWY_WALL_H) if road else
             (wall_parts.WALL_U, wall_parts.WALL_W, wall_parts.WALL_H))
    body_d = profile.get("body_d", wall_parts.ELEV_BODY_D) if road else wall_parts.ELEV_BODY_D
    look = Look((*sizes, wall_parts.BASE_H, body_d), road, bridge)
    inset = profile.get("body_inset", wall_parts.ELEV_BODY_INSET) if road else wall_parts.ELEV_BODY_INSET
    assemble, layers = scope["assemble"], scope["render_layers"]
    last, hits = {}, set()
    drop = scope.get("ROAD_BASE_DROP", 0.0) if road else 0.0

    def with_walls(parts, paths, *args, **kw):
        swapped = []
        for p in parts:
            if p.name in ("wallL", "wallR"):
                last["call"] = (p, paths, args, kw)
                p = dataclasses.replace(p, material=look.wall(),
                                        shape=look.wall_shape(-1 if p.name == "wallL" else 1, core.sweep, core.box, core.merge))
                hits.add("wall")
            elif p.name == "endw":
                p = dataclasses.replace(p, material=look.wall())
            swapped.append(p)
        return assemble(swapped, paths, *args, **kw)

    def extras():
        """壁と同じ組み立て方で作る、床の下の持ち送りと、壁の足元の溝"""
        part, paths, args, kw = last["call"]
        made = []
        if look.v == "b" and not bridge:
            def bracket(path, k):
                geo = []
                u1, u0 = (look.wu + look.ww - 0.04) * k, (look.wu + look.ww) * k - inset - 0.02
                top = -look.base_h - drop - 0.004
                deep = 0.8 * look.body_d
                for q, t in spots(path, look.pitch):
                    for s in (-1, 1):
                        n = Vector((t.y, -t.x)) * s
                        ring = [(u0, top), (u1, top), (u1, top - 0.10), (u0, top - deep)]
                        verts = [Vector((*(q + n * u + t * e), z)) for e in (-0.17, 0.17) for u, z in ring]
                        geo.append((verts, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]))
                return core.merge(geo)
            made.append(dataclasses.replace(part, name="bracket", tall=False, corridor=None, shape=bracket,
                                            material=concrete(look.tag + "_bracket", grey(0.66), cloud=0.0)))

        def gutter(path, k):
            w = 0.09 if road else 0.13
            z = 0.004 if not road else 0.0
            return core.merge([core.sweep(path, [(s * (look.wu * k - w), z - 0.02), (s * (look.wu * k + 0.02), z - 0.02),
                                                 (s * (look.wu * k + 0.02), z), (s * (look.wu * k - w), z)][::s]) for s in (-1, 1)])
        if not last.get("snow"):
            made.append(dataclasses.replace(part, name="gutter", tall=False, corridor=None, shape=gutter, material=look.gutter()))

        def lip(path, k):
            u1 = (look.wu + look.ww) * k + 0.003
            return core.merge([core.sweep(path, [(s * (u1 - 0.10), -0.02), (s * u1, -0.02), (s * u1, 0.005), (s * (u1 - 0.10), 0.005)][::s]) for s in (-1, 1)])
        made.append(dataclasses.replace(part, name="lip", tall=False, corridor=None, shape=lip, material=look.lip()))
        out = []
        for p in made:
            out += assemble([p], paths, *args, **{k: v for k, v in kw.items() if k not in ("tile", "paved")})
        return out

    def paint(ob, side, top):
        """横と下の面を side、上の面を top の材質にする"""
        ob.data.materials.clear()
        ob.data.materials.append(side)
        ob.data.materials.append(top)
        for f in ob.data.polygons:
            f.material_index = 1 if f.normal.z > 0.5 else 0

    def finished(name, obs, *args, **kw):
        snow = last["snow"] = "_snow_" in name
        for ob in list(obs):
            if ob.name.startswith("elev_body"):
                paint(ob, look.body()(), look.body()())
                hits.add("body")
            elif ob.name.startswith("base"):
                top = ob.data.materials[0] if snow and not road else core.make_material(sidewalk[snow]) if road else look.floor()()
                paint(ob, look.edge()(), top)
                hits.add("base")
        obs += extras()
        return layers(name, obs, *args, **kw)

    scope["assemble"], scope["render_layers"] = with_walls, finished
    skin = dict(profile.get("mat_skin") or {})
    if bridge:
        skin["pier"] = look.bridge_pier()
    profile["mat_skin"] = skin

    def check():
        scope["assemble"], scope["render_layers"] = assemble, layers
        if hits != {"wall", "body", "base"}:
            raise SystemExit(f"[ami_way] 床まわりの差し替えが当たらない（AMI の床の描き方が変わった）: {sorted(hits)}")
    return check


def install_piers(R, road, kwargs):
    """差し替え: 高架の橋脚の材質を替え、桁受けと基礎を足す。kwargs は pier_sheet に渡す引数（mat_skin を書き換える）"""
    if not VARIANT:
        return
    from sheetlib import core, wall_parts
    scope = R.pier_sheet.__globals__["_pier_sheet"].__globals__
    look = Look((0, 0, 1.0, wall_parts.BASE_H, wall_parts.ELEV_BODY_D), road, False)
    under = wall_parts.ELEV_STEPS * core.H - wall_parts.BASE_H - wall_parts.ELEV_BODY_D - kwargs.get("top_drop", 0.0)
    kwargs["mat_skin"] = dict(kwargs["mat_skin"] or {}, pier=look.pier(under))
    place = scope["_pier_place"]
    half = TILE / 2

    def placed(ob, datums, name, slope):
        if ob.name.startswith("pier") and not ob.name.startswith("pier_cap"):
            xs, ys = [v.co.x for v in ob.data.vertices], [v.co.y for v in ob.data.vertices]
            straight = name in ("ns", "ew") or name.startswith("up")
            blocks = [((0.10, 0.10), (0.0, 0.20))]  # (広げる幅（x, y）, 高さの範囲): 基礎
            if straight:
                if look.v == "b":
                    blocks += [((0.07, 0.07), (under - 0.42, under - 0.22)), ((0.16, 0.16), (under - 0.22, under + 0.01))]
                elif look.v == "a":
                    blocks += [((0.10, 0.10), (under - 0.24, under + 0.01))]
                else:
                    blocks += [((-0.10, -0.10), (under - 0.14, under + 0.01))]
            seat = look.seat()()
            for (gx, gy), (z0, z1) in blocks:
                # 升の辺の側へは広げない（隣の升の柱と合わせて 1 本になる）
                x0, x1, y0, y1 = max(min(xs) - gx, -half), min(max(xs) + gx, half), max(min(ys) - gy, -half), min(max(ys) + gy, half)
                block = core.mesh_object("seat", *core.box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0), seat)
                place(block, datums, name, slope)
            if straight:  # 柱の頭は、床の絵より外で桁の横にのぞかないように、桁の下の面で止める（c は支承の下で止める）
                for v in ob.data.vertices:
                    if v.co.z > under:
                        v.co.z = under - (0.14 if look.v == "c" else 0.01)
        place(ob, datums, name, slope)

    scope["_pier_place"] = placed


# ---------------------------------------------------------------- 坑口
def portal(name, d, seen, snow, bore_half, bore_h, height, rgb, half=5.0):
    """坑口の部品。a は ami_way_portal.dress のまま、b・c は口の面に柱・帯・くぼんだ面を足す"""
    import ami_way_portal
    from sheetlib.core import box, clip_to_tile, mesh_object

    if VARIANT == "a":
        return ami_way_portal.dress(name, d, seen, snow, bore_half, bore_h, height, rgb, half=half)
    if VARIANT == "b":
        ami_way_portal.dress(name, d, seen, snow, bore_half, bore_h, height, rgb, half=half, coping=(0.30, 0.16, 0.42), frame=0.42,
                             weeps=((bore_half + 0.42 + half - 0.62) / 2,), weep_z=0.7)
    else:
        ami_way_portal.dress(name, d, seen, snow, bore_half, bore_h, height, rgb, half=half, coping=(0.22, 0.13, 0.34), frame=0.26,
                             weeps=(half - 0.75,), weep_z=0.7)
    # 躯体: 大きなむらをやめ、口の面を部品より暗くして、部品を浮き立たせる
    k = 0.84 if VARIANT == "b" else 0.92
    wall = concrete(f"{name}_body", rgb, cloud=0.0, top_grid=(2.5, 0.14, 0.15), panel=dict(length=2.5, tone=0.0, line=0.14, width=0.09, at=1.25),
                    lifts=(height / 3, 2 * height / 3), lift_dark=0.14,
                    bands=[(0.0, 0.70 * k), (0.40, 0.88 * k), (0.9, k), (height - 0.8, k), (height - 0.32, 0.80 * k), (height, 0.80 * k)],
                    streak=dict(top=height - 0.25, length=1.6, dark=0.09, scale=1.5, cover=0.3))
    bpy.data.objects["hood"].data.materials[0] = wall()
    if not seen:
        return
    rot, out = math.atan2(d.y, d.x), ami_way_portal.OUT

    def part(tag, material, boxes, depth=out):
        for i, ((t0, t1), (z0, z1)) in enumerate(boxes):
            s, t = (0.05 - depth) / 2 - TILE / 2, (t0 + t1) / 2
            shape = box(s * d.x - t * d.y, s * d.y + t * d.x, (z0 + z1) / 2, 0.05 + depth, t1 - t0, z1 - z0, rot=rot)
            clip_to_tile(mesh_object(f"deck_{tag}_{i}", *shape, material()), 2 * out)

    light = concrete(f"{name}_pilaster", tuple(v * 1.12 for v in rgb), cloud=0.03,
                     bands=[(0.0, 0.72), (0.5, 0.95), (height - 0.6, 1.0), (height - 0.32, 0.84), (height, 0.84)], lifts=(height / 2,), lift_dark=0.14)
    line = concrete(f"{name}_line", tuple(v * 0.62 for v in rgb), cloud=0.0)
    if VARIANT == "b":
        w = bore_half + 0.42
        sides = [(half - 0.62, half), (-half, -half + 0.62)]
        # 隅の柱型と、その内の影の線
        part("pilaster", light, [(u, (0.0, height - 0.30)) for u in sides], out * 0.8)
        part("shade", line, [((half - 0.69, half - 0.62), (0.0, height - 0.30)), ((-half + 0.62, -half + 0.69), (0.0, height - 0.30)),
                             ((-half + 0.62, half - 0.62), (height - 0.37, height - 0.30)),
                             ((w, w + 0.06), (0.0, bore_h + 0.42)), ((-w - 0.06, -w), (0.0, bore_h + 0.42))], out * 0.5)
        # 裾の石
        plinth = concrete(f"{name}_plinth", tuple(v * 1.02 for v in rgb), cloud=0.03, bands=[(0.0, 0.70), (0.45, 0.95)])
        part("plinth", plinth, [((w + 0.06, half - 0.69), (0.0, 0.42)), ((-half + 0.69, -w - 0.06), (0.0, 0.42))], out * 0.9)
    else:
        # 口のまわりを石の環に見せる: 縁の外に短い石を並べる
        block = [concrete(f"{name}_ring{i}", tuple(v * k for v in rgb), cloud=0.0) for i, k in enumerate((1.16, 0.98))]
        w, f, step = bore_half, 0.62, (2 * bore_half) / 8
        rows = 6
        for i in range(8):
            part(f"ring_top{i}", block[i % 2], [((-w + step * i + 0.02, -w + step * (i + 1) - 0.02), (bore_h, bore_h + f))])
        for i in range(rows):
            h0, h1, e = bore_h / rows * i + 0.02, bore_h / rows * (i + 1) - 0.02, f if i % 2 else f - 0.2
            part(f"ring_side{i}", block[i % 2], [((w, w + e), (h0, h1)), ((-w - e, -w), (h0, h1))])
        part("corner", block[0], [((w, w + f), (bore_h + 0.02, bore_h + f)), ((-w - f, -w), (bore_h + 0.02, bore_h + f))])
