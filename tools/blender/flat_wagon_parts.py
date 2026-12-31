"""平らな荷台の荷馬車 3 種（長物・雑貨・鋼材。horse_log_wagon・horse_goods_wagon・horse_steel_wagon）が共有する部品（#1456）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る）。座標はモデルの座標（親のローカル。m。拡大の前）: x = 前、y = 右、z = 上。
馬 2 頭・御者・車輪・腰掛け・ランタンの高さは荷馬車（objects/vehicle/road/horse_wagon）と同じ値。違うのは荷台だけで、`build_wagon(kind, row, d)` の kind で選ぶ:
- "log": 車輪の上に渡した厚い板の荷台と、左右 4 本ずつの高い支柱。積んだ絵は丸太の俵積み（Holz）と、帯で締めた製材の束（Bretter）。
- "goods": 車輪の上の荷台に、低い柵（柱と横木 1 本。すき間から床と向こうが見える。石炭の荷馬車の深い箱と見分ける）。積んだ絵は木箱・包み・たる（Moebel）。
- "steel": 車輪の間に落とした低い床（鉄の縁に暗い板）と、木の枕 3 本。積んだ絵はコイル 2 本（Stahl）。
会社の色1 は、log と goods が荷台の縁の厚い板、steel が床の横の梁（左右と後ろ）。
形を変えると、3 種の絵が全部変わる（直したら `tools/redraw_check.py --blender`）。
"""
import math
import random

import food_boxes
import steel_loads
import vehicles as V
from body_parts import stack
from carriage_parts import lantern, materials, person, spoke_wheel, team
from common import FACE_STEPS, PLAYER_UNDER, box, cyl, mat, player_paint
from road_vehicle_parts import lin, place
from vehicle_parts import hull, side_y
from wagon_parts import load_materials

SCALE = (9 * V.M_PER_UNIT / 12.0, 1.22, 1.30)     # 荷馬車と同じ
L = 5 * V.M_PER_UNIT / SCALE[0]                   # 6.67m
WHEELS = ((-3.62, 0.50), (-5.72, 0.68))
SEAT = 1.74
XF, XR = -3.60, -L + 0.05                         # 荷台の前（御者の後ろ）と後ろ
HW = 0.97
HIGH = 1.38                                       # 車輪の上に渡す荷台の下の面（後ろの車輪の上端は 1.36）


def wagon_materials():
    m = materials("flat")
    m["frame"] = m["dark"]                        # body_parts.stack が使う
    m.update({k: v for k, v in load_materials("flat").items() if k not in m})
    m["pc"] = mat("flat_pc", PLAYER_UNDER, rough=0.45, spec=0.5)
    m["rim"] = mat("flat_rim", (0.42, 0.25, 0.115), rough=0.6, noise=(6.0, 0.12))
    m["deck"] = mat("flat_deck", (0.36, 0.245, 0.145), rough=0.8, noise=(7.0, 0.16))
    m["gap"] = mat("flat_gap", (0.185, 0.118, 0.066), rough=0.85)
    m["stake"] = mat("flat_stake", (0.66, 0.50, 0.29), rough=0.6, noise=(6.0, 0.08))
    m["steel"] = mat("flat_steel", (0.46, 0.475, 0.49), rough=0.5, metal=0.2)
    m.update(steel_loads.materials("flat_load"))
    m["pseam"] = mat("flat_pseam", (0.44, 0.31, 0.135), rough=0.8)
    m["fence"] = mat("flat_fence", (0.225, 0.125, 0.058), rough=0.65, noise=(6.0, 0.10))   # 雑貨の柵（明るい床の上で、すき間が読める暗い木）
    m["gear"] = mat("flat_gear", (0.105, 0.066, 0.036), rough=0.85)   # 荷台の下の台（黒だと、後ろ向きで黒い塊に見える）
    m["floor"] = mat("flat_floor", (0.180, 0.115, 0.065), rough=0.85)   # 鋼材の床の板。枕と明るさを近づける（離すと、真横で縞に見える）
    m["chock"] = mat("flat_chock_dk", (0.225, 0.142, 0.078), rough=0.85)
    m["edge_r"] = mat("flat_edge_r", (0.120, 0.128, 0.140), rough=0.7)   # 鋼材の床の後ろの縁（明るいと、真横で白い縦の棒に見える）
    return m


FAR = {"w": 1, "sw": 1, "n": -1, "ne": -1}         # 横と斜め後ろの向きで、奥になる側


def lanterns(P, m, kind, d):
    """腰掛けの両端のランタン。高さは荷馬車と同じ（柱で上げると、真横で奥の灯が御者の頭の上に浮き、灯りが縦に 2 つ並ぶ）。
    高い荷を積む log・goods は、真後ろから荷の横に見えるように外へ出す。奥の灯は横で御者に、斜め後ろで荷に隠れるので、その向きは空の車でも置かない（空と積んだ絵で灯りをそろえる）"""
    tall = kind != "steel"
    y = 1.0 if tall else 0.88
    for s in (-1, 1):
        if tall and s == FAR.get(d):
            continue
        lantern(P, m, f"{s}", -3.30, s * y, SEAT + 0.12, size=0.12)
        if tall:                          # 腰掛けの端から灯を支える腕
            box(f"larm{s}", -3.34, -3.26, *side_y(s, y, -0.24, 0.0), SEAT + 0.02, SEAT + 0.08, m["iron"], parent=P)


def running_gear(P, m):
    """馬・御者・腰掛け・前の足の板・車輪（どの荷台でも同じ）"""
    hands = (-2.86, 0.0, 2.18)
    team(P, m, "walk", hands, -3.5, coats=("chestnut", "bay"))
    person(P, m, "carter", -3.34, 0.0, SEAT, (0.520, 0.480, 0.400), hat="cap", hands=hands)
    box("seat", -3.56, -3.12, -0.80, 0.80, SEAT, SEAT + 0.08, m["rim"], bevel=0.02, parent=P)
    box("boot", -3.54, -3.18, -0.64, 0.64, 0.92, SEAT + 0.01, m["wood"], bevel=0.02, parent=P)
    box("foot", -3.22, -2.80, -0.66, 0.66, 1.14, 1.24, m["wood"], parent=P)
    box("toe", -2.84, -2.785, -0.645, 0.645, 1.18, 1.48, m["rim"], bevel=0.02, parent=P)
    for k, (x, rad) in enumerate(WHEELS):
        box(f"axle{k}", x - 0.07, x + 0.07, -0.86, 0.86, rad - 0.07, rad + 0.07, m["iron"], parent=P)
        for s in (-1, 1):
            spoke_wheel(P, m, f"{k}{s}", x, s, 1.0, rad, spokes=8 if k == 0 else 10)


def tail_light(P, m, z):
    """後ろの赤い灯（荷馬車と同じ大きさ・左寄り）"""
    box("tl", XR - 0.045, XR, -0.76, -0.46, z, z + 0.318, m["tail"], parent=P)


def high_frame(P, m):
    """車輪の上に渡す荷台の下: 車軸の上の台（枕の木）・下回り・尾灯を下げる板・車輪の裏の輻"""
    box("under", XR + 0.55, -3.02, -0.40, 0.40, 0.56, 1.10, m["gear"], parent=P)
    box("tailbeam", XR + 0.02, XR + 0.16, -0.84, 0.84, HIGH - 0.13, HIGH + 0.01, m["wood"], parent=P)
    box("tailplate", XR + 0.001, XR + 0.07, -0.82, -0.40, 0.97, HIGH - 0.01, m["wood"], parent=P)
    box("sub", XR + 0.45, XF - 0.02, -0.70, 0.70, 1.10, HIGH + 0.02, m["gear"], parent=P)
    for k, (x, rad) in enumerate(WHEELS):
        box(f"bolster{k}", x - 0.13, x + 0.13, -0.80, 0.80, rad + 0.05, HIGH + 0.01, m["wood"], parent=P)
        for s in (-1, 1):                 # 荷台が高く、後ろから奥の車輪の裏が見える。表と同じ輪と輻を裏にも付ける（無いと黒い円に見える）
            spoke_wheel(P, m, f"back{k}{s}", x, -s, -0.84, rad, spokes=8 if k == 0 else 10)


def planked(P, m, z0, z1, hw, n):
    """板張りの床。継ぎ目は前後に n - 1 本。縁の会社の色の板の上までかぶせる（板の上の面が見えると、斜めの向きで点線になる）"""
    box("deck", XR + 0.004, XF - 0.05, -hw, hw, z0, z1, m["deck"], parent=P)
    for k in range(1, n):
        x = XR + (XF - XR) * k / n
        box(f"gap{k}", x - 0.045, x + 0.045, -hw + 0.01, hw - 0.01, z1 - 0.03, z1 + 0.006, m["gap"], parent=P)


BARK = {"L": (150, 108, 70), "M": (112, 78, 49), "D": (78, 52, 33)}
LOG_TONES = ("MDLM", "LMD", "DL")      # 段ごと・左から。隣り合う丸太と明るさが並ばない順


def logs(P, m, x0, x1, z0, d=0.40, seed=7):
    """丸太の俵積み（4・3・2 本）。位置・太さ・端のずれは road_vehicle_parts.log_pile と同じで、樹皮の明るさを 1 本ずつ変え、触れ合う 2 本の谷に暗い影の棒を入れる
    （樹皮が 1 色だと、等倍で山が 1 つの茶色の塊に見える）。x0 > x1"""
    rnd, r, at = random.Random(seed), d / 2, {}
    bark = {k: mat("flat_bark" + k, lin(c, 1.2 if k == "D" else 1.25), rough=0.9, noise=(12.0, 0.2), bump=(45, 0.4)) for k, c in BARK.items()}
    valley = mat("flat_valley", (0.016, 0.010, 0.007), rough=0.95)
    for li, tones in enumerate(LOG_TONES):
        z = z0 + r + li * d * 0.866
        for k, tone in enumerate(tones):
            y = (k - (len(tones) - 1) / 2) * d
            a, b = rnd.uniform(0.0, 0.12), rnd.uniform(0.0, 0.12)
            rr = r * rnd.uniform(0.9, 1.0)
            at[li, k] = (y, z)
            cyl(f"log{li}{k}", (x0 - a + x1 + b) / 2, y, z, rr, (x0 - a) - (x1 + b), "x", bark[tone], verts=20, parent=P)
            for tag, x in (("", x1 + b - 0.01), ("f", x0 - a + 0.01)):      # 木口（樹皮の輪を残す）
                cyl(f"logend{tag}{li}{k}", x, y, z, rr * 0.82, 0.03, "x", m["cut"], verts=20, parent=P)
    for (li, k), (y, z) in at.items():
        for o in ((li, k + 1), (li + 1, k - 1), (li + 1, k)):
            if o in at:
                cyl(f"valley{li}{k}{o}", (x0 + x1) / 2, (y + at[o][0]) / 2, (z + at[o][1]) / 2, 0.115, x0 - x1 - 0.26, "x", valley, verts=12, parent=P)


def lumber(P, m, x0, x1, hw, z0, z1):
    """製材の束 2 段。段の間は約 1px の暗いすき間、段の下半分は 1 段暗い板（段が等倍で分かる）。締め金は 2 段を一回りする。x0 > x1"""
    lit = mat("flat_plank_l", lin((226, 192, 126), 1.08), rough=0.75, noise=(6.0, 0.06))
    mid = mat("flat_plank_m", lin((190, 150, 90), 1.08), rough=0.75, noise=(6.0, 0.06))
    core = mat("flat_plank_gap", (0.050, 0.032, 0.018), rough=0.9)
    g = 0.13
    h = (z1 - z0 - 0.08 - g) / 2
    xs = (x0 - 0.50, x1 + 0.50)
    box("lumcore", x1 + 0.08, x0 - 0.08, -hw + 0.05, hw - 0.05, z0, z1 - 0.05, core, parent=P)     # すき間の奥の影
    for t in range(2):
        za = z0 + 0.08 + t * (h + g)
        box(f"lumb{t}", x1 + 0.045, x0 - 0.045, -hw + 0.005, hw - 0.005, za, za + h * 0.55, mid, parent=P)
        box(f"lum{t}", x1 + 0.04, x0 - 0.04, -hw, hw, za + h * 0.5, za + h, lit, parent=P)
        for x in xs:
            box(f"lumdun{t}{x:.2f}", x - 0.09, x + 0.09, -hw - 0.02, hw + 0.02, za - 0.08, za, m["dunnage"], parent=P)
    for x in xs:
        box(f"lumstrap{x:.2f}", x - 0.055, x + 0.055, -hw - 0.012, hw + 0.012, z0 + 0.09, z1 + 0.012, m["strap"], parent=P)


def log_bed(P, m, row):
    top = HIGH + 0.24
    high_frame(P, m)
    planked(P, m, HIGH + 0.01, top, HW - 0.012, 6)
    for s in (-1, 1):
        box(f"sill{s}", XR, XF, *side_y(s, HW, -0.09, 0.0), HIGH - 0.09, top - 0.04, m["pc"], parent=P)
    box("sillr", XR - 0.012, XR + 0.08, -HW + 0.05, HW - 0.05, HIGH - 0.095, top - 0.045, m["pc"], parent=P)
    for z in (top + 0.12, top + 0.40):    # 前の守りの枠（低い 2 段の横木）
        box(f"headbar{z:.2f}", XF - 0.10, XF - 0.01, -HW + 0.06, HW - 0.06, z, z + 0.14, m["rim"], parent=P)
    for k in range(4):                    # 支柱: 床の縁の内側から立つ木の柱（外の面をランタンより内に置く。真後ろで灯を隠さない。縁の会社の色の板には重ねない。板が点線に切れる）
        x = XR + 0.16 + (XF - XR - 0.30) * k / 3
        for s in (-1, 1):
            box(f"stake{s}{k}", x - 0.075, x + 0.075, *side_y(s, HW, -0.15, -0.05), top - 0.03, 2.46, m["stake"], bevel=0.015, parent=P)
    tail_light(P, m, 1.0)
    if row == "Bretter":
        x0, x1, hw, zt = XF - 0.18, XR + 0.14, 0.78, top + 0.86
        lumber(P, m, x0, x1, hw, top, zt)
        for y in (-0.39, 0.0, 0.39):      # 上の面の、板の合わせ目（前後の線）
            box(f"pseam{y}", x1 + 0.06, x0 - 0.06, y - 0.045, y + 0.045, zt - 0.03, zt + 0.005, m["pseam"], parent=P)
    elif row == "Holz":
        logs(P, m, XF - 0.16, XR + 0.14, top)
        for x in (XF - 0.75, XR + 0.72):  # 丸太の山を締める鎖（山の上をまたぐ帯）
            pts = ((0.80, top + 0.30), (0.62, top + 0.62), (0.40, top + 1.02), (0.0, top + 1.10))
            for s in (-1, 1):
                for j, ((ya, za), (yb, zb)) in enumerate(zip(pts, pts[1:])):
                    hull(f"chain{x:.1f}{s}{j}", [(x + e, s * y, z + t) for e in (-0.05, 0.05) for y, z in ((ya, za), (yb, zb)) for t in (0.0, 0.05)], m["iron"], P)


def crate(P, m, tag, x0, x1, y0, y1, z0, z1, body, trim, t=0.10):
    """木箱: 胴と、角の柱・上下の縁の桟（少し外へ出す。t = 桟の幅）。x0 > x1"""
    e = 0.02
    box(f"cr{tag}", x1 + e, x0 - e, y0 + e, y1 - e, z0, z1 - 0.02, m[body], parent=P)
    for k, z in enumerate((z0 + 0.005, z1 - t)):
        for j, (ya, yb) in enumerate(((y0, y0 + t), (y1 - t, y1))):
            box(f"crx{tag}{k}{j}", x1, x0, ya, yb, z, z + t, m[trim], parent=P)
        for j, (xa, xb) in enumerate(((x1, x1 + t), (x0 - t, x0))):
            box(f"cry{tag}{k}{j}", xa, xb, y0 + t, y1 - t, z, z + t, m[trim], parent=P)
    for i, (xa, xb) in enumerate(((x1, x1 + t), (x0 - t, x0))):
        for j, (ya, yb) in enumerate(((y0, y0 + t), (y1 - t, y1))):
            box(f"crp{tag}{i}{j}", xa, xb, ya, yb, z0 + t, z1 - t, m[trim], parent=P)


def bale(P, m, tag, x0, x1, y0, y1, z0, z1, body, cord):
    """布で包んだ荷: 角の丸い塊に、十字のひも"""
    box(f"ba{tag}", x1, x0, y0, y1, z0, z1, m[body], bevel=0.12, seg=4, parent=P)
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    box(f"bax{tag}", xm - 0.045, xm + 0.045, y0 - 0.012, y1 + 0.012, z0, z1 + 0.012, m[cord], parent=P)
    box(f"bay{tag}", x1 - 0.012, x0 + 0.012, ym - 0.045, ym + 0.045, z0, z1 + 0.010, m[cord], parent=P)


def barrel(P, m, tag, x, y, z, r, h):
    """立てたたる: 真ん中のふくらんだ胴・鉄の輪 2 本・淡いふた"""
    n = 24
    rings = [(z + h * q, [(x + r * f * math.cos(2 * math.pi * i / n), y + r * f * math.sin(2 * math.pi * i / n)) for i in range(n)])
             for q, f in ((0.0, 0.84), (0.25, 0.95), (0.5, 1.0), (0.75, 0.95), (1.0, 0.84))]
    stack(f"barrel{tag}", rings, lambda *_: "stave", m, P)
    cyl(f"lid{tag}", x, y, z + h, r * 0.70, 0.02, "z", m["lid"], verts=24, parent=P)
    for q in (0.22, 0.78):
        cyl(f"hoop{tag}{q}", x, y, z + h * q, r * 0.965, 0.07, "z", m["iron"], verts=28, parent=P)


def goods_bed(P, m, row):
    top = HIGH + 0.20
    r0, r1 = top + 0.27, top + 0.40       # 柵の横木の下と上（下のすき間は 2px）
    high_frame(P, m)
    planked(P, m, HIGH + 0.01, top, HW - 0.012, 6)
    for s in (-1, 1):
        box(f"sill{s}", XR, XF, *side_y(s, HW, -0.09, 0.0), HIGH - 0.09, top - 0.04, m["pc"], parent=P)
        box(f"rail{s}", XR - 0.02, XF + 0.01, *side_y(s, HW, -0.09, 0.012), r0, r1, m["fence"], parent=P)
        for k in range(4):                # 柵の柱
            x = XR + 0.07 + (XF - XR - 0.14) * k / 3
            box(f"post{s}{k}", x - 0.065, x + 0.065, *side_y(s, HW, -0.075, 0.022), top - 0.03, r1 - 0.01, m["fence"], parent=P)
    box("sillr", XR - 0.012, XR + 0.08, -HW + 0.05, HW - 0.05, HIGH - 0.095, top - 0.045, m["pc"], parent=P)
    for tag, xa, xb in (("r", XR - 0.012, XR + 0.07), ("f", XF - 0.08, XF)):
        box(f"endrail{tag}", xa, xb, -HW + 0.08, HW - 0.08, r0 + 0.005, r1 - 0.005, m["fence"], parent=P)
        box(f"endpost{tag}", xa + 0.01, xb - 0.01, -0.07, 0.07, top - 0.02, r0 + 0.01, m["fence"], parent=P)
    tail_light(P, m, 1.0)
    if row == "empty":
        return
    if row == "canned_food":              # 雑貨の積み荷の範囲と、一番高い箱（松の木箱）の高さ
        food_boxes.stack(P, "flat", -3.74, -6.53, 0.86, top, top + 1.02, SCALE)
        return
    m["stave"] = mat("flat_stave", (0.27, 0.115, 0.045), rough=0.55, noise=(9.0, 0.12))
    m["lid"] = mat("flat_lid", (0.40, 0.225, 0.10), rough=0.7)
    m["pine"] = mat("flat_pine", (0.42, 0.25, 0.10), rough=0.7, noise=(8.0, 0.08))   # 大きい箱は、暗い胴を明るい桟で縁取る（逆だと、桟が御者台・柵の茶に紛れる）
    m["pine_lt"] = mat("flat_pine_lt", (0.80, 0.60, 0.33), rough=0.7)
    m["red"] = mat("flat_red", (0.50, 0.145, 0.085), rough=0.7, noise=(6.0, 0.08))
    m["red_dk"] = mat("flat_red_dk", (0.13, 0.034, 0.022), rough=0.7)
    m["bale"] = mat("flat_bale", (0.12, 0.30, 0.17), rough=0.7, noise=(10.0, 0.06))
    m["sack"] = mat("flat_sack", (0.80, 0.73, 0.55), rough=0.7, noise=(9.0, 0.06))
    m["cord"] = mat("flat_cord", (0.62, 0.56, 0.38), rough=0.7)
    z = top
    crate(P, m, "a", -3.74, -4.60, -0.86, 0.86, z, z + 1.02, "pine", "pine_lt", t=0.13)       # 前: 大きい松の木箱
    bale(P, m, "g", -4.66, -5.56, -0.86, -0.04, z, z + 0.80, "bale", "cord")          # 中の左: 緑の布の包み
    crate(P, m, "r", -4.68, -5.54, 0.02, 0.86, z, z + 0.72, "red", "red_dk")       # 中の右: 赤茶の木箱
    box("sack", -5.14, -4.74, 0.08, 0.80, z + 0.71, z + 1.02, m["sack"], bevel=0.12, seg=4, parent=P)   # その上の前寄り: 生成りの袋（赤茶のふたを半分見せる）
    for y in (-0.44, 0.44):
        barrel(P, m, f"{y}", -6.12, y, z, 0.41, 0.86)                                  # 後ろ: たる 2 つ


COIL_R, COIL_HW = 0.50, 0.58           # 床の縁（半幅 0.83）と枕の内に収まる大きさ


def steel_bed(P, m, row):
    z0, top, hw = 0.70, 1.02, 0.83        # 車輪（内の面 0.88）の間に落とした床
    box("under", XR + 0.30, -3.02, -0.46, 0.46, 0.42, z0 + 0.04, m["dark"], parent=P)
    box("bed", XR + 0.05, XF + 0.10, -hw + 0.06, hw - 0.06, z0 + 0.01, top, m["floor"], parent=P)
    for s in (-1, 1):
        box(f"beam{s}", XR, XF + 0.12, *side_y(s, hw, -0.08, 0.0), z0, top - 0.02, m["pc"], parent=P)
        box(f"edge{s}", XR + 0.10, XF + 0.13, *side_y(s, hw, -0.11, 0.02), top - 0.03, top + 0.06, m["steel"], parent=P)
    box("beamr", XR - 0.012, XR + 0.08, -hw + 0.04, hw - 0.04, z0 - 0.005, top - 0.02, m["pc"], parent=P)
    box("edger", XR - 0.02, XR + 0.09, -hw - 0.015, hw + 0.015, top - 0.035, top + 0.055, m["edge_r"], parent=P)
    for y in (-0.74, 0.0, 0.74):          # 前の鉄の守りの枠
        box(f"guard{y}", XF - 0.08, XF + 0.01, y - 0.06, y + 0.06, top - 0.01, 1.80, m["steel"], parent=P)
    for z in (1.36, 1.74):
        box(f"guardbar{z}", XF - 0.075, XF, -0.82, 0.82, z, z + 0.11, m["steel"], parent=P)
    tail_light(P, m, 0.682)
    xm, gap = (XF + XR) / 2, COIL_R + 0.05
    for tag, xa, xb in (("f", gap + 0.28, gap + 0.62), ("m", -0.21, 0.21), ("r", -gap - 0.62, -gap - 0.28)):
        box(f"chock{tag}", xm + xa, xm + xb, -0.68, 0.68, top - 0.02, top + 0.13, m["chock"], parent=P)   # コイルを受ける枕。床より少し明るい太い帯 3 本（低い四角。高いくさびは真横でまだらに見える）
    x, rad = WHEELS[1]                    # 後ろの車輪は床より上に出る。奥の車輪の裏にも輪と輻を付ける（無いと、横から荷台に載った黒い塊に見える）
    for s in (-1, 1):
        spoke_wheel(P, m, f"back{s}", x, -s, -0.84, rad, spokes=10)
    if row != "empty":
        for i, x in enumerate((xm + gap, xm - gap)):
            steel_loads.coil(P, m, i, x, top + 0.03, COIL_R, COIL_HW, SCALE[0] / SCALE[2])


BEDS = {"log": log_bed, "goods": goods_bed, "steel": steel_bed}


def build_wagon(kind, row, d):
    P = place(f"horse_{kind}_wagon", d, SCALE)
    m = wagon_materials()
    running_gear(P, m)
    lanterns(P, m, kind, d)
    BEDS[kind](P, m, row)
    player_paint(P, {m["pc"]: 0}, steps=dict(FACE_STEPS, top=5, bottom=3))
    return P
