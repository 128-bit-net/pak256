"""路面電車（pak256_tram）と市電（pak256_city_tram。世代 2）が共有する車体の部品（#764）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る）。2 つのモデル（tramcar.py・city_tram.py）は
`build_tram(variant, style)` を呼ぶだけ。大きさと位置の決まりは objects/vehicle/tram/draw_tram.py の表と同じ。

- 置き方: 線路の車両の決まり（emu の build_car と同じ）。線路の中心に前の端を置き、V.HEADING に前を向け、親を
  (1, RAIL_WIDTH_SCALE, RAIL_HEIGHT_SCALE) 倍する。車輪の下端は V.RAIL_WHEEL_DROP_PX だけ下げる。
- 大きさ: 長さ length 7 × 1.65m = 11.55m、幅 2.2m、床 0.7m、屋根 3.5m（市電は面取りの屋根の頂 3.65m）。台車（暗い下回り）は
  前の端から 1 単位の内の 5 単位・幅 1.8m（draw_tram.boxes）。外接枠は決まりと ±2px（tools/test_vehicle_tram.py）。
- 前後同形。扉は両側面の両端（4 か所）。会社の色1 は窓の下（腰から窓の下端まで。窓の上の車体は淡い灰。戸は窓の下の半分が色1 の 2 段下、上は灰。#820）。連結のすき間は gap.trim_ends。灯り（前照灯・行き先の表示）は昼に光らせない。
- 夜の灯り（#963。線路の車両と同じ決まり）: 客室の側窓（上の端の WIN_EDGE は元のガラス）と、前の端の前照灯・後ろの端の尾灯だけを光らせる。
  前後の端の窓（運転台）・扉の窓・行き先の表示は光らせない。前照灯は腰の高さにあるので、連結した編成の中間では隣の車両に隠れる。
- 集電装置: 屋根の真ん中のくの字の腕と、線路を横切る舟。舟の上は架線の高さ（地面から WIRE_PX = 36px）。屋根に影を落とさない。
- 色は前の仮の絵に寄せる。描くと彩度が落ちるので、塗りの彩度を road_vehicle_parts.paint の sat で先に上げる（art-style の 3 章）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import math

import gap
import litwin
import vehicles as V
from common import G, PLAYER_UNDER, box, cyl, keep_color, light_mat, mat, pivot, player_paint
from road_vehicle_parts import paint
from vehicle_parts import bar, extrude_roof, mesh, roof_profile, side_y

L = 7 * V.M_PER_UNIT    # 描く長さ 11.55m（length 7）
HW = 2.2 / 2            # 幅の半分（拡大前）
FLOOR = 0.7             # 床の下面（台車の上）
WIRE_Z = 36 / (V.PX_PER_M_Z * V.RAIL_HEIGHT_SCALE)   # 架線の高さ（拡大前の m。draw_tram.WIRE_PX = 36px）
SHOE_HALF = 0.055 * V.M_PER_TILE / V.RAIL_WIDTH_SCALE  # 舟の長さの半分（拡大前）
TAIL_Y, TAIL_HALF = 0.62, 0.15   # 尾灯の中心と幅の半分（拡大前の m。縮めても画素の過半を占める大きさ）
ARM = (0.11, 0.18)     # 集電装置の腕の y の幅の半分と縦の太さ t（拡大前の m。拡大の後で約 2px）

WIN_EDGE = 0.13         # 光る窓の上の端に残す、元のガラスの高さ（絵で約 1px。昼に灰色一色で平らに見えないように。#963）
C_LIT_DROP = 0.047      # 市電の光る窓の下の端を下げる量（標本 1 つ分。画素の境にそろえる。下の端が画素の 2/3 だと、四隅が光らず、夜に角の欠けた窓になる。#963）

# 台車（draw_tram.boxes の bogie: 前の端から 1 単位の内、5 単位、幅 1.8m）
BOGIE_X = (-V.M_PER_UNIT, -L + V.M_PER_UNIT)
BOGIE_HW = 1.8 / 2
WHEEL_R = 0.33
WHEEL_BASE = 1.6

# 路面電車（世代 1）
T_EAVE = 3.32           # 側面の上（その上は浅い丸屋根で頂 3.55m。外接の上の端を前の仮の絵にそろえる高さ）
T_ROOF_TOP = 3.55
T_BAND = 1.7            # 会社の色の面（窓の下）の上。窓の下端と同じ
T_WIN = (1.7, 2.8)      # 窓の下端と上端
T_DOOR = (0.46, 1.88)   # 扉（前の端からの距離。前後対称）
T_WINS = 4              # 扉の間の側窓
# 市電（世代 2）
C_BELT = 1.72           # 会社の色の面（窓の下）の上。窓の下端と同じ
C_WIN = (1.72, 2.78)
C_SHOULDER = 3.33       # 屋根の縁の丸みの下
C_ROOF_TOP = 3.65
C_ROUND_IN = (0.2, 0.2 / V.RAIL_WIDTH_SCALE)   # 屋根の縁で内へ寄せる幅（x・y。拡大の後で 0.2m）
C_CORNER = (0.25, 0.25 / V.RAIL_WIDTH_SCALE)   # 平面の角の丸み（x・y。拡大の後で丸く見える）
C_DOOR = (0.42, 1.42)   # 折り戸（前の端からの距離）
C_WINS = 7
C_PILLAR = 0.4          # 窓の柱（2〜3px。8 方向で同じ太さに読める）


def materials(style):
    m = {}
    if style == "city":
        m["roof"] = paint("ct_roof", (182, 185, 190), gain=1.0, rough=0.6, grime=0.0)
        m["lamp"] = keep_color(mat("ct_lamp", (0.86, 0.78, 0.42), rough=0.25, spec=0.6))
    else:
        m["roof"] = paint("tr_roof", (150, 152, 156), gain=1.1, rough=0.6, grime=0.0)
        m["lamp"] = keep_color(mat("tr_lamp", (0.80, 0.76, 0.56), rough=0.25, spec=0.6))
    # 会社の色（#820。docs/player-color.md）: 窓の下だけ色1（面は build_tram の終わりの player_paint で面の向きごとの段に替える。ここの色は下に描く灰）。
    # 窓の上の車体は淡い灰。戸は窓の下の半分だけ色1 の 2 段下で、上は戸の灰（窓の縁に色のかけらを残さない）
    m["pc"] = mat(f"{style}_pc", PLAYER_UNDER, rough=0.45, spec=0.55)
    m["body"] = mat(f"{style}_light", (0.55, 0.56, 0.55), rough=0.42, spec=0.6)
    m["band"] = m["pc"]
    m["door"] = mat(f"{style}_pc_door", PLAYER_UNDER, rough=0.5)
    m["door_up"] = mat(f"{style}_door_up", (0.40, 0.41, 0.42), rough=0.5)
    m["glass"] = mat("tram_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["tail"] = mat("tram_tail", (0.50, 0.05, 0.04), rough=0.3)
    m["dark"] = mat("tram_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["sign"] = mat("tram_sign", (0.62, 0.60, 0.52), rough=0.35, spec=0.4)     # 行き先の表示（光らない淡い面）
    m["frame"] = mat("tram_frame", (0.03, 0.03, 0.033), rough=0.6, noise=(4.0, 0.08))
    m["bogie"] = mat("tram_bogie", (0.07, 0.07, 0.075), rough=0.6, noise=(5.0, 0.1))
    m["steel"] = mat("tram_steel", (0.40, 0.41, 0.43), rough=0.45, metal=0.9, bump=(80, 0.05))
    m["pole"] = mat("tram_pole", (0.03, 0.032, 0.036), rough=0.5, metal=0.4)
    return m


def lit(m):
    """夜に灯る窓と灯（tools/lights.py。#963）。元の材質も残し、光らせる部品だけに window・*_lit を使う。"""
    return dict(m, window=light_mat(m["glass"], "window"), lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(m["tail"], "tail"))


def mirror_x(x0, x1):
    """前の端からの距離 x0..x1 の範囲を、前の半分と後ろの半分の (前, 後) の x の組で返す（前後対称）"""
    return ((-x0, -x1), (-L + x1, -L + x0))


def rounded_plan(x0, x1, hw, r, n=6):
    """角を丸めた長方形（平面）の点 (x, y)。x0 < x1。r = (rx, ry)。前の右の角から後ろの右・後ろの左・前の左の順に回る"""
    rx, ry = r
    pts = []
    for cx, cy, a0 in ((x1 - rx, hw - ry, 0.0), (x0 + rx, hw - ry, 90.0), (x0 + rx, -hw + ry, 180.0), (x1 - rx, -hw + ry, 270.0)):
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return pts


def prism(name, plan, z0, z1, m, P):
    """平面 plan を z0..z1 に押し出した柱。側面の角の丸みはなめらかに。上と下の面は側面と頂点を分ける（丸みの陰が縦に付かない）"""
    n = len(plan)
    verts = [G(x, y, z) for z in (z0, z1) for (x, y) in plan]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    smooth = [i for i in range(n) if not _straight(plan, i)]
    o = 2 * n
    verts += [G(x, y, z) for z in (z0, z1) for (x, y) in plan]
    faces.append(tuple(range(o + n - 1, o - 1, -1)))
    faces.append(tuple(range(o + n, o + 2 * n)))
    return mesh(name, verts, faces, m, P, smooth=smooth)


def _straight(plan, i):
    """plan の i 番の辺が長い直線の辺（角の丸みでない）か"""
    (xa, ya), (xb, yb) = plan[i], plan[(i + 1) % len(plan)]
    return math.hypot(xb - xa, yb - ya) > 0.5


def round_roof(name, x0, x1, hw, r, z0, rise, inset, m, P, k=6):
    """角を丸めた平面の縁を、外周から内へ丸めて上げた屋根（市電）。上の平らな面は頂点を分けて平らに"""
    rings = []
    for j in range(k + 1):
        u = math.pi / 2 * j / k
        dx, dy = inset[0] * (1 - math.cos(u)), inset[1] * (1 - math.cos(u))
        z = z0 + rise * math.sin(u)
        rings.append([(x, y, z) for x, y in rounded_plan(x0 + dx, x1 - dx, hw - dy, r)])
    n = len(rings[0])
    verts = [G(*p) for ring in rings for p in ring]
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(k) for i in range(n)]
    smooth = list(range(len(faces)))
    o = len(verts)
    verts += [G(*p) for p in rings[-1]]
    faces.append(tuple(range(o, o + n)))
    return mesh(name, verts, faces, m, P, smooth=smooth)


def underframe(P, m):
    """台車の暗い下回り（draw_tram の bogie の箱）: 台枠の箱と 2 軸の台車 2 つ。前後の台車の車輪の外の端が箱の前後の端に来る"""
    xf, xr = BOGIE_X
    box("uframe", xr + 0.05, xf - 0.05, -BOGIE_HW + 0.06, BOGIE_HW - 0.06, 0.4, FLOOR + 0.02, m["frame"], parent=P)
    for tag, c in (("f", xf - WHEEL_R - 0.02 - WHEEL_BASE / 2), ("r", xr + WHEEL_R + 0.02 + WHEEL_BASE / 2)):
        for s in (-1, 1):
            y0, y1 = side_y(s, BOGIE_HW - 0.12, 0.0, 0.1)
            box(f"sf{tag}{s}", c - WHEEL_BASE / 2 - 0.3, c + WHEEL_BASE / 2 + 0.3, y0, y1, 0.22, 0.62, m["bogie"], bevel=0.04, parent=P)
            for k in (-1, 1):
                x = c + k * WHEEL_BASE / 2
                cyl(f"wh{tag}{s}{k}", x, s * (BOGIE_HW - 0.2), WHEEL_R, WHEEL_R, 0.12, "y", m["steel"], verts=24, parent=P)
                ya, yb = side_y(s, BOGIE_HW - 0.02, 0.0, 0.03)
                box(f"ab{tag}{s}{k}", x - 0.16, x + 0.16, ya, yb, 0.2, 0.46, m["bogie"], bevel=0.03, parent=P)
            ya, yb = side_y(s, BOGIE_HW - 0.02, -0.02, 0.02)
            box(f"spr{tag}{s}", c - 0.32, c + 0.32, ya, yb, 0.34, 0.6, m["bogie"], bevel=0.03, parent=P)


def collector(P, m, roof_z):
    """屋根の真ん中のくの字の腕と舟（位置: 台は真ん中の 0.53m 後ろ、膝は 1.45m 前、舟は真ん中の真上で
    架線の高さ）。腕・舟は前の仮の絵と同じ 2px 前後の太さ（腕の間の屋根が 8 方向で見える）。屋根に影を落とさない"""
    c = -L / 2
    knee = (roof_z + WIRE_Z) / 2
    base_x = c - 0.53
    arm_y, arm_t = ARM
    objs = [
        box("cbase", base_x - 0.3, base_x + 0.3, -0.45, 0.45, roof_z - 0.06, roof_z + 0.1, m["pole"], bevel=0.02, parent=P),
        box("cspring", base_x - 0.1, base_x + 0.3, -0.1, 0.1, roof_z + 0.06, roof_z + 0.26, m["pole"], bevel=0.02, parent=P),
        bar("carm1", (base_x, roof_z + 0.22), (c + 1.45, knee), -arm_y, arm_y, m["pole"], P, t=arm_t),
        bar("carm2", (c + 1.45, knee), (c, WIRE_Z - 0.18), -arm_y, arm_y, m["pole"], P, t=arm_t),
        box("cshoe", c - 0.15, c + 0.15, -SHOE_HALF, SHOE_HALF, WIRE_Z - 0.12, WIRE_Z + 0.04, m["pole"], parent=P),
    ]
    for o in objs:   # 影も、屋根に映る照り返しも出さない（屋根の上で灰のしみに見えた）
        o.visible_shadow = False
        o.visible_diffuse = False
        o.visible_glossy = False


def end_frame(sgn, x_face):
    """端の面の飾りの x の範囲（面から外へ a..b）を返す関数。sgn は外の向き"""
    def xr(a, b):
        return (x_face + a, x_face + b) if sgn > 0 else (x_face - b, x_face - a)
    return xr


def tram_ends(P, m, style, x_front):
    """両端の運転台（前後同形）: 前面の窓・行き先の表示・前照灯・下の暗い梁。x_front は車体の前の面の x（後ろは −L − x_front）。
    前の端（sgn > 0）は前照灯だけ、後ろの端は尾灯だけを光らせる（#963）"""
    for tag, face, sgn in (("f", x_front, 1), ("r", -L - x_front, -1)):
        xr = end_frame(sgn, face)
        if style == "city":
            wins = ((-0.8, -0.11), (0.11, 0.8))
            zw = C_WIN
            sign = (2.9, 3.2, 0.42)
        else:
            wins = ((-0.92, -0.43), (-0.21, 0.21), (0.43, 0.92))
            zw = T_WIN
            sign = (2.88, 3.14, 0.45)
        for k, (y0, y1) in enumerate(wins):   # 窓ごとの暗い枠（間の柱は車体の色で残す）
            xa, xb = xr(-0.02, 0.02)
            box(f"fwf{tag}{k}", xa, xb, y0 - 0.04, y1 + 0.04, zw[0] - 0.05, zw[1] + 0.04, m["dark"], parent=P)
            xa, xb = xr(-0.01, 0.03)
            box(f"fw{tag}{k}", xa, xb, y0, y1, zw[0], zw[1], m["glass"], parent=P)
        # 行き先の表示（暗い枠の中の淡い面。光らない）
        z0, z1, hw = sign
        xa, xb = xr(-0.02, 0.02)
        box(f"sgf{tag}", xa, xb, -hw, hw, z0, z1, m["dark"], parent=P)
        xa, xb = xr(-0.01, 0.03)
        box(f"sg{tag}", xa, xb, -hw + 0.07, hw - 0.07, z0 + 0.05, z1 - 0.05, m["sign"], parent=P)
        # 前照灯（真ん中に 1 つ。暗い囲いの中の淡い面）
        xa, xb = xr(-0.02, 0.025)
        box(f"hlh{tag}", xa, xb, -0.24, 0.24, 1.02, 1.38, m["dark"], bevel=0.03, parent=P)
        xa, xb = xr(0.0, 0.035)
        box(f"hl{tag}", xa, xb, -0.15, 0.15, 1.08, 1.32, m["lamp_lit"] if sgn > 0 else m["lamp"], bevel=0.02, parent=P)
        if sgn < 0:   # 尾灯は後ろの端だけに 2 つ（#963）
            for s in (-1, 1):
                box(f"tl{s}", xa, xb, s * TAIL_Y - TAIL_HALF, s * TAIL_Y + TAIL_HALF, 1.06, 1.36, m["tail_lit"], parent=P)
        # 下の暗い梁（救助網の台）
        xa, xb = xr(-0.03, 0.035)
        bw = HW - C_CORNER[1] - 0.05 if style == "city" else HW - 0.12   # 市電は丸い角の外へ出さない
        box(f"beam{tag}", xa, xb, -bw, bw, FLOOR - 0.06, FLOOR + 0.12, m["dark"], bevel=0.02, parent=P)


def side_windows(P, m, s, e, spans, zw, tag, drop=0.0):
    for k, (x0, x1) in enumerate(spans):
        y0, y1 = side_y(s, e, -0.03, 0.02)
        box(f"w{tag}{s}{k}", x0, x1, y0, y1, zw[0], zw[1], m["dark"], bevel=0.02, parent=P)
        ya, yb = side_y(s, e, -0.03, 0.03)
        box(f"wg{tag}{s}{k}", x0 + 0.07, x1 - 0.07, ya, yb, zw[0] + 0.06 - drop, zw[1] - 0.05 - WIN_EDGE, m["window"], parent=P)
        box(f"we{tag}{s}{k}", x0 + 0.07, x1 - 0.07, ya, yb, zw[1] - 0.05 - WIN_EDGE, zw[1] - 0.05, m["glass"], parent=P)


def window_row(a, b, n, pillar):
    """a..b（前の端からの距離）に n 枚の窓を柱 pillar で並べた (x0, x1)（x0 < x1）"""
    w = (b - a - pillar * (n - 1)) / n
    return tuple((-(a + k * (w + pillar) + w), -(a + k * (w + pillar))) for k in range(n))


def body_tramcar(P, m):
    x_front = -0.04
    box("body", -L - x_front, x_front, -HW, HW, FLOOR, T_EAVE + 0.01, m["body"], bevel=0.04, parent=P)
    box("band", -L - x_front - 0.015, x_front + 0.015, -HW - 0.015, HW + 0.015, FLOOR, T_BAND, m["band"], bevel=0.02, parent=P)
    extrude_roof("roof", roof_profile(HW + 0.03, T_EAVE, T_ROOF_TOP - T_EAVE, 3.0), -L, 0.0, m["roof"], P)
    for s in (-1, 1):
        a = T_DOOR[1] + 0.32
        spans = window_row(a, L - a, T_WINS, 0.45)
        side_windows(P, m, s, HW, spans, T_WIN, "t")
        for k, (xa, xb) in enumerate(mirror_x(*T_DOOR)):
            x0, x1 = min(xa, xb), max(xa, xb)
            y0, y1 = side_y(s, HW, 0.0, 0.035)
            box(f"door{s}{k}", x0, x1, y0, y1, FLOOR + 0.04, T_WIN[0], m["door"], parent=P)
            box(f"doorup{s}{k}", x0, x1, y0, y1, T_WIN[0], T_WIN[1] + 0.05, m["door_up"], parent=P)
            y0, y1 = side_y(s, HW, 0.0, 0.05)
            box(f"dwin{s}{k}", x0 + 0.16, x1 - 0.16, y0, y1, T_WIN[0] + 0.05, T_WIN[1] - 0.05, m["glass"], parent=P)
    tram_ends(P, m, "tram", x_front)
    return T_ROOF_TOP


def body_city(P, m):
    x_front = -0.02
    plan = rounded_plan(-L - x_front, x_front, HW, C_CORNER)
    prism("lower", plan, FLOOR, C_BELT, m["band"], P)
    prism("upper", plan, C_BELT, C_SHOULDER, m["body"], P)
    round_roof("roof", -L - x_front, x_front, HW, C_CORNER, C_SHOULDER, C_ROOF_TOP - C_SHOULDER, C_ROUND_IN, m["roof"], P)
    for s in (-1, 1):
        a = C_DOOR[1] + 0.24
        spans = window_row(a, L - a, C_WINS, C_PILLAR)
        side_windows(P, m, s, HW, spans, C_WIN, "c", C_LIT_DROP)
        for k, (xa, xb) in enumerate(mirror_x(*C_DOOR)):
            x0, x1 = min(xa, xb), max(xa, xb)
            mid = (x0 + x1) / 2
            y0, y1 = side_y(s, HW, 0.0, 0.03)
            box(f"door{s}{k}", x0, x1, y0, y1, FLOOR + 0.1, C_WIN[0], m["door"], parent=P)
            box(f"doorup{s}{k}", x0, x1, y0, y1, C_WIN[0], C_WIN[1] + 0.04, m["door_up"], parent=P)
            y0, y1 = side_y(s, HW, 0.0, 0.045)
            for j, (u0, u1) in enumerate(((x0 + 0.1, mid - 0.07), (mid + 0.07, x1 - 0.1))):
                box(f"dwin{s}{k}{j}", u0, u1, y0, y1, C_WIN[0], C_WIN[1] - 0.06, m["glass"], parent=P)
            y0, y1 = side_y(s, HW, 0.0, 0.05)
            box(f"dseam{s}{k}", mid - 0.035, mid + 0.035, y0, y1, FLOOR + 0.1, C_WIN[1] + 0.04, m["dark"], parent=P)
    tram_ends(P, m, "city", x_front)
    return C_ROOF_TOP


def build_tram(variant, style):
    """1 方向（variant）の路面電車を作る。style は "tram"（路面電車）か "city"（市電）"""
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("tram", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = lit(materials(style))
    underframe(P, m)
    top = body_city(P, m) if style == "city" else body_tramcar(P, m)
    collector(P, m, top)
    gap.trim_ends(P, L)
    litwin.align(P, edge=False)   # 光る面を向きごとに画素の境にそろえる（斜めの向きで窓の列ごとの高さがそろわず、角が欠けていた。#1012）
    cap = (T_EAVE - 0.15, m["roof"]) if style == "tram" else (C_SHOULDER - 0.15, m["roof"])
    player_paint(P, {m["pc"]: 0, m["door"]: -2}, end_cap=cap)
    return P
