"""丸い車体の車両の共通部品（#1088。今は貨物トラックの 2 代目が使う）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る。Pillow は使わない）。
モデルの座標（親のローカル。m、拡大の前）: x = 前（前の端が 0、後ろへ負）、y = 右、z = 上。
車体は `stack`（高さごとの平面の輪郭を積む）で作る。丸い角・傾いた窓・丸い屋根を 1 つのなめらかな面で描き、
会社の色の段は common.player_zone で画素ごとに決める（前 5・側 4・後ろ 3・上 6 が曲面でつながる）。
案（#1074）の共有の部品から、道路の車両に要る物を分けた。
"""
import math

import bmesh
import bpy

from common import G, PLAYER_UNDER, box, cyl, light_mat, mat, player_zone
from vehicle_parts import hull, side_y


def company(name, shift=0, k=1.0):
    """会社の色1 の面の材質（側面が段 4 + shift）。下に描く色は灰（縮めた縁に混ざる色）"""
    return player_zone(mat(name, PLAYER_UNDER, rough=0.45, spec=0.5), step=4 + shift, k=k)


def _corner(cx, cy, rx, ry, a0, n):
    return [(cx + rx * math.cos(math.radians(a0 + 90.0 * i / n)), cy + ry * math.sin(math.radians(a0 + 90.0 * i / n))) for i in range(n + 1)]


def plan(xf, xr, hw, r=(0.2, 0.2), rr=None, n=6):
    """角を丸めた平面の輪郭（前 xf・後ろ xr・半幅 hw）。r = 前の角の (x, y) の半径、rr = 後ろの角（省くと同じ）。
    前の真ん中から右へ回る。前の面と後ろの面は真ん中で 2 つに割る（どの高さでも点の数が同じ）"""
    rr = rr or r
    ry, rry = min(r[1], hw - 1e-3), min(rr[1], hw - 1e-3)
    return ([(xf, 0.0)] + _corner(xf - r[0], hw - ry, r[0], ry, 0, n) + _corner(xr + rr[0], hw - rry, rr[0], rry, 90, n) + [(xr, 0.0)]
            + _corner(xr + rr[0], -hw + rry, rr[0], rry, 180, n) + _corner(xf - r[0], -hw + ry, r[0], ry, 270, n))


def stack(name, rings, pick, m, P, flip=0.0, cap=None):
    """高さごとの輪郭を積んだ車体。rings = [(z, [(x, y), ...]), ...]（下から上。点の数は同じ）。
    pick(x, y, z, k) は面の真ん中の座標と段の番号から材質の名前（m の鍵）を返す。上の面は cap（省くと一番上の段の材質）。
    flip に車体の長さを渡すと前後を裏返す（後ろの先頭車）。側面はなめらか、上と下の面は頂点を分けて平ら。"""
    fx = (lambda x: -flip - x) if flip else (lambda x: x)
    n = len(rings[0][1])
    verts, faces, keys, smooth = [], [], [], []
    for z, pts in rings:
        assert len(pts) == n
        verts += [G(fx(x), y, z) for x, y in pts]
    for k in range(len(rings) - 1):
        (z0, a), (z1, b) = rings[k], rings[k + 1]
        for i in range(n):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
            q = (a[i], a[j], b[j], b[i])
            keys.append(pick(sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4, (z0 + z1) / 2, k))
            smooth.append(True)
    for (z, pts), key in ((rings[-1], cap or keys[-1]), (rings[0], "frame")):
        o = len(verts)
        verts += [G(fx(x), y, z) for x, y in pts]
        faces.append(tuple(range(o, o + n)))
        keys.append(key)
        smooth.append(False)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    slots = sorted(set(keys))
    for key in slots:
        me.materials.append(m[key])
    for p, key, s in zip(me.polygons, keys, smooth):
        p.material_index, p.use_smooth = slots.index(key), s
    bm = bmesh.new()
    bm.from_mesh(me)
    # 折れ目（25 度より大きい角）はなめらかにしない: 側面と前の面の境・腰の段が、ぼけた陰にならない
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(25):
            e.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = P
    return o


def dome(z0, z1, inset, k=5):
    """肩から屋根の頂へ丸める段 [(z, 内へ寄せる量), ...]（四分円）"""
    return [(z0 + (z1 - z0) * math.sin(math.pi / 2 * i / k), inset * (1 - math.cos(math.pi / 2 * i / k))) for i in range(k + 1)]


def basics(prefix):
    """どの車両にも使う材質。窓・タイヤ・灯りなど"""
    m = {
        "glass": mat(prefix + "_glass", (0.022, 0.034, 0.047), rough=0.12, spec=0.25),
        "fglass": mat(prefix + "_fglass", (0.045, 0.07, 0.095), rough=0.1, spec=0.45),   # 前の窓（空を映す。暗い枠の中で窓と読める）
        "dark": mat(prefix + "_dark", (0.02, 0.02, 0.022), rough=0.7),
        "frame": mat(prefix + "_frame", (0.04, 0.04, 0.043), rough=0.65),
        "under": mat(prefix + "_under", (0.075, 0.076, 0.08), rough=0.65, noise=(4.0, 0.06)),
        "rubber": mat(prefix + "_rubber", (0.014, 0.014, 0.015), rough=0.9),
        "hub": mat(prefix + "_hub", (0.36, 0.37, 0.38), rough=0.45, metal=0.6),
    }
    lamp = mat(prefix + "_lamp", (0.82, 0.79, 0.68), rough=0.25, spec=0.6)
    tail = mat(prefix + "_tail", (0.42, 0.04, 0.03), rough=0.3)
    m.update(window=light_mat(m["glass"], "window"), lamp=light_mat(lamp, "lamp"), tail=light_mat(tail, "tail"))
    return m


def side_box(P, name, s, hw, x0, x1, z0, z1, m, out=0.02, bevel=0.0, depth=0.04):
    """側面 s（+1 右・-1 左）に貼る板。x0・x1 の順は問わない。out = 面から外へ出る量"""
    y0, y1 = side_y(s, hw, -depth, out)
    return box(name, min(x0, x1), max(x0, x1), y0, y1, z0, z1, m, bevel=bevel, parent=P)


def end_box(P, name, x, sgn, y0, y1, z0, z1, m, out=0.02, bevel=0.0, depth=0.05):
    """前（sgn = +1）か後ろ（-1）の面 x に貼る板"""
    xa, xb = (x - depth, x + out) if sgn > 0 else (x - out, x + depth)
    return box(name, xa, xb, y0, y1, z0, z1, m, bevel=bevel, parent=P)


def face_panel(P, name, face, y0, y1, z0, z1, m, out=0.015, depth=0.05, flip=0.0, trim=(0.0, 0.0)):
    """傾いた前の面に貼る板。face(y, z) は面の x。trim は上の辺の左右を内へ寄せる量（台形の窓）。flip は stack と同じ"""
    fx = (lambda x: -flip - x) if flip else (lambda x: x)
    pts = [(fx(face(y, z) + o), y, z) for z, t in ((z0, 0.0), (z1, 1.0)) for y in (y0 + trim[0] * t, y1 - trim[1] * t) for o in (-depth, out)]
    return hull(name, pts, m, P)


def road_wheel(P, m, tag, x, s, hw, r, width=0.3, dual=False, hub=0.58):
    """道路の車輪。タイヤの外の面は hw、ホイールは少し外へ出す（埋まると黒い塊に見える）"""
    w = width * (1.8 if dual else 1.0)
    cyl(f"tire{tag}", x, s * (hw - w / 2), r, r, w, "y", m["rubber"], verts=32, parent=P)
    cyl(f"hub{tag}", x, s * (hw - 0.01), r, r * hub, 0.05, "y", m["hub"], verts=20, parent=P)
    cyl(f"cap{tag}", x, s * (hw + 0.012), r, r * 0.22, 0.03, "y", m["dark"], verts=12, parent=P)
