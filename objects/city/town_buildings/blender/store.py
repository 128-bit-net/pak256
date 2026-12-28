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
- 細部（#1244。add_fittings）: 看板 2 枚の丸い印・屋上の塔屋・台に載せた空調 2・天窓 2・入口の庇・3〜4 階の窓下の帯。
- 冬は、屋上の面・笠木・室外機・看板塔・塔屋の上に雪を載せる（天窓のガラスは出したまま）。壁・窓・看板の帯は夏と同じ。
- 配置 1〜3 は、配置 0 で見えない裏（-y）と左の横（-x）に back の部品を足して回す。配置 0 には足さない（影も出さない）。
  -y = 荷捌きの台と巻き上げ戸 2 つ（1 つは半開き）・庇・通用口・ごみ箱・階段室の小窓・排気ダクト・室外機の列、-x = 鉄の外階段・通用口・自動販売機・壁の看板。
  部品の道具 BackKit は store_round.py・store_terrace.py も使う。
"""
import random

import bpy

import turns
from common import box, cyl, light_mat, mat
from parts import bmat, decal_mat, flat_shade_caps, light_inside, light_window, slab, snow_cap, snow_mat, wbox
from parts_town_b import parapet_ring, roof_snow, roof_unit, sign_board, storefront, wall_pipe, window_alu

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))   # <季節>_<配置の番号>。使うのは 0〜3（render_buildings.py の FOUR）

W, D, H, TOP = 20.0, 12.0, 13.6, 14.3  # 幅（x）・奥行き（y）・壁の高さ・屋上の縁の上端
FLOOR = 3.4                            # 階高
PAR_T, PAR_OUT = 0.3, 0.03             # 屋上の縁の厚さ・壁の外への出
ZR = H + 0.08                          # 屋上の防水の面
TOWER = (-6.96, -0.96, 2.57, 3.77)     # 屋上の看板塔（今の絵と同じ足跡）
UNITS = ((3.0, -3.0), (4.4, -3.0), (5.8, -3.0))
WIN_W, WIN_H = 1.6, 1.6
# 屋上と壁の細部（#1244）。塔屋は、上の奥の角が屋上の縁の奥の線を越えない位置に置く（輪郭を変えない）
HOUSE = (-2.3, 0.1, -3.5, -1.1, 2.2)   # 塔屋（x0, x1, y0, y1, 高さ）
STAND = 0.25                           # 足した空調の台の高さ（冬の屋上の雪 0.22m より高く。低いと雪に埋まって灰色の三角に見える）
COOLERS = ((-6.9, -3.2), (8.6, 1.2))   # 足した空調の中心
SKYLIGHTS = ((2.1, 2.6), (6.1, 2.6))   # 天窓の中心
SKY_W, SKY_D, SKY_H = 2.0, 1.4, 0.5    # 天窓の幅（x）・奥行き（y）・立ち上がり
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
# 裏（-y）と左の横（-x）の窓の中心と、点く窓 {(面, 階, 窓): 灯り}。配置 1〜3 だけ
BACK_COLS = {"-y": (-8.0, -5.2, -2.4, 0.4), "-x": (2.7, 4.7)}
BACK_LIT = {("-y", 1, 0): "warm", ("-y", 1, 1): "warm", ("-y", 2, 3): "warm", ("-y", 3, 1): "warm", ("-y", 3, 2): "warm_dim",
            ("-x", 1, 0): "warm", ("-x", 2, 1): "warm"}


def build(variant):
    variant, n = turns.split(variant)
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

    add_fittings(P, variant == "winter", dict(tile=tile, cap=cap, yellow=yellow, dark=dark, stone=stone))

    if n:
        back(P, x0, y0, variant == "winter", dict(alu=alu, pal=pal, sill=sill, blind=blind, stone=stone, dark=dark, yellow=yellow, red=signband,
                                                  tile=tile, band=band, gut=gut))

    if variant == "winter":
        snow = snow_mat(P)
        roof_snow(P, x0, x1, y0, y1, PAR_OUT, PAR_T, ZR, caps, TOP, snow_mat(P, "snow_roof", drift=True), snow,
                  UNITS, ZR + 0.75, dark)
        snow_cap("snowTower", P, tx0 - 0.04, tx1 + 0.04, ty0 - 0.04, ty1 + 0.04, 16.8, 0.14, snow, inset=0.04)
    return turns.turn(P, n)


# ---------- 看板の印・屋上・入口・壁の細部（#1244） ----------
def add_fittings(P, winter, m):
    """看板の印 2・塔屋 1・台に載せた空調 2・天窓 2・入口の庇 1・窓下の帯 2"""
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    snow = snow_mat(P) if winter else None
    flat = []

    # 看板の印: 地の黄と同じ色の、文字でない丸。塔は濃い帯の中ほど、壁の看板は入口の上
    tx0, tx1, _, ty1 = TOWER
    flat.append(cyl("mark", (tx0 + tx1) / 2, ty1 + 0.04, 15.4, 0.5, 0.06, "y", m["yellow"], parent=P))
    oval = cyl("mark", 0.0, y1 + 0.39, 3.8, 0.36, 0.06, "y", m["yellow"], parent=P)     # 帯が 4px しかないので、横長にして点に見えないようにする
    oval.scale.x = 2.0
    flat.append(oval)

    # 入口の庇: 看板の下、戸の灯りに掛からない出（0.5m）
    wbox(P, "+y", y1, -1.6, 1.6, 0.0, 0.5, 2.80, 3.02, m["cap"], name="canopy")

    # 窓下の帯: 3・4 階の水切りのすぐ下。壁の色の 0.8 倍。縦樋（壁から 0.03m）より低く
    belt = bmat("t_belt", tuple(0.8 * c for c in (0.557, 0.193, 0.117)), P, rough=0.7, spec=0.3, noise=(3.0, 0.06))
    for fl in (2, 3):
        z = 0.4 + fl * FLOOR + 1.1 - 0.22
        box("belt", x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, z - 0.3, z, belt, parent=P)

    # 塔屋: 壁と同じタイルの箱・笠木・+x の面に戸
    hx0, hx1, hy0, hy1, hh = HOUSE
    box("house", hx0, hx1, hy0, hy1, ZR - 0.02, ZR + hh - 0.12, m["tile"], parent=P)
    box("housecap", hx0 - 0.1, hx1 + 0.1, hy0 - 0.1, hy1 + 0.1, ZR + hh - 0.13, ZR + hh, m["cap"], parent=P)
    door = bmat("t_housedoor", (0.20, 0.21, 0.21), P, rough=0.6)
    wbox(P, "+x", hx1, (hy0 + hy1) / 2 - 0.5, (hy0 + hy1) / 2 + 0.5, 0.0, 0.05, ZR, ZR + 1.75, door, name="housedoor")

    # 空調: 台に載せる。胴は雪より暗い灰
    body = bmat("t_cooler", (0.50, 0.50, 0.48), P, rough=0.5)
    for x, y in COOLERS:
        box("coolerstand", x - 0.42, x + 0.42, y - 0.32, y + 0.32, ZR - 0.01, ZR + STAND, m["stone"], parent=P)
        roof_unit(P, x, y, ZR + STAND, body, m["dark"], flat)

    # 天窓: 立ち上がりと枠の上に、ガラスを 1 枚。冬もガラスは出したまま（下の部屋の熱で雪が残らない。雪を載せると暗い帯だけが残り、天窓に見えない）
    glass = bmat("t_skyglass", (0.13, 0.17, 0.20), P, rough=0.25)
    for x, y in SKYLIGHTS:
        a0, a1, b0, b1, z = x - SKY_W / 2, x + SKY_W / 2, y - SKY_D / 2, y + SKY_D / 2, ZR + SKY_H
        box("skycurb", a0, a1, b0, b1, ZR - 0.01, z, m["cap"], parent=P)
        box("skyglass", a0 + 0.2, a1 - 0.2, b0 + 0.2, b1 - 0.2, z - 0.1, z + 0.03, glass, parent=P)
    if winter:
        snow_cap("snowHouse", P, hx0 - 0.1, hx1 + 0.1, hy0 - 0.1, hy1 + 0.1, ZR + hh, 0.14, snow)
        for x, y in COOLERS:
            snow_cap("snowCooler", P, x - 0.5, x + 0.5, y - 0.4, y + 0.4, ZR + STAND + 0.79, 0.12, snow)
            flat.append(cyl("snowCoolerFan", x, y, ZR + STAND + 0.92, 0.27, 0.03, "z", m["dark"], verts=16, parent=P))   # 口が無いと灰色の三角に見える
    flat_shade_caps(flat)


# ---------- 配置 1〜3 の裏（-y）と左の横（-x） ----------
class BackKit:
    """量販店 3 種の裏の部品。面は '-y'（x に沿う。壁の位置 y0）と '-x'（y に沿う。壁の位置 x0）。d は壁から外への深さ。
    accent = 庇と戸の色、snow = 冬の雪の材質（夏は None）。細い物は 2px（0.4m）を目安に、それより細い線は 3px 以上の間を空ける"""

    def __init__(self, P, x0, y0, accent, dark, stone, winter):
        self.P, self.face = P, {"-y": y0, "-x": x0}
        self.accent, self.dark, self.stone = accent, dark, stone
        self.snow = snow_mat(P) if winter else None
        self.steel = bmat("k_steel", (0.075, 0.12, 0.13), P, rough=0.5, spec=0.4, noise=(3, 0.08))       # 外階段・通用口の戸
        self.tread = bmat("k_tread", (0.38, 0.40, 0.40), P, rough=0.7, noise=(3, 0.06))
        self.frame = bmat("k_frame", (0.60, 0.61, 0.60), P, rough=0.5)
        self.shut = bmat("k_shut", (0.52, 0.55, 0.56), P, rough=0.5, spec=0.4, noise=(2, 0.05), streak=(1.6, 0.10, True))
        self.groove = bmat("k_groove", (0.25, 0.27, 0.28), P, rough=0.7)
        self.duct = bmat("k_duct", (0.58, 0.60, 0.60), P, rough=0.5, spec=0.4, noise=(1.5, 0.05), streak=(1.2, 0.10, True))
        self.unit = bmat("k_unit", (0.62, 0.62, 0.58), P, rough=0.6, noise=(2, 0.05))
        self.guard = bmat("k_guard", (0.62, 0.40, 0.03), P, rough=0.6, noise=(4, 0.08))
        self.carton = [bmat(f"k_carton{i}", c, P, rough=0.9, noise=(4, 0.10)) for i, c in enumerate(((0.44, 0.28, 0.135), (0.33, 0.20, 0.09)))]
        self.crates = [bmat(f"k_crate{i}", c, P, rough=0.6, noise=(4, 0.08)) for i, c in enumerate(((0.55, 0.32, 0.035), (0.42, 0.07, 0.04), (0.05, 0.15, 0.30)))]
        self.bins = [bmat(f"k_bin{i}", c, P, rough=0.6, noise=(4, 0.08)) for i, c in enumerate(((0.05, 0.18, 0.09), (0.05, 0.13, 0.28)))]
        self.pane = mat("k_pane", (0.11, 0.16, 0.20), rough=0.2, spec=0.3)
        self.inside = mat("k_inside", (0.15, 0.12, 0.08), rough=0.9)

    def put(self, side, a0, a1, d0, d1, z0, z1, m, name, white=False):
        """箱。white: 冬は上に雪を載せる"""
        wbox(self.P, side, self.face[side], a0, a1, d0, d1, z0, z1, m, name=name)
        if white and self.snow:
            wbox(self.P, side, self.face[side], a0 + 0.04, a1 - 0.04, max(d0, 0.0) + 0.02, d1 - 0.04, z1, z1 + 0.1, self.snow, name="snowBack")

    def leaf(self, side, a, z, d=0.0, w=0.55, h=2.1, lit="warm"):
        """片開きの戸: 明るい枠・濃い戸・点くガラス"""
        self.put(side, a - w - 0.17, a + w + 0.17, d - 0.04, d + 0.06, z, z + h + 0.17, self.frame, "bframe")
        self.put(side, a - w, a + w, d - 0.04, d + 0.10, z, z + h, self.steel, "bdoor")
        self.put(side, a - w * 0.62, a + w * 0.62, d - 0.04, d + 0.13, z + h * 0.48, z + h * 0.86, light_mat(self.pane, lit), "bpane")

    def service(self, side, a, z=0.35):
        """通用口: 戸・庇・石段"""
        self.leaf(side, a, z)
        self.put(side, a - 1.05, a + 1.05, -0.02, 1.0, z + 2.55, z + 2.75, self.accent, "bcanopy", white=True)
        self.put(side, a - 0.95, a + 0.95, 0.0, 0.95, 0.0, z, self.stone, "bstep")

    def bay(self, bays, w, zd, zt, a0, a1, depth, canopy):
        """荷捌き（-y）: 台（高さ zd、奥行き depth）と緩衝材、巻き上げ戸（bays = ((中心, 開いた高さ), ...)、幅 w、上端 zt）、a0〜a1 に通した庇（下端 canopy）。
        開いた戸の下は中の灯りと荷が見える"""
        put, sd = self.put, "-y"
        put(sd, a0, a1, 0.0, depth, 0.0, zd - 0.02, self.stone, "bdock")
        put(sd, a0, a1, depth, depth + 0.09, zd - 0.32, zd, self.guard, "bdockedge")
        for c, up in bays:
            zo = zd + up
            if up:
                put(sd, c - w / 2, c + w / 2, -0.04, 0.03, zd, zo, light_mat(self.inside, "warm_bright"), "binside")
                put(sd, c - w * 0.40, c - w * 0.08, 0.03, 0.75, zd, zd + 0.95, self.carton[0], "bcarton")
                put(sd, c + w * 0.02, c + w * 0.30, 0.03, 0.55, zd, zd + 0.6, self.carton[1], "bcarton")
            put(sd, c - w / 2, c + w / 2, -0.04, 0.09, zo, zt, self.shut, "bshutter")
            z = zo + 0.5
            while z < zt - 0.25:
                put(sd, c - w / 2, c + w / 2, -0.04, 0.11, z, z + 0.14, self.groove, "bgroove")
                z += 0.62
            for e in (c - w / 2 - 0.22, c + w / 2):
                put(sd, e, e + 0.22, -0.04, 0.17, zd, zt, self.guard, "bjamb")
            put(sd, c - w / 2 - 0.22, c + w / 2 + 0.22, -0.04, 0.30, zt, zt + 0.32, self.frame, "bbox")
            for e in (c - w * 0.32, c + w * 0.32):
                put(sd, e - 0.2, e + 0.2, depth, depth + 0.24, 0.12, zd - 0.32, self.dark, "bbumper")
        put(sd, a0 - 0.1, a1 + 0.1, -0.02, depth - 0.1, canopy, canopy + 0.22, self.accent, "bcanopy", white=True)
        put(sd, a0 - 0.1, a1 + 0.1, depth - 0.1, depth, canopy - 0.12, canopy + 0.30, self.frame, "bcanopyedge")

    def stairs(self, y0, y1, zs, last_rail=1.05):
        """鉄の外階段（-x）: y0〜y1、階の床の高さ zs へ折り返して上る。両端に踊り場、踊り場ごとに点く戸"""
        P, sd, x0, put = self.P, "-x", self.face["-x"], self.put
        ln, do = 1.35, 1.3
        ends = ((y0, y0 + ln), (y1 - ln, y1))
        xo, prev_z, prev, tops = x0 - do, 0.0, 1, {}
        for i, z in enumerate(zs):
            e = 1 - prev
            ya, yb = (ends[1][0], ends[0][1]) if e == 0 else (ends[0][1], ends[1][0])
            slab("bflight", xo + 0.10, x0 - 0.12, ya, yb, prev_z, z, 0.2, self.tread, P)
            slab("bstringer", xo, xo + 0.11, ya, yb, prev_z, z, 0.36, self.steel, P)
            slab("bhandrail", xo, xo + 0.11, ya, yb, prev_z + 1.05, z + 1.05, 0.15, self.steel, P)
            l0, l1 = ends[e]
            put(sd, l0, l1, 0.0, do - 0.1, z - 0.14, z + 0.02, self.tread, "blanding", white=True)
            put(sd, l0, l1, do - 0.1, do, z - 0.24, z + 0.06, self.steel, "blandedge")
            put(sd, l0, l1, do - 0.1, do, z + 0.96, z + 1.12, self.steel, "blandrail")
            s0 = l0 if e == 0 else l1 - 0.1
            for zz, h in ((z - 0.24, 0.3), (z + 0.96, 0.16)):
                put(sd, s0, s0 + 0.1, 0.0, do - 0.1, zz, zz + h, self.steel, "blandside")
            self.leaf(sd, (l0 + l1) / 2, z + 0.03, w=0.42, h=2.0, lit="warm" if i % 2 == 0 else "warm_dim")
            tops[e] = z
            prev_z, prev = z, e
        for e, z in tops.items():
            u = y0 if e == 0 else y1 - 0.15
            put(sd, u, u + 0.15, do - 0.13, do + 0.02, 0.0, z + 1.1, self.steel, "bpost")

    def acs(self, side, a, zs, pipe_top, w=1.25):
        """壁の腕に載せた室外機の縦の列と、脇を通る冷媒の管"""
        for z in zs:
            self.put(side, a - w / 2 - 0.05, a + w / 2 + 0.05, 0.0, 0.85, z - 0.14, z, self.steel, "bbracket")
            self.put(side, a - w / 2, a + w / 2, 0.12, 0.80, z, z + 1.05, self.unit, "bac", white=True)
            self.put(side, a - 0.36, a + 0.28, 0.80, 0.83, z + 0.2, z + 0.84, self.dark, "bacfan")
        self.put(side, a + w / 2 + 0.12, a + w / 2 + 0.36, 0.02, 0.24, zs[0], pipe_top, self.duct, "bpipe")

    def riser(self, side, a, z0, z1, w=0.85, d=0.7):
        """太い排気ダクト: 下に送風機の箱、継ぎ目の帯、上で外へ向く口"""
        self.put(side, a - w / 2, a + w / 2, 0.0, d, z0 + 0.8, z1, self.duct, "bduct", white=True)
        self.put(side, a - w / 2 - 0.2, a + w / 2 + 0.2, 0.0, d + 0.2, z0, z0 + 0.95, self.unit, "bfanbox")
        z = z0 + 2.3
        while z < z1 - 0.8:
            self.put(side, a - w / 2 - 0.1, a + w / 2 + 0.1, 0.0, d + 0.08, z, z + 0.17, self.groove, "bflange")
            z += 1.8
        self.put(side, a - w / 2 + 0.12, a + w / 2 - 0.12, d, d + 0.03, z1 - 0.65, z1 - 0.15, self.dark, "bmouth")

    def trash(self, side, a, count=3):
        """ふた付きのごみ箱の列"""
        for k in range(count):
            e = a + 1.12 * k
            self.put(side, e, e + 0.96, 0.35, 1.25, 0.12, 1.1, self.bins[k % 2], "bbin")
            self.put(side, e - 0.04, e + 1.0, 0.30, 1.32, 1.1, 1.26, self.tread, "bbinlid", white=True)

    def boxes(self, side, a, d=0.2):
        """積んだ段ボールと、色の付いた通い箱（幅 1.9m）"""
        for a0, w, z0, h, m in ((0.0, 0.9, 0.0, 0.75, self.carton[0]), (0.1, 0.7, 0.75, 0.6, self.carton[1])):
            self.put(side, a + a0, a + a0 + w, d, d + 0.8, z0, z0 + h, m, "bcarton", white=z0 > 0)
        for k, m in enumerate(self.crates):
            self.put(side, a + 1.05, a + 1.9, d, d + 0.75, 0.42 * k, 0.42 * k + 0.40, m, "bcrate", white=k == 2)

    def vending(self, side, a, colors):
        """自動販売機: 色の胴と、点く見本の窓・取り出し口（1 台 1.15m）"""
        for k, m in enumerate(colors):
            e = a + 1.3 * k
            self.put(side, e, e + 1.15, 0.1, 0.85, 0.08, 2.05, m, "bvend", white=True)
            self.put(side, e + 0.16, e + 0.99, 0.85, 0.88, 1.0, 1.85, light_mat(self.frame, "warm"), "bvendwin")
            self.put(side, e + 0.2, e + 0.95, 0.85, 0.88, 0.3, 0.6, self.dark, "bvendslot")


def back(P, x0, y0, winter, m):
    """量販店の裏。窓の乱数は自分の物を使う（配置 0 の窓の引き順を変えない）"""
    k = BackKit(P, x0, y0, m["red"], m["dark"], m["stone"], winter)
    rnd = random.Random(1432)
    for side, cols in BACK_COLS.items():
        for fl in (1, 2, 3):
            if side == "-x" and fl == 3:
                continue                    # 壁の看板の所
            for i, a in enumerate(cols):
                lit = BACK_LIT.get((side, fl, i))
                g = m["pal"][rnd.randrange(4)]
                bl = m["blind"] if rnd.random() < 0.35 and not lit else None
                zb = 0.4 + fl * FLOOR + 1.1
                before = set(P.children)
                window_alu(P, side, k.face[side], a, zb, WIN_W, WIN_H, m["alu"], g[0], g[1], m["sill"], blind=bl, blind_h=rnd.choice((0.4, 0.6)))
                if lit:
                    light_window(P, before, side, a, zb, WIN_W, WIN_H, "open", {c: lit for c in g})

    # 裏: 荷捌き・通用口・ごみ箱
    k.bay(((-6.3, 0.0), (-2.6, 1.35)), 2.9, 0.9, 3.35, -8.3, -0.7, 1.5, 3.85)
    k.service("-y", 1.0)
    k.boxes("-y", 2.6)
    k.trash("-y", 5.6)
    # 室外機の列・排気ダクト・階段室（壁より 0.4m 出た縦の帯に、踊り場の小窓）
    k.acs("-y", 2.55, (4.5, 7.9, 11.3), H - 0.3)
    k.riser("-y", 4.75, 3.7, TOP - 0.5)       # 上端は縁より下（越えると、配置 1 で屋上の奥に切れ端だけが浮く）
    k.put("-y", 6.2, 9.2, -0.02, 0.4, 3.3, H - 0.35, m["band"], "bcore", white=True)
    for j, z in enumerate((4.3, 6.2, 8.1, 10.0, 11.7)):
        k.put("-y", 6.95, 8.45, 0.3, 0.46, z - 0.12, z + 1.12, k.frame, "bwinframe")
        k.put("-y", 7.08, 8.32, 0.3, 0.50, z, z + 1.0, light_mat(k.pane, "warm" if j in (1, 2, 4) else "warm_dim"), "bwin")
    wall_pipe(P, "-y", y0, 9.6, 0.25, H - 0.5, m["gut"])

    # 左の横: 外階段・通用口・自動販売機・黄色い壁の看板（表の看板と同じ印）
    k.stairs(-4.6, 1.1, [0.4 + fl * FLOOR for fl in (1, 2, 3)])
    k.boxes("-x", -2.4)
    k.service("-x", 2.1)
    k.vending("-x", 3.3, (m["red"], k.crates[2]))
    k.put("-x", 1.75, 5.6, -0.02, 0.3, 10.7, 13.1, m["yellow"], "sign")
    k.put("-x", 2.1, 5.25, 0.3, 0.33, 11.05, 12.75, m["red"], "signband")
    flat_shade_caps([cyl("mark", x0 - 0.35, 3.675, 11.9, 0.55, 0.06, "x", m["yellow"], parent=P)])

    # 屋上の看板塔の裏の面
    tx0, tx1, ty0, ty1 = TOWER
    wbox(P, "-y", ty0, tx0 + 0.5, tx1 - 0.5, 0.0, 0.03, 14.7, 16.1, m["red"], name="towerband")
    wbox(P, "-x", tx0, ty0 + 0.25, ty1 - 0.25, 0.0, 0.03, 14.7, 16.1, m["red"], name="towerband")
    cyl("mark", (tx0 + tx1) / 2, ty0 - 0.04, 15.4, 0.5, 0.06, "y", m["yellow"], parent=P)
