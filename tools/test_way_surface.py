"""道路・軌道・運河の質感（ami_way_surface.py。#988）の検査。Blender は使わない。MIT License。"""
import json
import math
import os
import sys
import types
import unittest
from unittest import mock

import numpy as np
from PIL import Image

import ami_way
import ami_way_hooks
import ami_way_surface as surface
from test_rail_art import pinkish

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HALF_ROAD, BANK = 9.0 * surface.M, 5 - 9.5 * surface.M
P = 6.5
NS, EW = [(0, -P), (0, P)], [(-P, 0), (P, 0)]
CORNERS = ((5, 5), (5, -5), (-5, 5), (-5, -5))
STEP = 1.6 / 255  # 目で分からない差（線形の値）
CELL, CLEAR = 512, (231, 255, 255)
PAVED = {"pak256_road_city": "infra/road", "pak256_road_inter": "infra/road", "pak256_tram_track": "infra/tram"}
FLOORS = {name: "infra/road" for name in ("pak256_road_bridge", "pak256_road_elev", "pak256_road_tunnel")}  # 街どうしの道路と同じ舗装の床


def at_night(level):
    """灰色の段（8 段きざみの値）が、いちばん暗い夜に見える (赤, 緑, 青)。本体の calc_base_pal_from_night_shift と、16 ビットの色への切り捨て"""
    r, b = int(level * 8 * 0.75 ** 4), int(level * 8 * 0.83 ** 4)
    return r & ~7, r & ~3, b & ~7


def levels(name):
    """シートの道のコマの画素の (灰色の段, 数) と、色の並び。舗装は、灰色で段が PAVED_TOP 以下の画素"""
    with Image.open(os.path.join(ROOT, {**PAVED, **FLOORS}[name], name, name + ".png")) as image:
        sheet = image.convert("RGB")
    sheet.paste(CLEAR, (0, 0, 2 * CELL, CELL))  # アイコンとカーソル
    colors = sheet.getcolors(sheet.width * sheet.height)
    found = {}
    for n, c in colors:
        if c != CLEAR and max(c) - min(c) <= 24 and max(c) >> 3 <= ami_way_hooks.PAVED_TOP:
            found[c[1] >> 3] = found.get(c[1] >> 3, 0) + n
    return found, colors


def band(image, side):
    """升の辺（"n" など）の線の上の色"""
    lo, hi = (int((v + surface.REACH) * surface.DENSITY) for v in (-5, 5))
    return {"s": image[lo, lo:hi], "n": image[hi, lo:hi], "w": image[lo:hi, lo], "e": image[lo:hi, hi]}[side]


class WaySurfaceTest(unittest.TestCase):
    def test_changing_the_tool_redraws(self):
        self.assertIn("ami_way_surface.py", ami_way.TOOL_FILES)

    def test_way_json_uses_a_known_look(self):
        for group, names in (("road", {**surface.ROADS, **surface.SETTS, **surface.DIRTS, **surface.MIDS}), ("canal", surface.CANALS), ("tram", surface.TRAMS)):
            for folder in os.listdir(os.path.join(ROOT, "infra", group)):
                path = os.path.join(ROOT, "infra", group, folder, "way.json")
                if os.path.exists(path):
                    with open(path, encoding="utf-8") as f:
                        spec = json.load(f)
                    if spec["kind"] in (group, "road_bridge", "road_elevated", "road_tunnel", "canal_tunnel", "canal_elevated", "canal_bridge") and "look" in spec:
                        self.assertIn(spec["look"], names, folder)

    def test_road_tiles_join(self):
        """直線・十字・斜めの、隣り合う升の辺の色が同じ"""
        for name, look in surface.ROADS.items():
            draw = lambda paths, corners=(), half=HALF_ROAD: surface.road_image(look, paths, corners, half, paths, 1.0, False)
            straight, cross = draw([NS]), draw([NS, EW], CORNERS)
            for a, b in ((band(straight, "n"), band(straight, "s")), (band(straight, "n"), band(cross, "s")), (band(cross, "n"), band(straight, "s"))):
                road = slice(int((5 - HALF_ROAD + 0.1) * surface.DENSITY), int((5 + HALF_ROAD - 0.1) * surface.DENSITY))
                self.assertLess(np.abs(a - b)[road].mean(), STEP, name)

    def test_canal_tiles_join(self):
        for name, look in surface.CANALS.items():
            def draw(cell, arms):
                edge = surface.canal_edge(cell, arms, BANK, look["stone"][1])
                bank = np.where((edge.into > -0.5 * surface.M)[..., None], surface.coping_image(look, edge), surface.bank_image(look, edge))
                return np.where((edge.into > 0)[..., None], surface.water_image(look, edge), bank)
            straight, tee, side = draw("ns", "ns"), draw("nse", "nse"), draw("ew", "ew")
            for a, b in ((band(straight, "n"), band(straight, "s")), (band(straight, "n"), band(tee, "s")), (band(side, "w"), band(tee, "e"))):
                self.assertLess(np.abs(a - b).mean(), STEP, name)

    def test_manholes_only_where_ways_meet(self):
        """直線の升にはマンホールを置かない（同じ絵が並んで列に見える）"""
        at = int((1.0 + surface.REACH) * surface.DENSITY)
        for name, look in ((n, v) for n, v in surface.ROADS.items() if v["gutter"]):
            ring = lambda paths, corners=(): surface.road_image(look, paths, corners, HALF_ROAD, paths, 1.0, False)[at, at + int(0.22 * surface.DENSITY)].mean()
            self.assertGreater(ring([NS, EW], CORNERS), 1.2 * ring([NS]), name)

    def test_no_manhole_on_arc_corners(self):
        """弧の曲がり（円弧の 1 本の経路）にはマンホールを置かない（#1776）。経路の端が升の辺と認められず行き止まり扱いになるので、条件が要る"""
        t = np.radians(np.linspace(180, 270, 25))
        arc = [(5 + 5 * math.cos(a), 5 + 5 * math.sin(a)) for a in t]
        arc = [(arc[0][0], arc[0][1] + 1.5)] + arc + [(arc[-1][0] + 1.5, arc[-1][1])]  # AMI の arc() と同じ、接線の向きの延長
        draw = lambda: surface.road_image(surface.ROADS["patched"], [arc], (), HALF_ROAD, [arc], 1.0, False)
        placed = surface.MANHOLE
        with_place = draw()
        try:
            surface.MANHOLE = (100.0, 100.0)  # 升の外
            np.testing.assert_array_equal(with_place, draw())
        finally:
            surface.MANHOLE = placed

    def test_ruts_are_the_same_on_both_lanes(self):
        """直線の升のわだちは、中心線の左右で同じ（上りと下りで道が違って見えない）"""
        for name in surface.ROADS:
            look = dict(surface.ROADS[name], gutter=None, crack=(0.0, 0.0), mark=(surface.ROADS[name]["mark"][0], 0.0))  # 左右で違うひびとむらは描かない
            draw = lambda v: surface.road_image(v, [NS], (), HALF_ROAD, [NS], 1.0, False)
            dark = draw(dict(look, rut=0.0)) - draw(look)
            self.assertLess(np.abs(dark - dark[:, ::-1]).max(), STEP, name)

    def ruts_of(self, name, paths):
        """わだちの暗さ（描いた面と、わだちを描かない面の差）。街の道路は側溝とマンホールを描かない"""
        look = dict(surface.ROADS[name], gutter=None, crosswalk=False)
        draw = lambda v: surface.road_image(v, paths, (), HALF_ROAD, paths, 1.0, False)
        return draw(dict(look, rut=0.0)) - draw(look)

    def test_junction_ruts_join_the_straight_at_the_edges(self):
        """丁字・十字の口の辺では、わだちが直線の升と同じ位置と濃さ（升の境で帯が切れない。丁字の枝も同じ）"""
        for name in surface.ROADS:
            tee, cross = self.ruts_of(name, [EW, [(0, -P), (0, 0)]]), self.ruts_of(name, [NS, EW])
            for side in "nsew":
                straight = band(self.ruts_of(name, [NS if side in "ns" else EW]), side)
                self.assertGreater(straight.max(), 4 * STEP, name)
                self.assertLess(np.abs(band(cross, side) - straight).max(), STEP, f"{name} 十字 {side}")
            for side in "sew":
                straight = band(self.ruts_of(name, [NS if side == "s" else EW]), side)
                self.assertLess(np.abs(band(tee, side) - straight).max(), STEP, f"{name} 丁字 {side}")

    def test_turns_are_drawn_without_piling_up(self):
        """右左折の弧を描き、重なる所は直線の帯より濃くしない"""
        lo, hi = (int((v + surface.REACH) * surface.DENSITY) for v in (-2.4, 2.4))
        for name in surface.ROADS:
            north, east = self.ruts_of(name, [NS])[lo:hi, lo:hi], self.ruts_of(name, [EW])[lo:hi, lo:hi]
            cross = self.ruts_of(name, [NS, EW])[lo:hi, lo:hi]
            self.assertLess(cross.max(), np.maximum(north, east).max() + STEP, name)
            self.assertGreater((cross - np.maximum(north, east)).max(), 2 * STEP, name)  # 直線の帯の外に弧がある

    def test_through_ruts_stay_in_the_middle_of_a_junction(self):
        """丁字の枝の無い側の直進の帯は、升の中ほどでも残る（薄くしても消さない。#1159）"""
        at = lambda v: int((v + surface.REACH) * surface.DENSITY)
        for name in surface.ROADS:
            tee, straight = self.ruts_of(name, [EW, [(0, -P), (0, 0)]]), self.ruts_of(name, [EW])
            col = slice(at(-0.2), at(0.2))
            for off in (4.0 * surface.M, 5.9 * surface.M):
                row = slice(at(off) - 2, at(off) + 3)
                self.assertGreater(tee[row, col].max(), (surface.TURN_THROUGH - 0.15) * straight[row, col].max(), name)

    def test_every_corner_has_both_turns(self):
        """十字の 4 つの角のすべてで、小回りと大回りの弧の中ほどが暗い"""
        at = lambda v: int((v + surface.REACH) * surface.DENSITY)
        ends = ((0, -5), (5, 0), (0, 5), (-5, 0))
        for name in surface.ROADS:
            dark = self.ruts_of(name, [NS, EW])
            for e1, e2 in zip(ends, ends[1:] + ends[:1]):
                for side in (1, -1):
                    for off in (4.0 * surface.M, 5.9 * surface.M):
                        path = surface.turn_path(e1, e2, side, off)
                        x, y = path[len(path) // 2]
                        self.assertGreater(dark[at(y) - 1:at(y) + 2, at(x) - 1:at(x) + 2].max(), 2 * STEP, f"{name} {e1} {e2} {side} {off:.2f}")

    def test_near_distance_matches_the_distance(self):
        path = surface.turn_path((0, -5), (5, 0), -1, 4.0 * surface.M)
        np.testing.assert_array_equal(np.minimum(surface.distance(path), 0.42), surface.distance_near(path, 0.42))

    def test_turn_paths_end_on_the_straight_ruts(self):
        """弧の両端は、直進の帯の位置と向き（升の辺の車線の点）"""
        for side in (1, -1):
            for off in (4.0 * surface.M, 5.9 * surface.M):
                path = surface.turn_path((0, -5), (5, 0), side, off)
                self.assertAlmostEqual(path[1][0], side * off)
                self.assertAlmostEqual(path[1][1], -5)
                self.assertAlmostEqual(path[0][0], side * off)  # 升の外へは直線の向きに延びる
                self.assertAlmostEqual(path[-2][0], 5)
                self.assertAlmostEqual(path[-2][1], -side * off)

    def test_snow_goes_around_square_corners(self):
        """角を丸めない十字でも、路肩の雪が升の辺で直線の道とつながる"""
        draw = lambda paths: surface.road_image(surface.ROADS["smooth"], paths, (), HALF_ROAD, paths, 1.0, True)
        side = slice(int((5 - HALF_ROAD) * surface.DENSITY), int((5 - HALF_ROAD + 0.8) * surface.DENSITY))
        straight, cross = band(draw([NS]), "n"), band(draw([NS, EW]), "n")
        self.assertGreater(straight[side].mean(), 0.15)
        self.assertLess(np.abs(straight - cross)[side].mean(), 0.02)

    def test_snow_is_narrower_on_a_narrowed_road(self):
        """斜めのセル（横が lane 倍の道）は、路肩の雪の幅も同じ倍率にする"""
        def amount(lane):
            draw = lambda snow: surface.road_image(surface.ROADS["smooth"], [NS], (), HALF_ROAD * lane, [NS], lane, snow)
            road = slice(int((surface.REACH - HALF_ROAD * lane) * surface.DENSITY), int((surface.REACH + HALF_ROAD * lane) * surface.DENSITY))
            return (draw(True) - draw(False))[:, road].sum()
        self.assertAlmostEqual(amount(0.7) / amount(1.0), 0.7, delta=0.1)

    def test_junction_has_no_center_or_stop_line(self):
        """丁字・十字の升は中央線と停止線を描かず、路側線はそのまま"""
        dropped = [([(-7.0, 0.0), (7.0, 0.0)], 0.0, kind) for kind in ("center", "cdash", "cdash_wide", "stop")]
        edge = [([(-7.0, 1.0), (7.0, 1.0)], 1.0), ([(-7.0, 1.0), (7.0, 1.0)], 1.0, "dash")]
        self.assertEqual(surface.drop_junction_lines(dropped + edge), edge)

    def test_crosswalk_only_at_junctions(self):
        """横断歩道は丁字・十字の街の道路だけに出る"""
        look, bare = surface.ROADS["patched"], dict(surface.ROADS["patched"], crosswalk=False)
        draw = lambda v, paths: surface.road_image(v, paths, (), HALF_ROAD, paths, 1.0, False)
        for paths, painted in (([NS], False), ([EW, [(0, -P), (0, 0)]], True), ([NS, EW], True)):
            self.assertEqual(not np.array_equal(draw(look, paths), draw(bare, paths)), painted, paths)

    def test_install_road_drops_the_junction_lines(self):
        """AMI の build_road に渡す白線が、丁字・十字だけで減る"""
        seen = []

        def build_road(paths, lines, scale=1.0, corners=(), hw=1.0, groups=(), wear_paths=None, skin=None, prof=None):
            seen.append(lines)
            return [{"pname": p} for p in ("asphalt", "oil", "wear0", "wear1", "wear2")]

        scope = {"build_road": build_road, "PAVED_HALF": HALF_ROAD, "ROAD_HW": 1.0, "DIAG_EDGE": 1.0}
        ami = type("R", (), {"road_sheet": types.FunctionType((lambda: None).__code__, scope)})
        removed = []
        surface.install_road(ami, "patched", least=1)
        lines = [(NS, 0.0, "center")]
        bpy = mock.MagicMock()
        with mock.patch.dict(sys.modules, {"bpy": bpy}):
            bpy.data.objects.remove = lambda ob, do_unlink: removed.append(ob["pname"])
            for paths in ([NS], [NS, EW]):
                self.assertEqual(scope["build_road"](paths, lines, prof={"paved_edge": True}), [{"pname": "asphalt"}])
            # 舗装の端の無い道（高架・橋・坑口）は、走行跡の板を外さない
            self.assertEqual(len(scope["build_road"]([NS], lines, prof={})), 5)
        self.assertEqual(seen, [lines, [], lines])
        self.assertEqual(removed, ["oil", "wear0", "wear1", "wear2"] * 2)

    def test_every_way_has_the_same_pavement(self):
        """街の道路・街どうしの道路の真ん中（わだちの無い所）と、軌道のレールの間の色が同じ"""
        quiet = dict(rut=0.0, crack=(0.0, 0.0))
        at = slice(int((surface.REACH - 0.15) * surface.DENSITY), int((surface.REACH + 0.15) * surface.DENSITY))
        tram = surface.tram_image(surface.TRAMS["setts"], [NS], 1.0)[:, at]
        for name, look in surface.ROADS.items():
            road = surface.road_image(dict(look, **quiet), [NS], (), HALF_ROAD, [NS], 1.0, False)[:, at]
            self.assertLess(np.abs(road - tram).max(), 1e-6, name)

    def test_tram_stones_join(self):
        """直線・曲がりの軌道の、升の辺の色が同じ"""
        arc = [(5 - 5 * np.cos(t), 5 - 5 * np.sin(t)) for t in np.radians(np.linspace(-8, 98, 28))]
        look = surface.TRAMS["setts"]
        straight, curve = surface.tram_image(look, [NS], 1.0), surface.tram_image(look, [arc], 1.0)
        mid = slice(int((5 - 1.6 * surface.M) * surface.DENSITY), int((5 + 1.6 * surface.M) * surface.DENSITY))
        self.assertLess(np.abs(band(straight, "n") - band(straight, "s"))[mid].mean(), STEP)
        self.assertLess(np.abs(band(straight, "s") - band(curve, "n"))[mid].mean(), 3 * STEP)

    def test_cobble_tram_has_the_road_stones(self):
        """石の軌道（#1464）の床は、下に敷く石畳の道と同じ石だけ（直線も丁字も、夏も雪も）"""
        look, stones = surface.TRAMS["cobble"], surface.SETTS["setts"]
        arc = [(-5 + 5 * math.cos(t), -5 + 5 * math.sin(t), 0) for t in np.linspace(0, math.pi / 2, 24)]
        east = [(0, 0, 0), (5, 0, 0)]
        chord = [arc[0], arc[-1]]  # 弧の経路の床は、端を結んだ向きの石（弧の石は道だけ。#1697）
        for paths, laid in (([NS], [NS]), ([NS, east], [NS, east]), ([arc], [chord])):
            for snow in (False, True):
                tram = surface.tram_cobble_image(look, paths, 1.0, snow)
                road = surface.paving_setts(stones, laid, surface.exits(paths), np.zeros_like(surface.X), snow)
                self.assertLess(np.abs(tram - road).max(), 1e-6, (len(paths), snow))
        summer, winter = (surface.tram_cobble_image(look, [NS], 1.0, snow).mean() for snow in (False, True))
        self.assertNotAlmostEqual(summer, winter, places=3)

    def test_level_pavement(self):
        """7 の段は 6 に下がる。明るい所・草の色・透明の色は変わらず、only では舗装の明るさの画素だけが変わる"""
        rgb = np.array([[(60, 58, 57)] * 4 + [CLEAR, (60, 90, 40), (120, 120, 118), (200, 196, 190)]] * 4, np.uint8)
        out = ami_way_hooks.level_pavement(rgb)
        self.assertEqual(set((out[:, :4] >> 3).ravel()), {6})
        self.assertTrue((out[:, 4:6] == rgb[:, 4:6]).all())
        self.assertTrue((out[:, 6:, 1] >> 3 == rgb[:, 6:, 1] >> 3).all())
        crack = ami_way_hooks.level_pavement(np.full((2, 2, 3), 35, np.uint8))
        self.assertEqual(set((crack >> 3).ravel()), {ami_way_hooks.PAVED_LOW})
        shade = np.full((2, 2, 3), 27, np.uint8)
        self.assertTrue((ami_way_hooks.level_pavement(shade, only=True, lift=False) >> 3 == shade >> 3).all())  # 坑口の中の影は残す
        only = ami_way_hooks.level_pavement(rgb, only=True)
        self.assertTrue((only[:, 4:] == rgb[:, 4:]).all())
        self.assertEqual(set((only[:, :4] >> 3).ravel()), {6})

    def test_grain_pavement(self):
        """粒は路面の暗い灰だけに入り、3 色が同じ段の 3〜6 になる。白線・雪・草・透明の色は変わらず、表は (32, 64) ずらしても同じ"""
        table = ami_way_hooks.grain_table()
        self.assertEqual(table.shape, (64, 128))
        np.testing.assert_allclose(table, np.roll(table, (32, 64), (0, 1)), atol=1e-9)
        rest = np.array([[CLEAR, (255, 255, 255), (220, 224, 230), (60, 90, 40), (64, 64, 64),
                          (60, 40, 32), (40, 40, 48), (23, 23, 23)]] * 64, np.uint8)  # 暗くても、色があるか下限より暗ければ路面でない
        np.testing.assert_array_equal(ami_way_hooks.grain_pavement(rest), rest)
        out = ami_way_hooks.grain_pavement(np.full((64, 128, 3), 48, np.uint8))
        self.assertTrue((out[..., 0] == out[..., 1]).all() and (out[..., 1] == out[..., 2]).all())
        self.assertEqual(set((out >> 3).ravel()), {3, 4, 5, 6})

    def test_level_canal(self):
        """水面は、赤・緑・青が一緒に段を上り下りする（緑のまだらが出ない）。草・石・透明の色は変わらない"""
        water = [(54, 97, 113), (54, 97, 110), (57, 97, 113), (52, 92, 108), (68, 108, 124)]
        rest = [CLEAR, (90, 120, 60), (150, 150, 148)]
        out = ami_way_hooks.level_canal(np.array([water + rest], np.uint8))[0]
        self.assertEqual({(int(g) - int(r), int(b) - int(r)) for r, g, b in out[:len(water)]}, {(40, 56)})
        self.assertEqual([tuple(int(v) >> 3 for v in c) for c in out[len(water):]], [tuple(v >> 3 for v in c) for c in rest])


class SettRoadTest(unittest.TestCase):
    """石畳の道（SETTS。#1408）"""

    def draw(self, paths, corners=(), snow=False, look=None):
        return surface.road_image(look or surface.SETTS["setts"], paths, corners, HALF_ROAD, paths, 1.0, snow)

    def test_tiles_join(self):
        """直線・丁字・十字の、隣り合う升の辺の色が同じ"""
        straight, cross = self.draw([NS]), self.draw([NS, EW], CORNERS)
        road = slice(int((5 - HALF_ROAD + 0.1) * surface.DENSITY), int((5 + HALF_ROAD - 0.1) * surface.DENSITY))
        for a, b in ((band(straight, "n"), band(straight, "s")), (band(straight, "n"), band(cross, "s")), (band(cross, "n"), band(straight, "s"))):
            self.assertLess(np.abs(a - b)[road].mean(), 2 * STEP)

    def test_flat_stones_only_at_junctions(self):
        """歩いて渡る所の平らな石は、丁字・十字だけに出る"""
        bare = dict(surface.SETTS["setts"], crosswalk=False)
        for paths, flat in (([NS], False), ([EW, [(0, -P), (0, 0)]], True), ([NS, EW], True)):
            self.assertEqual(not np.array_equal(self.draw(paths), self.draw(paths, look=bare)), flat, paths)

    def test_level_setts(self):
        """赤だけが 1 段上の赤紫と青寄りを作らず、透明の色は変わらない"""
        rgb = np.array([[(100, 92, 101), (90, 92, 130), (112, 106, 90), CLEAR]] * 8, np.uint8)
        out = ami_way_hooks.level_setts(rgb).astype(int)
        r, g, b = (out[..., i] >> 3 for i in range(3))
        opaque = (out != CLEAR).any(axis=2)
        self.assertFalse(((r > g) & (b >= g) & opaque).any())
        self.assertFalse(((b > g) & opaque).any())
        self.assertTrue((out[:, 3] == CLEAR).all())

    def test_committed_colors(self):
        """コミット済みの絵は、街の道路と同じ形（透明の所）で、赤紫に寄る画素がほとんど無い"""
        def load(name):
            with Image.open(os.path.join(ROOT, "infra", "road", name, name + ".png")) as image:
                return image.convert("RGB")
        cobble, city = load("pak256_road_cobble"), load("pak256_road_city")
        a, b = np.array(cobble), np.array(city)
        a[:CELL, :2 * CELL] = b[:CELL, :2 * CELL] = CLEAR  # アイコンとカーソル
        np.testing.assert_array_equal((a == CLEAR).all(axis=2), (b == CLEAR).all(axis=2))
        bad, total = pinkish(cobble.getcolors(cobble.width * cobble.height))
        self.assertLess(bad / total, 0.005)
        road = (b != CLEAR).any(axis=2)
        self.assertGreater((np.abs(a.astype(int) - b)[road].sum(axis=1) > STEP).mean(), 0.2)  # 路面が街の道路と違う

    def test_arc_corner_cells(self):
        """石畳の道・街の道路・土の道の直角の曲がりは、弧のコマ（列 5〜8）を指す（#1697・#1776）"""
        for name in ("pak256_road_cobble", "pak256_road_city", "pak256_road_dirt"):
            with open(os.path.join(ROOT, "infra", "road", name, name + ".dat"), encoding="utf-8") as f:
                lines = f.read().splitlines()
            for key, columns in (("image[sw]", "5"), ("image[nw]", "6"), ("image[ne]", "7"), ("image[se]", "8")):
                for season, row in ((0, 2), (1, 6)):
                    self.assertIn(f"{key}[{season}]={name}.{row}.{columns},-128,-64", lines)

    def test_level_setts_snow(self):
        """雪の行（下の半分）の明るい所は level_track でそろえ、上の半分の明るい石は黄みを残す"""
        rgb = np.full((4, 1, 3), (205, 200, 185), np.uint8)
        out = ami_way_hooks.level_setts(rgb).astype(int)
        track = ami_way_hooks.level_track(rgb, CLEAR).astype(int)
        track[..., 0] = np.minimum(track[..., 0], track[..., 1])
        np.testing.assert_array_equal(out[2:], track[2:])
        self.assertGreater(out[0, 0, 0], out[0, 0, 2])  # 上の半分は赤が青より上（灰色にならない）

    def test_level_per_object(self):
        """石畳の道と石の軌道だけが level_setts。土とコンクリートの道は粒を足す専用の関数（#1616）。路面軌道の "setts" は pave のまま"""
        chosen = {}
        for kind in ("road", "tram"):
            for name in os.listdir(os.path.join(ROOT, "infra", kind)):
                path = os.path.join(ROOT, "infra", kind, name, "way.json")
                if os.path.exists(path):
                    with open(path, encoding="utf-8") as f:
                        spec = json.load(f)
                    if "look" in spec:
                        chosen[name] = ami_way_hooks.road_level(spec["kind"], spec["look"])
        self.assertIn("pak256_tram_track", chosen)
        self.assertEqual({n for n, f in chosen.items() if f is ami_way_hooks.level_setts}, {"pak256_road_cobble", "pak256_tram_track_cobble"})
        self.assertEqual({n for n, f in chosen.items() if f is ami_way_hooks.level_dirt}, {"pak256_road_dirt"})
        self.assertEqual({n for n, f in chosen.items() if f is ami_way_hooks.level_concrete}, {"pak256_road_concrete"})

    def test_city_road_order(self):
        """年代設定を切った地図は一覧の最初を使うので、舗装が city_road[0]。年は 1920 で切れ目なくつながる"""
        with open(os.path.join(ROOT, "config", "simuconf.tab"), encoding="utf-8") as f:
            rows = dict(line.strip().split(" = ", 1) for line in f if line.startswith("city_road["))
        self.assertEqual(rows, {"city_road[0]": "pak256_road_city,1920,2999", "city_road[1]": "pak256_road_cobble,0,1920"})

    def test_intercity_road_order(self):
        """街どうしの道も最初の行が年代設定を切った地図の道。石畳 → 街の道路 → 街どうしの道路が 1920・1930 で切れ目なくつながる（#1675）"""
        with open(os.path.join(ROOT, "config", "simuconf.tab"), encoding="utf-8") as f:
            rows = dict(line.strip().split(" = ", 1) for line in f if line.startswith("intercity_road["))
        self.assertEqual(rows, {"intercity_road[0]": "pak256_road_city,1920,1930",
                                "intercity_road[1]": "pak256_road_inter,1930,2999",
                                "intercity_road[2]": "pak256_road_cobble,0,1920"})


class RoadGrainTest(unittest.TestCase):
    """土の道とコンクリートの道の粒（#1616）"""

    def test_steps_keep_hue_and_skip_clear_and_icons(self):
        """3 色に同じ量（8 の倍数）だけ足し引きし、透明の色とアイコン・カーソルのセルは変えない"""
        sheet = np.full((2 * CELL, 3 * CELL, 3), CLEAR, np.uint8)
        sheet[:CELL] = (96, 80, 56)  # 土の色
        sheet[CELL:] = (136, 136, 128)  # コンクリートの版の色
        sheet[CELL:CELL + 100] = CLEAR
        for level, row in ((ami_way_hooks.level_dirt, 0), (ami_way_hooks.level_concrete, CELL)):
            with self.subTest(level.__name__):
                before = sheet.copy()
                if level is ami_way_hooks.level_concrete:
                    before = ami_way_hooks.level_setts(before)
                diff = level(sheet).astype(int) - before
                self.assertGreater((diff[row:row + CELL] != 0).any(axis=2).mean(), 0.1)
                self.assertEqual(int((diff % 8 != 0).sum()), 0)
                self.assertTrue((diff == diff[..., :1]).all())
                self.assertEqual(int((diff[:CELL, :2 * CELL] != 0).sum()), 0)
                self.assertEqual(int((diff[CELL:CELL + 100] != 0).sum()), 0)

    def test_tables_join_across_tiles(self):
        """粒の表は隣の升のずれ（縦 64・横 128）で一致し、升の境で模様が切れない"""
        for look, pick in ami_way_hooks.ROAD_GRAIN.items():
            for aspect, strength in pick.items():
                with self.subTest(look=look, aspect=aspect):
                    table = ami_way_hooks.road_grain_table(look, aspect, strength)
                    self.assertTrue(table.any())
                    self.assertTrue((np.roll(table, ami_way_hooks.ROAD_GRAIN_TILE, (0, 1)) == table).all())

    def test_stones_on_dark_slope_cell(self):
        """わだちはセルの地の明るさから見分けるので、影になる坂の暗いセルにも小石と強い粒が付く"""
        sheet = np.full((CELL, 4 * CELL, 3), (88, 72, 48), np.uint8)
        sheet[:, 3 * CELL:] = (80, 64, 40)  # 暗い坂のセル
        sheet[200:240, 3 * CELL:] = (64, 48, 32)  # その中のわだち
        diff = ami_way_hooks.level_dirt(sheet).astype(int) - sheet
        self.assertGreater((np.abs(diff[:, 3 * CELL:, 0]) >= 16).mean(), 0.05)
        self.assertLessEqual(int(np.abs(diff[210:230, 3 * CELL:]).max()), 8)

    def test_snow_keeps_white_and_one_step(self):
        """雪の行は、土の道の白い雪を変えず、コンクリートの版の版の差を 1 段までにする（ひびを描くと升ごとの黒い筋になる）"""
        sheet = np.full((8 * CELL, 3 * CELL, 3), CLEAR, np.uint8)
        sheet[4 * CELL:] = (224, 232, 240)
        self.assertTrue((ami_way_hooks.level_dirt(sheet) == sheet).all())
        sheet[4 * CELL:] = (112, 112, 112)
        diff = ami_way_hooks.level_concrete(sheet).astype(int) - ami_way_hooks.level_setts(sheet)
        self.assertTrue(diff.any())
        self.assertLessEqual(int(np.abs(diff).max()), 8)
        grain = ami_way_hooks._grain_steps(sheet, "concrete")["grain"]
        inside = (slice(4 * CELL, None), slice(None))
        self.assertTrue((diff[inside][..., 0] == 8 * np.clip(grain[inside], -1, 1)).mean() > 0.95)

    def test_chips_on_joint_edges(self):
        """目地の線の縁には欠けが出る"""
        sheet = np.full((CELL, 3 * CELL, 3), (136, 136, 128), np.uint8)
        joint = sheet.copy()
        joint[100::128] = (88, 88, 80)
        with mock.patch.dict(ami_way_hooks.ROAD_GRAIN, {"concrete": dict(chip=2)}):
            plain = ami_way_hooks.level_concrete(sheet).astype(int) - ami_way_hooks.level_setts(sheet)
            cut = ami_way_hooks.level_concrete(joint).astype(int) - ami_way_hooks.level_setts(joint)
        self.assertFalse(plain.any())
        self.assertTrue(cut[99::128].any() or cut[101::128].any())


class ConcreteRoadTest(unittest.TestCase):
    """コンクリートの道（MIDS。#1530）"""

    def draw(self, paths, **kw):
        look = dict(surface.MIDS["concrete"], through=(), **kw)
        return surface.road_image(look, paths, (), HALF_ROAD, paths, 1.0, False)

    def test_tiles_join(self):
        """直線・十字の、隣り合う升の辺の色が同じ（版の割りとわだちが切れない）"""
        straight, cross = self.draw([NS]), self.draw([NS, EW])
        road = slice(int((5 - HALF_ROAD + 0.1) * surface.DENSITY), int((5 + HALF_ROAD - 0.1) * surface.DENSITY))
        for a, b in ((straight, straight), (straight, cross), (cross, straight)):
            self.assertLess(np.abs(band(a, "n") - band(b, "s"))[road].mean(), STEP)

    def test_crossing_tracks_do_not_pile_up(self):
        """十字・丁字の真ん中のわだちは、2 方向が重なる所も 1 方向の所より濃くない。丁字の真ん中は、口のある側が十字と同じ"""
        bare = dict(rut=(0, 0, 0))
        dark = lambda paths: (self.draw(paths, **bare) - self.draw(paths)).max(axis=2)
        cross, tee = dark([NS, EW]), dark([NS, [(0.0, 0.0), (5.0, 0.0)]])
        at = lambda v: int((v + surface.REACH) * surface.DENSITY)
        wheel = surface.WHEELS[0] * surface.M
        one, both = cross[at(0.6), at(wheel)], cross[at(wheel), at(wheel)]
        self.assertGreater(one, 0)
        self.assertLessEqual(both, one + 1e-6)
        inner = slice(at(0.2), at(HALF_ROAD - 0.1))
        np.testing.assert_allclose(tee[inner, inner], cross[inner, inner], atol=1e-6)


class ConcreteSheetTest(unittest.TestCase):
    def test_no_white_paint(self):
        """コンクリートの道の絵に白い線（中央線・停止線）が無い。数字の描いてあるアイコンとカーソルの所は見ない"""
        with Image.open(os.path.join(ROOT, "infra", "road", "pak256_road_concrete", "pak256_road_concrete.png")) as image:
            a = np.array(image.convert("RGB"))
        a[:CELL * 3 // 4, :4 * CELL] = CLEAR
        white = (a.min(axis=2) > 200) & ~(a == CLEAR).all(axis=2)
        self.assertEqual(int(white.sum()), 0)


class DirtRoadTest(unittest.TestCase):
    """土の道（DIRTS。#1408）"""

    def load(self, name):
        with Image.open(os.path.join(ROOT, "infra", "road", name, name + ".png")) as image:
            a = np.array(image.convert("RGB"))
        a[:CELL, :2 * CELL] = CLEAR  # アイコンとカーソル
        return a

    def test_drawn_surface(self):
        """路面の平面の絵: 縁は透け、中は塗り、隣の升とつながり、わだちは暗く、緑が出ない"""
        out = surface.road_image(surface.DIRTS["dirt"], [NS], (), HALF_ROAD, [NS], 1.0, False)
        self.assertEqual(out.shape[2], 4)
        at = lambda x: int((x + surface.REACH) * surface.DENSITY)
        rows = slice(at(-5.0), at(5.0))
        self.assertTrue((out[rows, at(HALF_ROAD - 0.05), 3] == 0).all())
        self.assertTrue((out[rows, at(-HALF_ROAD + 0.05), 3] == 0).all())
        self.assertTrue((out[rows, at(-1.0):at(1.0), 3] == 1).all())
        np.testing.assert_allclose(out[at(-5.0), :], out[at(5.0), :], atol=0.03)
        luma = out[rows, :, 1].mean(axis=0)
        self.assertLess(luma[at(4.0 * surface.M)], luma[at(0.0)] * 0.9)
        solid = out[..., 3] > 0.5
        self.assertFalse((out[..., 1] > out[..., 0])[solid].any())

    def test_install_road_keeps_only_the_bed(self):
        """歩道・縁石・線などの部品を外して、路面の床だけを残す"""
        def build_road(paths, lines, scale=1.0, corners=(), hw=1.0, groups=(), wear_paths=None, skin=None, prof=None):
            return [{"pname": p} for p in ("asphalt", "shoulder", "line", "slush0", "edge_curb")]

        scope = {"build_road": build_road, "PAVED_HALF": HALF_ROAD, "ROAD_HW": 1.0, "DIAG_EDGE": 1.0}
        ami = type("R", (), {"road_sheet": types.FunctionType((lambda: None).__code__, scope)})
        surface.install_road(ami, "dirt", least=1)
        with mock.patch.dict(sys.modules, {"bpy": mock.MagicMock()}):
            self.assertEqual(scope["build_road"]([NS], [], prof={}), [{"pname": "asphalt"}])

    def test_edges_are_cut(self):
        """縁は抜いて地面を見せる（街の道路より塗る所が少ないが、半分以上は残る）"""
        dirt, city = ((self.load(n) != CLEAR).any(axis=2) for n in ("pak256_road_dirt", "pak256_road_city"))
        self.assertLess(dirt.sum(), city.sum() * 0.95)
        self.assertGreater(dirt.sum(), city.sum() * 0.5)

    def test_no_grass(self):
        """緑を塗らない（砂漠や雪の土地の地面と合わなくなる）"""
        a = self.load("pak256_road_dirt").astype(int)
        opaque = (a != CLEAR).any(axis=2)
        self.assertFalse(((a[..., 1] > a[..., 0]) & (a[..., 1] > a[..., 2]) & opaque).any())


class CommittedPavementTest(unittest.TestCase):
    def test_grey_day_and_night(self):
        """舗装の画素が、昼は赤紫にならず、夜は隣の段と赤だけがずれる段（RED_AT_NIGHT）を使わない"""
        night = {n: at_night(n) for n in (5, 6, 7)}
        self.assertEqual(night[5], night[6])
        self.assertGreater(night[7][0] - night[6][0], night[7][1] - night[6][1])  # 7 の段だけ赤が浮く
        for name in PAVED:
            with self.subTest(name):
                found, colors = levels(name)
                self.assertGreater(sum(found.values()), 10000)
                self.assertEqual(found.get(ami_way_hooks.RED_AT_NIGHT, 0), 0)
                self.assertLess(found.get(3, 0), sum(found.values()) * 0.05)  # 黒い粒はまれ
                bad, total = pinkish(colors)
                self.assertLess(bad / total, 0.005)

    def test_floors_at_night(self):
        """橋・高架の床は、赤紫に浮く段（RED_AT_NIGHT）の画素がほとんど無い（坑口はコンクリートがこの段を使うので見ない）"""
        for name in ("pak256_road_bridge", "pak256_road_elev"):
            with self.subTest(name):
                found = levels(name)[0]
                self.assertLess(found.get(ami_way_hooks.RED_AT_NIGHT, 0), sum(found.values()) * 0.01)

    def test_raised_leaf(self):
        """起こした跳ね橋の路面が、粒の無い 11 の段（下りた床 96 より 1 段暗い 88。欄干・桁を除いて、いちばん多い色）"""
        for road in ("city", "inter"):
            name = f"pak256_crossing_road_{road}_canal"
            with Image.open(os.path.join(ROOT, "infra", "crossing", name, name + ".png")) as image:
                sheet = image.convert("RGB")
            for row, col in ((1, 1), (1, 3), (3, 1), (3, 3)):  # 手前の桁（夏・雪 × 2 向き）
                cell = sheet.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
                top = max((n, c) for n, c in cell.getcolors(CELL * CELL) if c != CLEAR)[1]
                self.assertEqual([v >> 3 for v in top], [11, 11, 11], (name, row, col))

    def test_lowered_deck(self):
        """下りた跳ね橋の床は道の種類によらない灰色 96（夏と雪。夏は白線が無い）で、奥の端（絵の上半分）に継ぎ目の板 128 がある（#1657）"""
        for road in ("city", "inter"):
            name = f"pak256_crossing_road_{road}_canal"
            with Image.open(os.path.join(ROOT, "infra", "crossing", name, name + ".png")) as image:
                sheet = image.convert("RGB")
            for row, col in ((0, 0), (0, 2), (2, 0), (2, 2)):  # 奥の絵の下りた床（夏・雪 × 南北・東西）
                cell = sheet.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
                colors = [(n, c) for n, c in cell.getcolors(CELL * CELL) if c != CLEAR]
                self.assertEqual(max(colors)[1], (96, 96, 96), (name, row, col))
                if row == 0:
                    self.assertEqual(sum(n for n, c in colors if min(c) > 200), 0, (name, col))
                    far = cell.crop((0, 0, CELL, CELL // 2)).getcolors(CELL * CELL)
                    self.assertGreater(sum(n for n, c in far if c == (128, 128, 128)), 100, (name, col))

    def test_canal_water_is_as_bright_on_slopes(self):
        """運河の水面は、坂（橋の端も）の途中でも平らな升と同じ明るさ（違うと、坂の上と下の境が線に見える。#1276）"""
        slopes = [(1, c) for c in (0, 1, 2, 3, 5, 6, 7, 8)]
        ends = [(3, c) for c in (0, 1, 2, 3, 5, 6, 7, 8)]
        for name, cells, down in (("pak256_canal", slopes, 4), ("pak256_canal_elev", slopes, 8), ("pak256_canal_bridge", slopes + ends, 8)):
            with Image.open(os.path.join(ROOT, "infra", "canal", name, name + ".png")) as image:
                sheet = np.array(image.convert("RGB")).astype(int)

            def water(row, col):
                a = sheet[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL].reshape(-1, 3)
                a = a[(a[:, 2] - a[:, 0] >= 35) & (a.max(axis=1) < 200)]
                self.assertGreater(len(a), 3000, (name, row, col))
                return np.median(a, axis=0)

            for snow in (0, down):
                flat = water(snow, 3)
                for row, col in cells:
                    with self.subTest((name, row + snow, col)):
                        self.assertLessEqual(np.abs(water(row + snow, col) - flat).max(), 4)

    def test_canal_deck_has_no_dark_end_over_the_next_tile(self):
        """橋の端・橋・高架の水面の、升の南・東の辺の外へ出た画素に、日陰の端の面が無い（隣の地上の運河は先に描かれるので、暗い線で残る。#1276）"""
        # (行, 列, 辺, 床の高さの px)。端の坂は低い側（陸の側）。start は本体が坂の段の数だけ上へずらすので、絵の床は高さ 0（#1342）
        flat = [(0, 2, "s", 0), (0, 3, "e", 0)]
        ends = [(1, 0, "s", 0), (1, 1, "e", 0), (1, 5, "s", 0), (1, 6, "e", 0), (3, 0, "s", 0), (3, 3, "e", 0), (3, 5, "s", 0), (3, 8, "e", 0)]
        for name, cells in (("pak256_canal_elev", flat), ("pak256_canal_bridge", flat + ends)):
            with Image.open(os.path.join(ROOT, "infra", "canal", name, name + ".png")) as image:
                sheet = np.array(image.convert("RGB")).astype(int)
            for row, col, side, up in [(r + down, *rest) for down in (0, 8) for r, *rest in cells]:
                cell = sheet[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]
                dark = 0
                for x in range(285, 355) if side == "e" else range(157, 227):
                    edge = (320 - (x - 256) // 2 if side == "e" else 320 - (255 - x) // 2) - up
                    out = cell[edge:edge + 5, x]
                    dark += int(((out != CLEAR).any(axis=1) & (out[:, 2] < 90)).sum())
                with self.subTest((name, row, col)):
                    self.assertEqual(dark, 0)

    def test_no_mottling_on_steep_slopes(self):
        """太陽に向く急な坂（2 段の北・東）の舗装に、地より明るい段（8）の粒がまだらに出ない（#1159）"""
        # 上限は直した後（縁石の影の分。北は 300 ほど、東は 80 ほど）の上で、直す前（北は 770〜1360、東は 260〜800）の下
        for name, snow in (("pak256_road_city", 5), ("pak256_road_inter", 5), ("pak256_road_bridge", 9), ("pak256_road_elev", 9)):
            with Image.open(os.path.join(ROOT, "infra", "road", name, name + ".png")) as image:
                sheet = image.convert("RGB")
            for row, col, limit in ((1, 5, 500), (snow, 5, 500), (1, 8, 150), (snow, 8, 150)):
                with self.subTest((name, row, col)):
                    cell = sheet.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
                    bright = sum(n for n, c in cell.getcolors(CELL * CELL) if c != CLEAR and max(c) - min(c) <= 24 and c[1] >> 3 == 8)
                    self.assertLess(bright, limit)

    def test_grain_on_flat_and_slopes(self):
        """舗装に粒があり（右隣と段の違う画素が 4 割以上）、色はずれず、平らな所と坂で段の内訳がそろう（#1193）"""
        for name, snow in (("pak256_road_city", 5), ("pak256_road_inter", 5), ("pak256_road_bridge", 9), ("pak256_road_elev", 9)):
            with Image.open(os.path.join(ROOT, "infra", "road", name, name + ".png")) as image:
                sheet = np.array(image.convert("RGB")).astype(int)
            shares = {}
            for row, col in ((0, 2), (1, 5), (1, 8), (snow, 5), (snow, 8)):
                a = sheet[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]
                road = (a.max(axis=2) - a.min(axis=2) <= 7) & (a[..., 1] >= 20) & (a[..., 1] <= 55)
                step = a >> 3
                pair = road[:, :-1] & road[:, 1:]
                differ = (np.any(step[:, :-1] != step[:, 1:], axis=2) & pair).sum() / pair.sum()
                shift = ((step[..., 0] != step[..., 1]) | (step[..., 1] != step[..., 2])) & road
                shares[row, col] = np.array([(step[..., 1][road] == n).mean() for n in (3, 4, 5, 6)])
                with self.subTest((name, row, col)):
                    self.assertGreaterEqual(differ, 0.4)
                    self.assertEqual(shift.sum(), 0)
                    np.testing.assert_allclose(shares[row, col], shares[0, 2], atol=0.04)

    def test_pavement_is_lit_level(self):
        """舗装（道路と軌道の間）の材質は、明るくなる向きの坂を平らと同じ光にし、向きは AMI の太陽と同じ"""
        with open(os.path.join(ROOT, "tools", "ami_way_surface.py"), encoding="utf-8") as f:
            source = f.read()
        self.assertEqual(source.count("level=True)"), 1)  # 軌道の間
        self.assertEqual(source.count('level=look.get("level", True))'), 1)  # 道路。look に level が無ければ True
        for name, look in {**surface.ROADS, **surface.SETTS, **surface.DIRTS}.items():
            self.assertNotIn("level", look, name)
        for name, look in surface.MIDS.items():
            self.assertEqual(look["level"], "all", name)  # 暗くなる向きの坂も平らと同じ光
        x, y, z = surface.SUN
        self.assertAlmostEqual(x, y)
        self.assertLess(x, 0)
        self.assertAlmostEqual(z, np.cos(np.radians(50)))

    def test_same_tone(self):
        """どの道も、舗装でいちばん多い明るさの段が同じ"""
        top = {}
        for name in (*PAVED, *FLOORS):
            found = levels(name)[0]
            top[name] = max(found, key=found.get)
        self.assertEqual(set(top.values()), {6}, top)


if __name__ == "__main__":
    unittest.main()
