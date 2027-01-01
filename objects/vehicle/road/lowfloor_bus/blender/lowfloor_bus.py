"""低床バス（pak256_lowfloor_bus。バスの世代 3）の Blender モデル（#1775）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（tools/vehicles.py の DIRECTIONS）。
形の作りは路線バス（objects/vehicle/road/city_bus/blender/city_bus.py）を下敷きにした。大きさ・拡大・灯りの決まりは同じ。
- 1998 年ごろの低床バス: 前の 2/3 は床が低く、窓の下の端が膝の高さまで下がる。会社の色は細い帯だけで、ガラスが屋根の縁まである。
- 後ろの 1/3（機関の上）は、屋根が車体の幅いっぱいの段で斜めに上がる。会社の色の面は、そこでなく後輪の所から高くなる（車輪の覆いが境を隠す）。
- 窓の黒い帯は前から後ろまで切れ目なく続き、窓の間はどこも同じ細い暗い線。屋根の段の下に淡い太い柱を置くと、連節バスの継ぎ目に見える。
- 前は 1 枚の大きな窓が屋根の縁まである。前輪の所だけ、会社の色の面が車輪の覆いの高さまで上がる。
- 扉は右側（進む向きの右）の前の端と中ほどの 2 か所。淡い枠の中に、床まである 2 枚のガラスの戸。
- 窓の下は会社の色1（前・左右・後ろ）。柱と屋根は淡い灰。
- 夜の灯り: 左右と後ろの窓・前照灯・尾灯（city_bus と同じ。前の窓・運転席の窓・扉・行先表示は光らせない）。
"""
import litwin
import vehicles as V
from common import box, light_mat, mat, player_paint
from road_vehicle_parts import arch_wheel, base_materials, lin, paint, place, skirt
from roof_parts import roof_marks
from vehicle_parts import extrude_roof, hull, roof_profile, side_y

CELL = 256
ORIGIN_Y = 192
VARIANTS = V.DIRECTIONS

SCALE = (9 * V.M_PER_UNIT / 12.0, 1.22, 1.30)
L, W = 12.0, 2.5
HW = W / 2
H, EAVE = 3.26, 2.99                 # 前の低い屋根の頂と、丸みの始まり（これより低いと、前が奥になる向き w・n で外接枠の上の端が 2px より下がる）
Z_LOW, Z_SILL = 0.3, 0.7             # 会社の色の面の下と上（左右の低い床の所）
Z_SILL_F, Z_SILL_R = 1.24, 1.5       # 前と後ろの、会社の色の面の上（前は 0.96 だと、向き se で会社の色が絵の 5% に足りない）
Z_WHEEL, Z_STEP = 1.1, 1.22          # 左右の、前輪の所と、後輪から後ろの、会社の色の面の上（1.24 だと、光る窓の上の端が前の窓と 1px ずれる）
RIB_TOP = 2.96                       # 窓の黒い帯の上の端
WIN_TOP = 2.86
WIN_EDGE = 0.2                       # 光る窓の上の端に残す、元のガラスの高さ
WHEELS = (-2.25, -9.9)
DOORS = ((-1.5, -0.14), (-7.16, -5.66))
RISE = -9.2                          # ここ（後輪の覆いの前の縁）から後ろは、会社の色の面が Z_STEP まで上がる。光る窓は長方形だけ（litwin.align）なので、斜めにはできない
ROOF_BACK = -7.72                    # 低い屋根の後ろの端（高い段の中に隠れる）
REAR = (-11.97, -7.0, 3.57)          # 屋根の高い段: 後ろ・前の x、上の端（3.62 だと真横で外接枠の上の端が 2px を超えて出る）
FWHEEL = (-3.06, -1.5)               # 前輪の所の、会社の色の面
# 窓の列: (後ろの x, 前の x, 窓の下の黒い帯の下の端, 枚数)
RUNS = {-1: ((-11.8, RISE, Z_STEP, 2), (RISE, FWHEEL[0], Z_SILL, 4), (*FWHEEL, Z_WHEEL, 1)),
        1: ((-11.8, RISE, Z_STEP, 2), (RISE, DOORS[1][0], Z_SILL, 1), (DOORS[1][1], FWHEEL[0], Z_SILL, 2), (*FWHEEL, Z_WHEEL, 1))}
RED = (176, 50, 44)
UPPER = (212, 214, 216)
ROOF = (204, 206, 208)


def materials():
    m = base_materials("lowf")
    m["red"] = paint("lowf_red", RED, height=1.2, sat=0.9)
    m["lamp"] = mat("lowf_lampface", (0.92, 0.80, 0.42), rough=0.7, spec=0.2)
    m["cream"] = paint("lowf_cream", UPPER, gain=1.05, grime=0.0)
    m["roof"] = mat("lowf_roof", lin(ROOF, 1.08), rough=0.8, spec=0.25, noise=(2.0, 0.04), bump=(60, 0.03),
                    base_node=roof_marks(lin(ROOF, 1.08), seams=(-2.4, -4.7), seam_k=0.8, half=0.12))
    m["grille"] = mat("lowf_grille", (0.16, 0.16, 0.165), rough=0.7, spec=0.2)
    m["amber"] = mat("lowf_dest", (0.62, 0.42, 0.10), rough=0.4)
    return m


def lit(m):
    return dict(m, window=light_mat(m["glass"], "window"), lamp=light_mat(m["lamp"], "lamp"), tail=light_mat(m["tail"], "tail"))


def body(P, m):
    box("lower", -L, 0, -HW, HW, Z_LOW, Z_SILL, m["red"], bevel=0.04, parent=P)
    box("upper", -L, 0, -HW, HW, Z_SILL - 0.02, EAVE, m["cream"], bevel=0.04, parent=P)
    extrude_roof("roof", roof_profile(HW - 0.02, EAVE - 0.06, H - EAVE + 0.06, 4.5), ROOF_BACK, -0.06, m["roof"], P)
    skirt(P, m, -0.02, -L + 0.02, HW, 0.02, Z_LOW + 0.05, WHEELS, arch=0.66)
    # 前と後ろの色の面は、左右より高い所まである
    box("lowf", -0.03, 0.012, -HW + 0.005, HW - 0.005, Z_SILL - 0.06, Z_SILL_F, m["red"], parent=P)
    box("lowr", -L - 0.012, -L + 0.03, -HW + 0.005, HW - 0.005, Z_SILL - 0.06, Z_SILL_R, m["red"], parent=P)
    for q in (-1, 1):
        ys = side_y(q, HW, -0.03, 0.006)
        box(f"step{q}", -L + 0.02, RISE, *ys, Z_SILL - 0.04, Z_STEP, m["red"], parent=P)
        box(f"fwh{q}", *FWHEEL, *ys, Z_SILL - 0.04, Z_WHEEL, m["red"], parent=P)
    # 屋根の高い段: 車体の幅いっぱいで、前の端は斜めに下がる。左右に通風の格子、上に細い格子
    x0, x1, top = REAR
    hull("rear", [(x, q * y, z) for q in (-1, 1) for x, y, z in (
        (x0, HW - 0.01, EAVE - 0.08), (x1, HW - 0.01, EAVE - 0.08), (x0, HW - 0.01, top - 0.14), (x1 - 1.15, HW - 0.01, top - 0.14),
        (x0 + 0.1, HW - 0.16, top), (x1 - 1.35, HW - 0.16, top))], m["roof"], P)
    for q in (-1, 1):
        box(f"grille{q}", -11.4, -8.5, *side_y(q, HW, -0.03, 0.006), 3.12, 3.4, m["grille"], parent=P)
    for k in range(3):
        xc = -11.0 + k * 1.1
        box(f"slot{k}", xc - 0.2, xc + 0.2, -0.7, 0.7, top - 0.05, top + 0.01, m["grille"], parent=P)


def sides(P, m):
    e = HW + 0.005
    for s in (-1, 1):
        ys = side_y(s, e, -0.03, 0.02)
        for r, (x0, x1, z, n) in enumerate(RUNS[s]):
            box(f"ribbon{s}{r}", x0, x1, *side_y(s, e, -0.03, 0.006), z, RIB_TOP, m["dark"], parent=P)
            w = (x1 - x0) / n
            for k in range(n):
                a, b = x0 + k * w + 0.08, x0 + (k + 1) * w - 0.08
                box(f"wg{s}{r}{k}", a, b, *ys, z + 0.07, WIN_TOP - WIN_EDGE, m["window"], parent=P)
                box(f"we{s}{r}{k}", a, b, *ys, WIN_TOP - WIN_EDGE, WIN_TOP, m["glass"], parent=P)
    box("drvrib", FWHEEL[1], -0.1, *side_y(-1, e, -0.03, 0.006), Z_WHEEL, RIB_TOP, m["dark"], parent=P)
    box("drvwin", FWHEEL[1] + 0.08, -0.16, *side_y(-1, e, -0.03, 0.02), Z_WHEEL + 0.06, WIN_TOP, m["glass"], parent=P)
    box("drvlow", FWHEEL[1], -0.02, *side_y(-1, HW, -0.03, 0.006), Z_SILL - 0.04, Z_WHEEL, m["red"], parent=P)
    for k, (x0, x1) in enumerate(DOORS):
        box(f"door{k}", x0, x1, *side_y(1, e, -0.03, 0.025), 0.32, RIB_TOP, m["cream"], bevel=0.02, parent=P)
        xm, f = (x0 + x1) / 2, 0.15
        box(f"doord{k}", x0 + f, x1 - f, *side_y(1, e, -0.02, 0.03), 0.38, 2.8, m["dark"], parent=P)
        for q, (a, b) in enumerate(((x0 + f, xm - 0.05), (xm + 0.05, x1 - f))):
            box(f"dg{k}{q}", a, b, *side_y(1, e, -0.02, 0.036), 0.5, 2.78, m["glass"], parent=P)


def front(P, m):
    # 1 枚の大きな窓（柱無し）と、その上の行先表示を、1 つの黒い面にまとめる
    box("ws", -0.03, 0.012, -HW + 0.05, HW - 0.05, Z_SILL_F, 3.02, m["dark"], bevel=0.02, parent=P)
    box("wsg", -0.02, 0.018, -HW + 0.11, HW - 0.11, Z_SILL_F + 0.06, 2.72, m["glass"], parent=P)
    box("destl", -0.01, 0.02, -0.72, 0.72, 2.79, 2.97, m["amber"], parent=P)
    for s in (-1, 1):
        box(f"hlh{s}", -0.03, 0.015, s * 0.93 - 0.25, s * 0.93 + 0.25, 0.54, 0.86, m["dark"], bevel=0.03, parent=P)
        box(f"hl{s}", -0.01, 0.02, s * 0.93 - 0.2, s * 0.93 + 0.2, 0.58, 0.83, m["lamp"], bevel=0.03, parent=P)
    box("bumper", -0.1, 0.015, -HW + 0.05, HW - 0.05, 0.12, 0.34, m["frame"], bevel=0.04, parent=P)


def back(P, m):
    z0, z1 = 1.72, 2.7
    box("rw", -L - 0.015, -L + 0.03, -0.92, 0.92, z0 - 0.06, z1 + 0.05, m["dark"], bevel=0.03, parent=P)
    top = z1 - WIN_EDGE + 0.043
    box("rwg", -L - 0.02, -L + 0.02, -0.82, 0.82, z0, top, m["window"], parent=P)
    box("rwe", -L - 0.02, -L + 0.02, -0.82, 0.82, top, z1, m["glass"], parent=P)
    for s in (-1, 1):
        box(f"tl{s}", -L - 0.02, -L, s * 1.0 - 0.12, s * 1.0 + 0.12, 0.72, 1.16, m["tail"], parent=P)
    box("rbump", -L - 0.015, -L + 0.1, -HW + 0.05, HW - 0.05, 0.12, 0.36, m["frame"], bevel=0.04, parent=P)


def build(variant):
    P = place("lowfloor_bus", variant, SCALE)
    m = lit(materials())
    body(P, m)
    sides(P, m)
    front(P, m)
    back(P, m)
    for k, x in enumerate(WHEELS):
        for s in (-1, 1):
            arch_wheel(P, m, f"{k}{s}", x, s, HW, r=0.48, arch=0.64, z_arch=(0.3, 1.05))
    litwin.align(P, edge=False)
    player_paint(P, {m["red"]: 0})   # 窓の下を会社の色1 に（面の向きで段が違う）
    return P
