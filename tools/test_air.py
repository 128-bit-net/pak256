"""飛行機と空港の表・絵・ツールバーの検査（docs/airport.md・#155）。駅と格納庫の絵は Blender で描くので（#901）、描き直さずに、コミットした絵を見る。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import ast
import contextlib
import importlib.util
import io
import math
import os
import re
import sys
import tempfile
import unittest

import yaml
from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBJ = os.path.join(ROOT, "objects")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lights  # noqa: E402
import list_check  # noqa: E402
import vehicles as V  # noqa: E402
from specialcolors import PLAYER1, PLAYER2, SPECIAL  # noqa: E402
from vehicle_testlib import HEAD_LIGHT, NIGHT_LIGHTS, TAIL_LIGHT, assert_even_windows, lit_windows  # noqa: E402


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(OBJ, *path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


airport = load("draw_airport", "airport", "draw_airport.py")
airport_large = load("draw_airport_large", "airport", "draw_airport_large.py")
aircraft = load("draw_aircraft", "vehicle", "air", "draw_aircraft.py")
sign = load("draw_airport_sign", "airport", "draw_airport_sign.py")


sys.path.insert(0, os.path.join(ROOT, "objects", "gui"))
import draw_gui  # noqa: E402


def read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


def table(folder, key):
    return yaml.safe_load(read(OBJ, "airport", folder, key + ".yaml"))


def pixels_are_binary_and_not_special(case, img):
    """絵の色の種類ごとに、α が 0 か 255 で、見える画素が特別な色でないことを見る（画素を 1 つずつ見るのと同じ）。"""
    for _, (r, g, b, a) in img.getcolors(1 << 16) or img.getcolors(img.width * img.height):
        case.assertIn(a, (0, 255))
        if a:
            case.assertNotIn(r << 16 | g << 8 | b, SPECIAL - PLAYER1 - NIGHT_LIGHTS)   # 尾翼と帯は会社の色1（#822）。夜の灯りは AircraftLightTest が見る（#963）


def doc_rows():
    """docs/airport.md の表の行を {name: 欄の並び} にする。"""
    out = {}
    for line in read(ROOT, "docs", "airport.md").splitlines():
        m = re.match(r"\|\s*`(pak256_\w+)`\s*\|", line)
        if m:
            out[m.group(1)] = [c.strip() for c in line.strip("|").split("|")]
    return out


M = 26.4      # 1 升の m
Z = 5.94      # 高さ 1m の px


def model_value(model, name):
    """Blender のモデル（bpy が要るので読み込めない）の、モジュールの値を構文から読む。"""
    for node in ast.parse(read(OBJ, "airport", "blender", model + ".py")).body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == name:
                    return ast.literal_eval(node.value)
                if isinstance(t, ast.Tuple) and name in [e.id for e in t.elts]:
                    return ast.literal_eval(node.value)[[e.id for e in t.elts].index(name)]
    raise KeyError(name)


def cell_of(im, row, col):
    return im.crop((col * 256, row * 256, (col + 1) * 256, (row + 1) * 256))


def tile_uv(x, y):
    """セルの画素の、地面の上での升の座標 (u, v)。"""
    a, b = (x + 0.5 - 128) / 128, (y + 0.5 - 128) / 64
    return (b + a) / 2, (b - a) / 2


def point(u, v, z=0.0):
    """升の座標と高さ（m）の、セルの画素。"""
    return round(128 + (u - v) * 128), round(128 + (u + v) * 64 - z * Z)


def is_line(c):
    """舗装の黄色い線（影の中でも、青が弱い）。"""
    return c[2] < 0.55 * c[0] and c[1] > 0.6 * c[0]


def check_references(case, key, t, im, extra=()):
    """表が指すセルは全部空でなく、どこからも指されないセルは全部空（空のセルを指すと、その升が穴になる）。extra は表の外で使う升。"""
    used = set(extra)

    def walk(v):
        if isinstance(v, dict):
            for w in v.values():
                walk(w)
        else:
            name, row, col = str(v).replace("> ", "").split(",")[0].split(".")   # 「,x,y」は絵のずらし
            case.assertEqual(name, key)
            used.add((int(row), int(col)))
    for k in ("backimage", "frontimage", "icon"):
        walk(t.get(k, {}))
    for row in range(im.height // 256):
        for col in range(im.width // 256):
            empty = cell_of(im, row, col).getcolors(1 << 16) == [(256 * 256, airport.CLEAR)]
            case.assertEqual(not empty, (row, col) in used, (key, row, col))


def check_seasons(case, node):
    """絵の参照は、どれも季節 2 枚（0 = 夏、1 = 雪。雪の気候と雪線の上だけ。街の建物と同じ並び）。"""
    if all(isinstance(v, str) for v in node.values()):
        case.assertEqual(list(node), [0, 1])
        return
    for v in node.values():
        check_seasons(case, v)


class AirportTest(unittest.TestCase):
    def test_yaml_is_what_the_script_writes(self):
        for key in airport.WAYS:
            self.assertEqual(read(OBJ, "airport", key, key + ".yaml"), airport.way_table(key), key)
        for key in airport.BUILDINGS:
            self.assertEqual(read(OBJ, "airport", key, key + ".yaml"), airport.building_table(key), key)

    def test_ways(self):
        for key, styp in (("runway", 1), ("taxiway", 0)):
            t = table(key, key)
            self.assertEqual((t["obj"], t["waytype"], t["system_type"]), ("way", "air", styp))
            self.assertEqual(list(t["image"]), airport.RIBI)
            self.assertTrue(set(("icon", "cursor")) <= set(t))

    def test_heavy_drone_freight_has_a_stop(self):
        """大型の貨物ドローンが積めるよう、ヘリポートの乗り場は貨物を受ける（#1169）。"""
        for name in ("heliport_single",):
            with open(os.path.join(OBJ, "airport", name, name + ".yaml"), encoding="utf-8") as f:
                self.assertRegex(f.read(), r"(?m)^enables_ware: 1$", name)
        for name in ("air_stop", "air_stop_no_tower", "air_stop_large", "air_stop_large_busy"):   # 空港の停留所は貨物を受けない
            with open(os.path.join(OBJ, "airport", name, name + ".yaml"), encoding="utf-8") as f:
                self.assertNotIn("enables_ware", f.read(), name)

    def test_heliport_single_mark(self):
        """1 タイルの乗り場は、升の中央に白い輪・黄色い輪・H を持つ（#1197）。"""
        with Image.open(os.path.join(OBJ, "airport", "heliport_single", "heliport_single.png")) as im:
            sheet = im.convert("RGBA")
        def at(i, row, u, v):
            return sheet.getpixel((i * 256 + round(128 + (u - v) * 128), row * 256 + round(128 + (u + v) * 64)))[:3]
        white = sum(model_value("heliport_single", "WHITE")) / 2 / 26.4   # 升の一辺は 26.4m
        yellow = sum(model_value("heliport_single", "YELLOW")) / 2 / 26.4
        for i in range(2):   # 0 = 南北・1 = 東西
            for row in (0, 1):   # 夏・雪
                hits = {"white": 0, "yellow": 0}
                for k in range(32):
                    a = 2 * math.pi * k / 32
                    r, g, b = at(i, row, 0.5 + white * math.cos(a), 0.5 + white * math.sin(a))
                    hits["white"] += min(r, g, b) > 150
                    r, g, b = at(i, row, 0.5 + yellow * math.cos(a), 0.5 + yellow * math.sin(a))
                    hits["yellow"] += r > 140 and r - b > 50
                self.assertGreaterEqual(hits["white"], 28, (i, row, hits))   # 手前の小屋に少し隠れる
                self.assertGreaterEqual(hits["yellow"], 30, (i, row, hits))
                self.assertGreater(min(at(i, row, 0.5, 0.5)), 150, (i, row, "H の横棒"))
                # 手前の隣の升（南と東）へは何も出ない
                for y in range(192, 256):
                    for x in range(256):
                        u, v = ((y - 128) / 64 + (x - 128) / 128) / 2, ((y - 128) / 64 - (x - 128) / 128) / 2
                        if u > 1.03 or v > 1.03:
                            self.assertEqual(sheet.getpixel((i * 256 + x, row * 256 + y))[3], 0, (i, row, x, y))

    def test_airship_table_and_stop_offsets(self):
        """飛行船の表は描くスクリプトと同じで、停車の位置の補正は回転翼機と同じ値（#1713・#1715）。
        大型は sw・ne だけ補正を入れない（斜めの飛行の絵を寄せると、胴が画面の帯の境で切れる）。"""
        want = dict(pak256_airship=(512, 16, 20, 70, 1910, 1940, aircraft.ROTOR_STOP_OFFSET),
                    pak256_airship_large=(1024, 16, 70, 120, 1928, 1940,
                                          {**aircraft.ROTOR_STOP_OFFSET, "sw": (0, 0), "ne": (0, 0)}),
                    pak256_airship_cargo=(1024, 16, 80, 80, 2035, None, {**aircraft.ROTOR_STOP_OFFSET, "sw": (0, 0), "ne": (0, 0)}))
        self.assertEqual({s["name"] for s in aircraft.AIRSHIPS}, set(want))
        for spec in aircraft.AIRSHIPS:
            cell, *values, offsets = want[spec["name"]]
            text = read(OBJ, "vehicle", "air", spec["dir"], spec["stem"] + ".yaml")
            self.assertEqual(text, aircraft.yaml_text(spec))
            table = yaml.safe_load(text)
            self.assertEqual([table.get(k) for k in ("length", "payload", "speed", "intro_year", "retire_year")], values, spec["name"])
            if spec.get("loaded"):  # 積んだ絵は 1 行目で、空の絵と同じ位置合わせ
                full = {d: s.split(",") for d, s in table["freightimage"].items()}
                self.assertEqual({d: v[0].split(".")[1] for d, v in full.items()}, dict.fromkeys(offsets, "1"))
                self.assertEqual({d: tuple(int(x) + (cell - 256) // 2 for x in v[1:]) for d, v in full.items()}, offsets)
            base = (cell - 256) // 2
            off = {d: tuple(int(v) + base for v in s.split(",")[1:]) for d, s in table["emptyimage"].items()}
            self.assertEqual(off, offsets, spec["name"])

    def test_balloon_table_and_stop_offsets(self):
        """気球の表は描くスクリプトと同じで、停車の位置の補正は回転翼機と同じ値（#1714）。"""
        (spec,) = aircraft.BALLOONS
        text = read(OBJ, "vehicle", "air", spec["dir"], spec["stem"] + ".yaml")
        self.assertEqual(text, aircraft.yaml_text(spec))
        table = yaml.safe_load(text)
        self.assertEqual((table["length"], table["payload"], table["speed"], table["intro_year"], table.get("retire_year")),
                         (8, 4, 20, 1900, None))
        base = (512 - 256) // 2
        off = {d: tuple(int(v) + base for v in s.split(",")[1:]) for d, s in table["emptyimage"].items()}
        self.assertEqual(off, aircraft.ROTOR_STOP_OFFSET)

    def test_rotorcraft_stop_offsets(self):
        """回転翼機は、東向き・南向きの絵を後ろへ描いて停まる丸に合わせる（#1168。仮の対応）。飛行機の絵はずらさない。"""
        # ゲームの画面で丸の中に停まるのを確かめた値（docs/records/2026-12-25_heliport-center.md）
        want = dict(
            pak256_helicopter=dict(s=(72, -36), w=(10, 5), sw=(41, -16), se=(0, -36), n=(-10, 5), e=(-72, -36), ne=(-41, -16), nw=(0, 5)),
            pak256_cargo_drone=dict(s=(62, -31), w=(0, 0), sw=(31, -16), se=(0, -31), n=(0, 0), e=(-62, -31), ne=(-31, -16), nw=(0, 0)),
            pak256_cargo_drone_heavy=dict(s=(62, -31), w=(0, 0), sw=(31, -16), se=(0, -31), n=(0, 0), e=(-62, -31), ne=(-31, -16), nw=(0, 0)),
        )
        self.assertEqual(set(want), {s["name"] for s in aircraft.ROTORCRAFT})
        for spec in aircraft.ROTORCRAFT:
            text = read(OBJ, "vehicle", "air", spec["dir"], spec["stem"] + ".yaml")
            self.assertEqual(text, aircraft.yaml_text(spec))
            off = {d: tuple(int(v) for v in s.split(",")[1:]) for d, s in yaml.safe_load(text)["emptyimage"].items()}
            self.assertEqual(off, want[spec["name"]], spec["name"])
            if spec.get("loaded"):  # 積んだ絵は 1 行目で、空の絵と同じ位置合わせ
                full = yaml.safe_load(text)["freightimage"]
                self.assertEqual({d: s.split(",")[0].split(".")[1] for d, s in full.items()}, dict.fromkeys(off, "1"), spec["name"])
                self.assertEqual({d: tuple(int(v) for v in s.split(",")[1:]) for d, s in full.items()}, want[spec["name"]], spec["name"])
        for spec in aircraft.PRODUCTION:
            self.assertNotIn("stop_offset", spec)

    def test_large_runway_end_bars_keep_their_spacing_across_tiles(self):
        """大型の滑走路の端の横断帯は、中央の升と両脇の路肩の升を通して、幅と間が 1.8m（中心をまたぐ所は 3.6m）のまま（#1161）。"""
        large, m = airport_large, airport_large.M
        t = sum(large.BAR_T) / 2
        xs = [i * 0.05 + 0.025 for i in range(-600, 600)]     # 滑走路の中心からの位置（m）
        painted = []
        for x in xs:
            if abs(x) < m / 2:
                painted.append(large.runway_colour(large.S, 0.5 + x / m, t) == large.WHITE)
            else:
                side = "front" if x > 0 else "back"            # 南北の滑走路の東・西の路肩
                u = (abs(x) - m / 2) / m if x > 0 else 1 - (abs(x) - m / 2) / m
                painted.append(large.shoulder_colour("rwsh", side, "ns", large.S, u, t) == large.WHITE)
        self.assertEqual(painted, [large.bar_paint(abs(x)) for x in xs])
        edges = [(a + b) / 2 for a, b, p, q in zip(xs, xs[1:], painted, painted[1:]) if p != q]
        self.assertEqual([round(b - a, 1) for a, b in zip(edges, edges[1:])], [1.8] * 11 + [3.6] + [1.8] * 11)

    def way_cell(self, key, ribi):
        with Image.open(os.path.join(OBJ, "airport", key, key + ".png")) as im:
            x, y = (ribi % 4) * 256, (ribi // 4) * 256
            return im.convert("RGB").crop((x, y, x + 256, y + 256))

    def test_way_art_is_what_the_script_draws(self):
        """コミットした道の絵（向き 16 通りの夏と雪・道具の絵・カーソル）が、今のスクリプトの絵と画素まで同じ。"""
        for key in airport.WAYS:
            with Image.open(os.path.join(OBJ, "airport", key, key + ".png")) as im:
                self.assertEqual(im.size, (256 * 4, 256 * 9), key)
                self.assertEqual(im.convert("RGB").tobytes(), airport.way_sheet(key).tobytes(), key)

    def test_way_art_stays_in_the_tile(self):
        """道の絵は地面の菱形の中の画素だけ（隣の升へはみ出さない・重ならない）。"""
        for key in airport.WAYS:
            for ribi in range(16):
                px = self.way_cell(key, ribi).load()
                for y in range(256):
                    for x in range(256):
                        if px[x, y] == airport.CLEAR:
                            continue
                        a, b = (x + 0.5 - 128) / 128, (y + 0.5 - 128) / 64
                        self.assertTrue(0 <= (b + a) / 2 < 1 and 0 <= (b - a) / 2 < 1, (key, ribi, x, y))

    def test_way_reaches_connected_sides_only(self):
        """絵は、つながる辺（番号の北 1・東 2・南 4・西 8）まで届く。滑走路の端だけは、反対の辺の手前まで延びる。
        誘導路の行き止まりは、反対の辺まで届く（#1161）。"""
        edges = {1: (0.5, 0.01), 2: (0.99, 0.5), 4: (0.5, 0.99), 8: (0.01, 0.5)}  # 辺の中ほどの (u, v)
        for key in airport.WAYS:
            for ribi in range(16):
                px = self.way_cell(key, ribi).load()
                for bit, (u, v) in edges.items():
                    painted = px[round(128 + (u - v) * 128), round(128 + (u + v) * 64)] != airport.CLEAR
                    end = key == "taxiway" and ribi in edges and bit == {1: 4, 2: 8, 4: 1, 8: 2}[ribi]
                    self.assertEqual(painted, bool(ribi & bit) or end, (key, ribi, bit))

    def building(self, key):
        with Image.open(os.path.join(OBJ, "airport", key, key + ".png")) as im:
            im = im.convert("RGBA")   # 夜の灯りのある物は、透明が α 0
            out = Image.new("RGB", im.size, airport.CLEAR)
            out.paste(im.convert("RGB"), mask=im.getchannel("A").point(lambda a: 255 if a else 0))
            return out

    def test_turning_lines_are_arcs(self):
        """曲がる所の黄色い線は、辺の真ん中どうしを結ぶ半径 0.5 升の弧で、まっすぐ抜ける線は残す（#1467）。"""
        n, e, s, w = airport.N, airport.E, airport.S, airport.W
        yellow = lambda ribi, u, v: airport.way_colour("taxiway", ribi, u, v) == airport.YELLOW
        d = 0.5 / 2 ** 0.5
        arcs = {n | e: (1.0 - d, d), e | s: (1.0 - d, 1.0 - d), s | w: (d, 1.0 - d), w | n: (d, d)}  # 弧の真ん中
        for ribi, point in arcs.items():
            self.assertTrue(yellow(ribi, *point), ribi)
            self.assertFalse(yellow(ribi, 0.5, 0.5), ribi)  # 角の曲がりは升の真ん中を通らない
        for ribi in (n | e | s, n | e | s | w):
            self.assertTrue(yellow(ribi, *arcs[n | e]), ribi)
            self.assertTrue(yellow(ribi, 0.5, 0.3), ribi)   # まっすぐ抜ける線
        self.assertFalse(yellow(n | e | s, 0.2, 0.5))       # 枝の無い辺には線が無い
        # 大型の誘導路（T 字・角）と、大型の滑走路の脇道の口も、同じ弧
        line = airport_large.da.YELLOW
        self.assertEqual(airport_large.taxiway_colour(n | e | s, *arcs[n | e]), line)
        self.assertEqual(airport_large.taxiway_colour(n | e, *arcs[n | e]), line)
        self.assertEqual(airport_large.runway_colour(n | s | e, *arcs[n | e]), line)

    def test_stop_line_is_at_the_centre(self):
        """駅の絵の向き 0〜3（南・東・北・西につながる）のどれでも、停止線は升の中央にあり、黄色い線はそこで終わる（夏と雪。#1221）。"""
        self.assertEqual(airport.STOP_AT, 0.50)
        self.assertEqual(model_value("air_stop", "STOP"), airport.STOP_AT)
        im = self.building("air_stop")
        for row in (0, 1):
            for layout, side in enumerate(airport.SIDES):
                px = cell_of(im, row, layout).load()
                at = lambda along, across: px[point(*airport.from_open(side, along, across))]
                self.assertTrue(is_line(at(0.5, 0.38)) and is_line(at(0.5, 0.62)), (row, side))   # ターミナルは脇なので隠れない
                self.assertFalse(is_line(at(0.97, 0.62)), (row, side))                            # 出口の辺には無い
                self.assertTrue(is_line(at(0.2, 0.5)) and is_line(at(0.4, 0.5)), (row, side))     # つながる辺からの線
                self.assertFalse(is_line(at(0.75, 0.5)), (row, side))                             # 中央より先には延びない
                self.assertFalse(is_line(at(0.2, 0.4)), (row, side))

    def test_buildings(self):
        for key, kind, rows, layouts in (("air_stop", "stop", 5, 4), ("air_stop_no_tower", "stop", 5, 4), ("heliport_single", "stop", 5, 2), ("air_depot", "depot", 4, 4)):
            t = table(key, key)
            self.assertEqual((t["obj"], t["type"], t["waytype"], str(t["dims"])), ("building", kind, "air", f"1,1,{layouts}"))
            self.assertEqual(list(t["backimage"]), list(range(layouts)))
            # 格納庫は、4 つの向きとも屋根・壁・扉を飛行機の上の絵に描く（#529）
            self.assertEqual(list(t.get("frontimage", {})), [0, 1, 2, 3] if kind == "depot" else [])
            for k in ("backimage", "frontimage"):
                for layout in t.get(k, {}).values():
                    check_seasons(self, layout)
            im = self.building(key)
            self.assertEqual(im.size, (256 * 4, 256 * rows))
            check_references(self, key, t, im)
            if key.startswith("heliport") or key == "air_stop_no_tower":   # 上に空ける段数は、昼の絵（夏と雪）の上端から本体の式で出る値（#1463）
                with Image.open(os.path.join(OBJ, "airport", key, key + ".png")) as raw:
                    alpha = raw.convert("RGBA").getchannel("A")
                tops = [cell_of(alpha, row, i).getbbox()[1] for row in (0, 1) for i in range(layouts)]
                self.assertEqual(t["height_clearance"], max(0, 128 - min(tops)) // 32, key)

    def test_airfield_buildings(self):
        """草地の発着場と布張りの格納庫（#1716）。4 向きと雪の絵を表が引き、旗と庇の会社の色がどの向きにもある。
        乗り場は、空港の駅が出る年に引退する（AI が空港の代わりに選ばないように）。"""
        for key, kind, season_rows in (("airfield_stop", "stop", ((0,), (1,))), ("airfield_depot", "depot", ((0, 1), (4, 3)))):
            t = table(key, key)
            self.assertEqual((t["obj"], t["type"], t["waytype"], str(t["dims"]), t["intro_year"]),
                             ("building", kind, "air", "1,1,4", 1900))
            self.assertEqual(list(t["backimage"]), [0, 1, 2, 3])
            self.assertEqual(list(t.get("frontimage", {})), [0, 1, 2, 3] if kind == "depot" else [])
            for k in ("backimage", "frontimage"):
                for layout in t.get(k, {}).values():
                    check_seasons(self, layout)
            im = self.building(key)
            self.assertEqual(im.size, (256 * 4, 256 * 5))
            check_references(self, key, t, im)
            for rows in season_rows:
                for layout in range(4):
                    n = sum(c for row in rows for c, (r, g, b) in cell_of(im, row, layout).getcolors(1 << 16)
                            if (r << 16 | g << 8 | b) in PLAYER1)
                    self.assertGreater(n, 80, (key, rows, layout))
            self.assertTrue({r << 16 | g << 8 | b for _, (r, g, b) in cell_of(im, 2, 0).getcolors(1 << 16)} & PLAYER1, key)
        self.assertEqual(table("airfield_stop", "airfield_stop")["retire_year"], table("air_stop", "air_stop")["intro_year"])

    def test_stop_without_tower_has_the_same_values(self):
        """塔の無い駐機場は、名前・絵・空ける段数のほかは空港の駅と同じ表（値・向き・年代。#1692）。"""
        def values(key):
            t = table(key, key)
            return {k: v for k, v in t.items() if k not in ("name", "icon", "cursor", "backimage", "height_clearance")}
        self.assertEqual(values("air_stop_no_tower"), values("air_stop"))

    def test_stop_night_lights(self):
        """駅の夜の灯りは、後ろの絵の高さ 1 に置いて 256px 下げる（飛行機より先に描かれ、駐機中の機体に透けない。#964）。
        4 つの向きと雪の全部にあり、自分の絵の上だけにある。空けておく段数は、2 枚目で増えないように表で止める。"""
        for key, clearance in (("air_stop", 1), ("air_stop_no_tower", 0)):
            t = table(key, key)
            self.assertEqual(t["height_clearance"], clearance)   # 本体の決め方（一番上の行の高さ 32px ごとに 1 段）で、昼の絵から出る値
            with Image.open(os.path.join(OBJ, "airport", key, f"{key}.png")) as im:
                alpha = im.convert("RGBA").getchannel("A")
            tops = [cell_of(alpha, row, i).getbbox()[1] for row in (0, 1) for i in range(4)]
            self.assertEqual(t["height_clearance"], max(0, 128 - min(tops)) // 32)
            for i, layout in t["backimage"].items():
                self.assertEqual(layout[0][0][1][0], {s: f"{key}.{4 if s == 1 else 3}.{i},0,256" for s in range(2)})
                for row in (0, 1):
                    under, light = (list(cell_of(alpha, r, i).tobytes()) for r in (row, row + 3))
                    self.assertGreater(sum(1 for a in light if a), 500, (i, row))
                    self.assertFalse([1 for a, b in zip(under, light) if b and a != 255], (i, row))

    def test_floodlight_and_paving(self):
        """照明塔と舗装の升は、飛行機の駅の付属の建物で 1950 年から（#1449）。4 つの向きがあり、表の引くセルに絵がある。"""
        for key, rows in (("air_floodlight", 5), ("air_paving", 5)):
            t = table(key, key)
            self.assertEqual((t["obj"], t["type"], t["waytype"], str(t["dims"]), t["level"], t["intro_year"]),
                             ("building", "extension", "air", "1,1,4", 1, 1950))
            self.assertEqual(list(t["backimage"]), [0, 1, 2, 3])
            for layout in t["backimage"].values():
                check_seasons(self, layout)
            im = self.building(key)
            self.assertEqual(im.size, (256 * 4, 256 * rows))
            check_references(self, key, t, im)

    def test_tower(self):
        """管制塔は飛行機の駅の付属の建物で level 2・1950 年から（#1451）。向きはターミナルと同じ並びの 4 つ。
        空けておく段数は、昼の絵の一番上の画素から本体の式（高さ 1 段 = tile_height 8 × 256 ÷ 64 = 32px）で出る値。"""
        t = table("air_tower", "air_tower")
        self.assertEqual((t["name"], t["obj"], t["type"], t["waytype"], str(t["dims"]), t["level"], t["intro_year"]),
                         ("pak256_airport_tower", "building", "extension", "air", "1,1,4", 2, 1950))
        self.assertEqual((t["enables_pax"], t["enables_post"], t["needs_ground"]), (1, 1, 1))
        self.assertEqual(list(t["backimage"]), [0, 1, 2, 3])
        im = self.building("air_tower")
        self.assertEqual(im.size, (256 * 4, 256 * 5))
        check_references(self, "air_tower", t, im)
        tops = [ImageChops.difference(c, Image.new(c.mode, c.size, airport.CLEAR)).getbbox()[1]
                for c in (cell_of(im, row, i) for row in (0, 1) for i in range(4))]
        self.assertEqual(t["height_clearance"], (128 - min(tops)) // 32)

    def test_tower_entrance_light_and_band(self):
        """入口の前の床の淡い光は夏と雪の 4 向きにあり、向き 0 北（画面の右上）・1 西（左上）・2 南（左下）・3 東（右下）の側に出る。
        軸の上の帯は会社の色1 で、どの向きと雪でも見える（#1451）。"""
        with Image.open(os.path.join(OBJ, "airport", "air_tower", "air_tower.png")) as im:
            sheet = im.convert("RGBA")
        sides = ((1, -1), (-1, -1), (-1, 1), (1, 1))
        for row in (0, 1):
            for i in range(4):
                px = cell_of(sheet, row + 3, i).load()
                at = [(x, y) for y in range(256) for x in range(256)
                      if px[x, y][3] and px[x, y][:3] == lights._rgb(lights.GLOW_COLOR) and lights.level(px[x, y][3]) < lights.MIN_LEVEL]
                self.assertGreater(len(at), 150, (row, i))
                dx = sum(x for x, _ in at) / len(at) - 128
                dy = sum(y for _, y in at) / len(at) - 192
                self.assertEqual((1 if dx > 0 else -1, 1 if dy > 0 else -1), sides[i], (row, i))
                top = cell_of(sheet, row, i).crop((0, 0, 256, 128)).convert("RGB")
                n = sum(c for c, (r, g, b) in top.getcolors(1 << 16) if (r << 16 | g << 8 | b) in PLAYER1)
                self.assertGreater(n, 150, (row, i))

    def test_apron_floor_glow(self):
        """駅・大型の駐機場・照明塔の床の淡い光（#1449）は、夏と雪の 4 向きの全部にあり、升の外へ出ない。
        窓の灯りは lights.MIN_LEVEL より薄くならないので、それより薄い 4D4D4D の画素で見分ける。舗装の升には無い。"""
        def glow(sheet, row, i):
            cell = cell_of(sheet, row + 3, i)
            px = cell.load()
            return [(x, y) for y in range(cell.height) for x in range(cell.width)
                    if px[x, y][3] and px[x, y][:3] == lights._rgb(lights.GLOW_COLOR) and lights.level(px[x, y][3]) < lights.MIN_LEVEL]

        for key in ("air_stop", "air_stop_no_tower", "air_stop_large", "air_stop_large_busy", "air_floodlight", "air_paving"):
            with Image.open(os.path.join(OBJ, "airport", key, key + ".png")) as im:
                sheet = im.convert("RGBA")
            for row in (0, 1):
                for i in range(4):
                    at = glow(sheet, row, i)
                    if key == "air_paving":
                        self.assertEqual(at, [], (row, i))
                        continue
                    self.assertGreater(len(at), 3000, (key, row, i))
                    self.assertEqual([p for p in at if abs(p[0] - 128) / 128 + abs(p[1] - 192) / 64 > 1.1][:5], [], (key, row, i))

    def test_stop_and_hangar_pavement_reaches_the_tile_edges(self):
        """駅と格納庫の舗装は升の端まで（エプロンが塗る画素を全部塗る）。端を残すと、並べた継ぎ目に芝が出る（#992・#1001）。"""
        with Image.open(os.path.join(OBJ, "airport", "apron", "apron.png")) as im:
            apron = [p != airport.CLEAR for p in zip(*[iter(im.convert("RGB").crop((0, 0, 256, 256)).tobytes())] * 3)]
        self.assertGreater(sum(apron), 16000)
        for key, rows in (("air_stop", (0, 1)), ("air_stop_no_tower", (0, 1)), ("air_floodlight", (0, 1)), ("air_paving", (0, 1)), ("air_tower", (0, 1)), ("air_depot", (0,))):   # 格納庫の舗装は後ろの絵（行 0。夏と冬で同じ）
            im = self.building(key)
            for row in rows:
                for layout in range(4):
                    cell = cell_of(im, row, layout).convert("RGB").tobytes()
                    holes = sum(1 for tile, p in zip(apron, zip(*[iter(cell)] * 3)) if tile and p == airport.CLEAR)
                    self.assertEqual(holes, 0, (key, row, layout))

    def test_winter_has_snow_on_the_buildings_and_none_on_the_ground(self):
        """雪の絵は、屋根に雪が載り（夏より明るい画素が多い）、舗装は夏と同じ色（周りのエプロンに雪の絵が無いので、継ぎ目を出さない。#901）。"""
        for key, summer, winter in (("air_stop", 0, 1), ("air_stop_no_tower", 0, 1), ("air_depot", 1, 3)):
            im = self.building(key)
            for layout in range(4):
                a, b = cell_of(im, summer, layout), cell_of(im, winter, layout)
                pa, pb = a.load(), b.load()
                whiter = sum(1 for y in range(256) for x in range(256)
                             if airport.CLEAR not in (pa[x, y], pb[x, y]) and min(pb[x, y]) > 200 and min(pb[x, y]) - min(pa[x, y]) > 25)
                self.assertGreater(whiter, 800, (key, layout))
                if key.startswith("air_stop"):   # 建物と影から離れた舗装（つながる辺の逆の手前の側）
                    for u, v in ((0.62, 0.62), (0.80, 0.60), (0.60, 0.80), (0.75, 0.75)):
                        p = point(u, v)
                        self.assertLessEqual(max(abs(m - n) for m, n in zip(pa[p], pb[p])), 6, (layout, u, v))

    def mouth_of(self, side, x, y):
        """画素が口の面の上にあるとしたときの、(口に沿う位置（m。真ん中が 0）, 高さ（m）)。口の面は、つながる辺から近い側の妻。"""
        front = 0.5 + model_value("air_depot", "YF") / M
        a = (x + 0.5 - 128) / 128
        u, v = (front + a, front) if side == "s" else (front, front - a)
        across = u if side == "s" else v
        return (across - 0.5) * M, (128 + (u + v) * 64 - (y + 0.5)) / Z

    def test_hangar_layers(self):
        """格納庫の前後の分け方（#529・#901）。後ろの絵（飛行機の下）に見えてよいのは、地面と、口の中だけ。
        口は前の絵が開いていて（中の機体が見える）、口が奥を向く向きは前の絵が建物の全部を隠す。"""
        im = self.building("air_depot")
        half, top = model_value("air_depot", "WP"), model_value("air_depot", "HM")
        for layout, side in enumerate(airport.SIDES):
            back = cell_of(im, 0, layout).load()
            for row in (1, 3):
                front = cell_of(im, row, layout)
                self.assertGreater(sum(n for n, c in front.getcolors(1 << 24) if c != airport.CLEAR), 256 * 64, (layout, row))
                fp = front.load()
                inside = 0
                for y in range(256):
                    for x in range(256):
                        if back[x, y] == airport.CLEAR:
                            continue
                        u, v = tile_uv(x, y)
                        if -0.02 <= u <= 1.02 and -0.02 <= v <= 1.02:
                            continue
                        self.assertIn(side, ("s", "e"), (layout, x, y))   # 口が奥の向きの後ろの絵は、地面だけ
                        if fp[x, y] == airport.CLEAR:
                            across, z = self.mouth_of(side, x, y)
                            self.assertTrue(abs(across) <= half + 0.3 and z <= top + 0.3, (layout, row, x, y))
                        inside += 1
                for across in (-0.30, -0.15, 0.0, 0.15, 0.30):
                    for z in (0.6, 2.0, 3.2):
                        p = point(*airport.from_open(side, 0.5 - model_value("air_depot", "YF") / M, 0.5 + across), z)
                        # 手前の口は開き、奥の口は屋根が隠す
                        self.assertEqual(fp[p] == airport.CLEAR, side in ("s", "e"), (layout, row, across, z))
                        self.assertNotEqual(back[p] == airport.CLEAR and fp[p] == airport.CLEAR, True, (layout, row, across, z))
                self.assertEqual(inside > 0, side in ("s", "e"), layout)

    def test_company_colours_show_in_every_direction(self):
        """会社の色1 と色2 が、4 つの向きと雪のどれでも見える（口が奥を向く格納庫は、奥の妻の帯と看板。#901）。道具の絵にもある（#1162）。"""
        for key, rows in (("air_stop", (0, 1)), ("air_stop_no_tower", (0, 1)), ("air_depot", (1, 3))):
            im = self.building(key)
            for row in rows:
                for layout in range(4):
                    n = [0, 0]
                    for c, (r, g, b) in cell_of(im, row, layout).getcolors(1 << 16):
                        v = r << 16 | g << 8 | b
                        n[0] += c * (v in PLAYER1)
                        n[1] += c * (v in PLAYER2)
                    # 塔の無い駐機場は色1 が妻の看板だけ（#1692）
                    self.assertGreater(n[0], 200 if key == "air_stop_no_tower" else 300, (key, row, layout))
                    self.assertGreater(n[1], 60, (key, row, layout))
            icon = {r << 16 | g << 8 | b for _, (r, g, b) in cell_of(im, 2, 0).getcolors(1 << 16)}
            self.assertTrue(icon & PLAYER1 and icon & PLAYER2, key)

    def test_air_stop_tower_band(self):
        """空港の駅の塔に会社の色1 の帯がある（#1011）。妻の看板より上の画素を数える。"""
        im = self.building("air_stop")
        for row in (0, 1):
            for layout in range(4):
                cell = cell_of(im, row, layout).convert("RGB")
                top = cell.crop((0, 0, cell.width, 130))
                n = sum(c for c, (r, g, b) in top.getcolors(1 << 16) if (r << 16 | g << 8 | b) in PLAYER1)
                self.assertGreater(n, 100, (row, layout))

    def test_listed_in_docs(self):
        rows = doc_rows()
        for key, o in airport.WAYS.items():
            cells = rows[o["name"]]
            want = [str(o["dat"][k]) for k in ("cost", "maintenance", "topspeed", "max_weight", "intro_year")]
            self.assertEqual(cells[4:9], want, key)
        for o in airport.BUILDINGS.values():
            self.assertIn(o["name"], rows)


LAYERED = ("air_floodlight", "air_stop", "air_stop_no_tower", "air_stop_large", "air_stop_large_busy", "heliport_single", "air_paving", "air_tower")


def pink_pixels(sheet, layered):
    """灰色の面の赤紫・黄緑の寄り。(覆われていない画素の寄り, 覆われた画素の寄りの数, 覆われた灰色の画素の数)。
    layered は、行 3・4 が行 0・1 に重ねる夜の灯りの層のシート（render_airport.py。LAYERED）。覆われた画素は下の絵が昼の打ち消し
    （lights.compensate）で色を変えてあるので、重ねた後の画面の色（赤 5・緑 6・青 5 ビット）で見る（#1449）。"""
    def grey(c, step=5):   # step は赤と緑の差の上限。重ねた後の色は画面の段（8 きざみ）なので 8
        return max(c) - min(c) <= 16 and abs(c[0] - c[1]) <= step

    px = sheet.load()
    pink, bad, total = [], 0, 0
    for y in range(256 * 3 if layered else sheet.height):
        for x in range(sheet.width):
            r, g, b, a = px[x, y]
            if not a:
                continue
            over = px[x, y + 256 * 3] if layered and y < 256 * 2 else (0, 0, 0, 0)
            if not over[3]:
                if grey((r, g, b)) and (r >> 3 > g >> 3 or (g >> 3) - (b >> 3) >= 2):
                    pink.append((r, g, b))
                continue
            under, light = lights._screen((r, g, b)), lights._screen_light(over[0] << 16 | over[1] << 8 | over[2])
            r5, g6, b5 = (lights._blend(under[c], light[c], lights.level(over[3])) for c in range(3))
            if grey((r5 << 3, g6 << 2, b5 << 3), 8):
                total += 1
                bad += 2 * r5 - g6 >= 2 or g6 - 2 * b5 >= 4
    return pink, bad, total


class BuildingGreyTest(unittest.TestCase):
    def test_grey_faces_do_not_turn_pink_in_16_bit(self):
        """空港の建物の灰色の面は、本体の 16 ビットの色（8 段きざみ）で、赤が緑より 1 段上にならず（赤紫のまだら）、
        緑が青より 2 段上にならない（黄緑のまだら。#901）。灯りの層に覆われた画素は、打ち消しのずれがあるので 1% まで（今の絵は 0.2% まで）。"""
        for name in [f"{k}/{k}" for k in LAYERED] + ["air_depot/air_depot", "hangar_3x3/hangar_3x3", "hangar_3x3/hangar_3x3_bay", "blender/approach_lights",
                                                     "terminal/air_terminal", "terminal/air_terminal_wing", "terminal/air_terminal_pier",
                                                     "terminal/air_terminal_plaza"]:
            with Image.open(os.path.join(ROOT, "objects", "airport", *f"{name}.png".split("/"))) as im:
                sheet = im.convert("RGBA")
            pink, bad, total = pink_pixels(sheet, name.split("/")[-1] in LAYERED)
            self.assertEqual(pink[:5], [], name)
            self.assertLessEqual(bad, total // 100, (name, bad, total))

    def test_pink_under_the_light_layer_is_found(self):
        """灯りの層に覆われた画素に赤紫を置くと、覆われた側の数が 1% を超える（検査が層の下も見ていることの確かめ）。"""
        with Image.open(os.path.join(ROOT, "objects", "airport", "air_stop", "air_stop.png")) as im:
            sheet = im.convert("RGBA")
        px = sheet.load()
        for y in range(256 * 2):
            for x in range(sheet.width):
                if px[x, y][3] and px[x, y + 256 * 3][3]:
                    px[x, y] = (176, 168, 168, 255)
        _, bad, total = pink_pixels(sheet, True)
        self.assertGreater(bad, total // 100)

    def test_level_greys(self):
        """段をそろえるのは灰色の面の G と B だけで、ほかの色（透明色・線の黄色）は変えない。"""
        render = load("render_airport", "airport", "blender", "render_airport.py")
        img = Image.new("RGB", (5, 1))
        src = [(161, 159, 153), (162, 159, 146), (170, 168, 159), (231, 255, 255), (216, 184, 64)]
        for x, c in enumerate(src):
            img.putpixel((x, 0), c)
        out = render.level_greys(img)
        self.assertEqual([out.getpixel((x, 0)) for x in range(5)],
                         [(161, 160, 153), (162, 160, 152), (170, 168, 160), (231, 255, 255), (216, 184, 64)])


class AirlinerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = aircraft.SPEC
        cls.table = yaml.safe_load(read(OBJ, "vehicle", "air", "airliner", "airliner.yaml"))
        cls.img = Image.open(os.path.join(OBJ, "vehicle", "air", "airliner", "airliner.png")).convert("RGBA")

    def test_table(self):
        self.assertEqual(read(OBJ, "vehicle", "air", "airliner", "airliner.yaml"), aircraft.yaml_text())
        self.assertEqual((self.table["waytype"], self.table["cell_size"]), ("air", 512))
        self.assertEqual(list(self.table["emptyimage"]), list(V.DIRECTIONS))
        # 飛行機は実物比例（standards.md「船・飛行機」）: length = 実物の長さ ÷ 1.65
        self.assertEqual(self.table["length"], V.length_units(self.spec["real_length_m"]))
        self.assertEqual((self.spec["real_length_m"], self.spec["real_span_m"], self.table["length"]), (18.9, 29.25, 11))

    def test_listed_in_docs(self):
        cells = doc_rows()[self.spec["name"]]
        keys = ("payload", "speed", "power", "gear", "weight", "cost", "runningcost", "intro_year", "length")
        self.assertEqual(cells[2:11], [str(self.table[k]) for k in keys])

    def test_screen_size(self):
        """横向き（sw）の胴の長さと、正面向き（se）の翼の幅が、実物の大きさ（length × 1.65m と翼の幅）の ±8% に入る。"""
        def width(direction):
            i = V.DIRECTIONS.index(direction)
            box = self.img.crop((i * 512, 0, (i + 1) * 512, 512)).getbbox()
            return box[2] - box[0]

        px_per_m = V.PX_PER_UNIT_SIDE / V.M_PER_UNIT  # 画面で横向きの 1m
        length = aircraft.length_of(self.spec) * V.M_PER_UNIT * px_per_m
        span = self.spec["real_span_m"] * px_per_m
        self.assertAlmostEqual(width("sw"), length, delta=length * 0.08)
        self.assertAlmostEqual(width("se"), span, delta=span * 0.08)

    def test_reference_is_mid_fuselage(self):
        """基準点（セルの x 256）が、横向き（sw・ne）で胴の前後の真ん中に来る（#560。se・nw は画面の x が前後で動かないので、この見方では測れない）。"""
        for direction in ("sw", "ne"):
            i = V.DIRECTIONS.index(direction)
            box = self.img.crop((i * 512, 0, (i + 1) * 512, 512)).getbbox()
            self.assertAlmostEqual((box[0] + box[2]) / 2, 256, delta=12, msg=direction)

    def test_no_special_colors_and_binary_alpha(self):
        pixels_are_binary_and_not_special(self, self.img)


class LargeAirlinerTest(unittest.TestCase):
    """大型旅客機（#525）。胴の真ん中が基準点で、1024 のセル。"""

    @classmethod
    def setUpClass(cls):
        cls.spec = aircraft.LARGE
        cls.text = read(OBJ, "vehicle", "air", "airliner_large", "airliner_large.yaml")
        cls.table = yaml.safe_load(cls.text)
        cls.img = Image.open(os.path.join(OBJ, "vehicle", "air", "airliner_large", "airliner_large.png")).convert("RGBA")

    def test_table(self):
        self.assertEqual(self.text, aircraft.yaml_text(self.spec))
        self.assertEqual((self.table["name"], self.table["waytype"], self.table["cell_size"]), ("pak256_airliner_large", "air", 1024))
        self.assertEqual(list(self.table["emptyimage"]), list(V.DIRECTIONS))
        self.assertTrue(all(v.endswith(",-384,-384") for v in self.table["emptyimage"].values()))
        self.assertEqual((self.spec["real_length_m"], self.spec["real_span_m"], aircraft.length_of(self.spec)), (73.9, 64.8, 45))
        self.assertEqual(self.table["length"], aircraft.STOP_LENGTH_MAX)  # 表の length は 1 升で頭打ち（#697）

    def test_listed_in_docs(self):
        cells = doc_rows()[self.spec["name"]]
        keys = ("payload", "speed", "power", "gear", "weight", "cost", "runningcost", "intro_year", "length")
        self.assertEqual(cells[2:11], [str(self.table[k]) for k in keys])

    def cell(self, direction):
        i = V.DIRECTIONS.index(direction)
        return self.img.crop((i * 1024, 0, (i + 1) * 1024, 1024))

    def test_screen_size(self):
        """横向き（sw）の胴の長さと、正面向き（se）の翼の幅が、実物の大きさの ±8% に入る。"""
        px_per_m = V.PX_PER_UNIT_SIDE / V.M_PER_UNIT
        length = aircraft.length_of(self.spec) * V.M_PER_UNIT * px_per_m
        span = self.spec["real_span_m"] * px_per_m
        for direction, want in (("sw", length), ("ne", length), ("se", span), ("nw", span)):
            box = self.cell(direction).getbbox()
            self.assertAlmostEqual(box[2] - box[0], want, delta=want * 0.08, msg=direction)

    def test_reference_is_mid_fuselage(self):
        """基準点（セルの x 512）が、横向きでは胴の前後の真ん中、正面向きでは左右の真ん中に来る（判断 342）。"""
        for direction in ("sw", "ne", "se", "nw"):
            box = self.cell(direction).getbbox()
            self.assertAlmostEqual((box[0] + box[2]) / 2, 512, delta=12, msg=direction)

    def test_no_special_colors_and_binary_alpha(self):
        pixels_are_binary_and_not_special(self, self.img)


class JetAirlinerTest(unittest.TestCase):
    """中型ジェット旅客機（#678）。707-120 級。胴の真ん中が基準点で、512 のセル。"""

    @classmethod
    def setUpClass(cls):
        cls.spec = aircraft.JET
        cls.text = read(OBJ, "vehicle", "air", "airliner_jet", "airliner_jet.yaml")
        cls.table = yaml.safe_load(cls.text)
        cls.img = Image.open(os.path.join(OBJ, "vehicle", "air", "airliner_jet", "airliner_jet.png")).convert("RGBA")

    def test_table(self):
        self.assertEqual(self.text, aircraft.yaml_text(self.spec))
        self.assertEqual((self.table["name"], self.table["waytype"], self.table["cell_size"]), ("pak256_airliner_jet", "air", 512))
        self.assertEqual(list(self.table["emptyimage"]), list(V.DIRECTIONS))
        self.assertTrue(all(v.endswith(",-128,-128") for v in self.table["emptyimage"].values()))
        self.assertEqual((self.spec["real_length_m"], self.spec["real_span_m"], aircraft.length_of(self.spec)), (44.07, 39.9, 27))
        self.assertEqual(self.table["length"], aircraft.STOP_LENGTH_MAX)  # 表の length は 1 升で頭打ち（#697）
        self.assertEqual(self.table["retire_year"], 1967)  # #732（後継は 1966 年の 727-100）

    def test_values_are_the_reference_except_speed(self):
        """値は pak128 の Boeing 707-120 の機能上の数値。速さだけ 972 → 880km/h（今の大型旅客機 905km/h より遅く。判断 516）。`runningcost` も 1945 → 1250（#731）。"""
        want = dict(payload=179, speed=880, power=10500, gear=70, weight=56, cost=122154700, runningcost=1250, intro_year=1958)
        self.assertEqual({k: self.table[k] for k in want}, want)
        self.assertLess(self.table["speed"], aircraft.LARGE["speed"])

    def test_listed_in_docs(self):
        cells = doc_rows()[self.spec["name"]]
        keys = ("payload", "speed", "power", "gear", "weight", "cost", "runningcost", "intro_year", "length")
        self.assertEqual(cells[2:11], [str(self.table[k]) for k in keys])

    def cell(self, direction):
        i = V.DIRECTIONS.index(direction)
        return self.img.crop((i * 512, 0, (i + 1) * 512, 512))

    def test_screen_size(self):
        """横向き（sw・ne）の胴の長さと、正面向き（se・nw）の翼の幅が、実物の大きさの ±8% に入る。"""
        px_per_m = V.PX_PER_UNIT_SIDE / V.M_PER_UNIT
        length = aircraft.length_of(self.spec) * V.M_PER_UNIT * px_per_m
        span = self.spec["real_span_m"] * px_per_m
        for direction, want in (("sw", length), ("ne", length), ("se", span), ("nw", span)):
            box = self.cell(direction).getbbox()
            self.assertAlmostEqual(box[2] - box[0], want, delta=want * 0.08, msg=direction)

    def test_inside_the_cell(self):
        """どの向きも、絵がセルの端から 8px 以上離れる。"""
        for direction in V.DIRECTIONS:
            box = self.cell(direction).getbbox()
            self.assertTrue(box[0] >= 8 and box[1] >= 8 and box[2] <= 504 and box[3] <= 504, f"{direction}: {box}")

    def test_reference_is_mid_fuselage(self):
        """基準点（セルの x 256）が、横向きでは胴の前後の真ん中、正面向きでは左右の真ん中に来る（判断 342）。"""
        for direction in ("sw", "ne", "se", "nw"):
            box = self.cell(direction).getbbox()
            self.assertAlmostEqual((box[0] + box[2]) / 2, 256, delta=12, msg=direction)

    def test_no_special_colors_and_binary_alpha(self):
        pixels_are_binary_and_not_special(self, self.img)


class PropAirlinerTest(unittest.TestCase):
    """プロペラの旅客機の世代 2（#697）。DC-6 級の四発。胴の真ん中が基準点で、512 のセル。"""

    @classmethod
    def setUpClass(cls):
        cls.spec = aircraft.PROP
        cls.text = read(OBJ, "vehicle", "air", "airliner_prop", "airliner_prop.yaml")
        cls.table = yaml.safe_load(cls.text)
        cls.img = Image.open(os.path.join(OBJ, "vehicle", "air", "airliner_prop", "airliner_prop.png")).convert("RGBA")

    def test_table(self):
        self.assertEqual(self.text, aircraft.yaml_text(self.spec))
        self.assertEqual((self.table["name"], self.table["waytype"], self.table["cell_size"]), ("pak256_airliner_prop", "air", 512))
        self.assertEqual(list(self.table["emptyimage"]), list(V.DIRECTIONS))
        self.assertTrue(all(v.endswith(",-128,-128") for v in self.table["emptyimage"].values()))
        self.assertEqual((self.spec["real_length_m"], self.spec["real_span_m"], aircraft.length_of(self.spec)), (32.18, 35.81, 20))
        self.assertEqual(self.table["length"], aircraft.STOP_LENGTH_MAX)  # 表の length は 1 升で頭打ち（#697）
        self.assertEqual(self.table["retire_year"], 1953)  # #732（#697 では 1965）

    def test_values_are_the_reference(self):
        """値は pak128 の Douglas DC-6 の機能上の数値のまま（速さも変えない）。`runningcost` だけ 700 → 560（#731）。小型（211）と中型ジェット（880）の間。"""
        want = dict(payload=102, speed=507, power=6800, gear=65, weight=25, cost=18562300, runningcost=560, intro_year=1947)
        self.assertEqual({k: self.table[k] for k in want}, want)
        self.assertTrue(aircraft.SPEC["speed"] < self.table["speed"] < aircraft.JET["speed"])

    def test_listed_in_docs(self):
        cells = doc_rows()[self.spec["name"]]
        keys = ("payload", "speed", "power", "gear", "weight", "cost", "runningcost", "intro_year", "length")
        self.assertEqual(cells[2:11], [str(self.table[k]) for k in keys])

    def cell(self, direction):
        i = V.DIRECTIONS.index(direction)
        return self.img.crop((i * 512, 0, (i + 1) * 512, 512))

    def test_screen_size(self):
        """横向き（sw・ne）の胴の長さと、正面向き（se・nw）の翼の幅が、実物の大きさの ±8% に入る。"""
        px_per_m = V.PX_PER_UNIT_SIDE / V.M_PER_UNIT
        length = aircraft.length_of(self.spec) * V.M_PER_UNIT * px_per_m
        span = self.spec["real_span_m"] * px_per_m
        for direction, want in (("sw", length), ("ne", length), ("se", span), ("nw", span)):
            box = self.cell(direction).getbbox()
            self.assertAlmostEqual(box[2] - box[0], want, delta=want * 0.08, msg=direction)

    def test_inside_the_cell(self):
        """どの向きも、絵がセルの端から 8px 以上離れる。"""
        for direction in V.DIRECTIONS:
            box = self.cell(direction).getbbox()
            self.assertTrue(box[0] >= 8 and box[1] >= 8 and box[2] <= 504 and box[3] <= 504, f"{direction}: {box}")

    def test_reference_is_mid_fuselage(self):
        """基準点（セルの x 256）が、横向きでは胴の前後の真ん中、正面向きでは左右の真ん中に来る（判断 342）。"""
        for direction in ("sw", "ne", "se", "nw"):
            box = self.cell(direction).getbbox()
            self.assertAlmostEqual((box[0] + box[2]) / 2, 256, delta=12, msg=direction)

    def test_no_special_colors_and_binary_alpha(self):
        pixels_are_binary_and_not_special(self, self.img)


class AddedAirlinerTest(unittest.TestCase):
    """世代を足した機（#732）: A300・A350・MD-90・Comet・727・DC-10・DC-3・Constellation。表・絵・docs の表・大きさの一致を、機ごとに調べる。
    値は pak128 の同じ機の機能上の数値（runningcost は登場年の L*（90 升）80% に下げた物がある。docs/airport.md）。"""

    PLANES = {
        "pak256_airliner_a300": dict(payload=266, speed=913, power=13500, gear=75, weight=90, cost=115664600, runningcost=1060, intro_year=1975, retire_year=2004),
        "pak256_airliner_a350": dict(payload=420, speed=903, power=24650, gear=80, weight=118, cost=126493200, runningcost=1060, intro_year=2018),
        "pak256_airliner_dc3": dict(payload=32, speed=274, power=1790, gear=55, weight=9, cost=3359493, runningcost=122, intro_year=1935, retire_year=1942),
        "pak256_airliner_constellation": dict(payload=62, speed=547, power=9700, gear=60, weight=36, cost=27784230, runningcost=454, intro_year=1942, retire_year=1948),
        "pak256_airliner_comet": dict(payload=56, speed=810, power=7200, gear=70, weight=34, cost=63855460, runningcost=421, intro_year=1952, retire_year=1960),
        "pak256_airliner_727": dict(payload=149, speed=861, power=8000, gear=75, weight=44, cost=76034130, runningcost=833, intro_year=1966, retire_year=1971),
        "pak256_airliner_dc10": dict(payload=250, speed=908, power=20500, gear=80, weight=109, cost=146814200, runningcost=1168, intro_year=1971, retire_year=1976),
        "pak256_airliner_md90": dict(payload=172, speed=811, power=8235, gear=80, weight=35, cost=38632150, runningcost=439, intro_year=1993, retire_year=2021),
    }

    @classmethod
    def setUpClass(cls):
        cls.specs = {s["name"]: s for s in aircraft.PRODUCTION if s["name"] in cls.PLANES}

    loaded = None

    def each(self):
        """(name, spec, 表の本文, 表, 絵)。絵と表は検査の間で使い回す（どの検査も読むだけ）。"""
        if AddedAirlinerTest.loaded is None:
            out = []
            for name, spec in self.specs.items():
                d = spec["dir"]
                text = read(OBJ, "vehicle", "air", d, spec["stem"] + ".yaml")
                img = Image.open(os.path.join(OBJ, "vehicle", "air", d, spec["stem"] + ".png")).convert("RGBA")
                out.append((name, spec, text, yaml.safe_load(text), img))
            AddedAirlinerTest.loaded = out
        return AddedAirlinerTest.loaded

    def test_all_specs_are_produced(self):
        self.assertEqual(set(self.specs), set(self.PLANES))

    def test_table_and_values(self):
        for name, spec, text, table, img in self.each():
            self.assertEqual(text, aircraft.yaml_text(spec))
            cell = spec["cell"]
            self.assertEqual((table["name"], table["waytype"], table["cell_size"]), (name, "air", cell))
            self.assertEqual(list(table["emptyimage"]), list(V.DIRECTIONS))
            off = (cell - 512) // -2 - 128  # 512 は -128、1024 は -384（基準点を胴の真ん中に）
            self.assertTrue(all(v.endswith(f",{off},{off}") for v in table["emptyimage"].values()), name)
            self.assertEqual(table["length"], aircraft.table_length(spec))
            self.assertLessEqual(table["length"], aircraft.STOP_LENGTH_MAX)
            want = self.PLANES[name]
            self.assertEqual({k: table[k] for k in want}, want)
            if "retire_year" not in want:
                self.assertNotIn("retire_year", table)

    def test_listed_in_docs(self):
        keys = ("payload", "speed", "power", "gear", "weight", "cost", "runningcost", "intro_year", "length")
        for name, spec, text, table, img in self.each():
            self.assertEqual(doc_rows()[name][2:11], [str(table[k]) for k in keys])

    def test_screen_size(self):
        """横向き（sw・ne）の胴の長さと、正面向き（se・nw）の翼の幅が、実物の大きさの ±8% に入る。"""
        px_per_m = V.PX_PER_UNIT_SIDE / V.M_PER_UNIT
        for name, spec, text, table, img in self.each():
            cell = spec["cell"]
            length = aircraft.length_of(spec) * V.M_PER_UNIT * px_per_m
            span = spec["real_span_m"] * px_per_m
            for direction, want in (("sw", length), ("ne", length), ("se", span), ("nw", span)):
                i = V.DIRECTIONS.index(direction)
                box = img.crop((i * cell, 0, (i + 1) * cell, cell)).getbbox()
                self.assertAlmostEqual(box[2] - box[0], want, delta=want * 0.08, msg=f"{name} {direction}")

    def test_inside_the_cell_and_reference_is_mid_fuselage(self):
        for name, spec, text, table, img in self.each():
            cell = spec["cell"]
            for direction in V.DIRECTIONS:
                i = V.DIRECTIONS.index(direction)
                box = img.crop((i * cell, 0, (i + 1) * cell, cell)).getbbox()
                self.assertTrue(box[0] >= 8 and box[1] >= 8 and box[2] <= cell - 8 and box[3] <= cell - 8, f"{name} {direction}: {box}")
                if direction in ("sw", "ne", "se", "nw"):
                    self.assertAlmostEqual((box[0] + box[2]) / 2, cell / 2, delta=12, msg=f"{name} {direction}")

    def test_no_special_colors_and_binary_alpha(self):
        for name, spec, text, table, img in self.each():
            for _, (r, g, b, a) in img.getcolors(1 << 16) or img.getcolors(img.width * img.height):
                self.assertIn(a, (0, 255))
                self.assertNotIn(r << 16 | g << 8 | b, SPECIAL - PLAYER1 - NIGHT_LIGHTS, name)   # 尾翼と帯は会社の色1（#822）、夜の灯り（#963）


def spots(pixels):
    """斜めも含めて隣り合う画素を 1 つと数えた、かたまりの数。"""
    rest, n = set(pixels), 0
    while rest:
        stack, n = [rest.pop()], n + 1
        while stack:
            x, y = stack.pop()
            near = rest & {(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)}
            rest -= near
            stack.extend(near)
    return n


class AircraftLightTest(unittest.TestCase):
    """飛行機の夜の灯り（#963）: 客室の窓、左の翼の端の赤、右の翼の端の白、尾の白（後ろが見える向きだけ）。"""

    # 片側の、灯る窓の数（真横と斜めの 6 向き）
    LIT_WINDOWS = {"pak256_airliner": 6, "pak256_airliner_727": 20, "pak256_airliner_a300": 31, "pak256_airliner_a350": 40,
                   "pak256_airliner_comet": 13, "pak256_airliner_constellation": 15, "pak256_airliner_dc10": 30, "pak256_airliner_dc3": 7,
                   "pak256_airliner_jet": 23, "pak256_airliner_large": 45, "pak256_airliner_md90": 25, "pak256_airliner_prop": 16}

    def test_night_lights(self):
        left_is_right_side = {"s": True, "e": True, "se": True, "n": False, "w": False, "nw": False}   # 左の翼の端が画面の右に来るか
        for spec in aircraft.PRODUCTION:
            with Image.open(os.path.join(OBJ, "vehicle", "air", spec["dir"], spec["stem"] + ".png")) as im:
                img = im.convert("RGBA")
            size = img.height
            for i, d in enumerate(V.DIRECTIONS):
                cell = img.crop((i * size, 0, (i + 1) * size, size))
                with self.subTest(spec["name"], d=d):
                    px = cell.load()
                    at = {c: [(x, y) for y in range(size) for x in range(size) if px[x, y][3] and px[x, y][:3] == c] for c in (HEAD_LIGHT, TAIL_LIGHT)}
                    red, white = at[TAIL_LIGHT], at[HEAD_LIGHT]
                    self.assertGreaterEqual(len(red), 4)
                    self.assertLessEqual(len(red), 6)
                    self.assertGreaterEqual(len(white), 4)
                    self.assertLessEqual(len(white), 10 if d in ("w", "n", "nw") else 6)
                    self.assertEqual(spots(white), 2 if d in ("w", "n", "nw") else 1, "白は右の翼の端と、後ろが見える向きの尾")
                    box = cell.getbbox()
                    mid = (box[0] + box[2]) / 2
                    if d in left_is_right_side:
                        self.assertEqual({x > mid for x, _ in red}, {left_is_right_side[d]}, "赤は左の翼の端")
                    else:   # 真横: 手前の翼が画面の下
                        self.assertEqual(min(y for _, y in red) > max(y for _, y in white), d == "sw")
                    if d in ("se", "nw"):
                        self.assertEqual(lit_windows(cell), [])   # 胴の側面が線になる
                    else:
                        self.assertEqual(len(lit_windows(cell)), self.LIT_WINDOWS[spec["name"]])
                        assert_even_windows(self, cell, spec["name"])


class AircraftScriptTest(unittest.TestCase):
    def test_writes_the_chosen_tables_with_power_lines(self):
        """draw_aircraft.py は --out と --only を受けて表だけを書き、どの機の表にも動力の種類と音の行がある。"""
        names = [s["name"] for s in aircraft.PRODUCTION]
        with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()):
            argv, sys.argv = sys.argv, ["draw_aircraft.py", "--out", out] + [a for n in names for a in ("--only", n)]
            try:
                aircraft.main()
            finally:
                sys.argv = argv
            self.assertEqual(sorted(os.listdir(out)), sorted(s["stem"] + ".yaml" for s in aircraft.PRODUCTION))
            for f in os.listdir(out):
                text = read(out, f)
                self.assertRegex(text, r"(?m)^engine_type: ", f)
                self.assertRegex(text, r"(?m)^sound: ", f)


class StopLengthTest(unittest.TestCase):
    """飛行機の表の length は 16（1 升）以下（#697）。本体は停留所の長さに収まる車両だけを積み、飛行機の停留所は 1 升なので、
    16 を超えると旅客を 1 人も積めない（中型プロペラ・中型ジェット・大型旅客機で、小型旅客機と同じ空港・同じ予定表では積まなかった）。"""

    def test_table_length_fits_one_tile(self):
        for d in [s["dir"] for s in aircraft.PRODUCTION]:
            table = yaml.safe_load(read(OBJ, "vehicle", "air", d, d + ".yaml"))
            self.assertLessEqual(table["length"], aircraft.STOP_LENGTH_MAX, d)

    def test_art_length_is_not_capped(self):
        """絵の胴は実物の長さのまま（length_of）。上限は表の length だけ。"""
        for spec, want in ((aircraft.SPEC, 11), (aircraft.PROP, 20), (aircraft.JET, 27), (aircraft.LARGE, 45)):
            self.assertEqual(aircraft.length_of(spec), want, spec["name"])
            self.assertEqual(aircraft.table_length(spec), min(want, 16), spec["name"])


class AirlinerRetireYearTest(unittest.TestCase):
    """引退年の値（#732）。どの年にも買える・3 世代を重ねないの決まりは test_vehicle_eras.py。"""

    @classmethod
    def setUpClass(cls):
        cls.planes = {s["dir"]: yaml.safe_load(read(OBJ, "vehicle", "air", s["dir"], s["stem"] + ".yaml")) for s in aircraft.PRODUCTION}

    def test_retire_years(self):
        """引退年は L*（90 升）が 100% を超え始める年（docs/airport.md。#732）。
        引退年が無いのは最後の世代（A350）だけ。今の 4 機の引退年は小型 1936・プロペラ 1953・ジェット 1967・大型 2021。"""
        want = dict(airliner=1936, airliner_dc3=1942, airliner_constellation=1948, airliner_prop=1953, airliner_comet=1960,
                    airliner_jet=1967, airliner_727=1971, airliner_dc10=1976, airliner_a300=2004, airliner_md90=2021, airliner_large=2021)
        for d, year in want.items():
            self.assertEqual(self.planes[d]["retire_year"], year, d)
        self.assertEqual([d for d, p in self.planes.items() if "retire_year" not in p], ["airliner_a350"])


class OnewaySignTest(unittest.TestCase):
    """誘導路の一方通行の標識（#563）。"""

    def test_table_and_art_are_what_the_script_writes(self):
        self.assertEqual(read(OBJ, "airport", sign.NAME, sign.NAME + ".yaml"), sign.table())
        with Image.open(os.path.join(OBJ, "airport", sign.NAME, sign.NAME + ".png")) as im:
            self.assertEqual(im.convert("RGB").tobytes(), sign.sheet().tobytes())

    def test_cells(self):
        """dat が引くセルと、そのセルの絵（列 i は標識の向き n・s・w・e。矢印は反対を指す）。"""
        t = table(sign.NAME, sign.NAME)
        self.assertEqual(t["image"], {i: f"oneway_sign.0.{i}" for i in range(4)})
        self.assertEqual(t["icon"], "> oneway_sign.1.0")
        self.assertRegex(t["cursor"], r"^oneway_sign\.1\.1,0,-\d+$")  # 高さは tools/test_signals.py が見る（#1162）
        with Image.open(os.path.join(OBJ, "airport", sign.NAME, sign.NAME + ".png")) as im:
            for i, point in enumerate(("s", "n", "e", "w")):
                cell = im.convert("RGB").crop((i * 256, 0, (i + 1) * 256, 256))
                self.assertEqual(cell.tobytes(), sign.arrow_cell(point).tobytes(), i)
            # カーソルは、矢印（s）を 28px 下へ動かした物（本体の 16px 下げと合わせて 44px。#610）
            expected = Image.new("RGB", (256, 256), sign.air.CLEAR)
            expected.paste(sign.arrow_cell("s").crop((0, 0, 256, 256 - 28)), (0, 28))
            self.assertEqual(im.convert("RGB").crop((256, 256, 512, 512)).tobytes(), expected.tobytes())

    def test_table(self):
        t = table(sign.NAME, sign.NAME)
        self.assertEqual((t["obj"], t["waytype"], t["single_way"], t["no_foreground"]), ("roadsign", "air", 1, 1))
        cells = doc_rows()[t["name"]]
        self.assertEqual((cells[4], cells[5], cells[8]), (str(t["cost"]), str(t["maintenance"]), str(t["intro_year"])))

    def test_arrow_points_to_the_passable_direction(self):
        """image[i] は標識の向き n・s・w・e。通れるのは反対の向きなので、矢印の先（頭の根元の幅の広い所）はそちら。"""
        for i, point in enumerate(("s", "n", "e", "w")):
            off = sign.OFFSETS[0]
            a, c = sign.LENGTH / 2 - sign.HEAD_L + 0.001, off + sign.HEAD_W / 2 - 0.005
            u, v = {"s": (0.5 + c, 0.5 + a), "n": (0.5 + c, 0.5 - a), "e": (0.5 + a, 0.5 + c), "w": (0.5 - a, 0.5 + c)}[point]
            self.assertGreater(sign.depth(sign.POINTS[i], u, v), 0, point)
            self.assertEqual(sign.POINTS[i], point)
            # 尾の側の同じ所（反対向きの矢印なら頭の根元）は、矢印の外
            self.assertLess(sign.depth(sign.POINTS[i], 1 - u, v) if point in "ew" else sign.depth(sign.POINTS[i], u, 1 - v), -sign.LINE, point)

    def test_arrow_is_white_with_a_thin_dark_edge(self):
        """矢印の中は白、縁は暗い線で、誘導路の舗装（升の真ん中から 0.20）と中心の黄色い線の間に収まる（#940）。"""
        for i, point in enumerate(sign.POINTS):
            with Image.open(os.path.join(OBJ, "airport", sign.NAME, sign.NAME + ".png")) as im:
                cell = im.convert("RGB").crop((i * 256, 0, (i + 1) * 256, 256))
            colours = cell.getcolors(1 << 16)
            white = sum(n for n, c in colours if min(c) > 200 and c != airport.CLEAR)
            dark = sum(n for n, c in colours if max(c) < 110)
            self.assertGreater(white, 400, point)
            self.assertTrue(80 < dark < white, (point, white, dark))
            px = cell.load()
            for y in range(256):
                for x in range(256):
                    if px[x, y] != airport.CLEAR:
                        u, v = tile_uv(x, y)
                        across = abs((u if point in "ns" else v) - 0.5)
                        self.assertTrue(0.02 < across < airport.WAYS["taxiway"]["half"], (point, x, y))


class ToolbarTest(unittest.TestCase):
    def test_air_toolbar(self):
        menu = read(ROOT, "config", "menuconf.tab")
        # 段の番号は、ほかの乗り物の段が入るとずれるので、AIRTOOLS の行から読む
        m = re.search(r"toolbar\[0\]\[\d+\]=toolbar\[(\d+)\],52,,AIRTOOLS,airtools\.txt", menu)
        self.assertTrue(m, "AIRTOOLS の入口が無い")
        lines = re.findall(r"(?m)^toolbar\[%s\]\[\d+\]=(\S+)" % m.group(1), menu)
        self.assertEqual(lines, ["ways(16,0)", "ways(16,1)", "signs(16)", "general_tool[17],53,,16", "buildings(33,16)",
                                 "buildings(34,16)", "buildings(35,16)", "toolbar[14],96,,LARGEAIRPORTTOOLS,airtools.txt",
                                 "scripts(airport)"])

    def test_every_air_object_is_in_exactly_one_toolbar(self):
        """飛行機の物は、上の欄の自動の行（icon がある物）か大型の欄の行（icon が無い物）の、ちょうど 1 つに出る（#1780）。

        icon の無い道・建物は、本体の自動の行が飛ばす。車庫は行を書いても出ない（tool_build_depot_t は物の icon しか使わない）。
        """
        menu = read(ROOT, "config", "menuconf.tab")
        rows = re.findall(r"(?m)^toolbar\[14\]\[\d+\]=general_tool\[(\d+)\],(\d+),,(\S+)", menu)
        names = [name for _, _, name in rows]
        self.assertEqual(len(names), len(set(names)), "大型の欄に同じ名前が 2 回ある")
        numbers = [int(n) for _, n, _ in rows]
        self.assertEqual(sorted(numbers), sorted(set(numbers)))
        objects = {o["name"]: o for o in list_check.source_objects(ROOT)
                   if o.get("waytype", "").lower() == "air" and o["obj"].lower() in ("way", "building", "roadsign")}
        self.assertTrue(set(names) <= set(objects), set(names) - set(objects))
        for name, o in objects.items():
            with self.subTest(name=name):
                depot = o.get("type", "").lower() == "depot"
                self.assertEqual("icon" in o, name not in names, "icon のある物は上の欄だけ、無い物は大型の欄の行だけ")
                if name in names:
                    self.assertFalse(depot, "車庫は大型の欄に行を書いても出ない")
                    tool = rows[names.index(name)][0]
                    self.assertEqual(tool, {"way": "14", "building": "19"}[o["obj"].lower()])
        for _, number, name in rows:   # 行の絵は、その物のシートから作る（番号の取り違えを見る）
            path = draw_gui.OBJECT_ICONS[int(number)][0]
            with open(os.path.join(ROOT, path[:-len(".png")] + ".yaml"), encoding="utf-8") as f:
                self.assertEqual(yaml.safe_load(f)["name"], name, (number, path))

    def test_large_shoulder_button(self):
        """路肩の道具のボタンは、description.tab の menu と icon が menuconf・絵の名前と合わないと、黙って消える。"""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "tool", "large_shoulder", "description.tab"), encoding="utf-8") as f:
            desc = dict(ln.strip().split("=", 1) for ln in f if "=" in ln and not ln.startswith("#"))
        self.assertEqual(desc["menu"], "airport_large")
        with open(os.path.join(root, "config", "menuconf.tab"), encoding="utf-8") as f:
            self.assertRegex(f.read(), r"(?m)^toolbar\[14\]\[\d+\]=scripts\(airport_large\)$")
        with open(os.path.join(root, "objects", "gui", "cursor_large_shoulder.dat"), encoding="utf-8") as f:
            self.assertIn(f"Name={desc['icon']}\n", f.read())


if __name__ == "__main__":
    unittest.main()
