"""ガラスでない壁の古い事務所（office_stone.py = 石張り・office_brick.py = れんが張り）が共有する部品。MIT License。

tools/blender/run.py がモデルを読むときに、同じフォルダのこのファイルを import する（bpy が要る）。
座標は tools/blender/common.py と同じ「ゲームの座標」（x = 東、y = 南、z = 上。m）。材質は手続きだけ。
- 壁の面は Flat（平らな面）か Arc（円筒の面）。どちらも box(名前, a0, a1, d0, d1, z0, z1, 材質) で、面に沿った a・外への深さ d の箱を置く。
- 窓は壁の厚さ T だけ奥に引っ込める: 芯の箱を T 内側に置き、柱型と腰壁を窓の周りに組む（窓を壁に貼ると、石や煉瓦の厚みが出ない）。
"""
import math

import bmesh
import bpy
from mathutils import Vector

import common
from common import G, light_mat
from parts import bmat, mesh_obj, prism


def _solid(name, P, verts, faces, m):
    o = mesh_obj(name, [G(*v) for v in verts], faces, m, P)
    bm = bmesh.new()                # 面の向きを外向きにそろえる（parts._make_consistent と同じ。編集モードに入らないので速い）
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    return o


HEX = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]


def box(name, x0, x1, y0, y1, z0, z1, m, bevel=0.0, parent=None):
    """common.box と同じ箱。角を丸めない物はメッシュを直に作る（bpy.ops は物の数に比例して遅くなり、千個を超える部品で 1 回の組み立てが 90 秒かかった）"""
    if bevel:
        return common.box(name, x0, x1, y0, y1, z0, z1, m, bevel=bevel, parent=parent)
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return _solid(name, parent, v, HEX, m)


class Flat:
    """平らな壁の面。side は '+y'・'+x'、p は壁の外の面の位置"""

    def __init__(self, P, side, p):
        self.P, self.side, self.p = P, side, p

    def box(self, name, a0, a1, d0, d1, z0, z1, m):
        if self.side == "+y":
            return box(name, a0, a1, self.p + d0, self.p + d1, z0, z1, m, parent=self.P)
        return box(name, self.p + d0, self.p + d1, a0, a1, z0, z1, m, parent=self.P)

    def arch(self, name, a, half, w, zs, z1, d0, d1, m, n=8):
        """半円のアーチの上の壁。a を中心に幅 2*half・高さ zs〜z1 の板から、半径 w/2 の半円（中心の高さ zs）を抜く"""
        def pt(u, d, z):
            return (u, self.p + d, z) if self.side == "+y" else (self.p + d, u, z)
        r = w / 2
        for s in (-1, 1):
            self.box(name, min(a + s * r, a + s * half), max(a + s * r, a + s * half), d0, d1, zs, z1, m)
        for i in range(n):
            t0, t1 = math.pi * i / n, math.pi * (i + 1) / n
            q = [(a + r * math.cos(t0), zs + r * math.sin(t0)), (a + r * math.cos(t1), zs + r * math.sin(t1)),
                 (a + r * math.cos(t1), z1), (a + r * math.cos(t0), z1)]
            _solid(name, self.P, [pt(u, d0, z) for u, z in q] + [pt(u, d1, z) for u, z in q], HEX, m)


class Arc:
    """円筒の壁の面。中心 (cx, cy)・半径 R。a は +x から +y へ測った弧の長さ（R の所の m）"""

    def __init__(self, P, cx, cy, R):
        self.P, self.cx, self.cy, self.R = P, cx, cy, R

    def box(self, name, a0, a1, d0, d1, z0, z1, m):
        n = max(1, math.ceil((a1 - a0) / self.R / math.radians(7)))
        v, f = [], []
        for i in range(n + 1):
            t = (a0 + (a1 - a0) * i / n) / self.R
            for r, z in ((self.R + d0, z0), (self.R + d1, z0), (self.R + d1, z1), (self.R + d0, z1)):
                v.append((self.cx + r * math.cos(t), self.cy + r * math.sin(t), z))
        for i in range(n):
            b = 4 * i
            f += [(b + k, b + (k + 1) % 4, b + 4 + (k + 1) % 4, b + 4 + k) for k in range(4)]
        f += [(0, 1, 2, 3), (4 * n + 3, 4 * n + 2, 4 * n + 1, 4 * n)]
        return _solid(name, self.P, v, f, m)


def window(face, a, z, w, h, T, frame, g_lo, g_hi, shade=None, shade_h=0.4, lit=None, mulls=1, rail=0.55, fw=0.11):
    """T だけ奥に引っ込んだ上げ下げ窓。mulls 本の縦の桟と、高さ rail の所の横の桟。shade: 上から下ろした日よけ。
    lit: 夜の灯りの名前。ガラスの縁の内側だけを光らせ、縦の桟は弱く（floor）光らせる。日よけは光らせない"""
    a0, a1, z1, zr = a - w / 2, a + w / 2, z + h, z + h * rail
    za, zb = z + 0.2, (z1 - h * shade_h if shade else z1) - 0.2
    ma = 0.2
    acut = [a0, a0 + ma, a1 - ma, a1] if lit else [a0, a1]
    zcut = sorted({z, zr, z1} | ({za, zb} if lit else set()))
    for i in range(len(acut) - 1):
        for j in range(len(zcut) - 1):
            zm = (zcut[j] + zcut[j + 1]) / 2
            g = g_lo if zm < zr else g_hi
            if lit and i == 1 and za < zm < zb:
                g = light_mat(g, lit)
            face.box("glass", acut[i], acut[i + 1], -T - 0.05, -T + 0.04, zcut[j], zcut[j + 1], g)
    if shade:
        face.box("shade", a0, a1, -T, -T + 0.055, z1 - h * shade_h, z1, shade)
    for c0, c1 in ((a0, a0 + fw), (a1 - fw, a1)):
        face.box("frame", c0, c1, -T, -T + 0.14, z, z1, frame)
    for c0, c1 in ((z, z + fw), (z1 - fw, z1)):
        face.box("frame", a0 + fw, a1 - fw, -T, -T + 0.13, c0, c1, frame)
    for k in range(mulls):
        c = a0 + (k + 1) * w / (mulls + 1)
        if lit:
            face.box("mull", c - 0.05, c + 0.05, -T, -T + 0.10, z + fw, za, frame)
            face.box("mull", c - 0.05, c + 0.05, -T, -T + 0.10, za, zb, light_mat(frame, "floor"))
            face.box("mull", c - 0.05, c + 0.05, -T, -T + 0.10, zb, z1 - fw, frame)
        else:
            face.box("mull", c - 0.05, c + 0.05, -T, -T + 0.10, z + fw, z1 - fw, frame)
    if not (lit and zr < zb):       # 灯る窓は横の桟を省く（光る面を 2 つに割らない）
        face.box("rail", a0 + fw, a1 - fw, -T, -T + 0.085, zr - 0.05, zr + 0.05, frame)


def strut(name, P, p0, p1, wdir, w, ndir, h, m, sink=0.03):
    """p0 → p1 の細い角棒（屋根の筋・ドームの骨）。wdir の向きに幅 w、ndir の向きに高さ h（sink だけ下へ埋める）"""
    p0, p1, wd, nd = (Vector(v) for v in (p0, p1, wdir, ndir))
    wd, nd = wd.normalized() * w / 2, nd.normalized()
    v = [p + s * wd + k * nd for p in (p0, p1) for s, k in ((-1, -sink), (1, -sink), (1, h), (-1, h))]
    return _solid(name, P, v, HEX, m)


def ribbon(name, P, pts, wdir, w, h, m, sink=0.03):
    """折れ線 pts = ((点, 外向きの向き), ...) に沿った 1 本の筋（ドームの骨）。継ぎ目で部品を重ねない"""
    wd = Vector(wdir).normalized() * w / 2
    v, f = [], []
    for p, nd in pts:
        p, nd = Vector(p), Vector(nd).normalized()
        v += [p + s * wd + k * nd for s, k in ((-1, -sink), (1, -sink), (1, h), (-1, h))]
    for i in range(len(pts) - 1):
        b = 4 * i
        f += [(b + k, b + (k + 1) % 4, b + 4 + (k + 1) % 4, b + 4 + k) for k in range(4)]
    e = 4 * (len(pts) - 1)
    f += [(0, 1, 2, 3), (e + 3, e + 2, e + 1, e)]
    return _solid(name, P, v, f, m)


def rect_stack(name, P, rings, m):
    """長方形の輪 rings = ((x0, x1, y0, y1, z), ...) を下から順につないで閉じた形（腰折れ屋根・その雪）"""
    v, f = [], []
    for x0, x1, y0, y1, z in rings:
        v += [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    for i in range(len(rings) - 1):
        b = 4 * i
        f += [(b + k, b + (k + 1) % 4, b + 4 + (k + 1) % 4, b + 4 + k) for k in range(4)]
    f += [(3, 2, 1, 0), tuple(4 * (len(rings) - 1) + k for k in range(4))]
    return _solid(name, P, v, f, m)


def revolve(name, P, cx, cy, prof, m, n=40, smooth=True):
    """(半径, 高さ) の並び prof を縦の軸で回した形（ドーム・水槽の屋根）。半径 0 は頂点"""
    v, f, idx = [], [], []
    for r, z in prof:
        if r < 1e-6:
            idx.append([len(v)] * n)
            v.append((cx, cy, z))
        else:
            idx.append(list(range(len(v), len(v) + n)))
            v += [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n), z) for k in range(n)]
    for a, b in zip(idx, idx[1:]):
        for k in range(n):
            q = tuple(dict.fromkeys((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])))
            if len(q) > 2:
                f.append(q)
    for e in (idx[0], idx[-1]):
        if e[0] != e[1]:
            f.append(tuple(e))
    o = _solid(name, P, v, f, m)
    for poly in o.data.polygons:
        poly.use_smooth = smooth and len(poly.vertices) <= 4
    return o


def new_parent(name):
    P = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(P)
    return P


def skylight(P, x0, x1, y0, y1, z0, z1, glass, frame, panes=3, bar=0.24, snow=None):
    """ガラスの屋根形の明かり取り（棟は x の向き）。glass = 明るさの違うガラス 2 色（1 枚おき）、frame = 太い枠の材質。
    枠は棟・軒・妻の縁・板の間。暗いガラスに細い桟だと、太陽光の板に見える（#1701）。snow: 冬は棟の上だけ（ガラスは下の部屋の熱で出たまま）"""
    ym, hy, rise = (y0 + y1) / 2, (y1 - y0) / 2, z1 - z0
    w = (x1 - x0) / panes
    for k in range(panes):
        prism("skyglass", x0 + k * w, x0 + (k + 1) * w, y0, y1, z0, z1, glass[k % 2], P)
    for k in range(panes + 1):
        x = x0 + bar / 2 + k * (x1 - x0 - bar) / panes
        for s in (1, -1):
            strut("skybar", P, (x, ym + s * hy, z0), (x, ym + s * 0.05, z1), (1, 0, 0), bar, (0, s * rise, hy), 0.07, frame)
    for s in (1, -1):
        box("skyeave", x0 - 0.04, x1 + 0.04, *sorted((ym + s * (hy - 0.12), ym + s * (hy + 0.08))), z0 - 0.02, z0 + 0.16, frame, parent=P)
    box("skyridge", x0 - 0.06, x1 + 0.06, ym - 0.15, ym + 0.15, z1 - 0.10, z1 + 0.12, frame, parent=P)
    if snow:
        box("snowSky", x0, x1, ym - 0.2, ym + 0.2, z1 + 0.08, z1 + 0.22, snow, bevel=0.05, parent=P)


def sky_glass(P):
    """明かり取りの明るいガラス 2 色（つやを強くすると、日なたの斜面が真っ白に飛ぶ）"""
    return [bmat(f"sky_glass{i}", c, P, rough=0.6, spec=0.12) for i, c in enumerate(((0.33, 0.47, 0.45), (0.42, 0.56, 0.52)))]
