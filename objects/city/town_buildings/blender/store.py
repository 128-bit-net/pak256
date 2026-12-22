"""量販店・雑居ビル（pak256_store）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋上に雪）。
夜の灯り（店先・1 階の窓・上の階の一部）は tools/lights.py。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py の draw_store）と同じ: 幅 20m（x）× 奥行き 12m（y）、4 階建ての壁 13.6m（階高 3.4m）、
  屋上の縁まで 14.3m、屋上の看板塔（6×1.2m、x −6.96〜−0.96・y 2.57〜3.77）まで 16.8m。中心は原点。平らな屋根。
- 壁は赤茶のタイル（材質のむらと縦の面の雨だれ。目地は 1px 未満なので描かない）。ガラスのカーテンウォールにしない。
- 画面の左の面（+y）: 1 階の店先（腰・9 枚のガラス・中央の両開きの戸・商品の塊）、黄色い看板の帯（3.1〜4.5m、0.35m 出。
  中に濃い赤の帯。字は省く）、2〜4 階の窓 6 つずつ。右の面（+x）: 1〜4 階の窓 3 つずつ。
- 窓はアルミの引き違い（枠・中央の方立・2 段のガラス・水切り）。雑居ビルなので、階ごとに借り手が違う: 階ごとにガラスの色と
  ブラインドの掛け方（全部・一部・無し）を選び、窓ごとに少しばらつかせる（種は固定）。
- 屋上: 縁（パラペット・笠木）・防水の面・看板塔（黄、濃い帯）・室外機 3 台（少なめ）。
- 冬は、屋上の面・笠木・室外機・看板塔の上に雪を載せる。壁・窓・看板の帯は夏と同じ。
"""
import random

import bpy

from common import box, mat
from parts import bmat, decal_mat, flat_shade_caps, light_inside, light_window, snow_cap, snow_mat, wbox
from parts_town_b import parapet_ring, roof_snow, roof_unit, sign_board, storefront, wall_pipe, window_alu

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("summer", "winter")

W, D, H, TOP = 20.0, 12.0, 13.6, 14.3  # 幅（x）・奥行き（y）・壁の高さ・屋上の縁の上端
FLOOR = 3.4                            # 階高
PAR_T, PAR_OUT = 0.3, 0.03             # 屋上の縁の厚さ・壁の外への出
ZR = H + 0.08                          # 屋上の防水の面
TOWER = (-6.96, -0.96, 2.57, 3.77)     # 屋上の看板塔（今の絵と同じ足跡）
UNITS = ((3.0, -3.0), (4.4, -3.0), (5.8, -3.0))
WIN_W, WIN_H = 1.6, 1.6
# 階ごとの借り手: (ガラスの色の組の番号, ブラインドの掛け方)。blind = 全部（窓ごとに高さが違い、4 つに 1 つは開け）、
# part = 一部（3 割の窓）、none = 無し。1 階は店の横の窓
TENANTS = {0: (0, "none"), 1: (1, "blind"), 2: (2, "none"), 3: (3, "part")}
# 夜に点く窓 {(面, 階, 窓): 灯り}。1 階は店なので全部。上は借り手の区画でまとまって点く（27 のうち 7 つ）:
# 3 階は角の区画（表の 2 つと、角を回った横の 1 つ）、4 階は表の左の 2 つと横の 1 つ、2 階は横の奥の 1 つ。灯りの強さは区画ごとに変える。
# 点けるのはブラインドの無い窓だけ（明るいブラインドに灯りを重ねると、縮小で青緑に寄る）
# 右端の窓は warm_dim（本体の縮小は front の右端の列を落とすことがあり、強い灯りだと打ち消した紫の下の色が出る）
LIT = {("+x", 0, 0): "warm_dim", ("+x", 0, 1): "warm", ("+x", 0, 2): "warm",
       ("+y", 3, 0): "warm_dim", ("+y", 3, 1): "warm_dim",
       ("+y", 2, 4): "warm", ("+y", 2, 5): "warm", ("+x", 2, 2): "warm",
       ("+x", 1, 0): "warm_dim", ("+x", 3, 1): "warm"}


def build(variant):
    P = bpy.data.objects.new("store", None)
    bpy.context.scene.collection.objects.link(P)
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2

    # 材質。色は今の絵の壁 (188,120,98)・縁 (170,108,88)・屋上 (120,118,112)・看板 (232,196,60) に寄せた。
    # 汚れは地面から 0.3〜1.3m だけ、雨だれは縦の面だけ
    tile = bmat("t_tile", (0.557, 0.193, 0.117), P, rough=0.7, spec=0.3, noise=(3.0, 0.06), bump=(90, 0.12),
                streak=(1.2, 0.10, True), grime=(0.15, 0.3, 1.3))
    band = bmat("t_band", (0.40, 0.155, 0.10), P, rough=0.7, spec=0.3, noise=(3.0, 0.06), streak=(1.2, 0.12, True))
    cap = bmat("t_cap", (0.50, 0.49, 0.46), P, rough=0.6, noise=(2, 0.05))
    stone = bmat("t_plinth", (0.30, 0.29, 0.27), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3))
    roofm = bmat("t_roof", (0.17, 0.165, 0.15), P, rough=0.85, noise=(0.8, 0.10), bump=(40, 0.15),
                 noise2=(0.35, 0.16, 0.44, 0.56))
    alu = bmat("t_alu", (0.45, 0.46, 0.47), P, rough=0.35, metal=0.6)
    kick = bmat("t_kick", (0.10, 0.095, 0.09), P, rough=0.6, noise=(8, 0.08))
    sill = bmat("t_sill", (0.55, 0.54, 0.50), P, rough=0.6)
    yellow = bmat("t_yellow", (0.78, 0.53, 0.05), P, rough=0.45, spec=0.3, noise=(2, 0.03))
    signband = mat("t_signband", (0.20, 0.025, 0.02), rough=0.45)
    blind = bmat("t_blind", (0.48, 0.48, 0.46), P, rough=0.8)
    gut = bmat("t_gutter", (0.36, 0.35, 0.34), P, rough=0.5, spec=0.4)
    mech = bmat("t_mech", (0.60, 0.60, 0.57), P, rough=0.5, noise=(2, 0.05))
    steel = bmat("t_steel", (0.12, 0.12, 0.12), P, rough=0.5, metal=0.4)
    dark = mat("t_dark", (0.02, 0.02, 0.022), rough=0.7)
    # ガラスの色の組（下, 上）。オフィスの 4 色に近い幅で、引き違いの 2 段にする
    pal = [(bmat(f"t_glo{i}", lo, P, rough=0.08, spec=0.5), bmat(f"t_ghi{i}", hi, P, rough=0.08, spec=0.5))
           for i, (lo, hi) in enumerate((((0.05, 0.075, 0.10), (0.16, 0.21, 0.27)),
                                         ((0.07, 0.10, 0.13), (0.19, 0.25, 0.31)),
                                         ((0.04, 0.06, 0.08), (0.13, 0.18, 0.23)),
                                         ((0.06, 0.08, 0.09), (0.18, 0.22, 0.25))))]
    goods = [bmat(f"t_goods{i}", c, P, rough=0.7, noise=(12, 0.15)) for i, c in enumerate(
        ((0.30, 0.10, 0.06), (0.08, 0.16, 0.26), (0.40, 0.33, 0.12), (0.10, 0.22, 0.11), (0.45, 0.42, 0.38)))]

    # 基礎・壁・屋上の縁・屋上の面
    box("plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0, 0.3, stone, parent=P)
    box("wall", x0, x1, y0, y1, 0.25, H, tile, parent=P)
    caps = parapet_ring(P, x0, x1, y0, y1, H, TOP, PAR_T, PAR_OUT, band, cap, cap_h=0.1)
    ri = PAR_T - PAR_OUT - 0.01
    box("roof", x0 + ri, x1 - ri, y0 + ri, y1 - ri, H - 0.05, ZR, roofm, parent=P)

    # 1 階の店先（+y）: 腰・ガラス 9 枚・中央の両開きの戸（枠が方立の位置に来る幅）・入口の前の段
    pw = 18.8 / 9
    before = set(P.children)
    storefront(P, "+y", y1, -9.4, 9.4, 0.31, 2.8, alu, pal[:2], kick, 9, doors=((0.0, pw - 0.24, 2.2),),
               goods=goods, seed=692)
    # 夜は店先を全部点ける。ガラスの組で強弱を付け、商品は一番薄い灯りで形と色を残す（全部同じ強さだと、幅 19m の店先が平らな明るい帯に見えた）。
    # 光らせるのは下の暗いガラスだけ。上の明るいガラスの途中で終わらせると、昼に上端の段の角が 1 画素おきの暗い点に見えた。白い商品（goods の最後）も
    # 光らせない（昼に暗い点が出た）。戸のガラスは上まで暗いので、戸の上の端まで光らせる
    doors = {o for o in set(P.children) - before if o.name.startswith("dglass")}
    lit = {pal[0][0]: "warm", pal[1][0]: "warm_dim", **{m: "floor" for m in goods[:-1]}}
    light_inside(P, before | doors, "+y", -9.2, 9.2, 0.78, 1.9, lit)
    light_inside(P, set(P.children) - doors, "+y", -9.2, 9.2, 0.78, 2.35, lit)
    wbox(P, "+y", y1, -1.3, 1.3, 0.0, 0.9, 0.0, 0.3, stone, name="step")   # 段は光らせない（昼に点々が出た）
    # 看板の帯（黄の地に濃い赤の帯。字は省く）
    sign_board(P, "+y", y1, -8.68, 8.68, 3.1, 4.5, yellow, signband, out=0.35, inset=(0.6, 0.35))

    # 窓: +y は 2〜4 階に 6 つ、+x は 1〜4 階に 3 つ。階ごとの借り手で、ガラスの色とブラインドを選ぶ
    rnd = random.Random(693)
    wins = []
    for side, p, cols, floors in (("+y", y1, [-W / 2 + W / 6 * (i + 0.5) for i in range(6)], (1, 2, 3)),
                                  ("+x", x1, [-D / 2 + D / 3 * (i + 0.5) for i in range(3)], (0, 1, 2, 3))):
        for fl in floors:
            gi, kind = TENANTS[fl]
            zb = 0.4 + fl * FLOOR + 1.1
            for i, a in enumerate(cols):
                g = pal[(gi + (1 if rnd.random() < 0.2 else 0)) % 4]
                bl, bh = None, 0.5
                r = rnd.random()
                if kind == "blind" and r < 0.75:
                    bl, bh = blind, rnd.choice((0.4, 0.55, 0.7))
                elif kind == "part" and r < 0.3:
                    bl, bh = blind, rnd.choice((0.3, 0.5))
                lit = LIT.get((side, fl, i))
                before = set(P.children)
                window_alu(P, side, p, a, zb, WIN_W, WIN_H, alu, g[0], g[1], sill, blind=bl, blind_h=bh)
                if lit:
                    light_window(P, before, side, a, zb, WIN_W, WIN_H, "open", {m: lit for m in g})
                wins.append((side, p, a, zb))

    # 窓の下の染み（水切りから下へ、縦の筋。6 割の窓）。壁から 0.006〜0.012m 浮かせた半透明の薄い板（縦の面だけ）
    stain = decal_mat("t_stain", (0.20, 0.12, 0.09), 0.38, 0.0, streaky=0.55)
    rs = random.Random(694)
    for side, p, a, zb in wins:
        if rs.random() < 0.6:
            wbox(P, side, p, a - 0.8, a + 0.8, 0.006, 0.012, max(0.4, zb - 1.3), zb - 0.2, stain, name="stain")

    # 縦樋（屋上の縁の排水口から）
    wall_pipe(P, "+x", x1, -5.72, 0.25, H - 0.5, gut)
    wall_pipe(P, "+x", x1, 5.72, 0.25, H - 0.5, gut)     # 表の角に 2 本並べると、角に灰の線が 2 本出たので +x の面だけ

    # 屋上: 看板塔（下に暗い鋼の台、黄の箱、+y と +x の面に濃い帯、上に笠木）と室外機 3 台
    tx0, tx1, ty0, ty1 = TOWER
    box("towerbase", tx0 + 0.4, tx1 - 0.4, ty0 + 0.25, ty1 - 0.25, ZR, 14.05, steel, parent=P)
    box("tower", tx0, tx1, ty0, ty1, 14.0, 16.7, yellow, parent=P)
    # 上の笠木は黄の地より暗い黄（今の絵の上面 (200,170,50)）。明るい灰にすると、看板塔の上が灰の板に見えた
    box("towercap", tx0 - 0.04, tx1 + 0.04, ty0 - 0.04, ty1 + 0.04, 16.7, 16.8,
        bmat("t_yellow_top", (0.55, 0.38, 0.04), P, rough=0.5, spec=0.3), parent=P)
    wbox(P, "+y", ty1, tx0 + 0.5, tx1 - 0.5, 0.0, 0.03, 14.7, 16.1, signband, name="towerband")
    wbox(P, "+x", tx1, ty0 + 0.25, ty1 - 0.25, 0.0, 0.03, 14.7, 16.1, signband, name="towerband")
    flat = []
    for (ux, uy) in UNITS:
        roof_unit(P, ux, uy, ZR, mech, dark, flat)
    flat_shade_caps(flat)

    if variant == "winter":
        snow = snow_mat(P)
        roof_snow(P, x0, x1, y0, y1, PAR_OUT, PAR_T, ZR, caps, TOP, snow_mat(P, "snow_roof", drift=True), snow,
                  UNITS, ZR + 0.75, dark)
        snow_cap("snowTower", P, tx0 - 0.04, tx1 + 0.04, ty0 - 0.04, ty1 + 0.04, 16.8, 0.14, snow, inset=0.04)
    return P
