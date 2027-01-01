"""街の建物の絵の検査: 季節の絵の添字（docs/buildings.md の「季節の絵」）、影と敷地・夜の灯り（同じ文書の「影と敷地」。#1010）。

本体は、絵が 2 枚のとき backimage の末尾の添字 1 を雪の気候と雪線の上でだけ使い、ほかは 0 を使う。
pak256 の街の建物の絵は 2 枚並び（左 = 夏、右 = 雪）で、0 が左、1 が右を指す。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import glob
import os
import sys
import tempfile
import unittest

import numpy as np
import yaml
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender"))
import shadow  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDINGS = os.path.join(ROOT, "objects", "city", "town_buildings")   # 本社（headquarters/）は test_headquarters.py が見る
CELL = 256
SUMMER, WINTER = 0, 1   # 本体は絵が 2 枚のとき、雪の気候と雪線の上でだけ 1（雪）を使う


def buildings():
    for p in sorted(glob.glob(os.path.join(BUILDINGS, "**", "*.yaml"), recursive=True)):
        with open(p, encoding="utf-8") as f:
            d = yaml.safe_load(f)
        if d.get("obj") == "building":
            yield p, d


def season_dicts(node):
    """backimage の入れ子の一番内側（値が絵の参照の dict）を全部返す。"""
    if all(isinstance(v, str) for v in node.values()):
        yield node
        return
    for v in node.values():
        yield from season_dicts(v)


def layout_count(backimage):
    """向き（配置）の数。"""
    return len(backimage)


def cell_of(d):
    return d.get("cell_size", CELL)


def refname(stem, row, col, cell=CELL):
    """絵の参照。256 より大きいセルは、足元を 256 の菱形に合わせる位置合わせが付く。"""
    shift = (cell - CELL) // 2
    return f"{stem}.{row}.{col}" + (f",{-shift},{-shift}" if shift else "")


def ground_view(img, cell=CELL, layouts=1):
    """大きいセルのシートから、足元の 256 の升（各セルの真ん中）を抜いた、256 のセルのシート。"""
    if cell == CELL:
        return img
    shift = (cell - CELL) // 2
    out = Image.new("RGBA", (CELL * 2, CELL * (img.height // cell)), (0, 0, 0, 0))
    for r in range(img.height // cell):
        for c in range(2):
            x, y = cell * c + shift, cell * r + shift
            out.paste(img.crop((x, y, x + CELL, y + CELL)), (CELL * c, CELL * r))
    return out


def beside_tile(img, cell, layouts):
    """大きいセルの back の行で、足元の升より下・左右（手前や隣の升に重なる所）に絵がある画素の数。"""
    shift = (cell - CELL) // 2
    a = np.asarray(img.convert("RGBA"))[:cell * layouts, :, 3] > 0
    total = 0
    for y in range(0, cell * layouts, cell):
        for x in (0, cell):
            c = a[y:y + cell, x:x + cell]
            total += int(c[shift + CELL:].sum() + c[:, :shift].sum() + c[:, shift + CELL:].sum())
    return total


def season_problems(stem, backimage, cell=CELL):
    """季節の添字の崩れを文字列の一覧で返す。stem は絵のファイル名（拡張子なし）。back の行は配置の順。"""
    problems = []
    for layout in sorted(backimage):
        for seasons in season_dicts(backimage[layout]):
            if sorted(seasons) != [SUMMER, WINTER]:
                problems.append(f"季節の添字が 0・1 の 2 枚でない（暦の冬にも雪の絵が出る）: {sorted(seasons)}")
                continue
            for nr, name in seasons.items():
                want = refname(stem, layout, 1 if nr == WINTER else 0, cell)
                if name != want:
                    problems.append(f"季節 {nr} が {name}（{want} のはず）")
    return problems


def front_problems(stem, frontimage, layouts=1, cell=CELL):
    """frontimage の季節の添字の崩れを返す。配置 n・コマ p の絵はシートの layouts * (p + 1) + n 行目で、冬だけ右（列 1）。"""
    problems = []
    if frontimage and sorted(frontimage) != list(range(layouts)):
        problems.append(f"front の配置が {sorted(frontimage)}（0〜{layouts - 1} が要る）")
    for layout in sorted(frontimage or {}):
        for phase, seasons in enumerate(frontimage[layout][0][0][0].values()):
            for nr, name in seasons.items():
                want = refname(stem, layouts * (phase + 1) + layout, 1 if nr == WINTER else 0, cell)
                if name != want:
                    problems.append(f"front の配置 {layout}・コマ {phase} の季節 {nr} が {name}（{want} のはず）")
    return problems


def sheet_problems(img, front_phases=0, layouts=1, cell=CELL):
    """2 枚並びの絵の大きさと、冬の絵が夏と違うことを見る。frontimage のある物は、下にコマの数だけ（配置ごとに）行がある。"""
    size = (cell * 2, cell * layouts * (1 + front_phases))
    if img.size != size:
        return [f"シートの大きさが {img.size}（{size[0]}x{size[1]} のはず）"]
    for row in range(layouts, layouts * (1 + front_phases)):   # front の行は、夏（左）も冬（右）も灯りがある
        for col, season in enumerate(("夏", "冬")):
            part = img.crop((cell * col, cell * row, cell * (col + 1), cell * (row + 1)))
            if not part.convert("RGBA").getchannel("A").getbbox():
                return [f"front の {row} 行目の{season}の絵が空"]
    rgb = img.convert("RGB")
    for n in range(layouts):
        top, bottom = cell * n, cell * (n + 1)
        if rgb.crop((0, top, cell, bottom)).tobytes() == rgb.crop((cell, top, cell * 2, bottom)).tobytes():
            return [f"冬の絵（右）が夏の絵（左）と同じ（配置 {n}）"]
    return []


def ground_problems(img):
    """back の行（夏・冬）の影と敷地の崩れを文字列の一覧で返す。
    影は半透明の黒・濃さの上限まで・升の菱形の中だけ。升の下の 2 辺より下には、何も描かない（手前の升の道や線路に重なるため）。
    升の端まで塗った舗装は、地面の絵と同じく下の辺の画素を全部塗る（1 画素おきに空けると、歩道との間に芝が点線で見える）。"""
    problems, inside = [], shadow.edge_distance() >= 0
    below = ~inside & ~shadow.bottom_edge() & (np.arange(CELL)[:, None] >= shadow.ORIGIN_Y)
    for col, season in enumerate(("夏", "冬")):
        a = np.asarray(img.convert("RGBA").crop((CELL * col, 0, CELL * (col + 1), CELL)))
        half = (a[..., 3] > 0) & (a[..., 3] < 255)
        if half.sum() < 200:
            problems.append(f"{season}の影が無い（半透明の画素 {half.sum()}）")
            continue
        if a[half][:, :3].any():
            problems.append(f"{season}に、黒でない半透明の画素がある")
        if a[half][:, 3].max() > shadow.MAX_ALPHA:
            problems.append(f"{season}の影が濃すぎる（α {a[half][:, 3].max()}、上限 {shadow.MAX_ALPHA}）")
        if (half & ~inside).any():
            problems.append(f"{season}の影が升の外に {(half & ~inside).sum()} 画素ある")
        if (below & (a[..., 3] > 0)).any():
            problems.append(f"{season}の絵が升の下の辺からはみ出す（{(below & (a[..., 3] > 0)).sum()} 画素）")
        gaps = shadow.edge_gaps(Image.fromarray(a)).sum()
        if gaps:
            problems.append(f"{season}の入口の舗装と升の端の間に、すき間が {gaps} 画素ある")
    return problems


# 玄関・搬入口の舗装が升の下の辺（道の側）まで届く建物。小さな戸建てと長屋は踏み石なので届かない
ROADSIDE = ("apartment", "factory", "house_wide", "office", "shop", "store", "townhall", "townhall_2", "townhall_3", "warehouse", "workshop",
            "apartment_tile", "apartment_gable", "store_terrace", "store_round", "office_stone", "office_brick",
            "office_campanile", "office_slant",
            "house_porch", "house_annex", "house_veranda",   # 戦前の仲間は角地の踏み石だけが道に届く。寄棟は角の 1 点で接するので見ない（#1475）
            "house_bungalow", "house_dormer", "house_garage", "house_split_roof", "house_flat_roof", "house_solar",
            "shop_roadside", "shop_convenience", "workshop_vault", "farmhouse", "barn",
            "workshop_prewar", "warehouse_prewar", "factory_prewar", "shop_prewar")
# 道の側が画面の奥を向く配置では、舗装が下の辺に届かない物: {名前: 届くはずの配置}。高い事務所（#1052）と年代の 9 種（#1045・#1046）の正面の舗装は、0（左下）・1（右下）・4（下の角）で見える
ROADSIDE_LAYOUTS = {name: (0, 1, 4) for name in ("office_campanile", "office_slant",
                                                 "house_bungalow", "house_dormer", "house_garage", "house_split_roof", "house_flat_roof",
                                                 "house_solar", "shop_roadside", "shop_convenience", "workshop_vault")}
ROADSIDE_LAYOUTS.update({name: (0, 1) for name in ("shop", "shop_prewar", "office", "office_brick", "office_stone", "store", "store_round", "store_terrace")})   # 2・3 は道が画面の奥（#1418・#1432）
ROADSIDE_LAYOUTS.update({name: (0, 1) for name in ("farmhouse", "barn")})   # 2・3 は入口の土の道が画面の奥（#1488）
ROADSIDE_LAYOUTS.update({name: (4, 5, 7) for name in ("house_porch", "house_annex", "house_veranda")})
ROADSIDE_LAYOUTS["workshop_prewar"] = (0, 1, 4, 5, 7)
ROADSIDE_LAYOUTS["house_wide"] = (0, 1, 4, 5, 7)   # 2・3・6 は道が画面の奥
ROADSIDE_LAYOUTS["workshop"] = (0, 1, 4, 5, 7)     # 角の 5・7 は道が片側だけ下の辺に来る


def site_problems(name, img, layout=0):
    """敷地が抜けた（影だけになった）・舗装が道の側の辺まで届かない、を文字列の一覧で返す。
    升の奥の 2 辺のはみ出しは、建物の画素と区別できないので見ない。"""
    problems, e = [], shadow.edge_distance()
    for col, season in enumerate(("夏", "冬")):
        solid = np.asarray(img.convert("RGBA").crop((CELL * col, 0, CELL * (col + 1), CELL)))[..., 3] == 255
        near = int((solid & (e >= 0) & (e < 4)).sum())   # 升の端から 4m の帯。一番少ない小さな戸建てで約 1800
        if near < 1000:
            problems.append(f"{season}の敷地が無い（升の端の帯の不透明な画素 {near}）")
        if name in ROADSIDE and layout in ROADSIDE_LAYOUTS.get(name, (layout,)) and not (solid & shadow.bottom_edge()).any():
            problems.append(f"{season}の舗装が升の下の辺まで届いていない")
    return problems


def back_rows(img, layouts):
    """配置ごとの back の行。"""
    return [img.crop((0, CELL * n, CELL * 2, CELL * (n + 1))) for n in range(layouts)]


def light_pixels(img, layouts=1, cell=CELL):
    """front の行ごとの (夏, 冬) の画素の数。"""
    a = np.asarray(img.convert("RGBA"))[cell * layouts:, :, 3] > 0
    return tuple((int(a[y:y + cell, :cell].sum()), int(a[y:y + cell, cell:].sum())) for y in range(0, a.shape[0], cell))


def lights_off_building(img, layouts=1, cell=CELL):
    """front の灯りのうち、back の不透明の画素の上に無い画素の数（草や影の上に灯りだけが浮く）。"""
    a = np.asarray(img.convert("RGBA"))[..., 3]
    total = 0
    for r, y in enumerate(range(cell * layouts, a.shape[0], cell)):
        under = a[cell * (r % layouts):cell * (r % layouts + 1)]   # その配置の back の行
        total += int(((a[y:y + cell] > 0) & (under < 255)).sum())
    return total


# 夜の灯りの画素の数（#1004 で決めた灯り。front の行ごとの (夏, 冬)）。影や敷地を直しても変わらない。灯りを変えるときは、ここも直す
LIGHT_PIXELS = {
    "row_house": ((95, 95), (103, 103), (97, 97), (85, 85), (112, 112), (99, 99), (110, 110), (121, 121)),
    "apartment": ((515, 515), (472, 472), (520, 520), (553, 553), (828, 828), (436, 435), (647, 647), (533, 533)),
    "apartment_tile": ((337, 337), (277, 277), (261, 261), (371, 371), (408, 408), (161, 161), (325, 325), (266, 266)),
    "apartment_gable": ((360, 360), (274, 272), (399, 399), (361, 361), (483, 482), (393, 392), (361, 361), (413, 412)),
    "store_terrace": ((1097, 1097), (928, 928), (614, 614), (829, 829)),
    "store_round": ((1456, 1456), (929, 929), (427, 427), (719, 719)),
    "office_stone": ((1430, 1430), (1219, 1219), (1007, 1007), (1092, 1092)),
    "office_brick": ((2006, 2006), (1296, 1296), (729, 728), (1442, 1441)),
    "factory": ((95, 95), (292, 292), (523, 523), (343, 343)),
    "house_small": ((45, 45), (31, 31), (39, 39), (58, 58), (52, 52), (63, 63), (83, 83), (64, 62)),
    "house_wide": ((58, 58), (77, 77), (84, 84), (63, 63), (138, 138), (109, 109), (117, 117), (112, 112)),
    "office": ((2906, 2906), (1957, 1957), (1334, 1334), (2221, 2221), (2973, 2968), (2027, 2019), (1402, 1399), (2286, 2288), (2973, 2968), (2027, 2019), (1402, 1399), (2286, 2288), (2973, 2968), (2027, 2019), (1402, 1399), (2286, 2288)),   # 看板の線で 50 画素増えた（#1010）。入口の段を光らせなくして 225 画素減った（#1210）
    "shop": ((162, 162), (179, 179), (158, 158), (150, 150)),
    "store": ((819, 819), (741, 741), (532, 526), (635, 630)),   # 自販機を外し、戸口と荷を描き直した（#1701）
    "townhall": ((347, 347), (392, 392), (577, 577), (561, 561)),   # 時計の文字盤 2 面で 130 画素増えた（#1028）
    "townhall_2": ((715, 715), (730, 730), (780, 780), (760, 760)),
    "townhall_3": ((1460, 1460), (1424, 1424), (1595, 1595), (1607, 1607)),
    "warehouse": ((57, 57), (243, 243), (570, 570), (391, 391)),
    "workshop": ((71, 71), (66, 66), (115, 115), (89, 89), (106, 106), (120, 120), (159, 159), (139, 139)),
    "office_campanile": ((2226, 2226), (2119, 2119), (1851, 1851), (2020, 2020), (2333, 2333), (2116, 2116), (1851, 1851), (1972, 1972)),
    # 冬は、斜めのガラス屋根に雪が載るので、屋根が見える配置（0・1・4・5）は夏より少ない（#1052）
    "office_slant": ((3476, 1923), (3286, 1733), (2214, 2214), (2531, 2531), (3625, 2072), (3344, 1791), (2214, 2214), (2515, 2515)),
    # 戦前の戸建ての仲間（#1475）
    "house_porch": ((52, 51), (51, 51), (69, 69), (57, 57), (91, 91), (60, 60), (73, 73), (76, 76)),
    "house_annex": ((56, 56), (72, 72), (73, 73), (50, 50), (106, 106), (103, 103), (94, 94), (81, 81)),
    "house_veranda": ((120, 120), (105, 104), (114, 114), (112, 112), (127, 127), (95, 95), (119, 119), (112, 112)),
    "house_hip": ((77, 77), (80, 80), (99, 99), (89, 89), (138, 138), (111, 111), (127, 127), (129, 129)),
    # 年代の建物（#1045・#1046）
    "house_bungalow": ((107, 107), (99, 99), (81, 81), (90, 90), (126, 126), (78, 78), (56, 56), (57, 57)),
    "house_dormer": ((58, 58), (64, 64), (37, 37), (37, 37), (76, 76), (52, 52), (58, 58), (48, 48)),
    "house_garage": ((50, 50), (58, 56), (82, 82), (56, 56), (59, 59), (73, 73), (61, 61), (69, 69)),
    "house_split_roof": ((78, 78), (115, 115), (94, 94), (73, 73), (138, 138), (109, 109), (87, 87), (98, 98)),
    "house_flat_roof": ((79, 79), (141, 141), (66, 66), (67, 67), (221, 221), (173, 173), (108, 108), (117, 117)),
    "house_solar": ((119, 119), (140, 140), (102, 102), (57, 57), (172, 172), (114, 113), (97, 97), (116, 116)),
    "shop_roadside": ((202, 202), (167, 165), (52, 52), (42, 42), (180, 180), (60, 60), (53, 53), (37, 37)),
    "shop_convenience": ((272, 272), (248, 248), (77, 77), (54, 54), (316, 316), (72, 72), (83, 83), (115, 115)),
    "workshop_vault": ((99, 99), (86, 86), (24, 24), (47, 47), (140, 140), (79, 79), (28, 28), (86, 86)),
    # 戦前の工業の 3 物（#1696）。夏と冬は同じ数
    "factory_prewar": ((77, 77), (126, 126), (226, 226), (175, 175)),
    "warehouse_prewar": ((42, 42), (60, 60), (68, 68), (56, 56)),
    "workshop_prewar": ((41, 41), (58, 58), (43, 43), (36, 36), (79, 79), (110, 110), (93, 93), (59, 59)),
    "shop_prewar": ((153, 153), (152, 152), (141, 141), (170, 170)),   # 戦前の商店（#1701）
    # 手で置く古い農家と納屋（#1488）
    "farmhouse": ((72, 71), (83, 75), (77, 77), (67, 67)),
    "barn": ((10, 10), (10, 10), (11, 11), (10, 10)),
}


class TownBuildingGroundTest(unittest.TestCase):
    def sheets(self):
        for p, d in buildings():
            with Image.open(p[:-5] + ".png") as img:
                yield os.path.basename(p)[:-5], img.convert("RGBA"), layout_count(d["backimage"]), cell_of(d)

    def test_shadow_and_site(self):
        for name, img, layouts, cell in self.sheets():
            if cell != CELL:
                with self.subTest(name=name):
                    self.assertEqual(beside_tile(img, cell, layouts), 0)
            for n, row in enumerate(back_rows(ground_view(img, cell, layouts), layouts)):
                with self.subTest(name=name, layout=n):
                    self.assertEqual(ground_problems(row), [])
                    self.assertEqual(site_problems(name, row, n), [])

    def test_night_lights_are_kept(self):
        self.assertEqual({name: light_pixels(img, layouts, cell) for name, img, layouts, cell in self.sheets()}, LIGHT_PIXELS)
        for name, img, layouts, cell in self.sheets():
            with self.subTest(name=name):
                self.assertEqual(lights_off_building(img, layouts, cell), 0)


FIRST_YEAR, END_YEAR = 1900, 2999   # 2999 は本体の引退年の既定（引退しない）


def era_gaps(tables):
    """res・com・ind の type と level ごとに、建てられる種類が 1 つも無い最初の年を (type, level, 年) の一覧で返す。

    年代で入れ替える（intro_year・retire_year。引退年の 1 月から建たない）ので、引退年を足すと空白ができうる。
    空白の年は、その段の建物を本体が建てない。月の指定は使っていないので、年だけで見る。
    """
    spans = {}
    for d in tables:
        if d["type"] in ("res", "com", "ind") and d.get("chance", 100):   # chance=0 は街が建てない（#1488）
            spans.setdefault((d["type"], d["level"]), []).append((d.get("intro_year", FIRST_YEAR), d.get("retire_year", END_YEAR)))
    gaps = []
    for (kind, level), group in sorted(spans.items()):
        year = FIRST_YEAR
        for intro, retire in sorted(group):
            if intro <= year:
                year = max(year, retire)
        if year < END_YEAR:
            gaps.append((kind, level, year))
    return gaps


# 同じ年に建つ種類がちょうど 1 つでなければならない段。2 つ以上だと、建て替えの歯止め（同じ建物が隣にあると建て替えない）が
# 効かなくなり、家と長屋が高い段に建て替わる（docs/buildings.md）。
SINGLE_LEVELS = (("res", 2), ("res", 3))


def single_problems(tables):
    """SINGLE_LEVELS の段で、建てられる種類が 1 つでない年を (type, level, 年, 種類の数) の一覧で返す。数が変わりうる年だけを見る。"""
    problems = []
    for kind, level in SINGLE_LEVELS:
        spans = [(d.get("intro_year", FIRST_YEAR), d.get("retire_year", END_YEAR))
                 for d in tables if d["type"] == kind and d.get("level") == level and d.get("chance", 100)]
        years = {FIRST_YEAR} | {y for span in spans for y in span if FIRST_YEAR <= y < END_YEAR}
        for year in sorted(years):
            count = sum(intro <= year < retire for intro, retire in spans)
            if count != 1:
                problems.append((kind, level, year, count))
    return problems


# 名前: (type, level, chance, 登場年, 引退年)。値は docs/buildings.md の表のとおり（#1052 で一部の建物の段を変えた。旅客の数は level で決まる）。
# 年は、同じ段で建つ種類が同じ年に増えないように決めた（docs/buildings.md）。変えるときは割合を測り直す。
ERAS = {
    "pak256_house_small": ("res", 1, 100, 1900, None), "pak256_house_wide": ("res", 1, 100, 1900, None),
    "pak256_row_house": ("res", 2, 100, 1900, None), "pak256_apartment": ("res", 3, 100, 1900, 1950),
    "pak256_apartment_gable": ("res", 3, 100, 1950, 1980), "pak256_apartment_tile": ("res", 3, 100, 1980, None),
    "pak256_shop": ("com", 1, 100, 1950, None), "pak256_shop_prewar": ("com", 1, 100, 1900, 1950),
    "pak256_store": ("com", 2, 100, 1900, 1960),
    "pak256_store_terrace": ("com", 2, 100, 1950, None), "pak256_store_round": ("com", 3, 100, 1960, None),
    "pak256_office_stone": ("com", 3, 100, 1900, 1960), "pak256_office_brick": ("com", 4, 100, 1900, 1980),
    "pak256_office": ("com", 4, 100, 1950, None),
    "pak256_office_campanile": ("com", 4, 100, 1900, None), "pak256_office_slant": ("com", 4, 100, 1970, None), "pak256_workshop": ("ind", 1, 100, 1950, None),
    "pak256_warehouse": ("ind", 2, 100, 1950, None), "pak256_factory": ("ind", 4, 100, 1950, None),
    "pak256_workshop_prewar": ("ind", 1, 100, 1900, 1950), "pak256_warehouse_prewar": ("ind", 2, 100, 1900, 1950),
    "pak256_factory_prewar": ("ind", 4, 100, 1900, 1950),
    "pak256_house_porch": ("res", 1, 100, 1900, 1950), "pak256_house_annex": ("res", 1, 100, 1900, 1950),
    "pak256_house_veranda": ("res", 1, 100, 1900, 1950), "pak256_house_hip": ("res", 1, 100, 1900, 1950),
    "pak256_house_bungalow": ("res", 1, 100, 1950, None), "pak256_house_dormer": ("res", 1, 100, 1950, None),
    "pak256_house_garage": ("res", 1, 100, 1980, None), "pak256_house_split_roof": ("res", 1, 100, 1980, None),
    "pak256_house_flat_roof": ("res", 1, 100, 2010, None), "pak256_house_solar": ("res", 1, 100, 2010, None),
    "pak256_shop_roadside": ("com", 1, 100, 1950, None), "pak256_shop_convenience": ("com", 1, 100, 1980, None),
    "pak256_workshop_vault": ("ind", 1, 100, 1950, None),
}


class TownBuildingEraTest(unittest.TestCase):
    def test_townhall_stages(self):
        """役場の段（#1652）: 建て替える区切り build_time と passengers。同じ passengers の段へは本体が建て替えない。"""
        halls = {d["name"]: (d.get("build_time", 0), d["passengers"]) for _, d in buildings() if d["type"] == "tow"}
        self.assertEqual(halls, {"pak256_townhall": (0, 12), "pak256_townhall_2": (1000, 24), "pak256_townhall_3": (4000, 48)})

    def test_types_levels_and_years(self):
        self.assertEqual({d["name"]: (d["type"], d["level"], d["chance"], d["intro_year"], d.get("retire_year"))
                          for _, d in buildings() if d["type"] in ("res", "com", "ind")}, ERAS)

    def test_hand_placed_buildings_are_attractions(self):
        """手で置く古い農家と納屋は名所（cur、旅客 0、街は建てない）。住宅にすると、置いた所まで市域が広がる（#1544）。"""
        self.assertEqual({d["name"]: (d["type"], d.get("passengers"), d["chance"], d["intro_year"]) for _, d in buildings()
                          if d["name"] in ("pak256_farmhouse", "pak256_barn")},
                         {n: ("cur", 0, 0, 1900) for n in ("pak256_farmhouse", "pak256_barn")})
        # build_time を書くと、名所ではなく都市内施設になる（docs/buildings.md）。
        self.assertEqual([d["name"] for _, d in buildings() if d["name"] in ("pak256_farmhouse", "pak256_barn") and "build_time" in d], [])

    def test_hand_placed_buildings_have_a_tool_each(self):
        """道具の欄は、物ごとに 1 行で、向きは置くたびに乱数（A。#1544）。"""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "menuconf.tab"), encoding="utf-8") as f:
            rows = [(ln.split(",")[1], ln.rsplit(",", 1)[-1]) for ln in f.read().splitlines() if "=general_tool[22]," in ln and not ln.startswith("#")]
        self.assertEqual(rows, [("68", "0Apak256_farmhouse"), ("72", "0Apak256_barn")])

    def test_one_kind_per_year(self):
        self.assertEqual(single_problems([d for _, d in buildings()]), [])

    def test_second_kind_is_found(self):
        def res(level, intro, retire=None):
            return {"type": "res", "level": level, "intro_year": intro, **({"retire_year": retire} if retire else {})}
        row = res(2, 1900)
        self.assertEqual(single_problems([row, res(3, 1900, 1950), res(3, 1950)]), [])
        self.assertEqual(single_problems([row, res(3, 1900, 1951), res(3, 1950)]), [("res", 3, 1950, 2)])
        self.assertEqual(single_problems([row, res(3, 1900, 1949), res(3, 1950)]), [("res", 3, 1949, 0)])
        self.assertEqual(single_problems([row, res(2, 1980), res(3, 1900)]), [("res", 2, 1980, 2)])
        self.assertEqual(single_problems([row, res(3, 1900), dict(res(3, 1900), chance=0)]), [])   # 街が建てない物は数えない

    def test_no_year_without_a_building(self):
        tables = [d for _, d in buildings()]
        self.assertEqual(era_gaps(tables), [])
        self.assertFalse([d["name"] for d in tables if "intro_month" in d or "retire_month" in d], "月の指定は era_gaps が見ない")

    def test_gap_is_found(self):
        old = {"type": "res", "level": 3, "intro_year": 1900, "retire_year": 1980}
        self.assertEqual(era_gaps([old]), [("res", 3, 1980)])
        self.assertEqual(era_gaps([old, {"type": "res", "level": 3, "intro_year": 1981}]), [("res", 3, 1980)])
        self.assertEqual(era_gaps([old, {"type": "res", "level": 3, "intro_year": 1980}]), [])
        self.assertEqual(era_gaps([{"type": "com", "level": 2, "intro_year": 1950}]), [("com", 2, 1900)])
        # 街が建てない物は、空白を埋めない
        self.assertEqual(era_gaps([old, {"type": "res", "level": 3, "chance": 0, "intro_year": 1980}]), [("res", 3, 1980)])
        # 空白の無い組が先にあっても、後の組の空白は見つかる
        self.assertEqual(era_gaps([{"type": "com", "level": 1}, old]), [("res", 3, 1980)])


class TownBuildingFourTest(unittest.TestCase):
    def test_height_levels_of_four_direction_buildings(self):
        """1 向きから 4 向きにした 1×1 の物は、回して段が増えるなら height_clearance を書く（高架の下に建つ条件を変えない。#1418）。"""
        for p, d in buildings():
            if layout_count(d["backimage"]) != 4 or d["dims"].split(",")[:2] != ["1", "1"]:
                continue
            with Image.open(os.path.splitext(p)[0] + ".png") as img:
                alpha = img.convert("RGBA").getchannel("A")
            size = cell_of(d)
            levels = []
            for n in range(4):
                tops = []
                for season in season_dicts(d["backimage"][n]):
                    for name in season.values():
                        _, row, col = name.split(".")[:3]
                        box = alpha.crop((int(col.split(",")[0]) * size, int(row) * size, (int(col.split(",")[0]) + 1) * size, (int(row) + 1) * size)).getbbox()
                        tops.append(box[1])
                levels.append(max(0, size // 2 - min(tops)) // (size // 8))      # 1 段 = 32px（256px のセル）
            if max(levels) != levels[0]:
                self.assertEqual(d.get("height_clearance"), levels[0], f"{d['name']}: 段数 {levels}")


class TownBuildingSeasonTest(unittest.TestCase):
    def test_found(self):
        self.assertTrue(list(buildings()), "街の建物の表が見つからない")

    def test_height_clearance_of_turned_buildings(self):
        """1 向きから 8 向きにした物は、本体が絵から決めていた段を表に書く（消えると、冬の絵で段が変わる向きがある。#1051）。
        初めから 8 向きの物（高い事務所 2 種〔#1052〕・戦前の戸建て 4 種〔#1475〕・年代の 9 種）は、前の値が無いので書かない。"""
        got = {os.path.splitext(os.path.basename(p))[0]: d.get("height_clearance") for p, d in buildings() if layout_count(d["backimage"]) == 8}
        new = ("office_campanile", "office_slant", "house_bungalow", "house_dormer", "house_garage", "house_split_roof",
               "house_flat_roof", "house_solar", "shop_roadside", "shop_convenience", "workshop_vault",
               "house_porch", "house_annex", "house_veranda", "house_hip", "workshop_prewar")
        self.assertEqual(got, {"apartment": 2, "apartment_gable": 2, "apartment_tile": 2, "house_small": 0, "row_house": 0, "workshop": 0, "house_wide": 0, **dict.fromkeys(new)})

    def test_season_indices_and_sheets(self):
        for p, d in buildings():
            stem = os.path.splitext(os.path.basename(p))[0]
            with self.subTest(name=stem):
                cell = cell_of(d)
                self.assertEqual(season_problems(stem, d["backimage"], cell), [])
                layouts = layout_count(d["backimage"])
                self.assertEqual(front_problems(stem, d.get("frontimage"), layouts, cell), [])
                with Image.open(os.path.join(os.path.dirname(p), stem + ".png")) as img:
                    front = d.get("frontimage")
                    self.assertEqual(sheet_problems(img, len(front[0][0][0][0]) if front else 0, layouts, cell), [])


class CheckerSelfTest(unittest.TestCase):
    """検査そのものが、誤った入力で失敗することの確かめ。"""

    @staticmethod
    def shaded(w=0.3, everywhere=False):
        """影だけの 2 枚並びのシート。everywhere: 升の外まで塗る"""
        cell = shadow.picture(np.where((shadow.edge_distance() >= 0) | everywhere, w, 0))
        img = Image.new("RGBA", (CELL * 2, CELL * 2), (0, 0, 0, 0))
        for x in (0, CELL):
            img.paste(cell, (x, 0))
        return img

    def test_ground_checker(self):
        self.assertEqual(ground_problems(self.shaded()), [])
        self.assertEqual(len(ground_problems(self.shaded(0))), 2)                      # 影が無い
        self.assertEqual(len(ground_problems(self.shaded(0.5))), 2)                    # 濃すぎる
        self.assertEqual(len(ground_problems(self.shaded(everywhere=True))), 4)        # 升の外・下の辺の外
        coloured = self.shaded()
        coloured.putpixel((128, 192), (80, 0, 0, 60))
        self.assertEqual(len(ground_problems(coloured)), 1)
        low = self.shaded()
        low.putpixel((20, 250), (80, 80, 80, 255))                                     # 敷地が手前の升に出る
        self.assertEqual(len(ground_problems(low)), 1)
        dotted = self.shaded()                                                         # 升の端まで塗った舗装の下の辺が、1 画素おきに空く
        for y in range(230, CELL):
            for x in range(80, 90):
                if shadow.edge_distance()[y, x] >= 0:
                    dotted.putpixel((x, y), (80, 80, 80, 255))
        self.assertEqual(ground_problems(dotted), ["夏の入口の舗装と升の端の間に、すき間が 5 画素ある"])
        filled = shadow.fill_edge(dotted.crop((0, 0, CELL, CELL)))
        dotted.paste(filled, (0, 0))
        self.assertEqual(ground_problems(dotted), [])

    def test_site_checker(self):
        self.assertEqual(len(site_problems("office", self.shaded())), 4)       # 影だけ: 敷地が無く、辺まで届かない（夏・冬）
        self.assertEqual(len(site_problems("house_small", self.shaded())), 2)

    def test_shadow_tools(self):
        """描く側の道具: 升の外は消え、影は升の中だけ・上限まで・升の端で消える。"""
        white = Image.new("RGBA", (CELL, CELL), (255, 255, 255, 255))
        self.assertTrue(((np.asarray(shadow.in_tile(white))[..., 3] > 0) == (shadow.edge_distance() >= 0)).all())
        with tempfile.TemporaryDirectory() as tmp:
            ref, dark = os.path.join(tmp, "ref.png"), os.path.join(tmp, "dark.png")
            white.save(ref)
            Image.new("RGBA", (CELL, CELL), (0, 0, 0, 255)).save(dark)
            w = shadow.from_renders(ref, dark)
        e = shadow.edge_distance()
        self.assertEqual(float(w[e <= 0].max()), 0.0)
        self.assertLessEqual(float(w.max()), shadow.CAP)
        self.assertGreater(float(w[e > shadow.FADE].min()), shadow.KNEE)
        self.assertLess(float(w[(e > 0) & (e < shadow.FADE / 4)].max()), shadow.KNEE / 2)

    def test_bottom_edge_is_what_the_ground_paints(self):
        """埋める画素は、地面の菱形の絵が塗る画素のうち、in_tile の菱形に入らない物と同じ（升の外へは出ない）。"""
        with Image.open(os.path.join(ROOT, "objects", "ground", "temperate", "texture-lightmap.png")) as img:
            tile = np.asarray(img.convert("RGBA").crop((0, 0, CELL, CELL)))[..., 3] > 0
        self.assertEqual(int(tile.sum()), CELL * CELL // 4)
        self.assertTrue((shadow.bottom_edge() == (tile & (shadow.edge_distance() < 0))).all())

    def test_light_on_shadow_is_found(self):
        img = self.shaded()
        img.putpixel((128, CELL + 192), (0x57, 0x65, 0x6F, 200))
        self.assertEqual((light_pixels(img), lights_off_building(img)), (((1, 0),), 1))

    def test_front_missing_layout_fails(self):
        one = {0: {0: {0: {0: {0: "a.2.0", 1: "a.2.1"}}}}}
        self.assertEqual(len(front_problems("a", {0: one}, layouts=2)), 1)

    def test_front_winter_on_summer_cell_fails(self):
        bad = {0: {0: {0: {0: {0: {0: "a.1.0", 1: "a.1.0"}}}}}}
        self.assertEqual(len(front_problems("a", bad)), 1)

    @staticmethod
    def table(seasons):
        return {0: {0: {0: {0: {0: seasons}}}}}

    def test_good_passes(self):
        good = {0: "a.0.0", 1: "a.0.1"}
        self.assertEqual(season_problems("a", self.table(good)), [])

    def test_four_images_fail(self):
        """4 枚だと暦の冬にも雪の絵が出て、地面と割れる（#1286）。"""
        self.assertTrue(season_problems("a", self.table({0: "a.0.0", 1: "a.0.0", 2: "a.0.1", 3: "a.0.0"})))

    def test_wrong_winter_index_fails(self):
        for bad in ({0: "a.0.1", 1: "a.0.0"},
                    {0: "a.0.1", 1: "a.0.1"},
                    {0: "a.0.0", 1: "a.0.0"},
                    {0: "a.0.0", 1: "b.0.1"}):
            self.assertTrue(season_problems("a", self.table(bad)), bad)

    def test_same_winter_picture_fails(self):
        self.assertTrue(sheet_problems(Image.new("RGB", (CELL * 2, CELL))))

    def test_empty_winter_front_fails(self):
        sheet = Image.new("RGBA", (CELL * 2, CELL * 2), (0, 0, 0, 0))
        sheet.paste((255, 0, 0, 255), (0, 0, CELL, CELL * 2))       # 夏の back と front
        sheet.paste((0, 0, 255, 255), (CELL, 0, CELL * 2, CELL))    # 冬の back
        self.assertEqual(len(sheet_problems(sheet, 1)), 1)

    def test_large_cell_is_checked(self):
        """512 のセルは、参照に位置合わせが要り、足元の升より下・左右に絵があれば落ちる。"""
        good = {0: 'a.0.0,-128,-128', 1: 'a.0.1,-128,-128'}
        self.assertEqual(season_problems("a", self.table(good), 512), [])
        self.assertEqual(len(season_problems("a", self.table({k: v.split(",")[0] for k, v in good.items()}), 512)), 2)
        img = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        img.putpixel((128, 100), (9, 9, 9, 255))     # 升の上（高い屋根）は良い
        self.assertEqual(beside_tile(img, 512, 1), 0)
        for at in ((10, 300), (400, 300), (256, 400)):
            img.putpixel(at, (9, 9, 9, 255))
        self.assertEqual(beside_tile(img, 512, 1), 3)
        self.assertEqual(ground_view(img, 512).size, (512, 512))

    def test_wrong_sheet_size_fails(self):
        self.assertTrue(sheet_problems(Image.new("RGB", (CELL, CELL))))
        self.assertTrue(sheet_problems(Image.new("RGB", (CELL * 2, CELL)), front_phases=4))


if __name__ == "__main__":
    unittest.main()
