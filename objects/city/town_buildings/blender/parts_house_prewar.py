"""戦前の戸建て 4 種（house_porch・house_annex・house_veranda・house_hip。1900〜1949 年に建つ）が共有する部品。MIT License。#1475。

tools/blender/run.py がモデルを読むときに、同じフォルダのこのファイルを import する（bpy が要る）。
座標は「ゲームの座標」（x = 東、y = 南、z = 上。m）。面 side と壁の位置 p の決まりは parts.wbox と同じ。瓦と雪は parts_roof_planes.py（冬は先に winter(P)）。
室外機や太陽光の板など、1900 年に合わない物は置かない。
"""
from common import box
from parts import bmat, decal_mat, shrub, snow_cap, wbox
from parts_corner import outset, poly
from parts_facade import base_mats, entrance_door, win
from parts_house import lit_step, stains
from parts_roof_planes import beam, extrude, gable, hip, ridge_snow, snow_of, tiled

H = 6.0                                  # 2 階建ての壁の高さ（house_small・house_wide と同じ）
F1, F2 = 0.95, 3.8                       # 窓の下端（1 階・2 階）
CURTAINS = ("both", "left", "open", "both", "right", "top", "both", "open", "right", "both", "left")


# ---------- 材質 ----------
def materials(P, wall, tile, butt, door):
    """材質の辞書。wall・tile（瓦）・butt（瓦の段の影）・door（戸）の色だけが物ごとに違う"""
    m = base_mats(P, wall, sash=(0.60, 0.58, 0.53), noise=(2.2, 0.06), bump=(60, 0.12), streak=(1.6, 0.07), grime=(0.18, 0.4, 1.4))
    m.update(tile=bmat("rooftile", tile, P, rough=0.7, spec=0.25, noise=(2.5, 0.10), bump=(30, 0.25)),
             butt=bmat("tilebutt", butt, P, rough=0.8),
             fas=bmat("fascia", (0.62, 0.60, 0.56), P, rough=0.6),
             door=bmat("door", door, P, rough=0.55, noise=(20, 0.15)),
             wood=bmat("deck", (0.27, 0.165, 0.09), P, rough=0.7, noise=(3, 0.1)),
             brick=bmat("chimney", (0.30, 0.115, 0.08), P, rough=0.9, bump=(80, 0.4), noise=(10, 0.12)),
             terra=bmat("pot", (0.40, 0.19, 0.115), P, rough=0.85),
             lead=bmat("lead", (0.20, 0.215, 0.225), P, rough=0.6, spec=0.3, noise=(1.2, 0.05)),
             dark=bmat("ventdark", (0.04, 0.04, 0.045), P, rough=0.8),
             stain=decal_mat("stain", tuple(c * k for c, k in zip(wall, (0.50, 0.47, 0.46))), 0.40, 0.0, streaky=0.55),
             repair=decal_mat("repair", tuple(min(0.97, c * 1.2) for c in wall), 0.45, 0.45))
    return m


# ---------- 壁・窓 ----------
def walls(P, m, plan, h=H, z1=0.44):
    """基礎と壁（plan は角の点の並び）"""
    poly("plinth", outset(plan, 0.04), 0, z1, m["stone"], P)
    poly("wall", plan, z1 - 0.04, h, m["wall"], P)


def gable_wall(P, m, axis, c, half, a0, a1, h, k):
    """切妻の屋根の下の三角の壁"""
    extrude("gablewall", [(c - half, h - 0.02), (c + half, h - 0.02), (c, h + half * k - 0.03)], axis, a0, a1, m["wall"], P)


class Rooms:
    """窓を並べる。カーテンの掛け方は並べた順に替え、灯す窓は左右のガラスが見える掛け方にする（#1004）。終わりに finish で染みを付ける"""

    def __init__(self, P, m, shutter=None, seed=0):
        self.P, self.m, self.shutter, self.k, self.wins = P, m, shutter, seed, []

    def __call__(self, side, p, a, zb, w=1.2, h=1.5, lit=None, shutter=True, stain=True):
        self.k += 1
        kind = ("open" if self.k % 2 else "both") if lit else CURTAINS[self.k % len(CURTAINS)]
        win(self.P, side, p, a, zb, w, h, self.m, kind, lit, self.shutter if shutter else None)
        if stain:
            self.wins.append((side, p, a, zb, w))

    def finish(self, repairs=()):
        stains(self.P, self.wins, repairs, self.m["stain"], self.m["repair"])


def shrubs(P, m, places, seed=60):
    """壁際の低い植え込み。places = (x, y) の並び"""
    for i, (x, y) in enumerate(places):
        shrub(P, x, y, (0.55, 0.45, 0.5)[i % 3], (0.85, 0.75, 0.8)[i % 3], m["leaf"], seed + i)


# ---------- 屋根 ----------
def spot(side, p, a, d, z=None):
    """面 side の壁 p から外へ d、壁に沿って a の点"""
    q = p + d if side[0] == "+" else p - d
    xy = (q, a) if side[1] == "x" else (a, q)
    return xy if z is None else (*xy, z)


def lean_roof(P, m, side, p, a0, a1, depth, zhi, zlo, ov=(0.3, 0.3), eave=0.25):
    """壁に付く片流れの瓦屋根。壁の所で zhi、depth の所で zlo。ov は両端の出（None は壁などに当たる端で、破風板を付けない）"""
    k = (zhi - zlo) / depth
    e0, e1, d, ze = a0 - (ov[0] or 0.0), a1 + (ov[1] or 0.0), depth + eave, zlo - eave * k
    tiled("lean", [spot(side, p, e0, d, ze), spot(side, p, e1, d, ze), spot(side, p, e1, 0.0, zhi), spot(side, p, e0, 0.0, zhi)], m["tile"], m["butt"], P)
    beam("lean_gut", spot(side, p, e0, d + 0.08, ze - 0.08), spot(side, p, e1, d + 0.08, ze - 0.08), 0.18, 0.2, m["fas"], P)
    for e, s, o in ((e0, -1, ov[0]), (e1, 1, ov[1])):
        if o is not None:
            beam("lean_verge", spot(side, p, e + 0.03 * s, d + 0.02, ze - 0.02), spot(side, p, e + 0.03 * s, 0.0, zhi), 0.12, 0.3, m["fas"], P)
    beam("lean_top", spot(side, p, e0, 0.06, zhi + 0.13), spot(side, p, e1, 0.06, zhi + 0.13), 0.16, 0.16, m["lead"], P)


def front_gable(P, m, side, p, a, half, depth, h, k, d0=0.0, eave=0.2, ov=0.12):
    """壁 side から前へ出る小さな切妻（玄関の屋根）。前の面は三角の白い板"""
    axis = side[1]
    q = sorted((spot(side, p, 0, d0)[axis == "y"], spot(side, p, 0, depth)[axis == "y"]))
    far = side[0] == "+"
    gable("hood", axis, a, half, *q, h, k, 0.0 if far else ov, ov if far else 0.0, eave, m["tile"], m["butt"], m["fas"], P)
    t = sorted((spot(side, p, 0, depth - 0.16)[axis == "y"], spot(side, p, 0, depth)[axis == "y"]))
    extrude("hoodface", [(a - half, h - 0.02), (a + half, h - 0.02), (a, h + half * k - 0.05)], axis, *t, m["trim"], P)


def dormer(P, m, c, front, h, k, w=0.85, up=1.0, kd=0.85, lit=None, hipped=False, back=0.8):
    """屋根窓（+y の向き。ほかの向きは parts_facade.turned で回す）。front: 家の壁の y、h・k: 軒の壁の高さと勾配、
    w: 半分の幅、up: 前の壁の高さ、back: 壁から奥へ下げる長さ"""
    yf = front - back
    zb = h + back * k
    zt = zb + up
    y0 = yf - up / k - 0.5                               # 壁の上端が屋根に入る所より奥
    box("dwall", c - w, c + w, y0, yf, zb - 0.5, zt, m["wall"], parent=P)
    if hipped:
        hip("droof", c - w, c + w, y0 - w * kd / k - 1.6, yf, zt, kd, 0.14, m["tile"], m["butt"], m["fas"], P)
    else:
        extrude("dgable", [(c - w, zt - 0.01), (c + w, zt - 0.01), (c, zt + w * kd - 0.03)], "y", y0, yf, m["wall"], P)
        gable("droof", "y", c, w, y0 - w * kd / k + 0.3, yf, zt, kd, 0.0, 0.25, 0.2, m["tile"], m["butt"], m["fas"], P)
    win(P, "+y", yf, c, zb + 0.24, 2 * w - 0.62, up - 0.42, m, "open", lit)


def pyramid(P, m, pts, top):
    """多角形の軒 pts（(x, y, z)。並びは右回りでも左回りでもよい）から 1 点 top へ集まる屋根"""
    n = len(pts)
    cx, cy = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    for i, p in enumerate(pts):
        q = pts[(i + 1) % n]
        tiled(f"pyr{i}", [p, q, top], m["tile"], m["butt"], P)
        beam("pyr_hip", p, top, 0.36, 0.26, m["tile"], P, 0.12)
        ridge_snow(p, top, P)
        ex, ey = q[0] - p[0], q[1] - p[1]
        ln = (ex * ex + ey * ey) ** 0.5
        nx, ny = ey / ln, -ex / ln
        if nx * (p[0] - cx) + ny * (p[1] - cy) < 0:
            nx, ny = -nx, -ny
        beam("pyr_gut", (p[0] + 0.08 * nx, p[1] + 0.08 * ny, p[2] - 0.08), (q[0] + 0.08 * nx, q[1] + 0.08 * ny, q[2] - 0.08), 0.2, 0.2, m["fas"], P)


def chimney(P, m, x, y, z0, z1, w=0.9, d=0.9, pots=1):
    """れんがの煙突（中心 x・y、幅 w × 奥行き d）。首の帯・笠・素焼きの煙出し"""
    box("chim", x - w / 2, x + w / 2, y - d / 2, y + d / 2, z0, z1, m["brick"], parent=P)
    box("chimneck", x - w / 2 - 0.06, x + w / 2 + 0.06, y - d / 2 - 0.06, y + d / 2 + 0.06, z1 - 0.42, z1 - 0.22, m["brick"], parent=P)
    box("chimcap", x - w / 2 - 0.1, x + w / 2 + 0.1, y - d / 2 - 0.1, y + d / 2 + 0.1, z1 - 0.05, z1 + 0.14, m["stone"], parent=P)
    for i in range(pots):
        t = (i + 0.5) / pots - 0.5
        px, py = (x + t * w, y) if w >= d else (x, y + t * d)
        box("pot", px - 0.17, px + 0.17, py - 0.17, py + 0.17, z1 + 0.12, z1 + 0.55, m["terra"], bevel=0.05, parent=P)
    if snow_of(P):
        snow_cap("snowChim", P, x - w / 2 - 0.1, x + w / 2 + 0.1, y - d / 2 - 0.1, y + d / 2 + 0.1, z1 + 0.14, 0.13, snow_of(P))


def drain(P, m, side, p, a, ze, eave):
    """縦樋。軒樋（壁から eave、高さ ze）から、壁に沿って下ろす"""
    wbox(P, side, p, a - 0.07, a + 0.07, 0.03, 0.17, 0.3, ze - 0.3, m["gut"], name="dsp")
    wbox(P, side, p, a - 0.085, a + 0.085, 0.01, eave + 0.1, ze - 0.42, ze - 0.26, m["gut"], name="dsp2")


# ---------- 玄関・ポーチ・手すり ----------
def door_on_deck(P, m, side, p, a, z, w=1.0):
    """床（高さ z）の上の玄関の戸と、灯りの落ちる敷石"""
    entrance_door(P, side, p, a, m, m["door"], z=z, w=w, steps=0)
    before = set(P.children)
    wbox(P, side, p, a - 0.8, a + 0.8, 0.0, 0.66, z - 0.06, z + 0.03, m["stone"], name="mat")
    lit_step(P, before, side, p, a, m["stone"])


def deck(P, m, side, p, a0, a1, depth, z=0.42):
    """ポーチの床: 石の土台に木の床"""
    wbox(P, side, p, a0 + 0.05, a1 - 0.05, 0.05, depth - 0.05, 0.0, z - 0.12, m["stone"], name="deckbase")
    wbox(P, side, p, a0, a1, 0.02, depth, z - 0.12, z, m["wood"], name="deck")


def post(P, m, x, y, z0, z1, r=0.1):
    """角の柱。頭と足元に少し太い所"""
    box("post", x - r, x + r, y - r, y + r, z0, z1, m["trim"], parent=P)
    for a, b in ((z0, z0 + 0.22), (z1 - 0.2, z1 - 0.01)):
        box("posthead", x - r - 0.05, x + r + 0.05, y - r - 0.05, y + r + 0.05, a, b, m["trim"], parent=P)


def rail(P, m, p0, p1, z, h=0.85):
    """手すり（白い笠木・下の横木・縦の桟）。p0 → p1 は x か y に平行"""
    lx = abs(p1[0] - p0[0]) > abs(p1[1] - p0[1])
    ln = abs(p1[0] - p0[0]) if lx else abs(p1[1] - p0[1])
    x0, y0 = min(p0[0], p1[0]), min(p0[1], p1[1])

    def bar(a0, a1, r, z0, z1, mt, name):
        if lx:
            box(name, x0 + a0, x0 + a1, y0 - r, y0 + r, z0, z1, mt, parent=P)
        else:
            box(name, x0 - r, x0 + r, y0 + a0, y0 + a1, z0, z1, mt, parent=P)
    bar(0, ln, 0.08, z + h - 0.13, z + h, m["trim"], "railcap")
    bar(0, ln, 0.05, z + 0.1, z + 0.22, m["trim"], "railfoot")
    n = max(1, round(ln / 0.6))
    for i in range(1, n):
        t = ln * i / n
        bar(t - 0.075, t + 0.075, 0.045, z + 0.2, z + h - 0.1, m["trim"], "baluster")
    if snow_of(P):
        bar(0.02, ln - 0.02, 0.07, z + h - 0.01, z + h + 0.09, snow_of(P), "snowRail")
