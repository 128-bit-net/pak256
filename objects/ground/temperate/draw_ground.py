"""地面一式（温帯）の絵と dat を書き出す。MIT License。

使い方（このフォルダで）:
    python -X utf8 draw_ground.py [出力先]     出力先の既定はこのフォルダ。Outside は出力先の隣の Outside/ に出る

pak256.LongScale の地面は、タイルが 256px（菱形は幅 256・高さ 128）、高さ 1 段が 32px
（simuconf.tab の tile_height = 8）。形・光・つなぎ目・線はこのスクリプトが、気候・水・壁の模様は ground_art.py が描く
（numpy が要る。温帯の草の元の絵だけは Blender。blender/render_grass.py）。他の pak の絵は使わない。
どの絵も、タイルの並び方（斜め格子）の周期に合わせてあるので、隣のタイルと継ぎ目なく並ぶ。
決め事は docs/ground.md にまとめてある。

書き出すもの（dat の Name ＝ 本体が探す名前。drawn する PNG は 256 マスのシート）:
    Outside / ClimateTexture / LightTexture / ShoreTrans / SlopeTrans / Water /
    Slopes / Basement / Fence / Marker / Borders
Shore は作らない（本体が坂の形だけで絵を選ぶので、描いた帯が水から外れる。docs/ground.md）。
"""
import functools
import math
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
from specialcolors import SPECIAL as _SPECIAL  # noqa: E402
from greys import level_art  # noqa: E402

CELL = 256          # 1 マス = 1 タイルの幅
STEP = 32           # 高さ 1 段の画素（tile_height = 8 → 256/8）
COPYRIGHT = "pak256.LongScale チーム"


def rgba(r, g, b, a=255):
    """色を 0..255 に丸め、特別な色に当たるときは青を 1 ずらす。"""
    r = max(0, min(255, int(round(r))))
    g = max(0, min(255, int(round(g))))
    b = max(0, min(255, int(round(b))))
    if (r << 16 | g << 8 | b) in _SPECIAL:
        b = b + 1 if b < 255 else b - 1
    return (r, g, b, a)


# ---------------------------------------------------------------- 雑音（斜め格子の周期つき）

def _hash(i, j, seed):
    h = (i * 374761393 + j * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h ^= h >> 16
    return (h & 0xFFFF) / 65535.0


def _smooth(t):
    return t * t * t * (t * (t * 6 - 15) + 10)


@functools.lru_cache(maxsize=None)
def _cell_corners(i, j, nu, nv, seed):
    """雑音の格子の升 (i, j) の 4 隅の乱数。同じ升を何百画素も引くので覚えておく。"""
    i0, i1 = i % nu, (i + 1) % nu
    j0, j1 = j % nv, (j + 1) % nv
    return _hash(i0, j0, seed), _hash(i1, j0, seed), _hash(i0, j1, seed), _hash(i1, j1, seed)


def vnoise(u, v, nu, nv, seed):
    """周期 (nu, nv) 個の格子の値の雑音。u, v は 0..1 を 1 周期とする座標。0..1 を返す。"""
    fu, fv = u * nu, v * nv
    i, j = math.floor(fu), math.floor(fv)
    tu, tv = _smooth(fu - i), _smooth(fv - j)
    a, b, c, d = _cell_corners(i, j, nu, nv, seed)
    return (a + (b - a) * tu) * (1 - tv) + (c + (d - c) * tu) * tv


# ---------------------------------------------------------------- タイルの形

def corner_ys(sw, se, ne, nw):
    return 192 - STEP * sw, 256 - STEP * se, 192 - STEP * ne, 128 - STEP * nw


def column_span(sw, se, ne, nw):
    """列 x ごとに、地面が覆う行の範囲 [上, 下) を返す（上は含み、下は含まない。隣のタイルと隙間も重なりも出ない）。"""
    sy, ey, ny, wy = corner_ys(sw, se, ne, nw)
    spans = []
    for x in range(CELL):
        xc = x + 0.5
        if xc < 128:
            t = sy + (wy - sy) * xc / 128
            b = sy + (ey - sy) * xc / 128
        else:
            t = wy + (ny - wy) * (xc - 128) / 128
            b = ey + (ny - ey) * (xc - 128) / 128
        spans.append((t, b))
    return spans


def covered(spans, x, y):
    t, b = spans[x]
    return t <= y < b


def new_cell():
    return Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))


def from_pixels(pix):
    im = new_cell()
    im.putdata(pix)
    return im


# ---------------------------------------------------------------- 光の絵（LightTexture）

FLAT_LIGHT = 134    # 平らな地面の明るさ（本体の掛け算で、模様の色がそのまま出る）
SHADE = {1: 116, 2: 102}  # 陰の面の明るさ（傾き 1・2）。108・90 では升ごとの貼り合わせに見えた（#1354）
LIT = {1: 152, 2: 160}  # 光の当たる面の明るさ（傾き 1・2）。陰と同じ幅（160・186）だと雪が真っ白になる（#233）
RIDGE = 0.22        # 丘と凹みの角の中央の縦の線で、左右の面を混ぜる幅の半分（升の幅の半分が 1。28px）
FADE = 0.5          # 1 隅だけ違う形などを、平らな側の隅へ向けて平らの明るさに近づける割合


@functools.lru_cache(maxsize=None)
def _dots():
    """0〜1 に均した細かい点の並び（周期つき）。途中の明るさを、隣り合う 2 刻みの点の割合にする。"""
    import numpy as np
    import ground_field as F
    f = F.band(1358, 1.0, 7.0, ss=1)
    order = np.empty(f.size)
    order[np.argsort(f, axis=None, kind="stable")] = np.arange(f.size)
    f = (order.reshape(f.shape) + 0.5) / f.size
    return np.concatenate([f, f])


def lightmap(sw, se, ne, nw):
    """坂の形ごとの光の絵。本体は各色を 5 ビット（8 の倍数へ切り捨て）で読むので、刻みで組み立てる。"""
    import numpy as np
    import ground_field as F
    if min(sw, se, ne, nw) >= 1:        # 全部が上がった形は使われない（平らと同じにする）
        sw = se = ne = nw = 0
    top, bottom = np.array(column_span(sw, se, ne, nw)).T
    y, x = np.mgrid[0:CELL, 0:CELL]
    mask = (y >= top) & (y < bottom)
    # 平らと、傾き 1・2 の面の刻みは、決めた値のまま書く。間の刻みは、刻みの真ん中の値
    greys = np.arange(32) * 8 + 4
    for v in (FLAT_LIGHT, *LIT.values(), *SHADE.values()):
        greys[v >> 3] = v

    face = np.full(mask.shape, float(ne - sw))      # 傾き。正は光の当たる面、負は陰の面
    if sw == ne and (se == sw) != (nw == sw):
        # 丘と凹みの、奥と手前の角。南西と北東が同じ高さで、南東か北西の片方だけが違う形: 丘は 3・6・27・54（1 隅だけ
        # 上げた形。#232）、凹みは 13・26・37・74（1 隅だけ下げた形。#233）。南西-北東で分けると 2 面とも平らと同じ
        # 明るさになるので、中央の縦の線で左右の斜面の明るさに分け、線の近くはなだらかに混ぜる（#1354）
        k = F.smooth(-1, 1, (x + 0.5 - 128) / 128 / RIDGE)
        face = (se + nw - 2 * sw) * (1 - k) + (2 * ne - nw - se) * k
    elif any((sw, se, ne, nw)):
        # 画素ごとの地面の点 (u, v)（u は北西→北東、v は北西→南西、0..1）
        d, s0 = (x + 0.5 - 128) / 128, (y - 128) / 64
        t = s0.astype(float)
        for _ in range(60):             # 2 段の急な形でも振れないように、半分ずつ寄せる
            u, v = np.clip((t + d) / 2, 0, 1), np.clip((t - d) / 2, 0, 1)
            h = nw * (1 - u) * (1 - v) + ne * u * (1 - v) + sw * (1 - u) * v + se * u * v
            t = 0.5 * t + 0.5 * (s0 + h / 2)
        # 一方の面に続く形は傾きのまま。1 隅だけ違う形などは、平らな側の隅へ向けて平らの明るさに近づける（#1354）
        bend = (ne - nw) * (1 - v) + (se - sw) * v - (sw - nw) * (1 - u) - (se - ne) * u
        face = face * (1 - FADE) + np.clip(bend, min(0, ne - sw), max(0, ne - sw)) * FADE
    steps = [value >> 3 for value in (SHADE[2], SHADE[1], FLAT_LIGHT, LIT[1], LIT[2])]
    level = np.floor(np.interp(face, (-2, -1, 0, 1, 2), steps) + _dots()).astype(int)
    level = np.minimum(level, LIT[2] >> 3)          # これを超えると雪が白く飛ぶ

    out = np.zeros((CELL, CELL, 4), np.uint8)
    for step in np.unique(level[mask]):
        b = int(greys[step])
        out[mask & (level == step)] = rgba(b, b, b)
    return Image.fromarray(out)


def flat_diamond(color_fn):
    """平らなタイルの形に color_fn(x, y) の色を塗る。"""
    spans = column_span(0, 0, 0, 0)
    pix = [(0, 0, 0, 0)] * (CELL * CELL)
    for y in range(128, CELL):
        for x in range(CELL):
            if covered(spans, x, y):
                pix[y * CELL + x] = color_fn(x, y)
    return from_pixels(pix)


# ---------------------------------------------------------------- 気候の絵（ClimateTexture）

# 本体の気候の番号の順（温帯が 4）。色と模様は、ground_art.py の CLIMATES（同じ順）が持つ
CLIMATES = [("water",), ("desert",), ("tropic",), ("mediterran",), ("temperate",),
            ("tundra",), ("rocky",), ("arctic",)]


def _art():
    """模様を作る部品（numpy が要る）。ここの形の関数だけを使う物（GUI・検査）には読ませない。"""
    import ground_art
    return ground_art


def from_array(v):
    """RGB か RGBA の配列を、RGBA の絵にする。"""
    return Image.fromarray(v).convert("RGBA")


def climate_texture(index):
    return from_array(_art().climate(index))


# ---------------------------------------------------------------- つなぎ目の絵（SlopeTrans・ShoreTrans）

# 本体は、坂の形ごとにこの絵を回して使う。回す前の絵（回転 0）で、四隅の高さ (sw, se, ne, nw)。
# 絵の座標は、左上が南西、右上が北西、左下が南東、右下が北東（ground_desc.cc の create_alpha_tile）。
SLOPE_TRANS_CORNERS = [
    (0, 0, 1, 1),   # 0: 南（北西+北東）
    (0, 1, 1, 1),   # 1: 北西+北東+南東
    (0, 0, 1, 0),   # 2: 北東
    (0, 1, 0, 1),   # 3: 南東+北西
    (0, 0, 2, 2),   # 4: 南 x2
    (0, 2, 2, 2),   # 5
    (0, 0, 2, 0),   # 6
    (0, 2, 0, 2),   # 7
    (0, 0, 1, 2),   # 8: 北西 x2 + 北東
    (2, 0, 1, 0),   # 9: 南西 x2 + 北東
    (0, 1, 1, 2),   # 10
    (2, 1, 2, 0),   # 11
    (2, 2, 1, 0),   # 12
    (0, 1, 2, 1),   # 13
    (2, 2, 2, 2),   # 14: 全部 x2
]


# 境の乱れ: (格子の数, 大きさ) の重ね。大きい格子で境をうねらせ、小さい格子で縁をぎざぎざにする
SLOPE_OCTAVES = ((14, 0.16), (36, 0.12), (80, 0.025))
SHORE_OCTAVES = ((12, 0.045), (32, 0.028), (72, 0.012))   # 岸の乱れ。大きくすると、草や雪の小さい島が水に残る（#1021）
EDGE_BAND = 0.12    # 縁からこの幅（絵の 1 辺を 1）で、辺の乱れから内側の乱れへ移る


def _edge_value(t, d, n, seed):
    """絵の辺の乱れ（-1..1）。t は辺に沿う位置、d は辺からの距離。本体は絵を回し、裏返して使うので、
    どの辺も同じ形で、t と 1-t でも同じにする（隣のタイルと境がつながる）。隅では 0。"""
    v = vnoise(t, d, n, n, seed) + vnoise(1 - t, d, n, n, seed) - 1
    return v * math.sin(math.pi * t) ** 0.5


@functools.lru_cache(maxsize=2)     # SlopeTrans は全部の絵が同じ seed なので使い回す
def _noise(size, octaves, seed, edge_seed):
    """画素ごとの乱れの表。内側は seed の 2 次元の雑音、縁は edge_seed の辺の乱れ。"""
    out = []
    for y in range(size):
        fy = (y + 0.5) / size
        for x in range(size):
            fx = (x + 0.5) / size
            dx, dy = min(fx, 1 - fx), min(fy, 1 - fy)
            d, t = (dx, fy) if dx < dy else (dy, fx)
            k = min(1.0, d / EDGE_BAND)
            win = k * k * (3 - 2 * k)
            total = 0.0
            for n, amp in octaves:
                inner = vnoise(fx, fy, n, n, seed + n) * 2 - 1
                total += amp * (inner * win + _edge_value(t, d, n, edge_seed + n + 500) * (1 - win))
            out.append(total)
    return out


def _field(corners, size=256, radial=None):
    """四隅の高さから、絵の各画素の値（0〜2 ほど）の表を作る。
    radial = (R, 混ぜる割合) のとき、角からの距離で広がる項を混ぜる（海岸で、角のまわりに陸が丸く残る）。"""
    sw, se, ne, nw = corners
    pts = ((0, 0, sw), (1, 0, nw), (0, 1, se), (1, 1, ne))
    out = []
    for y in range(size):
        fy = (y + 0.5) / size
        for x in range(size):
            fx = (x + 0.5) / size
            h = sw * (1 - fx) * (1 - fy) + nw * fx * (1 - fy) + se * (1 - fx) * fy + ne * fx * fy
            if radial:
                rad = 0.0
                for px, py, v in pts:
                    if v > 0:
                        rad = max(rad, v * (1 - math.hypot(fx - px, fy - py) / radial[0]))
                h = h * (1 - radial[1]) + max(h, rad) * radial[1]
            out.append(h)
    return out


def _step(h, edge, width):
    t = min(1.0, max(0.0, (h - (edge - width)) / (2 * width)))
    return _smooth(t)


def _disc(size, radius, noise, amount):
    """中央の円。円の内側が 0、外側が 1 の表（円のふちは noise で amount だけ乱す）。"""
    out = []
    for y in range(size):
        fy = (y + 0.5) / size
        for x in range(size):
            fx = (x + 0.5) / size
            d = math.hypot(fx - 0.5, fy - 0.5) + amount * noise[y * size + x]
            out.append(_step(d, radius, 0.03))
    return out


def slope_trans(index):
    corners = SLOPE_TRANS_CORNERS[index]
    noise = _noise(CELL, SLOPE_OCTAVES, 3, 3)
    if index == 14:                      # 四隅とも重ねるとき: 中央だけ元の気候を残す
        pix = [rgba(0, v * 248, 0) for v in _disc(CELL, 0.2, noise, 0.3)]
    else:
        pix = []
        for h, e in zip(_field(corners), noise):
            g = _step(h + e, 0.5, 0.05)
            b = _step(h + e, 1.5, 0.05)
            pix.append(rgba(0, g * 248, b * 248))
    im = Image.new("RGBA", (CELL, CELL))
    im.putdata(pix)
    return im


# 浜（海岸）。四隅は陸の側を 1 とする（本体が水の隅を引いて渡す）。赤い所に水が出る。
SHORE_TRANS_CORNERS = [
    (0, 0, 1, 1),
    (0, 1, 1, 1),
    (0, 0, 1, 0),
    (0, 1, 0, 1),
    (0, 0, 1, 1), (0, 1, 1, 1), (0, 0, 1, 0), (0, 1, 0, 1),   # 4〜7: 2 段の坂用（0〜3 と同じ）
    (0, 0, 1, 1), (0, 1, 1, 1), (0, 0, 1, 0),                 # 8〜10
]


# 水の外に重ねる浅瀬: (水ぎわから帯の端のぼかしの中央まで, ぼかしの幅の半分, 水の濃さ)。距離は _field の値。外へもっと薄い段を足すと、
# 雪と砂漠の明るい地面で灰色の縁に見える（#1021）
SHORE_SHALLOWS = ((0.028, 0.012, 0.55),)


def shore_trans(index):
    noise = _noise(CELL, SHORE_OCTAVES, 17 + index * 101, 17)   # 内側の形は絵ごとに変え、縁は共通
    if index == 11:                      # 四隅とも水の斜面: 四隅に水、中央に陸が丸く残る
        pix = [rgba(v * 255, 0, 0) for v in _disc(CELL, 0.4, noise, 0.5)]
    else:
        pix = []
        for h, e in zip(_field(SHORE_TRANS_CORNERS[index], radial=(1.6, 0.5)), noise):
            a = 1.0 - _step(h + e, 0.3, 0.025)                      # 水（不透明）
            for out, width, depth in SHORE_SHALLOWS:                # 浅瀬（水を薄く重ねる）
                a = max(a, depth * (1.0 - _step(h + e, 0.3 + out, width)))
            pix.append(rgba(a * 255, 0, 0))
    im = Image.new("RGBA", (CELL, CELL))
    im.putdata(pix)
    return im


# ---------------------------------------------------------------- 水（Water）

WATER_FRAMES = 8
WATER_DEPTHS = 6


def water_cell(depth, frame):
    """水 1 コマ。平らなタイルの形に、水の模様を塗る。"""
    im = from_array(_art().F.square(_art().water_torus(depth, frame)))
    im.putalpha(flat_diamond(lambda x, y: (0, 0, 0, 255)).getchannel("A"))
    return Image.composite(im, new_cell(), im.getchannel("A"))


# ---------------------------------------------------------------- 壁（Slopes・Basement）

def wall_shape(kind, h1, h2):
    """壁 1 枚の形（L モードの絵。壁の画素が 255）。kind: 0 = 左（南西→北西）、1 = 奥（北西→北東）。
    h1・h2 は始めと終わりの高さ（段。負は下がる）。"""
    if kind == 0:
        x0, base0, x1, base1 = 0, 192, 128, 128
    else:
        x0, base0, x1, base1 = 128, 128, 256, 192
    top0 = base0 - STEP * h1
    top1 = base1 - STEP * h2
    im = Image.new("L", (CELL, CELL), 0)
    for x in range(x0, x1):
        f = (x + 0.5 - x0) / (x1 - x0)
        base = base0 + (base1 - base0) * f
        top = top0 + (top1 - top0) * f
        for y in range(max(0, int(top) - 1), min(CELL, int(base) + 1)):
            if top <= y < base:
                im.putpixel((x, y), 255)
    return im


def wall(name, kind, h1, h2):
    """壁 1 枚。name は slope（自然の壁）か basement（人工の壁）。"""
    import numpy as np
    return from_array(_art().wall(name, kind, np.asarray(wall_shape(kind, h1, h2)) > 0))


# 壁の絵の並び: 番号 = h1 + h2*3（h1・h2 は 0〜2）、9・10 は片方が下がる形（本体の grund.cc の get_back_image_from_diff）
WALL_SHAPES = [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2), (2, 2), (-1, 1), (1, -1)]


# ---------------------------------------------------------------- 印・境界（Marker・Borders）

def edge_pixels(sw, se, ne, nw, front, width, dy=0):
    """地面の縁の上に乗る帯の画素 (x, y)。front は下の辺（南西→南東→北東）、False は上の辺（南西→北西→北東）。

    列ごとに、地面の画素（column_span の上 ≤ 行 < 下）の端から width 行を取る。地面の縁と画素単位で重なり、
    両端の高さが同じ辺は横 2px・縦 1px の階段になる。線を引く道具（ImageDraw.line）は、端の点の割り算で階段が崩れる（#112）。
    dy は絵を上下にずらす量（GeneralTools のカーソル）。
    """
    for x, (t, b) in enumerate(column_span(sw, se, ne, nw)):
        top, bottom = math.ceil(t), math.ceil(b) - 1
        rows = range(max(top, bottom - width + 1), bottom + 1) if front else range(top, min(bottom, top + width - 1) + 1)
        for y in rows:
            yield x, y + dy


def edge_cell(sw, se, ne, nw, front, colors):
    """地面の縁の帯。colors は外の端の行から内へ順の色で、その数が帯の幅。"""
    im = new_cell()
    width = len(colors)
    ends = {}
    for x, y in edge_pixels(sw, se, ne, nw, front, width):
        top, bottom = ends.get(x, (y, y))
        ends[x] = (min(top, y), max(bottom, y))
    for x, (top, bottom) in ends.items():
        for y in range(top, bottom + 1):
            i = bottom - y if front else y - top   # 手前の線は下の端が外、奥の線は上の端が外
            im.putpixel((x, y), colors[i])
    return im


# 印は、外の端から明るい線・橙・暗い縁（雪の上でも草の上でも読める。隣の升の印と合わさると、明るい線が
# 真ん中に来て暗い縁が両側に付く）。格子は、下の地面が透ける灰色の 2 行
# （外の暗い行は夜の地面の上で、内の明るい行は地下の表示の黒い背景で見える）。
# 半透明の色は、本体が赤 3・緑 4・青 3 ビットに落とす。丸めても灰色が残る値にする（暗い値は緑に寄り、
# 黒い背景の地下の表示で見えなくなる）
MARKER_COLORS = (rgba(255, 214, 90), rgba(255, 138, 0), rgba(70, 28, 0))
BORDER_COLORS = (rgba(32, 32, 32, 208), rgba(64, 64, 64, 208))


# ---------------------------------------------------------------- シートと dat

class Sheet:
    def __init__(self, name, cols, rows):
        self.name = name
        self.cols = cols
        self.rows = rows
        self.im = Image.new("RGBA", (cols * CELL, rows * CELL), (0, 0, 0, 0))

    def put(self, row, col, cell):
        self.im.paste(cell, (col * CELL, row * CELL))

    def ref(self, row, col):
        return f"{self.name}.{row}.{col}"

    def save(self, outdir):
        self.im.save(os.path.join(outdir, self.name + ".png"))


def write_dat(outdir, filename, obj_name, lines, comment=""):
    text = ["# " + comment] if comment else []
    text += ["Obj=ground", f"Name={obj_name}", f"copyright={COPYRIGHT}"] + lines
    with open(os.path.join(outdir, filename), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(text) + "\n")


def build_all(outdir):
    os.makedirs(outdir, exist_ok=True)

    # Outside（地図の外。この絵の幅が、本体のタイルの幅を決める）
    # 本体は pak のフォルダの ground.Outside.pak を先に読むので、この 1 枚だけ別のフォルダ（Outside）に置く
    outside_dir = os.path.join(os.path.dirname(os.path.abspath(outdir)), "Outside")
    os.makedirs(outside_dir, exist_ok=True)
    sheet = Sheet("outside", 1, 1)
    sheet.put(0, 0, flat_diamond(lambda x, y: rgba(28, 32, 44)))
    sheet.save(outside_dir)
    write_dat(outside_dir, "outside.dat", "Outside", [f"Image[0][0]={sheet.ref(0, 0)}"],
              "地図の外のタイル。この絵の幅（256）が本体のタイルの幅になる")

    # ClimateTexture（8 気候。温帯が 4。0 の水は Water が描くので下絵だけ）
    sheet = Sheet("texture-climate", 8, 1)
    lines = []
    for i in range(8):
        sheet.put(0, i, climate_texture(i))
        lines.append(f"# {CLIMATES[i][0]}")
        lines.append(f"Image[{i}][0]={sheet.ref(0, i)}")
    sheet.save(outdir)
    write_dat(outdir, "texture-climate.dat", "ClimateTexture", lines)

    # LightTexture（坂 81 通り。番号 = sw + 3*se + 9*ne + 27*nw、各隅 0〜2）
    sheet = Sheet("texture-lightmap", 9, 9)
    lines = []
    cache = {}
    for i in range(81):
        sw, se, ne, nw = i % 3, (i // 3) % 3, (i // 9) % 3, i // 27
        key = (0, 0, 0, 0) if min(sw, se, ne, nw) >= 1 else (sw, se, ne, nw)
        if key not in cache:
            cache[key] = lightmap(*key)
        sheet.put(i // 9, i % 9, cache[key])
        lines.append(f"# sw{sw} se{se} ne{ne} nw{nw}")
        lines.append(f"Image[{i}][0]={sheet.ref(i // 9, i % 9)}")
    sheet.save(outdir)
    write_dat(outdir, "texture-lightmap.dat", "LightTexture", lines,
              "番号 = sw + 3*se + 9*ne + 27*nw（各隅の高さ 0〜2）")

    # ShoreTrans（海岸のつなぎ目 12 枚）
    sheet = Sheet("texture-shore", 4, 3)
    lines = []
    for i in range(12):
        sheet.put(i // 4, i % 4, shore_trans(i))
        lines.append(f"Image[{i}][0]={sheet.ref(i // 4, i % 4)}")
    sheet.save(outdir)
    write_dat(outdir, "texture-shore.dat", "ShoreTrans", lines)

    # SlopeTrans（気候・雪線のつなぎ目 15 枚）
    sheet = Sheet("texture-slope", 4, 4)
    lines = []
    for i in range(len(SLOPE_TRANS_CORNERS)):
        sheet.put(i // 4, i % 4, slope_trans(i))
        lines.append(f"Image[{i}][0]={sheet.ref(i // 4, i % 4)}")
    sheet.save(outdir)
    write_dat(outdir, "texture-slope.dat", "SlopeTrans", lines)

    # Water（深さ 6 段、どの深さも 8 コマで動く）
    sheet = Sheet("water", WATER_FRAMES, WATER_DEPTHS)
    lines = []
    for depth in range(WATER_DEPTHS):
        # 本体は深さごとに「その深さの絵の、今のコマ」を引く（grund.cc）ので、どの深さも全コマ要る
        for f in range(WATER_FRAMES):
            sheet.put(depth, f, water_cell(depth, f))
            lines.append(f"Image[{depth}][{f}]={sheet.ref(depth, f)}")
    sheet.save(outdir)
    write_dat(outdir, "water.dat", "Water", lines, "深さ 0 が浅い水、1〜5 が深い水。どれも 8 コマで動く")

    # Slopes（自然の壁）・Basement（人工の壁）。左 11 枚 + 奥 11 枚
    for fname, objname, note in (
        ("slope", "Slopes", "自然の壁。番号 0〜10 が左（南西→北西）、11〜21 が奥（北西→北東）"),
        ("basement", "Basement", "人工の壁（建物の基礎）。並びは Slopes と同じ"),
    ):
        sheet = Sheet(fname, 11, 2)
        lines = []
        for kind in (0, 1):
            for n, (h1, h2) in enumerate(WALL_SHAPES):
                idx = kind * 11 + n
                if n == 0:
                    lines.append(f"Image[{idx}][0]=-")
                    continue
                sheet.put(kind, n, wall(fname, kind, h1, h2))
                lines.append(f"# h1={h1} h2={h2}")
                lines.append(f"Image[{idx}][0]={sheet.ref(kind, n)}")
        if fname == "basement":
            level_art(sheet.im, "ground/temperate/basement")  # コンクリートの灰色が赤紫に寄らないように（#949）
        sheet.save(outdir)
        write_dat(outdir, fname + ".dat", objname, lines, note)

    # Fence（自然の柵 3 枚 + 建物の柵 3 枚。左だけ・奥だけ・両方）。絵は blender/render_fence.py が描き、ここは dat だけを書く
    lines = [f"Image[{art * 3 + kind}][0]=fences.{art}.{kind}" for art in (0, 1) for kind in range(3)]
    write_dat(outdir, "fences.dat", "Fence", lines, "0〜2 が自然の柵（左・奥・両方）、3〜5 が建物の柵")

    # Marker（地面の印。前 27 枚 = sw + 3*se + 9*ne、奥 27 枚 = 27 + sw + 3*ne + 9*nw）
    sheet = Sheet("marker", 9, 6)
    lines = []
    for i in range(27):
        sw, se, ne = i % 3, (i // 3) % 3, i // 9
        sheet.put(i // 9, i % 9, edge_cell(sw, se, ne, 0, True, MARKER_COLORS))
        lines.append(f"Image[{i}][0]={sheet.ref(i // 9, i % 9)}")
    for j in range(27):
        sw, ne, nw = j % 3, (j // 3) % 3, j // 9
        k = 27 + j
        sheet.put(k // 9, k % 9, edge_cell(sw, 0, ne, nw, False, MARKER_COLORS))
        lines.append(f"Image[{k}][0]={sheet.ref(k // 9, k % 9)}")
    sheet.save(outdir)
    write_dat(outdir, "marker.dat", "Marker", lines,
              "前（番号 0〜26）は南西→南東→北東の線、奥（27〜53）は南西→北西→北東の線")

    # Borders（格子の線。奥の線 27 枚。番号 = 南西 + 3*北東 + 9*北西。本体の get_border_image）
    sheet = Sheet("borders", 9, 3)
    lines = []
    for i in range(27):
        sw, ne, nw = i % 3, (i // 3) % 3, i // 9
        sheet.put(i // 9, i % 9, edge_cell(sw, 0, ne, nw, False, BORDER_COLORS))
        lines.append(f"Image[{i}][0]={sheet.ref(i // 9, i % 9)}")
    sheet.save(outdir)
    write_dat(outdir, "borders.dat", "Borders", lines,
              "番号 = 南西 + 3*北東 + 9*北西。南西→北西→北東の線（Marker の奥と同じ形）")


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    build_all(out)
    print("done:", out)
