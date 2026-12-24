"""ヘリポートの案（#1075）の Blender モデル。MIT License。tools/blender/run.py が読む。

- padA・padB: 1 升の離着陸場（滑走路の扱い）。北の升（乗り場）へつながる形。A = 滑走路と同じアスファルト、B = 乗り場と同じ明るい舗装に青緑の円。
- stop: 隣に置く 1 升の乗り場。南の升（離着陸場）につながる向き 0 だけ。駅の決まり（docs/airport.md）どおり、建物は脇の奥の辺（西）に寄せる。
- 名前の後ろに _snow を付けると雪。飛行機の通る面と線は除雪した色のままで、縁と屋根に雪を残す（docs/airport.md の「舗装の絵」）。
部品と材質は空港の建物（objects/airport/blender/parts_airport.py）。座標はゲームの座標（m）で、升の中心が原点。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "objects", "airport", "blender"))
from common import G, box, light_mat, mat  # noqa: E402
import parts_airport as Q  # noqa: E402
from parts import _make_consistent, bmat, mesh_obj  # noqa: E402

CELL, ORIGIN_Y = 256, 192
VARIANTS = tuple(f"{k}{w}" for k in ("padA", "padB", "stop") for w in ("", "_snow"))
T = Q.T
EDGE = 12.3                              # 離着陸場の舗装の半分の幅（升の端まで 0.9m の草を残す。灯は舗装の上に置く）


def ring_flat(sc, r0, r1, z, m, cx=0.0, cy=0.0, n=72):
    """輪（r0 = 0 なら円）。"""
    if r0 <= 0:
        return Q.flat(sc, [(cx + r1 * math.cos(2 * math.pi * i / n), cy + r1 * math.sin(2 * math.pi * i / n)) for i in range(n)], z, m, "disc")
    v = [G(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z) for r in (r0, r1) for i in range(n)]
    o = mesh_obj("ring", v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], sc.M[m], sc.G)
    if o.data.polygons[0].normal.z < 0:
        o.data.flip_normals()
    return o


def letter_h(sc, z, m, half=2.9, wide=2.05, w=0.85):
    """H の字（縦の棒は南北）。線は 5px ほどの太さ。"""
    for x in (-wide, wide):
        Q.rect(sc, x - w / 2, x + w / 2, -half, half, z, m, "h")
    Q.rect(sc, -wide + w / 2, wide - w / 2, -w / 2, w / 2, z, m, "h")      # 縦の棒と重ねない（同じ高さの面が重なると黒い点が出る）


def edge_light(sc, x, y, key="edge_lamp"):
    """縁の低い灯（高さ 0.5m。台と灯の頭）。"""
    sc.C(x, y, 0.10, 0.30, 0.20, "z", "steel", verts=12, name="ltbase")
    sc.C(x, y, 0.36, 0.20, 0.34, "z", key, verts=12, name="lthead")


def bank(sc, x0, x1, y0, y1, th=0.34, seed=0.0):
    """舗装の縁に寄せた雪の帯。"""
    Q.snow_sheet(sc, "bank", x1 - x0, y1 - y0, lambda u, v, h: (x0 + u, y0 + v, 0.03 + h), th, edge=0.45, wave=0.5, dip=0.1, step=0.2, k=1.2)


def pad(sc, plan):
    dark = plan == "A"
    M = sc.M
    if dark:
        M["surface"] = bmat("hp_asphalt", (0.092, 0.092, 0.092), sc.P, rough=0.95, spec=0.12, noise=(1.6, 0.10), noise2=(0.15, 0.03, 0.35, 0.65))
        M["seam"] = mat("hp_seam", (0.062, 0.062, 0.063), rough=0.95, spec=0.1)
        M["inner"] = bmat("hp_inner", (0.120, 0.120, 0.120), sc.P, rough=0.95, spec=0.12, noise=(1.6, 0.08))
    else:
        M["surface"], M["seam"] = M["pave"], M["pavejoint"]
        M["inner"] = bmat("hp_teal", (0.045, 0.165, 0.150), sc.P, rough=0.9, spec=0.12, noise=(1.2, 0.05))
    M["paint"] = mat("hp_white", (0.74, 0.74, 0.72), rough=0.8)
    M["gold"] = mat("hp_gold", (0.76, 0.50, 0.03), rough=0.8)
    M["edge_lamp"] = light_mat(mat("hp_lamp", (0.62, 0.60, 0.50), rough=0.4), "lamp")
    Q.rect(sc, -EDGE, EDGE, -EDGE, EDGE, 0.0, "surface")
    a, b = Q.uv(0.30), Q.uv(0.70)
    Q.rect(sc, a, b, -T, -EDGE, 0.0, "surface")                       # 北の升へのつなぎ
    for c in (-3.87, 3.87):                                           # 舗装の継ぎ目
        Q.rect(sc, c - 0.09, c + 0.09, -EDGE, EDGE, 0.008, "seam")
        Q.rect(sc, -EDGE, EDGE, c - 0.09, c + 0.09, 0.012, "seam")
    LO, LI = EDGE - 1.0, EDGE - 1.5
    for x0, x1, y0, y1 in ((-LO, LO, LI, LO), (-LO, a, -LO, -LI), (b, LO, -LO, -LI), (-LO, -LI, -LI, LI), (LI, LO, -LI, LI)):
        Q.rect(sc, x0, x1, y0, y1, 0.020, "paint", "border")          # 外の縁の白い線（つなぎの所は切る）
    ring_flat(sc, 0.0, 8.3, 0.028, "inner")
    ring_flat(sc, 7.7, 8.5, 0.036, "paint")
    ring_flat(sc, 4.75, 5.3, 0.044, "gold")
    letter_h(sc, 0.052, "paint")
    Q.rect(sc, -0.42, 0.42, -T, -8.5, 0.044, "gold", "lead")          # 乗り場への誘導線
    q = EDGE - 0.48
    for x, y in ((-q, q), (0, q), (q, q), (-q, 0), (q, 0), (-q, -q), (q, -q)):      # 縁の灯（つなぎのある北の真ん中は空ける）
        edge_light(sc, x, y)
    if sc.winter:
        bank(sc, -EDGE - 0.6, EDGE + 0.6, EDGE - 0.35, EDGE + 0.75)
        bank(sc, EDGE - 0.35, EDGE + 0.75, -EDGE - 0.4, EDGE + 0.4)
        bank(sc, -EDGE - 0.75, -EDGE + 0.35, -EDGE - 0.4, EDGE + 0.4)
        bank(sc, -EDGE - 0.4, a - 0.2, -EDGE - 0.75, -EDGE + 0.35)
        bank(sc, b + 0.2, EDGE + 0.4, -EDGE - 0.75, -EDGE + 0.35)


# ---------- 乗り場 ----------
X0, X1, Y0, Y1 = -12.7, -8.9, -0.6, 9.4   # 待合の小屋（奥行き 3.8m・長さ 10m）
SOCK = (-10.9, -9.6, 7.4)                 # 吹き流しの柱 (x, y, 高さ)


def zt(x):
    """屋根の上面（奥が低く、乗り場の側へゆるく上がる。空港の駅と同じ系統）。"""
    t = (x - X0) / (X1 + 1.5 - X0)
    return 3.35 + 0.95 * t ** 1.4


def hut(sc):
    B, pc, M = sc.B, sc.pc, sc.M
    M["lit_front"] = light_mat(M["glass"], "window")
    M["lit_door"] = light_mat(M["glass_hi"], "window")
    B(X0 - 0.05, X1 + 0.35, Y0 - 0.15, Y1 + 0.15, 0, 0.22, "conc", name="plinth")
    xs = [X0 - 0.3 + (X1 + 1.6 - X0 + 0.3) * i / 12 for i in range(13)]
    top = [(x, zt(max(x, X0))) for x in xs]
    wall = [(X0, 0.2), (X1 - 0.12, 0.2), (X1 - 0.12, zt(X1) - 0.25)] + [(x, z - 0.25) for x, z in reversed(top) if X0 < x < X1 - 0.12] + [(X0, zt(X0) - 0.25)]
    Q.extrude_xz(sc, "hall", wall, Y0, Y1, "offwhite")
    Q.extrude_xz(sc, "roof", [(x, z - 0.24) for x, z in top] + list(reversed(top)), Y0 - 0.45, Y1 + 0.45, "silver")
    if not sc.winter:
        for k in range(7):
            y = Y0 + 0.35 + k * 1.55
            Q.extrude_xz(sc, "rib", [(x, z - 0.02) for x, z in top] + [(x, z + 0.07) for x, z in reversed(top)], y - 0.13, y + 0.13, "rib")
    ex, ez = top[-1]
    pc(ex - 0.02, ex + 0.16, Y0 - 0.48, Y1 + 0.48, ez - 0.42, ez + 0.08, name="fascia")              # 屋根の前の縁 = 色1
    sc.company(Q.extrude_xz(sc, "gable", [(x, z - 0.42) for x, z in top] + [(x, z + 0.08) for x, z in reversed(top)], Y1 + 0.45, Y1 + 0.58, "under"), faces=("+y",))
    gz = zt(X1) - 0.30
    B(X1 - 0.12, X1 - 0.02, Y0 + 0.2, Y1 - 0.2, 0.95, gz - 0.95, "lit_front", name="glass")
    B(X1 - 0.12, X1 - 0.02, Y0 + 0.2, Y1 - 0.2, gz - 0.95, gz - 0.10, "glass_hi", name="glasstop")       # 上の段は光らせず、空を映す（昼に灰色一色で平らに見えない）
    B(X1 - 0.12, X1 + 0.04, Y0 + 0.2, Y1 - 0.2, gz - 1.02, gz - 0.86, "white", name="transom")
    B(X1 - 0.12, X1 + 0.02, Y0 + 0.2, Y1 - 0.2, 0.22, 0.95, "silver2", name="sill")
    for k in range(7):
        y = Y0 + 0.2 + k * (Y1 - Y0 - 0.4) / 6
        B(X1 - 0.12, X1 + 0.08, y - 0.12, y + 0.12, 0.2, gz, "white", name="mullion")
    B(X1 - 0.12, X1 + 0.07, Y0 + 0.1, Y1 - 0.1, gz - 0.12, gz + 0.05, "white", name="head")
    yd = Y0 + 0.2 + 2.5 * (Y1 - Y0 - 0.4) / 6                                                       # 出入口（ガラスの戸 2 枚）
    B(X1 - 0.05, X1 + 0.16, yd - 0.95, yd + 0.95, 0.2, 2.72, "silver", name="doorframe")
    B(X1 + 0.10, X1 + 0.20, yd - 0.76, yd - 0.07, 0.26, 2.5, "lit_door", name="door1")
    B(X1 + 0.10, X1 + 0.20, yd + 0.07, yd + 0.76, 0.26, 2.5, "lit_door", name="door2")
    pc(X1 + 0.02, X1 + 0.95, yd - 1.25, yd + 1.25, 2.72, 2.98, sub=True, shift=-2, name="canopy")    # 戸の上の小さいひさし = 色2
    for y in (Y0 + 1.6, Y1 - 1.6):                                                                  # 屋根を受ける柱
        B(X1 + 1.0, X1 + 1.22, y - 0.11, y + 0.11, 0, zt(X1 + 1.1) - 0.22, "white", name="post")
    # 南の妻: 色1 の板に白い H
    pc(X0 + 0.45, X1 - 0.55, Y1, Y1 + 0.13, 0.75, 2.95, faces=("+y",), base="offwhite", name="sign")
    cx = (X0 + X1) / 2 - 0.05
    for x in (cx - 0.62, cx + 0.62):
        B(x - 0.17, x + 0.17, Y1 + 0.10, Y1 + 0.19, 1.05, 2.65, "white", name="signH")
    B(cx - 0.62, cx + 0.62, Y1 + 0.10, Y1 + 0.19, 1.68, 2.02, "white", name="signH")
    # 屋根の設備
    zb = zt(X0 + 1.2)
    B(X0 + 0.5, X0 + 1.7, Y0 + 1.0, Y0 + 2.6, zb - 0.1, zb + 0.75, "coping", bevel=0.05, name="ac")
    sc.C(X0 + 1.1, Y0 + 1.8, zb + 0.76, 0.42, 0.05, "z", "dark", name="acfan")
    sc.cap(X0 + 0.5, X0 + 1.7, Y0 + 1.0, Y0 + 2.6, zb + 0.76, 0.16)
    # 腰掛け
    B(X1 + 0.35, X1 + 0.85, Y1 - 2.9, Y1 - 0.5, 0.42, 0.56, "wood", name="bench")
    for y in (Y1 - 2.6, Y1 - 0.8):
        B(X1 + 0.42, X1 + 0.78, y - 0.08, y + 0.08, 0.0, 0.42, "steel", name="benchleg")
    Q.snow_sheet(sc, "sn_roof", xs[-1] - xs[0] - 0.12, Y1 - Y0 + 0.8, lambda u, v, h: (xs[0] + u, Y0 - 0.4 + v, zt(max(xs[0] + u, X0)) + h), 0.26, edge=0.45, wave=0.3, dip=0.06)


def windsock(sc):
    """吹き流し: 白い柱、輪、橙と白の 5 段の筒（風は北西から。画面の右へなびく）。根元に白い円。"""
    x, y, h = SOCK
    sc.M["sock_o"] = mat("hp_orange", (0.80, 0.20, 0.025), rough=0.8)
    sc.M["sock_w"] = mat("hp_sockw", (0.80, 0.80, 0.78), rough=0.8)
    sc.C(x, y, 0.15, 0.55, 0.3, "z", "conc", name="sockfoot")
    sc.C(x, y, h / 2, 0.13, h, "z", "white", verts=12, name="sockpole")
    d = (math.cos(math.radians(-20)), math.sin(math.radians(-20)))     # 東やや北へ
    n = 5
    ln = 3.9

    def ringpts(t):
        r = 0.62 - 0.30 * t
        cx, cy, cz = x + d[0] * (0.25 + ln * t), y + d[1] * (0.25 + ln * t), h - 0.45 - 0.75 * t * t
        return [(cx - d[1] * r * math.cos(a), cy + d[0] * r * math.cos(a), cz + r * math.sin(a)) for a in (2 * math.pi * k / 18 for k in range(18))]
    for i in range(n):
        a, b = ringpts(i / n), ringpts((i + 1) / n)
        v = [G(*p) for p in a + b]
        f = [(k, (k + 1) % 18, 18 + (k + 1) % 18, 18 + k) for k in range(18)] + [tuple(range(18)), tuple(reversed(range(18, 36)))]
        o = mesh_obj(f"sock{i}", v, f, sc.M["sock_o" if i % 2 == 0 else "sock_w"], sc.P)
        _make_consistent(o)
    sc.M["beacon"] = light_mat(mat("hp_red", (0.40, 0.035, 0.03), rough=0.5), "tail")
    sc.C(x, y, h + 0.16, 0.22, 0.34, "z", "beacon", verts=12, name="beacon")


def flood(sc, x, y, h=6.6):
    """照明の柱（灯具 2 つが乗り場を向く）。"""
    sc.M["flood"] = light_mat(sc.M["lamp"], "lamp")
    sc.B(x - 0.4, x + 0.4, y - 0.4, y + 0.4, 0, 0.35, "conc", name="floodfoot")
    sc.C(x, y, h / 2, 0.14, h, "z", "steel_lt", verts=12, name="floodpole")
    sc.B(x - 0.12, x + 0.12, y - 1.15, y + 1.15, h - 0.12, h + 0.10, "steel_lt", name="floodbar")
    for s in (-0.75, 0.75):
        sc.B(x - 0.10, x + 0.42, y + s - 0.36, y + s + 0.36, h - 0.42, h + 0.16, "steel", name="floodcase")
        sc.B(x + 0.40, x + 0.46, y + s - 0.27, y + s + 0.27, h - 0.34, h + 0.06, "flood", name="floodface")
        sc.cap(x - 0.08, x + 0.40, y + s - 0.34, y + s + 0.34, h + 0.16, 0.14)


def stop(sc):
    M = sc.M
    M["edge_lamp"] = light_mat(mat("hp_lamp", (0.62, 0.60, 0.50), rough=0.4), "lamp")
    M["paint"] = mat("hp_white", (0.74, 0.74, 0.72), rough=0.8)
    M["walk"] = mat("hp_walk", (0.50, 0.30, 0.17), rough=0.9, noise=(2.0, 0.05))
    Q.rect(sc, -T, T, -T, T, 0.0, "pave", "pave")
    for t in (1 / 3, 2 / 3):
        Q.rect(sc, Q.uv(t) - 0.1, Q.uv(t) + 0.1, -T, T, 0.008, "pavejoint")
        Q.rect(sc, -T, T, Q.uv(t) - 0.1, Q.uv(t) + 0.1, 0.014, "pavejoint")
    # 停まる円（中心 = 機体の基準点。北へ向かう機体は升の真ん中で止まる）と、南の升からの誘導線
    ring_flat(sc, 5.0, 5.6, 0.022, "yellow", cy=0.0)
    ring_flat(sc, 0.0, 0.75, 0.022, "yellow")
    Q.rect(sc, -0.42, 0.42, 5.58, T, 0.030, "yellow", "lead")
    Q.rect(sc, X1 + 0.4, X1 + 1.75, Y0 - 0.1, Y1 + 0.1, 0.030, "walk", "walkway")                    # 小屋の前の歩く所
    for k in range(4):                                                                             # 乗り場への横断の印
        Q.rect(sc, X1 + 2.15 + k * 0.0, X1 + 3.3, Y0 + 2.9 + k * 0.95, Y0 + 3.4 + k * 0.95, 0.022, "paint", "zebra")
    hut(sc)
    windsock(sc)
    flood(sc, -11.6, 11.7)
    # 赤い消火の箱・予備の荷車
    sc.B(-9.7, -8.7, -3.1, -1.9, 0, 1.25, "red", bevel=0.04, name="firebox")
    sc.B(-8.72, -8.66, -2.85, -2.15, 0.35, 0.95, "white", name="firemark")
    sc.cap(-9.7, -8.7, -3.1, -1.9, 1.25, 0.15)
    Q.bag_cart(sc, -11.0, -4.6)
    for x, y in ((12.3, -12.3), (12.3, 0.0), (12.3, 12.3), (0.0, -12.3), (6.2, -12.3)):
        edge_light(sc, x, y)
    if sc.winter:
        bank(sc, -T + 0.1, T - 0.1, -T + 0.1, -T + 1.5, 0.42)
        bank(sc, T - 1.4, T - 0.1, -T + 0.4, T - 0.3, 0.42)
        bank(sc, -T + 0.1, X0 - 0.05, -T + 0.4, T - 0.3, 0.4)


def build(variant):
    kind, _, snow = variant.partition("_")
    sc = Q.Site("a0w" if snow else "a0", Q.PLACE_OPEN, (0.045, 0.115, 0.26))
    if kind == "stop":
        stop(sc)
    else:
        pad(sc, kind[-1])
    return sc.finish()
