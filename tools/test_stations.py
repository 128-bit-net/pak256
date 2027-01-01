"""道路の停留所・線路の駅・路面電車の停留所の表の検査（docs/stations.md）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import glob
import importlib.util
import json
import os
import re
import sys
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


CARGO_YARDS = ("", "_containers", "_goods", "_lamp", "_containers_low", "_tanks", "_bulk", "_crane")
SEAWALLS = ("_curb", "_curb_corner", "_fence", "_fence_corner", "_paving")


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


def matching(im, wanted):
    """im（RGB）の画素のうち、wanted の色のどれかである画素の真偽の面。"""
    import numpy as np
    a = np.asarray(im, dtype=np.int32)
    code = a[..., 0] << 16 | a[..., 1] << 8 | a[..., 2]
    return np.isin(code, [r << 16 | g << 8 | b for r, g, b in wanted])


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


def upper_tops(case, path, row, tall, layouts):
    """背の高い物の上の段（row 行が夏、次が雪）は、tall の向きだけに絵がある。絵の上端の y（下の段の升の上端が 0）を返す。"""
    from PIL import Image, ImageChops
    tops = []
    with Image.open(path) as src:
        im = src.convert("RGBA")
    for i in range(layouts):
        for season in (0, 1):
            cell = im.crop((i * 256, (row + season) * 256, i * 256 + 256, (row + season) * 256 + 256))
            drawn = len(set(cell.get_flattened_data())) > 1
            case.assertEqual(drawn, i in tall, f"{path}: 向き {i} の上の段（季節 {season}）")
            if drawn:
                bg = Image.new("RGBA", cell.size, cell.getpixel((0, 0)))   # 透明の抜き色は、シートによって色か α
                tops.append(ImageChops.difference(cell, bg).getbbox(alpha_only=False)[1] - 256)
    return tops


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


# 夜の灯り（#964）のある升。行ごとの列の並び（C = C9C9C9 の灯具・名板、w = 57656F か 4D4D4D の窓、C と w の両方は Cw、y = FFFF53（今はどの升にも無い）、. = 無し）
_NONE8, _FAR = ["."] * 8, ["C"] * 8
_EAVE = ["w", "Cw"] * 4   # 古い姿の停留所（#1476）の軒の灯と、標識の灯籠の窓（w）。NS の向きは軒の灯が陰の面だけで、光る色は B3B3B3
_RAIL = [_NONE8 + _FAR, _FAR + _NONE8, ["."] * 16]
_FREIGHT = [_NONE8 + ["Cw"] * 8, ["Cw"] * 8 + _NONE8, ["."] * 16]
NIGHT_CELLS = {
    **{f"rail_stops/{n}": _RAIL for n in ("train_station", "train_station_elev", "freight_station_elev")},
    **{f"monorail_stops/{n}": _RAIL for n in ("monorail_station", "monorail_station_elev")},
    "narrow_stops/narrow_train_station": _RAIL, "wide_stops/wide_train_station": _RAIL,
    # 貨物の駅は 8 列（layout.py の FREIGHT_COLUMNS）。クレーンのある奥の 2 列（4・5）は、後ろの絵に灯りが無く前の絵にある
    "rail_stops/train_station_open": _RAIL, "rail_stops/train_station_wait": _FREIGHT,   # #1303
    "rail_stops/train_station_open_both": [["C"] * 8, ["C"] * 8, _NONE8], "rail_stops/train_station_wait_both": [["Cw"] * 8, ["Cw"] * 8, _NONE8],
    **{f"{g}_stops/{g}_train_station_{k}": v for g in ("narrow", "wide") for k, v in (   # #1381
        ("open", _RAIL), ("wait", _FREIGHT), ("open_both", [["C"] * 8, ["C"] * 8, _NONE8]), ("wait_both", [["Cw"] * 8, ["Cw"] * 8, _NONE8]))},
    "monorail_stops/monorail_freight_station": [["."] * 6 + ["Cw"] * 2, ["w", "w", "Cw", "Cw", "w", "w", ".", "."], ["."] * 8],
    "rail_stops/freight_station": _FREIGHT, "narrow_stops/narrow_freight_station": _FREIGHT, "wide_stops/wide_freight_station": _FREIGHT,
    # 1900 年ごろの駅（#1520）。升の分け方と灯りの段は今の駅と同じ
    **{f"{d}_stops/{p}{k}": v for d, p in (("rail", ""), ("narrow", "narrow_"), ("wide", "wide_")) for k, v in (
        ("train_station_wood", _RAIL), ("freight_station_brick", _FREIGHT),
        ("train_station_terminus_wood", [["C"] * 4, ["C", "C", "Cw", "Cw"], ["."] * 4]),  # 向き 0・1 の奥の絵は、屋根に隠れる窓を光らせない
        ("train_station_both_wood", [["C"] * 8, ["C"] * 8, _NONE8]))},
    # 1900 年ごろのホーム（#1524）。升の分け方は今の同じ役と同じ
    **{f"{d}_stops/{p}train_station_{k}_wood": v for d, p in (("rail", ""), ("narrow", "narrow_"), ("wide", "wide_")) for k, v in (
        ("open", _RAIL), ("wait", _FREIGHT), ("open_both", [["C"] * 8, ["C"] * 8, _NONE8]), ("wait_both", [["Cw"] * 8, ["Cw"] * 8, _NONE8]))},
    "road_stops/bus_stop": [["C"] * 8 + _NONE8, _NONE8 + ["C"] * 8, ["."] * 16], "road_stops/bus_stop_both": [["C"] * 8, ["C"] * 8, _NONE8], "tram_stops/tram_stop": [["C"] * 8 + _NONE8, _NONE8 + ["C"] * 8, ["."] * 16], "tram_stops/tram_stop_both": [["C"] * 8, ["C"] * 8, _NONE8],
    "road_stops/truck_stop": [["w"] * 8, _NONE8, _NONE8],
    "road_stops/bus_stop_wood": [_EAVE + _NONE8, _NONE8 + _EAVE, ["."] * 16], "road_stops/bus_stop_both_wood": [_EAVE, _EAVE, _NONE8],
    "tram_stops/tram_stop_wood": [_EAVE + _NONE8, _NONE8 + _EAVE, ["."] * 16], "tram_stops/tram_stop_both_wood": [_EAVE, _EAVE, _NONE8],
    "road_stops/truck_stop_brick": [["w"] * 8, _NONE8, _NONE8], "ports/quay_brick": [["Cw"] * 4, ["."] * 4, ["."] * 4],
    "ports/canal_wharf_brick": [["w"] * 8, _NONE8, _NONE8],
    "ports/pier": [["Cw"] * 4, ["."] * 4, ["."] * 4], "ports/quay": [["Cw"] * 4, ["."] * 4, ["."] * 4],
    "ports/quay_busy": [["Cw"] * 4, ["."] * 4, ["."] * 4],
    "ports/quay_moor": [["C"] * 4, ["."] * 4, ["."] * 4],
    "ports/canal_wharf": [["Cw"] * 8, _NONE8, _NONE8],
    "ports/large_jetty": [["."] * 4, ["."] * 4, ["C"] * 4, ["."] * 4, ["C"] * 4, ["."] * 4],
    # 両側にホームのある駅（#1086）。行き止まりは 4 向き、両側と跨線橋は 8 向き
    **{f"{d}_stops/{p}train_station_terminus": [["Cw", "Cw", "C", "C"], ["C", "C", "Cw", "Cw"], ["."] * 4]
       for d, p in (("rail", ""), ("narrow", "narrow_"), ("wide", "wide_"))},
    **{f"{d}_stops/{p}train_station_both": [["C"] * 8, ["C"] * 8, _NONE8]
       for d, p in (("rail", ""), ("narrow", "narrow_"), ("wide", "wide_"))},
    # 跨線橋の奥の階段の窓は、奥の絵にある（手前の絵に入れると、隣の升の屋根に突き抜ける。#1160）
    **{f"{d}_stops/{p}train_station_bridge": [["Cw"] * 8, ["Cw"] * 8, _NONE8]
       for d, p in (("rail", ""), ("narrow", "narrow_"), ("wide", "wide_"))},
    # 片側ホームの跨線橋の駅（#1505）。後ろの 0〜7 はホームだけ、8〜15 は奥の階段の窓。前の 8〜15 は橋の窓だけ
    **{f"{d}_stops/{p}train_station_bridge_side": [["."] * 8 + ["Cw"] * 8, ["Cw"] * 8 + ["w"] * 8, ["."] * 16]
       for d, p in (("rail", ""), ("narrow", "narrow_"), ("wide", "wide_"))},
}


class NightLightTest(unittest.TestCase):
    def test_cells_with_lights(self):
        """灯りのある升と、道具の絵の行に灯りが無いこと。前の絵の行や突堤の升を落として描き直すと落ちる。雪の行（道具の絵の行の下）の灯りは夏と同じ。"""
        from PIL import Image
        for name, want in NIGHT_CELLS.items():
            with Image.open(os.path.join(ROOT, "objects", "station", name + ".png")) as src:
                im = src.convert("RGB")
            got = []
            for r in range(im.height // 256):
                row = []
                for c in range(im.width // 256):
                    colors = set(im.crop((c * 256, r * 256, c * 256 + 256, r * 256 + 256)).get_flattened_data())
                    mark = ("C" if (201, 201, 201) in colors else "") + ("w" if colors & {(87, 101, 111), (77, 77, 77)} else "") + ("y" if (255, 255, 83) in colors else "")
                    row.append(mark or ".")
                got.append(row)
            self.assertEqual(got, want + want[:-1], name)

    def test_old_sign_windows(self):
        """古い姿の停留所の標識の灯籠は、どの向きも夜に暖色が灯る（#1476。消えると夜に見えない。色で種類を分けない。#1727）。"""
        from PIL import Image
        warm = {(87, 101, 111), (77, 77, 77)}
        # 灯籠の窓だけなら 1 升 17〜22 画素。荷役所は小屋の窓 14 画素が足されて 32 画素なので、灯籠が消えると下限を割る
        # 運河の船着き場（れんが）は、小屋の窓 34 画素と灯籠 12 画素の 46 画素。灯籠が消えると下限を割る
        for name, wide, least, most in (("road_stops/bus_stop_wood", 16, 10, 26), ("tram_stops/tram_stop_wood", 16, 10, 26),
                                        ("road_stops/truck_stop_brick", 8, 24, 40), ("ports/canal_wharf_brick", 8, 36, 56),
                                        ("road_stops/bus_stop_both_wood", 8, 10, 26), ("tram_stops/tram_stop_both_wood", 8, 10, 26)):
            with Image.open(os.path.join(ROOT, "objects", "station", name + ".png")) as src:
                im = src.convert("RGB")
            for top in (0, SNOW_ROW):
                for c in range(wide):
                    for r in (0, 1) if "both" in name else (1 if c >= 8 else 0,):
                        y = (top + r) * 256
                        n = sum(px in warm for px in im.crop((c * 256, y, c * 256 + 256, y + 256)).get_flattened_data())
                        self.assertTrue(least <= n <= most, f"{name} {top + r} 行 {c} 列の灯る画素が {n}")

    def test_no_colored_lights_on_stops(self):
        """停留所・桟橋・運河の船着き場の絵に、色つきの光る色（赤・緑・黄）が無い（docs/player-color.md の「夜と灯りの色」。#1727）。"""
        from PIL import Image
        colored = {(255, 33, 29), (1, 221, 1), (255, 255, 83)}
        paths = [p for d in ("road_stops", "tram_stops") for p in glob.glob(os.path.join(ROOT, "objects", "station", d, "*.png"))]
        paths += [p for n in ("pier", "canal_wharf") for p in glob.glob(os.path.join(ROOT, "objects", "station", "ports", n + "*.png"))]
        self.assertGreater(len(paths), 20)
        for path in paths:
            with Image.open(path) as src:
                found = colored & set(src.convert("RGB").get_flattened_data())
            self.assertFalse(found, os.path.relpath(path, ROOT))

    def test_sign_colors(self):
        """標識は、描いた板の白と印の画素を同じ位置で置き換え（印は光らない塗りの色）、歩道・支柱・透明は変えない（形が太らない）。"""
        from PIL import Image
        sys.path.insert(0, os.path.join(ROOT, "objects", "station", "blender"))
        import stop_sheet
        clear = stop_sheet.tool_art.CLEAR
        before = [(230, 230, 230), (163, 164, 163), (127, 46, 42), (44, 105, 68), (150, 110, 109), (163, 163, 155), (160, 135, 45), clear]
        after = [(201, 201, 201), (179, 179, 179), (216, 48, 40), (32, 160, 80), (150, 110, 109), (179, 179, 179), (232, 184, 32), clear]   # 印の色は値で書く（定数を光る色に戻しても落ちるように）
        cell = Image.new("RGB", (len(before), 1))
        cell.putdata(before)
        mask = Image.new("L", (len(before) * 3, 3), 1)
        self.assertEqual(list(stop_sheet.sign_colors(cell, mask).get_flattened_data()), after)
        few = Image.new("L", mask.size, 0)
        few.paste(1, (0, 0, mask.width, 1))   # 3 x 3 のうち 1 行だけ（半分未満）は、板の外
        self.assertEqual(list(stop_sheet.sign_colors(cell, few).get_flattened_data()), before)
        self.assertEqual(list(stop_sheet.sign_colors(cell, Image.new("L", mask.size, 0)).get_flattened_data()), before)

    def test_lit_sheet(self):
        """lit_sheet は、指定した升の、灯りのマスクの所だけを光る色に置き換える。透明の所と、指定の無い升は変えない。"""
        import tempfile

        from PIL import Image
        sys.path.insert(0, os.path.join(ROOT, "objects", "station", "blender"))
        import lights
        import stop_sheet
        clear, grey = stop_sheet.tool_art.CLEAR, (190, 190, 190)
        sheet = Image.new("RGB", (512, 512), clear)
        for x, y in ((0, 0), (0, 256), (256, 0)):
            sheet.paste(grey, (x, y, x + 256, y + 100))
        with tempfile.TemporaryDirectory() as work:
            mask = Image.new("L", (768, 768), 0)
            mask.paste(lights.value("lamp"), (0, 0, 768, 600))   # 上の 200 画素。100〜199 は絵の無い所
            mask.convert("RGBA").save(os.path.join(work, "b0_light.png"))
            out = stop_sheet.lit_sheet(sheet, work, {"b0": (0, 0), "f0": (0, 1)})
        self.assertEqual(out.getpixel((5, 5)), (201, 201, 201))
        self.assertEqual(out.getpixel((5, 150)), clear)
        self.assertEqual(out.crop((0, 256, 512, 512)).tobytes(), sheet.crop((0, 256, 512, 512)).tobytes())
        self.assertEqual(out.crop((256, 0, 512, 256)).tobytes(), sheet.crop((256, 0, 512, 256)).tobytes())

    def test_lit_sheet_sign_with_window(self):
        """sign=True は lamp の印の所だけを標識の決まり（白は灯り、色は塗り）にし、同じ升のほかの印（小屋の窓）はふつうに灯す（桟橋・運河の船着き場。#1028）。"""
        import tempfile

        from PIL import Image
        sys.path.insert(0, os.path.join(ROOT, "objects", "station", "blender"))
        import lights
        import stop_sheet
        white, mark, glass = (230, 230, 230), (160, 135, 45), (60, 80, 100)
        sheet = Image.new("RGB", (256, 256), white)
        sheet.paste(mark, (0, 100, 256, 200))    # 板の中の黄の印
        sheet.paste(glass, (0, 200, 256, 256))
        with tempfile.TemporaryDirectory() as work:
            mask = Image.new("L", (768, 768), lights.value("lamp"))
            mask.paste(lights.value("window"), (0, 600, 768, 768))
            mask.convert("RGBA").save(os.path.join(work, "b0_light.png"))
            out = stop_sheet.lit_sheet(sheet, work, {"b0": (0, 0)}, sign=True)
        self.assertEqual(out.getpixel((5, 5)), (201, 201, 201))
        self.assertEqual(out.getpixel((5, 150)), (232, 184, 32))
        self.assertIn(out.getpixel((5, 220)), {lights._rgb(c) for c in lights._WARM})


class SnowArtTest(unittest.TestCase):
    """雪の絵（#1026）。シートの雪の行は道具の絵の行の下（突堤は 6 行、ほかは 3 行下）に、夏と同じ並びで置く。"""

    def pairs(self):
        """(物, 夏のセル, 雪のセル, 行, 列)。夏に絵のある升だけ。雪が載らず夏の絵を指す升（SUMMER_BACK）は除く。"""
        from PIL import Image
        for p in sorted(glob.glob(os.path.join(ROOT, "objects", "station", "**", "*.png"), recursive=True)):
            name = os.path.basename(p)[:-4]
            if os.path.basename(os.path.dirname(p)) in ("station_houses", "station_plaza", "station_stairs", "cargo_yard", "seawall"):  # 駅舎・広場・階段・荷さばき場・護岸は行の並びが違う（それぞれの検査が雪の絵を見る）
                continue
            if name.endswith("_cursor"):  # カーソルはシートから組んだ 1 枚（test_station_cursors.py が見る）
                continue
            if name.endswith("_glow"):  # 床の光の絵（test_glow_sheets が見る。#1288）
                continue
            with Image.open(p) as src:
                im = src.convert("RGB")
            rows, top = (range(5), 6) if name == "large_jetty" else (range(2), SNOW_ROW)
            tall = name == "quay_crane"   # 背の高い港は、一番下に上の段の夏と雪の 2 行が付く（#1393）
            self.assertIn(im.height // 256, (top * 2 + 1,) if tall else (top * 2 - 1, top + 2), name)
            if tall:
                for c in range(im.width // 256):
                    summer, snow = (im.crop((c * 256, y * 256, c * 256 + 256, y * 256 + 256)) for y in (top * 2 - 1, top * 2))
                    if len(colors(summer)) > 1:
                        yield name, summer, snow, top * 2 - 1, c
            for r in rows:
                for c in range(im.width // 256):
                    summer, snow = (im.crop((c * 256, y * 256, c * 256 + 256, y * 256 + 256)) for y in (r, r + top))
                    if len(colors(summer)) > 1 and not (r == 0 and c in SUMMER_BACK.get(name, ())):
                        yield name, summer, snow, r, c

    def test_snow_differs_from_summer(self):
        """雪の升は夏の写しでない（雪の部品が足されないまま描き直すと落ちる）。"""
        import numpy as np
        for name, summer, snow, r, c in self.pairs():
            a, b = (np.asarray(cell, dtype=np.int32) for cell in (summer, snow))
            changed = int((np.abs(a - b).max(-1) > 24).sum())
            # 小さい無人駅の手前の絵は灯と駅名の板だけで、雪が載るのは頭の所の数画素（#1698）
            least = 5 if r == 1 and name.removeprefix("narrow_") in HALTS else 20
            self.assertGreater(changed, least, f"{name} {r} 行 {c} 列の雪の絵が夏と同じ")

    def test_snow_lamps_match_summer(self):
        """灯りの色の画素は夏と同じ位置。標識の縁の 1 画素は、後ろが透明か雪かで板の白に数えるかが変わる。"""
        lamps = {(201, 201, 201), (87, 101, 111), (77, 77, 77)}
        for name, summer, snow, r, c in self.pairs():
            a, b = (matching(cell, lamps) for cell in (summer, snow))
            limit = 3 if "train_station_wait" in name else 1   # 待合室の駅は、駅名の板の上の雪が後ろの窓に 3 画素掛かる（#1303）
            self.assertLessEqual(int((a != b).sum()), limit, f"{name} {r} 行 {c} 列の灯りが夏と違う")


class LevelTest(unittest.TestCase):
    """pak128 の同じ役の物に合わせた level（#349。docs/stations.md の「level の決め方」）。"""

    # quay の表の 6 はゲームでは 5（makeobj が type=dock の level を 1 引く）。桟橋の 5 にそろえて書き直さない
    LEVELS = {"bus_stop_wood": 2, "bus_stop_both_wood": 4, "tram_stop_wood": 2, "tram_stop_both_wood": 4,
              "truck_stop_brick": 3, "quay_brick": 6, "bus_stop": 2, "bus_stop_both": 4, "tram_stop_both": 4, "truck_stop": 3, "train_station": 2, "freight_station": 2, "tram_stop": 2,
              "train_station_elev": 2, "freight_station_elev": 2,
              "monorail_station": 4, "monorail_station_elev": 4, "monorail_freight_station": 2, "pier": 5, "quay": 6, "canal_wharf": 2, "canal_wharf_brick": 2,
              "narrow_train_station": 2, "narrow_freight_station": 2, "wide_train_station": 2, "wide_freight_station": 2, "large_berth": 5, "large_jetty": 5, "quay_busy": 6, "quay_plain": 6, "quay_moor": 6, "quay_crane": 6, "large_berth_busy": 5,
              **{g + k: 4 for g in ("", "narrow_", "wide_") for k in VARIANT_LAYOUTS},  # 両側にホームのある駅（#1086）
              **{p + k: 4 if k in PLATFORM_BOTH else 2 for p in ("", "narrow_", "wide_") for k in PLATFORMS},  # #1303・#1381
              **{p + k: 1 for p in ("", "narrow_") for k in HALTS},  # 小さい無人駅のホーム（#1698）
              **{p + "train_station_bridge_side": 2 for p in ("", "narrow_", "wide_")},  # 片側ホームの跨線橋の駅（#1505）
              **{p + k: 2 for p in ("", "narrow_", "wide_") for k in ("train_station_wood", "freight_station_brick")},  # 1900 年ごろの駅（#1520）。今の駅と同じ
              "station_house_small": 2, "station_house_large": 8, "station_shelter": 1,
              "monorail_station_stairs_beam": 1, "monorail_station_stairs_deck": 1, "station_stairs": 1, "station_stairs_old": 1, "station_stairs_elevator": 2,
              **{"station_plaza" + k: 1 for k in ("", "_pattern", "_flowerbed", "_planter", "_benches", "_lamp")},
              **{"cargo_yard" + k: 1 for k in CARGO_YARDS},
              **{"seawall" + k: 1 for k in SEAWALLS}}

    def test_levels(self):
        found = {}
        for p in glob.glob(os.path.join(ROOT, "objects", "station", "**", "*.yaml"), recursive=True):
            with open(p, encoding="utf-8") as f:
                found[os.path.basename(p)[:-5]] = int(yaml.safe_load(f)["level"])
        self.assertEqual(found, self.LEVELS)


class StationHouseTest(unittest.TestCase):
    """駅舎（付属の建物。#1086）の表とシート。大きさと升の並びは station_houses/house_layout.py。"""

    def load(self):
        base = os.path.join(ROOT, "objects", "station", "station_houses")
        spec = importlib.util.spec_from_file_location("house_layout", os.path.join(base, "house_layout.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for key in mod.HOUSES:
            with open(os.path.join(base, key + ".yaml"), encoding="utf-8") as f:
                yield mod, base, key, yaml.safe_load(f)

    def test_street_lamp_glow(self):
        """4 つの向き × 夏・雪の front に、街灯の足元の淡い光がある（#1126）。窓の灯りの段は lights.MIN_LEVEL より下がらないので、それより薄い画素で見分ける。"""
        from PIL import Image
        import lights
        for D, base, key, _ in self.load():
            n = D.HOUSES[key]["tiles"]
            with Image.open(os.path.join(base, key + ".png")) as im:
                im = im.convert("RGBA")
            for row in (2, 3):
                for i in range(4):
                    part = im.crop((i * n * 256, row * 256, (i + 1) * n * 256, (row + 1) * 256))
                    faint = sum(1 for p in part.get_flattened_data()
                                if p[:3] == lights._rgb(lights.GLOW_COLOR) and p[3] and lights.level(p[3]) < lights.MIN_LEVEL)
                    self.assertGreater(faint, 50, f"{key} 向き {i} 行 {row} に足元の光が無い")

    def test_ground_shadow(self):
        """shadow の物（舗装の無い待合）は、建物の行（0・1 行）の全部の向きに、地面の影（半透明の黒）がある。"""
        import numpy as np
        from PIL import Image
        spec = importlib.util.spec_from_file_location("ground_shadow", os.path.join(ROOT, "tools", "blender", "shadow.py"))
        shadow = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(shadow)
        for D, base, key, _ in self.load():
            if not D.HOUSES[key].get("shadow"):
                continue
            n = D.HOUSES[key]["tiles"]
            with Image.open(os.path.join(base, key + ".png")) as im:
                a = np.asarray(im.convert("RGBA"))
            dark = (a[..., :3] == 0).all(-1) & (a[..., 3] > 0) & (a[..., 3] <= shadow.MAX_ALPHA)
            for row in (0, 1):
                for i in range(4):
                    self.assertGreater(int(dark[row * 256:(row + 1) * 256, i * n * 256:(i + 1) * n * 256].sum()), 0, f"{key} 向き {i} 行 {row} に影が無い")

    def test_tables_and_sheets(self):
        from PIL import Image
        seen = []
        for D, base, key, d in self.load():
            seen.append(key)
            n = D.HOUSES[key]["tiles"]
            self.assertEqual((d["name"], d["obj"], d["type"], d["waytype"]), ("pak256_" + key, "building", "extension", "track"))
            self.assertEqual(str(d["dims"]), f"{n},1,4")
            self.assertTrue(d["enables_pax"] and d["enables_post"] and d["needs_ground"])
            refs = [r for k in ("backimage", "frontimage") for r in names(d[k])]
            self.assertEqual(len(refs), len(set(refs)), f"{key}: 同じセルを 2 回指す")
            self.assertEqual(len(refs), 2 * 2 * 4 * n, f"{key}: 2 層 × 2 季節 × 4 向き × 升の数だけ指す")
            # 後ろは 0（夏）・1（雪）行、前（灯り）は 2・3 行。向き i の升は i * n 列から。向き 1・3 は縦に並ぶ
            for layer, top in (("backimage", 0), ("frontimage", 2)):
                for i in range(4):
                    for k in range(n):
                        x, y = (k, 0) if i % 2 == 0 else (0, k)
                        want = {season: f"{key}.{top + season}.{i * n + k}" for season in (0, 1)}
                        self.assertEqual(d[layer][i][y][x][0][0], want, f"{key}: {layer}[{i}][{y}][{x}]")
            with Image.open(os.path.join(base, key + ".png")) as im:
                im = im.convert("RGB")
                self.assertEqual(im.size, (256 * 4 * n, 256 * 5))
                for col in range(4 * n):
                    cells = [set(im.crop((col * 256, r * 256, col * 256 + 256, r * 256 + 256)).get_flattened_data()) for r in range(4)]
                    self.assertGreater(len(cells[0]), 1, f"{key} {col} 列の建物が空")
                    self.assertNotEqual(cells[0], cells[1], f"{key} {col} 列の雪の絵が夏と同じ")
                    self.assertTrue(len(cells[2]) > 1 and len(cells[3]) > 1, f"{key} {col} 列の夜の灯りが無い")
        self.assertEqual(seen, ["station_house_small", "station_house_large", "station_shelter"])

    def test_listed_in_docs(self):
        with open(os.path.join(ROOT, "docs", "stations.md"), encoding="utf-8") as f:
            doc = f.read()
        for _D, _base, key, d in self.load():
            row = [ln for ln in doc.splitlines() if re.match(r"\|\s*`%s`\s*\|" % d["name"], ln)]
            self.assertEqual(len(row), 1, f"{key}: stations.md の表に無い")


class StationStairsTest(unittest.TestCase):
    """高架の駅の階段（#1693）の表とシート。表の値は station_stairs/draw_stairs.py。"""

    MODELS = {"monorail_station_stairs_beam": "stairs_low", "monorail_station_stairs_deck": "stairs_roof", "station_stairs": "stairs_roof", "station_stairs_old": "stairs_brick", "station_stairs_elevator": "stairs_lift"}
    # 名前: (waytype, 郵便, 登場, 引退, 通路の種類)。draw_stairs.py の表と比べず、ここに直に書く
    EXPECTED = {
        "monorail_station_stairs_beam": ("monorail_track", False, 1930, None, "low"),
        "monorail_station_stairs_deck": ("monorail_track", False, 1930, None, "mono"),
        "station_stairs": ("track", True, 1950, None, "std"),
        "station_stairs_old": ("track", True, 1900, 1950, "std"),
        "station_stairs_elevator": ("track", True, 1990, None, "std"),
    }

    @staticmethod
    def module(name):
        path = os.path.join(ROOT, "objects", "station", "station_stairs", name + ".py")
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def load(self):
        base = os.path.join(ROOT, "objects", "station", "station_stairs")
        mod = self.module("draw_stairs")
        for key in mod.STAIRS:
            with open(os.path.join(base, key + ".yaml"), encoding="utf-8") as f:
                yield base, key, mod.STAIRS[key], yaml.safe_load(f), None

    def test_tables_and_sheets(self):
        from PIL import Image
        seen = []
        for base, key, _o, d, _ in self.load():
            seen.append(key)
            waytype, post, intro, retire, _rail = self.EXPECTED[key]
            self.assertEqual((d["name"], d["obj"], d["type"], d["waytype"]), ("pak256_" + key, "building", "extension", waytype))
            self.assertEqual(str(d["dims"]), "1,1,4")
            self.assertTrue(d["enables_pax"] and d["needs_ground"])
            self.assertEqual((d["intro_year"], d.get("retire_year")), (intro, retire))
            self.assertEqual("enables_post" in d, post)
            for layer, top in (("backimage", 0), ("frontimage", 2)):
                for i in range(4):
                    self.assertEqual(d[layer][i][0][0][0][0], {s: f"{key}.{top + s}.{i}" for s in (0, 1)}, f"{key}: {layer}[{i}]")
            with Image.open(os.path.join(base, key + ".png")) as im:
                im = im.convert("RGB")
                self.assertEqual(im.size, (256 * 4, 256 * 5))
                for col in range(4):
                    cells = [set(im.crop((col * 256, r * 256, col * 256 + 256, r * 256 + 256)).get_flattened_data()) for r in range(4)]
                    self.assertGreater(len(cells[0]), 1, f"{key} {col} 列の建物が空")
                    self.assertNotEqual(cells[0], cells[1], f"{key} {col} 列の雪の絵が夏と同じ")
                    self.assertTrue(len(cells[2]) > 1 and len(cells[3]) > 1, f"{key} {col} 列の夜の灯りが無い")
                columns = {im.crop((col * 256, 0, col * 256 + 256, 512)).tobytes() for col in range(4)}
                self.assertEqual(len(columns), 4, f"{key}: 4 向きに同じ絵がある")
                self.assertGreater(len(set(im.crop((0, 1024, 256, 1280)).get_flattened_data())), 1, f"{key}: 道具の絵が空")
        self.assertEqual(seen, list(self.EXPECTED))

    def test_layout(self):
        layout = self.module("stairs_layout")
        self.assertEqual({k: v["rail"] for k, v in layout.STAIRS.items()}, {k: v[4] for k, v in self.EXPECTED.items()})
        self.assertEqual({k: v["model"] for k, v in layout.STAIRS.items()}, self.MODELS)
        # 渡りの床は、高架の床 10.78m にホームの床の高さ（標準軌 0.9m・モノレール 2.4m）を足した高さ。線路の側（low）は桁の下をくぐる
        self.assertEqual({k: round(v["floor"], 2) for k, v in layout.RAILS.items()}, {"std": 11.68, "mono": 13.18, "low": 5.20})
        spec = importlib.util.spec_from_file_location("monorail_layout", os.path.join(ROOT, "objects", "station", "monorail_stops", "layout.py"))
        mono = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mono)
        self.assertEqual(layout.BEAM, (mono.BEAM_W / 2, mono.GIRDER_BOTTOM_M))
        # 屋根の厚み 0.30m（blender/stairs_roof.py の t）まで含めて、桁の下面より低い
        self.assertLess(layout.RAILS["low"]["floor"] + layout.HEAD + 0.30, layout.BEAM[1])
        # ホームの側の通路は、ホームの外の縁で終わる
        self.assertAlmostEqual(layout.TILE + layout.RAILS["mono"]["end"], mono.PLATFORM_C[1], places=1)
        self.assertEqual([(o["walk"], o["end"], o["flip"]) for o in layout.LOW],
                         [(8.8, -34.6, True), (8.8, -34.6, False), (3.9, -29.5, True), (3.9, -29.5, False)])

    def test_listed_in_docs(self):
        with open(os.path.join(ROOT, "docs", "stations.md"), encoding="utf-8") as f:
            doc = f.read()
        for _base, key, _o, d, _ in self.load():
            row = [ln for ln in doc.splitlines() if re.match(r"\|\s*`%s`\s*\|" % d["name"], ln)]
            self.assertEqual(len(row), 1, f"{key}: stations.md の表に無い")


class CatenaryToolbarTest(unittest.TestCase):
    """狭軌・広軌の架線と架線の撤去は、menuconf.tab のその waytype のツールバーに行が無いと使えない（#1546）。"""

    def test_gauge_toolbars_have_catenary(self):
        with open(os.path.join(ROOT, "config", "menuconf.tab"), encoding="utf-8", errors="replace") as f:
            menu = f.read()
        for waytype in (6, 8):
            with self.subTest(waytype=waytype):
                bar = re.search(r"(?m)^(toolbar\[\d+\])\[\d+\]=wayobjs\(%d\)\s*$" % waytype, menu)
                self.assertIsNotNone(bar, "wayobjs の行が無い")
                self.assertRegex(menu, r"(?m)^%s\[\d+\]=general_tool\[33\],,,%d\s*$" % (re.escape(bar[1]), waytype))


class ExtensionToolbarTest(unittest.TestCase):
    """付属の建物（type: extension）は、その waytype の道具の並びに menuconf.tab の行が無いと建てられない（#1391）。"""

    WAYTYPES = {"road": 1, "track": 2, "water": 3, "monorail_track": 5, "maglev_track": 6, "tram_track": 7, "narrowgauge_track": 8, "air": 16}

    def test_every_extension_waytype_is_in_a_toolbar(self):
        with open(os.path.join(ROOT, "config", "menuconf.tab"), encoding="utf-8", errors="replace") as f:
            menu = f.read()
        listed = {int(m) for m in re.findall(r"(?m)^toolbar\[\d+\]\[\d+\]=buildings\(35,(\d+)\)", menu)}
        used = {}
        for path in glob.glob(os.path.join(ROOT, "objects", "**", "*.yaml"), recursive=True):
            with open(path, encoding="utf-8") as f:
                for d in yaml.safe_load_all(f):
                    if isinstance(d, dict) and d.get("obj") == "building" and d.get("type") == "extension":
                        used.setdefault(d.get("waytype"), d["name"])
        self.assertIn("water", used)
        missing = {w: name for w, name in used.items() if (0 if w is None else self.WAYTYPES.get(w)) not in listed}
        self.assertEqual(missing, {}, "menuconf.tab に buildings(35,<waytype>) の行が無い")


class CargoYardTest(unittest.TestCase):
    """港の荷さばき場の部品（#1391）の表とシート。物の一覧とシートの行は cargo_yard/yard_layout.py。"""

    YEARS = {"": 1900, "_containers": 1957, "_goods": 1900, "_lamp": 1950, "_containers_low": 1957, "_tanks": 1900, "_bulk": 1900, "_crane": 1900}

    def load(self):
        base = os.path.join(ROOT, "objects", "station", "cargo_yard")
        spec = importlib.util.spec_from_file_location("yard_layout", os.path.join(base, "yard_layout.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for key in mod.YARDS:
            with open(os.path.join(base, key + ".yaml"), encoding="utf-8") as f:
                yield mod, base, key, yaml.safe_load(f)

    def test_tables_and_sheets(self):
        seen = []
        for D, base, key, d in self.load():
            seen.append(key)
            back, front, _ = D.rows(key)
            self.assertEqual((d["name"], d["obj"], d["type"], d["waytype"], str(d["dims"])), ("pak256_" + key, "building", "extension", "water", "1,1,4"))
            self.assertTrue(d["enables_ware"] and d["needs_ground"])
            self.assertFalse(d.get("enables_pax") or d.get("enables_post"), key)
            self.assertEqual(d["intro_year"], self.YEARS[key[len("cargo_yard"):]], key)
            layers = [("backimage", back)] + ([("frontimage", front)] if front is not None else [])
            for layer, top in layers:
                for i in range(4):
                    self.assertEqual(d[layer][i][0][0][0][0], {s: f"{key}.{top + s}.{i}" for s in (0, 1)}, f"{key}: {layer}[{i}]")
            self.assertEqual("frontimage" in d, front is not None, key)
            up = D.upper_row(key)
            if up is not None:
                tops = upper_tops(self, os.path.join(base, key + ".png"), up, D.TALL_UPPER, 4)
                self.assertEqual(d["height_clearance"], max(0, 128 - min(tops)) // 32, key)
            if up is not None:   # 背の高い物は、上の段（高さ 1）の絵と、上に空ける段数の指定を持つ
                self.assertEqual(d["height_clearance"], D.TALL_CLEARANCE, key)
                for i in range(4):
                    if i in D.TALL_UPPER:
                        self.assertEqual(d["backimage"][i][0][0][1][0], {s: f"{key}.{up + s}.{i}" for s in (0, 1)}, f"{key}: 上の段[{i}]")
                    else:
                        self.assertNotIn(1, d["backimage"][i][0][0], f"{key}: 下の段に収まる向き[{i}]")
        self.assertEqual(sorted(seen), sorted("cargo_yard" + k for k in CARGO_YARDS))

    def test_ground_is_opaque(self):
        """升の地面の画素は全部不透明（並べた境に芝が出ない）。"""
        import numpy as np
        from PIL import Image
        sys.path.insert(0, os.path.join(ROOT, "objects", "gui"))
        import tile_art
        inside = tile_art.shape()
        for D, base, key, _ in self.load():
            back = D.rows(key)[0]
            with Image.open(os.path.join(base, key + ".png")) as im:
                im = im.convert("RGBA")
            for row in (back, back + 1):
                for i in range(4):
                    alpha = np.asarray(im.crop((i * 256, row * 256, (i + 1) * 256, (row + 1) * 256)))[..., 3]
                    self.assertTrue((alpha[inside] == 255).all(), f"{key} {i} 列 {row} 行の升の地面に透けた画素がある")
            for i in range(4):
                cells = [im.crop((i * 256, row * 256, (i + 1) * 256, (row + 1) * 256)).tobytes() for row in (back, back + 1)]
                self.assertNotEqual(cells[0], cells[1], f"{key} {i} 列の雪の絵が夏と同じ")

    def test_lamp_glow(self):
        """灯のある舗装は、4 つの向き × 夏・雪の front に、足元の淡い光がある。"""
        from PIL import Image
        import lights
        lit = []
        for D, base, key, _ in self.load():
            front = D.rows(key)[1]
            if front is None:
                continue
            lit.append(key)
            with Image.open(os.path.join(base, key + ".png")) as im:
                im = im.convert("RGBA")
            for row in (front, front + 1):
                for i in range(4):
                    part = im.crop((i * 256, row * 256, (i + 1) * 256, (row + 1) * 256))
                    faint = sum(1 for p in part.get_flattened_data()
                                if p[:3] == lights._rgb(lights.GLOW_COLOR) and p[3] and lights.level(p[3]) < lights.MIN_LEVEL)
                    self.assertGreater(faint, 50, f"{key} 向き {i} 行 {row} に足元の光が無い")
        self.assertEqual(lit, ["cargo_yard_lamp", "cargo_yard_crane"])


class SeawallTest(unittest.TestCase):
    """港の護岸の部品（#1392）の表とシート。物の一覧とシートの行は seawall/seawall_layout.py。"""

    def load(self):
        base = os.path.join(ROOT, "objects", "station", "seawall")
        spec = importlib.util.spec_from_file_location("seawall_layout", os.path.join(base, "seawall_layout.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for key in mod.SEAWALLS:
            with open(os.path.join(base, key + ".yaml"), encoding="utf-8") as f:
                yield mod, base, key, yaml.safe_load(f)

    def test_paving_is_replaced_by_station_plaza_in_ship_toolbar(self):
        """護岸の舗装は道具の並びに出さず（物は残す）、船の道具には駅前広場の舗装を出す（#1470）。"""
        with_icon = {key: "icon" in d for _, _, key, d in self.load()}
        self.assertEqual(with_icon, {key: key != "seawall_paving" for key in with_icon})
        with open(os.path.join(ROOT, "objects", "station", "station_plaza", "station_plaza.yaml"), encoding="utf-8") as f:
            self.assertIn("icon", yaml.safe_load(f))  # icon が無いと本体は道具を作らず、並びから黙って消える
        with open(os.path.join(ROOT, "config", "menuconf.tab"), encoding="utf-8", errors="replace") as f:
            menu = f.read()
        # 段の番号は並びを替えるとずれるので、SHIPTOOLS の行から読む
        bar = re.search(r"(?m)^toolbar\[0\]\[\d+\]=toolbar\[(\d+)\],48,,SHIPTOOLS,", menu).group(1)
        self.assertRegex(menu, r"(?m)^toolbar\[%s\]\[\d+\]=general_tool\[19\],,,pak256_station_plaza\s*$" % bar)

    def test_put_icon_keeps_other_cells(self):
        """render_seawall.py --icons-only の書き換えは、道具の絵の行だけを変える（灯りのある物と無い物）。"""
        import tempfile

        base = os.path.join(ROOT, "objects", "station", "seawall")
        sys.path.insert(0, os.path.join(base, "blender"))
        import render_seawall as R
        from PIL import Image

        with tempfile.TemporaryDirectory() as work:
            raw = Image.new("RGB", (1024, 1024), (231, 255, 255))
            raw.paste((120, 130, 140), (300, 300, 700, 700))
            raw.save(os.path.join(work, "icon_raw.png"))
            for key in ("seawall_fence", "seawall_curb"):
                row = R.D.rows(key)[2]
                sheet = Image.open(os.path.join(base, key + ".png")).convert("RGBA")
                out = sheet.copy()
                R.put_icon(out, key, work)
                box = (0, row * 256, 256, (row + 1) * 256)
                self.assertNotEqual(out.crop(box).tobytes(), sheet.crop(box).tobytes(), key)
                out.paste(sheet.crop(box), box)
                self.assertEqual(out.tobytes(), sheet.tobytes(), key)

    def test_tables_and_sheets(self):
        seen = []
        for D, base, key, d in self.load():
            seen.append(key)
            back, front, _ = D.rows(key)
            self.assertEqual((d["name"], d["obj"], d["type"], d["waytype"], str(d["dims"])), ("pak256_" + key, "building", "extension", "water", "1,1,4"))
            self.assertTrue(d["needs_ground"])
            self.assertEqual(d["intro_year"], 1900, key)
            # 縁石の舗装は貨物、柵の散歩道と舗装は旅客
            cargo = key.startswith("seawall_curb")
            self.assertEqual((bool(d.get("enables_ware")), bool(d.get("enables_pax")), bool(d.get("enables_post"))), (cargo, not cargo, False), key)
            layers = [("backimage", back)] + ([("frontimage", front)] if front is not None else [])
            for layer, top in layers:
                for i in range(4):
                    self.assertEqual(d[layer][i][0][0][0][0], {s: f"{key}.{top + s}.{i}" for s in (0, 1)}, f"{key}: {layer}[{i}]")
            self.assertEqual("frontimage" in d, front is not None, key)
        self.assertEqual(sorted(seen), sorted("seawall" + k for k in SEAWALLS))

    def test_ground_is_opaque(self):
        """升の地面の画素は全部不透明（並べた境に芝が出ない）。夏と雪の絵は違う。"""
        import numpy as np
        from PIL import Image
        sys.path.insert(0, os.path.join(ROOT, "objects", "gui"))
        import tile_art
        inside = tile_art.shape()
        for D, base, key, _ in self.load():
            back = D.rows(key)[0]
            with Image.open(os.path.join(base, key + ".png")) as im:
                im = im.convert("RGBA")
            for row in (back, back + 1):
                for i in range(4):
                    alpha = np.asarray(im.crop((i * 256, row * 256, (i + 1) * 256, (row + 1) * 256)))[..., 3]
                    self.assertTrue((alpha[inside] == 255).all(), f"{key} {i} 列 {row} 行の升の地面に透けた画素がある")
            for i in range(4):
                cells = [im.crop((i * 256, row * 256, (i + 1) * 256, (row + 1) * 256)).tobytes() for row in (back, back + 1)]
                self.assertNotEqual(cells[0], cells[1], f"{key} {i} 列の雪の絵が夏と同じ")


    def test_water_side_follows_layout(self):
        """縁の形（水の側の辺）は、向き（列）と合う。床が同じ舗装と比べ、違う画素が水の辺の中ほどにだけ出る。"""
        import numpy as np
        from PIL import Image
        mids = ((64, 224), (192, 224), (192, 160), (64, 160))  # 南・東・北・西の辺の中ほど
        yy, xx = np.mgrid[0:256, 0:256]

        def cell(path, row, col):
            with Image.open(path) as im:
                return np.asarray(im.convert("RGBA").crop((col * 256, row * 256, (col + 1) * 256, (row + 1) * 256))).astype(int)

        for D, base, key, _ in self.load():
            corner = D.SEAWALLS[key]["corner"]
            if corner is None:
                continue
            if D.SEAWALLS[key]["kind"] == "quay":
                ref = os.path.join(os.path.dirname(base), "cargo_yard", "cargo_yard.png")
            else:
                ref = os.path.join(base, "seawall_paving.png")
            back = D.rows(key)[0]
            for season, row in enumerate((back, back + 1)):
                for i in range(4):
                    a, b = cell(os.path.join(base, key + ".png"), row, i), cell(ref, season, 0)
                    differ = (np.abs(a[..., :3] - b[..., :3]).max(axis=2) > 20) & (a[..., 3] == 255) & (b[..., 3] == 255)
                    for edge, (x, y) in enumerate(mids):
                        count = int((differ & ((xx - x) ** 2 + (yy - y) ** 2 < 28 ** 2)).sum())
                        where = f"{key} 向き {i} 行 {row} の辺 {edge}: {count} 画素"
                        if edge in D.sides(key, i):
                            self.assertGreater(count, 40, where)
                        else:
                            self.assertLess(count, 20, where)

    def test_lamp_glow(self):
        """灯のある部品は、4 つの向き × 夏・雪の front に、足元の淡い光がある。"""
        from PIL import Image
        import lights
        lit = []
        for D, base, key, _ in self.load():
            front = D.rows(key)[1]
            if front is None:
                continue
            lit.append(key)
            with Image.open(os.path.join(base, key + ".png")) as im:
                im = im.convert("RGBA")
            for row in (front, front + 1):
                for i in range(4):
                    part = im.crop((i * 256, row * 256, (i + 1) * 256, (row + 1) * 256))
                    faint = sum(1 for p in part.get_flattened_data()
                                if p[:3] == lights._rgb(lights.GLOW_COLOR) and p[3] and lights.level(p[3]) < lights.MIN_LEVEL)
                    self.assertGreater(faint, 50, f"{key} 向き {i} 行 {row} に足元の光が無い")
        self.assertEqual(lit, ["seawall_fence"])


class PlazaTest(unittest.TestCase):
    """駅前広場の部品（#1302）の表とシート。物の一覧とシートの行は station_plaza/plaza_layout.py。"""

    NAMES = ["station_plaza" + k for k in ("", "_pattern", "_flowerbed", "_planter", "_benches", "_lamp")]

    def load(self):
        base = os.path.join(ROOT, "objects", "station", "station_plaza")
        spec = importlib.util.spec_from_file_location("plaza_layout", os.path.join(base, "plaza_layout.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for key in mod.PLAZAS:
            with open(os.path.join(base, key + ".yaml"), encoding="utf-8") as f:
                yield mod, base, key, yaml.safe_load(f)

    def test_ground_and_colors(self):
        """升の地面の画素は全部不透明（並べた境に芝が出ない）で、舗装の灰色は赤紫に寄らない。"""
        import numpy as np
        from PIL import Image
        import tile_art
        from test_greys import LIMIT, pink_ratio
        inside = tile_art.shape()
        for D, base, key, _ in self.load():
            back = D.rows(key)[0]
            with Image.open(os.path.join(base, key + ".png")) as im:
                im = im.convert("RGBA")
            self.assertLess(pink_ratio(im), LIMIT, key)
            for row in (back, back + 1):
                for i in range(4):
                    alpha = np.asarray(im.crop((i * 256, row * 256, (i + 1) * 256, (row + 1) * 256)))[..., 3]
                    self.assertTrue((alpha[inside] == 255).all(), f"{key} {i} 列 {row} 行の升の地面に透けた画素がある")

    def test_street_lamp_glow(self):
        """街灯と足元灯のある部品は、4 つの向き × 夏・雪の front に、足元の淡い光がある（#1126 と同じ作り）。"""
        from PIL import Image
        import lights
        lit = []
        for D, base, key, _ in self.load():
            front = D.rows(key)[1]
            if front is None:
                continue
            lit.append(key)
            with Image.open(os.path.join(base, key + ".png")) as im:
                im = im.convert("RGBA")
            for row in (front, front + 1):
                for i in range(4):
                    part = im.crop((i * 256, row * 256, (i + 1) * 256, (row + 1) * 256))
                    faint = sum(1 for p in part.get_flattened_data()
                                if p[:3] == lights._rgb(lights.GLOW_COLOR) and p[3] and lights.level(p[3]) < lights.MIN_LEVEL)
                    self.assertGreater(faint, 50, f"{key} 向き {i} 行 {row} に足元の光が無い")
        self.assertEqual(sorted(lit), ["station_plaza_" + k for k in ("benches", "flowerbed", "lamp", "planter")])

    def test_tables_and_sheets(self):
        from PIL import Image
        seen = []
        for D, base, key, d in self.load():
            seen.append(key)
            back, front, icon = D.rows(key)
            self.assertEqual((d["name"], d["obj"], d["type"], d["waytype"], str(d["dims"])), ("pak256_" + key, "building", "extension", "track", "1,1,4"))
            self.assertTrue(d["enables_pax"] and d["enables_post"] and d["needs_ground"])
            layers = [("backimage", back)] + ([("frontimage", front)] if front is not None else [])
            for layer, top in layers:
                for i in range(4):
                    self.assertEqual(d[layer][i][0][0][0][0], {s: f"{key}.{top + s}.{i}" for s in (0, 1)}, f"{key}: {layer}[{i}]")
            self.assertEqual("frontimage" in d, front is not None, key)
            with Image.open(os.path.join(base, key + ".png")) as im:
                im = im.convert("RGB")
                self.assertEqual(im.size, (256 * 4, 256 * (icon + 1)), key)
                for col in range(4):
                    cells = [im.crop((col * 256, r * 256, col * 256 + 256, r * 256 + 256)).tobytes() for r in (back, back + 1)]
                    self.assertNotEqual(cells[0], cells[1], f"{key} {col} 列の雪の絵が夏と同じ")
        self.assertEqual(sorted(seen), sorted(self.NAMES))

    def test_listed_in_docs(self):
        with open(os.path.join(ROOT, "docs", "stations.md"), encoding="utf-8") as f:
            doc = f.read()
        for _D, _base, key, d in self.load():
            row = [ln for ln in doc.splitlines() if re.match(r"\|\s*`%s`\s*\|" % d["name"], ln)]
            self.assertEqual(len(row), 1, f"{key}: stations.md の表に無い")


class CarSpaceTest(unittest.TestCase):
    """両側にホームのある駅（#1086）の寸法の決まり。モデルは描くときに、この値で車両の空間を見る（parts_variants.py の check_car_space）。"""

    def test_in_car_space(self):
        D = rail_layout()
        top, half = D.CAR_TOP, D.CAR_HALF
        self.assertTrue(D.in_car_space(-1, 1, -0.5, 0.5, 1.0, 2.0))
        self.assertFalse(D.in_car_space(-1, 1, half, 3.0, 1.0, 2.0))      # 横に外れる
        self.assertFalse(D.in_car_space(-1, 1, -half, half, top, 9.0))    # 架線の柱より上（跨線橋）
        self.assertFalse(D.in_car_space(5.0, 13.0, -1, 1, 0.0, 9.0, 1))   # 行き止まりの線路の終わりの側
        self.assertFalse(D.in_car_space(-13.0, -5.0, -1, 1, 0.0, 9.0, -1))
        self.assertTrue(D.in_car_space(-13.0, -5.0, -1, 1, 0.0, 9.0, 1))
        self.assertFalse(D.in_car_space(-1, 1, -3.0, -half, 1.0, 2.0))    # 奥の側に外れる

    def test_values(self):
        """車両の空間と橋の下端の値（site/spec/station.md の「車両の通る所」）。狭めるときは、車両の寸法を確かめてから。"""
        D = rail_layout()
        self.assertEqual((D.CAR_HALF, D.CAR_TOP, D.BRIDGE_UNDER), (1.96, 7.1, 7.4))

    def test_models_are_checked(self):
        """CI は Blender で描かないので、番が呼ばれることはソースで見る。"""
        import ast
        path = os.path.join(ROOT, "objects", "station", "rail_stops", "blender", "parts_variants.py")
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        stop = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Stop")
        finish = next(n for n in stop.body if isinstance(n, ast.FunctionDef) and n.name == "finish")
        called = {n.func.attr for n in ast.walk(finish) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        self.assertIn("check_car_space", called)
        check = next(n for n in stop.body if isinstance(n, ast.FunctionDef) and n.name == "check_car_space")
        self.assertTrue(any(isinstance(n, ast.Raise) for n in ast.walk(check)), "check_car_space が止めない")

    def test_dimensions(self):
        """橋の下端は架線の柱より上。手前の屋根・階段・橋の柱は車両の空間の外。行き止まりの建物は線路の終わりの先。"""
        D = rail_layout()
        self.assertGreater(D.BRIDGE_UNDER, D.CAR_TOP)
        for c in (D.ROOF_C[0], D.BRIDGE_COLUMN_C[0], D.STAIR_C[0]):
            self.assertGreater(c, D.CAR_HALF)
        # 階段はホームの屋根の幅の中へ下り、升の中で終わる（隣の升の屋根に突き抜けない。#1160）
        self.assertGreater(D.STAIR_C[0], D.ROOF_C[0])
        self.assertLess(D.STAIR_C[1], D.ROOF_C[1])
        self.assertLess(D.STAIR_FOOT_A, D.TRAIN_ROOF_END)
        self.assertGreater(D.TERM_HALL_E[0], D.TERM_END)
        self.assertGreater(D.TERM_HALL_C, D.CAR_HALF)


class PortTest(unittest.TestCase):
    """港（objects/station/ports/。#154）の表・シート・draw_ports.py が書く物・stations.md の表。"""

    # キー: (type, 向きの数, 長さ)
    PORTS = {"pier": ("habour", 4, 1), "quay": ("dock", 4, 1), "canal_wharf": ("stop", 8, 1),
             "large_berth": ("habour", 16, 1), "large_jetty": ("habour", 4, 5),
             "quay_busy": ("dock", 4, 1), "quay_plain": ("dock", 4, 1), "quay_moor": ("dock", 4, 1), "quay_crane": ("dock", 4, 1), "large_berth_busy": ("habour", 16, 1),
             "quay_brick": ("dock", 4, 1), "canal_wharf_brick": ("stop", 8, 1)}
    DIR = os.path.join(ROOT, "objects", "station", "ports")

    def script(self):
        spec = importlib.util.spec_from_file_location("draw_ports", os.path.join(self.DIR, "draw_ports.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def layout(self):
        spec = importlib.util.spec_from_file_location("ports_layout", os.path.join(self.DIR, "layout.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_busy_ports_have_the_same_values(self):
        """部品入りは、名前・登場年 1950・コメント・絵の参照のほか、元の港と同じ（#1258）。"""
        skip = {"name", "intro_year", "icon", "cursor", "backimage"}
        for base, intro in (("quay", 1950), ("large_berth", None)):
            a, b = (yaml.safe_load(open(os.path.join(self.DIR, k + ".yaml"), encoding="utf-8")) for k in (base, base + "_busy"))
            self.assertEqual((a["intro_year"], b["intro_year"], b["name"]), (intro or 1900, 1950, a["name"] + "_busy"), base)
            self.assertEqual({k: v for k, v in b.items() if k not in skip}, {k: v for k, v in a.items() if k not in skip}, base)

    def test_plain_quays_have_the_same_values(self):
        """上屋の無い岸壁は、名前・コメント・絵の参照のほか、岸壁と同じ（#1289）。高さの指定は灯の光のある種類だけ（#1288）。"""
        skip = {"name", "icon", "cursor", "backimage", "height_clearance", "intro_year"}
        base = yaml.safe_load(open(os.path.join(self.DIR, "quay.yaml"), encoding="utf-8"))
        for key in ("quay_plain", "quay_moor"):
            d = yaml.safe_load(open(os.path.join(self.DIR, key + ".yaml"), encoding="utf-8"))
            self.assertEqual((d["name"], d["intro_year"]), ("pak256_" + key, 1900))
            self.assertEqual({k: v for k, v in d.items() if k not in skip}, {k: v for k, v in base.items() if k not in skip}, key)
        crane = yaml.safe_load(open(os.path.join(self.DIR, "quay_crane.yaml"), encoding="utf-8"))   # 値は岸壁と同じで、登場年は 1900（#1393・#1476）
        self.assertEqual({k: v for k, v in crane.items() if k not in skip}, {k: v for k, v in base.items() if k not in skip})
        self.assertEqual(crane["intro_year"], 1900)

    def test_old_stops_have_the_same_values(self):
        """1900〜1949 年の古い姿は、名前・建てられる年・絵の参照のほか今の物と同じで、今の物は 1950 年から（#1476）。"""
        skip = {"name", "intro_year", "retire_year", "icon", "cursor", "backimage", "frontimage"}
        for folder, base, key in (("ports", "quay", "quay_brick"), ("ports", "canal_wharf", "canal_wharf_brick"), ("road_stops", "bus_stop", "bus_stop_wood"),
                                  ("road_stops", "bus_stop_both", "bus_stop_both_wood"),
                                  ("road_stops", "truck_stop", "truck_stop_brick"), ("tram_stops", "tram_stop", "tram_stop_wood"),
                                  ("tram_stops", "tram_stop_both", "tram_stop_both_wood")):
            d = os.path.join(ROOT, "objects", "station", folder)
            a, b = (yaml.safe_load(open(os.path.join(d, k + ".yaml"), encoding="utf-8")) for k in (base, key))
            self.assertEqual((a["intro_year"], a.get("retire_year")), (1950, None), base)
            self.assertEqual((b["name"], b["intro_year"], b["retire_year"]), ("pak256_" + key, 1900, 1950), key)
            self.assertEqual({k: v for k, v in b.items() if k not in skip}, {k: v for k, v in a.items() if k not in skip}, key)

    def test_old_stations_and_depot_have_the_same_values(self):
        """地上の駅と道路の車庫の古い姿も、建てられる年のほかは今の物と同じ（#1520）。"""
        skip = {"name", "intro_year", "retire_year", "icon", "cursor", "backimage", "frontimage"}
        for folder, prefix in (("rail_stops", ""), ("narrow_stops", "narrow_"), ("wide_stops", "wide_")):
            d = os.path.join(ROOT, "objects", "station", folder)
            for base, old in (("train_station", "train_station_wood"), ("train_station_both", "train_station_both_wood"),
                              ("train_station_terminus", "train_station_terminus_wood"), ("freight_station", "freight_station_brick"),
                              *((f"train_station_{k}", f"train_station_{k}_wood") for k in ("open", "open_both", "wait", "wait_both"))):   # ホームは #1524
                a, b = (yaml.safe_load(open(os.path.join(d, prefix + k + ".yaml"), encoding="utf-8")) for k in (base, old))
                self.assertEqual((a["intro_year"], a.get("retire_year")), (1950, None), prefix + base)
                self.assertEqual((b["name"], b["intro_year"], b["retire_year"]), ("pak256_" + prefix + old, 1900, 1950), prefix + old)
                self.assertEqual({k: v for k, v in b.items() if k not in skip}, {k: v for k, v in a.items() if k not in skip}, prefix + old)
        a, b = (json.load(open(os.path.join(ROOT, "infra", "road", k, "way.json"), encoding="utf-8"))["dat"]
                for k in ("pak256_road_depot", "pak256_road_depot_brick"))
        self.assertEqual((a["intro_year"], a.get("retire_year")), (1950, None))
        self.assertEqual((b["intro_year"], b["retire_year"]), (1900, 1950))
        self.assertEqual({k: v for k, v in b.items() if not k.endswith("_year")}, {k: v for k, v in a.items() if not k.endswith("_year")})

    def test_moor_quay_has_floor_glow(self):
        """灯のある係船具の岸壁は 4 向き・夏と雪に床の光があり、灯の無い舗装の岸壁には無い（#1289・#1288）。"""
        from PIL import Image
        self.assertFalse(os.path.exists(os.path.join(self.DIR, "quay_plain_glow.png")))
        with Image.open(os.path.join(self.DIR, "quay_moor_glow.png")) as src:
            glow = src.convert("RGBA")
        for row in range(2):
            for c in range(4):
                self.assertIsNotNone(glow.crop((c * 256, row * 256, c * 256 + 256, row * 256 + 256)).getchannel("A").getbbox(), (row, c))

    def test_quay_has_side_faces_below_the_near_edges(self):
        """床を地面の高さにしても、水に突き出した升の手前の 2 辺に縁が残る（#1471）。升の外の下 3px が、夏と雪のそれぞれの色。"""
        import numpy as np
        from PIL import Image
        sys.path.insert(0, os.path.join(ROOT, "objects", "gui"))
        import tile_art
        foot = tile_art.shape()
        bottom = 255 - np.argmax(foot[::-1], 0)
        cols = [x for x in np.flatnonzero(foot.any(0)) if bottom[x] + 3 < 256]   # 手前の角は升の下端で切れる
        for key in ("quay", "quay_brick", "quay_busy", "quay_crane", "quay_plain", "quay_moor"):
            with Image.open(os.path.join(ROOT, "objects", "station", "ports", key + ".png")) as im:
                px = np.array(im.convert("RGB"))
            for row, color in ((0, (92, 92, 88)), (3, (112, 114, 118))):
                for col in range(4):
                    below = np.array([px[row * 256 + bottom[x] + d, col * 256 + x] for x in cols for d in (1, 2, 3)])
                    self.assertTrue((below == color).all(), f"{key} {row} 行 {col} 列の側面が違う")

    def test_quay_floor_matches_the_cargo_yard(self):
        """岸壁の床は、昼も雪も荷さばき場の舗装と同じ明るさと色味（#1471。前は雪の床だけ茶色く、厚い雪だまりが升の境で切れた）。"""
        from PIL import Image, ImageStat
        box = (88, 172, 168, 212)            # 升の真ん中の床（物の無い所）

        def mean(path, col, row):
            with Image.open(path) as src:
                return ImageStat.Stat(src.convert("RGB").crop((col * 256 + box[0], row * 256 + box[1], col * 256 + box[2], row * 256 + box[3]))).mean

        yard = os.path.join(self.DIR, "..", "cargo_yard", "cargo_yard.png")
        for col in range(4):
            for row, yard_row in ((0, 0), (SNOW_ROW, 1)):
                got, want = mean(os.path.join(self.DIR, "quay_plain.png"), col, row), mean(yard, col, yard_row)
                self.assertLess(max(abs(g - w) for g, w in zip(got, want)), 4, (col, row, got, want))
                self.assertLess(abs((got[0] - got[2]) - (want[0] - want[2])), 1, (col, row, got, want))

    def test_tables_and_sheets(self):
        from PIL import Image
        mod = self.script()
        self.assertEqual(set(mod.PORTS), set(self.PORTS))
        for key, (kind, layouts, tiles) in self.PORTS.items():
            with open(os.path.join(self.DIR, key + ".yaml"), encoding="utf-8", newline="") as f:
                raw = f.read().replace("\r\n", "\n")
            self.assertEqual(raw, mod.table(key, mod.PORTS[key]), key)
            d = yaml.safe_load(raw)
            self.assertEqual((d["obj"], d["type"], str(d["dims"])), ("building", kind, f"1,{tiles},{layouts}"), key)
            self.assertEqual(d.get("waytype"), "water" if kind == "stop" else None, key)
            self.assertEqual(sorted(d["backimage"]), list(range(layouts)), key)
            for i, ys in d["backimage"].items():   # 本体は空の高さより上を読まない（#1393 の夜の床の灯り）
                for heights in (h for xs in ys.values() for h in xs.values()):
                    self.assertEqual(sorted(heights), list(range(len(heights))), (key, i))
                    self.assertNotIn("'-'", repr([heights[h] for h in range(len(heights) - 1)]), (key, i))
            with Image.open(os.path.join(self.DIR, key + ".png")) as im:
                rows = tiles if tiles > 1 else 2  # 絵の行（1 升の港は後ろと前）。その下が道具の絵
                extra = 2 if mod.PORTS[key].get("tall") else 0   # 背の高い物は、上の段の夏と雪の 2 行が付く
                self.assertEqual(im.size, (256 * layouts, 256 * (rows * 2 + 1 + extra)), key)  # 下の rows 行は雪の絵
                im = im.convert("RGB")
                for i in range(layouts):
                    for k in range(tiles):
                        for r in (k, rows + 1 + k):
                            cell = im.crop((i * 256, r * 256, i * 256 + 256, r * 256 + 256))
                            self.assertGreater(len(set(cell.get_flattened_data())), 1, f"{key}: 向き {i} の {r} 行が空")
                if key == "large_jetty":   # 上に空ける段数は、地面の行の絵の上端から本体の式で出る値（#1463）
                    from PIL import ImageChops
                    blank = Image.new("RGB", (256, 256), (231, 255, 255))
                    boxes = (ImageChops.difference(im.crop((i * 256, r * 256, i * 256 + 256, r * 256 + 256)), blank).getbbox()
                             for i in range(layouts) for k in range(tiles) for r in (k, rows + 1 + k))
                    self.assertEqual(d["height_clearance"], max(0, 128 - min(b[1] for b in boxes if b)) // 32, key)
            if mod.PORTS[key].get("tall"):
                tops = upper_tops(self, os.path.join(self.DIR, key + ".png"), mod.upper_row(mod.PORTS[key]), mod.PORTS[key]["tall"], layouts)
                self.assertEqual(d["height_clearance"], max(0, 128 - min(tops)) // 32, key)

    def test_jetty_tile_order(self):
        """1×5 の並び（#537）。本体は奇数の向きで縦横を入れ替え、北・西の向きは坂の升が並びの終わりになる。"""
        with open(os.path.join(self.DIR, "large_jetty.yaml"), encoding="utf-8") as f:
            images = yaml.safe_load(f)["backimage"]
        # 向きごとの、並びの順の升の番号（0 = 坂の升）。向き 0・2 は y、1・3 は x に並ぶ
        order = {0: (0, 1, 2, 3, 4), 1: (0, 1, 2, 3, 4), 2: (4, 3, 2, 1, 0), 3: (4, 3, 2, 1, 0)}
        for layout, tiles in order.items():
            for pos, k in enumerate(tiles):
                y, x = (pos, 0) if layout in (0, 2) else (0, pos)
                self.assertEqual(images[layout][y][x][0][0], {0: f"large_jetty.{k}.{layout}", 1: f"large_jetty.{k + 6}.{layout}"}, (layout, pos))

    def test_large_port_edges(self):
        """大型の港の升ごとの辺（#537）。n・e・s・w の順で、B = 船が着く、O = 隣の無い脇、L = 陸、J = 隣へ続く。

        向きの番号ごとの水の側と脇の開き方は、本体の隣の港を見て番号を替える決まりに合わせる。
        """
        mod = self.layout()

        def letters(edges):
            return "".join(edges[side][0].upper() for side in "nesw")

        berth = {15: "LOBO", 13: "LJBO", 11: "LOBJ", 9: "LJBJ", 14: "OBOL", 12: "OBJL", 10: "JBOL", 8: "JBJL",
                 7: "BOLO", 5: "BJLO", 3: "BOLJ", 1: "BJLJ", 6: "OLOB", 4: "OLJB", 2: "JLOB", 0: "JLJB"}
        for layout, want in berth.items():
            self.assertEqual(letters(mod.berth_edges(layout)[0]), want, layout)
        # 突堤は坂の升（0）、中の升（1〜3）、先端（4）
        jetty = {0: ("LOJO", "JBJB", "JBBB"), 1: ("OJOL", "BJBJ", "BBBJ"),
                 2: ("JOLO", "JBJB", "BBJB"), 3: ("OLOJ", "BJBJ", "BJBB")}
        for layout, (first, middle, last) in jetty.items():
            got = [letters(mod.jetty_edges(layout, k)[0]) for k in range(5)]
            self.assertEqual(got, [first, middle, middle, middle, last], layout)

    def test_sheets_and_icons_have_player_colors(self):
        """絵は会社の色1 と色2、道具の絵は色1（小さすぎない物は色2 も）の画素を持つ（#849・#1162）。"""
        from PIL import Image
        import specialcolors
        for key, (kind, layouts, tiles) in self.PORTS.items():
            if key in ("quay_plain", "quay_moor", "quay_crane"):   # 建物が無く、縁と係船柱は岸壁とそろえて会社の色にしない（#1289。player-color.md）
                continue
            with Image.open(os.path.join(self.DIR, key + ".png")) as im:
                im = im.convert("RGB")
                rows = tiles if tiles > 1 else 2
                for i in range(layouts):   # 突堤の坂の升（0 番目）は船が着く辺が無いので、向きごとに全部の升を合わせて見る
                    got = set()
                    for k in range(tiles):
                        cell = im.crop((i * 256, k * 256, i * 256 + 256, k * 256 + 256))
                        got |= {c[0] << 16 | c[1] << 8 | c[2] for c in cell.get_flattened_data()}
                    self.assertTrue(got & specialcolors.PLAYER1, f"{key}: 向き {i} に色1 が無い")
                    if key != "canal_wharf_brick":   # 固定の設備は控えめに、破風と軒の縁の帯だけが色1（#1725）
                        self.assertTrue(got & specialcolors.PLAYER2, f"{key}: 向き {i} に色2 が無い")
                icon = im.crop((0, rows * 256, 256, rows * 256 + 256))
                got = {c[0] << 16 | c[1] << 8 | c[2] for c in icon.get_flattened_data()}
                self.assertTrue(got & specialcolors.PLAYER1, f"{key}: 道具の絵に会社の色1 が無い")
                if key not in ("large_jetty", "canal_wharf_brick"):   # 突堤の係船柱は、アイコンでは画面の 1px に届かない。れんがの船着き場は色2 を持たない
                    self.assertTrue(got & specialcolors.PLAYER2, f"{key}: 道具の絵に会社の色2 が無い")

    def test_sheet_wiring(self):
        """render_ports.sheet が、向き・升・前後の変種を表の位置に置き、道具の絵を icon の変種から作る（#849）。"""
        from PIL import Image
        import tool_art
        spec = importlib.util.spec_from_file_location("render_ports", os.path.join(self.DIR, "blender", "render_ports.py"))
        rp = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rp)
        for key, (kind, layouts, tiles) in self.PORTS.items():
            variants = []
            for i in range(layouts):
                for k in range(tiles):
                    variants += [n for n in rp.names(key, i, k) if n]
            icons = [f"icon_{k}" for k in range(tiles)] if tiles > 1 else ["icon"]
            variants += [n + "_snow" for n in variants]
            variants += list(rp.upper_places(key))   # 背の高い港の上の段
            colors = {n: (10 + j, 200, 30) for j, n in enumerate(variants)}
            colors.update({n: (240, 10, 10) for n in icons})
            cells = {n: Image.new("RGB", (1024 if n.startswith("icon") else 256,) * 2, c) for n, c in colors.items()}  # 道具の絵の元は 4 倍
            sheet = rp.sheet(key, cells)
            for i in range(layouts):
                for k in range(tiles):
                    back, front = rp.names(key, i, k)
                    self.assertEqual(sheet.getpixel((i * 256 + 128, k * 256 + 128)), colors[back], (key, i, k))
                    if front:
                        self.assertEqual(sheet.getpixel((i * 256 + 128, 256 + 128)), colors[front], (key, i))
            for n, (col, row) in rp.upper_places(key).items():
                self.assertEqual(sheet.getpixel((col * 256 + 128, row * 256 + 128)), colors[n], (key, n))
                self.assertEqual(row - rp.upper_row(rp.PORTS[key]), int(n.endswith("_snow")), (key, n))
            rows = tiles if tiles > 1 else 2
            for n, (col, row) in rp.places(key).items():   # 雪の絵は道具の絵の行の下
                self.assertEqual(sheet.getpixel((col * 256 + 128, row * 256 + 128)), colors[n], (key, n))
                self.assertEqual(row > rows, n.endswith("_snow"), (key, n))
            got = set(sheet.crop((0, rows * 256, 256, rows * 256 + 256)).get_flattened_data())
            want = set(tool_art.tool_icon(rp.icon_art(key, cells), rp.ICON_BG, key).get_flattened_data())
            self.assertEqual(got, want, key)
            self.assertTrue(any(r > 150 and g < 100 and b < 100 for r, g, b in got), f"{key}: 道具の絵が icon から作られていない")

    def test_berth_joined_side_has_wall(self):
        """隣へ続く脇にも手前の壁を描く（隣を壊しても本体は向きを替えないので、壁が抜けない。#537）。"""
        from PIL import Image
        with Image.open(os.path.join(self.DIR, "large_berth.png")) as im:
            im = im.convert("RGB")
            clear = (231, 255, 255)
            for layout, x, y in ((9, 179, 214), (8, 77, 214)):   # 向き 9 は水が南で東の脇、向き 8 は水が東で南の脇がつながる
                self.assertNotEqual(im.getpixel((layout * 256 + x, y)), clear, layout)

    def test_documented(self):
        with open(os.path.join(ROOT, "docs", "stations.md"), encoding="utf-8") as f:
            text = f.read()
        for key in self.PORTS:
            self.assertIn(f"`pak256_{key}`", text)


if __name__ == "__main__":
    unittest.main()
