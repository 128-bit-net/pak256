"""貨物トラックの 2 代目の案（#1074。1960 年ごろ）の Blender モデル。MIT License。

変種は "<運転台>-<荷台>_<向き>"。運転台は 3 つの荷台で共通:
- a = 角の丸い、前の平らな運転台（傾いた広い窓・淡い灰の屋根・横長の格子）
- b = 短い鼻（ボンネット）のある運転台（丸い鼻・張り出した泥よけ）
荷台は coal（鉄のダンプ荷台）・log（骨組みと支柱だけの長物用）・furniture（あおり戸の低い木の荷台）。末尾の full は積んだ絵。
- 大きさ: 今の長物用・混載用のトラックと同じ（実物 7m × 2.5m、倍率 13.2/7・1.40・1.87、length 8）。3 つとも同じ倍率にして運転台を共通にする。
- 運転台は会社の色1（戸の線は暗く、屋根は淡い灰）。荷台と積み荷は決まった色。
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vehicles as V
from common import box, cyl, keep_color, mat
from road_vehicle_parts import lin, mound, place
from variety_parts import basics, company, dome, end_box, face_panel, plan, road_wheel, side_box, stack
from vehicle_parts import hull, side_y

CELL = 256
ORIGIN_Y = 192
ROWS = tuple(f"{c}-{r}" for c in "ab" for r in ("coal", "coalfull", "log", "logfull", "furniture", "furniturefull"))
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

L = 7.0
SCALE = (8 * V.M_PER_UNIT / L, 1.40, 1.87)
HW = 1.25
CAB_HW = 1.17
CAB_BACK = {"a": -1.62, "b": -2.3}
AXLES = {"a": (-1.0, -5.55), "b": (-0.78, -5.55)}
WHEEL_R = 0.44
FLOOR = 0.98


def materials():
    m = basics("tr60")
    m["pc"] = company("tr60_pc")
    m["pc_dark"] = company("tr60_pc_dark", -2)
    m["lamp"] = keep_color(m["lamp"])
    m["chrome"] = mat("tr60_chrome", (0.50, 0.51, 0.52), rough=0.35, metal=0.5)
    m["white"] = mat("tr60_white", lin((206, 204, 196)), rough=0.5, noise=(3.0, 0.02))
    m["dump"] = mat("tr60_dump", lin((158, 88, 58), 1.12), rough=0.55, spec=0.35, noise=(3.0, 0.07), bump=(30, 0.04))
    m["dump_dk"] = mat("tr60_dump_dk", lin((118, 64, 44), 1.05), rough=0.6, noise=(3.0, 0.06))
    m["dump_in"] = mat("tr60_dump_in", lin((92, 74, 64), 0.9), rough=0.8, noise=(5.0, 0.14))
    m["coal"] = mat("tr60_coal", (0.008, 0.008, 0.009), rough=0.5, spec=0.35, noise=(30.0, 0.5), bump=(25, 0.8))
    m["bark"] = mat("tr60_bark", lin((116, 78, 48), 1.25), rough=0.9, noise=(9.0, 0.28), bump=(40, 0.6))
    m["bark2"] = mat("tr60_bark2", lin((92, 62, 42), 1.2), rough=0.9, noise=(9.0, 0.28), bump=(40, 0.6))
    m["cut"] = mat("tr60_cut", lin((222, 184, 128), 1.05), rough=0.8, noise=(20.0, 0.1))
    m["stake"] = mat("tr60_stake", lin((160, 164, 168)), rough=0.55)
    m["rail"] = mat("tr60_rail", lin((74, 78, 84)), rough=0.6, noise=(4.0, 0.05))
    m["plank"] = mat("tr60_plank", lin((150, 120, 84), 1.1), rough=0.8, noise=(6.0, 0.1), bump=(30, 0.12))
    m["side"] = mat("tr60_side", lin((126, 142, 116), 1.12), rough=0.6, noise=(4.0, 0.05))
    m["side_dk"] = mat("tr60_side_dk", lin((84, 98, 80), 1.05), rough=0.6)
    m["walnut"] = mat("tr60_walnut", lin((124, 78, 46), 1.15), rough=0.4, spec=0.5, noise=(8.0, 0.1))
    m["walnut_dk"] = mat("tr60_walnut_dk", lin((86, 54, 34), 1.1), rough=0.45)
    m["enamel"] = mat("tr60_enamel", lin((226, 226, 218)), rough=0.3, spec=0.6)
    m["sofa"] = mat("tr60_sofa", lin((196, 146, 52), 1.12), rough=0.95, noise=(8.0, 0.06))
    m["carton"] = mat("tr60_carton", lin((190, 150, 104), 1.08), rough=0.85, noise=(5.0, 0.05))
    m["tape"] = mat("tr60_tape", lin((142, 104, 66)), rough=0.8)
    m["rug"] = mat("tr60_rug", lin((160, 56, 52), 1.1), rough=0.95, noise=(12.0, 0.1))
    return m


# ---------------------------------------------------------------- 運転台

def lamps(P, m, face, y, z, r=0.17):
    for s in (-1, 1):
        x = face(s * y, z)
        cyl(f"hr{s}", x - 0.085, s * y, z, r, 0.16, "x", m["chrome"], verts=24, parent=P)
        cyl(f"hl{s}", x - 0.07, s * y, z, r * 0.76, 0.16, "x", m["lamp"], verts=24, parent=P)


def cab_a(P, m):
    """前の平らな運転台。腰から下は立ち、窓の段から後ろへ傾く。角は大きく丸い"""
    xr, belt, eave, top = CAB_BACK["a"], 1.6, 2.4, 2.7

    def back(z):
        return 0.02 + 0.3 * max(0.0, (z - belt) / (eave - belt)) + 0.05 * max(0.0, (0.85 - z) / 0.3)

    def face(y, z):
        return -back(z)
    r = (0.24, 0.34)
    zs = (0.56, 0.72, 0.9, 1.2, belt - 0.08, belt, 1.8, 2.05, 2.26, eave)
    rings = [(z, plan(-back(z), xr, CAB_HW, r, (0.08, 0.1), n=7)) for z in zs]
    rings += [(z, plan(-back(eave) - d * 0.9, xr + d * 0.4, CAB_HW - d, r, (0.08, 0.1), n=7)) for z, d in dome(eave, top, 0.26)[1:]]
    stack("cab", rings, lambda x, y, z, k: "white" if z > eave else "chrome" if k == 4 else "pc", m, P, cap="white")
    # 前の窓（2 枚を細い柱で分ける。角の丸みの近くまで広い）
    face_panel(P, "wsf", face, -0.98, 0.98, belt + 0.06, eave - 0.04, m["dark"], 0.012, trim=(0.05, 0.05))
    for s in (-1, 1):
        face_panel(P, f"ws{s}", face, *((0.045, 0.92) if s > 0 else (-0.92, -0.045)), belt + 0.11, eave - 0.09, m["fglass"], 0.024, depth=0.036)
    # 横長の格子（明るい縁の中の暗い網に、横の桟 1 本）と前照灯
    end_box(P, "gf", -0.02, 1, -0.56, 0.56, 0.86, 1.3, m["chrome"], 0.02, bevel=0.03)
    end_box(P, "gi", -0.02, 1, -0.48, 0.48, 0.92, 1.24, m["frame"], 0.03, depth=0.036)
    end_box(P, "gb", -0.02, 1, -0.48, 0.48, 1.05, 1.12, m["chrome"], 0.036, depth=0.024)
    lamps(P, m, face, 0.8, 1.06)
    side_details(P, m, -0.5, xr + 0.16, belt, eave, 0.36)
    box("bump", -0.3, 0.0, -CAB_HW + 0.02, CAB_HW - 0.02, 0.36, 0.6, m["chrome"], bevel=0.05, parent=P)
    return xr


def cab_b(P, m):
    """短い鼻の運転台: 丸い鼻・左右に張り出した泥よけ・その後ろに立つ運転台"""
    xr, belt, eave, top, xw = CAB_BACK["b"], 1.62, 2.42, 2.7, -1.02

    def back(z):
        return -xw + 0.24 * max(0.0, (z - belt) / (eave - belt))

    def face(y, z):
        return -back(z)
    r = (0.2, 0.3)
    zs = (0.62, 0.9, 1.3, belt - 0.08, belt, 1.85, 2.1, 2.28, eave)
    rings = [(z, plan(-back(z), xr, CAB_HW, r, (0.08, 0.1), n=7)) for z in zs]
    rings += [(z, plan(-back(eave) - d * 0.9, xr + d * 0.4, CAB_HW - d, r, (0.08, 0.1), n=7)) for z, d in dome(eave, top, 0.26)[1:]]
    stack("cab", rings, lambda x, y, z, k: "white" if z > eave else "chrome" if k == 3 else "pc", m, P, cap="white")
    face_panel(P, "wsf", face, -0.98, 0.98, belt + 0.08, eave - 0.04, m["dark"], 0.012, trim=(0.05, 0.05))
    for s in (-1, 1):
        face_panel(P, f"ws{s}", face, *((0.045, 0.92) if s > 0 else (-0.92, -0.045)), belt + 0.13, eave - 0.09, m["fglass"], 0.024, depth=0.036)
    # 鼻: 前へ低く丸くなる
    rings = []
    for z, xf, hw in ((0.6, -0.1, 0.62), (0.9, -0.03, 0.66), (1.2, -0.04, 0.66), (1.38, -0.12, 0.62), (1.5, -0.3, 0.52), (1.57, -0.6, 0.38)):
        rings.append((z, plan(xf, xw - 0.1, hw, (0.22, 0.34), (0.02, 0.02), n=7)))
    stack("hood", rings, lambda *_: "pc", m, P, cap="pc")
    # 泥よけ: 前輪を包む丸い張り出し
    ax = AXLES["b"][0]
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.6, s * (CAB_HW + 0.012)))
        pts = [(ax + 0.62 * math.cos(math.radians(a)), y, 0.5 + 0.66 * math.sin(math.radians(a))) for a in range(0, 181, 15) for y in (y0, y1)]
        hull(f"fen{s}", pts, m["pc"], P)
        side_box(P, f"arch{s}", s, CAB_HW + 0.012, ax - 0.5, ax + 0.5, 0.42, 0.92, m["dark"], 0.012, bevel=0.18, depth=0.2)
    end_box(P, "gf", -0.03, 1, -0.4, 0.4, 0.7, 1.24, m["chrome"], 0.02, bevel=0.06)
    end_box(P, "gi", -0.03, 1, -0.31, 0.31, 0.77, 1.17, m["frame"], 0.03, bevel=0.03, depth=0.036)
    for zz in (0.9, 1.04):
        end_box(P, f"gb{zz}", -0.03, 1, -0.31, 0.31, zz, zz + 0.05, m["chrome"], 0.036, depth=0.024)
    lamps(P, m, lambda y, z: -0.2, 0.86, 1.0, 0.17)
    side_details(P, m, xw - 0.3, xr + 0.14, belt, eave, 0.2)
    box("bump", -0.2, 0.0, -CAB_HW + 0.02, CAB_HW - 0.02, 0.34, 0.56, m["chrome"], bevel=0.05, parent=P)
    box("runb", xr + 0.05, ax - 0.55, -CAB_HW + 0.02, CAB_HW - 0.02, 0.48, 0.6, m["frame"], parent=P)
    return xr


def side_details(P, m, x0, x1, belt, eave, quarter):
    """側面の窓・戸の線・取っ手。戸は両側（窓は左右同じ）"""
    for s in (-1, 1):
        side_box(P, f"swf{s}", s, CAB_HW, x0, x1, belt + 0.03, eave - 0.06, m["dark"], 0.012, bevel=0.05)
        side_box(P, f"swg{s}", s, CAB_HW, x0 - 0.06, x1 + 0.06, belt + 0.08, eave - 0.12, m["glass"], 0.024)
        for x in (x0 + 0.02, x1 - 0.02):   # 戸の縁の線
            side_box(P, f"dl{s}{x:.2f}", s, CAB_HW, x - 0.03, x + 0.03, 0.66, belt - 0.1, m["pc_dark"], 0.018)
        side_box(P, f"hd{s}", s, CAB_HW, x1 + 0.1, x1 + 0.28, belt - 0.26, belt - 0.17, m["chrome"], 0.03)


# ---------------------------------------------------------------- 車台

def chassis(P, m, cab, x0):
    """はしご形の車台・燃料のタンク・工具の箱・車輪（後ろは複輪）"""
    fx, rx = AXLES[cab]
    for s in (-1, 1):
        box(f"beam{s}", -L + 0.05, -0.4, *side_y(s, 0.42, 0.0, 0.14), 0.62, 0.9, m["rail"], parent=P)
    for k, x in enumerate((x0 - 0.3, -3.9, -L + 0.12)):
        box(f"xm{k}", x - 0.08, x + 0.08, -0.44, 0.44, 0.64, 0.86, m["rail"], parent=P)
    for s, kind in ((1, "under"), (-1, "steel")):   # 右 = 工具の箱、左 = 燃料のタンク
        a = x0 - 0.25
        box(f"tank{s}", a - 1.15, a, *side_y(s, 0.62, 0.0, 0.5), 0.4, 0.86, m[kind], bevel=0.12, seg=3, parent=P)
        box(f"tank2{s}", a - 1.95, a - 1.3, *side_y(s, 0.6, 0.0, 0.5), 0.46, 0.86, m["under"], bevel=0.04, parent=P)
        road_wheel(P, m, f"f{s}", fx, s, CAB_HW + 0.02, WHEEL_R)
        road_wheel(P, m, f"r{s}", rx, s, HW, WHEEL_R, dual=True)
    box("rear", -L + 0.01, -L + 0.12, -HW + 0.08, HW - 0.08, 0.56, 0.84, m["rail"], parent=P)
    for s in (-1, 1):
        end_box(P, f"tl{s}", -L + 0.01, -1, *sorted((s * 0.72, s * 1.02)), 0.58, 0.82, m["tail"], 0.006)


# ---------------------------------------------------------------- 荷台

def bed_coal(P, m, x0, full):
    """鉄のダンプ荷台: 前の壁が高く、後ろの端が斜めに切れた箱。外に縦の補強"""
    x0 -= 0.1
    xb, top, front_top = -L + 0.02, 1.92, 2.3
    t = 0.09
    for s in (-1, 1):   # 側面の壁: 後ろの下の角が斜め
        prof = ((x0 - 0.02, FLOOR), (xb + 0.42, FLOOR), (xb + 0.01, top - 0.02), (x0 - 0.02, top - 0.02))
        hull(f"wall{s}", [(x, y, z) for x, z in prof for y in side_y(s, HW - 0.04, -t, 0.0)], m["dump"], P)
        for k in range(5):
            x = x0 - 0.12 - k * (x0 - xb - 0.5) / 4
            side_box(P, f"rib{s}{k}", s, HW - 0.04, x - 0.055, x + 0.055, FLOOR, top - 0.06, m["dump"], 0.04)
        side_box(P, f"rim{s}", s, HW - 0.04, x0 - 0.012, xb, top - 0.12, top, m["dump_dk"], 0.045, depth=t + 0.02)
        side_box(P, f"sill{s}", s, HW - 0.04, x0 - 0.012, xb + 0.4, FLOOR - 0.04, FLOOR + 0.1, m["dump_dk"], 0.03, depth=t - 0.02)
    box("bfront", x0 - t, x0, -HW + 0.055, HW - 0.055, FLOOR + 0.01, front_top, m["dump"], bevel=0.03, parent=P)
    for y in (-0.6, 0.0, 0.6):
        box(f"bfr{y}", x0 - 0.01, x0 + 0.05, y - 0.07, y + 0.07, FLOOR, front_top - 0.05, m["dump_dk"], parent=P)
    hull("gate", [(x + o, y, z) for x, z in ((xb + 0.4, FLOOR), (xb, top - 0.05)) for o in (0.0, 0.08) for y in (-HW + 0.12, HW - 0.12)], m["dump"], P)
    for y in (-0.7, 0.0, 0.7):
        hull(f"grib{y}", [(x + o, y + q, z) for x, z in ((xb + 0.4, FLOOR + 0.02), (xb, top - 0.07)) for o in (-0.012, 0.03) for q in (-0.07, 0.07)], m["dump_dk"], P)
    box("bfloor", xb + 0.42, x0 - 0.02, -HW + 0.1, HW - 0.1, FLOOR, FLOOR + 0.12, m["dump_in"], parent=P)
    if full:
        mound("heap", x0 - 0.06, xb + 0.06, HW - 0.12, top - 0.3, top - 0.08, 2.72,
              ((-0.5, 0.42, 0.95), (0.25, 0.42, 1.0), (0.8, 0.3, 0.78), (-0.95, 0.3, 0.7)), m["coal"], P, lumps=0.05, seed=1074)


def bed_log(P, m, x0, full):
    """長物用: 板の床が無い骨組み。枕の横木 3 本の両端に高い支柱、運転台の後ろに守りの枠"""
    x0 -= 0.12
    xs = (x0 - 0.62, (x0 - L) / 2 - 0.2, -L + 0.62)
    for s in (-1, 1):
        box(f"lb{s}", -L + 0.06, x0, *side_y(s, 0.35, 0.0, 0.225), 0.88, 1.02, m["rail"], parent=P)
    for k, x in enumerate(xs):
        box(f"bol{k}", x - 0.13, x + 0.13, -HW + 0.01, HW - 0.01, 1.0, 1.2, m["rail"], bevel=0.02, parent=P)
        for s in (-1, 1):
            box(f"stk{k}{s}", x - 0.085, x + 0.085, *side_y(s, HW - 0.02, -0.17, 0.0), 1.02, 2.16, m["stake"], parent=P)
    for y in (-1.02, -0.36, 0.36, 1.02):
        box(f"hp{y}", x0 - 0.06, x0 + 0.05, y - 0.08, y + 0.08, 0.95, 2.4, m["stake"], parent=P)
    for z in (1.1, 1.72, 2.3):
        box(f"hb{z}", x0 - 0.045, x0 + 0.035, -1.085, 1.085, z, z + 0.13, m["stake"], parent=P)
    if full:
        rnd = random.Random(1074)
        d = 0.42
        for li, n in enumerate((5, 4, 3)):
            z = 1.2 + d / 2 * 0.98 + li * d * 0.82
            for k in range(n):
                y = (k - (n - 1) / 2) * d
                a, b, r = rnd.uniform(0.02, 0.2), rnd.uniform(0.0, 0.2), d / 2 * rnd.uniform(0.93, 1.04)
                xa, xb = x0 - 0.1 - a, -L + 0.03 + b
                cyl(f"log{li}{k}", (xa + xb) / 2, y, z, r, xa - xb, "x", m["bark" if (li + k) % 2 else "bark2"], verts=18, parent=P)
                for q, x in enumerate((xa, xb)):
                    cyl(f"cut{li}{k}{q}", x, y, z, r * 0.9, 0.03, "x", m["cut"], verts=18, parent=P)
        for k, x in enumerate(((xs[0] + xs[1]) / 2, (xs[1] + xs[2]) / 2)):   # 荷締めの鎖
            hull(f"chain{k}", [(x + o, y, z) for o in (-0.05, 0.05) for y, z in ((-1.07, 1.3), (-1.07, 1.5), (-0.62, 2.3), (0.62, 2.3), (1.07, 1.5), (1.07, 1.3))], m["frame"], P)


def bed_furniture(P, m, x0, full):
    """混載用: 低いあおり戸（緑がかった灰の板）を立てた木の床。前に高い鳥居の枠"""
    x0 -= 0.1
    z0, z1 = FLOOR + 0.12, FLOOR + 0.58
    box("ff", -L + 0.035, x0 - 0.015, -HW + 0.035, HW - 0.035, FLOOR - 0.06, FLOOR + 0.06, m["rail"], parent=P)
    box("fw", -L + 0.08, x0 - 0.05, -HW + 0.08, HW - 0.08, FLOOR + 0.06, z0, m["plank"], parent=P)
    n, w = 3, (x0 + L - 0.04) / 3
    for s in (-1, 1):
        for k in range(n):
            a = x0 - 0.01 - k * w
            side_box(P, f"ds{s}{k}", s, HW - 0.02, a - 0.045, a - w + 0.045, FLOOR + 0.02, z1, m["side"], 0.0, depth=0.08)
            side_box(P, f"dk{s}{k}", s, HW - 0.02, a - 0.12, a - w + 0.12, FLOOR + 0.26, FLOOR + 0.35, m["side_dk"], 0.014, depth=0.05)
        for k in range(n + 1):
            x = min(x0 - 0.05, max(-L + 0.07, x0 - k * w))
            side_box(P, f"dp{s}{k}", s, HW - 0.02, x - 0.05, x + 0.05, FLOOR - 0.02, z1 + 0.03, m["rail"], 0.018, depth=0.1)
    box("dr", -L + 0.02, -L + 0.1, -HW + 0.12, HW - 0.12, FLOOR + 0.02, z1, m["side"], parent=P)
    box("drk", -L + 0.006, -L + 0.05, -HW + 0.2, HW - 0.2, FLOOR + 0.26, FLOOR + 0.35, m["side_dk"], parent=P)
    box("df", x0 - 0.07, x0, -HW + 0.04, HW - 0.04, FLOOR + 0.02, 1.75, m["side"], parent=P)
    for y in (-HW + 0.12, 0.0, HW - 0.12):
        box(f"dfp{y:.1f}", x0 - 0.03, x0 + 0.05, y - 0.08, y + 0.08, FLOOR, 2.32, m["rail"], parent=P)
    box("dft", x0 - 0.042, x0 + 0.062, -HW + 0.06, HW - 0.06, 2.24, 2.36, m["rail"], parent=P)
    if full:
        furniture(P, m, x0 - 0.14, z0)


def furniture(P, m, x0, z0):
    """積んだ家具: 衣装だんす・白い冷蔵庫・長椅子・巻いた敷物・紙の箱（前から後ろへ）"""
    x1 = -L + 0.16
    t = (x0 - x1)
    a = x0 - t * 0.3     # 衣装だんす（全幅）
    box("wd", a, x0, -1.0, 1.0, z0, 2.62, m["walnut"], bevel=0.02, parent=P)
    box("wdt", a - 0.03, x0 + 0.03, -1.04, 1.04, 2.56, 2.68, m["walnut_dk"], bevel=0.02, parent=P)
    for s in (-1, 1):
        for k in (0, 1):
            u = a + 0.09 + k * (x0 - a - 0.09) / 2
            side_box(P, f"wdp{s}{k}", s, 1.0, u, u + (x0 - a - 0.27) / 2, z0 + 0.55, 2.42, m["walnut_dk"], 0.016)
    b = a - 0.08
    c = b - t * 0.15     # 冷蔵庫（右）と、横に立てた机の板（左）
    box("fr", c, b, 0.12, 1.0, z0, 2.3, m["enamel"], bevel=0.09, seg=3, parent=P)
    side_box(P, "frl", 1, 1.0, c + 0.02, b - 0.02, 1.78, 1.84, m["under"], 0.01)
    side_box(P, "frh", 1, 1.0, c + 0.08, c + 0.16, 1.9, 2.12, m["under"], 0.02)
    box("tb", c, b, -1.0, -0.02, z0, 2.06, m["plank"], bevel=0.03, parent=P)
    e = c - 0.1
    f = e - t * 0.3      # 長椅子（右を向く。背もたれは左）
    box("sb", f, e, -0.95, 1.0, z0, z0 + 0.62, m["sofa"], bevel=0.09, seg=3, parent=P)
    box("sk", f, e, -1.0, -0.52, z0 + 0.3, 2.14, m["sofa"], bevel=0.12, seg=3, parent=P)
    for k, x in enumerate((e - 0.26, f)):
        box(f"sa{k}", x - 0.012, x + 0.272, -0.9, 1.012, z0 + 0.2, z0 + 0.92, m["sofa"], bevel=0.1, seg=3, parent=P)
    cyl("rug", (e + f) / 2, 0.36, z0 + 0.62 + 0.17, 0.2, e - f + 0.1, "x", m["rug"], verts=20, parent=P)
    for s in (-1, 1):
        cyl(f"ruge{s}", (e + f) / 2 + s * ((e - f) / 2 + 0.05), 0.36, z0 + 0.62 + 0.17, 0.12, 0.03, "x", m["cut"], verts=16, parent=P)
    g = f - 0.08         # 紙の箱 3 つ
    for k, (xa, xb, ya, yb, za, zb) in enumerate(((x1, g, -1.0, 1.0, z0, 1.78), (x1 + 0.02, g - 0.3, -0.92, 0.2, 1.79, 2.36), (x1 + 0.1, g - 0.05, 0.28, 0.96, 1.79, 2.16))):
        box(f"ct{k}", xa, xb, ya, yb, za, zb, m["carton"], bevel=0.015, parent=P)
        xm, ym = (xa + xb) / 2, (ya + yb) / 2
        box(f"cta{k}", xm - 0.06, xm + 0.06, ya - 0.012, yb + 0.012, za + 0.02, zb + 0.012, m["tape"], parent=P)
        if k == 0:
            box("ctm", xa - 0.012, xb + 0.0, ya - 0.008, yb + 0.008, (za + zb) / 2 - 0.03, (za + zb) / 2 + 0.03, m["tape"], parent=P)


def build(variant):
    row, d = variant.rsplit("_", 1)
    cab, bed = row.split("-")
    P = place("truck60", d, SCALE)
    m = materials()
    x0 = (cab_a if cab == "a" else cab_b)(P, m)
    chassis(P, m, cab, x0)
    full = bed.endswith("full")
    {"coal": bed_coal, "log": bed_log, "furniture": bed_furniture}[bed.removesuffix("full")](P, m, x0, full)
    return P
