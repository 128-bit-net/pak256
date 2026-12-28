"""屋上テラスの雑居ビル（pak256_store_terrace）: 青磁色のタイルの細い 5 階建て。Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer と winter（屋上・露台に雪）。
- 幅 15m（x −7.5〜7.5）× 奥行き 13m（y −7.5〜5.5）。1 階 3.7m・上の階 3.2m。4 階の屋上 13.3m（縁 13.9m）、5 階は奥と左に寄せて 16.5m（縁 17.0m）、
  階段室 18.9m、円い水槽の頂点は約 20m。手前と右に L 字の露台（板張り・植え込み・日傘）ができ、輪郭が段になる。
- 壁は淡い青磁色のタイル、窓は階ごとに通した連続窓（今の量販店は 1 つずつの窓）と白い水切り。
- 看板は縦の袖看板 2 本（+y の面の左端・+x の面の奥の端。輪郭の外へ出る）と、1 階の店ごとに色の違う板 3 枚。字は書かない。
- 足元は ground.py。
- 配置 1〜3 は、裏（-y）と左の横（-x）に back の部品を足して回す（配置 0 には足さない）。-y = 荷捌きの台と巻き上げ戸 2 つ・庇・通用口・ごみ箱・
  連続窓・室外機の列・厨房のダクト・小窓の列、-x = 鉄の外階段・通用口・自動販売機・連続窓。袖看板の裏の面にも借り手の色の板。
"""
import bpy

import turns
from common import box, light_mat, mat
from parts import bmat, flat_shade_caps, light_inside, snow_cap, snow_mat, wbox
from parts_ground import F
from parts_store_2 import parasol, ribbon, sleeve_sign, water_tank
from parts_town_a import cone
from parts_town_b import parapet_ring, roof_snow, roof_unit, storefront, wall_pipe
from store import BackKit

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))   # <季節>_<配置の番号>。使うのは 0〜3（render_buildings.py の FOUR）

X0, X1, Y0, Y1 = -7.5, 7.5, -7.5, 5.5
G1, FL = 3.7, 3.2                       # 1 階・上の階の高さ
H4, TOP4 = G1 + 3 * FL, 13.9            # 4 階の屋上（露台）・縁の上端
PX1, PY1 = 3.3, 1.7                     # 5 階の右・手前の壁
H5, TOP5 = H4 + FL, 17.0
STAIR = (-7.0, -3.4, -7.0, -3.6)        # 階段室
TANK = (0.4, -4.4)
UNITS = ((-5.6, -0.6), (-4.2, -0.6), (-2.8, -0.6))
# 点く窓 {(面, 階): {枚目: 灯り}}。階の中でまとまって点く（右端の列は弱い灯り）
LIT = {("+y", 1): {5: "warm", 6: "warm"}, ("+y", 2): {1: "warm", 2: "warm", 3: "warm_dim"}, ("+x", 2): {0: "warm_dim"},
       ("+x", 1): {3: "warm", 4: "warm"}, ("+x", 3): {4: "warm_dim"}, ("5y", 4): {3: "warm_dim", 4: "warm_dim"}}


def build(variant):
    variant, n = turns.split(variant)
    P = bpy.data.objects.new("store_terrace", None)
    bpy.context.scene.collection.objects.link(P)
    winter = variant == "winter"

    tile = bmat("a_tile", (0.40, 0.54, 0.46), P, rough=0.45, spec=0.4, noise=(2.0, 0.04), streak=(1.2, 0.09, True), grime=(0.14, 0.3, 1.3))
    white = bmat("a_white", (0.74, 0.76, 0.72), P, rough=0.6, noise=(2, 0.03), streak=(1.2, 0.08, True))
    cap = bmat("a_cap", (0.62, 0.64, 0.61), P, rough=0.6, noise=(2, 0.04))
    stone = bmat("a_plinth", (0.22, 0.23, 0.23), P, rough=0.8, noise=(6, 0.08))
    roofm = bmat("a_roof", (0.19, 0.215, 0.205), P, rough=0.85, noise=(0.8, 0.08), noise2=(0.35, 0.12, 0.44, 0.56))
    deck = bmat("a_deck", (0.36, 0.215, 0.115), P, rough=0.8, noise=(1.5, 0.08))
    alu = bmat("a_alu", (0.60, 0.62, 0.62), P, rough=0.4, metal=0.3)
    kick = bmat("a_kick", (0.10, 0.10, 0.10), P, rough=0.6)
    blind = bmat("a_blind", (0.50, 0.50, 0.46), P, rough=0.8)
    steel = bmat("a_steel", (0.13, 0.14, 0.14), P, rough=0.5, metal=0.3)
    mech = bmat("a_mech", (0.60, 0.61, 0.59), P, rough=0.5, noise=(2, 0.05))
    dark = mat("a_dark", (0.02, 0.02, 0.022), rough=0.7)
    board = bmat("a_board", (0.76, 0.73, 0.64), P, rough=0.45)
    rust = bmat("a_rust", (0.52, 0.115, 0.055), P, rough=0.5)
    must = bmat("a_must", (0.66, 0.38, 0.065), P, rough=0.5)
    navy = bmat("a_navy", (0.045, 0.10, 0.17), P, rough=0.5)
    plum = bmat("a_plum", (0.25, 0.06, 0.10), P, rough=0.5)
    tankm = bmat("a_tank", (0.62, 0.60, 0.52), P, rough=0.6, noise=(1.5, 0.05), streak=(1.5, 0.15, True))
    lid = bmat("a_lid", (0.34, 0.37, 0.36), P, rough=0.6)
    leaf = [bmat(f"a_leaf{i}", c, P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6))
            for i, c in enumerate(((0.095, 0.185, 0.05), (0.125, 0.225, 0.062)))]
    if winter:
        for m in leaf:
            F.snowy(m, P, 0.95, 0.05, 0.55, scale=1.0, bare=0.30, band=(0.36, 0.56))
    pal = [(bmat(f"a_glo{i}", lo, P, rough=0.08, spec=0.5), bmat(f"a_ghi{i}", hi, P, rough=0.08, spec=0.5))
           for i, (lo, hi) in enumerate((((0.045, 0.07, 0.085), (0.15, 0.21, 0.25)), ((0.06, 0.09, 0.105), (0.18, 0.245, 0.28)),
                                         ((0.035, 0.055, 0.07), (0.12, 0.175, 0.21))))]
    goods = [bmat(f"a_goods{i}", c, P, rough=0.7) for i, c in enumerate(
        ((0.30, 0.10, 0.06), (0.08, 0.16, 0.26), (0.40, 0.33, 0.12), (0.10, 0.22, 0.11)))]

    # 躯体: 4 階まで・5 階・階段室
    box("plinth", X0 - 0.04, X1 + 0.04, Y0 - 0.04, Y1 + 0.04, 0, 0.3, stone, parent=P)
    box("wall", X0, X1, Y0, Y1, 0.25, H4, tile, parent=P)
    caps4 = parapet_ring(P, X0, X1, Y0, Y1, H4, TOP4, 0.3, 0.03, white, cap, cap_h=0.12)
    box("deck", X0 + 0.26, X1 - 0.26, Y0 + 0.26, Y1 - 0.26, H4 - 0.05, H4 + 0.08, deck, parent=P)
    box("wall5", X0 + 0.4, PX1, Y0 + 0.4, PY1, H4, H5, white, parent=P)
    caps5 = parapet_ring(P, X0 + 0.4, PX1, Y0 + 0.4, PY1, H5, TOP5, 0.3, 0.12, tile, cap, cap_h=0.12)
    zr = H5 + 0.08
    box("roof5", X0 + 0.57, PX1 - 0.17, Y0 + 0.57, PY1 - 0.17, H5 - 0.05, zr, roofm, parent=P)
    sx0, sx1, sy0, sy1 = STAIR
    box("stair", sx0, sx1, sy0, sy1, zr - 0.02, 18.7, tile, parent=P)
    box("staircap", sx0 - 0.15, sx1 + 0.15, sy0 - 0.15, sy1 + 0.15, 18.7, 18.92, cap, parent=P)
    wbox(P, "+y", sy1, -5.9, -4.7, -0.02, 0.05, zr, zr + 1.9, steel, name="sdoor")
    wbox(P, "+x", sx1, -6.2, -4.4, -0.02, 0.05, zr + 0.9, zr + 1.6, pal[0][0], name="swin")

    # 1 階: 2 面とも店先。上に店ごとの色の板。入口は +y
    for side, p, a0, a1, bays, doors, seed in (("+y", Y1, -6.9, 6.9, 7, ((0.0, 1.72, 2.1),), 11), ("+x", X1, -6.6, 4.9, 6, (), 12)):
        before = set(P.children)
        storefront(P, side, p, a0, a1, 0.31, 2.62, alu, pal[:2], kick, bays, doors=doors, goods=goods, seed=seed)
        ds = {o for o in set(P.children) - before if o.name.startswith("dglass")}
        lit = {pal[0][0]: "warm" if side == turns.seen(n)[0] else "warm_dim", pal[1][0]: "warm_dim", **{m: "floor" for m in goods}}
        light_inside(P, before | ds, side, a0 + 0.25, a1 - 0.25, 0.78, 1.8, lit)
        light_inside(P, set(P.children) - ds, side, a0 + 0.25, a1 - 0.25, 0.78, 2.2, lit)
    wbox(P, "+y", Y1, -1.3, 1.3, 0.0, 0.9, 0.0, 0.3, stone, name="step")
    for a0, a1, m in ((-6.95, -2.5, rust), (-2.2, 2.2, navy), (2.5, 6.95, must)):
        wbox(P, "+y", Y1, a0, a1, -0.02, 0.32, 2.85, 3.75, m, name="fascia")
        w = (a1 - a0) * 0.27
        wbox(P, "+y", Y1, (a0 + a1) / 2 - w, (a0 + a1) / 2 + w, 0.3, 0.35, 3.06, 3.56, board, name="fmark")
    wbox(P, "+x", X1, -6.7, 4.95, -0.02, 0.32, 2.85, 3.75, white, name="fascia")
    wbox(P, "+x", X1, -6.4, 4.65, 0.3, 0.35, 3.04, 3.56, plum, name="fmark")

    # 2〜4 階の連続窓
    for fl in (1, 2, 3):
        z = G1 + (fl - 1) * FL + 1.12
        ribbon(P, "+y", Y1, -6.3, 6.8, z, 1.62, 8, alu, pal, white, blind, 100 + fl, LIT.get(("+y", fl)))
        ribbon(P, "+x", X1, -5.4, 4.8, z, 1.62, 6, alu, pal, white, blind, 200 + fl, LIT.get(("+x", fl)))
    # 5 階: 露台へ出る大きな窓
    ribbon(P, "+y", PY1, -6.4, 2.7, H4 + 0.5, 2.0, 6, alu, pal, cap, blind, 301, LIT[("5y", 4)], blinds=0.0)
    ribbon(P, "+x", PX1, -5.8, 1.1, H4 + 0.5, 2.0, 4, alu, pal, cap, blind, 302, blinds=0.3)

    # 袖看板: +y の左端に大きい 1 本、+x の奥の端に 1 本
    sleeve_sign(P, "+y", Y1, -7.0, 4.6, 13.2, 1.7, steel, board, (must, navy, rust, plum))
    sleeve_sign(P, "+x", X1, -6.6, 5.2, 11.6, 1.5, steel, board, (navy, rust, must))
    wall_pipe(P, "+x", X1, 5.2, 3.9, H4 - 0.45, white)

    if n:
        back(P, winter, dict(white=white, cap=cap, alu=alu, blind=blind, stone=stone, steel=steel, dark=dark, board=board,
                             rust=rust, must=must, navy=navy, plum=plum, pal=pal))

    # 露台: 縁に沿った植え込みと日傘
    zt = H4 + 0.08
    for x0, x1, y0, y1 in ((-6.9, 2.2, 4.15, 5.1), (6.1, 7.05, -6.6, 1.2)):
        box("trough", x0, x1, y0, y1, zt - 0.02, zt + 0.5, white, parent=P)
        count = round(max(x1 - x0, y1 - y0) / 0.8)
        for i in range(count):
            t = (i + 0.5) / count
            x, y = (x0 + (x1 - x0) * t, (y0 + y1) / 2) if x1 - x0 > y1 - y0 else ((x0 + x1) / 2, y0 + (y1 - y0) * t)
            F.foliage(P, leaf[i % 2], x, y, zt + 0.7, 0.55, 500 + i, 0.9)
    if not winter:
        parasol(P, 5.2, 3.3, zt, 1.3, rust, steel, board)
        parasol(P, 4.7, -3.6, zt, 1.0, board, steel, board)

    # 屋上: 円い水槽・室外機
    ztank = water_tank(P, TANK[0], TANK[1], zr, 1.55, 1.7, tankm, lid, steel, leg=0.8)
    flat = []
    for ux, uy in UNITS:
        roof_unit(P, ux, uy, zr, mech, dark, flat)
    flat_shade_caps(flat)

    if winter:
        snow, drift = snow_mat(P), snow_mat(P, "snow_roof", drift=True)
        roof_snow(P, X0 + 0.4, PX1, Y0 + 0.4, PY1, 0.12, 0.3, zr, caps5, TOP5, drift, snow, UNITS, zr + 0.75, dark)
        roof_snow(P, X0, X1, Y0, Y1, 0.03, 0.3, H4 + 0.08, caps4, TOP4, drift, snow)
        snow_cap("snowStair", P, sx0 - 0.15, sx1 + 0.15, sy0 - 0.15, sy1 + 0.15, 18.92, 0.16, snow, inset=0.04)
        cone("snowTank", P, TANK[0], TANK[1], ztank - 0.36, ztank + 0.13, 1.5, 0.15, snow)
        snow_cap("snowSign", P, -7.22, -6.78, Y1 + 0.3, Y1 + 2.0, 13.2, 0.12, snow, inset=0.02)
        snow_cap("snowSign", P, X1 + 0.3, X1 + 1.8, -6.82, -6.38, 11.6, 0.12, snow, inset=0.02)
    return turns.turn(P, n)


def back(P, winter, m):
    """配置 1〜3 で見える裏（-y）と左の横（-x）"""
    k = BackKit(P, X0, Y0, m["navy"], m["dark"], m["stone"], winter)
    zf = [G1 + i * FL for i in range(3)]        # 2〜4 階の床

    # 裏: 荷捌き・通用口・ごみ箱
    k.bay(((-4.35, 1.3), (-1.1, 0.0)), 2.6, 0.6, 2.75, -5.95, 0.5, 1.4, 3.2)
    k.service("-y", 1.9, 0.3)
    k.trash("-y", 3.5)
    # 上の階: 連続窓・室外機の列・厨房のダクト・便所の小窓
    for i, z in enumerate(zf):
        ribbon(P, "-y", Y0, -6.6, -0.2, z + 1.12, 1.62, 4, m["alu"], m["pal"], m["white"], m["blind"], 401 + i,
               ({0: "warm", 1: "warm"}, {3: "warm_dim"}, {1: "warm", 2: "warm"})[i])
        k.put("-y", 5.35, 6.65, -0.04, 0.09, z + 1.3, z + 2.6, m["alu"], "bwinframe")
        k.put("-y", 5.5, 6.5, -0.04, 0.12, z + 1.45, z + 2.45, light_mat(k.pane, "warm") if i != 1 else k.pane, "bwin")
    k.acs("-y", 1.15, [z + 0.9 for z in zf], H4 - 0.4)
    k.riser("-y", 3.7, 3.75, TOP4 - 0.5, w=1.0)
    ribbon(P, "-y", Y0 + 0.4, -6.2, 0.4, H4 + 0.95, 1.5, 4, m["alu"], m["pal"], m["cap"], m["blind"], 404, {2: "warm", 3: "warm"}, blinds=0.0)
    wall_pipe(P, "-y", Y0, 7.0, 0.3, H4 - 0.45, m["white"])

    # 左の横: 外階段・箱・通用口・自動販売機・連続窓
    k.stairs(-6.0, -0.2, zf)
    k.boxes("-x", -3.6)
    k.service("-x", 1.0, 0.3)
    k.vending("-x", 2.4, (m["rust"], m["white"]))
    for i, z in enumerate(zf):
        ribbon(P, "-x", X0, 0.5, 4.8, z + 1.12, 1.62, 3, m["alu"], m["pal"], m["white"], m["blind"], 411 + i, ({2: "warm"}, {0: "warm", 1: "warm"}, {1: "warm_dim"})[i])
    ribbon(P, "-x", X0 + 0.4, -5.6, 0.2, H4 + 0.95, 1.5, 4, m["alu"], m["pal"], m["cap"], m["blind"], 414, {0: "warm_dim", 1: "warm"}, blinds=0.0)

    # 袖看板の、表と反対の面にも借り手の板
    for side, p, a, z0, z1, out, blocks in (("+y", Y1, -7.0, 4.6, 13.2, 1.7, ("must", "navy", "rust", "plum")), ("+x", X1, -6.6, 5.2, 11.6, 1.5, ("navy", "rust", "must"))):
        h = (z1 - z0 - 0.17) / len(blocks)
        for j, c in enumerate(blocks):
            wbox(P, side, p, a - 0.25, a - 0.17, 0.45, 0.15 + out, z0 + 0.17 + j * h, z0 + (j + 1) * h, m[c], name="slot")
