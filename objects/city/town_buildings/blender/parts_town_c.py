"""役場（#691 の 3 回目）の Blender モデルが使う部品: 四角錐の屋根の段（夏と雪）・妻が前を向く小さな切妻（ペディメント）・
傾いた板（棟が y の向き）・柱・時計の文字盤と針・窓の上の庇（石の水切り）。MIT License。

tools/blender/run.py がモデル（townhall.py）を読むときに、同じフォルダのこのファイルを import する（bpy が要る）。
座標は tools/blender/common.py と同じ「ゲームの座標」（x = 東、y = 南、z = 上。m）。材質は手続きだけ。
下の形は parts.py（直さない）。同じ面で部品を重ねない（前面を 0.01〜0.03m ずつずらす。docs/art-style.md の 1.3）。
"""
import math

import bpy

from common import G, box, cyl
from parts import _make_consistent, mesh_obj, wbox


# ---------- 四角錐の屋根 ----------
def square_stack(name, P, cx, cy, rings, mats, bands):
    """正方形の輪 rings（(半幅, 高さ) の並び。下から上へ）を順につないだ閉じた形（塔の屋根）。
    bands[i] は輪 i と輪 i+1 の間の帯の材質の番号（mats の添字）。最後の輪の半幅が 0 なら頂点で閉じ、そうでなければ平らな面で閉じる。
    底は最初の輪の平らな面で閉じる。"""
    verts, faces, fmat = [], [], []
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    idx = []
    for h, z in rings:
        if h <= 1e-6:
            idx.append([len(verts)] * 4)
            verts.append(G(cx, cy, z))
        else:
            row = []
            for sx, sy in corners:
                row.append(len(verts))
                verts.append(G(cx + sx * h, cy + sy * h, z))
            idx.append(row)
    faces.append(tuple(reversed(idx[0])))
    fmat.append(bands[0])
    for i in range(len(rings) - 1):
        a, b = idx[i], idx[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            quad = (a[k], a[k2], b[k2], b[k])
            uniq = tuple(dict.fromkeys(quad))
            if len(uniq) >= 3:
                faces.append(uniq)
                fmat.append(bands[i])
    if rings[-1][0] > 1e-6:
        faces.append(tuple(idx[-1]))
        fmat.append(bands[-1])
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    me.validate()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for m in mats:
        me.materials.append(m)
    for poly, mi in zip(me.polygons, fmat):
        poly.material_index = mi
    o.parent = P
    _make_consistent(o)
    return o


def _pyr(h_eave, z_eave, rise, s, n):
    """四角錐の斜面に沿った s（軒から）と、斜面の外への n を、(半幅, 高さ) にする"""
    ln = math.hypot(h_eave, rise)
    nh, nz = rise / ln, h_eave / ln
    return h_eave * (1 - s / ln) + n * nh, z_eave + rise * s / ln + n * nz


def hip_courses(name, P, cx, cy, h_eave, z_eave, rise, pitch, lip, strip, m, m_butt):
    """四角錐の屋根（塔の屋根）を、瓦の段（course4 と同じ考え）を形で作る。軒の半幅 h_eave・高さ z_eave から rise 上の頂点まで。
    段ごとに下端が lip m 浮き、段の下端の面と上面の下端 strip m を m_butt（段の影の線）にする。端の短い段は作らない。"""
    ln = math.hypot(h_eave, rise)
    n = max(1, int(ln / pitch))
    rings, bands = [], []
    for i in range(n):
        s0, s1 = i * pitch, (ln if i == n - 1 else (i + 1) * pitch)
        sm = s0 + min(strip, (s1 - s0) * 0.5)
        nm = lip * (1 - (sm - s0) / (s1 - s0))
        rings += [_pyr(h_eave, z_eave, rise, s0, 0.0), _pyr(h_eave, z_eave, rise, s0, lip), _pyr(h_eave, z_eave, rise, sm, nm)]
        bands += [1, 1, 0]
    rings.append((0.0, z_eave + rise))
    return square_stack(name, P, cx, cy, rings, (m, m_butt), bands)


def hip_snow(name, P, cx, cy, h_eave, z_eave, rise, pitch, n_base, depth, lip, over, m):
    """四角錐の屋根の雪。瓦の段と同じ pitch で、段ごとに下端が lip 高い塊を重ねる（雪の上にも段の線が浅く残る）。
    塊の上面は斜面の中心線から n_base + depth（段の下端は + lip）。軒の側は over m だけ斜面の先へ出す。頂点の手前は平らな面で閉じる。"""
    ln = math.hypot(h_eave, rise)
    n = max(1, int(ln / pitch))
    top = n_base + depth
    rings = [_pyr(h_eave, z_eave, rise, -over, n_base)]
    bands = [0]
    for i in range(n):
        s0, s1 = (-over if i == 0 else i * pitch), (ln - 0.05 if i == n - 1 else (i + 1) * pitch)
        rings += [_pyr(h_eave, z_eave, rise, s0, top + lip), _pyr(h_eave, z_eave, rise, s1, top)]
        bands += [0, 0]
    return square_stack(name, P, cx, cy, rings, (m,), bands)


# ---------- 妻が前を向く切妻（ペディメント） ----------
def gable_y(name, P, x0, x1, y0, y1, z0, zr, m):
    """棟が y の向きの三角柱（ペディメント）。x0〜x1 の底 z0 から、中央の棟 zr。y0〜y1 に押し出す（+y の端が前の三角）"""
    xm = (x0 + x1) / 2
    v = []
    for y in (y0, y1):
        v += [G(x0, y, z0), G(x1, y, z0), G(xm, y, zr)]
    f = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    o = mesh_obj(name, v, f, m, P)
    _make_consistent(o)
    return o


def slab_y(name, P, xa, za, xb, zb, y0, y1, thick, m):
    """棟が y の向きの傾いた板。(xa, za) = 軒、(xb, zb) = 棟の、x-z の線の上に厚さ thick（下の面がその線）。y0〜y1"""
    dx, dz = xb - xa, zb - za
    ln = math.hypot(dx, dz)
    nx, nz = -dz / ln, dx / ln
    if nz < 0:
        nx, nz = -nx, -nz
    v = []
    for y in (y0, y1):
        for (x, z) in ((xa, za), (xb, zb), (xb + nx * thick, zb + nz * thick), (xa + nx * thick, za + nz * thick)):
            v.append(G(x, y, z))
    f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    o = mesh_obj(name, v, f, m, P)
    _make_consistent(o)
    return o


# ---------- 柱 ----------
def column(P, x, y, z0, z1, r, m_shaft, m_cap):
    """丸い柱（径 2r。256 で 2.5px 以上）。下に柱礎（2.6r 角・0.2m）、上に柱頭（2.6r 角・0.22m）。胴の側面だけ滑らか"""
    b = r * 1.3
    box("colbase", x - b, x + b, y - b, y + b, z0, z0 + 0.2, m_cap, parent=P)
    box("colcap", x - b, x + b, y - b, y + b, z1 - 0.22, z1, m_cap, parent=P)
    o = cyl("col", x, y, (z0 + z1) / 2, r, z1 - z0 - 0.4, "z", m_shaft, verts=16, parent=P)
    for poly in o.data.polygons:
        poly.use_smooth = abs(poly.normal.z) < 0.5
    return o


# ---------- 時計 ----------
def _bar(name, P, side, p, d0, d1, a0, z0, a1, z1, w, m):
    """面 side（位置 p）の上の、(a0, z0) → (a1, z1) の太さ w の棒（針）。壁から外へ d0〜d1"""
    da, dz = a1 - a0, z1 - z0
    ln = math.hypot(da, dz)
    pa, pz = -dz / ln * w / 2, da / ln * w / 2
    sgn = 1 if side in ("+y", "+x") else -1
    v = []
    for d in (d0, d1):
        for (a, z) in ((a0 + pa, z0 + pz), (a1 + pa, z1 + pz), (a1 - pa, z1 - pz), (a0 - pa, z0 - pz)):
            if side in ("+y", "-y"):
                v.append(G(a, p + sgn * d, z))
            else:
                v.append(G(p + sgn * d, a, z))
    f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    o = mesh_obj(name, v, f, m, P)
    _make_consistent(o)
    return o


def clock(P, side, p, a, z, r, m_ring, m_dial, m_hand, hands=((300, 0.55), (0, 0.8)), hand_w=0.2, ring=0.12):
    """壁の面 side（位置 p）の時計: 暗い縁（r + ring）・淡い文字盤（r）・針（角度は 12 時から時計回りの度、長さは r の割合）。
    文字盤の前面は縁の 0.02m 前、針はさらに 0.02m 前。字と目盛りは描かない（1px 未満）。"""
    axis = "y" if side in ("+y", "-y") else "x"
    sgn = 1 if side in ("+y", "+x") else -1

    def at(d):
        return (a, p + sgn * d, z) if axis == "y" else (p + sgn * d, a, z)
    objs = [cyl("clockring", *at(0.02), r + ring, 0.08, axis, m_ring, verts=32, parent=P),
            cyl("clockdial", *at(0.04), r, 0.08, axis, m_dial, verts=32, parent=P)]
    for o in objs:
        for poly in o.data.polygons:
            poly.use_smooth = False
    # 面に沿った a は、+y の面では画面の右（+x）、+x の面では画面の左下（+y）。時計回りが見た目で右回りになるよう符号を合わせる
    ka = 1 if side in ("+y", "-x") else -1
    for deg, k in hands:
        t = math.radians(deg)
        a1, z1 = a + ka * math.sin(t) * r * k, z + math.cos(t) * r * k
        objs.append(_bar("clockhand", P, side, p, 0.07, 0.10, a, z, a1, z1, hand_w, m_hand))
    return objs


# ---------- 窓の飾り ----------
def window_hood(P, side, p, a, z_top, w, m, h=0.25, out=0.14):
    """窓の上の石の水切り（庇の小さな帯）。窓の枠の上 z_top から h、幅 w + 0.36、壁から out 出す"""
    wbox(P, side, p, a - w / 2 - 0.18, a + w / 2 + 0.18, -0.02, out, z_top + 0.04, z_top + 0.04 + h, m, name="hood")
