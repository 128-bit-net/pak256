"""街の建物 11 種の足元（影と敷地）の Blender モデル。MIT License。#1010。

render_buildings.py が、建物の絵とは別に描かせて、建物の後ろに重ねる（建物の画素は変わらない）。変種は次の 3 つ。
- ref: 何も無い灰色の地面。
- <建物>_shadow_<季節>: 同じ灰色の地面に、建物と敷地の物の影だけを落とした絵（物はカメラに写さない）。ref との明るさの比が影の濃さ。
- <建物>_site_<季節>: 敷地の物だけ（背景は透明）。建物はカメラに写さず、敷地の上に影を落とす。
建物ごとの敷地は下の関数（座標は升の中心が原点。正面は +y = 画面の左下）。部品と決まりは parts_ground.py、決めたことは docs/buildings.md の「影と敷地」。
"""
import importlib.util
import os

import bpy

from common import box, mat
from parts_ground import EDGE, H, Site

HERE = os.path.dirname(os.path.abspath(__file__))
CELL = 256
ORIGIN_Y = 192
SEASONS = ("summer", "winter")
IN = EDGE - 0.02   # 縁石の内側の舗装の端。縁石の側面と同じ平面にしない


# ---------- 住宅 ----------
def house_small(s):
    """小さな戸建て: 花と踏み石の庭。奥にだけ低い生け垣"""
    r, dx = (-4.5, 4.5, -2.972, 4.028), -2.7
    s.ring("conc", r, 0.75, 0.05)                                        # 犬走り
    s.box("soil", dx + 1.25, r[1] + 1.2, r[3], r[3] + 1.25, 0.07)        # 正面の窓の下と妻の、植え込みの土
    s.box("soil", r[1], r[1] + 1.2, r[2] + 2.6, r[3], 0.07)
    s.box("slab", dx - 1.05, dx + 1.05, r[3], r[3] + 1.35, 0.06)
    s.steps(dx, r[3] + 1.6, H)
    s.flowers(dx - 2.4, dx - 1.1, 6.6, 12.0, 3)
    s.box("gravel", dx + 0.95, 1.6, r[3] + 1.25, 7.6, 0.04)              # 庭先
    s.bench(0.6, 6.7)
    s.hedge(-6.0, 7.0, -EDGE, -EDGE + 1.1, 0.7)
    s.tree(10.0, -1.6, 4.2, 1.6, 22)
    for x, y in ((8.6, 6.4), (10.2, 7.4), (9.4, 8.6)):
        s.bush(x, y, 0.7, 0.8)


def house_wide(s):
    """やや大きな戸建て: 右の脇に砂利の駐車場所、玄関へコンクリートの道、低い木の植え込み"""
    r = (-6.0, 6.0, -4.5, 4.5)
    s.ring("conc", r, 0.75, 0.05)
    for x0, x1 in ((r[0], -1.3), (1.3, r[1] + 1.1)):
        s.box("soil", x0, x1, r[3], r[3] + 1.2, 0.07)
    s.box("soil", r[1], r[1] + 1.1, 1.0, r[3], 0.07)
    s.box("conc", -1.0, 1.0, r[3], H, 0.06)                              # 玄関の道
    s.box("gravel", 7.7, 11.5, -1.6, H, 0.05)                            # 駐車場所（車 1 台と、道への出入り）
    s.kerb((7.4, 11.8, -1.9, H), 0.32, 0.12, gaps=(("+y", 7.0, 12.0),))
    s.box("slab", 8.3, 10.9, -0.7, -0.35, 0.16)                          # 車止め
    for i, (x, y, q) in enumerate(((-9.6, 7.0, 0.9), (-8.2, 8.0, 0.75), (-9.4, 8.9, 0.7), (4.6, 9.6, 0.7), (3.4, 10.4, 0.6))):
        s.bush(x, y, q, q * 1.15, i)
    s.tree(-9.8, -1.0, 4.4, 1.7, 31)


def row_house(s):
    """長屋: 玄関ごとの短い踏み石と、窓の下の細い植え込み"""
    r = (-10.0, 10.0, -4.5, 4.5)
    s.ring("conc", r, 0.7, 0.05)
    for k in range(3):
        ad = r[0] + 20.0 / 6 * (2 * k + 0.5)
        s.box("slab", ad - 1.0, ad + 1.0, r[3], r[3] + 1.4, 0.06)
        s.steps(ad, r[3] + 1.7, 9.6, w=1.4)
        s.box("soil", ad + 1.2, min(ad + 5.45, r[1] + 0.3), r[3] + 0.05, r[3] + 1.3, 0.07)
        s.box("kerb", ad + 1.2, min(ad + 5.45, r[1] + 0.3), r[3] + 1.3, r[3] + 1.6, 0.13)
    s.box("soil", r[1], r[1] + 1.15, -4.2, 1.0, 0.07)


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


def store(s):
    """量販店: 店の前いっぱいの舗装と、道に沿った植え込み"""
    r = (-10.0, 10.0, -6.0, 6.0)
    s.box("pave", -IN, IN, -7.98, IN, 0.04)
    s.box("walk", -2.6, 2.6, r[3], H, 0.065)
    s.kerb((-EDGE, EDGE, -8.0, EDGE), gaps=(("+y", -2.6, 2.6),))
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


def townhall(s):
    """役場: 石畳の前庭。ポーチの階段から道へ広い道、両脇に花壇"""
    ea = -11 + 22 / 6 * 3.5
    s.box("pave", -IN, IN, -9.38, IN, 0.04)
    s.box("walk", ea - 3.3, ea + 3.3, 8.0, H, 0.065)
    s.kerb((-EDGE, EDGE, -9.4, EDGE), gaps=(("+y", ea - 3.3, ea + 3.3),))
    s.planter(-11.8, ea - 3.9, 10.0, 11.9, 0.6, seed=3)
    s.planter(ea + 3.9, 11.8, 10.0, 11.9, 0.6, seed=4)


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


SITES = {f.__name__: f for f in (house_small, house_wide, row_house, apartment, shop, store, office, townhall, workshop, warehouse, factory)}
VARIANTS = ("ref",) + tuple(f"{k}_{what}_{season}" for k in SITES for what in ("shadow", "site") for season in SEASONS)


def load(key):
    """建物のモデル（同じフォルダの <key>.py）"""
    spec = importlib.util.spec_from_file_location("building_" + key, os.path.join(HERE, key + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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
    key, what, season = variant.rsplit("_", 2)
    hidden_building(key, season)
    s = Site(season == "winter")
    SITES[key](s)
    if what == "shadow":
        for o in s.P.children:
            o.visible_camera = False
        catcher("grey", (0.3, 0.3, 0.3))
    else:   # 敷地の物に草の照り返しが入るよう、草の色の地面をカメラに写さずに置く
        catcher("grass", (0.10, 0.17, 0.05)).visible_camera = False
