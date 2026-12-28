"""炭鉱と石炭火力の発電所の表を書き出す（docs/industry.md）。MIT License。絵は Blender が描く（blender/render_*.py。#831・#866）。

- 産業は複数のタイルにまたがる（炭鉱 2x2、発電所 3x3）。座標とシートの並び、表を書く部品は
  ../industry_art.py。

使い方（Pillow が要る。書き出した表は git に入れる）:
    python -X utf8 objects/industry/coal_chain/draw_industry.py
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

smoke_place = art.smoke_place  # tools/test_smoke.py も引く


# ---- 炭鉱（2x2 タイル = 52.8m 四方）。立坑の櫓・巻上げ小屋・積込み小屋・石炭の山 ----


MINE = dict(
    key="coal_mine", name="pak256_coal_mine", w=2, h=2, seasons=2, layouts=4,
    lit=True,
    # 櫓の滑車の輻が回る。コマは 4 で、1 コマ animation_time ミリ秒。
    # 滑車の写るタイルは配置ごとに違う（櫓が高いので、回したタイルと同じにならない。描いて分かった物。違えば trim が止める）
    anim={"phases": 4, "time": 200, "tiles": {0: [(0, 0)], 1: [(0, 1)], 2: [(0, 0), (1, 1)], 3: [(1, 0)]}},
    png_by="blender/render_coal_mine.py",  # 絵は Blender（#866）。ここは表だけ書く
    dat={
        "location": "Land", "mapcolor": 176, "distributionweight": 1,
        "outputgood": ["Kohle"], "outputcapacity": [300],
        "productivity": 80, "range": 50,
        "electricity_amount": 150, "electricity_boost": 800,
        "mail_demand": 0, "mail_boost": 0, "passenger_demand": 20, "passenger_boost": 500,
        "needs_ground": 1, "intro_year": 1700,
        # 音（docs/sound.md）。生産しているあいだ、sound_interval ミリ秒より間を空けて鳴る
        "sound": "pak256_coal_mine.wav", "sound_interval": 8000,
    },
    note="炭鉱。立坑の櫓（高さ 17m）・巻上げ小屋・積込み小屋・石炭の山。2x2 タイル。値は pak128 の shaft_coal_mine に合わせた",
)


# 本体は、名前が「kraftwerk」で終わる産業を発電所と見なす（descriptor/reader/factory_reader.cc）。名前を変えない。
# ---- 石炭火力の発電所（3x3 タイル = 79.2m 四方）。ボイラー棟・タービン棟・煙突・石炭置き場・開閉所 ----

CHIMNEY = (40, 44, 12, 16, 28.0)  # 煙突の x0, x1, y0, y1（m）と上端の高さ（m）


PLANT = dict(
    key="coal_power_plant", name="pak256_coal_kraftwerk", w=3, h=3, seasons=2, layouts=4,
    lit=True,
    png_by="blender/render_coal_power_plant.py",  # 絵は Blender（#831）。ここは表だけ書く
    chimney=CHIMNEY,  # 煙突を持つ物は寸法を持つ。tools/test_smoke.py が、表の煙の位置と合うかを見る
    dat={
        "location": "Land", "mapcolor": 131, "distributionweight": 2,
        "productivity": 600, "range": 40,
        "electricity_amount": 800, "electricity_boost": 0,
        "mail_demand": 5, "mail_boost": 500, "passenger_demand": 20, "passenger_boost": 800,
        "inputgood": ["Kohle"], "inputcapacity": [8000], "inputsupplier": [0], "inputfactor": [50],
        "needs_ground": 1, "intro_year": 1890,
        # 音（docs/sound.md）
        "sound": "pak256_power_plant.wav", "sound_interval": 12000,
        # 煙（objects/smoke/。docs/smoke.md）。lifetime はミリ秒、uplift は昇る速さ
        "smoke": "pak256_smoke_chimney",
        "smoketile": art.smoke_places(CHIMNEY, 3, 4)[0],
        "smokeoffset": art.smoke_places(CHIMNEY, 3, 4)[1],
        "smokeuplift": 14, "smokelifetime": 6000,
    },
    note="石炭火力の発電所。ボイラー棟（20m）・タービン棟・煙突（28m）・石炭置き場。3x3 タイル。値は pak128 の old_powerplant_kraftwerk に合わせた",
)

OBJECTS = [MINE, PLANT]


def main():
    art.write(HERE, OBJECTS, "draw_industry.py")


if __name__ == "__main__":
    main()
