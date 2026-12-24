"""タンクローリー（pak256_oil_truck。#1087）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は向き（V.DIRECTIONS）。変種は "<行>_<向き>"。積み荷はタンクの中で見えないので、空と積んだ行は同じ形。
- 大きさ: 長さは今の貨物のトラックと同じ length 8（描く長さ 13.2m）。実物は 7.6m × 2.4m と見て、親の拡大 (13.2 / 7.6, 1.32, 1.87)
  （高さの倍率は石炭のトラックと同じ。幅はタンクが細いので少し広い）。幅は 2.3m で 22px、高さは 2.75m で約 30px（石炭のトラックは 28px）。
- 形: 鼻のある丸い運転台（2 枚の前の窓・盛り上がった泥よけ・格子）と、だ円の断面の 4 室のタンク。上に通路と 3 つのふた、後ろに弁の箱とはしご、
  脇に道具箱とホースの筒。1930 年代の前の平らな運転台（石炭・長物・混載のトラック）と形で見分ける。
- 会社の色: 運転台を色1（戸は 2 段下。泥よけは黒。docs/player-color.md の「貨物のトラック」と同じ）。タンクは淡い灰のまま、下の帯だけ色1 の濃い段。
- 夜の灯り: 前照灯と尾灯だけ（road_vehicle_parts.lit_lamps）。
"""
import math

import vehicles as V
from common import G, box, cyl, mat, player_paint
from road_vehicle_parts import base_materials, ladder_frame, lin, lit_lamps, paint, place, split_variant, tail_lamps, wheel
from vehicle_parts import hull, mesh, side_y

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Oel")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

L = 7.6
SCALE = (8 * V.M_PER_UNIT / L, 1.32, 1.87)  # 幅はタンクが細いので石炭のトラック（1.22）より少し広く、画面で 22px
HW = 1.2
AXLES = (-1.12, -5.75)
TX0, TX1 = -2.95, -7.42        # タンクの前と後ろの端
TZ, TRZ, TRY = 1.72, 0.80, 1.17   # タンクの中心の高さ・縦の半径・横の半径


def materials():
    m = lit_lamps(base_materials("oilt"))
    m["body"] = paint("oilt_body", (176, 52, 44), sat=0.9)
    m["door"] = paint("oilt_door", (176, 52, 44), sat=0.9)
    m["sill"] = paint("oilt_sill", (176, 52, 44), sat=0.9)
    m["tank"] = mat("oilt_tank", lin((206, 208, 206), 1.05), rough=0.34, spec=0.5, metal=0.05, noise=(2.0, 0.025))
    m["seam"] = mat("oilt_seam", lin((136, 140, 142), 1.0), rough=0.5, metal=0.2)
    m["walk"] = mat("oilt_walk", lin((92, 97, 100), 1.0), rough=0.7)
    m["chrome"] = mat("oilt_chrome", lin((188, 192, 194), 1.0), rough=0.25, metal=0.6)
    return m


def body(name, P, m, secs, seg=9, n=3.2):
    """前後の断面 (x, 半幅, 下, 上) を、角の丸い四角（超楕円の上半分）でつないだ板金の形。x の並びは前から後ろへ"""
    pts, faces = [], []
    k = 2 * seg + 1
    for x, hw, z0, z1 in secs:
        for i in range(k):
            a = math.pi * i / (2 * seg)
            y = -hw * math.copysign(abs(math.cos(a)) ** (2 / n), math.cos(a))
            pts.append(G(x, y, z0 + (z1 - z0) * math.sin(a) ** (2 / n)))
    r = len(secs)
    for s in range(r - 1):
        for i in range(k - 1):
            faces.append((s * k + i, s * k + i + 1, (s + 1) * k + i + 1, (s + 1) * k + i))
        faces.append((s * k, (s + 1) * k, (s + 1) * k + k - 1, s * k + k - 1))
    o = mesh(name, pts + pts[:k] + pts[-k:], faces + [tuple(range(r * k, r * k + k)), tuple(range(r * k + k, r * k + 2 * k))], m, P,
             smooth=[f for f in range(len(faces)) if (f + 1) % k])
    return o


def tank(P, m):
    """だ円の筒。端は皿形。室の境に帯"""
    n = 40
    prof = [(TX0, 0.0), (TX0 - 0.03, 0.55), (TX0 - 0.10, 0.86), (TX0 - 0.24, 1.0), (TX1 + 0.24, 1.0), (TX1 + 0.10, 0.86), (TX1 + 0.03, 0.55), (TX1, 0.0)]
    pts = [G(x, TRY * q * math.cos(2 * math.pi * j / n), TZ + TRZ * q * math.sin(2 * math.pi * j / n)) for x, q in prof for j in range(n)]
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
    mesh("tank", pts, faces, m["tank"], P, smooth=range(len(faces)))
    for x in (TX0 - 0.24, TX0 - 1.23, TX0 - 2.23, TX0 - 3.23, TX1 + 0.24):
        ring = [(x + dx, q) for dx, q in ((0.05, 1.0), (0.045, 1.018), (-0.045, 1.018), (-0.05, 1.0))]
        pts = [G(a, TRY * q * math.cos(2 * math.pi * j / n), TZ + TRZ * q * math.sin(2 * math.pi * j / n)) for a, q in ring for j in range(n)]
        fs = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(3) for j in range(n)]
        mesh(f"hoop{x:.2f}", pts, fs, m["seam"], P, smooth=range(len(fs)))


def build(variant):
    _, d = split_variant(variant)
    P = place("tank_truck", d, SCALE)
    m = materials()
    # ---- 運転台 ----
    body("cab", P, m["body"], [(-1.62, 1.00, 0.62, 1.52), (-1.80, 1.04, 0.62, 2.16), (-1.98, 1.06, 0.62, 2.40), (-2.72, 1.06, 0.62, 2.42), (-2.84, 1.02, 0.62, 2.30)])
    body("hood", P, m["body"], [(-0.13, 0.52, 0.62, 1.30), (-0.22, 0.60, 0.60, 1.42), (-0.9, 0.70, 0.60, 1.50), (-1.78, 0.80, 0.60, 1.56)], n=2.8)
    for s in (-1, 1):      # 盛り上がった泥よけ（車輪の上の弧）と、後ろへ続く踏み板
        pts = []
        for i in range(9):
            a = math.pi * (0.02 + 0.96 * i / 8)
            pts += [(AXLES[0] + 0.72 * math.cos(a) * 1.05, s * y, 0.46 + 0.66 * math.sin(a)) for y in (0.55, 1.10)]
            pts += [(AXLES[0] + 0.62 * math.cos(a) * 1.05, s * 1.19, 0.46 + 0.56 * math.sin(a))]
        hull(f"fender{s}", pts, m["dark"], P, smooth=True)     # 泥よけは黒（1930 年代の形。会社の色が広くなりすぎない）
        y0, y1 = side_y(s, 1.0, 0.0, 0.16)
        box(f"step{s}", -2.8, -1.75, y0, y1, 0.44, 0.56, m["dark"], parent=P)
        cyl(f"lamph{s}", -0.33, s * 0.80, 1.05, 0.175, 0.34, "x", m["body"], verts=20, parent=P)
        cyl(f"lamp{s}", -0.162, s * 0.80, 1.05, 0.13, 0.02, "x", m["lamp"], verts=20, parent=P)
        y0, y1 = side_y(s, 1.058, -0.04, 0.012)       # 戸・横の窓
        box(f"door{s}", -2.62, -1.93, y0, y1, 0.74, 1.52, m["door"], bevel=0.03, parent=P)
        box(f"swin{s}", -2.58, -1.98, y0, y1 + 0.004 if s > 0 else y1, 1.60, 2.14, m["glass"], bevel=0.03, parent=P)
        y0, y1 = side_y(s, 1.07, 0.0, 0.03)
        box(f"handle{s}", -2.58, -2.42, y0, y1, 1.38, 1.44, m["chrome"], parent=P)
    for s in (-1, 1):      # 2 枚の前の窓（後ろへ傾く。運転台の丸い角の内に収める）
        lo, hi = 0.085, 0.80
        hull(f"ws{s}", [(x, s * y, z) for x, y, z in ((-1.605, lo, 1.60), (-1.605, hi, 1.60), (-1.775, lo, 2.12), (-1.775, hi - 0.12, 2.12),
                                                      (-1.80, lo, 1.60), (-1.80, hi, 1.60), (-1.95, lo, 2.12), (-1.95, hi - 0.12, 2.12))], m["glass"], P)
    box("grille", -0.20, -0.09, -0.36, 0.36, 0.60, 1.20, m["dark"], bevel=0.04, parent=P)
    for z in (0.72, 0.90, 1.08):
        box(f"bar{z}", -0.12, -0.065, -0.34, 0.34, z - 0.035, z + 0.035, m["chrome"], parent=P)
    box("bumper", -0.10, -0.002, -1.10, 1.10, 0.36, 0.56, m["chrome"], bevel=0.04, parent=P)
    box("apron", -0.4, -0.09, -0.7, 0.7, 0.24, 0.62, m["dark"], parent=P)
    # ---- 車台・車輪 ----
    ladder_frame(P, m, -0.5, -L + 0.08, 0.62, 0.45, 0.80, AXLES, arch=0.60, under_hw=0.98, under_z=(0.26, 0.70))
    for k, x in enumerate(AXLES):
        for s in (-1, 1):
            wheel(P, m, f"{k}{s}", x, s, HW - 0.02, r=0.46, dual=k == 1)
    # ---- タンク ----
    tank(P, m)
    for s in (-1, 1):
        y0, y1 = side_y(s, 1.16, -0.14, 0.03)
        box(f"sill{s}", TX1 + 0.05, TX0 - 0.05, y0, y1, 0.82, 1.18, m["sill"], bevel=0.02, parent=P)      # タンクの下の帯（会社の色の濃い段）
        y0, y1 = side_y(s, 1.14, -0.26, 0.0)
        box(f"tbox{s}", -4.62, -3.10, y0, y1, 0.44, 0.84, m["walk"], bevel=0.02, parent=P)                 # 道具箱・ホースの箱
        # 後ろの車輪の泥よけ
        pts = [(AXLES[1] + 0.68 * math.cos(math.pi * i / 8), s * y, 0.52 + 0.54 * math.sin(math.pi * i / 8)) for i in range(9) for y in (0.55, 1.19)]
        hull(f"rfend{s}", pts, m["sill"], P, smooth=True)
    box("walk", TX1 + 0.42, TX0 - 0.42, -0.36, 0.36, TZ + TRZ - 0.03, TZ + TRZ + 0.06, m["walk"], parent=P)
    for x in (TX0 - 0.74, TX0 - 1.73, TX0 - 2.73, TX0 - 3.7):
        cyl(f"hatch{x:.1f}", x, 0, TZ + TRZ + 0.12, 0.25, 0.18, "z", m["seam"], verts=18, parent=P)
        cyl(f"hatcht{x:.1f}", x, 0, TZ + TRZ + 0.215, 0.18, 0.03, "z", m["dark"], verts=18, parent=P)
    # ---- 後ろ: 弁の箱・はしご・尾灯 ----
    box("rbox", -L + 0.03, -L + 0.36, -1.12, 1.12, 0.52, 1.20, m["sill"], bevel=0.03, parent=P)
    for y in (0.38, 0.72):
        box(f"lad{y}", -L + 0.07, -L + 0.17, y - 0.05, y + 0.05, 0.9, TZ + 0.42, m["seam"], parent=P)
    for z in (1.15, 1.45, 1.75, 2.05):
        box(f"rung{z}", -L + 0.08, -L + 0.16, 0.42, 0.68, z - 0.04, z + 0.04, m["seam"], parent=P)
    tail_lamps(P, m, -L + 0.02, 0.74, z0=0.62, z1=0.86, half=0.13)
    player_paint(P, {m["body"]: 0, m["door"]: -2, m["sill"]: -1})
    return P
