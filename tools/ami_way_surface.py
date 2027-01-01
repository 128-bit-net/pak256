"""道路の路面・側溝・縁石、路面電車の軌道の敷石、運河の水面・笠石・岸の道の質感（Blender の中で使う。#988）。MIT License。

形（舗装の幅・縁石・白線・レール・水面の高さ・笠石・岸の道）は AMI の部品のまま変えず、材質だけを差し替える。模様は升ごとに、升を真上から見た
平面の絵を numpy で描き、部品の座標（x, y）で貼る。1px の粒は本体が色を 8 段きざみに落とすと虫食いになるので、どの模様も 2px 以上か、
1 段だけの弱い差にする。

- 隣の升とつながるように、むら・ひび・波は升の 1 辺を周期にした関数で作る。
- 縁の物（側溝・笠石の目地）は、縁からの距離と縁に沿う距離で決める。升の辺は、いつも石 1 つの真ん中に来る。
- 舗装の地（asphalt）は、街の道路・街どうしの道路・橋などの床・軌道の間で同じ物を使う。境で色が変わらない。
- 舗装の色は、描いた後に level_pavement でも整え（夜に赤く浮く明るさの段を使わない）、grain_pavement が 1 画素の粒を入れる（#1193）。
- 土の道とコンクリートの道は、描いた後の level_dirt・level_concrete が専用の粒とざらつきを入れる（#1616）。
- マンホールは丁字・十字だけに置く（直線は同じ絵が並ぶので、置くと列に見える）。

見た目は way.json の look（道路は ROADS・石畳の SETTS・土の道の DIRTS・コンクリートの道の MIDS、軌道は TRAMS、運河は CANALS の名前）。省くと、この部品は使わず AMI の材質のまま。
長さは描く単位（1 = 2.64m、升の 1 辺 = 10。画面では横 12.8px・縦 6.4px）。色は線形の値。
"""
import functools
import inspect
import math

import numpy as np

TILE, HALF = 10.0, 5.0
M = 1 / 2.64
REACH, DENSITY = 6.0, 48  # 平面の絵の範囲（升の中心から）と、1 単位の画素数（画面の約 3 倍）
SIZE = int(2 * REACH * DENSITY)
WARM = (1.0, 0.985, 0.93)  # 空の光が青いので、描いた色が灰色になるように少し暖かくする（ami_way_rail.py と同じ）
STONE = (1.0, 0.985, 0.90)
JOINT = (0.13, 0.05)  # 石の目地: 端からこの距離で暗くなり始め、ここで暗くなりきる（両側を合わせて画面の 2px）

# 舗装の地の明るさと、粒の濃さ（どの道も同じ）。地は、描いた後の 6・7 の段（level_pavement で 6 にそろう）の真ん中に置き、わだち・ひびは
# 0.6 倍ほどにして 5 の段に入れる。地が段の境の近くだと、粒で境をまたいだ画素が虫食いのまだらになる（画面の粒は、描いた後に grain_pavement が入れる。#1193）
BASE, GRAIN = 0.061, 0.06
# 道路。rut はわだちの暗さ（舗装は 5・6 の 2 段なので、むらを掛けて 0.30 ほどを超えた所だけが見える）、mark はわだちの帯の（半分の幅, 濃さのむら）、
# crack はひびの（暗さ, 出る割合）、gutter は側溝の（幅 m, 明るさ, 目地の暗さ）、curb は縁石の明るさ、
# crosswalk は丁字・十字の手前の横断歩道。None・False の物は描かない（縁石は AMI のまま）。
# 直線の升の決まった位置の模様は置かない（升ごとに同じ物が並んで見える。#1125）
ROADS = {
    # 街の道路: 細いわだち（むらで切れると、升ごとに同じ点線が並んで見えるので、むらは弱く）と細かいひび、コンクリートの L 形の側溝
    "patched": dict(rut=0.46, mark=(0.27, 0.10), crack=(0.50, 0.36), gutter=(0.5, 0.215, 0.50), curb=0.60,
                    crosswalk=True),
    # 街どうしの道路と、橋・高架・坑口の床: 新しめの舗装。わだちと細かいひびだけ
    "smooth": dict(rut=0.44, mark=(0.42, 0.60), crack=(0.40, 0.18), gutter=None, curb=None, crosswalk=False),
}
# 石畳の道路（#1408。見本の案 A。docs/records/2026-12-27_cobblestone-road-ideas.md）。道の幅・側溝・縁石・行き止まり・角は街の道路と同じで、舗装だけを石にする。
# 石の列は道に直角で、列の数（rows。升の 1 辺あたり）は升の辺を割り切るので、隣の升と切れない。base は石の地の明るさ（線形）、tones は石 1 個ごとの
# (色の倍率の R・G・B, 割合)、vary は石ごとの明るさの差、joint は目地の暗さ、relief は石の左（日の当たる側）と右の明るさの差、worn は車輪の通る帯の
# 明るさ（すり減って目地が浅くなる）、long は石 1 個の長さ（描く単位）。flat は丁字・十字の手前の、歩いて渡る所の平らな石のいちばん暗い色（描いた後の緑の値）
SETTS = {
    "setts": dict(rows=32, long=0.50, base=0.232, vary=0.17, joint=0.47, relief=0.11, worn=0.06, flat=116,
                  tones=(((1.0, 1.0, 1.0), 0.66), ((1.0, 1.0, 0.86), 0.34)),
                  gutter=(0.5, 0.215, 0.50), curb=0.60, crosswalk=True),
}
SETT_SEED = 1329
# 土の道（#1408）。ragged は縁の出入りの幅、cut は路面の端からこれより内側だけを塗る幅（どちらも 1 = 2.64m）、rut はわだちの暗さ、rut_wide は
# わだちの半分の幅。only は残す部品（歩道・縁石・線は持たない）
DIRTS = {
    # pebble は路面の絵に描く明るい小石の濃さ。濃いと、かたまりが升ごとに並ぶ明るい筋に見える（小石は描いた後の level_dirt が散らす。#1616）
    "dirt": dict(ragged=0.50, cut=0.40, rut=0.26, rut_wide=0.42, curb=None, crosswalk=False, only=("asphalt",), pebble=0.25),
}
# 中速の道路（#1530）。縁石・側溝・横断歩道は無い。色はどれも、描いた後の値（0〜255。8 段きざみの段の真ん中に置く）。only は残す部品、
# level は路面の板の切り口も平らと同じ光にする（縁が点線に見える）
# 本番の値では使わないキー（dash の線・tone・center の diagonal と single・bevel・soil）は、記録の案（docs/records/2026-12-29_concrete-road-refine/）を描き直すために残す
MIDS = {
    # コンクリート舗装。色は版の色 slab と、そこからの差（引く値）で決める。joint は道に直角の目地、seam は中央の縦の目地、rut は車輪の通る帯、
    # stain は縁の土の汚れ。wet は雪の日の濡れた版の色で、wet_joint・wet_seam はそこからの差（黄みを付けない）。
    # slabs は版の数（直線の升の 1 辺・斜め）。直線の目地は升の辺から半枚ずらして置く（#1530。辺に置くと、隣の升と線の半分ずつになり、曲がりとの境で点線になる）。
    # 斜めの目地は升の辺の中点から始める。斜めの升は辺で 45 度に切れるので、半枚ずらすと、隣が直線のとき目地が版の途中で切れる
    # dash は中央の破線の（色, 直線の本数, 斜めの本数, ずれ（周期が 1。0 は升の辺が線の真ん中））。None なら引かない
    # tracks は車輪の通る帯の（道の中心からの距離 m の並び, 半分の幅）。丁字・十字の口の中は直線と同じ帯。cross_track は真ん中の四角の中の帯の
    # 半分の幅（色は 8 段きざみの 1 段より弱くできないので、細くして薄く見せる）。None なら、丁字の通り抜ける道の帯だけを直線と同じ幅で通す
    # cross_rut は真ん中の四角を一様に塗る濃さ（0〜1）
    # tone は版ごとの明るさの差（引く値, まだらにするか）か None、center は丁字・十字の真ん中の割り方（"quarter" 4 枚・"diagonal" 対角・"single" 1 枚）、
    # bevel は目地の片側の明るい線（足す値）、soil は路肩際の土の（色の差, 幅, 縁の出入り）か None
    "concrete": dict(slab=(140, 139, 131), joint=(40, 40, 38), seam=(48, 48, 45), rut=(9, 9, 9), stain=(16, 17, 19),
                     wet=(116, 116, 116), wet_joint=(24, 24, 24), wet_seam=(32, 32, 32),
                     slabs=(3, 2), dash=None, tracks=((4.0, 5.9), 0.27), cross_track=0.12, cross_rut=0.0, tone=None, center="quarter", bevel=0, soil=None,
                     level="all", curb=None, crosswalk=False, only=("asphalt",)),  # 白い線の部品（停止線も）は持たない
}
# 路面電車の軌道。sett はレールの外の敷石の（明るさ, 石 1 つの長さ, 石ごとの差, 目地の暗さ）、edge は軌道の縁の石（同じ並びで、明るさの倍率）
TRAMS = {
    "setts": dict(sett=(0.115, 0.625, 0.14, 0.34), edge=1.25),
    # 石畳の街の道路の上に敷く軌道（#1464）。石は石畳の道（SETTS）と同じ物
    "cobble": dict(cobble="setts"),
}
# 運河。water は水面の色、ripple は波の明るさの幅、shoal は岸の近くの水の色・幅・強さ、stone は笠石の（明るさ, 石 1 つの長さ, 石ごとの差, 目地の暗さ）、
# wet は笠石の水に面した側の色の倍率、bank は岸の道の色、paved は笠石の外に並ぶ敷石の（幅 m, 明るさ, 目地のずれ（石の長さが 1）, 石ごとの差, 目地の暗さ）、
# weeds は岸の草の割合
CANALS = {
    # 切り石の笠石と、水の中へ続く石積み。岸は踏み固めた土に草
    "stone": dict(water=(0.058, 0.178, 0.232), ripple=0.075, shoal=((0.150, 0.235, 0.200), 0.62, 0.80, 0.30), stone=(0.42, 1.25, 0.10, 0.26),
                  wet=(0.52, 0.55, 0.42), bank=(0.236, 0.217, 0.150), paved=(0.75, 0.250, 0.5, 0.10, 0.24), weeds=0.18),
}


# ---------------------------------------------------------------- 平面の絵の道具
_axis = (np.arange(SIZE) + 0.5) / DENSITY - REACH
X, Y = np.meshgrid(_axis, _axis)  # 行が y、列が x（bpy の画像は下の行から並ぶ）


def clamp(v, lo=0.0, hi=1.0):
    return np.minimum(hi, np.maximum(lo, v))


def ramp(v, a, b):
    """v が a で 0、b で 1（a > b なら逆向き）"""
    t = clamp((v - a) / (b - a))
    return t * t * (3 - 2 * t)


@functools.cache
def noise(cells, seed):
    """升の 1 辺を周期にした、なだらかなむら（0〜1）。cells は 1 辺の山谷の数"""
    grid = np.random.default_rng(seed).random((cells, cells))
    u, v = (X + HALF) / TILE * cells, (Y + HALF) / TILE * cells
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    at = lambda p, q: grid[q % cells, p % cells]
    return (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b


@functools.cache
def cracks(cells, seed, width):
    """舗装の割れ目（0〜1）。散らした点の勢力の境（ボロノイ図の辺）を、少し揺らして引く。升の境でも切れない。width は線の幅"""
    rnd = np.random.default_rng(seed)
    jitter = 0.15 + 0.7 * rnd.random((cells, cells, 2))  # 点が近づきすぎると、割れ目が太い黒い塊になる
    size = TILE / cells
    x = X + HALF + 0.35 * size * (noise(cells * 4, seed + 1) - 0.5)
    y = Y + HALF + 0.35 * size * (noise(cells * 4, seed + 2) - 0.5)
    i, j = np.floor(x / size).astype(int), np.floor(y / size).astype(int)
    points = []
    for di in range(-2, 3):
        for dj in range(-2, 3):
            o = jitter[(i + di) % cells, (j + dj) % cells]
            points.append(((i + di + o[..., 0]) * size - x, (j + dj + o[..., 1]) * size - y))
    px, py = (np.stack(v) for v in zip(*points))
    far = np.hypot(px, py)
    first = far.argmin(axis=0)[None]
    qx, qy, near = (np.take_along_axis(v, first, 0) for v in (px, py, far))
    gap = np.hypot(px - qx, py - qy)
    # いちばん近い点との垂直二等分線までの距離
    border = np.where(gap > 1e-6, (far ** 2 - near ** 2) / (2 * np.maximum(gap, 1e-6)), 1e9).min(axis=0)
    return ramp(border, width, width * 0.3)


@functools.cache
def waves(seed, ks, js, count):
    """画面で横に長い波（おおよそ −1〜1）。どの波も升の 1 辺の整数分の 1"""
    rnd = np.random.default_rng(seed)
    total = np.zeros_like(X)
    for _ in range(count):
        k, j = rnd.integers(*ks), rnd.integers(*js)
        total += np.sin(2 * math.pi * (((k + j) * X + (j - k) * Y) / TILE + rnd.random()))
    return total / math.sqrt(count)


def segment(a, b):
    """線分までの距離と、a からの沿う距離（端の外は端で止める）"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    long = math.hypot(dx, dy)
    t = clamp(((X - a[0]) * dx + (Y - a[1]) * dy) / long, 0.0, long)
    return np.hypot(X - a[0] - dx / long * t, Y - a[1] - dy / long * t), t


def distance(path):
    """折れ線までの距離"""
    return np.minimum.reduce([segment(a, b)[0] for a, b in zip(path, path[1:])])


def distance_near(path, reach):
    """折れ線までの距離。reach より近い所だけを線分の周りで測り、ほかは reach（distance より速く、reach 未満の値は同じ）"""
    out = np.full_like(X, reach)
    for a, b in zip(path, path[1:]):
        rows, cols = (slice(*np.searchsorted(_axis, (min(a[i], b[i]) - reach, max(a[i], b[i]) + reach))) for i in (1, 0))
        x, y = X[rows, cols], Y[rows, cols]
        dx, dy = b[0] - a[0], b[1] - a[1]
        long = math.hypot(dx, dy)
        t = clamp(((x - a[0]) * dx + (y - a[1]) * dy) / long, 0.0, long)
        out[rows, cols] = np.minimum(out[rows, cols], np.hypot(x - a[0] - dx / long * t, y - a[1] - dy / long * t))
    return out


class Edge:
    """舗装か水面の縁。lines は縁の折れ線、inside は中かどうか。
    into は縁から中への距離（外は負）、along は縁に沿う距離（升の辺で 0 か整数になるように伸び縮みさせ、unit で割った値）"""

    def __init__(self, lines, inside, unit):
        self.into, self.along = np.full_like(X, 1e9), np.zeros_like(X)
        self.count = np.ones_like(X)
        for line in lines:
            inner = self.inner_length(line)
            n = max(1, round(inner[1] / unit))
            at = -inner[0]
            for a, b in zip(line, line[1:]):
                d, t = segment(a, b)
                near = d < self.into
                self.into = np.where(near, d, self.into)
                self.along = np.where(near, (at + t) / inner[1] * n, self.along)
                self.count = np.where(near, n, self.count)
                at += math.hypot(b[0] - a[0], b[1] - a[1])
        self.into = np.where(inside, self.into, -self.into)

    @staticmethod
    def inner_length(line):
        """(升の中に入るまでの長さ, 升の中の長さ)"""
        before = inner = 0.0
        for a, b in zip(line, line[1:]):
            long = math.hypot(b[0] - a[0], b[1] - a[1])
            ts = [0.0, 1.0]
            for p, q in ((a[0], b[0]), (a[1], b[1])):
                if abs(q - p) > 1e-9:
                    lo, hi = sorted(((-HALF - p) / (q - p), (HALF - p) / (q - p)))
                    ts = [max(ts[0], lo), min(ts[1], hi)]
                elif abs(p) > HALF + 1e-6:
                    ts = [1.0, 0.0]
            if ts[1] > ts[0]:
                if not inner:
                    before += ts[0] * long
                inner += (ts[1] - ts[0]) * long
            elif not inner:
                before += long
        return before, max(inner, 1e-3)

    def blocks(self, seed, shift=0.0):
        """縁に沿って並ぶ石の (目地までの距離（石の長さが 1）, 石ごとの乱数 −1〜1)。shift は石の列のずれ。
        ずれが 0 なら、升の辺に掛かる石は、どの升でも同じ値"""
        at = np.floor(self.along + 0.5 + shift) - shift
        index = np.mod(np.round(at + shift), self.count).astype(int)
        tones = np.random.default_rng(seed).uniform(-1, 1, 64)
        tones[0] = 0.0
        return 0.5 - np.abs(self.along - at), tones[index % 64]


# ---------------------------------------------------------------- Blender の材質
# 太陽のある向き（AMI の sheetlib/core.py の回転 X50°・Z-45° の光。南西の上から）
SUN = (-math.sin(math.radians(50)) * math.sin(math.radians(45)), -math.sin(math.radians(50)) * math.cos(math.radians(45)),
       math.cos(math.radians(50)))
def material(name, paint, rough=0.9, wet=None, level=False):
    """paint() が返す平面の絵（SIZE × SIZE × 3。4 枚目があれば透けない度合い）を、部品の x・y で貼った材質。wet は縦の面に掛ける色の倍率。
    level は、平らな面より明るくなる向きの坂を平らと同じ光にする（舗装の地が明るさの段を上がると、粒がまだらになる。#1159）。"all" なら
    暗くなる向きの坂も平らと同じ光にする（運河の水面。坂の途中だけ暗いと、上と下の水との境が線に見える。#1276）"""
    import bpy
    found = bpy.data.materials.get(name)
    if found:
        return found
    image = bpy.data.images.new(name, SIZE, SIZE, float_buffer=True, is_data=True)
    painted = clamp(paint())
    if painted.shape[2] == 3:
        painted = np.dstack([painted, np.ones_like(X)])
    else:
        image.alpha_mode = "CHANNEL_PACKED"  # 色に透けない度合いを掛けない
    image.pixels.foreach_set(painted.astype(np.float32).ravel())
    image.pack()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    place = tree.nodes.new("ShaderNodeMapping")
    place.inputs["Scale"].default_value = (1 / (2 * REACH), 1 / (2 * REACH), 0)
    place.inputs["Location"].default_value = (0.5, 0.5, 0)
    tree.links.new(tree.nodes.new("ShaderNodeTexCoord").outputs["Object"], place.inputs[0])
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image, tex.extension = image, "EXTEND"
    tree.links.new(place.outputs[0], tex.inputs[0])
    color = tex.outputs[0]
    if wet:
        nor = tree.nodes.new("ShaderNodeSeparateXYZ")
        tree.links.new(tree.nodes.new("ShaderNodeNewGeometry").outputs["Normal"], nor.inputs[0])
        side = tree.nodes.new("ShaderNodeMath")
        side.operation = "LESS_THAN"
        tree.links.new(nor.outputs[2], side.inputs[0])
        side.inputs[1].default_value = 0.5
        mix = tree.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        tree.links.new(side.outputs[0], mix.inputs["Factor"])
        tree.links.new(color, mix.inputs[6])
        mix.inputs[7].default_value = (*wet, 1)
        color = mix.outputs[2]
    tree.links.new(color, bsdf.inputs["Base Color"])
    if image.alpha_mode == "CHANNEL_PACKED":
        tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    if level:
        geometry = tree.nodes.new("ShaderNodeNewGeometry")
        dot = tree.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        tree.links.new(geometry.outputs["Normal"], dot.inputs[0])
        dot.inputs[1].default_value = SUN
        brighter = tree.nodes.new("ShaderNodeMath")
        brighter.operation = "GREATER_THAN"
        tree.links.new(dot.outputs["Value"], brighter.inputs[0])
        brighter.inputs[1].default_value = -2.0 if level == "all" else SUN[2] + 0.001
        normal = tree.nodes.new("ShaderNodeMix")
        normal.data_type = "VECTOR"
        tree.links.new(brighter.outputs[0], normal.inputs["Factor"])
        tree.links.new(geometry.outputs["Normal"], normal.inputs[4])
        normal.inputs[5].default_value = (0.0, 0.0, 1.0)
        tree.links.new(normal.outputs[1], bsdf.inputs["Normal"])
    return m


def tint(value, rgb=WARM):
    return np.dstack([value * v for v in rgb])


def blend(a, b, t):
    return a + (np.asarray(b) - a) * t[..., None]


# ---------------------------------------------------------------- 道路
MANHOLE = (1.0, 1.0)  # 白線と車輪の通る所を避けた位置
SNOW_LO, SNOW_HI = np.array((0.62, 0.63, 0.66)), np.array((0.80, 0.81, 0.84))  # 路肩に残る雪


def road_edge(paths, corners, half, unit=1.0):
    """舗装の縁。half は舗装の半幅（斜めは縮めた値）"""
    if bent(paths):
        line = np.array([p[:2] for p in paths[0]], float)
        seg = np.diff(line, axis=0)
        seg /= np.hypot(*seg.T)[:, None]
        tangent = np.vstack([seg[:1], seg[:-1] + seg[1:], seg[-1:]])
        tangent /= np.hypot(*tangent.T)[:, None]
        normal = np.column_stack([-tangent[:, 1], tangent[:, 0]]) * half
        lines = [[tuple(p) for p in line + normal], [tuple(p) for p in line - normal]]
        return Edge(lines, distance(line) < half, unit)
    if len(paths) == 1:
        a, b = paths[0][0], paths[0][-1]
        d = np.array((b[0] - a[0], b[1] - a[1])) / math.hypot(b[0] - a[0], b[1] - a[1])
        n = np.array((d[1], -d[0])) * half
        a, b = np.array(a[:2]), np.array(b[:2])
        across, along = (X - a[0]) * n[0] / half + (Y - a[1]) * n[1] / half, (X - a[0]) * d[0] + (Y - a[1]) * d[1]
        dead = max(abs(a)) < HALF - 0.01  # 行き止まり（始点が升の中）
        lines = [[b + n, a + n, a - n, b - n]] if dead else [[a + n, b + n], [a - n, b - n]]
        return Edge(lines, (np.abs(across) < half) & ((along > 0) | (not dead)), unit)
    far = HALF + 2
    ends = {tuple(int(round(v / HALF)) if abs(v) >= HALF else 0 for v in p[:2]) for path in paths for p in (path[0], path[-1])}
    lines, inside = [], np.ones_like(X, bool)
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        if (dx, dy) not in ends:
            lines.append([(dx * half - dy * far, dy * half - dx * far), (dx * half + dy * far, dy * half + dx * far)])
            inside &= X * dx + Y * dy < half
    square = {(sx, sy) for sx in (-1, 1) for sy in (-1, 1) if (sx, 0) in ends and (0, sy) in ends}  # 角を丸めない道（街どうしの道路）
    for cx, cy in (c[:2] for c in corners):
        r = abs(cx) - half
        if r < 0.05:
            continue
        square.discard((int(math.copysign(1, cx)), int(math.copysign(1, cy))))
        turn = math.atan2(-cy, -cx)
        lines.append([(cx + r * math.cos(turn + t), cy + r * math.sin(turn + t)) for t in np.linspace(-math.pi / 4, math.pi / 4, 13)])
        inside &= np.hypot(X - cx, Y - cy) > r
    for sx, sy in square:
        lines.append([(sx * half, sy * far), (sx * half, sy * half), (sx * far, sy * half)])
        inside &= (X * sx < half) | (Y * sy < half)
    return Edge(lines, inside, unit)


def exits(paths):
    """経路が升の辺へ出る点の向き"""
    out = []
    for path in paths:
        for p in (path[0], path[-1]):
            q = path[1] if p is path[0] else path[-2]
            if max(abs(p[0]), abs(p[1])) < HALF - 0.01:
                continue
            # 斜めの経路は升の外まで延びているので、升の辺の中点に戻す
            for ex, ey in ((0, HALF), (0, -HALF), (HALF, 0), (-HALF, 0)):
                on = abs((q[0] - p[0]) * (ey - p[1]) - (q[1] - p[1]) * (ex - p[0])) < 1e-3 * math.hypot(q[0] - p[0], q[1] - p[1])
                if on and math.hypot(ex - p[0], ey - p[1]) < math.hypot(ex - q[0], ey - q[1]) and (ex, ey) not in out:
                    out.append((ex, ey))
    return out


def asphalt():
    """舗装の地の明るさ（倍率）。どの道でも同じ所に同じ模様が出る"""
    k = 1 + 0.05 * (noise(4, 11) - 0.5) + 0.06 * (noise(11, 12) - 0.5)
    return k + GRAIN * (ramp(noise(60, 13), 0.62, 0.74) - ramp(noise(60, 14), 0.66, 0.78))


PAINT = 0.55  # 横断歩道の明るさ（白線より暗い灰色）
CROSS_AT, CROSS_HALF = 2.0, 1.4  # 横断歩道の中心の、舗装の端からの距離と、道に沿う半分の長さ（m）
CENTER_KINDS = ("center", "cdash", "cdash_wide")
JUNCTION_DROP = CENTER_KINDS + ("stop",)  # 横断歩道のある升で引かない線
WEAR_PARTS = ("oil", "wear0", "wear1", "wear2")  # AMI の走行跡の板の名前（pname）


def crosswalk_paint(ends, half):
    """丁字・十字の手前の横断歩道の濃さ（0〜1）。ends は升の辺へ出る向き（exits）、half は舗装の半幅。
    道に沿う短い帯を、道の幅の全体に横に並べる（通行の向きで絵が変わらない）"""
    paint = np.zeros_like(X)
    for ex, ey in ends:
        along = (X * ex + Y * ey) / HALF  # 升の中心から辺へ向かう距離
        across = (Y * ex - X * ey) / HALF
        wide = half - 1.0 * M
        band = ramp(np.abs(along - (half + CROSS_AT * M)), CROSS_HALF * M + 0.02, CROSS_HALF * M - 0.02)
        step = 1.1 * M
        stripe = ramp(np.abs(np.mod(across, step) - step / 2), 0.27 * M + 0.02, 0.27 * M - 0.02)
        paint = np.maximum(paint, ramp(np.abs(across), wide + 0.02, wide - 0.02) * band * stripe)
    return paint


def drop_junction_lines(lines):
    """丁字・十字の升の中央線と停止線を除く（中央線は隣の升の縁まで続く。停止線は横断歩道に重なる）。ほかの線はそのまま"""
    return [line for line in lines if not (len(line) > 2 and line[2] in JUNCTION_DROP)]


def drop_wear_parts(obs):
    """AMI の走行跡の板を外す。AMI はこの板を舗装の端で削らないので、舗装の絵を貼ると、十字の角の歩道の上に側溝の灰色が出た
    （#1158。街どうしの道路の角の黒い四角も同じ）。わだちは舗装の絵（road_image）が描く"""
    import bpy

    keep = []
    for ob in obs:
        if ob.get("pname") in WEAR_PARTS:
            bpy.data.objects.remove(ob, do_unlink=True)
        else:
            keep.append(ob)
    return keep


def drop_parts(obs, keep):
    """pname が keep に無い部品を外す"""
    import bpy

    kept = []
    for ob in obs:
        if ob.get("pname") in keep:
            kept.append(ob)
        else:
            bpy.data.objects.remove(ob, do_unlink=True)
    return kept


WHEELS = (4.0, 5.9)  # 車輪の通る帯の、道の中心からの距離（m）


def wheel_marks(d, wide, wheels=WHEELS):
    """道の中心からの距離 d での、車輪の通る帯の濃さ。wide は帯の半分の幅"""
    return np.maximum.reduce([ramp(np.abs(d - w * M), wide, 0.08) for w in wheels])


# 曲がりのわだち（#1220）。車は曲がる升の中を、入る辺の車線の点から出る辺の車線の点へ斜めにまっすぐ進む（本体の
# calc_set_direction）。弧は角を中心にした円弧とこの斜めの線の間（円弧寄り）を通す
# 弧の膨らみ。1 は角を中心にした 4 分の 1 の円弧、0 は車の通る斜めの線。キーは turn_path の side（1 は小回り、-1 は大回り）。小回りを車の線へ寄せすぎると
# 歩道の角の上に乗って見えなくなる（5.9m の帯は 0.5 で舗装の縁に出る）
TURN_BEND = {1: 0.75, -1: 0.75}
TURN_WIDE = 0.9  # 大回り（角から遠い車線）の弧の濃さ。升の中ほどで重なるので薄くする。0.7 は舗装の 2 段の明るさでほとんど出ない
TURN_THROUGH = 0.62  # まっすぐ抜ける帯の、升の中ほどの濃さ（辺では区間と同じ）


def turn_path(e1, e2, side, off):
    """曲がる車の車輪の通る線。e1・e2 は入る辺と出る辺の中点、off は車線の帯の道の中心からの距離、side は 1 が角に近い
    車線（小回り）で -1 が遠い車線（大回り）。両端は直進の帯と位置・向きがそろい、升の外へ少し延びる"""
    u1, u2 = np.array(e1) / HALF, np.array(e2) / HALF
    p0 = np.array(e1, float) + side * off * u2
    p3 = np.array(e2, float) + side * off * u1
    handle = TURN_BEND[side] * 4 / 3 * (math.sqrt(2) - 1) * (HALF - side * off)  # 4/3 (√2-1) r で 4 分の 1 の円に近い
    p1, p2 = p0 - handle * u1, p3 - handle * u2
    t = np.linspace(0, 1, 49)[:, None]
    curve = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3
    return [tuple(q) for q in (p0 + u1, *curve, p3 + u2)]


@functools.lru_cache(maxsize=32)
def junction_ruts(ends, wide, wheels=WHEELS):
    """丁字・十字のわだち（0〜1）。まっすぐ抜ける道の帯は区間と同じ位置で切らずに通し（升の中ほどは薄く）、隣り合う口は
    右左折の弧で結ぶ（丁字の枝の帯は、両側の弧に分かれる）。重なりは濃い方を取る（足さない）。通行の向きで絵が変わらない
    ように、左側通行と右側通行の両方の線を描く"""
    ruts = np.zeros_like(X)
    center = TURN_THROUGH + (1 - TURN_THROUGH) * ramp(np.hypot(X, Y), 1.5, 4.5)
    for i, e1 in enumerate(ends):
        if (-e1[0], -e1[1]) in ends:
            along, across = (X * e1[0] + Y * e1[1]) / HALF, np.abs(X * e1[1] - Y * e1[0]) / HALF
            ruts = np.maximum(ruts, center * wheel_marks(across, wide, wheels) * (along > -0.1))
        for e2 in ends[i + 1:]:
            if e1[0] * e2[0] + e1[1] * e2[1]:
                continue
            for side, strength in ((1, 1.0), (-1, TURN_WIDE)):
                for off in (w * M for w in wheels):
                    ruts = np.maximum(ruts, strength * ramp(distance_near(turn_path(e1, e2, side, off), wide), wide, 0.08))
    ruts.flags.writeable = False  # キャッシュを呼び出し元が書き換えないように
    return ruts


# ---------------------------------------------------------------- 石畳の道路（#1408）
@functools.cache
def _sett_table():
    return np.random.default_rng(SETT_SEED).random((8, 128, 128))


def sett_rand(k, i, j):
    """石の番号 (i, j) ごとの 0〜1 の乱数。k は種類"""
    return _sett_table()[k, np.mod(i, 128), np.mod(j, 128)]


def courses(s, u, pitch, count, long):
    """道に沿う距離 s・横の位置 u に、間隔 pitch の列を並べ、列の中を長さ long の石に分ける（目地は列ごとにずらす）。
    返すのは (目地までの距離, 石の番号 2 つ, 石の中の位置 -1〜1 が 2 つ)。count 列で一回り"""
    row = np.floor(s / pitch).astype(int)
    key = np.mod(row, count)
    v = s - row * pitch
    q = u / long + 0.5 * np.mod(key, 2) + 0.30 * sett_rand(0, key, 0 * key) + 40
    j = np.floor(q).astype(int)
    cut = lambda n: n + 0.34 * (sett_rand(1, key, n) - 0.5)  # 石の長さをそろえすぎない
    j = np.where(q < cut(j), j - 1, np.where(q >= cut(j + 1), j + 1, j))
    lo, hi = cut(j), cut(j + 1)
    gap = np.minimum(np.minimum(v, pitch - v), np.minimum(q - lo, hi - q) * long)
    return gap, key, j, 2 * v / pitch - 1, 2 * (q - lo) / (hi - lo) - 1


def bent(paths):
    """円弧の曲がり（点が 3 つ以上の 1 本の経路。way.json の profile の curve が "arc" の道）"""
    return len(paths) == 1 and len(paths[0]) > 2


def polyline_frame(path):
    """折れ線の各画素の (沿う距離, 横の位置, 沿う向きの x, y)。沿う距離は升に入った所が 0、横の位置は沿う向きの左が正"""
    line = [p[:2] for p in path]
    before, inner = Edge.inner_length(line)
    near, s, u = np.full_like(X, 1e9), np.zeros_like(X), np.zeros_like(X)
    tx, ty, at = np.zeros_like(X), np.zeros_like(X), -before
    for a, b in zip(line, line[1:]):
        d, t = segment(a, b)
        long = math.hypot(b[0] - a[0], b[1] - a[1])
        dx, dy = (b[0] - a[0]) / long, (b[1] - a[1]) / long
        pick = d < near
        near = np.where(pick, d, near)
        s = np.where(pick, at + t, s)
        u = np.where(pick, (Y - a[1]) * dx - (X - a[0]) * dy, u)
        tx, ty = np.where(pick, dx, tx), np.where(pick, dy, ty)
        at += long
    return s, u, (tx, ty), inner


def road_frame(paths):
    """1 本の道の (沿う距離 s, 横の位置 u, 沿う向きの単位ベクトル, 1 升の長さ)。s は升の辺で 0。向きは画面の上で決まった側へそろえる"""
    a, b = np.array(paths[0][0][:2], float), np.array(paths[0][-1][:2], float)
    d = (b - a) / math.hypot(*(b - a))
    if d[0] < -1e-6 or (abs(d[0]) < 1e-6 and d[1] < 0):
        d = -d
    diag = abs(d[0]) > 0.1 and abs(d[1]) > 0.1
    c = np.zeros(2)
    if diag:  # 道の中心の線の上で、升の辺の中点の間の真ん中
        n = np.array((-d[1], d[0]))
        c = n * float(n @ a)
    long = TILE / math.sqrt(2) if diag else TILE
    return (X - c[0]) * d[0] + (Y - c[1]) * d[1] + long / 2, (Y - c[1]) * d[0] - (X - c[0]) * d[1], d, long


def laid_setts(look, s, u, long):
    """列に並べた石。long は升の 1 辺に当たる長さ（斜めは対角の半分で、列の数もそれに合わせて減らす）"""
    n = look["rows"] if long == TILE else round(look["rows"] * 0.75)
    return courses(s, u, long / n, n, look["long"])


def sett_stones(look, paths, ends):
    """升の石: (目地までの距離, 番号 2 つ, 石の中の位置 2 つ（画面の左が負になる向き）)"""
    if len(paths) == 1:
        if bent(paths):  # 石は弧に沿って並べる。列の数は弧の長さに合わせる
            s, u, d, long = polyline_frame(paths[0])
            gap, i, j, a, b = courses(s, u, long / round(look["rows"] * long / TILE), round(look["rows"] * long / TILE), look["long"])
        else:
            s, u, d, long = road_frame(paths)
            gap, i, j, a, b = laid_setts(look, s, u, long)
        return gap, i, j, a * d[0] - b * d[1], a * d[1] + b * d[0]
    # 丁字・十字: 通り抜ける道の列を升の中へ通し、交わる道の列は、口から車道の端までで受ける
    ns = {(0, HALF), (0, -HALF)} <= set(ends) and not {(HALF, 0), (-HALF, 0)} <= set(ends)
    main = laid_setts(look, (Y if ns else X) + HALF, (-X if ns else Y), TILE)
    side = laid_setts(look, (X if ns else Y) + HALF, (Y if ns else -X), TILE)
    if len(ends) in (0, 4):  # 十字: 対角の線で分け、どの口からも列がそのまま入る
        pick = np.abs(X) < np.abs(Y)
    else:
        arm = next(e for e in ends if (-e[0], -e[1]) not in ends)
        pick = X * arm[0] / HALF + Y * arm[1] / HALF > 9.0 * M
    out = [np.where(pick, side[q], main[q]) for q in range(3)]
    turn = lambda v, flip: (-v[4], v[3]) if flip else (v[3], v[4])
    (ma, mb), (sa, sb) = turn(main, ns), turn(side, not ns)
    return (*out, np.where(pick, sa, ma), np.where(pick, sb, mb))


def paving_setts(look, paths, ends, ruts, snow=False):
    """石を敷いた面の色（線形の RGB）。ruts は車輪の通る帯の濃さ（0〜1）"""
    gap, i, j, a, b = sett_stones(look, paths, ends)
    seam = ramp(gap, 0.085, 0.030)
    tone = 1 + look["vary"] * (2 * sett_rand(2, i, j) - 1) + 0.10 * (noise(3, 71) - 0.5) + 0.10 * (noise(7, 72) - 0.5)
    lit = 1 - look["relief"] * np.clip(a + b, -1.2, 1.2) * (1 - 0.5 * ruts)  # 光は画面の左（x も y も負の側）から
    k = look["base"] * tone * lit * (1 + look["worn"] * ruts)
    pick, at = sett_rand(3, i, j), 0.0
    rgb = np.zeros((*X.shape, 3))
    for color, share in look["tones"]:
        rgb = np.where(((pick >= at) & (pick < at + share))[..., None], np.asarray(color), rgb)
        at += share
    rgb = rgb * k[..., None] * np.asarray(WARM)
    if snow:  # 濡れて暗い石（黄みは抜く。雪のそばだと土色に濁って見える）と、目地に残る雪
        return blend((0.80 * k)[..., None] * np.asarray(WARM), SNOW_LO, 0.34 * seam * (1 - 0.7 * ruts))
    return rgb * (1 - look["joint"] * (1 - 0.45 * ruts) * seam)[..., None]


def shown(value):
    """描いた後に緑が value（0〜255）になる、平らな面の色（線形）。0.727 は舗装の明るさから測った、光の倍率"""
    v = value / 255
    return np.where(v > 0.04045, ((v + 0.055) / 1.055) ** 2.4, v / 12.92) / 0.727 / WARM[1]


def crossing_setts(ends, half):
    """丁字・十字の口の、歩いて渡る所の平らな石（帯の濃さ, 目地, 石ごとの乱数）。舗装の道の横断歩道と同じ場所・同じ幅"""
    cover, seam, tone = np.zeros_like(X), np.zeros_like(X), np.zeros_like(X)
    for n, (ex, ey) in enumerate(ends):
        along = np.abs((X * ex + Y * ey) / HALF - (half + CROSS_AT * M) * np.sign((X * ex + Y * ey) + 1e-9))
        across = (Y * ex - X * ey) / HALF
        wide, reach = half - 0.72 * M, CROSS_HALF * M
        on = ramp(along, reach + 0.02, reach - 0.02) * ramp(np.abs(across), wide + 0.02, wide - 0.02) * ((X * ex + Y * ey) > 0)
        unit = 2 * wide / 12
        q = across / unit + 40
        j = np.floor(q).astype(int)
        gap = np.minimum(np.minimum(q - j, j + 1 - q) * unit, np.abs(along - reach))
        new = on > cover
        cover = np.maximum(cover, on)
        seam = np.where(new, ramp(gap, 0.085, 0.03), seam)
        tone = np.where(new, sett_rand(4, j, 0 * j + n), tone)
    return cover, seam, tone


def sett_road_image(look, paths, corners, half, wear, lane, snow):
    """road_image の石畳の版（引数は同じ）"""
    edge = road_edge(paths, corners, half)
    into = edge.into
    ends = exits(paths)
    rut = np.zeros_like(X)
    wide = 0.36
    for path in wear:
        fade = 1.0
        if len(paths) == 1 and max(abs(path[0][0]), abs(path[0][1])) < HALF - 0.01:
            (ax, ay), (bx, by) = path[0][:2], path[-1][:2]
            fade = ramp(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / math.hypot(bx - ax, by - ay), 0.0, 1.6)
        rut = np.maximum(rut, fade * wheel_marks(distance(path) / lane, wide))
    if len(ends) > 2:
        rut = junction_ruts(tuple(ends), wide)
    rgb = paving_setts(look, paths, ends, rut, snow)
    if look["crosswalk"] and len(ends) > 2:
        cover, seam, tone = crossing_setts(ends, half)
        flat = shown(look["flat"] + 8 * np.floor(tone * 3)) * (1 - 0.34 * seam)  # 明るさは 8 段きざみの段の真ん中に置く（境だと面がまだらになる）
        rgb = blend(rgb, tint(flat), cover)
    # 側溝: 場所・幅・石の並びは街の道路と同じ（境でつながる）
    gutter, tone, joint = look["gutter"]
    b = (0.2 + gutter) * M * half / (9.0 * M)
    gap, block = edge.blocks(988)
    dirt = ramp(into - b, 0.42, 0.0) * (0.55 + 0.45 * noise(23, 73))  # 側溝のきわにたまる土
    rgb = rgb * (1 - 0.20 * dirt[..., None])
    g = tone * (1 + 0.10 * block + 0.16 * (noise(17, 51) - 0.5)) * (1 - joint * ramp(gap, 0.075, 0.03))
    rgb = blend(rgb, tint(g), ramp(into, b + 0.012, b - 0.012))
    rgb *= (1 - 0.40 * ramp(np.abs(into - b), 0.045, 0.01))[..., None]
    if (len(paths) > 1 or len(ends) < 2) and not bent(paths):  # マンホールも街の道路と同じ場所。弧の曲がりには置かない（同じ所に並んで目立つ。#1697）
        d = np.hypot(X - MANHOLE[0], Y - MANHOLE[1])
        rgb = blend(rgb, tint(0.105 + 0 * X), ramp(d, 0.27, 0.23))
        rgb = blend(rgb, tint(0.028 + 0.034 * (np.mod(np.floor((X - MANHOLE[0]) / 0.13) + np.floor((Y - MANHOLE[1]) / 0.13), 2))), ramp(d, 0.20, 0.17))
    if snow:  # 路肩に残る雪は街の道路と同じ形
        w = into / lane + 0.20 * (noise(7, 61) - 0.5) + 0.12 * (noise(19, 62) - 0.5)
        cover = 0.20 * ramp(w, 1.02, 0.86) + 0.22 * ramp(w, 0.62, 0.46) + 0.24 * ramp(w, 0.32, 0.18)
        flake = noise(26, 63)[..., None]
        rgb = blend(rgb, SNOW_LO + (SNOW_HI - SNOW_LO) * flake, cover)
    return rgb


# ---------------------------------------------------------------- 土の道（#1408）
EARTH, DRY = np.array((0.170, 0.122, 0.072)), np.array((0.215, 0.165, 0.102))  # 踏み固めた土と、路肩の乾いた土


def dirt_road_image(look, paths, corners, half, wear, lane, snow):
    """road_image の土の道の版（引数は同じ）。色の 4 枚目は透けない度合いで、縁を不ぞろいに抜いて地面を見せる
    （緑は塗らない。砂漠や雪の少ない土地の地面と合わなくなるため）。丁字・十字の内側の角は corners で丸まる"""
    into = road_edge(paths, corners, half).into / lane
    ends = exits(paths)
    rut = np.zeros_like(X)
    for path in wear:
        fade = 1.0
        if len(paths) == 1 and max(abs(path[0][0]), abs(path[0][1])) < HALF - 0.01:
            (ax, ay), (bx, by) = path[0][:2], path[-1][:2]
            fade = ramp(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / math.hypot(bx - ax, by - ay), 0.0, 1.6)
        rut = np.maximum(rut, fade * wheel_marks(distance(path) / lane, look["rut_wide"]))
    if len(ends) > 2:
        rut = junction_ruts(tuple(ends), look["rut_wide"])
    ragged = into + look["ragged"] * ((noise(9, 85) - 0.5) + 0.55 * (noise(27, 86) - 0.5))  # 縁の出入り
    tone = 1 + 0.18 * (noise(5, 81) - 0.5) + 0.18 * (noise(17, 82) - 0.5) + 0.16 * (noise(41, 83) - 0.5)
    rgb = EARTH * tone[..., None]
    rgb = blend(rgb, DRY * tone[..., None], ramp(ragged, 1.15, 0.45))
    rgb = rgb * (1 - look["rut"] * rut)[..., None]
    pebble = ramp(noise(60, 84), 0.74, 0.84) * (1 - rut)  # 小石
    rgb = blend(rgb, np.asarray((0.26, 0.22, 0.17)), look["pebble"] * pebble)
    if snow:  # 縁ほど多く残る雪
        w = into + 0.20 * (noise(7, 61) - 0.5) + 0.12 * (noise(19, 62) - 0.5)
        cover = (0.45 * ramp(w, 1.5, 1.1) + 0.3 * ramp(w, 0.95, 0.7) + 0.15) * (1 - 0.55 * rut)
        rgb = blend(rgb, SNOW_LO + (SNOW_HI - SNOW_LO) * noise(26, 63)[..., None], cover)
    alpha = ramp(ragged, look["cut"] - 0.03, look["cut"] + 0.03)
    return np.dstack([rgb, alpha])


# ---------------------------------------------------------------- 中速の道路（#1530）
def tone_of(rgb):
    """描いた後に rgb（0〜255）になる、平らな面の色（線形）"""
    return np.array([float(shown(v)) for v in rgb]) * WARM


def lane_ruts(paths, ends, wear, lane, wide, wheels=WHEELS):
    """車輪の通る帯の濃さ（0〜1）。行き止まりは端の手前で消す"""
    if len(ends) > 2:
        return junction_ruts(tuple(ends), wide, wheels)
    rut = np.zeros_like(X)
    for path in wear:
        fade = 1.0
        if len(paths) == 1 and max(abs(path[0][0]), abs(path[0][1])) < HALF - 0.01:
            (ax, ay), (bx, by) = path[0][:2], path[-1][:2]
            fade = ramp(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / math.hypot(bx - ax, by - ay), 0.0, 1.6)
        rut = np.maximum(rut, fade * wheel_marks(distance(path) / lane, wide, wheels))
    return rut


FAR = 1e9
PX = 11.45  # 升の辺に平行な線の、太さの 1 単位の画素数（線に直角に測る）。斜めの升の線は向きで違う（thick）
JOINT_PX, SEAM_PX, DASH_PX = 0.80, 0.80, 0.72  # 目地・縦の目地・破線の半分の太さ（画素）


def thick(n):
    """向き n（単位ベクトル）に直角な線の、太さの 1 単位の画素数"""
    if min(abs(n[0]), abs(n[1])) < 0.1:
        return PX
    return 12.8 * math.sqrt(2) if n[0] * n[1] > 0 else 6.4 * math.sqrt(2)


def below(n):
    """向き n に直角な線を、画面の下（縦の線は右）へ 1.7 画素ずらす量（描く単位）"""
    step = 1.7 / thick(n)
    down = 1 if n[0] - n[1] > 0.1 or (abs(n[0] - n[1]) <= 0.1 and n[0] > 0) else -1  # 画面の下は x が正・y が負の向き
    return n[0] * step * down, n[1] * step * down


def moved(mask, by):
    """模様を by（描く単位）だけずらす"""
    return np.roll(mask, (round(by[1] * DENSITY), round(by[0] * DENSITY)), (0, 1))


def stroke(px, half):
    """線の濃さ（0〜1）。px は線の真ん中からの画素数、half は半分の太さ"""
    return ramp(px, half + 0.35, half - 0.35)


def concrete_plan(look, paths, ends, half):
    """コンクリートの版の割り: [(道に直角の目地, 向き), ...]・[(縦の目地, 向き), ...]・破線（どれも線の濃さ 0〜1）・版ごとの差の濃さ"""
    straight, slant = look["slabs"]
    white, *counts, shift = look["dash"] or (None, 4, 3, 0.0)

    def dashes(s, u, long, k):  # 道に沿う距離 s（升の辺で 0）・横の位置 u の破線
        pitch = long / counts[long != TILE]
        off = np.abs(np.mod(s / pitch - shift + 0.5, 1) - 0.5) * pitch
        near = ramp(off, pitch / 4 + 0.03, pitch / 4 - 0.03) if look["dash"] else np.zeros_like(X)
        return near * stroke(np.abs(u) * k, DASH_PX), 1 - near  # 線の濃さと、縦の目地を残す所（線の下では引かず、線の端とすき間なくつなぐ）

    if len(ends) < 3:
        s, u, d, long = road_frame(paths)
        n, side = (straight, slant)[long != TILE], np.array((-d[1], d[0]))
        pitch = long / n
        start = 0.0 if long != TILE else 0.5  # 最初の目地の位置（版の長さが 1）
        off = np.abs(np.mod(s / pitch - start + 0.5, 1) - 0.5) * pitch
        if long != TILE:  # 斜め: 辺の中点を通る目地は、外側の半分がこの升、内側の半分が隣の升に入り、どちらも縦の目地で終わる。升の外へ出る切れ端は描かない
            off = np.where((s > -pitch / 4) & (s < long + pitch / 4), off, FAR)
        across = stroke(off * thick(d), JOINT_PX)
        # 升の辺に掛かる版（直線は番号 0、斜めは両端）はいつも地の色で、隣の升・丁字・十字とそろう
        table = {2: ((0, 1), (0, 0)), 3: ((0, 1, 0), (0, 0, 1)), 4: ((0, 1, 0, 1), (0, 0, 1, 0))}[n]
        if long != TILE:
            table = (tuple(int(0 < i < n - 1) for i in range(n)), (0,) * n)
        k = np.mod(np.floor(s / pitch + start).astype(int), n)
        tone = np.where(u > 0, np.array(table[0])[k], np.array(table[1])[k]).astype(float)
        dash, rest = dashes(s, u, long, thick(side))
        return [(across, d)], [(rest * stroke(np.abs(u) * thick(side), SEAM_PX), side)], dash, tone
    # 丁字・十字: 口ごとに、真ん中の四角の辺へ目地を置く。口の無い側の四角の辺は、道の縁なので置かない
    across, along, dash = [], [], np.zeros_like(X)
    ax, ay = np.abs(X), np.abs(Y)
    inside = np.maximum(ax, ay) < half
    closed = [e for e in ((HALF, 0), (0, HALF), (-HALF, 0), (0, -HALF)) if e not in ends]
    for ex, ey in ends:
        ex, ey = ex / HALF, ey / HALF
        t, u = X * ex + Y * ey, Y * ex - X * ey
        across.append((stroke(np.where(np.abs(u) < half, np.abs(t - half), FAR) * PX, JOINT_PX), (ex, ey)))
        seam = stroke(np.where(t > half, np.abs(u), FAR) * PX, SEAM_PX)
        line, rest = dashes(t + HALF, u, TILE, PX)
        along.append((seam * rest, (-ey, ex)))
        dash = np.maximum(dash, (t > half) * line)
    cut = lambda at, n, where=True: along.append((stroke(np.where(inside & where, np.abs(at), FAR) * thick(n), SEAM_PX), n))
    if look["center"] == "quarter":
        cut(X, (1, 0))
        cut(Y, (0, 1))
    elif look["center"] == "diagonal":  # 丁字は、枝の側だけを対角にし、通り抜ける道の縦の目地を通す
        near = X * -closed[0][0] + Y * -closed[0][1] > 0 if closed else True
        r = 1 / math.sqrt(2)
        cut((X - Y) * r, (r, -r), near)
        cut((X + Y) * r, (r, r), near)
        if closed:
            cut(*((X, (1, 0)) if closed[0][0] else (Y, (0, 1))))
    elif look["center"] != "single":
        raise ValueError(look["center"])
    for axis in look.get("through", ()):  # 優先の道（分岐の絵）は、破線が升の中も通る
        dash = np.maximum(dash, dashes((X, Y)[axis] + HALF, (Y, X)[axis], TILE, PX)[0])
    return across, along, dash, np.zeros_like(X)


def concrete_image(look, paths, corners, half, wear, lane, snow):
    """road_image の、コンクリート舗装の版（引数は同じ）"""
    into = road_edge(paths, corners, half).into / lane
    ends = exits(paths)
    wheels, wide = look["tracks"]
    if len(ends) > 2:  # 右左折の弧は、重なりの間に三角の斑や細かい網の模様が残るので描かない。太い帯の端は真ん中の四角の目地に置く
        rut = look["cross_rut"] * (np.maximum(np.abs(X), np.abs(Y)) <= half)
        for ex, ey in ((HALF, 0), (0, HALF), (-HALF, 0), (0, -HALF)):
            t = (X * ex + Y * ey) / HALF
            if (ex, ey) not in ends:  # 丁字の口の無い側: 縁の明るい帯を、隣の升から切らずに通す
                rut = rut * ramp(t - max(wheels) * M, wide, 0.08)
        for ex, ey in ends:
            t, u = (X * ex + Y * ey) / HALF, (Y * ex - X * ey) / HALF
            if look["cross_track"]:  # どの口の帯も、升の中心の線まで細くして延ばす（重なりは濃い方を取る）
                rut = np.maximum(rut, (t > -0.1) * wheel_marks(np.abs(u), look["cross_track"], wheels))
            through = not look["cross_track"] and len(ends) == 3 and (-ex, -ey) in ends
            rut = np.maximum(rut, (t > (-0.1 if through else half)) * wheel_marks(np.abs(u), wide, wheels))
    else:
        rut = lane_ruts(paths, ends, wear, lane, wide, tuple(wheels))
    across, along, dash, tone = concrete_plan(look, paths, ends, half)
    ground = np.array(look["wet"] if snow else look["slab"], float)
    less = lambda drop: tone_of(ground - np.asarray(drop))
    rgb = np.broadcast_to(less(0), (*X.shape, 3))
    if look["tone"]:
        drop, patchy = look["tone"]
        rgb = blend(rgb, less(drop), tone * (ramp(noise(7, 98) + 0.5 * (noise(19, 99) - 0.5), 0.46, 0.50) if patchy else 1.0))
    if not snow:  # 雪の日は濡れて一様
        rgb = blend(rgb, rgb * less(look["rut"]) / less(0), rut)
        rgb = blend(rgb, less(look["stain"]), ramp(into + 0.16 * (noise(9, 97) - 0.5), 0.26, 0.10))  # 縁の土の汚れ
        if look["soil"]:
            drop, reach, ragged = look["soil"]
            rgb = blend(rgb, less(drop), ramp(into + ragged * (noise(8, 87) - 0.5) + 0.5 * ragged * (noise(23, 88) - 0.5), reach + 0.03, reach - 0.03))
    if look["bevel"]:
        for mask, n in across + along:
            rgb = blend(rgb, less(-look["bevel"]), moved(mask, below(n)))
    lines = lambda marks: np.maximum.reduce([mask for mask, _ in marks])
    rgb = blend(rgb, less(look["wet_joint" if snow else "joint"]), lines(across))
    rgb = blend(rgb, less(look["wet_seam" if snow else "seam"]), lines(along))
    if snow:  # 縁の雪は目地の上にもかぶさる
        w = into + 0.20 * (noise(7, 61) - 0.5) + 0.12 * (noise(19, 62) - 0.5)
        cover = 0.35 * ramp(w, 0.95, 0.75) + 0.60 * ramp(w, 0.50, 0.34)
        rgb = blend(rgb, SNOW_LO + (SNOW_HI - SNOW_LO) * noise(26, 63)[..., None], cover)
    return blend(rgb, tone_of(look["dash"][0]), dash) if look["dash"] else rgb


def through_axes(lines):
    """中央線が升の端から端まで通る向き（0 は東西、1 は南北）"""
    long = lambda path, i: abs(path[-1][i] - path[0][i]) >= TILE - 0.01
    return tuple(i for i in (0, 1) if any(line[2:] and line[2] in CENTER_KINDS and long(line[0], i) and not long(line[0], 1 - i) for line in lines))


def road_image(look, paths, corners, half, wear, lane, snow):
    """路面の平面の絵。half は舗装の半幅、wear は車輪の通る経路、lane は車線の横の倍率"""
    if "rows" in look:  # 石畳（SETTS）
        return sett_road_image(look, paths, corners, half, wear, lane, snow)
    if "ragged" in look:  # 土の道（DIRTS）
        return dirt_road_image(look, paths, corners, half, wear, lane, snow)
    if "slab" in look:  # コンクリート舗装（MIDS）
        return concrete_image(look, paths, corners, half, wear, lane, snow)
    edge = road_edge(paths, corners, half)
    into = edge.into
    k = asphalt()
    # わだち: 車輪の通る 2 本の帯（中心から 4.0m・5.9m）。縁はなだらかに消す
    rut = np.zeros_like(X)
    wide, vary = look["mark"]
    for path in wear:
        d = distance(path) / lane
        fade = 1.0
        if getattr(path, "fade", False):
            fade = ramp(np.hypot(X - path[0][0], Y - path[0][1]), 0.3, 2.0)
        if len(paths) == 1 and max(abs(path[0][0]), abs(path[0][1])) < HALF - 0.01:  # 行き止まり: 端の手前で消す（帯が輪になってつながらない）
            (ax, ay), (bx, by) = path[0][:2], path[-1][:2]
            fade = fade * ramp(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / math.hypot(bx - ax, by - ay), 0.0, 1.6)
        rut = np.maximum(rut, fade * wheel_marks(d, wide))
    if len(exits(paths)) > 2:
        rut = junction_ruts(tuple(exits(paths)), wide)
    k *= 1 - look["rut"] * rut * (1 + vary * (noise(5, 15) - 0.5))  # 濃さを長いむらで変える
    ends = exits(paths)
    hole = len(paths) > 1 or len(ends) < 2  # 丁字・十字・行き止まり
    dark, share = look["crack"]
    net = np.maximum(cracks(4, 41, 0.040) * ramp(noise(7, 46), 0.40, 0.55), cracks(13, 43, 0.034) * ramp(noise(5, 45), 0.60, 0.72))
    k *= 1 - dark * net * ramp(noise(5, 47), 0.9 - share, 1.05 - share)
    rgb = tint(BASE * k)
    if look["crosswalk"] and len(ends) > 2:
        rgb = blend(rgb, tint(PAINT + 0 * X), crosswalk_paint(ends, half))

    if look["gutter"]:
        wide, tone, joint = look["gutter"]
        b = (0.2 + wide) * M * half / (9.0 * M)
        gap, block = edge.blocks(988)
        g = tone * (1 + 0.10 * block + 0.16 * (noise(17, 51) - 0.5))
        g = g * (1 - joint * ramp(gap, 0.075, 0.03))
        rgb = blend(rgb, tint(g), ramp(into, b + 0.012, b - 0.012))
        rgb *= (1 - 0.40 * ramp(np.abs(into - b), 0.045, 0.01))[..., None]  # 路面との境
        if hole and not bent(paths):  # マンホール: 鉄のふたと、周りのコンクリートの輪。弧の曲がり（経路の端が辺と認められず hole が真になる）には置かない（同じ所に並んで目立つ。#1776）
            d = np.hypot(X - MANHOLE[0], Y - MANHOLE[1])
            rgb = blend(rgb, tint(0.105 + 0 * X), ramp(d, 0.27, 0.23))
            rgb = blend(rgb, tint(0.028 + 0.034 * (np.mod(np.floor((X - MANHOLE[0]) / 0.13) + np.floor((Y - MANHOLE[1]) / 0.13), 2))), ramp(d, 0.20, 0.17))
    if snow:  # 路肩に残る雪: 縁ほど濃い。まだらの境は波打たせる
        # 斜めの道は幅が lane 倍なので、雪の幅もそろえる（升の辺で、直線の升の雪とつながる）
        w = into / lane + 0.20 * (noise(7, 61) - 0.5) + 0.12 * (noise(19, 62) - 0.5)
        cover = 0.20 * ramp(w, 1.02, 0.86) + 0.22 * ramp(w, 0.62, 0.46) + 0.24 * ramp(w, 0.32, 0.18)
        flake = noise(26, 63)[..., None]
        rgb = blend(rgb, SNOW_LO + (SNOW_HI - SNOW_LO) * flake, cover)
    return rgb


def curb_image(look, paths, corners, half):
    edge = road_edge(paths, corners, half)
    gap, block = edge.blocks(988)
    return tint(look["curb"] * (1 + 0.09 * block) * (1 - 0.45 * ramp(gap, 0.07, 0.03)), (1.0, 0.985, 0.95))


def install_road(R, name, least=30):
    """差し替え: 道路の組み立て（AMI の build_road）に渡す材質。形は変えない。返す関数は、描いた後に呼んで、当たったことを
    確かめる。least は、違う形の路面の数の下限（夏と雪 × 直線・行き止まり・斜め・丁字・十字）"""
    looks = {**ROADS, **SETTS, **DIRTS, **MIDS}
    if name not in looks:
        raise SystemExit(f"[ami_way] 道路の look は {'・'.join(looks)}: {name}")
    look, scope = looks[name], R.road_sheet.__globals__
    build, keys = scope["build_road"], {}
    form = inspect.signature(build)

    def dressed(*args, **kw):
        bound = form.bind(*args, **kw)
        bound.apply_defaults()
        v = bound.arguments
        paths, corners, scale = v["paths"], v["corners"] or (), v["scale"]
        half = scope["PAVED_HALF"] * v["hw"] / scope["ROAD_HW"] * scale
        snow = "snow" in (v["groups"] or ())
        wear = paths if v["wear_paths"] is None else v["wear_paths"]
        key = (tuple(tuple((round(p[0], 3), round(p[1], 3)) for p in q) for ps in (paths, wear) for q in ps), len(corners), round(half, 3), snow)
        dress = look
        if "slab" in look:  # 中央の破線は、縦の目地とずれないように、路面の絵に描く
            dress = dict(look, through=through_axes(v["lines"]) if len(exits(paths)) > 2 else ())
            v["lines"] = [line for line in v["lines"] if not (line[2:] and line[2] in CENTER_KINDS)]
            key += (dress["through"],)
        tag = f"pak256_surface_{name}_{keys.setdefault(key, len(keys))}"
        top = lambda: material(tag, lambda: road_image(dress, paths, corners, half, wear, 1.0 if scale == 1.0 else scope["DIAG_EDGE"], snow), level=look.get("level", True))
        skin = dict(v["skin"] or {}, **{n: top for n in ("asphalt", "oil", "wear0", "wear1", "wear2", "slush0", "slush1", "slush2")})
        if not snow and look["curb"]:
            skin["edge_curb"] = lambda: material(tag + "_curb", lambda: curb_image(look, paths, corners, half))
        v["skin"] = skin
        if look["crosswalk"] and len(exits(paths)) > 2:
            v["lines"] = drop_junction_lines(v["lines"])
        obs = build(*bound.args, **bound.kwargs)
        obs = drop_wear_parts(obs) if (v.get("prof") or {}).get("paved_edge") else obs
        if "only" in look:  # 土の道は路面の床だけ（歩道・縁石・線・路肩の板を外す）
            obs = drop_parts(obs, look["only"])
        return obs

    scope["build_road"] = dressed

    def check():
        if len(keys) < least:
            raise SystemExit(f"[ami_way] 道路の路面の差し替えが当たらない（AMI の build_road の呼び方が変わった）: {len(keys)}")
    return check


# ---------------------------------------------------------------- 路面電車の軌道
def tram_image(look, paths, k):
    """軌道の床の平面の絵。レールの間と、経路に囲まれた所は道路と同じ舗装、レールの外は敷石。k は横幅の倍率（斜めは 1/√2）"""
    tone, unit, vary, joint = look["sett"]
    edge = Edge([[tuple(p[:2]) for p in path] for path in paths], np.ones_like(X, bool), unit)
    u = edge.into / (k * M)  # 経路の中心からの距離（m）
    rgb = tint(BASE * asphalt())
    gap, block = edge.blocks(954)
    g = tone * (1 + vary * block + 0.12 * (noise(17, 52) - 0.5)) * (1 - joint * ramp(gap * unit, 0.09, 0.03))
    g *= 1 + (look["edge"] - 1) * ramp(u, 1.16, 1.24)
    return blend(rgb, tint(g), ramp(u, 0.72, 0.76) * ramp(u, 1.68, 1.62))


def tram_cobble_image(look, paths, k, snow):
    """石の軌道の床の平面の絵（引数は tram_image と同じで、snow は雪の行。床の幅 k は使わない。床の外は部品の形で切れる）。
    石の並びは、下に敷く石畳の道と同じになるように、升の口の向きから決める。丁字・十字は道の列の分け方、ほかはいちばん長い経路の向き"""
    ends = exits(paths)
    laid = paths if len(ends) > 2 else [max(paths, key=lambda p: math.hypot(p[-1][0] - p[0][0], p[-1][1] - p[0][1]))]
    laid = [[p[0], p[-1]] for p in laid]  # 弧の石にするのは道だけ。軌道の床の石は、経路の端を結んだ向きに並べる（#1697）
    return paving_setts(SETTS[look["cobble"]], laid, ends, np.zeros_like(X), snow)


def install_tram(R, name):
    """差し替え: 軌道の組み立て（AMI の assemble）に渡す、床・縁・さびの帯の材質。レールと溝は変えない。返す関数は、描いた後に呼んで、
    当たったことを確かめる"""
    if name not in TRAMS:
        raise SystemExit(f"[ami_way] 軌道の look は {'・'.join(TRAMS)}: {name}")
    look, scope = TRAMS[name], R.track_sheet.__globals__
    build, keys, last, hits = scope["assemble"], {}, [], set()
    floor = ("tram_edge", "tram_bed", "tram_gore", "rust0", "rust1")
    if "cobble" in look:
        paint = lambda lines, k, snow: tram_cobble_image(look, lines, k, snow)
    else:
        paint = lambda lines, k, snow: tram_image(look, lines, k)

    def dressed(parts, paths, *args, **kw):
        names = {p.name for p in parts}
        if names != {"tram_gore"}:  # すき間を埋める部品は、経路を 1 本だけ渡して作られる。升の経路の全部を使う
            last[:] = paths
        k = (kw.get("widths") or {}).get("bed", 1.0)
        snow = "snow" in (kw.get("groups") or ())
        key = (tuple(tuple((round(p[0], 3), round(p[1], 3)) for p in q) for q in last), round(k, 3), snow)
        tag, lines = f"pak256_surface_{name}_{keys.setdefault(key, len(keys))}", list(last)
        hits.update(names & set(floor))
        kw["skin"] = dict(kw.get("skin") or {}, **{n: lambda: material(tag, lambda: paint(lines, k, snow), level=True) for n in floor})
        return build(parts, paths, *args, **kw)

    scope["assemble"] = dressed

    def check():
        snowless = "cobble" in look and not any(key[2] for key in keys)  # 石の軌道は、雪の行が夏の石のままだと当たりの外れ
        if hits != set(floor) or len(keys) < 15 or snowless:  # 直線・行き止まり・斜め・曲がり・丁字・十字
            raise SystemExit(f"[ami_way] 軌道の敷石の差し替えが当たらない（AMI の軌道の部品が変わった）: {sorted(hits)}・{len(keys)}")
    return check


# ---------------------------------------------------------------- 運河
DIAGONALS = {"diag_sw": [(-1, -1)], "diag_nw": [(-1, 1)], "diag_ne": [(1, 1)], "diag_se": [(1, -1)],
             "close1": [(-1, 1), (1, -1)], "close2": [(1, 1), (-1, -1)]}


def canal_edge(name, arms, bank, unit):
    """水面の縁。arms はつながる辺（nsew の文字）、bank は升の辺から水面の縁まで"""
    w, far = HALF - bank, HALF + 2
    if name in DIAGONALS:
        lines, inside = [], np.zeros_like(X, bool)
        for dx, dy in DIAGONALS[name]:
            t = X * dx + Y * dy
            inside |= (t > bank) & (t < TILE - bank)
            for c in (bank, TILE - bank):  # 直線 dx·x + dy·y = c
                p, q = np.array((dx, dy)) * c / 2, np.array((dy, -dx)) * far
                lines.append([p - q, p + q])
        return Edge(lines, inside, unit)
    sides = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}
    inside = (np.abs(X) < w) & (np.abs(Y) < w)
    for d in arms:
        dx, dy = sides[d]
        inside |= (X * dx + Y * dy > 0) & (np.abs(X * dy + Y * dx) < w)
    lines = []
    for (a, b) in (("n", "e"), ("e", "s"), ("s", "w"), ("w", "n")):  # 角ごとに、両側の腕の有無で縁の形が決まる
        (ax, ay), (bx, by) = sides[a], sides[b]
        corner = np.array((ax + bx, ay + by)) * w
        to_a = corner + np.array((ax, ay)) * (far - w) if a in arms else np.array((ax, ay)) * w
        to_b = corner + np.array((bx, by)) * (far - w) if b in arms else np.array((bx, by)) * w
        lines.append([to_a, corner, to_b])
    # まっすぐな縁は 1 本につなぐ（目地の間隔を通しで取る）
    for a, b, c in (("n", "s", "e"), ("n", "s", "w"), ("e", "w", "n"), ("e", "w", "s")):
        if a in arms and b in arms and c not in arms:
            (ax, ay), (cx, cy) = sides[a], sides[c]
            lines = [q for q in lines if not all(abs(p[0] * cx + p[1] * cy - w) < 1e-6 for p in q)]
            lines.append([(cx * w - ax * far, cy * w - ay * far), (cx * w + ax * far, cy * w + ay * far)])
    return Edge(lines, inside, unit)


def water_image(look, edge):
    into = edge.into
    ripple = waves(71, (9, 17), (-2, 3), 22)
    broad = noise(3, 72) + 0.6 * noise(7, 73) - 0.8
    k = 1 + look["ripple"] * (0.60 * clamp(ripple, -1.6, 1.6) + 0.10 * broad)  # 大きいむらは升ごとの繰り返しが目につくので弱く
    k += 0.9 * look["ripple"] * ramp(ripple, 1.35, 1.9)  # 波の頭の光
    k *= 1 - 0.03 * ramp(into, 1.2, 3.2)  # 中ほどは深い
    rgb = np.dstack([k * v for v in look["water"]])
    # 岸の近く: 水の中に見える護岸（石積みなら石が並ぶ）が、深くなって消える
    color, wide, strong, courses = look["shoal"]
    gap, block = edge.blocks(977)
    stones = 1 + courses * block * 0.8
    if courses:
        stones = stones * (1 - courses * ramp(gap, 0.12, 0.04)) * (1 - 0.7 * courses * ramp(np.abs(into - 0.20), 0.05, 0.02))
    t = strong * ramp(into + 0.10 * (noise(15, 74) - 0.5), wide, 0.02)
    rgb = blend(rgb, np.dstack([stones * v for v in color]), t)
    return rgb * (1 - 0.42 * ramp(into, 0.10, 0.03))[..., None]  # 笠石の下の影


def coping_image(look, edge):
    tone, _, vary, joint = look["stone"]
    gap, block = edge.blocks(977)
    length = look["stone"][1]
    k = 1 + vary * block + 0.16 * (noise(15, 81) - 0.5)
    k *= 1 - joint * ramp(gap * length, *JOINT)
    k *= 1 - 0.22 * ramp(-edge.into, 0.07, 0.02)  # 水際の濡れ
    return tint(tone * k, STONE)


def bank_image(look, edge):
    out = -edge.into - 0.5 * M  # 笠石の外の縁からの距離
    k = 1 + 0.24 * (noise(9, 91) - 0.5) + 0.20 * (noise(24, 92) - 0.5)
    k *= 1 + 0.10 * ramp(np.abs(out - 0.55), 0.30, 0.10)  # 人の歩く真ん中は踏まれて明るい
    k *= 1 - 0.26 * ramp(out, 0.09, 0.02)
    rgb = np.dstack([k * v for v in look["bank"]])
    wide, tone, shift, vary, joint = look["paved"]
    wide *= M
    gap, block = edge.blocks(955, shift)
    g = tone * (1 + vary * block + 0.12 * (noise(13, 93) - 0.5)) * (1 - joint * ramp(gap * look["stone"][1], *JOINT))
    g *= 1 - 0.34 * ramp(np.abs(out - wide), 0.06, 0.02)
    rgb = blend(rgb, tint(g, STONE), ramp(out, wide + 0.02, wide - 0.02))
    near = ramp(out, 0.62, 1.05)  # 草: 外の縁に多い
    tuft = ramp(noise(30, 94) + 0.5 * noise(10, 95), 1.12 - 0.6 * look["weeds"], 1.24 - 0.6 * look["weeds"]) * near
    return blend(rgb, np.dstack([(0.150 + 0.05 * noise(30, 96)) * v for v in (0.66, 1.0, 0.28)]), tuft)


def install_canal(R, name, sloped=False):
    """差し替え: 運河の部品（AMI の canal_build と、ami_way_blender.canal_bank の足す岸の道）の材質。canal_bank の後に呼ぶ。
    雪の日の笠石と岸は雪のまま。返す関数は、描いた後に呼んで、当たったことを確かめる。
    坂の水面は平らな所と同じ光にする。sloped は、呼ぶ側が後から坂にする部品のために、全部をそうする（高架の運河・運河の橋。#1276）"""
    if name not in CANALS:
        raise SystemExit(f"[ami_way] 運河の look は {'・'.join(CANALS)}: {name}")
    look, scope = CANALS[name], R.canal_sheet.__globals__
    build, exits_of, hits = scope["canal_build"], scope["exits_of"], set()
    edges = {}

    def dressed(cell, slope, snow, st=scope["ROAD_STYLE"], slope_name=None):
        obs = build(cell, slope, snow, st, slope_name)
        arms = exits_of(cell)
        shape = cell if cell in DIAGONALS else "".join(sorted(arms)) or "single"
        if shape not in edges:
            edges[shape] = canal_edge(cell, arms, st["bank"], look["stone"][1])
        edge = edges[shape]
        tag = f"pak256_surface_{name}_{shape}"
        level = "all" if slope or sloped else False
        make = {"canal_water": lambda: material(f"{tag}_water{'_level' if level else ''}", lambda: water_image(look, edge), 0.5, level=level)}
        if not snow:
            stone = lambda: material(tag + "_coping", lambda: coping_image(look, edge), 0.9, look["wet"])
            make.update(canal_coping=stone, canal_wall=stone, canal_bank=lambda: material(tag + "_bank", lambda: bank_image(look, edge), 0.95))
        for ob in obs:
            part = next((p for p in make if ob.name.startswith(p)), None)
            if part:
                m = make[part]()
                for i in range(len(ob.data.materials)):
                    ob.data.materials[i] = m
                hits.add((part, shape))
        return obs

    scope["canal_build"] = dressed

    def check():
        missing = {(p, s) for p in ("canal_water", "canal_coping", "canal_bank") for s in ("ns", "ew", "ens", "diag_sw")} - hits
        if missing:
            raise SystemExit(f"[ami_way] 運河の材質の差し替えが当たらない（AMI の運河の部品の名前が変わった）: {sorted(missing)}")
    return check
