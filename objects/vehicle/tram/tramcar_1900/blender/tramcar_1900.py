"""初期の路面電車（pak256_tram_1900。#1407。1900 年代の 2 軸の単車）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
長さ 8.25m（length 5）、前後同形。二重屋根、両端は腰の板だけでガラスの無い吹きさらしの運転台、側窓 5 枚、棒の形の集電装置（後ろへ倒れる 1 本の棒）。
置き方・拡大・会社の色（窓の下だけ色1、上は淡い灰）・夜の灯りは今の路面電車（tramcar/blender/parts_tram.py）と同じ決まり。
車体は始めから前後を GAP_TRIM_M ずつ短く作る。モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tramcar", "blender"))
import bmesh  # noqa: E402
import bpy  # noqa: E402
import litwin  # noqa: E402
import parts_tram as T  # noqa: E402
import vehicles as V  # noqa: E402
from common import FACE_STEPS, G, box, cyl, keep_color, mat, pivot, player_paint  # noqa: E402
from gap import GAP_TRIM_M  # noqa: E402
from vehicle_parts import bar, extrude_roof, roof_profile, side_y  # noqa: E402

VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）
UNITS = 5
L = UNITS * V.M_PER_UNIT    # 8.25m
C = -L / 2
HW = 1.0                    # 車体の幅の半分（今の路面電車は 1.1）
XF = -(GAP_TRIM_M + 0.04)   # 運転台の前の面
FLOOR = 0.72                # 床の下面（今の路面電車は 0.7）
SALOON = (-1.85, -L + 1.85) # 客室の前後の面
BELT = 1.62                 # 会社の色の面の上 = 窓の下端
WIRE_Z = T.WIRE_Z           # 架線の高さ（36px）

CELL = 256
ORIGIN_Y = 192
EAVE = 2.98                 # 屋根の下の段の軒
UP = (-L + 1.6, -1.6, 0.5)  # 上の段: 後ろ・前・幅の半分
TOP = 3.52


def materials():
    m = T.lit(T.materials("tram"))
    m["roof"] = mat("et_roof", (0.27, 0.268, 0.262), rough=0.75, spec=0.25)          # 布を張った灰の屋根（今の路面電車より暗い）
    m["roof2"] = mat("et_roof2", (0.33, 0.328, 0.32), rough=0.7, spec=0.25)          # 二重屋根の上の段
    m["wood"] = mat("et_wood", (0.21, 0.095, 0.036), rough=0.55, spec=0.4, noise=(5.0, 0.08))   # 運転台の奥の板壁・窓の枠
    m["wood_d"] = mat("et_wood_d", (0.11, 0.05, 0.02), rough=0.6)
    m["deck"] = mat("et_deck", (0.24, 0.17, 0.10), rough=0.8, noise=(6.0, 0.08))     # 運転台の床の板
    m["brass"] = mat("et_brass", (0.52, 0.35, 0.08), rough=0.35, metal=0.75)
    m["post"] = mat("et_post", (0.055, 0.055, 0.06), rough=0.5, metal=0.3)
    m["vent"] = mat("et_vent", (0.40, 0.395, 0.385), rough=0.6, spec=0.3)            # 通風器（屋根より少し明るい灰）
    m["pole"] = mat("et_pole", (0.115, 0.12, 0.13), rough=0.45, metal=0.3)           # 集電装置の棒。今の路面電車より明るい灰（黒い道路の上で棒が消えないように）
    m["iron"] = mat("et_iron", (0.075, 0.075, 0.08), rough=0.6, noise=(5.0, 0.08))
    m["tail_lit"] = keep_color(m["tail_lit"])
    return m


def start(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    P = pivot("tram", (heading[0] * front, heading[1] * front, -V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    P["side_on"] = variant in ("sw", "ne")   # 真横の向きは、前後の灯を光らせない（端に 1px の点で出る。今の車両の検査と同じ決まり）
    return P


def finish(P, m):
    litwin.align(P, edge=False)
    # 腰の板の上の縁は、横の面と同じ段にする（上の段だと、斜めの向きで明るい画素が 1 つおきに並ぶ）
    player_paint(P, {m["pc"]: 0}, steps=dict(FACE_STEPS, top=FACE_STEPS["side"]))
    return P


def both(x):
    """前の端の x を、前と後ろの (印, 外の向き, x) の組にする"""
    return ((("f", 1, x)), ("r", -1, -L - x))


def end_plan(x_in, rx, ry, hw, sgn, n=10, inset=0.0):
    """運転台の外の縁（平面）: 右の x_in から前を回って左の x_in まで。角は rx × ry の四分円。後ろの端は裏返す。inset は内へ寄せる幅"""
    rx, ry, hw, xf = rx - inset, ry - inset, hw - inset, XF - inset
    pts = [(x_in, hw)]
    for cy, a0, a1 in ((hw - ry, 90.0, 0.0), (-hw + ry, 0.0, -90.0)):
        for k in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * k / n)
            pts.append((xf - rx + rx * math.cos(a), cy + ry * math.sin(a)))
    pts.append((x_in, -hw))
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 1e-4]
    return pts if sgn > 0 else [(-L - x, y) for x, y in pts]


def solid(name, verts, faces, m, P, split=35.0):
    """閉じた形を作り、面の向きをそろえてから、角（split 度より急な辺）で頂点を分けてなめらかにする（丸みだけがなめらかになる）。
    面ごとにばらばらの頂点で作ると、面の向きがそろわず、会社の色の段（前 5・後ろ 3）が入れ替わる"""
    me = bpy.data.meshes.new(name)
    me.from_pydata([G(*v) for v in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(split)])
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m)
    o.parent = P
    return o


def shell(name, pts, t, z0, z1, m, P):
    """平面の線 pts に沿って立つ、厚み t の板（腰の板・前のガラス・幕板）"""
    n = len(pts)
    cx = sum(p[0] for p in pts) / n
    verts = []
    for i, (x, y) in enumerate(pts):   # 内側の線は、両隣の向きの法線で t だけ内へ
        (xa, ya), (xb, yb) = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        dx, dy = xb - xa, yb - ya
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d, dx / d
        if nx * (cx - x) + ny * (0 - y) < 0:
            nx, ny = -nx, -ny
        verts += [(x, y, z0), (x, y, z1), (x + nx * t, y + ny * t, z1), (x + nx * t, y + ny * t, z0)]
    faces = [(4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k) for i in range(n - 1) for k in range(4)]
    faces += [(0, 1, 2, 3), tuple(4 * (n - 1) + k for k in range(4))]
    return solid(name, verts, faces, m, P)


def slab(name, pts, z0, z1, m, P):
    """平面 pts（閉じた線）の板"""
    n = len(pts)
    verts = [(x, y, z) for z in (z0, z1) for x, y in pts]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))]
    return solid(name, verts, faces, m, P)


def truck(P, m):
    """2 軸の台車: 大きな車輪 2 つ・外の台枠・軸ばね。両端の下に、暗いすのこの排障器"""
    r, base = 0.42, 1.9
    box("uframe", -L + 1.2, -1.2, -0.82, 0.82, 0.5, FLOOR + 0.04, m["frame"], parent=P)
    for s in (-1, 1):
        ya, yb = side_y(s, 0.84, 0.0, 0.1)
        box(f"side{s}", C - 1.6, C + 1.6, ya, yb, 0.42, 0.62, m["iron"], bevel=0.03, parent=P)
        for k in (-1, 1):
            x = C + k * base / 2
            cyl(f"wh{s}{k}", x, s * 0.78, r, r, 0.12, "y", m["steel"], verts=28, parent=P)
            cyl(f"whd{s}{k}", x, s * 0.84, r, r * 0.68, 0.03, "y", m["frame"], verts=24, parent=P)
            ya, yb = side_y(s, 0.9, 0.0, 0.07)
            box(f"axle{s}{k}", x - 0.15, x + 0.15, ya, yb, 0.27, 0.58, m["iron"], bevel=0.04, parent=P)
            for j in (-1, 1):   # 軸の両脇のばね
                box(f"spr{s}{k}{j}", x + j * 0.42 - 0.11, x + j * 0.42 + 0.11, ya, yb, 0.36, 0.52, m["iron"], bevel=0.03, parent=P)
    for tag, sgn, x in both(XF - 0.2):
        a, b = sorted((x, x - sgn * 0.62))
        box(f"guard{tag}", a, b, -0.72, 0.72, 0.2, 0.34, m["iron"], bevel=0.03, parent=P)
        a, b = sorted((x - sgn * 0.45, x - sgn * 0.6))
        box(f"hang{tag}", a, b, -0.6, 0.6, 0.3, FLOOR, m["frame"], parent=P)


def platform(P, m, rx, ry):
    """両端の運転台: 床・腰の板（会社の色）・乗り口の踏み段・運転の機器・客室の端の板壁"""
    for tag, sgn, x in both(SALOON[0]):
        plan = end_plan(SALOON[0] - 0.05, rx, ry, HW, sgn, inset=0.03)
        slab(f"floor{tag}", plan, FLOOR - 0.06, FLOOR + 0.1, m["frame"], P)
        slab(f"deck{tag}", end_plan(SALOON[0] - 0.05, rx, ry, HW, sgn, inset=0.07), FLOOR + 0.08, FLOOR + 0.12, m["deck"], P)
        shell(f"dash{tag}", end_plan(XF - rx - 0.12, rx, ry, HW, sgn), 0.08, FLOOR - 0.04, BELT, m["pc"], P)
        # 腰の板の内側は木（会社の色のままだと、横から見たとき、開いた口の奥に色の四角が出る）
        shell(f"liner{tag}", end_plan(XF - rx - 0.12, rx, ry, HW, sgn, inset=0.085), 0.03, FLOOR + 0.05, BELT + 0.012, m["wood"], P)
        for s in (-1, 1):   # 踏み段
            a, b = sorted((x + sgn * 0.12, x + sgn * 0.72))
            box(f"step{tag}{s}", a, b, *side_y(s, HW - 0.22, 0.0, 0.2), 0.36, 0.44, m["iron"], parent=P)
            box(f"stepb{tag}{s}", a + 0.02, b - 0.02, *side_y(s, HW - 0.26, 0.0, 0.05), 0.36, FLOOR, m["frame"], parent=P)
        # 運転の機器（黒い筒と真鍮の頭）と、手ブレーキの輪
        xe = XF - 0.42
        xe = xe if sgn > 0 else -L - xe
        cyl(f"ctrl{tag}", xe, 0.36, 1.3, 0.17, 1.0, "z", m["post"], verts=16, parent=P)
        cyl(f"ctrlt{tag}", xe, 0.36, 1.84, 0.18, 0.1, "z", m["brass"], verts=16, parent=P)
        # 客室の端の板壁（木）・引き戸と窓
        a, b = sorted((x, x + sgn * 0.05))
        box(f"bulk{tag}", a, b, -HW + 0.03, HW - 0.03, FLOOR + 0.05, 2.95, m["wood"], parent=P)
        a, b = sorted((x + sgn * 0.01, x + sgn * 0.08))
        for k, (y0, y1, z0, z1) in enumerate(((-0.27, 0.27, 1.5, 2.5), (-0.84, -0.42, BELT, 2.5), (0.42, 0.84, BELT, 2.5))):
            box(f"bw{tag}{k}", a, b, y0, y1, z0, z1, m["glass"], parent=P)
        # 前照灯（真鍮の輪の中の淡い面。前の端だけ夜に光る）
        xa, xb = sorted((x + sgn * (-x + XF - 0.04) if sgn > 0 else -L - XF + 0.04, (XF + 0.07) if sgn > 0 else -L - XF - 0.07))
        cyl(f"hlr{tag}", (xa + xb) / 2, 0.0, 1.3, 0.21, xb - xa, "x", m["brass"], verts=20, parent=P)
        xa, xb = (XF + 0.05, XF + 0.09) if sgn > 0 else (-L - XF - 0.09, -L - XF - 0.05)
        box(f"hl{tag}", xa, xb, -0.14, 0.14, 1.2, 1.41, m["lamp_lit"] if sgn > 0 and not P["side_on"] else m["lamp"], parent=P)
        if sgn < 0:
            for s in (-1, 1):
                yc = s * (HW - ry - 0.02)
                box(f"tl{s}", xa + 0.02, xb + 0.08, yc - 0.12, yc + 0.12, 1.08, 1.32, m["tail"] if P["side_on"] else m["tail_lit"], parent=P)


def saloon(P, m, n, pillar, win_top, eave):
    """客室: 窓の下は会社の色、上は淡い灰。窓は木の枠"""
    x0, x1 = SALOON[1], SALOON[0]
    box("lower", x0, x1, -HW, HW, FLOOR, BELT, m["pc"], parent=P)
    box("upper", x0, x1, -HW + 0.005, HW - 0.005, BELT, eave, m["body"], parent=P)
    a, b = -x1 + 0.2, -x0 - 0.2
    for s in (-1, 1):
        ya, yb = side_y(s, HW, 0.0, 0.03)
        box(f"rail{s}", x0, x1, ya, yb, BELT - 0.06, BELT + 0.05, m["wood"], parent=P)      # 窓の下の木の桟（色の面との境）
        box(f"skirt{s}", x0, x1, ya, yb, FLOOR - 0.03, FLOOR + 0.08, m["frame"], parent=P)
        for k, (u0, u1) in enumerate(T.window_row(a, b, n, pillar)):
            box(f"wf{s}{k}", u0 - 0.03, u1 + 0.03, *side_y(s, HW, -0.05, 0.02), BELT + 0.02, win_top + 0.06, m["wood_d"], bevel=0.03, parent=P)
            ya, yb = side_y(s, HW, -0.03, 0.03)
            box(f"wg{s}{k}", u0 + 0.03, u1 - 0.03, ya, yb, BELT + 0.1, win_top - T.WIN_EDGE, m["window"], parent=P)
            box(f"we{s}{k}", u0 + 0.03, u1 - 0.03, ya, yb, win_top - T.WIN_EDGE, win_top, m["glass"], parent=P)


def pole(P, m, roof_z, end_x=-6.9):
    """棒の形の集電装置: 屋根の真ん中の台から後ろへ倒れて架線に届く 1 本の棒（約 2px）と、先の小さな車。影と照り返しは出さない"""
    z0, half = roof_z + 0.3, 0.1
    x0 = C + 0.25
    objs = [
        box("pbase", C - 0.45, C + 0.75, -0.3, 0.3, roof_z - 0.05, roof_z + 0.07, m["iron"], bevel=0.02, parent=P),
        cyl("pstand", x0, 0.0, roof_z + 0.18, 0.17, 0.3, "z", m["pole"], verts=16, parent=P),
        bar("pspring", (x0 + 0.62, z0 - 0.08), (x0, z0), -0.13, 0.13, m["pole"], P, t=0.2),
        bar("ppole", (x0, z0), (end_x, WIRE_Z - 0.12), -half, half, m["pole"], P, t=0.17),
        box("pwheel", end_x - 0.2, end_x + 0.16, -0.13, 0.13, WIRE_Z - 0.2, WIRE_Z + 0.03, m["pole"], bevel=0.03, parent=P),
    ]
    for o in objs[1:]:
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


def sign(P, m, x, z0, z1, hw):
    """屋根の端の行き先の板（光らない淡い面）"""
    for tag, sgn, xe in both(x):
        a, b = sorted((xe - sgn * 0.06, xe + sgn * 0.02))
        box(f"sgf{tag}", a, b, -hw, hw, z0, z1, m["dark"], parent=P)
        a, b = sorted((xe, xe + sgn * 0.035))
        box(f"sg{tag}", a, b, -hw + 0.06, hw - 0.06, z0 + 0.05, z1 - 0.05, m["sign"], parent=P)


def build(variant):
    P = start(variant)
    m = materials()
    truck(P, m)
    platform(P, m, 0.35, 0.35)
    saloon(P, m, 5, 0.27, 2.62, EAVE)
    # 下の段: 運転台の上まで延びる浅い屋根。運転台の所は下が開いているので、暗い軒の板を付ける
    for tag, sgn, _x in both(0.0):
        slab(f"canopy{tag}", end_plan(SALOON[0] - 0.05, 0.3, 0.3, HW + 0.03, sgn), EAVE - 0.1, EAVE + 0.02, m["wood_d"], P)
    extrude_roof("roof", roof_profile(HW + 0.06, EAVE, 0.24, 2.4), -L - XF - 0.03, XF + 0.03, m["roof"], P)
    x0, x1, hw = UP
    box("clere", x0, x1, -hw, hw, 3.1, TOP - 0.1, m["body"], parent=P)
    for s in (-1, 1):   # 上の段の小窓
        for k in range(6):
            xc = C + (k - 2.5) * 0.8
            box(f"cw{s}{k}", xc - 0.27, xc + 0.27, *side_y(s, hw, -0.02, 0.02), 3.22, TOP - 0.13, m["glass"], parent=P)
    extrude_roof("roof2", roof_profile(hw + 0.1, TOP - 0.1, 0.12, 2.4), x0 - 0.08, x1 + 0.08, m["roof2"], P)
    for tag, sgn, x in both(XF - 0.14):   # 前の角の柱と、乗り口の握り棒
        for s in (-1, 1):
            box(f"post{tag}{s}", x - 0.11, x + 0.11, *side_y(s, HW - 0.22, 0.0, 0.16), 1.5, EAVE, m["post"], parent=P)
    sign(P, m, XF + 0.04, 2.94, 3.2, 0.5)
    pole(P, m, TOP)
    return finish(P, m)
