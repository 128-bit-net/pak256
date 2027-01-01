"""タンクローリー 2 形（pak256_road_oil_truck_1995。1995 年）の Blender モデル（#1775）。MIT License。

だ円の断面の銀色（ステンレス）のタンクで、室の境に帯。上に通路とふた、後ろにはしごと弁の箱、脇にホースの筒、側面と後ろに橙の危険物の札。
積み荷はタンクの中で見えないので、空と積んだ行は同じ形。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Oel、向きは V.DIRECTIONS）。
運転台と車台は tools/blender/truck_1995_parts.py（共通）で、このファイルはタンクだけ。
"""
import math

import vehicles as V
from body_parts import end_box, side_box
from common import G, box, cyl, mat
from road_vehicle_parts import lin, place, split_variant
from truck_1995_parts import BED_X, HW, L, SCALE, cab, chassis, materials
from vehicle_parts import mesh, side_y

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Oel")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

TX0, TX1 = BED_X - 0.1, -L + 0.2     # タンクの前と後ろの端
# 断面: 中心の高さ・縦の半径・横の半径（だ円）
TZ, TRZ, TRY = 1.95, 0.87, 1.22
TOP_Z = TZ + TRZ
ROOMS = 4


def steel_color(N, L_, tc, sep):
    """磨いたステンレスの映り込み: 高さで明るさを変える（空の明るい帯・地平線の暗い筋・下の照り返し）"""
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = TZ - TRZ, TZ + TRZ
    L_.new(sep.outputs["Z"], mr.inputs["Value"])
    ramp = N.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    stops = ((0.0, 0.34), (0.22, 0.50), (0.40, 0.30), (0.52, 0.36), (0.68, 0.80), (0.84, 0.88), (1.0, 0.66))
    while len(e) < len(stops):
        e.new(0.5)
    for el, (p, v) in zip(e, stops):
        el.position, el.color = p, (v * 0.97, v * 0.99, v * 1.03, 1)
    L_.new(mr.outputs[0], ramp.inputs["Fac"])
    return ramp.outputs["Color"]


def bed_materials(m):
    m["tank"] = mat("tr95_tank", (0.6, 0.6, 0.6), rough=0.3, metal=0.15, base_node=steel_color)
    m["hoop"] = mat("tr95_hoop", lin((134, 140, 148)), rough=0.4, metal=0.2)
    m["walk"] = mat("tr95_walk", lin((98, 103, 109)), rough=0.7)
    m["lid"] = mat("tr95_lid", lin((196, 200, 204)), rough=0.4, metal=0.2)
    m["ladder"] = mat("tr95_ladder", lin((206, 210, 214)), rough=0.4, metal=0.2)
    m["step"] = mat("tr95_ladstep", lin((66, 70, 77)), rough=0.6)     # はしごは暗くして、明るいタンクの端から浮かせる
    m["hose"] = mat("tr95_hose", lin((164, 169, 175)), rough=0.5)
    m["plate"] = mat("tr95_hazard", lin((240, 130, 30), 1.1), rough=0.5)


def section(x, q, n=56):
    """位置 x の断面の輪郭（大きさ q 倍）"""
    return [G(x, TRY * q * math.cos(2 * math.pi * j / n), TZ + TRZ * q * math.sin(2 * math.pi * j / n)) for j in range(n)]


def loft(name, prof, m, P, n=56):
    pts = [p for x, q in prof for p in section(x, q, n)]
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
    mesh(name, pts, faces, m, P, smooth=range(len(faces)))


def tank(P, m):
    """筒と皿形の端、室の境の帯、上の通路とふた"""
    half = [(0.0, 0.0), (0.03, 0.5), (0.09, 0.8), (0.16, 0.93), (0.26, 1.0)]
    loft("tank", [(TX0 - d, q) for d, q in half] + [(TX1 + d, q) for d, q in reversed(half)], m["tank"], P)
    a, b = TX0 - 0.3, TX1 + 0.3
    for k in range(ROOMS + 1):
        x = a + (b - a) * k / ROOMS
        loft(f"hoop{k}", [(x + 0.05, 0.99), (x + 0.045, 1.014), (x - 0.045, 1.014), (x - 0.05, 0.99)], m["hoop"], P)
    # 通路（暗い滑り止めの板）と両脇の縁、室ごとのふた
    w = 0.42
    box("walk", b, a, -w, w, TOP_Z - 0.1, TOP_Z + 0.05, m["walk"], parent=P)
    for s in (-1, 1):
        box(f"curb{s}", b - 0.02, a + 0.02, *side_y(s, w, -0.02, 0.07), TOP_Z - 0.16, TOP_Z + 0.12, m["ladder"], parent=P)
    for k in range(ROOMS):
        x = a + (b - a) * (k + 0.5) / ROOMS
        cyl(f"hatch{k}", x, 0, TOP_Z + 0.11, 0.29, 0.16, "z", m["lid"], verts=24, parent=P)
        cyl(f"hatcht{k}", x, 0, TOP_Z + 0.20, 0.17, 0.05, "z", m["trim"], verts=18, parent=P)


def fittings(P, m):
    """タンクの受け台・ホースの筒・後ろの弁の箱とはしご・危険物の橙の札"""
    box("saddle", TX1 + 0.2, TX0 - 0.2, -0.84, 0.84, 0.9, TZ - TRZ * 0.72, m["rail"], parent=P)
    hz = TZ - 0.13
    for s in (-1, 1):
        cyl(f"hose{s}", (TX0 + TX1) / 2, s * (HW - 0.14), 1.08, 0.11, TX0 - TX1 - 0.7, "x", m["hose"], verts=16, parent=P)
        for x in (TX0 - 0.35, (TX0 + TX1) / 2, TX1 + 0.35):
            box(f"hoseb{s}{x:.1f}", x - 0.07, x + 0.07, *side_y(s, HW - 0.14, -0.13, 0.13), 0.95, 1.21, m["trim"], parent=P)
        side_box(P, f"haz{s}", s, TRY, TX0 - 0.55, TX0 - 0.95, hz, hz + 0.26, m["plate"], 0.02)
    box("valve", -L + 0.03, TX1 + 0.14, -1.08, 0.28, 0.93, 1.5, m["hose"], bevel=0.03, parent=P)
    for y0, y1 in ((-1.0, -0.45), (-0.35, 0.2)):       # 弁の箱の戸
        end_box(P, f"vdoor{y0}", -L + 0.03, -1, y0, y1, 1.0, 1.42, m["cover_dk"], 0.012)
    end_box(P, "hazb", TX1, -1, -0.62, -0.2, TZ + 0.18, TZ + 0.44, m["plate"], 0.03, depth=0.12)
    top = TOP_Z - 0.14      # はしごの上の端（タンクの肩より上へ出さない）
    for y in (0.42, 0.84):
        box(f"lad{y}", -L + 0.04, -L + 0.13, y - 0.045, y + 0.045, 0.93, top, m["step"], parent=P)
    for k in range(5):
        z = 1.12 + k * 0.33
        box(f"rung{k}", -L + 0.05, -L + 0.12, 0.42, 0.84, z - 0.04, z + 0.04, m["step"], parent=P)
    for y in (0.42, 0.84):      # はしごの上の端からタンクの肩へ
        box(f"ladt{y}", -L + 0.05, TX1 + 0.35, y - 0.045, y + 0.045, top - 0.08, top, m["step"], parent=P)


def build(variant):
    _, d = split_variant(variant)
    P = place("road_oil_truck_1995", d, SCALE)
    m = materials(bed_materials)
    cab(P, m, intake=False)
    chassis(P, m)
    tank(P, m)
    fittings(P, m)
    return P
