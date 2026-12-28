"""駅前広場の部品（#1302）の舗装の面と、その上の物。MIT License。bpy の中だけで読み込む。

- 部品（街灯・ベンチ・植え込みの株・材質）は駅舎と同じ物（station_houses/blender/parts_house_station.py の House）を使う。
- 舗装の面（paving）は親の下に置かず、ゲームの座標のまま描く。升の辺が目地に当たり、向きが違う升・種類の違う升とも、目地と帯がつながる。
- 平板ごとの明るさは種類と向きで変える（色が替わるのは目地の所だけなので、升の境に線が出ない）。
- 雪のむらは、升の辺の近くは全部の部品で同じ模様（升の 1 辺で一周する）、内側は種類と向きで違う模様にする。並べても切れ目が出ず、同じ斑も並ばない。
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "station_houses", "blender")]
import parts_house_station as H  # noqa: E402
import plaza_layout as D  # noqa: E402
from common import glow_point, light_mat, mat  # noqa: E402
from parts import SNOW_COLOR  # noqa: E402

VARIANTS = H.VARIANTS
BASE = (0.422, 0.422, 0.382)      # 描いた後の平均が、道路の歩道の絵の平均 (170, 170, 162) に合う色
SWEPT = (0.420, 0.420, 0.415)     # 雪の絵の床。灰色にして、薄い雪の青みが混ざっても色味の段が変わらない（まだらに見えない）ようにする
GROUND = 1                        # 舗装の面の目印（<変種>_ground.png。render_plaza.py が升の形に切り、色の段をそろえる）


class Nodes:
    """材質の節点を式の形でつなぐ道具。"""

    def __init__(self, N, L):
        self.N, self.L = N, L

    def math(self, op, *args):
        n = self.N.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate(args):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.L.new(v, n.inputs[i])
        return n.outputs[0]

    def ramp(self, v, a, b, lo, hi):
        """v の a〜b を、なだらかに lo〜hi にする。"""
        n = self.N.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        self.L.new(v, n.inputs["Value"])
        for k, x in zip(("From Min", "From Max", "To Min", "To Max"), (a, b, lo, hi)):
            n.inputs[k].default_value = x
        return n.outputs[0]

    def vec(self, *args):
        n = self.N.new("ShaderNodeCombineXYZ")
        for i, v in enumerate(args):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.L.new(v, n.inputs[i])
        return n.outputs[0]

    def noise(self, vector, scale, detail=3, w=None):
        n = self.N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        self.L.new(vector, n.inputs["Vector"])
        if w is not None:
            n.noise_dimensions = "4D"
            self.L.new(w, n.inputs["W"])
        return n.outputs["Fac"]


BED = (8.0, 3.1)                   # 花壇の半分の大きさ（向き 0 の x・y）
LAMPS = (-D.T / 2, D.T / 2)       # 街灯の x


BEDS = ((-4.6, -1.7, 4.6, 2.4), (6.0, 2.6, 2.3, 2.3))        # 植え込み 2 つ: (中心 x, 中心 y, 半幅 x, 半幅 y)
BINS = ((2.1, -2.3), (-1.3, 2.3))                            # くず入れの位置


def swept_to(item, rot):
    """雪を寄せる所（物の足元）: 升の中心からの矩形 (x, y, 半幅 x, 半幅 y)。向き rot の分だけ、物と同じ向きに回す。"""
    out = {"flowerbed": [(0.0, 0.0, *BED)], "lamp": [(a, 0.0, 0.2, 0.2) for a in LAMPS],
           "planter": list(BEDS), "benches": [(*b, 0.3, 0.3) for b in BINS]}.get(item, [])
    for _ in range(rot):
        out = [(y, -x, hy, hx) for x, y, hx, hy in out]
    return out


def paving_mat(pattern, winter, seed, heaps=(), wear=None):
    p = D.PITCH

    def base(N, L, tc, sep):
        k = Nodes(N, L)
        x, y = k.math("ADD", sep.outputs["X"], D.T), k.math("SUBTRACT", D.T, sep.outputs["Y"])       # 升の角からの (x, y)（ゲームの向き）
        # 模様入りは、平板の並びを半枚ずらす。帯の平板の真ん中が升の辺に来るので、辺の帯は隣の升と合わせて 1 枚の幅になる
        shift = p / 2 + D.OVERLAP_M if pattern else 0.0
        count = round(D.TILE / p)
        line, cell = None, []
        for a in (x, y):
            q = k.math("DIVIDE", k.math("ADD", a, shift), p)
            f = k.math("FRACT", q)
            d = k.math("MULTIPLY", k.math("MINIMUM", f, k.math("SUBTRACT", 1.0, f)), p)              # 近い目地までの遠さ
            j = k.ramp(d, *D.JOINT, 1.0, 0.0)
            line = j if line is None else k.math("MAXIMUM", line, j)
            cell.append(k.math("FLOORED_MODULO", k.math("FLOOR", q), float(count)))
        number = seed + 0.5
        if pattern:                                                                 # 升の辺をまたぐ平板は、隣の升と同じ明るさにする
            inner = k.math("GREATER_THAN", k.math("MINIMUM", *cell), 0.5)
            number = k.math("ADD", 99.5, k.math("MULTIPLY", inner, float(seed - 99)))
        white = N.new("ShaderNodeTexWhiteNoise")
        white.noise_dimensions = "3D"
        L.new(k.vec(*cell, number), white.inputs["Vector"])
        tone = k.math("ADD", 1.0 - D.TONE, k.math("MULTIPLY", white.outputs["Value"], 2 * D.TONE))
        band = None
        if pattern:
            band = k.math("MAXIMUM", *(k.math("COMPARE", k.math("FLOORED_MODULO", c, float(D.BAND_EVERY)), 0.0, 0.1) for c in cell))
            tone = k.math("MULTIPLY", tone, k.math("SUBTRACT", 1.0, k.math("MULTIPLY", band, 1.0 - D.BAND)))
        grain = k.ramp(k.noise(k.vec(x, y, seed * 3.7), 5.0), 0.3, 0.7, 0.985, 1.015)
        joint = k.math("SUBTRACT", 1.0, k.math("MULTIPLY", line, 1.0 - D.JOINT_DARK))
        value = k.math("MULTIPLY", k.math("MULTIPLY", tone, grain), joint)
        mx = N.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        mx.inputs["A"].default_value = (*(SWEPT if winter else BASE), 1)
        L.new(value, mx.inputs["B"])
        cur = mx.outputs["Result"]
        if wear:
            cur = wear[0](k, x, y, cur)
        if winter:
            ring = []
            for a, wide in ((x, 1.6), (y, 0.8)):                                    # 升の 1 辺で一周する 4 次元の点。斑は x の向きに長い（除雪の跡）
                turn = k.math("MULTIPLY", a, 2 * math.pi / D.TILE)
                ring += [k.math("MULTIPLY", k.math(op, turn), D.TILE / (2 * math.pi) / wide) for op in ("COSINE", "SINE")]
            edge = k.noise(k.vec(*ring[:3]), 0.42, 5, ring[3])
            inner = k.noise(k.vec(k.math("DIVIDE", x, 1.6), k.math("DIVIDE", y, 0.8), seed * 11.3 + 4), 0.42, 5)
            near = k.math("MINIMUM", k.math("MINIMUM", x, k.math("SUBTRACT", D.TILE, x)), k.math("MINIMUM", y, k.math("SUBTRACT", D.TILE, y)))
            t = k.ramp(near, 0.6, 4.5, 0.0, 1.0)
            n = k.math("ADD", k.math("MULTIPLY", edge, k.math("SUBTRACT", 1.0, t)), k.math("MULTIPLY", inner, t))
            # 除雪した床: 目地に雪が残り、低い所にごく薄く残る。床のむらは 1〜2 段まで（濃いと迷彩に見え、並べると同じ形の繰り返しも目立つ）
            film = k.ramp(n, 0.36, 0.70, 0.03, 0.17)
            if pattern:
                film = k.math("MULTIPLY", film, k.math("SUBTRACT", 1.0, k.math("MULTIPLY", band, 0.6)))
            snow = k.math("ADD", film, k.math("MULTIPLY", line, 0.46))
            for cx, cy, hx, hy in heaps:                                            # 花壇と街灯の足元に寄せた雪（縁は崩す）
                far = k.math("MAXIMUM", *(k.math("SUBTRACT", k.math("ABSOLUTE", k.math("SUBTRACT", a, D.T + c)), h)
                                          for a, c, h in ((x, cx, hx), (y, cy, hy))))
                far = k.math("ADD", far, k.math("MULTIPLY", k.math("SUBTRACT", n, 0.5), 5.0))
                snow = k.math("ADD", snow, k.ramp(far, 0.35, 1.05, 0.62, 0.0))
            snow = k.math("MINIMUM", 0.90, snow)
            if wear:
                snow = wear[1](k, x, y, snow, line)
            ms = N.new("ShaderNodeMix")
            ms.data_type = "RGBA"
            L.new(snow, ms.inputs["Factor"])
            L.new(cur, ms.inputs["A"])
            ms.inputs["B"].default_value = (*SNOW_COLOR, 1)
            cur = ms.outputs["Result"]
        return cur

    out = mat("plaza_paving", (1, 1, 1), rough=0.95, spec=0.12, base_node=base)
    out["ground"] = GROUND
    return out


def paving(key, variant):
    v = "r0" if variant == "icon" else variant[:2]
    o = D.PLAZAS[key]
    pad = 0.0 if variant == "icon" else D.PAD
    seed = list(D.PLAZAS).index(key) * 4 + int(v[1])
    H.V.fast_box("paving", -D.T - pad, D.T + pad, -D.T - pad, D.T + pad, 0.0, D.PAVE_Z,
                 paving_mat(o["pattern"], variant.endswith("_snow"), seed, swept_to(o["item"], int(v[1]))))


def flowerbed(s):
    """石の縁の低い花壇（中に刈り込みの株と花の列）と、長い辺の両側のベンチ。升の辺から 5m は空ける。"""
    z = D.PAVE_Z
    x0, x1, y0, y1 = -BED[0], BED[0], -BED[1], BED[1]
    s.kerb((x0, x1, y0, y1), 0.42, z + 0.42)
    s.box("soil", x0 + 0.35, x1 - 0.35, y0 + 0.35, y1 - 0.35, z + 0.30)
    rnd = random.Random(7)
    # 真ん中の株: 大きさと間を少しずつ変える
    x = x0 + 1.6
    while x < x1 - 1.3:
        r = 0.85 + 0.40 * rnd.random()
        s.bush(x, rnd.uniform(-0.25, 0.25), r, 1.25 + 0.60 * rnd.random())
        x += r * 1.45 + 0.25 * rnd.random()
    # 花: 色のまとまりを 1.2〜2.2m ごとに替える（1 株ずつ混ぜると点の雑音に見える）
    for side in (-1, 1):
        x, kind = x0 + 0.75, 0 if side < 0 else 2
        while x < x1 - 0.6:
            end = min(x1 - 0.5, x + rnd.uniform(1.2, 2.2))
            name = ("bloom_white", "red", "bloom_pink", "yel")[kind % 4]
            while x < end:
                for row in (1.42, 1.90, 2.36):
                    H.parts_ground.F.foliage(s.P, s.m["veg" if s.winter else name if rnd.random() < 0.8 else "veg"], x + rnd.uniform(-0.08, 0.08), side * (row + rnd.uniform(-0.06, 0.06)),
                                             z + 0.42, 0.33, rnd.randrange(999), 0.8)
                x += 0.56
            kind += 1
    for side in (-1, 1):
        for x in (-4.2, 3.4) if side > 0 else (-0.6,):
            seat(s, x, side * 4.5)


def seat(s, x, y):
    """背もたれの無い長いベンチ（木の座面 2 枚と鉄の脚）。どちらの側からも座れる。"""
    z = D.PAVE_Z
    for d in (-0.21, 0.21):
        s.b(x - 1.35, x + 1.35, y + d - 0.18, y + d + 0.18, z + 0.42, z + 0.54, "wood", name="seat")
    for e in (-1.0, 1.0):
        s.b(x + e - 0.09, x + e + 0.09, y - 0.32, y + 0.32, z, z + 0.42, "iron", name="seatleg")


def bench(s, x, y, back):
    """背もたれのあるベンチ（長さ 3m）。back = 1 なら +y の側、-1 なら -y の側が背。"""
    z = D.PAVE_Z
    for d in (-0.24, 0.12):
        s.b(x - 1.5, x + 1.5, *sorted((y + back * d, y + back * (d + 0.3))), z + 0.42, z + 0.54, "wood", name="seat")
    for h in (0.62, 0.86):
        s.b(x - 1.5, x + 1.5, *sorted((y + back * 0.42, y + back * 0.54)), z + h, z + h + 0.17, "wood", name="seatback")
    for e in (-1.2, 0.0, 1.2):
        s.b(x + e - 0.08, x + e + 0.08, *sorted((y - back * 0.24, y + back * 0.42)), z, z + 0.42, "iron", name="seatleg")
        s.b(x + e - 0.08, x + e + 0.08, *sorted((y + back * 0.54, y + back * 0.62)), z, z + 1.0, "iron", name="seatpost")
    if s.winter:
        s.b(x - 1.45, x + 1.45, *sorted((y + back * 0.40, y + back * 0.60)), z + 1.03, z + 1.12, "snow", name="seatsnow")


def benches(s):
    """外を向いたベンチの列 2 つと、くず入れ。間は同じにせず、並べたときに同じ物の列に見えにくくする。"""
    for x in (-6.9, -2.2, 6.0):
        bench(s, x, -2.3, 1)
    for x in (-5.2, 2.6, 7.3):
        bench(s, x, 2.3, -1)
    z = D.PAVE_Z
    for x, y in BINS:
        H.cyl("bin", x, y, z + 0.42, 0.36, 0.84, "z", s.m["post"], verts=20, parent=s.P)
        H.cyl("bintop", x, y, z + 0.88, 0.42, 0.10, "z", s.m["snow" if s.winter else "metal"], verts=20, parent=s.P)


def planter(s):
    """石の縁の植え込み 2 つを斜めに置く（大きい方に低い木 1 本と刈り込みの株、小さい方に少し低い木）。木は小さい駅舎の庭の木と同じ大きさまで。"""
    z = D.PAVE_Z
    rnd = random.Random(12)
    for cx, cy, hx, hy in BEDS:
        s.kerb((cx - hx, cx + hx, cy - hy, cy + hy), 0.42, z + 0.42)
        s.box("soil", cx - hx + 0.35, cx + hx - 0.35, cy - hy + 0.35, cy + hy - 0.35, z + 0.30)
    trees = ((-6.4, -1.6, 5.2, 1.8, 21), (6.0, 2.6, 4.5, 1.55, 33))
    for t in trees:
        s.tree(*t)
    for cx, cy, hx, hy in BEDS:                       # 株は縁に沿って低く、木の幹のまわりは空ける
        nx, ny = round(2 * hx / 1.15) - 1, round(2 * hy / 1.15) - 1
        for i in range(nx):
            for j in range(ny):
                x = cx + (i - (nx - 1) / 2) * 1.15 + rnd.uniform(-0.12, 0.12)
                y = cy + (j - (ny - 1) / 2) * 1.10 + rnd.uniform(-0.12, 0.12)
                r, h = rnd.uniform(0.60, 0.78), rnd.uniform(0.75, 1.15)
                if min(math.hypot(x - t[0], y - t[1]) for t in trees) > 0.7:
                    s.bush(x, y, r, h)
    seat(s, 2.0, -3.4)
    seat(s, 0.6, 3.4)


def bollard(s, x, y):
    """足元灯: 腰より低い柱と、夜に点く頭。足元の舗装と部品に淡い光を置く（#1421）。"""
    z = D.PAVE_Z
    glow_point(x, y, z, parent=s.P)
    s.b(x - 0.16, x + 0.16, y - 0.16, y + 0.16, z, z + 0.14, "post", name="bollardbase")
    s.b(x - 0.09, x + 0.09, y - 0.09, y + 0.09, z, z + 0.6, "post", name="bollardpost")
    s.b(x - 0.22, x + 0.22, y - 0.22, y + 0.22, z + 0.6, z + 0.88, light_mat(s.m["lampglass"], "lamp_head"), name="bollardhead")
    s.b(x - 0.27, x + 0.27, y - 0.27, y + 0.27, z + 0.88, z + 0.96, "post", name="bollardcap")


def lamps(s):
    """街灯 2 本。13.2m おき（升の 1/2）なので、並べても間がそろう。"""
    for x in LAMPS:
        s.lamp(x, 0.0, D.PAVE_Z)


def icon_lamp(s):
    """道具の絵だけの街灯。実寸の 2 本は 48px の絵では無地の舗装と見分けられないので、太く濃い柱の大きい 1 本にする。"""
    z, h = D.PAVE_Z, 10.0
    s.b(-1.2, 1.2, -1.2, 1.2, z, z + 0.9, "iron", name="lampbase")
    s.b(-0.6, 0.6, -0.6, 0.6, z, z + h, "iron", name="lamppost")
    s.b(-4.2, 4.2, -0.45, 0.45, z + h, z + h + 0.8, "iron", name="lamparm")
    for x in (-3.4, 3.4):
        s.b(x - 1.2, x + 1.2, -1.2, 1.2, z + h - 1.4, z + h, "lampglass", name="lamphead")


def build(key, variant):
    s = H.House(variant)
    paving(key, variant)
    if not s.winter:
        s.m["bloom_white"] = H.bmat("p_white", (0.66, 0.64, 0.56), s.P, rough=0.9, noise=(5, 0.12))
        s.m["bloom_pink"] = H.bmat("p_pink", (0.58, 0.25, 0.33), s.P, rough=0.9, noise=(5, 0.2))
    make = {"flowerbed": flowerbed, "lamp": lamps, "planter": planter, "benches": benches}.get(D.PLAZAS[key]["item"])
    if make is lamps and variant == "icon":
        make = icon_lamp
    if make:
        make(s)
    if variant != "icon":                  # 道具の絵は変えない
        for x, y in D.BOLLARDS.get(D.PLAZAS[key]["item"], ()):
            bollard(s, x, y)
    return s.finish()
