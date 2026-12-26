"""路線バス（pak256_city_bus。バスの世代 2）の Blender モデル（#763）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（tools/vehicles.py の DIRECTIONS）。
形の作りはバス（objects/vehicle/road/bus/blender/bus.py）を下敷きにした（置き方・帯の 4 面と段・灯り・車輪のアーチ）。
- 1958 年ごろの路線バス: 平らな前面・大きな窓・丸い屋根の縁。窓の下は会社の色1、窓から上は淡い灰、屋根は淡い灰色（元は下が赤、上がクリーム）。
- 窓の下（下の赤の面と、窓の下の帯 1.2〜1.5m）は会社の色1 の面（#821。路面電車・モノレールと同じ「窓の下だけ」）。前 = 段 5、左右 = 段 4、後ろ = 段 3。
  窓から上の車体（元のクリーム）は淡い灰。帯は common.player_mat、下の赤は build の末尾の common.player_paint で会社の色にする。下に塗る色は灰色。
- 扉は右側（進む向きの右）の前の端（前輪の前。帯を切って下まで）。左の側面の前は運転席の窓。窓は両側とも 6 枚。
- 夜の灯り: 左右と後ろの窓・前照灯・尾灯を不透明の光る色にする（車体の外の光は昼にも見えるので置かない。docs/player-color.md「夜と灯りの色」）。
  光る窓は上の端の WIN_EDGE を元のガラスで残す。前の窓・運転席の横の窓・扉・行先表示は光らせない（昼の顔つきを変えず、扉が夜に一番明るくならないように）。
- 大きさは Blender にする前の PIL の絵（draw_vehicles.py の pak256_city_bus）と同じ: 実物 12m × 2.5m × 3.3m を親の拡大 (14.85/12, 1.22, 1.30) で描く。
"""
import litwin
import vehicles as V
from common import box, light_mat, mat, player_mat, player_paint
from road_vehicle_parts import arch_wheel, base_materials, lin, paint, place, skirt
from roof_parts import roof_marks
from vehicle_parts import extrude_roof, roof_profile, side_y

CELL = 256
ORIGIN_Y = 192
VARIANTS = V.DIRECTIONS

SCALE = (9 * V.M_PER_UNIT / 12.0, 1.22, 1.30)
L, W = 12.0, 2.5
HW = W / 2
H = 3.3
EAVE = 3.0                          # 屋根の丸みの始まり（前の PIL の絵の面取りの肩 3.3 - 0.32 にほぼ同じ）
BAND_Z = (1.2, 1.5)
WIN_Z = (1.58, 2.62)
PILLAR = (-0.1, 0.1)    # 幅の倍率が 1.22 と小さいので、1px になるよう 0.2m にする
FRONT_WIN_Z = (1.55, 2.7)
WIN_EDGE = 0.13                     # 光る窓の上の端に残す、元のガラスの高さ（絵で約 1px。昼に灰色一色で平らに見えないように）
BAND_STEP = {"front": 5, "left": 4, "right": 4, "back": 3}
WHEELS = (-2.6, -8.7)
DOOR = (-1.05, -0.12)               # 右の側面の前の扉（前の端からの x）
RED = (176, 50, 44)
UPPER = (208, 210, 212)             # 窓から上の車体（淡い灰。会社の色にしない）
ROOF = (204, 206, 208)
BAND = (128, 128, 132)
SEAMS, SEAM_K = (-4.67, -8.23), 0.8  # 屋根の板の継ぎ目の x（窓の柱の位置）と濃さ（地の色の倍率。約 2px）（#1243）
HATCHES = (-2.9, -9.95)             # 屋根の換気のふた（低い四角）の x
HATCH = (0.42, 0.4, 0.1)            # ふたの前後の半分・左右の半分・屋根からの高さ


# 塗りの彩度（sat）は、描くと前の PIL の絵より 0.1 ほど淡くなる分を先に上げる（road_vehicle_parts.vivid）
def materials():
    m = base_materials("city")
    m["red"] = paint("city_red", RED, height=1.2, sat=0.9)
    # 昼の前照灯は淡い黄色の塗りを下地にする（灰色の小さい面では見えなかった）。夜に光る色は build の lit で足す
    m["lamp"] = mat("city_lampface", (0.92, 0.80, 0.42), rough=0.7, spec=0.2)
    m["cream"] = paint("city_cream", UPPER, gain=1.05, grime=0.0)
    m["roof"] = mat("city_roof", lin(ROOF, 1.08), rough=0.8, spec=0.25, noise=(2.0, 0.04), bump=(60, 0.03),
                    base_node=roof_marks(lin(ROOF, 1.08), seams=SEAMS, seam_k=SEAM_K, half=0.12))
    m["hatch"] = mat("city_hatch", (0.42, 0.415, 0.405), rough=0.7, spec=0.25)
    m["amber"] = mat("city_dest", (0.62, 0.42, 0.10), rough=0.4)
    m["chrome"] = mat("city_chrome", (0.55, 0.56, 0.58), rough=0.25, metal=0.9)
    for face, step in BAND_STEP.items():
        m["band_" + face] = player_mat(mat("city_band_" + face, lin(BAND, 1.1), rough=0.4, spec=0.5), step)
    return m


def lit(m):
    """夜に灯る窓と灯（tools/lights.py。車両には front が無いので、不透明の光る色に置き換える）。"""
    return dict(m, window=light_mat(m["glass"], "window"), lamp=light_mat(m["lamp"], "lamp"), tail=light_mat(m["tail"], "tail"))


def body(P, m):
    # 下の赤（スカートの上から帯まで）・上のクリーム（帯から屋根の肩まで）・丸い屋根（淡い灰色。屋根の板を別に載せると、縁が明るい線になった）
    # 角の丸みは小さく（0.04m）。大きいと、角で帯の角が丸みの外に 1px 出て、細い線に見えた
    box("lower", -L, 0, -HW, HW, 0.45, BAND_Z[0] + 0.02, m["red"], bevel=0.04, parent=P)
    box("upper", -L, 0, -HW, HW, BAND_Z[1] - 0.02, EAVE, m["cream"], bevel=0.04, parent=P)
    extrude_roof("roof", roof_profile(HW - 0.02, EAVE - 0.06, H - EAVE + 0.06, 3.2), -L + 0.06, -0.06, m["roof"], P)
    for k, x in enumerate(HATCHES):
        box(f"hatch{k}", x - HATCH[0], x + HATCH[0], -HATCH[1], HATCH[1], H - 0.04, H + HATCH[2], m["hatch"], bevel=0.03, parent=P)
    skirt(P, m, 0.0, -L, HW, 0.02, 0.5, WHEELS, arch=0.72)


def band(P, m):
    """窓の下の帯（会社の色）を前・左・右・後ろの 4 枚で巻く（bus.py と同じ）。上下の赤・クリームより 0.02m 外。
    側面の帯は車体の前後の端で止め、前後の帯は車体の幅で止める（前後・左右へはみ出すと、拡大で端に 1px の線が出た）。"""
    z0, z1 = BAND_Z
    for s, face in ((1, "right"), (-1, "left")):
        y0, y1 = side_y(s, HW, -0.02, 0.02)
        box(f"band_{face}", -L + 0.005, -0.005, y0, y1, z0, z1, m["band_" + face], parent=P)
    # 前の帯は前照灯の囲いの上まで下へ広げる（前から見える向き se で、帯の面積を車体の 3% より大きくする。bus.py と同じ考え）
    box("band_front", -0.02, 0.02, -HW + 0.005, HW - 0.005, 1.03, z1, m["band_front"], parent=P)
    box("band_back", -L - 0.02, -L + 0.02, -HW + 0.005, HW - 0.005, z0, z1, m["band_back"], parent=P)


def sides(P, m):
    e = HW + 0.005
    n, f0, f1, gap = 6, 1.2, L - 0.3, 0.17
    step = (f1 - f0 + gap) / n
    wins = [(-(f0 + k * step + step - gap), -(f0 + k * step)) for k in range(n)]
    for s in (-1, 1):
        for k, (x0, x1) in enumerate(wins):
            yf0, yf1 = side_y(s, e, -0.03, 0.0)
            box(f"wf{s}{k}", x0 - 0.05, x1 + 0.05, yf0, yf1, WIN_Z[0] - 0.05, WIN_Z[1] + 0.04, m["dark"], bevel=0.03, parent=P)
            yg0, yg1 = side_y(s, e, -0.03, 0.02)
            box(f"wg{s}{k}", x0, x1, yg0, yg1, WIN_Z[0], WIN_Z[1] - WIN_EDGE, m["window"], parent=P)
            box(f"we{s}{k}", x0, x1, yg0, yg1, WIN_Z[1] - WIN_EDGE, WIN_Z[1], m["glass"], parent=P)
    # 左: 運転席の窓。右: 扉（帯を切って下まで。2 枚の戸のガラス）
    yf0, yf1 = side_y(-1, e, -0.03, 0.02)
    box("drvwin", -1.0, -0.18, yf0, yf1, WIN_Z[0], WIN_Z[1], m["glass"], parent=P)
    x0, x1 = DOOR
    y0, y1 = side_y(1, e, -0.03, 0.035)
    box("door", x0, x1, y0, y1, 0.5, 2.7, m["dark"], bevel=0.03, parent=P)
    xm = (x0 + x1) / 2
    y0, y1 = side_y(1, e, -0.02, 0.04)
    box("dg0", x0 + 0.07, xm - 0.03, y0, y1, 0.7, 2.6, m["glass"], parent=P)
    box("dg1", xm + 0.03, x1 - 0.07, y0, y1, 0.7, 2.6, m["glass"], parent=P)


def front(P, m):
    box("ws", -0.03, 0.012, -HW + 0.12, HW - 0.12, FRONT_WIN_Z[0] - 0.06, FRONT_WIN_Z[1] + 0.06, m["dark"], bevel=0.03, parent=P)
    for s in (-1, 1):
        y0, y1 = (0.05, HW - 0.17) if s > 0 else (-HW + 0.17, -0.05)
        box(f"wsg{s}", -0.02, 0.02, y0, y1, *FRONT_WIN_Z, m["glass"], parent=P)
    # 2 枚の窓の間の柱（車体の色）。前の PIL の絵の 1px の柱に合わせ、画素の列にそろうように中心から少しずらす
    box("wspost", -0.03, 0.03, PILLAR[0], PILLAR[1], FRONT_WIN_Z[0] - 0.06, FRONT_WIN_Z[1] + 0.06, m["cream"], parent=P)
    # 行先表示（光らない淡い橙の面と暗い枠）
    box("dest", -0.03, 0.015, -0.9, 0.9, 2.78, 3.0, m["dark"], parent=P)
    box("destl", -0.01, 0.02, -0.8, 0.8, 2.81, 2.97, m["amber"], parent=P)
    # 前の部品は前の端から 0.02m までしか出さない（w・e 向きで端に 1px の突起が出た）
    # 前照灯: 暗い囲いの中の淡い面（帯の下の赤の面に。前の PIL の絵の 0.72〜0.95m）
    for s in (-1, 1):
        box(f"hlh{s}", -0.03, 0.015, s * 0.95 - 0.26, s * 0.95 + 0.26, 0.64, 1.02, m["dark"], bevel=0.03, parent=P)
        box(f"hl{s}", -0.01, 0.02, s * 0.95 - 0.21, s * 0.95 + 0.21, 0.69, 0.97, m["lamp"], bevel=0.03, parent=P)
    box("grill", -0.02, 0.02, -0.5, 0.5, 0.7, 0.98, m["mesh"], parent=P)
    box("bumper", -0.1, 0.02, -HW + 0.08, HW - 0.08, 0.22, 0.45, m["chrome"], bevel=0.04, parent=P)   # 前の端から出さない（側面の向きで端の突起に見えた）


def back(P, m):
    box("rw", -L - 0.015, -L + 0.03, -0.75, 0.75, 1.85, 2.6, m["dark"], bevel=0.03, parent=P)
    top = 2.55 - WIN_EDGE + 0.043   # 光る窓の上の端。標本 1 つ分（0.043m）上げて画素の境にそろえる（端が画素の 2/3 だと、四隅が光らず、夜に角の欠けた窓になる。#963）
    box("rwg", -L - 0.02, -L + 0.02, -0.70, 0.70, 1.9, top, m["window"], parent=P)   # 半幅 0.70m = 真後ろで 12px（0.68m では 11px に丸まり、光る面が枠の中で片側に寄った。#1012）
    box("rwe", -L - 0.02, -L + 0.02, -0.70, 0.70, top, 2.55, m["glass"], parent=P)
    for s in (-1, 1):
        box(f"tl{s}", -L - 0.02, -L + 0.0, s * 0.95 - 0.13, s * 0.95 + 0.13, 0.75, 1.1, m["tail"], parent=P)
    box("rgrill", -L - 0.015, -L + 0.02, -0.5, 0.5, 0.7, 1.05, m["mesh"], parent=P)   # 後ろの機関の格子（絵で前の格子と同じ約 3px の高さになる値。#1243）
    box("rbump", -L - 0.02, -L + 0.1, -HW + 0.1, HW - 0.1, 0.25, 0.48, m["chrome"], bevel=0.04, parent=P)


def build(variant):
    P = place("city_bus", variant, SCALE)
    m = lit(materials())
    body(P, m)
    band(P, m)
    sides(P, m)
    front(P, m)
    back(P, m)
    for k, x in enumerate(WHEELS):
        for s in (-1, 1):
            arch_wheel(P, m, f"{k}{s}", x, s, HW, r=0.5, arch=0.72, z_arch=(0.4, 1.18))
    litwin.align(P, edge=False)   # 光る面を向きごとに画素の境にそろえる（斜めの向きで窓の列ごとの高さがそろわず、角が欠けていた。#1012）
    player_paint(P, {m["red"]: 0})   # 下の赤の面を会社の色1 に（面の向きで段が違う。帯と同じ段）
    return P
