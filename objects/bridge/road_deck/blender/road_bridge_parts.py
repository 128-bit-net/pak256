"""床板の道路橋（#1695）のモデル。MIT License。

tools/blender/run.py が読む。流すのは render_road_bridges.py。変種は `<形>_<部分>_<向き>_<層>_<季節>`（形の後ろは石のアーチと同じ）。
座標・層・部分の決まりと、形を置く部品（Kit）は objects/bridge/stone_arch/blender/stone_arch_parts.py のもの（先頭の説明を読む）。
形: girder（コンクリートの桁と枠形の橋脚）・timber（木の方杖の桁橋）・arch（開いたコンクリートのアーチ）・rubble（野石積みのアーチ）。

- 橋脚は升の手前の辺（v = +HALF）に立つ（pillar_distance=1・pillar_asymmetric=1）。升の真ん中には脚を置かない（下を通る船や車に重なる）。
- 橋脚は 1 段ずつの絵を積むので、床の影は写らない。中間の升が持つ柱は、床の影で暗いまま描くと 1 段下との境に明るさの段が出る。
  それで、柱の下の端が橋脚の絵と同じ明るさになるように、日の当たった明るさで光らせ、上だけを暗くする（Kit.lit）。
- 高欄の切り口は、高欄の側面と同じ明るさで光らせる（Kit.cap）。暗いと、升の継ぎ目の柱に黒い点が出る。
- 帯・地覆の上の面は暗くし、雪も載せない（Kit.trim）。明るいと 1px の点線になり、床と高欄の境も読めない。
- arch と rubble の橋脚 1 段は、胴と両端を 1 つの輪郭で立てる（Kit.shaft）。本体は上の段から先に描くので、下の段の開いた上の口が最後に見える。
  胴と端を別の箱で重ねると、口から中の面がのぞき、段の境ごとに黒い三角と線が出る。
- rubble の橋脚の端と高欄の台は、丸い平面にする。とがった水切りを高欄まで立てると、笠石が大きい三角に見える。
"""
import math
import os
import random
import sys

import bpy

ROOT = os.path.abspath(__file__)
while not os.path.isdir(os.path.join(ROOT, "objects", "bridge")):
    ROOT = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(ROOT, "objects", "bridge", "stone_arch", "blender"))
import common as C  # noqa: E402
import stone_arch_parts as S  # noqa: E402
from stone_arch_parts import FACE, HALF, ROAD, SEAM, STEP, WALL0, WALL1, blend, node, sides, span  # noqa: E402

CELL, ORIGIN_Y = S.CELL, S.ORIGIN_Y
STYLES = ("girder", "timber", "arch", "rubble")
VARIANTS = tuple(f"{st}_{v}" for st in STYLES for v in S.VARIANTS)
LOW = -STEP + .02                            # 中間の升の、いちばん下

CONCRETE, PALE, BAND = (.43, .415, .36), (.465, .45, .395), (.41, .396, .345)
WOOD, WOOD_PALE, WOOD_DARK = (.215, .172, .125), (.345, .292, .222), (.13, .102, .072)
WOOD_POST, WOOD_EDGE, WOOD_WALL = (.235, .19, .138), (.205, .165, .118), (.262, .212, .152)
RUBBLE, RUBBLE_PALE = (.235, .222, .185), (.30, .286, .24)
# 日の当たった縦の面の明るさ（同じ色の光る面の強さ）: 道の向き → (道に沿う面, 道を横切る面)。橋脚の絵の明るさに合わせた値
LIT = {True: (.63, .92), False: (.97, .59)}
# 橋脚の、側壁より外へ出る所の平面の形: (側壁からの出, v) を道に沿って並べた物
NOSE = {"arch": ((.05, -1.0), (.42, -1.0), (.42, 1.0), (.05, 1.0)),
        "rubble": tuple((.05 + 1.15 * math.sin(math.pi * i / 8), -1.9 * math.cos(math.pi * i / 8)) for i in range(9))}
BOARDS = 4                                   # 高欄の横木の、1 升の枚数（継ぎ目は柱の所に来る）


class Kit(S.Kit):
    def _color(self, name, base, rough=.9, dust=True):
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        return self._finish(C.mat(name, (.5, .5, .5), rough=rough, spec=.15, base_node=base), dust)

    def cap(self, m):
        """高欄と光らせた柱の切り口は、隣の升の側面と同じ明るさにする。"""
        new = m.name + "_cap" not in bpy.data.materials
        c = super().cap(m)
        if new and (m.get("lit") or m.name in ("sill", "toprail", "post", "lowrail", "railstone", "dome") or m.name.startswith("cock")):
            glow = next(n for n in c.node_tree.nodes if n.type == "EMISSION" and not n.get("lit"))
            glow.inputs["Strength"].default_value = LIT[self.ns][0]
            if self.snow and m.name in ("toprail", "dome"):                  # 笠木の切り口は、上に雪が載っている
                c.node_tree.links.remove(glow.inputs["Color"].links[0])
                glow.inputs["Color"].default_value = (*S.SNOW, 1)
                glow.inputs["Strength"].default_value = .9
        return c

    def lit(self, m, top, bottom, dark=.62):
        """m を、日の当たった明るさで光らせた材質。高さ bottom から top へ、床の影のように dark まで暗くする。"""
        name = m.name + "_lit"
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        c = m.copy()
        c.name, c["lit"] = name, 1
        nt, N, L, b = C.principled(c)
        u, v, z = self._axes(N, L)
        nrm = N.new("ShaderNodeSeparateXYZ")
        L.new(N.new("ShaderNodeNewGeometry").outputs["True Normal"], nrm.inputs[0])
        side = node(N, L, "ABSOLUTE", nrm.outputs["X" if self.ns else "Y"])
        fu, fv = LIT[self.ns]
        face = node(N, L, "ADD", node(N, L, "MULTIPLY", node(N, L, "MULTIPLY", side, side), fu - fv), fv)
        r = N.new("ShaderNodeMapRange")
        r.interpolation_type = "SMOOTHSTEP"
        for key, val in (("From Min", bottom), ("From Max", top), ("To Min", 1.0), ("To Max", dark)):
            r.inputs[key].default_value = val
        L.new(z, r.inputs["Value"])
        glow = N.new("ShaderNodeEmission")
        glow["lit"] = 1
        L.new(node(N, L, "MULTIPLY", face, r.outputs[0]), glow.inputs["Strength"])
        L.new(b.inputs["Base Color"].links[0].from_socket, glow.inputs["Color"])
        L.new(glow.outputs[0], next(n for n in N if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
        return c

    def _along(self, N, L, u, v):
        """縦の面に沿う横の座標。"""
        nrm = N.new("ShaderNodeSeparateXYZ")
        L.new(N.new("ShaderNodeNewGeometry").outputs["True Normal"], nrm.inputs[0])
        side = node(N, L, "GREATER_THAN", node(N, L, "ABSOLUTE", nrm.outputs["X" if self.ns else "Y"]), .6)

        def real(x, axis):                                         # 斜めの面（水切り）で石が平たくならないよう、面に沿う長さに直す
            return node(N, L, "DIVIDE", x, node(N, L, "MAXIMUM", node(N, L, "ABSOLUTE", nrm.outputs[axis]), .5))
        a, b = ("X", "Y") if self.ns else ("Y", "X")
        return node(N, L, "ADD", node(N, L, "MULTIPLY", real(v, a), side), node(N, L, "MULTIPLY", real(u, b), node(N, L, "SUBTRACT", 1.0, side)))

    def _tone(self, N, L, col, fac, lo, hi):
        r = N.new("ShaderNodeMapRange")
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = .3, .7
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = lo, hi
        L.new(fac, r.inputs["Value"])
        return C.mul(N, L, col, C.scalar_to_color(N, L, r.outputs[0]))

    def concrete(self, name="concrete", color=CONCRETE, dust=True):
        """打ち放しのコンクリート。型枠の継ぎ目の薄い線と、縦に垂れた雨の染み。"""
        def base(N, L, tc, sep):
            u, v, z = self._axes(N, L)
            at = N.new("ShaderNodeCombineXYZ")
            L.new(self._along(N, L, u, v), at.inputs[0])
            L.new(z, at.inputs[1])
            br = N.new("ShaderNodeTexBrick")
            br.offset = 0
            for key, val in (("Scale", 1.0), ("Mortar Size", .07), ("Mortar Smooth", .5), ("Brick Width", C.TILE_M / 6), ("Row Height", STEP / 3)):
                br.inputs[key].default_value = val
            for key, f in (("Color1", .97), ("Color2", 1.03), ("Mortar", .80)):
                br.inputs[key].default_value = (*(c * f for c in color), 1)
            L.new(at.outputs[0], br.inputs["Vector"])
            col = self._tone(N, L, br.outputs["Color"], self._noise(N, L, u, v, node(N, L, "MULTIPLY", z, .12), .8), .89, 1.05)
            return self._tone(N, L, col, self._noise(N, L, u, v, z, .35), .92, 1.06)
        return self._color(name, base, dust=dust)

    def rubble(self, name="rubble", dust=True, turn=False):
        """野石の乱積み。大きさも色もまちまちの石と、暗い目地。turn は、橋脚の端の丸い面に沿って石を並べる。"""
        def base(N, L, tc, sep):
            u, v, z = self._axes(N, L)
            at = N.new("ShaderNodeCombineXYZ")
            if turn:
                far = node(N, L, "SUBTRACT", node(N, L, "FLOORED_MODULO", v, C.TILE_M), HALF)
                along = node(N, L, "MULTIPLY", node(N, L, "ARCTAN2", far, node(N, L, "SUBTRACT", node(N, L, "ABSOLUTE", u), FACE)), 1.6)
            else:
                along = self._along(N, L, u, v)
            L.new(node(N, L, "DIVIDE", along, 1.5), at.inputs[0])
            L.new(node(N, L, "DIVIDE", z, .9), at.inputs[1])
            cells, joints = N.new("ShaderNodeTexVoronoi"), N.new("ShaderNodeTexVoronoi")
            joints.feature = "DISTANCE_TO_EDGE"
            for n in (cells, joints):
                n.voronoi_dimensions = "2D"
                n.inputs["Scale"].default_value, n.inputs["Randomness"].default_value = 1.0, .85
                L.new(at.outputs[0], n.inputs["Vector"])
            pick = N.new("ShaderNodeSeparateColor")
            L.new(cells.outputs["Color"], pick.inputs[0])
            tone = node(N, L, "ADD", node(N, L, "MULTIPLY", pick.outputs[0], .5), .78)
            warm = blend(N, L, node(N, L, "MULTIPLY", pick.outputs[1], .7), RUBBLE, tuple(c * f for c, f in zip(RUBBLE, (1.12, .98, .80))))
            col = C.mul(N, L, warm, C.scalar_to_color(N, L, tone))
            return blend(N, L, node(N, L, "LESS_THAN", joints.outputs["Distance"], .075), col, tuple(c * .46 for c in RUBBLE))
        return self._color(name, base, dust=dust)

    def logs(self, name="logs", dust=True):
        """横に積んだ丸太の土留め。1 本ごとに、上が明るく下が暗い。"""
        row = STEP / 6

        def base(N, L, tc, sep):
            u, v, z = self._axes(N, L)
            f = node(N, L, "FRACT", node(N, L, "DIVIDE", node(N, L, "ADD", z, 100 * row), row))
            lit = node(N, L, "ADD", node(N, L, "MULTIPLY", node(N, L, "SQRT", f), .75), .42)
            index = node(N, L, "FLOOR", node(N, L, "DIVIDE", z, row))
            wave = node(N, L, "ADD", node(N, L, "MULTIPLY", node(N, L, "SINE", node(N, L, "MULTIPLY", index, 2.4)), .09), 1.0)
            rgb = N.new("ShaderNodeRGB")
            rgb.outputs[0].default_value = (*WOOD_WALL, 1)
            col = C.mul(N, L, rgb.outputs[0], C.scalar_to_color(N, L, node(N, L, "MULTIPLY", lit, wave)))
            return self._tone(N, L, col, self._noise(N, L, u, v, node(N, L, "MULTIPLY", z, 3.0), .7), .86, 1.1)
        return self._color(name, base, dust=dust)

    def _pick(self, N, L, v, count, salt=0.0):
        """道に沿って 1 升を count 枚に割った板の、1 枚ごとの乱数（0〜1）。隣の升でも同じ並びになる。"""
        index = node(N, L, "FLOOR", node(N, L, "DIVIDE", node(N, L, "ADD", v, 10.5 * C.TILE_M + .001), C.TILE_M / count))
        w = N.new("ShaderNodeTexWhiteNoise")
        w.noise_dimensions = "1D"
        L.new(node(N, L, "ADD", node(N, L, "MODULO", index, float(count)), salt + .5), w.inputs["W"])
        return w.outputs["Value"]

    def _dull_top(self, N, L, col, f=.6):
        """上を向く面だけ暗くする（出っ張りにたまった汚れ）。"""
        nrm = N.new("ShaderNodeSeparateXYZ")
        L.new(N.new("ShaderNodeNewGeometry").outputs["True Normal"], nrm.inputs[0])
        up = node(N, L, "GREATER_THAN", nrm.outputs["Z"], .6)
        return C.mul(N, L, col, C.scalar_to_color(N, L, node(N, L, "SUBTRACT", 1.0, node(N, L, "MULTIPLY", up, 1 - f))))

    def trim(self, name, color):
        """帯・地覆・下の横木。"""
        def base(N, L, tc, sep):
            u, v, z = self._axes(N, L)
            rgb = N.new("ShaderNodeRGB")
            rgb.outputs[0].default_value = (*color, 1)
            return self._dull_top(N, L, self._tone(N, L, rgb.outputs[0], self._noise(N, L, u, v, z, .9), .94, 1.06))
        return self._color(name, base, dust=False)

    def planks(self):
        """床板の小口の並び。1 枚ごとに濃さが違う。"""
        def base(N, L, tc, sep):
            u, v, z = self._axes(N, L)
            f = node(N, L, "FRACT", node(N, L, "DIVIDE", node(N, L, "ADD", v, 10.5 * C.TILE_M), C.TILE_M / 32))
            col = blend(N, L, node(N, L, "LESS_THAN", f, .28), WOOD_EDGE, tuple(c * .5 for c in WOOD_EDGE))
            tone = node(N, L, "ADD", node(N, L, "MULTIPLY", self._pick(N, L, v, 32), .5), .78)
            return self._dull_top(N, L, C.mul(N, L, col, C.scalar_to_color(N, L, tone)))
        return self._color("planks", base, dust=False)

    def board(self, name, color, salt, dust=True):
        """高欄の横木。板 1 枚ごとに少し濃さが違い、木目の筋が沿う。"""
        def base(N, L, tc, sep):
            u, v, z = self._axes(N, L)
            rgb = N.new("ShaderNodeRGB")
            rgb.outputs[0].default_value = (*color, 1)
            tone = node(N, L, "ADD", node(N, L, "MULTIPLY", self._pick(N, L, v, BOARDS, salt), .2), .9)
            col = C.mul(N, L, rgb.outputs[0], C.scalar_to_color(N, L, tone))
            return self._tone(N, L, col, self._noise(N, L, u, v, node(N, L, "MULTIPLY", z, 3.0), .5), .92, 1.07)
        return self._color(name, base, dust=dust)

    def wood(self, name="wood", color=WOOD):
        """柱と斜めの木。1 本ごとに少し濃さが違い、1 段ごとの柱の足元は、しみで少し暗い（高さの段の境で上下がつながる）。"""
        def base(N, L, tc, sep):
            u, v, z = self._axes(N, L)
            rgb = N.new("ShaderNodeRGB")
            rgb.outputs[0].default_value = (*color, 1)
            col = self._tone(N, L, rgb.outputs[0], self._noise(N, L, u, v, node(N, L, "MULTIPLY", z, 0.0), .45), .86, 1.1)
            col = self._tone(N, L, col, self._noise(N, L, u, v, node(N, L, "MULTIPLY", z, .5), 1.6), .93, 1.06)
            far = node(N, L, "PINGPONG", node(N, L, "ADD", z, 20 * STEP), STEP / 2)
            foot = N.new("ShaderNodeMapRange")
            for key, val in (("From Min", .2), ("From Max", 1.5), ("To Min", .84), ("To Max", 1.0)):
                foot.inputs[key].default_value = val
            L.new(far, foot.inputs["Value"])
            return C.mul(N, L, col, C.scalar_to_color(N, L, foot.outputs[0]))
        return self._color(name, base)

    def bar(self, p, q, w, h, m):
        """(u, v, z) の p から q への角材。w は横（水平）の幅、h はそれに直角の幅。"""
        from mathutils import Vector
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        a = d.cross(Vector((0, 0, 1)) if abs(d.z) < .99 else Vector((0, 1, 0))).normalized()
        b = a.cross(d)
        ring = [a * (w / 2 * i) + b * (h / 2 * j) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self._loft([p + r for r in ring], [q + r for r in ring], m)

    def block(self, u0, u1, v0, v1, z0, z1, m, open_ends=False):
        self.column([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, m, open_ends)

    def shaft(self, ring, m, tip):
        """橋脚 1 段の柱。ring は胴と両端をまとめた輪郭。胴の長い面は m、両端の面は tip の材質にする。"""
        old = set(bpy.data.objects)
        self.column(ring, -.25, STEP, m, open_ends=True)
        o = (set(bpy.data.objects) - old).pop()
        o.data.materials.append(tip)
        for f in o.data.polygons:
            at = f.center                                          # 胴の面だけが、道の真ん中（u = 0）をまたぐ
            f.material_index = int(abs(at.x if self.ns else at.y) > 1)


def nose(st, s, v, grow=0.0, inner=FACE - .02, half=0, slim=(1, 1)):
    """橋脚の、側壁より外へ出る所の平面の形。half は橋の端の升が持つ、升の内側の半分（橋の続く側の符号）。slim は出と幅の倍率。"""
    ring = [(s * (FACE + a + grow), v + b + math.copysign(grow, b)) for a, b in ((x * slim[0], y * slim[1]) for x, y in NOSE[st]) if b * half <= 1e-6]
    if half and abs(ring[-1 if half > 0 else 0][1] - v) > 1e-6:    # 升の辺で閉じる
        ring.insert(len(ring) if half > 0 else 0, (ring[-1 if half > 0 else 0][0], v))
    return [(s * inner, ring[0][1])] + ring + [(s * inner, ring[-1][1])]


def boulder(k, s, v, a, top, lo=SEAM):
    """高欄の台: 丸い平面の野石積みと、丸みのある低い笠石。a は道に沿う半幅。升の端（k.ends）より外へは出さない。"""
    def oval(f):
        pts = ((s * (9.62 + .82 * f * math.cos(t)), v + a * f * math.sin(t)) for t in (math.pi * i / 8 for i in range(16)))
        return [(x, y if k.cut else min(max(y, -HALF), HALF)) for x, y in pts]
    dome = k.plain("dome", tuple(c * 1.06 for c in RUBBLE_PALE), .12)
    k.column(oval(.95), lo, top, k.rubble("railstone"))
    for f0, f1, z0, z1 in ((1.04, 1.04, 0, .14), (1.04, .84, .14, .3), (.84, .45, .3, .41)):
        k._loft([(x, y, top + z0) for x, y in oval(f0)], [(x, y, top + z1) for x, y in oval(f1)], dome)


def spots(k, count, skip=0):
    """高欄の部材の位置（1 升を count に割った格子）。升の端の物は端で切る。"""
    for i in range(skip, count + 1 - skip):
        yield -HALF + C.TILE_M * i / count


def clip(k, v0, v1):
    return max(v0, k.ends[0]), min(v1, k.ends[1])


# ---- 床と高欄 ----
def road(k, st):
    k.strip(-ROAD, ROAD, -HALF, HALF, -SEAM, 0, k.cobble())
    if st == "timber":
        m = k.board("kerb", WOOD_POST, 9.0)
    else:
        m = k.plain("kerb", tuple(c * .92 for c in (RUBBLE if st == "rubble" else BAND)), .08)
    for s in (-1, 1):
        k.strip(*span(s, ROAD, FACE), *k.ends, -SEAM, .12, m)


def parapet(k, st):
    for s in sides(k):
        if st == "girder":                                         # 角柱と 2 本の横木
            m, low, top = k.plain("post", PALE, .08), k.trim("lowrail", tuple(c * .92 for c in PALE)), k.plain("toprail", tuple(c * 1.03 for c in PALE), .06)
            k.strip(*span(s, WALL0 - .05, WALL1 + .05), *k.ends, SEAM, .26, k.trim("sill", BAND))
            for z, a in ((.56, low), (.98, top)):
                k.strip(*span(s, WALL0 + .14, WALL1 - .14), *k.ends, z, z + .24, a)
            for v in spots(k, 8):
                k.strip(*span(s, WALL0 - .04, WALL1 + .06), *clip(k, v - .31, v + .31), .26, 1.38, m)
        elif st == "arch":                                         # 四角い抜きの並ぶ高欄。笠石は薄く、地覆は暗い
            m = k.plain("post", PALE, .08)
            k.strip(*span(s, WALL0 - .1, WALL1 + .05), *k.ends, SEAM, .36, k.trim("sill", tuple(c * .92 for c in BAND)))
            for v in spots(k, 12):
                k.strip(*span(s, WALL0 + .05, WALL1 - .05), *clip(k, v - .38, v + .38), .36, 1.04, m)
            k.strip(*span(s, WALL0 - .08, WALL1 + .1), *k.ends, 1.04, 1.28, k.plain("toprail", tuple(c * 1.03 for c in PALE), .06))
        elif st == "rubble":                                       # 野石の腰壁。上に、高さのそろわない石を並べる
            k.strip(*span(s, WALL0 - .1, WALL1 + .05), *k.ends, SEAM, .78, k.rubble("railstone"))
            rnd, v = random.Random(7), k.ends[0]
            while v < k.ends[1] - .3:
                e = min(v + rnd.uniform(.75, 1.35), k.ends[1])
                f = rnd.choice((.8, .92, 1.04))
                k.strip(*span(s, WALL0 - .08, WALL1 + .08), v, e - .09 if e < k.ends[1] else e, .78, rnd.uniform(1.0, 1.28),
                        k.plain(f"cock{f}", tuple(c * f for c in RUBBLE_PALE), .1))
                v = e
        else:                                                      # 丸太の地覆と、木の柱と横木。笠木だけを明るくする
            k.strip(*span(s, WALL0 - .1, WALL1 + .1), *k.ends, SEAM, .38, k.trim("sill", tuple(c * .88 for c in WOOD_POST)))
            k.strip(*span(s, WALL0 + .1, WALL1 - .12), *k.ends, .68, .9, k.board("lowrail", tuple(c * .86 for c in WOOD_PALE), 21.0, dust=False))
            for v in spots(k, 8):
                k.strip(*span(s, WALL0 + .08, WALL1 + .12), *clip(k, v - .24, v + .24), .38, 1.3, k.plain("post", WOOD_POST, .1))
            k.strip(*span(s, WALL0, WALL1), *k.ends, 1.25, 1.5, k.board("toprail", WOOD_PALE, 3.0))


def edge(k, st):
    """床の高さの帯。"""
    for s in (-1, 1):
        if st in ("girder", "arch"):
            k.strip(*span(s, FACE - .3, FACE + .24), *k.ends, -.34, SEAM + .01, k.trim("band", BAND))
        elif st == "timber":
            k.strip(*span(s, FACE - .3, FACE + .22), *k.ends, -.42, SEAM + .01, k.planks())


# ---- 中間の升 ----
COLS, COL = (-8.35, 0, 8.35), .78


def flat_girder(k):
    con, beam = k.concrete(), k.concrete("beam", tuple(c * 1.06 for c in CONCRETE))
    k.strip(-FACE, FACE, -HALF, HALF, -.5, -SEAM, con)

    def soffit(v):                                                 # 支点の近くで深くなる桁
        return -1.65 - .85 * max(0.0, (abs(v) - 6.5) / (HALF - 6.5)) ** 1.6
    vs = [HALF * (i / 24 * 2 - 1) for i in range(25)]
    for u0, u1 in ((-9.15, -8.0), (-3.3, -2.2), (2.2, 3.3), (8.0, 9.15)):
        k.prism([(v, soffit(v)) for v in vs] + [(HALF, -.48), (-HALF, -.48)], u0, u1, beam)
    for v in (-6.6, 0, 6.6):
        k.block(-8.1, 8.1, v - .25, v + .25, -1.5, -.48, con)
    lit = k.lit(con, -3.1, -4.9)
    for v in (-HALF, HALF):
        k.block(-9.6, 9.6, v - 1.05, v + 1.05, -3.1, -2.45, k.concrete("cap", tuple(c * 1.08 for c in CONCRETE)))
        for u in COLS:
            k.block(u - COL, u + COL, v - COL, v + COL, LOW, -3.05, lit)


PILES, ROW = (-8.5, -4.25, 0, 4.25, 8.5), .95


def flat_timber(k):
    w, pale, dark = k.wood(), k.wood("wood_pale", WOOD_PALE), k.wood("wood_dark", WOOD_DARK)
    k.strip(-FACE, FACE, -HALF, HALF, -.4, -SEAM, dark)
    for u in (-8.7, -4.3, 0, 4.3, 8.7):                            # 丸太の桁（八角の棒）
        m = pale if abs(u) > 8 else dark
        ring = [(u + .46 * math.cos(a), -.86 + .46 * math.sin(a)) for a in (math.pi / 8 * (2 * i + 1) for i in range(8))]
        k._loft([(x, -HALF - .5, z) for x, z in ring], [(x, HALF + .5, z) for x, z in ring], m)
    for s in (-1, 1):                                              # 方杖と、桁に添えた木
        u, m = s * 8.7, w
        k.block(u - .32, u + .32, -6.5, 6.5, -1.78, -1.3, m)
        for d in (-1, 1):
            k.bar((u, d * (HALF - ROW - .1), -4.75), (u, d * 6.1, -1.5), .56, .56, m)
    for d in (-1, 1):
        v = d * (HALF - ROW)
        k.block(-9.75, 9.75, v - .42, v + .42, -1.9, -1.3, pale)
        front = k.lit(w, -1.9, -4.6) if d < 0 else w               # 奥の端の列は、奥の隣の升に立つ橋脚の、日なたの列の続き
        for u in PILES:
            k.block(u - .36, u + .36, v - .36, v + .36, LOW, -1.88, front)
        for a, b in ((-8.5, 0), (8.5, 0)):
            k.bar((a, v + .44, LOW + .3), (b, v + .44, -2.0), .2, .42, w)


def tower(k, s, v, half=0, base=0.0, lo=SEAM):
    """arch の、橋脚の上の高欄の角柱と笠石。"""
    ring = [nose("arch", s, v, g, WALL0 - .2 - g, half) for g in (0, .12)]
    k.column(ring[0], lo, base + 1.4, k.plain("post", PALE, .08))
    k.column(ring[1], base + 1.4, base + 1.64, k.plain("toprail", tuple(c * 1.03 for c in PALE), .06))


def flat_arch(k):
    con, rib = k.concrete(), k.concrete("rib", tuple(c * 1.08 for c in CONCRETE))
    dark = k.concrete("beam", tuple(c * .8 for c in CONCRETE))
    k.strip(-FACE, FACE, -HALF, HALF, -.5, -SEAM, con)
    half = HALF - 1.0

    def crown(v):
        return -.72 - 3.5 * (v / half) ** 2

    def soffit(v):
        return crown(v) - .68 - .45 * (v / half) ** 2
    vs = [half * (i / 20 * 2 - 1) for i in range(21)]
    for s in (-1, 1):
        k.prism([(v, soffit(v)) for v in vs] + [(v, crown(v)) for v in reversed(vs)], *span(s, 6.9, 8.95), rib)
        for v in (4.9, 7.35, 9.8):
            for d in (-1, 1):
                k.block(*span(s, 7.2, 8.7), d * v - .36, d * v + .36, crown(v) - .25, -.5, rib)
    for v in (0, 2.45, 4.9, 7.35, 9.8):                            # 床の下の横桁。端が側面に出て、柱の頭になる
        for d in ((-1, 1) if v else (1,)):
            k.block(-FACE + .1, FACE - .1, d * v - .46, d * v + .46, -.86, -.48, dark if v < 4 else rib)
    lit, bare = k.lit(con, -.9, -4.6), k.concrete("bare", tuple(c * 1.06 for c in CONCRETE), dust=False)
    for v in (-HALF, HALF):
        k.block(-8.95, 8.95, v - .62, v + .62, LOW, -.48, lit)
        for s in (-1, 1):
            k.column(nose("arch", s, v, inner=7.3), LOW, -.45, bare)
            k.column(nose("arch", s, v), -.45, SEAM, bare)         # 床の高さでは、床の上に出さない
        for s in sides(k):
            tower(k, s, v)


def flat_rubble(k):
    half = HALF - 1.9
    top, rise = -1.25, -1.25 - (LOW + .55)

    def at(t, out=0.0):
        return -(half + out) * math.cos(t), top - rise + (rise + out) * math.sin(t)
    arc = [at(math.pi * i / 32) for i in range(33)]
    k.prism([(-HALF, -SEAM), (-HALF, LOW), (-half, LOW)] + arc + [(half, LOW), (HALF, LOW), (HALF, -SEAM)], -FACE, FACE, k.rubble())
    rnd, count = random.Random(3), 29
    for i in range(count):                                         # 長さのそろわない板石の輪
        t0, t1 = (math.pi * (i + e) / count for e in (.06, .94))
        out, f = rnd.uniform(.62, .98), rnd.choice((.8, .92, 1.04))
        for s in (-1, 1):
            k.prism([at(t0), at(t1), at(t1, out), at(t0, out)], *span(s, FACE - .5, FACE + .2), k.plain(f"cock{f}", tuple(c * f for c in RUBBLE_PALE), .1))
    for v in (-HALF, HALF):
        for s in (-1, 1):
            shoulder(k, s, v, LOW)
        for s in sides(k):
            boulder(k, s, v, 1.45, 1.06)


def shoulder(k, s, v, lo, half=0, base=0.0, top=SEAM):
    """rubble の橋脚の端。床の下で、高欄の台の下へすぼまる。坂では、下がる床より上に出さない（出すと、高欄の埋まる所が黒く写る）。"""
    low = base - 1.5 * abs(k.slope)
    m, wide, slim = k.rubble("bare", False, True), nose("rubble", s, v, half=half), nose("rubble", s, v, half=half, slim=(.62, .76))
    k.column(wide, lo, low - 1.0, m)
    k._loft([(*p, low - 1.0) for p in wide], [(*p, low - .1) for p in slim], m)
    k.column(slim, low - .1, top, m)


# ---- 橋脚 1 段 ----
def pier(k, st):
    v = HALF
    if st == "girder":
        for u in COLS:
            k.block(u - COL, u + COL, v - COL, v + COL, -.25, STEP, k.concrete(), open_ends=True)
        k.block(-8.3, 8.3, v - .5, v + .5, 0, .95, k.concrete("tie", tuple(c * 1.06 for c in CONCRETE)))
    elif st == "arch":
        left, right = (nose(st, s, v, inner=7.3)[1:] + [(s * 7.3, v + .62)] for s in (-1, 1))   # 裏の側は肩を付けない（口から上へはみ出て見える）
        k.shaft(left + right[::-1], k.concrete(), k.concrete("bare", tuple(c * 1.06 for c in CONCRETE)))
    elif st == "rubble":
        left, right = (nose(st, s, v)[1:-1] for s in (-1, 1))
        k.shaft(left + right[::-1], k.rubble(), k.rubble("bare", False, True))
    else:
        w, pale, dark = k.wood(), k.wood("wood_pale", WOOD_PALE), k.wood("wood_dark", WOOD_DARK)
        for d in (-1, 1):
            r, m = v + d * ROW, w if d > 0 else dark
            for u in PILES:
                k.block(u - .36, u + .36, r - .36, r + .36, -.25, STEP, w if d > 0 or u == PILES[-1] else dark, open_ends=True)
            k.block(-9.1, 9.1, r + .3, r + .56, .1, .62, pale if d > 0 else dark)
            for a in (-8.5, 8.5):
                k.bar((a, r + .44, .4), (0, r + .44, STEP - .1), .2, .42, m)
        for u in (-8.5, 8.5):
            k.block(u - .18 + .3, u + .18 + .3, v - ROW, v + ROW, .1, .62, pale)
            k.bar((u + .42, v - ROW, .5), (u + .42, v + ROW, STEP - .2), .2, .34, w)


# ---- 橋の端 ----
def end(k, st, part, sign):
    rise = STEP * int(part[-1])
    tilt = rise * sign / C.TILE_M
    if part.startswith("ramp"):
        k.slope, k.level, k.ground = tilt, rise / 2, lambda v: 0.0
    else:
        k.ground = lambda v: -rise / 2 - tilt * v
    wall = {"timber": k.logs, "rubble": k.rubble}.get(st, k.concrete)()
    k.ends = (-HALF + .02, HALF - .02)

    def seam(v):
        return max(k.surf(v) + SEAM, k.ground(v) + .005)
    k.strip(-FACE, FACE, -HALF, HALF, -99, -SEAM, wall)
    edge(k, st)
    road(k, st)
    parapet(k, st)
    if st == "timber":                                             # 土留めの丸太を押さえる縦の杭
        for s in (-1, 1):
            for v in (-HALF * .5, 0, HALF * .5):
                k.column([(a, b) for a, b in ((s * (FACE - .02), v - .3), (s * (FACE + .3), v - .3), (s * (FACE + .3), v + .3), (s * (FACE - .02), v + .3))],
                         k.ground, lambda v: max(k.surf(v) - .42, k.ground(v) + .005), k.wood())
    elif st == "girder":                                           # 側壁の柱形
        for s in (-1, 1):
            for v in (-HALF * .5, 0, HALF * .5):
                k.column([(s * (FACE - .02), v - .45), (s * (FACE + .2), v - .45), (s * (FACE + .2), v + .45), (s * (FACE - .02), v + .45)],
                         k.ground, lambda v: max(k.surf(v) - .34, k.ground(v) + .005), k.concrete("cap", tuple(c * 1.08 for c in CONCRETE)))
    else:                                                          # 橋の側の、橋脚の半分の形
        v, deck = sign * HALF, k.surf(sign * HALF)
        for s in (-1, 1):
            if st == "arch":
                k.column(nose(st, s, v, half=sign), k.ground, seam, k.concrete("bare", tuple(c * 1.06 for c in CONCRETE), dust=False))
            else:
                shoulder(k, s, v, k.ground, sign, deck, seam)
        for s in sides(k):
            if st == "arch":
                tower(k, s, v, sign, deck, seam)
            else:
                boulder(k, s, v, 1.45, deck + 1.06, seam)
        if st == "rubble" and sign > 0 and rise > STEP * 1.5:      # 奥の橋台の下の段: 橋脚の手前の半分
            foot = k.ground(HALF)
            k.block(-FACE, FACE, HALF, HALF + 1.9, foot, foot + STEP + .1, wall)
            for s in (-1, 1):
                k.column(nose(st, s, HALF, half=-1), foot, foot + STEP + .1, k.rubble("bare", False, True))
    # 地上の側の親柱
    if st == "rubble":
        v = -sign * (HALF - .8)
        for s in (-1, 1):
            k.column([(s * a, v + b) for a, b in ((FACE - .02, -.7), (FACE + .3, -.7), (FACE + .3, .7), (FACE - .02, .7))], k.ground, seam, wall)
        for s in sides(k):
            boulder(k, s, v, .76, max(k.surf(v - .8), k.surf(v + .8)) + 1.1, seam)
    else:
        posts(k, st, sign, seam)
    # 橋の側の隣の升の高欄（影だけ）。無いと、床に落ちる高欄の影が升の継ぎ目で切れる
    k.shift, k.slope, k.level, k.ground = sign, 0.0, k.surf(sign * HALF), lambda v: -99.0
    k.ends = (-HALF + .12, HALF - .12)
    parapet(k, st)


def posts(k, st, sign, seam):
    """地上の側の四角い親柱。"""
    size, high, m = (.62, 1.75, k.plain("post", WOOD_POST, .1)) if st == "timber" else (.95, 1.55, k.plain("post", PALE, .08))
    v0, v1 = sorted((-sign * HALF, -sign * (HALF - size)))
    top = max(k.surf(v0), k.surf(v1)) + high

    def square(s, inner):
        u0, u1 = span(s, inner, WALL1 + .17)
        return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for s in (-1, 1):
        k.column(square(s, FACE - .02), k.ground, seam, m)
    for s in sides(k):
        k.column(square(s, WALL0 - .13), seam, top, m)
        if st == "arch":
            k.column([(u + (.1 if abs(u) > WALL1 else -.1) * s, v) for u, v in square(s, WALL0 - .13)], top, top + .24, k.plain("toprail", tuple(c * 1.03 for c in PALE), .06))


def build(variant):
    st, part, way, layer, season = variant.split("_")
    bpy.context.scene.cycles.seed = 0
    k = Kit(way in ("ns", "n", "s"), layer, season == "snow", part == "flat")
    if part == "flat":
        for k.shift in (0, -1, 1):                                 # 隣の升は影だけ
            {"girder": flat_girder, "timber": flat_timber, "arch": flat_arch, "rubble": flat_rubble}[st](k)
            edge(k, st)
            road(k, st)
            parapet(k, st)
    elif part == "pier":
        pier(k, st)
    else:
        end(k, st, part, -1 if way in "nw" else 1)
