"""線路の車庫 案 B（#944）: 煉瓦の機関庫。高い身廊と両脇の低い屋根、棟の煙出し、裏の角に給水塔。会社の色は給水塔のおけ・入口の開き戸・軒の帯。MIT License。"""
import math

from parts_depot import (CELL, E, FOOT, ORIGIN_Y, VARIANTS, Depot, arched_window, ellipse, extrude_xz, extrude_yz, mat, slope_roof)  # noqa: F401
from common import player_zone

W, T = 12.70, 0.42
N = 6.6                            # 身廊の半幅
ZA, ZB, ZC, ZR = 5.1, 7.6, 9.75, 11.95   # 脇の軒・脇の屋根の上の端・身廊の軒・棟
DW, DH = 8.0, 7.6
YT = -5.9                          # 脇（+x の側）の奥の端。ここから奥は給水塔の置き場


def outline(right=True, up=0.35):
    """妻の輪郭。right = +x の側の脇があるか。up = 屋根の面より上へ出す量（手前の妻は 0.35、奥の妻は 0）。"""
    return [(-W, FOOT)] + ([(W, FOOT), (W, ZA + up), (N, ZB + up)] if right else [(N, FOOT)]) + [
        (N, ZC + up), (0, ZR + up), (-N, ZC + up), (-N, ZB + up), (-W, ZA + up)]


def rake(sc, side, p, pts, d0, d1, w, m, name):
    """折れ線 pts（x, z）に沿う、幅 w の帯（妻の笠石）。上の縁が pts。"""
    low = [(x, z - w) for x, z in pts]
    poly = pts + list(reversed(low))
    if side == "+y":
        return extrude_xz(sc, name, poly, p + d0, p + d1, m)
    return extrude_xz(sc, name, poly, p - d1, p - d0, m)


def gable_dress(sc, side, p, right):
    """妻の飾り: 笠石・腰の石・角の柱。right = +x の側の壁の端。"""
    on = sc.on
    on(side, p, -W - 0.02, right + 0.02, -0.02, 0.36, FOOT, 0.75, "stone", "plinth")
    for x in (-W + 0.45, -N, N) + ((right - 0.45,) if right > N + 0.1 else ()):
        top = ZA - 0.1 if abs(x) > N + 0.1 else ZC - 0.2
        on(side, p, x - 0.45, x + 0.45, 0.0, 0.26, 0.3, top, "brick", "buttress")
        on(side, p, x - 0.55, x + 0.55, 0.0, 0.36, top - 0.02, top + 0.32, "stone", "buttresscap")
    top = [(-W - 0.25, ZA + 0.45), (-N - 0.02, ZB + 0.52)]
    rake(sc, side, p, top, -T - 0.05, 0.22, 0.42, "stone", "rakelow")
    if right > N + 0.1:
        rake(sc, side, p, [(N + 0.02, ZB + 0.52), (W + 0.25, ZA + 0.45)], -T - 0.05, 0.22, 0.42, "stone", "rakelow")
    rake(sc, side, p, [(-N - 0.35, ZC + 0.33), (0, ZR + 0.62), (N + 0.35, ZC + 0.33)], -T - 0.05, 0.24, 0.45, "stone", "rake")


def build(variant):
    sc = Depot(variant)
    B, M = sc.B, sc.M
    sc.door_half, sc.door_h = DW / 2, DH
    M["tankpc"] = player_zone(mat("b_tank", (0.20, 0.20, 0.20), rough=0.5), step=4, shade="screen", k=1.6)

    # ---- 床と中 ----
    sc.floor(m="slab")
    sc.pit(-4.45, -2.0, 11.9)
    for x, y, rx, ry, k in ((-6.6, 10.4, 1.0, 0.7, 0.3), (-8.4, 7.2, 1.0, 0.7, 1.4), (-6.0, 5.2, 0.6, 0.9, 2.2)):
        sc.stain(x, y, rx, ry, k=k)
    M["inner"], M["dado"] = M["inner"], M["brick"]
    sc.inside(ZA, windows=False, crane=False, power=7.0, back=N - T - 0.02)
    sc.wheelset(-6.9, 9.4, "y")
    sc.wheelset(-6.9, 7.0, "y")
    sc.drums(-9.4, 9.0, ("iron", "rust", "iron"))
    sc.at("far")
    if sc.near:                             # 奥の妻の内側（上の方）
        extrude_xz(sc, "innergable", [(-W + T, ZA), (N, ZA), (N, ZC), (0, ZR), (-N, ZC), (-N, ZB)], -12.3, -12.2, "inner")
        for x in (-2.6, 2.6):
            arched_window(sc, "+y", -12.2, x, 5.2, 2.4, 2.4)

    # ---- 壁 ----
    B(-W, -W + T, -W + T, W - T, FOOT, ZA, "brick", name="wallfar")
    sc.at("near")
    B(W - T, W, YT, W - T - 0.02, 0.3, ZA, "brick", name="wallnear")
    B(N, W - T - 0.01, YT, YT + T, -0.02, ZA, "brick", name="aisleend")       # 脇の奥の端の壁（-y を向く）
    extrude_xz(sc, "aislegable", [(N, ZA), (W - 0.02, ZA), (N, ZB)], YT + 0.02, YT + T, "brick")
    B(N - T, N, -W + T + 0.02, YT + T, -0.02, ZC, "brick", name="wallyard")    # 給水塔の置き場に面した身廊の壁
    side_dress(sc)
    B(N - T, N, YT + T, W - T - 0.02, ZB - 0.6, ZC, "brick", name="clerestory")
    B(-N, -N + T, -W + T, W - T, ZB - 0.6, ZC, "brick", name="clerestoryfar")
    n = 9
    for k in range(n):                      # 高窓
        y = -W + (k + 0.5) * 2 * W / n
        sc.on("+x", N, y - 1.0, y + 1.0, -0.02, 0.05, ZB + 0.32, ZC - 0.72, "glass_hi" if k % 4 else "sky", "clereglass")
        sc.on("+x", N, y - 0.06, y + 0.06, 0.0, 0.10, ZB + 0.30, ZC - 0.70, "coping", "clerebar")
        sc.on("+x", N, y - 1.12, y + 1.12, 0.0, 0.12, ZB + 0.14, ZB + 0.32, "stone", "cleresill")

    # ---- 妻 ----
    sc.at("back")
    extrude_xz(sc, "wallback", outline(False, -0.1 if sc.near else 0.35), -W, -W + T, "brick")
    if not sc.near:
        gable_dress(sc, "-y", -W, N)
        for x, z, w, h in ((-9.7, 1.7, 2.3, 1.5), (-3.4, 2.2, 2.5, 3.4), (3.4, 2.2, 2.5, 3.4)):
            arched_window(sc, "-y", -W, x, z, w, h)
        sc.door("-y", -W - 0.02, 0.0, 1.8, 3.0, leaf="green")
        sc.lamp("-y", -W, 0.0, 3.9)
        roundel(sc, "-y", -W, 0, 8.9)
        sc.pc(-N + 0.5, N - 0.5, -W - 0.22, -W - 0.02, 7.15, 7.75, faces=("-y",), base="under", name="beltpc")
    sc.at("entry")
    entry(sc)

    # ---- 屋根 ----
    sc.at("near")
    ya, yb = -W + T + 0.05, W - T - 0.05
    slope_roof(sc, "aisle", W + 0.32, ZA - 0.02, N, ZB, YT - 0.25, yb, "slate")
    slope_roof(sc, "aislefar", -W - 0.32, ZA - 0.02, -N, ZB, ya, yb, "slate")
    slope_roof(sc, "nave", N + 0.45, ZC - 0.10, 0, ZR, ya, yb, "slate")
    slope_roof(sc, "navefar", -N - 0.45, ZC - 0.10, 0, ZR, ya, yb, "slate")
    sc.pc(W + 0.22, W + 0.42, YT - 0.262, yb + 0.012, ZA - 0.62, ZA - 0.02, faces=("+x",), base="under", name="eavepc")
    sc.pc(N + 0.35, N + 0.55, ya - 0.012, yb + 0.012, ZC - 0.60, ZC - 0.10, faces=("+x",), base="under", name="navepc")
    for y in (-3.3, 1.2, 5.7, 10.2) if not sc.winter else ():
        skylight(sc, y)
    monitor(sc)
    # 奥の妻の笠石（屋根の端に細く見える）。身廊と脇は別の帯にする（1 本の折れ線にすると、縦の段の所で面が三角に張られる）
    side, p = ("-y", -W) if sc.near else ("+y", W)
    lines = [[(-N - 0.02, ZC + 0.12), (0, ZR + 0.12), (N + 0.02, ZC + 0.12)], [(-W, ZA + 0.12), (-N - 0.03, ZB + 0.12)]]
    if not sc.near:
        lines.append([(N + 0.03, ZB + 0.12), (W, ZA + 0.12)])
        B(N - T, N + 0.05, W - T - 0.04, W + 0.03, ZB - 0.3, ZC, "stone", name="clereend")      # 高窓の列の奥の端（奥の絵の壁の切り口を隠す）
    for far in lines:
        rake(sc, side, p, far, -T - 0.03, 0.04, 0.5, "stone", "rakefar")
    yard(sc)
    return sc.finish()


def side_dress(sc):
    """+x の壁: 半円の頭の窓・控え柱・腰の石。"""
    p, y0, y1 = W, YT, W
    sc.on("+x", p, y0, y1 + 0.35, -0.02, 0.36, FOOT, 0.76, "stone", "plinth")
    n = 4
    step = (y1 - y0) / n
    for i in range(n + 1):
        a = min(y1 - 0.45, max(y0 + 0.45, y0 + i * step))
        sc.on("+x", p, a - 0.40, a + 0.40, 0.0, 0.26, 0.3, ZA - 1.0, "brick", "buttress")
        sc.on("+x", p, a - 0.50, a + 0.50, 0.0, 0.36, ZA - 1.02, ZA - 0.72, "stone", "buttresscap")
        if i < n:
            c = y0 + (i + 0.5) * step
            if i == 1:
                sc.door("+x", p, c, 1.7, 2.75, leaf="green")
                sc.lamp("+x", p, c, 3.6)
            else:
                arched_window(sc, "+x", p, c, 1.55, 2.3, 1.25)


def roundel(sc, side, p, x, z, r=1.25):
    """妻の丸い板（会社の色の補助色。車輪の印）。"""
    y = p + 0.12 if side == "+y" else p - 0.12
    s = 1 if side == "+y" else -1
    sc.C(x, y, z, r, 0.28, "y", "stone", verts=32, name="roundrim")
    sc.company(sc.C(x, y + 0.05 * s, z, r - 0.24, 0.28, "y", "under", verts=32, name="round"), sub=True, faces=(side,))
    sc.C(x, y + 0.08 * s, z, 0.68, 0.28, "y", "iron", verts=24, name="roundwheel")
    sc.C(x, y + 0.11 * s, z, 0.42, 0.28, "y", "coping", verts=20, name="roundhub")
    sc.C(x, y + 0.14 * s, z, 0.17, 0.28, "y", "iron", verts=12, name="roundaxle")


def entry(sc):
    pts = [(-W, FOOT), (-DW / 2, FOOT), (-DW / 2, DH), (DW / 2, DH), (DW / 2, FOOT)] + outline(up=0.35 if sc.near else -0.1)[1:]
    extrude_xz(sc, "entrywall", pts, W - T, W, "brick")
    if not sc.near:
        return
    p, h = W, DW / 2
    # 腰の石は口をよける
    for s in (-1, 1):
        a, b = sorted((s * (h + 0.5), s * (W + 0.02)))
        sc.on("+y", p, a, b, -0.02, 0.36, FOOT, 0.75, "stone", "plinth")
        for x, top in ((W - 0.45, ZA - 0.1), (N + 0.18, ZC - 1.4)):
            a, b = s * x - 0.45, s * x + 0.45
            sc.on("+y", p, a, b, 0.0, 0.26, 0.3, top, "brick", "buttress")
            sc.on("+y", p, a - 0.1, b + 0.1, 0.0, 0.36, top - 0.02, top + 0.32, "stone", "buttresscap")
        a, b = sorted((s * (h - 0.012), s * (h + 0.50)))
        sc.on("+y", p, a, b, -0.34, 0.30, FOOT, DH - 0.012, "stone", "jamb")
        arched_window(sc, "+y", p, s * 9.55, 1.7, 2.3, 1.45)
        # 外へ開いて壁に付けた開き戸（会社の色の板・黒い帯金・小窓）
        a, b = sorted((s * (h + 0.55), s * (h + 2.0)))
        sc.on("+y", p, a, b, 0.28, 0.42, 0.25, DH - 0.35, "iron", "leafframe")
        sc.pc(a + 0.14, b - 0.14, p + 0.34, p + 0.47, 0.42, 5.0, faces=("+y",), base="under", name="leafpc")
        sc.on("+y", p, a + 0.16, b - 0.16, 0.34, 0.46, 5.25, DH - 0.55, "glass_hi", "leafglass")
        for z in (1.5, 3.7):
            sc.on("+y", p, a - 0.012, b + 0.012, 0.40, 0.495, z, z + 0.24, "iron", "strap")
    # 口の上の扇の窓と石の輪
    rx, rz = h + 0.05, 1.75
    ring = ellipse(0, DH, rx + 0.45, rz + 0.42, 0, math.pi, 28)
    extrude_xz(sc, "fanrim", [(rx + 0.45, DH + 0.012)] + ring + [(-rx - 0.45, DH + 0.012)], p - 0.05, p + 0.26, "stone")
    extrude_xz(sc, "fanglass", [(rx, DH + 0.22)] + ellipse(0, DH + 0.22, rx - 0.1, rz - 0.25, 0, math.pi, 28) + [(-rx, DH + 0.22)], p, p + 0.30, "glass_hi")
    for k in range(1, 6):
        t = math.pi * k / 6
        x, z = (rx - 0.15) * math.cos(t), DH + 0.22 + (rz - 0.28) * math.sin(t)
        extrude_xz(sc, "fanbar", [(-0.10, DH + 0.2), (0.10, DH + 0.2), (x + 0.07, z), (x - 0.07, z)], p + 0.02, p + 0.33 + 0.008 * k, "iron")
    sc.on("+y", p, -h - 0.5, h + 0.5, -0.30, 0.42, DH, DH + 0.26, "iron", "lintel")
    gx = [(-W - 0.25, ZA + 0.45), (-N - 0.02, ZB + 0.52)]
    rake(sc, "+y", p, gx, -T - 0.05, 0.22, 0.42, "stone", "rakelow")
    rake(sc, "+y", p, [(-a, b) for a, b in reversed(gx)], -T - 0.05, 0.22, 0.42, "stone", "rakelow")
    rake(sc, "+y", p, [(-N - 0.35, ZC + 0.33), (0, ZR + 0.62), (N + 0.35, ZC + 0.33)], -T - 0.05, 0.24, 0.45, "stone", "rake")
    for s in (-1, 1):
        sc.lamp("+y", p, s * 9.55, 5.0)
    if sc.winter:
        rake(sc, "+y", p, [(-N - 0.30, ZC + 0.53), (0, ZR + 0.80), (N + 0.30, ZC + 0.53)], -T, 0.20, 0.18, "snow", "sn")


def skylight(sc, y, w=1.9):
    """身廊の屋根の明かり取り（斜面に沿った板）。"""
    x0, z0, x1, z1 = N + 0.45, ZC - 0.10, 0.0, ZR
    a, b = 0.24, 0.62

    def pt(t, n):
        dx, dz = x1 - x0, z1 - z0
        ln = math.hypot(dx, dz)
        return x0 + dx * t + n * dz / ln, z0 + dz * t - n * dx / ln
    for nm, m, g, n1 in (("skyframe", "steel_lt", 0.0, 0.20), ("skylight", "sky", 0.02, 0.28)):
        f = 0.14 if nm == "skylight" else 0
        extrude_xz(sc, nm, [pt(a + g, 0), pt(b - g, 0), pt(b - g, n1), pt(a + g, n1)], y - w / 2 + f, y + w / 2 - f, m)


def monitor(sc):
    """棟の煙出し（がらりの付いた細長い小屋根）。"""
    B = sc.B
    x, y0, y1, z0, z1 = 1.35, -9.4, 9.4, ZR - 0.75, ZR + 0.80
    B(-x, x, y0, y1, z0, z1, "iron", name="monitor")
    n = 10
    for i in range(n):
        a = y0 + (y1 - y0) * (i + 0.5) / n
        for k in range(2):
            sc.on("+x", x, a - 0.78, a + 0.78, 0.0, 0.14, ZR - 0.14 + k * 0.44, ZR + 0.08 + k * 0.44, "steel_lt", "louvre")
    for k in range(2):
        sc.on("+y", y1, -1.1, 1.1, 0.0, 0.14, ZR - 0.05 + k * 0.40, ZR + 0.17 + k * 0.40, "steel_lt", "louvre")
        sc.on("-y", y0, -1.1, 1.1, 0.0, 0.14, ZR - 0.05 + k * 0.40, ZR + 0.17 + k * 0.40, "steel_lt", "louvre")
    top = z1 + 0.52
    extrude_xz(sc, "monroof", [(-x - 0.42, z1 - 0.06), (x + 0.42, z1 - 0.06), (x + 0.42, z1 + 0.10), (0, top), (-x - 0.42, z1 + 0.10)], y0 - 0.4, y1 + 0.4, "slate")
    if sc.winter:
        extrude_xz(sc, "monsnow", [(-x - 0.36, z1 + 0.12), (0, top + 0.01), (x + 0.36, z1 + 0.12), (x + 0.36, z1 + 0.30), (0, top + 0.20), (-x - 0.36, z1 + 0.30)], y0 - 0.32, y1 + 0.32, "snow")


def yard(sc):
    """裏の角: 石炭がらの地面、給水塔、枕木の山。"""
    B, C = sc.B, sc.C
    sc.plane(N, E, -E, YT, 0.03, "snow" if sc.winter else "sand", "yard")
    cx, cy, r, z0, z1 = 9.95, -9.6, 2.75, 7.0, 10.3
    for sx in (-1, 1):
        for sy in (-1, 1):
            B(cx + sx * 1.75 - 0.2, cx + sx * 1.75 + 0.2, cy + sy * 1.75 - 0.2, cy + sy * 1.75 + 0.2, 0.0, z0 - 0.35, "iron", name="leg")
            B(cx + sx * 1.75 - 0.42, cx + sx * 1.75 + 0.42, cy + sy * 1.75 - 0.42, cy + sy * 1.75 + 0.42, 0.0, 0.5, "stone", name="legfoot")
    for z in (2.6, 4.9):
        for s in (-1, 1):
            B(cx - 1.75, cx + 1.75, cy + s * 1.75 - 0.12, cy + s * 1.75 + 0.12, z, z + 0.24, "iron", name="brace")
            B(cx + s * 1.75 - 0.12, cx + s * 1.75 + 0.12, cy - 1.75, cy + 1.75, z + 0.01, z + 0.25, "iron", name="brace")
    C(cx, cy, z0 / 2, 0.42, z0, "z", "steel_lt", verts=14, name="riser")
    B(cx - 2.35, cx + 2.35, cy - 2.35, cy + 2.35, z0 - 0.38, z0 - 0.02, "iron", name="deck")
    C(cx, cy, (z0 + z1) / 2, r, z1 - z0, "z", "tankpc", verts=40, name="tank")
    for z in (z0 + 0.12, z1 - 0.12):
        C(cx, cy, z, r + 0.09, 0.26, "z", "iron", verts=40, name="hoop")
    cone(sc, cx, cy, z1, r + 0.32, 1.15, "slate", "tankroof")
    C(cx, cy, z1 + 1.2, 0.28, 0.4, "z", "stone", verts=12, name="finial")
    if sc.winter:
        cone(sc, cx, cy, z1 + 0.13, r + 0.22, 1.12, "snow", "tanksnow")


def cone(sc, x, y, z, r, h, m, name, n=40):
    from parts_depot import G, _make_consistent, mesh_obj
    v = [G(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z) for i in range(n)] + [G(x, y, z + h)]
    o = mesh_obj(name, v, [tuple(range(n))] + [(i, (i + 1) % n, n) for i in range(n)], sc.M[m], sc.P)
    _make_consistent(o)
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 3
