"""街の車（本体の obj: citycar。街の中を勝手に走る自家用車）の表を書き出す（docs/vehicles.md の「街の車」・#173）。MIT License。

絵は blender/render_citycars.py が Blender で描く（`<stem>.png`。2048x256。8 方向を 256px のセルに横に並べたシート。#939）。
大きさは道路の車両と同じ決まり（pak128 の同じ種類の手本の 2 倍。docs/standards.md の 4 章）で、`target_px`（長さ・幅・高さ）に描く。
citycar の dat には `length` が無いので、描く長さは `target_px` の長さをそのまま単位に直す（端数のまま）。
1930 年ごろの 3 台は pak128 の手本の 2 倍（`reference`・`ref_px`）。1960・1990・2015 年ごろの車（#1203）は手本を持たず、
長さ 46〜60px・幅 22px・高さ 14〜20px を形に合わせて決めた（docs/vehicles.md の「街の車」）。退役の年の無い車は `retire_year` を None にする。
描画位置は道路の車両と同じ（右側の車線・車体の前の端が基準点）。本体は左側通行のずれを道路の車両と同じに足す
（`private_car_t::get_screen_offset`）。表を `<stem>.yaml` に書く。車を足すときは `CARS` に 1 件足し、
blender/ にモデルを足し、docs/vehicles.md の表に 1 行足す。

使い方（書き出した表は git に入れる）:
    python -X utf8 objects/citycar/citycars/draw_citycars.py
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vehicles as V  # noqa: E402

# 車の表。値（distributionweight・speed）と大きさの手本は pak128 の citycars（docs/vehicles.md の表）。
CARS = [
    {
        "name": "pak256_citycar_small", "stem": "small", "title": "小型の街の車",
        "reference": "MS_30s_car_white", "ref_px": (24, 11, 8.5), "target_px": (48, 22, 17),
        "distributionweight": 3, "speed": 50, "intro_year": 1930, "retire_year": 1966,
    },
    {
        "name": "pak256_citycar_sedan", "stem": "sedan", "title": "セダンの街の車",
        "reference": "ms_1932_dodge_green", "ref_px": (27, 11, 7.5), "target_px": (54, 22, 15),
        "distributionweight": 3, "speed": 50, "intro_year": 1930, "retire_year": 1966,
    },
    {
        "name": "pak256_citycar_large", "stem": "large", "title": "大型の街の車",
        "reference": "MS_28_mercedes_brown", "ref_px": (32, 11, 7.5), "target_px": (64, 22, 15),
        "distributionweight": 3, "speed": 50, "intro_year": 1930, "retire_year": 1966,
    },
    {
        "name": "pak256_citycar_compact_1960", "stem": "compact_1960", "title": "1960 年の小型の街の車",
        "target_px": (46, 22, 16),
        "distributionweight": 3, "speed": 80, "intro_year": 1958, "retire_year": 1993,
    },
    {
        "name": "pak256_citycar_sedan_1960", "stem": "sedan_1960", "title": "1960 年のセダンの街の車",
        "target_px": (60, 22, 14),
        "distributionweight": 3, "speed": 80, "intro_year": 1958, "retire_year": 1993,
    },
    {
        "name": "pak256_citycar_wagon_1960", "stem": "wagon_1960", "title": "1960 年のステーションワゴンの街の車",
        "target_px": (57, 22, 15),
        "distributionweight": 3, "speed": 80, "intro_year": 1958, "retire_year": 1993,
    },
    {
        "name": "pak256_citycar_hatchback_1990", "stem": "hatchback_1990", "title": "1990 年のハッチバックの街の車",
        "target_px": (48, 22, 15),
        "distributionweight": 3, "speed": 100, "intro_year": 1986, "retire_year": 2018,
    },
    {
        "name": "pak256_citycar_sedan_1990", "stem": "sedan_1990", "title": "1990 年のセダンの街の車",
        "target_px": (56, 22, 14),
        "distributionweight": 3, "speed": 100, "intro_year": 1986, "retire_year": 2018,
    },
    {
        "name": "pak256_citycar_minivan_1990", "stem": "minivan_1990", "title": "1990 年のミニバンの街の車",
        "target_px": (54, 22, 19),
        "distributionweight": 3, "speed": 100, "intro_year": 1986, "retire_year": 2018,
    },
    {
        "name": "pak256_citycar_tall_2015", "stem": "tall_2015", "title": "2015 年のハイトワゴンの街の車",
        "target_px": (46, 22, 20),
        "distributionweight": 3, "speed": 100, "intro_year": 2012, "retire_year": None,
    },
    {
        "name": "pak256_citycar_suv_2015", "stem": "suv_2015", "title": "2015 年の SUV の街の車",
        "target_px": (55, 22, 19),
        "distributionweight": 3, "speed": 100, "intro_year": 2012, "retire_year": None,
    },
    {
        "name": "pak256_citycar_electric_2015", "stem": "electric_2015", "title": "2015 年の電気自動車の街の車",
        "target_px": (57, 22, 15),
        "distributionweight": 3, "speed": 100, "intro_year": 2012, "retire_year": None,
    },
]


def size_m(spec):
    """絵の車体の大きさ（長さ・幅・高さ）。長さは単位（端数のまま）、幅と高さは m。"""
    length_px, width_px, height_px = spec["target_px"]
    units = length_px / V.PX_PER_UNIT_SIDE
    width_m = width_px / V.PX_PER_UNIT_SIDE * V.M_PER_UNIT
    height_m = height_px / V.PX_PER_M_Z
    return units, width_m, height_m


def footprint(spec, direction):
    units, width_m, _ = size_m(spec)
    return V.footprint(direction, units, width_m, V.FRONT_UNITS)


def yaml_lines(spec):
    """表（yaml）の全文。citycar に length・emptyimage は無い（makeobj の citycar_writer のキー）。"""
    stem = spec["stem"]
    if "reference" in spec:
        size_note = f"# 画面の大きさは pak128 の手本（{spec['reference']}）の 2 倍（docs/vehicles.md の「街の車」）。値は手本に合わせた。"
    else:
        size_note = "# 画面の大きさと値は docs/vehicles.md の「街の車」で決めた物（pak128 の手本は使わない）。"
    retire = [] if spec["retire_year"] is None else [f"retire_year: {spec['retire_year']}", "retire_month: 1"]
    lines = [
        f"# {spec['title']}。この表は draw_citycars.py が書き出し、絵は blender/render_citycars.py が描く。直すときはスクリプトを直して流し直す。",
        size_note,
        "obj: citycar",
        f"name: {spec['name']}",
        "copyright: pak256.LongScale チーム",
        f"distributionweight: {spec['distributionweight']}",
        f"intro_year: {spec['intro_year']}",
        "intro_month: 1",
        *retire,
        f"speed: {spec['speed']}",
        "image:            # 向きごとの絵",
    ]
    for i, direction in enumerate(V.DIRECTIONS):
        lines.append(f"  {direction}: {stem}.0.{i}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=HERE, help="書き出す場所（既定はこのフォルダ）")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    for spec in CARS:
        path = os.path.join(args.out, spec["stem"] + ".yaml")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(yaml_lines(spec))
        print("wrote", path)


if __name__ == "__main__":
    main()
