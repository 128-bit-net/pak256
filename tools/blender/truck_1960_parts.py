"""貨物トラックの 2 代目（1960 年。石炭・長物用・混載用）の共通の運転台と車台（#1088）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る）。3 つのモデルは
objects/vehicle/road/<種類>_2/blender/<種類>_2.py で、荷台だけを持つ。座標はモデルの座標（親のローカル。m。拡大の前）:
x = 前（前の端が 0、後ろへ負）、y = 右、z = 上。
- 大きさ: 実物 7m × 2.5m を、親の拡大 (13.2 / 7, 1.40, 1.87) で描く（length 8。3 つとも同じ倍率で、運転台を共通にする）。
- 運転台は前の平らな、角の丸い形（傾いた広い窓・淡い灰の屋根・横長の格子）で、会社の色1（戸の線は暗く、屋根は淡い灰）。
- 夜の灯り（docs/player-color.md の「夜と灯りの色」）: 前照灯と尾灯だけ。運転台の窓は光らせない。
"""
import vehicles as V
from common import box, cyl, keep_color, mat
from body_parts import basics, company, dome, end_box, face_panel, plan, road_wheel, side_box, stack
from road_vehicle_parts import lin
from vehicle_parts import side_y

L = 7.0
SCALE = (8 * V.M_PER_UNIT / L, 1.40, 1.87)
HW = 1.25
CAB_HW = 1.17
CAB_BACK = -1.62      # 運転台の後ろの端（描く長さ 3.06m）
AXLES = (-1.0, -5.55)
WHEEL_R = 0.44
FLOOR = 0.98


def materials(extra):
    """運転台・車台の材質に、荷台の材質（extra(m) が足す）を加える。"""
    m = basics("tr60")
    m["pc"] = company("tr60_pc")
    m["pc_dark"] = company("tr60_pc_dark", -2)
    m["lamp"] = keep_color(m["lamp"])
    m["chrome"] = mat("tr60_chrome", (0.50, 0.51, 0.52), rough=0.35, metal=0.5)
    m["white"] = mat("tr60_white", lin((206, 204, 196)), rough=0.5, noise=(3.0, 0.02))
    m["rail"] = mat("tr60_rail", lin((74, 78, 84)), rough=0.6, noise=(4.0, 0.05))
    m["steel"] = mat("tr60_steel", (0.42, 0.43, 0.45), rough=0.45, metal=0.8)   # 左の燃料のタンク
    extra(m)
    return m


def lamps(P, m, face, y, z, r=0.17):
    for s in (-1, 1):
        x = face(s * y, z)
        cyl(f"hr{s}", x - 0.085, s * y, z, r, 0.16, "x", m["chrome"], verts=24, parent=P)
        cyl(f"hl{s}", x - 0.07, s * y, z, r * 0.76, 0.16, "x", m["lamp"], verts=24, parent=P)


def cab(P, m):
    """前の平らな運転台。運転台の後ろの端の x を返す。腰から下は立ち、窓の段から後ろへ傾く。角は大きく丸い"""
    xr, belt, eave, top = CAB_BACK, 1.6, 2.4, 2.7

    def back(z):
        return 0.02 + 0.3 * max(0.0, (z - belt) / (eave - belt)) + 0.05 * max(0.0, (0.85 - z) / 0.3)

    def face(y, z):
        return -back(z)
    r = (0.24, 0.34)
    zs = (0.56, 0.72, 0.9, 1.2, belt - 0.08, belt, 1.8, 2.05, 2.26, eave)
    rings = [(z, plan(-back(z), xr, CAB_HW, r, (0.08, 0.1), n=7)) for z in zs]
    rings += [(z, plan(-back(eave) - d * 0.9, xr + d * 0.4, CAB_HW - d, r, (0.08, 0.1), n=7)) for z, d in dome(eave, top, 0.26)[1:]]
    stack("cab", rings, lambda x, y, z, k: "white" if z > eave else "chrome" if k == 4 else "pc", m, P, cap="white")
    # 屋根の後ろの端の会社の色の帯: 真後ろ寄り（nw）では運転台の壁が荷に隠れ、屋根しか見えないので、持ち主が分かるようにする（#821）
    box("roofband", xr + 0.1, xr + 1.1, -CAB_HW + 0.24, CAB_HW - 0.24, top - 0.03, top + 0.015, m["pc"], bevel=0.008, parent=P)
    # 前の窓（2 枚を細い柱で分ける。角の丸みの近くまで広い）
    face_panel(P, "wsf", face, -0.98, 0.98, belt + 0.06, eave - 0.04, m["dark"], 0.012, trim=(0.05, 0.05))
    for s in (-1, 1):
        face_panel(P, f"ws{s}", face, *((0.045, 0.92) if s > 0 else (-0.92, -0.045)), belt + 0.11, eave - 0.09, m["fglass"], 0.024, depth=0.036)
    # 横長の格子（明るい縁の中の暗い網に、横の桟 1 本）と前照灯
    end_box(P, "gf", -0.02, 1, -0.56, 0.56, 0.86, 1.3, m["chrome"], 0.02, bevel=0.03)
    end_box(P, "gi", -0.02, 1, -0.48, 0.48, 0.92, 1.24, m["frame"], 0.03, depth=0.036)
    end_box(P, "gb", -0.02, 1, -0.48, 0.48, 1.05, 1.12, m["chrome"], 0.036, depth=0.024)
    lamps(P, m, face, 0.8, 1.06)
    side_details(P, m, -0.5, xr + 0.16, belt, eave)
    box("bump", -0.3, 0.0, -CAB_HW + 0.02, CAB_HW - 0.02, 0.36, 0.6, m["chrome"], bevel=0.05, parent=P)
    return xr


def side_details(P, m, x0, x1, belt, eave):
    """側面の窓・戸の線・取っ手。戸は両側（窓は左右同じ）"""
    for s in (-1, 1):
        side_box(P, f"swf{s}", s, CAB_HW, x0, x1, belt + 0.03, eave - 0.06, m["dark"], 0.012, bevel=0.05)
        side_box(P, f"swg{s}", s, CAB_HW, x0 - 0.06, x1 + 0.06, belt + 0.08, eave - 0.12, m["glass"], 0.024)
        for x in (x0 + 0.02, x1 - 0.02):   # 戸の縁の線
            side_box(P, f"dl{s}{x:.2f}", s, CAB_HW, x - 0.03, x + 0.03, 0.66, belt - 0.1, m["pc_dark"], 0.018)
        side_box(P, f"hd{s}", s, CAB_HW, x1 + 0.1, x1 + 0.28, belt - 0.26, belt - 0.17, m["chrome"], 0.03)


def chassis(P, m, x0):
    """はしご形の車台・燃料のタンク・工具の箱・車輪（後ろは複輪）"""
    fx, rx = AXLES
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
