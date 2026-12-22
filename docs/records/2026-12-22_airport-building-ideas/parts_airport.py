"""空港の駅・格納庫の案（#885）の Blender モデルが共有する部品。MIT License。bpy の中だけで読み込む。

座標はゲームの座標（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）で、敷地の中心が原点。向きは 0（南 = 画面の左下が誘導路の側）だけ。
変種: all = 全部、back = 後ろの絵（飛行機の下）、front = 前の絵（飛行機の上）。back・front は、相手の側の物をカメラからだけ隠す（影は残る）。
会社の色は、上 = 段 6・左下の面 = 段 5・右下の面 = 段 4（線路の駅と同じ）。下は灰。
"""
import math
import os
import sys

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "city", "town_buildings", "blender"))

from common import G, box, cyl, mat, player_mat  # noqa: E402
from parts import _make_consistent, bmat, decal_mat, mesh_obj, wbox  # noqa: E402,F401
from parts_industrial import corrugated, steel_door, steel_window, stripe, wall_sheet  # noqa: E402,F401

VARIANTS = ("all", "back", "front")
T = 13.2                               # タイルの半分（m）
STEP_TOP, STEP_SW, STEP_SE = 6, 5, 4
UNDER = (0.20, 0.20, 0.20)


class Site:
    def __init__(self, variant):
        self.v = variant
        self.P = bpy.data.objects.new("site", None)
        bpy.context.scene.collection.objects.link(self.P)
        self._seen, self._side = set(), "back"
        self.M = materials(self.P)

    def side(self, name):
        """この後に置く物の層（"back"・"front"）。"""
        self._flush()
        self._side = name

    def _flush(self):
        for o in self.P.children:
            if o.name not in self._seen:
                self._seen.add(o.name)
                if self.v != "all" and self._side != self.v:
                    o.visible_camera = False

    def finish(self):
        self._flush()
        return self.P

    def B(self, x0, x1, y0, y1, z0, z1, m, bevel=0.0, name="b"):
        return box(name, x0, x1, y0, y1, z0, z1, self.M.get(m, m) if isinstance(m, str) else m, bevel=bevel, parent=self.P)

    def C(self, x, y, z, r, length, axis, m, verts=20, name="c"):
        o = cyl(name, x, y, z, r, length, axis, self.M[m] if isinstance(m, str) else m, verts=verts, parent=self.P)
        for p in o.data.polygons:              # ふたの面は平らにする（なめらかなままだと、胴が球のように陰る）
            p.use_smooth = len(p.vertices) == 4
        return o

    def lights(self, spots, w, z, power=4.0):
        """建物の中を起こす天井の灯り（下を向く光る板。屋根の下なので絵には写らない）。"""
        m = mat(f"hall_light{power}", (0.8, 0.8, 0.78), emit=((1.0, 0.97, 0.9), power))
        for x, y in spots:
            rect_down(self, x - w / 2, x + w / 2, y - w / 2, y + w / 2, z, m)

    def pc(self, x0, x1, y0, y1, z0, z1, sub=False, shift=0, faces=("top", "sw", "se"), base="under", name="pc"):
        """会社の色の箱（faces の面だけ。ほかの面は base）。"""
        return company(self.B(x0, x1, y0, y1, z0, z1, base, name=name), sub, shift, faces)


def pc_mat(step, sub):
    return player_mat(mat(f"pc{'s' if sub else ''}{step}", UNDER, rough=0.5, spec=0.4), step, sub)


def company(o, sub=False, shift=0, faces=("top", "sw", "se")):
    """物 o の、見える向きの面を会社の色にする（面の法線の一番大きい向きで段を決める）。"""
    slots = {}
    for p in o.data.polygons:
        n = p.normal
        ax = max(((n.z, "top", STEP_TOP), (-n.y, "sw", STEP_SW), (n.x, "se", STEP_SE)))
        if ax[0] < 0.3 or ax[1] not in faces:
            continue
        st = ax[2] + shift
        if st not in slots:
            o.data.materials.append(pc_mat(st, sub))
            slots[st] = len(o.data.materials) - 1
        p.material_index = slots[st]
    return o


def materials(P):
    return dict(
        under=mat("under", UNDER, rough=0.6),
        # 地面。大型は今のエプロン (170,168,160)・目地 (146,144,138)、小さい方は今の駅の舗装 (162,160,154) に合わせる
        apron=bmat("apron", (0.408, 0.390, 0.342), P, rough=0.95, spec=0.15, noise=(0.5, 0.025), noise2=(0.12, 0.015, 0.35, 0.65)),
        joint=mat("joint", (0.288, 0.274, 0.242), rough=0.95, spec=0.15),
        pave=bmat("pave", (0.367, 0.350, 0.314), P, rough=0.95, spec=0.15, noise=(0.5, 0.04), noise2=(0.12, 0.035, 0.35, 0.65)),
        pavejoint=mat("pavejoint", (0.262, 0.255, 0.226), rough=0.95, spec=0.15),
        floor=bmat("floor", (0.30, 0.30, 0.285), P, rough=0.7, spec=0.3, noise=(0.4, 0.06)),
        yellow=mat("yellow", (0.76, 0.50, 0.03), rough=0.75),
        curb=mat("curb", (0.45, 0.44, 0.40), rough=0.9, spec=0.15),
        conc=bmat("conc", (0.30, 0.29, 0.27), P, rough=0.95, spec=0.2, noise=(4, 0.08)),
        cream=bmat("cream", (0.60, 0.55, 0.45), P, rough=0.85, spec=0.2, noise=(1.0, 0.04), streak=(1.0, 0.07, True), grime=(0.16, 0.3, 1.2)),
        white=mat("white", (0.78, 0.78, 0.76), rough=0.55),
        offwhite=bmat("offwhite", (0.66, 0.67, 0.67), P, rough=0.6, spec=0.3, noise=(1.0, 0.03), streak=(1.0, 0.06, True)),
        roof=bmat("roof", (0.225, 0.235, 0.25), P, rough=0.7, spec=0.3, noise=(0.9, 0.05)),
        rib=mat("rib", (0.34, 0.35, 0.365), rough=0.7, spec=0.3),
        membrane=bmat("membrane", (0.20, 0.20, 0.195), P, rough=0.9, spec=0.2, noise=(0.8, 0.06), noise2=(0.35, 0.05, 0.4, 0.6)),
        coping=mat("coping", (0.50, 0.50, 0.48), rough=0.7, spec=0.3),
        silver=bmat("silver", (0.43, 0.45, 0.47), P, rough=0.45, spec=0.4, noise=(0.7, 0.05)),
        silver2=bmat("silver2", (0.32, 0.34, 0.36), P, rough=0.5, spec=0.4, noise=(0.7, 0.05)),
        steel=mat("steel", (0.10, 0.11, 0.12), rough=0.5, spec=0.4),
        steel_lt=mat("steel_lt", (0.34, 0.35, 0.37), rough=0.5, spec=0.4),
        glass=mat("glass", (0.05, 0.085, 0.12), rough=0.1, spec=0.5),
        glass_hi=mat("glass_hi", (0.15, 0.21, 0.27), rough=0.1, spec=0.5),
        sky=mat("sky", (0.44, 0.52, 0.56), rough=0.35, spec=0.4),
        dark=mat("dark", (0.022, 0.022, 0.025), rough=0.8),
        tyre=mat("tyre", (0.035, 0.035, 0.037), rough=0.9),
        door=mat("door", (0.24, 0.27, 0.29), rough=0.6),
        wood=mat("wood", (0.34, 0.19, 0.085), rough=0.8),
        orange=mat("orange", (0.72, 0.17, 0.03), rough=0.7),
        red=mat("red", (0.45, 0.04, 0.03), rough=0.6),
        gsey=mat("gsey", (0.62, 0.42, 0.05), rough=0.6),
        case1=mat("case1", (0.24, 0.10, 0.05), rough=0.7),
        case2=mat("case2", (0.10, 0.15, 0.13), rough=0.7),
        lamp=mat("lamp", (0.72, 0.70, 0.60), rough=0.5),
    )


# ---------- 地面 ----------
def flat(sc, pts, z, m, name="gnd"):
    """水平な 1 枚の面（側面が無いので、タイルの縁から厚みが出ない）。"""
    o = mesh_obj(name, [G(x, y, z) for x, y in pts], [tuple(reversed(range(len(pts))))], sc.M[m] if isinstance(m, str) else m, sc.P)
    if o.data.polygons[0].normal.z < 0:
        o.data.flip_normals()
    return o


def rect(sc, x0, x1, y0, y1, z, m, name="gnd"):
    return flat(sc, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, m, name)


def rect_down(sc, x0, x1, y0, y1, z, m):
    o = rect(sc, x0, x1, y0, y1, z, m, "hall_light")
    o.data.flip_normals()
    o.visible_camera = False
    return o


def uv(t):
    return (t - 0.5) * 26.4


def stand_small(sc, stop=0.50):
    """小さい駅・格納庫の舗装（今の絵と同じ形: タイルの 0.02〜0.98 と、誘導路の側の 0.30〜0.70）。stop は停止の線の位置（つながる辺から）。"""
    lo, hi, a, b = uv(0.02), uv(0.98), uv(0.30), uv(0.70)
    flat(sc, [(lo, lo), (hi, lo), (hi, hi), (b, hi), (b, T), (a, T), (a, hi), (lo, hi)], 0.0, "pave", "pave")
    for t in (1 / 3, 2 / 3):
        rect(sc, uv(t) - 0.1, uv(t) + 0.1, lo, hi, 0.008, "pavejoint")
        rect(sc, lo, hi, uv(t) - 0.1, uv(t) + 0.1, 0.018, "pavejoint")
    w = 0.016 * 26.4
    ys = uv(1 - stop)
    rect(sc, -w, w, ys, T, 0.028, "yellow", "line")
    rect(sc, a, b, ys - 0.02 * 26.4, ys + 0.02 * 26.4, 0.038, "yellow", "stopline")


def apron_full(sc, n=1, z=0.0, skip=None):
    """n×n 升の、今のエプロンと同じ舗装（目地は 1/3 升ごと・幅は 0.012 × 2 / 3 升）。"""
    h = n * T
    rect(sc, -h, h, -h, h, z, "apron", "apron")
    w = 0.012 / 3 * 26.4
    for k in range(3 * n + 1):
        c = -h + k * 8.8
        lo, hi = max(-h, c - w), min(h, c + w)
        rect(sc, lo, hi, -h, h, z + 0.008, "joint")
        rect(sc, -h, h, lo, hi, z + 0.018, "joint")


# ---------- 形 ----------
def extrude_xz(sc, name, pts, y0, y1, m):
    """(x, z) の輪郭を y0〜y1 に押し出した物。凹んだ輪郭でもよい。"""
    n = len(pts)
    v = [G(x, y0, z) for x, z in pts] + [G(x, y1, z) for x, z in pts]
    f = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = mesh_obj(name, v, f, sc.M[m] if isinstance(m, str) else m, sc.P)
    _make_consistent(o)
    return o


def extrude_yz(sc, name, pts, x0, x1, m):
    n = len(pts)
    v = [G(x0, y, z) for y, z in pts] + [G(x1, y, z) for y, z in pts]
    f = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = mesh_obj(name, v, f, sc.M[m] if isinstance(m, str) else m, sc.P)
    _make_consistent(o)
    return o


def arc(hw, zs, rise, n=40, a0=0.0, a1=math.pi):
    """だ円の弧の (x, z)（右から左へ）。半幅 hw・起点の高さ zs・盛り上がり rise。"""
    return [(hw * math.cos(a0 + (a1 - a0) * i / n), zs + rise * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def vault(sc, name, y0, y1, hw, zs, rise, m, period=0.9, amp=0.09, n=48, a0=0.0, a1=math.pi, seg=8):
    """かまぼこ屋根の表の面。波板の筋は弧に沿う（波は y の向きに並ぶ）。"""
    cnt = max(2, round((y1 - y0) / period * seg))
    prof = arc(hw, zs, rise, n, a0, a1)
    v, f = [], []
    for i in range(cnt + 1):
        y = y0 + (y1 - y0) * i / cnt
        h = amp * 0.5 * (1 - math.cos(2 * math.pi * (y - y0) / period))
        for k, (x, z) in enumerate(prof):
            t = a0 + (a1 - a0) * k / n
            nx, nz = math.cos(t) / hw, math.sin(t) / rise
            ln = math.hypot(nx, nz)
            v.append(G(x + h * nx / ln, y, z + h * nz / ln))
    w = n + 1
    for i in range(cnt):
        for k in range(n):
            f.append((i * w + k, i * w + k + 1, (i + 1) * w + k + 1, (i + 1) * w + k))
    o = mesh_obj(name, v, f, sc.M[m] if isinstance(m, str) else m, sc.P)
    for p in o.data.polygons:
        p.use_smooth = True
    if o.data.polygons[len(o.data.polygons) // 2].normal.z < 0:
        o.data.flip_normals()
    return o


def ring(sc, name, y0, y1, outer, inner, m):
    """外の弧 outer・内の弧 inner（(hw, zs, rise)）の間の帯を y0〜y1 に押し出す（妻の縁・はり）。"""
    return extrude_xz(sc, name, arc(*outer) + list(reversed(arc(*inner))), y0, y1, m)


def skylight(sc, y0, y1, hw, zs, rise, a0, a1, up, frame, da):
    """かまぼこ屋根の明かり取り。厚みのある枠（屋根の中まで入る）と、その上のガラスの板。up は屋根の面からの高さ。"""
    def slab(name, ya, yb, t0, t1, lo, hi, m):
        o = extrude_xz(sc, name, arc(hw, zs, rise + hi, 12, t0, t1) + list(reversed(arc(hw, zs, rise + lo, 12, t0, t1))), ya, yb, m)
        for p in o.data.polygons:
            p.use_smooth = False
    slab("skyframe", y0, y1, a0, a1, -0.2, up, "coping")
    slab("skylight", y0 + frame, y1 - frame, a0 + da, a1 - da, 0.0, up + 0.06, "sky")


PLANE = [(0, 1.0), (0.10, 0.86), (0.12, 0.34), (0.98, -0.12), (0.98, -0.34), (0.12, -0.12), (0.09, -0.62),
         (0.38, -0.84), (0.38, -1.0), (0, -0.90)]


def plane_icon(sc, side, p, a, z, s, m="white", d=0.05, turn=0.0):
    """飛行機の印（上から見た形。上が機首、turn はラジアンで右回り）。面 side（"+x"・"+y"）の位置 p に貼る。s は半分の大きさ（m）。"""
    pts = PLANE + [(-x, y) for x, y in reversed(PLANE[1:-1])]
    c, si = math.cos(turn), math.sin(turn)
    pts = [(x * c + y * si, -x * si + y * c) for x, y in pts]
    if side == "+y":
        return extrude_xz(sc, "icon", [(a + s * x, z + s * y) for x, y in pts], p + 0.012, p + d, m)
    return extrude_yz(sc, "icon", [(a - s * x, z + s * y) for x, y in pts], p + 0.012, p + d, m)


def windsock(sc, x, y, h):
    """吹き流し（橙と白の筒）。画面の右（+x・−y の向き）へなびく。"""
    sc.B(x - 0.16, x + 0.16, y - 0.16, y + 0.16, 0.0, h, "steel_lt", name="sockpole")
    sc.B(x - 0.4, x + 0.4, y - 0.4, y + 0.4, 0.0, 0.3, "conc", name="sockbase")
    n = 5
    for i in range(n):
        s0, s1 = 0.2 + i * 0.62, 0.2 + (i + 1) * 0.62
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.56 - i * 0.055, radius2=0.56 - (i + 1) * 0.055, depth=0.62)
        o = bpy.context.active_object
        o.name = "sock"
        o.data.materials.append(sc.M["orange" if i % 2 == 0 else "white"])
        c = (s0 + s1) / 2 / math.sqrt(2)
        o.location = G(x + c, y - c, h - 0.45 - 0.10 * i)
        o.rotation_euler = (0, math.radians(94), math.radians(45))
        o.parent = sc.P


def bag_cart(sc, x, y, along="y"):
    """手荷物の台車（かばん 3 つ）。along の向きに長さ 2.6m。"""
    def b(a0, a1, c0, c1, z0, z1, m):
        if along == "y":
            sc.B(x + c0, x + c1, y + a0, y + a1, z0, z1, m, name="cart")
        else:
            sc.B(x + a0, x + a1, y + c0, y + c1, z0, z1, m, name="cart")
    b(-1.3, 1.3, -0.65, 0.65, 0.42, 0.58, "gsey")
    for a in (-0.95, 0.95):
        b(a - 0.24, a + 0.24, -0.62, 0.62, 0.0, 0.42, "tyre")
    b(-1.3, -1.16, -0.65, 0.65, 0.58, 1.25, "gsey")
    b(-1.0, -0.2, -0.5, 0.45, 0.58, 1.15, "case1")
    b(-0.1, 0.5, -0.45, 0.5, 0.58, 1.0, "case2")
    b(0.6, 1.2, -0.5, 0.4, 0.58, 1.2, "case1")


def tug(sc, x, y):
    """機体を引く車（長さ 5m・幅 2.4m。前が +y）。"""
    B = sc.B
    B(x - 1.2, x + 1.2, y - 2.5, y + 2.5, 0.55, 1.25, "gsey", name="tug")
    B(x - 1.05, x + 1.05, y - 0.6, y + 0.9, 1.25, 2.1, "glass_hi", name="tugcab")
    B(x - 1.12, x + 1.12, y - 0.7, y + 1.0, 2.1, 2.28, "white", name="tugroof")
    B(x - 0.9, x + 0.9, y - 2.3, y - 0.9, 1.25, 1.5, "steel", name="tugdeck")
    for sx in (-1, 1):
        for a in (-1.6, 1.6):
            sc.C(x + sx * 1.02, y + a, 0.62, 0.55, 0.5, "x", "tyre", name="tugwheel")


def tool_chest(sc, x, y):
    """引き出しの付いた工具箱（幅 3m）。"""
    sc.B(x - 0.7, x + 0.7, y - 1.5, y + 1.5, 0.15, 1.9, "red", name="chest")
    for j in range(3):
        for a in (-0.72, 0.72):
            sc.B(x + 0.7, x + 0.76, y + a - 0.62, y + a + 0.62, 0.3 + j * 0.53, 0.72 + j * 0.53, "coping", name="drawer")
    sc.B(x - 0.75, x + 0.75, y - 1.55, y + 1.55, 1.9, 2.02, "steel_lt", name="chesttop")
    sc.B(x - 0.6, x + 0.6, y - 1.4, y + 1.4, 0.03, 0.15, "steel", name="chestfoot")


def windows(sc, side, p, centers, w, z0, z1, frame="white", split=True):
    """窓（枠 0.12m・2 段のガラス・水切り）。"""
    M = sc.M
    for a in centers:
        steel_window(sc.P, side, p, a, z0, w, z1 - z0, 2 if split else 1, 1, M[frame], M["glass"], M["glass_hi"], M["coping"])
