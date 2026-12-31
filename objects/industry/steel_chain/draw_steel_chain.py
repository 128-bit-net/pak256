"""鉄鉱山・製鉄所・建材店の表を書き出す（docs/industry.md）。MIT License。

- 座標とシートの並び、表を書く部品は ../industry_art.py。

使い方（Pillow が要る。書き出した表は git に入れる）:
    python -X utf8 objects/industry/steel_chain/draw_steel_chain.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import industry_art as art  # noqa: E402


IRON_MINE = dict(
    key="iron_mine", name="pak256_iron_mine", w=3, h=3, seasons=2, layouts=4,
    lit=True, png_by="blender/render_iron_mine.py",
    dat={
        "location": "Land", "mapcolor": 178, "distributionweight": 1,
        "outputgood": ["Eisenerz"], "outputcapacity": [900],
        "productivity": 800, "range": 80,
        "electricity_amount": 400, "electricity_boost": 800,
        "mail_demand": 0, "mail_boost": 0, "passenger_demand": 40, "passenger_boost": 500,
        "needs_ground": 1, "intro_year": 1600,
        "sound": "pak256_coal_mine.wav", "sound_interval": 8000,
    },
    note="鉄鉱山。3x3 タイル。値は pak128 の Erzbergwerk に合わせた（足跡は 5x5 から 3x3）",
)

STACK = (24.0, 24.0, 74.8, 74.8, 30.5)  # 平炉の真ん中の煙突の x0, x1, y0, y1（m）と口の高さ

STEEL_MILL = dict(
    key="steel_mill", name="pak256_steel_mill", w=4, h=4, seasons=2, layouts=4, cell=512,  # 回すと高炉と煙突が 256 のセルの上へはみ出す
    height_clearance=3,  # 配置 0 の段数。回すと高炉が奥へ行き 4〜5 段になる

    lit=True, png_by="blender/render_steel_mill.py",
    chimney=STACK,
    dat={
        "location": "Land", "mapcolor": 23, "distributionweight": 1,
        "inputgood": ["Eisenerz", "Kohle"], "inputcapacity": [12000, 3000], "inputsupplier": [0, 0],
        "inputfactor": [200, 50],
        "outputgood": ["Stahl"], "outputcapacity": [600],
        "productivity": 350, "range": 100,
        "electricity_amount": 800, "electricity_boost": 1000,
        "mail_demand": 5, "mail_boost": 200, "passenger_demand": 100, "passenger_boost": 500,
        "needs_ground": 1, "intro_year": 1856,
        "smoke": "pak256_smoke_chimney",
        "smoketile": art.smoke_places(STACK, 4, 4)[0], "smokeoffset": art.smoke_places(STACK, 4, 4)[1],
        "smokeuplift": 14, "smokelifetime": 6000,
        "sound": "pak256_steel_mill.wav", "sound_interval": 10000,
    },
    note="製鉄所。4x4 タイル。値は pak128 の steel_mill に合わせた（置き場所は郊外）",
)


def yard(key, name, intro, retire, note):
    dat = {
        "location": "City", "mapcolor": 7, "distributionweight": 1,
        "inputgood": ["Stahl", "Bretter"], "inputcapacity": [400, 1200], "inputsupplier": [0, 0],
        "inputfactor": [100, 100],
        "productivity": 400, "range": 140,
        "electricity_amount": 10, "electricity_boost": 100,
        "mail_demand": 20, "mail_boost": 500, "passenger_demand": 50, "passenger_boost": 1200,
        "needs_ground": 1, "intro_year": intro,
        "sound": "pak256_yard.wav", "sound_interval": 12000,
    }
    if retire:
        dat["retire_year"] = retire
    return dict(key=key, name=name, w=2, h=2, seasons=2, layouts=4, lit=True, png_by=f"blender/render_{key}.py", dat=dat, note=note)


YARD_B = yard("builders_yard_b", "pak256_builders_yard_1880", 1856, 1960,
              "建材店（20 世紀の前半の形）。2x2。値は pak128 の MaterialsWholesales が目安。違いは docs/industry.md")
YARD_A = yard("builders_yard", "pak256_builders_yard", 1960, None,
              "建材店（1960 年からの形）。2x2。値は pak128 の MaterialsWholesales が目安。違いは docs/industry.md")

OBJECTS = [IRON_MINE, STEEL_MILL, YARD_B, YARD_A]


def main():
    art.write(HERE, OBJECTS, "draw_steel_chain.py")


if __name__ == "__main__":
    main()
