"""高速の電車（pak256_express_emu_lead・middle・tail。#1089）の形。MIT License。

`build(part, 向き)` を各車両の blender/ のモデルが呼ぶ（part = lead 先頭車・middle 中間車・tail 後ろの先頭車 = 先頭車を前後に裏返した形）。
- 実物 20m × 2.8m × 3.6m → length 12。倍率は線路の車両と同じ（幅 1.40・高さ 1.20）。
- 長い鼻から側面まで会社の色1、窓は黒い帯の中に並べ、窓の下に淡い灰の帯、屋根は淡い灰、床下は覆いで隠す。
- 連結する端は、車体の色の妻面に貫通路の幌・扉・窓（角で車両の間が開いても黒い板に見えない）。
"""
import math

import gap
import litwin
import vehicles as V
from body_parts import dome, plan, side_box, stack
from common import box, cyl, keep_color, mat
from rail_body_parts import company, nose, rail_basics, rail_bogie, rail_parent, single_arm, window

HW = 1.4
SKIRT, FLOOR, STRIPE0, STRIPE1, EAVE, TOP = 0.42, 0.86, 1.4, 1.82, 3.02, 3.6
WIN = (1.92, 2.68)
NOSE_L = 6.2                    # 鼻の先から、車体が全幅・全高になるまで
PANTO_TOP = 5.08
END = 0.2                       # 連結する端の、車体の端から内への距離（妻の面）
BOGIE = (3.9, 2.4)              # 端からの距離・軸距


def materials():
    m = rail_basics("xemu")
    m["pc"] = company("xemu_pc", k=1.0)
    m["pc_door"] = company("xemu_pc_door", -2)
    m["lamp"] = keep_color(m["lamp"])
    m["skirt"] = mat("xemu_skirt", (0.115, 0.116, 0.119), rough=0.6, noise=(3.0, 0.04))
    m["seam"] = mat("xemu_seam", (0.30, 0.305, 0.31), rough=0.6)
    return m


def tip(z):
    """高さ z での鼻の先の x（0 = 車両の前の端）。先は低い所（z = 1.0）で、上へ行くほど後ろへ下がる"""
    if z < 1.0:
        return -0.08 - 0.5 * ((1.0 - z) / 0.6) ** 1.8
    t = (z - 1.0) / (TOP - 1.0)
    return -0.08 - (NOSE_L - 1.3) * t ** 1.55


def shoulder(z):
    """高さ z で車体が全幅になる x"""
    return tip(z) - 1.9 - 2.2 * max(0.0, 1.0 - max(0.0, z - 1.0) / 2.0)


def is_glass(x, y, z):
    """運転台の窓: 鼻の上の面にはめ込んだ黒い窓（上は屋根の肩の手前まで、左右は側面へ回り込む）"""
    return 2.36 < z < 3.2 and abs(y) < 1.2 and x > tip(z) - 1.9


def end_color(z):
    """妻面の色: 側面と同じ段（床下は覆い、窓の下は会社の色、帯と屋根は淡い灰）。黒い板に見えないように（#1089）"""
    if z < FLOOR:
        return "skirt"
    if z > EAVE:
        return "roof"
    return "light" if STRIPE0 < z < STRIPE1 else "pc"


def head_body(P, m, flip, L):
    """鼻のある車体（前の端が先、後ろの端は平らな妻）"""
    xr = -L + END
    zs = [SKIRT + (FLOOR - SKIRT) * i / 4 for i in range(4)] + [FLOOR + (EAVE - FLOOR) * i / 36 for i in range(37)]
    rings = [(z, nose(tip(z), shoulder(z), xr, HW)) for z in zs]
    top = [(EAVE + (TOP - EAVE) * math.sin(math.pi / 2 * i / 9), 0.86 * (1 - math.cos(math.pi / 2 * i / 9) ** 0.9)) for i in range(1, 10)]
    for z, d in top:
        rings.append((z, nose(tip(z), min(shoulder(z), tip(z) - 1.4), xr, HW - d)))

    def pick(x, y, z, k):
        if x < xr + 0.02:
            return end_color(z)
        if is_glass(x, y, z):
            return "fglass"
        if z < FLOOR:
            return "skirt"
        if z > EAVE + 0.04:
            return "roof"
        if STRIPE0 < z < STRIPE1 and x < -3.4:   # 帯は鼻の途中で止める（先の灯りと混ざらない）
            return "light"
        return "pc"
    stack("shell", rings, pick, m, P, flip=flip, cap="roof")


def mid_body(P, m, L):
    xf, xr = -END, -L + END
    r = (0.04, 0.04)
    rings = [(z, plan(xf, xr, HW, r, n=2)) for z in (SKIRT, FLOOR, STRIPE0, STRIPE1, EAVE + 0.04)]
    top = [(EAVE + (TOP - EAVE) * math.sin(math.pi / 2 * i / 9), 0.86 * (1 - math.cos(math.pi / 2 * i / 9) ** 0.9)) for i in range(1, 10)]
    rings += [(z, plan(xf, xr, HW - d, r, n=2)) for z, d in top if z > EAVE + 0.05]

    def pick(x, y, z, k):
        if x > xf - 0.02 or x < xr + 0.02:
            return end_color(z)
        return ("skirt", "pc", "light", "pc")[k] if k < 4 else "roof"
    stack("shell", rings, pick, m, P, cap="roof")


def sides(P, m, spans, doors, flip, L):
    """側面: 黒い帯の中の窓の列と、端の扉"""
    def fx(a):
        return -L - a if flip else a
    for s in (-1, 1):
        for k, (a, b, n) in enumerate(spans):
            side_box(P, f"rb{s}{k}", s, HW, fx(a), fx(b), WIN[0], WIN[1] + 0.03, m["dark"], 0.012, bevel=0.03)
            w = (a - b) / n
            for i in range(n):
                window(P, m, f"{s}{k}{i}", s, HW, fx(a - i * w - 0.17), fx(a - (i + 1) * w + 0.17), WIN[0] + 0.07, WIN[1] - 0.02, edge=0.1, out=0.024)
        for k, c in enumerate(doors):
            side_box(P, f"dr{s}{k}", s, HW, fx(c + 0.52), fx(c - 0.52), FLOOR + 0.04, WIN[1] + 0.18, m["pc_door"], 0.016)
            side_box(P, f"dw{s}{k}", s, HW, fx(c + 0.24), fx(c - 0.24), WIN[0] + 0.02, WIN[1] + 0.02, m["glass"], 0.03, depth=0.028)


def coupling(P, m, x, sgn):
    """連結する端: 貫通路の幌と連結器（床下の覆いの間）"""
    def xr(a, b):
        return (x + a, x + b) if sgn > 0 else (x - b, x - a)
    # 貫通路の幌（暗い灰の枠）の中に扉と窓、幌の両脇に妻窓（#1089）
    box(f"bellows{sgn}", *xr(0.0, END - 0.06), -0.6, 0.6, 0.98, 3.0, m["bellow_b"], bevel=0.05, parent=P)
    box(f"gdoor{sgn}", *xr(END - 0.1, END - 0.04), -0.4, 0.4, 1.02, 2.84, m["light"], parent=P)
    box(f"gwin{sgn}", *xr(END - 0.06, END - 0.02), -0.26, 0.26, WIN[0] + 0.1, WIN[1] - 0.02, m["glass"], parent=P)
    for s in (-1, 1):
        box(f"ewin{sgn}{s}", *xr(-0.02, 0.02), *sorted((s * 0.78, s * 1.16)), WIN[0] + 0.05, WIN[1] - 0.02, m["glass"], parent=P)
    box(f"beam{sgn}", *xr(-0.2, 0.04), -0.7, 0.7, 0.7, 0.96, m["frame"], parent=P)
    box(f"cph{sgn}", *xr(END - 0.09, END - 0.01), -0.22, 0.22, 0.74, 0.94, m["dark"], parent=P)


def trucks(P, m, centers):
    c0, base = BOGIE
    for k, c in enumerate(centers):
        for s in (-1, 1):
            side_box(P, f"cut{k}{s}", s, HW, c - base / 2 - 0.62, c + base / 2 + 0.62, SKIRT - 0.02, 0.82, m["dark"], 0.012, depth=0.4)
        rail_bogie(P, m, f"b{k}", c, base, 0.42, HW + 0.05)


def build(part, d):
    L = V.length_units(20.0) * V.M_PER_UNIT
    P = rail_parent(d)
    m = materials()
    flip = L if part == "tail" else 0.0

    def fx(a):
        return -L - a if flip else a
    if part == "middle":
        mid_body(P, m, L)
        sides(P, m, ((-2.15, -L + 2.15, 8),), (-1.35, -L + 1.35), 0.0, L)
        trucks(P, m, (-BOGIE[0], -L + BOGIE[0]))
        coupling(P, m, -END, 1)
        coupling(P, m, -L + END, -1)
        for k, (a, b) in enumerate(((-2.8, -7.8), (-L + 7.8, -L + 2.8))):
            box(f"ac{k}", b, a, -0.72, 0.72, TOP - 0.1, TOP + 0.12, m["gear"], bevel=0.07, seg=3, parent=P)
            for q in (-1.4, 0.0, 1.4):
                cyl(f"acf{k}{q}", (a + b) / 2 + q, 0.0, TOP + 0.125, 0.4, 0.02, "z", m["fan"], verts=24, parent=P)
    else:
        head_body(P, m, flip, L)
        sides(P, m, ((-7.9, -L + 2.15, 5),), (-7.1, -L + 1.35), flip, L)
        trucks(P, m, (fx(-5.0), fx(-L + BOGIE[0])))
        coupling(P, m, fx(-L + END), 1 if flip else -1)
        pc = -L + 5.6
        single_arm(P, m, fx(pc), TOP, PANTO_TOP, 0.77, reach=1.55, sgn=-1 if flip else 1, arm=(0.1, 0.2))
        a, b = -7.4, -11.6
        box("ac", *sorted((fx(a), fx(b))), -0.72, 0.72, TOP - 0.1, TOP + 0.12, m["gear"], bevel=0.07, seg=3, parent=P)
        for q in (-1.1, 1.1):
            cyl(f"acf{q}", fx((a + b) / 2 + q), 0.0, TOP + 0.125, 0.4, 0.02, "z", m["fan"], verts=24, parent=P)
        head_lamps(P, m, part, fx)
    gap.trim_ends(P, L)
    litwin.align(P, edge=False)
    return P


def head_lamps(P, m, part, fx):
    """鼻の両脇の、横に細長い灯（前は前照灯、後ろの先頭車は尾灯）"""
    from vehicle_parts import hull
    key = "lamp" if part == "lead" else "tail"
    z0, z1 = 1.12, 1.4

    def x_at(y, z):
        xf, xs = tip(z), shoulder(z)
        return xs + (xf - xs) * (1 - (abs(y) / HW) ** 2.4) ** (1 / 2.4)
    for s in (-1, 1):
        for name, y0, y1, za, zb, out, mm in (("lf", 0.42, 1.06, z0, z1, 0.02, m["dark"]), ("ll", 0.5, 0.98, z0 + 0.05, z1 - 0.05, 0.05, m[key])):
            pts = [(fx(x_at(y, z) + o), s * y, z) for z in (za, zb) for y in (y0, (y0 + y1) / 2, y1) for o in (-0.12, out)]
            hull(f"{name}{s}", pts, mm, P)
