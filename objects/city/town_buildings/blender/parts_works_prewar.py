"""1900〜1949 年の工業の建物（factory_prewar・warehouse_prewar・workshop_prewar）が共有する部品。MIT License。#1696。

れんがの壁の飾り・櫛形の窓・板の大戸・荷揚げの滑車・荷車・木箱・麻袋・材木・越屋根・煙突。モデルが読む（bpy が要る）。
座標は「ゲームの座標」（x = 東、y = 南、z = 上。m）。面 side と壁の位置 p の決まりは parts.wbox と同じ。
板・薪・樽・古い瓦は parts_old.py、雪は parts_roof_planes.py（冬は先に winter(P)）。鋼の戸・波板・電気の設備は置かない。
- 太さの目安: 256 で 1m は横に約 4.9px・縦に約 5.9px。読ませたい棒は 0.2m から、縄は 0.14m。
"""
import math
import random

import parts_old as O
from common import box, cyl, light_mat
from parts import LIT_IN_A, LIT_IN_TOP, LIT_IN_Z, bmat, flat_shade_caps
from parts_house_prewar import spot
from parts_roof_planes import beam, extrude, ridge_snow, snow_of


# ---------- 材質 ----------
def materials(P, frame=(0.50, 0.46, 0.37), door=(0.105, 0.150, 0.115), stone=(0.40, 0.365, 0.30)):
    """共通の材質。frame = 窓の枠と見切り、door = 大戸の板、stone = 笠石・窓台・基礎"""
    m = O.base_mats(P, 1.6)
    m.update(
        frame=bmat("v_frame", frame, P, rough=0.75, spec=0.2, noise=(4, 0.07)),
        door=O.shades("v_door", door, P, (1.0, 1.14, 0.88), rough=0.8, spec=0.2, noise=(3, 0.10), streak=(2.2, 0.14), grime=(0.25, 0.2, 1.5)),
        plank=O.wood("v_plank", (0.34, 0.215, 0.115), P, 0.18),
        crate=O.shades("v_crate", (0.46, 0.315, 0.165), P, (1.0, 0.84, 1.14), rough=0.88, spec=0.1, noise=(4, 0.12)),
        louvre=bmat("v_louvre", tuple(c * 0.36 for c in frame), P, rough=0.95, spec=0.05),
        batten=bmat("v_batten", (0.27, 0.172, 0.088), P, rough=0.88, noise=(4, 0.10)),
        sack=O.shades("v_sack", (0.43, 0.35, 0.225), P, (1.0, 0.84, 1.14), rough=0.96, spec=0.05, noise=(5, 0.10)),
        rope=bmat("v_rope", (0.42, 0.335, 0.20), P, rough=0.95),
        ashlar=bmat("v_ashlar", stone, P, rough=0.88, spec=0.15, noise=(3, 0.08), streak=(1.4, 0.16, True), grime=(0.18, 0.0, 0.9)),
        coal=bmat("v_coal", (0.030, 0.030, 0.033), P, rough=0.55, spec=0.4, noise=(6, 0.3), bump=(9, 0.9)),
        lead=bmat("v_lead", (0.165, 0.175, 0.182), P, rough=0.6, spec=0.3, noise=(1.2, 0.06)))
    return m


def brick(name, color, P):
    """れんがの壁の材質と、壁に散らす明るさ違いのれんが（spots が使う）"""
    wall = bmat(name, color, P, rough=0.93, spec=0.1, noise=(2.2, 0.09), bump=(90, 0.35), noise2=(0.5, 0.08, 0.35, 0.65),
                streak=(1.3, 0.15, True), grime=(0.26, 0.3, 1.7))
    return wall, O.shades(name + "_s", color, P, (0.80, 1.20, (1.14, 1.04, 0.92), (0.86, 0.80, 0.82)), rough=0.93, spec=0.1, streak=(1.3, 0.15, True),
                          grime=(0.26, 0.3, 1.7))


def spots(k, mats, side, p, a0, a1, z0, z1, n, seed):
    """焼きむらのあるれんがを散らす（2〜4px × 1〜2px）"""
    rnd = random.Random(seed)
    for _ in range(n):
        w = rnd.choice((0.45, 0.6, 0.85))
        a, z = rnd.uniform(a0 + 0.1, a1 - w - 0.1), z0 + 0.3 * int(rnd.uniform(0, (z1 - z0 - 0.3) / 0.3))
        k.wall(rnd.choice(mats), side, p, a, a + w, 0.0, 0.012, z, z + 0.26)


def dentils(k, mt, side, p, a0, a1, z, d=0.0, w=0.5, h=0.34, pitch=1.0):
    """軒の下のれんがの持ち送り"""
    n = max(1, round((a1 - a0) / pitch))
    for i in range(n):
        c = a0 + (a1 - a0) * (i + 0.5) / n
        k.wall(mt, side, p, c - w / 2, c + w / 2, 0.0, d + 0.16, z, z + h)


# ---------- 窓 ----------
def arch(a, w, z0, z1, rise, n=8):
    """上が櫛形（浅い円弧）の四角の点の並び [(a, z)]"""
    r = (w * w / 4 + rise * rise) / (2 * rise)
    t = math.asin(min(1.0, w / 2 / r))
    return [(a - w / 2, z0), (a + w / 2, z0)] + [(a + r * math.sin(t - 2 * t * i / n), z1 - r + r * math.cos(t - 2 * t * i / n)) for i in range(n + 1)]


def glow(k, m, side, p, r, split, lit, bar, nx, ny, dz, d):
    """窓の夜の灯り: ガラス r = (a0, a1, z0, z1) の縁から内側（parts.LIT_IN_*）だけを光らせる。桟も弱く光らせる（消すと点の並びに見える）"""
    a0, a1, z0, z1 = r[0] + LIT_IN_A, r[1] - LIT_IN_A, r[2] + LIT_IN_Z, r[3] - LIT_IN_TOP
    k.wall(light_mat(m["glass"], lit), side, p, a0, a1, 0.0, d, z0, split)
    k.wall(light_mat(m["glass_hi"], lit), side, p, a0, a1, 0.0, d, split, z1)
    dim = light_mat(bar, "floor")
    for i in range(1, nx):
        c = r[0] + (r[1] - r[0]) * i / nx
        k.wall(dim, side, p, c - 0.05, c + 0.05, 0.0, d + 0.032, z0, z1)
    for j in range(1, ny):
        c = r[2] + dz * j
        if z0 < c - 0.05 and c + 0.05 < z1:
            k.wall(dim, side, p, a0, a1, 0.0, d + 0.03, c - 0.05, c + 0.05)


def round_window(k, m, side, p, a, z, r, head=None):
    """妻の丸い窓: 迫り石の輪・枠・十字の桟"""
    def disc(q):
        return [(a + q * math.cos(math.tau * i / 16), z + q * math.sin(math.tau * i / 16)) for i in range(16)]
    k.face(head or m["ashlar"], side, p, disc(r + 0.34), 0.0, 0.10)
    k.face(m["frame"], side, p, disc(r + 0.1), 0.0, 0.13)
    k.face(m["glass_hi"], side, p, disc(r), 0.0, 0.15)
    k.wall(m["frame"], side, p, a - 0.06, a + 0.06, 0.0, 0.18, z - r, z + r)
    k.wall(m["frame"], side, p, a - r, a + r, 0.0, 0.17, z - 0.06, z + 0.06)


def lattice(k, m, side, p, a, z, w, h, nx, ny=2, lit=None):
    """木の格子の窓（町工場）"""
    k.wall(m["frame"], side, p, a - w / 2 - 0.16, a + w / 2 + 0.16, 0.0, 0.17, z - 0.16, z + h + 0.16)
    k.wall(m["glass"], side, p, a - w / 2, a + w / 2, 0.0, 0.18, z, z + h * 0.5)
    k.wall(m["glass_hi"], side, p, a - w / 2, a + w / 2, 0.0, 0.18, z + h * 0.5, z + h)
    for i in range(1, nx):
        c = a - w / 2 + w * i / nx
        k.wall(m["frame"], side, p, c - 0.055, c + 0.055, 0.0, 0.21, z, z + h)
    for j in range(1, ny):
        c = z + h * j / ny
        k.wall(m["frame"], side, p, a - w / 2, a + w / 2, 0.0, 0.20, c - 0.05, c + 0.05)
    if lit:
        glow(k, m, side, p, (a - w / 2, a + w / 2, z, z + h), z + h * 0.5, lit, m["frame"], nx, ny, h / ny, 0.185)
    k.wall(m["frame"], side, p, a - w / 2 - 0.26, a + w / 2 + 0.26, 0.0, 0.30, z - 0.28, z - 0.14)


def arch_window(k, m, side, p, a, z, w, h, nx=2, ny=3, rise=0.34, head=None, shut=None, bars=None, lit=None):
    """櫛形の窓: れんが（head の材質）の迫り持ち・枠・細かい桟・石の窓台。shut = 開いた板戸の材質の並び、bars = 縦の鉄格子の材質、lit = 灯りの名前"""
    top = z + h
    k.face(head or m["ashlar"], side, p, arch(a, w + 0.75, top - rise - 0.18, top + 0.42, rise + 0.06), 0.0, 0.07)
    k.face(m["frame"], side, p, arch(a, w + 0.3, z - 0.1, top + 0.14, rise), 0.0, 0.10)
    k.face(m["glass"], side, p, arch(a, w, z, top, rise), 0.0, 0.115)
    split = z + h * 0.42
    hi = m["glass_hi"]
    k.face(hi, side, p, arch(a, w, split, top - 0.22, rise), 0.0, 0.125)                          # 上は空の映り。頂の 0.22m は迫り持ちの陰
    bar = bars or m["frame"]
    if lit:
        glow(k, m, side, p, (a - w / 2, a + w / 2, z, top - max(0.0, rise - 0.17)), split, lit, bar, nx, ny, (h - rise * 0.5) / ny, 0.128)
    for i in range(1, nx):
        c = a - w / 2 + w * i / nx
        k.wall(bar, side, p, c - 0.05, c + 0.05, 0.0, 0.15, z, top - 0.05)
    for j in range(1, ny):
        c = z + (h - rise * 0.5) * j / ny
        k.wall(bar, side, p, a - w / 2, a + w / 2, 0.0, 0.14, c - 0.05, c + 0.05)
    k.wall(m["ashlar"], side, p, a - w / 2 - 0.3, a + w / 2 + 0.3, 0.0, 0.24, z - 0.3, z - 0.08)
    if shut:
        for s in (-1, 1):
            lo, hi_ = sorted((a + s * (w / 2 + 0.17), a + s * (w / 2 + 0.17 + w * 0.5)))
            k.wall(shut[0], side, p, lo, hi_, 0.0, 0.17, z - 0.05, top - 0.12)
            for q in (0.18, 0.72):
                k.wall(shut[-1], side, p, lo, hi_, 0.0, 0.21, z + h * q, z + h * q + 0.14)


# ---------- 戸 ----------
def braced_leaf(k, m, side, p, a0, a1, z0, z1, mats, seed, d=0.14, flip=False, trim=None):
    """縦板の大戸 1 枚。白木の枠と、斜めの筋交い"""
    t, w = trim or m["frame"], 0.2
    O.plank_leaf(k, m, side, p, a0, a1, z0, z1, mats, seed, d)
    e = d + 0.2
    for z in (z0 + 0.05, (z0 + z1) / 2 - w / 2, z1 - w - 0.05):
        k.wall(t, side, p, a0 + 0.03, a1 - 0.03, 0.0, e, z, z + w)
    for a in (a0 + 0.03, a1 - w - 0.03):
        k.wall(t, side, p, a, a + w, 0.0, e, z0 + 0.05, z1 - 0.05)
    lo, hi = (a1 - w, a0 + w) if flip else (a0 + w, a1 - w)
    s = -0.26 if flip else 0.26
    zm = (z0 + z1) / 2
    k.face(t, side, p, [(lo, z0 + 0.2), (lo + s, z0 + 0.2), (hi, zm - 0.05), (hi - s, zm - 0.05)], 0.0, e - 0.02)


def sliding_pair(k, m, side, p, a, w, z0, z1, mats, seed, open_=0.0, trim=None, goods=False, tuck=False):
    """上から吊った引き戸 2 枚。open_ = 小さい側の戸が横へ滑って開いた割合（戸の後ろに中の暗がり）。goods = 暗がりに積んだ荷。
    tuck = 小さい側の戸を、外へ出さずにもう 1 枚の手前へ重ねて開く（戸の脇の壁を空ける）"""
    lo, hi, s = a - w / 2, a + w / 2, w / 2 * open_
    k.wall(m["void"], side, p, lo, hi, 0.0, 0.10, z0, z1)
    b0, b1 = (lo + 0.15, lo + s - 0.12) if tuck else (a - s + 0.1, a - 0.12)
    if goods and open_:
        k.wall(m["crate"][1], side, p, b0, b1, 0.0, 0.12, z0, z0 + 0.85)
        k.wall(m["batten"], side, p, b0, b1, 0.0, 0.13, z0 + 0.36, z0 + 0.5)
        k.wall(m["sack"][1], side, p, b0 + 0.15, b1 - 0.18, 0.0, 0.12, z0 + 0.88, z0 + 1.3)
    x0, x1, d = (lo + s, a + s - 0.02, 0.36) if tuck else (lo - s, a - s - 0.02, 0.16)
    braced_leaf(k, m, side, p, x0, x1, z0, z1, mats, seed, d, False, trim)
    braced_leaf(k, m, side, p, a + 0.02, hi, z0, z1, mats, seed + 1, 0.14, True, trim)
    out = 0.62 if tuck else 0.42
    k.wall(m["iron"], side, p, lo - (0.25 if tuck else max(s, 0.25)) - 0.15, hi + 0.25, 0.0, out, z1 + 0.02, z1 + 0.2)      # 吊り車のレール
    for c in (x0 + 0.45, x1 - 0.45, a + 0.45, hi - 0.45):
        k.wall(m["iron"], side, p, c - 0.09, c + 0.09, 0.0, out + 0.03, z1 - 0.3, z1 + 0.1)


def plank_door(k, m, side, p, a, w=1.0, h=2.15, z=0.15, mats=None, seed=3, lit=None):
    """通用口の板戸: 枠・小さな明かり窓・石の踏み段"""
    k.wall(m["frame"], side, p, a - w / 2 - 0.18, a + w / 2 + 0.18, 0.0, 0.10, 0.0, z + h + 0.18)
    O.boards_v(k, side, p + (0.1 if side[0] == "+" else -0.1), a - w / 2, a + w / 2, z, O.flat(z + h), mats or m["door"], seed, pitch=0.36, gap=0.05)
    k.wall(light_mat(m["glass_hi"], lit) if lit else m["glass_hi"], side, p, a - 0.27, a + 0.27, 0.0, 0.21, z + h - 0.75, z + h - 0.25)
    k.wall(m["ashlar"], side, p, a - w / 2 - 0.3, a + w / 2 + 0.3, 0.0, 0.8, 0.0, 0.16)


def bracket_hood(P, k, m, side, p, a, w, z, depth, tile, butt, seed=5, drop=0.5, struts=2):
    """戸の上の、腕木で支えた板か瓦の庇（壁の所で高さ z + drop、先で z）"""
    pts = [spot(side, p, a - w / 2, depth, z), spot(side, p, a + w / 2, depth, z), spot(side, p, a + w / 2, 0.0, z + drop), spot(side, p, a - w / 2, 0.0, z + drop)]
    O.shed("hood", pts, tile, butt, m["beam"], P, seed, pitch=0.55, col=0.8, lip=0.10)
    for i in range(struts):
        c = a - w / 2 + 0.25 + (w - 0.5) * i / (struts - 1)
        beam("hoodarm", spot(side, p, c, 0.05, z - 0.02), spot(side, p, c, depth - 0.12, z - 0.14), 0.2, 0.2, m["batten"], P)
        beam("hoodstrut", spot(side, p, c, 0.08, z - depth * 0.85), spot(side, p, c, depth * 0.8, z - 0.16), 0.17, 0.17, m["batten"], P)


# ---------- 荷揚げ ----------
def hoist(P, k, m, side, p, a, z, reach, drop, load="crate"):
    """妻の腕木・方杖・滑車・縄・吊った荷。z = 腕木の上端、drop = 縄の長さ"""
    beam("jib", spot(side, p, a, -0.2, z - 0.15), spot(side, p, a, reach + 0.3, z - 0.15), 0.28, 0.32, m["frame"], P)
    beam("jibstrut", spot(side, p, a, 0.05, z - 1.15), spot(side, p, a, reach * 0.72, z - 0.3), 0.2, 0.2, m["frame"], P)
    x, y = spot(side, p, a, reach)
    cyl("pulley", x, y, z - 0.55, 0.27, 0.16, "x" if side[1] == "y" else "y", m["iron"], verts=16, parent=P)
    z1 = z - 0.6 - drop
    k.box(m["rope"], x - 0.08, x + 0.08, y - 0.08, y + 0.08, z1 - 0.1, z - 0.6)
    if load == "crate":
        crate(P, k, m, x, y, z1 - 1.0, 1.05, 0.85, 1)
        k.box(m["rope"], x - 0.57, x + 0.57, y - 0.07, y + 0.07, z1 - 0.15, z1 - 0.05)
    else:
        for i, (dx, dz) in enumerate(((-0.24, 0.0), (0.24, 0.06), (0.0, 0.42))):
            box("sack", x + dx - 0.36, x + dx + 0.36, y - 0.3, y + 0.3, z1 - 0.95 + dz, z1 - 0.47 + dz, m["sack"][i], bevel=0.15, parent=P)
    # 手繰りの縄は壁の側へ
    x2, y2 = spot(side, p, a, 0.3)
    beam("line", (x, y, z - 0.4), (x2, y2, z - 1.6), 0.10, 0.10, m["rope"], P)


# ---------- 荷 ----------
def crate(P, k, m, x, y, z, w=1.1, h=0.9, tone=0, d=None):
    """木箱（角と縁に桟）"""
    d = d or w
    t, e = 0.16, 0.035
    k.box(m["crate"][tone % 3], x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h)
    for q in (z, z + h - t):
        k.box(m["batten"], x - w / 2 - e, x + w / 2 + e, y - d / 2 - e, y + d / 2 + e, q, q + t)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = x + sx * (w / 2 - t / 2 + e), y + sy * (d / 2 - t / 2 + e)
            k.box(m["batten"], cx - t / 2, cx + t / 2, cy - t / 2, cy + t / 2, z, z + h)
    k.box(m["crate"][(tone + 2) % 3], x - w / 2 + 0.12, x + w / 2 - 0.12, y - d / 2 + 0.12, y + d / 2 - 0.12, z + h, z + h + 0.03)
    O.cap(P, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + h + 0.03)


def sacks(P, m, x, y, z, rows=2, along="x", seed=1):
    """積んだ麻袋。下の段ほど数が多い"""
    rnd = random.Random(seed)
    for j in range(rows):
        n = rows - j + 1
        for i in range(n):
            q = (i - (n - 1) / 2) * 0.72 + rnd.uniform(-0.04, 0.04)
            cx, cy = (x + q, y) if along == "x" else (x, y + q)
            hx, hy = (0.37, 0.45) if along == "x" else (0.45, 0.37)
            box("sack", cx - hx, cx + hx, cy - hy, cy + hy, z + 0.38 * j, z + 0.38 * j + 0.44, rnd.choice(m["sack"]), bevel=0.15, parent=P)


def wheel(k, m, side, p, a, z, r, d=0.14):
    """荷車の輪: 明るい輪金の縁・暗い抜け・十字の輻・こしき（輪は 256 で約 9px）"""
    def disc(q):
        return [(a + q * math.cos(math.tau * i / 20), z + q * math.sin(math.tau * i / 20)) for i in range(20)]
    k.face(m["crate"][2], side, p, disc(r), 0.0, d)
    k.face(m["gap"], side, p, disc(r - 0.2), 0.0, d + 0.02)
    for t in (0.35, 0.35 + math.pi / 2):
        c, s, q, w = math.cos(t), math.sin(t), r - 0.1, 0.085
        k.face(m["crate"][2], side, p, [(a + u * q * c - v * w * s, z + u * q * s + v * w * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0.0, d + 0.04)
    k.face(m["iron"], side, p, disc(0.17), 0.0, d + 0.1)


def wagon(P, k, m, x, y, along="x", ln=2.8, w=1.4, load="crate", shaft=1):
    """手引きの荷車: 荷台と低い枠・輻の見える 2 輪・地面へ下ろした長い柄（shaft の側）と握りの横木。荷は少しだけ（輪と荷台を見せる）"""
    def bx(mt, a0, a1, b0, b1, z0, z1):
        k.box(mt, *((x + a0, x + a1, y + b0, y + b1) if along == "x" else (x + b0, x + b1, y + a0, y + a1)), z0, z1)

    def at(a, b, z):
        return (x + a, y + b, z) if along == "x" else (x + b, y + a, z)
    h, r, s = ln / 2, 0.86, shaft
    bx(m["plank"][1], -h, h, -w / 2, w / 2, 0.92, 1.08)
    for q in (-0.5, 0.0, 0.5):                                             # 荷台の板の継ぎ目
        bx(m["batten"], q * ln * 0.55 - 0.05, q * ln * 0.55 + 0.05, -w / 2, w / 2, 1.08, 1.10)
    for b in (-w / 2, w / 2):
        bx(m["crate"][0], -h, h, b - 0.07, b + 0.07, 1.0, 1.2)
        beam("shaft", at(s * (h - 0.2), b * 0.72, 0.98), at(s * (h + 2.1), b * 0.72, 0.24), 0.17, 0.17, m["crate"][0], P)
        side = ("+" if b > 0 else "-") + ("y" if along == "x" else "x")
        wheel(k, m, side, (y if along == "x" else x) + b + (0.09 if b > 0 else -0.09), x if along == "x" else y, r, r)
    beam("grip", at(s * (h + 1.95), -w / 2, 0.32), at(s * (h + 1.95), w / 2, 0.32), 0.17, 0.17, m["batten"], P)
    e = -s * (h - 0.68)                                                    # 荷は柄と反対の端に寄せる
    cx, cy, _ = at(e, 0, 0)
    if load == "crate":
        crate(P, k, m, cx, cy, 1.10, 0.95, 0.75, 0)
    elif load == "sacks":
        sacks(P, m, *at(e + s * 0.1, 0, 0)[:2], 1.10, 1, along, 7)


def lumber(P, k, m, x0, x1, y0, y1, z, layers, seed, along="x"):
    """桟を挟んで積んだ材木。板ごとに色と端の位置が違う"""
    rnd = random.Random(seed)
    ms = O.shades("v_lumber", (0.52, 0.365, 0.19), P, (1.0, 0.86, 1.13, (1.05, 0.95, 0.85)), rough=0.85, spec=0.1, noise=(3, 0.08))
    lo, hi, b0, b1 = (x0, x1, y0, y1) if along == "x" else (y0, y1, x0, x1)
    n = max(1, round((b1 - b0) / 0.42))
    for j in range(layers):
        zz = z + 0.34 * j
        for q in (0.15, 0.85):
            c = lo + (hi - lo) * q
            r = (c - 0.1, c + 0.1, b0 + 0.05, b1 - 0.05) if along == "x" else (b0 + 0.05, b1 - 0.05, c - 0.1, c + 0.1)
            k.box(m["batten"], *r, zz, zz + 0.1)
        for i in range(n):
            c0, c1 = b0 + (b1 - b0) * i / n + 0.03, b0 + (b1 - b0) * (i + 1) / n - 0.03
            e0, e1 = lo + rnd.uniform(0, 0.3), hi - rnd.uniform(0, 0.3)
            k.box(rnd.choice(ms), *((e0, e1, c0, c1) if along == "x" else (c0, c1, e0, e1)), zz + 0.1, zz + 0.32)
    top = z + 0.34 * layers
    O.cap(P, *((lo + 0.2, hi - 0.2, b0, b1) if along == "x" else (b0, b1, lo + 0.2, hi - 0.2)), top)


# ---------- 屋根と煙突 ----------
def monitor(P, k, m, axis, c, a0, a1, half, z0, ze, tile, butt, seed, rise=0.5):
    """棟に沿った越屋根（換気の小屋根）: よろい板の側面（奥は塞いだ板。中は見えない）・板の妻・瓦の低い切妻。
    axis = 棟の向き、c = 棟に直交する位置、a0〜a1 = 棟に沿った両端、half = 幅の半分、z0 = 胴の下端（屋根の中まで）、ze = 軒"""
    def bx(mt, a, b, e, q0, q1):
        k.box(mt, *((a, b, c - e, c + e) if axis == "x" else (c - e, c + e, a, b)), q0, q1)

    def pt(a, d, z):
        return (a, c + d, z) if axis == "x" else (c + d, a, z)
    bx(m["louvre"], a0, a1, half, z0, ze)
    z = ze - 0.24
    while z > z0:                                       # 羽根: 2px の明るい板と 1px の影
        bx(m["frame"], a0 + 0.02, a1 - 0.02, half + 0.07, z - 0.18, z)
        z -= 0.34
    for a in (a0, a1):                                  # 妻の板と隅の柱
        bx(m["frame"], a - 0.10, a + 0.10, half + 0.10, z0, ze)
    r, e0, e1 = half + 0.20, a0 - 0.32, a1 + 0.32
    zt = ze + r * rise
    extrude("monitor", [(c - r + 0.04, ze - 0.03), (c + r - 0.04, ze - 0.03), (c, zt - 0.05)], axis, e0 + 0.04, e1 - 0.04, m["frame"], P)
    for sg in (-1, 1):
        O.patch_roof(f"monitor{sg}", [pt(e0, sg * r, ze), pt(e1, sg * r, ze), pt(e1, 0, zt), pt(e0, 0, zt)], tile, butt, P, seed + sg,
                     pitch=0.62, col=0.8, lip=0.10, strip=0.12, snow_pitch=0.7)
    beam("monitor_ridge", pt(e0, 0, zt + 0.12), pt(e1, 0, zt + 0.12), 0.34, 0.2, tile[0], P)
    ridge_snow(pt(e0, 0, zt), pt(e1, 0, zt), P, 0.27, 0.44, 0.16)


def stack(P, k, wall, m, x, y, w, d, z0, z1, pots=1):
    """角の小さい煙突: れんがの胴・張り出した首・石の笠・素焼きの煙出し（壁に付くものも）"""
    k.box(wall, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z0, z1)
    for i, (z, h) in enumerate(((z1 - 0.62, 0.2), (z1 - 0.3, 0.3))):
        e = 0.09 + 0.08 * i
        k.box(wall, x - w / 2 - e, x + w / 2 + e, y - d / 2 - e, y + d / 2 + e, z, z + h)
    k.box(m["ashlar"], x - w / 2 - 0.2, x + w / 2 + 0.2, y - d / 2 - 0.2, y + d / 2 + 0.2, z1, z1 + 0.16)
    terra = bmat("v_pot", (0.42, 0.20, 0.12), P, rough=0.85)
    for i in range(pots):
        t = (i + 0.5) / pots - 0.5
        px, py = (x + t * w, y) if w >= d else (x, y + t * d)
        flat_shade_caps([cyl("pot", px, py, z1 + 0.42, 0.22, 0.55, "z", terra, verts=12, parent=P), cyl("potin", px, py, z1 + 0.70, 0.14, 0.03, "z", m["void"], verts=12, parent=P)])
    if snow_of(P):
        O.cap(P, x - w / 2 - 0.2, x + w / 2 + 0.2, y - d / 2 - 0.2, y + d / 2 + 0.2, z1 + 0.16)


def rainpipe(k, m, side, p, a, z0, z1, d=0.0):
    """鋳鉄の縦樋と、上の受け"""
    k.wall(m["iron"], side, p, a - 0.09, a + 0.09, d + 0.02, d + 0.2, z0, z1)
    k.wall(m["iron"], side, p, a - 0.22, a + 0.22, d, d + 0.34, z1 - 0.1, z1 + 0.25)
