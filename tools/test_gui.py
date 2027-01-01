"""GUI の絵（objects/gui/）の検査。MIT License。

- 本体（simskin.cc）が必ず求める cursor・symbol・misc の物と、駅・車庫の窓が NULL を確かめずに使う記号が、dat にあること。
- menuconf.tab が使うアイコンの番号が、各一覧の Image の数に収まること（本体は範囲外の番号に警告を出して 0 番にする）。
- 使うアイコンがすべて専用の絵を持ち、同じ種類の中で絵が重ならず、半透明・特別な色が無いこと（#66）。
- 道具のカーソルの印が、菱形の輪郭に重ならないこと（#921）。土地を上げる・下げるは、動く角に印があること（#1162）。
- 升に敷く絵（歩道・岩肌・工事中・隠した建物の区画）が、隣の升と切れ目なくつながり、5 ビットに落としても色味が動かないこと（#941）。

使い方: python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import colorsys
import glob
import json
import os
import re
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUI = os.path.join(ROOT, "objects", "gui")
sys.path.insert(0, GUI)
import draw_gui  # noqa: E402
import gui_icons  # noqa: E402
import gui_symbols  # noqa: E402
import lint_config  # noqa: E402
import tile_art  # noqa: E402

CURSOR_NUMBERS = set(draw_gui.gui_art.CURSORS) | set(draw_gui.gui_art.CORNER_CURSORS)  # 絵のあるカーソルの番号
REQUIRED = {
    "cursor": ["Builder", "GeneralTools", "Marked"],
    "symbol": ["Seasons", "MessageOptions", "ColorOptions", "Logo", "BigLogo", "NewYear", "NewWorld", "Flags", "Message",
               "Electricity", "InTown", "Passagiere", "Post", "Waren",
               # 本体は無くても起動するが、窓を開くと落ちる（halt_info.cc・depotlist_frame.cc）
               "TrainStop", "CarStop", "ShipStop", "BusStop", "AirStop", "MonorailStop", "MaglevStop",
               "NarrowgaugeStop", "TramStop"],
    "misc": ["Construction", "Sidewalk", "TunnelTexture", "RibiArrow"],   # PowerSource・PowerDest は objects/power/（test_power.py）
    "menu": ["GeneralTools", "SimpleTools", "DialogeTools", "BarTools"],
}


def read_dats():
    found = {}
    for path in glob.glob(os.path.join(GUI, "*.dat")):
        obj = name = None
        images = 0
        with open(path, encoding="utf-8") as f:
            for ln in f:
                m = re.match(r"(Obj|Name)=(.*)", ln.strip(), re.I)
                if m and m.group(1).lower() == "obj":
                    obj = m.group(2).strip()
                elif m:
                    name = m.group(2).strip()
                elif re.match(r"Image\[\d+\]", ln):
                    images += 1
        found[(obj, name)] = images
    return found


def _dat_empty(stem):
    """dat の Image 行のうち、空（-）の番号。"""
    with open(os.path.join(GUI, stem + ".dat"), encoding="utf-8") as f:
        return [int(m.group(1)) for m in re.finditer(r"^Image\[(\d+)\]=-\s*$", f.read(), re.M)]


class GuiTest(unittest.TestCase):
    def test_required_objects(self):
        found = read_dats()
        missing = [f"{o}.{n}" for o, names in REQUIRED.items() for n in names if (o, n) not in found]
        self.assertEqual(missing, [])

    def test_slope_tool_icons(self):
        """坂の道具のアイコンの形と文字が、menuconf.tab の坂の番号と合う（#479）。"""
        with open(os.path.join(ROOT, "config", "menuconf.tab"), encoding="utf-8") as f:
            rows = re.findall(r"^toolbar\[2\]\[\d+\]=general_tool\[4\],(\d+),,(\d+)", f.read(), re.M)
        slopes = {int(icon): int(code) for icon, code in rows if int(icon) not in (14, 15)}
        self.assertEqual(sorted(slopes), [10, 11, 12, 13, 40, 41, 42, 43])
        for icon, code in slopes.items():
            sw, se, ne, nw = (code % 3, code // 3 % 3, code // 9 % 3, code // 27)
            # 下る向き = 2 つの角がどちらも低い辺
            low = [d for d, pair in {"N": (nw, ne), "S": (sw, se), "E": (se, ne), "W": (sw, nw)}.items() if pair == (0, 0)]
            self.assertEqual(draw_gui.gui_icons.ICONS[("bar", icon)].slope, (code, low[0]), f"bar {icon}")
            self.assertEqual(len(low), 1, f"坂 {code}")

    def test_sidewalk_numbers(self):
        """Sidewalk は本体（boden.cc）の引き方の並び: 道の乗る坂の番号に夏、+1 に同じ形の雪、+2（雪線のすぐ下）は空き（#136）。"""
        # 坂の符号（sw + 3*se + 9*ne + 27*nw）→ 本体の imageid（slopetable。複段は + 12）
        way_slopes = {0: 0, 4: 3, 12: 6, 28: 9, 36: 12, 8: 15, 24: 18, 56: 21, 72: 24}
        refs = {}
        with open(os.path.join(GUI, "sidewalk.dat"), encoding="utf-8") as f:
            for ln in f:
                m = re.match(r"Image\[(\d+)\]=(.*)", ln.strip())
                if m:
                    refs[int(m.group(1))] = m.group(2).strip()
        self.assertEqual(sorted(refs), list(range(27)))
        with Image.open(os.path.join(GUI, "sidewalk.png")) as f:
            sheet = f.convert("RGBA")

        def cell(ref):
            _, row, col = ref.split(".")
            x, y = int(col) * 256, int(row) * 256
            return sheet.crop((x, y, x + 256, y + 256))

        for code, i in way_slopes.items():
            summer, snow = cell(refs[i]), cell(refs[i + 1])
            corners = (code % 3, code // 3 % 3, code // 9 % 3, code // 27)
            spans = draw_gui.dg.column_span(*corners)
            shape = bytes(255 if y >= 40 and draw_gui.dg.covered(spans, x, y) else 0 for y in range(256) for x in range(256))
            self.assertEqual(summer.getchannel("A").tobytes(), shape, f"番号 {i} は坂 {code} の形でない")
            self.assertEqual(snow.getchannel("A").tobytes(), shape, f"番号 {i + 1}（雪）が番号 {i} と違う形")
            self.assertGreater(sum(snow.convert("L").tobytes()), sum(summer.convert("L").tobytes()), f"番号 {i + 1} が雪の色でない")
            self.assertEqual(refs[i + 2], "-", f"番号 {i + 2}（雪線のすぐ下）")

    def test_ribi_arrows(self):
        """RibiArrow（#237）: 番号は向きの矢印の重ね。向きどうしは離れ、隣のタイルに届かないよう菱形の内側に収まる。"""
        with Image.open(os.path.join(GUI, "ribi_arrow.png")) as f:
            sheet = f.convert("RGBA")
        cells = [sheet.crop((r % 4 * 256, r // 4 * 256, r % 4 * 256 + 256, r // 4 * 256 + 256)) for r in range(16)]
        pixels = [{(x, y) for y in range(256) for x in range(256) if c.getpixel((x, y))[3]} for c in cells]
        self.assertEqual(pixels[0], set())
        for r in range(1, 16):
            bits = [b for b in (1, 2, 4, 8) if r & b]
            self.assertEqual(pixels[r], set().union(*(pixels[b] for b in bits)), f"番号 {r}")
        self.assertEqual({c for _, c in sheet.getcolors() if c[3]},
                         {(*c, 255) for c in (gui_symbols.ARROW_LIT, gui_symbols.ARROW_DARK, gui_symbols.ARROW_LINE)})
        # 向きごとの矢印は、互いに 2px より離れる
        for a in (1, 2, 4, 8):
            self.assertGreater(len(pixels[a]), 300, f"番号 {a} が小さい")
            near = {(x + dx, y + dy) for x, y in pixels[a] for dx in range(-2, 3) for dy in range(-2, 3)}
            for b in (1, 2, 4, 8):
                if b > a:
                    self.assertFalse(near & pixels[b], f"向き {a} と {b} が接する")
        # タイルの菱形（中心 (128, 192)、横 ±128・縦 ±64）の 0.9 倍の内側
        for x, y in pixels[15]:
            self.assertLessEqual(abs(x - 128) / 128 + abs(y - 192) / 64, 0.9, f"({x}, {y}) が辺に近い")
        # 矢じりは先の側にある: 地面の上の座標（前 u、横 v）で、軸（u 0.24〜0.34）は細く、矢じりの付け根（u 0.48〜0.54）は広い（縁取りを含む）
        for bit, ((fx, fy), (sx, sy)) in draw_gui.RIBI_AXES.items():
            det = fx * sy - sx * fy
            uv = [(((x - 128) * sy - (y - 192) * sx) / det, ((y - 192) * fx - (x - 128) * fy) / det) for x, y in pixels[bit]]
            width = lambda lo, hi: max(abs(v) for u, v in uv if lo <= u <= hi)
            self.assertLess(width(0.24, 0.34), 0.17, f"向き {bit} の軸")
            self.assertGreater(width(0.48, 0.54), 0.24, f"向き {bit} の矢じり")
        # 矢印は通れる向きの側にある（北 右上・東 右下・南 左下・西 左上）
        for bit, (sx, sy) in {1: (1, -1), 2: (1, 1), 4: (-1, 1), 8: (-1, -1)}.items():
            self.assertTrue(all((x - 128) * sx > -8 and (y - 192) * sy > -8 for x, y in pixels[bit]), f"向き {bit}")

    def test_menuconf_icons_fit(self):
        found = read_dats()
        for kind, nums in draw_gui.used_icons().items():
            if nums:
                self.assertGreater(found[("menu", draw_gui.MENU_NAME[kind])], max(nums), kind)

    def test_cursors_of_tools_without_own_cursor(self):
        """本体が道具の cursor を menuconf.tab の 2 つめの番号でしか決めない道具に、番号がある（#77・#84）。

        12・13 はダイヤの編集の「駅を追加」「駅を挿入」、39 は気候の塗り替え、22・25・27・44 は窓から選ぶ道具（街の建物・産業・本部・地面の物）。無いとカーソルが出ない。
        """
        found = read_dats()
        count = found[("cursor", "GeneralTools")]
        with open(os.path.join(draw_gui.ROOT, "config", "menuconf.tab"), encoding="utf-8") as f:
            text = f.read()
        for n in (12, 13, 39, 22, 25, 27, 44):
            m = re.search(r"^general_tool\[%d\]\s*=[^,\n]*,\s*(\d+)" % n, text, re.M)
            self.assertIsNotNone(m, f"general_tool[{n}] にカーソルの番号が無い")
            self.assertLess(int(m.group(1)), count, f"general_tool[{n}] のカーソルが GeneralTools の枚数に収まらない")

    def test_every_cursor_number_has_a_symbol(self):
        """menuconf.tab が道具に指定するカーソルの番号に、中身の絵がある（#552）。"""
        with open(os.path.join(draw_gui.ROOT, "config", "menuconf.tab"), encoding="utf-8") as f:
            used = {int(n) for n in re.findall(r"^general_tool\[\d+\]\s*=[^,#\n]*,\s*(\d+)", f.read(), re.M)}
        self.assertEqual(sorted(used - CURSOR_NUMBERS), [], "中身の無い番号")
        self.assertEqual(sorted(CURSOR_NUMBERS - used), [], "使われない中身")

    def test_cursor_symbols_stay_inside_the_diamond(self):
        """道具のカーソルの印は、菱形の輪郭の線に重ならず、外へ出ない（#921）。"""
        frame = draw_gui.outline_diamond((255, 230, 0, 255), dy=draw_gui.CURSOR_DY)
        line = [(x, y) for y in range(256) for x in range(256) if frame.getpixel((x, y))[3]]
        for n in draw_gui.gui_art.CURSORS:
            im = draw_gui.cursor_image(n)
            self.assertEqual(im.getbbox(), frame.getbbox(), f"カーソル {n} の印が菱形の外へ出ている")
            self.assertEqual([p for p in line if im.getpixel(p) != frame.getpixel(p)], [], f"カーソル {n} の印が線に重なる")

    def test_terrain_cursors_mark_the_corner(self):
        """土地を上げる・下げるのカーソルは、動く角（升の上の頂点）に点と矢印を付け、枠は升と同じ高さ、升の中は空ける（#1162）。"""
        art = draw_gui.gui_art
        self.assertEqual(set(art.CORNER_CURSORS) & set(art.CURSORS), set())
        frame = draw_gui.outline_diamond((255, 230, 0, 255))
        top = frame.getbbox()[1]
        self.assertEqual(art.CORNER, (128, top))
        ims = {n: draw_gui.cursor_image(n) for n in art.CORNER_CURSORS}
        for n, im in ims.items():
            r, g, b, a = im.getpixel(art.CORNER)
            self.assertTrue(a == 255 and r > 200 and 80 < g < 190 and b < 80, f"カーソル {n} の点が橙でない: {(r, g, b, a)}")
            box = im.getbbox()
            self.assertEqual((box[0], box[2], box[3]), (0, 256, 256), n)
            # 菱形の真ん中（下の半分）には、枠のほかに何も描かない
            low = (0, top + 64, 256, 256)
            self.assertEqual(im.crop(low).tobytes(), frame.crop(low).tobytes(), n)
        up, down = ims[2], ims[3]
        self.assertGreater(up.getpixel((128, top - 35))[3], 0)       # 上げるの矢印は角の上、下げるは角の下
        self.assertEqual(up.getpixel((128, top + 35))[3], 0)
        self.assertEqual(down.getpixel((128, top - 35))[3], 0)
        self.assertGreater(down.getpixel((128, top + 35))[3], 0)
        self.assertGreater(up.getbbox()[1], 0)                       # セルの上で切れない

    def test_symbols_colors(self):
        """記号は特別な色を使わない。色の設定の印だけは、本体が塗り替えるプレイヤーの色を持つ（#552）。"""
        special = {(v >> 16, (v >> 8) & 255, v & 255) for v in draw_gui.dg._SPECIAL}
        player = {draw_gui.PLAYER_PRIMARY, draw_gui.PLAYER_SECONDARY}
        self.assertTrue(player <= special)
        for path in glob.glob(os.path.join(GUI, "sym_*.png")):
            with Image.open(path) as f:
                used = {c[1][:3] for c in f.convert("RGBA").getcolors(1 << 20) if c[1][3]}
            expected = player if os.path.basename(path) == "sym_coloroptions.png" else set()
            self.assertEqual(used & special, expected, os.path.basename(path))

    def test_stop_symbols_differ(self):
        """駅の種類の記号は、種類ごとに違う絵（#552）。"""
        art = gui_symbols.STOPS
        self.assertEqual(sorted(art), sorted(n for n in REQUIRED["symbol"] if n.endswith("Stop")))
        self.assertEqual(len({gui_symbols.stop(n).tobytes() for n in art}), len(art))
        self.assertEqual(len({tuple(rows) for rows in art.values()}), len(art))      # 地の色だけでなく、形も違う
        self.assertEqual(len(set(gui_symbols.WAY_COLOR.values())), len(art))

    def test_stop_colors_follow_the_way_icons(self):
        """駅の種類の地の色は、道のアイコンの色（tools/icons_config.json）と同じ色相（#943）。
        """
        with open(os.path.join(ROOT, "tools", "icons_config.json"), encoding="utf-8") as f:
            ways = json.load(f)["colors"]
        for stop, way in {"TrainStop": "rail", "TramStop": "tram", "BusStop": "road", "CarStop": "road", "ShipStop": "canal",
                          "MonorailStop": "monorail", "NarrowgaugeStop": "narrow", "MaglevStop": "wide"}.items():
            a, b = (colorsys.rgb_to_hsv(*c)[0] * 360 for c in (gui_symbols.WAY_COLOR[stop], ways[way][0]))
            self.assertLess(min(abs(a - b), 360 - abs(a - b)), 15, stop)

    def test_symbol_alpha(self):
        """記号に半透明の画素が無い。16px の四角の記号は隅まで不透明で、本体が縁を切らない（#943）。"""
        for path in glob.glob(os.path.join(GUI, "sym_*.png")):
            with Image.open(path) as f:
                alpha = {a for _, a in f.convert("RGBA").getchannel("A").getcolors()}
            self.assertLessEqual(alpha, {0, 255}, os.path.basename(path))
        for stem in ["passengers", "mail", "goods", "electricity", "intown", "coloroptions", "seasons"] + [n.lower() for n in gui_symbols.STOPS]:
            with Image.open(os.path.join(GUI, f"sym_{stem}.png")) as f:
                used = f.convert("RGBA").crop((0, 0, 64 if stem == "seasons" else 16, 16))
            self.assertEqual(used.getchannel("A").getextrema(), (255, 255), stem)

    def test_optional_marks(self):
        """無くても起動する小さい印（#568）が dat にあり、本体の置き方に収まる。"""
        found = read_dats()
        for name in ["Happy", "Unhappy", "NoRoute", "timelinesym", "networksym", "pausesym", "fastforwardsym",
                     "station_type", "CompassIso", "CompassMap"]:
            self.assertIn(("symbol", name), found, name)
        # 状態の行は 14px 間隔・高さ 15px。顔は 12px、地図の駅の種類は 11px まで
        for name in gui_symbols.STATUS:
            box = gui_symbols.status(name).getchannel("A").getbbox()
            self.assertLessEqual(box[2], 13, name)
            self.assertLessEqual(box[3], 13, name)
        for name in gui_symbols.FACES:
            self.assertLessEqual(max(gui_symbols.face(name).getchannel("A").getbbox()), 12, name)
        self.assertEqual(len({tuple(rows) for rows in gui_symbols.FACES.values()}), 3)
        self.assertEqual(len({gui_symbols.status(n).tobytes() for n in gui_symbols.STATUS}), 4)
        for i in range(9):
            im = gui_symbols.station_type(i)
            box = im.getchannel("A").getbbox()
            self.assertLessEqual(box[2], 11, f"station_type {i}")
            self.assertLessEqual(box[3], 11, f"station_type {i}")
        self.assertEqual(len({gui_symbols.station_type(i).tobytes() for i in gui_symbols.STATION_SHOWN}),
                         len(gui_symbols.STATION_SHOWN))
        # dat の番号: 地図の方位は 8 行で斜め（4〜7）が空、駅の種類は 9 行で描く 6 つ以外が空
        self.assertEqual(found[("symbol", "CompassMap")], 8)
        self.assertEqual(found[("symbol", "station_type")], 9)
        self.assertEqual(_dat_empty("sym_compassmap"), [4, 5, 6, 7])
        self.assertEqual(_dat_empty("sym_station_type"), [i for i in range(9) if i not in gui_symbols.STATION_SHOWN])
        # 方位の北の向き: 針の赤い所の重心。平面は上・右・下・左、斜めは右上・右下・左下・左上（回転 0〜3）
        want_flat = [(0, -1), (1, 0), (0, 1), (-1, 0)]
        want_iso = [(1, -1), (1, 1), (-1, 1), (-1, -1)]
        for iso, want in ((False, want_flat), (True, want_iso)):
            for r in range(4):
                im = gui_symbols.compass(64, r, iso)
                red = [(x, y) for y in range(64) for x in range(64) if im.getpixel((x, y))[:3] in gui_symbols.NEEDLE]
                self.assertTrue(red, f"針の赤い画素が無い iso={iso} 回転{r}")
                cx = sum(x for x, _ in red) / len(red) - 31.5
                cy = sum(y for _, y in red) / len(red) - 31.5
                self.assertEqual((cx > 1) - (cx < -1), want[r][0], f"北の向き iso={iso} 回転{r}")
                self.assertEqual((cy > 1) - (cy < -1), want[r][1], f"北の向き iso={iso} 回転{r}")
        # 方位: 回転ごとに違う絵（平面 0〜3・画面の隅 0〜3）
        for iso in (False, True):
            self.assertEqual(len({gui_symbols.compass(48, r, iso).tobytes() for r in range(4)}), 4)

    def test_drawn_pngs(self):
        """書き出した PNG そのものが描き分けられている（番号の文字・同じ絵・模様の無い面に戻ると落ちる。#552）。"""
        def cells(name, size, count, cols):
            with Image.open(os.path.join(GUI, name + ".png")) as f:
                im = f.convert("RGBA")
            return [im.crop((i % cols * size, i // cols * size, i % cols * size + size, i // cols * size + size))
                    for i in range(count)]

        # カーソル: 中身のある番号だけ、真ん中に濃い縁取りがある（角に印のある番号は、今のコードの絵と同じ）
        for n, im in enumerate(cells("cursor_general", 256, 16, 8)):
            if n in draw_gui.gui_art.CORNER_CURSORS:
                self.assertEqual(im.tobytes(), draw_gui.cursor_image(n).tobytes(), f"カーソル {n}")
                continue
            dark = any(c[1] == (24, 24, 24, 255) for c in im.crop((86, 135, 171, 218)).getcolors(1 << 20))
            self.assertEqual(dark, n in draw_gui.gui_art.CURSORS, f"カーソル {n}")
        stops = [cells("sym_" + n.lower(), 16, 1, 1)[0] for n in gui_symbols.STOPS]
        for label, images in (("駅の種類", stops), ("季節", cells("sym_seasons", 16, 4, 4)),
                              ("積み荷", [cells("sym_" + n, 16, 1, 1)[0] for n in ("passengers", "mail", "goods")]),
                              ("通知の印", cells("sym_messageoptions", 32, 3, 3)),
                              ("Construction", cells("construction", 256, 10, 5))):
            self.assertEqual(len({im.tobytes() for im in images}), len(images), label)

    def test_otrp_dialog_icons_in_toolbar(self):
        """OTRP の一覧の窓（dialog_tool 37〜40）は、menuconf.tab の一覧の段に並び、絵を持つ（#626。ユーザーの決定で、本家と番号が違う範囲の例外）。

        例外の番号は lint_config.ALLOWED_BEYOND_LIMIT にあり、上限（36）以上。36（経路探索。#1219）は一覧の段でなく主ツールバー。ほかの OTRP 専用の番号が menuconf.tab に出ないことは lint が見る。
        """
        self.assertEqual(sorted(lint_config.ALLOWED_BEYOND_LIMIT["dialog_tool"]), [36, 37, 38, 39, 40])
        allowed = (37, 38, 39, 40)
        used = draw_gui.used_icons()["dialog"]
        path = os.path.join(draw_gui.ROOT, "config", "menuconf.tab")
        with open(path, encoding="utf-8") as f:
            text = [ln.split("#")[0].strip() for ln in f.read().splitlines()]
        for n in sorted(allowed):
            self.assertGreaterEqual(n, lint_config.TOOL_ID_LIMITS["dialog_tool"])
            self.assertIn(n, used, f"dialog {n} が menuconf.tab で使われていない")
            rows = [ln for ln in text if ln.startswith("toolbar[13][") and ln.endswith("=dialog_tool[%d]" % n)]
            self.assertEqual(len(rows), 1, f"toolbar[13] に dialog_tool[{n}] が 1 つ無い")

    def test_way_toolbar_order(self):
        """上の欄は、道路と軌道の種類を先にまとめ、その後に船と飛行機（#1504）。"""
        with open(os.path.join(draw_gui.ROOT, "config", "menuconf.tab"), encoding="utf-8") as f:
            names = re.findall(r"(?m)^toolbar\[0\]\[(?:[4-9]|1[01])\]=toolbar\[\d+\],\d+,,(\w+),", f.read())
        self.assertEqual(names, [n + "TOOLS" for n in ("ROAD", "RAIL", "TRAM", "NARROWGAUGE", "MAGLEV", "MONORAIL", "SHIP", "AIR")])

    def test_daynight_buttons_and_keys(self):
        """暗く（`[`・引数 -）と明るく（`]`・引数 +）の 2 行が主ツールバーにある（#1162）。"""
        path = os.path.join(draw_gui.ROOT, "config", "menuconf.tab")
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
        for tail in ("=simple_tool[19],62,[,-", "=simple_tool[19],63,],+"):
            self.assertEqual(len([ln for ln in lines if ln.startswith("toolbar[0][") and ln.endswith(tail)]), 1, tail)

    def test_every_used_icon_has_a_picture(self):
        """使っているアイコンがすべて、番号でなく専用の絵を持つ（#66）。"""
        used = {(kind, n) for kind, nums in draw_gui.used_icons().items() for n in nums}
        objects = {("bar", n) for n in draw_gui.OBJECT_ICONS}   # 大型の欄の行は物の絵を縮める（#1780）
        self.assertEqual(objects & set(gui_icons.ICONS), set(), "物の絵の番号に、専用の絵もある")
        self.assertEqual(sorted(used - set(gui_icons.ICONS) - objects), [], "絵が無い番号")
        self.assertEqual(sorted(set(gui_icons.ICONS) - used), [], "使われない絵（menuconf.tab に無い番号）")

    def test_icons_are_distinguishable(self):
        """同じ種類の中で、同じ絵のアイコンが無い。"""
        for kind, nums in draw_gui.used_icons().items():
            seen = {}
            for n in sorted(nums):
                key = draw_gui.tool_icon(kind, n).tobytes()
                self.assertNotIn(key, seen, f"{kind} {n} は {seen.get(key)} と同じ絵")
                seen[key] = n

    def test_icon_pixels(self):
        """128px の絵で、半透明が無く、特別な色を使わない。"""
        special = {(v >> 16, (v >> 8) & 255, v & 255) for v in draw_gui.dg._SPECIAL}
        for kind, nums in draw_gui.used_icons().items():
            for n in nums:
                im = draw_gui.tool_icon(kind, n)
                self.assertEqual(im.size, (128, 128))
                raw = im.tobytes()
                for i in range(0, len(raw), 4):
                    r, g, b, a = raw[i:i + 4]
                    self.assertIn(a, (0, 255))
                    if a:
                        self.assertNotIn((r, g, b), special)

    def test_logo(self):
        """BigLogo は 4 枚の同じ大きさの正方形で全面不透明（makeobj が縁を切っても継ぎ目がずれない）。Logo も不透明で特別な色なし。"""
        special = {(v >> 16, (v >> 8) & 255, v & 255) for v in draw_gui.dg._SPECIAL}
        cells = draw_gui.logo_art.big_cells()
        self.assertEqual(len(cells), 4)
        small = draw_gui.logo_art.small()
        for im in cells + [small]:
            self.assertEqual(im.size[0], im.size[1])
            self.assertEqual({a for _, a in im.getchannel("A").getcolors()}, {255})
            self.assertFalse({c[1][:3] for c in im.getcolors(1 << 20)} & special)
        self.assertEqual({im.size for im in cells}, {(draw_gui.logo_art.BIG // 2,) * 2})
        # 場面の絵は 384 の 3 倍で、背景が透明（紺の地は logo.py が敷く）
        with Image.open(draw_gui.logo_art.SCENE) as scene:
            self.assertEqual(scene.size, (draw_gui.logo_art.BIG * draw_gui.logo_art.SS,) * 2)
            self.assertEqual(scene.mode, "RGBA")
            a = scene.getchannel("A")
            w, h = scene.size
            self.assertEqual(a.getpixel((0, 0)), 0)   # 左上の隅は透明（紺の地が見える）
            # 右の端の列は、絵が最初に始まる行から下が全部不透明（青い隙間が戻らない。#807）
            col = [a.getpixel((w - 1, y)) for y in range(h)]
            first = next(y for y, v in enumerate(col) if v)
            self.assertEqual(min(col[first + 4:]), 255)   # 最初の数画素は縁のぼかし
        ox, oy = draw_gui.logo_art.SMALL_BOX
        self.assertLessEqual(max(ox, oy) + draw_gui.logo_art.SMALL, draw_gui.logo_art.BIG)   # 切り取りが絵の内側
        # 字（縁取りを含む）が絵の端に触れていない（LongScale の g の下が切れかけた。#807）
        for name, (x0, y0, x1, y1) in draw_gui.logo_art.label_boxes().items():
            size = draw_gui.logo_art.SMALL if name.startswith("small") else draw_gui.logo_art.BIG
            self.assertGreaterEqual(x0, 2, name)
            self.assertGreaterEqual(y0, 2, name)
            self.assertLessEqual(x1, size - 2, name)
            self.assertLessEqual(y1, size - 2, name)
        with open(os.path.join(GUI, "sym_biglogo.dat"), encoding="utf-8") as f:
            self.assertIn(f"cell_size={draw_gui.logo_art.BIG // 2}", f.read())


def tile_cells(name, cols, rows):
    """コミットしたシートの 256px のセル（番号の順）。"""
    with Image.open(os.path.join(GUI, name + ".png")) as f:
        v = np.asarray(f.convert("RGBA")).astype(int)
    return [v[r * 256:r * 256 + 256, c * 256:c * 256 + 256] for r in range(rows) for c in range(cols)]


def seam_rows(cell, width=4):
    """升の絵の、各列の上端と下端から width 行の画素（前の絵の縁の線と同じ所）。"""
    on = cell[..., 3] > 0
    up, down = np.cumsum(on, 0), np.cumsum(on[::-1], 0)[::-1]
    return on & ((up <= width) | (down <= width))


def seam(cell, corners=(0, 0, 0, 0), middle=False):
    """隣の升（同じ絵。坂なら同じ坂の続き）との境をまたぐ上下の画素の明るさの差の平均。(境, 升の中)。隙間か重なりがあれば止まる。
    middle は、升の中の代わりに、升の真ん中の線（歩道ではここも目地）をまたぐ所と比べる。"""
    sw, se, ne, nw = corners
    on, v = cell[..., 3] > 0, cell[..., :3].mean(-1)
    pair = on[1:] & on[:-1]
    if middle:
        half = np.arange(tile_art.N) >= tile_art.N // 2
        part = tile_art.sample(half[None, :] + 2.0 * half[:, None], corners).round()
        pair &= part[1:] != part[:-1]
    own = np.abs(np.diff(v, axis=0))[pair].mean()
    cross = []
    for dx, dy in ((128, 64 - 32 * (se - sw)), (-128, 64 - 32 * (sw - nw))):     # 東と南の隣
        for x in range(max(0, dx), 256 + min(0, dx)):
            if not (on[:, x].any() and on[:, x - dx].any()):         # 1px に満たない、升の左右の隅（形は test_sidewalk_numbers が見る）
                continue
            here, there = np.nonzero(on[:, x])[0][-1], np.nonzero(on[:, x - dx])[0][0]
            if there + dy != here + 1:
                raise AssertionError(f"列 {x} に隙間か重なり: {here} 行の次が {there + dy} 行")
            cross.append(abs(v[here, x] - v[there, x - dx]))
    return np.mean(cross), own


class TileArtTest(unittest.TestCase):
    """升に敷く絵（docs/gui.md の「升に敷く絵」。#941）。コミットした PNG を見る。"""

    def setUp(self):
        n = len(draw_gui.WAY_IMAGEIDS)
        self.slopes = [draw_gui.imageid_corners(i) for i in draw_gui.WAY_IMAGEIDS]
        sidewalk, tunnel = tile_cells("sidewalk", n, 2), tile_cells("tunnel_texture", 9, 3)
        self.summer, self.snow = sidewalk[:n], sidewalk[n:]
        self.rock = [tunnel[i] for i in draw_gui.WAY_IMAGEIDS]
        self.site, *self.plots = tile_cells("construction", 5, 2)

    def test_opaque_or_clear(self):
        for name in ("sidewalk", "tunnel_texture", "construction"):
            with Image.open(os.path.join(GUI, name + ".png")) as f:
                self.assertEqual(set(np.unique(np.asarray(f.convert("RGBA"))[..., 3])), {0, 255}, name)

    def test_tiles_join_without_a_step(self):
        """平らと坂の全部で、隣の升との境の差が、升の中の差と変わらない。歩道は升の辺も目地なので、升の中の目地と比べる
        （目地の上に画素が乗る位置で 1.4 倍まで振れる）。"""
        for label, cells, limit in (("歩道", self.summer, 1.5), ("雪の歩道", self.snow, 1.5), ("岩肌", self.rock, 1.2)):
            for corners, cell in zip(self.slopes, cells):
                cross, own = seam(cell, corners, middle=cells is not self.rock)
                self.assertLess(cross, own * limit, f"{label} {corners}")
        for i, cell in enumerate(self.plots, 1):
            cross, own = seam(cell)
            self.assertLess(cross, own * 1.2, f"Construction {i}")

    @staticmethod
    def edge_strip(cell, corners, spacing=None):
        """升の縁から 0.4m までの帯の明るさ ÷ 比べる所の明るさ。比べる所は、spacing（m）を渡すと同じ幅の内側の目地の帯、渡さないと升の全部。"""
        q = (np.arange(tile_art.N) + 0.5) / tile_art.M
        far = np.minimum(q, tile_art.METRES - q)
        edge = np.minimum(far[None, :], far[:, None])
        on, v = cell[..., 3] > 0, cell[..., :3].mean(-1)
        pick = lambda m: v[on & (tile_art.sample(m.astype(float), corners) > 0.6)].mean()
        if spacing is None:
            return pick(edge < 0.4) / v[on].mean()
        near = np.abs((q + spacing / 2) % spacing - spacing / 2)
        return pick(edge < 0.4) / pick((np.minimum(near[None, :], near[:, None]) < 0.4) & (edge > spacing / 2))

    def test_no_line_along_the_edges(self):
        """升の縁に、升ごとの線が見えない（前の絵は、縁に濃い線があった）。歩道の縁は、内側の目地と同じ濃さ。"""
        slab = tile_art.METRES / tile_art.SLABS
        for label, cells, spacing in (("歩道", self.summer, slab), ("雪の歩道", self.snow, slab), ("岩肌", self.rock, None)):
            for corners, cell in zip(self.slopes, cells):
                self.assertAlmostEqual(self.edge_strip(cell, corners, spacing), 1, delta=0.04, msg=f"{label} {corners}")
        for i, cell in enumerate(self.plots, 1):
            self.assertAlmostEqual(self.edge_strip(cell, (0, 0, 0, 0)), 1, delta=0.04, msg=f"Construction {i}")
        # 工事中は、手前の 2 辺で土が隣と接する。どちらの辺も同じ明るさ
        v = self.site[..., :3].mean(-1)
        front = [v[np.nonzero(self.site[:, x, 3])[0][-1], x] for x in range(12, 244)]
        self.assertAlmostEqual(np.mean(front[:116]) / np.mean(front[116:]), 1, delta=0.06)

    def test_colour_does_not_shift_in_five_bits(self):
        """本体は 1 色 5 ビットで描く。8 の倍数へ切り捨てても R・G・B の差が変わらない（赤紫や緑のまだらが出ない）。"""
        for label, cells in (("歩道", self.summer), ("雪の歩道", self.snow), ("岩肌", self.rock)):
            for corners, cell in zip(self.slopes, cells):
                self.assertEqual(self.tints(cell), 1, f"{label} {corners}")
        for i, cell in enumerate(self.plots, 1):
            self.assertEqual(self.tints(cell), 1, f"Construction {i}")

    @staticmethod
    def tints(cell):
        c = cell[cell[..., 3] > 0][:, :3] >> 3
        return len(np.unique(np.stack([c[:, 0] - c[:, 1], c[:, 1] - c[:, 2]], 1), axis=0))

    def test_sidewalk_has_a_grid_of_joints(self):
        """どの坂にも平板の目地が見える。雪の目地は、地の明るさとの比で夏より薄いが、消えない。"""
        n = tile_art.N
        g = (np.arange(n) + 0.5) / n * tile_art.SLABS % 1
        near = np.minimum(g, 1 - g)
        joint = np.minimum(near[None, :], near[:, None]) < 0.06
        centre = (near[None, :] > 0.25) & (near[:, None] > 0.25)
        depth = {}
        for label, cells in (("夏", self.summer), ("雪", self.snow)):
            for corners, cell in zip(self.slopes, cells):
                on, v = cell[..., 3] > 0, cell[..., :3].mean(-1)
                dark = v[on & (tile_art.sample(joint.astype(float), corners) > 0.6)].mean()
                light = v[on & (tile_art.sample(centre.astype(float), corners) > 0.9)].mean()
                depth[label, corners] = 1 - dark / light
        for corners in self.slopes:
            self.assertGreater(depth["雪", corners], 0.07, corners)
            self.assertLess(depth["雪", corners], depth["夏", corners], corners)
            self.assertLess(depth["夏", corners], 0.16, corners)

    def test_slopes_are_lit_from_the_left(self):
        """画面の左から光の当たる坂が明るく、反対の坂が暗い。2 段は 1 段より差が大きい。"""
        for label, cells in (("歩道", self.summer), ("雪の歩道", self.snow), ("岩肌", self.rock)):
            v = {c: cell[cell[..., 3] > 0][:, :3].mean() for c, cell in zip(self.slopes, cells)}
            for lit, shade in (((0, 0, 1, 1), (1, 1, 0, 0)), ((0, 1, 1, 0), (1, 0, 0, 1))):
                lit2, shade2 = (tuple(2 * c for c in q) for q in (lit, shade))
                order = [v[shade2], v[shade], v[0, 0, 0, 0], v[lit], v[lit2]]
                self.assertEqual(order, sorted(order), label)

    def test_rock_shows_cracks_without_a_landmark(self):
        """岩肌には割れ目の暗い線があるが、升ごとに同じ斑が並んで見えるほどの大きなむらは無い。"""
        flat = self.rock[0]
        on, v = flat[..., 3] > 0, flat[..., :3].mean(-1)
        mean = v[on].mean()
        self.assertGreater((v[on] < mean * 0.8).mean(), 0.02, "割れ目が無い")
        blocks = [v[y:y + 16, x:x + 16].mean() for y in range(128, 256, 16) for x in range(0, 256, 16) if on[y:y + 16, x:x + 16].all()]
        self.assertGreater(len(blocks), 40)
        self.assertLess(np.ptp(blocks) / mean, 0.14, "目立つ斑がある")

    def test_construction_site(self):
        """0 番は blender/construction_site.png そのもので、菱形に穴が無く、菱形の外は奥の柵だけ（低く、下へはみ出さない）。"""
        with Image.open(draw_gui.CONSTRUCTION_SITE) as f:
            self.assertTrue((np.asarray(f.convert("RGBA")) == self.site).all())
        on, tile = self.site[..., 3] > 0, tile_art.shape()
        self.assertTrue(on[tile].all())
        self.assertFalse((on & ~tile)[192:].any())
        self.assertGreaterEqual(np.nonzero(on.any(1))[0][0], 128 - 16)

    def test_construction_plots_keep_their_colours(self):
        """隠した建物の区画は、種類を色で見分ける（住宅 7 = 緑・商業 8 = 青・工業 9 = 黄。サイトの GUI の絵の説明）。"""
        mean = [None] + [c[c[..., 3] > 0][:, :3].mean(0) for c in self.plots]
        self.assertEqual([int(np.argmax(mean[i])) for i in (7, 8, 9)], [1, 2, 0])
        for i in (7, 8, 9):
            for j in range(i + 1, 10):
                self.assertGreater(np.abs(mean[i] - mean[j]).max(), 30, f"{i} と {j}")

    def test_checks_see_a_break(self):
        """上の見方が、切れた絵を見つけられる。"""
        broken = self.rock[0].copy()
        broken[..., :3] += (np.arange(256)[None, :, None] // 32 * 8)
        cross, own = seam(broken)
        self.assertGreater(cross, own * 1.2)
        lined = self.summer[0].copy()
        lined[..., :3][seam_rows(lined)] -= 24
        self.assertLess(self.edge_strip(lined, (0, 0, 0, 0), tile_art.METRES / tile_art.SLABS), 0.96)
        self.assertGreater(self.tints(np.where(np.arange(4) == 1, self.rock[0] + 3, self.rock[0])), 1)
        with self.assertRaises(AssertionError):
            seam(np.repeat(np.where(tile_art.shape((0, 0, 1, 1)), 255, 0)[..., None], 4, -1))


if __name__ == "__main__":
    unittest.main()
