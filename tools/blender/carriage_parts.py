"""馬車の部品（#1327・#1410。Blender の中で動く）。MIT License。

座標は車両の座標（m。拡大の前の実物の値）: x = 前（鼻先が 0、後ろへ負）、y = 右、z = 上。
2 台で共通: 2 頭の馬とながえ・手綱（team）、輻（や）の見える木の車輪（spoke_wheel）、御者（person）、ランタン（lantern）。
"""
import math

import bmesh
from common import G, box, cyl, light_mat, mat
from horse_parts import MOMENT, build_horse, harness_materials, ring, solid, tube, tubes
from vehicle_parts import mesh, side_y

HORSE_Y = 0.47       # 2 頭の馬の、中心線からの距離
BAR_X = -2.90        # 馬の後ろの横木（引き綱を結ぶ棒）


def materials(prefix):
    glass = mat(prefix + "_lglass", (0.100, 0.130, 0.160), rough=0.15, spec=0.5)
    tail = mat(prefix + "_tail", (0.42, 0.04, 0.03), rough=0.3)
    m = {
        "dark": mat(prefix + "_dark", (0.020, 0.020, 0.022), rough=0.7),
        "iron": mat(prefix + "_iron", (0.060, 0.060, 0.064), rough=0.5, metal=0.4),
        "wood": mat(prefix + "_wood", (0.235, 0.125, 0.055), rough=0.6, noise=(6.0, 0.12)),
        "wheel": mat(prefix + "_wheel", (0.56, 0.33, 0.11), rough=0.5),
        "glass": mat(prefix + "_glass", (0.022, 0.034, 0.047), rough=0.12, spec=0.25),
        "brass": mat(prefix + "_brass", (0.62, 0.43, 0.13), rough=0.35, metal=0.5),
        "skin": mat(prefix + "_skin", (0.55, 0.32, 0.21), rough=0.6),
        "lantern": light_mat(glass, "window"),      # 油の灯: 昼は曇ったガラス、夜は暖色（電気の前照灯の淡い灰 lamp は使わない）
        "tail": light_mat(tail, "tail"),
    }
    return dict(harness_materials(), **m)


def spoke_wheel(P, m, tag, x, s, y_out, r, spokes=10, w=0.12):
    """木の車輪: 鉄の輪・明るい輪木・輻・こしき。輻の間は暗い板でふさぐ（透かすと、縮めたとき地面と混ざって輪が切れる）"""
    yc = y_out - w / 2
    cyl(f"disc{tag}", x, s * (yc - 0.02), r, r - 0.05, w * 0.4, "y", m["dark"], verts=36, parent=P)
    bm = bmesh.new()
    ring(bm, (x, s * yc, r), (1, 0, 0), (0, 0, 1), r - 0.045, r - 0.045, 0.050, n=40)
    solid(f"tyre{tag}", bm, m["iron"], P)
    bm = bmesh.new()
    ring(bm, (x, s * (yc + 0.02), r), (1, 0, 0), (0, 0, 1), r - 0.125, r - 0.125, 0.055, n=40)
    solid(f"felloe{tag}", bm, m["wheel"], P)
    for k in range(spokes // 2):
        a = math.pi * (k + 0.5) / (spokes // 2)
        ux, uz, t, ln = math.cos(a), math.sin(a), 0.036, r - 0.12
        y0, y1 = side_y(s, yc + 0.03, -0.03, 0.03)
        pts = [(x + ux * q * ln - uz * p * t, y, r + uz * q * ln + ux * p * t) for y in (y0, y1) for q, p in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        mesh(f"spoke{tag}{k}", [G(*p) for p in pts], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m["wheel"], P)
    cyl(f"nave{tag}", x, s * (yc + 0.05), r, 0.13, w + 0.10, "y", m["wheel"], verts=20, parent=P)
    cyl(f"cap{tag}", x, s * (yc + 0.115), r, 0.065, 0.03, "y", m["iron"], verts=16, parent=P)


def person(P, m, tag, x, y, z, coat, hat="bowler", sit=True, hands=None, legs=None):
    """人（御者・車掌）。z は座面か床の高さ。sit で座った姿。hands は手綱を持つ手の点。頭は 2px になるように実物の 1.2 倍"""
    cloth = mat(f"cloth_{tag}", coat, rough=0.8)
    leg = mat("cloth_trousers", (0.045, 0.046, 0.055), rough=0.85) if legs is None else mat(f"cloth_{tag}_legs", legs, rough=0.85)
    hip = z + (0.10 if sit else 0.88)
    lines = [[(x, y, hip, 0.20, 0.16), (x - 0.02, y, hip + 0.26, 0.21, 0.15), (x, y, hip + 0.48, 0.24, 0.14), (x + 0.01, y, hip + 0.58, 0.12, 0.10)]]
    for s in (-1, 1):
        if hands:
            hx, hy, hz = hands
            lines.append([(x, y + s * 0.23, hip + 0.48, 0.075, 0.08), (x + 0.12, y + s * 0.27, hip + 0.26, 0.07, 0.07), (hx, hy + s * 0.08, hz, 0.055, 0.055)])
        else:
            lines.append([(x, y + s * 0.24, hip + 0.50, 0.07, 0.08), (x + 0.02, y + s * 0.29, hip + 0.22, 0.065, 0.07), (x + 0.08, y + s * 0.26, hip - 0.02, 0.055, 0.06)])
    tubes(f"man{tag}", lines, cloth, P)
    if sit:
        shins = [[(x, y + s * 0.11, hip, 0.10, 0.11), (x + 0.42, y + s * 0.12, hip + 0.02, 0.09, 0.10), (x + 0.50, y + s * 0.12, hip - 0.42, 0.075, 0.08)] for s in (-1, 1)]
    else:
        shins = [[(x, y + s * 0.10, hip + 0.05, 0.10, 0.11), (x, y + s * 0.11, z + 0.45, 0.085, 0.09), (x + 0.02, y + s * 0.11, z + 0.03, 0.08, 0.10)] for s in (-1, 1)]
    tubes(f"legs{tag}", shins, leg, P)
    hz = hip + 0.76
    tubes(f"head{tag}", [[(x + 0.02, y, hz - 0.14, 0.10, 0.10), (x + 0.03, y, hz, 0.135, 0.14), (x + 0.02, y, hz + 0.10, 0.12, 0.12)]], m["skin"], P)
    felt = mat("felt_dark", (0.028, 0.027, 0.030), rough=0.7) if hat == "bowler" else mat("felt_cap", (0.150, 0.120, 0.085), rough=0.8)
    cyl(f"brim{tag}", x + 0.03, y, hz + 0.09, 0.205 if hat == "bowler" else 0.165, 0.045, "z", felt, verts=20, parent=P)
    tubes(f"crown{tag}", [[(x + 0.01, y, hz + 0.09, 0.145, 0.145), (x + 0.01, y, hz + (0.24 if hat == "bowler" else 0.16), 0.125, 0.125)]], felt, P)


def team(P, m, pose, hands, pole_x, hitch_z=0.98, coats=("bay", "chestnut")):
    """2 頭の馬（左・右）と、間のながえ・後ろの横木・手綱。手綱は御者の手から、背の上を通って、馬ごとに 1 本に見せる（実物は 4 本）"""
    moments = MOMENT[pose]
    lines = []
    for k, (s, coat) in enumerate(((-1, coats[0]), (1, coats[1]))):
        _, pts = build_horse(P, "LR"[k], 0.0, s * HORSE_Y, pose, coat, moments[k])
        bx, by, bz = pts["bit"]
        tx, ty, tz = pts["terret"]
        lines.append([(hands[0], hands[1] + s * 0.10, hands[2], 0.050, 0.050), ((hands[0] + tx) / 2, s * HORSE_Y * 0.75, (hands[2] + tz) / 2 - 0.02, 0.050, 0.050), (tx, ty, tz + 0.02, 0.05, 0.05)])
        lines.append([(tx, ty - s * 0.17, tz - 0.06, 0.035, 0.04), ((tx + bx) / 2, by - s * 0.20, (tz + bz) / 2, 0.035, 0.04), (bx, by - s * 0.10, bz, 0.035, 0.04)])
    tubes("reins", lines, m["rein"], P)
    bm = bmesh.new()
    tube(bm, [(pole_x, 0, hitch_z - 0.14, 0.075, 0.075), (-2.2, 0, hitch_z - 0.08, 0.075, 0.075), (-0.72, 0, hitch_z + 0.02, 0.06, 0.06)])   # ながえ
    solid("pole", bm, m["wood"], P)
    bm = bmesh.new()
    tube(bm, [(BAR_X, -0.90, hitch_z - 0.02, 0.065, 0.065), (BAR_X, 0, hitch_z - 0.02, 0.075, 0.075), (BAR_X, 0.90, hitch_z - 0.02, 0.065, 0.065)])   # 横木
    solid("bar", bm, m["wood"], P)


def lantern(P, m, tag, x, y, z, size=0.13):
    """箱形のランタン: 黒い屋根と台の間に、四方のガラス"""
    box(f"lampb{tag}", x - size * 0.8, x + size * 0.8, y - size * 0.8, y + size * 0.8, z - 0.05, z + 0.02, m["dark"], parent=P)
    box(f"lampg{tag}", x - size, x + size, y - size, y + size, z + 0.02, z + 0.28, m["lantern"], parent=P)
    box(f"lampt{tag}", x - size * 1.1, x + size * 1.1, y - size * 1.1, y + size * 1.1, z + 0.28, z + 0.38, m["brass"], bevel=0.04, parent=P)
