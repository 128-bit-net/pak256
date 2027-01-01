"""役場と住宅・商業・工業の建物の表を書き出し、PIL で描く物が共有する部品を置く（docs/buildings.md）。MIT License。

建物の絵（PNG）は Blender で描く（blender/render_buildings.py）。このスクリプトは表（.yaml）だけを書く。
下の部品（Canvas・P・shade・flat_box など）は、空港・港・駅・信号・産業の描くスクリプトが読み込んで使う。

- 縮尺（docs/concept.md の 3 章 C）: 1 タイル = 16 単位 × 1.65m = 26.4m。256px のタイルの菱形から、
  高さは 1m = 約 5.94px（docs/trees.md と同じ）。地面は、タイルの辺に沿って 1m = (4.85, 2.42)px。
- 絵は 256x256 のセル 1 枚。タイルの菱形はセルの下半分（上の頂点 (128,128)・左 (0,192)・右 (256,192)・下 (128,256)）。
  足元の位置は、タイルの座標 (u, v)（0〜1）で決める。u は右下（南東）へ、v は左下（南西）へ。
  画面の x = 128 + (u - v) * 128、y = 128 + (u + v) * 64 - 高さ（m） * 5.94。

使い方（Pillow が要る。書き出した表は git に入れる）:
    python -X utf8 objects/city/town_buildings/draw_buildings.py
"""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import playercolor  # noqa: E402
from specialcolors import safe  # noqa: E402

CELL = 256
SS = 3  # 描くときの拡大（縁をなめらかにしてから、半透明を切る）
PX_Z = 5.94  # 高さ 1m の px
TILE_M = 26.4  # 1 タイルの辺の長さ（m）
CLEAR = (231, 255, 255)  # makeobj の透明色

def shade(rgb, k):
    return tuple(c * k for c in rgb)


def m2t(m):
    """メートルをタイルの座標の長さ（0〜1）にする。"""
    return m / TILE_M


class Canvas:
    """SS 倍に拡大した 1 セル分の透明な画。座標は等倍の px。"""

    def __init__(self, player=True):
        """player が False なら、会社の色の指定を無視して描いた色のままにする（道具の絵）。"""
        self.im = Image.new("RGBA", (CELL * SS, CELL * SS), (0, 0, 0, 0))
        self.dr = ImageDraw.Draw(self.im)
        self.mask = playercolor.Mask()
        self.player = player

    def poly(self, pts, rgb, player=None):
        """player は会社の色にする面の明るさの係数（None は普通の色）。"""
        scaled = [(x * SS, y * SS) for x, y in pts]
        self.dr.polygon(scaled, fill=safe(rgb) + (255,))
        self.mask.polygon(self.im.size, scaled, player if self.player else None)

    def finish(self):
        """縮めて、半透明を切り（α ≥ 128 を不透明）、透明色で埋めた RGB にする。"""
        small = self.im.resize((CELL, CELL), Image.LANCZOS)
        out = Image.new("RGB", (CELL, CELL), CLEAR)
        px, src = out.load(), small.load()
        for y in range(CELL):
            for x in range(CELL):
                r, g, b, a = src[x, y]
                if a >= 128:
                    px[x, y] = safe((r, g, b))
        return self.mask.apply(out, SS, CLEAR)


def P(u, v, zm):
    """タイルの座標 (u, v) と高さ zm（m）を、セルの画面の座標にする。"""
    return (128 + (u - v) * 128, 128 + (u + v) * 64 - zm * PX_Z)


# 面の明るさ: 光は左上から。南西の面（左下を向く）は明るく、南東の面（右下を向く）は暗く。
LIT_SW = 1.0
LIT_SE = 0.78
LIT_ROOF = 1.0


def face_sw(cv, u0, u1, v, z0, z1, rgb, player=False):
    """v = 一定の面（左下を向く）。u が u0〜u1、高さ z0〜z1（m）。player は会社の色にするか。"""
    cv.poly([P(u0, v, z0), P(u1, v, z0), P(u1, v, z1), P(u0, v, z1)], shade(rgb, LIT_SW), *((LIT_SW,) if player else ()))


def face_se(cv, u, v0, v1, z0, z1, rgb, player=False):
    """u = 一定の面（右下を向く）。"""
    cv.poly([P(u, v0, z0), P(u, v1, z0), P(u, v1, z1), P(u, v0, z1)], shade(rgb, LIT_SE), *((LIT_SE,) if player else ()))


def flat_box(cv, u0, u1, v0, v1, z0, z1, wall, roof, player=False):
    """平らな屋根の箱。壁（南西・南東の面）と屋根。player は箱の全部の面を会社の色にするか。"""
    face_sw(cv, u0, u1, v1, z0, z1, wall, player=player)
    face_se(cv, u1, v0, v1, z0, z1, wall, player=player)
    cv.poly([P(u0, v0, z1), P(u1, v0, z1), P(u1, v1, z1), P(u0, v1, z1)], shade(roof, LIT_ROOF),
            *((LIT_ROOF,) if player else ()))


# ---- 建物ごとの表 ----

# 物ごとの決め事: dat に書くもの（絵は blender/<名前>.py が描く）
#   years: (登場年, 引退年)。書かなければ 1900 年からで引退しない。引退年の 1 月から建たなくなる
#   type: tow（役場）・res（住宅）・com（商業）・ind（工業）
BUILDINGS = {
    "townhall": dict(
        name="pak256_townhall",
        layouts=4,   # 道に正面を向ける 4 つ（#1432）
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        dat={"type": "tow", "build_time": 0, "passengers": 12, "chance": 100},
        note="役場。街が最初に建てる（住民 0 のとき）。3 階建て、屋上 13.2m、時計塔まで約 20m",
    ),
    "townhall_2": dict(
        name="pak256_townhall_2",
        layouts=4,
        cell=512,
        lit=True,
        dat={"type": "tow", "build_time": 1000, "passengers": 24, "chance": 100},
        note="役場の段 2。街の内部の値が 1000（表示の人口 約 2,000）で建て替わる。5 階建て、中央の時計塔まで約 34m",
    ),
    "townhall_3": dict(
        name="pak256_townhall_3",
        layouts=4,
        cell=512,
        lit=True,
        dat={"type": "tow", "build_time": 4000, "passengers": 48, "chance": 100},
        note="役場の段 3。街の内部の値が 4000（表示の人口 約 7,000）で建て替わる。低い基壇と中央の時計塔、約 51m",
    ),
    "house_small": dict(
        name="pak256_house_small",
        layouts=8,   # 道に正面を向ける 4 つと、角の 4 つ（#1051）
        height_clearance=0,   # 上に空けておく段数。1 向きの絵から本体が決めていた値（足した向きの冬まで数えても 0）
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        dat={"type": "res", "level": 1, "chance": 100},
        note="小さな戸建て。2 階建て、棟高 8.6m",
    ),
    "house_wide": dict(
        name="pak256_house_wide",
        layouts=8,
        height_clearance=0,   # 上に空けておく段数。1 向きの絵から本体が決めていた値
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        dat={"type": "res", "level": 1, "chance": 100},
        note="やや大きな戸建て。2 階建て、棟高 9m",
    ),
    "house_porch": dict(
        name="pak256_house_porch",
        layouts=8,
        years=(1900, 1950),   # 色違いの仲間は戦前だけ。後の年代の形の割合を変えない（#1475）
        lit=True,
        dat={"type": "res", "level": 1, "chance": 100},
        note="玄関ポーチのある小さな戸建て。青灰の壁に焦げ茶の屋根",
    ),
    "house_annex": dict(
        name="pak256_house_annex",
        layouts=8,
        years=(1900, 1950),   # 色違いの仲間は戦前だけ。後の年代の形の割合を変えない（#1475）
        lit=True,
        dat={"type": "res", "level": 1, "chance": 100},
        note="脇に下屋のある小さな戸建て。黄土の壁に灰緑の屋根",
    ),
    "house_veranda": dict(
        name="pak256_house_veranda",
        layouts=8,
        years=(1900, 1950),   # 色違いの仲間は戦前だけ。後の年代の形の割合を変えない（#1475）
        lit=True,
        dat={"type": "res", "level": 1, "chance": 100},
        note="ベランダと縁側のある大きな戸建て。薄い灰緑の壁",
    ),
    "house_hip": dict(
        name="pak256_house_hip",
        layouts=8,
        years=(1900, 1950),   # 色違いの仲間は戦前だけ。後の年代の形の割合を変えない（#1475）
        lit=True,
        dat={"type": "res", "level": 1, "chance": 100},
        note="寄棟の大きな戸建て。淡い黄の壁",
    ),
    "house_bungalow": dict(
        name="pak256_house_bungalow",
        layouts=8,
        years=(1950, None),
        lit=True,
        dat={"type": "res", "level": 1, "chance": 100},
        note="平屋の戸建て。深緑の寄棟屋根と菜園",
    ),
    "house_dormer": dict(
        name="pak256_house_dormer",
        layouts=8,
        years=(1950, None),
        lit=True,
        dat={"type": "res", "level": 1, "chance": 100},
        note="1.5 階の戸建て。急な切妻と屋根窓",
    ),
    "house_garage": dict(
        name="pak256_house_garage",
        layouts=8,
        years=(1980, None),
        lit=True,
        dat={"type": "res", "level": 1, "chance": 100},
        note="2 階建ての戸建て。交差する切妻と車庫",
    ),
    "house_split_roof": dict(
        name="pak256_house_split_roof",
        layouts=8,
        years=(1980, None),
        lit=True,
        dat={"type": "res", "level": 1, "chance": 100},
        note="段違いの片流れ屋根の戸建て",
    ),
    "house_flat_roof": dict(
        name="pak256_house_flat_roof",
        layouts=8,
        years=(2010, None),
        lit=True,
        dat={"type": "res", "level": 1, "chance": 100},
        note="陸屋根の戸建て。張り出した 2 階と屋上の庭",
    ),
    "house_solar": dict(
        name="pak256_house_solar",
        layouts=8,
        years=(2010, None),
        lit=True,
        dat={"type": "res", "level": 1, "chance": 100},
        note="片流れの大屋根に太陽光パネルを載せた戸建て",
    ),
    "row_house": dict(
        name="pak256_row_house",
        layouts=8,   # 道に正面を向ける 4 つと、角の 4 つ（#1051）
        height_clearance=0,   # 上に空けておく段数。1 向きの絵から本体が決めていた値（冬の番号 5・7 は上端が 1px 越えて、決めさせると 1 になる）
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        dat={"type": "res", "level": 2, "chance": 100},
        note="長屋・テラスハウス。3 階建て、棟高 11m",
    ),
    "apartment": dict(
        name="pak256_apartment",
        layouts=8,   # 道に正面を向ける 4 つと、角の 4 つ（#1068）
        height_clearance=2,   # 上に空けておく段数。1 向きの絵から本体が決めていた値
        years=(1900, 1950),
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        dat={"type": "res", "level": 3, "chance": 100},
        note="集合住宅。5 階建て 15m",
    ),
    "apartment_tile": dict(
        name="pak256_apartment_tile",
        layouts=8,   # 道に正面を向ける 4 つと、角の 4 つ（#1051）
        height_clearance=2,   # 上に空けておく段数。1 向きの絵から本体が決めていた値（足した向きの冬まで数えても 2）
        years=(1980, None),
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        dat={"type": "res", "level": 3, "chance": 100},
        note="茶色のタイル張り。5 階建て、+y へ張り出す階段室の塔と開放廊下",
    ),
    "apartment_gable": dict(
        name="pak256_apartment_gable",
        layouts=8,   # 道に正面を向ける 4 つと、角の 4 つ（#1068）
        height_clearance=2,   # 上に空けておく段数。1 向きの絵から本体が決めていた値
        years=(1950, 1980),
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        dat={"type": "res", "level": 3, "chance": 100},
        note="クリーム色の雁行の 3 棟（4〜6 階）、赤茶の切妻屋根",
    ),
    "shop": dict(
        name="pak256_shop",
        layouts=4,   # 道に正面を向ける 4 つ（#1418）
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        years=(1950, None),   # 1949 年までは shop_prewar（#1701）
        dat={"type": "com", "level": 1, "chance": 100},
        note="商店。2 階建て 7.5m、縞の庇",
    ),
    "shop_prewar": dict(
        name="pak256_shop_prewar",
        layouts=4,
        years=(1900, 1950),
        lit=True,
        dat={"type": "com", "level": 1, "chance": 100},
        note="商店の戦前の姿。瓦屋根とれんがの煙突、緑の鎧戸、木の飾り窓、縞の庇（#1701）",
    ),
    "shop_roadside": dict(
        name="pak256_shop_roadside",
        layouts=8,
        years=(1950, None),
        lit=True,
        dat={"type": "com", "level": 1, "chance": 100},
        note="平屋の商店。バタフライ屋根と星の看板",
    ),
    "shop_convenience": dict(
        name="pak256_shop_convenience",
        layouts=8,
        years=(1980, None),
        lit=True,
        dat={"type": "com", "level": 1, "chance": 100},
        note="横長の平屋の商店。色帯の看板と駐車場",
    ),
    "store": dict(
        name="pak256_store",
        layouts=4,   # 道に正面を向ける 4 つ（#1432）
        years=(1900, 1960),
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        dat={"type": "com", "level": 2, "chance": 100},
        note="量販店・雑居ビル。4 階建て 14.3m、看板の帯",
    ),
    "store_terrace": dict(
        name="pak256_store_terrace",
        layouts=4,   # 道に正面を向ける 4 つ（#1432）
        years=(1950, None),
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        dat={"type": "com", "level": 2, "chance": 100},
        note="淡い青緑のタイルの雑居ビル。5 階建て、屋上テラスと袖看板",
    ),
    "store_round": dict(
        name="pak256_store_round",
        layouts=4,   # 道に正面を向ける 4 つ（#1432）
        years=(1960, None),
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        dat={"type": "com", "level": 3, "chance": 100},
        note="白い壁の量販店。3 階建て、角の円い塔と屋上駐車場",
    ),
    "office": dict(
        name="pak256_office",
        layouts=4,   # 道に正面を向ける 4 つ（#1432）
        years=(1950, None),
        dat={"type": "com", "level": 4, "chance": 100},
        note="オフィスビル。7 階建て 23m、ガラスの壁",
        anim=(4, 150),   # (コマ数, animation_time)。冷却塔の羽根。front は夜の灯り（render_buildings.py の LIT）
    ),
    "office_stone": dict(
        name="pak256_office_stone",
        layouts=4,   # 道に正面を向ける 4 つ（#1432）
        height_clearance=3,   # 上に空けておく段数。1 向きの絵から本体が決めていた値（番号 2 はドームが奥へ来て 4 になる）
        years=(1900, 1960),
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        dat={"type": "com", "level": 3, "chance": 100},
        note="石張りのオフィス。7 階建て、銅の腰折れ屋根と角のドーム",
    ),
    "office_brick": dict(
        name="pak256_office_brick",
        layouts=4,   # 道に正面を向ける 4 つ（#1432）
        years=(1900, 1980),
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        dat={"type": "com", "level": 4, "chance": 100},
        note="赤れんがのオフィス。段違いの 7 階建て、屋上の水槽",
    ),
    "office_campanile": dict(
        name="pak256_office_campanile",
        years=(1900, None),
        layouts=8,
        cell=512,   # 高さが 256 のセルに入らない（render_buildings.py の CELLS）
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        dat={"type": "com", "level": 4, "chance": 100},
        note="瓦屋根の塔のオフィス。蜂蜜色のテラコッタ、最上階のアーチの列、赤い瓦の寄棟屋根と望楼（39.2m）",
    ),
    "office_slant": dict(
        name="pak256_office_slant",
        years=(1970, None),
        layouts=8,
        cell=512,
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        dat={"type": "com", "level": 4, "chance": 100},
        note="斜め屋根のオフィス。砂色の石の格子と青緑のガラス、斜めのガラス屋根の塔と屋上の庭のある低い棟（36.1m）",
    ),
    "workshop": dict(
        name="pak256_workshop",
        layouts=8,
        height_clearance=0,   # 上に空けておく段数。1 向きの絵から本体が決めていた値
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        years=(1950, None),   # 1949 年までは workshop_prewar（#1696）
        dat={"type": "ind", "level": 1, "chance": 100},
        note="町工場。平屋、棟高 6.1m、波板の切妻",
    ),
    "workshop_prewar": dict(
        name="pak256_workshop_prewar",
        layouts=8,
        years=(1900, 1950),
        lit=True,
        dat={"type": "ind", "level": 1, "chance": 100},
        note="町工場の戦前の姿。漆喰と木の柱、瓦屋根、木の引き戸（#1696）",
    ),
    "workshop_vault": dict(
        name="pak256_workshop_vault",
        layouts=8,
        years=(1950, None),
        lit=True,
        dat={"type": "ind", "level": 1, "chance": 100},
        note="かまぼこ屋根の町工場と事務所",
    ),
    "warehouse": dict(
        name="pak256_warehouse",
        layouts=4,   # 道に正面を向ける 4 つ（#1432）
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        years=(1950, None),   # 1949 年までは warehouse_prewar（#1696）
        dat={"type": "ind", "level": 2, "chance": 100},
        note="倉庫。高さ 8m、棟高 9.8m、巻き上げ戸",
    ),
    "warehouse_prewar": dict(
        name="pak256_warehouse_prewar",
        layouts=4,
        years=(1900, 1950),
        lit=True,
        dat={"type": "ind", "level": 2, "chance": 100},
        note="倉庫の戦前の姿。れんがの壁と白い隅石、木の引き戸（#1696）",
    ),
    "factory": dict(
        name="pak256_factory",
        layouts=4,   # 道に正面を向ける 4 つ（#1432）
        lit=True,   # 夜の灯り（render_buildings.py の LIT）
        years=(1950, None),   # 1949 年までは factory_prewar（#1696）
        dat={"type": "ind", "level": 4, "chance": 100},
        note="工場。高さ 9m、のこぎり屋根、煙突 19m",
    ),
    "factory_prewar": dict(
        name="pak256_factory_prewar",
        layouts=4,
        years=(1900, 1950),
        lit=True,
        dat={"type": "ind", "level": 4, "chance": 100},
        note="工場の戦前の姿。のこぎり屋根、れんがの煙突、木の大戸と荷揚げの滑車（#1696）",
    ),
    "farmhouse": dict(
        name="pak256_farmhouse",
        layouts=4,   # 向きを道具で選んで置く（#1488）
        lit=True,
        dat={"type": "cur", "passengers": 0, "chance": 0},
        note="手で置く古い農家。名所（旅客 0）。市域に入らず、街は建てない（chance=0）",
    ),
    "barn": dict(
        name="pak256_barn",
        layouts=4,
        lit=True,
        dat={"type": "cur", "passengers": 0, "chance": 0},
        note="手で置く古い納屋。名所（旅客 0）。市域に入らず、街は建てない（chance=0）",
    ),
}


def _layouts(images):
    """配置ごとの {0: {0: {0: {0: images[n]}}}} の行。"""
    return [f"  {n}: {{0: {{0: {{0: {{0: {v}}}}}}}}}" for n, v in enumerate(images)]


def _seasons(key, row):
    cell = BUILDINGS[key].get("cell", CELL)
    # 256 より大きいセルは、足元を 256 の菱形に合わせる位置合わせを付ける（値にカンマが入るので引用符で囲む）
    ref = (lambda col: f"{key}.{row}.{col}") if cell == CELL else (lambda col: f'"{key}.{row}.{col},{-(cell - CELL) // 2},{-(cell - CELL) // 2}"')
    return f"{{0: {ref(0)}, 1: {ref(1)}}}"


def table(key):
    b = BUILDINGS[key]
    lines = [
        "obj: building",
        f"name: {b['name']}",
        "copyright: pak256.LongScale チーム",
        f"# {b['note']}",
    ]
    for k, v in b["dat"].items():
        lines.append(f"{k}: {v}")
    phases = b["anim"][0] if "anim" in b else 1
    if "anim" in b:
        lines.append(f"animation_time: {b['anim'][1]}")
    layouts = b.get("layouts", 1)   # 向きの数。8 のときは、行が配置 0〜7 の back、続けて 0〜7 の front（render_buildings.py の TURNED）
    if "cell" in b:
        lines.append(f"cell_size: {b['cell']}")
    lines += [
        f"dims: 1,1,{layouts}",
    ]
    if "height_clearance" in b:
        lines.append(f"height_clearance: {b['height_clearance']}  # 上に空けておく段数。向きを足す前に本体が絵から決めていた値（高架・橋の下に建つ条件を変えない）")
    intro, retire = b.get("years", (1900, None))   # 同じ type・level の種類は年代で入れ替える（docs/buildings.md）
    lines.append(f"intro_year: {intro}")
    if retire:
        lines.append(f"retire_year: {retire}")
    lines += [
        "# 絵は地面を持たないので、下の地面（気候・雪）は本体に描かせる。無いと本体が地面を描かず、前の画面が残る（docs/buildings.md）",
        "needs_ground: 1",
        "# 季節は backimage の末尾の添字。0 = 夏、1 = 雪。本体は絵が 2 枚のとき、雪の気候と雪線の上でだけ 1 を使い、暦の冬には使わない",
        "# （gebaeude_t::calc_image の effective_season）。",
        "backimage:        # backimage[配置][y][x][高さ][コマ][季節]。絵は blender/render_buildings.py（Blender） が描く",
        *_layouts(_seasons(key, n) for n in range(layouts)),
    ]
    if "anim" in b or b.get("lit"):   # front はシートの 2 行目から。back は 1 コマだけ（本体は無いコマを 1 コマ目で代える）
        lines += [
            "frontimage:       # 夜の灯り（半透明の光る色。tools/lights.py）と、動く部品のコマ",
            *([f"  {n}: {{0: {{0: {{0: {{" + ", ".join(f"{p}: {_seasons(key, layouts * (p + 1) + n)}" for p in range(phases)) + "}}}}" for n in range(layouts)]
              if "anim" in b or layouts == 1 else _layouts(_seasons(key, layouts + n) for n in range(layouts))),
        ]
    return "\n".join(lines) + "\n"


def main():
    header = (
        "# 街の建物。この表は draw_buildings.py が書き出す（絵は blender/render_buildings.py）。直すときはスクリプトを直して流し直す。\n"
        "# 1 タイル = 26.4m の縮尺（docs/buildings.md）。PNG は 2 枚並び（左 = 夏、右 = 冬）。\n"
    )
    for key in BUILDINGS:
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            b = BUILDINGS[key]
            lit = "# 夜の灯りのある物は、下に front のコマの行が足る（上の 2 枚は back）。\n" if "anim" in b or b.get("lit") else ""
            if b.get("layouts", 1) > 1:
                lit = f"# 向きが {b['layouts']} つ。行は配置の順に back の {b['layouts']} 行、続けて front（夜の灯り）の {b['layouts']} 行{"（コマごと）" if "anim" in b else ""}。\n"
            f.write(header + lit + table(key))


if __name__ == "__main__":
    main()
