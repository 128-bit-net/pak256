"""停留所・駅の夜の灯りと雪の絵、駅の建物・広場・階段・荷役場・護岸・港、`level` の表、車両の空間、道具の並びの検査（docs/stations.md）。

停留所・駅の表と形は test_stations.py（共通の部品も持つ）。CI の組の長さをそろえるために分けた（#1810）。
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_stations import (HALTS, PLATFORM_BOTH, PLATFORMS, ROOT, SNOW_ROW, SUMMER_BACK,  # noqa: E402
                           VARIANT_LAYOUTS, colors, names, rail_layout)

CARGO_YARDS = ("", "_containers", "_goods", "_lamp", "_containers_low", "_tanks", "_bulk", "_crane")
SEAWALLS = ("_curb", "_curb_corner", "_fence", "_fence_corner", "_paving")


def matching(im, wanted):
    """im（RGB）の画素のうち、wanted の色のどれかである画素の真偽の面。"""
    import numpy as np
    a = np.asarray(im, dtype=np.int32)
    code = a[..., 0] << 16 | a[..., 1] << 8 | a[..., 2]
    return np.isin(code, [r << 16 | g << 8 | b for r, g, b in wanted])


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
