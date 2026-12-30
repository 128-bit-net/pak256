"""穀物の農場の畑（obj: field、平地 1 升）の絵を、5 つの姿で描く部品（numpy と Pillow）。MIT License。

field_sheet() が 1280x256 の RGBA を返す。列は 0 芽・1 緑・2 実り・3 刈り跡・4 雪で、1 マスは 256px（升の菱形は下半分）。
土の上に麦を 1 株ずつ立てる。畝は景観の葉物の畑と同じ右上がりで、1 升 8 本。土と光は ../../scenery の部品を使う。

升の形: 麦の面は「菱形を奥へ SHIFT m ずらし、辺をゆるい弧で出入りさせた形」。奥の辺と手前の辺が同じ線なので、並べるとぴったり埋まる。
左右の角は、とがらせず低い縦の辺で終える（隣の升の角も同じ辺で始まるので、すき間は出ない）。
草の畔は手前の 2 辺の外にだけ描く。手前に畑があれば、後から描かれるその麦の面が畔を全部隠す。
奥の辺の麦は低い（手前に畑を置いた農場の、石垣の足元を隠しすぎないため）。
座標は u: 畝を横切る（画面の右下）、v: 畝に沿う（左下）、単位は m。
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "scenery", "decor"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "scenery", "fields"))
import field_art as A  # noqa: E402
import ground_decor as D  # noqa: E402
import palette as P  # noqa: E402

CELL, N = D.CELL, D.N
T = 26.4                      # 1 升の長さ
PITCH = T / 8                 # 畝の間隔
VERGE = 1.90                  # 畔の幅の平均
SHIFT = VERGE + 0.15          # 麦の面を奥へずらす長さ
# tall 丈、leaf・ear 葉と穂の付く割合、row 畝の半幅（9 は一面）、keep 株の残る割合、shade 株の影の濃さ
SEASONS = (
    dict(key="sprout", tall=0.30, leaf=1.0, ear=0.0, row=1.02, keep=0.50, shade=0.10,
         base=(84, 100, 54), stem=(108, 136, 70), blade=(136, 166, 92), tip=(140, 172, 100)),
    dict(key="green", tall=0.90, leaf=1.0, ear=0.7, row=9, keep=1.0, shade=0.38,
         base=(52, 78, 44), stem=(76, 112, 62), blade=(110, 148, 86), tip=(164, 184, 124)),
    dict(key="ripe", tall=0.82, leaf=0.6, ear=1.0, row=9, keep=1.0, shade=0.38,
         base=(100, 81, 51), stem=(128, 107, 70), blade=(154, 132, 88), tip=(188, 164, 116)),
    dict(key="stubble", tall=0.20, leaf=0.0, ear=0.0, row=0.95, keep=0.85, shade=0.16,
         base=(120, 98, 64), stem=(178, 152, 104), blade=(178, 152, 104), tip=(178, 152, 104)),
    dict(key="snow", tall=0.24, leaf=0.0, ear=0.0, row=0.70, keep=0.30, shade=0.05,
         base=(150, 142, 130), stem=(158, 142, 112), blade=(158, 142, 112), tip=(158, 142, 112)),
)
SNOW = (np.array(P.SNOW_LIGHT, float) + P.SNOW_HOLLOW) / 2   # 景観の雪の明るい所と窪みの間


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def wave(seed, x, lo, hi, n=9):
    """1 升で 1 周する、-1〜1 くらいの 1 次元の雑音。"""
    rng = np.random.default_rng(seed)
    k = rng.integers(lo, hi, n)
    return (np.sin(2 * np.pi * (k * np.asarray(x)[..., None] / T + rng.random(n)))).sum(-1) / np.sqrt(n / 2) / 1.6


def bed(u):
    """畝の真ん中からの横のずれ。"""
    return u % PITCH - PITCH / 2


# ---- 升の形 ----
def blunt(t):
    """左右の角を鈍くするために辺を動かす長さ。t は角からの割合（0 が角）。角の先だけ少し戻して丸める。"""
    return 0.62 * (1 - smooth(0, 0.20, t)) - 0.36 * (1 - smooth(0, 0.07, t))


def arc(seed, t):
    """奥の角（t=0）から左右の角（t=1）までの、奥の辺の出入り（正が手前）。"""
    x = t * T
    y = 0.72 * wave(seed + 40, x, 1, 4, 3) + 0.10 * wave(seed, x, 12, 40)
    return y * smooth(0, 0.24, t) * smooth(0, 0.24, 1 - t) + blunt(t) - blunt(1 - t)


def back(d):
    """画面の列 d = u - v（-T〜T）の、麦の面の奥の端の u + v。"""
    t = np.clip(np.abs(d) / T, 0, 1)
    return np.abs(d) - 2 * SHIFT + 2 * np.where(d < 0, arc(71, t), arc(72, t))


def depth(u, v):
    """奥の端からの距離と、手前の端からの距離（どちらも手前が正。u か v に沿って測る）。升の列の外は nan。"""
    d, s = u - v, u + v
    d = np.where(np.abs(d) < T, d, np.nan)
    return (s - back(d)) / 2, (s - T - back(np.where(d < 0, d + T, d - T))) / 2


def inside(u, v):
    far, near = depth(u, v)
    return (far >= 0) & (near < 0)


def outside(u, v):
    """手前の辺から外への距離（麦の中は 0、畔の無い所は 99）と、畔の幅。"""
    far, near = depth(u, v)
    width = VERGE * (0.84 + 0.17 * wave(73, u - v, 5, 16, 6) + 0.10 * wave(74, u - v, 22, 60))
    width = np.minimum(width, SHIFT) * (0.25 + 0.75 * smooth(0, 0.10, 1 - np.abs(u - v) / T))
    return np.where(far >= 0, np.maximum(near, 0), 99), width


# ---- 株 ----
def wind(u, v):
    """風のなびき（-1〜1）。1 升で 1 周する。"""
    rng, g = np.random.default_rng(91), 0
    for ku, kv in ((3, -1), (4, 1), (5, -2), (4, -3), (6, 1), (7, -1), (2, 3)):
        g = g + np.sin(2 * np.pi * ((ku * u + kv * v) / T + rng.random()))
    return np.clip(g / 2.2, -1, 1)


def tufts(s):
    rng, n, pad = np.random.default_rng(5), int(round(T / 0.30)), 12
    i = np.arange(-pad, n + pad)
    gu, gv = [g.ravel() for g in np.meshgrid(i, i)]
    r = rng.random((10, n, n))[:, gv % n, gu % n]          # 升の外の株は反対側と同じ乱数（並べたときに続く）
    u, v = (gu + r[0]) * T / n, (gv + r[1]) * T / n
    lean = np.stack([np.cos(2 * np.pi * r[4]), np.sin(2 * np.pi * r[4])]) * 0.16 * r[5] + np.array([[0.07], [-0.05]])
    side = bed(u) / (PITCH / 2)
    keep = inside(u, v) & (np.abs(bed(u)) < s["row"] * (1 + 0.16 * wave(12, v, 10, 36))) & (r[6] < s["keep"])
    tall = (0.86 + 0.26 * r[3]) * (1 - 0.13 * np.abs(side) ** 3)
    lit = (1 - 0.09 * side) * (0.86 + 0.28 * r[2])           # 太陽は画面の左
    if s["tall"] > 0.5:
        g = wind(u, v)
        lit = lit * (1 + 0.05 * g)
        lean = lean + np.array([[0.10], [-0.06]]) * g
        tall = tall * (1 - 0.05 * np.clip(-g, 0, 1))
        far, near = depth(u, v)
        tall = tall * (0.42 + 0.58 * smooth(0, 3.6, far + 1.0 * (r[9] - 0.5)))      # 奥の辺は低い。境が線にならないよう株ごとに散らす
        tall = tall * (0.15 + 0.85 * smooth(0, 0.08, 1 - np.abs(u - v) / T))         # 左右の角の先も低く
        tall = tall * (0.80 + 0.20 * smooth(0, 2.4, -near + 0.8 * (r[8] - 0.5)))     # 手前の辺も少し下げ、次の升の低い麦へなだらかにつなぐ
    return [x[..., keep] for x in (u, v, lean, tall, lit, r[7], r[8], r[9])]


def points(s):
    u, v, lean, tall, lit, ra, rb, rc = tufts(s)
    high, out = s["tall"] * tall, []
    base, stem, blade, tip = (np.array(s[k], float) for k in ("base", "stem", "blade", "tip"))

    def add(t, du, dv, r, c, k=slice(None)):
        out.append((np.stack([u + lean[0] * t * t + du, v + lean[1] * t * t + dv, high * t, np.full(len(u), r)])[:, k],
                    (c * lit[:, None])[k]))
    grown = s["tall"] > 0.5
    front = 1 - smooth(0.3, 1.5, -depth(u, v)[1])
    if grown:
        for t in (0.06, 0.2, 0.34, 0.48, 0.62):
            c = base + (stem - base) * min(1, t / 0.6)
            # 手前の辺の茎の上半分は葉の色。次の升の低い麦の上に見えるので、暗いままだと升の境が線になる
            add(t, 0, 0, 0.62, c + front[:, None] * smooth(0.12, 0.40, t) * (0.45 * blade + 0.55 * (stem + tip) / 2 - c))
    else:
        for t in (0.1, 0.5, 0.95):
            add(t, 0, 0, 0.58, base + (stem - base) * t)
    if s["leaf"]:
        for i, t in enumerate((0.42, 0.58, 0.70) if grown else (0.6, 0.85, 1.0)):
            a = (ra + i * 0.37) * 2 * np.pi
            add(t, 0.15 * np.cos(a), 0.15 * np.sin(a), 0.55, stem + (blade - stem) * min(1, (t - 0.3) / 0.4),
                (rb + i * 0.31) % 1 < s["leaf"])
    if s["ear"]:
        for t, r, m in ((0.80, 0.58, 0.45), (0.92, 0.62, 0.85), (1.04, 0.50, 1.0)):
            add(t, 0, 0, r, blade + (tip - blade) * m, rc < s["ear"])
    out += verge(s)
    xyz, col = np.concatenate([o[0] for o in out], 1), np.concatenate([o[1] for o in out])
    return dict(u=xyz[0] / T, v=xyz[1] / T, z=xyz[2], r=xyz[3], colour=col, root=np.full((xyz.shape[1], 2), 0.5))


def verge(s):
    """畔の、丈のある草。"""
    rng, n, snow = np.random.default_rng(31), 26000, s["key"] == "snow"
    u, v = rng.random((2, n)) * (T + 4) - 2.5
    d, w = outside(u, v)
    keep, h = (d > 0.10) & (d < w) & (rng.random(n) < 0.8), 0.30 + 0.30 * rng.random(n)
    if snow:
        keep &= rng.random(n) < 0.16

    # 草の先が自分の麦の面に重なると、手前に畑が来ても隠れず、升の境に草の線が出る。低くしても重なる株は生やさない
    def shows(h):
        k = (h + 0.32) * D.PX_UP * T / 128
        return np.any([inside(u - k * f + e, v - k * f - e) for f in (0.25, 0.5, 0.75, 1) for e in (-0.12, 0.12)], 0)
    h = np.where(shows(h), h * 0.4, h)
    keep &= ~shows(h)
    u, v, h = u[keep], v[keep], h[keep]
    tone = 0.80 + 0.34 * rng.random(len(u))
    grass = np.array((150, 140, 112.0) if snow else P.GRASS, float) * (0.90, 0.94, 0.86)
    return [(np.stack([u, v, h * f, np.full(len(u), 0.6)]), grass * (0.80 + 0.26 * f) * tone[:, None]) for f in (0.15, 0.6, 1.0)]


# ---- 地面 ----
def ground(s):
    """画面の画素ごとの (色, 不透明の面)。"""
    c = (np.arange(N) + 0.5) / N * T
    u, _ = np.meshgrid(c, c)
    row = 0.5 + 0.5 * np.cos(np.pi * bed(u) / (PITCH / 2))
    snow = s["key"] == "snow"
    if snow:                                                 # 畝が浅い溝で残る雪
        lump = A.noise(23, 0.6, 2.2)
        soft = D.shade(np.broadcast_to(SNOW, (N, N, 3)), 0.17 * A.blur(row, 0.25) + 0.014 * lump, ambient=0.80)
        thin = (0.10 * (1 - row))[..., None]
        col = soft * (1 - 0.05 * (1 - row))[..., None] * (1 - thin) + np.array((150, 146, 142.0)) * thin
        plain = D.shade(np.broadcast_to(SNOW, (N, N, 3)), 0.02 * lump, ambient=0.80)
    else:
        ridge = 0.25 + 0.75 * row
        col, clod = A.soil(A.blur(ridge, 0.12), 23, 2)
        col = D.shade(A.calm(col), 0.10 * A.blur(ridge, 0.15) + 0.018 * clod, ambient=0.80)
        if s["key"] == "stubble":                            # 散ったわらで、土が明るく黄みになる
            litter = np.clip(0.42 + 0.16 * A.noise(29, 0.4, 1.5), 0, 0.75)
            col = col + litter[..., None] * (np.array((160, 136, 94.0)) - col)
        dark = (np.abs(bed(u)) < s["row"]).astype(float)
        for _ in range(int(s["tall"] / 0.84 * 0.707 * N / T)):   # 太陽の向き（-u, +v）の株の影
            dark = np.maximum(dark, np.roll(dark, (-1, 1), (0, 1)))
        col = col * (1 - s["shade"] * A.blur(dark, 0.08))[..., None]
        if s["key"] == "sprout":                             # 芽との明暗の差を縮め、縞を弱める
            col = 0.70 * col + 0.30 * np.array((128, 116, 82.0))
        if s["tall"] > 0.5:                                  # 株の間からのぞく画素を黒い点にしない
            col = 0.35 * col + 0.65 * np.array(s["stem"], float) * 0.92
        plain = np.array(P.GRASS, float) * (0.80 + 0.07 * A.noise(62, 0.3, 1.2))[..., None]
    y, x = np.mgrid[0:CELL, 0:CELL] + 0.5
    a, b = (y - 128) / 64, (x - 128) / 128
    pu, pv = (a + b) / 2 * T, (a - b) / 2 * T
    at = (pv / T * N).astype(int) % N, (pu / T * N).astype(int) % N
    crop = inside(pu, pv)
    d, w = outside(pu, pv)
    band = ~crop & (d < w)
    rgb = np.where(crop[..., None], col[at], plain[at])
    fall = np.zeros(crop.shape, bool)                        # 麦の影が、右の手前の畔に落ちる
    for q in np.linspace(0.1, 1, 6) * s["tall"] * 0.84:
        fall |= inside(pu - q, pv + q)
    return np.where((band & fall)[..., None], rgb * (0.92 if snow else 0.84), rgb), crop | band


def field_tile(s):
    rgb, mask = ground(s)
    top, solid = D.stand(points(s), 0, solid=0.40)
    img = np.zeros((CELL, CELL, 4), np.uint8)
    img[..., :3] = D.F.to_bytes(np.clip(np.where(solid[..., None], top, rgb), 0, 255), np.tile(D.F.dither_mask(), (2, 1)))
    img[~(solid | mask)] = 0
    img[..., 3] = (solid | mask) * 255
    return Image.fromarray(img)


def field_sheet():
    out = Image.new("RGBA", (CELL * len(SEASONS), CELL))
    for i, s in enumerate(SEASONS):
        out.paste(field_tile(s), (i * CELL, 0))
    return out
