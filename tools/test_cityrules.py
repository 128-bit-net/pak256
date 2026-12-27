"""cityrules.tab の街の規則が、狙った盤面で当てはまる・当てはまらないことの検査。MIT License。

本体 simcity.cc の bewerte_loc を真似た照合（記号の意味と 90 度ずつの回転）を、小さな盤面で試す。
#8 で、役場が 1x1 だと街の道が 1 タイルだけになり、道を延ばす規則が当てはまらず街が育たなかった。
それを繰り返さないための検査。ゲームでの見え方は見ない。
python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 盤面の記号: n 空き地、s 道、h 家。盤面の外は None（本体は「規則を使えない」とする）
CELL = {
    "S": lambda c: c != "s",   # 道でない
    "s": lambda c: c == "s",
    "n": lambda c: c == "n",
    "H": lambda c: c != "h",   # 家でない
    "h": lambda c: c == "h",
    "T": lambda c: True,       # 停留所は盤面に置かない
    "t": lambda c: False,
    "U": lambda c: True,
    "u": lambda c: True,
    ".": lambda c: True,
}


def load_rules():
    rules = {}
    with open(os.path.join(ROOT, "config", "cityrules.tab"), encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^((?:house|road)_\d+)\s*=\s*(.+?)\s*$", line)
            if m:
                rules[m.group(1)] = m.group(2).split()
    return rules


def rotations(rows):
    """規則の (dx, dy, 記号) の並びを、0・90・180・270 度に回した 4 通りにして返す。"""
    n = len(rows)
    c = n // 2
    base = [(x - c, y - c, rows[y][x]) for y in range(n) for x in range(n)]
    out = []
    for k in range(4):
        cur = base
        for _ in range(k):
            cur = [(dy, -dx, f) for dx, dy, f in cur]
        out.append(cur)
    return out


def matches(rows, board, pos):
    """盤面（文字列の並び）の pos=(x, y) で、規則 rows がどれかの回転で当てはまるか。"""
    for rot in rotations(rows):
        ok = True
        for dx, dy, flag in rot:
            x, y = pos[0] + dx, pos[1] + dy
            if not (0 <= y < len(board) and 0 <= x < len(board[y])):
                ok = False
                break
            if not CELL[flag](board[y][x]):
                ok = False
                break
        if ok:
            return True
    return False


def board(text):
    return [list(r) for r in text.split()]


def field(width=13, roads=(), houses=()):
    """width×width の空き地に、道の升と家の升を置いた盤面。"""
    b = [["n"] * width for _ in range(width)]
    for x, y in roads:
        b[y][x] = "s"
    for x, y in houses:
        b[y][x] = "h"
    return b


# 役場の脇の 1 升だけの道。(6, 6)
ONE = [(6, 6)]
# (6, 5)〜(6, 9) の縦の道と、その下の横の道を使う形
UP = [(6, y) for y in range(6, 10)]
ACROSS = [(x, 8) for x in range(3, 10)]


class CityRulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = load_rules()

    def matching(self, prefix, b, pos):
        return [k for k, rows in self.rules.items() if k.startswith(prefix) and matches(rows, b, pos)]

    def test_rules_exist(self):
        self.assertEqual(sorted(k for k in self.rules if k.startswith("road")), ["road_1", "road_2", "road_3", "road_4"])

    def test_road_rules_are_always_tried(self):
        # 道の規則は chance = -7（選んだ升では必ず試す）。
        with open(os.path.join(ROOT, "config", "cityrules.tab"), encoding="utf-8") as f:
            chances = dict(re.findall(r"^(road_\d+)\.chance\s*=\s*(-?\d+)", f.read(), re.M))
        self.assertEqual(chances, {f"road_{i}": "-7" for i in range(1, 5)})

    def test_single_road_tile_is_not_extended_near_another_road(self):
        # 役場の脇の 1 升の道は、3 升以内にほかの道があると延ばさない。
        for near, far in [((6, 2), (6, 1)), ((3, 5), (2, 5))]:
            self.assertNotIn("road_1", self.matching("road", field(roads=ONE + [near]), (6, 5)), near)
            self.assertIn("road_1", self.matching("road", field(roads=ONE + [far]), (6, 5)), far)

    def test_single_road_tile_can_be_extended(self):
        # 役場の脇の道は 1 タイル。その 4 方向のどこでも、道が延ばせて、家は建たない。
        b = field(roads=ONE)
        for pos in [(5, 6), (7, 6), (6, 5), (6, 7)]:
            self.assertIn("road_1", self.matching("road", b, pos), pos)
            self.assertEqual(self.matching("house", b, pos), [], pos)

    def test_straight_road_is_extended(self):
        self.assertIn("road_2", self.matching("road", field(roads=UP), (6, 5)))

    def test_road_is_not_extended_next_to_a_parallel_road(self):
        # 並ぶ道は 4 升以上あける。左 3 升目に道があると延ばさず、4 升目なら延ばす。
        near = field(roads=UP + [(3, y) for y in range(3, 6)])
        far = field(roads=UP + [(2, y) for y in range(3, 6)])
        self.assertNotIn("road_2", self.matching("road", near, (6, 5)))
        self.assertIn("road_2", self.matching("road", far, (6, 5)))
        right_near = field(roads=UP + [(9, y) for y in range(3, 6)])
        right_far = field(roads=UP + [(10, y) for y in range(3, 6)])
        self.assertNotIn("road_2", self.matching("road", right_near, (6, 5)))
        self.assertIn("road_2", self.matching("road", right_far, (6, 5)))

    def test_branch_from_straight_road(self):
        self.assertIn("road_3", self.matching("road", field(roads=ACROSS), (6, 7)))
        with_branch = field(roads=ACROSS + [(3, 7), (3, 6)])
        self.assertNotIn("road_3", self.matching("road", with_branch, (6, 7)))
        # 枝の先の 1 行手前（元の道と反対側）に道があると出さない
        self.assertNotIn("road_3", self.matching("road", field(roads=ACROSS + [(3, 6)]), (6, 7)))

    def test_house_faces_road(self):
        self.assertIn("house_1", self.matching("house", field(roads=ACROSS), (6, 7)))

    def test_no_house_straight_ahead_of_road_end(self):
        # 道の端のまっすぐ先は、道を延ばすために空けておく。
        self.assertEqual(self.matching("house", field(roads=UP), (6, 5)), [])

    def test_house_beside_road_end(self):
        # 端の脇には建つ（建たないと、本体が選ぶ範囲が道の先に届かず、街が止まる）。
        b = field(roads=UP)
        for pos in [(5, 6), (7, 6)]:
            self.assertTrue({"house_5", "house_6"} & set(self.matching("house", b, pos)), pos)

    def test_house_behind_front_house(self):
        # 道の前の家の裏（道に接しない升）にも建つ。
        b = field(roads=ACROSS, houses=[(x, 7) for x in (5, 6, 7)])
        self.assertIn("house_4", self.matching("house", b, (6, 6)))
        for side in [(5, 6), (7, 6)]:
            road_side = field(roads=ACROSS + [side], houses=[(x, 7) for x in (5, 6, 7)])
            self.assertNotIn("house_4", self.matching("house", road_side, (6, 6)), side)


if __name__ == "__main__":
    unittest.main()
