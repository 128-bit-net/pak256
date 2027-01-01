"""電気バス（pak256_electric_bus。バスの世代 4）の Blender モデル（#1775）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（tools/vehicles.py の DIRECTIONS）。
大きさ・拡大・灯りの決まりは路線バス（objects/vehicle/road/city_bus/blender/city_bus.py）と同じ。
- 2030 年ごろの電気バス: 平面でも横からでも丸い前面（上へ行くほど後ろへ傾く）に、側面の窓の黒い帯まで回り込む 1 枚の窓。
- 車輪は淡い丸い覆い。煙突・排気口・格子は無い。
- 屋根の電池は、全長に近い 1 つの長い箱（暗い灰、淡い継ぎ目。前後の端は斜めに下がる）。
- 扉は右側（進む向きの右）の前と中ほどの 2 か所。窓の下は会社の色1。
- 夜の灯り: 左右と後ろの窓・前照灯・尾灯（city_bus と同じ。前の窓・運転席の窓・扉は光らせない）。
"""
import math

import litwin
import vehicles as V
from common import box, cyl, light_mat, mat, player_paint
from road_vehicle_parts import arch_wheel, base_materials, lin, paint, place, skirt
from vehicle_parts import extrude_roof, hull, roof_profile, side_y

CELL = 256
ORIGIN_Y = 192
VARIANTS = V.DIRECTIONS

SCALE = (9 * V.M_PER_UNIT / 12.0, 1.22, 1.30)
L, W = 12.0, 2.5
HW = W / 2
H, EAVE = 3.28, 3.0
Z_LOW, Z_SILL = 0.3, 1.0
Z_SILL_F, Z_SILL_R = 1.14, 1.45
WIN_Z = (1.08, 2.64)
WIN_EDGE = 0.2
RIB_TOP = 2.74
NOSE = 0.88                          # 丸い前面の奥行き
NOSE_N = 5.2                         # 平面の丸み（超楕円の指数。4 以下だと、斜めの向きで前の角が外接枠より 2px を超えて内に入る）
# 前面の傾き: 高さ → 前の端から下がる量（外へふくらむ形だけ。hull で作る）
RAKE = ((0.0, 0.02), (0.6, 0.0), (1.1, 0.02), (2.0, 0.15), (2.74, 0.34), (3.0, 0.43), (3.14, 0.51), (3.24, 0.64))
WHEELS = (-2.8, -9.5)
DOORS = ((-2.1, -1.0), (-6.9, -5.4))
RED = (176, 50, 44)
UPPER = (216, 218, 220)
ROOF = (206, 208, 210)


def materials():
    m = base_materials("elec")
    m["red"] = paint("elec_red", RED, height=1.2, sat=0.9)
    m["lamp"] = mat("elec_lampface", (0.92, 0.80, 0.42), rough=0.7, spec=0.2)
    m["cream"] = paint("elec_cream", UPPER, gain=1.05, grime=0.0)
    m["roof"] = mat("elec_roof", lin(ROOF, 1.08), rough=0.8, spec=0.25, noise=(2.0, 0.04))
    m["pack"] = mat("elec_pack", (0.115, 0.122, 0.13), rough=0.65, spec=0.25)       # 電池の箱（暗い灰）
    m["seam"] = mat("elec_seam", (0.34, 0.345, 0.35), rough=0.7, spec=0.2)
    m["amber"] = mat("elec_dest", (0.62, 0.42, 0.10), rough=0.4)
    m["cover"] = mat("elec_cover", (0.40, 0.41, 0.42), rough=0.6, spec=0.3)         # 車輪の覆い
    return m


def lit(m):
    return dict(m, window=light_mat(m["glass"], "window"), lamp=light_mat(m["lamp"], "lamp"), tail=light_mat(m["tail"], "tail"))


def rake(z):
    for (z0, r0), (z1, r1) in zip(RAKE, RAKE[1:]):
        if z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return RAKE[-1][1]


def nose(name, P, m, z0, z1, a0=0.0, a1=180.0, off=0.0, cap=0.0):
    """丸い前面の z0..z1 の層。a0..a1 は平面の角度（0 = 右の側面、90 = 真ん中、180 = 左）。off だけ外へ出す。cap は上の端で内へすぼめる量。"""
    zs = sorted({z0, z1, *(z for z, _ in RAKE if z0 < z < z1)})
    pts = []
    for z in zs:
        hw = HW + off - (cap if z == z1 else 0.0)
        d = NOSE - rake(z) + off
        for k in range(25):
            a = math.radians(a0 + (a1 - a0) * k / 24)
            c, s = math.cos(a), math.sin(a)
            pts.append((-NOSE + d * abs(s) ** (2 / NOSE_N), math.copysign(hw * abs(c) ** (2 / NOSE_N), c), z))
    return hull(name, pts, m, P)


def body(P, m):
    back = -NOSE + 0.01
    box("lower", -L, back, -HW, HW, Z_LOW, Z_SILL, m["red"], bevel=0.04, parent=P)
    box("upper", -L, back, -HW, HW, Z_SILL - 0.02, EAVE, m["cream"], bevel=0.04, parent=P)
    extrude_roof("roof", roof_profile(HW - 0.02, EAVE - 0.06, H - EAVE + 0.06, 3.2), -L + 0.06, back, m["roof"], P)
    nose("nlow", P, m["red"], Z_LOW, Z_SILL_F)
    nose("nup", P, m["cream"], Z_SILL_F - 0.02, EAVE)
    nose("nroof", P, m["roof"], EAVE - 0.01, 3.24, cap=0.14)
    nose("nskirt", P, m["dark"], 0.02, Z_LOW + 0.04, off=-0.02)
    skirt(P, m, back, -L + 0.02, HW, 0.02, Z_LOW + 0.05, WHEELS, arch=0.66)
    box("lowr", -L - 0.012, -L + 0.03, -HW + 0.005, HW - 0.005, Z_SILL - 0.06, Z_SILL_R, m["red"], parent=P)


def pack(name, P, m, x0, x1, half, z1, e=0.3):
    """屋根の上の電池の箱: 前後の端が斜めに下がる（前の端の上の縁は x1 - 0.2。これより後ろだと、前が奥になる向き nw で外接枠の上の端が 2px より下がる）。"""
    z0 = H - 0.14
    hull(name, [(x, s * y, z) for s in (-1, 1) for x, y, z in (
        (x0, half, z0), (x1, half, z0), (x0 + 0.04, half, z0 + 0.14), (x1 - 0.02, half, z0 + 0.14),
        (x0 + e, half - 0.1, z1), (x1 - 0.2, half - 0.1, z1))], m, P)


def roof_gear(P, m):
    pack("pack", P, m["pack"], -11.5, -0.84, 0.98, 3.68, e=0.45)
    for k in range(1, 5):
        x = -11.5 + k * 10.66 / 5
        box(f"seam{k}", x - 0.07, x + 0.07, -0.8, 0.86, 3.64, 3.688, m["seam"], parent=P)


def panes(s):
    runs = [(-11.75, -2.3)] if s < 0 else [(-11.75, DOORS[1][0] - 0.16), (DOORS[1][1] + 0.16, DOORS[0][0] - 0.16)]
    out = []
    for a, b in runs:
        n = max(1, round((b - a) / 1.8))
        w = (b - a + 0.14) / n
        out += [(a + k * w, a + k * w + w - 0.14) for k in range(n)]
    return out


def sides(P, m):
    e = HW + 0.005
    for s in (-1, 1):
        box(f"ribbon{s}", -L + 0.2, -NOSE, *side_y(s, e, -0.03, 0.0), Z_SILL, RIB_TOP, m["dark"], bevel=0.01, parent=P)
        for k, (x0, x1) in enumerate(panes(s)):
            ys = side_y(s, e, -0.03, 0.02)
            box(f"wg{s}{k}", x0, x1, *ys, WIN_Z[0], WIN_Z[1] - WIN_EDGE, m["window"], parent=P)
            box(f"we{s}{k}", x0, x1, *ys, WIN_Z[1] - WIN_EDGE, WIN_Z[1], m["glass"], parent=P)
    box("drvwin", -2.14, -NOSE, *side_y(-1, e, -0.03, 0.02), WIN_Z[0], WIN_Z[1], m["glass"], parent=P)
    for k, (x0, x1) in enumerate(DOORS):
        box(f"door{k}", x0, x1, *side_y(1, e, -0.03, 0.025), 0.32, 2.78, m["cream"], bevel=0.02, parent=P)
        xm, f = (x0 + x1) / 2, 0.14
        box(f"doord{k}", x0 + f, x1 - f, *side_y(1, e, -0.02, 0.03), 0.38, 2.64, m["dark"], parent=P)
        for q, (a, b) in enumerate(((x0 + f, xm - 0.05), (xm + 0.05, x1 - f))):
            box(f"dg{k}{q}", a, b, *side_y(1, e, -0.02, 0.036), 0.5, 2.62, m["glass"], parent=P)


def front(P, m):
    nose("ws", P, m["glass"], Z_SILL_F + 0.02, RIB_TOP, off=0.008)
    nose("dest", P, m["amber"], 2.5, 2.68, 58, 122, off=0.016)   # 行先表示（光らない）
    for s, (a0, a1) in ((1, (45, 76)), (-1, (104, 135))):   # 横に細長い前照灯（45 度より横へ回すと、後ろの向きにも映る）
        nose(f"hlh{s}", P, m["dark"], 0.62, 0.94, a0 - 2, a1 + 3, off=0.008)
        nose(f"hl{s}", P, m["lamp"], 0.66, 0.9, a0, a1, off=0.016)


def back(P, m):
    z0, z1 = 1.68, 2.56
    box("rw", -L - 0.015, -L + 0.03, -1.0, 1.0, z0 - 0.06, z1 + 0.05, m["dark"], bevel=0.03, parent=P)
    top = z1 - WIN_EDGE + 0.043
    box("rwg", -L - 0.02, -L + 0.02, -0.82, 0.82, z0, top, m["window"], parent=P)
    box("rwe", -L - 0.02, -L + 0.02, -0.82, 0.82, top, z1, m["glass"], parent=P)
    for s in (-1, 1):
        box(f"tl{s}", -L - 0.02, -L, s * 1.0 - 0.12, s * 1.0 + 0.12, 0.72, 1.16, m["tail"], parent=P)
    box("rbump", -L - 0.015, -L + 0.1, -HW + 0.05, HW - 0.05, 0.1, 0.36, m["frame"], bevel=0.04, parent=P)


def build(variant):
    P = place("electric_bus", variant, SCALE)
    m = lit(materials())
    body(P, m)
    roof_gear(P, m)
    sides(P, m)
    front(P, m)
    back(P, m)
    for k, x in enumerate(WHEELS):
        for s in (-1, 1):
            arch_wheel(P, m, f"{k}{s}", x, s, HW, r=0.48, arch=0.62, z_arch=(0.3, 0.99))
            cyl(f"cover{k}{s}", x, s * (HW + 0.045), 0.48, 0.36, 0.06, "y", m["cover"], verts=20, parent=P)
    litwin.align(P, edge=False)
    player_paint(P, {m["red"]: 0})   # 窓の下を会社の色1 に（面の向きで段が違う）
    return P
