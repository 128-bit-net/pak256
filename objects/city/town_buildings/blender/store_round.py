"""円い塔の量販店（pak256_store_round）: 低くて横に広い 3 階建て、屋上は駐車場。Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer と winter（屋上に雪。車路は除雪）。
- 幅 22m（x −11〜11）× 奥行き 15.5m（y −9〜6.5）。1 階 4.2m・上の階 3.6m で屋上 11.4m、縁 12.3m。手前の角に半径 3.5m のガラスの塔冠の円すいの屋根の頂点 16.3m。
- 壁は白い大きな板（窓は少ない）、縁に深い青緑の帯。看板は +y の壁の大きな板（青緑の地に白と橙の丸、下に白い帯。字は書かない）と、+x の壁の垂れ幕 3 枚。
- 屋上は白線の駐車場に車 7 台と、車路の出入口の小屋・昇降機の塔屋。
- 足元は ground.py。
- 配置 1〜3 は、裏（-y）と左の横（-x）に back の部品を足して回す（配置 0 には足さない）。-y = 荷捌きの台と巻き上げ戸 3 つ・庇・通用口・ごみ箱・
  事務室の連続窓・太いダクト 2 本・丸い印の看板、-x = 鉄の外階段・通用口・自動販売機・連続窓・垂れ幕。
"""
import bpy

import turns
from common import box, cyl, mat
from parts import bmat, flat_shade_caps, light_inside, snow_cap, snow_mat, wbox
from parts_store_2 import glass_drum, ribbon, roof_car
from parts_town_a import cone
from parts_town_b import storefront, wall_pipe
from store import BackKit

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))   # <季節>_<配置の番号>。使うのは 0〜3（render_buildings.py の FOUR）

X0, X1, Y0, Y1 = -11.0, 11.0, -9.0, 6.5
CX, CY, R = 7.9, 3.4, 3.5               # 角の塔の中心・半径
H, TOP = 11.4, 12.3
ZR = H + 0.08
RAMP = (-10.4, -6.6, -8.5, -3.4)        # 車路の出入口の小屋
LIFT = (6.6, 10.2, -8.4, -5.4)          # 昇降機の塔屋
STALLS_B = [-5.6 + 2.6 * i for i in range(5)]     # 奥の列の白線の x（1 つめから 4 台ぶん）
STALLS_F = [-10.2 + 2.6 * i for i in range(6)]    # 手前の列
CARS_B = ((0, "red"), (1, "cream"), (3, "blue"))
CARS_F = ((0, "silver"), (2, "green"), (3, "red"), (4, "cream"))


def build(variant):
    variant, n = turns.split(variant)
    P = bpy.data.objects.new("store_round", None)
    bpy.context.scene.collection.objects.link(P)
    winter = variant == "winter"

    panel = bmat("b_panel", (0.66, 0.69, 0.70), P, rough=0.5, spec=0.3, noise=(1.2, 0.025), streak=(1.0, 0.07, True), grime=(0.12, 0.3, 1.3))
    joint = bmat("b_joint", (0.42, 0.45, 0.46), P, rough=0.6)
    teal = bmat("b_teal", (0.035, 0.17, 0.18), P, rough=0.45, spec=0.3, noise=(1.5, 0.03))
    white = bmat("b_white", (0.80, 0.80, 0.76), P, rough=0.5)
    cap = bmat("b_cap", (0.60, 0.62, 0.62), P, rough=0.6, noise=(2, 0.04))
    stone = bmat("b_plinth", (0.22, 0.225, 0.23), P, rough=0.85, noise=(6, 0.08))
    roofm = bmat("b_roof", (0.125, 0.135, 0.14), P, rough=0.9, noise=(0.8, 0.07), noise2=(0.35, 0.10, 0.44, 0.56))
    line = bmat("b_line", (0.66, 0.66, 0.62), P, rough=0.8)
    alu = bmat("b_alu", (0.60, 0.62, 0.63), P, rough=0.4, metal=0.3)
    kick = bmat("b_kick", (0.10, 0.10, 0.10), P, rough=0.6)
    blind = bmat("b_blind", (0.50, 0.50, 0.47), P, rough=0.8)
    dark = mat("b_dark", (0.02, 0.02, 0.022), rough=0.7)
    orange = bmat("b_orange", (0.60, 0.20, 0.05), P, rough=0.6)
    must = bmat("b_must", (0.66, 0.42, 0.09), P, rough=0.6)
    paint = {k: bmat("b_car_" + k, c, P, rough=0.35, spec=0.5) for k, c in dict(
        red=(0.30, 0.065, 0.05), cream=(0.62, 0.55, 0.38), blue=(0.09, 0.17, 0.25), silver=(0.42, 0.44, 0.45), green=(0.07, 0.16, 0.09)).items()}
    pal = [(bmat(f"b_glo{i}", lo, P, rough=0.08, spec=0.5), bmat(f"b_ghi{i}", hi, P, rough=0.08, spec=0.5))
           for i, (lo, hi) in enumerate((((0.045, 0.075, 0.095), (0.15, 0.22, 0.27)), ((0.06, 0.095, 0.115), (0.18, 0.255, 0.30)),
                                         ((0.035, 0.06, 0.08), (0.12, 0.185, 0.23))))]
    goods = [bmat(f"b_goods{i}", c, P, rough=0.7) for i, c in enumerate(
        ((0.30, 0.10, 0.06), (0.08, 0.16, 0.26), (0.40, 0.33, 0.12), (0.10, 0.22, 0.11)))]

    # 躯体: 角を欠いた L 字（2 つの箱）。欠けに塔が入る
    for i, (bx0, bx1, by0, by1) in enumerate(((X0, CX, Y0, Y1), (CX - 0.1, X1, Y0, CY))):
        d = 0.04 - 0.01 * i
        box("plinth", bx0 - d, bx1 + d, by0 - d, by1 + d, 0, 0.3 - 0.02 * i, stone, parent=P)
        box("wall", bx0, bx1, by0 + 0.02 * i, by1, 0.25, H - 0.02 * i, panel, parent=P)
        box("roof", bx0 + 0.2 * (1 - i), bx1 - 0.2 * i, by0 + 0.2, by1 - 0.2, H - 0.05, ZR - 0.012 * i, roofm, parent=P)
    # 屋上の縁（青緑の帯）と笠木。塔に当たる所で止める
    ex, ey = CX - 1.6, CY - 1.6
    rims = ((X0, X1, Y0, Y0 + 0.3), (X0, ex, Y1 - 0.3, Y1), (X0, X0 + 0.3, Y0 + 0.3, Y1 - 0.3), (X1 - 0.3, X1, Y0 + 0.3, ey))
    outs = ((-.05, .05, -.05, 0), (-.05, 0, 0, .05), (-.05, 0, 0, 0), (0, .05, 0, 0))
    caps = []
    for (a, b, c, d), (oa, ob, oc, od) in zip(rims, outs):
        box("rim", a + oa, b + ob, c + oc, d + od, H - 0.55, TOP - 0.12, teal, parent=P)
        r = (a + oa * 2.2, b + ob * 2.2, c + oc * 2.2, d + od * 2.2)
        box("coping", *r, TOP - 0.12, TOP, cap, parent=P)
        caps.append(r)

    # 角の塔: 1〜3 階のガラス、青緑の冠
    levels = ((0.75, 3.35), (4.75, 7.15), (8.35, 10.75))
    lit = {(0, k): "warm" for k in range(0, 5)}   # 端の面は細い線になるので点けない
    lit.update({(1, k): "warm_dim" for k in (0, 1, 2, 3, 4)})
    lit.update({(2, k): "warm_dim" for k in (2, 3, 4)})
    cyl("drumbase", CX, CY, 0.2, R + 0.14, 0.4, "z", stone, verts=48, parent=P)
    glass_drum(P, CX, CY, R, levels, alu, white, pal, dark, 41, lit=lit)
    crown = [cyl("crownlow", CX, CY, 11.0, R + 0.12, 0.5, "z", white, verts=64, parent=P),
             cyl("crown", CX, CY, 12.95, R + 0.3, 3.4, "z", teal, verts=64, parent=P),
             cyl("crownband", CX, CY, 13.2, R + 0.34, 0.8, "z", white, verts=64, parent=P),
             cyl("crowncap", CX, CY, 14.75, R + 0.42, 0.26, "z", cap, verts=64, parent=P)]
    flat_shade_caps(crown)
    hat = cone("hat", P, CX, CY, 14.86, 16.3, R + 0.2, 0.25, teal, verts=16)
    for f in hat.data.polygons:
        f.use_smooth = False

    # 1 階の店先（2 面）と、その上に通した庇
    for side, p, a0, a1, bays, doors, seed in (("+y", Y1, -10.5, 4.2, 7, ((1.05, 1.86, 2.4),), 21), ("+x", X1, -8.5, -0.2, 4, (), 22)):
        before = set(P.children)
        storefront(P, side, p, a0, a1, 0.31, 3.1, alu, pal[:2], kick, bays, doors=doors, goods=goods, seed=seed)
        ds = {o for o in set(P.children) - before if o.name.startswith("dglass")}
        lit1 = {pal[0][0]: "warm" if side == turns.seen(n)[0] else "warm_dim", pal[1][0]: "warm_dim", **{m: "floor" for m in goods}}
        light_inside(P, before | ds, side, a0 + 0.25, a1 - 0.25, 0.78, 2.1, lit1)
        light_inside(P, set(P.children) - ds, side, a0 + 0.25, a1 - 0.25, 0.78, 2.45, lit1)
    wbox(P, "+y", Y1, -0.35, 2.45, 0.0, 0.9, 0.0, 0.3, stone, name="step")
    cut = 1.1 if n == 2 else 0.0         # 表の 2 面が見えない配置 2 では、裏の角の陰から庇の端だけが浮いて見えるので縮める
    wbox(P, "+y", Y1, -10.9 + cut, 4.5, -0.02, 1.1, 3.45, 3.85, white, name="canopy")
    wbox(P, "+x", X1, -8.9 + cut, -0.1, -0.02, 0.8, 3.45, 3.85, white, name="canopy")

    # 壁の板の横の目地
    z = 7.75
    wbox(P, "+y", Y1, -1.1, 4.6, -0.02, 0.012, z, z + 0.17, joint, name="joint")
    wbox(P, "+x", X1, Y0 + 0.4, 0.0, -0.02, 0.012, z, z + 0.17, joint, name="joint")

    # +y: 大きな壁の看板（青緑の地・白い縁・白い丸と 2 本の帯）と、右の窓
    wbox(P, "+y", Y1, -10.2, -1.2, -0.02, 0.22, 4.75, 10.35, white, name="signedge")
    wbox(P, "+y", Y1, -9.95, -1.45, 0.2, 0.28, 5.0, 10.1, teal, name="sign")
    disc = [cyl("mark", -5.7, Y1 + 0.29, 8.0, 1.75, 0.08, "y", white, verts=40, parent=P),
            cyl("mark2", -5.7, Y1 + 0.32, 8.0, 1.05, 0.09, "y", orange, verts=40, parent=P)]
    for o in disc:
        for f in o.data.polygons:
            f.use_smooth = False
    wbox(P, "+y", Y1, -9.92, -1.48, 0.26, 0.31, 5.35, 5.8, white, name="bar")
    ribbon(P, "+y", Y1, -0.5, 4.0, 5.25, 1.7, 3, alu, pal, white, blind, 51, {0: "warm", 1: "warm"}, blinds=0.0)
    ribbon(P, "+y", Y1, -0.5, 4.0, 8.55, 1.7, 3, alu, pal, white, blind, 52, {}, blinds=0.4)

    # +x: 垂れ幕 3 枚と、その間の窓
    for a, m in ((-7.9, orange), (-4.45, must), (-1.0, teal)):
        wbox(P, "+x", X1, a - 0.65, a + 0.65, 0.12, 0.2, 4.9, 10.2, m, name="banner")
        wbox(P, "+x", X1, a - 0.75, a + 0.75, -0.02, 0.26, 10.2, 10.36, alu, name="bar")
        wbox(P, "+x", X1, a - 0.67, a + 0.67, 0.105, 0.215, 5.5, 6.1, white, name="bstripe")
    for j, a in enumerate((-6.17, -2.72)):
        for i, z in enumerate((5.25, 8.55)):
            ribbon(P, "+x", X1, a - 0.75, a + 0.75, z, 1.7, 1, alu, pal, white, blind, 60 + 2 * j + i,
                   {0: "warm_dim"} if (i, j) in ((0, 1), (1, 0)) else {}, blinds=0.0)
    wall_pipe(P, "+x", X1, -8.8, 4.0, H - 1.0, alu)

    if n:
        back(P, winter, dict(teal=teal, white=white, orange=orange, must=must, alu=alu, blind=blind, joint=joint, stone=stone, dark=dark, red=paint["red"], pal=pal))

    # 屋上の駐車場: 白線・車・車路の小屋・昇降機の塔屋
    for x in STALLS_B:
        box("line", x - 0.14, x + 0.14, -8.4, -4.1, ZR - 0.02, ZR + 0.015, line, parent=P)
    for x in STALLS_F:
        box("line", x - 0.14, x + 0.14, 1.5, 5.9, ZR - 0.02, ZR + 0.015, line, parent=P)
    snow = snow_mat(P) if winter else None
    lift = 0.12 if winter else 0.0
    for i, k in CARS_B:
        roof_car(P, STALLS_B[i] + 1.3, -6.1, ZR + 0.02 + lift, paint[k], pal[2][0], dark, 1, snow)
    for i, k in CARS_F:
        roof_car(P, STALLS_F[i] + 1.3, 3.6, ZR + 0.02 + lift, paint[k], pal[2][0], dark, -1, snow)
    tops = []
    for (ax0, ax1, ay0, ay1), h, m in ((RAMP, 2.5, panel), (LIFT, 3.0, panel)):
        box("hut", ax0, ax1, ay0, ay1, ZR - 0.02, ZR + h, m, parent=P)
        box("hutcap", ax0 - 0.12, ax1 + 0.12, ay0 - 0.12, ay1 + 0.12, ZR + h, ZR + h + 0.2, teal, parent=P)
        tops.append((ax0 - 0.12, ax1 + 0.12, ay0 - 0.12, ay1 + 0.12, ZR + h + 0.2))
    wbox(P, "+y", RAMP[3], RAMP[0] + 0.45, RAMP[1] - 0.45, -0.02, 0.04, ZR, ZR + 2.05, dark, name="rampmouth")
    wbox(P, "+y", LIFT[3], 7.4, 9.0, -0.02, 0.05, ZR, ZR + 2.0, pal[1][0], name="liftdoor")
    wbox(P, "+x", LIFT[1], -7.6, -6.2, -0.02, 0.05, ZR + 1.2, ZR + 2.1, dark, name="louv")

    if winter:
        drift = snow_mat(P, "snow_roof", drift=True)
        # 止める所だけ雪、車路は除雪（中ほどの帯に舗装が出る）
        box("snowRow", X0 + 0.28, X1 - 0.28, Y0 + 0.28, -3.55, ZR - 0.02, ZR + 0.16, drift, bevel=0.05, parent=P)
        box("snowRow", X0 + 0.28, CX - 3.0, 0.9, Y1 - 0.28, ZR - 0.02, ZR + 0.16, drift, bevel=0.05, parent=P)
        for r in caps:
            snow_cap("snowCap", P, *r, TOP, 0.08, snow, inset=0.02, bevel=0.03)
        for t in tops:
            snow_cap("snowHut", P, *t, 0.15, snow, inset=0.04)
        cone("snowHat", P, CX, CY, 14.98, 16.45, R - 0.05, 0.25, snow, verts=48)
        wbox(P, "+y", Y1, -10.86 + cut, 4.0, 0.3, 1.06, 3.84, 3.95, snow, name="snowCanopy")
        wbox(P, "+x", X1, -8.86 + cut, -0.6, 0.3, 0.76, 3.84, 3.95, snow, name="snowCanopy")
    return turns.turn(P, n)


def back(P, winter, m):
    """配置 1〜3 で見える裏（-y）と左の横（-x）"""
    k = BackKit(P, X0, Y0, m["teal"], m["dark"], m["stone"], winter)

    def windows(side, a0, a1, z, count, seed, lit):
        ribbon(P, side, k.face[side], a0, a1, z, 1.7, count, m["alu"], m["pal"], m["white"], m["blind"], seed, lit, blinds=0.35)

    # 裏: 大きい荷捌き（巻き上げ戸 3 つ、真ん中が半開き）・通用口・箱・ごみ箱
    k.bay(((-7.6, 0.0), (-4.0, 1.45), (-0.4, 0.0)), 2.9, 0.95, 3.5, -9.3, 1.3, 1.6, 4.0)
    k.service("-y", 3.0)
    k.boxes("-y", 4.6)
    k.trash("-y", 7.0)
    windows("-y", -9.6, -0.6, 5.25, 6, 71, {1: "warm", 2: "warm", 5: "warm_dim"})
    windows("-y", -9.6, -0.6, 8.55, 6, 72, {3: "warm", 4: "warm"})
    k.put("-y", -10.6, 3.9, -0.02, 0.012, 7.55, 7.72, m["joint"], "joint")
    k.riser("-y", 0.75, 4.35, TOP - 0.7)
    k.riser("-y", 2.35, 4.35, TOP - 1.3)
    # 丸い印の看板（表の看板の小さい形）
    k.put("-y", 4.3, 10.1, -0.02, 0.22, 4.95, 10.35, m["white"], "signedge")
    k.put("-y", 4.55, 9.85, 0.2, 0.28, 5.2, 10.1, m["teal"], "sign")
    k.put("-y", 4.58, 9.82, 0.26, 0.31, 5.5, 5.9, m["white"], "bar")
    for o in (cyl("mark", 7.2, Y0 - 0.29, 8.0, 1.6, 0.08, "y", m["white"], verts=40, parent=P),
              cyl("mark2", 7.2, Y0 - 0.32, 8.0, 0.95, 0.09, "y", m["orange"], verts=40, parent=P)):
        for f in o.data.polygons:
            f.use_smooth = False

    # 左の横: 外階段・箱・通用口・自動販売機・室外機・連続窓・垂れ幕
    k.stairs(-7.4, -1.2, (4.2, 7.8))
    k.boxes("-x", -5.0)
    k.service("-x", 0.2)
    k.vending("-x", 1.7, (m["red"], m["white"]))
    k.acs("-x", 5.3, (0.3, 1.65), 4.4)
    for z, seed, lit in ((5.25, 73, {0: "warm", 1: "warm"}), (8.55, 74, {2: "warm"})):
        windows("-x", -0.4, 3.8, z, 3, seed, lit)
    k.put("-x", -0.8, 4.1, -0.02, 0.012, 7.55, 7.72, m["joint"], "joint")
    for a, c in ((5.25, m["orange"]),):
        k.put("-x", a - 0.7, a + 0.7, 0.12, 0.2, 4.9, 10.2, c, "banner")
        k.put("-x", a - 0.8, a + 0.8, -0.02, 0.26, 10.2, 10.36, m["alu"], "bar")
        k.put("-x", a - 0.72, a + 0.72, 0.105, 0.215, 5.5, 6.1, m["white"], "bstripe")
    wall_pipe(P, "-x", X0, -8.4, 0.3, H - 1.0, m["alu"])
