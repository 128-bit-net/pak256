"""モノレールの桁と門の、精細な部品（Blender の中で使う。#942）。MIT License。

AMI の monorail_parts の部品を、pak256 の部品に差し替える。桁の幅・高さ・位置、門の位置、車両が乗る高さは AMI と同じ値を使う。
高架の桁は側面のくぼみと継ぎ目の鋼の板を持ち、地上（とトンネルの中）の桁は平らな側面で、受け台に載る。
走行の帯・電車線・型枠の跡・桁の継ぎ目は同じで、地上と高架の境でつながる。
"""
import math

import bpy
from mathutils import Vector

from ami_way_concrete import concrete, snowed

# 桁の継ぎ目: 升の南・東の辺から、門の柱の太さの半分だけ内側（門の真上）。升 1 つに 1 か所 = 26.4m おき
CHAMFER = 0.05       # 桁の上の角の面取り
PANEL = 10 / 6       # 型枠 1 枚の長さ（4.4m）
RAIL_DROP = 0.40     # 電車線の中心の、桁の上面からの下がり（地上・高架で同じ。境でつながる）
RAIL_H, RAIL_OUT = 0.12, 0.07  # 電車線の高さ・桁の外の面からの出（約 2px・1px）。くぼみのある高架でも同じ位置
RAIL_END = 0.30      # 線路の終わりで、電車線を桁の端の手前で止める長さ
WAIST = 0.10         # 高架の桁の側面のくぼみの深さ
SUPPORTS = 6         # 電車線の支えの数（升の直線 1 つあたり。4.4m おき。型枠の継ぎ目と半分ずらす）
PAD_H = 0.15         # 地上の桁の受け台の高さ
SNOW = (0.92, 0.94, 0.97)


def shadow_only():
    """カメラには写らず、影だけを落とす材質"""
    m = bpy.data.materials.get("pak256_mono_shadow")
    if m is None:
        m = bpy.data.materials.new("pak256_mono_shadow")
        m.use_nodes = True
        nt = m.node_tree
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(nt.nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"], mix.inputs[0])
        nt.links.new(next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").outputs[0], mix.inputs[1])
        nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
    return m


def _inside(path, half):
    """経路のうちタイルの中の部分の (点, 向き) を、道のりの割合 0〜1 から返す関数と、その長さ。"""
    segs = []
    for a, b in zip(path, path[1:]):
        a, b = Vector((a.x, a.y)), Vector((b.x, b.y))
        d, t0, t1 = b - a, 0.0, 1.0
        for i in (0, 1):
            for s in (1, -1):
                p, q = s * d[i], half - s * a[i]
                if abs(p) < 1e-9:
                    if q < -1e-6:
                        t1 = -1.0
                elif p > 0:
                    t1 = min(t1, q / p)
                else:
                    t0 = max(t0, q / p)
        if t1 - t0 > 1e-6:
            segs.append((a + d * t0, a + d * t1))
    total = sum((b - a).length for a, b in segs)

    def at(f):
        left = f * total
        for a, b in segs:
            n = (b - a).length
            if left <= n + 1e-6:
                return a + (b - a) * (left / n), (b - a).normalized()
            left -= n
        a, b = segs[-1]
        return b, (b - a).normalized()
    return at, total


class Mono:
    """部品と材質を作る。parts は AMI の sheetlib.monorail_parts、elevated は高架か、beam_k・pier_k は桁と柱の明るさの倍率。"""

    def __init__(self, parts, elevated, beam_k, pier_k):
        self.p, self.elevated, self.tag = parts, elevated, "elev" if elevated else "ground"
        self.bottom = parts.MONO_BEAM_TOP - parts.MONO_ELEV_BEAM_D if elevated else 0.0
        self.top = parts.MONO_BEAM_TOP
        self.half = parts.MONO_BEAM_W / 2
        self.post = parts.MONO_GATE_POST
        self.ground = -parts.ELEV_STEPS * parts.H
        # AMI の色の明るさのまま、赤と緑をそろえ、青を少しだけ下げた灰（AMI の MONO_TINT は赤が緑より 4% 上で、8 段で割れた）
        self.beam_rgb = tuple(parts.MONO_BEAM_RGB[1] * beam_k * t for t in (1.0, 1.0, 0.90))
        self.pier_rgb = tuple(parts.MONO_PIER_RGB[1] * pier_k * t for t in (1.0, 1.0, 0.88))

    # ---------------------------------------------------------------- 材質
    def joint(self):
        j = dict(inset=self.post / 2, width=0.11, dark=0.62, dirt=0.13, reach=0.9)
        if self.elevated:
            j.update(plate=0.36, plate_k=0.66, dark=0.70)
        return j

    def beam_material(self):
        bottom, top = self.bottom, self.top
        # 高さごとの明暗: 上の角のすぐ下は明るく、下の縁へ行くほど少し暗い（地上は地際の土の汚れ）
        if self.elevated:
            bands = [(bottom, 0.80), (bottom + 0.14, 0.92), (bottom + 0.6, 0.98), (top, 1.03)]
        else:
            bands = [(0.0, 0.66), (0.14, 0.88), (0.35, 1.0), (top, 1.03)]
        return concrete(f"pak256_mono_beam_{self.tag}", self.beam_rgb, cloud=0.05, panel=dict(length=PANEL, tone=0.04, line=0.12, width=0.08),
                        bands=bands, joint=self.joint(), streak=dict(top=top, length=1.1, dark=0.14, scale=2.2, cover=0.3))

    def top_material(self):
        return concrete(f"pak256_mono_top_{self.tag}", tuple(v * 1.02 for v in self.beam_rgb), cloud=0.05, joint=self.joint())

    def run_material(self):
        # ゴムのタイヤが通る帯。桁の上面より少し暗い
        return concrete(f"pak256_mono_run_{self.tag}", tuple(v * 0.80 for v in self.beam_rgb), cloud=0.06, joint=self.joint())

    def pier_material(self):
        g = self.ground
        bands = [(g - self.p.PIER_FOOT, 0.62), (g + 0.4, 0.82), (g + 1.6, 0.98), (g + 2.7, 1.04), (g + 3.2, 1.0)]
        third = (self.p.MONO_GATE_BEAM_BOT) / 3
        return concrete(f"pak256_mono_pier_{self.tag}", self.pier_rgb, cloud=0.035, bands=bands,
                        lifts=(g + third, g + 2 * third), lift_dark=0.16,
                        panel=dict(length=PANEL, tone=0.04, line=0.20, width=0.09, at=PANEL / 2))

    def seat_material(self):
        # 桁受け・基礎・受け台: 桁と柱の間の明るさ
        rgb = tuple((a + 2 * b) / 3 for a, b in zip(self.beam_rgb, self.pier_rgb))
        return concrete(f"pak256_mono_seat_{self.tag}", rgb, cloud=0.05)

    # ---------------------------------------------------------------- 桁
    def section(self, k):
        """桁の断面。外の幅と上下の高さは AMI の桁と同じ"""
        w, t, c, bottom = self.half * k, self.top, CHAMFER, self.bottom
        right = [(w, bottom + c), (w, t - c), (w - c * k, t)]
        if self.elevated:
            # 側面の中ほどのくぼみ（案内輪が走る上の帯と、下の帯の間）。上の縁の下は、電車線の裏までなだらかに引っ込める
            # （急に引っ込めると、手前へ下る坂で縁の下の影が見え、電車線が二重に見える）
            d, low = WAIST * k, bottom + 0.1
            right = [(w, bottom + c), (w, low), (w - d, low + 0.05), (w - d, t - RAIL_DROP - 0.02), (w, t - 0.15), (w, t - c), (w - c * k, t)]
        right = [(w - c * k, bottom)] + right
        return right + [(-u, z) for u, z in reversed(right)]

    def beam(self, path, k):
        return self.p.sweep(path, self.section(k))

    def bulkhead(self, path, k):
        """升の辺で切った桁の口を、辺のすぐ内側でふさぐ板（AMI は切り口の面を取るので、隣に桁が無いと中が見える）。隣に桁があれば隠れる"""
        at, total = _inside(path, self.p.TILE / 2)
        edge, geo = self.p.TILE / 2, []
        for q, d in (at(0.0), at(1.0)):
            o = next((v for v in (Vector((1, 0)), Vector((-1, 0)), Vector((0, 1)), Vector((0, -1))) if abs(q.dot(v) - edge) < 1e-3), None)
            if o is None:  # 升の中で終わる端は、sweep が閉じている
                continue
            n, ring = Vector((d.y, -d.x)), self.section(k)
            verts = []
            for back in (0.02, 0.10):
                for u, z in ring:
                    u, z = u * 0.98, min(max(z, self.bottom + 0.01), self.top - 0.005)
                    s = (-back - u * n.dot(o)) / d.dot(o)
                    p = q + n * u + d * s
                    verts.append(Vector((p.x, p.y, z)))
            m = len(ring)
            geo.append((verts, [tuple(range(m))[::-1], tuple(range(m, 2 * m))] + [(i, (i + 1) % m, (i + 1) % m + m, i + m) for i in range(m)]))
        return self.p.merge(geo) if geo else None

    def slab(self, half, z0, z1):
        def shape(path, k):
            u = half * k
            return self.p.sweep(path, [(-u, z0), (u, z0), (u, z1), (-u, z1)])
        return shape

    def strips(self, u0, u1, z0, z1):
        """桁の両側に沿う細い棒（横位置 u0〜u1）。"""
        def shape(path, k):
            # 桁の側面からの出は、斜めでも同じ（幅の倍率は桁の半幅にだけ掛ける）
            w = self.half * k - self.half
            path = self.short_of_end(path)
            return self.p.merge([self.p.sweep(path, [(s * (a + w), z) for a, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))][::s])
                                 for s in (1, -1)])
        return shape

    def short_of_end(self, path, back=RAIL_END):
        """線路の終わり（升の中か辺ちょうどで止まる端）では、back だけ手前で止めた経路。隣へ続く端は升の外まで延びているので、そのまま"""
        path = list(path)
        for i, j in ((0, 1), (-1, -2)):
            a, b = path[i], path[j]
            if max(abs(a.x), abs(a.y)) < self.p.TILE / 2 + 1e-3 and (b - a).length > 2 * back:
                path[i] = a + (b - a).normalized() * back
        return path

    def blocks(self, spots, length, u0, u1, z0, z1):
        """経路に沿って並ぶ箱を、桁の両側に置く。spots(道のり) は道のりの割合の一覧"""
        def shape(path, k):
            at, total = _inside(path, self.p.TILE / 2)
            if total < 0.5:
                return None
            w = self.half * k - self.half
            geo = []
            for f in spots(total):
                q, d = at(f)
                t = Vector((-d.y, d.x))
                for s in (1, -1) if u0 > 0 else (1,):
                    c = q + t * (s * ((u0 + u1) / 2 + w)) if u0 > 0 else q
                    geo.append(self.p.box(c.x, c.y, (z0 + z1) / 2, length, u1 - u0, z1 - z0, rot=math.atan2(d.y, d.x)))
            return self.p.merge(geo)
        return shape

    def track_parts(self):
        Part, top, bottom, half = self.p.Part, self.top, self.bottom, self.half
        thick = self.p.MONO_TOP_T
        z = top - RAIL_DROP
        face = half - (WAIST if self.elevated else 0.0)
        # 桁は升の辺で切るので、辺のそばの桁受け・受け台に隣の升の桁の影が落ちず、明るい点が残る。升の外まで延ばした、影だけの桁を足す。
        # くぼみの中へはみ出すと、くぼみに影が落ちるので、くぼみより内側にする
        w, i = face - 0.04, 0.04

        def shadow(path, k):
            right = [(w * k, bottom + i), (w * k, top - i)]
            if self.elevated:  # 上の縁の張り出しも延ばす。無いと、下の縁の光が升の辺のそばだけ強くなる
                lip = (half - 0.03) * k
                right[1:1] = [(w * k, top - RAIL_DROP), (lip, top - 0.17), (lip, top - 0.08)]
            # 線路の終わりでは少し手前で止める（端の面が桁の端と重なると、影の筋が出る）
            return self.p.sweep(self.short_of_end(path, 0.08), right + [(-u, z) for u, z in reversed(right)])

        def supports(total):
            n = max(1, round(SUPPORTS * total / self.p.TILE))
            return [(j + 0.5) / n for j in range(n)]

        made = [("mono_beam", self.beam_material(), self.beam),
                ("mono_bulkhead", concrete(f"pak256_mono_bulkhead_{self.tag}", tuple(v * 0.9 for v in self.beam_rgb), cloud=0.03), self.bulkhead),
                ("mono_top", self.top_material(), self.slab(half - CHAMFER, top, top + thick)),
                ("mono_run", self.run_material(), self.slab(half * 0.56, top + 0.01, top + thick + 0.005)),
                ("mono_rail", ("pak256_mono_rail", (0.075, 0.075, 0.075), 0.6),
                 self.strips(half + 0.01, half + RAIL_OUT, z - RAIL_H / 2, z + RAIL_H / 2)),
                ("mono_bracket", ("pak256_mono_bracket", (0.17, 0.17, 0.16), 0.7),
                 self.blocks(supports, 0.14, face - 0.03, half + RAIL_OUT - 0.015, z - 0.19, z + 0.13))]
        if not self.elevated:
            # 地上の受け台: 升の辺（継ぎ目の下）と、その間の 2 か所
            made.append(("mono_pad", self.seat_material(),
                         self.blocks(lambda total: (0.0, 1 / 3, 2 / 3, 1.0), 0.75, -(half + 0.24), half + 0.24, 0.0, PAD_H)))
        # 試し（#1000）: 地上の行き止まりは、AMI の車止め（AMI #1148）と同じ所まで桁を延ばす
        end = (lambda s: s) if self.elevated else __import__("sheetlib.track_parts", fromlist=["x"]).to_end_wall_shape
        out = [Part(name, "rail", "bed", material, end(shape), tall=True, thin=True) for name, material, shape in made]
        return tuple(out) + (Part("mono_shadow", "rail", "bed", shadow_only, end(shadow), tall=True, thin=True, solid=True),)

    # ---------------------------------------------------------------- 門
    def gate_geometry(self, c, o, z_beam):
        """門 1 つの形（AMI の _gate_geometry の代わり。脚の位置・太さ・梁の高さは同じで、隅にハンチを足す）"""
        p, h = self.p, 0.42
        top, beam_bot, post_bot = z_beam + p.MONO_ARM_EMBED, self.ground + p.MONO_GATE_BEAM_BOT, self.ground - p.PIER_FOOT
        a = self.inner(o)
        b = a + self.post
        left = [(-b, post_bot), (-a, post_bot), (-a, beam_bot - h), (-a + h, beam_bot)]
        shape = left + [(-u, z) for u, z in reversed(left)] + [(b, top), (-b, top)]
        o, t, c = Vector((o.x, o.y, 0)), Vector((-o.y, o.x, 0)), Vector((c.x, c.y, 0))
        n = len(shape)
        verts = [c + o * (s * self.post / 2) + t * u + Vector((0, 0, z)) for s in (-1, 1) for u, z in shape]
        faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
        return verts, faces

    def inner(self, o):
        return self.p.MONO_GATE_INNER_DIAG if abs(o.x) > 0.1 and abs(o.y) > 0.1 else self.p.MONO_GATE_INNER

    def _boxes(self, c, o, items):
        """門の座標（奥行き = 内向き, 横, 高さ）の箱を世界に置く。奥行き 0 は門の外の面（升の辺）"""
        t = Vector((-o.y, o.x))
        face = c + o * (self.post / 2)
        geo = []
        for (d0, d1), (u0, u1), (z0, z1) in items:
            q = face - o * ((d0 + d1) / 2) + t * ((u0 + u1) / 2)
            geo.append(self.p.box(q.x, q.y, (z0 + z1) / 2, d1 - d0, u1 - u0, z1 - z0, rot=math.atan2(o.y, o.x)))
        return self.p.merge(geo)

    def seat(self, c, o, z_beam):
        """桁受け: 梁の上で桁を下から受ける台。桁の両側へ張り出す"""
        w, bot = self.half, self.ground + self.p.MONO_GATE_BEAM_BOT
        return self._boxes(c, o, [((-0.01, self.post + 0.12), (-w - 0.44, w + 0.44), (bot - 0.10, z_beam + self.p.MONO_ARM_EMBED + 0.04))])

    def foot(self, c, o, z_beam):
        """柱の足元の基礎。下端は柱と同じ（地面より PIER_FOOT 下。画面ではここまで見える）。横は升の外へ出さない"""
        a = self.inner(o)
        side = (a - 0.12, a + self.post + 0.10)
        z = (self.ground - self.p.PIER_FOOT, self.ground - 0.02)
        return self._boxes(c, o, [((-0.01, self.post + 0.14), side, z), ((-0.01, self.post + 0.14), (-side[1], -side[0]), z)])

    def gate_fills(self):
        """門に足す部品の (名前, 材質, 形)"""
        seat = self.seat_material()
        return (("mono_gate_seat", seat, self.seat), ("mono_gate_foot", seat, self.foot)) if self.elevated else ()

    # ---------------------------------------------------------------- 描き分けへ入れる
    def apply(self, profile):
        """profile の部品と雪の材質を差し替える。門の部品は mono_gate_edges（ami_way_blender.py）が gate_fills を呼んで足す。"""
        p = self.p
        pier, seat = self.pier_material(), self.seat_material()
        profile["track_parts"] = self.track_parts()
        names = tuple(x.name for x in profile["track_parts"])
        profile["junction_no_shadow"] = names
        snow = {"mono_top": ("mono_snow", SNOW, 0.9), "mono_run": ("pak256_mono_snow_run", (0.74, 0.76, 0.79), 0.9),
                "mono_gate_pier": snowed(pier, f"pak256_mono_pier_snow_{self.tag}")}
        snow.update({n: snowed(seat, f"pak256_mono_seat_snow_{self.tag}") for n in ("mono_gate_seat", "mono_gate_foot")})
        snow["mono_pad"] = snowed(seat, "pak256_mono_pad_snow", glow=0.2)
        profile["snow_skin"] = snow
        profile["skin"] = {}
        p._M_MONO_PIER = pier
        p._gate_geometry = self.gate_geometry
