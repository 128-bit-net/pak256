"""平面を組み合わせる屋根と形の部品: 角棒・断面を伸ばす形・傾いた面の板・瓦と金属板の屋根（切妻・寄棟・L 字）・その上の雪。MIT License。#1045。

年代別の戸建て・商店・町工場（house_bungalow など）のモデルが読む（bpy が要る）。
座標は「ゲームの座標」（x = 東、y = 南、z = 上。m）。屋根は「軒の 2 点から始まる平面の多角形」で作るので、寄棟・切妻・出窓や玄関の小さな屋根を、点の並びを変えるだけで作れる。
冬は、モデルの始めに winter(P) を呼ぶ。雪の材質を根 P に付け、瓦・金属板・棟を作る関数が、それを見て雪も載せる。
"""
import bpy
from mathutils import Vector

from common import G
from parts import _make_consistent, mesh_obj, snow_mat
from parts_corner import outset, poly
from parts_ground import F


def root(name):
    P = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(P)
    return P


# ---------- 雪 ----------
def winter(P):
    """冬: 雪の材質を用意する（モデルの始めに呼ぶ）"""
    P["snow"] = snow_mat(P)
    return P["snow"]


def snow_of(P):
    """雪の材質（夏は None）"""
    return P.get("snow")


def winter_touch(P, *more):
    """冬: 株・木・台・車・段など、雪の板を載せない物の上向きの面に雪を混ぜる（モデルの終わりに呼ぶ）。more: ほかに雪を混ぜる材質の名前の始まり"""
    for m in {s.material for o in P.children if o.type == "MESH" for s in o.material_slots if s.material}:
        if m.name.startswith(("leaf", "s_leaf")):
            F.snowy(m, P, 0.95, 0.05, 0.55, scale=1.0, bare=0.30, band=(0.36, 0.56))
        elif m.name.startswith("pvcell"):                               # 太陽光パネル: 雪が滑り落ちて、所々に残る
            F.snowy(m, P, 0.92, scale=0.45, bare=0.85, band=(0.44, 0.55))
        elif m.name.startswith(more + ("plinth", "palestone", "carpaint", "carroof", "tank", "stackband", "rim", "lowbrick", "flagstone", "mech")):
            F.snowy(m, P, 0.85)


def snow_layer(name, pts, P, base=0.12, depth=0.24, lip=0.05, pitch=0.5):
    """瓦の面 pts の雪。瓦の段が浅く残る（段ごとに下端が lip 厚い）"""
    pl = Plane(*pts[:3])
    poly = [pl.ts(p) for p in pts]
    ln = max(s for _, s in poly)
    n = max(1, int(ln / pitch + 0.02))
    v, f = [], []
    for i in range(n):
        s0, s1 = i * pitch, ln if i == n - 1 else (i + 1) * pitch + 0.02
        q = _clip(poly, s0, min(s1, ln))
        if not q:
            continue
        b, c = len(v), len(q)
        v += [G(*pl.at(t, s, base)) for t, s in q]
        v += [G(*pl.at(t, s, depth + lip * (1 - (s - s0) / (s1 - s0)))) for t, s in q]
        f += [tuple(range(b, b + c)), tuple(reversed(range(b + c, b + 2 * c)))]
        f += [(b + j, b + c + j, b + c + (j + 1) % c, b + (j + 1) % c) for j in range(c)]
    _make_consistent(mesh_obj("snow_" + name, v, f, snow_of(P), P))


def ridge_snow(p0, p1, P, dz=0.30, w=0.56, h=0.20):
    if snow_of(P):
        beam("snow_ridge", p0, p1, w, h, snow_of(P), P, dz)


# ---------- 形 ----------
def beam(name, p0, p1, w, h, m, P, dz=0.0):
    """2 点（ゲームの座標）を結ぶ角棒。w = 横の幅、h = 上下の厚さ。棟・破風板・樋・柵の横木に使う"""
    a, b = Vector(p0) + Vector((0, 0, dz)), Vector(p1) + Vector((0, 0, dz))
    d = (b - a).normalized()
    side = d.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    up = side.cross(d).normalized()
    v = [q + side * (i * w / 2) + up * (j * h / 2) for q in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]
    o = mesh_obj(name, [G(*q) for q in v], f, m, P)
    _make_consistent(o)
    return o


def extrude(name, prof, axis, lo, hi, m, P):
    """断面の多角形を axis の向きに lo〜hi へ伸ばす。axis "x" なら prof = (y, z)、"y" なら (x, z)"""
    n = len(prof)
    v = [(q, a, z) if axis == "x" else (a, q, z) for q in (lo, hi) for a, z in prof]
    f = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    o = mesh_obj(name, [G(*p) for p in v], f, m, P)
    _make_consistent(o)
    return o


def shed_walls(name, axis, a0, a1, b0, b1, z0, za, zb, m, P):
    """片流れの箱（a の向きに上端が za → zb と傾く）。axis = 断面を伸ばす向き（傾く向きと直交）"""
    return extrude(name, [(a0, z0), (a1, z0), (a1, zb), (a0, za)], axis, b0, b1, m, P)


def poly_top(P, name, pts, z0, top, m):
    """上端が top(x, y) と傾く多角形の柱（屋根の下の面に合わせる壁）"""
    n = len(pts)
    v = [G(x, y, z0) for x, y in pts] + [G(x, y, top(x, y)) for x, y in pts]
    f = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    _make_consistent(mesh_obj(name, v, f, m, P))


def grid_sheet(P, name, nu, nv, at, m):
    """格子の厚い板（谷に溜まる雪）。at(u, v)（0〜1）が (x, y, 下の z, 上の z) を返す"""
    v = [G(x, y, z) for i in range(nu + 1) for j in range(nv + 1) for x, y, a, b in (at(i / nu, j / nv),) for z in (a, b)]

    def k(i, j, t):
        return 2 * (i * (nv + 1) + j) + t
    f = []
    for i in range(nu):
        for j in range(nv):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            f += [tuple(k(*c, 0) for c in q), tuple(k(*c, 1) for c in reversed(q))]
    edge = [(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)] + [(0, j) for j in range(nv, 0, -1)]
    for a, b in zip(edge, edge[1:] + edge[:1]):
        f.append((k(*a, 0), k(*a, 1), k(*b, 1), k(*b, 0)))
    o = mesh_obj(name, v, f, m, P)
    _make_consistent(o)
    return o


def edge_band(P, name, plan, edges, d_in, d_out, z0, z1, m):
    """多角形 plan の辺 edges に沿う帯（内 d_in〜外 d_out m）。角は留めで合わせる"""
    a, b = outset(plan, d_in), outset(plan, d_out)
    n = len(plan)
    for i in edges:
        j = (i + 1) % n
        poly(name, [a[i], a[j], b[j], b[i]], z0, z1, m, P)


# ---------- 傾いた面 ----------
class Plane:
    """屋根の面。a → b が軒（水平な下の辺）、c は棟の側の点。(t, s, n) = 軒に沿う・斜面を上る・面から上へ"""

    def __init__(self, a, b, c):
        self.o = Vector(a)
        self.u = (Vector(b) - self.o).normalized()
        w = Vector(c) - self.o
        self.v = (w - self.u * w.dot(self.u)).normalized()
        self.n = self.u.cross(self.v)
        if self.n.z < 0:
            self.n = -self.n

    def at(self, t, s, n=0.0):
        return self.o + self.u * t + self.v * s + self.n * n

    def ts(self, p):
        w = Vector(p) - self.o
        return w.dot(self.u), w.dot(self.v)

    def slab(self, name, t0, t1, s0, s1, n0, n1, m, P):
        """面に沿った薄い箱（天窓・太陽光パネル・立てはぜ）"""
        v = [G(*self.at(t, s, n)) for n in (n0, n1) for t, s in ((t0, s0), (t1, s0), (t1, s1), (t0, s1))]
        f = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]
        o = mesh_obj(name, v, f, m, P)
        _make_consistent(o)
        return o


def _clip(poly, lo, hi):
    for sgn, lim in ((1, lo), (-1, -hi)):
        out = []
        for i, p in enumerate(poly):
            q = poly[(i + 1) % len(poly)]
            dp, dq = sgn * p[1] - lim, sgn * q[1] - lim
            if dp >= 0:
                out.append(p)
            if (dp > 1e-9 and dq < -1e-9) or (dp < -1e-9 and dq > 1e-9):
                k = dp / (dp - dq)
                out.append((p[0] + (q[0] - p[0]) * k, lim * sgn))
        poly = out
        if len(poly) < 3:
            return []
    return poly


def deck(name, pts, m, P, n0=-0.10, n1=0.045):
    """屋根の面の下地（多角形の板）。Plane を返す"""
    pl = Plane(*pts[:3])
    k = len(pts)
    v = [G(*(Vector(p) + pl.n * n)) for n in (n0, n1) for p in pts]
    f = [tuple(range(k)), tuple(reversed(range(k, 2 * k)))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)]
    _make_consistent(mesh_obj(name, v, f, m, P))
    return pl


# ---------- 屋根 ----------
def tiled(name, pts, tile, butt, P, pitch=0.5, lip=0.14, strip=0.1):
    """瓦の面。pts は軒の 2 点から始まる平面の凸多角形。段は parts.roof_courses と同じ（下端が lip 浮いたくさび・下端を暗く）"""
    pl = deck(name + "_deck", pts, tile, P)
    poly = [pl.ts(p) for p in pts]
    ln = max(s for _, s in poly)
    n = max(1, int(ln / pitch + 0.02))
    verts, faces, fm = [], [], []
    for i in range(n):
        s0, s1 = i * pitch, ln if i == n - 1 else (i + 1) * pitch
        cut = s0 + min(strip, (s1 - s0) / 2)
        for lo, hi, k in ((s0, cut, 1), (cut, s1, 0)):
            q = _clip(poly, lo, hi)
            if not q:
                continue
            b, c = len(verts), len(q)
            for up in (0, 1):
                for t, s in q:
                    h = lip + (0.012 - lip) * (s - s0) / (s1 - s0)
                    verts.append(G(*pl.at(t, s, 0.045 + (h + 0.005 if up else 0.0))))
            faces.append(tuple(range(b + c, b + 2 * c)))
            fm.append(k)
            for j in range(c):
                j2 = (j + 1) % c
                if abs(q[j][1] - cut) < 1e-6 and abs(q[j2][1] - cut) < 1e-6:
                    continue
                faces.append((b + j, b + j2, b + c + j2, b + c + j))
                fm.append(k)
    o = mesh_obj(name, verts, faces, tile, P)
    o.data.materials.append(butt)
    for p, k in zip(o.data.polygons, fm):
        p.material_index = k
    if snow_of(P):
        snow_layer(name, pts, P)
    return pl


def seamed(name, pts, m, P, pitch=0.9, w=0.13, h=0.11, m_seam=None):
    """立てはぜの金属の屋根（四角い面だけ）。軒から棟へ、pitch ごとの細い筋"""
    pl = deck(name, pts, m, P)
    tw, ln = pl.ts(pts[1])[0], pl.ts(pts[2])[1]
    n = round(tw / pitch)
    for i in range(1, n):
        t = tw * i / n
        pl.slab(name + "_seam", t - w / 2, t + w / 2, 0.02, ln - 0.02, 0.045, 0.05 + h, m_seam or m, P)
    if snow_of(P):
        pl.slab("snow_" + name, 0.08, tw - 0.08, 0.05, ln - 0.08, 0.06, 0.22, snow_of(P), P)
    return pl


def gable(name, axis, c, half, a0, a1, H, k, ov0, ov1, eave, tile, butt, trim, P, caps=True):
    """切妻の屋根。axis = 棟の向き、c = 棟の位置、half = 壁までの半分の幅、a0〜a1 = 壁の両端、k = 勾配、ov = 妻の側の出。
    棟の高さを返す"""
    zr, ze, r = H + half * k, H - eave * k, half + eave

    def pt(a, d, z):
        return (a, c + d, z) if axis == "x" else (c + d, a, z)
    e0, e1 = a0 - ov0, a1 + ov1
    for sg in (-1, 1):
        tiled(f"{name}{sg}", [pt(e0, sg * r, ze), pt(e1, sg * r, ze), pt(e1, 0, zr), pt(e0, 0, zr)], tile, butt, P)
        beam(name + "_gut", pt(e0, sg * (r + 0.08), ze - 0.08), pt(e1, sg * (r + 0.08), ze - 0.08), 0.2, 0.2, trim, P)
        if caps:
            for e, s in ((e0, -1), (e1, 1)):
                q = e + (0.03 + 0.006 * sg) * s            # 頂点で 2 枚が同じ面に重ならないようにずらす
                beam(name + "_verge", pt(q, sg * (r + 0.02), ze - 0.02), pt(q, 0, zr), 0.12, 0.34, trim, P)
    beam(name + "_ridge", pt(e0 + 0.02, 0, zr + 0.13), pt(e1 - 0.02, 0, zr + 0.13), 0.42, 0.2, tile, P)
    ridge_snow(pt(e0, 0, zr), pt(e1, 0, zr), P)
    return zr


def hip(name, x0, x1, y0, y1, H, k, eave, tile, butt, trim, P):
    """寄棟の屋根（棟は長い方の向き）。棟の高さを返す"""
    a0, a1, b0, b1 = x0 - eave, x1 + eave, y0 - eave, y1 + eave
    ze, r = H - eave * k, min(a1 - a0, b1 - b0) / 2
    zr = ze + r * k
    if a1 - a0 >= b1 - b0:
        r0, r1 = (a0 + r, (b0 + b1) / 2, zr), (a1 - r, (b0 + b1) / 2, zr)
    else:
        r0, r1 = ((a0 + a1) / 2, b0 + r, zr), ((a0 + a1) / 2, b1 - r, zr)
    c = [(a0, b0, ze), (a1, b0, ze), (a1, b1, ze), (a0, b1, ze)]
    ends = (r0, r1, r1, r0) if a1 - a0 >= b1 - b0 else (r0, r0, r1, r1)
    for i in range(4):
        j = (i + 1) % 4
        pts = [c[i], c[j], ends[j]] + ([ends[i]] if ends[i] != ends[j] else [])
        tiled(f"{name}{i}", pts, tile, butt, P)
        beam(name + "_hip", c[i], ends[i], 0.36, 0.26, tile, P, 0.12)
        ridge_snow(c[i], ends[i], P)
        out = ((0, -1), (1, 0), (0, 1), (-1, 0))[i]
        q = [(p[0] + 0.08 * out[0] + e * out[1], p[1] + 0.08 * out[1] - e * out[0], p[2] - 0.08)
             for p, e in ((c[i], 0.0), (c[j], 0.0))]
        beam(name + "_gut", *q, 0.2, 0.2, trim, P)
    beam(name + "_ridge", r0, r1, 0.44, 0.26, tile, P, 0.16)
    ridge_snow(r0, r1, P, 0.34)
    return zr


def gable_l(P, o, i, f, H, K, eave, ov, tile, butt, trim, wall):
    """L 字の切妻（外の壁 o・入り隅の壁 i・翼の端 f。x と y で同じ）。翼の端は妻、出た角は隅棟、入り隅は谷。(棟の位置, 棟の高さ) を返す"""
    a, b, e = o - eave, i + eave, f + ov
    c, ze = (o + i) / 2, H - eave * K
    zr = H + (i - o) / 2 * K
    top = (c, c, zr)
    for n, pts in enumerate(([(a, a, ze), (e, a, ze), (e, c, zr), top], [(e, b, ze), (b, b, ze), top, (e, c, zr)],
                             [(a, e, ze), (a, a, ze), top, (c, e, zr)], [(b, b, ze), (b, e, ze), (c, e, zr), top])):
        tiled(f"roof{n}", pts, tile, butt, P)
    beam("roof_hip", (a, a, ze), top, 0.36, 0.24, tile, P, 0.12)
    ridge_snow((a, a, ze), top, P)
    beam("roof_valley", (b, b, ze), top, 0.34, 0.10, butt, P, 0.13)
    g, z = 0.08, ze - 0.08
    for p, q in (((a - g, a - g), (e, a - g)), ((a - g, a - g), (a - g, e)), ((b + g, b + g), (e, b + g)), ((b + g, b + g), (b + g, e))):
        beam("roof_gut", (*p, z), (*q, z), 0.2, 0.2, trim, P)
    for k, sw in enumerate((False, True)):
        def w(x, y, zz):
            return (y, x, zz) if sw else (x, y, zz)
        beam("roof_ridge", w(c, c, zr + 0.13), w(e - 0.02, c, zr + 0.13), 0.42, 0.2 - 0.01 * k, tile, P)
        ridge_snow(w(c, c, zr), w(e, c, zr), P, 0.30 + 0.015 * k)
        for s, d in ((0, a), (1, b)):
            q = e + 0.03 + 0.006 * s
            beam("roof_verge", w(q, d, ze - 0.02), w(q, c, zr), 0.12, 0.34, trim, P)
        extrude("gablewall", [(o, H - 0.02), (i, H - 0.02), (c, zr - 0.03)], "y" if sw else "x", c, f - 0.005, wall, P)
    return c, zr
