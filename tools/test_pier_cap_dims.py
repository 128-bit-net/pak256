"""橋脚の頭の梁の値の検査: infra の線路・道路の dims.json と、way.json に写した値が、規格の表と同じこと（#453）。
規格は site/spec/elevated.md の「断面」の「柱の頭の梁」の 3 行。表の幅は道の中心から片側（±5.4）で、dims の pier.cap_across は全幅。
値が無いと AMI の既定の寸法で黙って描かれる（#422）ので、橋脚を描き込む高架（kind が elevated・road_elevated・canal_elevated）に無いときも失敗にする。
見るのは梁の幅・厚み・端の厚みだけ。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import json
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_way  # noqa: E402
import ami_way_hooks  # noqa: E402

SPEC_PAGE = os.path.join(ami_way.ROOT, "site", "spec", "elevated.md")
HEADER = ["値", "線路", "道路", "出どころ"]
GROUPS = ("rail", "road")  # infra のフォルダ。表の「線路」「道路」の順
ALIAS = {"narrow": "rail", "wide": "rail"}  # 狭軌・広軌は桁の幅が標準軌と同じなので、梁も線路の列と同じ値（#634・#654）
ALIAS["canal"] = "road"  # 高架の運河・運河の橋は水槽の幅が道路の桁と同じなので、道路の列と同じ値（#1276）
NUMBER = r"(\d+(?:\.\d+)?)"
# dims のキー: (表の行の名前, 表の書き方, dims の値にする倍率)
ROWS = {"pier.cap_across": ("柱の頭の梁の幅", "±" + NUMBER, 2),
        "pier.cap_d": ("柱の頭の梁の厚み（柱の所）", NUMBER, 1),
        "pier.cap_end_d": ("柱の頭の梁の厚み（端）", NUMBER, 1)}
PIER_KINDS = ("elevated", "road_elevated", "canal_elevated")  # 橋脚を絵に描き込む高架（#480）


def cap_table(text):
    """床の下の値の表から {"rail"・"road": {dims のキー: 値}}。表の形が変わって読めないときは ValueError。"""
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else None
            for line in text.splitlines()]
    starts = [i for i, cells in enumerate(rows) if cells == HEADER]
    if len(starts) != 1:
        raise ValueError(f"見出しが {HEADER} の表が {len(starts)} 個ある（1 個のはず）")
    body = []
    for cells in rows[starts[0] + 2:]:  # 次の行は区切り
        if cells is None:
            break
        body.append(cells)
    table = {group: {} for group in GROUPS}
    for key, (label, pattern, scale) in ROWS.items():
        found = [cells for cells in body if cells[0] == label]
        if len(found) != 1:
            raise ValueError(f"表の行「{label}」が {len(found)} 個ある（1 個のはず）")
        numbers = [re.fullmatch(pattern, c) for c in found[0][1:3]]
        if len(numbers) != 2 or not all(numbers):
            raise ValueError(f"表の行が読めない: {found[0]}")
        for group, number in zip(GROUPS, numbers):
            table[group][key] = float(number.group(1)) * scale
    return table


def cap_errors(table, entries):
    """table は cap_table の結果、entries は [(物の名前, infra のフォルダ, dims, 3 つとも要るか)]。食い違いの文の一覧。"""
    errors = []
    for name, group, dims, required in entries:
        present = [key for key in ROWS if key in dims]
        if present and group not in table:
            errors.append(f"{name}: {group} の梁の値は規格の表に無い")
            continue
        for key in ROWS if required or present else ():
            want = table.get(group, {}).get(key)
            if key not in dims:
                errors.append(f"{name}: dims に {key} が無い（AMI の既定の値で描かれる）。規格の表は {want}")
            elif want is not None and abs(dims[key] - want) > 1e-6:
                errors.append(f"{name}: {key} が {dims[key]}、規格の表は {want}")
    return errors


def group_of(path):
    """way.json のある infra のフォルダ（rail・road など）。"""
    group = os.path.basename(os.path.dirname(os.path.dirname(path)))
    return ALIAS.get(group, group)


def cap_entries():
    """infra の dims.json（線路・道路）と、全部の way.json の描くときと同じ読み方の dims。"""
    entries = []
    for group in GROUPS:
        with open(os.path.join(ami_way.INFRA, group, "dims.json"), encoding="utf-8") as f:
            entries.append((f"infra/{group}/dims.json", group, json.load(f), True))
    for name, path in ami_way.specs().items():
        spec = ami_way.load_spec(path)
        entries.append((name, group_of(path), ami_way_hooks.dims_of(spec, path), spec.get("kind") in PIER_KINDS))
    return entries


class TestPierCapDims(unittest.TestCase):
    def test_dims_match_spec_table(self):
        with open(SPEC_PAGE, encoding="utf-8") as f:
            table = cap_table(f.read())
        self.assertEqual(cap_errors(table, cap_entries()), [])

    def test_piers_and_copies_are_collected(self):
        """比べる相手が拾えず、何も比べないまま通ることを防ぐ。"""
        entries = cap_entries()
        required = {name for name, _, _, needed in entries if needed}
        self.assertLessEqual({"infra/rail/dims.json", "infra/road/dims.json", "pak256_rail_elev", "pak256_road_elev",
                              "pak256_narrow_rail_elev", "pak256_wide_rail_elev", "pak256_canal_elev"},
                             required)
        copies = {name for name, _, dims, _ in entries if "pier.cap_across" in dims}
        self.assertLessEqual({"pak256_road_elev", "pak256_road_bridge", "pak256_canal_elev", "pak256_canal_bridge"}, copies)  # 値を way.json に写した物


PAGE = """## 断面

| 所 | 線路 | 道路 |
|---|---|---|
| 床の上面の幅 | ±6.6 | ±12.3 |

| 値 | 線路 | 道路 | 出どころ |
|---|---|---|---|
| 柱の頭の梁の幅 | ±5.4 | ±11.1 | - |
| 柱の頭の梁の厚み（柱の所） | 1.2 | 1.3 | - |
| 柱の頭の梁の厚み（端） | 0.5 | 0.6 | - |

本文。
"""
RAIL = {"pier.cap_across": 10.8, "pier.cap_d": 1.2, "pier.cap_end_d": 0.5}


class TestChecker(unittest.TestCase):
    """検査そのものが、食い違いを見逃さないこと（作り物の表と dims）。"""

    def test_reads_full_width_and_depths(self):
        self.assertEqual(cap_table(PAGE), {"rail": RAIL,
                                           "road": {"pier.cap_across": 22.2, "pier.cap_d": 1.3, "pier.cap_end_d": 0.6}})

    def test_match_and_unrelated_dims(self):
        entries = [("a", "rail", RAIL, True), ("b", "rail", {"rail.in": 0.7}, False), ("c", "canal", {}, False)]
        self.assertEqual(cap_errors(cap_table(PAGE), entries), [])

    def test_wrong_value(self):
        for key in RAIL:
            errors = cap_errors(cap_table(PAGE), [("a", "rail", dict(RAIL, **{key: 9.9}), False)])
            self.assertEqual(len(errors), 1)
            self.assertIn(f"{key} が 9.9", errors[0])

    def test_missing_key(self):
        part = {"pier.cap_d": 1.2}
        for required in (True, False):  # 写しが一部だけでも失敗
            errors = cap_errors(cap_table(PAGE), [("a", "rail", part, required)])
            self.assertEqual(len(errors), 2)
        self.assertEqual(len(cap_errors(cap_table(PAGE), [("a", "rail", {}, True)])), 3)

    def test_group_without_column(self):
        self.assertEqual(len(cap_errors(cap_table(PAGE), [("a", "canal", RAIL, False)])), 1)

    def test_broken_table(self):
        for text in (PAGE.replace("| 出どころ |", "| 元 |"), PAGE + PAGE, PAGE.replace("柱の頭の梁の幅", "梁の幅"),
                     PAGE.replace("±5.4", "5.4"), PAGE.replace("| 1.2 | 1.3 |", "| 1.2 | 未定 |"),
                     PAGE.replace("| 0.5 | 0.6 |", "| 0.5〜0.6 | 0.6 |"),
                     PAGE.replace("| 柱の頭の梁の幅 | ±5.4 | ±11.1 | - |\n", "| 柱の頭の梁の幅 | ±5.4 | ±11.1 | - |\n" * 2)):
            with self.assertRaises(ValueError):
                cap_table(text)


if __name__ == "__main__":
    unittest.main()
