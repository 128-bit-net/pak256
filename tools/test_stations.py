"""道路の停留所・線路の駅・路面電車の停留所の表の検査（docs/stations.md）。

夜の灯り・雪・駅の建物・護岸・港などの検査は test_stations_lights_ports.py（ここの部品を使う）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import glob
import importlib.util
import json
import os
import re
import unittest

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAYOUTS = 8  # 停留所の向きの数（バス停と路面電車の停留所は NEAR_STOP_LAYOUTS）
# 線路・モノレール・狭軌の駅は 16 通り（向き 0〜7 は線路の奥のホーム、8〜15 は手前。シートの列は逆で、0〜7 が手前。#481・#1550）
FOLDER_LAYOUTS = {"road_stops": 8, "rail_stops": 16, "tram_stops": 8, "monorail_stops": 16, "narrow_stops": 16, "wide_stops": 16}
# 1 枚の升に両側のホームがある駅（#1086）は、名前の終わりで向きの数が決まる（行き止まりは 4、ほかは 8。奥のホームの向きは無い）
VARIANT_LAYOUTS = {"train_station_terminus": 4, "train_station_both": 8, "train_station_bridge": 8,
                   "train_station_terminus_wood": 4, "train_station_both_wood": 8}
# 形の違う駅（#1303。狭軌・広軌は #1381）の両側の物
PLATFORM_BOTH = ("train_station_open_both", "train_station_wait_both", "train_station_open_both_wood", "train_station_wait_both_wood")  # _wood は古い姿（#1524）
PLATFORMS = ("train_station_open", "train_station_wait", "train_station_open_wood", "train_station_wait_wood", *PLATFORM_BOTH)
HALTS = ("train_station_halt", "train_station_halt_plank")  # 小さい無人駅のホーム（#1698）。標準軌と狭軌だけ
GAUGES = (("rail_stops", ""), ("narrow_stops", "narrow_"), ("wide_stops", "wide_"))  # 線路の駅の置き場と名前の頭
# バス停と路面電車の停留所は 16 通り。8〜15 は待合室が道の手前の側にある向き（#1319・#1320）
NEAR_STOP_LAYOUTS = {"bus_stop": 16, "tram_stop": 16, "bus_stop_wood": 16, "tram_stop_wood": 16}
# 両側に待合室のある停留所（8 通り）。絵は元の停留所の升を組んだ物で、前の絵は全部の向きに手前の待合室がある: 名前 → (置き場, 元の名前)
BOTH_SIDES = {"bus_stop_both": ("road_stops", "bus_stop"), "tram_stop_both": ("tram_stops", "tram_stop"),
              "bus_stop_both_wood": ("road_stops", "bus_stop_wood"), "tram_stop_both_wood": ("tram_stops", "tram_stop_wood")}
# 手前の待合室の屋根は、道路側の縁が画面で手前の車線の足元に少し掛かる（測った最小の c は docs/records/2026-12-27_stop-near-side.md）
NEAR_ROOF_C = 0.73


def layouts_of(path):
    name = os.path.basename(path)[:-5]
    name = name.split("_", 1)[1] if name.startswith(("narrow_", "wide_")) else name
    return VARIANT_LAYOUTS.get(name, 8 if name in PLATFORM_BOTH else NEAR_STOP_LAYOUTS.get(name, FOLDER_LAYOUTS[os.path.basename(os.path.dirname(path))]))
# 置き場（objects/station/ の下のフォルダ）と waytype の対応
FOLDER_WAYTYPE = {"road_stops": "road", "rail_stops": "track", "tram_stops": "tram_track", "monorail_stops": "monorail_track", "narrow_stops": "narrowgauge_track", "wide_stops": "maglev_track"}


def stops():
    """objects/station/ の全部の表。停留所（type: stop）でない表があれば、検査で落とす。港（objects/station/ports/）は PortTest、駅舎（objects/station/station_houses/）は StationHouseTest、駅前広場（objects/station/station_plaza/）は PlazaTest、港の荷さばき場（objects/station/cargo_yard/）は CargoYardTest、護岸（objects/station/seawall/）は SeawallTest、高架の駅の階段（objects/station/station_stairs/）は StationStairsTest が見る。"""
    for p in sorted(glob.glob(os.path.join(ROOT, "objects", "station", "**", "*.yaml"), recursive=True)):
        if os.path.basename(os.path.dirname(p)) in ("ports", "station_houses", "station_plaza", "station_stairs", "cargo_yard", "seawall"):
            continue
        with open(p, encoding="utf-8") as f:
            yield p, yaml.safe_load(f)


def colors(im):
    """im（RGB）の (画素の数, 色) の並び。画素を 1 個ずつ読まずに数える。"""
    return im.getcolors(im.width * im.height)


def names(o):
    out = []
    if isinstance(o, dict):
        for v in o.values():
            out += names(v)
    else:
        out.append(str(o))
    return out


def road_stop_script():
    """道路の停留所を描くスクリプト（白線の位置 LINE_FAR・LINE_NEAR の持ち主）。"""
    path = os.path.join(ROOT, "objects", "station", "road_stops", "draw_stops.py")
    spec = importlib.util.spec_from_file_location("road_draw_stops", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def rail_layout():
    """線路の駅の寸法（objects/station/rail_stops/layout.py。Blender のモデルが読む値）。"""
    path = os.path.join(ROOT, "objects", "station", "rail_stops", "layout.py")
    spec = importlib.util.spec_from_file_location("rail_station_layout", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def monorail_stop_script():
    """モノレールの駅を描くスクリプト（高架の駅の絵のずらし ELEV_SHIFT の持ち主）。"""
    path = os.path.join(ROOT, "objects", "station", "monorail_stops", "draw_stops.py")
    spec = importlib.util.spec_from_file_location("monorail_draw_stops", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ELEV_SHIFT = monorail_stop_script().ELEV_SHIFT

# 向きより列の少ないシートの駅: 名前 → 向きごとのシートの列（モノレールの貨物の駅。#1080）。ほかの駅は列 = 向き
COLUMNS = {"monorail_freight_station": [monorail_stop_script().freight_column(i) for i in range(16)]}


# 線路の駅と同じ Blender のモデル・作りの駅: (置き場, 名前)
TRACK_STOPS = [("rail_stops", k) for k in ("train_station", "freight_station")] + [
    (f"{g}_stops", f"{g}_{k}") for g in ("narrow", "wide") for k in ("train_station", "freight_station")]


def stop_sheet_path(folder, key):
    return os.path.join(ROOT, "objects", "station", folder, key + ".png")


PLAYER1_RGB = {(0x24, 0x4B, 0x67), (0x39, 0x5E, 0x7C), (0x4C, 0x71, 0x91), (0x60, 0x84, 0xA7),
               (0x74, 0x97, 0xBD), (0x88, 0xAB, 0xD3), (0x9C, 0xBE, 0xE9), (0xB0, 0xD2, 0xFF)}


SNOW_ROW = 3  # シートの雪の絵の最初の行（draw_stops.py）
# 雪が載らず、雪の季節も夏の絵を指す後ろの絵の向き（モノレールは柱の脚だけ、高架の旅客の駅はホームの床だけ）
SUMMER_BACK = {"monorail_station": range(8), "monorail_station_elev": range(8), "train_station_elev": (0, 1)}
# 街灯の下の床の光（#1288）の絵を持つ停留所。ここに無い物の表に光の絵があれば落ちる
_GAUGE_GLOW = ("train_station", "freight_station", "train_station_terminus", "train_station_both", "train_station_bridge", "train_station_bridge_side",
               "train_station_wood", "freight_station_brick", "train_station_terminus_wood", "train_station_both_wood")
GLOW_STOPS = {"bus_stop", "bus_stop_both", "tram_stop", "tram_stop_both", "bus_stop_wood", "bus_stop_both_wood", "tram_stop_wood", "tram_stop_both_wood", "monorail_station", "monorail_station_elev", "monorail_freight_station", *_GAUGE_GLOW, *PLATFORMS,
              *(f"{g}_{k}" for g in ("narrow", "wide") for k in (*_GAUGE_GLOW, *PLATFORMS)),
              *HALTS, *(f"narrow_{k}" for k in HALTS)}


def glow_names(stem, col, shift=0):
    """光の絵の指定（夏・雪）。下の絵と同じ列で、256px（と下の絵のずらし shift）だけ下げて重ねる。"""
    return {0: f"{stem}_glow.0.{col},0,{256 + shift}", 1: f"{stem}_glow.1.{col},0,{256 + shift}"}


def sheet_column(stem, i, layouts):
    """向き i の絵があるシートの列。16 通りの片側ホームの駅は 0〜7 と 8〜15 が入れ替わる（#1550）。バス停・路面電車の停留所はそのまま。"""
    columns = COLUMNS.get(stem, range(layouts))
    return columns[i ^ 8 if layouts == 16 and stem not in NEAR_STOP_LAYOUTS else i]


class StationTest(unittest.TestCase):
    def test_platform_side_order(self):
        """dims 1,1,16 の停留所は、向き i が奥・i + 8 が手前（#1550）。本体は 1 つ目を 0〜7、平行な隣の停留所を 8〜15 にするので、
        種類で並びがそろわないと、同じ順に置いても側が逆になる。画面の上にある絵ほど奥。"""
        import numpy as np
        from PIL import Image
        found = 0
        for p, d in stops():
            if str(d["dims"]) != "1,1,16":
                continue
            found += 1

            def height(i):
                ys = []
                for key in ("backimage", "frontimage"):
                    ref = d[key][i][0][0][0][0]   # 高さ 0 の夏の絵
                    ref = ref[0] if isinstance(ref, dict) else ref
                    stem, row, col = str(ref).split(",")[0].split(".")
                    with Image.open(os.path.join(os.path.dirname(p), stem + ".png")) as im:
                        cell = np.asarray(im.convert("RGB").crop((int(col) * 256, int(row) * 256, int(col) * 256 + 256, int(row) * 256 + 256)))
                    ys.append(np.nonzero((cell != (231, 255, 255)).any(-1))[0])
                return float(np.concatenate(ys).mean())

            with self.subTest(table=os.path.basename(p)):
                for i in range(8):
                    self.assertGreater(height(i + 8) - height(i), 3, f"向き {i} が奥、{i + 8} が手前になっていない")
        self.assertGreaterEqual(found, 36)

    def test_found(self):
        self.assertTrue(list(stops()), "停留所の表が見つからない")

    def test_shape(self):
        from PIL import Image
        for p, d in stops():
            self.assertEqual(d["type"], "stop", p)
            self.assertEqual(d["obj"], "building", p)
            self.assertEqual(d["waytype"], FOLDER_WAYTYPE[os.path.basename(os.path.dirname(p))], f"{p}: 置き場と waytype が合わない")
            layouts = layouts_of(p)
            elev = os.path.basename(p) == "monorail_station_elev.yaml"  # 絵を上へずらしているのはモノレールの高架の駅だけ
            self.assertEqual(str(d["dims"]), f"1,1,{layouts}", p)
            self.assertTrue(d.get("enables_pax") or d.get("enables_post") or d.get("enables_ware"), f"{p}: 何も扱わない")
            sheet = os.path.join(os.path.dirname(p), os.path.basename(p)[:-5] + ".png")
            with Image.open(sheet) as im:
                im = im.convert("RGB")
                stem = os.path.basename(p)[:-5]
                columns = COLUMNS.get(stem, range(layouts))
                self.assertEqual(im.size, (256 * len(set(columns)), 256 * (SNOW_ROW + 2)), f"{sheet}: シートの大きさ")

                def has_art(row, col):
                    cell = im.crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256))
                    return len(colors(cell)) > 1  # 透明色だけでない

                # 道具の絵は、192px の四角を左上の角から隙間なく置く（隙間があると、本体が見える範囲だけを縮めて置き、枠がずれて灰色に見える。#71）
                icon = im.crop((0, 512, 256, 768))
                px = icon.load()
                for y in range(192):
                    for x in range(192):
                        corner = (x < 24 or x > 167) and (y < 24 or y > 167)  # 角丸の角は透明色でよい
                        self.assertTrue(corner or px[x, y] != (231, 255, 255), f"{sheet}: 道具の絵の四角に透明色 ({x}, {y})")
                self.assertEqual(icon.crop((192, 0, 256, 256)).getcolors(), [(64 * 256, (231, 255, 255))], f"{sheet}: 道具の絵が 192px の外にはみ出す")
                self.assertEqual(icon.crop((0, 192, 192, 256)).getcolors(), [(192 * 64, (231, 255, 255))], f"{sheet}: 道具の絵が 192px の外にはみ出す")
                # 後ろの絵は 0 行、前の絵は 1 行、道具の絵は 2 行 0 列、雪の絵は 3・4 行
                for key, row in (("backimage", 0), ("frontimage", 1)):
                    self.assertEqual(sorted(d[key]), list(range(layouts)), f"{p}: {key} の向きが {layouts} 通りにならない")
                    for i in range(layouts):
                        entry = d[key][i]
                        col = sheet_column(stem, i, layouts)
                        if key == "backimage" and stem in GLOW_STOPS:   # 高さ 1 は光の絵だけ
                            heights = entry[0][0]
                            self.assertEqual(sorted(heights), [0, 1], f"{p}: {key}[{i}] の高さ")
                            self.assertEqual(heights[1], {0: glow_names(stem, col, ELEV_SHIFT if elev else 0)}, f"{p}: {key}[{i}] の光の絵")
                            entry = heights[0]
                        n = names(entry)
                        shift = f",0,{ELEV_SHIFT}" if elev else ""  # 絵を上へずらした分の戻し（yoff）
                        # 雪の季節の行。雪の載らない後ろの絵（SUMMER_BACK）は、夏の絵を指す
                        snow = row if row == 0 and col in SUMMER_BACK.get(stem, ()) else row + SNOW_ROW
                        want = [f"{stem}.{r}.{col}{shift}" for r in (row, snow)]  # 夏と雪
                        self.assertEqual(n, want, f"{p}: {key}[{i}] の絵")
                        self.assertEqual(has_art(row + SNOW_ROW, col), has_art(row, col), f"{sheet}: {row} 行 {col} 列の雪の絵の有無が夏と違う")
                        if layouts == 16 and i < 8 and stem not in NEAR_STOP_LAYOUTS:  # 線路の奥のホーム: 全部が後ろの絵（車の下）。前の絵は空
                            # 貨物の駅の奥のクレーンだけは、桁の手前に脚が出るので前の絵がある（脚が列車の通る所に入らないことは test_monorail_freight.py）
                            crane_front = stem == "monorail_freight_station" and col in (4, 5)
                            bridge_front = stem.endswith("train_station_bridge_side")   # 跨線橋は車両の上なので前の絵（#1505）
                            self.assertEqual(has_art(row, col), row == 0 or crane_front or bridge_front, f"{sheet}: {row} 行 {col} 列")
                        elif key == "frontimage" and i < 8 and stem in ("tram_stop", "tram_stop_wood", "bus_stop", "bus_stop_wood", "truck_stop", "truck_stop_brick"):  # 反対の側には何も置かない（#1461・#1697）
                            self.assertFalse(has_art(row, col), f"{sheet}: {row} 行 {col} 列")
                        elif key == "frontimage" and i in (8, 9) and stem.removeprefix("narrow_") in HALTS:  # 灯も駅名の板も置かない中ほどの升（#1698）
                            self.assertFalse(has_art(row, col), f"{sheet}: {row} 行 {col} 列")
                        else:
                            self.assertTrue(has_art(row, col) or (row == 0 and elev), f"{sheet}: {row} 行 {col} 列が空")  # モノレールの高架の駅の後ろの絵は無い
                self.assertEqual(str(d["icon"]).lstrip("> "), f"{stem}.2.0", f"{p}: icon")
                self.assertTrue(has_art(2, 0), f"{sheet}: 道具の絵が空")

    def test_glow_sheets(self):
        """床の光（#1288）の絵の大きさと、上に空けておく段数（光の絵を足す前に本体が下の絵から決めていた値）。"""
        from PIL import ImageChops
        from PIL import Image
        found = set()
        for p, d in stops():
            stem = os.path.basename(p)[:-5]
            glow = os.path.join(os.path.dirname(p), stem + "_glow.png")
            self.assertEqual(os.path.isfile(glow), stem in GLOW_STOPS, glow)
            if stem not in GLOW_STOPS:
                continue
            found.add(stem)
            columns = COLUMNS.get(stem, range(layouts_of(p)))
            with Image.open(glow) as im:
                self.assertEqual(im.size, (256 * len(set(columns)), 512), glow)
            with Image.open(os.path.join(os.path.dirname(p), stem + ".png")) as im:
                sheet = im.convert("RGB")
            # 本体の決め方（building_tile_desc_t::get_drawn_height）: 後ろの絵の一番上の行の高さ 32px ごとに 1 段
            levels = 0
            for col in set(columns):
                for row in (0, SNOW_ROW):
                    cell = sheet.crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256))
                    box = ImageChops.difference(cell, Image.new("RGB", cell.size, (231, 255, 255))).getbbox()
                    if box:
                        yoff = ELEV_SHIFT if stem == "monorail_station_elev" else 0  # 本体は画像の指定のずれを足した位置で数える
                        levels = max(levels, max(0, 128 - box[1] - yoff) // 32)
            self.assertEqual(d["height_clearance"], levels, p)
        self.assertEqual(found, GLOW_STOPS)

    def test_monorail_freight_crane_cells(self):
        """貨物の駅でクレーンのある升は、単独と南・東の端だけ。北・西の端と長い駅の中間は無い升。置き場の側と桁の向きは絵の番号の通り（#1080。向きとの対応は column_of）。"""
        mod = monorail_stop_script()
        for i in range(16):
            side, axis, crane = mod.D.FREIGHT_COLUMNS[mod.freight_column(i)]
            self.assertEqual((side, axis), ("far" if i >= 8 else "near", ("NS", "EW")[i % 2]), i)
            self.assertEqual(crane, i % 8 in (2, 3, 6, 7), i)

    def test_road_stops_off_the_lane_lines(self):
        """道路の停留所と路面電車の停留所の絵は、後ろ・前のどちらも、画面で縁石より内側（道路の中央の側）に画素を置かない（#115・#153・#334）。

        縁石の外端は draw_stops.py の LINE_FAR・LINE_NEAR（pak256_road_city の値）。画素を地面（高さ 0）の座標に戻して調べるので、
        高い物が画面の上へ伸びて道路に掛かる場合も落ちる。
        """
        from PIL import Image
        ds = road_stop_script()
        LIFT = 0.01  # 手前の歩道の上面（高さ 0.15m）は、縁石の線に接しても地面の座標では 0.007 だけ道路の側に寄って見える
        for p, d in stops():
            if d["waytype"] not in ("road", "tram_track"):
                continue
            sheet = os.path.join(os.path.dirname(p), os.path.basename(p)[:-5] + ".png")
            with Image.open(sheet) as im:
                px = im.convert("RGB").load()
            for row in (0, 1, SNOW_ROW, SNOW_ROW + 1):
                for col in range(layouts_of(p)):
                    # 手前の待合室の絵（前の絵の 1・4 行）。両側に待合室のある停留所は全部の向き
                    near = (col >= 8 or os.path.basename(p)[:-5] in BOTH_SIDES) and row in (1, SNOW_ROW + 1)
                    limit = NEAR_ROOF_C if near else ds.LINE_NEAR - LIFT
                    bad = []
                    for y in range(256):
                        for x in range(256):
                            if px[col * 256 + x, row * 256 + y] == (231, 255, 255):
                                continue
                            a, b = (x + 0.5 - 128) / 128, (y + 0.5 - 128) / 64  # a = u - v, b = u + v
                            u, v = (b + a) / 2, (b - a) / 2
                            c = u if col % 2 == 0 else v  # 偶数の向きは NS の道路（c = u）、奇数は EW（c = v）
                            if ds.LINE_FAR < c < limit:
                                bad.append((x, y, round(c, 3)))
                    self.assertEqual(bad[:5], [], f"{sheet}: {row} 行 {col} 列が道路に掛かる（{len(bad)} 画素）")

    def test_side_bridge_has_columns_on_the_side_without_platform(self):
        """片側ホームの跨線橋の駅（#1505）は、ホームの無い側にも地面から立つ柱が 2 本ある。シートの列 0〜7 は c の負の側を後ろの絵に、8〜15 は正の側を前の絵に描く。"""
        from PIL import Image
        layout = rail_layout()
        for folder, prefix in GAUGES:
            with Image.open(stop_sheet_path(folder, f"{prefix}train_station_bridge_side")) as im:
                px = im.convert("RGB").load()
            for col in range(16):
                far = col >= 8
                for row in (int(far), SNOW_ROW + int(far)):
                    for m in layout.BRIDGE_END_COLUMN_C:
                        c = 0.5 + (m if far else -m) / layout.TILE
                        for a_m in (-1.55, 1.55):
                            a = 0.5 + a_m / layout.TILE
                            u, v = (c, a) if col % 2 == 0 else (a, c)
                            x = col * 256 + int(128 + (u - v) * 128)
                            for z in (1.0, 2.5):
                                y = row * 256 + int(128 + (u + v) * 64 - z * 5.94)
                                self.assertNotEqual(px[x, y], (231, 255, 255), f"{prefix}{col} 列 {row} 行: a={a_m}m z={z}m に柱が無い")

    def test_rail_platform_spans_from_track_to_tile_edge(self):
        """線路の駅のホームは c = 0.58（車体の脇）からタイルの端 c = 1.0 まで（#334）。ホームの上面（高さ 0.9m）の画素で見る。"""
        from PIL import Image
        for folder, name in TRACK_STOPS:
            sheet = stop_sheet_path(folder, name)
            with Image.open(sheet) as im:
                px = im.convert("RGB").load()
            for col, axis in ((0, "NS"), (1, "EW")):
                for c, want in ((0.55, False), (0.60, True), (0.98, True)):
                    a = 0.09  # 屋根・倉庫・標識の無い、ホームの端の近く
                    u, v = (c, a) if axis == "NS" else (a, c)
                    x = col * 256 + int(128 + (u - v) * 128)
                    y = int(128 + (u + v) * 64 - 0.9 * 5.94)
                    painted = px[x, y] != (231, 255, 255)  # ホームは後ろの絵（0 行）。前の絵の屋根は画面で重なるので見ない
                    self.assertEqual(painted, want, f"{sheet}: {axis} c={c}")

    def test_rail_passenger_roof_joins(self):
        """旅客の駅の屋根は、隣へ続く側はタイルの端まで届き、連なりの端の側は手前で終わる（#850）。くり返す物の間隔はタイルをまたいでも同じ。

        手前のホーム（シートの列 0〜7）の前の絵で、屋根の外の側の縁の帯（会社の色1）が、タイルの端の近くにあるかを見る（モノレールは、屋根の無い所にホームの床が写るので、画素の有無では見分けられない）。
        """
        from PIL import Image
        layout, mono = rail_layout(), monorail_stop_script().D
        for repeat in (layout.TRAIN_POST_A, layout.TRAIN_BENCH_A, mono.COLUMN_A):
            gaps = {round(b - a, 3) for a, b in zip(repeat, repeat[1:])}
            gaps.add(round(repeat[0] + layout.TILE - repeat[-1], 3))
            self.assertEqual(len(gaps), 1, f"{repeat}: 間隔がそろわない {gaps}")
        for folder, key, roof_c, roof_z, shift in (("rail_stops", "train_station", layout.ROOF_C, layout.ROOF_Z[1], 0),
                                                   ("rail_stops", "train_station_elev", layout.ELEV_ROOF_C, layout.ROOF_Z[1], 0),
                                                   *((d, f"{p}train_station_{k}", layout.ROOF_C, layout.ROOF_Z[1], 0) for d, p in GAUGES for k in ("open", "wait")),
                                                   ("monorail_stops", "monorail_station", mono.ROOF_C, mono.ROOF_Z[1], 0),
                                                   ("monorail_stops", "monorail_station_elev", mono.ROOF_C, mono.ROOF_Z[1], ELEV_SHIFT)):
            with Image.open(stop_sheet_path(folder, key)) as im:
                px = im.convert("RGB").load()
            c = 0.5 + (roof_c[1] - 0.15) / layout.TILE
            for col in range(8):
                end = col // 2            # 0 中間・1 南か東の端・2 北か西の端・3 単独
                for a_m, closed in ((12.7, end in (1, 3)), (-12.7, end in (2, 3))):
                    a = 0.5 + a_m / layout.TILE
                    u, v = (c, a) if col % 2 == 0 else (a, c)
                    x = col * 256 + int(128 + (u - v) * 128)
                    y = 256 + int(128 + (u + v) * 64 - roof_z * 5.94) - shift
                    band = any(px[x, y + d] in PLAYER1_RGB for d in (-1, 0, 1))
                    self.assertEqual(band, not closed, f"{key} 向き {col}: a={a_m}m")

    def test_rail_platform_variants_match_station(self):
        """屋根の無いホーム・待合室のあるホームの駅（#1303）は、今の駅と混ぜて並べる。ホームの床の外形は今の駅と同じ画素で、
        待合室の駅は屋根の縁の帯（会社の色1）もほぼ同じ画素（中屋根のガラスの分だけ違う）。"""
        from PIL import Image
        def load(folder, name):
            with Image.open(stop_sheet_path(folder, name)) as im:
                return im.convert("RGB")

        def pixels(im, row, col, want):
            data = im.crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256)).get_flattened_data()
            return {i for i, p in enumerate(data) if want(p)}

        drawn = lambda p: p != (231, 255, 255)
        band = lambda p: p in PLAYER1_RGB
        for folder, prefix in GAUGES:
            station = load(folder, f"{prefix}train_station")
            for kind in ("open", "wait"):
                sheet = load(folder, f"{prefix}train_station_{kind}")
                for top in (0, SNOW_ROW):
                    for col in range(8):   # 手前のホームの後ろの絵は床だけ
                        self.assertEqual(pixels(sheet, top, col, drawn), pixels(station, top, col, drawn), f"{prefix}{kind}: 床の外形（{top} 行 {col} 列）")
            sheet = load(folder, f"{prefix}train_station_wait")
            for row, col in [(top + r, c) for top in (0, SNOW_ROW) for r, c in [(1, c) for c in range(8)] + [(0, c) for c in range(8, 16)]]:
                diff = pixels(sheet, row, col, band) ^ pixels(station, row, col, band)
                self.assertLessEqual(len(diff), 20, f"{prefix}待合室の駅の屋根の帯（{row} 行 {col} 列）")

    def test_rail_two_platform_near_roof_is_full_width(self):
        """両側のホームの駅と跨線橋の駅の手前の屋根は、片側の駅と同じ幅（#1160）。線路の側の縁の帯（会社の色1）で見る。"""
        from PIL import Image
        layout = rail_layout()
        c = 0.5 + (layout.ROOF_C[0] + 0.15) / layout.TILE
        for folder, key in [(f"{d}_stops", f"{p}train_station_{k}")
                            for d, p in (("rail", ""), ("narrow", "narrow_"), ("wide", "wide_")) for k in ("both", "bridge")] + [(d, p + k) for d, p in GAUGES for k in PLATFORM_BOTH if k != "train_station_open_both_wood"]:   # 木造の屋根なしには屋根が無い（#1524）
            with Image.open(stop_sheet_path(folder, key)) as im:
                px = im.convert("RGB").load()
            for col in range(8):
                end = col // 2
                for a_m, closed in ((12.7, end in (1, 3)), (-12.7, end in (2, 3))):
                    a = 0.5 + a_m / layout.TILE
                    u, v = (c, a) if col % 2 == 0 else (a, c)
                    x = col * 256 + int(128 + (u - v) * 128)
                    y = 256 + int(128 + (u + v) * 64 - layout.ROOF_Z[1] * 5.94)
                    band = any(px[x, y + d] in PLAYER1_RGB for d in (-1, 0, 1))
                    self.assertEqual(band, not closed, f"{key} 向き {col}: a={a_m}m")

    def test_monorail_beam_dims(self):
        """高架のモノレールの駅の、桁に隠れる脚を抜く箱の寸法（layout.py）は、桁の寸法（infra/monorail/dims.json）と同じ（#850）。"""
        with open(os.path.join(ROOT, "infra", "monorail", "dims.json"), encoding="utf-8") as f:
            dims = json.load(f)
        mono = monorail_stop_script().D
        self.assertEqual((mono.BEAM_W, mono.BEAM_TOP), (dims["monorail.beam_w"], dims["monorail.beam_top"]))

    def test_monorail_elevated_far_legs_behind_beam(self):
        """高架のモノレールの駅の奥の向き（8〜15）は、手前の桁の後ろの脚を抜く（#850）。桁の手前の面に当たる画素は空（後ろの脚は、面の上の方に重なる）。"""
        from PIL import Image
        layout, mono = rail_layout(), monorail_stop_script().D
        with Image.open(stop_sheet_path("monorail_stops", "monorail_station_elev")) as im:
            px = im.convert("RGB").load()
        c = 0.5 + mono.BEAM_W / 2 / layout.TILE
        half = layout.TILE / 2
        for col in range(8, 16):
            painted = []
            for i in range(1, 100):
                a = i / 100
                u, v = (c, a) if col % 2 == 0 else (a, c)
                for z in (0.3, 0.9, 1.5):
                    x = (col % 16) * 256 + int(128 + (u - v) * 128)
                    y = int(128 + (u + v) * 64 - z * 5.94) - ELEV_SHIFT
                    if px[x, y] != (231, 255, 255):
                        painted.append((round(a * 2 * half - half, 1), z))
            self.assertEqual(painted, [], f"向き {col}: 桁の手前の面に絵がある")

    def test_rail_elevated_station_inside_railing(self):
        """高架の線路の駅（#476）は、屋根・倉庫・標識を含む全部が、欄干の内側（中心から wall.u まで）に収まる。

        寸法（layout.py）と、書き出した絵の両方で見る。絵の画素は、床の上面（-0.6m）から屋根の上（4.3m）までのどれかの高さで、
        欄干の内側の帯に当たること（タイルの端まで広げた物は落ちる）。
        """
        from PIL import Image
        with open(os.path.join(ROOT, "infra", "rail", "dims.json"), encoding="utf-8") as f:
            wall = json.load(f)["wall.u"]
        half = wall / 26.4
        layout = rail_layout()
        self.assertEqual(layout.ELEV_WALL, wall)  # 描くときの確かめ（parts_rail.RailScene.finish）の値
        for name in ("ELEV_PLATFORM_C", "ELEV_ROOF_C", "ELEV_HOUSE_C", "ELEV_LOAD_C"):
            self.assertLessEqual(getattr(layout, name)[1], wall, name)
        self.assertLessEqual(layout.ELEV_SIGN_C + 0.1, wall)
        for key in ("train_station_elev", "freight_station_elev"):
            with Image.open(os.path.join(ROOT, "objects", "station", "rail_stops", key + ".png")) as im:
                px = im.convert("RGB").load()
            for row in (0, 1, SNOW_ROW, SNOW_ROW + 1):
                for col in range(16):
                    bad = []
                    for y in range(256):
                        for x in range(256):
                            if px[col * 256 + x, row * 256 + y] == (231, 255, 255):
                                continue
                            a = (x + 0.5 - 128) / 128  # u - v
                            cs = []
                            for z in (-0.6, 4.3):
                                b = (y + 0.5 - 128 + z * 5.94) / 64  # u + v
                                cs.append((b + a) / 2 if col % 2 == 0 else (b - a) / 2)
                            if max(cs) < 0.5 - half - 0.01 or min(cs) > 0.5 + half + 0.01:
                                bad.append((x, y))
                    self.assertEqual(bad[:5], [], f"{key}: {row} 行 {col} 列が欄干の外（{len(bad)} 画素）")

    def test_rail_far_platform(self):
        """線路の奥のホーム（向き 8〜15。#481）は、手前を c = 1 - c に写した位置（c = 0〜0.42）にある。"""
        from PIL import Image
        for folder, name in TRACK_STOPS + [(d, f"{p}train_station_{k}") for d, p in GAUGES for k in ("open", "wait")]:
            with Image.open(stop_sheet_path(folder, name)) as im:
                px = im.convert("RGB").load()
            for col, axis in ((8, "NS"), (9, "EW")):
                for c, want in ((0.02, True), (0.40, True), (0.50, False)):  # 線路の側は、c = 0.42 のホームの側面が少し下に見える
                    a = 0.09
                    u, v = (c, a) if axis == "NS" else (a, c)
                    x = col * 256 + int(128 + (u - v) * 128)
                    y = int(128 + (u + v) * 64 - 0.9 * 5.94)
                    self.assertEqual(px[x, y] != (231, 255, 255), want, f"{name}: {axis} c={c}")

    def test_rail_platform_variants_both_have_both_platforms(self):
        """両側の屋根の無いホーム・待合室の駅（#1303）の後ろの絵には、奥と手前の両方のホームの床がある。"""
        from PIL import Image
        for folder, name in [(d, p + k) for d, p in GAUGES for k in PLATFORM_BOTH]:
            with Image.open(stop_sheet_path(folder, name)) as im:
                px = im.convert("RGB").load()
            for col, axis in ((0, "NS"), (1, "EW")):
                for c in (0.02, 0.98):
                    a = 0.09
                    u, v = (c, a) if axis == "NS" else (a, c)
                    x = col * 256 + int(128 + (u - v) * 128)
                    y = int(128 + (u + v) * 64 - 0.9 * 5.94)
                    self.assertNotEqual(px[x, y], (231, 255, 255), f"{name}: {axis} c={c}")

    def test_monorail_far_platform(self):
        """モノレールの奥の台（向き 8〜15。#481）は、高さ 2.4m で、手前を c = 1 - c に写した位置（c = 0.04〜0.38）にある。"""
        from PIL import Image
        for key in ("monorail_station", "monorail_station_elev"):
            with Image.open(stop_sheet_path("monorail_stops", key)) as im:
                px = im.convert("RGB").load()
            shift = ELEV_SHIFT if key.endswith("_elev") else 0
            for col, axis in ((8, "NS"), (9, "EW")):
                for c, want in ((0.06, True), (0.36, True), (0.50, False)):
                    a = 0.09
                    u, v = (c, a) if axis == "NS" else (a, c)
                    x = col * 256 + int(128 + (u - v) * 128)
                    y = int(128 + (u + v) * 64 - 2.4 * 5.94) - shift
                    self.assertEqual(px[x, y] != (231, 255, 255), want, f"{key}: {axis} c={c}")

    def test_monorail_near_platform(self):
        """モノレールの手前の向き（0〜7）のホーム（高さ 2.4m、c = 0.62〜0.96）は前の絵に入る。高架の後ろの絵は空、地上の後ろの絵は線路の側の柱だけ。"""
        from PIL import Image
        for key in ("monorail_station", "monorail_station_elev"):
            elev = key.endswith("_elev")
            with Image.open(stop_sheet_path("monorail_stops", key)) as im:
                px = im.convert("RGB").load()
            shift = ELEV_SHIFT if elev else 0
            for col, axis in ((0, "NS"), (1, "EW")):
                for c, want in ((0.58, False), (0.63, True), (0.95, True)):
                    a = 0.09
                    u, v = (c, a) if axis == "NS" else (a, c)
                    x = col * 256 + int(128 + (u - v) * 128)
                    y = int(128 + (u + v) * 64 - 2.4 * 5.94) - shift
                    self.assertEqual(px[x, 256 + y] != (231, 255, 255), want, f"{key}: {axis} c={c} の前の絵")
                    if c > 0.9:
                        self.assertEqual(px[x, y], (231, 255, 255), f"{key}: {axis} c={c} の後ろの絵にホームがある")
            if elev:
                for col in range(8):
                    self.assertEqual({px[col * 256 + x, y] for x in range(256) for y in range(256)}, {(231, 255, 255)}, f"{key}: 後ろの絵 {col} 列")

    def assert_same_art(self, diff, folder, stem, top, stray=0):
        """標準軌との差は 8 まで。床の光（#1288）の下だけは 16 まで（昼の打ち消しが、下の絵の僅かな差を 1 段広げる）。"""
        from PIL import Image, ImageChops
        r, g, b = diff.split()
        worst = ImageChops.lighter(ImageChops.lighter(r, g), b)
        under = Image.new("L", worst.size, 0)
        with Image.open(os.path.join(ROOT, "objects", "station", folder, f"{stem}_glow.png")) as glow:
            row = 1 if top else 0  # 光の絵は 0 行 = 夏、1 行 = 雪。下の絵は box の 1 行目が後ろの絵
            under.paste(glow.getchannel("A").crop((0, row * 256, glow.width, (row + 1) * 256)).point(lambda v: 255 if v else 0))
        lit = Image.composite(worst, Image.new("L", worst.size, 0), under)
        worst.paste(0, mask=under)
        self.assertLessEqual(sum(worst.histogram()[9:]), stray, f"{stem}: 標準軌の絵と違う（{top} 行から）")
        self.assertLessEqual(sum(lit.histogram()[17:]), stray, f"{stem}: 床の光の下が標準軌の絵と違う（{top} 行から）")

    def test_gauge_stations_match_rail(self):
        """狭軌・広軌の駅は、標準軌の同じ役の駅と同じ絵（描画の誤差は 8 まで）。違うのは道具の絵の地の色だけ（緑・赤茶）。"""
        from PIL import Image, ImageChops

        def load(folder, key):
            with Image.open(stop_sheet_path(folder, key)) as im:
                return im.convert("RGB")

        plates = {}
        for role in ("train_station", "freight_station"):
            base = load("rail_stops", role)
            for g in ("narrow", "wide"):
                sheet = load(f"{g}_stops", f"{g}_{role}")
                for top in (0, SNOW_ROW):  # 夏の 2 行と雪の 2 行
                    box = (0, top * 256, 4096, (top + 2) * 256)
                    diff = ImageChops.difference(base.crop(box), sheet.crop(box))
                    self.assert_same_art(diff, f"{g}_stops", f"{g}_{role}", top)
                plates[g] = sheet.getpixel((96, 512 + 10))
        for role in (*VARIANT_LAYOUTS, *PLATFORMS, "train_station_bridge_side", "train_station_wood", "freight_station_brick"):   # 両側にホームのある駅（#1086）と屋根なし・待合室（#1303）は、シートの幅が向きの数だけ
            base = load("rail_stops", role)
            for g in ("narrow", "wide"):
                sheet = load(f"{g}_stops", f"{g}_{role}")
                for top in (0, SNOW_ROW):
                    box = (0, top * 256, base.width, (top + 2) * 256)
                    diff = ImageChops.difference(base.crop(box), sheet.crop(box))
                    # 屋根なし・待合室の絵は、描き直すと誤差を超える画素が 1 個出ることがある
                    # 片側ホームの跨線橋の駅（#1505）は向きが 16 個で細い部材が多く、描画の誤差の画素が列に 1 個ほど散る
                    # 古い姿の駅（#1520）は灰がかった石と木の色が段の境に近く、点が数個散る（片側の木造と貨物のれんがで、測った最大は 4 個）
                    stray = 16 if role == "train_station_bridge_side" else 6 if role in ("train_station_wood", "freight_station_brick") or (role in PLATFORMS and role.endswith("_wood")) else 1 if role in PLATFORMS else 0
                    self.assert_same_art(diff, f"{g}_stops", f"{g}_{role}", top, stray=stray)
                if role in PLATFORMS:
                    r, gr, b = sheet.getpixel((96, 512 + 10))
                    ok = gr > r and gr > b if g == "narrow" else r > gr and r > b
                    self.assertTrue(ok, f"{g}_{role}: 道具の絵の地の色が軌間と違う {(r, gr, b)}")
        (nr, ng, nb), (wr, wg, wb) = plates["narrow"], plates["wide"]
        self.assertTrue(ng > nr and ng > nb, f"狭軌の道具の絵の地が緑でない {plates['narrow']}")
        self.assertTrue(wr > wg and wr > wb, f"広軌の道具の絵の地が赤茶でない {plates['wide']}")

    def test_monorail_elevated_shift(self):
        """高架のモノレールの駅の絵のずらし（ELEV_SHIFT）は、手前の角の脚の下端がセルに収まる最小の px。"""
        import math
        mono = monorail_stop_script()
        below = 128 + (1.0 + mono.D.NEAR[1]) * 64 - mono.D.LEG_BOTTOM * 5.94 - 256
        self.assertEqual(ELEV_SHIFT, math.ceil(below))

    def test_rail_station_player_colors(self):
        """線路・モノレール・狭軌・広軌の駅は、屋根の縁の帯が会社の色1、駅名の板が色2（案 B。#847）。屋根のある絵（手前は前の絵、奥は後ろの絵）にあり、
        手前のホームだけの絵には無い。道具の絵にもある（#1162）。"""
        from PIL import Image
        import playercolor
        pc2 = set(playercolor.PC2)
        stops_all = TRACK_STOPS + [("rail_stops", "train_station_elev"), ("rail_stops", "freight_station_elev"),
                                   ("monorail_stops", "monorail_station"), ("monorail_stops", "monorail_station_elev"), *((d, f"{p}train_station_wait") for d, p in GAUGES)]
        for folder, key in stops_all:
            with Image.open(stop_sheet_path(folder, key)) as im:
                sheet = im.convert("RGB")
            self.assertEqual(sheet.size, (256 * 16, 256 * (SNOW_ROW + 2)), f"{key}: シートの大きさ")   # crop は外を黒で埋めるので、先に確かめる
            cells = [(top + row, col, (row == 1) == (col < 8)) for top in (0, SNOW_ROW) for row in (0, 1) for col in range(16)] + [(2, 0, True)]  # 雪の絵でも同じ
            for row, col, want in cells:
                found = colors(sheet.crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256)))
                n1 = sum(n for n, c in found if c in PLAYER1_RGB)
                n2 = sum(n for n, c in found if c in pc2)
                self.assertEqual((n1 > 100, n2 > 0), (want, want), f"{key}: {row} 行 {col} 列（色1 {n1}・色2 {n2}）")
        for folder, key in [(d, f"{p}train_station_{k}") for d, p in GAUGES for k in ("open", "open_both")]:   # 屋根の無い駅（#1303）は、駅名の板が全部の升にある
            with Image.open(stop_sheet_path(folder, key)) as im:
                sheet = im.convert("RGB")
            columns = 8 if key.endswith("_both") else 16
            for row, col in [(top + r, c) for top in (0, SNOW_ROW) for r in (0, 1) for c in range(columns) if key.endswith("_both") or (r == 1) == (c < 8)]:
                found = colors(sheet.crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256)))
                self.assertTrue(any(c in pc2 for _, c in found), f"{key}: {row} 行 {col} 列に駅名の板が無い")
        # 両側にホームのある駅（#1086）は、後ろも前も全部の向きに屋根の帯と駅名の板がある
        for folder, prefix in (("rail_stops", ""), ("narrow_stops", "narrow_"), ("wide_stops", "wide_")):
            extra = {"train_station_wait_both": 8}   # 屋根の無い駅は、単独の升に屋根が無い（#1303）
            for role, layouts in {**VARIANT_LAYOUTS, **extra}.items():
                key = prefix + role
                with Image.open(stop_sheet_path(folder, key)) as im:
                    sheet = im.convert("RGB")
                cells = [(top + row, col, True) for top in (0, SNOW_ROW) for row in (0, 1) for col in range(layouts)] + [(2, 0, True)]
                for row, col, want in cells:
                    found = colors(sheet.crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256)))
                    n1 = sum(n for n, c in found if c in PLAYER1_RGB)
                    n2 = sum(n for n, c in found if c in pc2)
                    self.assertEqual((n1 > 100, n2 > 0), (want, want), f"{key}: {row} 行 {col} 列（色1 {n1}・色2 {n2}）")

    def test_truck_stop_icon_has_truck(self):
        """荷役所の道具の絵には、横付けしたトラックの赤い運転台がある（バス停と見分ける。#1218）。標識の黄色や木箱は数えない。"""
        from PIL import Image
        with Image.open(stop_sheet_path("road_stops", "truck_stop")) as im:
            icon = im.convert("RGB").crop((0, 512, 192, 704)).get_flattened_data()
        red = sum(1 for r, g, b in icon if r > 100 and g < r * 0.55 and b < r * 0.55)
        self.assertGreater(red, 500, f"道具の絵に赤い運転台が無い（赤い画素 {red}）")

    def test_tram_stop_clear_of_catenary_pole(self):
        """路面電車の停留所の絵は、画面で架線の柱の列に、歩道より高い画素を置かない（#195）。

        柱は pak256_tram_catenary（infra/tram/dims.json の pole_u 9.4m・pole_w 0.42m、way.json の pole_shift 11.5m）:
        軌道の中心から 9.4m 奥（c = 0.144）、升の中央から 11.5m 奥の端側（a = 0.064）。画面の横位置は
        a - c = -0.08 タイル（128px 倍）の列で、偶数の向き（NS）はセルの中央の右、奇数（EW）は左。
        """
        from PIL import Image
        tile = 26.4
        tram = os.path.join(ROOT, "infra", "tram")
        with open(os.path.join(tram, "dims.json"), encoding="utf-8") as f:
            dims = json.load(f)
        with open(os.path.join(tram, "pak256_tram_catenary", "way.json"), encoding="utf-8") as f:
            shift = json.load(f)["pole_shift"]
        pole_a = 0.5 - shift / tile
        pole_c = 0.5 - dims["tram_catenary.pole_u"] / tile
        half_w = dims["catenary.pole_w"] / tile
        near, far = pole_a - pole_c - half_w, pole_a - pole_c + half_w
        for stem in ("tram_stop", "tram_stop_wood"):
            sheet = os.path.join(ROOT, "objects", "station", "tram_stops", stem + ".png")
            with Image.open(sheet) as im:
                px = im.convert("RGB").load()
            for row in (0, 1, SNOW_ROW, SNOW_ROW + 1):
                for col in range(NEAR_STOP_LAYOUTS[stem]):
                    side = -1 if col % 2 == 0 else 1
                    bad = []
                    for x in range(256):
                        k = (x + 0.5 - 128) / 128 * side
                        if not near <= k <= far:
                            continue
                        top = 128 + abs(k) * 64 - 3  # この列の歩道（高さ 0.15m）の奥の端の画面の y。少し上まで許す
                        bad += [(x, y) for y in range(int(top)) if px[col * 256 + x, row * 256 + y] != (231, 255, 255)]
                    self.assertEqual(bad[:5], [], f"{sheet}: {row} 行 {col} 列が架線の柱の列に掛かる（{len(bad)} 画素）")
            # 屋根を消して通ることが無いように、後ろの絵には屋根の会社の色の面がある（#846。屋根は Blender で描く）
            for col in range(LAYOUTS):
                n = sum(1 for x in range(256) for y in range(256) if px[col * 256 + x, y] in PLAYER1_RGB)
                self.assertGreater(n, 500 if stem == "tram_stop" else 150, f"{sheet}: {col} 列に屋根が無い（会社の色 {n} 画素）")  # 古い姿は小屋が小さい

    def test_bus_stop_back_edge(self):
        """バス停の後ろの絵の歩道は、タイルの端（c = 0）の近くまである（#139）。

        歩道の上面（高さ 0.15m）の、屋根・標識から離れた点（沿う向き a = 0.12。標識は a = 0.28 より奥）を画面の座標にして、
        タイルの端から c = 0.02 の所に画素があり、タイルの外（c = −0.01）には無いことを見る（#846 で、描く道具が Blender になり、歩道の色で調べられなくなった）。
        """
        from PIL import Image
        for stem in ("bus_stop", "bus_stop_wood"):
            sheet = os.path.join(ROOT, "objects", "station", "road_stops", stem + ".png")
            with Image.open(sheet) as im:
                px = im.convert("RGB").load()
            for col in range(LAYOUTS):  # 待合室が手前の向き（8〜15）の奥の絵は空（test_bus_stop_far_side_empty）
                for c, want in ((0.02, True), (-0.01, False)):
                    a = 0.12
                    u, v = (c, a) if col % 2 == 0 else (a, c)
                    x = col * 256 + int(128 + (u - v) * 128)
                    y = int(128 + (u + v) * 64 - 0.15 * 5.94)
                    self.assertEqual(px[x, y] != (231, 255, 255), want, f"{sheet}: {col} 列 c = {c}")

    def test_bus_stop_far_side_empty(self):
        """待合室が手前の向き（8〜15）の奥の絵に歩道が無く、荷役所の前の絵には何も描かない（道路の反対の側に板を浮かせない。#1697）。
        奥の絵の下の端には、手前の待合室の足元の部品が入る。"""
        from PIL import Image
        for stem in ("bus_stop", "bus_stop_wood"):
            with Image.open(os.path.join(ROOT, "objects", "station", "road_stops", stem + ".png")) as im:
                px = im.convert("RGB").load()
            for row in (0, SNOW_ROW):
                for col in range(LAYOUTS, NEAR_STOP_LAYOUTS[stem]):
                    u, v = (0.02, 0.12) if col % 2 == 0 else (0.12, 0.02)
                    x, y = col * 256 + int(128 + (u - v) * 128), row * 256 + int(128 + (u + v) * 64 - 0.15 * 5.94)
                    self.assertEqual(px[x, y], (231, 255, 255), f"{stem}: 行 {row} 列 {col} に歩道が残る")
        for stem in ("truck_stop", "truck_stop_brick"):
            with Image.open(os.path.join(ROOT, "objects", "station", "road_stops", stem + ".png")) as im:
                im = im.convert("RGB")
                for row in (1, SNOW_ROW + 1):
                    for col in range(LAYOUTS):
                        cell = im.crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256))
                        self.assertEqual(cell.getcolors(1), [(256 * 256, (231, 255, 255))], f"{stem}: 行 {row} 列 {col}")

    def test_stop_roof_player_color(self):
        """バス停・トラックの荷役所・路面電車の停留所の屋根の縁は会社の色1（docs/player-color.md）。8 向きの後ろの絵の全部にあり、前の絵には無い。バス停・路面電車の停留所の向き 8〜15 は手前の待合室なので、前の絵にあり後ろの絵には無い。道具の絵の屋根にもある（#1162）。"""
        from PIL import Image
        for name, folder, low, high in (("bus_stop", "road_stops", 400, 470), ("truck_stop", "road_stops", 300, 350),
                                        ("tram_stop", "tram_stops", 570, 650),
                                        ("bus_stop_wood", "road_stops", 130, 200), ("truck_stop_brick", "road_stops", 120, 170), ("tram_stop_wood", "tram_stops", 200, 260)):  # 古い姿は小屋が小さい
            with Image.open(os.path.join(ROOT, "objects", "station", folder, name + ".png")) as im:
                im = im.convert("RGB")
                layouts = NEAR_STOP_LAYOUTS.get(name, LAYOUTS)
                for row, col, want in [(r, c, (r in (0, SNOW_ROW)) == (c < 8)) for r in (0, 1, SNOW_ROW, SNOW_ROW + 1) for c in range(layouts)] + [(2, 0, True)]:
                    cell = im.crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256))
                    px = cell.load()
                    roof = [y for y in range(256) for x in range(256) if px[x, y] in PLAYER1_RGB]
                    if not want:
                        self.assertEqual(roof, [], f"{name} {row} 行 {col} 列")
                        continue
                    # 屋根の縁（屋根の面は灰の折板）で、柱や歩道は塗らない。屋根は絵の上寄り
                    if row == 2:  # 道具の絵は大きさと切り出しが違うので、あることだけを見る
                        # 木造の路面電車の停留所は、小屋 2 つを入れて小さく写るので少ない（#1637）
                        self.assertGreater(len(roof), 500 if name in ("truck_stop_brick", "tram_stop_wood") else 1000, name)
                        continue
                    self.assertTrue(low <= len(roof) <= high, f"{name} {row} 行 {col} 列: {len(roof)} 画素")
                    body = [y for y in range(256) for x in range(256) if px[x, y] != (0xE7, 0xFF, 0xFF)]
                    self.assertLess(sum(roof) / len(roof), sum(body) / len(body), f"{name} {row} 行 {col} 列")

    def test_both_sides_stops_are_made_of_their_stop(self):
        """両側に待合室のある停留所の絵は、元の停留所の向き 0〜7 の後ろと向き 8〜15 の前の升と同じ（#1319・#1320）。床の灯りのある停留所（バス停・路面電車の停留所）は、後ろの絵に手前の床も入る（#1288）。"""
        from PIL import Image
        for name, (folder, base_name) in BOTH_SIDES.items():
            base = os.path.join(ROOT, "objects", "station", folder)
            with Image.open(os.path.join(base, base_name + ".png")) as one, Image.open(os.path.join(base, name + ".png")) as both:
                one, both = one.convert("RGB"), both.convert("RGB")
                script = os.path.join(base, "draw_stops.py")
                spec = importlib.util.spec_from_file_location(folder + "_draw_stops", script)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                made = mod.both_sheet(base_name) if folder == "tram_stops" else mod.both_sheet(os.path.join(base, base_name + ".png"))
                self.assertEqual(made.tobytes(), both.tobytes(), f"{script} を流し直していない")  # 道具の絵も比べる
                cell = lambda im, row, col: im.crop((col * 256, row * 256, (col + 1) * 256, (row + 1) * 256))
                glow = None
                if base_name in GLOW_STOPS:
                    with Image.open(os.path.join(base, base_name + "_glow.png")) as im:
                        glow = im.convert("RGBA")
                for season, top in ((0, 0), (1, SNOW_ROW)):
                    for col in range(16) if glow else ():  # 奥（0〜7）も手前（8〜15）も床の灯りがある（#1359）
                        self.assertIsNotNone(cell(glow, season, col).getchannel("A").getbbox(), f"{base_name}: 床の灯りが無い（{season} 行 {col} 列）")
                    for col in range(8):
                        self.assertEqual(cell(one, top + 1, col + 8).tobytes(), cell(both, top + 1, col).tobytes(), f"{name} {top + 1} 行 {col} 列")
                        want = cell(one, top, col)
                        if glow:  # 手前の待合室の向きが後ろの絵へ移した床（光の掛かる画素。#1288）も、後ろの絵に入る
                            lit = cell(glow, season, col + 8).getchannel("A").point(lambda a: 255 if a else 0)
                            self.assertIsNotNone(lit.getbbox(), f"{name}: 手前の待合室の光が無い（{top} 行 {col + 8} 列）")
                            want.paste(cell(one, top, col + 8), (0, 0), lit)
                            # 移した画素は前の絵に残さない（残ると、光の重ねを隠す）
                            front = cell(one, top + 1, col + 8)
                            front.paste((0, 0, 0), (0, 0), Image.eval(lit, lambda v: 255 - v))
                            self.assertEqual({c for _, c in front.getcolors(65536)} - {(0, 0, 0)}, {(231, 255, 255)}, f"{name} {top + 1} 行 {col + 8} 列")
                        self.assertEqual(want.tobytes(), cell(both, top, col).tobytes(), f"{name} {top} 行 {col} 列")

    def test_stop_roof_no_player_color2(self):
        """停留所の屋根に会社の色2 は使わない（#1011。鉄道の駅と同じ作り）。"""
        from PIL import Image
        import playercolor
        pc2 = set(playercolor.PC2)
        for name, folder in (("bus_stop", "road_stops"), ("truck_stop", "road_stops"), ("tram_stop", "tram_stops"),
                             ("bus_stop_wood", "road_stops"), ("truck_stop_brick", "road_stops"), ("tram_stop_wood", "tram_stops")):
            with Image.open(os.path.join(ROOT, "objects", "station", folder, name + ".png")) as im:
                im = im.convert("RGB")
                px = im.load()
                for row, col in [(r, c) for r in (0, 1, SNOW_ROW, SNOW_ROW + 1) for c in range(NEAR_STOP_LAYOUTS.get(name, LAYOUTS))] + [(2, 0)]:
                    n = sum(1 for x in range(256) for y in range(256) if px[col * 256 + x, row * 256 + y] in pc2)
                    self.assertEqual(n, 0, f"{name} {row} 行 {col} 列")

    def test_rail_station_roles(self):
        """線路の駅は 2 つ（#282）。旅客の駅は旅客・郵便（貨物は扱わない）、貨物の駅は貨物だけ。絵は旅客の駅と違う。"""
        from PIL import Image
        base = os.path.join(ROOT, "objects", "station", "rail_stops")
        tables = {}
        for key in ("train_station", "freight_station"):
            with open(os.path.join(base, key + ".yaml"), encoding="utf-8") as f:
                tables[key] = yaml.safe_load(f)
        pax, freight = tables["train_station"], tables["freight_station"]
        self.assertTrue(pax.get("enables_pax") and pax.get("enables_post") and not pax.get("enables_ware"))
        self.assertTrue(freight.get("enables_ware") and not freight.get("enables_pax") and not freight.get("enables_post"))
        with Image.open(os.path.join(base, "train_station.png")) as a, Image.open(os.path.join(base, "freight_station.png")) as b:
            a, b = a.convert("RGB"), b.convert("RGB")
            for col in range(16):
                y = 256 if col < 8 else 0  # 屋根・倉庫は、手前の向きは前の絵、奥の向きは後ろの絵
                box = (col * 256, y, col * 256 + 256, y + 256)
                self.assertNotEqual(a.crop(box).tobytes(), b.crop(box).tobytes(), f"貨物の駅の絵が旅客の駅と同じ（{col} 列）")

    def test_listed_in_docs(self):
        """docs/stations.md の駅の表に、全部の停留所が、扱う貨物とともに載っている。"""
        with open(os.path.join(ROOT, "docs", "stations.md"), encoding="utf-8") as f:
            doc = f.read()
        for p, d in stops():
            row = [ln for ln in doc.splitlines() if re.match(r"\|\s*`%s`\s*\|" % re.escape(d["name"]), ln)]
            self.assertEqual(len(row), 1, f"{p}: stations.md の表に無い")
            cells = [c.strip() for c in row[0].strip("|").split("|")]
            self.assertEqual(cells[1:4], [f"`{d['obj']}`", f"`{d['type']}`", f"`{d['waytype']}`"], p)
            for key in ("enables_pax", "enables_post", "enables_ware"):
                self.assertEqual(key in cells[4], bool(d.get(key)), f"{p}: 表の扱う貨物と {key} が合わない")


if __name__ == "__main__":
    unittest.main()
