"""車庫 9 種（線路・道路・道路の古い姿・路面電車・運河・モノレール・狭軌・広軌・広軌の 1900 年）の Blender モデルが共有する部品（#956。案は #944）。MIT License。bpy の中だけで読み込む。

座標はゲームの座標（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）で、タイルの中心が原点。モデルは向き 0（入口が南 = +y）の形だけを書き、
空港の建物の `Site`（objects/airport/blender/parts_airport.py）が向き 1〜3（入口が東・北・西）へ回す。裏返しを含む回し方なので、
どの向きでも、モデルの +x の面は手前、-x の面は奥になる。だから字や、左右で形の違う印は描かない（裏返る）。
変種の名前: `<層><向き>[w]`。層は b = 奥の絵（車両の下）・f = 手前の絵（車両の上）。w は雪。
層の分け方は、奥の 2 面の壁の内側と床が b、手前の 2 面の壁と屋根が f。奥の壁の、屋根より上に出る所は f に入れる（境に暗い点を出さない）。
入口が手前の向き（0・1）では、線路より奥の側（線路の中心から戸口の半幅より外）の物は、屋根も含めて、口を出た車両の後ろにある。そこは b だけに置く（#1793）。
変種 m<向き>[w] は、f の絵のその範囲を白く描く印で、render_depots.py が手前の絵から消す（奥の絵は、前から手前の絵と同じ画素を持つ）。
入口の寸法は `door()` が infra/<種類>/dims.json から読む。高さは `TOP`（上を通る高架・橋の床の下面）に収める。どちらも check_depots.py が見る。
夜に光らせる所の材質は名前を `night_` で始める（night_glass・night_glass_hi・night_sky・night_lamp。光らせ方は #938）。今、夜に灯るのは `night_lit`（窓の上の段）だけで、
render_depots.py が夜に灯る窓の色 #57656F にする。面積は前の車庫（1 つの向きで 364 画素）と同じ程度にする。昼の色は night_glass_hi と同じ。
"""
import json
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OBJ = os.path.join(HERE, "..", "..", "..")
INFRA = os.path.join(OBJ, "..", "infra")
sys.path[:0] = [os.path.join(OBJ, "airport", "blender"), os.path.join(OBJ, "city", "town_buildings", "blender"),
                os.path.join(OBJ, "industry", "blender")]

from common import G, mat, player_mat  # noqa: E402
from parts import _make_consistent, bmat, mesh_obj  # noqa: E402,F401
from parts_airport import PLACE_OPEN, Site, arc, extrude_xz, extrude_yz  # noqa: E402,F401
from parts_industrial import corrugated, stripe  # noqa: E402,F401

VARIANTS = tuple(f"{k}{i}{w}" for w in ("", "w") for i in range(4) for k in "bf")
VARIANTS += tuple(f"m{i}{w}" for w in ("", "w") for i in range(2))   # 手前の絵の、線路より奥の側（#1793）
CELL, ORIGIN_Y = 256, 192
E = 13.2           # タイルの端
TOP = 9.18         # 一番高い所の上限（m）。上を通る高架・橋の床の下面（site/spec/elevated.md。infra の dims.json の値からの計算は test_depot_art.py が見る）
FOOT = -0.34       # 手前の壁の足元を地面の下まで延ばす深さ（今の車庫の腰壁と同じ約 2px。下の道路の絵が、壁の下に点線で出ないように）


def dims(folder):
    """infra/<folder>/dims.json の中身。"""
    with open(os.path.join(INFRA, folder, "dims.json"), encoding="utf-8") as f:
        return json.load(f)


def door(folder, kind=None):
    """入口の（全幅, 高さ）。infra/<folder>/dims.json の depot.<kind>.door_w・door_h（狭軌・広軌の kind は rail）。"""
    d = dims(folder)
    return d[f"depot.{kind or folder}.door_w"], d[f"depot.{kind or folder}.door_h"]


class Depot(Site):
    def __init__(self, variant, wall=(0.52, 0.52, 0.49), track=3.0):
        self.far_mask = variant.startswith("m")
        super().__init__("f" + variant[1:] if self.far_mask else variant, PLACE_OPEN)
        self.lap = 0.30         # 奥の側だけ道の絵に重ねる幅（道床の斜面の陰に地面が線で残るため）
        self.track = track      # 道の絵の半幅。この内側には床を描かない
        P, M = self.P, self.M
        M.update(
            glass=mat("night_glass", (0.05, 0.085, 0.12), rough=0.1, spec=0.5),
            glass_hi=mat("night_glass_hi", (0.15, 0.21, 0.27), rough=0.1, spec=0.5),
            lit=player_mat(mat("night_lit", (0.15, 0.21, 0.27), rough=0.1, spec=0.5), 0, sub=True),   # マスクの段（色2 の 0）は、窓の目印に借りる
            sky=mat("night_sky", (0.30, 0.42, 0.48), rough=0.35, spec=0.4),
            lampglass=mat("night_lamp", (0.62, 0.58, 0.42), rough=0.5),
            wall=bmat("d_wall", wall, P, rough=0.8, spec=0.2, noise=(1.0, 0.04), streak=(1.0, 0.10, True), grime=(0.18, 0.3, 2.4)),
            brick=bmat("d_brick", (0.205, 0.092, 0.058), P, rough=0.92, spec=0.12, noise=(2.2, 0.10), noise2=(0.35, 0.07, 0.4, 0.6),
                       streak=(1.0, 0.10, True), bump=(90, 0.35), grime=(0.22, 0.2, 2.0)),
            stone=bmat("d_stone", (0.46, 0.43, 0.37), P, rough=0.9, spec=0.15, noise=(2.0, 0.06), streak=(1.2, 0.14, True)),
            inner=bmat("d_inner", (0.50, 0.50, 0.46), P, rough=0.9, spec=0.15, noise=(1.0, 0.05), streak=(1.0, 0.12, True), grime=(0.25, 0.3, 2.6)),
            dado=bmat("d_dado", (0.16, 0.25, 0.23), P, rough=0.85, spec=0.2, noise=(1.2, 0.07), grime=(0.25, 0.2, 1.4)),
            slab=bmat("d_slab", (0.27, 0.27, 0.255), P, rough=0.85, spec=0.25, noise=(1.3, 0.07), noise2=(0.45, 0.10, 0.42, 0.58)),
            oil=mat("d_oil", (0.055, 0.052, 0.05), rough=0.45, spec=0.5),
            roof=bmat("d_roof", (0.20, 0.205, 0.215), P, rough=0.75, spec=0.25, noise=(0.9, 0.05), noise2=(0.3, 0.05, 0.4, 0.6)),
            seam=mat("d_seam", (0.13, 0.135, 0.145), rough=0.8, spec=0.2),
            slate=bmat("d_slate", (0.105, 0.115, 0.135), P, rough=0.6, spec=0.35, noise=(0.9, 0.09), noise2=(0.3, 0.08, 0.4, 0.6)),
            tin=bmat("d_tin", (0.33, 0.35, 0.36), P, rough=0.5, spec=0.4, noise=(0.7, 0.05), noise2=(0.28, 0.05, 0.4, 0.6)),
            rust=bmat("d_rust", (0.27, 0.125, 0.065), P, rough=0.9, spec=0.15, noise=(0.8, 0.12), noise2=(0.35, 0.16, 0.42, 0.58)),
            iron=mat("d_iron", (0.075, 0.085, 0.09), rough=0.55, spec=0.4),
            green=mat("d_green", (0.07, 0.17, 0.12), rough=0.6),
            blue=mat("d_blue", (0.07, 0.14, 0.27), rough=0.6),
            plank=bmat("d_plank", (0.25, 0.135, 0.07), P, rough=0.9, spec=0.12, noise=(1.6, 0.10), streak=(1.0, 0.16, True), grime=(0.2, 0.2, 1.8)),
            sand=bmat("d_sand", (0.27, 0.235, 0.18), P, rough=0.95, spec=0.1, noise=(1.4, 0.08), noise2=(0.4, 0.07, 0.42, 0.58)),
            coalm=bmat("d_coal", (0.03, 0.03, 0.033), P, rough=0.8, spec=0.35, noise=(3.0, 0.3), bump=(9, 1.0)),
        )
        self.side("f")

    # ---- 箱と円柱（bpy.ops を使わない。物が数百あると、共通部品の box・cyl は 1 個ごとに場面を更新して遅い） ----
    def B(self, x0, x1, y0, y1, z0, z1, m, bevel=0.0, name="b"):
        cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
        hx, hy, hz = abs(x1 - x0) / 2, abs(y1 - y0) / 2, abs(z1 - z0) / 2
        v = [(sx * hx, sy * hy, sz * hz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        o = mesh_obj(name, v, f, self.M[m] if isinstance(m, str) else m, self.P)
        o.location = G(cx, cy, cz)
        if bevel:
            md = o.modifiers.new("b", "BEVEL")
            md.width, md.segments, md.limit_method = bevel, 2, "ANGLE"
        return o

    def C(self, x, y, z, r, length, axis, m, verts=20, name="c"):
        h = length / 2
        ring = [(r * math.cos(2 * math.pi * i / verts), r * math.sin(2 * math.pi * i / verts)) for i in range(verts)]
        put = {"x": lambda a, b, c: (c, a, b), "y": lambda a, b, c: (b, c, a), "z": lambda a, b, c: (a, b, c)}[axis]
        v = [put(a, b, c) for c in (-h, h) for a, b in ring]
        v += [put(a, b, c) for c in (-h, h) for a, b in ring]      # ふたは頂点を分ける（分けないと、縁の陰影が丸まる）
        f = [tuple(reversed(range(2 * verts, 3 * verts))), tuple(range(3 * verts, 4 * verts))]
        f += [(i, (i + 1) % verts, verts + (i + 1) % verts, verts + i) for i in range(verts)]
        o = mesh_obj(name, v, f, self.M[m] if isinstance(m, str) else m, self.P)
        for p in o.data.polygons:
            p.use_smooth = len(p.vertices) == 4
        o.location = G(x, y, z)
        return o

    def cap(self, x0, x1, y0, y1, z, t=0.16, inset=0.05, name="sn"):
        """平らな面 z に載った雪（雪の変種だけ）。底は 0.02m 下げて、下の面と重ねない。"""
        if self.winter:
            self.B(x0 + inset, x1 - inset, y0 + inset, y1 - inset, z - 0.02, z + t, "snow", bevel=0.05, name=name)

    def finish(self):
        out = super().finish()
        if self.far_mask:      # 手前の絵の物を、線路より奥の側なら白、ほかは黒で描く
            axis, sign = (("X", -1.0), ("Y", 1.0))[self.layout]      # 向き 0 はゲームの x、向き 1 はゲームの y（Blender は y の符号が逆）
            m = mat("d_far_mask", (0.0, 0.0, 0.0))
            n = m.node_tree.nodes
            pos, sep, cut, emit = (n.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeEmission"))
            cut.operation = "GREATER_THAN"
            cut.inputs[1].default_value = getattr(self, "far_from", self.door_half) - 0.05      # 戸口の脇の柱（半幅の 1cm 内側まで）も奥の側に入れる
            scale = n.new("ShaderNodeMath")
            scale.operation, scale.inputs[1].default_value = "MULTIPLY", sign
            link = m.node_tree.links.new
            link(pos.outputs["Position"], sep.inputs[0])
            link(sep.outputs[axis], scale.inputs[0])
            link(scale.outputs[0], cut.inputs[0])
            link(cut.outputs[0], emit.inputs["Color"])
            link(emit.outputs[0], next(x for x in n if x.type == "OUTPUT_MATERIAL").inputs["Surface"])
            bpy.context.view_layer.material_override = m
        else:
            bpy.context.view_layer.material_override = None
        return out

    # ---- 層 ----
    def at(self, where):
        """この後の物の層: entry = 入口の壁、back = 反対の壁、far = -x の壁と中の物、near = +x の壁・屋根。"""
        self.side({"entry": "f" if self.near else "b", "back": "b" if self.near else "f", "far": "b", "near": "f"}[where])

    # ---- 床 ----
    def floor(self, y0=-12.3, y1=E, x=12.3, m="slab", front=False):
        """道の両脇の床（道の絵の上には描かない）。床を無くす案では、この呼び出しだけを外す。"""
        t = self.track
        for a, b in ((-x, -t + self.lap), (t, x)):
            self.at("near" if front and a > 0 else "far")    # front: 手前の側の床を、その上に立つ物と同じ手前の絵に入れる（足元に点が出ない）
            self.plane(a, b, y0, y1, 0.02, m, "floor")
        self.at("far")

    def plane(self, x0, x1, y0, y1, z, m, name="plane"):
        o = mesh_obj(name, [G(x0, y0, z), G(x1, y0, z), G(x1, y1, z), G(x0, y1, z)], [(0, 1, 2, 3)], self.M[m] if isinstance(m, str) else m, self.P)
        if o.data.polygons[0].normal.z < 0:
            o.data.flip_normals()
        return o

    def stain(self, x, y, rx, ry, z=0.032, m="oil", k=0.0):
        """油じみ（縁のうねった平らな形）。"""
        n = 20
        pts = []
        for i in range(n):
            t = 2 * math.pi * i / n
            r = 1 + 0.18 * math.sin(3 * t + k) + 0.10 * math.sin(5 * t + 2 * k + 1)
            pts.append(G(x + rx * r * math.cos(t), y + ry * r * math.sin(t), z))
        o = mesh_obj("stain", pts, [tuple(range(n))], self.M[m], self.P)
        if o.data.polygons[0].normal.z < 0:
            o.data.flip_normals()

    def pit(self, x, y0, y1, w=0.9):
        """床の溝（暗い溝と、黄の縁、渡した格子のふた）。"""
        self.plane(x - w / 2 - 0.22, x + w / 2 + 0.22, y0 - 0.2, y1 + 0.2, 0.034, "yellow", "pitedge")
        self.plane(x - w / 2, x + w / 2, y0, y1, 0.046, "dark", "pit")
        n = max(1, round((y1 - y0) / 1.1))
        for i in range(n):
            y = y0 + (y1 - y0) * (i + 0.5) / n
            self.plane(x - w / 2, x + w / 2, y - 0.17, y + 0.17, 0.058, "steel_lt", "grate")

    # ---- 壁 ----
    def wall_open(self, y0, y1, x0, x1, z0, z1, dw, dh, m):
        """y の面の壁に、幅 dw・高さ dh の口を中央に開けた物（1 つの凹形の物。継ぎ目が出ない）。"""
        h = dw / 2
        return extrude_xz(self, "entrywall", [(x0, z0), (-h, z0), (-h, dh), (h, dh), (h, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, m)

    def on(self, side, p, a0, a1, d0, d1, z0, z1, m, name="on", bevel=0.0):
        """面 side（"+x"・"+y"・"-y"・"-x"）の位置 p から外へ d0〜d1 の箱。"""
        if side == "+y":
            return self.B(a0, a1, p + d0, p + d1, z0, z1, m, name=name, bevel=bevel)
        if side == "-y":
            return self.B(a0, a1, p - d1, p - d0, z0, z1, m, name=name, bevel=bevel)
        if side == "+x":
            return self.B(p + d0, p + d1, a0, a1, z0, z1, m, name=name, bevel=bevel)
        return self.B(p - d1, p - d0, a0, a1, z0, z1, m, name=name, bevel=bevel)

    def window(self, side, p, a, z, w, h, nx, ny, frame="iron", sill="coping", lit=False):
        """鋼製の窓（parts_industrial.steel_window と同じ割り。枠 0.12m・桟 0.1m、ガラスは下 60% を濃く）。lit = 上の段が夜に灯る（"all" は全部。小さい窓の車庫で、面積をそろえるため）。"""
        fw, on = 0.12, self.on
        on(side, p, a - w / 2, a + w / 2, -0.1, 0.01, z, z + h * 0.6, "lit" if lit == "all" else "glass", "glass")
        on(side, p, a - w / 2, a + w / 2, -0.1, 0.01, z + h * 0.6, z + h, "lit" if lit else "glass_hi", "glass")
        for c in (a - w / 2 - fw, a + w / 2):
            on(side, p, c, c + fw, -0.04, 0.08, z - fw, z + h + fw, frame, "frame")
        for c in (z - fw, z + h):
            on(side, p, a - w / 2, a + w / 2, -0.04, 0.08, c, c + fw, frame, "frame")
        for k in range(1, nx):
            c = a - w / 2 + k * w / nx
            on(side, p, c - 0.05, c + 0.05, -0.04, 0.06, z, z + h, frame, "mull")
        for k in range(1, ny):
            c = z + k * h / ny
            on(side, p, a - w / 2, a + w / 2, -0.04, 0.05, c - 0.05, c + 0.05, frame, "tran")
        on(side, p, a - w / 2 - 0.16, a + w / 2 + 0.16, -0.02, 0.14, z - fw - 0.07, z - fw + 0.01, sill, "sill")

    def lamp(self, side, p, a, z):
        """壁の灯り（笠と、その下の淡い面）。"""
        self.on(side, p, a - 0.42, a + 0.42, 0.0, 0.34, z, z + 0.22, "iron", "lampcap")
        self.on(side, p, a - 0.30, a + 0.30, 0.02, 0.28, z - 0.26, z - 0.01, "lampglass", "lampglass")

    def door(self, side, p, a, w=1.5, h=2.7, leaf="green"):
        self.on(side, p, a - w / 2 - 0.16, a + w / 2 + 0.16, 0.0, 0.10, 0.1, h + 0.18, "coping", "sideframe")
        self.on(side, p, a - w / 2, a + w / 2, 0.02, 0.15, 0.12, h, leaf, "sidedoor")
        self.on(side, p, a - w * 0.27, a + w * 0.27, 0.05, 0.18, h - 1.05, h - 0.35, "glass_hi", "doorglass")

    def shutter(self, side, p, a, w, h, m=None, company=True, z0=0.12, sub=False):
        """巻き上げ戸: 横の段のある板（会社の色）・枠・上の箱。"""
        n = max(3, round((h - z0) / 0.62))
        faces = (side,)
        for i in range(n):
            za, zb = z0 + (h - z0) * i / n, z0 + (h - z0) * (i + 1) / n
            o = self.on(side, p, a - w / 2, a + w / 2, -0.05, 0.05 + 0.05 * (i % 2), za + 0.01, zb - 0.01, "under" if company else (m or "silver"), "slat")
            if company:
                self.company(o, sub, -1 if i % 2 else 0, faces)
        for s in (-1, 1):
            self.on(side, p, *sorted((a + s * w / 2, a + s * (w / 2 + 0.26))), -0.02, 0.17, 0.0, h + 0.05, "steel_lt", "shutrail")
        self.on(side, p, a - w / 2 - 0.30, a + w / 2 + 0.30, -0.02, 0.24, h + 0.02, h + 0.55, "steel_lt", "shutbox")

    def pipe(self, side, p, a, z0, z1, m="steel_lt", r=0.13, d=0.18):
        x, y = {"+x": (p + d, a), "-x": (p - d, a), "+y": (a, p + d), "-y": (a, p - d)}[side]
        self.C(x, y, (z0 + z1) / 2, r, z1 - z0, "z", m, verts=10, name="pipe")

    def ventilator(self, x, y, z, r=0.55, h=0.9):
        """丸い換気塔（首・笠）。"""
        self.C(x, y, z + h * 0.35, r * 0.72, h * 0.8, "z", "steel_lt", name="vneck")
        self.C(x, y, z + h * 0.86, r * 1.15, h * 0.22, "z", "coping", name="vcap")
        if self.winter:
            self.C(x, y, z + h * 1.03, r * 1.02, h * 0.14, "z", "snow", name="vsnow")

    # ---- 中の物（-x の壁ぎわ。口から見えるのは入口の近くだけ） ----
    def inside(self, top, w=12.3, y0=-12.3, y1=12.3, bays=5, power=6.0, bench=True, windows=True, lights=True, crane=True, back=None):
        """奥の 2 面の壁の内側: 腰の塗り分け・柱・はり・窓・灯り・配管・工具の板と作業台・棚・標識。top = 天井の高さ。"""
        self.at("far")
        faces = [("+x", -w, y0, y1, bays, True), ("+y" if self.near else "-y", y0 if self.near else y1, -w, w, bays, self.near)]
        for k, (side, p, a0, a1, n, full) in enumerate(faces):
            e = 0.03 * k
            opening = not self.near and k == 1            # 入口の壁の内側（口を開ける）
            if k == 1 and back is not None:   # 奥の壁の内側の、+x の側の端
                a1, n = back, max(1, round(n * (back - a0) / (a1 - a0)))
            spans = [(a0, a1)] if not opening else [(a0, -self.door_half - 0.05), (self.door_half + 0.05, a1)]
            for s0, s1 in spans:
                self.on(side, p, s0, s1, 0.0, 0.05 + e, 0.0, top, "inner", "innerface")
                self.on(side, p, s0 + 0.012, s1 - 0.012, 0.0, 0.11 + e, 0.0, 1.9, "dado", "dado")
                self.on(side, p, s0 + 0.024, s1 - 0.024, 0.0, 0.15 + e, 1.9, 2.1, "yellow", "dadoline")
            if opening and top > self.door_h + 0.1:
                self.on(side, p, -self.door_half - 0.05, self.door_half + 0.05, 0.0, 0.05 + e, self.door_h + 0.05, top, "inner", "innerlintel")
            step = (a1 - a0) / n
            for i in range(n + 1):
                a = min(a1 - 0.3, max(a0 + 0.3, a0 + step * i))
                if opening and abs(a) < self.door_half + 0.4:
                    continue
                self.on(side, p, a - 0.24, a + 0.24, 0.0, 0.425, 0.0, top - 0.015, "steel_lt", "column")
                self.on(side, p, a - 0.30, a + 0.30, 0.02, 0.50, 0.0, 0.9, "yellow", "columnfoot")
            for s0, s1 in ((a, b) for a, b in spans if b - a > 1.5):
                if crane:                                  # 天井クレーンの走るはり
                    self.on(side, p, s0 + 0.5, s1 - 0.5, 0.03, 0.62, top - 1.30 + e, top - 0.86 + e, "orange", "craneway")
                self.on(side, p, s0 + 0.5, s1 - 0.5, 0.05, 0.30, top - 1.72, top - 1.50, "steel", "duct")
            for i in range(n):
                a = a0 + step * (i + 0.5)
                if opening and abs(a) < self.door_half + step / 2:
                    continue
                if windows and top > 6.5:
                    self.window(side, p + (0.06 + e if side[0] == "+" else -0.06 - e), a, 3.35, step - 2.0, min(2.6, top - 5.6), 3, 2, frame="coping")
                self.on(side, p, a - 0.9, a + 0.9, 0.55, 0.85, 2.72, 2.90, "lampglass", "tube")
        if lights:
            self.lights([(-7.5, -7.5), (-7.5, 0.5), (-7.5, y1 - 4.3), (2.0, -8.0)], 3.0, top - 0.25, power)
        if bench:
            self.bench_row(-w + 0.45, 3.0)

    def bench_row(self, x, y):
        """入口の近くの作業台・工具の板・引き出し・ドラム缶・消火器の標識。x は壁の際。"""
        B = self.B
        B(x, x + 1.5, y, y + 4.4, 0.95, 1.15, "wood", name="benchtop")
        for a in (y + 0.2, y + 2.1, y + 4.0):
            B(x + 0.1, x + 1.4, a - 0.12, a + 0.12, 0.02, 0.95, "steel", name="benchleg")
        B(x + 0.2, x + 1.3, y + 0.5, y + 1.7, 0.10, 0.9, "red", name="drawer")
        B(x + 0.3, x + 0.9, y + 2.4, y + 3.1, 1.15, 1.65, "blue", name="vise")
        B(x + 0.5, x + 1.1, y + 0.6, y + 1.3, 1.15, 1.5, "yellow", name="toolbox")
        self.on("+x", x - 0.42, y - 0.1, y + 4.4, 0.05, 0.20, 1.5, 2.9, "wood", "toolboard")
        for i, (h, m) in enumerate(((0.9, "steel"), (0.6, "red"), (1.0, "steel_lt"), (0.7, "steel"), (0.9, "yellow"))):
            self.on("+x", x - 0.42, y + 0.25 + i * 0.85, y + 0.55 + i * 0.85, 0.18, 0.30, 2.75 - h, 2.75, m, "tool")

    def drums(self, x, y, ms=("blue", "red", "blue"), dx=0.0, dy=1.15):
        for i, m in enumerate(ms):
            self.C(x + dx * i, y + dy * i, 0.62, 0.5, 1.2, "z", m, name="drum")
            self.C(x + dx * i, y + dy * i, 1.23, 0.42, 0.06, "z", "steel_lt", name="drumtop")

    def wheelset(self, x, y, axis="x", r=0.62):
        """輪軸（車輪 2 つと軸）。"""
        for s in (-0.75, 0.75):
            p = (x + s, y) if axis == "x" else (x, y + s)
            self.C(p[0], p[1], r, r, 0.22, axis, "iron", verts=20, name="wheel")
            self.C(p[0] + (0.03 if axis == "x" else 0), p[1] + (0.03 if axis == "y" else 0), r, r * 0.62, 0.24, axis, "rust", verts=16, name="wheelc")
        self.C(x, y, r, 0.13, 2.0, axis, "steel_lt", verts=10, name="axle")

    # ---- 屋根の雪 ----
    def cap_many(self, rects, z, t=0.22):
        for x0, x1, y0, y1 in rects:
            self.cap(x0, x1, y0, y1, z, t)


def slope_roof(sc, name, x_eave, z_eave, x_ridge, z_ridge, y0, y1, m, thick=0.20, period=0.8, amp=0.10, snow=0.16, snow_in=0.10):
    """棟が y の向きの、傾いた屋根 1 枚（板 + 波板）。雪の変種では、上に雪の板を載せる（両端は snow_in だけ内。妻の壁に突き当てるときは負にする）。"""
    s = 1 if x_ridge > x_eave else -1
    dx, dz = abs(x_ridge - x_eave), z_ridge - z_eave
    ln = math.hypot(dx, dz)
    nx, nz = -s * dz / ln, dx / ln
    if nz < 0:
        nx, nz = -nx, -nz

    def quad(n0, n1, e0, e1, ya, yb, mm, nm):
        ux, uz = s * dx / ln, dz / ln
        pts = [(x_eave + ux * e0 + nx * n0, z_eave + uz * e0 + nz * n0), (x_eave + ux * (ln - e1) + nx * n0, z_eave + uz * (ln - e1) + nz * n0),
               (x_eave + ux * (ln - e1) + nx * n1, z_eave + uz * (ln - e1) + nz * n1), (x_eave + ux * e0 + nx * n1, z_eave + uz * e0 + nz * n1)]
        return extrude_xz(sc, nm, pts, ya, yb, mm)
    quad(-thick, 0.0, 0.0, 0.0, y0, y1, m, name)
    corrugated(name + "sheet", sc.P, (x_eave, y0 + 0.02, z_eave), (0, 1, 0), (s * dx / ln, 0, dz / ln), (nx, 0, nz), y1 - y0 - 0.04, ln, period, amp,
               sc.M[m], base=0.015)
    if sc.winter and snow:
        o = quad(0.02, amp + snow, 0.12, 0.05, y0 + snow_in, y1 - snow_in, "snow", name + "snow")
        md = o.modifiers.new("b", "BEVEL")
        md.width, md.segments, md.limit_method = 0.10, 2, "ANGLE"
    return quad


_JAW = [(0.17, 0.42), (0.44, 0.62), (0.44, 1.02), (0.20, 1.12), (0.20, 0.80), (-0.20, 0.80), (-0.20, 1.12), (-0.44, 1.02), (-0.44, 0.62), (-0.17, 0.42)]
WRENCH = _JAW + [(-x, -y) for x, y in _JAW]


def wrench(sc, side, p, a, z, s, m="dark", d0=0.0, d1=0.06, turn=math.radians(40)):
    """整備の印（スパナ）。左右対称の形を turn だけ傾ける。"""
    c, si = math.cos(turn), math.sin(turn)
    pts = [(x * s, y * s) for x, y in WRENCH]
    pts = [(x * c + y * si, -x * si + y * c) for x, y in pts]
    if side == "+x":
        return extrude_yz(sc, "wrench", [(a + x, z + y) for x, y in pts], p + d0, p + d1, m)
    e = (p + d0, p + d1) if side == "+y" else (p - d1, p - d0)
    return extrude_xz(sc, "wrench", [(a + x, z + y) for x, y in pts], *e, m)


def ellipse(cx, cz, rx, rz, a0, a1, n=20):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cz + rz * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def arched_window(sc, side, p, a, z, w, h, frame="coping", bars=2, rim="stone", lit=False):
    """半円の頭の窓（縁の輪・ガラス・桟）。h は起点（矩形の所）の高さ。lit = 上の段が夜に灯る。"""
    r = w / 2

    def ex(name, pts, d0, d1, m):
        if side == "+x":
            return extrude_yz(sc, name, [(a + x, zz) for x, zz in pts], p + d0, p + d1, m)
        if side == "+y":
            return extrude_xz(sc, name, [(a + x, zz) for x, zz in pts], p + d0, p + d1, m)
        return extrude_xz(sc, name, [(a + x, zz) for x, zz in pts], p - d1, p - d0, m)
    out = [(-r - 0.26, z - 0.02), (r + 0.26, z - 0.02)] + ellipse(0, z + h, r + 0.26, r + 0.26, 0, math.pi, 16)
    ex("archrim", out, -0.05, 0.09, rim)
    ex("archglass", [(-r, z), (r, z)] + [(r, z + h * 0.6), (-r, z + h * 0.6)], 0.0, 0.12, "glass")
    ex("archglass", [(-r, z + h * 0.6), (r, z + h * 0.6)] + ellipse(0, z + h, r, r, 0, math.pi, 16), 0.0, 0.12, "lit" if lit else "glass_hi")
    for i in range(1, bars + 1):
        x = -r + w * i / (bars + 1)
        top = z + h + math.sqrt(max(0.0, r * r - x * x))
        ex("archbar", [(x - 0.055, z), (x + 0.055, z), (x + 0.055, top), (x - 0.055, top)], 0.02, 0.16, frame)
    for zz in (z + h * 0.5, z + h):
        ex("archtran", [(-r + 0.012, zz - 0.055), (r - 0.012, zz - 0.055), (r - 0.012, zz + 0.055), (-r + 0.012, zz + 0.055)], 0.03, 0.15, frame)
    ex("archsill", [(-r - 0.4, z - 0.25), (r + 0.4, z - 0.25), (r + 0.4, z), (-r - 0.4, z)], -0.02, 0.20, rim)


def rake(sc, side, p, pts, d0, d1, w, m, name):
    """折れ線 pts（x, z）に沿う、幅 w の帯（妻の笠石・破風板）。上の縁が pts。"""
    poly = pts + [(x, z - w) for x, z in reversed(pts)]
    if side == "+y":
        return extrude_xz(sc, name, poly, p + d0, p + d1, m)
    return extrude_xz(sc, name, poly, p - d1, p - d0, m)


def roundel(sc, side, p, x, z, r=0.8, mark="wheel"):
    """妻の丸い板（会社の色の補助色。左右対称の車輪・タイヤの印）。"""
    s = 1 if side == "+y" else -1
    y = p + 0.12 * s
    sc.C(x, y, z, r, 0.28, "y", "coping", verts=32, name="roundrim")
    sc.company(sc.C(x, y + 0.05 * s, z, r - 0.17, 0.28, "y", "under", verts=32, name="round"), sub=True, faces=(side,))
    for k, q, m in ((0.52, 0.08, "tyre" if mark == "tyre" else "iron"), (0.30, 0.11, "coping"), (0.13, 0.14, "iron")):
        sc.C(x, y + q * s, z, r * k, 0.28, "y", m, verts=24, name="roundmark")


def cone(sc, x, y, z, r, h, m, name, n=40):
    """円錐（おけの屋根・その雪）。"""
    v = [G(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z) for i in range(n)] + [G(x, y, z + h)]
    o = mesh_obj(name, v, [tuple(range(n))] + [(i, (i + 1) % n, n) for i in range(n)], sc.M[m], sc.P)
    _make_consistent(o)
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 3
