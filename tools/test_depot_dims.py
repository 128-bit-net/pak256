"""車庫の入口の寸法の検査: 車庫の描き方が読む dims の depot.<種類>.door_w・door_h と、坑口を通る車両の空間
（ami_way_blender.py の TUNNEL_CLEARANCE）が、規格の表と同じこと（#430・#437）。
道路の坑口の半幅だけは、街どうしの道路の舗装の端（road.paved_half）と同じこと（#438）。
規格は site/spec/canal-monorail-depot.md の「入口」の表（半幅と高さ）。dims の door_w は全幅。
値が無いと AMI の既定の寸法で黙って描かれる（#422）ので、無いときも失敗にする。
見るのは入口だけ。壁の厚み・外壁の位置は、規格が AMI の既定と同じと決めていて dims に書かないので対象外。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import ast
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_way  # noqa: E402
import ami_way_hooks  # noqa: E402

SPEC_PAGE = os.path.join(ami_way.ROOT, "site", "spec", "canal-monorail-depot.md")
# 表の「車庫」の列と、AMI の車庫の種類（base の ami_<種類>_depot）
KINDS = {"道路": "road", "線路": "rail", "路面軌道": "tram", "運河": "canal", "モノレール": "monorail"}
HEADER = ["車庫", "入口の半幅", "入口の高さ"]


def entrance_table(text):
    """「### 入口」の表から {種類: (全幅 m, 高さ m)}。表の形が変わって読めないときは ValueError。"""
    section = re.search(r"^### 入口\n(.*?)(?=^#|\Z)", text, re.M | re.S)
    if not section:
        raise ValueError("「### 入口」の節が無い")
    rows = [[c.strip() for c in line.strip().strip("|").split("|")]
            for line in section.group(1).splitlines() if line.startswith("|")]
    if len(rows) < 3 or rows[0][:3] != HEADER:
        raise ValueError(f"入口の表の見出しが {HEADER} でない")
    table = {}
    for cells in rows[2:]:  # 0 は見出し、1 は区切り
        # 「7.5」か「7.5（c 0.216）」の数。ほかの書き方（範囲など）は読めないとして止める
        numbers = [re.fullmatch(r"(\d+(?:\.\d+)?)(?:（[^（）]*）)?", c) for c in cells[1:3]]
        if cells[0] not in KINDS or len(numbers) != 2 or not all(numbers):
            raise ValueError(f"入口の表の行が読めない: {cells}")
        table[KINDS[cells[0]]] = (float(numbers[0].group(1)) * 2, float(numbers[1].group(1)))
    if len(rows) - 2 != len(KINDS) or set(table) != set(KINDS.values()):
        raise ValueError("入口の表は車庫 5 つの行を 1 つずつ持つ")
    return table


def door_errors(table, depots):
    """table は entrance_table の結果、depots は [(物の名前, 種類, 描くときに読む dims)]。食い違いの文の一覧。"""
    errors = [f"{kind}: 規格の表にあるが、車庫の way.json が無い" for kind in sorted(set(table) - {k for _, k, _ in depots})]
    for name, kind, dims in depots:
        if kind not in table:
            errors.append(f"{name}: 規格の表に {kind} の行が無い")
            continue
        for key, want in zip(("door_w", "door_h"), table[kind]):
            key = f"depot.{kind}.{key}"
            if key not in dims:
                errors.append(f"{name}: dims に {key} が無い（AMI の既定の値で描かれる）。規格の表は {want}")
            elif abs(dims[key] - want) > 1e-6:
                errors.append(f"{name}: {key} が {dims[key]}、規格の表は {want}")
    return errors


# 坑口の種類（way.json の kind）と、表の車庫の種類
TUNNELS = {"tunnel": "rail", "monorail_tunnel": "monorail", "road_tunnel": "road", "canal_tunnel": "canal"}
BLENDER_SCRIPT = os.path.join(ami_way.ROOT, "tools", "ami_way_blender.py")


def tunnel_clearance(source):
    """ami_way_blender.py の TUNNEL_CLEARANCE の {kind: (半幅, 高さ)}。Blender の中でしか読み込めないので、代入の文を読む。"""
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and [getattr(t, "id", None) for t in node.targets] == ["TUNNEL_CLEARANCE"]:
            return ast.literal_eval(node.value)
    raise ValueError("TUNNEL_CLEARANCE の代入が無い")


def tunnel_errors(table, clearance):
    """坑口の空間（半幅と高さ）と入口の表（全幅と高さ）の食い違いの文の一覧。"""
    errors = [f"{kind}: TUNNEL_CLEARANCE に無い" for kind in sorted(set(TUNNELS) - set(clearance))]
    for kind, (half, height) in sorted(clearance.items()):
        want = table.get(TUNNELS.get(kind))
        if want is None:
            errors.append(f"{kind}: 規格の表に対応する行が無い")
        elif abs(half * 2 - want[0]) > 1e-6 or abs(height - want[1]) > 1e-6:
            errors.append(f"{kind}: TUNNEL_CLEARANCE が {(half, height)}、規格の表は半幅 {want[0] / 2}・高さ {want[1]}")
    return errors


def depot_dims():
    """infra の車庫ごとに、描くときと同じ読み方の dims。"""
    found = []
    for name, path in ami_way.specs().items():
        spec = ami_way.load_spec(path)
        if spec.get("kind") == "depot":
            kind = spec["base"].removeprefix("ami_").removesuffix("_depot")
            found.append((name, kind, ami_way_hooks.dims_of(spec, path)))
    return found


class TestDepotDims(unittest.TestCase):
    def test_tunnel_clearance_matches_spec_table(self):
        with open(SPEC_PAGE, encoding="utf-8") as f:
            table = entrance_table(f.read())
        # 道路の坑口だけは車庫の入口より広く、街どうしの道路の舗装の端まで（#438。規格の「入口」の表の下）
        inter = ami_way.specs()["pak256_road_inter"]
        paved_half = ami_way_hooks.dims_of(ami_way.load_spec(inter), inter)["road.paved_half"]
        table["road"] = (paved_half * 2, table["road"][1])
        # 運河の坑口だけは車庫の入口（6.0×7.4）でなく、穴と同じ（水面の半幅 9.5・高さ 8.0。#1222）
        canal = ami_way.specs()["pak256_canal_tunnel"]
        dims = ami_way_hooks.dims_of(ami_way.load_spec(canal), canal)
        self.assertEqual(dims["tunnel.expressway_bore_half"], dims["canal.water_half"])
        table["canal"] = (dims["tunnel.expressway_bore_half"] * 2, dims["tunnel.bore_h"])
        with open(BLENDER_SCRIPT, encoding="utf-8") as f:
            self.assertEqual(tunnel_errors(table, tunnel_clearance(f.read())), [])

    def test_dims_match_spec_table(self):
        with open(SPEC_PAGE, encoding="utf-8") as f:
            table = entrance_table(f.read())
        self.assertEqual(door_errors(table, depot_dims()), [])


PAGE = """## 車庫

### 入口

| 車庫 | 入口の半幅 | 入口の高さ | 決めた元 |
|---|---|---|---|
| 道路 | 7.5（c 0.216） | 5.8（34px） | - |
| 線路 | 4.0（c 0.348） | 7.6（45px） | - |
| 路面軌道 | 3.5 | 7.2 | - |
| 運河 | 6.0 | 7.4 | - |
| モノレール | 3.0 | 7.0 | - |

## 次の節
"""
GOOD = {"depot.rail.door_w": 8.0, "depot.rail.door_h": 7.6}


class TestChecker(unittest.TestCase):
    """検査そのものが、食い違いを見逃さないこと（作り物の表と dims）。"""
    table = {"rail": (8.0, 7.6)}

    def test_reads_full_width_and_height(self):
        self.assertEqual(entrance_table(PAGE), {"road": (15.0, 5.8), "rail": (8.0, 7.6), "tram": (7.0, 7.2),
                                                "canal": (12.0, 7.4), "monorail": (6.0, 7.0)})

    def test_match(self):
        self.assertEqual(door_errors(self.table, [("a", "rail", GOOD)]), [])

    def test_missing_key(self):
        errors = door_errors(self.table, [("a", "rail", {"depot.rail.door_w": 8.0})])
        self.assertEqual(len(errors), 1)
        self.assertIn("depot.rail.door_h が無い", errors[0])

    def test_wrong_value(self):
        errors = door_errors(self.table, [("a", "rail", dict(GOOD, **{"depot.rail.door_w": 4.0}))])
        self.assertEqual(len(errors), 1)
        self.assertIn("depot.rail.door_w が 4.0", errors[0])

    def test_depot_without_row_and_row_without_depot(self):
        errors = door_errors(self.table, [("a", "maglev", {})])
        self.assertEqual(len(errors), 2)

    def test_tunnel_clearance(self):
        table = entrance_table(PAGE)
        good = tunnel_clearance('TUNNEL_CLEARANCE = {"tunnel": (4.0, 7.6), "monorail_tunnel": (3.0, 7.0), "road_tunnel": (7.5, 5.8), "canal_tunnel": (6.0, 7.4)}')
        self.assertEqual(tunnel_errors(table, good), [])
        self.assertEqual(len(tunnel_errors(table, dict(good, tunnel=(4.0, 7.0)))), 1)
        self.assertEqual(len(tunnel_errors(table, dict(good, road_tunnel=(7.0, 5.8)))), 1)
        self.assertEqual(len(tunnel_errors(table, {"tunnel": (4.0, 7.6), "x": (1, 1)})), 4)
        with self.assertRaises(ValueError):
            tunnel_clearance("X = 1")

    def test_broken_table(self):
        for text in (PAGE.replace("### 入口", "### 出口"), PAGE.replace("入口の半幅", "入口の幅"),
                     PAGE.replace("| 運河 | 6.0 | 7.4 | - |\n", ""), PAGE.replace("| 3.0 | 7.0 |", "| 未定 | 7.0 |"),
                     PAGE.replace("| 運河 |", "| リニア |"), PAGE.replace("| 3.0 | 7.0 |", "| 3.0 | 7.0〜8.0 |"),
                     PAGE.replace("| 運河 | 6.0 | 7.4 | - |\n", "| 運河 | 6.0 | 7.4 | - |\n" * 2)):
            with self.assertRaises(ValueError):
                entrance_table(text)


if __name__ == "__main__":
    unittest.main()
