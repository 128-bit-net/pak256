"""滑走路・誘導路・エプロンの舗装の絵（夏と雪。#940）の検査（docs/airport.md の「舗装の絵」）。コミットした絵を見る。
絵がスクリプトの出力と同じかは test_air.py・test_air_large.py が見る。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import ast
import functools
import importlib.util
import os
import sys
import tempfile
import unittest

import numpy as np
import yaml
from PIL import Image

import test_air_large as t

large, small, da, pv = t.large, t.small, t.large.da, t.large.pv
N, E, S, W = large.N, large.E, large.S, large.W
CLEAR = np.array(large.CLEAR)
# 草の踏み跡は舗装でなく grass_field.py が描くので、形と灰色の決まりから外す（#1716）
WAYS = tuple(k for k in da.WAYS if k != "taxiway_grass") + tuple(large.WAYS)
SPECIALS = np.array(sorted(pv.SPECIAL))


def load_render_airport():
    path = os.path.join(t.OBJ, "airport", "blender", "render_airport.py")
    spec = importlib.util.spec_from_file_location("render_airport_for_test", path)
    module = importlib.util.module_from_spec(spec)
    old = list(sys.path)
    spec.loader.exec_module(module)
    sys.path[:] = old
    return module


def folder(key):
    return key if key in da.WAYS else large.FOLDER[key]


@functools.lru_cache(maxsize=None)
def sheet(key):
    with Image.open(os.path.join(t.OBJ, "airport", folder(key), key + ".png")) as im:
        return np.asarray(im.convert("RGB")).astype(int)


@functools.lru_cache(maxsize=None)
def table(key):
    return yaml.safe_load(t.read(t.OBJ, "airport", folder(key), key + ".yaml"))


def cell(key, ref):
    name, row, col = ref.split(".")
    assert name == key, ref
    row, col = int(row), int(col)
    return sheet(key)[row * 256:(row + 1) * 256, col * 256:(col + 1) * 256]


def way(key, r, season=0):
    """道の表が指す絵。season は 0 = 夏、1 = 雪。"""
    ref = table(key)["image"][da.RIBI[r]]
    return cell(key, ref[season] if isinstance(ref, dict) else ref)


def colour(key, r):
    return (lambda u, v: da.way_colour(key, r, u, v)) if key in da.WAYS else (lambda u, v: large.way_colour(key, r, u, v))


def shapes(key):
    """形の違う向きだけ（同じ形の向きは、同じ絵を指すことを test_same_shape_is_the_same_art が見る）。"""
    return range(16) if key in da.WAYS else sorted({large.same_shape(key, r) for r in range(16)})


def ends():
    """端の飾りの (物, 向き, x, y, 夏の絵, 雪の絵)。"""
    for key in large.BUILDINGS:
        for rot, rows in table(key)["backimage"].items():
            for y, row in rows.items():
                for x, ref in row.items():
                    ref = ref[0][0]
                    yield key, rot, x, y, cell(key, ref[0]), cell(key, ref[1])


def painted(a):
    return (a != CLEAR).any(-1)


def hue(a):
    """0 = 灰、1 = 白、2 = 黄、3 = 赤。"""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return np.where(r - b > 60, np.where(g < 110, 3, 2), np.where(a.min(-1) > 205, 1, 0))


def same_around(a):
    """まわり 8 画素が同じ値の画素。"""
    out = np.ones(a.shape, bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out &= np.roll(a, (dy, dx), (0, 1)) == a
    return out


class ShapeTest(unittest.TestCase):
    def test_painted_pixels_and_lines_are_where_the_shape_says(self):
        """塗る画素は、形の関数を画素の中心で調べた物と同じ（夏も雪も）。白・黄の線は、線の中の画素が線の色で、外の画素が線の色でない。"""
        for key in WAYS:
            for r in shapes(key):
                flat = np.asarray(da.ground_cell(colour(key, r))).astype(int)
                inner = same_around(hue(flat)) & same_around(painted(flat)) & painted(flat)
                for season in (0, 1):
                    art = way(key, r, season)
                    self.assertTrue((painted(art) == painted(flat)).all(), (key, r, season))
                    use = inner if season == 0 else inner & (hue(flat) > 0)      # 雪の色は白に数えるので、冬は線の中だけ
                    self.assertLessEqual((hue(art) != hue(flat))[use].sum(), 0.002 * max(use.sum(), 1), (key, r, season))

    def test_end_pieces_keep_the_shape(self):
        for key, rot, x, y, summer, winter in ends():
            o = large.BUILDINGS[key]
            f = large._frames(o["width"], o["length"])[rot][2]
            flat = np.asarray(da.ground_cell(lambda u, v: o["colour"](*f(x + u, y + v)))).astype(int)
            lamps = (x, y) in large.lamp_places(key, rot)
            for art in (summer, winter):
                self.assertTrue((painted(art) | ~painted(flat)).all(), (key, rot, x, y))
                if not lamps:
                    self.assertTrue((painted(art) == painted(flat)).all(), (key, rot, x, y))
                    line = same_around(hue(flat)) & (hue(flat) > 1)
                    self.assertTrue((hue(art) == hue(flat))[line].all(), (key, rot, x, y))
                else:
                    self.assertGreater((painted(art) & ~painted(flat)).sum(), 60, (key, rot, x, y))

    def test_coarse_search_finds_every_edge(self):
        """形を粗い目から調べる近道（pavement.shape）が、全部の点を調べた物と同じ（丸み・番号・細い線のある升）。"""
        looks = [("runway_large", W), ("taxiway_large", N | E), ("runway_shoulder_ew_n", N | W), ("taxiway_shoulder_outer_se", N)]
        looks = [large.way_look(*k) for k in looks] + [da.way_look("runway", E), large.building_look("runway_overrun", 3, 0, 0)]
        for i, look in enumerate(looks):
            got, mask = pv.shape(look)
            want = np.array([[pv.NONE if (c := look.colour(u, v)) is None else look.classes[c] for u in pv.C] for v in pv.C])
            self.assertLessEqual((got != want).sum(), 4, i)
            self.assertEqual(mask.tolist(), [look.colour(u, v) is not None for _, _, u, v in pv.centres()], i)

    def test_same_shape_is_the_same_art(self):
        """same_shape が「同じ形」と言う向きは、辺と中の点の色の並びが同じ。"""
        grid = [(i + 0.5) / 40 for i in range(40)]
        for key in large.WAYS:
            for r in range(16):
                s = large.same_shape(key, r)
                if s != r:
                    a, b = colour(key, r), colour(key, s)
                    self.assertTrue(all(a(u, v) == b(u, v) for u in grid for v in grid), (key, r, s))


class ColourTest(unittest.TestCase):
    def test_grey_does_not_turn_pink_or_green_in_16_bit(self):
        """灰色の画素は、8 段きざみに落としても赤と緑が同じ段で、青は同じ段か 1 段下（黄色い線の縁の混ざりだけが外れる）。
        雪の絵は、雪（青い）と混ざる縁があるので、赤が緑より上の段にならないこと（赤紫）だけを見る。特別な色はどちらにも無い。"""
        for key in WAYS + ("runway_overrun",):
            a = sheet(key)
            for season, rows in enumerate((range(4), range(5, a.shape[0] // 256))):          # 4 行は道具の絵とカーソル
                c = a[rows.start * 256:rows.stop * 256].reshape(-1, 3)
                c = c[painted(c)]
                self.assertFalse(np.isin(c[:, 0] << 16 | c[:, 1] << 8 | c[:, 2], SPECIALS).any(), key)
                grey = c[(c.max(1) - c.min(1) <= 18) & (c.max(1) < 180)] >> 3
                odd = grey[:, 0] > grey[:, 1]
                if season == 0:
                    odd = (grey[:, 0] != grey[:, 1]) | (grey[:, 2] > grey[:, 0]) | (grey[:, 0] - grey[:, 2] > 1)
                self.assertLess(odd.sum(), 0.004 * max(len(grey), 1) + 1, (key, season))

    def test_shoulder_icons_show_the_taxiway_and_differ(self):
        """誘導路の肩 4 種の道具の絵は、誘導路（黄色の線）と並べて描くので、互いに違う（肩の升だけだと 48px で同じに見える。#940）。"""
        icons = {}
        for key in ("taxiway_shoulder_nw", "taxiway_shoulder_se", "taxiway_shoulder_outer_nw", "taxiway_shoulder_outer_se"):
            c = sheet(key)[4 * 256:4 * 256 + 192, :192]
            icons[key] = c.tobytes()
            yellow = (c[..., 0] > 180) & (c[..., 1] > 140) & (c[..., 2] < 100) & painted(c)
            self.assertGreater(yellow.sum(), 50, key)
        self.assertEqual(len(set(icons.values())), 4)

    def test_apron_matches_the_stand(self):
        """エプロンの面の色は、駅・駐機場の舗装（CONCRETE）と同じくらい（目地は除く）。"""
        c = way("apron", 15).reshape(-1, 3)
        c = c[painted(c) & (c[:, 0] > 160)]
        for got, want in zip(c.mean(0), large.CONCRETE):
            self.assertAlmostEqual(got, want, delta=3)

    def test_texture_survives_the_8_step_colours(self):
        """粒は、8 段きざみの色でも残る（平らな面に戻らない）。強すぎもしない（草の地面のばらつきは 9〜12）。"""
        for key, r in (("runway", E | W), ("runway_large", E | W), ("taxiway", N | S), ("taxiway_large", N | S), ("apron", 15)):
            a = way(key, r)
            c = a[painted(a) & (hue(a) == 0)][:, 0]
            c = c[np.abs(c - np.median(c)) < 20]     # 線の縁の混ざりと目地の芯を除く
            self.assertGreater((c & 248).std(), 0.8, key)
            self.assertLess((c & 248).std(), 9, key)


class GrainTest(unittest.TestCase):
    def test_concrete_grain_survives_the_8_step_colours(self):
        """エプロンの粒は、ゲームの色でも横の隣と 2〜5 割が違う（#1202）。"""
        for key in ("apron", "apron_line"):
            a = sheet(key)[3 * 256:4 * 256, 3 * 256:]
            g, m = a & ~7, painted(a)
            pair = m[:, 1:] & m[:, :-1]
            differ = (g[:, 1:] != g[:, :-1]).any(-1)[pair].mean()
            self.assertGreater(differ, 0.2, key)
            self.assertLess(differ, 0.5, key)

    def test_grain_moves_the_three_colours_together_and_repeats_by_tile(self):
        base = np.full((256, 256, 3), (170, 170, 160), np.uint8)
        d = pv.grain_concrete(base).astype(int) - base
        self.assertTrue((d[..., :1] == d).all())
        self.assertEqual(sorted(np.unique(d)), [-8, 0, 8])
        np.testing.assert_array_equal(d[64:192, 128:], d[:128, :128])     # 隣の升（横 128・縦 64 ずれ）と同じ粒
        other = np.full((4, 4, 3), (120, 120, 112), np.uint8)
        np.testing.assert_array_equal(pv.grain_concrete(other), other)

    def test_buildings_have_the_same_grain_on_the_pavement(self):
        """駅・駐機場・乗り場の舗装にも、エプロンと同じくらいの粒がある（#1202）。コンクリートの色の横の隣どうしを見る。"""
        for key in ("air_stop", "air_stop_no_tower", "air_stop_large", "air_stop_large_busy", "heliport_single"):
            with Image.open(os.path.join(t.OBJ, "airport", key, key + ".png")) as im:
                a = np.asarray(im.convert("RGB")).astype(int)[:256]
            g = a & ~7
            flat = (g[..., 0] == g[..., 1]) & (g[..., 1] - g[..., 2] == 8) & np.isin(g[..., 1], (160, 168, 176))
            pair = flat[:, 1:] & flat[:, :-1]
            differ = (g[:, 1:] != g[:, :-1]).any(-1)[pair].mean()
            self.assertGreater(differ, 0.3, key)
            self.assertLess(differ, 0.5, key)

    def test_floor_grain_leaves_the_mixed_pixels_of_the_line(self):
        """格納庫の床の粒は、黄色い線と混ざる画素を変えない（床の点が 1 つでも欠ける画素は、床にしない。#1202）。"""
        ra = load_render_airport()
        with tempfile.TemporaryDirectory() as work:
            raw = np.zeros((768, 768, 4), np.uint8)
            raw[:] = (122, 122, 114, 255)
            raw[:, 300:307] = (230, 190, 40, 255)          # 1 倍の 100〜101 列が線。102 列は線と床が混ざる
            ground = np.full((768, 768), ra.GROUND_FLOOR, np.uint8)
            ground[:, 300:307] = 0
            Image.fromarray(raw).save(os.path.join(work, "b0_raw.png"))
            Image.fromarray(np.dstack([ground] * 3)).save(os.path.join(work, "b0_ground.png"))
            before, after = (np.asarray(f(work, "b0", 256).convert("RGB")) for f in (ra.full, ra.grained))
        np.testing.assert_array_equal(after[:, 100:103], before[:, 100:103])
        self.assertFalse(np.array_equal(after[:, 120:], before[:, 120:]))

    def test_buildings_get_the_grain_after_the_greys_are_levelled(self):
        """建物の絵の舗装の粒は、灰色の段をそろえた後に入れる（そろえる前だと、青が 2 段下の舗装が対象から外れる。#1202）。"""
        ra = load_render_airport()
        with tempfile.TemporaryDirectory() as work:
            Image.new("RGBA", (768, 768), (169, 167, 159, 255)).save(os.path.join(work, "a0_raw.png"))
            Image.new("RGB", (768, 768), (ra.GROUND_CONCRETE,) * 3).save(os.path.join(work, "a0_ground.png"))
            before = np.asarray(ra.level_greys(ra.full(work, "a0", 256)).convert("RGB"), int) & ~7
            after = np.asarray(ra.grained(work, "a0").convert("RGB"), int) & ~7
        changed = (before != after).any(-1).mean()
        self.assertGreater(changed, 0.1)
        self.assertLess(changed, 0.6)

    def test_floor_grain_keeps_the_slope_of_the_light(self):
        """床は、なだらかな明るさを段の輪郭にせず、暖かい灰にそろえる。面の外は変えない。"""
        rgb = np.repeat(np.linspace(104, 150, 128).astype(np.uint8)[None, :, None], 64, 0).repeat(3, 2)   # 左から右へ明るくなる
        floor = np.zeros((64, 128), bool)
        floor[:, :64] = True
        out = pv.grain_floor(rgb, floor).astype(int)
        np.testing.assert_array_equal(out[:, 64:], rgb[:, 64:])
        level = out[:, :64] & ~7
        self.assertTrue((level[..., 0] - level[..., 2] == 8).all())
        columns = level[..., 1].mean(0)
        self.assertGreater(columns[48:].mean(), columns[:16].mean() + 8)   # 明るさの傾きは残る

    def test_ground_mask_values_match(self):
        """地面のマスクの値は、モデル（parts_airport.py。Blender の中）と描く側（render_airport.py）で同じ。"""
        lines = {}
        for name in ("parts_airport.py", "render_airport.py"):
            text = t.read(t.OBJ, "airport", "blender", name)
            lines[name] = next(l.split("#")[0].strip() for l in text.splitlines() if l.startswith("GROUND_CONCRETE, GROUND_FLOOR ="))
        self.assertEqual(lines["parts_airport.py"], lines["render_airport.py"])


# 絵の上で隣り合う升: (物, 向き), (隣の物, 向き), 隣の側（E か S）
PAIRS = (
    (("runway", E | W), ("runway", E | W), E), (("runway", N | S), ("runway", N | S), S), (("runway", E), ("runway", E | W), E),
    (("runway", N | E | W), ("runway", E | W), E), (("taxiway", N | S), ("taxiway", N | S), S), (("taxiway", N | E | S), ("taxiway", N | S), S),
    (("taxiway", E | W), ("taxiway", S | W), E), (("apron", 15), ("apron", 15), E), (("apron", 15), ("apron", 15), S), (("apron_line", 15), ("apron", 15), E),
    (("runway_large", E | W), ("runway_large", E | W), E), (("runway_large", N | S), ("runway_large", N | S), S), (("runway_large", E | W), ("runway_large", W), E),
    (("runway_large", E | W), ("runway_shoulder_ew_s", E | W), S), (("runway_shoulder_ew_n", E | W), ("runway_large", E | W), S),
    (("runway_large", N | S), ("runway_shoulder_ns_e", N | S), E), (("runway_shoulder_ns_w", N | S), ("runway_large", N | S), E),
    (("runway_shoulder_ew_n", E | W), ("runway_shoulder_ew_n", N | W), E), (("taxiway_shoulder_nw", N | S), ("runway_shoulder_ew_n", N | W), S),
    (("taxiway_large", N | S), ("taxiway_large", N | S), S), (("taxiway_large", N | S), ("runway_large", N | E | W), S),
    (("taxiway_large", E | W), ("taxiway_large", S | W), E), (("taxiway_large", N | S), ("taxiway_large", N | E), S),
)


def strip(a, side, near):
    """升の side の辺の内側 near（升）の所に沿う、90 点の色の明るさ（舗装の無い所と線は NaN）。"""
    out = []
    for i in range(90):
        s = 0.05 + i / 100
        p = {E: (1 - near, s), W: (near, s), S: (s, 1 - near), N: (s, near)}[side]
        x, y = int(128 + (p[0] - p[1]) * 128), int(128 + (p[0] + p[1]) * 64)
        c = a[y, x]
        out.append(np.nan if (c == CLEAR).all() or hue(c) else c[0])
    return np.array(out, float)


class SeamTest(unittest.TestCase):
    def test_no_step_between_neighbours(self):
        """隣の升との境に段が無い: 辺の両側の、目地を避けた帯どうしの明るさが同じ（夏と、線の外に雪の残る冬）。"""
        for a, b, side in PAIRS:
            for season in (0, 1):
                p, q = (np.array([strip(way(*k, season), s, d / 1000) for d in range(18, 54, 6)]) for k, s in ((a, side), (b, large.OPP[side])))
                ok = ~np.isnan(p).any(0) & ~np.isnan(q).any(0)
                self.assertGreater(ok.sum(), 25, (a, b, season))
                step = p[:, ok].mean(0) - q[:, ok].mean(0)      # 中央の値で見る（線の縁・帯の継ぎ目に当たる点に引かれないように）
                self.assertLess(abs(np.median(step)), 1.3, (a, b, season))
                limit = 3.0 if "apron" in (a[0], b[0]) or "apron_line" in (a[0], b[0]) else 2.0   # エプロンは画面の粒（±8）がある（#1202）
                self.assertLess(np.median(np.abs(step)), limit, (a, b, season))

    def test_overrun_joins_the_runway(self):
        """滑走路の端の升と、過走帯の始めの升の、舗装の明るさがそろう。"""
        first = {(rot, x, y): art for key, rot, x, y, art, _ in ends() if key == "runway_overrun"}
        for rot, (x, y), r, side in ((0, (1, 3), S, N), (1, (3, 1), E, W), (2, (1, 0), N, S), (3, (0, 1), W, E)):
            a = np.nanmean([strip(way("runway_large", r), side, d / 1000) for d in range(18, 60, 6)])
            b = np.nanmean([strip(first[(rot, x, y)], large.OPP[side], d / 1000) for d in range(75, 130, 6)])
            self.assertLess(abs(a - b), 3.0, rot)


class OverrunTest(unittest.TestCase):
    def test_no_chips_of_chevrons(self):
        """過走帯の山形に、離れた小さな切れ端が無い（#992）。1 升 = 100 分割で塗り、つながった黄色の面の広さを見る。"""
        step, o = 0.01, large.BUILDINGS["runway_overrun"]
        half = o["width"] / 2
        left = {(i, j) for i in range(int(o["length"] / step)) for j in range(int(o["width"] / step))
                if o["colour"]((i + 0.5) * step, (j + 0.5) * step - half) == large.YELLOW}
        areas = []
        while left:
            stack, n = [left.pop()], 0
            while stack:
                i, j = stack.pop()
                n += 1
                for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    if q in left:
                        left.remove(q)
                        stack.append(q)
            areas.append(n * step * step)
        self.assertGreater(len(areas), 3)
        self.assertGreater(min(areas), 0.02, sorted(areas))


class WinterTest(unittest.TestCase):
    def snowy(self, summer, winter):
        return painted(winter) & (winter.min(-1) > 175) & (winter[..., 2] - winter[..., 0] > 8) & (np.abs(winter - summer).max(-1) > 12)

    def test_tables(self):
        """道は image[向き][0] が夏・[1] が雪（infra/ の道と同じ書き方）。エプロンは雪の残る縁が無いので 1 枚。"""
        for key in WAYS:
            image = table(key)["image"]
            for i, r in enumerate(da.RIBI):
                want = {0: f"{key}.{i // 4}.{i % 4}", 1: f"{key}.{i // 4 + 5}.{i % 4}"}
                self.assertEqual(image[r], want[0] if key.startswith("apron") else want, (key, r))
        for key in large.BUILDINGS:                        # 地面に敷く物は季節 2 枚（夏・雪）。4 枚だと温帯の冬の月に雪の絵が出る
            for layout in table(key)["backimage"].values():
                for row in layout.values():
                    for ref in row.values():
                        self.assertEqual(list(ref[0][0]), [0, 1], key)

    def test_snow_is_on_the_edge_only(self):
        """雪は舗装の外の縁と路肩だけ。飛行機の通る真ん中は、夏と同じ画素のまま。"""
        for key, r in (("runway", E | W), ("taxiway", N | S), ("runway_shoulder_ew_n", E | W), ("runway_shoulder_ns_e", N | S), ("taxiway_shoulder_nw", N | S),
                       ("taxiway_shoulder_outer_se", N)):
            self.assertGreater(self.snowy(way(key, r), way(key, r, 1)).sum(), 150, key)
        for key, r in (("runway_large", E | W), ("runway_large", N), ("taxiway_large", N | S)):   # 両脇に路肩がある升には、雪が無い
            self.assertTrue((way(key, r) == way(key, r, 1)).all(), (key, r))
        for key, half in (("runway", 0.30), ("taxiway", 0.13)):
            for r in (N | S, E | W):
                a, b = way(key, r), way(key, r, 1)
                for i in range(1, 60):
                    for c in (-half, 0.0, half):
                        u, v = (0.5 + c, i / 60) if r == N | S else (i / 60, 0.5 + c)
                        x, y = small.point(u, v)
                        self.assertEqual(a[y, x].tolist(), b[y, x].tolist(), (key, r, i, c))

    def test_end_pieces_have_snow(self):
        summer = winter = 0
        for key, rot, x, y, a, b in ends():
            winter += self.snowy(a, b).sum()
            summer += painted(a).sum()
        self.assertGreater(winter, 0.03 * summer)


class LampTest(unittest.TestCase):
    def test_model_has_the_same_numbers_as_the_table(self):
        """灯の列のモデル（bpy が要るので読み込めない）の値と、端の飾りの表の値が同じ。"""
        self.assertEqual(small.model_value("approach_lights", "PITCH"), large.LIGHT_PITCH)
        self.assertEqual(small.model_value("approach_lights", "TOP"), large.POLE_M)
        rows = small.model_value("approach_lights", "ROWS")
        self.assertEqual("".join(rows), large.LAMP_ROWS)
        self.assertEqual({rows[k][1] for k in "lmr"}, {-1, 0, 1})
        for key, o in large.BUILDINGS.items():
            for a, half in large.approach_rows(o["lights_from"], o["length"]):
                kind = "n" if half < 0.5 else "m" if o["width"] == 3 else "s"
                # 1 升の物では、列を升に収める（端から 0.02 升）
                self.assertEqual(int(rows[kind][0] / large.LIGHT_PITCH), int(min(half, o["width"] / 2 - 0.02) / large.LIGHT_PITCH), (key, a))

    def test_kinds_are_listed_alike(self):
        source = t.read(t.OBJ, "airport", "blender", "render_lights.py")
        kinds = [n.value.value for n in ast.parse(source).body if isinstance(n, ast.Assign) and n.targets[0].id == "KINDS"]
        self.assertEqual(kinds, [large.LAMP_ROWS])

    def test_rows_stand_in_the_right_tiles(self):
        """灯の列は、滑走路の端から 2.5・3.5 升の所の升に入る（向き 4 通り）。"""
        for key, count in (("runway_overrun", 4), ("approach_lights", 4)):
            o = large.BUILDINGS[key]
            for rot, (w, h, f) in enumerate(large._frames(o["width"], o["length"])):
                places = large.lamp_places(key, rot)
                self.assertEqual(len(places), count, (key, rot))
                for (x, y), kind in places.items():
                    self.assertTrue(0 <= x < w and 0 <= y < h)
                    a, c = f(x + 0.5, y + 0.5)
                    self.assertGreater(a, o["lights_from"])
                    self.assertAlmostEqual(c, {"l": -1, "r": 1}.get(kind, 0))


if __name__ == "__main__":
    unittest.main()
