"""斜面に置く岩（転石）の形と、岩の描き方（numpy と Pillow）。MIT License。

岩は 1 個ずつ、平面で囲んだ凸の多面体。坂の形ごとに地面の高さと傾きへ据え直し、画素ごとに視線との交点を求める。
面の向きの光、太陽の影（岩どうしと地面）、すき間の暗さを坂ごとに計算する。光・視点・坂の明るさは地面と建物に合わせる。
地面は透け、岩の根元の土と崩れた石だけを描く。岩は少し沈め、裾に土を寄せて草の形に抜き、地面の絵（草・雪）に埋まって見せる。

長さは m。X は u（画面の右下）、Y は v（左下）、Z は上。視線の座標は (p, w, e) = (画面の右、画面の下、目への近さ)。
"""
import functools
import itertools
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "decor"))
import ground_decor as G  # noqa: E402
import palette  # noqa: E402
from ground_field import SUN, VIEW, dither_mask, mix, smooth, to_bytes  # noqa: E402
import shadow  # noqa: E402

TILE = 26.4
CELL, SS = G.CELL, G.SS
PX = 128 * np.sqrt(2) / TILE              # 1m の横の px
RISE = G.STEP / G.PX_UP                   # 1 段の高さ（m）
R2 = np.sqrt(0.5)
# (p, w, e) → (X, Y, Z) の軸
AXIS_P = np.array((R2, -R2, 0.0))
AXIS_W = np.array((R2 * VIEW[2], R2 * VIEW[2], -VIEW[1]))
AXIS_E = np.array((R2 * VIEW[1], R2 * VIEW[1], VIEW[2]))
TO_SUN = SUN[0] * AXIS_P + np.array((0, 0, SUN[2]))
TO_SUN /= np.linalg.norm(TO_SUN)
SIDE_Q = np.array((R2, R2, 0.0))          # 太陽の向きと直角の 2 軸（影の範囲を絞る）
SIDE_L = np.cross(TO_SUN, SIDE_Q)

# 岩の色。地形の崖（ground_art.cliff）の (104,92,74)〜(146,134,112) と、岩の地面 (132,126,116) の間
ROCK_DARK, ROCK_LIGHT = (116, 106, 90), (174, 164, 144)
LICHEN = np.array((150, 152, 124.))
AMBIENT = 0.60
LUMA = np.array((0.299, 0.587, 0.114))
# 陰の明るさの底（明るさ 0〜255）。地形の崖の日陰の壁（cliff × WALL_LIGHT[0]）は、暗い 5% が 61、中央が 81
SHADES = {1: 58.0, 2: 74.0}               # 1 = 壁の割れ目の暗さまで、2 = 壁の面の明るさまで
SHADE = 1
# 根元の埋め方。sink: 沈める深さ（岩の高さに対する割合）、bank: 裾に寄る土と草の高さ（m）、ring: 岩のまわりの土の幅（m）
ROOTS = {1: dict(sink=0.08, bank=0.42, ring=0.40), 2: dict(sink=0.16, bank=0.80, ring=0.70)}
ROOT = 1
SNOW_HIDE = 1.25                          # 雪の絵で、これより小さい石（差し渡し m）は雪の下に隠す
SPECK = 14                                # 雪の絵で、これより小さい離れた塊（px）は消す
SNOW_LIT, SNOW_DEEP = np.array((203, 210, 221.)), np.array((180, 191, 209.))


# ---------------------------------------------------------------- 雑音

@functools.lru_cache(maxsize=None)
def _lattice(seed):
    return np.random.default_rng(seed).random((32, 32, 32)).astype(np.float32)


def noise(pts, size, seed):
    """size m の間隔の、なめらかな 3 次元の雑音（-1〜1）。"""
    t = pts / size + 100.37
    i = np.floor(t).astype(int)
    f = t - i
    f = f * f * (3 - 2 * f)
    table, out = _lattice(seed), 0.0
    for c in itertools.product((0, 1), repeat=3):
        k = [(i[:, a] + c[a]) & 31 for a in range(3)]
        g = 1.0
        for a in range(3):
            g = g * (f[:, a] if c[a] else 1 - f[:, a])
        out = out + g * table[k[0], k[1], k[2]]
    return 2 * out - 1


# ---------------------------------------------------------------- 岩 1 個

def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def vertices(n, d):
    """平面 n・x <= d で囲んだ多面体の頂点。"""
    tri = np.array(list(itertools.combinations(range(len(d)), 3)))
    m = n[tri]
    ok = np.abs(np.linalg.det(m)) > 1e-4
    x = np.linalg.solve(m[ok], d[tri[ok]][..., None])[..., 0]
    return x[(x @ n.T <= d + 1e-6).all(1)]


class Rock:
    """岩 1 個。n・d は据える場所（at = 地面の X, Y）の枠での平面。"""

    def __init__(self, n, d, at, tone=0.5):
        self.n, self.d, self.at = unit(n), np.asarray(d, float), at
        self.tone = tone
        self.v = vertices(self.n, self.d)


def rotation(rng, tilt):
    """縦軸まわりに自由に回し、tilt（ラジアン）ほど傾けた枠。"""
    a, b = rng.uniform(0, 2 * np.pi, 2)
    t = rng.normal(0, tilt)
    c, s = np.cos(a), np.sin(a)
    yaw = np.array(((c, -s, 0), (s, c, 0), (0, 0, 1.0)))
    k = np.array((np.cos(b), np.sin(b), 0))
    cross = np.array(((0, -k[2], k[1]), (k[2], 0, -k[0]), (-k[1], k[0], 0)))
    return (np.eye(3) + np.sin(t) * cross + (1 - np.cos(t)) * cross @ cross) @ yaw


def angular(rng, r, at, flat=0.72, sink=0.25, tilt=0.22, **kw):
    """割れた角ばった岩。ゆがんだ箱の角を、いくつもの平面で大きく欠く。r は半径（m）。"""
    size = r * np.array((rng.uniform(1.0, 1.18), rng.uniform(0.72, 0.95), flat * rng.uniform(0.85, 1.15)))
    box = np.concatenate([np.eye(3), -np.eye(3)])
    n = unit(box + rng.normal(0, 0.17, (6, 3)))
    d = np.abs(n * size).max(1) * rng.uniform(0.74, 0.92, 6)
    corner = np.array(list(itertools.product((-1, 1), (-1, 1), (1, 0.2))))
    corner = corner[rng.permutation(8)[:rng.integers(5, 8)]]
    m = unit(corner * rng.uniform(0.45, 1.25, corner.shape))
    e = np.sqrt(((m * size) ** 2).sum(1)) * rng.uniform(0.74, 0.96, len(m))
    if r > 1.2:                                  # 大きい岩は、縁の小さい欠けを足す
        f = unit(rng.normal(0, 1, (9, 3)) * (1, 1, 0.7) + (0, 0, 0.35))
        inner = vertices(np.concatenate([n, m]), np.concatenate([d, e]))
        m, e = np.concatenate([m, f]), np.concatenate([e, (f @ inner.T).max(1) - r * rng.uniform(0.03, 0.17, 9)])
    n, d = np.concatenate([n, m]), np.concatenate([d, e])
    n = n @ rotation(rng, tilt).T
    d = d + n[:, 2] * size[2] * (0.80 - 2 * sink)
    return Rock(n, d, at, **kw)


def rounded(rng, r, at, flat=0.74, sink=0.25, tilt=0.25, planes=30, **kw):
    """角の取れた岩。だ円の球を多くの平面で囲み、1〜2 か所を広く欠く。"""
    size = r * np.array((rng.uniform(1.0, 1.2), rng.uniform(0.78, 0.98), flat * rng.uniform(0.9, 1.15)))
    k = np.arange(planes) + 0.5
    z, a = 1 - 2 * k / planes, k * 2.39996
    n = unit(np.stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z], -1) + rng.normal(0, 0.16, (planes, 3)))
    d = np.sqrt(((n * size) ** 2).sum(1)) * rng.uniform(0.90, 1.0, planes)
    cut = rng.permutation(planes // 2)[:2]
    d[cut] *= rng.uniform(0.76, 0.88, 2)
    n = n @ rotation(rng, tilt).T
    d = d + n[:, 2] * size[2] * (0.92 - 2 * sink)
    return Rock(n, d, at, **kw)


def chip(rock, *cuts):
    """岩を平面で欠く。cuts は (面の向き, 削る深さ m)。"""
    n = unit([c[0] for c in cuts])
    return Rock(np.concatenate([rock.n, n]), np.append(rock.d, (n @ rock.v.T).max(1) - [c[1] for c in cuts]), rock.at, rock.tone)


def rubble(rng, parents, count, lo, hi, spread, make=angular, **kw):
    """大きい岩 (X, Y, 半径) に寄り添う崩れた石。大きいほど少ない。"""
    out, weight = [], np.array([p[2] for p in parents]) ** 1.3
    for _ in range(count):
        x, y, r = parents[rng.choice(len(parents), p=weight / weight.sum())]
        a = rng.uniform(0, 2 * np.pi)
        far = r * rng.uniform(0.85, 1.1) + rng.exponential(spread)
        size = lo * (hi / lo) ** (rng.random() ** 2.2)
        at = np.array((x + far * np.cos(a), y + far * np.sin(a)))
        rng.random()                             # 乱数の並びを保つ（石の並びを変えない）
        if (0.02 * TILE + size < at).all() and (at < 0.98 * TILE - size).all():
            out.append(make(rng, size, tuple(at), flat=0.66, sink=0.2, tone=rng.uniform(0.35, 0.95), **kw))
    return out


def thin(rocks, big, small=0.62, hold=0.8, gap=0.3):
    """1〜2px に見える小石（差し渡し small m 未満）を半分に減らし、残りを大きい岩（半径 hold m 以上）の際へ寄せる。
    抜いた所は None にして番号を保つ（番号で決まる、ほかの岩の模様を変えない）。"""
    out, seen = list(rocks), []
    mains = np.array([b for b in big if b[2] >= hold])
    for i, k in enumerate(rocks[len(big):], len(big)):
        if len(k.v) and np.ptp(k.v, 0).max() < small:
            away = np.hypot(*(mains[:, :2] - k.at).T) - mains[:, 2]
            j = int(np.argmin(away))
            if away[j] > 0:                                   # 内側の石は岩に隠れるので、数えずに残す
                seen.append((away[j], i, mains[j]))
    seen.sort(key=lambda s: s[:2])
    for order, (away, i, (x, y, r)) in enumerate(seen):
        if order >= len(seen) / 2:
            out[i] = None
        elif away > gap:
            way = np.array(rocks[i].at) - (x, y)
            out[i].at = tuple((x, y) + way * (r + gap) / np.hypot(*way))
    return out


# ---------------------------------------------------------------- 転石のかたまり

def boulders():
    """角ばった大岩 1 つに、中くらいの岩と割れた石が寄りかかる。離れた所に小さいかたまり。"""
    rng = np.random.default_rng(14)
    big = [(9.8, 10.2, 2.65), (12.7, 13.6, 1.9), (6.6, 12.4, 1.2), (13.0, 8.6, 1.0), (10.0, 15.2, 0.85), (15.6, 15.4, 0.7),
           (24.4, 21.2, 1.3), (22.4, 22.6, 0.65), (1.5, 21.6, 0.85), (2.9, 23.0, 0.5),
           (19.4, 4.2, 1.05), (17.9, 5.4, 0.5), (6.0, 20.6, 0.7), (19.6, 14.0, 0.45)]
    rocks = [angular(rng, r, (x, y), flat=0.86 if r > 2.5 else 0.74, tone=rng.uniform(0.35, 0.7)) for x, y, r in big]
    # 主岩の右肩（画面の右）を、上ほど深く斜めに落とす
    toward = np.array((R2, R2, 0))
    rocks[0] = chip(rocks[0], (AXIS_P + (0, 0, 0.68), 1.05), (AXIS_P + 0.55 * toward + (0, 0, 0.38), 0.50), (AXIS_P - 0.5 * toward + (0, 0, 0.5), 0.45))
    return thin(rocks + rubble(rng, big, 95, 0.18, 0.7, 0.75), big)


def boulders_scattered():
    """角の取れた岩の散らばり。奥の列は等高に、手前の列は大きい岩から下へ尾を引く（2 本が平行に見えない向き）。"""
    rng = np.random.default_rng(27)
    big = [(17.6, 15.2, 2.35), (7.0, 8.4, 1.75), (9.9, 6.0, 1.15), (11.9, 4.3, 0.7), (4.7, 10.0, 0.8), (8.2, 10.9, 0.6),
           (17.9, 18.7, 1.25), (20.6, 15.2, 1.0), (15.0, 13.4, 0.8), (18.6, 21.7, 0.85), (20.6, 24.6, 0.6), (15.9, 1.3, 0.65),
           (4.2, 19.8, 1.05), (5.9, 21.2, 0.5), (23.6, 7.6, 0.9), (22.2, 6.7, 0.45), (24.6, 22.4, 0.5)]
    rocks = [rounded(rng, r, (x, y), tone=rng.uniform(0.3, 0.8)) for x, y, r in big]
    rocks += rubble(rng, big, 60, 0.16, 0.5, 0.8, rounded, planes=14)
    # 左端の丸い岩（12）の真下に石が縦に並ぶと、きのこに見える。13 は左下へずらし、間の 71 は抜く
    rocks[13].at = (4.7, 22.3)
    rocks = thin(rocks, big)
    rocks[71] = None
    return rocks


SHAPES = {"boulders": boulders, "boulders_scattered": boulders_scattered}
LEAN = 0.6                         # 岩が坂の傾きにならう割合


# ---------------------------------------------------------------- 坂に据える

def ground(slope, x, y):
    """地面の高さ（m）と傾き（dZ/dX, dZ/dY）。升の外は面を延ばす。"""
    g, gu, gv = G.faces(slope, np.asarray(x) / TILE, np.asarray(y) / TILE)
    return g * RISE, gu * RISE / TILE, gv * RISE / TILE


def place(rocks, slope, sink=0.0):
    """岩ごとの、升の座標での平面と頂点。sink は、沈める深さ（高さに対する割合）。"""
    out = []
    for i, k in enumerate(rocks):
        if k is None or not len(k.v):                         # 間引いた石と、欠けの平面が全部を切り落とした小片
            continue
        at = np.asarray(k.at, float)
        if (at < 0.4).any() or (at > TILE - 0.4).any():       # 升の外へ転がった石は置かない
            continue
        z, gx, gy = (float(f) for f in ground(slope, *at))
        z -= sink * max(k.v[:, 2].max(), 0)
        up = unit((-gx * LEAN, -gy * LEAN, 1.0))
        first = np.array((1.0, 0, 0))
        first = unit(first - (first @ up) * up)
        frame = np.stack([first, np.cross(up, first), up], 1)   # 列が枠の軸
        root = np.array((*at, z))
        n = k.n @ frame.T
        out.append(dict(n=n, d=k.d + n @ root, v=k.v @ frame.T + root, root=root, frame=frame, rock=k, id=i))
    return out


# ---------------------------------------------------------------- 描く

def scene_field(placed, pts, own, reach, scaled=False):
    """点から一番近い岩までの距離（およそ。reach で頭打ち）。own は点が乗っている岩の番号。
    scaled は、小さい石からの距離を長く数える（まわりの土と陰を、石の大きさに合わせて狭くする）。"""
    out = np.full(len(pts), reach)
    for k in placed:
        lo, hi = k["v"].min(0) - reach, k["v"].max(0) + reach
        at = np.flatnonzero((pts[:, 0] > lo[0]) & (pts[:, 0] < hi[0]) & (pts[:, 1] > lo[1]) & (pts[:, 1] < hi[1]) & (own != k["id"]))
        if len(at):
            away = np.maximum(np.maximum(lo + reach - pts[at], pts[at] - hi + reach), 0)
            f = np.maximum((pts[at] @ k["n"].T - k["d"]).max(1), np.sqrt((away ** 2).sum(1)))
            out[at] = np.minimum(out[at], f * (max(1.0, 1.9 / np.ptp(k["v"], 0).max()) if scaled else 1.0))
    return out


def in_shadow(placed, pts, own):
    """太陽が岩に隠れるか。"""
    out = np.zeros(len(pts), bool)
    q, l = pts @ SIDE_Q, pts @ SIDE_L
    for k in placed:
        vq, vl = k["v"] @ SIDE_Q, k["v"] @ SIDE_L
        at = np.flatnonzero((q > vq.min()) & (q < vq.max()) & (l > vl.min()) & (l < vl.max()) & ~out & (own != k["id"]))
        if not len(at):
            continue
        along = k["n"] @ TO_SUN
        room = k["d"] - pts[at] @ k["n"].T
        t = room / np.where(np.abs(along) < 1e-6, 1e-6, along)
        far = np.where(along > 0, t, np.inf).min(1)
        near = np.maximum(np.where(along <= 0, t, -np.inf).max(1), 0.02)
        out[at] = near < far
    return out


def lifted(colour, floor):
    """暗い所を floor の明るさまでなだらかに持ち上げた色（明るい所と色合いは変わらない）。"""
    luma = np.maximum(colour @ LUMA, 1.0)
    return colour * (((luma ** 4 + floor ** 4) ** 0.25) / luma)[:, None]


def drop_specks(opaque, least):
    """least px より小さい、離れた塊を抜いた面。"""
    left, keep = {(int(r), int(c)) for r, c in zip(*np.nonzero(opaque))}, opaque.copy()
    while left:
        lump, i = [left.pop()], 0
        while i < len(lump):
            r, c = lump[i]
            for q in itertools.product((r - 1, r, r + 1), (c - 1, c, c + 1)):
                if q in left:
                    left.remove(q)
                    lump.append(q)
            i += 1
        if len(lump) < least:
            keep[tuple(np.array(lump).T)] = False
    return keep


def cell(rocks, slope, snow, shade=None, root=None):
    """1 マス（RGBA）。shade・root は陰の明るさと根元の埋め方の案（SHADES・ROOTS の番号。省くと既定）。"""
    size = CELL * SS
    floor, base_of = SHADES[shade or SHADE], ROOTS[root or ROOT]
    placed = place(rocks, slope, base_of["sink"])
    if snow:
        placed = [k for k in placed if np.ptp(k["v"], 0).max() >= SNOW_HIDE]
    p1 = (np.arange(size) + 0.5) / SS / PX - 128 / PX
    w1 = p1.copy()
    p, w = np.meshgrid(p1, w1)
    base = p[..., None] * AXIS_P + w[..., None] * AXIS_W       # e = 0 の点
    # 地面との交点。2 枚の面それぞれとの交点のうち、その面の側にある方
    e_ground, best = np.full((size, size), -1e9), np.full((size, size), np.inf)
    for x, y in ((0.3, 0.45), (0.7, 0.55), (0.45, 0.3), (0.55, 0.7)):
        z, gx, gy = (float(f) for f in ground(slope, x * TILE, y * TILE))
        c = z - gx * x * TILE - gy * y * TILE
        e = (c + gx * base[..., 0] + gy * base[..., 1] - base[..., 2]) / (AXIS_E[2] - gx * AXIS_E[0] - gy * AXIS_E[1])
        hit = base + e[..., None] * AXIS_E
        miss = np.abs(ground(slope, hit[..., 0], hit[..., 1])[0] - hit[..., 2])
        use = miss < best - 1e-6
        e_ground[use], best[use] = e[use], miss[use]
    depth, own, face = e_ground.copy(), np.full((size, size), -1), np.zeros((size, size), int)
    edge = np.full((size, size), 9.0)
    for k in placed:
        vp, vw = k["v"] @ AXIS_P, k["v"] @ AXIS_W
        x0, x1 = np.clip(np.searchsorted(p1, (vp.min(), vp.max())), 0, size)
        y0, y1 = np.clip(np.searchsorted(w1, (vw.min(), vw.max())), 0, size)
        if x1 <= x0 or y1 <= y0:
            continue
        a, b, c = k["n"] @ AXIS_P, k["n"] @ AXIS_W, k["n"] @ AXIS_E
        c = np.where(np.abs(c) < 1e-5, 1e-5, c)
        e = (k["d"] - a * p[y0:y1, x0:x1, None] - b * w[y0:y1, x0:x1, None]) / c
        front = np.where(c > 0, e, np.inf)
        order = np.argmin(front, 2)
        near = np.take_along_axis(front, order[..., None], 2)[..., 0]
        ok = (near >= np.where(c < 0, e, -np.inf).max(2)) & (near > depth[y0:y1, x0:x1])
        # 隣の面との角までの距離（およそ）
        rest = front.copy()
        np.put_along_axis(rest, order[..., None], np.inf, 2)
        gap = (rest - near[..., None]) * np.maximum(c, 0.05)
        gap = np.where(np.isfinite(gap), gap, 9).min(2)
        for full, part in ((depth, near), (face, order), (edge, gap)):
            full[y0:y1, x0:x1][ok] = part[ok]
        own[y0:y1, x0:x1][ok] = k["id"]
    pts_all = base + depth[..., None] * AXIS_E
    inside = (pts_all[..., 0] > 0) & (pts_all[..., 0] < TILE) & (pts_all[..., 1] > 0) & (pts_all[..., 1] < TILE)
    at = np.flatnonzero(((own >= 0) | inside).ravel())
    pts, own, face, edge = pts_all.reshape(-1, 3)[at], own.ravel()[at], face.ravel()[at], edge.ravel()[at]
    inside = inside.ravel()[at]
    stone = own >= 0
    gz, gx, gy = ground(slope, pts[:, 0], pts[:, 1])
    slope_light = G.light_factor(np.rint(gx * TILE / RISE), np.rint(gy * TILE / RISE))
    normal = unit(np.stack([-gx, -gy, np.ones(len(pts))], -1))
    local, tone, seed_face = pts.copy(), np.zeros(len(pts)), np.zeros(len(pts))
    small, tall = np.zeros(len(pts)), np.zeros(len(pts))
    for k in placed:
        m = np.flatnonzero(own == k["id"])
        if len(m):
            normal[m] = k["n"][face[m]]
            local[m] = (pts[m] - k["root"]) @ k["frame"] + 7.3 * k["id"]
            tone[m] = k["rock"].tone
            seed_face[m] = np.random.default_rng(1000 + k["id"]).uniform(-1, 1, len(k["d"]))[face[m]]
            small[m] = np.ptp(k["v"], 0).max() < 1.3
            tall[m] = k["v"][:, 2].max() - k["root"][2]
    # 裾に寄る土と草。大きいうねりと草の丈で不ぞろいにし、小さい石では低くする
    lift = pts[:, 2] - gz
    bank = np.full(len(pts), 0.01)
    low = np.flatnonzero(stone & (lift < 2.2 * base_of["bank"]))
    heap = 0.62 + 0.75 * noise(pts[low] * (1, 1, 0.2), 1.2, 3) + 0.40 * noise(pts[low] * (1, 1, 0.2), 0.32, 4)
    bank[low] = np.minimum(base_of["bank"], 0.30 * tall[low]) * np.clip(heap, 0.12, 1.25)
    rooted = stone & (lift < bank)
    # 光。画素の中の点ごとに太陽を少しずらして、影の縁をぼかす
    dark = in_shadow(placed, pts, own)
    ndl = np.clip(normal @ TO_SUN, 0, None) / TO_SUN[2]
    sun = np.minimum(ndl, 1.5) * ~dark
    near = scene_field(placed, pts + normal * 0.45, own, 0.9)
    crease = 0.52 + 0.48 * smooth(-0.05, 0.75, near)
    crease = np.where(stone, crease * (0.70 + 0.30 * smooth(0.0, 0.9, lift)), crease)
    sky = 0.56 + 0.44 * normal[:, 2]
    light = AMBIENT * G.SKY_TINT * (sky * crease)[:, None] + (1 - AMBIENT * G.SKY_TINT) * sun[:, None]
    # 岩の色
    rock_at = np.flatnonzero(stone)

    def grainy(p, size, seed, only=rock_at):
        out = np.zeros(len(p))
        out[only] = noise(p[only], size, seed)
        return out

    coarse, mid, fine = grainy(local, 1.3, 5), grainy(local, 0.45, 6), grainy(local, 0.17, 7)
    t = tone + 0.28 * coarse + 0.14 * mid
    colour = mix(ROCK_DARK, ROCK_LIGHT, t)
    grain = 1 + 0.09 * seed_face + 0.06 * mid + 0.07 * fine
    vein = np.abs(grainy(local * (1, 1, 0.55), 1.1, 9))                 # 細いひび
    grain = grain - 0.22 * smooth(0.055, 0.015, vein) * (1 - small)
    grain = grain + 0.13 * smooth(0.14, 0.03, edge) * (normal[:, 2] > -0.1)  # 角は擦れて明るい
    moss = smooth(0.30, 0.55, grainy(local, 0.8, 10) + 0.25 * mid) * smooth(0.35, 0.8, normal[:, 2]) * (1 - small)
    colour = colour + (0.45 * moss)[:, None] * (LICHEN - colour)
    colour = lifted(colour * grain[:, None] * light * np.sqrt(slope_light)[:, None], floor * (0.80 + 0.30 * sky) * grain)
    # 土。岩の際だけで、縁は草に食い込まれる
    close = np.where(stone, 0.0, scene_field(placed, pts + (0, 0, 0.3), np.full(len(pts), -9), 1.5, True))
    flat = np.stack([pts[:, 0], pts[:, 1], np.zeros(len(pts))], -1)
    foot = np.flatnonzero((~stone | rooted) & (close < 1.0))
    ragged = grainy(flat, 0.9, 11, foot) + 0.55 * grainy(flat, 0.3, 12, foot)
    # 土は岩に近いほど残り、外と裾の下の方ほど草の葉の形に抜ける（抜けた所は地面の絵が見える）。雪では土を出さない
    ring = base_of["ring"]
    out_way = np.where(rooted, 0.22 + 0.50 * (1 - lift / bank), 0.62 + 0.45 * close / ring)
    blade = grainy(np.stack([pts @ AXIS_P, 0.4 * (pts @ AXIS_W), np.zeros(len(pts))], -1), 0.20, 16, foot)
    soil = (~stone | rooted) & (close < 2 * ring) & (out_way + 0.30 * ragged + 0.50 * blade < 0.58) & inside & (not snow)
    earth = mix(palette.EARTH_DARK, palette.EARTH_LIGHT, 0.42 + 0.22 * grainy(flat, 0.5, 13, foot) + 0.28 * grainy(flat, 0.17, 14, foot))
    earth = mix(earth, ROCK_DARK, np.full(len(pts), 0.35))              # 岩の砕けた粉が混じる
    earth = lifted(earth * (0.62 * crease + 0.38 * ~dark)[:, None] * slope_light[:, None], floor * 0.95)
    if snow:
        lying = normal[:, 2] + 0.10 * grainy(local, 0.7, 15) + 0.07 * mid
        cover = smooth(0.66, 0.76, lying) * smooth(-0.02, 0.10, edge + 0.10 * mid + 0.04)
        soft = unit(normal + (0, 0, 0.8))
        glow = np.clip(soft @ TO_SUN, 0, 1.25) / TO_SUN[2]
        white = mix(SNOW_DEEP, SNOW_LIT, np.where(dark, 0.0, 0.75 + 0.2 * coarse))
        white = white * (0.66 * crease + 0.34 * np.where(dark, 0.25, np.minimum(glow, 1.12)))[:, None] * np.sqrt(slope_light)[:, None]
        colour = colour + cover[:, None] * (np.minimum(white, 226) - colour)
    paint = (stone & ~rooted) | soil
    colour = np.where((stone & ~rooted)[:, None], colour, earth)
    # 地面の影。升の端でなだらかに消す
    rim = np.minimum(np.minimum(pts[:, 0], TILE - pts[:, 0]), np.minimum(pts[:, 1], TILE - pts[:, 1]))
    away = np.where(rooted, smooth(0.25, -0.10, normal @ TO_SUN), 0.0)     # 裾の草も、岩の陰の側は影の中
    veil = 0.36 * np.maximum(dark, away)
    contact = np.where(rooted, 0.25 + 0.45 * lift / bank, 0.25 * smooth(0.6, 0.0, close))      # 岩の際が一番暗く、下へ薄れる
    veil = 1 - (1 - veil) * (1 - 0.26 * contact)
    veil = np.where(inside & ~paint, veil * smooth(0.0, 0.7, rim), 0.0)

    def pixels(f):
        full = np.zeros((size * size, *f.shape[1:]))
        full[at] = f
        return full.reshape(CELL, SS, CELL, SS, *f.shape[1:]).sum((1, 3))

    count, bare = pixels(paint * 1.0), pixels((inside & ~paint) * 1.0)
    rgb = pixels(np.clip(colour, 0, 255) * paint[:, None]) / np.maximum(count, 1)[..., None]
    img = np.zeros((CELL, CELL, 4), np.uint8)
    veil = pixels(veil) / np.maximum(bare, 1)
    img[..., 3] = shadow.alpha(np.where(veil < 0.05, 0, np.minimum(veil, shadow.CAP)))
    on_tile = ~np.isnan(G.ground_points(slope)[0])
    img[~on_tile, 3] = 0                                # 影は升の地面の上だけ
    img[img[..., 3] == 0, :3] = G.CLEAR
    opaque = count >= SS * SS / 2
    if snow:
        opaque = drop_specks(opaque, SPECK)
    img[opaque, :3] = to_bytes(rgb, np.tile(dither_mask(), (2, 1)))[opaque]
    img[opaque, 3] = 255
    return Image.fromarray(img)
