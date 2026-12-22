"""本社の案（#906）の Blender モデルが共有する部品: 会社の色の面・窓の列・屋根・屋上・旗・印・材質。MIT License。

hq_a.py・hq_b.py が読む（bpy が要る）。座標は「ゲームの座標」（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）で、
敷地の北の角が (0, 0)。地面の上面は Z0。小さな部品をまとめる Kit・窓・木・車・舗装は、家具店・家具工場の本番の部品を変えずに読む。
"""
import math
import os
import sys

from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "wood_chain", "blender"))
import parts_furniture as F  # noqa: E402
from common import G, PLAYER_UNDER, mat, player_mat  # noqa: E402
from parts_furniture import QUADS, Z0, Batch, Kit as _Kit, bmat  # noqa: E402

# 会社の色の段。+y の面（左下向き。日なた）・+x の面（右下向き。日陰。日なたの約 0.78 の明るさ）・上の面・見えない面
STEP_Y, STEP_X, STEP_TOP, STEP_BACK = 4, 2, 5, 1


class Kit(_Kit):
    """会社の色の面を足した Kit。mt に "c1"（色1）・"c2"（色2）を渡すと、面の向きごとに段の違う材質に分ける。
    "c1-1" のように書くと、全部の段を 1 つ下げる（戸・奥まった面）。"""

    def convex(self, mt, pts, faces):
        if mt[:2] not in ("c1", "c2"):
            super().convex(mt, pts, faces)
            return
        off = int(mt[2:] or 0)
        q = [Vector(G(*p)) for p in pts]
        c = sum(q, Vector()) / len(q)
        for f in faces:
            n = (q[f[1]] - q[f[0]]).cross(q[f[2]] - q[f[1]])
            fc = sum((q[i] for i in f), Vector()) / len(f)
            if n.dot(fc - c) < 0:
                f, n = tuple(reversed(f)), -n
            n.normalize()
            up, y, x = n.z, -n.y, n.x
            step = STEP_TOP if up > 0.6 else STEP_BACK if up < -0.6 or max(x, y) < 0.05 else STEP_Y if y >= x else STEP_X
            key = company(self.m, mt[:2], max(0, min(7, step + off)))
            b = self.b.setdefault(key, Batch())
            base = len(b.v)
            b.v += [tuple(q[i]) for i in f]
            b.f.append(tuple(range(base, base + len(f))))


def company(m, c, step):
    """会社の色の材質（下の色は灰）を m に作って、その名前を返す"""
    key = f"{c}_{step}"
    if key not in m:
        m[key] = player_mat(mat("hq_" + key, PLAYER_UNDER, rough=0.5, spec=0.4), step, sub=c == "c2")
    return key


# ---------- 材質 ----------
def materials(P):
    """2 案で共有する材質（部品の材質 ff_* に、本社の壁・ガラス・庭を足す）"""
    m = F.common_mats(P)

    def add(key, color, **kw):
        m[key] = bmat("hq_" + key, color, P, **kw)
    add("stone", (0.56, 0.53, 0.46), rough=0.8, spec=0.2, noise=(2.5, 0.05), streak=(0.9, 0.10, True))
    add("stone_d", (0.30, 0.285, 0.26), rough=0.85, spec=0.2, noise=(3, 0.07), bump=(60, 0.2))
    add("slate", (0.088, 0.094, 0.104), rough=0.62, spec=0.32, noise=(1.6, 0.12), noise2=(0.5, 0.08, 0.35, 0.65))
    add("slate_d", (0.040, 0.043, 0.050), rough=0.8, spec=0.15)
    add("deck", (0.165, 0.160, 0.148), rough=0.88, spec=0.15, noise=(0.8, 0.09), noise2=(0.35, 0.12, 0.44, 0.56), bump=(40, 0.15))
    add("unit", (0.44, 0.44, 0.42), rough=0.65, spec=0.25, noise=(2, 0.05))
    add("unit_d", (0.10, 0.105, 0.11), rough=0.7, spec=0.2)
    add("white", (0.78, 0.77, 0.73), rough=0.6, spec=0.3)
    add("lawn", (0.090, 0.160, 0.042), rough=0.95, spec=0.08, noise=(2.6, 0.12), noise2=(0.25, 0.09, 0.4, 0.6), bump=(18, 0.4))
    add("water", (0.075, 0.150, 0.185), rough=0.12, spec=0.5)
    add("line", (0.62, 0.61, 0.57), rough=0.8, spec=0.2)
    add("flower", (0.60, 0.115, 0.115), rough=0.9, spec=0.1, noise=(5, 0.25), bump=(7, 0.6))
    add("flower2", (0.72, 0.62, 0.42), rough=0.9, spec=0.1, noise=(5, 0.20), bump=(7, 0.6))
    add("iron", (0.035, 0.038, 0.042), rough=0.45, spec=0.45, noise=(3, 0.10))
    add("brass", (0.46, 0.33, 0.13), rough=0.4, spec=0.5)
    add("pole", (0.60, 0.61, 0.61), rough=0.4, spec=0.45)
    add("asphalt", (0.092, 0.094, 0.098), rough=0.95, spec=0.1, noise=(3.0, 0.08), noise2=(0.18, 0.09, 0.35, 0.65))
    add("dial", (0.80, 0.78, 0.70), rough=0.5, spec=0.3)
    # 高い棟のガラス（街のオフィスの青灰より深い。窓ごとにばらつかせる 4 色と、下ろしたブラインド）
    for i, c in enumerate(((0.100, 0.170, 0.225), (0.135, 0.215, 0.275), (0.085, 0.145, 0.195), (0.170, 0.255, 0.310))):
        m[f"cw{i}"] = mat(f"hq_cw{i}", c, rough=0.10, spec=0.4)
    m["blind"] = mat("hq_blind", (0.46, 0.46, 0.43), rough=0.8)
    return m


# ---------- 壁・窓 ----------
def band(k, mt, x0, x1, y0, y1, z0, z1, d):
    """建物の周りを巻く帯（1 つの箱。壁から d m 出る）"""
    k.box(mt, x0 - d, x1 + d, y0 - d, y1 + d, z0, z1)


def spread(a0, a1, n):
    return [a0 + (a1 - a0) * (i + 0.5) / n for i in range(n)]


def curtained(k, side, p, a, z, w, h, seed, blind="blind"):
    """窓のガラスの前のブラインド（種で選ぶ。約 3 割の窓）"""
    r = (seed * 7919 + 13) % 10
    if r < 3:
        k.wall(blind, side, p, a - w / 2, a + w / 2, 0.0, 0.03, z + h * (0.62 - 0.1 * r), z + h)


def arch_pts(a, z, w, h, g=0.0, n=10):
    """半円の頭を持つ窓の外形。h は頂までの高さ、g は外へ広げる量"""
    r = w / 2 + g
    zc = z + h - w / 2
    return [(a - r, z - g), (a + r, z - g)] + [(a + r * math.cos(math.pi * i / n), zc + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def arch_window(k, side, p, a, z, w, h, nx, ny, frame="sash", ring="brick_hi", sill="coping", bar=0.1):
    """半円の頭の窓。外側から、煉瓦の迫り・枠・ガラス・桟（前ほど外へ出す）"""
    k.prism(ring, side, p, arch_pts(a, z, w, h, 0.36), -0.1, 0.05)
    k.prism(frame, side, p, arch_pts(a, z, w, h, 0.13), -0.1, 0.075)
    k.prism("glass_lo", side, p, arch_pts(a, z, w, h), -0.1, 0.09)
    zs = z + h - w / 2
    k.prism("glass_hi", side, p, arch_pts(a, zs, w, w / 2)[2:], 0.0, 0.1)
    for i in range(1, nx):
        c = a - w / 2 + i * w / nx
        top = zs + math.sqrt(max(0.0, (w / 2) ** 2 - (c - a) ** 2)) - 0.02
        k.wall(frame, side, p, c - bar / 2, c + bar / 2, 0.0, 0.13, z, top)
    for i in range(1, ny):
        c = z + i * (zs - z) / (ny - 1)
        k.wall(frame, side, p, a - w / 2, a + w / 2, 0.0, 0.12, c - bar / 2, c + bar / 2)
    k.wall(sill, side, p, a - w / 2 - 0.3, a + w / 2 + 0.3, -0.02, 0.2, z - 0.32, z - 0.1)


# ---------- 屋根 ----------
def lerp_rect(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(4))


def grow(r, d):
    return (r[0] - d, r[1] + d, r[2] - d, r[3] + d)


def slates(k, lo, z0, hi, z1, n, lip=0.10, tile="slate", butt="slate_d"):
    """四角い屋根（寄棟・マンサード・塔）。下の矩形 lo から上の矩形 hi まで、n 段の瓦（段の下に暗い線）"""
    for i in range(n):
        r0, r1 = grow(lerp_rect(lo, hi, i / n), lip), lerp_rect(lo, hi, (i + 1) / n)
        za, zb = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        k.box(butt, *r0, za - 0.02, za + 0.10)
        k.frustum(tile, grow(r0, 0.015), za + 0.10, r1, zb + (0.0 if i == n - 1 else 0.02))


def eaves(k, r, z, h=0.42, out=0.0, mt="c1", trim="stone"):
    """屋根の縁: 石の蛇腹の上に、会社の色の帯（軒どい）"""
    k.box(trim, *grow(r, out - 0.10), z - 0.55, z)
    k.box(mt, *grow(r, out), z, z + h)
    k.box("slate_d", *grow(r, out - 0.006), z + h - 0.03, z + h + 0.025)     # 上の面を覆う（1px に満たない明るい段が、点々に見えるため）


def parapet(k, r, z0, z1, wall, cap="coping", t=0.45, out=0.14, cap_h=0.18):
    """屋上の縁 4 枚と笠木（角で重ねない）。cap に "c1" を渡すと、縁が会社の色になる"""
    x0, x1, y0, y1 = r
    zc = z1 - cap_h
    for a0, a1, b0, b1 in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0 + t, y1 - t), (x1 - t, x1, y0 + t, y1 - t)):
        k.box(wall, a0, a1, b0, b1, z0, zc)
    k.box(cap, x0 - out, x1 + out, y0 - out, y0 + t, zc, z1)
    k.box(cap, x0 - out, x1 + out, y1 - t, y1 + out, zc, z1)
    k.box(cap, x0 - out, x0 + t, y0 + t, y1 - t, zc, z1)
    k.box(cap, x1 - t, x1 + out, y0 + t, y1 - t, zc, z1)


def hvac(k, x0, x1, y0, y1, z0, z1, fans):
    """屋上の空調の機械（箱・よろい戸・上の扇の口）"""
    k.box("unit_d", x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, z0 - 0.05, z0 + 0.22)
    k.box("unit", x0, x1, y0, y1, z0 + 0.22, z1 - 0.07)
    for side, p, a0, a1, w in (("+y", y1, x0, x1, 1.6), ("+x", x1, y0, y1, 1.8)):
        for a in spread(a0, a1, max(1, round((a1 - a0) / w))):
            k.wall("unit_d", side, p, a - 0.55, a + 0.55, -0.05, 0.04, z0 + 0.45, z1 - 0.3)
    r = min(0.85, (y1 - y0) * 0.30, (x1 - x0) / fans / 2 - 0.15)
    for a in spread(x0, x1, fans):
        k.rod("unit", a, (y0 + y1) / 2, z1 - 0.1, z1, r + 0.14, n=20)
        k.rod("dark", a, (y0 + y1) / 2, z1 - 0.1, z1 + 0.015, r, n=20)


# ---------- 会社の印・旗 ----------
def emblem(k, side, p, a, z, s, d=0.0, plate="c1", mark="white"):
    """会社の印（字は書かない）: 会社の色の四角い板に、右上がりの帯 2 本（2 本のレール）。z は下端、s は一辺"""
    k.wall("white", side, p, a - s / 2 - 0.12 * s, a + s / 2 + 0.12 * s, d, d + 0.08, z - 0.12 * s, z + 1.12 * s)
    k.wall(plate, side, p, a - s / 2, a + s / 2, d, d + 0.14, z, z + s)
    f = (lambda u: a - s / 2 + u * s) if side[1] == "y" else (lambda u: a + s / 2 - u * s)   # +x の面は画面の左が a の大きい側
    for v in (0.12, 0.50):
        k.prism(mark, side, p, [(f(0.14), z + v * s), (f(0.86), z + (v + 0.20) * s), (f(0.86), z + (v + 0.40) * s), (f(0.14), z + (v + 0.20) * s)], d, d + 0.20)


def flag(k, x, y, h, w=2.6, fh=1.7, mt="c2", z=Z0):
    """旗竿と、なびく旗（色2。3 枚の板を互い違いに折って、段の差でひだに見せる）。竿は径 0.24m（等倍で 1.5px）に太らせる"""
    k.rod("stone_d", x, y, z - 0.02, z + 0.25, 0.42, n=12)
    k.rod("pole", x, y, z + 0.25, z + h, 0.13, n=8)
    k.rod("brass", x, y, z + h, z + h + 0.28, 0.2, n=8)
    xs = [x + 0.13 + w * i / 3 for i in range(4)]
    ys = [y, y + 0.28, y - 0.05, y + 0.22]
    dz = [0.0, -0.10, -0.12, -0.26]
    top = z + h - 0.15
    for i in range(3):
        pts = [(xs[j], ys[j] + t, top + dz[j] - v) for t in (-0.05, 0.05) for j, v in ((i, fh), (i + 1, fh), (i + 1, 0), (i, 0))]
        k.convex(mt + ("" if i % 2 else "+1"), pts, QUADS)


def lamp(k, x, y, h=4.2, z=Z0):
    """広場の街灯（発光させない）"""
    k.rod("iron", x, y, z - 0.02, z + 0.5, 0.26, 0.18, 8)
    k.rod("iron", x, y, z + 0.5, z + h, 0.10, n=8)
    k.rod("white", x, y, z + h, z + h + 0.62, 0.30, 0.36, 10)
    k.rod("iron", x, y, z + h + 0.62, z + h + 0.82, 0.42, 0.12, 10)


def bench(k, x, y, w=2.0, axis="x"):
    a, b = (w / 2, 0.28) if axis == "x" else (0.28, w / 2)
    k.box("wood", x - a, x + a, y - b, y + b, Z0 + 0.42, Z0 + 0.56)
    k.box("stone_d", x - a * 0.8, x + a * 0.8, y - b * 0.8, y + b * 0.8, Z0 - 0.02, Z0 + 0.42)


def bed(k, x0, x1, y0, y1, top="lawn", h=0.22, curb="stone", t=0.28):
    """縁石で囲んだ芝・花の区画"""
    k.box(curb, x0, x1, y0, y1, 0.0, Z0 + h - 0.06)
    k.box(top, x0 + t, x1 - t, y0 + t, y1 - t, 0.0, Z0 + h)


def round_bed(k, x, y, r, top="lawn", h=0.30, curb="stone", n=32):
    k.rod(curb, x, y, 0.0, Z0 + h - 0.08, r, n=n)
    k.rod(top, x, y, 0.0, Z0 + h, r - 0.32, n=n)


def steps(k, side, p, a, w, n, h, tread=0.36, mt="stone"):
    """入口の前の段（上から下へ n 段。上の段が壁の側）"""
    for i in range(n):
        k.wall(mt, side, p, a - w / 2 - 0.16 * i, a + w / 2 + 0.16 * i, -0.05, tread * (i + 1) + 0.3, Z0 - 0.02, Z0 + h * (n - i) / n)


def clip(site_m):
    """敷地の外の角（本体のタイルとの境）で地面の箱の側面が目立たない高さにする"""
    return (0.02, site_m - 0.02, 0.02, site_m - 0.02)
