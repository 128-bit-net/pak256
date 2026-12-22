"""歩行者 3 人の案 A（立体の人）の Blender モデル（#929）。MIT License。

tools/blender/run.py が読む。変種は "<人>_<向き>"（立ち止まりに近い、歩幅の小さい姿勢）と "walk<コマ>_sw"（男性の歩く 4 コマ）。
- 大きさは今の絵（objects/pedestrian/walkers/draw_pedestrians.py）と同じ背丈（16・15・12px）。座標は描いた後の m。
- 足元をセルの原点に置く。歩道の位置（offset）へは、並べるスクリプトが今の絵の foot_point の画素へ合わせる。
- 頭・肩・手は、小さく描いても読めるように実物より大きい。
"""
import math

import bpy
from mathutils import Vector

import vehicles as V
from common import G, mat, pivot
from road_vehicle_parts import lin
from vehicle_parts import hull

CELL = 48
ORIGIN_Y = 36
WALK_DIR = "sw"
PEOPLE = {
    "man": dict(px=16, hair=(58, 42, 34), skin=(232, 184, 146), coat=(96, 132, 190), legs=(98, 94, 104), shoes=(54, 40, 34)),
    "woman": dict(px=15, hair=(112, 64, 36), skin=(238, 192, 156), coat=(196, 54, 62), legs=(222, 172, 138), shoes=(92, 36, 38)),
    "child": dict(px=12, hair=(240, 196, 40), skin=(236, 188, 150), coat=(56, 148, 96), legs=(66, 82, 128), shoes=(48, 40, 40)),
}
VARIANTS = tuple(f"{p}_{d}" for p in PEOPLE for d in V.DIRECTIONS) + tuple(f"walk{k}_{WALK_DIR}" for k in range(4))

# 歩く 4 コマ: (右の腿・右の脛・左の腿・左の脛 の角度（度。前が正）, 腰の上がり（背丈の割合）)
WALK = ((26, 14, -20, -34, 0.0), (0, 0, 16, -44, 0.02), (-20, -34, 26, 14, 0.0), (16, -44, 0, 0, 0.02))
STAND = (11, 6, -9, -15, 0.0)


def ball(c, r, n=10):
    pts = []
    for i in range(n + 1):
        a = math.pi * i / n
        for j in range(n):
            b = 2 * math.pi * j / n
            pts.append((c[0] + r * math.sin(a) * math.cos(b), c[1] + r * math.sin(a) * math.sin(b), c[2] + r * math.cos(a)))
    return pts


def limb(name, a, ra, b, rb, m, P):
    """両端が丸い、太さの変わる棒。"""
    return hull(name, ball(a, ra) + ball(b, rb), m, P, smooth=True)


def oval(z, rx, ry, n=16, x=0.0):
    return [(x + rx * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n), z) for i in range(n)]


def step(p, ang, length):
    a = math.radians(ang)
    return (p[0] + length * math.sin(a), p[1], p[2] - length * math.cos(a))


def build(variant):
    key, direction = variant.split("_")
    pose = WALK[int(key[4:])] if key.startswith("walk") else STAND
    who = "man" if key.startswith("walk") else key
    s = PEOPLE[who]
    h = s["px"] / V.PX_PER_M_Z * 0.955
    P = pivot(who, (0, 0, 0), V.HEADING[direction])
    m = {k: mat(f"{who}_{k}", lin(v, 1.12), rough=0.85, spec=0.15) for k, v in s.items() if k != "px"}
    m["shirt"] = mat("shirt", lin((236, 236, 226)), rough=0.8, spec=0.1)
    m["bag"] = mat("bag", lin((110, 70, 44), 1.1), rough=0.7)
    child, woman = who == "child", who == "woman"
    fat = 1.25 if child else 1.1   # 小さく描いても消えない太さ
    head = (0.14 if child else 0.115) * h
    hip = 0.44 * h * math.cos(math.radians(14 if pose[4] == 0 else 0)) + (0.0 if pose[4] == 0 else 0.01 * h)
    leg = 0.215 * h
    neck = h - 2 * head - 0.005 * h
    # 脚
    for q, (th, sh) in ((1, pose[0:2]), (-1, pose[2:4])):
        a = (0.0, q * 0.062 * h, hip)
        k = step(a, th, leg)
        f = step(k, sh, leg * 0.92)
        r = 0.05 * h * fat
        limb(f"thigh{q}", a, r * 1.15, k, r, m["legs"], P)
        limb(f"shin{q}", k, r, f, r * 0.85, m["legs"], P)
        up = max(0.0, -sh - 10) / 90 * 0.12 * h
        limb(f"shoe{q}", (f[0] - 0.02 * h, f[1], f[2] - 0.005 * h + up * 0.3), 0.042 * h, (f[0] + 0.075 * h, f[1], f[2] - 0.012 * h - up * 0.4), 0.036 * h, m["shoes"], P)
    # 胴（肩が広い）
    sw = (0.10 if woman else 0.115) * h * fat
    low = hip - (0.02 if not woman else 0.0) * h
    hull("torso", oval(low, 0.085 * h * fat, 0.1 * h * fat) + oval(hip + 0.1 * h, 0.085 * h * fat, 0.1 * h * fat) + oval(neck - 0.09 * h, 0.095 * h * fat, sw) + oval(neck - 0.015 * h, 0.055 * h, sw * 0.62),
         m["coat"], P, smooth=True)
    if woman:   # 裾の広がるスカート
        hull("skirt", oval(hip + 0.06 * h, 0.085 * h, 0.1 * h) + oval(hip - 0.14 * h, 0.15 * h, 0.165 * h), m["coat"], P, smooth=True)
    if who == "man":   # 上着の胸のシャツ
        limb("shirt", (0.075 * h, 0, neck - 0.04 * h), 0.034 * h, (0.088 * h, 0, neck - 0.13 * h), 0.02 * h, m["shirt"], P)
    # 腕（脚と逆に振る）
    for q, ang in ((1, pose[2]), (-1, pose[0])):
        a = (0.0, q * (sw + 0.012 * h), neck - 0.1 * h)
        e = step(a, ang * 0.7, 0.15 * h)
        w = step(e, ang * 0.7 + 14, 0.13 * h)
        limb(f"arm{q}", a, 0.042 * h * fat, e, 0.036 * h * fat, m["coat"], P)
        limb(f"fore{q}", e, 0.038 * h, w, 0.033 * h, m["coat"], P)
        limb(f"hand{q}", w, 0.036 * h, step(w, ang * 0.7 + 14, 0.02 * h), 0.036 * h, m["skin"], P)
    # 頭と髪（顔は前の下。髪は上と後ろを覆う）
    c = (0.015 * h, 0.0, neck + head * 0.98)
    limb("neck", (0, 0, neck - 0.03 * h), 0.045 * h, (0, 0, neck + 0.05 * h), 0.045 * h, m["skin"], P)
    hull("head", [(x * 0.95, y * 0.9, z) for x, y, z in ball((0, 0, 0), head)], m["skin"], P, smooth=True).location = Vector(G(*c))
    if child:   # つばのある帽子
        hull("cap", [p for p in ball((0, 0, 0), head * 1.08) if p[2] >= head * 0.2], m["hair"], P, smooth=True).location = Vector(G(c[0] - 0.004 * h, 0, c[2]))
        hull("brim", oval(0.0, 0.075 * h, 0.075 * h) + oval(0.03 * h, 0.075 * h, 0.075 * h), m["hair"], P).location = Vector(G(c[0] + 0.11 * h, 0, c[2] + head * 0.2))
    else:
        top = [p for p in ball((0, 0, 0), head * 1.1, 14) if p[2] >= head * 0.2 + p[0] * 0.35]
        hull("hairtop", top, m["hair"], P, smooth=True).location = Vector(G(c[0] - 0.008 * h, 0, c[2]))
        back = [p for p in ball((0, 0, 0), head * 1.1, 14) if p[0] <= -head * 0.12 and (woman or p[2] >= -head * 0.45)]
        if woman:
            back += [(x - 0.02 * h, y, z - 0.06 * h) for x, y, z in back if z < 0]
        hull("hairback", back, m["hair"], P, smooth=True).location = Vector(G(c[0] - 0.008 * h, 0, c[2]))
    bpy.context.view_layer.update()
    return P
