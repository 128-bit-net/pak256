"""街の車 3 種の案 A・B の Blender モデル（#929）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<車>_<案>_<向き>"（例: sedan_a_s）。
- 大きさは今の絵（objects/citycar/citycars/draw_citycars.py の target_px）と同じ。座標は描いた後の m（親の拡大は 1）。
  x = 前（前の端が 0、後ろへ負）、y = 右、z = 上。1px は横へ約 0.146m、高さで約 0.168m。
- 1930 年ごろの形: 細い長い鼻と縦の格子、丸い前照灯、前から後ろへ続く泥よけと踏み板、四角い客室、外に出た予備の車輪。
  案 A と B は同じ部品で、色の組（COLORS）と、小型の屋根（A = 幌、B = 鉄の屋根）だけが違う。
- 小さく描くため、泥よけの厚み・灯り・飾りの線は実物より太い（2px 以上の面にする）。
- セルは描く時間を減らすため 160px（原点 (80, 112)）。render_ideas.py が 256px のセルへ戻す。
"""
import math

import bpy

import vehicles as V
from common import G, box, cyl, mat
from road_vehicle_parts import lin, place
from vehicle_parts import mesh, roof_profile, side_y

CELL = 160
ORIGIN_Y = 112
CARS = ("small", "sedan", "large")
VARIANTS = tuple(f"{c}_{i}_{d}" for c in CARS for i in "ab" for d in V.DIRECTIONS)

M_PX = V.M_PER_UNIT / V.PX_PER_UNIT_SIDE   # 横向きの 1px の m

# px: 長さ・幅・高さ。cabin: 客室の前と後ろの x（m）。r: 車輪の半径。belt: 窓の下の高さ。spare: 予備の車輪の所
SPECS = {
    "small": dict(px=(48, 22, 17), cabin=(-2.55, -5.75), r=0.56, belt=1.62, pillars=(-4.35,), spare="rear"),
    "sedan": dict(px=(54, 22, 15), cabin=(-2.75, -6.85), r=0.55, belt=1.50, pillars=(-4.15, -5.6), spare="rear"),
    "large": dict(px=(64, 22, 15), cabin=(-3.75, -7.95), r=0.58, belt=1.50, pillars=(-5.2, -6.6), spare="side"),
}

# 色（sRGB）。body = 車体、fender = 泥よけ、roof = 屋根、line = 窓の下の線、wheel = 車輪の円板、spare = 予備の車輪の覆い
COLORS = {
    "small_a": dict(body=(76, 80, 94), fender=(66, 68, 78), roof=(196, 172, 128), line=(196, 172, 128), wheel=(206, 190, 150), spare=(96, 100, 114)),
    "sedan_a": dict(body=(44, 92, 62), fender=(52, 74, 62), roof=(48, 92, 66), line=(206, 196, 150), wheel=(206, 196, 150), spare=(44, 92, 62)),
    "large_a": dict(body=(126, 44, 48), fender=(88, 54, 56), roof=(98, 54, 54), line=(216, 186, 120), wheel=(176, 60, 56), spare=(126, 44, 48)),
    "small_b": dict(body=(220, 204, 160), fender=(178, 50, 42), roof=(220, 204, 160), line=(178, 50, 42), wheel=(220, 204, 160), spare=(178, 50, 42)),
    "sedan_b": dict(body=(108, 190, 196), fender=(40, 96, 112), roof=(212, 210, 190), line=(212, 210, 190), wheel=(212, 210, 190), spare=(40, 96, 112)),
    "large_b": dict(body=(204, 54, 44), fender=(218, 200, 156), roof=(218, 200, 156), line=(218, 200, 156), wheel=(204, 54, 44), spare=(204, 54, 44)),
}


def materials(key):
    c = COLORS[key]
    m = {k: mat(f"{key}_{k}", lin(v, 1.12), rough=0.38, spec=0.5, coat=0.35) for k, v in c.items()}
    if key == "small_a":   # 幌の布
        m["roof"] = mat("canvas", lin(c["roof"], 1.05), rough=0.9, spec=0.1)
    m["glass"] = mat("glass", (0.05, 0.085, 0.11), rough=0.15, spec=0.35)
    m["trunk"] = mat("trunk", lin((140, 96, 58), 1.1), rough=0.7, spec=0.2)   # 革の荷物の箱
    m["dark"] = mat("dark", (0.02, 0.02, 0.022), rough=0.7)
    m["rubber"] = mat("rubber", (0.04, 0.04, 0.043), rough=0.9)
    m["chrome"] = mat("chrome", (0.62, 0.63, 0.62), rough=0.35, metal=0.35)
    m["lamp"] = mat("lamp", (0.92, 0.84, 0.56), rough=0.5, spec=0.3)
    m["tail"] = mat("tail", (0.60, 0.04, 0.03), rough=0.4)
    return m


def smooth(o, angle=42):
    """角度が小さい所だけなめらかにする。"""
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(angle))
    return o


def loft(name, sections, m, P, angle=42):
    """x ごとの断面 [(x, [(y, z), ...]), ...] をつないだ立体（断面の点の数は同じ。両端にふた）。"""
    n = len(sections[0][1])
    verts = [G(x, y, z) for x, prof in sections for y, z in prof]
    faces = [tuple(range(n)), tuple(range((len(sections) - 1) * n, len(sections) * n))]
    for s in range(len(sections) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((s * n + i, s * n + j, s * n + n + j, s * n + n + i))
    return smooth(mesh(name, verts, faces, m, P), angle)


def tub(hw, z0, shoulder, rise, n=2.4):
    """底が平らで上が丸い断面。"""
    return [(-hw, z0)] + roof_profile(hw, shoulder, rise, n, segs=8) + [(hw, z0)]


def ribbon(name, path, y0, y1, thick, m, P, s):
    """側面から見た線 path（(x, z)）を、幅 y0〜y1（中心線からの距離）の厚い帯にする。外の縁は下へ丸める（泥よけ）。"""
    cross = [(y0, 0.0), (y1 - 0.3, 0.0), (y1 - 0.12, 0.03), (y1 - 0.03, 0.09), (y1, 0.2)]
    k = len(path)
    out, inn = [], []
    for i, (x, z) in enumerate(path):
        ax, az = path[max(0, i - 1)]
        bx, bz = path[min(k - 1, i + 1)]
        d = math.hypot(bx - ax, bz - az)
        nx, nz = (bz - az) / d, -(bx - ax) / d   # 後ろへ進む線の、上（外）の向き
        for y, drop in cross:
            out.append(G(x - nx * drop, s * y, z - nz * drop))
            inn.append(G(x - nx * (drop + thick), s * (y - (0.03 if y == y1 else 0)), z - nz * (drop + thick)))
    c = len(cross)
    verts, o = out + inn, len(out)
    faces = []
    for i in range(k - 1):
        for j in range(c - 1):
            a = i * c + j
            faces += [(a, a + 1, a + c + 1, a + c), (o + a, o + a + c, o + a + c + 1, o + a + 1)]
        for j in (0, c - 1):
            a = i * c + j
            faces.append((a, a + c, o + a + c, o + a))
    for i in (0, k - 1):
        for j in range(c - 1):
            a = i * c + j
            faces.append((a, o + a, o + a + 1, a + 1))
    return smooth(mesh(name, verts, faces, m, P), 50)


def arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def build(variant):
    car, idea, direction = variant.split("_")
    s = SPECS[car]
    L, W = s["px"][0] * M_PX, s["px"][1] * M_PX
    H = s["px"][2] / V.PX_PER_M_Z
    HW, r, belt = W / 2, s["r"], s["belt"]
    P = place(car, direction, (1, 1, 1))
    m = materials(f"{car}_{idea}")
    R = r + 0.2
    rear_gap = 0.38 if s["spare"] == "rear" else 0.16
    xf, xr = -0.1 - R, -L + rear_gap + R
    board = 0.46

    # 泥よけと踏み板（前の泥よけ → 踏み板 → 後ろの泥よけ、を 1 枚の帯で）
    front = arc(xf, r, R, 8, 140, 12)
    down = [(xf - R * 1.02, r + R * 0.36), (xf - R * 1.35, board + 0.1), (xf - R * 1.7, board)]
    rear = arc(xr, r, R, 12, 176, 14)
    path = front + down + [(xr + R + 0.34, board), (xr + R + 0.08, board + 0.06)] + rear
    for q in (-1, 1):
        ribbon(f"fender{q}", path, 0.8, HW, 0.1, m["fender"], P, q)
        for x in (xf, xr):   # 車輪
            y0, y1 = side_y(q, HW - 0.08, -0.36, 0.0)
            cyl(f"tire{q}{x:.1f}", x, (y0 + y1) / 2, r, r, 0.36, "y", m["rubber"], verts=28, parent=P)
            cyl(f"disc{q}{x:.1f}", x, q * (HW - 0.09), r, r * 0.62, 0.08, "y", m["wheel"], verts=20, parent=P)
            cyl(f"cap{q}{x:.1f}", x, q * (HW - 0.06), r, r * 0.2, 0.08, "y", m["chrome"], verts=12, parent=P)
    # 下回り（車輪の間の暗い所）
    box("under", xr - 0.3, xf + 0.3, -0.84, 0.84, 0.24, 0.6, m["dark"], parent=P)

    # 鼻（前へ細くなる）と縦の格子
    c0, c1 = s["cabin"]
    nose = -0.42
    top = belt + 0.02
    loft("hood", [(nose, tub(0.55, 0.5, top - 0.42, 0.36)), (c0 - 0.05, tub(0.98, 0.5, top - 0.42, 0.42))], m["body"], P)
    loft("shell", [(nose + 0.14, tub(0.56, 0.5, top - 0.42, 0.40)), (nose - 0.06, tub(0.60, 0.5, top - 0.42, 0.42))], m["chrome"], P)
    box("grille", nose + 0.05, nose + 0.17, -0.42, 0.42, 0.58, top - 0.2, m["dark"], parent=P)
    for y in (-0.21, 0.0, 0.21):
        box(f"bar{y}", nose + 0.06, nose + 0.2, y - 0.035, y + 0.035, 0.58, top - 0.2, m["chrome"], parent=P)
    for q in (-1, 1):   # 鼻の脇の風の抜け口
        box(f"louver{q}", c0 + 0.45, nose - 0.75, *side_y(q, 0.82, -0.2, 0.02), 0.86, 1.1, m["dark"], parent=P)
    # 丸い前照灯と、泥よけの間の横棒
    for q in (-1, 1):
        y = q * 0.86
        cyl(f"lampback{q}", nose + 0.0, y, 1.24, 0.25, 0.28, "x", m["chrome"], verts=20, parent=P)
        cyl(f"lamp{q}", nose + 0.13, y, 1.24, 0.21, 0.06, "x", m["lamp"], verts=20, parent=P)
    box("lampbar", nose - 0.04, nose + 0.04, -0.9, 0.9, 0.93, 1.03, m["chrome"], parent=P)
    box("bumper", -0.1, 0.0, -HW + 0.36, HW - 0.36, 0.46, 0.64, m["chrome"], bevel=0.04, parent=P)
    box("bumperarm", nose, -0.05, -0.45, 0.45, 0.46, 0.58, m["dark"], parent=P)

    # 客室: 下の胴・窓の帯（ガラス）・柱・屋根
    bw = 1.24
    x_cut = 0.16
    loft("tub", [(c0 + 0.06, tub(1.0, 0.5, belt - 0.1, 0.1, 5)), (c0 - 0.35, tub(bw, 0.5, belt - 0.1, 0.1, 5)),
                 (c1 + 0.45, tub(bw, 0.5, belt - 0.1, 0.1, 5)), (c1, tub(bw - x_cut, 0.5, belt - 0.1, 0.1, 5))], m["body"], P)
    gw = bw - 0.08
    eave = H - 0.36
    box("glass", c1 + 0.12, c0 - 0.24, -gw, gw, belt - 0.05, eave + 0.1, m["glass"], bevel=0.05, parent=P)
    for q in (-1, 1):
        ys = side_y(q, gw, -0.12, 0.05)
        for k, (a, b) in enumerate(((c0 - 0.4, c0 - 0.2), *((x - 0.1, x + 0.1) for x in s["pillars"]), (c1 + 0.08, c1 + (0.62 if car != "small" or idea == "b" else 0.95)))):
            box(f"pillar{q}{k}", a, b, *ys, belt - 0.05, eave + 0.1, m["roof" if k == len(s["pillars"]) + 1 and idea == "a" and car == "small" else "body"], parent=P)
        box(f"line{q}", c1 + 0.42, c0 - 0.3, *side_y(q, bw, -0.05, 0.03), belt - 0.2, belt - 0.02, m["line"], parent=P)
    back = m["roof"] if car == "small" and idea == "a" else m["body"]
    for q in (-1, 1):   # 後ろの壁（小さい窓を残す）
        y0, y1 = side_y(q, 0.5, 0.0, gw - 0.5 + 0.02)
        box(f"backwall{q}", c1 + 0.06, c1 + 0.3, y0, y1, belt - 0.05, eave + 0.1, back, parent=P)
    # 屋根: 前へ少し張り出し、縁を丸める
    f0, f1 = c0 - 0.08, c1 + 0.02
    rf = lambda w, dz=0.0: [(-w, eave - 0.02)] + roof_profile(w, eave + 0.02 - dz, H - eave - 0.02, 3.0, segs=10) + [(w, eave - 0.02)]  # noqa: E731
    loft("roof", [(f0, rf(gw - 0.04, 0.1)), (f0 - 0.14, rf(gw + 0.05, 0.02)), (f0 - 0.4, rf(gw + 0.07)), (f1 + 0.5, rf(gw + 0.07)),
                  (f1 + 0.16, rf(gw + 0.03, 0.05)), (f1, rf(gw - 0.1, 0.16))], m["roof"], P, 60)

    # 後ろ: 予備の車輪か荷物の箱、尾灯、後ろのバンパー
    if s["spare"] == "rear":
        x = -L + 0.17
        cyl("spare", x + 0.02, 0, 1.06, 0.52, 0.26, "x", m["rubber"], verts=28, parent=P)
        cyl("sparecap", x - 0.08, 0, 1.06, 0.38, 0.16, "x", m["spare"], verts=24, parent=P)
        cyl("sparehub", x - 0.12, 0, 1.06, 0.12, 0.1, "x", m["chrome"], verts=12, parent=P)
        # 客室の後ろの下がり（予備の車輪まで続く車体）
        loft("tailpan", [(c1 + 0.1, tub(bw - 0.12, 0.5, belt - 0.34, 0.26, 4)), (x + 0.12, tub(0.92, 0.5, 1.12, 0.2, 3))], m["body"], P)
    else:
        box("trunk", -L + 0.18, c1 + 0.02, -0.92, 0.92, 0.62, 1.42, m["trunk"], bevel=0.1, seg=3, parent=P)
        for y in (-0.5, 0.5):
            box(f"strap{y}", -L + 0.15, c1, y - 0.08, y + 0.08, 0.6, 1.45, m["line"], bevel=0.03, parent=P)
        for q in (-1, 1):   # 前の泥よけの後ろの予備の車輪
            x = xf - R * 1.28
            cyl(f"spare{q}", x, q * (HW - 0.34), 0.88, 0.46, 0.24, "y", m["rubber"], verts=28, parent=P)
            cyl(f"sparecap{q}", x, q * (HW - 0.34), 0.88, 0.36, 0.3, "y", m["spare"], verts=24, parent=P)
            cyl(f"sparehub{q}", x, q * (HW - 0.2), 0.88, 0.12, 0.06, "y", m["chrome"], verts=12, parent=P)
    for q in (-1, 1):
        box(f"tail{q}", xr - R * 0.98, xr - R * 0.72, *side_y(q, 1.2, -0.13, 0.13), 0.98, 1.22, m["tail"], bevel=0.04, parent=P)
    bpy.context.view_layer.update()
    return P
