"""#1074 の車両の案（トラック 2 代目・高速の電車・低床の路面電車・連節バス）が共有する部品。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る。Pillow は使わない）。
モデルの座標（親のローカル。m、拡大の前）: x = 前（前の端が 0、後ろへ負）、y = 右、z = 上。
車体は `stack`（高さごとの平面の輪郭を積む）で作る。丸い鼻・傾いた窓・丸い屋根を 1 つのなめらかな面で描き、
会社の色の段は common.player_zone で画素ごとに決める（前 5・側 4・後ろ 3・上 6 が曲面でつながる）。
"""
import math

import bmesh
import bpy

import vehicles as V
from common import G, PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_zone
from vehicle_parts import bar, hull, side_y


def company(name, shift=0, k=1.0):
    """会社の色1 の面の材質（側面が段 4 + shift）。下に描く色は灰（縮めた縁に混ざる色）"""
    return player_zone(mat(name, PLAYER_UNDER, rough=0.45, spec=0.5), step=4 + shift, k=k)


def rail_parent(variant):
    """線路の車両の親（線路の中心・前の端が基準点・幅 1.40 倍・高さ 1.20 倍）"""
    h = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    P = pivot("car", (h[0] * front, h[1] * front, -V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z), h)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    return P


def _corner(cx, cy, rx, ry, a0, n):
    return [(cx + rx * math.cos(math.radians(a0 + 90.0 * i / n)), cy + ry * math.sin(math.radians(a0 + 90.0 * i / n))) for i in range(n + 1)]


def plan(xf, xr, hw, r=(0.2, 0.2), rr=None, n=6):
    """角を丸めた平面の輪郭（前 xf・後ろ xr・半幅 hw）。r = 前の角の (x, y) の半径、rr = 後ろの角（省くと同じ）。
    前の真ん中から右へ回る。前の面と後ろの面は真ん中で 2 つに割る（どの高さでも点の数が同じ）"""
    rr = rr or r
    ry, rry = min(r[1], hw - 1e-3), min(rr[1], hw - 1e-3)
    return ([(xf, 0.0)] + _corner(xf - r[0], hw - ry, r[0], ry, 0, n) + _corner(xr + rr[0], hw - rry, rr[0], rry, 90, n) + [(xr, 0.0)]
            + _corner(xr + rr[0], -hw + rry, rr[0], rry, 180, n) + _corner(xf - r[0], -hw + ry, r[0], ry, 270, n))


def nose(xf, xs, xr, hw, e=2.4, n=22):
    """長い鼻の平面の輪郭: 先 (xf, 0) から超楕円（指数 e）で (xs, ±hw) まで広がり、後ろ xr は角のある端"""
    side = []
    for i in range(n + 1):
        a = math.pi / 2 * i / n
        side.append((xs + (xf - xs) * math.cos(a) ** (2 / e), hw * math.sin(a) ** (2 / e)))
    back = [(xr, hw), (xr, 0.0), (xr, -hw)]
    return side + back + [(x, -y) for x, y in side[:0:-1]]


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
    """どの車両にも使う材質。淡い灰（light・roof・gear）は、空の青い光で紫がかる分だけ青を引いてある（8 段に落とした色で 3 色がそろう）"""
    m = {
        "glass": mat(prefix + "_glass", (0.022, 0.034, 0.047), rough=0.12, spec=0.25),
        "fglass": mat(prefix + "_fglass", (0.045, 0.07, 0.095), rough=0.1, spec=0.45),   # 前の窓（空を映す。暗い枠の中で窓と読める）
        "dark": mat(prefix + "_dark", (0.02, 0.02, 0.022), rough=0.7),
        "frame": mat(prefix + "_frame", (0.04, 0.04, 0.043), rough=0.65),
        "under": mat(prefix + "_under", (0.075, 0.076, 0.08), rough=0.65, noise=(4.0, 0.06)),
        "rubber": mat(prefix + "_rubber", (0.014, 0.014, 0.015), rough=0.9),
        "hub": mat(prefix + "_hub", (0.36, 0.37, 0.38), rough=0.45, metal=0.6),
        "steel": mat(prefix + "_steel", (0.42, 0.43, 0.45), rough=0.45, metal=0.8),
        "light": mat(prefix + "_light", (0.575, 0.57, 0.53), rough=0.45, spec=0.5),        # 窓の上の車体・帯（淡い灰）
        "roof": mat(prefix + "_roof", (0.475, 0.47, 0.435), rough=0.6, spec=0.3, noise=(2.0, 0.03)),
        "gear": mat(prefix + "_gear", (0.31, 0.306, 0.285), rough=0.6, noise=(3.0, 0.03)),  # 屋根の機器の箱
        "fan": mat(prefix + "_fan", (0.055, 0.056, 0.06), rough=0.6),
        "amber": mat(prefix + "_amber", (0.62, 0.36, 0.06), rough=0.4),
        "bellow_a": mat(prefix + "_bellow_a", (0.022, 0.022, 0.023), rough=0.85),
        "bellow_b": mat(prefix + "_bellow_b", (0.105, 0.105, 0.106), rough=0.8),
        "panto": mat(prefix + "_panto", (0.035, 0.037, 0.043), rough=0.5, metal=0.4),
        "insul": mat(prefix + "_insul", (0.42, 0.40, 0.36), rough=0.4),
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


def window(P, m, tag, s, hw, x0, x1, z0, z1, edge=0.13, lit=True, out=0.02):
    """側窓 1 枚。光る面は上の端の edge を元のガラスで残す（昼に灰色一色で平らに見えない。#963）"""
    if lit:
        side_box(P, f"wg{tag}", s, hw, x0, x1, z0, z1 - edge, m["window"], out, depth=0.028)
        z0 = z1 - edge
    side_box(P, f"we{tag}", s, hw, x0, x1, z0, z1, m["glass"], out, depth=0.028)


def bellows(P, m, tag, x0, x1, hw, z0, z1, pitch=0.26):
    """連接の幌: 暗い蛇腹。山（少し明るい）と谷を pitch ごとに交互に置く。x0 > x1（前・後ろ）"""
    n = max(1, round((x0 - x1) / pitch))
    w = (x0 - x1) / n
    for k in range(n):
        d = 0.0 if k % 2 == 0 else 0.07
        a = x0 - k * w
        r = 0.18
        ring = [(z0, plan(a, a - w, hw - d, (0.01, 0.01), n=1)), (z1 - r, plan(a, a - w, hw - d, (0.01, 0.01), n=1)),
                (z1 - 0.05 - d, plan(a, a - w, hw - d - 0.07, (0.01, 0.01), n=1)), (z1 - d, plan(a, a - w, hw - d - r, (0.01, 0.01), n=1))]
        stack(f"bel{tag}{k}", ring, lambda *_: "bellow_b" if k % 2 == 0 else "bellow_a", m, P)


def road_wheel(P, m, tag, x, s, hw, r, width=0.3, dual=False, hub=0.58):
    """道路の車輪。タイヤの外の面は hw、ホイールは少し外へ出す（埋まると黒い塊に見える）"""
    w = width * (1.8 if dual else 1.0)
    cyl(f"tire{tag}", x, s * (hw - w / 2), r, r, w, "y", m["rubber"], verts=32, parent=P)
    cyl(f"hub{tag}", x, s * (hw - 0.01), r, r * hub, 0.05, "y", m["hub"], verts=20, parent=P)
    cyl(f"cap{tag}", x, s * (hw + 0.012), r, r * 0.22, 0.03, "y", m["dark"], verts=12, parent=P)


def rail_bogie(P, m, tag, c, base, r, hw, skirt=None):
    """2 軸台車（中心 c・軸距 base・車輪の半径 r・外の面の半幅 hw）"""
    for s in (-1, 1):
        for k in (-1, 1):
            cyl(f"wh{tag}{s}{k}", c + k * base / 2, s * (hw - 0.14), r, r, 0.12, "y", m["steel"], verts=24, parent=P)
            side_box(P, f"ab{tag}{s}{k}", s, hw - 0.05, c + k * base / 2 - 0.2, c + k * base / 2 + 0.2, r * 0.7, r * 1.45, m["under"], 0.05)
        side_box(P, f"bf{tag}{s}", s, hw - 0.05, c - base / 2 - 0.35, c + base / 2 + 0.35, r * 1.15, r * 1.75, m["under"], 0.03, bevel=0.04, depth=0.1)
        side_box(P, f"sp{tag}{s}", s, hw - 0.05, c - 0.32, c + 0.32, r * 0.95, r * 1.7, m["frame"], 0.06, bevel=0.03)


def quiet(objs):
    """屋根に影も照り返しも落とさない（細い腕の影が屋根のしみに見える）"""
    for o in objs:
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


def single_arm(P, m, c, roof_z, wire_z, shoe_half, reach=1.5, sgn=1, arm=(0.09, 0.17)):
    """シングルアームのパンタグラフ: 台・碍子・下の腕・上の腕・舟。c = 舟の真下の x、膝は sgn の側へ reach だけ出る"""
    base, knee = c - sgn * 0.35, (c + sgn * reach, roof_z + 0.2 + (wire_z - roof_z) * 0.45)
    objs = [box("pbase", c - 0.75, c + 0.75, -0.42, 0.42, roof_z + 0.09, roof_z + 0.19, m["panto"], bevel=0.02, parent=P)]
    for sx in (-0.6, 0.6):
        for sy in (-0.34, 0.34):
            objs.append(cyl(f"pins{sx}{sy}", c + sx, sy, roof_z + 0.05, 0.09, 0.16, "z", m["insul"], verts=10, parent=P))
    objs += [bar("parm1", (base, roof_z + 0.24), knee, -arm[0], arm[0], m["panto"], P, t=arm[1]),
             bar("parm2", (knee[0] - sgn * 0.02, knee[1]), (c, wire_z - 0.16), -arm[0] + 0.012, arm[0] - 0.012, m["panto"], P, t=arm[1]),
             box("pshoe", c - 0.14, c + 0.14, -shoe_half, shoe_half, wire_z - 0.12, wire_z + 0.02, m["panto"], parent=P)]
    quiet(objs)
    return objs
