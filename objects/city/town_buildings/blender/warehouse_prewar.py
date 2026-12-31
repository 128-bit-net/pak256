"""倉庫の戦前の姿（pak256_warehouse_prewar。1900〜1949 年）の Blender モデル。MIT License。#1696。

tools/blender/run.py が読む。変種の名前と向きの番号は warehouse.py と同じ（使うのは 0〜3。turns.py）。敷地は site_works_prewar.py。
- 体は warehouse.py と同じ: 22 × 14m、壁 8m、棟 9.8m（棟は y の向き。棟の上によろい戸の越屋根 2 つ）。
- 工場（赤いれんが・のこぎり屋根・大きい窓）と分けるため、焦げ茶のれんがに明るい石の帯と隅石、窓は小さく鉄格子と板戸つき、切妻の瓦屋根。
- 正面（+y）: 石の荷受けの台と、櫛形の口の引き戸 3 つ（中央は半分開く）・妻の荷の口と滑車・荷。裏（-y）: 瓦の庇の下の台と引き戸 2 つ・丸い窓・板戸・材木。
  横（±x）: 控え柱・高窓・壁の締め金・板戸。右は材木、左は塞いだ口と樽。
- 吊り荷は、荷の口と敷居の前を避けて、番号 0・1 のどちらでも戸と窓の間のれんがの壁の前に来る（腕木の出と縄の長さで決めた）。
- 4 つの面はどの番号でも作る。冬は winter(P)。夜の灯り（LIT）は、今の姿より少ない窓と、戸の脇の灯り。
"""
import parts_old as O
import parts_works_prewar as V
import turns
from common import box
from parts import bmat
from parts_industrial import gable
from parts_old import Kit
from parts_roof_planes import root, winter

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

W, D, H, RH = 22.0, 14.0, 8.0, 1.8
OV, EAVE = 0.25, 0.35
X0, X1, Y0, Y1 = -W / 2, W / 2, -D / 2, D / 2
SLOPE = RH / (W / 2)
DOORS = (-W / 3, 0.0, W / 3)
DOCK = 0.9                                             # 荷受けの台の高さ
# 夜に点く窓 {(面, 番号): 灯りの名前}
LIT = {("+y", 1): "warm", ("-x", 4): "warm_dim", ("-x", 2): "warm", ("+x", 5): "warm_dim", ("-y", 1): "warm", ("-y", 5): "warm_dim"}


def build(variant):
    season, n = turns.split(variant)
    P = root("warehouse_prewar")
    if season == "winter":
        winter(P)
    m = V.materials(P, frame=(0.46, 0.41, 0.32), door=(0.225, 0.135, 0.070), stone=(0.52, 0.47, 0.37))
    m["wall"], m["spots"] = V.brick("v_brick", (0.255, 0.128, 0.085), P)
    m["head"] = m["ashlar"]
    k = Kit(P, "store")
    body(P, k, m)
    for face in FACES.values():
        face(P, k, m)
    k.done()
    if season == "winter":
        O.whiten(P, "v_plank", "v_crate", "v_batten", "v_sack", "o_tub", "v_ashlar", "o_slab", "v_lumber")
    return turns.turn(P, n)


def body(P, k, m):
    """基礎・壁・隅石・帯・屋根"""
    box("plinth", X0 - 0.1, X1 + 0.1, Y0 - 0.1, Y1 + 0.1, 0, 0.7, m["ashlar"], parent=P)
    box("wall", X0, X1, Y0, Y1, 0.35, H, m["wall"], parent=P)
    gable("gable", "y", Y0, Y1, X0, X1, H, H + RH, m["wall"], P)
    for side, p, a0, a1 in (("+y", Y1, X0, X1), ("-y", Y0, X0, X1), ("+x", X1, Y0, Y1), ("-x", X0, Y0, Y1)):
        V.spots(k, m["spots"], side, p, a0, a1, 0.9, H - 0.3, 75, 21 + ord(side[0]) + ord(side[1]))
        k.wall(m["ashlar"], side, p, a0, a1, 0.0, 0.12, 5.02, 5.3)
        for a, s in ((a0, 1), (a1, -1)):                # 隅石: 長短を交互に
            for j in range(12):
                z, ln = 0.7 + 0.6 * j, (0.95, 0.55)[j % 2]
                lo, hi = sorted((a - (0.10 if side[1] == "y" else 0.0) * s, a + ln * s))   # 角は ±y の側だけが回り込む
                k.wall(m["ashlar"], side, p, lo, hi, 0.0, 0.10, z, z + 0.52)
    tile = O.shades("v_tile", (0.150, 0.138, 0.128), P, (1.0, 0.92, 1.09, (1.08, 1.0, 0.93), 0.96), rough=0.75, spec=0.22, noise=(2.2, 0.10), noise2=(0.35, 0.08, 0.35, 0.65))
    butt = bmat("v_tilebutt", (0.088, 0.080, 0.074), P, rough=0.85)
    ridge = bmat("v_ridge", (0.235, 0.218, 0.200), P, rough=0.75, spec=0.2, noise=(2, 0.08))
    zr = O.gable("roof", "y", 0.0, W / 2, Y0, Y1, H, SLOPE, OV, EAVE, tile, butt, ridge, m["frame"], P, 4, pitch=0.72, col=0.85, lip=0.12, strip=0.12)
    m["tile"], m["butt"] = tile, butt
    for y in (-3.4, 3.0):
        V.monitor(P, k, m, "y", 0.0, y - 1.8, y + 1.8, 1.0, zr - 0.4, zr + 0.92, tile, butt, 41)


def dock(k, m, s, p, x0, x1, d, seed):
    """荷受けの台: 石の壁・木の縁・上の敷石・x の大きい端の段"""
    q = p + d if s[0] == "+" else p - d
    lo, hi = sorted((p, q))
    k.wall(m["mortar"], s, p, x0, x1, 0.0, d, 0.0, DOCK - 0.12)
    O.stones(k, s, q, x0, x1, 0.02, DOCK - 0.16, m["slab"], seed, row=0.38, gap=0.08)
    O.stones(k, "-x", x0, lo, hi, 0.02, DOCK - 0.16, m["slab"], seed + 2, row=0.38, gap=0.08)
    O.stones(k, "+x", x1, lo, hi, 0.02, DOCK - 0.16, m["slab"], seed + 3, row=0.38, gap=0.08)
    k.wall(m["slab"][0], s, p, x0 - 0.05, x1 + 0.05, 0.0, d - 0.1, DOCK - 0.12, DOCK)
    k.wall(m["batten"], s, p, x0 - 0.1, x1 + 0.1, d - 0.12, d + 0.16, DOCK - 0.28, DOCK + 0.03)
    for j in range(2):
        k.wall(m["slab"][j + 1], s, p, x1 + 0.4 * j, x1 + 0.45 + 0.4 * j, 0.1, d - 0.2, 0.0, DOCK - 0.3 * (j + 1))


def front(P, k, m):
    """妻の表（+y）"""
    s, p = "+y", Y1
    dock(k, m, s, p, -10.2, 9.6, 1.7, 6)
    # 引き戸 3 つ（中央は手前の戸が滑って半分開く）
    for i, a in enumerate(DOORS):
        w, z1 = 3.0, DOCK + 3.25
        k.face(m["head"], s, p, V.arch(a, w + 0.8, DOCK, z1 + 0.62, 0.42), 0.0, 0.07)
        V.sliding_pair(k, m, s, p, a, w, DOCK + 0.03, z1 - 0.1, m["door"], 12 + 3 * i, 0.8 if i == 1 else 0.0, goods=True, tuck=True)
    for c in (-4.0, 4.0):
        O.lantern(k, m, s, p, c, 3.3, "warm" if c < 0 else None)
    # 妻: 荷の口と滑車、両脇の小窓
    k.face(m["head"], s, p, V.arch(0.0, 2.6, 5.3, 8.2, 0.42), 0.0, 0.14)
    k.face(m["void"], s, p, V.arch(0.0, 1.9, 5.45, 7.85, 0.32), 0.0, 0.16)
    k.wall(m["sack"][1], s, p, -0.8, 0.2, 0.0, 0.17, 5.45, 6.1)
    for lo, hi, f in ((-1.95, -1.0, False), (1.0, 1.95, True)):
        V.braced_leaf(k, m, s, p, lo, hi, 5.5, 7.55, m["door"], 25, 0.14, f)
    k.wall(m["batten"], s, p, -1.2, 1.2, 0.0, 0.7, 5.22, 5.45)
    V.hoist(P, k, m, s, p, 0.0, 9.15, 2.5, 3.0, "sacks")
    for i, a in enumerate((-8.0, -4.4, 4.4, 8.0)):
        V.arch_window(k, m, s, p, a, 5.85, 1.1, 1.35, 2, 2, 0.26, head=m["head"], bars=m["iron"], shut=m["door"], lit=LIT.get((s, i)))
    # 台の上の荷と、地面の荷車
    for x, w, h, t in ((-4.7, 1.15, 0.95, 0), (-3.6, 0.95, 0.75, 1)):
        V.crate(P, k, m, x, p + 0.85, DOCK, w, h, t)
    V.sacks(P, m, 3.6, p + 0.85, DOCK, 2, "x", 4)
    for x in (9.0, 8.1):
        O.barrel(P, m, x + 0.1, p + 1.0, 0.42, 1.0, DOCK)
    V.wagon(P, k, m, -6.2, 10.9, "x", 2.8, 1.3, "sacks", 1)
    V.crate(P, k, m, 2.6, 10.2, 0.0, 1.2, 1.0, 2)
    V.crate(P, k, m, 3.9, 10.4, 0.0, 1.0, 0.8, 1)


def eaves(P, k, m, s, p):
    """軒の側の壁（±x）: 持ち送りと石の帯・控え柱と締め金・高窓 4 つ"""
    V.dentils(k, m["wall"], s, p, Y0 + 0.9, Y1 - 0.9, H - 0.75)
    k.wall(m["ashlar"], s, p, Y0 - 0.05, Y1 + 0.05, 0.0, 0.24, H - 0.4, H - 0.16)
    for a in (-3.5, 0.0, 3.5):                          # 控え柱（下が厚い）と石の水切り
        k.wall(m["wall"], s, p, a - 0.42, a + 0.42, 0.0, 0.32, 0.6, H - 0.5)
        k.wall(m["wall"], s, p, a - 0.42, a + 0.42, 0.0, 0.62, 0.6, 3.6)
        k.wall(m["ashlar"], s, p, a - 0.50, a + 0.50, 0.0, 0.70, 3.6, 3.85)
        k.wall(m["ashlar"], s, p, a - 0.50, a + 0.50, 0.0, 0.72, 0.0, 0.75)
        k.face(m["iron"], s, p, [(a, 5.75), (a + 0.36, 6.2), (a, 6.65), (a - 0.36, 6.2)], 0.0, 0.40)   # 締め金
    for i, a in enumerate((-5.15, -1.75, 1.75, 5.15)):
        barred(k, m, s, p, a, 5.75, 1.15, 1.4, i)


def barred(k, m, s, p, a, z, w, h, i):
    """鉄格子と板戸つきの小窓"""
    V.arch_window(k, m, s, p, a, z, w, h, 2, 2, 0.26, head=m["head"], bars=m["iron"], shut=m["door"], lit=LIT.get((s, i)))


def left(P, k, m):
    """左の横（-x）"""
    s, p = "-x", X0
    eaves(P, k, m, s, p)
    for i, a in ((4, -1.75), (5, 5.15)):
        barred(k, m, s, p, a, 2.1, 1.15, 1.5, i)
    V.plank_door(k, m, s, p, 1.75, 1.2, 2.3, mats=m["door"])
    V.bracket_hood(P, k, m, s, p, 1.75, 2.1, 2.95, 0.9, m["tile"], m["gap"])
    k.face(m["head"], s, p, V.arch(-5.15, 2.2, 0.5, 3.55, 0.3), 0.0, 0.07)                 # 塞いだ口（れんがの色違い）
    k.face(m["spots"][0], s, p, V.arch(-5.15, 1.6, 0.7, 3.15, 0.25), 0.0, 0.09)
    for y, r, h in ((-5.9, 0.46, 1.1), (-4.95, 0.46, 1.1)):
        O.barrel(P, m, p - 0.7, y, r, h)
    V.crate(P, k, m, p - 0.7, 4.7, 0.0, 1.05, 0.95, 0)
    V.crate(P, k, m, p - 0.7, 6.0, 0.0, 0.95, 0.75, 1)


def right(P, k, m):
    """右の横（+x）"""
    s, p = "+x", X1
    eaves(P, k, m, s, p)
    for i, a in ((4, -5.15), (5, 1.75)):
        barred(k, m, s, p, a, 2.1, 1.15, 1.5, i)
    V.plank_door(k, m, s, p, -1.75, 1.2, 2.3, mats=m["door"])
    V.bracket_hood(P, k, m, s, p, -1.75, 2.1, 2.95, 0.9, m["tile"], m["gap"])
    V.lumber(P, k, m, p + 0.15, p + 1.2, 4.05, 6.8, 0.0, 4, 9, "y")
    for y, r, h in ((-6.1, 0.46, 1.1), (-5.1, 0.42, 0.95)):
        O.barrel(P, m, p + 0.7, y, r, h)
    V.crate(P, k, m, p + 0.7, 1.75, 0.0, 1.0, 0.85, 2)


def back(P, k, m):
    """裏の妻（-y）"""
    s, p = "-y", Y0
    dock(k, m, s, p, -9.4, -0.5, 1.6, 16)
    for i, a in enumerate((-7.2, -2.7)):
        w, z1 = 2.9, DOCK + 3.0
        k.face(m["head"], s, p, V.arch(a, w + 0.8, DOCK, z1 + 0.45, 0.36), 0.0, 0.07)
        V.sliding_pair(k, m, s, p, a, w, DOCK + 0.03, z1 - 0.1, m["door"], 42 + 3 * i, 0.8 if i == 1 else 0.0, goods=True, tuck=True)
    V.bracket_hood(P, k, m, s, p, -4.95, 9.2, 4.45, 1.45, m["tile"], m["butt"], struts=3)
    V.round_window(k, m, s, p, 0.0, 7.6, 0.8)
    for i, a in enumerate((-8.0, -4.4, 4.4, 8.0)):
        barred(k, m, s, p, a, 5.85, 1.1, 1.35, i)
    for i, a in ((4, 5.0), (5, 8.3)):
        barred(k, m, s, p, a, 2.1, 1.15, 1.5, i)
    V.plank_door(k, m, s, p, 2.0, 1.2, 2.3, mats=m["door"])
    V.bracket_hood(P, k, m, s, p, 2.0, 2.1, 2.95, 0.9, m["tile"], m["gap"])
    O.lantern(k, m, s, p, 3.45, 2.5, "warm")
    V.sacks(P, m, -4.95, p - 0.8, DOCK, 2, "x", 14)
    V.crate(P, k, m, -9.0 + 0.3, p - 0.95, DOCK, 0.95, 0.8, 1)
    V.lumber(P, k, m, 5.0, 9.6, -9.9, -8.1, 0.0, 3, 19)
    V.crate(P, k, m, 10.4, p - 0.8, 0.0, 1.0, 0.85, 0)
    V.wagon(P, k, m, 1.6, -11.0, "x", 2.8, 1.3, "crate", 1)


FACES = {"+y": front, "-x": left, "+x": right, "-y": back}
