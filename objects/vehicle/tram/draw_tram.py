"""路面電車の絵と表を書き出す（docs/vehicles.md の「路面電車」・#153）。MIT License。
絵は仮（箱を組んだ物）で、見た目は後から描き直す。

- 線路の車両の決まり（docs/standards.md の 4 章）で描く。車線のずれは付けず、線路（道路に敷いた軌道では道路の中央）の
  中心に描く（`footprint(centered=True)`。本体は路面電車を線路の車両として描く）。
- 画面の長さと幅は pak128.Japan の路面電車（`Toden 400`）の 2 倍に合わせる。長さは実物の換算（12m → length 7）、幅と高さは
  実物の値に `tools/vehicles.py` の `RAIL_WIDTH_SCALE`・`RAIL_HEIGHT_SCALE` を掛ける。手本の絵の高さは集電装置（屋根の上の
  ポール）を含むので高さの目標にせず、屋根の高さだけにする。集電装置は、pak256 の架線の線の高さに届くように描く。
- 7 単位の車体は 256 のセルに収まる（`cell_size` は書かない）。
- 車両は `SPECS`（`SPEC` = 路面電車、`SPEC2` = 市電。路面電車の世代 2・#679）。車両ごとに 8 方向のセルを横に並べたシート
  （2048x256）を `<dir>/<stem>.png` に、表を `<stem>.yaml` に書く（`tramcar/tramcar.png`・`city_tram/city_tram.png`）。
- 面の向きや明るさの決まりは、道路の車両の道具（objects/vehicle/road/draw_vehicles.py）の関数を読んで使う。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/vehicle/tram/draw_tram.py
試験の印（車体の地面の枠と基準点）を重ねた絵を別の場所に書くとき（git に入れない）:
    python -X utf8 objects/vehicle/tram/draw_tram.py --marker --out build/tram_marker
"""
import argparse
import importlib.util
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import vehicle_art  # noqa: E402
import vehicles as V  # noqa: E402

_DV = os.path.join(HERE, "..", "road", "draw_vehicles.py")
_spec = importlib.util.spec_from_file_location("draw_vehicles", _DV)
dv = importlib.util.module_from_spec(_spec)
sys.modules["draw_vehicles"] = dv
_spec.loader.exec_module(dv)

SS = vehicle_art.SS
CHASSIS = (44, 44, 50)
GLASS = dv.GLASS
DOOR = (96, 104, 112)
ROOF = (150, 152, 156)
SIDE_WINDOWS = 6  # 車体の横を分ける数。両端の 1 つずつは扉

WIDTH_M = 2.2
HEIGHT_M = 3.5
FLOOR_M = 0.7  # 床の下面（台車の上）
WINDOW_M = (1.7, 2.8)  # 窓の下端と上端
BAND_M = 1.5  # 下の帯の上端
BOGIE_WIDTH_M = 1.8
TARGET_PX = (82, 22, 25)  # 長さ・幅は Toden 400（41,11）の 2 倍。高さは屋根まで（3.5m × 1.2 = 約 25px）
# 路面電車の架線のトロリ線の高さ（地面からの画面の px。集電装置の舟はここに届く）。infra/tram/dims.json の catenary.wire_z 6.0m ×
# 5.94px/m（判断 74）。架線の高さを変えたら合わせる
WIRE_PX = 36
COLLECTOR_HALF = 0.055  # 舟の長さの半分（タイルの単位）

# 値は pak128 の路面電車（MHz_TRAM_1930）の機能上の数値に合わせた（docs/vehicles.md の表）
SPEC = {
    "name": "pak256_tram", "dir": "tramcar", "stem": "tramcar", "title": "路面電車",
    "real_length_m": 12.0,
    "engine_type": "electric", "sound": "pak256_tram.wav",
    "payload": 72, "power": 113, "speed": 50, "gear": 110, "weight": 18,
    "cost": 1308000, "runningcost": 55, "intro_year": 1930, "retire_year": 1963,
    "body": (226, 212, 170), "band": (176, 62, 48),
}

# 市電（路面電車の世代 2。#679）の色と高さ（m）
CITY_CREAM = (234, 226, 200)  # 窓から上
CITY_GREEN = (52, 118, 100)  # 窓から下
CITY_ROOF = (182, 185, 190)  # 屋根は淡い灰色（クリームの車体と上から見分ける）
CITY_DOOR = (40, 76, 66)  # 折り戸の合わせ目
CITY_LAMP = (240, 228, 170)
CITY_BELT_M = 1.62  # 下の色の上端（窓の下）
CITY_WIN_M = (1.72, 2.78)  # 窓の下端と上端
CITY_ROUND_Z = 0.32  # 屋根の縁の面取りの高さ
CITY_ROUND_IN = 0.2  # 屋根の縁の面取りで内へ寄せる幅（m）。外接枠を路面電車と同じにする幅

# 値は pak128 の T_105 の機能上の数値に合わせた（docs/vehicles.md の表）
SPEC2 = {
    "name": "pak256_city_tram", "dir": "city_tram", "stem": "city_tram", "title": "市電", "style": "city",
    "real_length_m": 12.0, "height_m": 3.65,  # 屋根の面取りで下がる外接枠の上を、路面電車（3.5m）と同じにする高さ
    "engine_type": "electric", "sound": "pak256_tram.wav",
    "payload": 72, "power": 141, "speed": 65, "gear": 100, "weight": 18,
    "cost": 1890000, "runningcost": 65, "intro_year": 1955,
    "body": CITY_CREAM, "band": CITY_GREEN,
}

SPECS = [SPEC, SPEC2]


def length_of(spec=SPEC):
    return V.length_units(spec["real_length_m"])


def height_of(spec=SPEC):
    """屋根の高さ（m）。"""
    return spec.get("height_m", HEIGHT_M)


def boxes(direction, spec=SPEC):
    """車体と台車の地面の四隅（前の右・前の左・後の左・後の右）。"""
    length = length_of(spec)
    whole = V.footprint(direction, length, WIDTH_M * V.RAIL_WIDTH_SCALE, V.FRONT_UNITS, centered=True)
    bogie = V.footprint(direction, length - 2, BOGIE_WIDTH_M * V.RAIL_WIDTH_SCALE, V.FRONT_UNITS - 1, centered=True)
    return whole, bogie


def draw_collector(c, direction, cx, cy, height_m=HEIGHT_M):
    """屋根の上の集電装置（くの字の腕と、線路を横切る舟）。舟は車体の中心の真上の、架線の高さ。height_m は屋根の高さ。"""
    hx, hy = V.HEADING[direction]

    def at(along, side, z_px):
        # along・side はタイルの単位（前・右が正）。z_px は地面からの画面の高さ
        p = (cx + hx * along - hy * side, cy + hy * along + hx * side)
        return c.scr(p, z_px / (V.PX_PER_M_Z * V.RAIL_HEIGHT_SCALE))

    roof = height_m * V.RAIL_HEIGHT_SCALE * V.PX_PER_M_Z
    knee = (roof + WIRE_PX) / 2
    head = [at(0.0, -COLLECTOR_HALF, WIRE_PX), at(0.0, COLLECTOR_HALF, WIRE_PX)]
    base = [at(-0.02, -0.025, roof), at(-0.02, 0.025, roof)]
    c.d.line(base, fill=CHASSIS, width=3 * SS)
    c.d.line([at(-0.02, 0.0, roof), at(0.055, 0.0, knee), at(0.0, 0.0, WIRE_PX)], fill=CHASSIS, width=2 * SS)
    c.d.line(head, fill=CHASSIS, width=2 * SS)


def draw_city_body(c, whole, spec):
    """市電（#679）の車体。上はクリーム、下は緑の 2 色。両端の運転台は、角を丸めた（縁の色を側面との間にした）前面に 2 枚の窓と
    前照灯。横は両端に折り戸、その間に細い柱の大きな連続窓。屋根の縁は面取りして丸く見せ、屋根は淡い灰色。"""
    height = height_of(spec)
    shoulder = height - CITY_ROUND_Z
    faces = list(dv.box_faces(whole))
    k_of = {name: k for _, _, k, name, _ in faces}
    for i, j, k, name, seen in faces:
        if not seen:
            continue
        a, b = whole[i], whole[j]

        def part(t0, t1, z0, z1, color, kk=k):
            c.quad(dv.lerp(a, b, t0), dv.lerp(a, b, t1), z0, z1, dv.shade(color, kk))

        part(0.0, 1.0, FLOOR_M, CITY_BELT_M, spec["band"])
        part(0.0, 1.0, CITY_BELT_M, shoulder, spec["body"])
        if name in ("front", "back"):
            # 角の丸み: 両端の細い帯を、隣の側面との間の明るさにする
            side0, side1 = ("right", "left") if name == "front" else ("left", "right")
            for t0, t1, other in ((0.0, 0.09, side0), (0.91, 1.0, side1)):
                kk = (k + k_of[other]) / 2
                part(t0, t1, FLOOR_M, CITY_BELT_M, spec["band"], kk)
                part(t0, t1, CITY_BELT_M, shoulder, spec["body"], kk)
            part(0.12, 0.47, *CITY_WIN_M, GLASS)  # 2 枚の前面の窓
            part(0.53, 0.88, *CITY_WIN_M, GLASS)
            part(0.32, 0.68, CITY_WIN_M[1] + 0.1, shoulder - 0.05, CHASSIS)  # 行き先の表示
            part(0.42, 0.58, 1.05, 1.35, CITY_LAMP)  # 前照灯
        else:
            for t0, t1 in ((0.025, 0.115), (0.885, 0.975)):  # 折り戸（窓のある 2 枚の戸と、間の合わせ目）
                part(t0, t1, FLOOR_M + 0.12, CITY_WIN_M[1], spec["band"], k * 0.8)
                part(t0 + 0.008, t1 - 0.008, CITY_WIN_M[0], CITY_WIN_M[1] - 0.06, GLASS)
                m = (t0 + t1) / 2
                part(m - 0.004, m + 0.004, FLOOR_M + 0.12, CITY_WIN_M[1], CITY_DOOR)
            n, f0, f1, gap = 7, 0.14, 0.86, 0.022  # 柱は 1px より太く（細いと半端な灰色に溶ける）
            step = (f1 - f0 + gap) / n
            for p in range(n):
                part(f0 + p * step, f0 + p * step + step - gap, *CITY_WIN_M, GLASS)
    # 屋根の縁の面取り。見えない向きの面を先に塗る（箱は凸なので、見える面が後から正しく覆う）
    top = dv.inset_box(whole, CITY_ROUND_IN)
    for i, j, k, name, seen in sorted(faces, key=lambda f: f[4]):
        c.poly([c.scr(whole[i], shoulder), c.scr(whole[j], shoulder), c.scr(top[j], height), c.scr(top[i], height)],
               dv.shade(CITY_ROOF, (k + 1.15) / 2 if seen else 0.9))
    c.top(top, height, dv.shade(CITY_ROOF, 1.0))


def draw_cell(direction, marker=False, collector=True, spec=SPEC):
    """1 方向のセル（256x256、RGBA）を描く。前後が同じ形なので、逆向きに走っても崩れない。
    collector=False は車体だけ（位置と大きさの検査が使う）。"""
    whole, bogie = boxes(direction, spec)
    cx = (whole[0][0] + whole[2][0]) / 2
    cy = (whole[0][1] + whole[2][1]) / 2
    c = vehicle_art.Canvas((0.0, V.RAIL_WHEEL_DROP_PX), V.RAIL_HEIGHT_SCALE)
    for a, b, k, _ in dv.visible_faces(bogie, cx, cy):
        c.quad(a, b, 0.0, FLOOR_M, dv.shade(CHASSIS, k))
    if spec.get("style") == "city":
        draw_city_body(c, whole, spec)
        if collector:
            draw_collector(c, direction, cx, cy, height_of(spec))
        if marker:
            vehicle_art.draw_marker(c.d, [c.scr(p, 0.0) for p in whole], c.scr((0.0, 0.0), 0.0))
        return c.finish()
    for a, b, k, is_front in dv.visible_faces(whole, cx, cy):
        rear = a is whole[2]
        c.quad(a, b, FLOOR_M, BAND_M, dv.shade(spec["band"], k))
        c.quad(a, b, BAND_M, HEIGHT_M, dv.shade(spec["body"], k))
        if is_front or rear:  # 両端の運転台: 大きな前面の窓と、上の行き先の表示
            c.quad(dv.lerp(a, b, 0.08), dv.lerp(a, b, 0.92), WINDOW_M[0], WINDOW_M[1], dv.shade(GLASS, k))
            c.quad(dv.lerp(a, b, 0.3), dv.lerp(a, b, 0.7), WINDOW_M[1] + 0.15, HEIGHT_M - 0.15, dv.shade(CHASSIS, k))
        else:  # 横: 両端に扉、その間に窓
            for i in range(SIDE_WINDOWS):
                t0 = 0.04 + i * 0.92 / SIDE_WINDOWS
                if i in (0, SIDE_WINDOWS - 1):
                    c.quad(dv.lerp(a, b, t0), dv.lerp(a, b, t0 + 0.92 / SIDE_WINDOWS * 0.8), FLOOR_M, WINDOW_M[1], dv.shade(DOOR, k))
                else:
                    c.quad(dv.lerp(a, b, t0), dv.lerp(a, b, t0 + 0.92 / SIDE_WINDOWS * 0.75), WINDOW_M[0], WINDOW_M[1],
                           dv.shade(GLASS, k))
    c.top(whole, HEIGHT_M, dv.shade(ROOF, 1.1))
    if collector:
        draw_collector(c, direction, cx, cy)
    if marker:
        vehicle_art.draw_marker(c.d, [c.scr(p, 0.0) for p in whole], c.scr((0.0, 0.0), 0.0))
    return c.finish()


def yaml_lines(spec=SPEC):
    length = length_of(spec)
    stem = spec["stem"]
    lines = [
        f"# {spec['title']}（絵は仮）。この表と PNG は draw_tram.py が書き出す。直すときはスクリプトを直して流し直す。",
        f"# 実物 {spec['real_length_m']:g}m ÷ 1.65 = {spec['real_length_m'] / V.M_PER_UNIT:.2f} → length {length}（docs/vehicles.md）。",
        "# 架線（pak256_tram_catenary）を張った路面軌道だけを走る（engine_type: electric）。",
        "obj: vehicle",
        f"name: {spec['name']}",
        "copyright: pak256.LongScale チーム",
        "waytype: tram_track",
        "freight: Passagiere",
        f"payload: {spec['payload']}",
        *vehicle_art.drive_lines(spec),
        f"power: {spec['power']}",
        f"speed: {spec['speed']}",
        f"gear: {spec['gear']}",
        f"intro_year: {spec['intro_year']}",
        *([f"retire_year: {spec['retire_year']}"] if "retire_year" in spec else []),
        f"cost: {spec['cost']}",
        f"runningcost: {spec['runningcost']}",
        f"weight: {spec['weight']}",
        f"length: {length}",
        # 単独か、路面電車どうしの連結だけ（車庫の違う線路の車両とはつながない）
        "constraint:",
        "  prev:",
        "    0: none",
        f"    1: {spec['name']}",
        "  next:",
        "    0: none",
        f"    1: {spec['name']}",
        "emptyimage:       # 向きごとの絵（画像名,x の位置合わせ,y の位置合わせ）",
    ]
    for i, direction in enumerate(V.DIRECTIONS):
        lines.append(f"  {direction}: \"{stem}.0.{i}\"")
    return "\n".join(lines) + "\n"


def draw_sheet(marker=False, collector=True, spec=SPEC):
    sheet = Image.new("RGBA", (V.CELL * len(V.DIRECTIONS), V.CELL), (0, 0, 0, 0))
    for i, direction in enumerate(V.DIRECTIONS):
        sheet.paste(draw_cell(direction, marker, collector, spec), (i * V.CELL, 0))
    return sheet


def write_vehicle(out, marker=False, spec=SPEC):
    os.makedirs(out, exist_ok=True)
    draw_sheet(marker, spec=spec).save(os.path.join(out, spec["stem"] + ".png"))
    with open(os.path.join(out, spec["stem"] + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(yaml_lines(spec))
    print("wrote", os.path.join(out, spec["stem"] + ".png"))


def main():
    ap = argparse.ArgumentParser()
    vehicle_art.add_trial_args(ap)
    args = ap.parse_args()
    for spec in vehicle_art.select(SPECS, args.only):
        write_vehicle(args.out or os.path.join(HERE, spec["dir"]), args.marker, spec)


if __name__ == "__main__":
    main()
