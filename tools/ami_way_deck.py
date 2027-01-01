"""高架・橋の床まわり（壁・床の縁・桁・橋脚）と坑口の、部品と材質（Blender の中で使う。#953）。MIT License。

- 線路の高架: 柱型のある壁（くぼんだ面を笠木・柱型・裾が囲む）と、床の下の持ち送り
- 道路の高架: 打ち放しの平らな壁（笠木と型枠の継ぎ目。低いので柱型は付けない）
- 高速の線路（スラブ軌道。#1522）の高架: 白い打ち放しの腰壁に、青緑の防音板と支柱を載せる。床の下は持ち送りでなく、続いた斜めの張り出し
- 高速の線路の橋: 白く塗った主桁（補剛材は少ない）の下に、床の縁まで続く青緑の帯を通す
- 橋: 壁と床の縁と桁を、1 本の鋼の主桁に見せる（線路は青、道路は灰緑）。橋の端の升には、陸の側の辺にコンクリートの親柱を立てる
- 高架の橋脚: 張り出した頭・縦の溝・基礎。橋の柱は縦の溝と打ち継ぎだけ（本体が 1 段の絵を積むので、頭と基礎は付けられない）
- 坑口: ami_way_portal の部品に、隅の柱型・影の線・裾を足す

AMI の部品の外形（壁の位置・幅・高さ、床と桁の厚み、柱の太さ）は変えない。壁は外形の内側をくぼませる。外へ出るのは、橋脚の頭と基礎、
親柱（上へ POST_RISE）、坑口の笠石だけで、どれも自分の升の中に収める。床の上の線路と路面には触らない。
長さは描く単位（1 = 2.64m、タイルの 1 辺 = 10）。縦の 1 は画面で約 16px。
"""
import dataclasses
import math
import os
import re
import sys

import bpy
from mathutils import Vector

from ami_way_concrete import Nodes, concrete
from ami_way_rail import PLAIN
import playercolor

TILE = 10.0
WARM = (1.0, 1.0, 0.90)  # 赤と緑をそろえ、青を少し下げた灰（8 段きざみで割れない。モノレールの桁と同じ）
JOINT = dict(inset=0.22, width=0.11, dark=0.60, dirt=0.0, reach=0.8)  # 桁の継ぎ目（升に 1 つ。橋脚の真上）
STEEL = {False: (0.190, 0.285, 0.390), True: (0.21, 0.31, 0.27)}  # 橋の鋼の色（線路・道路）。会社の色と光る色に入れない（tools/test_special_colors.py）
WHITE = (0.74, 0.735, 0.665)  # 高速の線路の橋の、白い塗装
TEAL = (0.130, 0.330, 0.320)  # 高速の線路の高架の防音板と、橋の主桁の下の帯の青緑
BARRIER = TILE / 6  # 防音板の支柱の間隔
BARRIER_FROM = 0.22  # 防音板の下の端（壁の高さに対する割合）
PILASTER = TILE / 4  # 柱型の間隔
BRACKET = TILE / 2  # 持ち送りの間隔。柱型 1 つおきの真下（全部に付けると、等倍で点の列に見える）
STIFFENER = TILE / 8  # 主桁の補剛材の間隔
POST = 0.42  # 親柱の、橋に沿う長さ
POST_RISE = 0.10  # 親柱が壁より高い分
TUCK = 0.02  # 道路の橋の、坂から始まる端の躯体の横の面を桁より内へ寄せる量
# 橋の端の升の名前 → 陸の側の辺。坂（up*）は低い側、坂から始まる端（start_*）は、名前の反対の側
LAND_EDGE = {"up12": (0, -1), "up9": (1, 0), "up3": (0, 1), "up6": (-1, 0), "start_n": (0, -1), "start_s": (0, 1), "start_e": (-1, 0), "start_w": (1, 0)}
# 自分の材質の名前の頭（own_mask が白く描く）。tunnel_floor_dark は広い坑口の線路の口の中の床（#1007）
OWN = ("pak256_deck_", "pak256_portal_", "deck_sidewalk", "tunnel_floor_dark")


def grey(v):
    return tuple(v * t for t in WARM)


# ---------------------------------------------------------------- 材質
def marked(make, name, marks):
    """make の材質の写しに、marks(N, 座標) が返す倍率を掛けた材質を返す関数。
    座標は dict(along=面に沿う横, z=高さ（坂を当てる前）, side=横の面か, shade=日陰の面（東）か)。"""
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
        k = marks(N, dict(along=along, z=z, side=side, shade=N.math("GREATER_THAN", nor.outputs[0], 0.5)))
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


def tinted(make, name, rgb, z0, z1):
    """make の材質の写しで、横の面の高さ z0〜z1 だけ、色ごとの倍率 rgb を掛けた材質を返す関数"""
    def made():
        found = bpy.data.materials.get(name)
        if found:
            return found
        m = marked(make, name, lambda N, p: N.mul(p["side"], N.mul(N.math("GREATER_THAN", p["z"], z0), N.math("LESS_THAN", p["z"], z1))))()
        # marked が掛けた倍率（ここでは 0 か 1 の範囲の印）を、色ごとの倍率に替える
        tree = m.node_tree
        N = Nodes(tree)
        color = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
        scale = color.links[0].from_node
        source, mask = scale.inputs[0].links[0].from_socket, scale.inputs["Scale"].links[0].from_socket
        k = tree.nodes.new("ShaderNodeCombineXYZ")
        for i, v in enumerate(rgb):
            tree.links.new(N.add(1.0, N.mul(mask, v - 1.0)), k.inputs[i])
        vec = tree.nodes.new("ShaderNodeVectorMath")
        vec.operation = "MULTIPLY"
        tree.links.new(source, vec.inputs[0])
        tree.links.new(k.outputs[0], vec.inputs[1])
        tree.links.new(vec.outputs[0], color)
        tree.nodes.remove(scale)
        return m
    return made


def steel(name, rgb, z0, z1, ribs=None):
    """塗装した鋼の横の面: 升に 1 つの添接板と継ぎ目・上下の縁の明暗。上の面（フランジ）は明るい。
    ribs（補剛材の間隔）があれば、補剛材の頭に明るい線を入れる。日陰の面では補剛材の影が出ず、1 色の板に見えるので、そこは強くする"""
    height = z1 - z0
    base = concrete(name + "_paint", rgb, cloud=0.0, rough=0.7,
                    bands=[(z0, 0.66), (z0 + 0.12 * height, 0.84), (z0 + 0.5 * height, 0.94), (z1 - 0.16 * height, 1.0), (z1 - 0.12 * height, 1.18), (z1, 1.22)])

    def marks(N, p):
        side = p["side"]
        near = every(N, p["along"], TILE, TILE / 2)
        k = N.add(1.0, N.mul(N.mul(side, N.step(near, 0.38, 0.34)), 0.14))
        k = N.mul(k, N.dark(0.50, N.mul(side, N.step(near, 0.08, 0.04))))
        if ribs:
            line = N.step(every(N, p["along"], ribs, ribs / 2), 0.075, 0.045)
            head = N.add(0.35, N.mul(N.step(p["z"], z0 + 0.45 * height, z0 + 0.62 * height), 0.65))
            glow = N.add(0.12, N.mul(p["shade"], 0.75))
            k = N.mul(k, N.add(1.0, N.mul(N.mul(side, N.mul(line, head)), glow)))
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


def slit(make, name, width=0.10, legs=()):
    """柱の横の面の中ほどに、縦の溝を描く（高架の橋脚は升の辺に立つので、辺の真ん中と升の中心の両方）"""
    def marks(N, p):
        c = N.math("ABSOLUTE", p["along"])
        d = N.math("MINIMUM", c, N.math("ABSOLUTE", N.sub(c, TILE / 2)))
        for at in legs:  # 升の中心から外して直に作る柱（運河の橋）の、面の中ほど
            d = N.math("MINIMUM", d, N.math("ABSOLUTE", N.sub(c, at)))
        return N.dark(0.34, N.mul(p["side"], N.step(d, width + 0.02, width - 0.02)))
    return marked(make, name, marks)


# ---------------------------------------------------------------- 床まわり
def spots(path, pitch, at=0.0):
    """経路のうち升の中の、pitch おきの (点, 向き)。升の辺からは半分ずらし、さらに at だけずらす"""
    out = []
    for a, b in zip(path, path[1:]):
        a, b = Vector((a.x, a.y)), Vector((b.x, b.y))
        d = b - a
        if d.length < 1e-6:
            continue
        t = d.normalized()
        axis = 0 if abs(t.x) >= abs(t.y) else 1
        for i in range(round(TILE / pitch)):
            f = (-TILE / 2 + pitch * (i + 0.5) + at - a[axis]) / d[axis]
            if 0 <= f < 1:
                out.append((a + d * f, t))
    return out


class Look:
    """床まわりの形と材質。sizes は壁の (内側の位置, 幅, 高さ)・床の板の厚み・桁の厚み。road は道路か、bridge は橋か、
    slab は高速の線路（スラブ軌道。#1522）か"""

    def __init__(self, sizes, road, bridge, slab=False):
        self.road, self.bridge, self.slab = road, bridge, slab
        self.wu, self.ww, self.wh, self.base_h, self.body_d = sizes
        self.tag = f"pak256_deck_{'road' if road else 'rail'}{'_slab' if slab else ''}{'_bridge' if bridge else ''}"
        self.panelled = not road and not bridge and not slab  # 柱型のある壁
        self.barrier = slab and not bridge  # 防音板の壁
        self.paint = WHITE if slab else STEEL[road]
        self.trim = TEAL if slab else self.paint  # 橋の床の縁
        self.rib = PILASTER if slab else STIFFENER
        self.coping = 0.09 if bridge else 0.12 if road else 0.15
        self.foot = 0.08 if bridge else 0.13
        if slab:
            self.coping, self.foot = (0.09, 0.17) if bridge else (0.10, self.foot)

    def wall_shape(self, s, sweep, box, merge):
        """壁の形（s は −1 が左、1 が右）。断面の外形は AMI の壁と同じで、間の面だけをくぼませる"""
        wu, ww, h, c, foot = self.wu, self.ww, self.wh, self.coping, self.foot

        def outline(rows, w0, w1):
            """rows: 下から順の (高さ, 外の引っ込み, 内の引っ込み)"""
            return ([(s * (w1 - a), z) for z, a, _ in rows] + [(s * (w0 + b), z) for z, _, b in reversed(rows)])[::s]

        def shape(path, k):
            w0, w1 = wu * k, (wu + ww) * k
            if self.road and not self.bridge:
                d = 0.03
                return sweep(path, outline([(0.0, d, 0.015), (h - c, d, 0.015), (h - c, 0, 0), (h, 0, 0)], w0, w1))
            if self.barrier:
                m, d, e = BARRIER_FROM * h, 0.05, 0.03
                geo = [sweep(path, outline([(0.0, 0, 0), (m, 0, 0), (m, d, e), (h - c, d, e), (h - c, 0, 0), (h, 0, 0)], w0, w1))]
                for q, t in spots(path, BARRIER):  # 支柱（外と内の面）
                    n, rot = Vector((t.y, -t.x)) * s, math.atan2(t.y, t.x)
                    for u, deep in ((w1 - d / 2, d - 0.008), (w0 + e / 2, e - 0.008)):
                        at = q + n * u
                        geo.append(box(at.x, at.y, (m + h - c) / 2, 0.10, deep, h - c - m - 0.006, rot=rot))
                return merge(geo)
            d, e = 0.055, 0.03 if self.bridge else 0.02
            geo = [sweep(path, outline([(0.0, 0, 0), (foot, 0, 0), (foot, d, e), (h - c, d, e), (h - c, 0, 0), (h, 0, 0)], w0, w1))]
            # 柱型・補剛材: くぼみの中に収め、外の面を越えない。升の辺に掛けない
            deep, bottom, top = d - 0.003, foot + 0.003, h - c - 0.003
            width, pitch = (0.09, self.rib) if self.bridge else (0.34, PILASTER)
            for q, t in spots(path, pitch):
                n, rot = Vector((t.y, -t.x)) * s, math.atan2(t.y, t.x)
                at = q + n * (w1 - deep / 2)
                geo.append(box(at.x, at.y, (bottom + top) / 2, width, deep - 0.004, top - bottom, rot=rot))
                if self.bridge:  # 内の面の補剛材（奥の壁で見える）
                    at = q + n * (w0 + 0.014)
                    geo.append(box(at.x, at.y, (bottom + top) / 2, width, 0.024, top - bottom, rot=rot))
            return merge(geo)
        return shape

    def wall(self):
        h, c, f, n = self.wh, self.coping, self.foot, self.tag + "_wall"
        if self.bridge:
            made = steel(n + ("_s" if self.slab else ""), self.paint, 0.0, h, ribs=self.rib)
            # 下の帯は、桁の下の方の陰（steel の bands）の分だけ明るくして、床の縁の青緑とそろえる
            return tinted(made, n, tuple(1.2 * t / p for t, p in zip(self.trim, self.paint)), -1.0, f + 0.002) if self.slab else made
        if self.barrier:
            m = BARRIER_FROM * h
            plain = concrete(n + "_c", grey(0.78), cloud=0.0, joint=JOINT, panel=dict(length=TILE / 4, tone=0.0, line=0.14, width=0.09),
                             bands=[(0.0, 0.84), (0.10, 0.96), (m - 0.03, 1.0), (m - 0.005, 1.08), (m, 0.78), (m + 0.05, 0.96), (h - c - 0.05, 1.0), (h - c - 0.005, 0.78), (h - c, 1.06), (h, 1.10)])
            # 支柱の所は明るい線にする（日陰の面では、支柱の影が出ない）
            posts = marked(plain, n + "_p", lambda N, p: N.add(1.0, N.mul(N.mul(p["side"], N.math("GREATER_THAN", p["z"], m)), N.mul(
                N.step(every(N, p["along"], BARRIER, BARRIER / 2), 0.075, 0.045), 0.55))))
            return capped(tinted(posts, n + "_t", tuple(t / g for t, g in zip(TEAL, grey(0.78))), m, h - c), n)
        if self.road:
            return capped(concrete(n + "_c", grey(0.60), cloud=0.0, joint=JOINT, panel=dict(length=TILE / 4, tone=0.0, line=0.16, width=0.09),
                                   bands=[(0.0, 0.80), (0.10, 0.90), (h - c - 0.09, 0.96), (h - c - 0.03, 0.70), (h - c, 0.70), (h - c + 0.005, 1.10), (h, 1.14)]), n)
        return capped(concrete(n + "_c", grey(0.66), cloud=0.0, joint=JOINT,
                               bands=[(0.0, 0.90), (f - 0.005, 1.04), (f, 0.74), (f + 0.06, 0.80), (h - c - 0.10, 0.78), (h - c - 0.02, 0.62), (h - c, 0.62),
                                      (h - c + 0.005, 1.12), (h, 1.16)]), n, post=(PILASTER, 0.34))

    def edge(self):
        """床の板の横の面（床の縁）。上の縁（壁との境）に影の線、下の縁に水切りの暗い線"""
        b, n = self.base_h, self.tag + "_edge"
        if self.bridge:
            return steel(n, self.trim, -b, 0.0)
        return concrete(n, grey(0.58 if self.road else 0.80 if self.slab else 0.72), cloud=0.0, joint=JOINT,
                        bands=[(-b, 0.62), (-b + 0.035, 0.66), (-b + 0.045, 0.96), (-0.07, 1.0), (-0.05, 0.62), (0.0, 0.58)])

    def body(self):
        """床の下の桁の横の面。床の張り出しの影の中"""
        z1, z0 = -self.base_h, -self.base_h - self.body_d
        n, d = self.tag + "_body", self.body_d
        if self.bridge:
            return steel(n, tuple(v * 0.92 for v in self.paint), z0, z1)
        return concrete(n, grey(0.52), cloud=0.0, joint=JOINT, panel=dict(length=TILE / 4, tone=0.0, line=0.22, width=0.09),
                        bands=[(z0, 0.80), (z0 + 0.06, 0.96), (z1 - 0.55 * d, 0.92), (z1 - 0.15 * d, 0.62), (z1, 0.50)])

    def floor(self):
        """床の板の上の面（線路の道床の外）。目地だけ。高速の線路は、路盤とひと続きのコンクリートに見えるように、路盤に近い暗さにする"""
        if self.slab:
            return concrete(self.tag + "_floor", tuple(0.30 * t for t in PLAIN), cloud=0.06, cloud_scale=0.8, joint=dict(JOINT, dark=0.42))
        return concrete(self.tag + "_floor", grey(0.53), cloud=0.0, joint=dict(JOINT, dark=0.42), top_grid=(2.5, 0.08, 0.10))

    def gutter(self):
        """壁の足元の、排水の溝と影"""
        return concrete(self.tag + "_gutter", grey(0.27), cloud=0.0)

    def lip(self):
        """壁の外の足元の細い線（床の板の上の面が 1px のぞくのを、影の線にする）"""
        return concrete(self.tag + "_lip", tuple(v * 0.45 for v in self.trim) if self.bridge else grey(0.28), cloud=0.0)

    def bracket(self):
        return concrete(self.tag + "_bracket", grey(0.50), cloud=0.0)  # 床の影の中。明るいと、等倍で点に見える

    def post(self):
        """橋の端の親柱"""
        h = self.wh + POST_RISE
        return capped(concrete(self.tag + "_post_c", grey(0.62), cloud=0.0,
                               bands=[(0.0, 0.80), (0.12, 0.96), (h - 0.17, 0.96), (h - 0.12, 0.70), (h - 0.115, 1.08), (h, 1.12)]), self.tag + "_post")

    def pier(self, top, legs=()):
        """高架の橋脚。下端は地面（0）、top は桁の下の面の高さ。legs は slit の引数"""
        n = self.tag + "_pier"
        return slit(concrete(n + "_c", grey(0.44), cloud=0.012, lifts=(top / 3, 2 * top / 3), lift_dark=0.20,
                             bands=[(0.0, 0.62), (0.30, 0.78), (1.1, 0.97), (top - 1.0, 1.02), (top - 0.35, 0.90), (top, 0.70)],
                             streak=dict(top=top - 0.2, length=2.0, dark=0.11, scale=1.5, cover=0.28)), n, legs=legs)

    def cap_top(self):
        """道路の斜めの梁の上の面。床の側面が薄いので手前の縁が 1px のぞく。桁の影の中なので、梁の端の面と同じ明るさに見える暗さにする（#1000）"""
        return concrete(self.tag + "_cap_top", grey(0.075), cloud=0.0)

    def bridge_pier(self):
        """橋の柱。本体が 1 段（H）の絵を積むので、高さで変わる模様は、段ごとの打ち継ぎだけ"""
        return slit(concrete(self.tag + "_column_c", grey(0.46), cloud=0.0, lifts=(0.05,), lift_dark=0.26), self.tag + "_column")

    def abutment(self):
        """橋の端の坂の躯体"""
        return concrete(self.tag + "_abutment", grey(0.50), cloud=0.0, joint=JOINT, panel=dict(length=TILE / 4, tone=0.03, line=0.20, width=0.09))

    def seat(self):
        return concrete(self.tag + "_seat", grey(0.58), cloud=0.0)


def install(R, profile, road, bridge, sidewalk=None, slab=False):
    """差し替え: 高架・橋の壁の形と材質、床の縁・桁・床の上の面の材質を替え、持ち送り・壁の足元の線・親柱を足す。
    sidewalk は道路の床の歩道の材質 (夏, 雪)。道路では deck_curb の後に呼ぶ。slab は高速の線路か。返す関数は、描いた後に呼んで、差し替えが当たったことを確かめる。"""
    from sheetlib import core, road_parts, wall_parts
    scope = (R.road_sheet if road else R.track_sheet).__globals__
    wall = (road_parts.EXPWY_WALL_U, road_parts.EXPWY_WALL_W, road_parts.EXPWY_WALL_H) if road else (wall_parts.WALL_U, wall_parts.WALL_W, wall_parts.WALL_H)
    look = Look((*wall, wall_parts.BASE_H, profile.get("body_d", wall_parts.ELEV_BODY_D)), road, bridge, slab)
    inset = profile.get("body_inset", wall_parts.ELEV_BODY_INSET)
    assemble, layers = scope["assemble"], scope["render_layers"]
    drop = scope["ROAD_BASE_DROP"] if road else 0.0
    last, hits = {}, set()
    # 線路の行き止まりの壁は、レールの終わりより先の、升の辺まで延びる（AMI の render の _EDGE_WALLS と同じ）
    to_edge = (lambda shape: shape) if road else R.to_edge_shape

    def with_walls(parts, paths, *args, **kw):
        swapped = []
        for p in parts:
            if p.name in ("wallL", "wallR"):
                last["call"] = (p, paths, args, kw)
                p = dataclasses.replace(p, material=look.wall(),
                                        shape=to_edge(look.wall_shape(-1 if p.name == "wallL" else 1, core.sweep, core.box, core.merge)))
                hits.add("wall")
            elif p.name.startswith("endw"):  # 行き止まりの端の壁（線路は endw_edge）
                p = dataclasses.replace(p, material=look.wall())
            swapped.append(p)
        return assemble(swapped, paths, *args, **kw)

    def bracket(path, k):
        geo = []
        u1, u0 = (look.wu + look.ww - 0.04) * k, (look.wu + look.ww - inset - 0.02) * k
        top = -look.base_h - drop - 0.004
        for q, t in spots(path, BRACKET, -PILASTER / 2):
            for s in (-1, 1):
                n = Vector((t.y, -t.x)) * s
                ring = [(u0, top), (u1, top), (u1, top - 0.10), (u0, top - 0.8 * look.body_d)]
                verts = [Vector((*(q + n * u + t * e), z)) for e in (-0.17, 0.17) for u, z in ring]
                geo.append((verts, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]))
        return core.merge(geo) if geo else None

    def haunch(path, k):
        """床の張り出しの下の、続いた斜めの面（持ち送りの代わり）"""
        u1, u0 = (look.wu + look.ww - 0.04) * k, (look.wu + look.ww - inset - 0.02) * k
        top = -look.base_h - drop - 0.004
        ring = [(u0, top - 0.8 * look.body_d), (u1, top - 0.05), (u1, top), (u0, top)]
        return core.merge([core.sweep(path, [(s * u, z) for u, z in ring][::s]) for s in (-1, 1)])

    def strip(u0, u1, z0, z1):
        """壁に沿う細い帯（左右）。u0・u1 は経路からの距離"""
        return lambda path, k: core.merge([core.sweep(path, [(s * u0(k), z0), (s * u1(k), z0), (s * u1(k), z1), (s * u0(k), z1)][::s]) for s in (-1, 1)])

    def post(s, edge, move):
        """親柱。move は基準面の動き（AMI が部品を手前へずらす量）で、ずらした後に、升の辺の内側で止まるように置く"""
        def shape(path, k):
            t = Vector(edge)
            along = (path[-1] - path[0]).normalized()
            n = Vector((along.y, -along.x)) * s  # 壁と同じ側
            w = look.ww + 0.07  # 内へは広げない（車両の通る空間）。外は床の縁より少しだけ出す
            at = t * (TILE / 2 - POST / 2 - 0.01 - (t.dot(Vector((move.x, move.y))) if move else 0.0)) + n * (look.wu + w / 2)
            size = (w, POST) if edge[0] == 0 else (POST, w)
            return core.box(at.x, at.y, (look.wh + POST_RISE) / 2, *size, look.wh + POST_RISE)
        return shape

    def plate(s, end, move):
        """升の辺の、主桁の端板（end は経路の始点の側が −1、終点の側が 1）。無いと、2 段の坂との境で、くぼんだ断面の脇から奥の床（雪で白い）がのぞく。
        壁の形に混ぜると、断面と交わって切り抜きの結果が空になるので、別に切り抜いてから weld で足す"""
        def shape(path, k):
            t = (path[-1] - path[0]).to_2d().normalized()
            n = Vector((t.y, -t.x)) * s
            at = t * (end * (TILE / 2 + 0.2) - (t.dot(Vector((move.x, move.y))) if move else 0.0)) + n * (look.wu + look.ww / 2)
            return core.box(at.x, at.y, look.wh / 2, 0.54, look.ww - 0.006, look.wh - 0.006, rot=math.atan2(t.y, t.x))
        return shape

    def weld(ob, other):
        """other の形と材質を ob に足して、other を消す。1 つの部品にすると、手前の絵か奥の絵かが、壁と同じに決まる"""
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        count = len(bm.faces)
        bm.from_mesh(other.data)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[count:]:
            f.material_index = len(ob.data.materials)
        ob.data.materials.append(other.data.materials[0])
        bm.to_mesh(ob.data)
        bm.free()
        bpy.data.objects.remove(other, do_unlink=True)

    def footing(ob, edge, length, look_of):
        """橋の端の親柱の下の、床の縁・桁・足元の線を、コンクリートにする（鋼の色が柱の脇に 2〜3px のぞかないように）。
        length は陸の側の辺から塗る長さ。look_of はその材質（坂は下の壁と同じ躯体の色、平らな端は親柱の色）"""
        import bmesh
        n, at = Vector((edge[0], edge[1], 0.0)), TILE / 2 - length - 0.01
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=n * at, plane_no=n)
        for f in bm.faces:
            if f.normal.z < 0.5 and f.calc_center_median().dot(n) > at:
                f.material_index = len(ob.data.materials)
        ob.data.materials.append(look_of())
        bm.to_mesh(ob.data)
        bm.free()
        hits.add("footing")

    def tuck(ob, edge, half):
        """ob の、道の中心から half の位置の横の面と、橋の側の辺の端の面を TUCK だけ内へ寄せる（edge は陸の側の辺の向き）"""
        side, along = (0, 1) if edge[0] == 0 else (1, 0)
        moved = [0, 0]
        for v in ob.data.vertices:
            if abs(v.co[side]) > half - TUCK:
                v.co[side] -= math.copysign(TUCK, v.co[side])
                moved[0] += 1
            if v.co[along] * edge[along] < -(TILE / 2 - TUCK):
                v.co[along] += TUCK * edge[along]
                moved[1] += 1
        if all(moved):
            hits.add("tuck")

    def extras(name, obs):
        """壁と同じ組み立て方で作る、足す部品。分岐では、壁と同じく、ほかの線路の通り道に入る所が削られる（corridor）"""
        part, paths, args, kw = last["call"]
        kw = {k: v for k, v in kw.items() if k not in ("tile", "paved")}
        flat = lambda tag, shape, material: dataclasses.replace(part, name=tag, tall=False, shape=to_edge(shape), material=material)
        inner = 0.09 if road else 0.13
        lip = (0.010, 0.035) if bridge else (0.003, 0.005)  # 外への出と高さ。橋は 2 段の坂で床の雪の縁がのぞくので、少し大きくする
        made = [flat("lip", strip(lambda k: (look.wu + look.ww) * k - 0.097, lambda k: (look.wu + look.ww) * k + lip[0], -0.02, lip[1]), look.lip())]
        if look.panelled:
            made.append(flat("bracket", bracket, look.bracket()))
        if look.barrier:
            made.append(flat("haunch", haunch, look.bracket()))
        if not last["snow"]:
            z = 0.0 if road else 0.004
            made.append(flat("gutter", strip(lambda k: look.wu * k - inner, lambda k: look.wu * k + 0.02, z - 0.02, z), look.gutter()))
        out = []
        for p in made:
            out += assemble([p], paths, *args, **kw)
        edge = LAND_EDGE.get(name.replace("up2_", "up").replace("start2_", "start_"))
        move = core.datum_move(args[0]["bed"], args[1] if len(args) > 1 else None)
        for s, side in ((-1, "wallL"), (1, "wallR")) if bridge else ():
            beside = next(w for w in obs if w.get("pname") == side)
            for end in (-1, 1):
                t = (paths[0][-1] - paths[0][0]).to_2d().normalized() * end
                if edge and t.dot(Vector(edge)) > 0.5:
                    continue  # 陸の側は親柱が立つ
                for ob in assemble([dataclasses.replace(part, name="plate", corridor=None, shape=plate(s, end, move), material=look.wall())], paths, *args, **kw):
                    weld(beside, ob)
                    hits.add("plate")
        if bridge and road and edge:
            # 坂から始まる端の躯体の横と橋の側の端の面は、桁の面と同じ位置にあり、まだらに混ざる（pak256 #1589）。少し内へ寄せて桁を通す。
            # 線路の橋は混ざりが 3 倍でも見えないので、そのまま
            for ob in [o for o in obs if o.name.startswith("startbody")]:
                tuck(ob, edge, look.wu + look.ww)
        if bridge and edge:
            for ob in obs + out:
                if ob.name.startswith(("base", "elev_body", "lip")):
                    footing(ob, edge, *((TILE, look.abutment()) if name.startswith("up") else (POST, look.post())))
            for s, side in ((-1, "wallL"), (1, "wallR")):
                made = assemble([dataclasses.replace(part, name="post", corridor=None, shape=post(s, edge, move), material=look.post())], paths, *args, **kw)
                for ob in made:
                    beside = next(w for w in obs if w.get("pname") == side)
                    for v in beside.data.vertices:  # 壁は隣の升とつなぐため辺の少し外まである。陸の側では、親柱の中で止める
                        over = v.co.x * edge[0] + v.co.y * edge[1] - (TILE / 2 - POST / 2)
                        if over > 0:
                            v.co -= Vector((edge[0], edge[1], 0.0)) * over
                    weld(beside, ob)
                    hits.add("post")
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
        cell = name.removeprefix(profile["sheet"]).removeprefix("_snow").lstrip("_")
        if bridge and cell.startswith("up"):  # 平地から上がる坂は下が全部躯体。鋼の桁を出すと躯体の上に帯がにじみ、道路は下の端で地面より下へもはみ出す（#1416）
            for ob in [ob for ob in obs if ob.name.startswith("elev_body")]:
                obs.remove(ob)
                bpy.data.objects.remove(ob, do_unlink=True)
            for ob in [ob for ob in obs if road and ob.name.startswith("rampbody")]:  # 桁を外すと、道路は高い側の端の列で躯体と床の間が 1 画素透ける（#1416）
                for i in {i for f in ob.data.polygons if f.normal.z > 0.5 for i in f.vertices if ob.data.vertices[i].co.z > 1.0}:
                    ob.data.vertices[i].co.z += 0.03
                ob.data.update()
        for ob in obs:
            if ob.name.startswith("elev_body"):
                paint(ob, look.body()(), look.body()())
                hits.add("body")
            elif ob.name.startswith("base"):
                top = core.make_material(sidewalk[snow]) if road else ob.data.materials[0] if snow else look.floor()()
                paint(ob, look.edge()(), top)
                hits.add("base")
            elif ob.name.startswith(("rampbody", "startbody")):  # 橋の端の、床の下を地面まで埋める躯体
                ob.data.materials[0] = look.abutment()()
        obs += extras(cell, obs)
        return layers(name, obs, *args, **kw)

    scope["assemble"], scope["render_layers"] = with_walls, finished
    if bridge:
        profile["mat_skin"] = dict(profile.get("mat_skin") or {}, pier=look.bridge_pier())

    def check():
        if hits != {"wall", "body", "base"} | ({"post", "footing", "plate"} if bridge else set()) | ({"tuck"} if bridge and road else set()):
            raise SystemExit(f"[ami_way] 床まわりの差し替えが当たらない（AMI の床の描き方が変わった）: {sorted(hits)}")
    return check


def install_piers(R, road, kwargs):
    """差し替え: 高架の橋脚の材質を替え、頭と基礎を足す。kwargs は pier_sheet に渡す引数（mat_skin を書き換える）。
    返す関数は、描いた後に呼んで、差し替えが当たったことを確かめる。"""
    from sheetlib import core, wall_parts
    scope = R.pier_sheet.__globals__["_pier_sheet"].__globals__
    look = Look((0, 0, 1.0, wall_parts.BASE_H, wall_parts.ELEV_BODY_D), road, False)
    under = wall_parts.ELEV_STEPS * core.H - wall_parts.BASE_H - wall_parts.ELEV_BODY_D - kwargs.get("top_drop", 0.0)
    kwargs["mat_skin"] = dict(kwargs["mat_skin"] or {}, pier=look.pier(under))
    place = scope["_pier_place"]
    half, hits, shaded = TILE / 2, set(), set()

    def placed(ob, datums, name, slope):
        if road and ob.name.startswith("pier_cap") and name.startswith(("diag_", "close")):
            high = max(v.co.z for v in ob.data.vertices)
            ob.data.materials.append(look.cap_top()())
            for f in ob.data.polygons:
                if all(ob.data.vertices[i].co.z > high - 1e-4 for i in f.vertices):
                    f.material_index = len(ob.data.materials) - 1
                    shaded.add(name)
        if ob.name.startswith("pier") and not ob.name.startswith("pier_cap"):
            straight = name in ("ns", "ew") or name.startswith("up")
            hits.add(straight)
            blocks = [(0.10, 0.0, 0.20)]  # (広げる幅, 下, 上): 基礎
            if straight:  # 曲がり・分岐・斜めの柱の頭には、AMI の梁が付く
                blocks += [(0.07, under - 0.42, under - 0.22), (0.16, under - 0.22, under + 0.01)]
            turned = name.startswith(("diag_", "close"))
            # 斜めの柱は 45 度回っているので、面の外へ押し出す
            xs, ys = [v.co.x for v in ob.data.vertices], [v.co.y for v in ob.data.vertices]
            for grow, z0, z1 in blocks:
                if turned:
                    c = Vector((sum(xs) / len(xs), sum(ys) / len(ys)))
                    verts = [v.co.copy() for v in ob.data.vertices]
                    low, high = min(v.z for v in verts), max(v.z for v in verts)
                    for v in verts:
                        out = Vector((v.x, v.y)) - c
                        a, b = Vector((1, 1)).normalized(), Vector((1, -1)).normalized()
                        out += a * math.copysign(grow, out.dot(a)) + b * math.copysign(grow, out.dot(b))
                        v.x, v.y, v.z = c.x + out.x, c.y + out.y, z0 if v.z < (low + high) / 2 else z1
                    geo = (verts, [tuple(f.vertices) for f in ob.data.polygons])
                else:
                    # 升の辺の側へは広げない（隣の升の柱と合わせて 1 本になる）
                    x0, x1 = max(min(xs) - grow, -half), min(max(xs) + grow, half)
                    y0, y1 = max(min(ys) - grow, -half), min(max(ys) + grow, half)
                    geo = core.box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0)
                place(core.mesh_object("seat", *geo, look.seat()()), datums, name, slope)
            if straight:  # 柱の頭が桁の横にのぞかないように、桁の下の面で止める
                for v in ob.data.vertices:
                    v.co.z = min(v.co.z, under - 0.01)
        place(ob, datums, name, slope)

    scope["_pier_place"] = placed

    def check():
        if hits != {True, False}:
            raise SystemExit(f"[ami_way] 橋脚の頭と基礎の差し替えが当たらない（AMI の橋脚の描き方が変わった）: {hits}")
        if road and not shaded:
            raise SystemExit("[ami_way] 道路の斜めの梁の上の面を影の色にする差し替えが当たらない（AMI の梁の描き方が変わった）")
    return check


# ---------------------------------------------------------------- 坑口
def portal(name, d, seen, snow, bore_half, bore_h, height, rgb, half=5.0, opened=(), copies=None, stone=False):
    """坑口の部品: ami_way_portal.dress の笠石・口の縁・水抜きに、隅の柱型・影の線・裾を足し、躯体の面を部品より暗くする。
    引数は dress と同じ。穴が広くて（道路）口の脇に余地が無いときは、脇の全体を柱型にする。
    stone: 両端の壁と側面を切石積みにする（線路。#1027）。上の面の土と、コンクリートの壁の水の跡は、どの道にも付く。"""
    import ami_way_portal
    import ami_way_portal_look
    from sheetlib.core import box, clip_to_tile, mesh_object

    frame, corner, rise, deep = 0.42, 0.62, 0.16, 0.42
    narrow = half - bore_half < frame + corner + 0.3
    if narrow:
        frame = 0.16
    w = bore_half + frame
    ami_way_portal.dress(name, d, seen, snow, bore_half, bore_h, height, rgb, half=half, coping=(0.30, rise, deep), frame=frame,
                         weeps=() if narrow else ((w + half - corner) / 2,), weep_z=0.7,
                         opened=opened, copies=copies)
    k = 0.84
    wall = concrete(f"{name}_body", rgb, cloud=0.0, top_grid=(2.5, 0.14, 0.15), panel=dict(length=2.5, tone=0.0, line=0.14, width=0.09, at=1.25),
                    lifts=(height / 3, 2 * height / 3), lift_dark=0.14,
                    bands=[(0.0, 0.70 * k), (0.40, 0.88 * k), (0.9, k), (height - 0.8, k), (height - 0.32, 0.80 * k), (height, 0.80 * k)],
                    streak=dict(top=height - 0.25, length=1.6, dark=0.09, scale=1.5, cover=0.3))
    # 広い坑口（opened）の、隣の躯体も同じ材質にする（境の画素に、隣の AMI の色がまじらないように。#1007）
    hoods = [bpy.data.objects["hood"], *[o for o in copies or () if o.name.startswith("roof")]]
    for ob in hoods:
        ob.data.materials[0] = wall()
    ami_way_portal_look.blend(name, d, snow, height, rgb, half, deep, rise, opened, copies, hoods, stone_from=w + 0.03 if stone else None)
    if not seen:
        return
    rot, out, eaves = math.atan2(d.y, d.x), ami_way_portal.OUT, height - 0.30

    def part(tag, material, boxes, depth):
        for i, ((t0, t1), (z0, z1)) in enumerate(boxes):
            s, t = (0.05 - depth) / 2 - TILE / 2, (t0 + t1) / 2
            shape = box(s * d.x - t * d.y, s * d.y + t * d.x, (z0 + z1) / 2, 0.05 + depth, t1 - t0, z1 - z0, rot=rot)
            clip_to_tile(mesh_object(f"deck_{tag}_{i}", *shape, material()), 2 * out)

    def both(t0, t1, z):
        """左右の柱まわりの部品。隣に坑口のある側には付けない"""
        return [(r, z) for u, r in ((1, (t0, t1)), (-1, (-t1, -t0))) if u not in opened]

    light = concrete(f"{name}_pilaster", tuple(v * 1.12 for v in rgb), cloud=0.0,
                     bands=[(0.0, 0.72), (0.5, 0.95), (height - 0.6, 1.0), (height - 0.32, 0.84), (height, 0.84)], lifts=(height / 2,), lift_dark=0.14)
    if stone:
        light = ami_way_portal_look.quoin(f"{name}_quoin", height)
    line = concrete(f"{name}_line", tuple(v * 0.62 for v in rgb), cloud=0.0)
    inner = w if narrow else half - corner
    part("pilaster", light, both(inner, half, (0.0, eaves)), out * 0.8)
    # 影の線は、隣のある側では隣の升まで続ける（升の中へは clip_to_tile が切る。外の続きは隣の物として置く）
    part("shade", line, [((-half if -1 in opened else -inner, half if 1 in opened else inner), (eaves - 0.07, eaves))], out * 0.5)
    for u in opened:
        depth = out * 0.5
        s, t = (0.05 - depth) / 2 - TILE / 2, u * (half + TILE / 2)
        shape = box(s * d.x - t * d.y, s * d.y + t * d.x, eaves - 0.035, 0.05 + depth, TILE, 0.07, rot=rot)
        copies.append(mesh_object("portal_beside", *shape, line()))
    if narrow:
        return
    part("jamb", line, both(inner - 0.07, inner, (0.0, eaves)) + both(w, w + 0.06, (0.0, bore_h + frame)), out * 0.5)
    plinth = concrete(f"{name}_plinth", tuple(v * 1.02 for v in rgb), cloud=0.0, bands=[(0.0, 0.70), (0.45, 0.95)])
    if stone:
        plinth = ami_way_portal_look.dressed(f"{name}_plinth", ami_way_portal_look.ASHLAR, 0.625, [(0.0, 0.68), (0.45, 0.92)])
    part("plinth", plinth, both(w + 0.06, inner - 0.07, (0.0, 0.42)), out * 0.9)


# ---------------------------------------------------------------- 部品のマスク
def own_mask(R, name, prefix=OWN, suffix="_deck", also=()):
    """描いた後の灰色の段そろえ（ami_way.level_sheet）を、自分の部品だけに掛けるためのマスク <name>_deck.png を描く。
    prefix（自分の部品の材質の名前の頭）と suffix を替えると、ほかの部品のマスクも描ける（架線の柱の会社の色。#1708）。
    床の線路・路面と、そのほかの AMI の部品の色は変えない。ほかの差し替えが render_cell を包む前に呼ぶ（包んだ中のいちばん内側で材質を替えるため）。
    also は足して描くマスクの (部品の並び, suffix) の並び（桁の側面の会社の色。#1709・#1748）。部品は (材質の名前の正規表現, 横の面の色の名前,
    上の面の色の名前)（色は playercolor.DECK_PARTS。None は黒）。部品ごとに色を変えるので、1 枚の描画で部品を分けられる。suffix を None にすると、
    prefix の白いマスクは描かない。
    返すのは、描く関数 draw を受け取り、いつもの絵とマスクを続けて描く関数。マスクは同じ手順で、自分の部品を白、ほかを黒の光らない絵にする。"""
    scopes = (vars(sys.modules[R.track_sheet.__module__.rsplit(".", 1)[0] + ".cells"]), R.track_sheet.__globals__)
    original = scopes[0]["render_cell"]
    masks = [(None, suffix)] if suffix else []
    masks += [([(re.compile(pattern), *faces) for pattern, *faces in parts], s) for parts, s in also]
    mode = {"mask": None, "own": [0] * len(masks)}

    def flat(side, top, cull):
        """横の面が side、上と下の面が top の色（playercolor.DECK_PARTS の名前・"white"・None = 黒）で光る材質"""
        key = f"mask_{side}_{top}_{cull}"
        m = bpy.data.materials.get(key)
        if not m:
            m = bpy.data.materials.new(key)
            m.use_nodes, m.use_backface_culling = True, cull
            tree = m.node_tree
            tree.nodes.clear()

            def glow(part):
                emit = tree.nodes.new("ShaderNodeEmission")
                color = {None: (0, 0, 0), "white": (255, 255, 255), **playercolor.DECK_PARTS}[part]
                emit.inputs["Color"].default_value = (*(v / 255 for v in color), 1)
                return emit.outputs[0]

            shader = glow(side)
            if top != side:
                normal = tree.nodes.new("ShaderNodeSeparateXYZ")
                tree.links.new(tree.nodes.new("ShaderNodeNewGeometry").outputs["True Normal"], normal.inputs[0])
                flatness = tree.nodes.new("ShaderNodeMath")
                flatness.operation = "ABSOLUTE"
                tree.links.new(normal.outputs["Z"], flatness.inputs[0])
                lying = tree.nodes.new("ShaderNodeMath")
                lying.operation = "GREATER_THAN"
                lying.inputs[1].default_value = 0.5
                tree.links.new(flatness.outputs[0], lying.inputs[0])
                mix = tree.nodes.new("ShaderNodeMixShader")
                tree.links.new(lying.outputs[0], mix.inputs[0])
                tree.links.new(shader, mix.inputs[1])
                tree.links.new(glow(top), mix.inputs[2])
                shader = mix.outputs[0]
            tree.links.new(shader, tree.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
        return m

    def render_cell(cell, *args, **kw):
        if mode["mask"] is None:
            return original(cell, *args, **kw)
        saved = [(ob, slot, slot.material) for ob in bpy.context.scene.objects if ob.type == "MESH" for slot in ob.material_slots
                 if slot.material and slot.material.name != "tunnel_holdout"]
        for ob, slot, m in saved:
            # 坑口の中の躯体の壁は、躯体の材質を暗くした写し（ami_way_blender.tunnel_inside）
            parts = masks[mode["mask"]][0]
            if parts is None:
                own = m.name.startswith(prefix) or (ob.name == "hood" and m.name.startswith("tunnel_inside"))
                faces = ("white", "white") if own else (None, None)
            else:
                faces = next((f for pattern, *f in parts if pattern.match(m.name)), (None, None))
            mode["own"][mode["mask"]] += faces != (None, None)
            slot.material = flat(*faces, m.use_backface_culling)
        try:
            return original(cell, *args, **kw)
        finally:
            for _, slot, m in saved:
                slot.material = m

    for scope in scopes:
        if scope.get("render_cell") is not original:
            raise SystemExit("[ami_way] 部品のマスクを描く差し替えが当たらない（AMI の render_cell の置き場が変わった）")
        scope["render_cell"] = render_cell

    def both(draw):
        sheet = R.sheet_path(name + ".png")
        draw()
        os.replace(sheet, sheet + ".keep")
        # 広い坑口（#1007）の、絵の色を見て直す後処理（床の奥を暗くする・隣の地面の画素を抜く）は、白黒のマスクには掛けない
        scope = R.tunnel_sheet.__globals__
        kept = {n: scope[n] for n in ("_shade_mouth", "_drop_neighbour_ground")}
        scope.update({n: lambda *args: None for n in kept})
        try:
            for index, (_, extra) in enumerate(masks):
                mode["mask"] = index
                draw()
                os.replace(sheet, R.sheet_path(name + extra + ".png"))
        finally:
            scope.update(kept)
        mode["mask"] = None
        os.replace(sheet + ".keep", sheet)
        if not all(mode["own"]):
            raise SystemExit("[ami_way] 部品のマスクに、自分の部品が 1 つも無い")

    return both
