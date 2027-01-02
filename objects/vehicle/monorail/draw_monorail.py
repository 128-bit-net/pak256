"""モノレールの車両（跨座式）の表を書き出す（docs/vehicles.md の「モノレールの車両」・#156）。MIT License。
絵は Blender で描き（monorail/blender/。docs/blender-art.md・#764）、ここでは表だけを書く。

- 軌道は AMI の 256 版の跨座式の桁（`ami_monorail_straddle`。幅 0.085 タイル = 2.24m、上面は地面から 1.85m）。
  車体は桁をまたぐ形で、裾（スカート）を地面の高さまで下ろして桁の側面を隠す。車体の端の面は、桁の通る所を空ける。
- 長さと描画位置は tools/vehicles.py の線路の車両と同じ決まり（線路の中心に描く。`footprint(centered=True)`）。
  幅と高さは、実物の値に線路の車両の倍率（`RAIL_WIDTH_SCALE`・`RAIL_HEIGHT_SCALE`）を掛けて描く。
- 15m の車体は length=9 で、どの向きも 256px のセルに収まる。
- 貨物の動力車と貨車（コンテナ・ホッパー車・タンク車。#1080・#1174）は、同じ並びで絵のスクリプトは別（<名前>/blender/）。貨車は 2 行目からが積んだ絵。
- 8 方向を 256px のセルに横に並べたシート（2048x256。積んだ絵のある貨車は行が増える）が `<名前>/<名前>.png`、表が `<名前>/<名前>.yaml`。

使い方（書き出した表は git に入れる）:
    python -X utf8 objects/vehicle/monorail/draw_monorail.py
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import vehicle_art  # noqa: E402
import vehicles as V  # noqa: E402

WIDTH_M = 3.0
HEIGHT_M = 5.0  # 裾の下端（地面）から屋根まで
FLOOR_M = 2.0  # 客室の床の下面（裾の上端）
# AMI の跨座式の桁（addons/ami の sheetlib/monorail_parts.py: 幅 0.85・上面 0.7。1 タイル = 10）。描いた寸法の m
BEAM_WIDTH_M = 0.85 / 10 * V.M_PER_TILE
BEAM_TOP_M = 0.7 / 10 * V.M_PER_TILE
# 貨車は、動力車か貨車の後ろにだけつながる
WAGON_PREV = ["pak256_monorail_cargo_motor", "pak256_monorail_cargo_motor_1985", "pak256_monorail_container_wagon", "pak256_monorail_coal_wagon", "pak256_monorail_oil_wagon"]
VEHICLES = [
    {
        "name": "pak256_monorail", "dir": "monorail", "stem": "monorail", "title": "モノレール",
        "real_length_m": 15.0,
        "engine_type": "diesel", "sound": "pak256_monorail.wav",
        "payload": 65, "power": 60, "speed": 50, "gear": 150, "weight": 13,
        "night_lights": True,  # 夜の窓・前照灯・尾灯（tools/lights.py。#963）
        "freight": "Passagiere",
        "cost": 1300000, "runningcost": 19, "intro_year": 1930, "retire_year": 1968,  # 引退年 = 後継（emu_1960）の登場年 1960 + 8（#1808）
    },
    # 旅客の 2 代目・3 代目（#1808）。手本と値は docs/vehicles.md の「モノレールの車両」
    {
        "name": "pak256_monorail_emu_1960", "dir": "emu_1960", "stem": "emu_1960", "title": "モノレール 2 形",
        "real_length_m": 15.0,
        "engine_type": "diesel", "sound": "pak256_monorail.wav",
        "payload": 80, "power": 80, "speed": 65, "gear": 150, "weight": 16,
        "night_lights": True,
        "freight": "Passagiere",
        "cost": 1500000, "runningcost": 18, "intro_year": 1960, "retire_year": 1993,  # 引退年 = 後継（emu_1985）の登場年 1985 + 8
    },
    {
        "name": "pak256_monorail_emu_1985", "dir": "emu_1985", "stem": "emu_1985", "title": "モノレール 3 形",
        "real_length_m": 15.0,
        "engine_type": "diesel", "sound": "pak256_monorail.wav",
        "payload": 82, "power": 330, "speed": 100, "gear": 80, "weight": 18,
        "night_lights": True,
        "freight": "Passagiere",
        "cost": 3250000, "runningcost": 29, "intro_year": 1985, "retire_year": 2023,  # 引退年 = 後継（emu_2015）の登場年 2015 + 8
    },
    {
        "name": "pak256_monorail_emu_2015", "dir": "emu_2015", "stem": "emu_2015", "title": "無人運転モノレール",
        "real_length_m": 15.0,
        "engine_type": "diesel", "sound": "pak256_monorail.wav",
        "payload": 87, "power": 500, "speed": 125, "gear": 100, "weight": 22,
        "night_lights": True,
        "freight": "Passagiere",
        "cost": 4680000, "runningcost": 30, "intro_year": 2015,
    },
    # 貨物の列車（#1080）。pak128 に貨物のモノレールが無いので、値は docs/balance.md の 1.2 で決めた（docs/vehicles.md の表）
    {
        "name": "pak256_monorail_cargo_motor", "dir": "cargo_motor", "stem": "cargo_motor", "title": "モノレールの貨物の動力車",
        "real_length_m": 10.0,
        "engine_type": "diesel", "sound": "pak256_monorail.wav",
        "freight": "None", "payload": 0, "power": 300, "speed": 50, "gear": 150, "weight": 13,
        "night_lights": True,
        "cost": 4000000, "runningcost": 100, "intro_year": 1930, "retire_year": 1993,  # 引退年 = 後継（cargo_motor_1985）の登場年 1985 + 8
    },
    {
        "name": "pak256_monorail_cargo_motor_1985", "dir": "cargo_motor_1985", "stem": "cargo_motor_1985", "title": "モノレールの貨物の動力車 2 形",
        "real_length_m": 10.0,
        "engine_type": "diesel", "sound": "pak256_monorail.wav",
        "freight": "None", "payload": 0, "power": 700, "speed": 100, "gear": 150, "weight": 16,
        "night_lights": True,
        "cost": 7000000, "runningcost": 150, "intro_year": 1985,
    },
    {
        "name": "pak256_monorail_container_wagon", "dir": "container_wagon", "stem": "container_wagon", "title": "モノレールのコンテナの貨車",
        "real_length_m": 15.0,
        "freight": "Moebel", "payload": 20, "power": 0, "speed": 100, "gear": 100, "weight": 16,
        "cost": 999000, "runningcost": 15, "intro_year": 1930,
        "freight_image": True,  # シートの 0 行 = 空、1 行 = 積み
        "constraint_prev": WAGON_PREV,  # 先頭にならない
    },
    # 石炭のホッパー車とタンク車（#1174）。値は線路の石炭車・タンク車と同じ（家具の貨車が線路の混載貨車と同じ値なので、比を 1 にそろえる）
    {
        "name": "pak256_monorail_coal_wagon", "dir": "hopper_wagon", "stem": "hopper_wagon", "title": "モノレールの石炭のホッパー車",
        "real_length_m": 15.0,
        "freight": "Kohle", "payload": 20, "power": 0, "speed": 100, "gear": 100, "weight": 13,
        "cost": 350000, "runningcost": 10, "intro_year": 1930,
        "freight_image": True,  # シートの 0 行 = 空、1 行 = 石炭、2 行 = 鉄鉱石
        "freight_types": vehicle_art.BULK_TYPES,
        "value_note": "# 値は線路の石炭車（pak256_coal_wagon）と同じ（docs/vehicles.md の表）。",
        "constraint_prev": WAGON_PREV,
    },
    {
        "name": "pak256_monorail_oil_wagon", "dir": "tank_wagon", "stem": "tank_wagon", "title": "モノレールのタンク車",
        "real_length_m": 15.0,
        "freight": "Oel", "payload": 15, "power": 0, "speed": 100, "gear": 100, "weight": 7,
        "cost": 359000, "runningcost": 7, "intro_year": 1930,
        "value_note": "# 値は線路のタンク車（pak256_oil_wagon）と同じ（docs/vehicles.md の表）。",
        "constraint_prev": WAGON_PREV,
    },
]


VALUE_NOTE = {True: "# 値は pak128 のモノレールの車両の機能上の数値に合わせた（docs/vehicles.md の表）。",
              False: "# 値は pak128 に手本が無いので docs/balance.md の 1.2 で決めた（docs/vehicles.md の表）。"}


def length_of(spec):
    return V.length_units(spec["real_length_m"])


def yaml_lines(spec):
    length = length_of(spec)
    stem = spec["stem"]
    lines = [
        f"# {spec['title']}（跨座式）。この表は draw_monorail.py が書き出す（絵は blender/ の render_{stem}.py）。直すときはスクリプトを直して流し直す。",
        f"# 実物 {spec['real_length_m']:g}m ÷ 1.65 = {spec['real_length_m'] / V.M_PER_UNIT:.2f} → length {length}（docs/vehicles.md）。",
        spec.get("value_note") or VALUE_NOTE[spec["freight"] == "Passagiere"],
        *vehicle_art.dat_lines(spec, "monorail_track", length),
    ]
    if "constraint_prev" in spec:  # 先頭にならない車両
        lines += ["constraint:", "  prev:"]
        lines += [f"    {i}: {name}" for i, name in enumerate(spec["constraint_prev"])]
    lines.append("emptyimage:       # 向きごとの絵")
    for i, direction in enumerate(V.DIRECTIONS):
        lines.append(f"  {direction}: {stem}.0.{i}")
    lines += vehicle_art.freight_lines(lambda row, i: f"{stem}.{row}.{i}", spec.get("freight_types"), spec.get("freight_image", False),
                                       comment="積み荷を積んだ絵（シートの 2 行目）")
    return "\n".join(lines) + "\n"


def write_table(spec, out):
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, spec["stem"] + ".yaml")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(yaml_lines(spec))
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="表を書くフォルダ（省くと車両のフォルダ）")
    ap.add_argument("--only", action="append", default=[], help="この name の車両だけ書く（何度でも）")
    args = ap.parse_args()
    for spec in vehicle_art.select(VEHICLES, args.only):
        write_table(spec, args.out or os.path.join(HERE, spec["dir"]))


if __name__ == "__main__":
    main()
