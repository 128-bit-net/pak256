"""信号の表の検査（docs/signals.md）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import glob
import os
import re
import sys
import unittest

import numpy as np
import yaml
from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _dir in (("tools",), ("tools", "blender"), ("objects", "signal"), ("objects", "signal", "blender")):
    sys.path.insert(0, os.path.join(ROOT, *_dir))
import render_signals  # noqa: E402
import signal_icons  # noqa: E402
import signal_layout  # noqa: E402

L_SPECS = {s["key"]: s for s in signal_layout.SIGNALS}
ICON_TRACKS = ("rail", "monorail", "narrow", "wide")
ICON_KINDS = ("signal", "presignal", "prioritysignal", "longblocksignal", "choosesignal", "end_of_choose", "oneway")
ICON_DIFFERENCE = 0.10   # 閉塞と先行（違いは灯の数と点く色）が一番似ている（線路で 0.148）
SEMAPHORE_PAIR_DIFFERENCE = 0.05   # 腕木の閉塞と先行（本番の絵で 0.066）


def yaml_path(key):
    return os.path.join(ROOT, "objects", "signal", L_SPECS[key]["folder"], key + ".yaml")

CLEAR = (231, 255, 255)
DIRS = 4  # n・s・w・e
DIAGONALS = 8  # 曲がり NE・SE・NW・SW × 中の 2 向き（roadsign_t::calc_diagonal_index の順）
FRONT_DIRS = (0, 2)  # 灯りの面がこちらから見える向き（n・w）
FRONT_DIAGONALS = (0, 2, 3, 4, 5, 7)  # 面が見える斜めの絵。南東へ進む 1・6 だけが背中（objects/signal/signal_layout.py）
FOOT_HALF = 0.8 / 26.4  # 土台（1.6m 角）の半分（タイル）

FLAGS = ("is_signal", "is_presignal", "is_prioritysignal", "is_longblocksignal", "free_route", "end_of_choose", "single_way")
# 種類: (立てる表のキー, 状態の数, 建設費と維持費)。pak128 の同じ種類の信号と同じ値（#349）
KINDS = {
    "block": (("is_signal",), 2, 500),
    "pre": (("is_presignal",), 3, 1000),
    "priority": (("is_prioritysignal",), 3, 1000),
    "long": (("is_longblocksignal",), 2, 2000),
    "choose": (("is_signal", "free_route"), 2, 4000),
    "end": (("end_of_choose",), 1, 4000),
    "oneway": (("single_way",), 1, 250),
}
# 線路: (waytype, offset_left, 直線の中心から柱までの距離, 奥の側の c)。路面電車は架線柱の列（9.4m。#482）
RAIL = ("track", 6, 0.18, 0.30)
TRAM = ("tram_track", 11, 9.4 / 26.4, 0.5 - 9.4 / 26.4)
MONORAIL = ("monorail_track", 6, 0.18, 0.30)
NARROW = ("narrowgauge_track", 6, 0.18, 0.30)
WIDE = ("maglev_track", 6, 0.18, 0.30)
# 名前: (線路, 種類, 形, 登場年, 引退年)
SPECS = {
    "pak256_rail_signal": (RAIL, "block", "light", 1950, None),
    "pak256_rail_presignal": (RAIL, "pre", "light", 1950, None),
    "pak256_rail_prioritysignal": (RAIL, "priority", "light", 1950, None),
    "pak256_rail_longblocksignal": (RAIL, "long", "light", 1950, None),
    "pak256_rail_choosesignal": (RAIL, "choose", "light", 1950, None),
    "pak256_rail_end_of_choose": (RAIL, "end", "board", 1900, None),
    "pak256_rail_semaphore": (RAIL, "block", "arm", 1900, 1960),
    "pak256_rail_semaphore_presignal": (RAIL, "pre", "arm", 1900, 1960),
    "pak256_rail_semaphore_prioritysignal": (RAIL, "priority", "arm", 1900, 1960),
    "pak256_rail_semaphore_longblocksignal": (RAIL, "long", "arm", 1900, 1960),
    "pak256_rail_semaphore_choosesignal": (RAIL, "choose", "arm", 1900, 1960),
    "pak256_tram_signal": (TRAM, "block", "light", 1900, None),
    "pak256_monorail_signal": (MONORAIL, "block", "light", 1930, None),
    "pak256_narrow_signal": (NARROW, "block", "light", 1950, None),
    "pak256_wide_signal": (WIDE, "block", "light", 1950, None),
}
# 狭軌・広軌の腕木式（#1674。引退しない）
for _prefix, _line in (("narrow", NARROW), ("wide", WIDE)):
    for _suffix, _kind in (("", "block"), ("_presignal", "pre"), ("_prioritysignal", "priority"),
                           ("_longblocksignal", "long"), ("_choosesignal", "choose")):
        SPECS[f"pak256_{_prefix}_semaphore{_suffix}"] = (_line, _kind, "arm", 1900, None)
# モノレール・狭軌・広軌の残りの信号と、4 つの軌道の一方通行の標識（#1279）
for _prefix, _line in (("monorail", MONORAIL), ("narrow", NARROW), ("wide", WIDE)):
    for _suffix, _kind, _shape in (("presignal", "pre", "light"), ("prioritysignal", "priority", "light"),
                                   ("longblocksignal", "long", "light"), ("choosesignal", "choose", "light"),
                                   ("end_of_choose", "end", "board")):
        SPECS[f"pak256_{_prefix}_{_suffix}"] = (_line, _kind, _shape,
                                               1930 if _prefix == "monorail" else 1950 if _shape == "light" else 1900, None)
for _prefix, _line in (("rail", RAIL), ("monorail", MONORAIL), ("narrow", NARROW), ("wide", WIDE)):
    SPECS[f"pak256_{_prefix}_oneway"] = (_line, "oneway", "oneway", 1930 if _prefix == "monorail" else 1900, None)


def signals():
    for p in sorted(glob.glob(os.path.join(ROOT, "objects", "signal", "**", "*.yaml"), recursive=True)):
        if os.path.basename(os.path.dirname(p)) == "road_sign":   # 道路の信号機と標識は test_road_signs.py
            continue
        with open(p, encoding="utf-8") as f:
            yield p, yaml.safe_load(f)


def load_sheet(path):
    from PIL import Image
    with Image.open(path[:-5] + ".png") as im:
        return im.convert("RGB")


def cell(im, row, col):
    return im.crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256))


def straight_cell(im, state, d):
    return cell(im, 0, state * DIRS + d)


def diagonal_cell(im, state, i):
    return cell(im, 2 + state, i)


def drawn(c):
    """セル（RGB）の、透明色でない画素の真偽の面。"""
    import numpy as np
    return (np.asarray(c) != CLEAR).any(axis=2)


def is_red(r, g, b):
    return r > 150 and g < 90 and b < 90


def is_green(r, g, b):
    return g > 120 and r < 90 and b < 140


def is_yellow(r, g, b):
    return r > 200 and 150 < g and b < 90   # 夜に光る黄 FFFF53 も含む


class SignalTest(unittest.TestCase):
    def test_found(self):
        self.assertEqual(sorted(d["name"] for _, d in signals()), sorted(SPECS), "信号の表がそろわない")

    def test_kind_cost_and_years(self):
        for p, d in signals():
            _, kind, _, intro, retire = SPECS[d["name"]]
            keys, _, cost = KINDS[kind]
            self.assertEqual({k for k in FLAGS if k in d}, set(keys), f"{p}: 種類のキー")
            for k in keys:
                self.assertEqual(int(d[k]), 1, f"{p}: {k}")
            self.assertEqual((int(d["cost"]), int(d["maintenance"])), (cost, cost), p)
            self.assertEqual((d.get("intro_year"), d.get("retire_year")), (intro, retire), f"{p}: 登場年と引退年")

    def test_shape(self):
        for p, d in signals():
            key = os.path.basename(p)[:-5]
            self.assertEqual(d["obj"], "roadsign", p)
            (waytype, offset_left, _, _), kind, _, _, _ = SPECS[d["name"]]
            states = KINDS[kind][1]
            self.assertEqual(d["waytype"], waytype, p)
            self.assertEqual(int(d["offset_left"]), offset_left, f"{p}: offset_left（絵は右に描き、信号を左に立てる地図で反対の脇へ移す）")
            self.assertEqual(sorted(d["image"]), list(range(states * DIRS)), f"{p}: 絵が 状態 × 向き の数にならない")
            im = load_sheet(p)
            self.assertEqual(im.size, (256 * max(states * DIRS, DIAGONALS), 256 * (2 + states)), f"{p}: シートの大きさ")

            def has_art(c):
                return len(c.getcolors(c.width * c.height)) > 1

            for i in range(states * DIRS):
                self.assertEqual(str(d["image"][i]), f"{key}.0.{i}", f"{p}: image[{i}]")
                self.assertTrue(has_art(cell(im, 0, i)), f"{p}: 0 行 {i} 列が空")
            self.assertEqual(sorted(d["diagonal"]), list(range(states * DIAGONALS)), f"{p}: 斜めの絵の数")
            for i in range(states * DIAGONALS):
                row, col = 2 + i // DIAGONALS, i % DIAGONALS
                self.assertEqual(str(d["diagonal"][i]), f"{key}.{row}.{col}", f"{p}: diagonal[{i}]")
                self.assertTrue(has_art(cell(im, row, col)), f"{p}: {row} 行 {col} 列が空")
            self.assertEqual(str(d["icon"]).lstrip("> "), f"{key}.1.0", f"{p}: icon")
            self.assertRegex(str(d["cursor"]), rf"^{key}\.1\.1,0,-\d+$", f"{p}: cursor")
            self.assertTrue(has_art(cell(im, 1, 0)), f"{p}: 道具の絵が空")
            self.assertTrue(has_art(cell(im, 1, 1)), f"{p}: カーソルの絵が空")
            # カーソルは、置く絵（面が見える n の向きの青）を 28px 下へ動かした物（本体の 16px 下げと合わせて 44px。#610）
            from PIL import Image
            art = straight_cell(im, min(1, states - 1), 1 if kind == "oneway" else 0)   # 一方通行は青地の矢印が見える s
            expected = Image.new("RGB", (256, 256), CLEAR)
            expected.paste(art.crop((0, 0, 256, 256 - 28)), (0, 28))
            self.assertEqual(cell(im, 1, 1).tobytes(), expected.tobytes(), f"{p}: カーソルが置く絵の 28px 下になっていない")
            # 道具の絵は、192px の四角を左上の角から隙間なく置く（駅と同じ。#71）
            px = cell(im, 1, 0).load()
            for y in range(192):
                for x in range(192):
                    corner = (x < 24 or x > 167) and (y < 24 or y > 167)
                    self.assertTrue(corner or px[x, y] != CLEAR, f"{p}: 道具の絵の四角に透明色 ({x}, {y})")

    def test_icons_are_the_same_on_every_track(self):
        """同じ働きの道具の絵は、地の色のほかは 4 つの道（閉塞は路面電車も）で同じ（#1363）。地の色は道ごとに違うので、
        2 つの道で同じ色の画素が物の絵。その場所がどの組でも同じことを見る（どの 1 つの道だけ印が違っても、組の場所がずれる）。"""
        for suffix in ICON_KINDS:
            tracks = [t for t in (*ICON_TRACKS, "tram") if f"{t}_{suffix}" in L_SPECS]
            icons = {t: np.asarray(cell(load_sheet(yaml_path(f"{t}_{suffix}")), 1, 0), np.int16)[:192, :192] for t in tracks}
            same = {(a, b): np.abs(icons[a] - icons[b]).max(-1) <= 8 for i, a in enumerate(tracks) for b in tracks[i + 1:]}
            first = next(iter(same.values()))
            for (a, b), got in same.items():
                self.assertLess((got != first).mean(), 0.02, f"{suffix}: {a} と {b} で印が違う")
            self.assertGreater(np.logical_and.reduce(list(same.values())).mean(), 0.08, f"{suffix}: 道どうしで同じ物の絵が少ない")

    def test_icons_differ_by_kind(self):
        """並んだボタンで種類が見分けられる: 48px の道具の絵の 7 種（色灯と標識）は、どの 2 つも決めた割合より多く違う（#1363）。"""
        for track in ICON_TRACKS:
            icons = {}
            for suffix in ICON_KINDS:
                a = np.asarray(cell(load_sheet(yaml_path(f"{track}_{suffix}")), 1, 0), np.int16)[:192, :192]
                icons[suffix] = a.reshape(48, 4, 48, 4, 3).mean((1, 3))
            for i, a in enumerate(ICON_KINDS):
                for b in ICON_KINDS[i + 1:]:
                    share = (np.abs(icons[a] - icons[b]).max(-1) > 64).mean()
                    self.assertGreater(share, ICON_DIFFERENCE, f"{track}: {a} と {b} の道具の絵が似ている")

    def test_semaphore_icons_differ_by_kind(self):
        """腕木式の 5 種も見分けられる。閉塞と先行は腕の数だけが違うので、下限を低くする（#1363）。"""
        keys = ["rail_semaphore" + k for k in ("", "_presignal", "_prioritysignal", "_longblocksignal", "_choosesignal")]
        icons = {}
        for key in keys:
            a = np.asarray(cell(load_sheet(yaml_path(key)), 1, 0), np.int16)[:192, :192]
            icons[key] = a.reshape(48, 4, 48, 4, 3).mean((1, 3))
        for i, a in enumerate(keys):
            for b in keys[i + 1:]:
                floor = SEMAPHORE_PAIR_DIFFERENCE if (a, b) == tuple(keys[:2]) else ICON_DIFFERENCE
                self.assertGreater((np.abs(icons[a] - icons[b]).max(-1) > 64).mean(), floor, f"{a} と {b} の道具の絵が似ている")

    def test_semaphores_look_the_same_on_narrow_and_wide(self):
        """狭軌・広軌の腕木式は、置く絵・カーソルが線路の腕木式と同じで、道具の絵は地の色だけが違う（#1674）。"""
        for suffix in ("", "_presignal", "_prioritysignal", "_longblocksignal", "_choosesignal"):
            rail = load_sheet(yaml_path(f"rail_semaphore{suffix}"))
            for track in ("narrow", "wide"):
                other = load_sheet(yaml_path(f"{track}_semaphore{suffix}"))
                self.assertEqual(rail.size, other.size)
                back = other.copy()
                back.paste(cell(rail, 1, 0), (0, 256))
                diff = np.abs(np.asarray(back, np.int16) - np.asarray(rail, np.int16)).max(-1)
                self.assertLess((diff > 8).sum(), 20, f"{track}{suffix}: 線路の腕木式と違う")   # GPU の丸めの 1〜2 段は許す
                self.assertNotEqual(cell(other, 1, 0).tobytes(), cell(rail, 1, 0).tobytes(), f"{track}{suffix}: 道具の地の色が同じ")

    def test_narrow_and_wide_semaphore_icons_are_the_rail_art_of_the_same_kind(self):
        """狭軌・広軌の道具の絵の物の画素（地の色が違う 2 つで一致する所）は、同じ種類の線路の道具の絵と同じ。左側通行も（#1674）。"""
        for root in (os.path.join(ROOT, "objects", "signal"), os.path.join(ROOT, "left_traffic")):
            for suffix in ("", "_presignal", "_prioritysignal", "_longblocksignal", "_choosesignal"):
                icons = []
                for track in ("rail", "narrow", "wide"):
                    name = f"{track}_semaphore{suffix}"
                    path = os.path.join(root, f"{track}_semaphore", name + ".png")
                    with Image.open(path) as sheet:
                        icons.append(np.asarray(cell(sheet.convert("RGB"), 1, 0), np.int16)[:192, :192])
                rail, narrow, wide = icons
                thing = np.abs(narrow - wide).max(-1) <= 2
                self.assertGreater(thing.sum(), 500, f"{root} {suffix}: 物の画素が少ない")
                same = (np.abs(narrow - rail).max(-1) <= 8)[thing].mean()
                self.assertGreater(same, 0.99, f"{root} {suffix}: 線路の同じ種類の道具の絵と違う")

    def test_presignal_icon_is_yellow(self):
        """色灯の先行の道具の絵は、点いた灯が黄（閉塞と先行の違いの目印。#1363）。"""
        for track in ICON_TRACKS:
            lit = {}
            for suffix in ("signal", "presignal"):
                c = cell(load_sheet(yaml_path(f"{track}_{suffix}")), 1, 0).crop((0, 0, 192, 192))
                lit[suffix] = sum(is_yellow(*rgb) for rgb in c.get_flattened_data())
            self.assertGreater(lit["presignal"], lit["signal"] + 200, f"{track}: 先行の灯が黄でない")

    def test_board_icons_are_drawn(self):
        """標識の道具の絵は Blender を使わないので、コミットした絵が signal_icons.py の結果と一致する。"""
        for spec in L_SPECS.values():
            if spec["shape"] in ("board", "oneway"):
                got = cell(load_sheet(yaml_path(spec["key"])), 1, 0)
                self.assertEqual(got.tobytes(), signal_icons.tool_icon(spec, None).tobytes(), spec["key"])

    def test_icons_only_keeps_other_cells(self):
        """道具の絵のセルだけを書き換える口（render_signals.py --icons-only）は、ほかの画素を変えない。"""
        for spec in L_SPECS.values():
            sheet = load_sheet(yaml_path(spec["key"]))
            out = render_signals.with_icon(sheet, Image.new("RGB", (256, 256), (1, 2, 3)))
            back = out.copy()
            back.paste(cell(sheet, 1, 0), (0, 256))
            self.assertEqual(back.tobytes(), sheet.tobytes(), spec["key"])
            self.assertEqual(cell(out, 1, 0).getpixel((0, 0)), (1, 2, 3), spec["key"])

    def test_states_differ(self):
        """状態の絵が見分けられる（状態の取り違えを防ぐ）。

        色灯は面が見える向き（n・w）で点く色が状態の色だけ（0 = 赤・1 = 青・2 = 黄）、背中（s・e）は黒で状態が出ない
        （ユーザーの決定。#500）。腕木は腕の角度が背中からも分かるので、どの向きも状態ごとに違う絵。
        """
        lit = (is_red, is_green, is_yellow)
        for p, d in signals():
            _, kind, shape, _, _ = SPECS[d["name"]]
            states = KINDS[kind][1]
            im = load_sheet(p)
            cells = {(s, "straight", i): straight_cell(im, s, i) for s in range(states) for i in range(DIRS)}
            cells.update({(s, "diagonal", i): diagonal_cell(im, s, i) for s in range(states) for i in range(DIAGONALS)})
            if shape == "oneway":
                self._check_oneway_faces(d["name"], cells)
                continue
            if shape == "board":
                # 表（n・w）は白い板、裏（s・e）は白くない。4 向きは違う絵
                for i in range(DIRS):
                    colors = {rgb for _, rgb in cells[(0, "straight", i)].getcolors(256 * 256)}
                    white = any(min(rgb) > 190 and rgb != CLEAR for rgb in colors)
                    self.assertEqual(white, i in FRONT_DIRS, f"{d['name']}: straight[{i}] の表と裏")
                self.assertEqual(len({cells[(0, "straight", i)].tobytes() for i in range(DIRS)}), DIRS, p)
                continue
            for (state, line, i), c in cells.items():
                front = i in (FRONT_DIRS if line == "straight" else FRONT_DIAGONALS)
                msg = f"{d['name']}: 状態 {state} の {line}[{i}]"
                if shape == "light":
                    colors = {rgb for _, rgb in c.getcolors(256 * 256)}
                    found = [n for n, pred in enumerate(lit) if any(pred(*rgb) for rgb in colors)]
                    self.assertEqual(found, [state] if front else [], msg + " の点いている色")
                    if not front:
                        self.assertEqual(c.tobytes(), cells[(0, line, i)].tobytes(), msg + " の背中")
                else:
                    for other in range(state):
                        self.assertNotEqual(c.tobytes(), cells[(other, line, i)].tobytes(), msg + f" が状態 {other} と同じ")
            for s in range(states):
                self.assertEqual(len({straight_cell(im, s, i).tobytes() for i in range(DIRS)}), DIRS,
                                 f"{d['name']}: 状態 {s} の向き 4 つの絵が重なる")

    def _check_oneway_faces(self, name, cells):
        """一方通行の面: 直線と ne・sw の斜めは、通れない向き（n・w の面）が赤、通れる向き（s・e の面）が青。
        画面で横に走る se・nw の斜めは面の色で向きが読めないので、青地の矢印を左右へ向ける（添字 2・4 が左、3・5 が右）。"""
        def count(c, pred):
            return [(x, y) for y in range(256) for x in range(256) if pred(*c.getpixel((x, y)))]

        def blue(r, g, b):
            return b > 150 and r < 90

        for (_, line, i), c in cells.items():
            red_face = i in FRONT_DIRS if line == "straight" else i in (0, 7)
            red, blu = count(c, is_red), count(c, blue)
            msg = f"{name}: {line}[{i}]"
            self.assertGreater(len(red if red_face else blu), 20, msg + " の面の色")
            self.assertEqual(len(blu if red_face else red), 0, msg + " に反対の色がある")
            if line == "diagonal" and 2 <= i <= 5:   # 矢じりの側は、青地の中の白が高い（上下に広い）
                xs = [x for x, _ in blu]
                x0, x1 = min(xs), max(xs)
                ys = {}
                for x, y in blu:
                    ys.setdefault(x, []).append(y)
                white = {x: sum(min(c.getpixel((x, y))) > 160 for y in range(min(v), max(v) + 1)) for x, v in ys.items()}
                mid = (x0 + x1) / 2
                left, right = max(v for x, v in white.items() if x < mid), max(v for x, v in white.items() if x > mid)
                (self.assertGreater if i in (2, 4) else self.assertLess)(left, right, msg + " の矢印の向き")
                continue
            # 面の中の白（赤は横棒、青は矢印）: 上下か左右の、両側の 3px 以内に面の色がある明るい画素（白い縁は片側だけ）
            face = set(red if red_face else blu)

            def inside(x, y):
                return any(all(any((x + s * k * dx, y + s * k * dy) in face for k in (1, 2, 3)) for s in (1, -1))
                           for dx, dy in ((1, 0), (0, 1)))

            symbol = [(x, y) for x, y in count(c, lambda r, g, b: min(r, g, b) > 140) if inside(x, y)]
            self.assertGreater(len(symbol), 8, msg + " の白い記号が無い")

    def test_oneway_arrow_directions_and_icon(self):
        """斜めの矢印の向きの表と、道具の絵（大きく描いた青地の面）の矢印が上向きであること。"""
        sys.path.insert(0, os.path.join(ROOT, "objects", "signal"))
        import signal_layout as L
        self.assertEqual([L.diagonal_arrow(i) for i in range(DIAGONALS)], [None, None, -1, 1, -1, 1, None, None])
        for p, d in signals():
            if SPECS[d["name"]][2] != "oneway":
                continue
            icon = cell(load_sheet(p), 1, 0)
            px = icon.load()
            blue = [(x, y) for y in range(192) for x in range(192) if px[x, y][2] > 150 and px[x, y][0] < 90]
            self.assertGreater(len(blue), 200, f"{p}: 道具の絵に青地の面が無い")
            rows = {}
            for x, y in blue:
                rows.setdefault(y, []).append(x)
            white = {y: sum(min(px[x, y]) > 160 for x in range(min(xs), max(xs) + 1)) for y, xs in rows.items()}
            self.assertGreater(sum(white.values()), 100, f"{p}: 道具の絵に矢印が無い")
            widest = max(white, key=white.get)   # 矢じりの付け根が一番広い。軸より上にある
            self.assertLess(widest, (min(rows) + max(rows)) / 2 + 4, f"{p}: 道具の絵の矢印が上向きでない")

    def test_lit_lamps_glow_at_night(self):
        """点いた灯は、夜も同じ色で光る特別な色（赤・緑・黄）。面の見える向きの絵にだけあり、状態の色に合う（#964）。"""
        night = ((255, 33, 29), (1, 221, 1), (255, 255, 83))   # 状態 0 = 赤・1 = 緑・2 = 黄
        for p, d in signals():
            _, kind, shape, _, _ = SPECS[d["name"]]
            if shape in ("board", "oneway"):
                continue
            im = load_sheet(p)
            for state in range(KINDS[kind][1]):
                cells = [("straight", i, straight_cell(im, state, i), i in FRONT_DIRS) for i in range(DIRS)]
                cells += [("diagonal", i, diagonal_cell(im, state, i), i in FRONT_DIAGONALS) for i in range(DIAGONALS)]
                for line, i, c, front in cells:
                    colors = set(c.get_flattened_data())
                    found = [s for s, rgb in enumerate(night) if rgb in colors]
                    msg = f"{d['name']}: 状態 {state} の {line}[{i}] の夜に光る色"
                    if not front:
                        self.assertEqual(found, [], msg)
                    elif shape == "light":
                        self.assertEqual(found, [state], msg)
                    else:   # 腕木式は、閉じた腕の灯も並ぶことがあるので、状態の色を含むことだけ
                        self.assertIn(state, found, msg)

    def test_kinds_differ(self):
        """同じ軌道の種類は、赤の面の絵（n）が互いに違う（目印の描き落としを防ぐ）。"""
        seen = {}
        for p, d in signals():
            rail, _, shape, _, _ = SPECS[d["name"]]
            key = (rail, shape, straight_cell(load_sheet(p), 0, 0).tobytes())
            self.assertNotIn(key, seen, f"{d['name']} と {seen.get(key)} の絵が同じ")
            seen[key] = d["name"]

    def test_marks_drawn(self):
        """目印（優先の三角・長閉塞の板・選択の進路の灯）が、面の見える向きの灯りより下に白く出る。

        配線の箱やはしごの有無でも絵は変わるので、test_kinds_differ だけでは目印の描き落としを見つけられない。
        """
        for p, d in signals():
            rail, kind, shape, _, _ = SPECS[d["name"]]
            if shape in ("board", "oneway"):
                continue
            im, white = load_sheet(p), 0
            for i in FRONT_DIRS:
                px = straight_cell(im, 0, i).load()
                lamp = max(y for y in range(256) for x in range(256) if is_red(*px[x, y]))
                white += sum(min(px[x, y]) > 175 and max(px[x, y]) - min(px[x, y]) < 20 and px[x, y] != CLEAR
                             for y in range(lamp + 6, 256) for x in range(256))
            if kind in ("priority", "long", "choose"):
                self.assertGreaterEqual(white, 5, f"{d['name']}: 目印の白い画素が無い")
            else:
                self.assertEqual(white, 0, f"{d['name']}: 目印の無い種類に白い画素がある")

    def test_semaphore_arms(self):
        """腕木の角度。赤い腕は青と黄で上、黄の腕は青だけで上（黄の状態は「赤が上・黄が水平」。#500）。"""
        def top(c, pred):
            px = c.load()
            return min(y for y in range(256) if any(px[x, y] != CLEAR and pred(*px[x, y]) for x in range(256)))

        yellow_arm = lambda r, g, b: r > 170 and 120 < g < 230 and b < 70  # noqa: E731
        for p, d in signals():
            _, kind, shape, _, _ = SPECS[d["name"]]
            if shape != "arm":
                continue
            im = load_sheet(p)
            states = KINDS[kind][1]
            for i in FRONT_DIRS:
                red = [top(straight_cell(im, s, i), is_red) for s in range(states)]
                for s in range(1, states):
                    self.assertLess(red[s], red[0], f"{d['name']}: 状態 {s} の赤い腕が上がっていない ({i})")
                if states == 3:
                    yel = [top(straight_cell(im, s, i), yellow_arm) for s in range(states)]
                    self.assertLess(yel[1], yel[0], f"{d['name']}: 青で黄の腕が上がっていない ({i})")
                    self.assertEqual(yel[2], yel[0], f"{d['name']}: 黄で黄の腕が水平でない ({i})")

    def _foot(self, c):
        """セルの一番下の画素（土台の手前の角）から、柱のタイルの中の位置 (u, v) を逆に求める。

        タイルの座標 (u, v) は画面で x = 128 + (u - v) × 128、y = 128 + (u + v) × 64。土台の角は中心から u・v とも +FOOT_HALF。
        """
        on = drawn(c)
        bottom = int(on.any(axis=1).nonzero()[0][-1])
        xs = on[bottom].nonzero()[0]
        dx, dy = (int(xs.sum()) / len(xs) + 0.5 - 128) / 128, (bottom + 1 - 128) / 64
        return (dy + dx) / 2 - FOOT_HALF, (dy - dx) / 2 - FOOT_HALF

    def test_stands_on_the_right(self):
        """絵は進む向きの右の、出口の側の端に立つ。本体が n・e を車両の手前に描く順に合わせる（#221）。

        NS の線路は軸に沿う位置 a = v・直交する位置 c = u、EW は a = u・c = v。
        """
        # 向き: (軸, a, 手前の側か)。n・e は手前の側、s・w は奥の側。c は SPECS
        want = (("n", "NS", 0.14, True), ("s", "NS", 0.86, False), ("w", "EW", 0.14, False), ("e", "EW", 0.86, True))
        for p, d in signals():
            (_, _, side, far), kind, _, _, _ = SPECS[d["name"]]
            im = load_sheet(p)
            for s in range(KINDS[kind][1]):
                for i, (name, axis, a, near) in enumerate(want):
                    c = 0.5 + side if near else far
                    u, v = self._foot(straight_cell(im, s, i))
                    got_a, got_c = (v, u) if axis == "NS" else (u, v)
                    msg = f"{d['name']}: 状態 {s} の {name}"
                    self.assertAlmostEqual(got_a, a, delta=0.02, msg=msg + " の軸に沿う位置")
                    self.assertAlmostEqual(got_c, c, delta=0.02, msg=msg + " の立つ側")

    def test_height(self):
        """上端の高さが、決めた大きさ（docs/signals.md の「大きさ」）と合う。腕木は、腕を上げた青の絵が一番高い（#856）。"""
        sys.path.insert(0, os.path.join(ROOT, "objects", "signal"))
        import signal_layout as L
        tops = {"light": {2: 6.41, 3: 7.79}, "board": {1: 6.2}, "oneway": {1: 4.2}}
        for spec in L.SIGNALS:
            im = load_sheet(os.path.join(L.HERE, spec["folder"], spec["key"] + ".yaml"))
            states = L.states(spec)
            for row, col, (u, v), direction, state in L.cells(spec):
                got = int(drawn(cell(im, row, col)).any(axis=1).nonzero()[0][0])
                msg = f"{spec['key']}: {row} 行 {col} 列の上端"
                if spec["shape"] != "arm":   # 面は柱の中心から前後に少しずれる（1〜2px）
                    want = 128 + (u + v) * 64 - tops[spec["shape"]][states] * 5.94
                    if spec["shape"] in ("board", "oneway"):   # 角板は、画面で上がる側の角が高い（半幅は 1.3m・一方通行は 1.1m）
                        want -= (1.3 if spec["shape"] == "board" else 1.1) / 26.4 * 64
                    self.assertAlmostEqual(got, want, delta=3, msg=msg)
                elif state == 1:             # 上げた腕の先は、軸 4.9m + 長さ 3.4m × sin 45 度 + 幅。画面の上下は、腕の出る向きの分だけ動く
                    axis, near = next((d[1], d[3]) for d in L.DIRS if d[0] == direction)
                    x = (1 if near else -1) * 3.4 * 0.7071 / 26.4   # 線路と反対の側へ出る量（タイル。c の + が画面の下）
                    want = 128 + (u + v + x) * 64 - (4.9 + (3.4 + 0.45) * 0.7071) * 5.94
                    self.assertAlmostEqual(got, want, delta=4, msg=msg)

    def test_drawing_files(self):
        """描く元の決まり: 環境で変わらない・MIT・一覧の種類が検査の表とそろう。"""
        folder = os.path.join(ROOT, "objects", "signal")
        for rel in ("signal_layout.py", "blender/parts_signal.py", "blender/signals.py", "blender/render_signals.py", "rail_signal/draw_signal.py"):
            with open(os.path.join(folder, rel), encoding="utf-8") as f:
                text = f.read()
            self.assertIn("MIT License", text.split('"""')[1], rel)
            self.assertNotIn("os.environ", text, rel)
        sys.path.insert(0, folder)
        import signal_layout as L
        self.assertEqual(sorted(s["name"] for s in L.SIGNALS), sorted(SPECS))

    def test_cursor_stands_clear_of_the_placed_picture(self):
        """カーソルは、置いた絵と 1px も重ならず、横の重なる絵の上の端から 16px 上に出る（#1162）。
        全部の向き・状態・斜め、右に立てる地図と左に立てる地図、一方通行の標識を含む。"""
        sys.path.insert(0, os.path.join(ROOT, "objects", "signal"))
        sys.path.insert(0, os.path.join(ROOT, "objects", "signal", "rail_signal"))
        import draw_signal
        import signal_layout as L

        def mask(im, rc):
            rgb = cell(im, *rc)
            return ImageChops.difference(rgb, Image.new("RGB", rgb.size, CLEAR)).convert("L").point(lambda v: 255 if v else 0)

        def check(png, value, placed, name):
            im = load_sheet(png)
            up = int(value.rsplit(",", 1)[1])
            cursor = mask(im, (1, 1))
            box = cursor.getbbox()
            top_of_overlapping = []
            for row, col, dx, dy in placed:
                art = mask(im, (row, col))
                size = (1024, 1024)
                a, b = Image.new("L", size), Image.new("L", size)
                a.paste(cursor, (384, 384 + up + 16))  # 本体はカーソルを 16px 下に描く
                b.paste(art, (384 + dx, 384 + dy))
                self.assertIsNone(ImageChops.multiply(a, b).getbbox(), f"{name}: ({row},{col}) ずれ {dx},{dy} に重なる")
                placed_box = art.getbbox()
                if placed_box[0] + dx < box[2] and placed_box[2] + dx > box[0]:
                    top_of_overlapping.append(placed_box[1] + dy)
            self.assertEqual(min(top_of_overlapping) - (box[3] + up + 16), 16, f"{name}: 置く絵との間")

        for spec in L.SIGNALS:
            path = os.path.join(ROOT, "objects", "signal", spec["folder"], spec["key"] + ".yaml")
            with open(path, encoding="utf-8") as f:
                value = yaml.safe_load(f)["cursor"]
            self.assertEqual(value, draw_signal.cursor_value(spec), path)
            # 置く絵の一覧と左に立てる地図のずれは、表を書く側を借りずに書く（落とし・符号の誤りを見つける）
            sheet = load_sheet(path)
            rows = sheet.height // 256
            placed = []
            for row in [0] + list(range(2, rows)):
                for col in range(sheet.width // 256):
                    if not mask(sheet, (row, col)).getbbox():
                        continue
                    facing = "nswe"[col % 4] if row == 0 else ("ne", "es", "nw", "sw")[col // 2][col % 2]
                    x, y = {"n": (-8, -4), "s": (8, 4), "e": (8, -4), "w": (-8, 4)}[facing]
                    left = spec["offset_left"]
                    placed += [(row, col, 0, 0), (row, col, x * left, y * left)]
            self.assertEqual(sorted(placed), sorted(draw_signal.placed_cells(spec)), spec["key"])
            check(path, value, placed, spec["key"])
        path = os.path.join(ROOT, "objects", "airport", "oneway_sign", "oneway_sign.yaml")
        with open(path, encoding="utf-8") as f:
            value = yaml.safe_load(f)["cursor"]
        check(path, value, [(0, i, 0, 0) for i in range(4)], "oneway_sign")

    def test_diagonal_stands_beside_the_line(self):
        """斜めの絵の柱は、斜めの線（辺の中点どうし）の進む向きの右、直線の脇の距離 / √2 の所に立つ（#372）。"""
        # 添字の順（曲がり, 進む向き）の、線の上の点 (u, v) と、右へ寄せる向き。寄せる量は u・v とも side / 2
        base = (
            (0.656, 0.156, 1, -1), (0.844, 0.344, -1, 1),  # NE: n, e
            (0.844, 0.656, 1, 1), (0.656, 0.844, -1, -1),  # SE: e, s
            (0.344, 0.156, 1, 1), (0.156, 0.344, -1, -1),  # NW: n, w
            (0.344, 0.844, -1, 1), (0.156, 0.656, 1, -1),  # SW: s, w
        )
        for p, d in signals():
            (_, _, side, _), kind, _, _, _ = SPECS[d["name"]]
            want = [(u + su * side / 2, v + sv * side / 2) for u, v, su, sv in base]
            im = load_sheet(p)
            for s in range(KINDS[kind][1]):
                for i in range(DIAGONALS):
                    u, v = self._foot(diagonal_cell(im, s, i))
                    msg = f"{d['name']}: 状態 {s} の diagonal[{i}]"
                    self.assertAlmostEqual(u, want[i][0], delta=0.015, msg=msg + " の u")
                    self.assertAlmostEqual(v, want[i][1], delta=0.015, msg=msg + " の v")

    def test_traffic_side_defaults(self):
        """pak の既定は右側通行で、信号も右（#221）。行が無いと、本体や利用者の値のままになる。"""
        with open(os.path.join(ROOT, "config", "simuconf.tab"), encoding="utf-8") as f:
            text = f.read()
        for key in ("drive_left", "signals_on_left"):
            self.assertEqual(re.findall(r"(?m)^\s*%s\s*=\s*(\d+)" % key, text), ["0"], key)

    def test_menuconf_removal_tool(self):
        """信号の撤去（general_tool[46]）の定義と、線路のツールバーの並びがある。"""
        with open(os.path.join(ROOT, "config", "menuconf.tab"), encoding="utf-8") as f:
            text = f.read()
        self.assertRegex(text, r"(?m)^general_tool\[46\]\s*=")
        self.assertRegex(text, r"(?m)^toolbar\[4\]\[\d+\]=general_tool\[46\],\d+,,2\s*$")
        self.assertRegex(text, r"(?m)^toolbar\[4\]\[\d+\]=signs\(2\)\s*$")
        # 路面電車（信号は線路の waytype で並ぶ）とモノレールにも、信号と撤去がある（#482）
        for bar, signs, param in ((5, 2, 2), (8, 5, 5)):
            self.assertRegex(text, r"(?m)^toolbar\[%d\]\[\d+\]=signs\(%d\)\s*$" % (bar, signs))
            self.assertRegex(text, r"(?m)^toolbar\[%d\]\[\d+\]=general_tool\[46\],\d+,,%d\s*$" % (bar, param))

    def test_menuconf_tram_signal_button(self):
        """路面電車の段に、路面電車の信号だけを置くボタンがある（#1415。道路の上の軌道に使う）。名前が違うとボタンが黙って消える。"""
        with open(os.path.join(ROOT, "config", "menuconf.tab"), encoding="utf-8") as f:
            text = f.read()
        self.assertRegex(text, r"(?m)^general_tool\[20\]\s*=")
        self.assertRegex(text, r"(?m)^toolbar\[5\]\[\d+\]=general_tool\[20\],,,pak256_tram_signal\s*$")
        self.assertIn("pak256_tram_signal", [d["name"] for _, d in signals()])

    def test_listed_in_docs_and_text(self):
        with open(os.path.join(ROOT, "docs", "signals.md"), encoding="utf-8") as f:
            doc = f.read()
        for p, d in signals():
            row = [ln for ln in doc.splitlines() if re.match(r"\|\s*`%s`\s*\|" % re.escape(d["name"]), ln)]
            self.assertEqual(len(row), 1, f"{p}: signals.md の表に無い")
            cells = [c.strip() for c in row[0].strip("|").split("|")]
            self.assertEqual(cells[1:3], [f"`{d['obj']}`", f"`{d['waytype']}`"], p)
            for lang in ("ja", "en"):
                with open(os.path.join(ROOT, "text", f"{lang}.tab"), encoding="utf-8") as f:
                    lines = f.read().splitlines()
                self.assertIn(d["name"], lines, f"text/{lang}.tab に {d['name']} が無い")


if __name__ == "__main__":
    unittest.main()
