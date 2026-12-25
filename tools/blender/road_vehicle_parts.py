"""Blender で描く道路の車両（トラック・バン・バス）のモデルが共有する部品（#763）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る。モデルは `from road_vehicle_parts import ...`）。
道路の車両だけが使う（線路の車両の部品は vehicle_parts.py）。座標はモデルの座標（親のローカル。m。拡大の前の実物の値）:
x = 前（前の端が 0、後ろへ負）、y = 右（進む向きの右）、z = 上。親の拡大は (描く長さ / 実物の長さ, 幅の倍率, 高さの倍率)。
形を変えると、読み込む車両の絵が全部変わる（直したら `tools/redraw_check.py --blender`）。

置き方は tools/vehicles.py の決まりそのまま（`place`。右側の車線の基準点に前の端を置き、V.HEADING に前を向ける。bus.py と同じ）。
外接枠は今の絵（objects/vehicle/road/draw_vehicles.py の箱）と ±2px に収める（tools/test_vehicle_road.py）。
そのため部品は箱の外へ出さない: 前の端（x = 0）より前・幅の外・決まりの高さより上に出る物は置かない（鏡・アンテナは省く）。
灯りは昼に光らせない（docs/art-style.md の 1.3。暗い囲いの中の淡い面）。夜の前照灯・尾灯は、モデルが材質の辞書を lit_lamps に通したときだけ付く（#963）。
"""
import math


import vehicles as V
from common import G, box, cyl, light_mat, mat, pivot
from vehicle_parts import mesh, side_y


def lin(rgb, gain=1.0):
    """sRGB（0〜255）の色を Blender の線形の色にする。gain は sRGB の値に掛ける（光で暗くなる分を先に足す）。"""
    out = []
    for c in rgb:
        v = min(1.0, c * gain / 255)
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def place(name, direction, scale):
    """親の空オブジェクト。右側の車線の基準点（V.lane_point）に前の端を置き、V.HEADING に前を向け、scale 倍する。"""
    lx, ly = V.lane_point(direction)
    P = pivot(name, (lx * V.M_PER_TILE, ly * V.M_PER_TILE, 0), V.HEADING[direction])
    P.scale = scale
    return P


def split_variant(variant):
    """変種の名前 "<行>_<向き>"（積み荷の行のある車両）か "<向き>" を (行, 向き) にする。"""
    if "_" in variant:
        row, d = variant.rsplit("_", 1)
        return row, d
    return "", variant


def vivid(rgb, sat):
    """sRGB の色の彩度（HSV）を、1 との差の sat の割合だけ上げる（色相と明度はそのまま）。sat = 0 で元の色。
    空の光と鏡面で描いた色は今の絵より 0.1 ほど淡くなる（彩度 0.75 → 0.63〜0.68）ので、塗りの側で先に上げておく。"""
    import colorsys
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    s = s + sat * (1 - s)
    return tuple(round(c * 255) for c in colorsys.hsv_to_rgb(h, s, v))


def paint(name, rgb, gain=1.25, rough=0.5, grime=0.22, height=2.8, coat=0.0, sat=0.0):
    """車体の塗り（sRGB の色）。塗りのむらは弱く、下ほど少し暗い汚れ（今の絵の色に寄せる。art-style の 3 章のバスの観点）。
    sat は vivid の彩度の上げ幅（既定 0 = 色をそのまま使う）。"""
    if sat:
        rgb = vivid(rgb, sat)
    return mat(name, lin(rgb, gain), rough=rough, spec=0.4, noise=(3.0, 0.03), grime=grime, height=height, coat=coat)


def base_materials(prefix):
    """どの車両にもある材質: ガラス・暗い部品・タイヤ・ホイール・灯り（夜に光らせるときは lit_lamps）・尾灯・車台。"""
    return {
        "glass": mat(prefix + "_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25),
        "dark": mat(prefix + "_dark", (0.02, 0.02, 0.022), rough=0.7),
        "frame": mat(prefix + "_frame", (0.035, 0.035, 0.038), rough=0.6, bump=(40, 0.1)),
        "rubber": mat(prefix + "_rubber", (0.015, 0.015, 0.016), rough=0.9),
        "hub": mat(prefix + "_hub", (0.30, 0.31, 0.32), rough=0.45, metal=0.8, bump=(80, 0.05)),
        "lamp": mat(prefix + "_lamp", (0.80, 0.78, 0.68), rough=0.25, spec=0.6),
        "tail": mat(prefix + "_tail", (0.50, 0.05, 0.04), rough=0.3),
        "mesh": mat(prefix + "_mesh", (0.20, 0.21, 0.22), rough=0.5, metal=0.6, bump=(140, 0.35)),
    }


def lit_lamps(m):
    """材質の辞書の写しの前照灯（lamp）と尾灯（tail）を、夜に光る材質にする（tools/lights.py。#963）。
    トラックは客室が無いので、窓は光らせない（運転台の窓は元のガラス。docs/player-color.md の「夜と灯りの色」）。
    tail_off は元の尾灯の材質（横の面が前の見える向きにも映る尾灯は、箱を tail_off にして後ろの面だけを tail で重ねる）。"""
    return dict(m, tail_off=m["tail"], lamp=light_mat(m["lamp"], "lamp"), tail=light_mat(m["tail"], "tail"))


def mail_mark(P, prefix, tag, s, y, xm, half, z0, z1):
    """郵便の印（白い封筒。物の画面の郵便の記号と同じ形）を側面 s（+1 右・-1 左）に付ける（#1012。郵便のトラック 2 形と郵便車）。
    y = 印を付ける面の外面（中心線からの距離）、xm = 真ん中の x、half = 長さの半分。外へ 0.012m まで出す。
    縮めた画面で会社の色に埋もれないように、縦横とも 9px ほどにする（1/4 で、印だけの区画が残る大きさ）。"""
    cream = paint(f"{prefix}_markcream", (236, 233, 222), gain=1.05, grime=0.0)
    flap = paint(f"{prefix}_markflap", (178, 92, 80), grime=0.0)
    box(f"mark{tag}", xm - half, xm + half, *side_y(s, y, -0.01, 0.008), z0, z1, cream, parent=P)
    yy, zc, t = s * (y + 0.012), z0 + (z1 - z0) * 0.42, 0.15
    for q in (-1, 1):   # ふたの V の線
        pts = [(xm + q * half, yy, z1), (xm + q * half, yy, z1 - t), (xm, yy, zc - t), (xm, yy, zc)]
        mesh(f"markflap{tag}{q}", [G(*p) for p in pts], [(0, 1, 2, 3)], flap, P)


def tail_lamps(P, m, x_back, y, z0=0.32, z1=0.6, half=0.15):
    """尾灯の無かったトラックの、後ろの端の横梁（truck_1930 の rsill）に付ける赤い面 2 つ（#963）。x_back = 車体の後ろの端（面はその 4mm 内。真横の外形を変えない）。
    縮めても画素の過半を占めるように、実物より大きい（尾灯は過半の画素だけが光る。tools/lights.py の pick）。"""
    for s in (-1, 1):
        box(f"tl{s}", x_back + 0.004, x_back + 0.05, s * y - half, s * y + half, z0, z1, m["tail"], parent=P)


def wheel(P, m, tag, x, s, hw, r=0.45, width=0.28, dual=False):
    """車輪 1 つ（側面 s = +1 右・-1 左）。外面は車体の幅 hw の内 0.04m。下端は地面（z = 0）。
    ホイールはタイヤの外へ少し出す（埋まると黒い塊に見える。バスの r0）。dual は後ろの複輪（タイヤを 2 本分の幅に）。"""
    w = width * (1.9 if dual else 1.0)
    y_out = hw - 0.04
    yc = s * (y_out - w / 2)
    cyl(f"tire{tag}", x, yc, r, r, w, "y", m["rubber"], parent=P)
    cyl(f"hub{tag}", x, s * (y_out - 0.02), r, r * 0.55, 0.06, "y", m["hub"], verts=16, parent=P)
    cyl(f"cap{tag}", x, s * (y_out - 0.005), r, r * 0.2, 0.04, "y", m["dark"], verts=12, parent=P)


def ladder_frame(P, m, x0, x1, hw_frame, z0, z1, axles, arch=0.55, under_hw=None, under_z=(0.16, None)):
    """車台: 縦の 2 本の梁と、車輪の間の暗い下回り（燃料のタンク・道具の箱・影）。x0 > x1（前・後ろ）。
    下回りは車輪のアーチ（軸 ± arch）を避けて置く（車輪を読ませる）。"""
    for s in (-1, 1):
        y0, y1 = side_y(s, hw_frame - 0.12, 0.0, 0.12)
        box(f"rail{s}", x1 + 0.02, x0 - 0.02, y0, y1, z0, z1, m["frame"], parent=P)
    uh = under_hw if under_hw is not None else hw_frame
    zt = under_z[1] if under_z[1] is not None else z0
    edges = [x1 + 0.02] + [e for a in sorted((ax - arch, ax + arch) for ax in axles) for e in a] + [x0 - 0.02]
    for k in range(0, len(edges), 2):
        if edges[k + 1] - edges[k] > 0.05:
            box(f"under{k}", edges[k], edges[k + 1], -uh, uh, under_z[0], zt, m["frame"], parent=P)


def bumper(P, m, name, x0, x1, hw, z0, z1, mat_key="dark"):
    box(name, x0, x1, -hw, hw, z0, z1, m[mat_key], bevel=0.035, parent=P)


def head_lamp(P, m, tag, x, y, z, r=0.15):
    """丸い前照灯（昼は光らない）: 暗い囲いの中の淡い面。前の端 x から外へ出さない。"""
    cyl(f"hlh{tag}", x - 0.066, y, z, r, 0.14, "x", m["dark"], verts=20, parent=P)   # 前の面を運転台の前の面（x）より 4mm 出す（同じ平面で重ねない。#799）
    cyl(f"hl{tag}", x - 0.04, y, z, r * 0.72, 0.1, "x", m["lamp"], verts=20, parent=P)


DETAILS = ("doorline", "handle", "grille", "visor", "bumper", "tank", "box")   # truck_1930 の detail に渡せる名前


def detail_materials(prefix, rgb, sat=0.0):
    """truck_1930 の描き込み（detail）の材質。会社の色の車は、player_paint に doorline と visor の段（1〜2 段下）を足す。
    線は 1px しか無いので、地の色との差は小さくする（縮めた画面で点に散る。docs/blender-art.md の #1012）。"""
    return {
        "doorline": paint(prefix + "_doorline", rgb, gain=1.0, sat=sat),
        "visor": paint(prefix + "_visor", rgb, gain=1.0, sat=sat),
        "bright": mat(prefix + "_bright", (0.44, 0.45, 0.45), rough=0.4, metal=0.4),       # 格子の縁・バンパー・取っ手
        "tank": mat(prefix + "_tank", lin((152, 154, 152)), rough=0.5, metal=0.3),         # 燃料のタンク
        "toolbox": mat(prefix + "_toolbox", lin((104, 105, 102)), rough=0.7),                 # 道具の箱
    }


def cab_1930(P, m, body, x_back, hw, z_floor, z_top, wheel_x, door_side=1, roof=None, detail=()):
    """1930 年代の前の平らな運転台（キャブオーバー。前の端 x = 0〜x_back）。
    - 外接枠を今の絵の箱（前の端から決まりの高さ）に収めるため、ボンネットは付けず、屋根を前の端まで伸ばす。
      代わりに、低い前の泥よけ（黒）・前照灯を泥よけの上に載せた形・縦の格子・2 枚の前の窓で 1930 年代に見せる。
    - 扉は door_side（+1 = 右。進む向きの右）の側面: 扉の板を少し浮かせ、下に踏み段。反対の側面は窓だけ。
    - 屋根は縁を丸めた板。後ろの壁に小さな窓。
    - detail（DETAILS の名前）で描き込みを足す: doorline = 戸の輪郭（両側）、handle = 戸の取っ手（両側。2×1px に太らせる）、
      grille = 明るい縁と横の桟の格子、visor = 前の窓の上のひさし。材質は detail_materials。"""
    roof = roof or body
    z_body = z_floor + 0.38   # 車体の箱の下（その下は前の泥よけと格子の台）
    box("cab", x_back, 0.0, -hw, hw, z_body, z_top - 0.12, body, bevel=0.12, seg=3, parent=P)
    box("cabroof", x_back + 0.05, -0.05, -hw + 0.05, hw - 0.05, z_top - 0.16, z_top, roof, bevel=0.1, seg=3, parent=P)
    # 下の段: 泥よけの間の車体（エンジンの覆い）。前の面は格子の台で、前のバンパーまで下ろす（バンパーを浮かせない）
    box("cablow", x_back + 0.02, -0.01, -hw + 0.34, hw - 0.34, z_floor, z_body + 0.04, body, bevel=0.05, parent=P)
    box("apron", -0.32, -0.015, -hw + 0.36, hw - 0.36, 0.3, z_floor + 0.02, m["dark"], parent=P)
    # 前の泥よけ（黒）: 前輪の上を覆う丸い板。外面は車体の幅の内
    for s in (-1, 1):
        y0, y1 = side_y(s, hw - 0.36, 0.0, 0.34)
        box(f"fender{s}", wheel_x - 0.62, -0.02, y0, y1, z_floor + 0.14, z_body + 0.02, m["dark"], bevel=0.12, seg=3, parent=P)
        head_lamp(P, m, f"{s}", 0.0, s * (hw - 0.2), z_body + 0.16, r=0.15)
    # 前の窓（2 枚。間の柱）
    zw0, zw1 = z_top - 0.98, z_top - 0.24
    box("wsf", -0.03, 0.02, -hw + 0.14, hw - 0.14, zw0 - 0.05, zw1 + 0.05, m["dark"], bevel=0.02, parent=P)
    for s in (-1, 1):
        y0, y1 = side_y(s, 0.05, 0.0, hw - 0.25)
        box(f"wsg{s}", -0.02, 0.03, y0, y1, zw0, zw1, m["glass"], parent=P)
    # 縦の格子（暗い枠の中の灰の網）
    g_top = min(z_body + 0.62, zw0 - 0.1)   # 低い運転台（郵便のトラック）では前の窓の下で止める
    if "grille" in detail:   # 明るい縁（1px）の中の暗い面に、横の桟 2 本。縁の外形は下の格子と同じ
        z0, z1 = z_floor + 0.17, g_top - 0.1
        box("grillf", -0.03, 0.018, -0.48, 0.48, z_floor + 0.06, g_top, m["bright"], bevel=0.03, parent=P)
        box("grill", -0.02, 0.027, -0.34, 0.34, z0, z1, m["dark"], parent=P)
        for k in (1, 2):
            zc = z0 + (z1 - z0) * k / 3
            box(f"grillb{k}", -0.01, 0.036, -0.325, 0.325, zc - 0.05, zc + 0.05, m["mesh"], parent=P)
    else:
        box("grillf", -0.03, 0.025, -0.48, 0.48, z_floor + 0.06, g_top, m["dark"], bevel=0.03, parent=P)
        box("grill", -0.02, 0.035, -0.4, 0.4, z_floor + 0.12, g_top - 0.07, m["mesh"], parent=P)
    if "visor" in detail:
        box("visor", -0.14, 0.03, -hw + 0.12, hw - 0.12, zw1 + 0.01, zw1 + 0.13, m["visor"], bevel=0.04, parent=P)
    # 側面の窓（両側）と、扉の側の扉の板・踏み段
    for s in (-1, 1):
        yf0, yf1 = side_y(s, hw, -0.03, 0.006)   # 窓の枠は車体の面より 6mm 出す（同じ平面で重ねない。#799）
        jamb = 0.03 if "doorline" in detail else 0.0   # 戸の輪郭の縦の線の分、枠を狭める
        box(f"swf{s}", x_back + 0.22 + jamb, -0.2 - jamb, yf0, yf1, zw0 - 0.04, zw1 + 0.02, m["dark"], bevel=0.02, parent=P)
        yg0, yg1 = side_y(s, hw, -0.03, 0.015)
        box(f"swg{s}", x_back + 0.27, -0.25, yg0, yg1, zw0, zw1 - 0.02, m["glass"], parent=P)
    y0, y1 = side_y(door_side, hw, -0.03, 0.006 if "doorline" in detail else 0.012)
    box("door", x_back + 0.16, -0.16, y0, y1, z_body + 0.02, zw0 - 0.07, m.get("door", body), bevel=0.03, parent=P)   # 会社の色の車では戸の材質（m["door"]）を渡す（車体より 2 段下。#821）
    if "doorline" in detail:   # 戸の輪郭（1px）。戸の板のある側は、板の上（窓の両脇）を板と同じ色でつなぐ
        for s in (-1, 1):
            # 出は窓の枠・戸の板と同じ 6mm（1cm 以上出すと、正面・真後ろで輪郭の外に 1px の灰の切れ端が出る）。重ねずに並べる
            y0, y1 = side_y(s, hw, -0.03, 0.006)
            low = zw0 - 0.07 if s == door_side else z_body + 0.02
            k = m.get("door", body) if s == door_side else m["doorline"]
            for tag, xl in (("r", x_back + 0.15), ("f", -0.23)):
                box(f"dline{tag}{s}", xl, xl + 0.1, y0, y1, low, zw1, k, parent=P)
            # 戸の下の線。戸の板のある側は、板と窓の枠のすき間（3cm。車体の色が点線で出る）を埋める
            box(f"dlineb{s}", x_back + 0.25, -0.23, y0, y1, low, low + (0.03 if s == door_side else 0.1), k, parent=P)
    if "handle" in detail:
        for s in (-1, 1):
            y0, y1 = side_y(s, hw, 0.0, 0.02 if s == door_side else 0.012)
            box(f"handle{s}", x_back + 0.3, x_back + 0.5, y0, y1, zw0 - 0.27, zw0 - 0.16, m["bright"], parent=P)
    else:
        y0, y1 = side_y(door_side, hw, 0.0, 0.03)
        box("handle", x_back + 0.24, x_back + 0.42, y0, y1, zw0 - 0.2, zw0 - 0.14, m["hub"], parent=P)
    y0, y1 = side_y(door_side, hw - 0.34, -0.05, 0.29)   # 外の面はタイヤの外面（hw - 0.04）より 1cm 内（同じ平面で重ねない。#799）
    box("step", x_back + 0.1, x_back + 0.55, y0, y1, z_floor - 0.02, z_floor + 0.04, m["dark"], parent=P)
    # 後ろの壁の小さな窓
    box("rwin", x_back - 0.02, x_back + 0.03, -0.55, 0.55, zw0 + 0.1, zw1 - 0.05, m["glass"], parent=P)


def open_bed(P, m, steel, inside, x0, x1, hw, z0, z1, ribs=4, wall=0.07, rib_mat=None, rim_mat=None, rib_half=0.06):
    """上の開いた鉄の荷台（石炭）。x0 > x1（前・後ろ）。4 枚の壁・床・外の縦の補強・上の縁。
    壁の外面は hw - 0.02、補強と縁の外面が hw（同じ面を重ねない）。内側の床は暗い（今の絵の空の荷台の内側）。
    出っ張り 2cm の陰だけでは真横から補強と縁が読めないので、rib_mat・rim_mat で壁と違う材質にできる。rib_half は補強の幅の半分。"""
    rib_mat, rim_mat = rib_mat or steel, rim_mat or steel
    e = hw - 0.02
    box("bedfloor", x1 + 0.01, x0 - 0.01, -e + 0.015, e - 0.015, z0, z0 + 0.16, steel, parent=P)   # 壁の外面より 1.5cm 内（同じ平面で重ねない。壁の厚みの内に隠れる。ホイールの外面 hw - 0.03 とも重ねない。#799）
    box("bedin", x1 + wall, x0 - wall, -e + wall, e - wall, z0 + 0.16, z0 + 0.3, inside, parent=P)
    for s in (-1, 1):
        y0, y1 = side_y(s, e, -wall, 0.0)
        box(f"bedside{s}", x1, x0, y0, y1, z0, z1 - 0.07, steel, parent=P)
        y0, y1 = side_y(s, e, -wall - 0.02, 0.02)
        box(f"bedrim{s}", x1 - 0.005, x0 + 0.005, y0, y1, z1 - 0.1, z1, rim_mat, bevel=0.025, parent=P)   # 縁は壁の端より 5mm 長い（端の面を重ねない。#799）
        span = (x0 - x1)
        for k in range(ribs):
            xr = x1 + span * (k + 0.5) / ribs
            y0, y1 = side_y(s, e, 0.0, 0.02)
            box(f"rib{s}{k}", xr - rib_half, xr + rib_half, y0, y1, z0 + 0.2, z1 - 0.12, rib_mat, parent=P)
    box("bedfront", x0 - wall, x0, -e + wall, e - wall, z0, z1 - 0.07, steel, parent=P)
    box("bedfrim", x0 - wall - 0.02, x0 + 0.01, -e + wall, e - wall, z1 - 0.1, z1, rim_mat, bevel=0.025, parent=P)
    box("tailgate", x1, x1 + wall, -e + wall, e - wall, z0, z1 - 0.07, steel, parent=P)
    box("tailrim", x1 - 0.01, x1 + wall + 0.02, -e + wall, e - wall, z1 - 0.1, z1, rim_mat, bevel=0.025, parent=P)
    # 後ろの扉の 2 本の補強（後ろから見て扉と読ませる）
    for yy in (-0.55, 0.55):
        box(f"tgrib{yy}", x1 - 0.02, x1 + 0.0, yy - rib_half, yy + rib_half, z0 + 0.2, z1 - 0.12, rib_mat, parent=P)


def flat_deck(P, m, wood, edge, x0, x1, hw, z0, z1, rail=0.14):
    """平らな板の荷台（長物・混載）。x0 > x1。板の床・縁の枠（外面 hw）・床の上に低い縁（rail の高さ。外接枠に響かない）。"""
    e = hw
    box("deckframe", x1, x0, -e, e, z0, z0 + 0.12, edge, parent=P)
    box("deck", x1 + 0.03, x0 - 0.03, -e + 0.03, e - 0.03, z0 + 0.12, z1, wood, parent=P)
    for s in (-1, 1):
        y0, y1 = side_y(s, e, -0.08, 0.0)
        box(f"deckrail{s}", x1, x0, y0, y1, z0 + 0.1, z1 + rail, edge, bevel=0.02, parent=P)
    box("deckrailb", x1, x1 + 0.08, -e + 0.08, e - 0.08, z0 + 0.1, z1 + rail, edge, bevel=0.02, parent=P)


def under_gear(P, m, detail, x0, y, z0, z1):
    """荷台の下の燃料のタンク（長さ 1.1m。約 14×4px）と道具の箱（0.55m。約 7×4px）を両側に付ける。x0 = タンクの前の端、
    y = 暗い下回りの外面（中心線からの距離）。外へ 1.2cm 出す（同じ平面で重ねない。車体の半幅 hw を超えると、真後ろで輪郭の外に
    1px の切れ端が出るので、呼ぶ側は under_inset を 0.012 以上にする）。上下は下回りを 1px ほど残し、暗い縁で読ませる。"""
    for s in (-1, 1):
        y0, y1 = side_y(s, y, -0.2, 0.012)
        if "tank" in detail:
            box(f"tank{s}", x0 - 1.1, x0, y0, y1, z0, z1, m["tank"], bevel=0.09, seg=3, parent=P)
        if "box" in detail:
            box(f"toolbox{s}", x0 - 1.85, x0 - 1.3, y0, y1, z0, z1, m["toolbox"], bevel=0.02, parent=P)


def truck_1930(P, m, body, length, hw, cab_x, frame_hw, axles, z_floor=0.6, z_cab=2.7, sill_hw=None, rear_arch=False, under_inset=0.06, under_top=0.02,
               detail=()):
    """1930 年代のトラックの荷台より下と運転台: 運転台（cab_1930）・車台と暗い下回り・前のバンパー・後ろの端の横梁・車輪（後ろは複輪）。
    下回りは車体の幅いっぱい（車輪のアーチは空ける。今の絵の暗い帯）。前後の端に地面近くまで下ろした暗い物を置き、
    外接枠の下の端（決まりの枠の地面の角）を今の絵とそろえる。sill_hw は後ろの端の横梁の半幅（省くと frame_hw）。
    rear_arch は後ろの車輪を車体（箱）に覆われた車輪（arch_wheel）にする（郵便の箱車。箱の半幅は運転台と同じ hw にする）。
    under_inset は下回りの側面を車体の幅 hw から内へ下げる量。荷台の外面と面をそろえると、荷台の張り出しの陰が
    荷台の下端に沿う黒い筋にならない（荷台の外面の位置を渡す）。ただし 0 にすると、荷台の枠の外面と同じ平面で重なる（CPU と GPU で縁の線が出る・消える。#799）ので、
    荷台の枠がある物は 0.015 を渡す。
    under_top は下回りの上の端を床（z_floor）より上げる量。荷台の壁が下回りより内にある（石炭の鉄の荷台）ときは、
    下回りを荷台の下端に重ねて、境目の陰の黒い筋を隠す。
    detail は足す描き込みの名前（DETAILS。既定は無し）。材質は detail_materials を m に足して渡す。"""
    cab_1930(P, m, body, cab_x, hw, z_floor, z_cab, axles[0], detail=detail)
    ladder_frame(P, m, cab_x + 0.3, -length + 0.05, frame_hw - 0.25, 0.42, z_floor + 0.02, axles,
                 under_hw=hw - under_inset, under_z=(0.2, z_floor + under_top))
    bumper(P, m, "fbump", -0.08, 0.02, frame_hw, 0.1, 0.34, "bright" if "bumper" in detail else "dark")
    under_gear(P, m, detail, cab_x - 0.35, hw - under_inset, 0.25, z_floor + 0.03)
    sh = sill_hw if sill_hw is not None else frame_hw
    box("rsill", -length + 0.01, -length + 0.16, -sh, sh, 0.1, z_floor + 0.02, m["frame"], bevel=0.03, parent=P)
    for k, x in enumerate(axles):
        for s in (-1, 1):
            if rear_arch and k == len(axles) - 1:
                arch_wheel(P, m, f"{k}{s}", x, s, hw, r=0.45, arch=0.6, z_arch=(0.3, z_floor + 0.62))
            else:
                wheel(P, m, f"{k}{s}", x, s, hw, dual=(k == len(axles) - 1))


def headboard(P, m, mat_, x, hw, z0, z1, thick=0.08):
    """運転台の後ろの荷台の前の板（荷崩れから運転台を守る）。縦の補強 3 本。"""
    box("headboard", x - thick, x, -hw + 0.04, hw - 0.04, z0, z1, mat_, bevel=0.02, parent=P)
    for yy in (-hw + 0.12, 0.0, hw - 0.12):
        box(f"hbpost{yy:.2f}", x - thick - 0.04, x - thick + 0.005, yy - 0.06, yy + 0.06, z0, z1 + 0.04, m["frame"], parent=P)


def log_pile(P, m, bark, cut, x0, x1, z0, layers, d=0.38, seed=7):
    """丸太を俵積みにした山（下の段から logs 本ずつ。上の段は下の段の谷に載る）。x0 > x1（前・後ろ）。
    丸太の後ろの端に淡い切り口の円板。端は固定の種で少しずらす（切り揃えていない丸太）。"""
    import random
    rnd = random.Random(seed)
    r = d / 2
    for li, n in enumerate(layers):
        zc = z0 + r + li * d * 0.866
        for k in range(n):
            y = (k - (n - 1) / 2) * d
            a = rnd.uniform(0.0, 0.12)
            b = rnd.uniform(0.0, 0.12)
            rr = r * rnd.uniform(0.9, 1.0)
            cyl(f"log{li}{k}", (x0 - a + x1 + b) / 2, y, zc, rr, (x0 - a) - (x1 + b), "x", bark, verts=14, parent=P)
            cyl(f"logend{li}{k}", x1 + b - 0.01, y, zc, rr * 0.92, 0.03, "x", cut, verts=14, parent=P)
            cyl(f"logendf{li}{k}", x0 - a + 0.01, y, zc, rr * 0.92, 0.03, "x", cut, verts=14, parent=P)


def stakes(P, m, xs, hw, z0, z1):
    """荷台の両側の杭（丸太を止める）。"""
    for x in xs:
        for s in (-1, 1):
            y0, y1 = side_y(s, hw - 0.015, -0.05, 0.0)   # 荷台の縁（外面 hw）より 1.5cm 内（同じ平面で重ねない。#799）
            box(f"stake{s}{x:.2f}", x - 0.05, x + 0.05, y0, y1, z0, z1, m["frame"], parent=P)


def arch_wheel(P, m, tag, x, s, hw, r=0.45, arch=0.62, z_arch=(0.35, None)):
    """車体に覆われた車輪（バン・バス。bus.py の車輪と同じ作り）: 側面に暗いアーチの板、タイヤ、外へ出したホイール。
    ホイールは hw の外 0.085m まで出る。幅を今の絵と 1px も違えない車両（郵便）は、車体を細くして hw を内へ寄せて渡す。"""
    za1 = z_arch[1] if z_arch[1] is not None else 2 * r + 0.25
    y0, y1 = side_y(s, hw, -0.04, 0.03)
    box(f"arch{tag}", x - arch, x + arch, y0, y1, z_arch[0], za1, m["dark"], bevel=0.1, parent=P)
    cyl(f"tire{tag}", x, s * (hw - 0.13), r, r, 0.3, "y", m["rubber"], parent=P)
    cyl(f"hub{tag}", x, s * (hw + 0.03), r, r * 0.6, 0.06, "y", m["hub"], verts=16, parent=P)
    cyl(f"cap{tag}", x, s * (hw + 0.055), r, r * 0.22, 0.03, "y", m["dark"], verts=12, parent=P)


def skirt(P, m, x0, x1, hw, z0, z1, axles, arch=0.62):
    """車体の下の暗いスカート（今の絵の地面まである暗い帯）。車輪のアーチは空ける。x0 > x1。"""
    edges = [x1 + 0.005] + [e for a in sorted((ax - arch, ax + arch) for ax in axles) for e in a] + [x0 - 0.005]
    for k in range(0, len(edges), 2):
        if edges[k + 1] - edges[k] > 0.05:
            box(f"skirt{k}", edges[k], edges[k + 1], -hw + 0.01, hw - 0.01, z0, z1, m["dark"], parent=P)


def mound(name, x0, x1, hw, z_base, z_low, z_high, humps, m, P, nx=36, ny=14, lumps=0.0, seed=763):
    """荷台に盛った山（石炭）を高さの格子で作る（凸包と違い、山と谷・粒のむらが残る）。x0 > x1（前・後ろ）。
    高さ = z_low + (z_high - z_low) × 幅の向きの尾根 × 長さの向きの山（humps の位置 u（-1 = 後ろ〜1 = 前）・幅 w・高さ a の和）
    + むら（±lumps。固定の種）。周りの縁は z_base まで下ろす（荷台の壁の内に隠れる）。面は平ら（粒の陰を出す）。"""
    import random
    from common import G
    from vehicle_parts import mesh
    rnd = random.Random(seed)
    verts, faces = [], []
    for i in range(nx + 1):
        u = 2 * i / nx - 1
        x = x1 + (x0 - x1) * i / nx
        along = 0.0
        for c, w, a in humps:
            along = max(along, a * math.exp(-abs((u - c) / w) ** 3))   # 上の平らな山（後ろの端の高さを外接枠にそろえやすい）
        for j in range(ny + 1):
            v = 2 * j / ny - 1
            y = hw * v
            edge = i in (0, nx) or j in (0, ny)
            if edge:
                z = z_base
            else:
                z = z_low + (z_high - z_low) * (1 - abs(v) ** 1.6) * along + rnd.uniform(-lumps, lumps)
            verts.append(G(x, y, z))
    for i in range(nx):
        for j in range(ny):
            a = i * (ny + 1) + j
            faces.append((a, a + 1, a + ny + 2, a + ny + 1))
    return mesh(name, verts, faces, m, P)
