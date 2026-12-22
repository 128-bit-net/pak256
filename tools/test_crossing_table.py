"""サイトの踏切の表の検査: 名前・2 つの道の速さ・登場年が、infra/crossing/ の dat と同じこと（#870）。
表は site/spec/rail.md の「踏切」の 1 つ。速さは dat の waytype[0]・[1] の順（speed[0]・speed[1]）。
表に無い踏切も、dat に無い行も失敗にする。名前の欄が「作らない…」の行は、踏切を作らない組なので数えない。
踏切の組（道の種類）と登場の月は見ない。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import glob
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_way  # noqa: E402

SPEC_PAGE = os.path.join(ami_way.ROOT, "site", "spec", "rail.md")
HEADER = ["踏切", "名前", "道の速さ（順は dat の `waytype[0]`・`[1]`）", "登場"]
NOT_MADE = "作らない"


def crossing_table(text):
    """踏切の表から {名前: (speed[0], speed[1], 登場年)}。表の形が変わって読めないときは ValueError。"""
    lines = text.splitlines()
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else None for line in lines]
    starts = [i for i, cells in enumerate(rows) if cells == HEADER]
    if len(starts) != 1:
        raise ValueError(f"見出しが {HEADER} の表が {len(starts)} 個ある（1 個のはず）")
    table = {}
    for cells in rows[starts[0] + 2:]:  # 次の行は区切り
        if cells is None:
            break
        if len(cells) != len(HEADER):
            raise ValueError(f"表の行の欄が {len(HEADER)} 個でない: {cells}")
        if cells[1].startswith(NOT_MADE):
            continue
        name = re.match(r"`(pak256_crossing_\w+)`", cells[1])  # 後ろの（…）は補足
        speeds = re.fullmatch(r"(\d+)・(\d+)", cells[2])
        if not name or not speeds or not re.fullmatch(r"\d+", cells[3]):
            raise ValueError(f"表の行が読めない: {cells}")
        if name.group(1) in table:
            raise ValueError(f"表に {name.group(1)} の行が 2 つある")
        table[name.group(1)] = (int(speeds.group(1)), int(speeds.group(2)), int(cells[3]))
    return table


def dat_values(text):
    """踏切の dat 1 つから (名前, (speed[0], speed[1], 登場年))。"""
    values = dict(line.split("=", 1) for line in text.splitlines() if "=" in line and not line.startswith("#"))
    return values["name"], (int(values["speed[0]"]), int(values["speed[1]"]), int(values["intro_year"]))


def crossing_dats(infra=ami_way.INFRA):
    """infra/crossing/ の全部の dat の {名前: (speed[0], speed[1], 登場年)}。"""
    found = {}
    for path in sorted(glob.glob(os.path.join(infra, "crossing", "*", "*.dat"))):
        with open(path, encoding="utf-8") as f:
            name, values = dat_values(f.read())
        found[name] = values
    return found


def crossing_errors(table, dats):
    """表と dat の食い違いの文の一覧。"""
    errors = [f"{name}: dat はあるが、表に行が無い" for name in sorted(set(dats) - set(table))]
    errors += [f"{name}: 表に行はあるが、dat が無い" for name in sorted(set(table) - set(dats))]
    for name in sorted(set(table) & set(dats)):
        for label, have, want in zip(("speed[0]", "speed[1]", "登場年"), table[name], dats[name]):
            if have != want:
                errors.append(f"{name}: 表の {label} が {have}、dat は {want}")
    return errors


class TestCrossingTable(unittest.TestCase):
    def test_table_matches_dats(self):
        with open(SPEC_PAGE, encoding="utf-8") as f:
            table = crossing_table(f.read())
        dats = crossing_dats()
        self.assertTrue(dats)  # dat が拾えず、何も比べないまま通ることを防ぐ
        self.assertEqual(crossing_errors(table, dats), [])


PAGE = """## 踏切

| 踏切 | 名前 | 道の速さ（順は dat の `waytype[0]`・`[1]`） | 登場 |
|---|---|---|---|
| 線路 × 道路 | `pak256_crossing_a` | 40・160 | 1900 |
| 線路 × 運河 | `pak256_crossing_b`（補足） | 160・60 | 1930 |
| 路面軌道 × 道路 | 作らない（本体が踏切を作らない） | — | — |

本文。
"""
DAT = """# コメント=無視
obj=crossing
name=pak256_crossing_a
intro_year=1900
waytype[0]=road
speed[0]=40
speed[1]=160
"""
DATS = {"pak256_crossing_a": (40, 160, 1900), "pak256_crossing_b": (160, 60, 1930)}


class TestChecker(unittest.TestCase):
    """検査そのものが、食い違いを見逃さないこと（作り物の表と dat）。"""

    def test_reads_table_and_dat(self):
        self.assertEqual(crossing_table(PAGE), DATS)
        self.assertEqual(dat_values(DAT), ("pak256_crossing_a", DATS["pak256_crossing_a"]))
        self.assertEqual(crossing_errors(crossing_table(PAGE), DATS), [])

    def test_wrong_value_on_either_side(self):
        for i, label in enumerate(("speed[0]", "speed[1]", "登場年")):
            for delta in (-1, 1):  # 表が大きい場合と小さい場合
                changed = list(DATS["pak256_crossing_a"])
                changed[i] += delta
                (error,) = crossing_errors(crossing_table(PAGE), dict(DATS, pak256_crossing_a=tuple(changed)))
                self.assertIn(f"pak256_crossing_a: 表の {label}", error)

    def test_missing_on_either_side(self):
        table = crossing_table(PAGE)
        (error,) = crossing_errors(table, {"pak256_crossing_a": DATS["pak256_crossing_a"]})
        self.assertIn("pak256_crossing_b: 表に行はあるが", error)
        (error,) = crossing_errors(table, dict(DATS, pak256_crossing_c=(1, 2, 3)))
        self.assertIn("pak256_crossing_c: dat はあるが", error)

    def test_broken_table(self):
        row = "| 線路 × 道路 | `pak256_crossing_a` | 40・160 | 1900 |\n"
        for text in (PAGE.replace("| 登場 |", "| 年 |"), PAGE + PAGE, PAGE.replace("40・160", "40/160"),
                     PAGE.replace("| 1900 |", "| 1900 年 |"), PAGE.replace("`pak256_crossing_a`", "a"),
                     PAGE.replace("| 40・160 |", "|"), PAGE.replace("| 1900 |", "| 1900 | 余り |"),
                     PAGE.replace(row, row * 2)):
            with self.assertRaises(ValueError):
                crossing_table(text)


if __name__ == "__main__":
    unittest.main()
