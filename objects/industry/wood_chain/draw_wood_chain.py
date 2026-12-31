"""植林地・製材所・家具工場・家具店の表を書き出す（docs/industry.md）。MIT License。絵は Blender が描く（blender/render_*.py）。

- 連鎖は 植林地 → 製材所 → 家具工場 → 家具店（貨物は Holz・Bretter・Moebel。docs/goods.md）。
- 座標とシートの並び、表を書く部品は ../industry_art.py。夏と雪の 2 枚を持つ。

使い方（Pillow が要る。書き出した表は git に入れる）:
    python -X utf8 objects/industry/wood_chain/draw_wood_chain.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_A = os.path.join(os.path.dirname(HERE), "industry_art.py")
_spec = importlib.util.spec_from_file_location("industry_art", _A)
art = importlib.util.module_from_spec(_spec)
sys.modules["industry_art"] = art
_spec.loader.exec_module(art)


# ---- 植林地（3x3 タイル = 79.2m 四方） ----


FOREST = dict(
    key="forest_plantation", name="pak256_forest_plantation", w=3, h=3, seasons=2, layouts=4,
    lit=True,
    png_by="blender/render_forest_plantation.py",  # 絵は Blender（#883）。ここは表だけ書く
    dat={
        "location": "Land", "mapcolor": 87, "distributionweight": 1,
        "outputgood": ["Holz"], "outputcapacity": [300],
        # pak128 は生産量 20・幅 30 に、畑 1 枚ごとの 2 が足される（最低 10 枚）。畑を付けないので、その分を足した
        "productivity": 40, "range": 30,
        "electricity_amount": 0, "electricity_boost": 0,
        "mail_demand": 0, "mail_boost": 0, "passenger_demand": 2, "passenger_boost": 500,
        "needs_ground": 1, "intro_year": 1600,
        "sound": "pak256_forest.wav", "sound_interval": 8000,
    },
    note="植林地。育ちの違う針葉樹の区画・伐った跡・丸太の積み場・積み込み機とトラック・作業小屋。3x3 タイル。値は pak128 の ForestPlantation を目安にした（畑は付けない）",
)


# ---- 製材所（2x2 タイル = 52.8m 四方） ----

SAW_CHIMNEY = (45, 47.4, 6, 8.4, 16.0)  # 煙突の x0, x1, y0, y1（m）と上端の高さ（m）


SAWMILL = dict(
    key="sawmill", name="pak256_sawmill", w=2, h=2, seasons=2, layouts=4, height_clearance=1,   # 回すと煙突が高く写り、2 段になる
    lit=True,
    png_by="blender/render_sawmill.py",  # 絵は Blender（#832）。ここは表だけ書く（煙突の寸法 SAW_CHIMNEY は表の煙の位置に使う）
    chimney=SAW_CHIMNEY,  # 煙突を持つ物は寸法を持つ。tools/test_smoke.py が、表の煙の位置と合うかを見る
    dat={
        "location": "Land", "mapcolor": 190, "distributionweight": 1,
        "productivity": 100, "range": 160,
        "electricity_amount": 50, "electricity_boost": 1000,
        "mail_demand": 5, "mail_boost": 200, "passenger_demand": 20, "passenger_boost": 500,
        "inputgood": ["Holz"], "inputcapacity": [3000], "inputsupplier": [0], "inputfactor": [125],
        "outputgood": ["Bretter"], "outputcapacity": [500],
        "needs_ground": 1, "intro_year": 1780,
        "sound": "pak256_sawmill.wav", "sound_interval": 8000,
        # 煙（objects/smoke/。docs/smoke.md）
        "smoke": "pak256_smoke_chimney",
        "smoketile": art.smoke_places(SAW_CHIMNEY, 2, 4)[0],
        "smokeoffset": art.smoke_places(SAW_CHIMNEY, 2, 4)[1],
        "smokeuplift": 14, "smokelifetime": 6000,
    },
    note="製材所。丸太置き場・製材の建屋・乾燥の上屋・ボイラーの煙突（16m）。2x2 タイル。値は pak128 の Saegewerk を目安にした",
)


# ---- 家具工場（2x2 タイル = 52.8m 四方） ----


FURNITURE_FACTORY = dict(
    key="furniture_factory", name="pak256_furniture_factory", w=2, h=2, seasons=2, layouts=4,
    lit=True,
    png_by="blender/render_furniture_factory.py",  # 絵は Blender（#887）。ここは表だけ書く
    dat={
        "location": "City", "mapcolor": 186, "distributionweight": 1,
        "productivity": 180, "range": 300,
        "electricity_amount": 30, "electricity_boost": 1000,
        "mail_demand": 10, "mail_boost": 200, "passenger_demand": 20, "passenger_boost": 500,
        "inputgood": ["Bretter"], "inputcapacity": [800], "inputsupplier": [0], "inputfactor": [110],
        "outputgood": ["Moebel"], "outputcapacity": [200],
        "needs_ground": 1, "intro_year": 1836,
        "sound": "pak256_workshop.wav", "sound_interval": 8000,
    },
    note="家具工場。のこぎり屋根 5 連の棟・2 階建ての事務所・家具の並ぶ荷台・板の束。2x2 タイル。値は pak128 の Moebelfabrik を目安にした",
)


# ---- 家具店（2x2 タイル = 52.8m 四方） ----


FURNITURE_STORE = dict(
    key="furniture_store", name="pak256_furniture_store", w=2, h=2, seasons=2, layouts=4,
    lit=True,
    # 屋上の室外機の羽根が回る。コマは 4。室外機のあるタイル（描いた絵でコマの違うタイル）
    anim={"phases": 4, "time": 200, "tiles": [(0, 0), (1, 0)]},
    png_by="blender/render_furniture_store.py",  # 絵は Blender（#887）。ここは表だけ書く
    dat={
        "location": "City", "mapcolor": 137, "distributionweight": 1,
        "productivity": 420, "range": 120,
        "electricity_amount": 0, "electricity_boost": 0,
        "mail_demand": 20, "mail_boost": 500, "passenger_demand": 70, "passenger_boost": 1200,
        "inputgood": ["Moebel"], "inputcapacity": [800], "inputsupplier": [0], "inputfactor": [100],
        "needs_ground": 1, "intro_year": 1940,
        "sound": "pak256_shop.wav", "sound_interval": 12000,
    },
    note="家具店。2 階建ての陳列窓の店・奥の倉庫と荷さばき場・大きな椅子の飾り・駐車場。2x2 タイル。値は pak128 の Moebelhaus を目安にした（受けるのは家具だけ）",
)

# 古い形（1939 年まで）。値は今の家具店と同じで、年だけが違う（#1332）
FURNITURE_STORE_B = dict(
    key="furniture_store_b", name="pak256_furniture_store_1900", w=2, h=2, seasons=2, layouts=4,
    lit=True,
    png_by="blender/render_furniture_store_b.py",  # 絵は Blender（#1332）。ここは表だけ書く
    dat=dict(FURNITURE_STORE["dat"], intro_year=1836, retire_year=1940),
    note="家具店（1939 年までの形）。れんがの 2 階建ての通りの店・奥の倉・荷さばき場と箱馬車・大きな椅子の看板。2x2 タイル。値は今の家具店と同じ",
)

OBJECTS = [FOREST, SAWMILL, FURNITURE_FACTORY, FURNITURE_STORE, FURNITURE_STORE_B]


def main():
    art.write(HERE, OBJECTS, "draw_wood_chain.py")


if __name__ == "__main__":
    main()
