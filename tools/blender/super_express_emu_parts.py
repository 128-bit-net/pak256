"""240km/h の高速の列車（pak256_super_express_emu_lead・middle・tail。#1522）の形。MIT License。

`build(part, 向き)` を各車両の blender/ のモデルが呼ぶ（part = lead 先頭車・middle 中間車・tail 後ろの先頭車 = 先頭車を前後に裏返した形）。
- 実物 20m × 2.8m → length 12。倍率は線路の車両と同じ（幅 1.40・高さ 1.20）。連結する端は高速の電車と同じ作り。
- 車体の半分近い長い鼻（低い鼻先の上に、運転台が別の山で盛り上がる）。車体は丸い断面で、台車まで覆う。
- 鼻から屋根の肩までの全部が会社の色1、屋根の上だけ濃い灰（3 両とも同じ）。運転台の窓の後ろから編成の端まで、決まった色の黒い帯が通り（運転台の窓からひと続きに見える）、その中に 1 列に 1 つの、帯より明るい小窓が並ぶ。
"""
import math

import bpy

import gap
import litwin
import vehicles as V
from body_parts import side_box, stack
from common import PLAYER_UNDER, box, keep_color, light_mat, mat, player_zone
from express_emu_parts import BOGIE, END, coupling
from rail_body_parts import company, rail_basics, rail_bogie, rail_parent, single_arm, window
from roof_parts import hold, roof_marks
from vehicle_parts import hull

HW = 1.4
SKIRT, FLOOR, EAVE, TOP = 0.34, 0.86, 2.8, 3.5
ROOF_Z = 3.22                           # 屋根の肩（ここまで会社の色、上は濃い灰）
WIN = (1.94, 2.62)
PANTO_TOP = 5.08
# 鼻の先の線（高さ, x）。低い鼻先 → ゆるい坂 → 運転台の窓で立ち上がる → 屋根
PROFILE = ((0.34, -0.8), (0.6, -0.3), (0.95, -0.08), (1.25, -0.6), (1.6, -2.1), (2.0, -4.3), (2.5, -5.6), (2.9, -6.7), (3.25, -7.7), (3.5, -8.8))
SHOULDER_Z = 2.86                       # ここから屋根の肩までは段を 1 つに決める（丸みで段が混ざると、屋根との境が 1 画素ずつギザギザに見える）
BAND = (1.83, 2.73)                     # 窓のまわりの黒い帯の高さ
DENSE_END = -9.55                       # ここまで面を細かく割る。車体の真ん中（−9.9）をまたぐ面は 1 枚にする（gap.trim_ends が真ん中で詰めるため）
ROOF = (0.087, 0.086, 0.082)            # 屋根の濃い灰。淡い灰の屋根の高速の電車（160km/h）と、中間車だけでも見分ける


def _curve(points):
    """点を通る、行き過ぎない 3 次の曲線（Fritsch–Carlson）"""
    zs, xs = zip(*points)
    n = len(zs)
    h = [zs[i + 1] - zs[i] for i in range(n - 1)]
    s = [(xs[i + 1] - xs[i]) / h[i] for i in range(n - 1)]
    t = [s[0]] + [0.0 if s[i - 1] * s[i] <= 0 else 2 * s[i - 1] * s[i] / (s[i - 1] + s[i]) for i in range(1, n - 1)] + [s[-1]]

    def at(z):
        z = min(max(z, zs[0]), zs[-1])
        i = max(k for k in range(n - 1) if zs[k] <= z)
        u = (z - zs[i]) / h[i]
        return ((2 * u ** 3 - 3 * u * u + 1) * xs[i] + (u ** 3 - 2 * u * u + u) * h[i] * t[i]
                + (3 * u * u - 2 * u ** 3) * xs[i + 1] + (u ** 3 - u * u) * h[i] * t[i + 1])
    return at


tip = _curve(PROFILE)


def shoulder(z):
    """高さ z で車体が全幅になる x。下は早く広がり、運転台の高さは後ろまで絞る（盛り上がった山に見える）"""
    k = min(max((z - 1.1) / 0.9, 0.0), 1.0)
    return max(-4.6 - 4.4 * k * k * (3 - 2 * k), DENSE_END + 0.05) if z < 2.4 else max(tip(z) - 2.9, DENSE_END + 0.05)


def width(z):
    """高さ z の半幅: 裾は内へ絞り、屋根は大きな丸"""
    if z < FLOOR:
        return HW - 0.14 * ((FLOOR - z) / (FLOOR - SKIRT)) ** 2
    if z <= EAVE:
        return HW
    return HW - 1.2 * (1 - math.sqrt(max(0.0, 1 - ((z - EAVE) / (TOP - EAVE)) ** 2)))


def surface_x(y, z, e=2.3):
    xf, xs = tip(z), shoulder(z)
    return xs + (xf - xs) * (1 - min(1.0, abs(y) / width(z)) ** e) ** (1 / e)


def outline(z, xr, n=30, k=40, e=2.3):
    xf, xs, hw = tip(z), shoulder(z), width(z)
    side = [(xs + (xf - xs) * math.cos(math.pi / 2 * i / n) ** (2 / e), hw * math.sin(math.pi / 2 * i / n) ** (2 / e)) for i in range(n + 1)]
    side += [(xs + (DENSE_END - xs) * i / k, hw) for i in range(1, k + 1)] + [(xr, hw)]
    return side + [(xr, 0.0)] + [(x, -y) for x, y in side[:0:-1]]


def heights():
    return ([SKIRT + (EAVE - SKIRT) * i / 64 for i in range(64)]
            + [EAVE + (TOP - EAVE) * math.sin(math.pi / 2 * i / 16) for i in range(17)])


def materials(flip, L, seams):
    m = rail_basics("hsa")
    m["pc"] = company("hsa_pc", k=1.0)
    m["pc_band"] = company("hsa_pc_band", -2)      # 妻の面の帯の高さ（連結のすき間に黒い四角が出ないように、会社の色の暗い段）
    # 側面の帯は会社の色にしない（会社の色の暗い段だと、黒の会社で小窓の灰と同じ明るさになり、窓の列が沈む）。窓のガラスは帯より明るい青灰（光る色の 57656F が選ばれる）
    m["band"] = mat("hsa_band", (0.02, 0.026, 0.032), rough=0.85, spec=0.08)
    m["window"] = light_mat(mat("hsa_window", (0.18, 0.24, 0.29), rough=0.6, spec=0.15), "window")
    m["pc_shoulder"] = player_zone(mat("hsa_pc_shoulder", PLAYER_UNDER, rough=0.45, spec=0.5), step=5, shade=False)
    m["pc_cover"] = company("hsa_pc_cover", -1)
    m["lamp"] = keep_color(m["lamp"])
    m["fglass"] = mat("hsa_visor", (0.045, 0.07, 0.095), rough=0.85, spec=0.08)    # 曲がった窓に空の映り込みのまだらが出ないように、つやをほぼ消す
    m["roof"] = mat("hsa_roof2", ROOF, rough=0.6, spec=0.3, base_node=roof_marks(ROOF, seams=seams, seam_k=0.72, half=0.09))
    m["hatch"] = mat("hsa_hatch", (0.165, 0.163, 0.155), rough=0.6)
    return m


def side_key(z):
    """妻の面の色"""
    if z > ROOF_Z:
        return "roof"
    return "pc_band" if BAND[0] < z < BAND[1] else "pc"


def long_key(z):
    """前後にまっすぐ続く側面の色（妻と鼻には使わない）"""
    if SHOULDER_Z < z <= ROOF_Z:
        return "pc_shoulder"
    return "band" if BAND[0] < z < BAND[1] else side_key(z)


def is_glass(x, y, z):
    """運転台の窓: 山の前の面に巻き付く 1 枚の窓"""
    return 2.04 < z < 2.9 and x > tip(z) - 1.95 + 0.75 * max(0.0, abs(y) - 1.0) / 0.4


def head_body(P, m, flip, L):
    xr = -L + END

    def pick(x, y, z, k):
        if x < xr + 0.02:
            return side_key(z)
        if is_glass(x, y, z):
            return "fglass"
        if x < -9.0 and z > SHOULDER_Z:
            return long_key(z)
        # 帯は運転台の窓の後ろの角から始まり、後ろへ広がって窓の列の帯になる
        k = min(max((-5.9 - x) / 2.2, 0.0), 1.0)
        if z <= ROOF_Z and x < -5.9:
            return "band" if 2.06 - (2.06 - BAND[0]) * k < z < 2.88 - (2.88 - BAND[1]) * k else "pc"
        return side_key(z) if z > ROOF_Z else "pc"
    stack("shell", [(z, outline(z, xr)) for z in heights()], pick, m, P, flip=flip, cap="roof")


def mid_body(P, m, L):
    xf, xr = -END, -L + END
    rings = [(z, [(xf, 0.0), (xf, width(z)), (xr, width(z)), (xr, 0.0), (xr, -width(z)), (xf, -width(z))]) for z in heights()]
    stack("shell", rings, lambda x, y, z, k: long_key(z) if xr + 0.02 < x < xf - 0.02 else side_key(z), m, P, cap="roof")


def sides(P, m, span, doors, flip, L):
    """側面: 1 列に 1 つの小窓と、扉"""
    def fx(a):
        return -L - a if flip else a
    a, b, n = span
    w = (a - b) / n
    for s in (-1, 1):
        for i in range(n):
            c = a - (i + 0.5) * w
            window(P, m, f"{s}{i}", s, HW, *hold(L, fx(c + 0.32), fx(c - 0.32)), *WIN, edge=0.1, out=0.02)
        for k, c in enumerate(doors):
            side_box(P, f"dr{s}{k}", s, HW, fx(c + 0.5), fx(c - 0.5), FLOOR, WIN[1] + 0.2, m["pc_cover"], 0.016)
            side_box(P, f"dw{s}{k}", s, HW, fx(c + 0.22), fx(c - 0.22), WIN[0] + 0.02, WIN[1], m["glass"], 0.03, depth=0.028)


def trucks(P, m, centers):
    """台車は覆いの中（車輪の下だけが見える）。覆いは 1 段暗い板"""
    for k, c in enumerate(centers):
        rail_bogie(P, m, f"b{k}", c, BOGIE[1], 0.42, HW - 0.16)
        for s in (-1, 1):
            side_box(P, f"cov{k}{s}", s, HW, c - 1.75, c + 1.75, 0.5, 0.88, m["pc_cover"], 0.012, bevel=0.03, depth=0.1)


def head_lamps(P, m, part, fx):
    """鼻の両脇を後ろへ流れる細長い灯。向こう側の灯は、鼻が手前を向くときだけ置く（稜線に掛かる細い端が、桃色や灰の点に見えるため）"""
    bpy.context.view_layer.update()
    nose_out = litwin.facing(P, (1 if part == "lead" else -1, 0))
    key = "lamp" if part == "lead" else "tail"
    for s in (-1, 1):
        if nose_out < 0.1 and litwin.facing(P, (0, s)) < -0.1:
            continue
        for name, y0, y1, za, zb, out, mm in (("ll", 0.62, 1.04, 1.2, 1.4, 0.04, m[key]),):
            pts = [(fx(surface_x(y, z) + o), s * y, z + o * 0.6) for z in (za, zb) for y in (y0, (y0 + y1) / 2, y1) for o in (-0.12, out)]
            hull(f"{name}{s}", pts, mm, P)


def build(part, d):
    L = V.length_units(20.0) * V.M_PER_UNIT
    P = rail_parent(d)
    flip = L if part == "tail" else 0.0

    def fx(a):
        return -L - a if flip else a
    if part == "middle":
        m = materials(flip, L, (-5.0, -L / 2, -L + 5.0))
        mid_body(P, m, L)
        sides(P, m, (-2.2, -L + 2.2, 15), (-1.35, -L + 1.35), 0.0, L)
        trucks(P, m, (-BOGIE[0], -L + BOGIE[0]))
        coupling(P, m, -END, 1)
        coupling(P, m, -L + END, -1)
        for k, c in enumerate((-3.4, -L + 3.4)):       # 屋根の面とほぼ平らな点検のふた
            for q in (-0.55, 0.55):
                box(f"hat{k}{q}", c + q - 0.42, c + q + 0.42, -0.42, 0.42, TOP - 0.1, TOP + 0.03, m["hatch"], bevel=0.03, parent=P)
    else:
        m = materials(flip, L, (fx(-11.3),))
        head_body(P, m, flip, L)
        sides(P, m, (-10.3, -L + 2.2, 7), (-L + 1.35,), flip, L)
        trucks(P, m, (fx(-6.4), fx(-L + BOGIE[0])))
        coupling(P, m, fx(-L + END), 1 if flip else -1)
        pc = -L + 4.6
        single_arm(P, m, fx(pc), TOP - 0.04, PANTO_TOP, 0.77, reach=1.4, sgn=-1 if flip else 1, arm=(0.1, 0.2))
        for s in (-1, 1):                              # パンタグラフの両脇の風よけ（中間車のふたと同じ灰の、端の丸い低い覆い）
            pts = [(fx(pc + e * (1.15 + 0.45 * math.sin(a))), s * y, TOP - 0.3 + 0.36 * math.cos(a))
                   for e in (-1, 1) for a in (math.pi / 2 * i / 8 for i in range(9)) for y in (0.84, 1.0)]
            hull(f"cowl{s}", pts, m["hatch"], P)
        head_lamps(P, m, part, fx)
    gap.trim_ends(P, L)
    litwin.align(P, edge=False)
    return P
