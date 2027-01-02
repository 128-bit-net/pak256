"""路面電車の表を書き出す（docs/vehicles.md の「路面電車」・#153）。MIT License。
絵は Blender で描き（<dir>/blender/。docs/blender-art.md・#764）、ここでは表だけを書く。

- 線路の車両の決まり（docs/standards.md の 4 章）で描く。車線のずれは付けず、線路（道路に敷いた軌道では道路の中央）の
  中心に描く（`footprint(centered=True)`。本体は路面電車を線路の車両として描く）。
- 画面の長さと幅は pak128.Japan の路面電車（`Toden 400`）の 2 倍に合わせる。長さは実物の換算（12m → length 7）、幅と高さは
  実物の値に `tools/vehicles.py` の `RAIL_WIDTH_SCALE`・`RAIL_HEIGHT_SCALE` を掛ける。手本の絵の高さは集電装置（屋根の上の
  ポール）を含むので高さの目標にせず、屋根の高さだけにする。集電装置は、pak256 の架線の線の高さに届くように描く。
- 7 単位の車体は 256 のセルに収まる（`cell_size` は書かない）。
- 車両は `SPECS`（`SPEC1900` = 初期の路面電車・#1407、`SPEC` = 路面電車、`SPEC2` = 市電。路面電車の世代 2・#679）。車両ごとに 8 方向のセルを横に並べたシート
  （2048x256）が `<dir>/<stem>.png`、表が `<dir>/<stem>.yaml`（`tramcar/`・`city_tram/`）。

使い方（書き出した表は git に入れる）:
    python -X utf8 objects/vehicle/tram/draw_tram.py
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import vehicle_art  # noqa: E402
import vehicles as V  # noqa: E402

WIDTH_M = 2.2
HEIGHT_M = 3.5
FLOOR_M = 0.7  # 床の下面（台車の上）
BOGIE_WIDTH_M = 1.8
TARGET_PX = (82, 22, 25)  # 長さ・幅は Toden 400（41,11）の 2 倍。高さは屋根まで（3.5m × 1.2 = 約 25px）
# 路面電車の架線のトロリ線の高さ（地面からの画面の px。集電装置の舟はここに届く）。infra/tram/dims.json の catenary.wire_z 6.0m ×
# 5.94px/m（判断 74）。架線の高さを変えたら合わせる
WIRE_PX = 36
# 値は pak128 の路面電車（MHz_TRAM_1930）の機能上の数値に合わせた（docs/vehicles.md の表）
SPEC = {
    "name": "pak256_tram", "dir": "tramcar", "stem": "tramcar", "title": "路面電車",
    "real_length_m": 12.0,
    "engine_type": "electric", "sound": "pak256_tram.wav",
    "payload": 72, "power": 113, "speed": 50, "gear": 110, "weight": 18,
    "cost": 1308000, "runningcost": 55, "intro_year": 1930, "retire_year": 1963,
}

# 1900 年の初期の路面電車（#1407。案 A の二重屋根）。値は pak128 の T_101（1909 年）。幅は長さに合わせて少し細い 2.0m。引退年 = 後継（tram）の登場年 1930 + 5
SPEC1900 = {
    "name": "pak256_tram_1900", "dir": "tramcar_1900", "stem": "tramcar_1900", "title": "初期の路面電車",
    "real_length_m": 8.25, "width_m": 2.0, "height_m": 3.22,  # 外接の検査の高さは下の段の屋根の肩
    "collector_m": 6.9,  # 集電装置の棒の先が架線に触れる位置（前の端から後ろへ m。tramcar_1900.py の pole の end_x）
    "engine_type": "electric", "sound": "pak256_tram.wav",
    "payload": 44, "power": 82, "speed": 30, "gear": 90, "weight": 13,
    "cost": 1110000, "runningcost": 45, "intro_year": 1900, "retire_year": 1935,
}

# 値は pak128 の T_105 の機能上の数値に合わせた（docs/vehicles.md の表）
SPEC2 = {
    "name": "pak256_city_tram", "dir": "city_tram", "stem": "city_tram", "title": "市電",
    "real_length_m": 12.0, "height_m": 3.65,  # 屋根の面取りで下がる外接枠の上を、路面電車（3.5m）と同じにする高さ
    "engine_type": "electric", "sound": "pak256_tram.wav",
    "payload": 72, "power": 141, "speed": 65, "gear": 100, "weight": 18,
    "cost": 1890000, "runningcost": 65, "intro_year": 1955, "retire_year": 1990,  # 後継（高床の連結車）の登場年 1982 + 8
}

# 低床の路面電車（#1089。1995 年以降）。前・中・後ろの 3 つの車両が 1 台の電車になる。値は pak128 の T_221_Combino の A・C・D を写した
# （docs/vehicles.md の表）。床が低いので床の下面は裾の高さ、台車の幅は車体の中の台車
def _lowfloor(part, title, real_length_m, prev, after, **values):
    return {"name": f"pak256_lowfloor_tram_{part}", "dir": f"lowfloor_tram_{part}", "stem": f"lowfloor_tram_{part}", "title": title,
            "real_length_m": real_length_m, "floor_m": 0.26, "height_m": 3.0,  # 外接の検査の高さは屋根の肩より少し上（屋根は丸く、頂 3.3m・冷房の覆い 3.54m は真ん中だけ）
            "engine_type": "electric", "sound": "pak256_tram.wav",
            "speed": 80, "gear": 100, "intro_year": 1995, "articulated": True,
            "constraint_prev": prev, "constraint_next": after, **values}


LOWFLOOR = [
    _lowfloor("front", "低床の路面電車の前の車体", 8.25, ["none"], ["pak256_lowfloor_tram_middle"],
              payload=60, power=220, weight=8, cost=757000, runningcost=48, nose_front_m=0.4),
    _lowfloor("middle", "低床の路面電車の中の車体", 4.95, ["pak256_lowfloor_tram_front"], ["pak256_lowfloor_tram_rear"],
              payload=32, power=220, weight=6, cost=757000, runningcost=40, pantograph=True),
    _lowfloor("rear", "低床の路面電車の後ろの車体", 8.25, ["pak256_lowfloor_tram_middle"], ["none"],
              payload=60, power=220, weight=8, cost=757000, runningcost=48, nose_rear_m=0.25),
]


# 高床の連結車（#1807。1982 年）。前と後ろの 2 車体で 1 台（19.8m）。値は pak128 の T_108A の車体ごとの値で、定員だけ 9.9m の車体に合わせて 60
def _highfloor(part, title, prev, after, **values):
    return {"name": f"pak256_tram_car_1982_{part}", "dir": f"tram_car_1982_{part}", "stem": f"tram_car_1982_{part}", "title": title,
            "real_length_m": 9.9, "floor_m": 0.9, "height_m": 3.35, "engine_type": "electric", "sound": "pak256_tram.wav",
            "payload": 60, "power": 192, "speed": 80, "gear": 100, "weight": 15, "cost": 1642000, "runningcost": 50,
            "intro_year": 1982, "articulated": True, "constraint_prev": prev, "constraint_next": after, **values}


HIGHFLOOR = [
    _highfloor("front", "高床の連結車の前の車体", ["none"], ["pak256_tram_car_1982_rear"], bogie_inset=(0.75, 0.75)),
    _highfloor("rear", "高床の連結車の後ろの車体", ["pak256_tram_car_1982_front"], ["none"], pantograph=True,
               collector_m=1.55, bogie_inset=(0.75, 0.75)),  # 菱形の中心は車体の前の端（幌の側）から後ろへ 1.55m
]


# 電池の路面電車（#1807。2030 年。架線の要らない engine_type: battery）。前・中・後ろの 3 車体（4+6+4）。値は低床車の 3 車体に、電気バスが低床バスから
# 変わった割合を当てた合計（定員 162・重さ 16・値段・出力・走行費）を、定員と重さは車体の長さに合わせて分ける（docs/vehicles.md）
def _battery(part, title, real_length_m, prev, after, **values):
    return {"name": f"pak256_tram_battery_{part}", "dir": f"tram_battery_{part}", "stem": f"tram_battery_{part}", "title": title,
            "real_length_m": real_length_m, "floor_m": 0.3, "height_m": 3.0, "engine_type": "battery", "sound": "pak256_tram.wav",
            "power": 195, "speed": 80, "gear": 100, "cost": 1196000, "intro_year": 2030, "articulated": True,
            "constraint_prev": prev, "constraint_next": after, **values}


BATTERY = [
    _battery("front", "電池の路面電車の前の車体", 6.6, ["none"], ["pak256_tram_battery_middle"], payload=46, weight=5, runningcost=49, nose_front_m=0.6),
    _battery("middle", "電池の路面電車の中の車体", 9.9, ["pak256_tram_battery_front"], ["pak256_tram_battery_rear"], payload=70, weight=6, runningcost=48),
    _battery("rear", "電池の路面電車の後ろの車体", 6.6, ["pak256_tram_battery_middle"], ["none"], payload=46, weight=5, runningcost=49, nose_rear_m=0.6),
]

SPECS = [SPEC1900, SPEC, SPEC2, *LOWFLOOR, *HIGHFLOOR, *BATTERY]


def length_of(spec=SPEC):
    return V.length_units(spec["real_length_m"])


def height_of(spec=SPEC):
    """屋根の高さ（m）。"""
    return spec.get("height_m", HEIGHT_M)


def floor_of(spec=SPEC):
    return spec.get("floor_m", FLOOR_M)


def boxes(direction, spec=SPEC):
    """車体と台車の地面の四隅（前の右・前の左・後の左・後の右）。"""
    length = length_of(spec)
    # 丸く後ろへ傾いた運転台の端は、nose_m だけ内に描く（低床の路面電車の前と後ろの車体。#1089）
    front = spec.get("nose_front_m", 0.0) / V.M_PER_UNIT
    back = spec.get("nose_rear_m", 0.0) / V.M_PER_UNIT
    whole = V.footprint(direction, length - front - back, spec.get("width_m", WIDTH_M) * V.RAIL_WIDTH_SCALE, V.FRONT_UNITS - front, centered=True)
    ahead, behind = spec.get("bogie_inset", (1, 1))  # 台車の箱の、車体の前・後ろの端より内の分（単位。高床の連結車はつなぎ目の側に車輪が出るので 0.75）
    bogie = V.footprint(direction, length - ahead - behind, BOGIE_WIDTH_M * V.RAIL_WIDTH_SCALE, V.FRONT_UNITS - ahead, centered=True)
    return whole, bogie


def yaml_lines(spec=SPEC):
    length = length_of(spec)
    stem = spec["stem"]
    lines = [
        f"# {spec['title']}。この表は draw_tram.py が書き出す（絵は blender/ の render_*.py）。直すときはスクリプトを直して流し直す。",
        f"# 実物 {spec['real_length_m']:g}m ÷ 1.65 = {spec['real_length_m'] / V.M_PER_UNIT:.2f} → length {length}（docs/vehicles.md）。",
        "# 電池で走るので架線は要らない（engine_type: battery）。" if spec["engine_type"] == "battery"
        else "# 架線（pak256_tram_catenary）を張った路面軌道だけを走る（engine_type: electric）。",
        *vehicle_art.dat_lines(spec, "tram_track", length, freight="Passagiere"),
        # 単独か、路面電車どうしの連結だけ（車庫の違う線路の車両とはつながない）
        "constraint:",
        "  prev:",
        *[f"    {i}: {n}" for i, n in enumerate(spec.get("constraint_prev", ["none", spec["name"]]))],
        "  next:",
        *[f"    {i}: {n}" for i, n in enumerate(spec.get("constraint_next", ["none", spec["name"]]))],
        "emptyimage:       # 向きごとの絵（画像名,x の位置合わせ,y の位置合わせ）",
    ]
    for i, direction in enumerate(V.DIRECTIONS):
        lines.append(f"  {direction}: \"{stem}.0.{i}\"")
    return "\n".join(lines) + "\n"


def write_table(out, spec=SPEC):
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
    for spec in vehicle_art.select(SPECS, args.only):
        write_table(args.out or os.path.join(HERE, spec["dir"]), spec)


if __name__ == "__main__":
    main()
