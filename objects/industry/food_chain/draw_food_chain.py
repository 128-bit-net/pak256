"""食品の産業（穀物の農場 → 食品工場 → 食料品店）の表と、農地の畑の絵を書き出す（docs/industry.md）。MIT License。

建物の絵は Blender で描く（blender/。#1604〜#1606）。農地の畑の絵は grain_field_art.py。
仮の色の面の絵で物を足すときは、tools/test_industry.py の PLACEHOLDER_ART に足し、本番の絵にしたら外す。
座標とシートの並び、表を書く部品は ../industry_art.py。

使い方（Pillow が要る。書き出した表と PNG は git に入れる）:
    python -X utf8 objects/industry/food_chain/draw_food_chain.py
"""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import industry_art as art  # noqa: E402
sys.path.insert(0, HERE)
import grain_field_art  # noqa: E402

CELL = 256
FIELD_NAME = "pak256_grain_field"

# 農地の絵（grain_field_art.py）: 1〜3 月・4〜6 月・7〜9 月・10〜12 月・雪（本体は最後の 1 枚を雪に使う。obj/field.cc）
FIELD_IMAGES = len(grain_field_art.SEASONS)

GRAIN_FARM = dict(
    key="grain_farm", name="pak256_grain_farm", w=2, h=2,
    # 建物: (x0, y0, x1, y1, 高さ m, 色)。タイル単位
    seasons=2, layouts=4, lit=True, png_by="blender/render_grain_farm.py",
    dat={
        "location": "Land", "mapcolor": 31, "distributionweight": 1,
        "outputgood": ["grain"], "outputcapacity": [800],
        "productivity": 225, "range": 80,
        "electricity_amount": 0, "electricity_boost": 0,
        "mail_demand": 0, "mail_boost": 0, "passenger_demand": 8, "passenger_boost": 500,
        "fields": FIELD_NAME, "production_per_field": 5,
        "min_fields": 8, "start_fields": 12, "max_fields": 12, "probability_to_spawn": 0,
        "needs_ground": 1, "intro_year": 1870,
        # 音（docs/sound.md）
        "sound": "pak256_threshing.wav", "sound_interval": 8000,
    },
    note="穀物の農場。2x2 タイル。農地を持つ。値は pak128 の grain_farm_w_fields が目安",
)

FACTORY_CHIMNEY = (9.3, 11.7, 33.3, 35.7, 28.0)  # 煙突の口の x0, x1, y0, y1（m）と上端の高さ（m）。blender/food_factory.py の STACK と同じ値

FOOD_FACTORY = dict(
    key="food_factory", name="pak256_food_factory", w=3, h=3, seasons=2, layouts=4,
    lit=True,
    png_by="blender/render_food_factory.py",  # 絵は Blender（#1605）。ここは表だけ書く
    chimney=FACTORY_CHIMNEY,  # tools/test_smoke.py が、表の煙の位置と合うかを見る
    dat={
        "location": "Land", "mapcolor": 220, "distributionweight": 1,
        "inputgood": ["grain"], "inputcapacity": [5000], "inputsupplier": [0], "inputfactor": [125],
        "outputgood": ["canned_food"], "outputcapacity": [800],
        "productivity": 400, "range": 100,
        "electricity_amount": 50, "electricity_boost": 1000,
        "mail_demand": 5, "mail_boost": 200, "passenger_demand": 20, "passenger_boost": 500,
        "needs_ground": 1, "intro_year": 1870,
        # 煙（objects/smoke/。docs/smoke.md）
        "smoke": "pak256_smoke_chimney",
        "smoketile": art.smoke_places(FACTORY_CHIMNEY, 3, 4)[0],
        "smokeoffset": art.smoke_places(FACTORY_CHIMNEY, 3, 4)[1],
        "smokeuplift": 14, "smokelifetime": 6000,
        # 音（docs/sound.md）
        "sound": "pak256_cannery.wav", "sound_interval": 8000,
    },
    note="食品工場。煉瓦のサイロ 4 本と昇降機の塔・缶詰の棟と荷台・ボイラー室の煙突（28m）・穀物の荷受けの上屋・事務所。3x3 タイル。穀物を受けて加工食品を出す。値は pak128 の cannery・food_processing_plant が目安",
)


def store(key, name, intro, retire, roof, note):
    dat = {
        "location": "City", "mapcolor": 143, "distributionweight": 1,
        "inputgood": ["canned_food"], "inputcapacity": [6000], "inputsupplier": [0], "inputfactor": [100],
        "productivity": 350, "range": 200,
        "electricity_amount": 0, "electricity_boost": 0,
        "mail_demand": 50, "mail_boost": 500, "passenger_demand": 200, "passenger_boost": 1500,
        "needs_ground": 1, "intro_year": intro,
        # 音（docs/sound.md）。家具店と同じ、店の扉の鈴
        "sound": "pak256_shop.wav", "sound_interval": 12000,
    }
    if retire:
        dat["retire_year"] = retire
    return dict(key=key, name=name, w=2, h=2, boxes=[(0.2, 0.2, 1.8, 1.2, 7.0, roof)], ground=(150, 146, 138),
                dat=dat, note=note)


STORE_OLD = store("food_store_1900", "pak256_food_store_1900", 1870, 1960, (120, 64, 48),
                  "食料品店（1959 年までの形。仮の絵）。2x2 タイル。値は pak128 の supermarket が目安")
STORE_NEW = store("food_store", "pak256_food_store", 1960, None, (60, 110, 96),
                  "食料品店（1960 年からのスーパー。仮の絵）。2x2 タイル。値は pak128 の supermarket が目安")

OBJECTS = [GRAIN_FARM, FOOD_FACTORY, STORE_OLD, STORE_NEW]
for _o in OBJECTS:
    if "png_by" not in _o:
        _o["art"] = "仮の色の面"

# 食料品店の 2 形は本番の絵（#1606）。PNG は blender/ が描き、ここは表だけを書く
for _o in (STORE_OLD, STORE_NEW):
    _o.update(art="Blender", seasons=2, layouts=4, lit=True, png_by=f"blender/render_{_o['key']}.py")
    _o["note"] = _o["note"].replace("。仮の絵）", "）")
    _o["height_clearance"] = 1   # 配置 0 の段数。市場の館は回すと屋根が高く写り、2 段になる


def quad(d, x0, y0, x1, y1, z, color):
    d.polygon([art.db.P(x0, y0, z), art.db.P(x1, y0, z), art.db.P(x1, y1, z), art.db.P(x0, y1, z)], fill=color)


def box(d, x0, y0, x1, y1, z, color):
    """手前の 2 面（+y と +x）と屋根だけの箱。"""
    shade = lambda k: tuple(int(c * k) for c in color) + (255,)
    d.polygon([art.db.P(x0, y1, 0), art.db.P(x1, y1, 0), art.db.P(x1, y1, z), art.db.P(x0, y1, z)], fill=shade(0.8))
    d.polygon([art.db.P(x1, y0, 0), art.db.P(x1, y1, 0), art.db.P(x1, y1, z), art.db.P(x1, y0, z)], fill=shade(0.6))
    quad(d, x0, y0, x1, y1, z, shade(1.0))


def sheet(o):
    """タイルごとのセル（列 = x、行 = y）を並べた絵。箱はタイルの中に収める。"""
    img = Image.new("RGBA", (CELL * o["w"], CELL * o["h"]))
    for ty in range(o["h"]):
        for tx in range(o["w"]):
            cell = Image.new("RGBA", (CELL, CELL))
            d = ImageDraw.Draw(cell)
            quad(d, 0, 0, 1, 1, 0, o["ground"] + (255,))
            for x0, y0, x1, y1, z, color in o["boxes"]:
                ax, ay = max(x0 - tx, 0), max(y0 - ty, 0)
                bx, by = min(x1 - tx, 1), min(y1 - ty, 1)
                if ax < bx and ay < by:
                    box(d, ax, ay, bx, by, z, color)
            img.paste(cell, (CELL * tx, CELL * ty))
    return img


def field_table():
    lines = [
        "# 農地（穀物の農場の畑）。この表と PNG は draw_food_chain.py が書き出す。直すときはスクリプトを直して流し直す。",
        "obj: field",
        f"name: {FIELD_NAME}",
        "copyright: pak256.LongScale チーム",
        "image:   # 0〜3 は 1〜12 月を 4 つに分けた姿、4 は雪",
    ]
    lines += [f"  {i}: grain_field.0.{i}" for i in range(FIELD_IMAGES)]
    return "\n".join(lines) + "\n"


def main():
    art.write(HERE, OBJECTS, "draw_food_chain.py")
    for o in OBJECTS:
        if "png_by" not in o:   # Blender で描く物（blender/render_*.py）
            sheet(o).save(os.path.join(HERE, o["key"] + ".png"))
    grain_field_art.field_sheet().save(os.path.join(HERE, "grain_field.png"))
    with open(os.path.join(HERE, "grain_field.yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(field_table())


if __name__ == "__main__":
    main()
