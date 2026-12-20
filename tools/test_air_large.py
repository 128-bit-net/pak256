"""大型の空港の物（3 升幅の滑走路・誘導路と路肩、滑走路の端の飾り）の表・絵の検査（docs/airport.md・#523）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import functools
import importlib.util
import os
import re
import sys
import unittest

import yaml
from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBJ = os.path.join(ROOT, "objects")


def load(name, *path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, os.path.join(OBJ, *path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


large = load("draw_airport_large", "airport", "draw_airport_large.py")
N, E, S, W = large.N, large.E, large.S, large.W

# 描く関数は引数だけで絵が決まる。同じ絵を検査ごとに描き直さず使い回す（返る絵は読むだけにする）。
# wide_tile は wide_sheet の中からも呼ぶので、モジュールの名前を差し替える
large.wide_tile = functools.lru_cache(maxsize=None)(large.wide_tile)
way_sheet = functools.lru_cache(maxsize=None)(large.way_sheet)
building_sheet = functools.lru_cache(maxsize=None)(large.building_sheet)
stop_sheet = functools.lru_cache(maxsize=None)(large.stop_sheet)
wide_sheet = functools.lru_cache(maxsize=None)(large.wide_sheet)
bay_sheet = functools.lru_cache(maxsize=None)(large.bay_sheet)


def read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


def path_of(key, ext):
    return os.path.join(OBJ, "airport", large.FOLDER[key], key + ext)


def edge(colour, side, n=200):
    """升の side の辺のすぐ内側の色の並び（辺に沿って n 点）。"""
    out = []
    for i in range(n):
        s = (i + 0.5) / n
        u, v = {N: (s, 0.0005), S: (s, 0.9995), W: (0.0005, s), E: (0.9995, s)}[side]
        out.append(colour(u, v))
    return out


class LargeWayTest(unittest.TestCase):
    def test_yaml_is_what_the_script_writes(self):
        for key in large.WAYS:
            self.assertEqual(read(path_of(key, ".yaml")), large.way_table(key), key)

    def test_art_is_what_the_script_draws(self):
        for key in large.WAYS:
            with Image.open(path_of(key, ".png")) as im:
                self.assertEqual(im.convert("RGB").tobytes(), way_sheet(key).tobytes(), key)

    def test_table(self):
        for key, o in large.WAYS.items():
            t = yaml.safe_load(read(path_of(key, ".yaml")))
            styp = 1 if o["kind"] == "runway" else 0
            self.assertEqual((t["obj"], t["name"], t["waytype"], t["system_type"]), ("way", o["name"], "air", styp), key)
            self.assertEqual(list(t["image"]), large.RIBI)
            self.assertTrue({"icon", "cursor"} <= set(t))

    def test_speed_order(self):
        """滑走路 > 誘導路 > 滑走路の路肩 > 誘導線付きのエプロン > エプロン > 誘導路の路肩。道を引いた先の速い道が残るので、この順で分かれ目が作れる。"""
        speed = {}
        for o in large.WAYS.values():
            speed.setdefault(o["kind"], set()).add(o["dat"]["topspeed"])
        self.assertTrue(all(len(s) == 1 for s in speed.values()), speed)
        s = {k: v.pop() for k, v in speed.items()}
        self.assertGreater(s["runway"], s["taxiway"])
        self.assertGreater(s["taxiway"], s["rwsh"])
        self.assertGreater(s["rwsh"], s["apron_line"])
        self.assertGreater(s["apron_line"], s["apron"])
        self.assertGreater(s["apron"], s["txsh"])

    def test_ai_picks_the_large_taxiway(self):
        """旅客の AI は空港の誘導路を「25 以下で 25 に一番近い system_type 0 の飛行機の道」で選ぶ（weg_search）。大型の物では大型の誘導路になる（判断 368）。"""
        ways = [(o["dat"]["topspeed"], o["name"]) for o in large.WAYS.values() if o["dat"]["system_type"] == 0]
        ways += [(o["dat"]["topspeed"], o["name"]) for o in large.da.WAYS.values() if o["dat"]["system_type"] == 0]
        ok = [w for w in ways if w[0] <= 25]
        self.assertEqual(max(ok)[1], "pak256_taxiway_large")
        self.assertEqual(sum(1 for w in ok if w[0] == max(ok)[0]), 1)

    def test_art_stays_in_the_tile(self):
        for key in large.WAYS:
            with Image.open(path_of(key, ".png")) as im:
                px = im.convert("RGB").load()
            for ribi in range(16):
                ox, oy = (ribi % 4) * 256, (ribi // 4) * 256
                for y in range(256):
                    for x in range(256):
                        if px[ox + x, oy + y] == large.CLEAR:
                            continue
                        a, b = (x + 0.5 - 128) / 128, (y + 0.5 - 128) / 64
                        self.assertTrue(0 <= (b + a) / 2 < 1 and 0 <= (b - a) / 2 < 1, (key, ribi, x, y))

    def way_cell_colours(self, r):
        with Image.open(path_of("apron_line", ".png")) as im:
            x, y = (r % 4) * 256, (r // 4) * 256
            return {c for _, c in im.convert("RGB").crop((x, y, x + 256, y + 256)).getcolors(1 << 16)}

    def test_apron_line_follows_the_large_taxiway(self):
        """誘導線付きのエプロンの線は、大型の誘導路と同じ画素。線の無い所はエプロンと同じ舗装（#562）。"""
        for r in range(16):
            sheet = self.way_cell_colours(r)
            self.assertEqual(large.YELLOW in sheet, bool(r), r)  # つながる升には線がある
            for y in range(0, 100):
                for x in range(0, 100):
                    u, v = (x + 0.5) / 100, (y + 0.5) / 100
                    line = r and large.taxiway_colour(r, u, v) == large.YELLOW
                    self.assertEqual(large.way_colour("apron_line", r, u, v),
                                     large.YELLOW if line else large.apron_colour(u, v), (r, u, v))

    def test_no_step_at_the_junction(self):
        """滑走路の路肩の内の隅は、滑走路に沿う辺で真っすぐの滑走路の路肩と、もう一方の辺で誘導路の路肩と、色の並びがそろう（判断 364）。"""
        shoulders = {o["side"]: k for k, o in large.WAYS.items() if o["kind"] == "txsh"}
        for key, o in large.WAYS.items():
            if o["kind"] != "rwsh":
                continue
            along = (E, W) if o["axis"] == "ew" else (N, S)
            # 路肩の升から見て、滑走路の向き（舗装を寄せる辺）
            inner = large.inner_side(o["side"], o["axis"] == "ns")
            out = large.OPP[inner]  # 誘導路が出ていく向き
            for q in along:
                r = q | out
                corner = lambda u, v, r=r: large.way_colour(key, r, u, v)
                straight = lambda u, v: large.way_colour(key, along[0] | along[1], u, v)
                self.assertEqual(edge(corner, q), edge(straight, large.OPP[q]), (key, r, "滑走路の路肩"))
                # 誘導路の路肩は、誘導路（隅の q の反対の側にある）の北・西の脇なら nw、南・東の脇なら se
                tx = shoulders["back" if large.OPP[q] in (S, E) else "front"]
                taxi = lambda u, v: large.way_colour(tx, out | large.OPP[out], u, v)
                self.assertEqual(edge(corner, out), edge(taxi, large.OPP[out]), (key, r, tx))

    def test_outer_bend_pieces_join_without_a_step(self):
        """曲がりの外側の路肩の端（#613）は、曲がりの升とも、つながる側の真っすぐの路肩とも、辺の色の並びがそろう。"""
        for a, b in ((N, E), (N, W), (S, E), (S, W), (E, N), (E, S), (W, N), (W, S)):
            bend = lambda u, v, r=a | b: large.way_colour("taxiway_large", r, u, v)
            side = large.OPP[b]  # 曲がりの升の、外側の路肩の端の升がある側
            ns = a in (N, S)
            kind = "back" if side in (W, N) else "front"
            key = {"back": "taxiway_shoulder_outer_nw", "front": "taxiway_shoulder_outer_se"}[kind]
            piece = lambda u, v, key=key, a=a: large.way_colour(key, a, u, v)
            # 辺のすぐ内側の点が 0.0005 升ずれるので、弧が辺に触れる所（升の端 1〜2 画素）だけは数点ずれる
            gap = sum(x != y for x, y in zip(edge(piece, b), edge(bend, side)))
            self.assertLessEqual(gap, 8, (a, b, "曲がりの升"))
            run_key = {"back": "taxiway_shoulder_nw", "front": "taxiway_shoulder_se"}[kind]
            run = lambda u, v, k=run_key, a=a: large.way_colour(k, a | large.OPP[a], u, v)
            self.assertEqual(edge(piece, a), edge(run, large.OPP[a]), (a, b, "真っすぐの路肩"))
            self.assertIn(large.SHOULDER, edge(piece, a), (a, b))
            self.assertEqual(ns, a in (N, S))

    def test_runway_numbers(self):
        """端の升は 4 通りとも番号が違う（同じ物で東西・南北の両方の端に使える）。"""
        cells = set()
        for side in (N, E, S, W):
            r = large.OPP[side]
            cells.add(large.da.ground_cell(lambda u, v: large.runway_colour(r, u, v)).tobytes())
        self.assertEqual(len(cells), 4)


class LargeBuildingTest(unittest.TestCase):
    def test_yaml_is_what_the_script_writes(self):
        for key in large.BUILDINGS:
            self.assertEqual(read(path_of(key, ".yaml")), large.building_table(key), key)

    def test_art_is_what_the_script_draws(self):
        for key in large.BUILDINGS:
            with Image.open(path_of(key, ".png")) as im:
                self.assertEqual(im.convert("RGB").tobytes(), building_sheet(key).tobytes(), key)

    def test_table(self):
        for key, o in large.BUILDINGS.items():
            t = yaml.safe_load(read(path_of(key, ".yaml")))
            self.assertEqual((t["obj"], t["name"], t["type"], t["waytype"], t["needs_ground"]),
                             ("building", o["name"], "extension", "air", 1), key)
            self.assertEqual(str(t["dims"]), f"{o['width']},{o['length']},4")
            self.assertEqual(list(t["backimage"]), [0, 1, 2, 3])
            for rot, layout in t["backimage"].items():
                # 向き 1・3 は横と縦が入れ替わる（本体の building_desc_t::get_size）
                w, h = (o["width"], o["length"]) if rot % 2 == 0 else (o["length"], o["width"])
                self.assertEqual((len(layout[0]), len(layout)), (w, h), (key, rot))

    def test_runway_side(self):
        """向き 0〜3 で、滑走路の側（南・東・北・西）の辺が過走帯の舗装になる。"""
        o = large.BUILDINGS["runway_overrun"]
        for rot, (w, h, f) in enumerate(large._frames(o["width"], o["length"])):
            # 滑走路の側の辺の真ん中の升の、その辺のすぐ内側
            gx, gy = {0: (w / 2, h - 0.01), 1: (w - 0.01, h / 2), 2: (w / 2, 0.01), 3: (0.01, h / 2)}[rot]
            a, c = f(gx, gy)
            self.assertLess(a, 0.05, rot)
            self.assertLess(abs(c), 0.1, rot)


def drawn(im):
    return sum(n for n, c in im.getcolors(1 << 24) if c != large.CLEAR)


class LargeStopTest(unittest.TestCase):
    def test_yaml_is_what_the_script_writes(self):
        for key in large.STOPS:
            self.assertEqual(read(path_of(key, ".yaml")), large.stop_table(key), key)

    def test_art_is_what_the_script_draws(self):
        for key in large.STOPS:
            with Image.open(path_of(key, ".png")) as im:
                self.assertEqual(im.convert("RGB").tobytes(), stop_sheet(key).tobytes(), key)

    def test_table(self):
        for key, o in large.STOPS.items():
            t = yaml.safe_load(read(path_of(key, ".yaml")))
            self.assertEqual((t["obj"], t["name"], t["type"], t["waytype"], str(t["dims"])),
                             ("building", o["name"], "stop", "air", "1,1,4"), key)
            self.assertEqual(list(t["backimage"]), [0, 1, 2, 3])
            self.assertNotIn("frontimage", t, key)  # 停留所は後ろの絵だけ
            self.assertEqual(t.get("cell_size", 256), o["cell"], key)

    def test_stand_stays_in_the_tile(self):
        """停留所の絵は自分の升の中（周りの升へはみ出すと、帯の境目で切れる。#501）。
        ゲートと搭乗橋の箱を、升の u・v（0〜1）の外へ出していないかを、箱を描く関数を差し替えて調べる。"""
        boxes = []
        orig = large.db.flat_box
        large.db.flat_box = lambda cv, u0, u1, v0, v1, *a: boxes.append((u0, u1, v0, v1))
        try:
            for side in large.SIDES:
                large.stand_gate(None, side)
        finally:
            large.db.flat_box = orig
        self.assertEqual(len(boxes), 12)
        for b in boxes:
            self.assertTrue(all(0 <= c <= 1 for c in b), b)


class HangarWideTest(unittest.TestCase):
    """3×3 の格納庫（付属の建物と口の升の車庫。#564）。"""

    def test_files_are_what_the_script_writes(self):
        for key, sheet, table in (("hangar_3x3", wide_sheet, large.wide_table),
                                  ("hangar_3x3_bay", bay_sheet, large.bay_table)):
            self.assertEqual(read(path_of(key, ".yaml")), table(), key)
            with Image.open(path_of(key, ".png")) as im:
                self.assertEqual(im.convert("RGB").tobytes(), sheet().tobytes(), key)

    def test_bay_icon_door_is_dark(self):
        """車庫の道具の絵（#590）は、口の中が暗い。置き換えを消すと、建物のアイコンと見分けが付かなくなる。"""
        icon = large.bay_icon(False)
        building = large.tool_art.tool_icon(large.wide_whole(0).resize((256, 256), Image.NEAREST), large.da.ICON_BG)
        dark = [p for p in icon.getdata() if p in large.DOOR_DARK]
        self.assertGreater(len(dark), 100)
        self.assertEqual(sum(1 for p in building.getdata() if p in large.DOOR_DARK), 0)

    def test_bay_icon_mark_is_on_the_pixel_grid(self):
        """印「L」の札は、本体が 1/4 に縮めても線の太さが変わらない（単位と原点が 4 の倍数）。"""
        a, b = large.bay_icon(False).crop((0, 0, 192, 192)), large.bay_icon(True).crop((0, 0, 192, 192))
        box = ImageChops.difference(a, b).convert("L").getbbox()
        self.assertIsNotNone(box)
        self.assertEqual(box[0] % 4, 0)
        self.assertEqual(box[1] % 4, 0)
        self.assertEqual(box[2] % 4, 0)
        self.assertEqual(box[3] % 4, 0)
        self.assertLessEqual(box[2], 192 - 8)
        self.assertLessEqual(box[3], 192 - 8)

    def test_large_mark_is_on_every_large_tool_icon(self):
        """大型空港の物の道具の絵（#640）は全部、右下に同じ印（暗い札に白い記号）が付く。札の左上の画素で見る。"""
        def badged(icon):
            rgb = icon.convert("RGB")  # 札の左上と、「L」の縦棒（x=152..155）・札の余白
            return rgb.getpixel((144, 144)) == large.MARK_BADGE and rgb.getpixel((153, 150)) == large.WHITE and rgb.getpixel((162, 150)) == large.MARK_BADGE
        for key in large.WAYS:
            self.assertTrue(badged(way_sheet(key).crop((0, 256 * 4, 256, 256 * 5))), key)
        for key in large.BUILDINGS:
            sheet = building_sheet(key)
            self.assertTrue(badged(sheet.crop((0, sheet.height - 256, 256, sheet.height))), key)
        self.assertTrue(badged(stop_sheet("air_stop_large").crop((0, 512, 256, 768))))
        self.assertTrue(badged(wide_sheet().crop((0, 256 * 6, 256, 256 * 7))))
        self.assertTrue(badged(bay_sheet().crop((0, 512, 256, 768))))

    def cell(self, key, ref):
        """yaml の参照（key.行.列）が指すセル。"""
        name, row, col = ref.split(".")
        self.assertEqual(name, key)
        with Image.open(path_of(key, ".png")) as im:
            x, y = int(col) * 256, int(row) * 256
            self.assertLessEqual(x + 256, im.width)
            self.assertLessEqual(y + 256, im.height)
            return im.convert("RGB").crop((x, y, x + 256, y + 256))

    def test_references_point_at_the_tile(self):
        """[向き][y][x] が指すセルは、その升の絵で、空でない（空のセルを指すと、その升は建たず穴になる）。"""
        t = yaml.safe_load(read(path_of("hangar_3x3", ".yaml")))
        bay = yaml.safe_load(read(path_of("hangar_3x3_bay", ".yaml")))
        for part, image in enumerate(("backimage", "frontimage")):
            for layout in range(4):
                for y, row in t[image][layout].items():
                    for x, v in row.items():
                        got = self.cell("hangar_3x3", v[0][0])
                        self.assertEqual(got.tobytes(), large.wide_tile(layout, x, y)[part].tobytes(), (image, layout, x, y))
                        self.assertGreater(drawn(got), 0, (image, layout, x, y))
                # 車庫の向き L は、建物の向き L の口の升
                got = self.cell("hangar_3x3_bay", bay[image][layout][0][0][0][0])
                self.assertEqual(got.tobytes(), large.wide_tile(layout, *large.WIDE_MOUTH[layout])[part].tobytes(), (image, layout))

    def test_only_the_mouth_wall_is_open(self):
        """開いているのは口の側の壁の口の升だけ。手前の壁と屋根は前の絵（飛行機の上）、奥の壁は後ろの絵。"""
        # 側: (絵（0 後ろ・1 前）, その側の辺の升, 壁の面の真ん中の低い点（5m）)
        faces = {"s": (1, lambda i: (i, 2), (0.5, 1.0)), "e": (1, lambda i: (2, i), (1.0, 0.5)),
                 "n": (0, lambda i: (i, 0), (0.5, 0.0)), "w": (0, lambda i: (0, i), (0.0, 0.5))}
        for layout, side in enumerate(large.SIDES):
            for face, (part, tile, (u, v)) in faces.items():
                for i in range(3):
                    x, y = tile(i)
                    point = tuple(int(c) for c in large.db.P(u, v, 5.0))
                    # この点は舗装の菱形にも屋根にも掛からないので、壁が無ければ透明色
                    opened = large.wide_tile(layout, x, y)[part].getpixel(point) == large.CLEAR
                    self.assertEqual(opened, face == side and (x, y) == large.WIDE_MOUTH[layout], (side, face, i))
            for x in range(3):
                for y in range(3):
                    roof = tuple(int(c) for c in large.db.P(0.45, 0.45, large.HANGAR_H))
                    self.assertNotEqual(large.wide_tile(layout, x, y)[1].getpixel(roof), large.CLEAR, (side, x, y))

    def test_mouth_is_empty_and_in_the_middle_of_its_side(self):
        t = yaml.safe_load(read(path_of("hangar_3x3", ".yaml")))
        self.assertEqual((t["type"], t["waytype"], str(t["dims"]), t["needs_ground"]), ("extension", "air", "3,3,4", 1))
        for image in ("backimage", "frontimage"):
            for layout in range(4):
                have = {(x, y) for y, row in t[image][layout].items() for x in row}
                self.assertEqual(have, {(x, y) for x in range(3) for y in range(3)} - {large.WIDE_MOUTH[layout]}, (image, layout))
        # 向き 0〜3 = 口が南・東・北・西
        self.assertEqual(large.WIDE_MOUTH, [(1, 2), (2, 1), (1, 0), (0, 1)])

    def test_mouth_follows_map_rotation(self):
        """本体は地図を回すと、向き L を (L+3)%4、升 (x, y) を (2-y, x) に移す（obj/gebaeude.cc の rotate90）。"""
        for layout, (x, y) in enumerate(large.WIDE_MOUTH):
            self.assertEqual((2 - y, x), large.WIDE_MOUTH[(layout + 3) % 4], layout)

    def test_bay_is_a_depot_with_four_layouts(self):
        t = yaml.safe_load(read(path_of("hangar_3x3_bay", ".yaml")))
        self.assertEqual((t["type"], t["waytype"], str(t["dims"])), ("depot", "air", "1,1,4"))
        self.assertEqual(list(t["frontimage"]), [0, 1, 2, 3])


class LargeListedTest(unittest.TestCase):
    def test_docs_and_names(self):
        rows = {}
        for line in read(ROOT, "docs", "airport.md").splitlines():
            m = re.match(r"\|\s*`(pak256_\w+)`\s*\|", line)
            if m:
                rows[m.group(1)] = [c.strip() for c in line.strip("|").split("|")]
        ja, en = read(ROOT, "text", "ja.tab").splitlines(), read(ROOT, "text", "en.tab").splitlines()
        for key, o in list(large.WAYS.items()) + list(large.BUILDINGS.items()) + list(large.STOPS.items()):
            self.assertIn(o["name"], rows, key)
            self.assertIn(o["name"], ja, key)
            self.assertIn(o["name"], en, key)
        for name in large.WIDE_NAMES.values():
            self.assertIn(name, rows)
            self.assertIn(name, ja)
            self.assertIn(name, en)
        for key, o in large.WAYS.items():
            want = [str(o["dat"][k]) for k in ("cost", "maintenance", "topspeed", "max_weight", "intro_year")]
            self.assertEqual(rows[o["name"]][4:9], want, key)


if __name__ == "__main__":
    unittest.main()
