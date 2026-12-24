"""油田・製油所・給油所の表を書き出す（docs/industry.md）。MIT License。

- 座標とシートの並び、描く部品、表を書く部品は ../industry_art.py。

使い方（Pillow が要る。書き出した表は git に入れる）:
    python -X utf8 objects/industry/oil_chain/draw_oil_chain.py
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

CONCRETE = (166, 164, 158)


def scene_box(t, snow=False):
    size = t.tx  # 仮の絵。本番の絵は Blender が描く
    t.box(2, 24, 2, 24, 0, 6.0, (140, 140, 140 + size), CONCRETE)


OIL_FIELD = dict(
    key="oil_field", name="pak256_oil_field", w=2, h=2, seasons=2, scene=scene_box,
    lit=True,
    # ポンプの首振り。8 コマで 1 往復（2 秒）。ポンプの腕と頭が 4 つのタイルすべてに掛かる
    anim={"phases": 8, "time": 250, "tiles": [(0, 0), (1, 0), (0, 1), (1, 1)]},
    png_by="blender/render_oil_field.py",
    dat={
        "location": "Land", "mapcolor": 76, "distributionweight": 1,
        "outputgood": ["Oel"], "outputcapacity": [800],
        "productivity": 300, "range": 100,
        "electricity_amount": 40, "electricity_boost": 800,
        "mail_demand": 0, "mail_boost": 0, "passenger_demand": 20, "passenger_boost": 500,
        "needs_ground": 1, "intro_year": 1828,
    },
    note="油田。2x2 タイル。値は pak128 の Oelfeld に合わせた",
)

STACK = (42.45, 44.75, 11.45, 13.75, 29.0)  # 煙突の x0, x1, y0, y1（m）と上端の高さ

REFINERY = dict(
    key="refinery", name="pak256_refinery", w=3, h=3, seasons=2, scene=scene_box,
    lit=True, png_by="blender/render_refinery.py",
    chimney=STACK,
    dat={
        "location": "Land", "mapcolor": 58, "distributionweight": 1,
        "inputgood": ["Oel"], "inputcapacity": [12000], "inputsupplier": [0], "inputfactor": [150],
        "outputgood": ["Gasoline"], "outputcapacity": [800], "outputfactor": [80],
        "productivity": 500, "range": 100,
        "electricity_amount": 100, "electricity_boost": 1000,
        "mail_demand": 10, "mail_boost": 200, "passenger_demand": 100, "passenger_boost": 500,
        "needs_ground": 1, "intro_year": 1856,
        "smoke": "pak256_smoke_chimney",
        "smoketile": {0: art.smoke_place(STACK)[0]}, "smokeoffset": {0: art.smoke_place(STACK)[1]},
        "smokeuplift": 14, "smokelifetime": 6000,
    },
    note="製油所。3x3 タイル。値は pak128 の Raffinerie に合わせた（出力はガソリンだけ）",
)


def station(key, name, intro, retire, note):
    dat = {
        "location": "City", "mapcolor": 28, "distributionweight": 1,
        "inputgood": ["Gasoline"], "inputcapacity": [100], "inputsupplier": [0], "inputfactor": [100],
        "productivity": 100, "range": 50,
        "electricity_amount": 0, "electricity_boost": 0,
        "mail_demand": 10, "mail_boost": 500, "passenger_demand": 50, "passenger_boost": 1200,
        "needs_ground": 1, "intro_year": intro,
    }
    if retire:
        dat["retire_year"] = retire
    return dict(key=key, name=name, w=1, h=1, seasons=2, scene=scene_box, lit=True, png_by=f"blender/render_{key}.py", dat=dat, note=note)


GAS_A = station("gas_station_a", "pak256_gas_station_1930", 1921, 1970,
                "給油所（1930 年代の形）。1x1。値は pak128 の TANKE1 が目安。違いは docs/industry.md")
GAS_B = station("gas_station_b", "pak256_gas_station", 1970, None,
                "給油所（1970 年代以降の形）。1x1。値は pak128 の TANKE2 が目安。違いは docs/industry.md")

OBJECTS = [OIL_FIELD, REFINERY, GAS_A, GAS_B]


def main():
    art.write(HERE, OBJECTS, "draw_oil_chain.py")


if __name__ == "__main__":
    main()
