"""1995 年の貨物トラック（石炭・長物用・混載用の 3 形と、鋼材・タンクローリーの 2 形）の共通の運転台と車台（#1775）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る）。モデルは objects/vehicle/road/<車両>/blender/<車両>.py で、
荷台だけを持つ。座標はモデルの座標（親のローカル。m。拡大の前）: x = 前（前の端が 0、後ろへ負）、y = 右、z = 上。
- 大きさ: 単車（3 軸）は実物 9m を length 10 で描く。幅と高さの倍率は 2 代目（truck_1960_parts.py）と同じで、長さの倍率も高さとほぼ同じ（車輪が丸い）。
  長い車（けん引車とトレーラ）も同じ倍率で、車体の長さと車軸の位置だけを変える（部品ごとの引数）。
- 運転台は角ばった平らな前: 1 枚の大きな窓と日よけ、格子からバンパーまで一体の暗い面、屋根の上の風よけ。屋根と風よけも会社の色1（2 代目は淡い灰の丸い屋根）。
  真後ろ寄り（nw）では屋根と風よけしか見えないので、荷台と積み荷は TOP より高くしない。
- 夜の灯り（docs/player-color.md の「夜と灯りの色」）: 前照灯と尾灯だけ。運転台の窓は光らせない。
"""
import vehicles as V
from common import box, cyl, keep_color, mat
from body_parts import basics, company, end_box, face_panel, plan, road_wheel, side_box, stack
from road_vehicle_parts import lin
from vehicle_parts import hull, side_y

L = 9.0
SCALE = (10 * V.M_PER_UNIT / L, 1.40, 1.87)
HW = 1.25
CAB_HW = 1.18
CAB_BACK = -1.78      # 運転台の後ろの端（描く長さ 3.26m）
BED_X = -1.98         # 単車の荷台の前の端
ROOF, TOP = 2.82, 3.14   # 運転台の屋根と、風よけの頂
AXLES = (-1.06, -6.42, -7.46)
WHEEL_R = 0.45
FLOOR = 1.0
SKIRT = 0.86          # 暗いバンパーの帯の上の端（ここから上が会社の色）
BELT, WS_TOP = 1.56, 2.46   # 前の窓の下と上


def materials(extra):
    """運転台・車台の材質に、荷台の材質（extra(m) が足す）を加える。"""
    m = basics("tr95")
    m["pc"] = company("tr95_pc")
    m["pc_dark"] = company("tr95_pc_dark", -2)
    m["lamp"] = keep_color(m["lamp"])
    m["trim"] = mat("tr95_trim", (0.050, 0.052, 0.057), rough=0.6)              # バンパー・格子の暗い樹脂
    m["slat"] = mat("tr95_slat", (0.22, 0.225, 0.235), rough=0.5)
    m["cover"] = mat("tr95_cover", lin((150, 154, 158)), rough=0.55, noise=(3.0, 0.03))   # 側面の下の覆い
    m["cover_dk"] = mat("tr95_cover_dk", lin((104, 108, 113)), rough=0.6)
    m["rail"] = mat("tr95_rail", lin((66, 69, 75)), rough=0.6, noise=(4.0, 0.05))
    m["steel"] = mat("tr95_steel", (0.48, 0.49, 0.51), rough=0.4, metal=0.7)
    extra(m)
    return m


def front(z):
    """高さ z の、運転台の前の面の x（窓は傾き、窓の上は屋根へ強く寝る）"""
    pts = ((SKIRT, -0.03), (BELT, -0.05), (WS_TOP, -0.25), (2.7, -0.38), (ROOF, -0.56))
    for (z0, x0), (z1, x1) in zip(pts, pts[1:]):
        if z <= z1:
            return x0 + (x1 - x0) * max(0.0, z - z0) / (z1 - z0)
    return pts[-1][1]


def cab(P, m, intake=True):
    """角ばった平らな運転台と、屋根の上の風よけ。intake は運転台の後ろの吸気の筒（箱の荷台で隠れる車は False）"""
    xr = CAB_BACK

    def face(y, z):
        return front(z)
    r, rr = (0.10, 0.13), (0.05, 0.06)
    low = [(z, plan(x, xr + 0.02, CAB_HW - d, r, rr, n=4)) for z, x, d in ((0.3, -0.05, 0.03), (0.38, 0.0, 0.0), (SKIRT, 0.0, 0.0))]
    stack("bumper", low, lambda x, y, z, k: "trim", m, P)
    rings = [(z, plan(front(z), xr, CAB_HW - d, r, rr, n=4))
             for z, d in ((SKIRT - 0.01, 0.0), (1.2, 0.0), (BELT, 0.0), (2.0, 0.01), (WS_TOP, 0.03), (2.7, 0.07), (ROOF, 0.18))]
    stack("cab", rings, lambda x, y, z, k: "pc", m, P)
    # 屋根の上の風よけ: 前が低く後ろが高いくさび。左右は絞る
    w, b = CAB_HW - 0.12, xr + 0.03
    hull("deflector", [(x, s * y, z) for s in (-1, 1) for x, y, z in (
        (-0.66, w - 0.18, ROOF - 0.02), (-0.84, w, ROOF - 0.02), (b, w, ROOF - 0.02),
        (-0.72, w - 0.22, ROOF + 0.06), (-1.28, w - 0.12, TOP - 0.04), (-1.42, w - 0.14, TOP), (b, w - 0.12, TOP), (b, w, TOP - 0.1))], m["pc"], P)
    # 風よけの足元の暗い縁: 屋根も風よけも同じ色なので、真正面（se）で 1 つの四角に見えないように分ける
    hull("defbase", [(x, s * y, z) for s in (-1, 1) for z in (ROOF - 0.03, ROOF + 0.03) for x, y in ((-0.53, w - 0.16), (-0.78, w + 0.035), (b + 0.06, w + 0.035))], m["trim"], P)
    # 前の窓（柱の無い 1 枚）と日よけ
    face_panel(P, "wsf", face, -1.09, 1.09, BELT, WS_TOP, m["dark"], 0.012, trim=(0.04, 0.04))
    face_panel(P, "wsg", face, -1.0, 1.0, BELT + 0.09, WS_TOP - 0.1, m["fglass"], 0.024, depth=0.036, trim=(0.03, 0.03))
    face_panel(P, "visor", face, -1.06, 1.06, WS_TOP - 0.06, WS_TOP + 0.09, m["trim"], 0.10, depth=0.03)
    # 格子: バンパーまで続く暗い面に、明るい横の桟 2 本
    hull("grille", [(front(z) + o, s * y, z) for s in (-1, 1) for y, z in ((0.86, SKIRT - 0.02), (0.72, 1.36)) for o in (-0.05, 0.02)], m["trim"], P)
    for k, z in enumerate((1.0, 1.2)):
        end_box(P, f"slat{k}", front(z), 1, -0.62, 0.62, z - 0.045, z + 0.045, m["slat"], 0.028)
    # 四角い前照灯（バンパーの中）と、間の空気の口
    for s in (-1, 1):
        end_box(P, f"hl{s}", 0.0, 1, *sorted((s * 0.64, s * 1.04)), 0.54, 0.78, m["lamp"], 0.004)
    end_box(P, "airgap", 0.0, 1, -0.5, 0.5, 0.5, 0.64, m["dark"], 0.003)
    cab_sides(P, m)
    if intake:
        box("intake", xr - 0.15, xr - 0.01, -1.02, -0.74, 0.95, 2.72, m["trim"], bevel=0.03, parent=P)
    return xr


def cab_sides(P, m):
    """側面の大きな窓（前が下がる）・戸の線・鏡・踏み段・車輪の覆い"""
    xa, xb = -0.34, -1.3
    for s in (-1, 1):
        def pane(name, grow, key, out):
            pts = ((xa + grow, BELT - 0.14 - grow), (xa - 0.13 + grow * 0.6, 2.4 + grow), (xb - grow, 2.4 + grow),
                   (xb - grow, BELT + 0.04 - grow), (xa - 0.42, BELT + 0.04 - grow))
            hull(f"{name}{s}", [(x, s * y, z) for x, z in pts for y in (CAB_HW - 0.08, CAB_HW + out)], m[key], P)
        pane("swf", 0.0, "dark", 0.010)
        pane("swg", -0.07, "glass", 0.020)
        for x in (xa + 0.02, xb - 0.05):
            side_box(P, f"dl{s}{x:.2f}", s, CAB_HW, x - 0.028, x + 0.028, SKIRT + 0.02, BELT - 0.14, m["pc_dark"], 0.012)
        side_box(P, f"hd{s}", s, CAB_HW, xb + 0.06, xb + 0.26, BELT - 0.22, BELT - 0.13, m["trim"], 0.02)
        side_box(P, f"mirror{s}", s, CAB_HW, -0.36, -0.2, 1.74, 2.26, m["trim"], HW - CAB_HW, bevel=0.03)
        cyl(f"arch{s}", AXLES[0], s * (CAB_HW - 0.02), WHEEL_R, 0.58, 0.05, "y", m["dark"], verts=32, parent=P)
        side_box(P, f"step{s}", s, CAB_HW, -0.24, -0.46, 0.5, 0.56, m["slat"], 0.012)


def wheels(P, m, axles, tag="", single=()):
    """車軸の並び。single の番号は 1 本のタイヤ、ほかは複輪。tag の無い最初の軸は運転台の前輪（運転台の幅に合わせる）"""
    for k, x in enumerate(axles):
        steer = k == 0 and not tag
        for s in (-1, 1):
            road_wheel(P, m, f"{tag}{k}{s}", x, s, CAB_HW + 0.03 if steer else HW - 0.01, WHEEL_R, dual=k not in single)


def beams(P, m, x0, x1, z0=0.66, z1=0.92, tag=""):
    """はしご形の車台: 縦の梁 2 本と横の梁"""
    for s in (-1, 1):
        box(f"beam{tag}{s}", x1 + 0.03, x0, *side_y(s, 0.46, 0.0, 0.14), z0, z1, m["rail"], parent=P)
    n = max(2, round((x0 - x1) / 1.6))
    for k in range(n):
        x = x0 - 0.3 - (x0 - x1 - 0.5) * k / (n - 1)
        box(f"xm{tag}{k}", x - 0.07, x + 0.07, -0.47, 0.47, z0 + 0.02, z1 - 0.02, m["rail"], parent=P)


def side_covers(P, m, x0, x1, tag="", top=0.9):
    """車輪の間の、側面の下の覆い（淡い灰の板。下の縁と継ぎ目は暗い）。x0 > x1"""
    for s in (-1, 1):
        side_box(P, f"cov{tag}{s}", s, HW - 0.05, x0, x1, 0.36, top, m["cover"], 0.0, bevel=0.02, depth=0.07)
        side_box(P, f"covl{tag}{s}", s, HW - 0.05, x0 - 0.03, x1 + 0.03, 0.3, 0.42, m["cover_dk"], 0.012, depth=0.07)
        n = max(2, round((x0 - x1) / 1.3))
        for k in range(1, n):
            x = x0 - (x0 - x1) * k / n
            side_box(P, f"covs{tag}{s}{k}", s, HW - 0.05, x - 0.03, x + 0.03, 0.42, top - 0.02, m["cover_dk"], 0.008)
    box(f"covin{tag}", x1 + 0.08, x0 - 0.08, -HW + 0.14, HW - 0.14, 0.42, 0.84, m["dark"], parent=P)   # 覆いの間の暗がり（向こうが透けない）


def guards(P, m, axles, tag=""):
    """続いた後ろの車輪の上の、暗い泥よけ（前と後ろが下がる）"""
    a, b = max(axles) + 0.56, min(axles) - 0.56
    for s in (-1, 1):
        y = side_y(s, HW - 0.03, -0.5, 0.0)
        hull(f"guard{tag}{s}", [(x, yy, z) for x, z in ((a, 0.8), (a - 0.16, 0.98), (b + 0.16, 0.98), (b, 0.8)) for yy in y], m["trim"], P)


def rear_end(P, m, xb):
    """後ろの端: 横の梁・巻き込みよけの棒・四角い尾灯。xb = 車体の後ろの端"""
    box("rear", xb + 0.012, xb + 0.14, -HW + 0.06, HW - 0.06, 0.62, 0.92, m["rail"], parent=P)
    box("under", xb + 0.05, xb + 0.15, -HW + 0.16, HW - 0.16, 0.36, 0.5, m["cover_dk"], parent=P)
    for s in (-1, 1):
        box(f"ubar{s}", xb + 0.07, xb + 0.14, *side_y(s, 0.6, 0.0, 0.1), 0.48, 0.66, m["rail"], parent=P)
        end_box(P, f"tl{s}", xb + 0.012, -1, *sorted((s * 0.72, s * 1.12)), 0.65, 0.89, m["tail"], 0.008)


def chassis(P, m):
    """単車（3 軸）の車台: 梁・覆い・泥よけ・車輪・後ろの端"""
    beams(P, m, -0.5, -L)
    side_covers(P, m, CAB_BACK - 0.12, AXLES[1] + 0.62)
    guards(P, m, AXLES[1:])
    wheels(P, m, AXLES, single=(0,))
    rear_end(P, m, -L)
