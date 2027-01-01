"""大型の空港の物（3 升幅の滑走路・誘導路と路肩、滑走路の端の飾り、大型の駐機場、3×3 の格納庫）の表・絵の検査（docs/airport.md・#523・#524・#564）。
駐機場と 3×3 の格納庫の絵は Blender で描くので（#901）、描き直さずに、コミットした絵を見る。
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
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import test_air as small  # noqa: E402（セルの切り出し・表の参照・モデルの値を読む部品）
N, E, S, W = large.N, large.E, large.S, large.W

# 描く関数は引数だけで絵が決まる。同じ絵を検査ごとに描き直さず使い回す（返る絵は読むだけにする）。
way_sheet = functools.lru_cache(maxsize=None)(large.way_sheet)
building_sheet = functools.lru_cache(maxsize=None)(large.building_sheet)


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
    def test_road_greys_do_not_turn_pink_in_16_bit(self):
        """塗って描く道の灰色は、本体の 8 段きざみで赤と緑が同じ段になる（違うと赤紫か黄緑に寄る。#925）。"""
        da = large.da
        for name, (r, g, _) in (("SHOULDER", large.SHOULDER), ("ASPHALT", large.ASPHALT), ("CONCRETE", large.CONCRETE),
                                ("JOINT", large.JOINT), ("small ASPHALT", da.ASPHALT), ("ASPHALT_TAXI", da.ASPHALT_TAXI)):
            self.assertEqual(r >> 3, g >> 3, name)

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
            styp = 1 if o["kind"] in ("runway", "rwcross") else 0
            self.assertEqual((t["obj"], t["name"], t["waytype"], t["system_type"]), ("way", o["name"], "air", styp), key)
            self.assertEqual(list(t["image"]), large.RIBI)
            self.assertIn("cursor", t)
            # 大型の道は icon を持たず大型の欄の行で出す。エプロンは上の欄に残る（#1780）
            self.assertEqual("icon" in t, large.is_apron(key), key)

    def test_speed_order(self):
        """滑走路 > 誘導路 > 滑走路の路肩 > 誘導線付きのエプロン > エプロン > 誘導路の路肩。道を引いた先の速い道が残るので、この順で分かれ目が作れる。"""
        speed = {}
        for o in large.WAYS.values():
            speed.setdefault(o["kind"], set()).add(o["dat"]["topspeed"])
        self.assertTrue(all(len(s) == 1 for s in speed.values()), speed)
        s = {k: v.pop() for k, v in speed.items()}
        # 交差の 2 物は、同じ組の物より 1 だけ遅い（AI が中央の物を選ばない・隅へ引いても路肩の升が残る。#1691）
        self.assertEqual((s["rwcross"], s["rwcorner"]), (s["runway"] - 1, s["rwsh"] - 1))
        self.assertGreater(s["rwcorner"], s["apron_line"])
        self.assertGreater(s["runway"], s["taxiway"])
        self.assertGreater(s["taxiway"], s["rwsh"])
        self.assertGreater(s["rwsh"], s["apron_line"])
        self.assertGreater(s["apron_line"], s["apron"])
        self.assertGreater(s["apron"], s["txsh"])

    def test_runway_shoulder_across_its_axis_is_the_shoulder_turned_clockwise(self):
        """物の向きと違う向きの升（一直線・端・口の隅）は、時計回りに 90 度回した位置の路肩と同じ絵（#1493）。"""
        cycle = ("runway_shoulder_ew_n", "runway_shoulder_ns_e", "runway_shoulder_ew_s", "runway_shoulder_ns_w")
        for i, key in enumerate(cycle):
            turned = cycle[(i + 1) % 4]
            across = (N, S, N | S) if large.WAYS[key]["axis"] == "ew" else (E, W, E | W)
            out = large.OPP[large.inner_side(large.WAYS[key]["side"], large.WAYS[key]["axis"] == "ns")]
            nxt = large.CLOCKWISE[out]
            across += (nxt | large.CLOCKWISE[nxt],)  # 90 度回すと初めて出る隅
            for r in across:
                for season, (mine, theirs) in enumerate(zip(large.way_tiles(key, r), large.way_tiles(turned, r))):
                    with self.subTest(key=key, r=r, season=season):
                        self.assertIsNone(ImageChops.difference(mine, theirs).getbbox())

    def test_ai_picks_the_small_airport(self):
        """旅客の AI は weg_search で、誘導路を「25 以下で 25 に一番近い system_type 0」、滑走路を「250 以下で一番速い system_type 1」と
        して選ぶ。icon の無い道は飛ばすので、大型の物は選ばれず、小型の誘導路と滑走路になる（#1780。誘導路は 25）。"""
        tables = [yaml.safe_load(large.da.way_table(k)) for k in large.da.WAYS]
        tables += [yaml.safe_load(large.way_table(k)) for k in large.WAYS]
        for year in (1931, 2000):
            def pick(system_type, limit):
                ok = [(t["topspeed"], t["name"]) for t in tables
                      if t["system_type"] == system_type and "icon" in t and t["intro_year"] <= year and t["topspeed"] <= limit]
                best = max(ok)
                self.assertEqual(sum(1 for w in ok if w[0] == best[0]), 1, (year, ok))
                return best[1]
            self.assertEqual((pick(0, 25), pick(1, 250)), ("pak256_taxiway", "pak256_runway"), year)

    def test_crossing_has_no_yellow_and_both_dashed_lines(self):
        """交差の中央は黄色の線が無く、十字は両方の破線が中央で交わる。丁字の分かれる側は中央の手前で止まる。直線と端の升は大型の滑走路と同じ（#1691・#1779）。"""
        grid = [(i + 0.5) / 120 for i in range(120)]
        for r in range(16):
            colours = {large.way_colour("runway_large_crossing", r, u, v) for u in grid for v in grid}
            self.assertNotIn(large.YELLOW, colours, r)

        def dashes(r, axis):
            """中心線の上の白い範囲（升の端からの位置）を返す。axis は 0 が東西の線、1 が南北の線。"""
            at = [(t, 0.5) if axis == 0 else (0.5, t) for t in grid]
            return [t for t, (u, v) in zip(grid, at) if large.way_colour("runway_large_crossing", r, u, v) == large.WHITE]

        def inside(ts, spans):
            return [t for t in grid if any(a <= t < b for a, b in spans)] == ts

        cross = ((0, 1 / 4), (5 / 12, 7 / 12), (3 / 4, 5 / 6))
        for axis in (0, 1):
            self.assertTrue(inside(dashes(N | E | S | W, axis), cross), axis)
        through = ((0, 1 / 6), (1 / 3, 1 / 2), (2 / 3, 5 / 6))
        # 分かれる側を調べる線（中心の 0.5）は、通る側の破線 [1/3, 1/2) のすぐ外の空きなので、通る側の白は混ざらない
        for r, axis, spans in ((N | E | S, 1, through), (N | E | S, 0, ((2 / 3, 5 / 6),)),
                               (N | W | S, 0, ((0, 1 / 6),)), (N | W | S, 1, through),
                               (E | N | W, 0, through), (E | N | W, 1, ((0, 1 / 6),)), (E | S | W, 1, ((2 / 3, 5 / 6),))):
            self.assertTrue(inside(dashes(r, axis), spans), (r, axis))
        for r in (N, S, N | S, E | W):
            for u in grid:
                for v in grid:
                    self.assertEqual(large.way_colour("runway_large_crossing", r, u, v), large.way_colour("runway_large", r, u, v))

    def test_crossing_corner_keeps_shoulder_off_both_runways(self):
        """交差の四隅は、どちらの辺も滑走路の舗装の幅の中に路肩の色が無い（#1691）。"""
        grid = [(i + 0.5) / 100 for i in range(100)]
        for r in (N | E, E | S, S | W, W | N):
            a_ = large.arms(r)
            for u in grid:
                for v in grid:
                    near = min(large.dist_from(large.OPP[b], u, v) for b in a_)
                    if near < large.RW_IN:
                        self.assertIn(large.way_colour("runway_shoulder_corner", r, u, v), (large.ASPHALT, large.WHITE), (r, u, v))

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

    def test_taxiway_dead_end_is_square(self):
        """行き止まりは升の全面（四隅の近くも舗装。丸い端に戻さない。#1161）。"""
        for ribi in (large.N, large.E, large.S, large.W):
            for u in (0.02, 0.98):
                for v in (0.02, 0.98):
                    self.assertEqual(large.taxiway_colour(ribi, u, v), large.ASPHALT, (ribi, u, v))

    def test_apron_line_follows_the_large_taxiway(self):
        """誘導線付きのエプロンの線は、大型の誘導路と同じ画素。線の無い所はエプロンと同じ舗装（#562）。"""
        for r in range(16):
            sheet = self.way_cell_colours(r)
            self.assertEqual(any(small.is_line(c) for c in sheet), bool(r), r)  # つながる升には線がある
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

    def test_front_lamps(self):
        """夜に点く灯の front は、生成の絵と同じで、表の指す先に絵があり、4 つの向きと雪の全部に灯がある（#964）。"""
        for key, o in large.BUILDINGS.items():
            t = yaml.safe_load(read(path_of(key, ".yaml")))
            with Image.open(path_of(key, "_front.png")) as im:
                front = im.convert("RGBA")
            self.assertEqual(front.tobytes(), large.front_sheet(key).tobytes(), key)
            self.assertEqual(list(t["frontimage"]), [0, 1, 2, 3], key)
            rows = max(h for _, h, _ in large._frames(o["width"], o["length"]))
            for rot, layout in t["frontimage"].items():
                for season in (0, 1):
                    lit = 0
                    for y, line in layout.items():
                        for x, cell in line.items():
                            name, r, c = cell[0][0][season].split(".")
                            self.assertEqual(name, f"{key}_front", (key, rot))
                            self.assertEqual(int(r), y + season * (rows + 1), (key, rot))
                            box = (int(c) * 256, int(r) * 256, int(c) * 256 + 256, int(r) * 256 + 256)
                            self.assertTrue(box[2] <= front.width and box[3] <= front.height, (key, rot, cell))
                            lit += sum(1 for a in front.crop(box).getchannel("A").tobytes() if a)
                    self.assertGreater(lit, 0, (key, rot, season))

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


def menu_icon_cells(key):
    """大型の欄の行の絵に使う升（表は icon を持たない。draw_gui.OBJECT_ICONS。#1780）。"""
    return [(row, 0) for path, row in small.draw_gui.OBJECT_ICONS.values() if os.path.basename(path) == key + ".png"]


def drawn(im):
    return sum(n for n, c in im.getcolors(1 << 24) if c != large.CLEAR)


@functools.lru_cache(maxsize=None)
def picture(key):
    with Image.open(os.path.join(OBJ, "airport", large.FOLDER.get(key, key), key + ".png")) as im:   # 1 升の格納庫は draw_airport.py の物
        im = im.convert("RGBA")   # 夜の灯りのある物は、透明が α 0
    out = Image.new("RGB", im.size, large.CLEAR)
    out.paste(im.convert("RGB"), mask=im.getchannel("A").point(lambda a: 255 if a else 0))
    return out


def mean(colours):
    return tuple(sum(c[i] for c in colours) / len(colours) for i in range(3))


def company_pixels(im):
    n = [0, 0]
    for c, (r, g, b) in im.getcolors(1 << 24):
        n[0] += c * ((r << 16 | g << 8 | b) in small.PLAYER1)
        n[1] += c * ((r << 16 | g << 8 | b) in small.PLAYER2)
    return n


def whiter_pixels(summer, winter):
    """夏より雪の絵がはっきり白くなった画素の数。"""
    a, b = summer.load(), winter.load()
    return sum(1 for y in range(summer.height) for x in range(summer.width)
               if large.CLEAR not in (a[x, y], b[x, y]) and min(b[x, y]) > 195 and min(b[x, y]) - min(a[x, y]) > 20)


def glow_pixels(img, colors=frozenset({0x57656F, 0x4D4D4D})):
    """不透明の光る色（既定は、夜に暖色になる窓）の画素の数。"""
    return sum(n for n, c in img.convert("RGBA").getcolors(1 << 24) if c[3] == 255 and c[0] << 16 | c[1] << 8 | c[2] in colors)


STANDS = ("air_stop_large", "air_stop_large_busy")   # 大型の駐機場と、部品入りの別の種類（#1258）


class LargeStopTest(unittest.TestCase):
    def test_busy_stand_has_the_same_values(self):
        """部品入りは、名前・コメント・絵の参照のほか、大型の駐機場と同じ（登場はどちらも 1960 年。#1258・#1646）。"""
        base, busy = (yaml.safe_load(read(path_of(k, ".yaml"))) for k in STANDS)
        self.assertEqual((base["intro_year"], busy["intro_year"], busy["name"]), (1960, 1960, "pak256_airport_large_busy"))
        skip = {"name", "intro_year", "icon", "cursor", "backimage"}
        self.assertEqual({k: v for k, v in busy.items() if k not in skip}, {k: v for k, v in base.items() if k not in skip})

    def test_yaml_is_what_the_script_writes(self):
        for key in large.STOPS:
            self.assertEqual(read(path_of(key, ".yaml")), large.stop_table(key), key)

    def test_table(self):
        for key, o in large.STOPS.items():
            t = yaml.safe_load(read(path_of(key, ".yaml")))
            self.assertEqual((t["obj"], t["name"], t["type"], t["waytype"], str(t["dims"])),
                             ("building", o["name"], "stop", "air", "1,1,4"), key)
            self.assertEqual(list(t["backimage"]), [0, 1, 2, 3])
            self.assertNotIn("frontimage", t, key)  # 停留所は後ろの絵だけ
            self.assertNotIn("cell_size", t, key)   # 256 のセル
            for layout in t["backimage"].values():
                small.check_seasons(self, layout)
            self.assertEqual(picture(key).size, (256 * 4, 256 * 5), key)
            small.check_references(self, key, t, picture(key), menu_icon_cells(key))

    def test_night_lights(self):
        """夜の灯りは、駅（tools/test_air.py）と同じ形で、4 つの向きと雪の全部にある。照明塔の灯具は、後ろの絵の置き換え（#964）。"""
        for stop in STANDS:
            t = yaml.safe_load(read(path_of(stop, ".yaml")))
            self.assertEqual(t["height_clearance"], 2)   # 本体の決め方（一番上の行の高さ 32px ごとに 1 段）で、昼の絵から出る値
            with Image.open(path_of(stop, ".png")) as im:
                sheet = im.convert("RGBA")
            tops = [small.cell_of(sheet.getchannel("A"), row, i).getbbox()[1] for row in (0, 1) for i in range(4)]
            self.assertEqual(t["height_clearance"], max(0, 128 - min(tops)) // 32)
            for i, layout in t["backimage"].items():
                self.assertEqual(layout[0][0][1][0], {s: f"{stop}.{4 if s == 1 else 3}.{i},0,256" for s in range(2)})
                for row in (0, 1):
                    under, light = (list(small.cell_of(sheet.getchannel("A"), r, i).tobytes()) for r in (row, row + 3))
                    self.assertGreater(sum(1 for a in light if a), 60, (i, row))
                    self.assertFalse([1 for a, b in zip(under, light) if b and a != 255], (i, row))
                    self.assertGreater(glow_pixels(small.cell_of(sheet, row, i), {0xC9C9C9}), 20, (i, row))

    def test_winter_stand(self):
        """雪の行は、夏の行より白い所がある。"""
        for stop in STANDS:
            for layout in range(4):
                sheet = picture(stop)
                n = whiter_pixels(small.cell_of(sheet, 0, layout), small.cell_of(sheet, 1, layout))
                self.assertGreater(n, 300, layout)

    def test_stand_stays_in_the_tile(self):
        """停留所の絵は自分の升の中（周りの升へはみ出すと、帯の境目で切れる。#501）。
        升の手前の 2 辺より下に画素が無く、舗装は升の菱形をちょうど埋める（空の画素も、外の画素も無い）。"""
        for stop in STANDS:
            for row in (0, 1):
                for layout in range(4):
                    px = small.cell_of(picture(stop), row, layout).load()
                    for y in range(256):
                        for x in range(256):
                            u, v = small.tile_uv(x, y)
                            if 0.01 <= u <= 0.99 and 0.01 <= v <= 0.99:
                                self.assertNotEqual(px[x, y], large.CLEAR, (row, layout, x, y))
                            elif u > 1.01 or v > 1.01:
                                self.assertEqual(px[x, y], large.CLEAR, (row, layout, x, y))

    def test_paving_joins_the_apron_without_a_seam(self):
        """升の手前の 2 辺に沿う舗装の色が、周りのエプロン（CONCRETE）と同じ（夏と雪。雪の絵でも舗装は除雪した色。#901）。"""
        for stop in STANDS:
            for row in (0, 1):
                for layout in range(4):
                    px = small.cell_of(picture(stop), row, layout).load()
                    for edge_u in (True, False):
                        got = []
                        for i in range(8, 93):
                            t = i / 100
                            u, v = (0.985, t) if edge_u else (t, 0.985)
                            c = px[small.point(u, v)]
                            if large.apron_colour(u, v) == large.CONCRETE and min(abs(t * 3 % 1), abs(1 - t * 3 % 1)) > 0.06 and not small.is_line(c):
                                got.append(c)
                        self.assertGreater(len(got), 40)
                        for m, w in zip(mean(got), large.CONCRETE):
                            self.assertAlmostEqual(m, w, delta=4, msg=(row, layout, edge_u))

    def test_stop_mark_is_at_the_centre(self):
        """胴の真ん中が止まる所の印は、どの向きでも升の中央にあり、誘導の線はそこで終わる（#1221）。"""
        for stop in STANDS:
            self.assertEqual(small.model_value("air_stop_large", "REF"), large.REF_ALONG)
            self.assertEqual(large.REF_ALONG, 0.5)
            for row in (0, 1):
                for layout, side in enumerate(large.SIDES):
                    px = small.cell_of(picture(stop), row, layout).load()
                    at = lambda along, across: px[small.point(*large.da.from_open(side, along, across))]
                    self.assertTrue(small.is_line(at(0.5, 0.60)), (row, side))
                    self.assertFalse(small.is_line(at(0.97, 0.60)), (row, side))
                    self.assertTrue(small.is_line(at(0.2, 0.5)) and small.is_line(at(0.4, 0.5)), (row, side))
                    self.assertFalse(small.is_line(at(0.75, 0.5)), (row, side))

    def test_company_colours(self):
        for stop in STANDS:
            for row in (0, 1):
                for layout in range(4):
                    one, two = company_pixels(small.cell_of(picture(stop), row, layout))
                    self.assertGreater(one, 200, (row, layout))
                    self.assertGreater(two, 60, (row, layout))
            self.assertTrue(all(company_pixels(small.cell_of(picture(stop), 2, 0))))   # 道具の絵にも両方ある（#1162）


class HangarLightTest(unittest.TestCase):
    def test_front_windows_glow_without_a_second_layer(self):
        """格納庫の夜の窓は、前の絵の画素を不透明の光る色に置き換える（半透明を重ねると、前を通る機体に透ける。#964）。
        4 つの向きと雪の全部にあり、道具の絵には無い。後ろの絵（機体の下）にあるのは、口が手前を向く向き 0・1 の作業灯だけ（#1692）。"""
        depot, wide = picture("air_depot"), picture("hangar_3x3")
        for layout in range(4):
            self.assertEqual(glow_pixels(small.cell_of(depot, 0, layout)), 0)
            for row in (1, 3):
                self.assertGreater(glow_pixels(small.cell_of(depot, row, layout)), 40, (row, layout))
            cells = lambda top: sum(glow_pixels(small.cell_of(wide, top + y, layout * 3 + x)) for y in range(3) for x in range(3))
            if layout < 2:
                self.assertGreater(cells(0), 0, layout)
            else:
                self.assertEqual(cells(0), 0, layout)
            for top in (3, 7):
                self.assertGreater(cells(top), 200, (top, layout))
        self.assertEqual(glow_pixels(small.cell_of(depot, 2, 0)) + glow_pixels(small.cell_of(wide, 6, 0)), 0)


class HangarWideTest(unittest.TestCase):
    """3×3 の格納庫（付属の建物と口の升の車庫。#564）。"""

    def tables(self):
        return {k: yaml.safe_load(read(path_of(k, ".yaml"))) for k in ("hangar_3x3", "hangar_3x3_bay")}

    def test_files_are_what_the_script_writes(self):
        for key, table, size in (("hangar_3x3", large.wide_table, (12, 13)), ("hangar_3x3_bay", large.bay_table, (4, 5))):
            self.assertEqual(read(path_of(key, ".yaml")), table(), key)
            self.assertEqual(picture(key).size, (size[0] * 256, size[1] * 256), key)

    def test_height_clearance_is_from_the_ground_back_pictures(self):
        """空ける段数は、後ろの絵の高さ 0 の上端から本体の式で出る値（床の光の高さ 1 の絵を足しても変えない。#1463・#1692）。"""
        for key, t in self.tables().items():
            sheet = picture(key)
            tops = []
            def walk(v):
                if isinstance(v, str):
                    name, row, col = v.split(".")
                    box = small.cell_of(sheet, int(row), int(col))
                    ys = [y for y in range(256) if any(box.getpixel((x, y)) != large.CLEAR for x in range(256))]
                    tops.append(ys[0])
                else:
                    for k in v.values():
                        walk(k)
            for layout in t["backimage"].values():
                for y in layout.values():
                    for x in y.values():
                        walk(x[0])
            self.assertEqual(t["height_clearance"], max(0, 128 - min(tops)) // 32, key)

    def test_work_lamps_in_both_mouth_facing_directions(self):
        """口の中の作業灯（#1692）は、建物と口の升の車庫の両方の後ろの絵にあり、床の光は自分の升の絵の上だけにある。"""
        with Image.open(path_of("hangar_3x3_bay", ".png")) as im:
            bay = im.convert("RGBA")
        with Image.open(path_of("hangar_3x3", ".png")) as im:
            wide = im.convert("RGBA")
        for layout in (0, 1):
            self.assertGreater(glow_pixels(small.cell_of(picture("hangar_3x3_bay"), 0, layout)), 0, layout)
        for sheet, rows, base in ((bay, (4,), lambda r: 0), (wide, (10, 11, 12), lambda r: r - 10)):
            a = sheet.getchannel("A")
            for row in rows:
                for col in range(sheet.width // 256):
                    light = a.crop((col * 256, row * 256, (col + 1) * 256, (row + 1) * 256))
                    under = a.crop((col * 256, base(row) * 256, (col + 1) * 256, (base(row) + 1) * 256))
                    out = sum(1 for p, q in zip(light.tobytes(), under.tobytes()) if p and not q)
                    self.assertEqual(out, 0, (row, col))

    def test_references_point_at_drawn_cells(self):
        """[向き][y][x] が指すセルは空でなく（空のセルを指すと、その升は建たず穴になる）、指されないセルは空。季節は 2 枚。"""
        for key, t in self.tables().items():
            small.check_references(self, key, t, picture(key), menu_icon_cells(key))
            for part in ("backimage", "frontimage"):
                self.assertEqual(list(t[part]), [0, 1, 2, 3])
                for layout in t[part].values():
                    small.check_seasons(self, layout)

    def tile(self, part, layout, x, y, season=0):
        """組んだ 3×3 の (x, y) の升の絵。口の升は車庫の物から取る。"""
        t = self.tables_cache()
        if (x, y) == large.WIDE_MOUTH[layout]:
            ref = t["hangar_3x3_bay"][part][layout][0][0][0][0][season]
        else:
            ref = t["hangar_3x3"][part][layout][y][x][0][0][season]
        name, row, col = ref.split(".")
        return small.cell_of(picture(name), int(row), int(col))

    @functools.lru_cache(maxsize=None)
    def tables_cache(self):
        return self.tables()

    def whole(self, part, layout, season=0):
        """升を元の位置に戻した 1 枚。升どうしの画素は重ならない（1 枚の絵から切ったので）。"""
        out = Image.new("RGB", (768, 576), large.CLEAR)
        for y in range(3):
            for x in range(3):
                im = self.tile(part, layout, x, y, season)
                pos = (256 + (x - y) * 128, (x + y) * 64 + 64)
                mask = ImageChops.difference(im, Image.new("RGB", im.size, large.CLEAR)).convert("L", matrix=(1, 1, 1, 0)).point(lambda p: 255 if p else 0)
                old = ImageChops.difference(out.crop((*pos, pos[0] + 256, pos[1] + 256)), Image.new("RGB", im.size, large.CLEAR))
                old = old.convert("L", matrix=(1, 1, 1, 0)).point(lambda p: 255 if p else 0)
                self.assertIsNone(ImageChops.multiply(mask, old).getbbox(), (part, layout, x, y))
                out.paste(im, pos, mask)
        return out

    def site(self, x, y, z=0.0):
        """敷地の座標（m。真ん中が原点）の、whole の画素。"""
        return round(384 + (x - y) * 128 / small.M), round(384 + (x + y) * 64 / small.M - z * small.Z)

    def turned(self, side, along, across, z):
        """口の側へ along m・それに直交して across m の点の画素。"""
        return self.site(*{"s": (across, along), "e": (along, across), "n": (across, -along), "w": (-along, across)}[side], z)

    def test_only_the_mouth_is_open(self):
        """前の絵（飛行機の上）で開いているのは、手前を向いた口だけ。口の位置と幅（1 升）は変えない。
        口の両脇の壁・屋根・奥を向く口の側は、前の絵が隠す。口の中は後ろの絵（飛行機の下）が埋める。"""
        yf, mw, hm = (small.model_value("hangar_3x3", k) for k in ("W", "MW", "HM"))
        self.assertEqual((mw, hm), (13.2, 17.0))
        for season in (0, 1):
            for layout, side in enumerate(large.SIDES):
                front, back = self.whole("frontimage", layout, season), self.whole("backimage", layout, season)
                near = side in ("s", "e")
                for across in range(-12, 13, 3):
                    for z in (1.5, 5.0, 9.0, 13.0, 16.0):
                        p = self.turned(side, yf, across, z)
                        self.assertEqual(front.getpixel(p) == large.CLEAR, near, (season, side, across, z))
                        if near:
                            self.assertNotEqual(back.getpixel(p), large.CLEAR, (season, side, across, z))
                for across in (-34, -28, -20, -15, 15, 20, 28, 34):
                    for z in (2.0, 5.0, 8.0):
                        self.assertNotEqual(front.getpixel(self.turned(side, yf, across, z)), large.CLEAR, (season, side, across, z))
                for x in range(-36, 37, 6):
                    for y in range(-36, 37, 6):
                        # 屋根の面（弧の高さ）の点は、どの升でも前の絵が覆う
                        a = x if side in ("s", "n") else y
                        zs, rise = small.model_value("hangar_3x3", "ZS"), small.model_value("hangar_3x3", "RISE")
                        z = zs + rise * (1 - (a / yf) ** 2) ** 0.5
                        self.assertNotEqual(front.getpixel(self.site(x, y, z)), large.CLEAR, (season, side, x, y))

    def test_far_jamb_is_behind_the_aircraft(self):
        """口が手前の向きでは、口の奥側の縦枠は後ろの絵で、前の絵はそこを抜く（前の絵だと翼の手前に描かれる。#901）。手前側は前の絵。"""
        yf, mw = (small.model_value("hangar_3x3", k) for k in ("W", "MW"))
        for season in (0, 1):
            for layout, side in enumerate(large.SIDES[:2]):
                front, back = self.whole("frontimage", layout, season), self.whole("backimage", layout, season)
                for z in (2.0, 6.0, 10.0, 14.0):
                    far = self.turned(side, yf, -(mw + 0.35), z)
                    self.assertEqual(front.getpixel(far), large.CLEAR, (season, side, z))
                    self.assertNotEqual(back.getpixel(far), large.CLEAR, (season, side, z))
                    self.assertNotEqual(front.getpixel(self.turned(side, yf, mw + 0.35, z)), large.CLEAR, (season, side, z))

    def test_back_shows_only_the_ground_and_the_mouth(self):
        """後ろの絵が前の絵の外に見えるのは、地面と、手前を向いた口の中だけ（ほかに見えると、飛行機が壁や屋根の上に描かれる）。"""
        yf, mw, hm = (small.model_value("hangar_3x3", k) for k in ("W", "MW", "HM"))
        for season in (0, 1):
            for layout, side in enumerate(large.SIDES):
                front, back = self.whole("frontimage", layout, season).load(), self.whole("backimage", layout, season).load()
                for y in range(576):
                    for x in range(768):
                        if back[x, y] == large.CLEAR or front[x, y] != large.CLEAR:
                            continue
                        a, b = (x + 0.5 - 384) * small.M / 128, (y + 0.5 - 384) * small.M / 64
                        if max(abs(a + b), abs(b - a)) / 2 <= 39.6 + 0.4:
                            continue
                        self.assertIn(side, ("s", "e"), (season, layout, x, y))
                        across = yf + a if side == "s" else yf - a
                        z = (384 + (yf + across) * 64 / small.M - (y + 0.5)) / small.Z
                        self.assertTrue(abs(across) <= mw + 0.4 and z <= hm + 0.4, (season, layout, x, y, across, z))

    def test_company_colours(self):
        """会社の色1 と色2 が、4 つの向きと雪のどれでも見える（口が奥を向く向きは、奥の妻の帯と看板。#901）。道具の絵にもある（#1162）。"""
        for season in (0, 1):
            for layout in range(4):
                one, two = company_pixels(self.whole("frontimage", layout, season))
                self.assertGreater(one, 3000, (season, layout))
                self.assertGreater(two, 150, (season, layout))
        self.assertGreater(company_pixels(small.cell_of(picture("hangar_3x3"), 6, 0))[0], 0)   # 看板（色2）は、アイコンでは画面の 1px に届かない
        self.assertGreater(company_pixels(small.cell_of(picture("hangar_3x3_bay"), 2, 0))[0], 0)

    def test_winter_roof(self):
        """雪の絵は、屋根が夏より白い。"""
        for layout in range(4):
            a, b = self.whole("frontimage", layout, 0).load(), self.whole("frontimage", layout, 1).load()
            n = sum(1 for y in range(576) for x in range(768) if large.CLEAR not in (a[x, y], b[x, y]) and min(b[x, y]) > 195 and min(b[x, y]) - min(a[x, y]) > 20)
            self.assertGreater(n, 30000, layout)

    def test_winter_bay(self):
        """口の升の車庫の雪の絵も、屋根が夏より白い（全体の合計だけでは、この升だけが夏に戻っても通る）。"""
        for layout in range(4):
            sheet = picture("hangar_3x3_bay")
            n = whiter_pixels(small.cell_of(sheet, 1, layout), small.cell_of(sheet, 3, layout))
            self.assertGreater(n, 6000, layout)

    def test_bay_icon_door_is_dark(self):
        """車庫の道具の絵（#590）は、口の中が暗い。建物の道具の絵と、そこで見分ける。ほかの所（屋根）は同じ。"""
        building = small.cell_of(picture("hangar_3x3"), 6, 0)
        bay = small.cell_of(picture("hangar_3x3_bay"), 2, 0)
        pa, pb = building.load(), bay.load()
        light = lambda c: sum(c) / 3
        darker = [(x, y) for y in range(192) for x in range(192) if light(pa[x, y]) - light(pb[x, y]) > 40]
        self.assertGreater(len(darker), 200)
        self.assertLess(sum(light(pb[p]) for p in darker) / len(darker), 70)
        # 暗いのは手前の左の壁（口は南）の口の 1 か所にまとまる
        self.assertLess(max(x for x, _ in darker) - min(x for x, _ in darker), 50)
        self.assertLess(max(x for x, _ in darker), 96)

    def test_large_mark_is_on_the_pixel_grid(self):
        """印「L」の札は、本体が 1/4 に縮めても線の太さが変わらない（単位と原点が 4 の倍数）。"""
        a = Image.new("RGB", (256, 256), large.da.ICON_BG)
        box = ImageChops.difference(a, large.large_mark(a)).convert("L").getbbox()
        self.assertIsNotNone(box)
        self.assertEqual([v % 4 for v in box], [0, 0, 0, 0])
        self.assertLessEqual(box[2], 192 - 8)
        self.assertLessEqual(box[3], 192 - 8)

    def test_large_mark_is_on_every_large_tool_icon(self):
        """大型空港の物の道具の絵（#640）は全部、右下に同じ印（暗い札に白い記号）が付く。印を描く前と後で札の画素が変わらないことで見る。"""
        def badged(icon):
            box = (144, 144, 180, 180)
            return icon.convert("RGB").crop(box).tobytes() == large.large_mark(icon.convert("RGB")).crop(box).tobytes()
        self.assertFalse(badged(Image.new("RGB", (256, 256), large.da.ICON_BG)))
        for key in large.WAYS:
            # エプロンは小型でも大型でも使うので印を付けない（#1780）
            self.assertEqual(badged(picture(key).crop((0, 256 * 4, 256, 256 * 5))), not large.is_apron(key), key)
        for key in large.BUILDINGS:
            sheet = picture(key)
            self.assertTrue(badged(small.cell_of(sheet, max(large.BUILDINGS[key]["length"], large.BUILDINGS[key]["width"]), 0)), key)
        for key, row in (("air_stop_large", 2), ("air_stop_large_busy", 2), ("hangar_3x3", 6), ("hangar_3x3_bay", 2)):
            self.assertTrue(badged(small.cell_of(picture(key), row, 0)), key)

    def test_mouth_is_empty_and_in_the_middle_of_its_side(self):
        t = self.tables()["hangar_3x3"]
        self.assertEqual((t["type"], t["waytype"], str(t["dims"]), t["needs_ground"]), ("extension", "air", "3,3,4", 1))
        self.assertNotIn("cell_size", t)   # 256 のセルに収める（#901）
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
        t = self.tables()["hangar_3x3_bay"]
        self.assertEqual((t["type"], t["waytype"], str(t["dims"])), ("depot", "air", "1,1,4"))
        self.assertEqual(list(t["frontimage"]), [0, 1, 2, 3])


class PavementEdgeTest(unittest.TestCase):
    """升の端まで塗る舗装の建物は、外側の下の 2 辺を 1 画素おきに空けない（空けると隣の歩道との間に芝が点線で見える。#1494）。"""

    def gaps(self, path, col, row, left=True, right=True):
        import shadow
        with Image.open(os.path.join(ROOT, "objects", "airport", path)) as im:
            a = im.crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256)).convert("RGBA")
        px = a.load()
        for y in range(256):
            for x in range(256):
                if px[x, y][:3] == large.CLEAR:
                    px[x, y] = (0, 0, 0, 0)
        g = shadow.edge_gaps(a)
        return int((g[:, :128].sum() if left else 0) + (g[:, 128:].sum() if right else 0))

    def test_single_tile_buildings(self):
        sheets = [f"{n}/{n}.png" for n in ("air_floodlight", "air_paving", "air_tower", "air_stop", "air_stop_no_tower", "air_stop_large", "air_stop_large_busy", "heliport_single", "air_depot")]
        sheets += ["terminal/air_terminal_wing.png", "terminal/air_terminal_pier.png", "terminal/air_terminal_plaza.png"]
        for path in sheets:
            with Image.open(os.path.join(ROOT, "objects", "airport", path)) as im:
                cols = im.width // 256
            for row in ((0,) if path.startswith("air_depot") else (0, 1)):
                for col in range(cols):
                    self.assertEqual(self.gaps(path, col, row), 0, (path, row, col))

    def test_hangar_outer_edges(self):
        for row in range(3):
            for col in range(12):
                x = col % 3
                if (x, row) == large.WIDE_MOUTH[col // 3]:
                    continue
                self.assertEqual(self.gaps("hangar_3x3/hangar_3x3.png", col, row, left=row == 2, right=x == 2), 0, (row, col))
        for col, (x, y) in enumerate(large.WIDE_MOUTH[c] for c in range(4)):
            self.assertEqual(self.gaps("hangar_3x3/hangar_3x3_bay.png", col, 0, left=y == 2, right=x == 2), 0, col)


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
