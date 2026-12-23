"""坑口の、山になじむ見た目（Blender の中で使う。#1027）。MIT License。

- 上の面: 土の板をかぶせ、小石と枯れ草の株を置く。縁の笠石は見せる（どの道も同じ）
- 躯体の外の面: 線路（標準軌・狭軌・広軌）は、両端の壁と側面が切石積みで、口の上の梁・口の縁・笠石はコンクリート。
  道路とモノレールは、全部コンクリートで、側面に水の跡
- 雪の絵: 土・石・草の代わりに、まわりの雪の地面と同じ色の、ゆるい起伏の雪の板
躯体の形・穴・部品の外形は変えない。足す物は笠石の内側の上の面だけで、絵の輪郭が変わらない高さに抑える（_room）。
模様と石の並びは升の座標（周期は升の 1 辺）だけで決めるので、並んだ坑口（l・r・m）の境で切れない。境の向こうの続きも場面に置く（copies）。
並べると 1 升ごとに同じ絵がくり返すので、目立つ大きさのむら・群れ・石は置かない（細かい模様だけにする）。
長さは描く単位（1 = 2.64m、升の 1 辺 = 10。上の面では 1 が約 13×6px、高さの 1 は約 16px）。
"""
import math
import random

import bpy
import numpy as np

from ami_way_concrete import Nodes
from ami_way_rail import scatter, stone

TILE = 10.0
BESIDE = 4.0  # 境の向こうに置く続きの幅。開いた切り口（屋根の厚み約 20px）の画素も自分の絵に入るので、その分まで要る
RIM = 0.30  # 屋根の左右の縁の笠石の幅（ami_way_portal.dress の rims）


# ---------------------------------------------------------------- 色（線形）
def lit(r, g, b, light=0.69):
    """画面で (r, g, b)（sRGB）に見える上の面の材質の色。light は上の面の明るさの倍率（実測）"""
    return tuple((v / 255 / 12.92 if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4) / light for v in (r, g, b))


# 土は、砂漠の砂（193,168,118）と岩（132,126,116）の間の、赤みの無い茶。草は黄土に近いオリーブ（どの気候の地面でも緑に浮かない）
SOIL = dict(dark=lit(129, 116, 85), mid=lit(149, 135, 104), light=lit(167, 153, 124), turf=lit(143, 133, 94))
GRASS = tuple(lit(*c, light=0.52) for c in ((144, 135, 98), (130, 122, 86), (152, 143, 107)))  # 葉は立っていて光が弱いので、明るめの色にする
PEBBLES = (lit(161, 147, 116), lit(143, 130, 98), lit(123, 110, 77))  # 土と同じ色味にする（灰色に近いと、8 段きざみで赤だけ 1 段上のまだらになる）
MOSS = lit(98, 106, 68)
# 雪: 雪の気候の地面（texture-climate の 8 番目。平均 187,197,212・明るさのばらつき 4.5）。8 段きざみで、赤が緑の 1 段下・青が 2 段上にそろう色
SNOW = dict(dark=lit(178, 184, 195), mid=lit(188, 194, 205), light=lit(195, 201, 212))  # 差を 24 以下にして greys.level_steps がそろえる灰色に入れ、空の光の青さの分だけ赤に寄せる
SNOW_RIM = lit(203, 208, 218)  # 笠石の上の雪（縁が読めるように、少し明るい）
SNOW_SIDE = lit(163, 169, 180)  # 笠石の内側の面の雪（上の面の暗い方の色。日陰で黒い線にならないように光る色で塗る。描く明るさの設定で約 1.13 倍に写る）
ASHLAR = (0.620, 0.545, 0.385)  # 切石（砂岩の色。青を下げて灰色から離す。灰色に近いと、8 段きざみで桃色か緑に寄る）


# ---------------------------------------------------------------- 升を周期にした模様（numpy）
def field(x, y, cells, seed):
    """升の 1 辺を cells 個に割った、なめらかなむら（0〜1）"""
    grid = np.random.default_rng(seed).random((cells, cells))
    u, v = (np.asarray(x) / TILE + 0.5) * cells, (np.asarray(y) / TILE + 0.5) * cells
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    f, g = u - i, v - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    at = lambda a, b: grid[a % cells, b % cells]
    return (at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g


def ease(v, lo, hi):
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def turf_at(x, y):
    """草の生えている度合い（0〜1）"""
    return ease(0.5 * field(x, y, 19, 11) + 0.5 * field(x, y, 33, 12), 0.62, 0.78)


# ---------------------------------------------------------------- 材質
def paint(name, color):
    """color(N, 座標) が返す (赤, 緑, 青) の材質を返す関数。座標は世界の x・y・z と、along（縦の面に沿う横）・side（縦の面か）・east（東西を向く面か）"""
    def made():
        found = bpy.data.materials.get(name)
        if found:
            return found
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        tree = m.node_tree
        N = Nodes(tree)
        bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Roughness"].default_value = 0.92
        bsdf.inputs["Specular IOR Level"].default_value = 0.2
        geo = tree.nodes.new("ShaderNodeNewGeometry")
        pos, nor = tree.nodes.new("ShaderNodeSeparateXYZ"), tree.nodes.new("ShaderNodeSeparateXYZ")
        tree.links.new(geo.outputs["Position"], pos.inputs[0])
        tree.links.new(geo.outputs["Normal"], nor.inputs[0])
        x, y, z = pos.outputs
        east = N.math("GREATER_THAN", N.math("ABSOLUTE", nor.outputs[0]), 0.72)
        along = N.add(N.mul(x, N.sub(1.0, east)), N.mul(y, east))
        side = N.math("LESS_THAN", N.math("ABSOLUTE", nor.outputs[2]), 0.5)
        mix = tree.nodes.new("ShaderNodeCombineColor")
        for i, v in enumerate(color(N, dict(x=x, y=y, z=z, along=along, side=side, east=east))):
            N.put(mix.inputs[i], v)
        tree.links.new(mix.outputs[0], bsdf.inputs["Base Color"])
        return m
    return made


def vertex_paint(name):
    """頂点の色（属性 rgb）をそのまま塗る材質"""
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Roughness"].default_value = 0.95
        bsdf.inputs["Specular IOR Level"].default_value = 0.1
        attr = m.node_tree.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "rgb"
        m.node_tree.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def noise(N, x, y, scale, w=0.0, detail=0.0):
    """升の 1 辺を周期にしたノイズ（x・y を円に巻く。ami_way_concrete と同じ作り）"""
    rad = TILE / (2 * math.pi)
    vec = N.tree.nodes.new("ShaderNodeCombineXYZ")
    ax, ay = N.mul(x, 1 / rad), N.mul(y, 1 / rad)
    for i, (kind, a) in enumerate((("COSINE", ax), ("SINE", ax), ("COSINE", ay))):
        N.tree.links.new(N.mul(N.math(kind, a), rad), vec.inputs[i])
    return N.noise(vec.outputs[0], N.add(N.mul(N.math("SINE", ay), rad), w), scale, detail)


def line(N, v, pitch, half, at=0.0):
    """pitch おきの線（幅 half × 2）の濃さ"""
    f = N.math("FRACT", N.math("DIVIDE", N.add(v, 10 * TILE + at + pitch / 2), pitch))
    return N.step(N.mul(N.math("ABSOLUTE", N.sub(f, 0.5)), pitch), half * 1.4, half * 0.6)


def both(N, a, b):
    return N.math("MAXIMUM", a, b)


def tint(N, k, rgb, over=()):
    """rgb × k に、over の (割合, 色) を順に混ぜる"""
    out = [N.mul(k, v) for v in rgb]
    for share, color in over:
        out = [N.add(N.mul(c, N.sub(1.0, share)), N.mul(share, v)) for c, v in zip(out, color)]
    return out


def bands(N, z, stops):
    """高さごとの倍率（間は直線）"""
    k = stops[0][1]
    for (a, ka), (b, kb) in zip(stops, stops[1:]):
        k = N.add(k, N.mul(N.step(z, a, b), kb - ka))
    return k


def weathered(rgb, height):
    """打ち放しの横の面の色の式: 型枠の線に、笠石の下から垂れる水の跡と、地際の苔"""
    def color(N, p):
        thin = noise(N, p["x"], p["y"], 1.7, N.mul(p["z"], 0.10))
        wide = noise(N, p["x"], p["y"], 0.55, N.mul(p["z"], 0.45))
        run = N.step(thin, 0.50, 0.62)
        fall = N.step(N.math("DIVIDE", N.sub(height - 0.25, p["z"]), N.add(N.mul(run, 3.0), 0.02)), 1.0, 0.25)
        k = N.mul(0.87, bands(N, p["z"], [(0.0, 0.72), (0.45, 0.90), (1.0, 1.0), (height - 0.8, 1.0), (height - 0.32, 0.80)]))
        k = N.mul(k, N.dark(0.16, line(N, p["along"], 2.5, 0.045, 1.25)))
        k = N.mul(k, N.dark(0.15, both(N, *(N.step(N.math("ABSOLUTE", N.sub(p["z"], height * i / 3)), 0.06, 0.02) for i in (1, 2)))))
        k = N.mul(k, N.dark(0.27, N.mul(run, fall)))
        k = N.mul(k, N.add(1.0, N.mul(N.sub(N.step(wide, 0.35, 0.65), 0.5), 0.12)))
        foot = N.mul(N.step(p["z"], 0.95, 0.15), N.step(noise(N, p["x"], p["y"], 1.1, 3.0), 0.42, 0.56))
        return tint(N, k, rgb, [(N.mul(foot, 0.40), tuple(v * 0.8 for v in MOSS))])
    return color


def masonry(rgb, height, length=TILE / 14, courses=10):
    """切石積みの色の式: 段ごとにずらした石（約 9×6px。1/2 の表示でも石に見える大きさ）。1 個ずつ明るさを変え、目地は暗く、石の上の角は明るい。笠石の下の影・水の跡・地際の汚れ"""
    def color(N, p):
        tall = height / courses
        v = N.math("DIVIDE", N.add(p["z"], 0.001), tall)
        row = N.math("FLOOR", v)
        up = N.mul(N.sub(v, row), tall)
        u = N.add(N.math("DIVIDE", N.add(p["along"], 10 * TILE), length), N.add(N.mul(N.math("MODULO", N.add(row, 40.0), 2.0), 0.5), N.mul(N.white(row, 3.0), 0.3)))
        col = N.math("FLOOR", u)
        f = N.sub(u, col)
        key = N.add(N.math("MODULO", col, round(TILE / length)), N.mul(row, 31.0))
        tone, warm = N.sub(N.white(key, p["east"]), 0.5), N.sub(N.white(key, 7.0), 0.5)
        gap = N.math("MINIMUM", N.mul(N.math("MINIMUM", f, N.sub(1.0, f)), length), N.math("MINIMUM", up, N.sub(tall, up)))
        k = bands(N, p["z"], [(0.0, 0.62), (0.45, 0.82), (1.1, 0.90), (height - 0.8, 0.90), (height - 0.32, 0.70)])
        k = N.mul(k, N.add(1.0, N.mul(tone, 0.34)))
        k = N.mul(k, N.add(1.0, N.mul(N.step(up, tall - 0.13, tall - 0.08), 0.12)))
        k = N.mul(k, N.dark(0.40, N.step(gap, 0.050, 0.025)))
        run = N.step(noise(N, p["x"], p["y"], 1.5, N.mul(p["z"], 0.10)), 0.53, 0.64)
        fall = N.step(N.math("DIVIDE", N.sub(height - 0.25, p["z"]), N.add(N.mul(run, 2.4), 0.02)), 1.0, 0.3)
        k = N.mul(k, N.dark(0.22, N.mul(run, fall)))
        foot = N.mul(N.step(p["z"], 0.8, 0.1), N.step(noise(N, p["x"], p["y"], 1.1, 3.0), 0.44, 0.58))
        out = [N.mul(k, N.mul(c, N.add(1.0, N.mul(warm, w)))) for c, w in zip(rgb, (0.03, 0.0, -0.14))]
        moss = N.mul(foot, 0.45)
        return [N.add(N.mul(c, N.sub(1.0, moss)), N.mul(moss, v * 0.75)) for c, v in zip(out, MOSS)]
    return color


def ends_only(stone, plain, d, mouth, opened):
    """口の面のうち、両端の壁（口の縁 mouth より外。隣に坑口のある側には無い）と側面は stone、口の上の梁は plain の色の式"""
    def color(N, p):
        s = N.add(N.add(N.mul(p["x"], d.x), N.mul(p["y"], d.y)), TILE / 2)
        t = N.sub(N.mul(p["y"], d.x), N.mul(p["x"], d.y))
        beam = N.math("LESS_THAN", s, 0.03)
        for u in (1, -1):
            if u not in opened:
                beam = N.mul(beam, N.math("LESS_THAN", N.mul(t, u), mouth))
        return [N.add(N.mul(a, N.sub(1.0, beam)), N.mul(b, beam)) for a, b in zip(stone(N, p), plain(N, p))]
    return color


def dressed(name, rgb, pitch, stops=((0.0, 1.0),), rise=None, top=1.0):
    """笠石・柱型・口の縁の切石: pitch おきの継ぎ目（上の面は縦横の両方。継ぎ目の位置は縁の幅の中に来ない）。rise は横の目地の間隔"""
    def color(N, p):
        flat = N.sub(1.0, p["side"])
        k = bands(N, p["z"], stops) if len(stops) > 1 else stops[0][1]
        cut = both(N, N.mul(p["side"], line(N, p["along"], pitch, 0.045, pitch / 2)),
                   N.mul(flat, both(N, line(N, p["x"], pitch, 0.045, pitch / 2), line(N, p["y"], pitch, 0.045, pitch / 2))))
        if rise:
            cut = N.mul(p["side"], line(N, p["z"], rise, 0.035))
            block = N.sub(N.white(N.math("ROUND", N.math("DIVIDE", N.add(p["z"], rise / 2), rise)), 5.0), 0.5)
            k = N.mul(k, N.add(1.0, N.mul(block, 0.14)))
        grime = N.step(noise(N, p["x"], p["y"], 0.8, 2.0, 1.0), 0.48, 0.62)
        k = N.mul(N.mul(k, N.dark(0.10, grime)), N.dark(0.34, cut))
        return tint(N, N.mul(k, N.add(1.0, N.mul(flat, top - 1.0))), rgb)
    return paint(name, color)


def coping(name, rgb):
    """笠石: 2.5（6.6m）おきに継ぎ目のあるコンクリート"""
    return dressed(name, tuple(c * 1.10 for c in rgb), 2.5)


def quoin(name, height):
    """石積みの隅の柱型: 6 段の大きい切石"""
    return dressed(name, tuple(c * 1.08 for c in ASHLAR), 0.625, [(0.0, 0.70), (0.5, 0.93), (height - 0.6, 0.98), (height - 0.32, 0.82)], rise=height / 6)


# ---------------------------------------------------------------- 土・石・草
def _room(d, x, y):
    """高い側の辺（丘と接する）で 0 になる、上へ出てよい高さ。辺の輪郭が上がらないように抑える"""
    return np.maximum(0.0, 0.30 * (TILE / 2 - (np.asarray(x) * d.x + np.asarray(y) * d.y)) - 0.02)


def _ground_z(d, x, y, rise, snow=False):
    """土（雪）の面の、躯体の上の面からの高さ。rise は笠石の高さ（土はその少し下から同じくらいまで）"""
    if snow:
        z = 0.03 + 0.07 * field(x, y, 9, 51) + 0.03 * field(x, y, 17, 52)
    else:
        z = 0.020 + 0.040 * field(x, y, 16, 21) + 0.070 * field(x, y, 26, 22) + 0.055 * field(x, y, 50, 23) + 0.020 * turf_at(x, y)
    return np.minimum(z * rise / 0.16, _room(d, x, y) + 0.004)


def _soil_rgb(x, y, edge):
    turf = turf_at(x, y)[..., None]
    tone = 0.20 * field(x, y, 17, 31) + 0.38 * field(x, y, 30, 32) + 0.42 * field(x, y, 64, 33)
    dark, mid, light, green = (np.array(SOIL[n]) for n in ("dark", "mid", "light", "turf"))
    lo, hi = ease(tone, 0.32, 0.50)[..., None], ease(tone, 0.50, 0.68)[..., None]
    rgb = dark * (1 - lo) + mid * lo
    rgb = rgb * (1 - hi) + light * hi
    blade = (0.76 + 0.48 * field(x, y, 62, 34))[..., None]
    rgb = rgb * (1 - 0.8 * turf) + green * blade * 0.8 * turf
    return rgb * (0.78 + 0.22 * ease(edge, 0.02, 0.40))[..., None]  # 笠石のきわは影と泥で暗い


def _snow_rgb(x, y, edge):
    """風でできた、ゆるい波。向きは雪の地面の絵と同じく画面で右下がり。波の数は整数なので升の境でつながる"""
    bend = 2.6 * field(x, y, 7, 53) + 1.6 * field(x, y, 15, 54)
    wave = 0.5 + 0.5 * np.sin(2 * math.pi * (2 * x - 9 * y) / TILE + 2 * bend)
    tone = 0.45 * wave + 0.35 * field(x, y, 13, 55) + 0.20 * field(x, y, 27, 56)
    dark, mid, light = (np.array(SNOW[n]) for n in ("dark", "mid", "light"))
    lo, hi = ease(tone, 0.18, 0.45)[..., None], ease(tone, 0.55, 0.80)[..., None]
    rgb = dark * (1 - lo) + mid * lo
    return rgb * (1 - hi) + light * hi


def earth(name, d, height, half, deep, rise, opened, copies, snow):
    """上の面の土（雪の絵では雪）の板。細かい起伏があり、頂点に色を持つ。隣のある側は境まで、境の向こうの続きは別の物にして copies に足す"""
    step = TILE / 160
    mat = vertex_paint(f"{name}_{'snow' if snow else 'earth'}")

    def sheet(t0, t1, tag):
        s = np.concatenate([[deep - 0.02], np.arange(math.ceil(deep / step) * step, TILE + step / 2, step)])
        t = np.linspace(t0, t1, max(2, round((t1 - t0) / step) + 1))
        ss, tt = np.meshgrid(s - TILE / 2, t, indexing="ij")
        x, y = ss * d.x - tt * d.y, ss * d.y + tt * d.x
        z = height + _ground_z(d, x, y, rise, snow)
        edge = ss + TILE / 2 - deep
        for u in (1, -1):
            if u not in opened:
                edge = np.minimum(edge, half - RIM - tt * u)
        if snow:  # 笠石のきわは吹きだまりにして、笠石の影が細い線に見えないようにする（笠石より高くはしない）
            rim = rise * np.clip((TILE / 2 - ss) / 0.8, 0, 1) - 0.01  # 笠石の高さ。奥の 0.8 で 0 まで下がる（ami_way_portal.dress の fade）
            drift = height + np.minimum(rim, _room(d, x, y) + 0.004)
            z = np.maximum(z, z + (drift - z) * (1 - ease(edge, 0.0, 0.45)))
        rgb = (_snow_rgb if snow else _soil_rgb)(x, y, edge)
        n, m = x.shape
        index = np.arange(n * m).reshape(n, m)
        faces = np.stack([index[:-1, :-1], index[1:, :-1], index[1:, 1:], index[:-1, 1:]], -1).reshape(-1, 4)
        me = bpy.data.meshes.new(tag)
        me.from_pydata(np.stack([x, y, z], -1).reshape(-1, 3).tolist(), [], faces.tolist())
        attr = me.attributes.new("rgb", "FLOAT_COLOR", "POINT")
        attr.data.foreach_set("color", np.concatenate([rgb.reshape(-1, 3), np.ones((n * m, 1))], 1).astype(np.float32).ravel())
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.update()
        ob = bpy.data.objects.new(tag, me)
        me.materials.append(mat)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    ends = {u: half if u in opened else half - RIM + 0.02 for u in (1, -1)}
    sheet(-ends[-1], ends[1], "portal_earth")
    for u in opened:
        copies.append(sheet(*sorted((u * half, u * (half + BESIDE))), "portal_beside_earth"))


def tuft(x, y, z, r, h, rnd):
    """草の株: 外へ開く、先のとがった葉の束"""
    verts, faces = [], []
    count = rnd.randint(7, 10)
    turn = rnd.uniform(0, 2 * math.pi)
    for i in range(count):
        a = turn + 2 * math.pi * i / count + rnd.uniform(-0.3, 0.3)
        out, tall, w = r * rnd.uniform(0.45, 1.0), h * rnd.uniform(0.60, 1.0), r * 0.42
        c, s = math.cos(a), math.sin(a)
        k = len(verts)
        verts += [(x - s * w, y + c * w, z), (x + s * w, y - c * w, z), (x + c * out, y + s * out, z + tall), (x - c * w, y - s * w, z)]
        faces += [(k, k + 1, k + 2), (k + 1, k + 3, k + 2), (k + 3, k, k + 2)]
    return verts, faces


def scattered(name, d, height, half, deep, rise, opened, copies):
    """小石と枯れ草の株。中心が境の向こうにある物は copies に足す（境をまたぐ物も、両側の絵で同じ画素になる）"""
    from sheetlib.core import mesh_object

    piles = {}

    def everywhere(spacing, seed):
        """升に散らした点と、隣のある側の升の続き"""
        own = [q for q in scatter(spacing, seed) if max(abs(q[0]), abs(q[1])) <= TILE / 2]
        return own + [(x - u * TILE * d.y, y + u * TILE * d.x, i) for u in opened for x, y, i in own]

    def put(x, y, i, r, kind, tone):
        s, t = x * d.x + y * d.y + TILE / 2, y * d.x - x * d.y
        reach = r * 1.35
        if s - reach < deep or TILE - s < reach + 0.05:
            return
        for u in (1, -1):
            if u not in opened and half - RIM - t * u < reach:
                return
        if abs(t) > half + BESIDE:
            return
        rnd = random.Random(i * 7919 + 1027)
        z = height + float(_ground_z(d, x, y, rise))
        room = float(_room(d, x, y))
        if kind == "stone":
            shape = stone(x, y, z - 0.01, r, min(r * rnd.uniform(0.62, 0.85), room), rnd)
        else:
            shape = tuft(x, y, z - 0.02, r, min(r * rnd.uniform(1.0, 1.35), room), rnd)
        piles.setdefault((abs(t) > half, kind, tone), []).append(shape)

    for x, y, i in everywhere(0.23, 2027):
        rnd = random.Random(i * 17 + 3)
        green = float(turf_at(x, y))
        if rnd.random() < 0.55 * green:
            put(x, y, i, rnd.uniform(0.08, 0.13), "tuft", rnd.choice((0, 0, 1, 2)))
        elif rnd.random() < 0.26:
            put(x, y, i, 0.05 + 0.065 * rnd.random() ** 1.6, "stone", rnd.choice((0, 1, 1, 2)))
    for (beyond, kind, tone), shapes in piles.items():
        verts, faces = [], []
        for v, f in shapes:
            faces += [tuple(n + len(verts) for n in q) for q in f]
            verts += [tuple(p) for p in v]
        rgb = (PEBBLES if kind == "stone" else GRASS)[tone]
        mat = paint(f"{name}_{kind}_{tone}", lambda N, p, rgb=rgb: rgb)()
        ob = mesh_object("portal_beside_" + kind if beyond else f"portal_{kind}_{tone}", verts, faces, mat)
        if beyond:
            copies.append(ob)


# ---------------------------------------------------------------- 躯体の外の面
def cover(objects, d, half, height, mat):
    """躯体の外から見える面（上・正面・両側）だけを mat にする。穴の内側の壁は元の材質のまま（口の中の暗さを変えない）"""
    done = set()
    for ob in objects:
        if ob.data.name in done:
            continue
        done.add(ob.data.name)
        ob.data.materials.append(mat)
        index = len(ob.data.materials) - 1
        for f in ob.data.polygons:
            c = f.center
            s, t = c.x * d.x + c.y * d.y + TILE / 2, c.y * d.x - c.x * d.y
            if (f.normal.z > 0.5 and c.z > height - 0.05) or s < 0.02 or abs(t) > half - 0.02:
                f.material_index = index


def snow_side(name, d, half, deep):
    """雪の絵の笠石の、上の面を向いた内側の面を、雪の影の色にする（元のコンクリートのままだと、日陰で割れ目のような暗い線に見える）"""
    key = f"{name}_snow_side"
    mat = bpy.data.materials.get(key)
    if mat is None:
        mat = bpy.data.materials.new(key)
        mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
        bsdf.inputs["Emission Color"].default_value = (*SNOW_SIDE, 1)
        bsdf.inputs["Emission Strength"].default_value = 1.0
    hits = 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or not ob.data.materials or ob.data.materials[0].name != f"{name}_stone_snow":
            continue
        ob.data.materials.append(mat)
        for f in ob.data.polygons:
            c, n = f.center, f.normal
            s, t = c.x * d.x + c.y * d.y + TILE / 2, c.y * d.x - c.x * d.y
            back, across = n.x * d.x + n.y * d.y, n.y * d.x - n.x * d.y
            if (back > 0.9 and abs(s - deep) < 0.02) or (across * t < 0 and abs(across) > 0.9 and abs(abs(t) - (half - RIM)) < 0.02):
                f.material_index = len(ob.data.materials) - 1
                hits += 1
    if not hits:
        raise SystemExit("[ami_way] 雪の笠石の内側の面が見つからない（ami_way_portal.dress の部品が変わった）")


def blend(name, d, snow, height, rgb, half, deep, rise, opened, copies, hoods, stone_from=None):
    """躯体の外の面の材質を替え、上の面に土（雪の絵では雪）をかぶせる。deep・rise は正面の笠石の奥行きと高さ。
    stone_from: 石積みにするとき、口の中心から石積みの始まる所（口の縁の外の端）まで。省くと全部コンクリート"""
    wall = weathered(rgb, height)
    if stone_from is not None:
        face = {(0, 1): "n", (0, -1): "s", (1, 0): "e", (-1, 0): "w"}[(round(d.x), round(d.y))]
        stone = masonry(tuple(c * 1.22 for c in ASHLAR), height)  # 目地と石の色の差で暗くなる分を足す（口の面と穴の中の明るさの比 0.61 を保つ）
        wall = ends_only(stone, wall, d, stone_from, opened)
        name_wall = f"{name}_masonry_{face}{''.join('p' if u > 0 else 'q' for u in opened)}"
    else:
        name_wall = f"{name}_weathered"
    cover(hoods, d, half, height, paint(name_wall, wall)())
    earth(name, d, height, half, deep, rise, opened, copies, snow)
    if snow:
        snow_side(name, d, half, deep)
    else:
        scattered(name, d, height, half, deep, rise, opened, copies)
