"""工場・集合住宅（#691 の 2 回目）の Blender モデルが共有する部品: のこぎり屋根の妻の三角・先細りの円柱・斜面の一部に張る波板（雪の上の浅い波）・屋根の換気筒・
ガラスの両開きの戸。MIT License。

tools/blender/run.py がモデル（factory.py・apartment.py）を読むときに、同じフォルダのこのファイルを import する（bpy が要る）。
座標は tools/blender/common.py と同じ「ゲームの座標」（x = 東、y = 南、z = 上。m）。材質は手続きだけ。
下の形は parts.py・parts_industrial.py（直さない）。
"""
import bpy

from common import G, cyl
from parts import _make_consistent, mesh_obj, slope, wbox
from parts_industrial import corrugated


def tri_wall(name, P, xa, xb, za, zb, y0, y1, m):
    """直角三角形の壁（のこぎり屋根の妻）。x-z の面で (xa, za)・(xb, za)・(xb, zb) の三角を、y0〜y1 に押し出す"""
    v = []
    for y in (y0, y1):
        v += [G(xa, y, za), G(xb, y, za), G(xb, y, zb)]
    f = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    o = mesh_obj(name, v, f, m, P)
    _make_consistent(o)
    return o


def cone(name, P, x, y, z0, z1, r0, r1, m, verts=32):
    """先細りの円柱（煙突の胴）。下 z0 で半径 r0、上 z1 で r1。側面だけ滑らか（上下の面は平ら）"""
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r0, radius2=r1, depth=z1 - z0)
    o = bpy.context.active_object
    o.name = name
    o.location = G(x, y, (z0 + z1) / 2)
    o.data.materials.append(m)
    for poly in o.data.polygons:
        poly.use_smooth = abs(poly.normal.z) < 0.5
    o.parent = P
    return o


def sheet_span(name, P, a0, a1, bE, zE, bR, zR, n_base, period, amp, m, s0, s1):
    """棟が y の向きの斜面（軒 (bE, zE) → 棟 (bR, zR)、b は x）の、斜面に沿って s0〜s1 m の所だけに張る波板
    （parts_industrial.roof_sheet の範囲を切れる版。のこぎり屋根の雪の上の浅い波）。波は y に沿って並び、筋は斜面に沿う"""
    ln, ub, uz, nb, nz = slope(bE, zE, bR, zR)
    o = (bE + ub * s0, a0, zE + uz * s0)
    return corrugated(name, P, o, (0, 1, 0), (ub, 0, uz), (nb, 0, nz), a1 - a0, s1 - s0, period, amp, m, base=n_base)


def ventilator(P, x, y, z, m_body, m_cap, m_dark, r=0.38, h=0.8):
    """屋根の換気筒（丸い胴と、上の笠）。z は胴の下端（斜面の少し下から立てる）。径 0.76m・笠 1.0m（256 で 5px）"""
    objs = [cyl("vent", x, y, z + h / 2, r, h, "z", m_body, verts=16, parent=P),
            cyl("ventcap", x, y, z + h + 0.12, r + 0.13, 0.16, "z", m_cap, verts=16, parent=P),
            cyl("ventgap", x, y, z + h + 0.02, r - 0.06, 0.04, "z", m_dark, verts=16, parent=P)]
    for o in objs:
        for poly in o.data.polygons:
            poly.use_smooth = abs(poly.normal.z) < 0.5
    return objs


def glass_doors(P, side, p, a, w, h, frame, glass, mid):
    """ガラスの両開きの戸（集合住宅の玄関）。枠 0.12m・中央の縦框 0.1m・ガラスの前面は壁の外 0.01m"""
    wbox(P, side, p, a - w / 2 - 0.12, a + w / 2 + 0.12, -0.04, 0.06, 0.0, h + 0.12, frame, name="edframe")
    wbox(P, side, p, a - w / 2, a + w / 2, -0.06, 0.08, 0.1, h, glass, name="edglass")
    wbox(P, side, p, a - 0.06, a + 0.06, -0.06, 0.1, 0.1, h, mid, name="edmid")
    wbox(P, side, p, a - w / 2, a + w / 2, -0.06, 0.1, 0.0, 0.1, mid, name="edsill")
