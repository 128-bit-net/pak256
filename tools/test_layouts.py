"""向きの数の表（docs/directions.md）と、表から数えた値が合うこと。MIT License。

    python -X utf8 -m unittest discover -s tools -p "test_layouts.py"
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layouts  # noqa: E402

DOC = os.path.join(layouts.ROOT, "docs", "directions.md")
ROW = re.compile(r"^\| `(pak256_[a-z0-9_]+)` \| (\d+) \|", re.M)


class LayoutsTest(unittest.TestCase):
    def test_count_sees_duplicated_views(self):
        dat = ("obj=building\ntype=com\nname=x\ndims=1,1,4\n"
               + "".join(f"backimage[{i}][0][0][0][0][0]=a.0.{i % 2}\n" for i in range(4)))
        self.assertEqual(layouts.count(dat)[4:], (4, 2))

    def test_table_matches_objects(self):
        with open(DOC, encoding="utf-8") as f:
            listed = {name: int(n) for name, n in ROW.findall(f.read())}
        short = {r[2]: r[5] for r in layouts.rows() if r[5] < 4}
        self.assertEqual(listed, short, "docs/directions.md の表と、違う絵が 4 通りに満たない物が合わない。"
                                        "物を足したら、足すか足さないかと理由を表に書く")


if __name__ == "__main__":
    unittest.main()
