"""港の護岸の部品（#1392）の縁石・柵と、その内側の係船柱・灯・ベンチ。MIT License。bpy の中だけで読み込む。

- 床の材質は、縁石の物が荷さばき場（../../cargo_yard/blender/parts_yard.py）、柵の物が駅前広場（../../station_plaza/blender/parts_plaza.py）と同じ物。
- 親は回さず、どの向きもゲームの座標で置く。水の側の辺に沿う物は edge_box（辺の番号・辺に沿う位置 u・辺から内側への遠さ d）で書く。
- 縁石と笠石は地面より下まで伸ばす（手前の辺の升の画素に透けが出ない。升の外は render_seawall.py が切る）。水の側の辺の外には床を描かない（奥の辺の縁石と柵の輪郭に床の色が混ざらない）。
- 隣の升へ続く縁石と柵が落とす影は、カメラに写らない続き（ghost）を置いて出す（並べたときに影が升の境で切れない）。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATION = os.path.join(HERE, "..", "..")
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(STATION, "cargo_yard", "blender")]
import bpy  # noqa: E402
import parts_yard as Y  # noqa: E402
import parts_wear as W  # noqa: E402
from mathutils import Matrix  # noqa: E402
from common import G, cyl, glow_point, mat  # noqa: E402

import seawall_layout as D  # noqa: E402

PZ, H, V, SN = Y.PZ, Y.H, Y.V, Y.SN
VARIANTS = PZ.VARIANTS
T, Z = D.T, D.PAVE_Z
AXIS = ("x", "y", "x", "y")           # 辺（0 南・1 東・2 北・3 西）の向き
SIGN = (1, 1, -1, -1)                 # 水の側が座標の正か負か
DOWN = -0.8                           # 縁石と笠石の下の端
GHOST = 3.3                           # 影だけの続きの長さ


def spot(side, u, d, edge=T):
    """辺 side に沿う位置 u、辺から内側へ d の点の (x, y)。"""
    v = SIGN[side] * (edge - d)
    return (u, v) if AXIS[side] == "x" else (v, u)


def edge_box(P, name, side, u0, u1, d0, d1, z0, z1, m, bevel=0.0, edge=T, ghost=False):
    (xa, ya), (xb, yb) = spot(side, u0, d0, edge), spot(side, u1, d1, edge)
    o = V.fast_box("sw_" + name, min(xa, xb), max(xa, xb), min(ya, yb), max(ya, yb), z0, z1, m, bevel, P)
    if ghost:
        o.visible_camera = False
    return o


def materials():
    return dict(
        kerb=mat("sw_kerb", (0.525, 0.518, 0.498), rough=0.9, spec=0.2, noise=(0.9, 0.07), bump=(30, 0.08)),
        joint=mat("sw_joint", (0.13, 0.13, 0.125), rough=0.95, spec=0.1),
        cope=mat("sw_cope", (0.52, 0.516, 0.492), rough=0.9, spec=0.2, noise=(0.9, 0.05)),
        rail=mat("sw_rail", (0.030, 0.075, 0.058), rough=0.5, spec=0.4),
        iron=mat("sw_iron", (0.035, 0.037, 0.042), rough=0.55, metal=0.6, noise=(8, 0.15)),
        water=mat("sw_water", (0.035, 0.150, 0.250), rough=0.25, spec=0.5),
        wall=mat("sw_wall", (0.30, 0.295, 0.28), rough=0.92, spec=0.15),
    )


# ---------- 水の側の辺 ----------
def joined(side, water):
    """辺 side の、角でもう 1 つの水の辺につながる端の符号（無ければ 0）。"""
    other = [w for w in water if w != side]
    return SIGN[other[0]] if other else 0


def stones(s, M, side, water, wide, high, step, m):
    """縁石・笠石の列。角では、先に置く辺（water の 1 つ目）が角まで通り、もう 1 つがその内側の面で止まる。"""
    end, first = joined(side, water), side == water[0]
    lo = -T + (wide if end < 0 and not first else 0.0)
    hi = T - (wide if end > 0 and not first else 0.0)
    n, gap = round(D.TILE / step), 0.055
    cuts = [-T, *(-T + (i + 0.5) * step for i in range(n)), T]                   # 継ぎ目は升の境を避ける（石 1 つが隣の升へまたがって見える）
    edge_box(s.P, "core", side, lo + 0.06, hi - 0.06, 0.03, wide - 0.03, DOWN, high - 0.05, M["joint"])
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        a, b = max(lo, a + (gap if i else 0.0)), min(hi, b - (gap if i < n else 0.0))
        edge_box(s.P, "stone", side, a, b, 0.0, wide, DOWN, high, M[m], 0.0)
    if s.winter:                      # 内側へ寄せた雪が石の上に少し残る（水の側の角は石が見える）
        edge_box(s.P, "stonesnow", side, lo, hi, wide * 0.42, wide - 0.02, high - 0.02, high + 0.06, SN.material(s.P))
    ghosts(s, side, end, lambda u0, u1: edge_box(s.P, "ghost", side, u0, u1, 0.0, wide, 0.0, high, M[m], ghost=True))


def ghosts(s, side, end, make):
    """影が升の中へ入る端（太陽は画面の左上。x の小さい端と、西の辺の y の大きい端）に、写らない続きを置く。"""
    if AXIS[side] == "x" and end >= 0:
        make(-T - GHOST, -T)
    if side == 3 and end <= 0:
        make(T + 0.25, T + GHOST)


def railing(s, M, side, water):
    """柵: 柱と、上・中の 2 本の手すり。角は 2 辺の線の交わる所に 1 本。"""
    end, m, d = joined(side, water), M["rail"], D.RAIL_D
    lo, hi = -T + (d if end < 0 else 0.0), T - (d if end > 0 else 0.0)
    base, top = D.COPE_H, Z + D.RAIL_H

    def rails(u0, u1, ghost=False):
        edge_box(s.P, "top", side, u0, u1, d - 0.085, d + 0.085, top - 0.15, top, m, ghost=ghost)
        edge_box(s.P, "mid", side, u0, u1, d - 0.055, d + 0.055, top - 0.66, top - 0.54, m, ghost=ghost)

    def post(u, ghost=False):
        edge_box(s.P, "post", side, u - 0.09, u + 0.09, d - 0.09, d + 0.09, base - 0.02, top - 0.02, m, ghost=ghost)

    rails(lo, hi)
    at = [-T + (i + 0.5) * D.POST_STEP for i in range(round(D.TILE / D.POST_STEP))]
    if end:                                                                      # 角の柱の隣は、角の柱と次の柱の真ん中へ寄せる（詰まって見えない）
        k, corner = (-1, hi) if end > 0 else (0, lo)
        at[k] = (corner + at[k - 1 if k else 1]) / 2
    for u in at:
        post(u)
    if end and side == [w for w in water if w in D.RAILED][0]:                   # 角の柱は 1 本だけ
        post(hi if end > 0 else lo)
    ghosts(s, side, end, lambda u0, u1: (rails(u0, u1, True), post((u0 + u1) / 2, True)))


# ---------- 内側の物 ----------
def bollard(P, x, y, z, k, m):
    """鋳鉄の係船柱（岸壁の parts_port.bollard と同じ形。k 倍）。"""
    for name, h, r, long in (("base", 0.09, 0.40, 0.18), ("neck", 0.32, 0.24, 0.40), ("head", 0.60, 0.40, 0.20)):
        cyl("sw_boll_" + name, x, y, z + h * k, r * k, long * k, "z", m, verts=18, parent=P)


def bollard_spots(water):
    """1 辺は 2 本（13.2m おき。並べても間がそろう）。角は、辺ごとに角から遠い 1 本と、角の内側に 1 本。"""
    if len(water) == 1:
        return [spot(water[0], u, D.BOLLARD_D) for u in (-T / 2, T / 2)]
    a, b = water
    return [spot(a, -SIGN[b] * T / 2, D.BOLLARD_D), spot(b, -SIGN[a] * T / 2, D.BOLLARD_D), spot(a, SIGN[b] * (T - D.BOLLARD_D), D.BOLLARD_D)]


def lamp(s, side):
    """街灯 1 本（駅前広場の街灯と同じ物）。腕は水ぎわに沿う。"""
    x, y = spot(side, 0.0, D.FURNITURE_D)
    s.lamp(x, y, Z, h=3.9, arms=((1, 0), (-1, 0)) if AXIS[side] == "x" else ((0, 1), (0, -1)))
    for u in (-1.1, 1.1):             # 灯具 2 つ分の広さの光
        glow_point(*spot(side, u, D.FURNITURE_D), Z, parent=s.P)


def bench(s, side):
    """水を向いた、背もたれのあるベンチ（長さ 3m。形は駅前広場の bench と同じ）。d の大きい側（陸）が背。"""
    c = D.FURNITURE_D

    def b(name, u0, u1, d0, d1, z0, z1, m):
        edge_box(s.P, name, side, u0, u1, c + d0, c + d1, Z + z0, Z + z1, s.m[m])

    for d in (-0.24, 0.12):
        b("seat", -1.5, 1.5, d, d + 0.3, 0.42, 0.54, "wood")
    for h in (0.62, 0.86):
        b("seatback", -1.5, 1.5, 0.42, 0.54, h, h + 0.17, "wood")
    for u in (-1.2, 0.0, 1.2):
        b("seatleg", u - 0.08, u + 0.08, -0.24, 0.42, 0.0, 0.42, "iron")
        b("seatpost", u - 0.08, u + 0.08, 0.54, 0.62, 0.0, 1.0, "iron")
    if s.winter:
        b("seatsnow", -1.45, 1.45, 0.40, 0.60, 1.03, 1.12, "snow")


def banks(side, wide):
    """縁石・柵の内側へ寄せた雪の帯の (中心 x, 中心 y, 半幅 x, 半幅 y)。升の外まで続け、隣の升の帯とつなげる。"""
    x, y = spot(side, 0.0, wide + 0.15)
    return (x, y, T + 4.0, 0.15) if AXIS[side] == "x" else (x, y, 0.15, T + 4.0)


# ---------- 床と道具の絵 ----------
def floor(s, key, i, water, snow):
    """床。陸の側は升の外まで、水の側は縁石の下まで。"""
    lo_hi = {(a, g): T + D.PAD for a in "xy" for g in (-1, 1)}
    for w in water:
        lo_hi["y" if AXIS[w] == "x" else "x", SIGN[w]] = T - 0.12
    seed = 40 + list(D.SEAWALLS).index(key) * 4 + i
    if D.SEAWALLS[key]["kind"] == "quay":
        m = Y.paving_mat(s.winter, seed, [(x - u, x + u, y - v, y + v) for x, y, u, v in snow], water=water, edge=D.KERB_W)
    else:
        wear = (lambda k, x, y, cur: W.stains(k, x, y, cur, water, D.COPE_W),
                lambda k, x, y, n, line: W.snow(k, x, y, n, line, seed, False))
        m = PZ.paving_mat(False, s.winter, seed, snow, wear)
    o = V.fast_box("paving", -lo_hi["x", -1], lo_hi["x", 1], -lo_hi["y", -1], lo_hi["y", 1], 0.0, Z, m)
    x, y, z = o.location              # 目地は物の座標で引くので、左右で幅の違う床でも、物の原点を升の中心に置く
    o.data.transform(Matrix.Translation((x, y, 0.0)))
    o.location = (0.0, 0.0, z)


def ripple(P, x, y, z, half, m):
    """道具の絵の水面の、画面の横に伸びる先の細い波 1 つ。"""
    a, d = half / math.sqrt(2), 0.30
    pts = [(-a, a), (-a * .3 + d, a * .3 + d), (a * .3 + d, -a * .3 + d), (a, -a), (a * .3 - d, -a * .3 - d), (-a * .3 - d, a * .3 - d)]
    me = bpy.data.meshes.new("ripple")
    me.from_pydata([G(x + p, y + q, z) for p, q in pts], [], [tuple(range(6))])
    o = bpy.data.objects.new("ripple", me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    o.parent = P


def icon(s, key, M):
    """道具の絵: 水面と、床とほぼ同じ高さの低い縁（#1469。水と同じ高さの平らな岸に置く物と分かるように、高い壁を描かない）。角は水が 2 辺。

    床は陸の側に広く（-BACK）、水の側は LAND まで。縁石・笠石と柵・係船柱は 48px で読める太さにする。
    """
    o = D.SEAWALLS[key]
    quay, water = o["kind"] == "quay", D.sides(key, 0)
    if not water:                                        # 無地の舗装: 水の辺が無いので床だけ
        V.fast_box("paving", -8.0, 8.0, -8.0, 8.0, -0.4, Z, Y.paving_mat(False, 40, (), 2.4) if quay else PZ.paving_mat(False, False, 48))
        return
    corner = len(water) == 2
    BACK, LAND, OUT, WZ = 8.0, 4.2, 3.8, -0.12          # 陸の奥の端・岸の線・水面の幅・水面の高さ（m）
    M["kerb"] = mat("ic_kerb", (0.70, 0.69, 0.65), rough=0.9, spec=0.2)
    M["water"] = mat("ic_water", (0.030, 0.165, 0.270), rough=0.3, spec=0.4)
    M["rail"] = mat("ic_rail", (0.022, 0.085, 0.060), rough=0.5, spec=0.4)
    wave = mat("ic_wave", (0.16, 0.38, 0.50), rough=0.5, spec=0.2)
    ex = LAND if corner else BACK                       # 岸の線に沿う範囲の端
    f = V.fast_box("paving", -BACK, ex, -BACK, LAND, -0.4, Z, Y.paving_mat(False, 40, (), 2.4) if quay else PZ.paving_mat(False, False, 48))
    x, y, z = f.location
    f.data.transform(Matrix.Translation((x, y, 0.0)))
    f.location = (0.0, 0.0, z)
    wide, high = (1.05, 0.34) if quay else (0.85, 0.20)
    for n, w in enumerate(water):
        far = LAND + OUT if corner and n == 0 else ex
        edge_box(s.P, "water", w, -BACK, far, -OUT, 0.0, WZ - 0.32, WZ, M["water"], edge=LAND)
        edge_box(s.P, "wall", w, -BACK, ex - 0.02 * n, 0.02, 0.8, WZ - 0.2, -0.02, M["wall"], edge=LAND)
        end = ex - (wide if n else 0.0)
        cuts = [-BACK + (end + BACK) * i / 4 for i in range(5)] if quay else [-BACK, end]
        edge_box(s.P, "core", w, -BACK + .05, end - .05, 0.05, wide - 0.05, -0.2, high - 0.10, M["joint"], edge=LAND)
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            edge_box(s.P, "kerb", w, a + (0.11 if i else 0), b - (0.11 if i < len(cuts) - 2 else 0), 0.0, wide, -0.25, high,
                     M["kerb"], 0.05, edge=LAND)
        if not quay:
            top, d = 3.1, wide / 2
            last = ex - d if corner else ex
            for zc, r in ((top - 0.3, 0.30), (top - 1.65, 0.20)):
                edge_box(s.P, "rail", w, -BACK, last, d - r, d + r, zc - r, zc + r, M["rail"], edge=LAND)
            a, b = -BACK + 0.34, last - (0 if corner else 0.34)
            for i in range(5):
                u = a + (b - a) * i / 4
                edge_box(s.P, "post", w, u - 0.34, u + 0.34, d - 0.34, d + 0.34, high - 0.05, top + 0.12, M["rail"], edge=LAND)
    m = LAND + OUT / 2
    spots = [(-5.6, m - .7, 1.3), (-1.6, m + .7, 1.5), (2.4, m - .5, 1.3), (5.6, m + .7, 1.1)]
    if corner:
        spots = [(-5.6, m - .7, 1.3), (-0.8, m + .5, 1.5), (m - .7, -5.6, 1.3), (m + .5, -0.8, 1.5)]
    for px, py, h in spots:
        ripple(s.P, px, py, WZ + 0.015, h, wave)
    if quay:
        d = LAND - wide - 1.75
        for px, py in ((-4.0, d), (d, -4.0)) if corner else ((-3.9, d), (3.9, d)):
            bollard(s.P, px, py, Z, 2.7, M["iron"])


def build(key, variant):
    s = H.House(variant)
    s.rot = 0                         # 物はゲームの座標で置く（親は回さない）
    M, o = materials(), D.SEAWALLS[key]
    if variant == "icon":
        icon(s, key, M)
        return s.finish()
    i = int(variant[1])
    water = D.sides(key, i)
    quay = o["kind"] == "quay"
    snow = [banks(w, D.KERB_W if quay else D.COPE_W) for w in water]
    if o["item"] == "lamp":
        snow.append((*spot(water[0], 0.0, D.FURNITURE_D), 0.2, 0.2))
    floor(s, key, i, water, snow if s.winter else ())
    M["kerb"], M["cope"] = W.wet(M["kerb"], water), W.wet(M["cope"], water)
    for w in water:
        if quay:
            stones(s, M, w, water, D.KERB_W, D.KERB_H, D.KERB_BLOCK, "kerb")
        else:
            stones(s, M, w, water, D.COPE_W, D.COPE_H, D.KERB_BLOCK, "cope")
            if w in D.RAILED:
                railing(s, M, w, water)
    if o["item"] == "bollards":
        for x, y in bollard_spots(water):
            bollard(s.P, x, y, Z, 1.0, M["iron"])
    elif o["item"]:
        (lamp if o["item"] == "lamp" else bench)(s, water[0])
    return s.finish()
