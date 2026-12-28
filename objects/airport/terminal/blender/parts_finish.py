"""空港のターミナル（#1450）の仕上げの部品: 屋根の防水シート・ガラスの映り込み・荷物の口の奥の部屋・車寄せの描き分け・雪の融け跡と吹きだまり。MIT License。bpy の中だけで読み込む。

s は parts_term.Term。座標はモデルの座標（m。parts_term.py）。
"""
import parts_furniture as F
from common import light_mat, mat
from parts import bmat

LIP = 0.12   # 屋根の板を升の端より外へ出す長さ（画面で約 1px）。升の端の画素に、下の妻の壁の色が混ざらないようにする


class Nodes:
    """材質 m の元の色に、位置（モデルの座標。y は表が負）の式を掛ける・混ぜる部品。"""
    def __init__(self, m, P):
        self.N, self.L = m.node_tree.nodes, m.node_tree.links
        self.bsdf = next(n for n in self.N if n.type == "BSDF_PRINCIPLED")
        tc = self.N.new("ShaderNodeTexCoord")
        tc.object = P
        self.co = tc.outputs["Object"]
        sep = self.N.new("ShaderNodeSeparateXYZ")
        self.L.new(self.co, sep.inputs[0])
        self.x = sep.outputs["X"]
        self.y = self.op("MULTIPLY", sep.outputs["Y"], -1.0)

    def op(self, kind, *args):
        n = self.N.new("ShaderNodeMath")
        n.operation = kind
        for i, v in enumerate(args):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.L.new(v, n.inputs[i])
        return n.outputs[0]

    def rng(self, v, a, b, c, d):
        n = self.N.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        self.L.new(v, n.inputs["Value"])
        for k, q in zip(("From Min", "From Max", "To Min", "To Max"), (a, b, c, d)):
            n.inputs[k].default_value = q
        return n.outputs["Result"]

    def noise(self, scale):
        n = self.N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 2
        self.L.new(self.co, n.inputs["Vector"])
        return n.outputs["Fac"]

    def wobble(self, scale, amount):
        return self.op("MULTIPLY", self.op("SUBTRACT", self.noise(scale), 0.5), amount)

    def rect(self, x0, x1, y0, y1):
        """長方形の外への距離（中は負）。"""
        dx = self.op("SUBTRACT", self.op("ABSOLUTE", self.op("SUBTRACT", self.x, (x0 + x1) / 2)), (x1 - x0) / 2)
        dy = self.op("SUBTRACT", self.op("ABSOLUTE", self.op("SUBTRACT", self.y, (y0 + y1) / 2)), (y1 - y0) / 2)
        ax, ay = self.op("MAXIMUM", dx, 0.0), self.op("MAXIMUM", dy, 0.0)
        out = self.op("SQRT", self.op("ADD", self.op("MULTIPLY", ax, ax), self.op("MULTIPLY", ay, ay)))
        return self.op("ADD", out, self.op("MINIMUM", self.op("MAXIMUM", dx, dy), 0.0))

    def least(self, vs):
        out = vs[0]
        for v in vs[1:]:
            out = self.op("MINIMUM", out, v)
        return out

    def _mix(self, blend, fac, b):
        inp = self.bsdf.inputs["Base Color"]
        n = self.N.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", blend
        if isinstance(fac, float):
            n.inputs["Factor"].default_value = fac
        else:
            self.L.new(fac, n.inputs["Factor"])
        if inp.links:
            self.L.new(inp.links[0].from_socket, n.inputs["A"])
        else:
            n.inputs["A"].default_value = inp.default_value
        if isinstance(b, tuple):
            n.inputs["B"].default_value = (*b, 1)
        else:
            self.L.new(b, n.inputs["B"])
        self.L.new(n.outputs["Result"], inp)

    def mul(self, v):
        c = self.N.new("ShaderNodeCombineColor")
        for k in ("Red", "Green", "Blue"):
            self.L.new(v, c.inputs[k])
        self._mix("MULTIPLY", 1.0, c.outputs[0])

    def tint(self, fac, rgb):
        self._mix("MIX", fac, rgb)


# ---- 屋根 ----
WING_DRAINS = ((-4.4, 1.9), (9.4, 9.4))
MAIN_DRAINS = ((-23.6, 9.9), (17.2, 1.6), (24.6, 2.0))
HALL_DRAINS = ((-11.6, 0.2), (0.6, 10.6), (12.2, 10.9))
SHEET = 1.66        # 防水のシート 1 枚の幅


def roofing(name, rgb, P, y0, drains):
    """長い防水のシート: 継ぎ目は建物の長い向きだけ（y0 から SHEET ごと）、排水口のまわりに水のたまり跡の薄い輪。"""
    m = bmat(name, rgb, P, rough=0.95, spec=0.12, noise=(2.2, 0.05), noise2=(0.16, 0.025, 0.34, 0.66))
    q = Nodes(m, P)
    t = q.op("DIVIDE", q.op("SUBTRACT", q.y, y0), SHEET)
    f = q.op("FRACT", t)
    q.mul(q.rng(f, 0.0, 0.17, 0.76, 1.0))
    q.mul(q.rng(q.op("ABSOLUTE", q.op("SUBTRACT", f, 0.90)), 0.02, 0.10, 1.10, 1.0))
    q.mul(q.op("ADD", 0.97, q.op("MULTIPLY", q.op("MODULO", q.op("FLOOR", t), 2.0), 0.06)))
    d = q.op("ADD", q.least([q.rect(x - 1.7, x + 1.5, y - 0.5, y + 0.5) for x, y in drains]), q.wobble(0.55, 3.0))
    q.mul(q.rng(d, 0.5, 1.1, 0.86, 1.0))
    q.mul(q.rng(q.op("ABSOLUTE", q.op("SUBTRACT", d, 1.35)), 0.05, 0.40, 1.12, 1.0))
    return m


def drains(s, pts, z):
    """排水口（冬は雪の下）。"""
    if s.winter:
        return
    for x, y in pts:
        s.drum("drainrim", x, y, z - 0.02, z + 0.05, 0.46, "unit", 16)
        s.drum("drain", x, y, z - 0.02, z + 0.09, 0.29, "hole", 16)


# ---- ガラス ----
GLASS = ((0.0, 0.34, (0.040, 0.066, 0.092)), (0.34, 0.68, (0.068, 0.106, 0.143)), (0.68, 1.0, (0.125, 0.180, 0.228)))   # 下が深く、上が空の色
SKY = (0.172, 0.236, 0.290)
STREAKS = ((0.0, 1.7), (2.2, 0.55))   # 映り込み 1 組の、傾いた 2 本の帯（始まり・幅。窓の枚数）


def clip(poly, lo, hi):
    """(a, z) の凸多角形を a = lo〜hi で切る。"""
    for lim, sg in ((lo, 1), (hi, -1)):
        out = []
        for (a0, z0), (a1, z1) in zip(poly, poly[1:] + poly[:1]):
            i0, i1 = (a0 - lim) * sg >= 0, (a1 - lim) * sg >= 0
            if i0:
                out.append((a0, z0))
            if i0 != i1:
                t = (lim - a0) / (a1 - a0)
                out.append((lim, z0 + (z1 - z0) * t))
        poly = out
        if len(poly) < 3:
            return []
    return poly


def panes(s, side, p, a0, a1, z0, z1, d, lights, sheen):
    """窓の帯のガラス: 続いた 3 段の濃淡と、斜めの空の映り込み（sheen = 組の始まりの窓の番号）。lights = 窓 1 枚ごとの灯りの名前か None。"""
    w, h, lean = (a1 - a0) / len(lights), z1 - z0, (z1 - z0) * 0.55

    def glass(name, rgb, light):
        m = mat(name, rgb, rough=0.15)
        return light_mat(m, light) if light else m

    for i, light in enumerate(lights):
        c0, c1 = a0 + i * w, a0 + (i + 1) * w
        for k, (za, zb, rgb) in enumerate(GLASS):
            s.on(side, p, c0, c1, d - 0.1, d, z0 + h * za, z0 + h * zb, glass(f"t_glass{k}", rgb, light), "pane")
        for first in sheen:
            for off, wide in STREAKS:
                b0 = a0 + (first + off) * w
                b1 = b0 + wide * w
                poly = clip([(b0, z0), (b1, z0), (b1 + lean, z1), (b0 + lean, z1)], c0, c1)
                if poly:
                    q0, q1 = (p + d - 0.05, p + d + 0.012) if side == "+y" else (p - d - 0.012, p - d + 0.05)
                    s.ext("y", poly, q0, q1, glass("t_glasssky", SKY, light), "pane")


# ---- 駐機場の側（荷物） ----
ROOM = 2.6          # 荷物の口の奥の部屋の深さ


def core1(s, x0, x1, base, y0, q, kinds, w):
    """1 階の胴。荷物の口（belt・cart）の所だけ、奥に部屋を空ける。"""
    r = q - ROOM
    s.b(x0, x1, y0, r, 0.0, 4.4, "plaster", name="core1")
    for i, kind in enumerate(kinds):
        a0, a1 = max(x0, base + i * w), min(x1, base + (i + 1) * w)
        for u, v in ((a0, a0 + 0.35), (a1 - 0.35, a1)) if kind in ("belt", "cart") else ((a0, a1),):
            s.b(u, v, r, q, 0.0, 4.4, "plaster", name="core1")


def bag_room(s, a0, a1, kind, z1, q, lit):
    """荷物の口と、その奥の部屋（床・奥の壁・横の壁）。荷とベルトは口の手前だけに置き、夜に光る奥の壁と床を隠さない。"""
    c = (a0 + a1) / 2
    back = light_mat(s.m["rback"], "warm") if lit else "rback"
    floor = light_mat(s.m["rfloor"], "warm_dim") if lit else "rfloor"
    s.b(a0 + 0.35, a1 - 0.35, q - ROOM - 0.05, q - ROOM + 0.05, 0.0, 4.2, back, name="roomback")
    for u in (a0 + 0.33, a1 - 0.40):                     # 斜めに見えるのは、ほとんどが横の壁
        s.b(u, u + 0.07, q - ROOM, q, 0.0, 4.2, back, name="roomside")
    s.b(a0 + 0.35, a1 - 0.35, q - ROOM, q + 0.02, 0.0, 0.06, floor, name="roomfloor")
    s.on("+y", q, a0 + 0.3, a1 - 0.3, -0.3, 0.05, z1 - 0.75, z1, "unit2", "lintel")
    for x in (a0 + 0.3, a1 - 0.52):
        s.on("+y", q, x, x + 0.22, 0.0, 0.16, 0.0, z1 - 0.75, "safety", "guard")
    if kind == "belt":
        s.b(c - 0.75, c + 0.75, q, q + 1.55, 0.35, 0.72, "unit2", name="beltbody")
        s.b(c - 0.55, c + 0.55, q, q + 1.57, 0.72, 0.78, "belt", name="belt")
        for y, m, dx in ((q + 0.5, "case1", -0.1), (q + 1.15, "case2", 0.12)):
            s.b(c + dx - 0.36, c + dx + 0.36, y - 0.22, y + 0.22, 0.78, 1.26, m, name="case")
    else:
        cart(s, c, q + 0.45)


def cart(s, c, y):
    """荷物の台車（黄色）。"""
    s.b(c - 1.0, c + 1.0, y, y + 1.0, 0.38, 0.55, "safety", name="cartbed")
    for x in (c - 0.95, c + 0.83):
        s.b(x, x + 0.12, y, y + 1.0, 0.55, 1.5, "safety", name="cartend")
    for i, x in enumerate((c - 0.52, c + 0.03, c + 0.55)):
        s.b(x - 0.25, x + 0.25, y + 0.15, y + 0.85, 0.55, 1.05 + 0.22 * (i % 2), ("case1", "case2", "blue")[i], name="case")


def uld(s, c, y):
    """航空のコンテナ（銀の箱。下の角を落とした形）。"""
    s.b(c - 1.0, c + 1.0, y - 0.6, y + 0.6, 0.12, 0.30, "ulddark", name="dolly")
    s.ext("y", [(c - 0.72, 0.3), (c + 0.98, 0.3), (c + 0.98, 1.85), (c - 0.98, 1.85), (c - 0.98, 0.75)], y - 0.58, y + 0.58, "uld", "uld")
    s.b(c - 0.03, c + 0.05, y + 0.56, y + 0.62, 0.35, 1.8, "ulddark", name="uldseam")


def half_roll(s, a0, a1, z1, q, load):
    """半分上げた巻き上げの戸の下に、暗い中と荷（load = cart か uld）。"""
    s.on("+y", q, a0 + 0.35, a1 - 0.35, 0.0, 0.08, 0.0, z1 - 0.55, "hole", "rollhole")
    z = 2.0
    while z < z1 - 0.9:
        s.on("+y", q, a0 + 0.5, a1 - 0.5, 0.05, 0.2, z, z + 0.36, "roller", "slat")
        z += 0.48
    s.on("+y", q, a0 + 0.3, a1 - 0.3, 0.0, 0.34, z1 - 0.62, z1 - 0.2, "unit2", "rollbox")
    if load == "uld":
        uld(s, (a0 + a1) / 2, q + 0.75)
    else:
        cart(s, (a0 + a1) / 2, q + 0.4)


# ---- 車寄せ ----
def front_ground(s, walk0, lane0, lane1, crossings):
    """車寄せの描き分け: 両側の側溝の帯・縁石ぎわの濃い帯・停める所の枠（冬は枠が雪の下）。"""
    W = s.half
    s.flat(-W, W, lane0 - 0.55, lane0, 0.03, "gutter")
    s.flat(-W, W, lane1, lane1 + 0.55, 0.03, "gutter")
    s.flat(-W, W, walk0 + 0.05, walk0 + 0.75, 0.172, "walkband")
    if s.winter:
        return
    for i in range(round(2 * W / 6.6)):
        x = -W + 3.3 + 6.6 * i
        if all(abs(x - c) > 2.6 for c in crossings):
            s.flat(x - 0.12, x + 0.12, lane0 - 2.5, lane0 - 0.55, 0.034, "stripe")
    cuts = sorted(crossings)
    for a, b in zip([-W] + [c + 2.2 for c in cuts], [c - 2.2 for c in cuts] + [W]):
        s.flat(a, b, lane0 - 2.7, lane0 - 2.46, 0.034, "stripe")


# ---- 材質 ----
def materials(s):
    P = s.P
    out = dict(
        deckA=roofing("t_deckA", (0.245, 0.255, 0.265), P, -0.45, WING_DRAINS if s.half < 20 else MAIN_DRAINS),
        hallA=roofing("t_hallA", (0.385, 0.395, 0.40), P, -4.3, HALL_DRAINS),
        lane=bmat("t_lane", (0.185, 0.186, 0.185), P, rough=0.95, spec=0.12, noise=(2.2, 0.05), noise2=(0.22, 0.03, 0.35, 0.65)),
        gutter=bmat("t_gutter", (0.40, 0.395, 0.365), P, rough=0.95, noise=(2.0, 0.04)),
        walkband=bmat("t_walkband", (0.325, 0.290, 0.240), P, rough=0.95, noise=(2.0, 0.05)),
        twalk=F.ground("t_walk", (0.47, 0.455, 0.415), P, panel=(3.3, 1.65), var=0.035, joint=0.70, noise_=(2.0, 0.03), big=0.02),
        rback=mat("t_rback", (0.115, 0.112, 0.105), rough=0.9), rfloor=mat("t_rfloor", (0.17, 0.168, 0.155), rough=0.9),
        uld=mat("t_uld", (0.44, 0.46, 0.47), rough=0.5), ulddark=mat("t_ulddark", (0.20, 0.215, 0.225), rough=0.6),
    )
    if s.winter:
        for key in ("twalk", "walkband"):
            F.snowy(out[key], P, 0.55, scale=0.35, bare=0.95, band=(0.46, 0.60))
        for key in ("snowdeck", "snowhall"):             # 屋根の雪（融け跡は、設備を置き終えてから melt で足す）
            out[key] = s.m["snow"].copy()
            out[key].name = "t_" + key
    return out


# ---- 雪 ----
MELT = {"ahu": 0.55, "sky": 0.35, "duct": 0.1, "hatch": 0.0, "vent": 0.0}   # 設備の種類 → 融け跡の広がり（m）


def melt(s):
    """屋根の雪の融け跡: 設備の周りだけ濡れた屋根が出て、縁がなだらかに沈む。"""
    if not s.winter:
        return
    for key, hall in (("snowdeck", False), ("snowhall", True)):
        units = [u for u in s.units if (u[4] > 10) == hall]
        if not units:
            continue
        q = Nodes(s.m[key], s.P)
        d = q.op("ADD", q.least([q.op("SUBTRACT", q.rect(*u[:4]), MELT[u[5]]) for u in units]), q.wobble(0.9, 1.1))
        q.mul(q.rng(d, 0.15, 1.3, 0.84, 1.0))
        q.tint(q.rng(d, 0.05, 0.38, 0.92, 0.0), (0.21, 0.225, 0.245))


def drift(s, x0, x1, y0, y1, z, top, ends=()):
    """パラペット際の吹きだまり（長い向きに同じ断面。升の継ぎ目でつながる）。y0 = 表の側のパラペットの内側、y1 = 裏の側。ends = 升の端の側（deck と同じ）。"""
    if not s.winter:
        return
    lo, hi = x0 + (0.3 if -1 in ends else 0), x1 - (0.3 if 1 in ends else 0)
    for p, sg in ((y0, 1), (y1, -1)):
        poly = [(p, z - 0.02)] + [(p + sg * a, h) for a, h in ((0.0, top - 0.24), (0.5, top - 0.27), (1.1, z + 0.09), (1.8, z + 0.02), (2.2, z - 0.02))]
        s.ext("x", poly, lo, hi, "snow", "drift")
        if -1 in ends:
            s.end(lambda: s.ext("x", poly, x0 - LIP, lo, "snow", "driftend"))
        if 1 in ends:
            s.end(lambda: s.ext("x", poly, hi, x1 + LIP, "snow", "driftend"))
