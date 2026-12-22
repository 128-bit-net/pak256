"""線路の車庫（pak256_rail_depot）のモデル: 暗い茶の煉瓦の機関庫（#944 の案 B。#956）。MIT License。
高い身廊と両脇の低い屋根、棟の煙出し、裏の角に給水塔。会社の色は給水塔のおけ・入口の開き戸・軒の帯・裏の妻の帯、色2 は裏の妻の車輪の印。
頂は高架の床の下面（parts_depot.TOP）より低い。入口の 7.6m を身廊の屋根の下に入れるため、屋根の傾きはゆるい。"""
import math

from parts_depot import (CELL, E, FOOT, ORIGIN_Y, VARIANTS, Depot, arched_window, cone, door, ellipse, extrude_xz, mat, rake, roundel,  # noqa: F401
                         slope_roof)
from common import player_zone

W, T = 12.70, 0.42
N = 6.6                                  # 身廊の半幅
ZA, ZB, ZC, ZR = 4.15, 5.85, 7.35, 8.55  # 脇の軒・脇の屋根の上の端・身廊の軒・棟
ZP = 8.98                                # 入口の妻の笠石の頂
DW, DH = door("rail")
YT = -5.9                                # 脇（+x の側）の奥の端。ここから奥は給水塔の置き場
PLATE = 0.17                             # 屋根の板の厚み（口の高さを、中でも空ける）


def outline(right=True, up=0.0):
    """妻の輪郭。right = +x の側の脇があるか。up = 屋根の面より上へ出す量。"""
    return [(-W, FOOT)] + ([(W, FOOT), (W, ZA + up), (N, ZB + up)] if right else [(N, FOOT)]) + [
        (N, ZC + up), (0, ZR + up), (-N, ZC + up), (-N, ZB + up), (-W, ZA + up)]


def gable_top(sc, side, p, right):
    """妻の笠石（身廊と脇）。right = +x の側の脇があるか。"""
    low = [(-W - 0.25, ZA + 0.38), (-N - 0.02, ZB + 0.45)]
    rake(sc, side, p, low, -T - 0.05, 0.22, 0.40, "stone", "rakelow")
    if right:
        rake(sc, side, p, [(-a, b) for a, b in reversed(low)], -T - 0.05, 0.22, 0.40, "stone", "rakelow")
    nave = [(-N - 0.35, ZC + 0.34), (0, ZP), (N + 0.35, ZC + 0.34)]
    rake(sc, side, p, nave, -T - 0.05, 0.24, 0.42, "stone", "rake")
    if sc.winter:
        rake(sc, side, p, [(x * 0.99, z + 0.12) for x, z in nave], -T, 0.20, 0.14, "snow", "sn")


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
    M["dado"] = M["brick"]
    sc.inside(ZA, windows=False, crane=False, power=7.0, back=N - T - 0.02)
    sc.wheelset(-6.9, 9.4, "y")
    sc.wheelset(-6.9, 7.0, "y")
    sc.drums(-9.4, 9.0, ("iron", "rust", "iron"))
    sc.at("far")
    if sc.near:                             # 奥の妻の内側（上の方）
        extrude_xz(sc, "innergable", [(-W + T, ZA), (N, ZA), (N, ZC - 0.1), (0, ZR - 0.1), (-N, ZC - 0.1), (-N, ZB - 0.1)], -12.3, -12.2, "inner")

    # ---- 壁 ----
    B(-W, -W + T, -W + T, W - T, FOOT, ZA, "brick", name="wallfar")
    sc.at("near")
    B(W - T, W, YT, W - T - 0.02, 0.3, ZA, "brick", name="wallnear")
    B(N, W - T - 0.01, YT, YT + T, -0.02, ZA, "brick", name="aisleend")       # 脇の奥の端の壁（-y を向く）
    extrude_xz(sc, "aislegable", [(N, ZA), (W - 0.02, ZA), (N, ZB)], YT + 0.02, YT + T, "brick")
    B(N - T, N, -W + T + 0.02, YT + T, -0.02, ZC, "brick", name="wallyard")    # 給水塔の置き場に面した身廊の壁
    arched_window(sc, "+x", N, -9.3, 1.7, 1.9, 2.0)
    side_dress(sc)
    B(N - T, N, YT + T, W - T - 0.02, ZB - 0.6, ZC, "brick", name="clerestory")
    B(-N, -N + T, -W + T, W - T, ZB - 0.6, ZC, "brick", name="clerestoryfar")
    n = 9
    for k in range(n):                      # 高窓
        y = -W + (k + 0.5) * 2 * W / n
        sc.on("+x", N, y - 1.0, y + 1.0, -0.02, 0.05, ZB + 0.34, ZC - 0.62, "glass_hi" if k % 4 else "sky", "clereglass")
        sc.on("+x", N, y - 0.06, y + 0.06, 0.0, 0.10, ZB + 0.32, ZC - 0.60, "coping", "clerebar")
        sc.on("+x", N, y - 1.12, y + 1.12, 0.0, 0.12, ZB + 0.18, ZB + 0.34, "stone", "cleresill")

    # ---- 妻 ----
    sc.at("back")
    extrude_xz(sc, "wallback", outline(False, -0.1 if sc.near else 0.2), -W, -W + T, "brick")
    if not sc.near:
        back(sc)
    sc.at("entry")
    entry(sc)

    # ---- 屋根 ----
    sc.at("near")
    ya, yb = -W + T + 0.05, W - T - 0.05
    slope_roof(sc, "aisle", W + 0.32, ZA - 0.02, N, ZB, YT - 0.25, yb, "slate")
    slope_roof(sc, "aislefar", -W - 0.32, ZA - 0.02, -N, ZB, ya, yb, "slate")
    slope_roof(sc, "nave", N + 0.45, ZC - 0.08, 0, ZR, ya, yb, "slate", thick=PLATE)
    slope_roof(sc, "navefar", -N - 0.45, ZC - 0.08, 0, ZR, ya, yb, "slate", thick=PLATE)
    sc.pc(W + 0.22, W + 0.42, YT - 0.262, yb + 0.012, ZA - 0.62, ZA - 0.02, faces=("+x",), base="under", name="eavepc")
    sc.pc(N + 0.35, N + 0.55, ya - 0.012, yb + 0.012, ZC - 0.60, ZC - 0.06, faces=("+x",), base="under", name="navepc")
    if not sc.winter:
        for y in (-3.3, 1.2, 5.7, 10.2):
            skylight(sc, y)
    monitor(sc)
    # 奥の妻の笠石（屋根の端に細く見える）。身廊と脇は別の帯にする（1 本の折れ線にすると、縦の段の所で面が三角に張られる）
    side, p = ("-y", -W) if sc.near else ("+y", W)
    lines = [[(-N - 0.02, ZC + 0.14), (0, ZR + 0.14), (N + 0.02, ZC + 0.14)], [(-W, ZA + 0.14), (-N - 0.03, ZB + 0.14)]]
    if not sc.near:
        lines.append([(N + 0.03, ZB + 0.14), (W, ZA + 0.14)])
        B(N - T, N + 0.05, W - T - 0.04, W + 0.03, ZB - 0.3, ZC, "stone", name="clereend")      # 高窓の列の奥の端（奥の絵の壁の切り口を隠す）
    for far in lines:
        rake(sc, side, p, far, -T - 0.03, 0.04, 0.38, "stone", "rakefar")
    yard(sc)
    return sc.finish()


def side_dress(sc):
    """+x の壁: 半円の頭の窓・控え柱・腰の石。"""
    p, y0, y1 = W, YT, W
    sc.on("+x", p, y0, y1 + 0.35, -0.02, 0.36, FOOT, 0.70, "stone", "plinth")
    n = 4
    step = (y1 - y0) / n
    for i in range(n + 1):
        a = min(y1 - 0.45, max(y0 + 0.45, y0 + i * step))
        sc.on("+x", p, a - 0.40, a + 0.40, 0.0, 0.26, 0.3, ZA - 0.95, "brick", "buttress")
        sc.on("+x", p, a - 0.50, a + 0.50, 0.0, 0.36, ZA - 0.97, ZA - 0.67, "stone", "buttresscap")
        if i < n:
            c = y0 + (i + 0.5) * step
            if i == 1:
                sc.door("+x", p, c, 1.7, 2.6, leaf="green")
                sc.lamp("+x", p, c, 3.2)
            else:
                arched_window(sc, "+x", p, c, 1.20, 2.2, 0.95, lit=True)


def back(sc):
    """裏の妻（向き 2・3 で手前に来る）: 笠石・控え柱・半円の窓・戸・会社の色の帯・車輪の印。"""
    on = sc.on
    on("-y", -W, -W - 0.02, N + 0.02, -0.02, 0.36, FOOT, 0.70, "stone", "plinth")
    for x in (-W + 0.45, -N, N):
        top = ZA - 0.2 if x < -N - 0.1 else ZC - 0.35
        on("-y", -W, x - 0.45, x + 0.45, 0.0, 0.26, 0.3, top, "brick", "buttress")
        on("-y", -W, x - 0.55, x + 0.55, 0.0, 0.36, top - 0.02, top + 0.30, "stone", "buttresscap")
    gable_top(sc, "-y", -W, False)
    arched_window(sc, "-y", -W, -9.7, 1.20, 2.3, 0.95)
    for x in (-3.5, 3.5):
        arched_window(sc, "-y", -W, x, 1.6, 2.6, 2.4, lit=True)
    sc.door("-y", -W - 0.02, 0.0, 1.8, 3.0, leaf="green")
    sc.lamp("-y", -W, 0.0, 3.9)
    sc.pc(-N + 0.5, N - 0.5, -W - 0.22, -W - 0.02, 5.95, 6.65, faces=("-y",), base="under", name="beltpc")
    roundel(sc, "-y", -W, 0, 7.62, 0.88)


def entry(sc):
    pts = [(-W, FOOT), (-DW / 2, FOOT), (-DW / 2, DH), (DW / 2, DH), (DW / 2, FOOT)] + outline(up=0.2 if sc.near else -0.1)[1:]
    extrude_xz(sc, "entrywall", pts, W - T, W, "brick")
    if not sc.near:
        return
    p, h = W, DW / 2
    for s in (-1, 1):                       # 腰の石は口をよける
        a, b = sorted((s * (h + 0.5), s * (W + 0.02)))
        sc.on("+y", p, a, b, -0.02, 0.36, FOOT, 0.70, "stone", "plinth")
        for x, top in ((W - 0.45, ZA - 0.2), (N + 0.18, ZC - 0.95)):
            a, b = s * x - 0.45, s * x + 0.45
            sc.on("+y", p, a, b, 0.0, 0.26, 0.3, top, "brick", "buttress")
            sc.on("+y", p, a - 0.1, b + 0.1, 0.0, 0.36, top - 0.02, top + 0.30, "stone", "buttresscap")
        a, b = sorted((s * (h - 0.012), s * (h + 0.50)))
        sc.on("+y", p, a, b, -0.34, 0.30, FOOT, DH - 0.012, "stone", "jamb")
        arched_window(sc, "+y", p, s * 9.55, 1.20, 2.3, 0.95, lit=True)
        sc.lamp("+y", p, s * 9.55, 4.05)
        # 外へ開いて壁に付けた開き戸（会社の色の板・黒い帯金・小窓）
        a, b = sorted((s * (h + 0.55), s * (h + 2.05)))
        sc.on("+y", p, a, b, 0.28, 0.42, 0.25, DH - 0.55, "iron", "leafframe")
        sc.pc(a + 0.12, b - 0.12, p + 0.34, p + 0.47, 0.42, 5.0, faces=("+y",), base="under", name="leafpc")
        sc.on("+y", p, a + 0.16, b - 0.16, 0.34, 0.46, 5.22, DH - 0.72, "glass_hi", "leafglass")
        for z in (1.5, 3.7):
            sc.on("+y", p, a - 0.012, b + 0.012, 0.40, 0.495, z, z + 0.24, "iron", "strap")
    gable_top(sc, "+y", p, True)
    # 口の上の平たい弧の窓と石の輪
    rx, rz = h + 0.05, 0.72
    ring = ellipse(0, DH, rx + 0.42, rz + 0.26, 0, math.pi, 28)
    extrude_xz(sc, "fanrim", [(rx + 0.42, DH + 0.012)] + ring + [(-rx - 0.42, DH + 0.012)], p - 0.05, p + 0.26, "stone")
    extrude_xz(sc, "fanglass", [(rx, DH + 0.16)] + ellipse(0, DH + 0.16, rx - 0.1, rz - 0.18, 0, math.pi, 28) + [(-rx, DH + 0.16)], p, p + 0.30, "glass_hi")
    for x in (-2.4, -0.8, 0.8, 2.4):
        z = DH + 0.16 + (rz - 0.18) * math.sqrt(1 - (x / (rx - 0.1)) ** 2)
        sc.on("+y", p, x - 0.08, x + 0.08, 0.02, 0.34, DH + 0.14, z, "iron", "fanbar")
    sc.on("+y", p, -h - 0.5, h + 0.5, -0.30, 0.42, DH, DH + 0.20, "iron", "lintel")


def skylight(sc, y, w=2.1):
    """身廊の屋根の明かり取り（斜面に沿った板）。"""
    x0, z0, x1, z1 = N + 0.45, ZC - 0.08, 0.0, ZR
    a, b = 0.20, 0.62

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
    x, y0, y1, z0, z1 = 1.55, -9.4, 9.4, ZR - 0.5, ZR + 0.20
    B(-x, x, y0, y1, z0, z1, "iron", name="monitor")
    n = 10
    for i in range(n):
        a = y0 + (y1 - y0) * (i + 0.5) / n
        sc.on("+x", x, a - 0.74, a + 0.74, 0.0, 0.14, ZR - 0.10, ZR + 0.12, "steel_lt", "louvre")
    for side, p in (("+y", y1), ("-y", y0)):
        sc.on(side, p, -1.2, 1.2, 0.0, 0.14, ZR - 0.06, ZR + 0.13, "steel_lt", "louvre")
    pts = [(x + 0.42, z1), (0, ZR + 0.46), (-x - 0.42, z1)]
    extrude_xz(sc, "monroof", [(-x - 0.42, z1 - 0.10), (x + 0.42, z1 - 0.10)] + pts, y0 - 0.4, y1 + 0.4, "tin")
    if sc.winter:
        extrude_xz(sc, "monsnow", [(a * 0.97, b + 0.13) for a, b in pts] + [(a * 0.97, b - 0.03) for a, b in reversed(pts)], y0 - 0.32, y1 + 0.32, "snow")


def yard(sc):
    """裏の角: 石炭がらの地面と給水塔。"""
    B, C = sc.B, sc.C
    sc.plane(N, E, -E, YT, 0.03, "snow" if sc.winter else "sand", "yard")
    cx, cy, r, z0, z1 = 9.95, -9.6, 2.75, 4.55, 7.75
    for sx in (-1, 1):
        for sy in (-1, 1):
            B(cx + sx * 1.75 - 0.2, cx + sx * 1.75 + 0.2, cy + sy * 1.75 - 0.2, cy + sy * 1.75 + 0.2, 0.0, z0 - 0.35, "iron", name="leg")
            B(cx + sx * 1.75 - 0.42, cx + sx * 1.75 + 0.42, cy + sy * 1.75 - 0.42, cy + sy * 1.75 + 0.42, 0.0, 0.5, "stone", name="legfoot")
    for s in (-1, 1):
        B(cx - 1.75, cx + 1.75, cy + s * 1.75 - 0.12, cy + s * 1.75 + 0.12, 2.3, 2.54, "iron", name="brace")
        B(cx + s * 1.75 - 0.12, cx + s * 1.75 + 0.12, cy - 1.75, cy + 1.75, 2.31, 2.55, "iron", name="brace")
    C(cx, cy, z0 / 2, 0.42, z0, "z", "steel_lt", verts=14, name="riser")
    B(cx - 2.35, cx + 2.35, cy - 2.35, cy + 2.35, z0 - 0.38, z0 - 0.02, "iron", name="deck")
    C(cx, cy, (z0 + z1) / 2, r, z1 - z0, "z", "tankpc", verts=40, name="tank")
    for z in (z0 + 0.12, z1 - 0.12):
        C(cx, cy, z, r + 0.09, 0.26, "z", "iron", verts=40, name="hoop")
    cone(sc, cx, cy, z1, r + 0.32, 0.95, "slate", "tankroof")
    C(cx, cy, z1 + 0.98, 0.28, 0.34, "z", "stone", verts=12, name="finial")
    if sc.winter:
        cone(sc, cx, cy, z1 + 0.13, r + 0.22, 0.93, "snow", "tanksnow")
