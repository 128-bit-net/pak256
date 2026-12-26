"""上屋の無い岸壁の見本（#1316）の Blender モデル。MIT License。見本だけで、ゲームには入れていない。

床・縁・目地・係船柱・防舷材・黄色の線は、今の岸壁（objects/station/ports/blender/quay.py の build・add_detail）と同じ値で置く（升の境で切れない）。
座標は岸壁と同じ: s = 陸の端 0 → 水の端 1、t = 岸に沿う向き（どちらもタイルの幅 26.4m を 1）。

変種 = <案><向き>[_lamp|_nolamp][_snow]。向きは岸壁と同じ 0〜3（水が画面の左下・右下・右上・左上）。
    a = 見本 1（舗装だけ。灯は無し。_lamp で灯を残した比べ用）
    b = 見本 2（綱・車止め・荷の無いパレット。灯は今の岸壁と同じ所。_nolamp で灯を外した比べ用）
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "objects", "station", "ports", "blender"), os.path.join(ROOT, "tools", "blender")]
import bpy  # noqa: E402
from common import G, box, cyl, ico, light_mat, mat  # noqa: E402
from parts_busy import Kit  # noqa: E402
from parts_port import SN, TILE, Snow, bollard, materials, wbox, xy  # noqa: E402

CELL, ORIGIN_Y = 256, 192
WATER = ("s", "e", "n", "w")
Z = 1.0
VARIANTS = tuple(f"{k}{i}{lamp}{snow}" for snow in ("", "_snow") for k, lamp in (("a", ""), ("a", "_lamp"), ("b", ""), ("b", "_nolamp")) for i in range(4))
JOINTS = (0.25, 0.5, 0.75)


def build(variant):
    design, way, lamp, on = re.fullmatch(r"([ab])([0-3])(_lamp|_nolamp)?(_snow)?", variant).groups()
    water = WATER[int(way)]
    P = bpy.data.objects.new("plain_quay", None)
    bpy.context.scene.collection.objects.link(P)
    M = materials()
    snow = Snow(water, bool(on), P)
    snow_floor(snow, M)
    floor(water, snow, M, P)
    slabs(water, M, P)
    if lamp == "_lamp" or (design == "b" and lamp != "_nolamp"):
        lamp_post(water, M, P)
    if design == "b":
        fittings(water, snow, P)
    return P


# ---------- 今の岸壁と同じ所 ----------
def floor(water, snow, M, P):
    wbox(water, 0, 1, 0, 1, 0.0, Z - 0.03, M["concrete_wall"], P, "quay_wall")
    wbox(water, 0, 1, 0, 1 + snow.lap, Z - 0.03, Z, M["concrete"], P, "quay_top")
    for x in JOINTS:
        wbox(water, x - 0.003, x + 0.003, 0, 1, Z, Z + 0.015, M["joint"], P, "joint")
        wbox(water, 0, 0.95, x - 0.003, x + 0.003, Z, Z + 0.008, M["joint"], P, "joint")
    wbox(water, 0.90, 1.0, 0, 1 + snow.lap, Z, Z + 0.022, M["concrete_wall"], P, "coping")
    for t in (0.12, 0.38, 0.62, 0.88):
        bollard(water, 0.94, t, Z, M, False, parent=P)
    rubber = mat("q_fender", (0.045, 0.045, 0.048), rough=0.9, spec=0.15)
    for t in (0.03, 0.28, 0.53, 0.78) if water in "se" else ():
        wbox(water, 1 - 0.2 / TILE, 1 + 0.006 / TILE, t - 0.4 / TILE, t + 0.4 / TILE, 0.03, Z + 0.03, rubber, P, "fender")
    if not snow:
        line = mat("q_line", (0.40, 0.31, 0.10), rough=0.85, noise=(1.0, 0.08))
        wbox(water, 0.872, 0.872 + 0.4 / TILE, 0, 1, Z + 0.001, Z + 0.014, line, P, "edgeline")


def lamp_post(water, M, P):
    x, y = xy(water, 0.8075, 0.9075)
    box("signpole", x - 0.2, x + 0.2, y - 0.2, y + 0.2, Z, Z + 3.3, M["steel"], parent=P)
    box("signhead", x - 0.2, x + 0.2, y - 0.2, y + 0.2, Z + 3.3, Z + 4.0, M["yellow"], parent=P)
    box("signlamp", x - 0.2, x + 0.2, y - 0.2, y + 0.2, Z + 4.0, Z + 4.3, light_mat(M["lamp"], "lamp"), parent=P)


# ---------- 見本で足す所 ----------
# 打ち継ぎごとの、わずかな色の違い（元の床の明るさに掛ける）。ゲームの 8 段の色では、暗い板だけが 1 段下がって見える。
# 明るい板は 1.03 まで。青は少し引く（引かないと、8 段の色で暗い板が青みに寄り、明るい板に青い点が散った）。
# 升の境の板（t 0〜0.25・0.75〜1）は隣の岸壁と 1 枚に見えるので、元の色のまま変えない。
TONES = ((0.93, 1.00), (1.00, 1.03), (1.03, 0.93), (1.00, 1.00))


def slabs(water, M, P):
    g = 0.003 + 0.0002                                  # 目地の幅の半分（面を重ねない）
    for i, row in enumerate(TONES):
        for j, k in enumerate(row):
            if k == 1.0:
                continue
            m = mat(f"pq_slab{k:.2f}", (0.40 * k, 0.39 * k, 0.355 * k), rough=0.9, spec=0.2, noise=(1.0, 0.08), bump=(40, 0.12))
            s0, s1 = 0.25 * i, min(0.25 * (i + 1), 0.8719)
            wbox(water, s0 + g, s1 - (g if i < 3 else 0), JOINTS[j] + g, JOINTS[j + 1] - g, Z - 0.02, Z + 0.006, m, P, "slab")


def ring(P, x, y, z, r, tube, m, seg=40, sides=10):
    """綱の 1 巻き（水平の輪）。"""
    verts, faces = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for j in range(sides):
            b = 2 * math.pi * j / sides
            q = r + tube * math.cos(b)
            verts.append(G(x + q * math.cos(a), y + q * math.sin(a), z + tube * math.sin(b)))
            n, n2 = (i + 1) % seg, (j + 1) % sides
            faces.append((i * sides + j, i * sides + n2, n * sides + n2, n * sides + j))
    me = bpy.data.meshes.new("rope")
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new("rope", me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m)
    o.data.shade_smooth()
    o.parent = P
    return o


def coil(water, s, t, P, snow, r=1.05, layers=2):
    """巻いて置いた係船の綱。輪を外から内へ並べ、間に暗いすき間を見せる。外の半径 r m、高さは 0.2 × layers + 0.05m。"""
    m, m2, gap = (mat("pq_rope", (0.47, 0.40, 0.285), rough=0.95, spec=0.1), mat("pq_rope2", (0.35, 0.29, 0.20), rough=0.95, spec=0.1),
                  mat("pq_ropegap", (0.13, 0.105, 0.075), rough=1.0, spec=0.05))
    x, y = xy(water, s, t)
    n = max(2, round((r - 0.25) / 0.30))
    for i in range(layers):
        z = Z + 0.12 + 0.20 * i
        for j in range(n - i):                             # 上の段ほど内の輪を減らし、真ん中のくぼみを見せる
            q = r - 0.13 - 0.30 * j - 0.02 * i
            ring(P, x, y, z, q, 0.125, m if (i + j) % 2 == 0 else m2)
    cyl("ropegap", x, y, Z + 0.05, r - 0.16, 0.10, "z", gap, verts=32, parent=P)
    if snow:
        # 輪の内側を埋めた、低い丸い雪（輪の形に載せると浮き輪に見えた）。外の 1 巻きは綱を見せる
        o = ico("ropesnow", 1.0, 4)
        o.location, o.scale, o.parent = G(x, y, Z + 0.20 * layers), (r - 0.20, r - 0.20, 0.17), P
        o.data.materials.append(SN.material(P))
        o.data.shade_smooth()


def wheel_stop(water, s, t, P, snow, half=1.15):
    """低い車止め（長さ 2.3m・幅 0.40m・高さ 0.24m）。岸に平行。"""
    m = mat("pq_stop", (0.54, 0.52, 0.46), rough=0.85, spec=0.2)
    k = 1 / TILE
    wbox(water, s - 0.20 * k, s + 0.20 * k, t - half * k, t + half * k, Z - 0.02, Z + 0.24, m, P, "wheelstop", bevel=0.05)
    snow.cap(s - 0.20 * k, s + 0.20 * k, t - half * k, t + half * k, Z + 0.24, 0.7, inset=0.02)


def bare_pallet(k, z=0.0):
    """荷の無いパレット（1.45 × 1.25 × 0.20m）。上の板の間から暗いすき間を見せる。"""
    k.b("palletgap", -0.68, 0.68, -0.58, 0.58, z, z + 0.12, "gap")
    n, w, gap = 4, 0.285, 0.10
    for i in range(n):
        u = -0.725 + i * (w + gap)
        k.b("palletboard", u, u + w + 0.01, -0.625, 0.625, z + 0.10, z + 0.20, "batten" if i % 2 else "pallet")


def pallet_at(water, s, t, turn, P, snow, n=1):
    """パレット n 枚。turn 度だけ回して置く（回しても向きの違う絵で同じ側へ回る）。"""
    x, y = xy(water, s, t)
    e = bpy.data.objects.new("pallet_pivot", None)
    bpy.context.scene.collection.objects.link(e)
    e.location, e.rotation_euler, e.parent = G(x, y, 0), (0, 0, math.radians(turn)), P
    k = Kit(e, bool(snow), lambda u, v: (u, v), Z)
    for i in range(n):
        bare_pallet(k, 0.21 * i)
    k.cap(-0.72, 0.72, -0.62, 0.62, 0.21 * n)


def fittings(water, snow, P):
    if snow:
        SN.material(P)                                 # 雪の模様は升の座標で取る（パレットの向きの座標で作らせない）
    coil(water, 0.815, 0.365, P, snow)
    coil(water, 0.795, 0.468, P, snow, r=0.72, layers=2)
    for t in (0.375, 0.625):
        wheel_stop(water, 0.10, t, P, snow)
    pallet_at(water, 0.36, 0.665, 8, P, snow, 2)
    pallet_at(water, 0.43, 0.715, -24, P, snow, 1)


# ---------- 雪 ----------
def snow_floor(snow, M):
    """岸壁と同じ所に、同じ厚みで寄せる。上屋の跡は陸の側へ寄せた山にし、升の境では、隣の岸壁の上屋の間の山と同じ断面にする。"""
    if not snow:
        return
    th, end = SN.AMOUNT["bank"], 1.0 + snow.lap
    snow.swept((M["concrete"], M["joint"]), ((0.0, 1.0), (0.05, 1.0), (0.08, 0.0), (0.822, 0.0), (0.858, 1.0), (0.885, 1.0), (0.90, 0.0), (1.0, 0.0)))
    snow.sheet(0.0004, 0.074, 0.0, end, Z, th, (False, True, False, False), edge=0.5, sway=0.3, name="snowbank")
    snow.sheet(0.826, 0.899, 0.0, end, Z, th, (True, True, False, False), edge=0.5, sway=0.75, name="snowbank")
    snow.sheet(0.03, 0.43, 0.0, end, Z, th * 1.4, (True, True, False, False), field=land_heap(snow.water, th), name="snowside")


def land_heap(water, th, wide=0.43, narrow=0.27, edge=1.0, sway=0.25, dip=0.05):
    """上屋の跡の雪の高さ (u, v) → m。式は parts_snow.sheet と同じで、水の側の端だけを、升の境の wide（岸壁の山の端）から真ん中の narrow へ引く。"""
    def height(u, v):
        t = u / TILE
        near = 0.5 + 0.5 * math.cos(2 * math.pi * t)           # 升の境で 1、真ん中で 0
        x, y = xy(water, v / TILE, t)
        far = min(v - 0.03 * TILE, (narrow + (wide - narrow) * near) * TILE - v)
        k = min(1.0, max(0.0, (far - sway * (0.5 + 0.5 * SN.wave(x, y))) / edge))
        k = k * k * (3 - 2 * k)
        return -dip + (th * (1.15 + 0.25 * near) * (1 + 0.12 * SN.wave(x, y, 0.9)) + dip) * k
    return height
