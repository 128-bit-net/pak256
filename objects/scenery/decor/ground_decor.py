"""地面の飾り（ground_obj）を、1 升ぶんの模様から平地と 1 段の坂 14 種の絵にする部品（numpy と Pillow）。MIT License。

模様は升の地面の座標 (u, v) の上で作る。u は北西の角から北東へ（画面の右下）、v は北西から南西へ（画面の左下）で、
どちらも 0〜1 が 1 升。模様は両方向に 1 周期にする（隣の升と続けて 1 枚に見える）。模様の関数は次の 2 つの面を返す。

    colour: (N, N, 3) の色（0〜255。光と影を付ける前の色）。行が v、列が u
    height: (N, N) の地面からの高さ（m）

地面が透ける物（茂み・下草）は、面でなく葉の小さな塊（点）の並びで渡す（open_sheet）。

面で渡す物は、この部品が太陽の向きの光と影（地面・建物と同じ向き）を付け、坂の形に投影し、地面の光の絵（LightTexture）と
同じ明るさを面ごとに掛ける。点で渡す物は、呼ぶ側が光を付けた色と地面の影を作る（坂の向きの明るさは stand が掛けるので、
呼ぶ側は掛けない）。坂の面の割り方は objects/ground/temperate/draw_ground.py の lightmap と同じ。
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "objects", "ground", "temperate"))
import draw_ground  # noqa: E402
import ground_field as F  # noqa: E402
import shadow  # noqa: E402

CELL = 256
N = 512                       # 模様の 1 升の細かさ
SS = 4                        # 画面の 1px の分割
PX_M = 6.86                   # 地面の 1m の横の px（1 升 = 181px = 26.4m）
PX_UP = 5.94                  # 高さ 1m の画面の px
STEP = draw_ground.STEP       # 地面の高さ 1 段の画面の px
CLEAR = (231, 255, 255)
COPYRIGHT = "pak256.LongScale チーム"
# 本体に無い気候の名前。どの気候のくじにも入らないので、重みのある飾りのアドオンを足しても勝手に生えない。
# 手で置くには menuconf.tab の引数の先頭を 10,（気候を見ない）にする（docs/scenery.md）。
CLIMATES = "hidden"
# 坂の番号 = sw + 3*se + 9*ne + 27*nw。平地と 1 段の坂 14 種（全部の角が上がる形は使わない）
SLOPES = tuple(sorted(sw + 3 * se + 9 * ne + 27 * nw
                      for sw in (0, 1) for se in (0, 1) for ne in (0, 1) for nw in (0, 1) if not (sw and se and ne and nw)))
COLUMNS = 5                   # シートの横のマスの数
SLOPE_ROWS = 3                # 季節 1 つの行の数（15 の形）


def corners(slope):
    return slope % 3, slope // 3 % 3, slope // 9 % 3, slope // 27 % 3   # sw, se, ne, nw


def faces(slope, u, v):
    """坂の形の、点 (u, v) の地面の高さ（段）と傾き (gu, gv)。面は 2 枚の三角形。"""
    sw, se, ne, nw = corners(slope)
    if sw == ne and (se == sw) != (nw == sw):      # 丘・凹みの奥と手前の角は、北西-南東で分ける
        first = u < v
        gu = np.where(first, se - sw, ne - nw)
        gv = np.where(first, sw - nw, se - ne)
        return nw + gu * u + gv * v, gu, gv
    first = u + v < 1                              # 南西-北東で分ける
    gu = np.where(first, ne - nw, se - sw)
    gv = np.where(first, sw - nw, se - ne)
    base = np.where(first, nw, sw + ne - se)
    return base + gu * u + gv * v, gu, gv


def light_factor(gu, gv):
    """面の明るさ（平地が 1）。LightTexture と同じ値。"""
    tilt = gu - gv
    table = {0: draw_ground.FLAT_LIGHT}
    table.update({k: v for k, v in draw_ground.LIT.items()})
    table.update({-k: v for k, v in draw_ground.SHADE.items()})
    out = np.ones(tilt.shape)
    for k, b in table.items():
        out[tilt == k] = b / draw_ground.FLAT_LIGHT
    return out


SKY_TINT = np.array((0.93, 1.0, 1.10))   # 空の光の色。影の中だけ少し青くなる（平らな日なたの色は変わらない）


def shade(colour, height, ambient=0.64, soft=0.3):
    """模様の色に、太陽（画面の左、高さ 40 度）の向きの光と影を付ける。height は m。平らな日なたは元の色のまま。
    ambient は空の光の割合（葉は光を通すので、建物より多くして、株の陰を黒くしない）。soft は、影の縁がぼける幅（影を落とす物との高さの差、m）。"""
    h = height * PX_M                                   # 横の px と同じ単位
    unit = 128.0 / N                                    # 升目 1 つの、画面の右（p）の成分
    du = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2     # 升目 1 つあたりの傾き
    dv = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    hp = (du - dv) / (2 * unit)                         # p = 128(u - v), q = 128(u + v)
    hq = (du + dv) / (2 * unit)
    ndl = (-hp * F.SUN[0] - hq * F.SUN[1] + F.SUN[2]) / np.sqrt(1 + hp ** 2 + hq ** 2)
    sun = np.clip(ndl, 0, None) / F.SUN[2]
    tan = F.SUN[2] / -F.SUN[0]
    over = np.full(h.shape, -9.0)
    step = 2 * unit                                     # 太陽の向き（-u, +v）へ斜めに 1 升目進む長さ（p の変化）
    for i in range(1, int((h.max() - h.min()) / (tan * step)) + 2):
        over = np.maximum(over, np.roll(h, (-i, i), (0, 1)) - h - i * step * tan)
    sun = sun * (1 - F.smooth(0, soft * PX_M, over))
    sky = 0.5 + 0.5 / np.sqrt(1 + hp ** 2 + hq ** 2)     # 傾いた面から見える空の割合
    return colour * (ambient * SKY_TINT * sky[..., None] + (1 - ambient * SKY_TINT) * sun[..., None])


def project(colour, height, slope):
    """光を付けた模様（色と高さ m）を、坂の形の 1 マスの絵にする。返すのは (色 H×W×3 の小数, 不透明かの面)。

    画面の列ごとに手前から奥へたどり、手前の点が隠していない行だけを塗る（高い所は奥の地面を隠し、升の奥の辺から上に出る）。
    """
    xs = (np.arange(CELL * SS) + 0.5) / SS
    d = (xs - 128) / 128.0                              # u - v
    lo, hi = np.abs(d), 2 - np.abs(d)                   # u + v の奥の端と手前の端
    steps = int(2 * 64 * SS * 2) + 1
    out = np.zeros((CELL * SS, CELL * SS, 3))
    done = np.zeros((CELL * SS, CELL * SS), bool)
    ybuf = None
    rows = np.arange(CELL * SS)[:, None]
    for k in range(steps):
        s = hi - (hi - lo) * k / (steps - 1)
        u = np.clip((s + d) / 2, 0, 1 - 1e-6)
        v = np.clip((s - d) / 2, 0, 1 - 1e-6)
        g, gu, gv = faces(slope, u, v)
        ground_y = (128 + 64 * s - STEP * g) * SS
        iu, iv = (u * N).astype(int), (v * N).astype(int)
        top = ground_y - height[iv, iu] * PX_UP * SS
        if ybuf is None:
            ybuf = np.round(ground_y).astype(int)
        t = np.clip(np.round(top).astype(int), 0, CELL * SS)
        span = ybuf - t
        cols = np.nonzero(span > 0)[0]
        if not len(cols):
            continue
        c = np.clip(colour[iv[cols], iu[cols]] * light_factor(gu[cols], gv[cols])[:, None], 0, 255)
        low = int(t[cols].min())
        high = int(ybuf[cols].max())
        block = rows[low:high]
        mask = (block >= t[cols]) & (block < ybuf[cols])
        r, j = np.nonzero(mask)
        out[r + low, cols[j]] = c[j]
        done[r + low, cols[j]] = True
        ybuf = np.minimum(ybuf, t)
    cover = done.reshape(CELL, SS, CELL, SS).sum((1, 3))
    total = out.reshape(CELL, SS, CELL, SS, 3).sum((1, 3))
    rgb = total / np.maximum(cover, 1)[..., None]
    return rgb, cover


def layers(colour, height, slope):
    """1 マスの (色, 不透明の面, 升の奥の辺より上に出た画素の面)。地面の菱形は地面の絵と同じ画素を全部塗り、その上に出る葉などは半分より埋まった画素。"""
    rgb, cover = project(colour, height, slope)
    sw, se, ne, nw = corners(slope)
    spans = draw_ground.column_span(sw, se, ne, nw)
    ground = np.zeros((CELL, CELL), bool)
    above = np.zeros((CELL, CELL), bool)
    y = np.arange(CELL)
    for x, (top, bottom) in enumerate(spans):
        ground[:, x] = (y >= top) & (y < bottom)
        above[:, x] = y < top
    opaque = ground | (above & (cover > SS * SS // 2))
    # 縁の丸めで点が 1 つも当たらなかった地面の画素は、上下の近い画素の色にする
    hole = opaque & (cover == 0)
    for r, c in zip(*np.nonzero(hole)):
        near = np.nonzero(cover[:, c] > 0)[0]
        rgb[r, c] = rgb[near[np.argmin(np.abs(near - r))], c]
    return rgb, opaque, opaque & ~ground


def finish(rgb, opaque):
    # ゲームは 1 色 5 ビットなので、段の縞を点に散らす（地面の絵と同じ並び）
    mask = np.tile(F.dither_mask(), (2, 1))
    img = F.to_bytes(rgb, mask)
    img[~opaque] = CLEAR
    return Image.fromarray(img, "RGB")


REACH = 6                     # 辺から出る葉を見る高さ（px）


def cells(colour, height, fray=False):
    """15 の形の絵を {坂: 絵} で返す。

    fray は、手前の 2 辺を不ぞろいにする。手前の升に同じ飾りがあれば、その升の葉が必ずかぶさる画素だけを透明に抜く。
    並べた中では 1 画素も変わらず、草の地面と接する辺だけに、下の地面が入り込む。
    """
    parts = {s: layers(colour, height, s) for s in SLOPES}
    if fray:
        spans = {s: np.ceil(draw_ground.column_span(*corners(s))).astype(int) for s in SLOPES}
        over = {}                                   # (奥の辺の左右, 辺の傾き) -> どの坂でも葉がかぶさる画素
        for s in SLOPES:
            sw, se, ne, nw = corners(s)
            for side, tilt in ((0, nw - sw), (1, ne - nw)):
                xs = range(side * 128, side * 128 + 128)
                up = np.array([[parts[s][2][spans[s][x][0] - k, x] if spans[s][x][0] >= k else False
                                for k in range(1, REACH + 1)] for x in xs])
                over[side, tilt] = over.get((side, tilt), True) & up
        for s in SLOPES:
            sw, se, ne, nw = corners(s)
            opaque = parts[s][1]
            # 右下の辺（ne-se）は手前の升の左上の辺（nw-sw）、左下の辺（sw-se）は手前の升の右上の辺（nw-ne）
            for side, tilt in ((0, ne - se), (1, se - sw)):
                for n, k in zip(*np.nonzero(over[side, tilt])):
                    x = n + (128 if side == 0 else 0)
                    top, bottom = spans[s][x]
                    if bottom - k - 1 >= top:
                        opaque[bottom - k - 1, x] = False
    return {s: finish(rgb, opaque) for s, (rgb, opaque, _) in parts.items()}


def sheet(pattern, light=lambda snow: {}, fray=False):
    """pattern(snow) -> (colour, height) から、夏と雪の 15 の形のシートを作る。light(snow) は shade に渡す光の割合。"""
    out = Image.new("RGB", (CELL * COLUMNS, CELL * SLOPE_ROWS * 2), CLEAR)
    for season, snow in enumerate((False, True)):
        colour, height = pattern(snow)
        images = cells(shade(colour, height, **light(snow)), height, fray)
        for i, slope in enumerate(SLOPES):
            row, col = divmod(i, COLUMNS)
            out.paste(images[slope], (col * CELL, (season * SLOPE_ROWS + row) * CELL))
    return out


# ---------------------------------------------------------------- 地面が透ける飾り（茂み・下草）

def ground_points(slope):
    """画素ごとの、坂の地面の点 (u, v)（升の外は nan）。"""
    centre = np.arange(CELL) + 0.5
    t = np.linspace(0, 1, 513)
    out = np.full((2, CELL, CELL), np.nan)
    for i, d in enumerate((centre - 128) / 128.0):                 # d = u - v
        s = abs(d) + (2 - 2 * abs(d)) * t                          # u + v
        u, v = np.clip((s + d) / 2, 0, 1), np.clip((s - d) / 2, 0, 1)
        y = 128 + 64 * s - STEP * faces(slope, u, v)[0]
        at = np.interp(centre, y, s, np.nan, np.nan)
        out[:, :, i] = (at + d) / 2, (at - d) / 2
    return out


def stand(points, slope, solid=0.5):
    """葉の小さな塊（点）を坂の上に立てて描く。返すのは (色, 不透明の面)。

    points は点ごとの配列の辞書。u, v: 位置（升。株の一部は 0〜1 の外へ出てよい）、z: 根元からの高さ（m）、
    root: 株の根元 (u, v)（0〜1。株は根元の地面の高さにそのまま立ち、坂で引き伸ばさない）、r: 半径（画面の px）、
    colour: 光を付けた色（坂の向きの明るさは、ここで根元の面に合わせて掛ける）。
    solid は、画素のどれだけが埋まれば塗るか（0 より大きく 1 以下。細い葉は小さくする）。

    z が負の点は、地面に隠れず下にずれて描かれる（半分埋まった石は、埋まる部分の点を入れない）。
    256px のマスの外に出る点は、知らせずに切れる（u・v を大きく出すと 1 画素も出ないことがある）。
    """
    if not len(points["u"]):
        return np.zeros((CELL, CELL, 3)), np.zeros((CELL, CELL), bool)
    g, gu, gv = faces(slope, points["root"][:, 0], points["root"][:, 1])
    u, v, z = points["u"], points["v"], points["z"]
    x = (128 + 128 * (u - v)) * SS
    y = (128 + 64 * (u + v) - STEP * g - PX_UP * z) * SS
    near = 128 * (u + v) * F.VIEW[1] + (z * PX_M + g * STEP / F.VIEW[1]) * F.VIEW[2]      # 目への近さ
    colour = points["colour"] * np.sqrt(light_factor(gu, gv))[:, None]    # 立っている葉は、地面ほどは坂の向きで変わらない
    order = np.argsort(near, kind="stable")            # 奥から手前へ。以下、番号が大きいほど手前
    x, y, r, colour = x[order], y[order], points["r"][order] * SS, colour[order]
    px, py = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = px + 0.5 - x, py + 0.5 - y
    reach = int(np.ceil(r.max()))
    size = CELL * SS
    front = np.full(size * size, -1)                   # 細かい画素ごとの、一番手前の点の番号
    for j in range(-reach, reach + 1):
        for i in range(-reach, reach + 1):
            cx, cy = px + i, py + j
            hit = np.nonzero(((fx + i) ** 2 + (fy + j) ** 2 <= r ** 2) & (cx >= 0) & (cx < size) & (cy >= 0) & (cy < size))[0]
            at = cy[hit] * size + cx[hit]
            win = hit > front[at]
            front[at[win]] = hit[win]                  # 同じ画素に重なれば、後の（手前の）点が残る
    done = front >= 0
    out = np.where(done[:, None], colour[front], 0)
    cover = done.reshape(CELL, SS, CELL, SS).sum((1, 3))
    rgb = out.reshape(CELL, SS, CELL, SS, 3).sum((1, 3)) / np.maximum(cover, 1)[..., None]
    return rgb, cover >= solid * SS * SS


def open_cell(points, dark, slope, solid=0.5):
    """地面が透ける 1 マス（RGBA）。dark は 1 升の地面に落ちる影の濃さ（行が v、列が u。0.05 未満は影なし、shadow.CAP で頭打ち）。
    影は木と同じ半透明の黒で、升の中だけ。"""
    rgb, opaque = stand(points, slope, solid)
    u, v = ground_points(slope)
    inside = ~np.isnan(u)
    n = len(dark)
    w = np.zeros((CELL, CELL))
    w[inside] = dark[np.minimum(v[inside] * n, n - 1).astype(int), np.minimum(u[inside] * n, n - 1).astype(int)]
    img = np.zeros((CELL, CELL, 4), np.uint8)
    img[..., 3] = shadow.alpha(np.where(w < 0.05, 0, np.minimum(w, shadow.CAP)))
    img[img[..., 3] == 0, :3] = CLEAR
    img[opaque, :3] = F.to_bytes(rgb, np.tile(F.dither_mask(), (2, 1)))[opaque]
    img[opaque, 3] = 255
    return Image.fromarray(img)


def open_sheet(pattern, solid=0.5):
    """pattern(snow) -> (points, dark) から、地面が透ける飾りの、夏と雪の 15 の形のシート（RGBA）を作る。並びは sheet と同じ。"""
    out = Image.new("RGBA", (CELL * COLUMNS, CELL * SLOPE_ROWS * 2), CLEAR + (0,))
    for season, snow in enumerate((False, True)):
        points, dark = pattern(snow)
        for i, slope in enumerate(SLOPES):
            row, col = divmod(i, COLUMNS)
            out.paste(open_cell(points, dark, slope, solid), (col * CELL, (season * SLOPE_ROWS + row) * CELL))
    return out


def table(name, png, cost, comment, trees_on_top=0):
    """地面の飾り 1 つの表（YAML）。絵の無い番号は '-'。trees_on_top=1 は、同じ升に木も生える。"""
    lines = [
        comment,
        "obj: ground_obj",
        f"name: {name}",
        f"copyright: {COPYRIGHT}",
        f"climates: {CLIMATES}",
        "distributionweight: 0",
        f"trees_on_top: {trees_on_top}",
        f"cost: {cost}",
        "seasons: 2",
        "image:            # image[坂の番号][季節]。季節は 0 夏・1 雪",
    ]
    for slope in range(SLOPES[-1] + 1):
        if slope in SLOPES:
            row, col = divmod(SLOPES.index(slope), COLUMNS)
            refs = ", ".join(f"{s}: {png}.{s * SLOPE_ROWS + row}.{col}" for s in (0, 1))
        else:
            refs = "0: '-', 1: '-'"
        lines.append(f"  {slope}: {{{refs}}}")
    return "\n".join(lines) + "\n"
