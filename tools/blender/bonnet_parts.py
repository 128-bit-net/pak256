"""ボンネット型（鼻のある戦前の形）の道路の車両の共通部品（#1290。bus_1930 と、貨物のトラック coal_truck_1930・log_truck_1930・furniture_truck_1930・steel_truck_1930 が使う）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る）。
座標はモデルの座標（親のローカル。m。拡大の前）: x = 前（前の端が 0、後ろへ負）、y = 右、z = 上。
- 部品: `loft`（鼻の板金）・`fender`（弧の泥よけ）・`radiator`（放熱器）・`head_lamps`（独立した前照灯）。大きさは全部引数で受ける。
- `bonnet_cab`: 貨物のトラックの運転台ひとそろい（鼻・泥よけ・踏み板・運転台・前のバンパー）。形は 1 代目のタンクローリー
  （objects/vehicle/road/oil_truck/blender/oil_truck.py）の運転台を下敷きにした。車ごとの見分けは引数で付ける:
  grille（"shell" = 明るい枠の縦長の放熱器に縦の桟、"bars" = 暗い口に横の桟）・fender_style（"sweep" = 踏み板まで流れる泥よけ、
  "round" = 車輪だけを覆う丸い泥よけ）・fender_mat（泥よけの材質の鍵）。荷台の縁は荷台を作るモデルの側で変える。
- `bonnet_chassis`: 貨物のトラックの荷台より下（車台・車輪・燃料のタンク・後ろの端の横梁・尾灯）。材質は `truck_materials`。
- 会社の色は運転台と鼻（戸は 2 段下。docs/player-color.md の「貨物のトラック」）。泥よけは会社の色にしない。
形を変えると、読み込む車両の絵が全部変わる（直したら `tools/redraw_check.py --blender`）。
"""
import math

import vehicles as V
from body_parts import basics, company, dome, face_panel, plan, side_box, stack
from common import G, box, cyl, keep_color, mat
from road_vehicle_parts import fuel_tanks, ladder_frame, lin, tail_lamps, wheel
from vehicle_parts import mesh, side_y

CAB_BACK = -2.84                      # 運転台の後ろの端（下の X_SCALE で描くときの m）
X_SCALE = 8 * V.M_PER_UNIT / 7.6      # 運転台の前後の寸法を決めた倍率（タンクローリーと同じ）。車の倍率が違っても描く長さを同じにする


def cab_x(P, x, x_scale=X_SCALE):
    """運転台の前後の寸法 x を、親 P の拡大のモデルの座標に直す"""
    return x * x_scale / P.scale[0]


def loft(name, P, m, secs, seg=9, n=2.8):
    """前後の断面 (x, 半幅, 下, 上) を、角の丸い四角（超楕円の上半分）でつないだ板金。secs は前から後ろへ"""
    pts, faces = [], []
    k = 2 * seg + 1
    for x, hw, z0, z1 in secs:
        for i in range(k):
            a = math.pi * i / (2 * seg)
            y = -hw * math.copysign(abs(math.cos(a)) ** (2 / n), math.cos(a))
            pts.append(G(x, y, z0 + (z1 - z0) * math.sin(a) ** (2 / n)))
    r = len(secs)
    for s in range(r - 1):
        faces += [(s * k + i, s * k + i + 1, (s + 1) * k + i + 1, (s + 1) * k + i) for i in range(k - 1)]
    skin = len(faces)
    caps = [tuple(range(r * k, r * k + k)), tuple(range(r * k + k, r * k + 2 * k))]   # 前後の面は頂点を分けて平らに
    return mesh(name, pts + pts[:k] + pts[-k:], faces + caps, m, P, smooth=range(skin))


def fender(P, name, s, m, xa, zc, rx, rz, y0, y1, a0=8, a1=165, tail=None, lip=0.16):
    """側面 s の泥よけ: 車軸 (xa, zc) を囲む弧（半径 rx・rz。角度 a0〜a1 度、0 = 前）を、中心線からの距離 y0〜y1 に張り、外の縁を丸めて下ろす。
    tail = (x, z) を渡すと、弧の終わりからその点までなだらかに下ろす（踏み板へ流れる形）"""
    path = [(xa + rx * math.cos(math.radians(a0 + (a1 - a0) * i / 16)), zc + rz * math.sin(math.radians(a0 + (a1 - a0) * i / 16))) for i in range(17)]
    if tail:
        (xe, ze), (xt, zt) = path[-1], tail
        path += [(xe + (xt - xe) * t, zt + (ze - zt) * (0.5 + 0.5 * math.cos(math.pi * t)) ** 1.15) for t in (i / 8 for i in range(1, 9))]
    w = y1 - y0
    sec = ((y0, 0.0), (y0 + 0.55 * w, 0.0), (y0 + 0.8 * w, 0.12 * lip), (y0 + 0.95 * w, 0.42 * lip), (y1, lip), (y1 - 0.01, lip * 1.5))
    pts = []
    for i, (x, z) in enumerate(path):
        (xp, zp), (xq, zq) = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
        ln = math.hypot(xq - xp, zq - zp)
        nx, nz = (zq - zp) / ln, -(xq - xp) / ln      # 弧の外を向く
        pts += [G(x - nx * d, s * y, z - nz * d) for y, d in sec]
    c = len(sec)
    faces = [(i * c + j, i * c + j + 1, (i + 1) * c + j + 1, (i + 1) * c + j) for i in range(len(path) - 1) for j in range(c - 1)]
    return mesh(name, pts, faces, m, P, smooth=range(len(faces)))


def radiator(P, m, x, hw, z0, z1, rim, style="shell", depth=0.14):
    """鼻の先の放熱器。x = 前の面、rim = (枠の幅, 枠の高さ)（どちらも 1px 以上に）。
    shell は明るい枠（m["chrome"]）の中の暗い網に縦の桟 1 本、bars は暗い口に明るい横の桟 3 本"""
    ry, rz = rim
    if style == "bars":
        box("grille", x - depth, x, -hw, hw, z0, z1, m["frame"], bevel=0.04, parent=P)
        for k in (1, 2, 3):
            z = z0 + (z1 - z0) * k / 4
            box(f"gbar{k}", x - 0.04, x + 0.02, -hw + 0.03, hw - 0.03, z - rz * 0.4, z + rz * 0.4, m["chrome"], parent=P)
        return
    loft("radiator", P, m["chrome"], [(x, hw, z0, z1), (x - depth, hw + 0.02, z0, z1 + 0.02)], n=5.0)
    loft("core", P, m["core"], [(x + 0.02, hw - ry, z0 + rz, z1 - rz), (x - 0.05, hw - ry, z0 + rz, z1 - rz)], n=6.0)
    box("gbar", x - 0.02, x + 0.035, -ry * 0.45, ry * 0.45, z0 + rz, z1 - rz, m["chrome"], parent=P)


def head_lamps(P, m, x, y, z, r, depth=0.3):
    """鼻の両脇に立つ丸い前照灯（明るい筒の中の、昼は光らない淡い面）。x = 前の面"""
    for s in (-1, 1):
        cyl(f"lamph{s}", x - depth / 2, s * y, z, r, depth, "x", m["chrome"], verts=24, parent=P)
        cyl(f"lamp{s}", x + 0.003, s * y, z, r * 0.8, 0.03, "x", m["lamp"], verts=24, parent=P)


def bonnet_materials(prefix):
    """この部品が使う材質（body_parts.basics・road_vehicle_parts.base_materials の辞書に足して渡す）"""
    return {
        "pc": company(prefix + "_pc"),
        "pc_door": company(prefix + "_pc_door", -2),
        "pc_line": company(prefix + "_pc_line", -1),
        "fender": mat(prefix + "_fender", (0.022, 0.023, 0.026), rough=0.32, spec=0.6),
        "chrome": mat(prefix + "_chrome", (0.50, 0.51, 0.52), rough=0.35, metal=0.45),
        "core": mat(prefix + "_core", (0.05, 0.052, 0.056), rough=0.6, metal=0.3),
    }


def truck_materials(prefix):
    """ボンネット型の貨物のトラックの、荷台のほかの材質ひとそろい（前照灯は会社の色に食われないように keep_color）"""
    m = basics(prefix)
    m.update(bonnet_materials(prefix))
    m["lamp"] = keep_color(m["lamp"])
    m["tank"] = mat(prefix + "_tank", lin((100, 104, 108)), rough=0.5, metal=0.3)
    return m


def bonnet_chassis(P, m, length, hw, bed_x, axles, wheel_r, z_floor):
    """貨物のトラックの荷台より下。bed_x = 荷台の前の端、z_floor = 荷台の下の高さ、axles = (前, 後ろ) の車軸の x。後ろは複輪"""
    ladder_frame(P, m, -0.4, -length + 0.06, 0.62, 0.45, z_floor + 0.02, axles, arch=0.56, under_hw=0.95, under_z=(0.26, z_floor - 0.08))
    for k, x in enumerate(axles):
        for s in (-1, 1):
            wheel(P, m, f"{k}{s}", x, s, hw - 0.02, r=wheel_r, dual=k == 1)
    fuel_tanks(P, m, bed_x - 0.12, hw - 0.09, 0.36, z_floor - 0.04)
    box("rsill", -length + 0.012, -length + 0.36, -hw + 0.12, hw - 0.12, 0.22, z_floor + 0.03, m["under"], bevel=0.03, parent=P)
    tail_lamps(P, m, -length, hw - 0.34, z0=0.46, z1=0.74, half=0.18)


def bonnet_cab(P, m, hw, axle, wheel_r, top=2.5, grille="shell", fender_style="sweep", fender_mat="fender", x_scale=X_SCALE):
    """ボンネット型の運転台。運転台の後ろの端の x を返す。hw = 車体の半幅（泥よけの外の縁）、axle = 前の車軸の x、top = 屋根の頂の高さ。
    x_scale = 運転台と鼻の前後の倍率（短い車で、鼻を詰めるときに小さくする）。
    m は basics か base_materials に bonnet_materials を足した辞書（lamp は会社の色に食われないよう keep_color にしておく）"""
    def X(v):
        return cab_x(P, v, x_scale)
    chw, xr, xf, belt, eave = hw - 0.12, X(CAB_BACK), X(-1.80), 1.56, top - 0.30
    # 鼻: 放熱器から運転台へ少しずつ広く高くなる。横に通風口の面（1 段下）
    loft("hood", P, m["pc"], [(X(-0.19), 0.50, 0.60, 1.42), (X(-0.80), 0.57, 0.60, 1.48), (X(-1.55), 0.68, 0.60, 1.55), (X(-1.86), 0.90, 0.60, 1.58)])
    for s in (-1, 1):
        side_box(P, f"louver{s}", s, 0.61, X(-1.48), X(-0.95), 1.08, 1.26, m["pc_line"], 0.03, depth=0.10)
    radiator(P, m, X(-0.09), 0.50, 0.56, 1.46, (0.12, 0.10), grille)
    # 運転台: 立った壁と、角の丸い屋根。前の窓はわずかに後ろへ傾く

    def face(y, z):
        return xf - 0.10 * max(0.0, z - belt) / (eave - belt)
    r, rr = (0.10, 0.16), (0.10, 0.14)
    rings = [(z, plan(face(0, z), xr, chw, r, rr)) for z in (0.60, 0.90, 1.25, belt, 1.80, 2.0, eave)]
    rings += [(z, plan(face(0, eave) - d * 0.55, xr + d * 0.4, chw - d, r, rr)) for z, d in dome(eave, top, 0.34)[1:]]
    stack("cab", rings, lambda x, y, z, k: "pc", m, P)
    for s in (-1, 1):
        y0, y1 = side_y(s, 0.09, 0.0, chw - 0.23)   # 間の柱は斜めの向きでも 1px
        face_panel(P, f"ws{s}", face, y0, y1, belt + 0.06, eave - 0.05, m["fglass"], 0.015)
        side_box(P, f"swin{s}", s, chw, X(-2.62), X(-2.02), belt + 0.06, eave - 0.06, m["glass"], 0.014, bevel=0.03)
        side_box(P, f"door{s}", s, chw, X(-2.68), X(-1.98), 0.70, belt - 0.04, m["pc_door"], 0.012, bevel=0.02)
        side_box(P, f"handle{s}", s, chw, X(-2.64), X(-2.48), belt - 0.2, belt - 0.12, m["chrome"], 0.03, depth=0.02)
    box("rwin", xr - 0.012, xr + 0.03, -0.5, 0.5, belt + 0.14, eave - 0.1, m["glass"], parent=P)
    # 泥よけと踏み板
    step_z = 0.50
    for s in (-1, 1):
        tail = (X(-1.90), step_z + 0.05) if fender_style == "sweep" else None
        fender(P, f"fender{s}", s, m[fender_mat], axle, wheel_r, X(0.76), 0.68, 0.52, hw, a1=112 if tail else 165, tail=tail)
        y0, y1 = side_y(s, chw - 0.2, 0.0, hw - chw + 0.2)
        box(f"step{s}", xr, X(-1.86), y0, y1, step_z - 0.08, step_z + 0.04, m[fender_mat], bevel=0.02, parent=P)
        box(f"sill{s}", xr + 0.01, X(-1.80), *side_y(s, chw - 0.3, 0.0, 0.24), step_z, 0.64, m["dark"], parent=P)
    head_lamps(P, m, X(-0.26), 0.80, 1.12, 0.17, X(0.30))
    # 前のバンパーと、鼻・泥よけとの間をふさぐ暗い台（すき間から地面が見えると、バンパーが浮いて見える）
    box("bumper", X(-0.10), 0.0, -hw + 0.06, hw - 0.06, 0.29, 0.50, m["chrome"], bevel=0.035, parent=P)
    box("apron", X(-0.60), X(-0.08), -hw + 0.14, hw - 0.14, 0.18, 0.58, m["dark"], parent=P)
    return xr
