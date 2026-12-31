"""街の建物 37 種の足元（影と敷地）の Blender モデル。MIT License。#1010。

render_buildings.py が、建物の絵とは別に描かせて、建物の後ろに重ねる（建物の画素は変わらない）。変種は次の 3 つ。
- ref: 何も無い灰色の地面。
- <建物>_shadow_<季節>: 同じ灰色の地面に、建物と敷地の物の影だけを落とした絵（物はカメラに写さない）。ref との明るさの比が影の濃さ。
- <建物>_site_<季節>: 敷地の物だけ（背景は透明）。建物はカメラに写さず、敷地の上に影を落とす。
向きの番号のある建物（TURNED。#1051）は <建物>_<番号>_shadow_<季節>・<建物>_<番号>_site_<季節> も持ち、敷地も建物と一緒に回す（回し方は turns.py）。
建物ごとの敷地は下の関数と site_*.py（座標は升の中心が原点。正面は +y = 画面の左下）。部品と決まりは parts_ground.py、決めたことは docs/buildings.md の「影と敷地」。
"""
import importlib.util
import os

import bpy

import site_house_era
import site_house_prewar
import site_old
import site_shop_era
import site_works_prewar as works
import turns
from common import box, mat
from parts_corner import outset, poly
from parts_ground import EDGE, H, Site
from site_apartment import apartment_tile_corner, apartment_tile_yard
from site_apartment_2 import apartment_corner, apartment_gable_corner, apartment_gable_yard, apartment_yard
from site_house_wide import house_wide_corner, house_wide_yard
from site_workshop import workshop_corner, workshop_yard

HERE = os.path.dirname(os.path.abspath(__file__))
CELL = 256
ORIGIN_Y = 192
SEASONS = ("summer", "winter")
IN = EDGE - 0.02   # 縁石の内側の舗装の端。縁石の側面と同じ平面にしない


# ---------- 住宅 ----------
def house_small(s):
    """小さな戸建て: 玄関の前の踏み石 1 枚と、脇の短い花の列（#1475。升の端まで伸ばすと、並んだときに同じ線がくり返す）。奥にだけ低い生け垣"""
    r, dx = (-4.5, 4.5, -2.972, 4.028), -2.7
    s.ring("conc", r, 0.75, 0.05)                                        # 犬走り
    s.box("soil", dx + 1.25, r[1] + 1.2, r[3], r[3] + 1.25, 0.07)        # 正面の窓の下と妻の、植え込みの土
    s.box("soil", r[1], r[1] + 1.2, r[2] + 2.6, r[3], 0.07)
    s.box("slab", dx - 1.05, dx + 1.05, r[3], r[3] + 1.35, 0.06)
    s.steps(dx, r[3] + 1.6, r[3] + 2.7)
    s.flowers(dx - 2.4, dx - 1.1, r[3] + 0.8, r[3] + 3.6, 3)
    s.box("gravel", dx + 0.95, 1.6, r[3] + 1.25, 7.6, 0.04)              # 庭先
    s.bench(0.6, 6.7)
    s.hedge(-6.0, 7.0, -EDGE, -EDGE + 1.1, 0.7)
    # 木は番号ごとに、建物の画素とも升の上の辺とも重ならない所（番号 0 の所のまま回すと、3 で建物に、2 で升の端に切られる）
    s.tree(*((10.0, -1.6), (3.5, 10.0), (-10.0, 1.6), (10.0, -8.0))[s.layout], 4.2, 1.6, 22)
    for x, y in ((8.6, 6.4), (10.2, 7.4), (9.4, 8.6)):
        s.bush(x, y, 0.7, 0.8)


def house_small_yard(s):
    """小さな戸建ての裏（番号 1〜3 だけ）: 掃き出し窓の前の砂利の庭と、奥の生け垣の前の菜園。勝手口の前の石と踏み石"""
    r = (-4.5, 4.5, -2.972, 4.028)
    s.box("gravel", -6.0, 7.0, -EDGE + 0.9, r[2] - 0.75, 0.04)           # 奥の生け垣の足元まで
    s.box("soil", r[0] - 0.05, -0.75, r[2] - 1.2, r[2], 0.07)            # 裏の窓の下の植え込み
    s.box("soil", -5.6, -0.6, -11.0, -6.4, 0.08)                         # 菜園（低い葉の列）
    for i in range(12):
        s.bush(-4.9 + 1.2 * (i % 4), -10.1 + 1.4 * (i // 4), 0.4, 0.42, i // 4)
    s.steps(2.25, -10.2, -5.0, w=1.3)
    s.bench(5.3, -8.6)
    ad = 0.528 - 1.3                                                     # -x の勝手口
    s.box("slab", r[0] - 1.35, r[0], ad - 0.8, ad + 0.8, 0.06)
    s.box("soil", r[0] - 1.2, r[0], ad + 1.0, r[3], 0.07)


def house_small_corner(s):
    """角の戸建て（番号 4〜7。番号 4 の向き）: 玄関から升の角へ踏み石、窓の下の植え込み、花の列と庭先は番号 0 と同じ部品。裏は砂利の庭と菜園"""
    m = load("house_small")
    e, o, c, yard = m.CE, m.CO, m.CCUT, m.CN
    poly("site_conc", outset([(o, o), (e, o), (e, c), (c, e), (o, e)], 0.75), 0.0, 0.05, s.m["conc"], s.P)
    s.box("soil", o, c - 0.35, e, e + 1.25, 0.07)                        # 窓の下の植え込み
    ad = m.CBAYS[m.CDOOR]                                                # +x の勝手口
    s.box("soil", e, e + 1.25, o, ad - 0.95, 0.07)
    s.box("soil", e, e + 1.25, ad + 1.75, c - 0.35, 0.07)
    s.box("slab", e, e + 1.35, ad - 0.8, ad + 0.8, 0.06)
    for x in (e + 1.6, e + 3.12, e + 4.64, e + 6.16):
        s.box("slab", x, x + 1.0, ad - 0.65, ad + 0.65, 0.05)
    s.box("soil", o - 1.2, o, m.CBACK + 1.0, e, 0.07)                    # 妻の植え込み
    s.box("soil", yard + 0.1, e, o - 1.2, o, 0.07)
    s.box("slab", o - 1.35, o, m.CBACK - 0.8, m.CBACK + 0.8, 0.06)
    # 玄関から升の角へ、対角線に沿う踏み石（幅 1.5m）。初めの 1 枚は玄関の前の石
    q0, r2 = m.CJ * 2 ** 0.5 + m.CHALF, 2 ** 0.5
    for d0, d1, w in ((0.2, 1.75, 1.1), *((2.0 + 1.52 * k, 3.0 + 1.52 * k, 0.75) for k in range(5))):
        t0, t1 = q0 + d0, q0 + d1
        poly("site_slab", [((t + v) / r2, (t - v) / r2) for t, v in ((t0, -w), (t0, w), (t1, w), (t1, -w))], 0.0, 0.062, s.m["slab"], s.P)
    s.box("gravel", o, 1.4, e + 1.25, 7.9, 0.04)                         # 庭先
    s.bench(-3.0, 7.0)
    s.flowers(e + 2.0, 11.6, ad + 1.0, ad + 2.3, 3)                      # 勝手口の踏み石に沿う花の列
    # 裏の庭: 砂利と木の下の土。外の 2 辺の低い生け垣は、砂利の縁に付ける（芝の上に離すと、浮いて見える）
    g = -7.7                                                             # これより奥だと、番号 4 で屋根の谷の上に生け垣の角が出る
    s.box("gravel", g, yard - 0.1, g, yard - 0.1, 0.06)
    s.box("soil", -6.5, -4.3, -6.5, -4.3, 0.085)
    s.tree(-5.4, -5.4, 1.7, 0.85, 22)                                    # これより高い・奥だと、番号 4 で屋根の谷の上に葉の先が出る
    s.box("soil", g + 0.25, g + 1.85, -4.1, yard - 0.4, 0.085)           # 菜園（低い葉の列。番号 1〜3 と同じ）
    for i in range(4):
        s.bush(g + 0.65 + 0.8 * (i % 2), -3.5 + 1.1 * (i // 2), 0.38, 0.42, i % 2)
    s.bench(-3.0, -6.6)
    s.hedge(g - 0.95, g + 0.1, g - 0.95, yard, 0.7)
    s.hedge(g + 0.1, yard, g - 0.95, g + 0.1, 0.7)


def house_wide(s):
    """やや大きな戸建て: 右の脇に砂利の駐車場所、玄関の前に短いコンクリートの道、低い木の植え込み"""
    r = (-6.0, 6.0, -4.5, 4.5)
    s.ring("conc", r, 0.75, 0.05)
    for x0, x1 in ((r[0], -1.3), (1.3, r[1] + 1.1)):
        s.box("soil", x0, x1, r[3], r[3] + 1.2, 0.07)
    s.box("soil", r[1], r[1] + 1.1, 1.0, r[3], 0.07)
    s.box("conc", -1.0, 1.0, r[3], r[3] + 2.7, 0.06)                     # 玄関の前だけの道（#1475）
    s.box("gravel", 7.7, 11.5, -1.6, H, 0.05)                            # 駐車場所（車 1 台と、道への出入り）
    s.kerb((7.4, 11.8, -1.9, H), 0.32, 0.12, gaps=(("+y", 7.0, 12.0),))
    s.box("slab", 8.3, 10.9, -0.7, -0.35, 0.16)                          # 車止め
    for i, (x, y, q) in enumerate(((-9.6, 7.0, 0.9), (-8.2, 8.0, 0.75), (-9.4, 8.9, 0.7), (4.6, 9.6, 0.7), (3.4, 10.4, 0.6))):
        s.bush(x, y, q, q * 1.15, i)
    if not s.layout:   # 番号 1〜7 の木は建物のモデル側にある
        s.tree(-9.8, -1.0, 4.4, 1.7, 31)


def row_house(s):
    """長屋: 玄関ごとの踏み石 1 枚と、窓の下の細い植え込み"""
    r = (-10.0, 10.0, -4.5, 4.5)
    s.ring("conc", r, 0.7, 0.05)
    for k in range(3):
        ad = r[0] + 20.0 / 6 * (2 * k + 0.5)
        s.box("slab", ad - 1.0, ad + 1.0, r[3], r[3] + 1.4, 0.06)
        s.steps(ad, r[3] + 1.7, r[3] + 2.8, w=1.4)
        s.box("soil", ad + 1.2, min(ad + 5.45, r[1] + 0.3), r[3] + 0.05, r[3] + 1.3, 0.07)
        s.box("kerb", ad + 1.2, min(ad + 5.45, r[1] + 0.3), r[3] + 1.3, r[3] + 1.6, 0.13)
    s.box("soil", r[1], r[1] + 1.15, -4.2, 1.0, 0.07)


def row_house_yard(s):
    """長屋の裏（番号 1〜3 だけ。番号 0 では建物の後ろ）: 戸ごとに分けた小さな庭。勝手口の前の石と踏み石、低い生け垣"""
    r = (-10.0, 10.0, -4.5, 4.5)
    w = 20.0 / 6
    s.box("soil", r[0] - 1.15, r[0], -2.2, 4.2, 0.07)                    # 裏側の妻の植え込み
    for k in range(3):
        x0 = r[0] + 2 * w * k
        ab = x0 + 1.5 * w                                                # 勝手口
        s.box("slab", ab - 0.8, ab + 0.8, r[2] - 1.3, r[2], 0.06)
        s.steps(ab, -8.9, -5.9, w=1.2)
        s.box("soil", x0 + 0.45, x0 + 2.6, r[2] - 1.15, r[2] - 0.05, 0.07)
    s.box("gravel", r[0] + 0.3, -w - 0.5, -10.9, -5.9, 0.04)
    s.box("gravel", w + 0.5, r[1] - 0.3, -10.9, -5.9, 0.04)
    s.box("soil", -w + 0.8, 0.6, -10.7, -6.7, 0.08)                       # 中の戸は菜園（低い葉の列。花の色は置かない）
    for i in range(12):
        s.bush(-w + 1.3 + 0.95 * (i % 3), -10.2 + (i // 3), 0.36, 0.4, i // 3)
    s.bench(-8.3, -8.6)
    for i, (x, y) in enumerate(((4.7, -9.6), (5.7, -8.6), (4.8, -7.8))):
        s.bush(x, y, 0.6, 0.7, i)
    for x in (-w, w):
        s.hedge(x - 0.4, x + 0.4, -10.9, -6.9, 0.65)
    s.hedge(-10.3, 10.3, -EDGE + 0.2, -EDGE + 1.1, 0.7)


def row_house_corner(s):
    """角の長屋（番号 4〜7。番号 4 の向き）: 角の戸から升の角へ石の道、+y・+x の戸の前と窓の下は番号 0 と同じ。裏は砂利の中庭"""
    m = load("row_house")
    e, o, c, yard = m.CE, m.CO, m.CCUT, m.CN

    def both(mt, x0, x1, y0, y1, z):
        """(x, y) と、x と y を入れ替えた所の 2 つに置く"""
        s.box(mt, x0, x1, y0, y1, z)
        s.box(mt, y0, y1, x0, x1, z)

    poly("site_conc", outset([(o, o), (e, o), (e, c), (c, e), (o, e)], 0.7), 0.0, 0.05, s.m["conc"], s.P)
    ad = m.CBAYS[m.CDOOR]
    both("slab", ad - 1.0, ad + 1.0, e, e + 1.4, 0.06)
    for y in (e + 1.7, e + 3.22):
        both("slab", ad - 0.7, ad + 0.7, y, y + 1.0, 0.055)
    for a0, a1 in ((o, ad - 1.2), (ad + 1.2, c - 0.3)):                  # 窓の下の植え込みと縁石
        both("soil", a0, a1, e + 0.05, e + 1.3, 0.07)
        both("kerb", a0, a1, e + 1.3, e + 1.6, 0.13)
    both("soil", yard + 0.8, e - 0.8, o - 1.15, o, 0.07)                 # 妻の植え込み
    # 角の戸の道: 対角線に沿う幅 2.7m。端は升の 2 辺に接する
    q, b, k, g = m.CJ + (m.CHALF + 0.3) / 2 ** 0.5, 1.35 / 2 ** 0.5, H - 2.2, H - 1.85 * 2 ** 0.5
    poly("site_path", [(q - b, q + b), (k - 2 * b, k), (g, H), (H, H), (H, g), (k, k - 2 * b), (q + b, q - b)], 0.0, 0.065, s.m["slab"], s.P)
    # 中庭: 砂利と、木の下の土、勝手口の前の石、ベンチ。外の 2 辺の低い生け垣は、舗装の縁に付ける（芝の上に離すと、浮いて見える）
    s.box("gravel", o, yard - 1.4, o, yard - 1.4, 0.06)
    s.box("soil", o + 0.2, o + 2.7, o + 0.2, o + 2.7, 0.085)
    a = m.CYARD[0]
    both("slab", a - 0.8, a + 0.8, yard - 1.4, yard, 0.06)
    s.bench(-3.6, -7.0)
    s.hedge(o - 1.6, o - 0.65, o - 1.6, yard - 0.3, 0.7)
    s.hedge(o - 0.65, yard - 0.3, o - 1.6, o - 0.65, 0.7)


def apartment(s):
    """集合住宅: 前庭の舗装・植え込み・ベンチ。脇と裏は通路"""
    r = (-11.0, 11.0, -6.0, 6.0)
    ea = -11 + 22 / 6 * 3.5
    s.ring("pave", r, (IN - 11.0, IN - 11.0, 1.58, 0.4), 0.04)
    s.box("pave", -IN, IN, r[3] + 0.4, IN, 0.045)
    for x0, x1 in ((r[0], ea - 1.7), (ea + 1.7, r[1])):                  # 窓の下の土
        s.box("soil", x0, x1, r[3], r[3] + 1.35, 0.07)
        s.box("kerb", x0, x1, r[3] + 1.35, r[3] + 1.69, 0.13)
    s.box("walk", ea - 1.7, ea + 1.7, r[3], H, 0.065)
    s.kerb((-EDGE, EDGE, -7.6, EDGE), gaps=(("+y", ea - 1.7, ea + 1.7),))
    s.planter(-11.9, ea - 2.1, 10.2, 12.2, z=0.2)
    s.planter(ea + 2.1, 11.9, 10.2, 12.2, z=0.2)
    s.bench(-6.0, 9.4)
    s.bench(7.4, 9.4)


# ---------- 商業・役場 ----------
def shop(s):
    """商店: 店の前の、狭い歩道のような舗装。鉢の植え込みを両脇に"""
    r = (-5.5, 5.5, -4.0, 4.0)
    s.ring("conc", r, 0.7, 0.05)
    s.box("pave", -6.6, 6.6, r[3], 8.0, 0.06)
    s.box("kerb", -6.6, 6.6, 8.0, 8.34, 0.12)
    s.box("walk", -3.2, -0.6, r[3], H, 0.13)                             # 入口から道まで
    for x in (-5.3, 4.6):
        s.planter(x - 0.95, x + 0.95, 6.3, 7.7, z=0.35)
    s.bench(1.6, 7.1)


def shop_yard(s):
    """商店の裏（番号 1〜3 だけ）: 搬入口の前の土間と重ねたパレット、外階段の上り口から店の前へ続く通路、奥の低い生け垣"""
    r = (-5.5, 5.5, -4.0, 4.0)
    s.box("yard", -6.2, 6.2, -9.2, r[2] - 0.6, 0.045)
    s.kerb((-8.54, 6.54, -9.54, r[2] - 0.7), 0.34, 0.12, gaps=(("+y", -8.54, 6.54),))
    s.box("pave", -8.2, -6.2, -9.2, 8.0, 0.055)                          # 横の通路（店の前の舗装につなぐ）
    s.box("kerb", -8.54, -8.2, r[2] - 1.04, 8.34, 0.12)
    s.box("kerb", -8.2, -6.6, 8.0, 8.34, 0.12)
    s.pallets(5.2, -8.2, 3)
    s.pallets(3.7, -8.3, 2)
    s.hedge(-8.4, 1.4, -10.7, -9.7, 0.7)


def back_edge(s, y):
    """裏の舗装の端: 裏が見えない番号 0 は y まで、番号 1〜3 は敷地の端まで（裏の荷捌き場）"""
    return -EDGE if s.layout in (1, 2, 3) else y


def store(s):
    """量販店: 店の前いっぱいの舗装と、道に沿った植え込み"""
    r = (-10.0, 10.0, -6.0, 6.0)
    s.box("pave", -IN, IN, back_edge(s, -8.0) + 0.02, IN, 0.04)
    s.box("walk", -2.6, 2.6, r[3], H, 0.065)
    s.kerb((-EDGE, EDGE, back_edge(s, -8.0), EDGE), gaps=(("+y", -2.6, 2.6),))
    s.planter(-11.7, -3.4, 10.0, 11.9, 0.5)
    s.planter(3.4, 11.7, 10.0, 11.9, 0.5, seed=8)
    s.bench(-6.6, 9.1)
    s.bench(6.6, 9.1)


def office(s):
    """事務所: 四方の舗装と、手前・左右の植え込み。建物の際は石の縁"""
    r = (-8.0, 8.0, -7.0, 7.0)
    s.box("pave", -IN, IN, -IN, IN, 0.04)
    s.box("conc", r[0] - 1.05, r[1] + 1.05, r[2] - 1.05, r[3] + 1.05, 0.10)
    s.ring("kerb", (r[0] - 1.05, r[1] + 1.05, r[2] - 1.05, r[3] + 1.05), 0.2, 0.09)
    s.box("walk", -2.9, 2.9, r[3], H, 0.125)
    s.kerb((-EDGE, EDGE, -EDGE, EDGE), gaps=(("+y", -2.9, 2.9),))
    s.planter(-11.6, -3.7, 9.8, 11.9, 0.6)
    s.planter(3.7, 11.6, 9.8, 11.9, 0.6)
    s.planter(10.0, 11.9, -10.0, 7.0)
    s.planter(-11.9, -10.0, -10.0, 7.0)
    s.bench(-6.2, 9.2)
    s.bench(6.2, 9.2)


def office_yard(s):
    """事務所の裏（番号 1〜3 だけ）: 巻き上げ戸の前の荷捌き場と白い線、重ねたパレット"""
    s.box("yard", -9.0, 0.6, -EDGE + 0.36, -8.3, 0.05)
    for x in (-7.9, -4.0, -0.1):
        s.box("line", x - 0.14, x + 0.14, -11.7, -8.9, 0.062)
    s.pallets(2.2, -10.9, 3)
    s.pallets(3.8, -11.0, 2)


def _hall_front(s, ea, hw):
    """役場の前庭（3 段とも）: 石畳。ポーチの階段から道へ広い道（中心 ea・半分の幅 hw）、両脇に花壇"""
    s.box("pave", -IN, IN, back_edge(s, -9.4) + 0.02, IN, 0.04)
    s.box("walk", ea - hw, ea + hw, 8.0, H, 0.065)
    s.kerb((-EDGE, EDGE, back_edge(s, -9.4), EDGE), gaps=(("+y", ea - hw, ea + hw),) + ((("-y", -2.1, 2.1),) if s.layout else ()))
    s.planter(-11.8, ea - (hw + 0.6), 10.0, 11.9, 0.6, seed=3)
    s.planter(ea + (hw + 0.6), 11.8, 10.0, 11.9, 0.6, seed=4)


def _hall_yard(s, inner, bench):
    """役場の裏庭（番号 1〜3 だけ。3 段とも）: 裏の玄関から道へ石の道、両側に対称の花壇（|x| = inner から。低い木の手前に花）とベンチ（y = bench）"""
    s.box("walk", -2.1, 2.1, -H, -9.0, 0.065)
    for j, (x0, x1) in enumerate(((-11.7, -inner), (inner, 11.7))):
        s.kerb((x0, x1, -11.9, -10.0), 0.3, 0.3)
        s.box("soil", x0 + 0.25, x1 - 0.25, -11.65, -10.25, 0.2)
        s.hedge(x0 + 0.4, x1 - 0.4, -11.0, -10.2, 0.75)
        if not s.winter:
            s.flowers(x0 + 0.4, x1 - 0.4, -11.65, -11.05, 31 + j)
        s.bench((x0 + x1) / 2, bench)


def townhall(s):
    """役場"""
    _hall_front(s, -11 + 22 / 6 * 3.5, 3.3)


def townhall_yard(s):
    _hall_yard(s, 3.0, -9.2)


def townhall_2(s):
    """役場の段 2（玄関の位置はモデルの SITE）"""
    _hall_front(s, *load("townhall_2").SITE)


def townhall_3(s):
    """役場の段 3"""
    _hall_front(s, *load("townhall_3").SITE)


def townhall_2_yard(s):
    _hall_yard(s, 4.1, -9.2)


def townhall_3_yard(s):
    _hall_yard(s, 4.1, -9.5)


# ---------- 工業 ----------
def workshop(s):
    """町工場: 搬入口の前だけコンクリートの土間、残りは砂利。脇に重ねたパレット"""
    r = (-6.5, 6.5, -5.0, 5.0)
    s.ring("conc", r, 0.6, 0.05)
    s.box("gravel", 0.4, 9.6, r[3] + 0.5, 9.6, 0.04)
    s.box("gravel", r[1] + 0.5, 9.6, -3.6, r[3] + 0.5, 0.04)
    s.box("yard", -5.8, 0.4, r[3], H, 0.06)
    s.pallets(5.6, 8.3, 2)
    s.pallets(8.5, 5.6, 4)
    s.pallets(8.5, 4.1, 3)
    s.bush(-7.9, 6.2, 0.7, 0.8)
    s.bush(-8.6, 7.4, 0.55, 0.6)


def warehouse(s):
    """倉庫: 巻き上げ戸の前いっぱいの荷捌き場（トラックが着ける）。戸の間に白い線。植え込みは置かない"""
    r = (-11.0, 11.0, -7.0, 7.0)
    s.ring("conc", r, (IN - 11.0, IN - 11.0, 1.2, 0.3), 0.04)
    s.box("yard", -EDGE, EDGE, r[3], EDGE, 0.05)
    s.box("yard", -9.8, 9.8, EDGE, H, 0.05)
    for x in (-9.6, -11 / 3, 11 / 3, 9.6):
        s.box("line", x - 0.13, x + 0.13, 8.2, 12.0, 0.062)
    s.pallets(11.5, 9.4, 2, 1.1)


def factory(s):
    """工場: 搬入口の前の構内のコンクリートと、窓の前の緑地の帯（工場の植え込み）"""
    r = (-11.0, 11.0, -8.0, 8.0)
    s.ring("conc", r, (IN - 11.0, IN - 11.0, 1.2, 0.3), 0.04)
    s.box("yard", -EDGE, EDGE, r[3], EDGE, 0.05)
    s.box("yard", -10.6, -3.4, EDGE, H, 0.05)
    s.planter(-2.2, 11.9, 10.4, 12.1, z=0.22)
    s.pallets(-2.9, 9.4, 2, 1.1)


def warehouse_yard(s):
    """倉庫の裏（番号 1〜3 だけ）: 荷受けの台の前いっぱいの荷捌き場と白い線、重ねたパレット"""
    s.box("yard", -EDGE, EDGE, -EDGE, -7.0, 0.05)
    s.box("yard", -9.4, -0.3, -H, -EDGE, 0.05)
    for x in (-9.2, -4.85, -0.5):
        s.box("line", x - 0.15, x + 0.15, -12.0, -9.0, 0.062)
    s.pallets(1.2, -11.3, 4)
    s.pallets(2.7, -11.4, 2)


def factory_yard(s):
    """工場の裏（番号 1〜3 だけ）: 搬出口の前の構内のコンクリートと白い線、重ねたパレット"""
    s.box("yard", -EDGE, EDGE, -EDGE, -8.0, 0.05)
    s.box("yard", 1.0, 10.1, -H, -EDGE, 0.05)
    for x in (1.1, 5.5, 9.9):
        s.box("line", x - 0.15, x + 0.15, -12.0, -9.9, 0.062)
    s.pallets(11.4, -9.0, 4, 1.1)
    s.pallets(11.4, -10.6, 2, 1.1)


# ---------- 2 つめの絵（#1025）。建物の寸法はモデル（load）から読む ----------
def apartment_tile(s):
    """タイル張りの集合住宅: 廊下の前の植え込みの帯、塔の玄関から道への道、左に駐輪場、道沿いの植え込み、右に木の庭"""
    m = load("apartment_tile")
    s.box("pave", -IN, IN, -8.6, IN, 0.04)
    s.box("soil", m.X0, m.TX0 - 0.1, m.Y1, m.Y1 + 1.5, 0.07)
    s.box("kerb", m.X0, m.TX0 - 0.1, m.Y1 + 1.5, m.Y1 + 1.84, 0.13)
    s.box("walk", m.TC - 1.9, m.TC + 1.9, m.TY1, H, 0.065)
    s.kerb((-EDGE, EDGE, -8.62, EDGE), gaps=(("+y", m.TC - 1.9, m.TC + 1.9),))
    s.box("soil", m.TX1 + 0.6, 11.9, m.Y1, 11.9, 0.07)
    s.planter(-11.9, m.TC - 2.4, 10.3, 12.2, z=0.2)
    for k in range(6):                                                   # 駐輪場の白い枠
        x = -10.4 + 1.5 * k
        s.box("line", x - 0.17, x + 0.17, 6.0, 8.2, 0.052)
    s.bench(-0.9, 8.6)
    for i, (x, y) in enumerate(((7.2, 10.9), (8.6, 11.1), (10.1, 10.9), (11.2, 9.8))):
        s.bush(x, y, 0.75, 0.85, i)


def apartment_gable(s):
    """切妻の集合住宅: 棟の形に沿った舗装、玄関から道への道、雁行の角に土の庭（木・低い植え込み・ベンチ）"""
    m = load("apartment_gable")
    s.box("pave", -IN, IN, -10.6, IN, 0.04)
    s.kerb((-EDGE, EDGE, -10.62, EDGE), gaps=(("+y", m.SC - 1.7, m.SC + 1.7),))
    s.box("walk", m.SC - 1.7, m.SC + 1.7, m.SY, H, 0.065)
    for x0, x1 in ((-10.4, m.SC - 1.75), (m.SC + 1.75, 5.0)):
        s.box("soil", x0, x1, 8.4, 9.75, 0.07)
        s.box("kerb", x0, x1, 9.75, 10.05, 0.13)
    s.planter(-11.9, m.SC - 2.2, 10.7, 12.2, z=0.2)
    s.planter(m.SC + 2.2, 6.4, 10.7, 12.2, z=0.2)
    s.box("soil", 7.4, 11.9, 3.0, 11.9, 0.07)
    s.planter(10.0, 11.9, -2.9, 2.2, z=0.2)
    s.bench(8.7, 9.3)
    for i, (x, y) in enumerate(((8.1, 11.0), (9.5, 11.2), (10.9, 11.0), (11.2, 9.4), (11.2, 4.0))):
        s.bush(x, y, 0.75, 0.85, i)


def _loading(s, x0, x1, y1, lines):
    """荷捌きの台の前のコンクリートと、車を止める白い線"""
    s.box("yard", x0, x1, -EDGE + 0.36, y1, 0.055)
    for x in lines:
        s.box("line", x - 0.15, x + 0.15, -EDGE + 0.7, y1 - 0.4, 0.068)


def store_yard(s):
    """量販店の裏（番号 1〜3 だけ）: 荷捌き場、重ねたパレット、奥の植え込み"""
    _loading(s, -8.6, -0.4, -7.5, (-8.1, -4.45, -0.8))
    s.pallets(1.2, -10.6, 4)
    s.pallets(2.7, -10.8, 2)
    s.planter(5.0, 11.7, -11.9, -10.2)


def store_round_yard(s):
    """円い塔の量販店の裏（番号 1〜3 だけ）: 荷捌き場と、重ねたパレット"""
    _loading(s, -9.6, 1.6, -10.5, ())      # 奥行きが 1.4m しかなく、線は点に見えるので引かない
    s.pallets(5.3, -11.2, 3)
    s.pallets(6.8, -11.2, 2)


def store_terrace_yard(s):
    """雑居ビルの裏（番号 1〜3 だけ）: 荷捌き場、重ねたパレット、左の横に植え込み"""
    _loading(s, -6.2, 0.8, -8.8, (-5.9, -2.7, 0.5))
    s.pallets(2.6, -10.9, 3)
    s.pallets(4.1, -11.0, 2)
    s.planter(-11.9, -10.3, -8.6, 3.6)
    s.planter(6.4, 11.7, -11.9, -10.3)


def store_terrace(s):
    """屋上テラスの雑居ビル: 角まで回り込む舗装。入口の道、道沿いの花と鉢、右の脇に低い木の帯"""
    m = load("store_terrace")
    s.box("pave", -IN, IN, back_edge(s, -9.4) + 0.02, IN, 0.04)
    s.box("walk", -1.9, 1.9, m.Y1, H, 0.065)
    s.kerb((-EDGE, EDGE, back_edge(s, -9.4), EDGE), gaps=(("+y", -1.9, 1.9),))
    s.planter(-11.7, -2.7, 10.2, 11.9, 0.5, seed=12)
    s.planter(2.7, 7.4, 10.2, 11.9, 0.5, seed=13)
    s.planter(10.3, 11.9, -8.6, 4.6)
    s.bench(-5.4, 8.9)
    s.bench(5.0, 8.9)


def store_round(s):
    """円い塔の量販店: 店の前いっぱいの舗装。広い入口の道と、左に長い植え込み、右に短い植え込み"""
    m = load("store_round")
    s.box("pave", -IN, IN, back_edge(s, -10.42) + 0.02, IN, 0.04)
    s.box("walk", -1.4, 3.5, m.Y1, H, 0.065)
    s.kerb((-EDGE, EDGE, back_edge(s, -10.42), EDGE), gaps=(("+y", -1.4, 3.5),))
    s.planter(-11.8, -2.2, 10.3, 11.9, 0.5, seed=21)
    s.planter(4.3, 11.8, 10.3, 11.9, 0.5, seed=22)
    s.bench(-8.6, 9.2)
    s.bench(-5.2, 9.2)


def office_stone(s):
    """石造りのオフィス: 石の縁の舗装。玄関から道へ石の道、両脇に四角い刈り込みと花、+x の面に沿った植え込み"""
    m = load("office_stone")
    ea = m.BY[m.DOOR]
    s.box("pave", -IN, IN, -IN, IN, 0.04)
    s.box("walk", ea - 2.6, ea + 2.6, m.Y1, H, 0.065)
    s.kerb((-EDGE, EDGE, -EDGE, EDGE), gaps=(("+y", ea - 2.6, ea + 2.6),))
    s.planter(-11.8, ea - 3.2, 9.9, 11.9, 0.6, seed=6)
    s.planter(ea + 3.2, 11.8, 9.9, 11.9, 0.6, seed=9)
    s.planter(10.2, 11.9, -10.5, 3.2)
    s.bench(10.9, 6.6)
    s.bench(4.0, 9.2)


def office_brick(s):
    """れんがのオフィス: 建物の際に細い植え込み、手前は舗装。玄関から道へ広い道"""
    m = load("office_brick")
    s.box("pave", -IN, IN, -IN, IN, 0.04)
    s.box("walk", -2.7, 2.7, m.Y1, H, 0.065)
    s.kerb((-EDGE, EDGE, -EDGE, EDGE), gaps=(("+y", -2.7, 2.7),))
    s.planter(-8.0, -3.3, 8.2, 9.4, z=0.25)
    s.planter(3.3, 8.0, 8.2, 9.4, z=0.25)
    s.planter(8.8, 10.2, -7.0, 6.6, z=0.25)
    s.planter(-11.9, -8.6, 10.2, 11.9, 0.55, seed=11)
    s.planter(8.6, 11.9, 10.2, 11.9, 0.55, seed=12)
    s.bench(-5.6, 11.0)
    s.bench(5.6, 11.0)


def office_stone_yard(s):
    """石造りのオフィスの裏（番号 1〜3 だけ）: 通用門から道へ石の道、裏の勝手口と横の入口への道、横の壁に沿った植え込み"""
    s.box("walk", 3.1, 6.3, -IN, -7.0, 0.065)
    s.box("slab", -1.3, 0.5, -IN, -7.0, 0.06)
    s.planter(-8.4, -4.4, -10.4, -9.0)
    s.box("walk", -IN, -8.5, -1.4, 1.4, 0.065)
    s.planter(-11.2, -9.7, -6.6, -2.2)
    s.planter(-11.2, -9.7, 2.2, 6.8)


def office_brick_yard(s):
    """れんがのオフィスの裏（番号 1〜3 だけ）: 荷捌きの台の前のコンクリート、重ねたパレット、通用口への道"""
    s.box("yard", -8.0, 1.4, -EDGE + 0.36, -7.5, 0.055)
    s.pallets(2.5, -10.6, 4)
    s.pallets(-7.3, -10.9, 2)
    s.box("slab", 3.7, 5.5, -IN, -7.5, 0.06)
    s.box("slab", -IN, -8.0, 2.0, 3.8, 0.06)
    s.planter(-10.9, -9.6, 4.4, 7.4, z=0.25)


# ---------- 高い事務所（#1052。office_campanile・office_slant） ----------
def _tall_office(s, w, q, corner):
    """四方の舗装と縁石、入口から道への道、道沿いの植え込みとベンチ。w は正面の道の半幅、q はほかの面の入口の中心。
    corner は角の形（番号 4〜7）で、角の入口から升の角への道"""
    s.box("pave", -IN, IN, -IN, IN, 0.04)
    s.box("walk", q - 1.7, q + 1.7, -IN, -6.0, 0.06)
    s.box("walk", -IN, -6.0, q - 1.7, q + 1.7, 0.06)
    gaps = [("-y", q - 1.7, q + 1.7), ("-x", q - 1.7, q + 1.7)]
    if corner:
        c = 8.4
        gaps += [("+y", c, EDGE), ("+x", c, EDGE)]
        poly("site_walk", [(3.8, 7.0), (7.0, 3.8), (H, c), (H, H), (c, H)], 0.0, 0.068, s.m["walk"], s.P)
        for a, b in ((-11.7, -1.0), (1.0, 7.4)):
            s.planter(a, b, 10.0, 11.9, 0.6, seed=31)
        s.planter(10.2, 11.9, -10.6, -1.0)
        s.planter(10.2, 11.9, 1.0, 7.4)
        s.bench(-5.6, 9.3)
    else:
        s.box("walk", -w, w, 6.0, H, 0.065)
        s.box("walk", 6.0, IN, q - 1.7, q + 1.7, 0.06)
        gaps += [("+y", -w, w), ("+x", q - 1.7, q + 1.7)]
        for i, (a, b) in enumerate(((-11.7, -w - 0.7), (w + 0.7, 11.7))):
            s.planter(a, b, 10.0, 11.9, 0.6, seed=31 + i)
        s.planter(10.2, 11.9, -10.6, q - 2.4)
        s.planter(10.2, 11.9, q + 2.4, 8.2)
        s.bench(-w - 3.2, 9.3)
        s.bench(w + 3.2, 9.3)
    s.kerb((-EDGE, EDGE, -EDGE, EDGE), gaps=gaps)
    for a, b in ((-8.6, q - 2.4), (q + 2.4, 11.0)):       # 裏と左の道沿い
        s.planter(a, b, -11.9, -10.2)
        s.planter(-11.9, -10.2, a, b)


def office_campanile(s):
    """瓦屋根の塔のオフィス"""
    _tall_office(s, 3.2, -1.8, False)


def office_slant(s):
    """斜め屋根のオフィス"""
    _tall_office(s, 4.2, 0.0, False)


def office_campanile_corner(s):
    _tall_office(s, 3.2, -1.8, True)


def office_slant_corner(s):
    _tall_office(s, 4.2, 0.0, True)


def _no_yard(s):
    """裏にも入口の道を敷いてあるので、番号 1〜3 で足す物は無い"""


SITES = {f.__name__: f for f in (house_small, house_wide, row_house, apartment, shop, store, office, townhall, townhall_2, townhall_3, workshop, warehouse, factory,
                             apartment_tile, apartment_gable, store_terrace, store_round, office_stone, office_brick,
                             office_campanile, office_slant)}
# 年代別の建物（敷地は site_house_era.py・site_house_prewar.py・site_shop_era.py。<名前> と <名前>_corner）
ERAS = {name: site for site, names in ((site_house_era, ("house_bungalow", "house_dormer", "house_garage", "house_split_roof", "house_flat_roof", "house_solar")),
                                       (site_house_prewar, ("house_porch", "house_annex", "house_veranda", "house_hip")),
                                       (site_shop_era, ("shop_roadside", "shop_convenience", "workshop_vault"))) for name in names}
SITES.update({name: getattr(site, name) for name, site in ERAS.items()})
SITES.update(farmhouse=site_old.farmhouse, barn=site_old.barn)
SITES.update(factory_prewar=works.factory_prewar, warehouse_prewar=works.warehouse_prewar, workshop_prewar=works.workshop_prewar)   # 戦前の工業（#1696）
# 向きの番号（0〜7）のある建物: {名前: (番号 1〜3 で足す裏の敷地, 番号 4〜7 の敷地)}
TURNED = {"row_house": (row_house_yard, row_house_corner), "house_small": (house_small_yard, house_small_corner),
          "apartment_tile": (apartment_tile_yard, apartment_tile_corner),
          "apartment_gable": (apartment_gable_yard, apartment_gable_corner), "apartment": (apartment_yard, apartment_corner),
          "workshop": (workshop_yard, workshop_corner), "house_wide": (house_wide_yard, house_wide_corner),
          "shop": (shop_yard, shop),   # 4 向きだけ（番号 4〜7 は描かない）
          "office": (office_yard, office),   # 同上
          "office_brick": (office_brick_yard, office_brick),   # 4 向きだけ
          "office_stone": (office_stone_yard, office_stone),   # 4 向きだけ
          "store": (store_yard, store),   # 4 向きだけ
          "store_round": (store_round_yard, store_round),   # 4 向きだけ
          "store_terrace": (store_terrace_yard, store_terrace),   # 4 向きだけ
          "factory": (factory_yard, factory),   # 4 向きだけ
          "warehouse": (warehouse_yard, warehouse),   # 4 向きだけ
          "factory_prewar": (works.factory_prewar_yard, works.factory_prewar),   # 4 向きだけ
          "warehouse_prewar": (works.warehouse_prewar_yard, works.warehouse_prewar),   # 4 向きだけ
          "workshop_prewar": (works.workshop_prewar_yard, works.workshop_prewar_corner),
          "townhall": (townhall_yard, townhall),   # 4 向きだけ
          "townhall_2": (townhall_2_yard, townhall_2), "townhall_3": (townhall_3_yard, townhall_3),   # 同上
          "farmhouse": (_no_yard, site_old.farmhouse), "barn": (_no_yard, site_old.barn),   # 4 向きだけ。裏の物はモデルの側
          "office_campanile": (_no_yard, office_campanile_corner), "office_slant": (_no_yard, office_slant_corner),
          **{name: (_no_yard, getattr(site, name + "_corner")) for name, site in ERAS.items()}}
VARIANTS = ("ref",) + tuple(f"{k}_{what}_{season}" for k in (*SITES, *(f"{t}_{n}" for t in TURNED for n in range(turns.LAYOUTS)))
                            for what in ("shadow", "site") for season in SEASONS)


def load(key):
    """建物のモデル（同じフォルダの <key>.py）"""
    spec = importlib.util.spec_from_file_location("building_" + key, os.path.join(HERE, key + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def lay_site(s, key, n):
    """番号 n の敷地を置いて、建物と同じだけ回す"""
    s.layout = n
    if turns.is_corner(n):
        TURNED[key][1](s)
    else:
        SITES[key](s)
        if n:
            TURNED[key][0](s)
    turns.turn(s.P, n)


def hidden_building(key, season):
    """影だけを落とす建物。1 つの物にまとめる（物の数だけ重なりを調べる木を作るので、事務所は分けたままだと 1 枚 2 分かかった）"""
    before = set(bpy.data.objects)
    load(key).build(season)
    objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].visible_camera = False


def build(variant):
    def catcher(name, color):
        return box(name, -60, 60, -60, 60, -0.5, 0.0, mat(name, color, rough=1.0, spec=0.0))

    if variant == "ref":
        catcher("grey", (0.3, 0.3, 0.3))
        return
    name, what, season = variant.rsplit("_", 2)
    key, n = turns.split(name)
    hidden_building(key, f"{season}_{n}" if key in TURNED else season)
    s = Site(season == "winter")
    lay_site(s, key, n)
    if what == "shadow":
        for o in s.P.children:
            o.visible_camera = False
        catcher("grey", (0.3, 0.3, 0.3))
    else:   # 敷地の物に草の照り返しが入るよう、草の色の地面をカメラに写さずに置く
        catcher("grass", (0.10, 0.17, 0.05)).visible_camera = False
