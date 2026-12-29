"""橋の端の欄干の下の壁が、手前の絵にも入っていることの確かめ（#1556）。MIT License。

車より手前に描くのは手前の絵だけなので、壁が奥の絵にしか無いと、上り口の車の下側が壁の外にはみ出して見える。
橋を足したら、組む道具（ami_way.py など）が ami_way_hooks.bridge_wall_front を掛ける。掛け忘れたシートは、掛けると画素が変わるので落ちる。
運河の橋は手前の絵が槽の壁を持ち、モノレールの橋は手前の欄干が無いので対象外。
"""
import glob
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ami_way_hooks  # noqa: E402

SKIP = ("pak256_canal_bridge", "pak256_monorail_track_bridge")


class BridgeWallTest(unittest.TestCase):
    def test_every_bridge_sheet_has_the_wall_in_front(self):
        names = []
        for folder in sorted(glob.glob(os.path.join(ROOT, "infra", "*", "*bridge*"))):
            name = os.path.basename(folder)
            if name in SKIP:
                continue
            names.append(name)
            with Image.open(os.path.join(folder, name + ".png")) as im:
                rgb = np.array(im.convert("RGB"))
            with open(os.path.join(folder, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            with self.subTest(name):
                diff = int((ami_way_hooks.bridge_wall_front(rgb, text) != rgb).any(axis=2).sum())
                self.assertEqual(diff, 0, f"{name}: 手前の絵に欄干の下の壁が無い（ami_way_hooks.bridge_wall_front を掛ける）")
        self.assertIn("pak256_road_bridge", names)


SIZE = 64
CLEAR = (231, 255, 255)
RAIL = (10, 20, 30)
MARK = (90, 90, 90)
# 隣の升の絵（行 1 の列）と、そこに置く印の点 (y, x)
NEIGHBORS = {"backimage[ew]": (0, 20, 20), "backimage[ns]": (1, 20, 40), "backpillar[w]": (2, 40, 20),
             "backpillar[s]": (3, 40, 40), "frontimage[ns]": (4, 50, 30), "frontimage[ew]": (5, 50, 34)}
# 端の種類 → 写さない点（印が隣の升のずれだけ動いた所）。SIZE 64 で、横 16、下 8、段の高さは 4
EXCLUDED = {
    ("start", "e"): [(28, 36), (48, 36)], ("ramp", "e"): [(24, 36), (44, 36)], ("ramp2", "e"): [(20, 36), (40, 36)],
    ("start", "s"): [(28, 24), (48, 24)], ("ramp", "s"): [(24, 24), (44, 24)], ("ramp2", "s"): [(20, 24), (40, 24)],
    ("start", "n"): [(42, 46)], ("ramp", "n"): [(38, 46)], ("ramp2", "n"): [(34, 46)],
    ("start", "w"): [(42, 18)], ("ramp", "w"): [(38, 18)], ("ramp2", "w"): [(34, 18)],
}
# 2 段の橋でも、端の始まり（start2）は隣と同じ高さ
EXCLUDED.update({("start2", f): EXCLUDED["start", f] for f in "nsew"})
SNOW_SHIFT = 2  # 雪（[1]）の隣の絵の印は、夏より右に置く
DIAMOND_X = {"n": 16, "w": 48}  # 低い側の端で、地面の道の菱形の中心の x（y は 40）


class BridgeWallSyntheticTest(unittest.TestCase):
    """小さな作り物のシートで、写す画素と写さない画素を確かめる。行 0 が奥、行 4 が手前、行 1 が隣の升。"""

    def setUp(self):
        self.kinds = [(k, f, season) for season in (0, 1) for k, f in EXCLUDED]
        self.rgb = np.full((5 * SIZE, len(self.kinds) * SIZE, 3), CLEAR, dtype=np.uint8)
        lines = []
        for col, (kind, face, season) in enumerate(self.kinds):
            self.cell(0, col)[10:] = self.wall(col)
            self.cell(4, col)[10:12] = RAIL
            lines.append(f"front{kind}[{face}][{season}]=x.4.{col},0,0")
        for key, (col, y, x) in NEIGHBORS.items():
            for season in (0, 1):
                c = col + season * len(NEIGHBORS)
                self.cell(1, c)[y, x + season * SNOW_SHIFT] = MARK
                lines.append(f"{key}[{season}]=x.1.{c},0,0")
        self.text = "\n".join(lines)

    def cell(self, row, col, sheet=None):
        sheet = self.rgb if sheet is None else sheet
        return sheet[row * SIZE:(row + 1) * SIZE, col * SIZE:(col + 1) * SIZE]

    def wall(self, col):
        return (100 + col, 50, 60)

    def test_wall_is_copied_except_under_neighbors(self):
        out = ami_way_hooks.bridge_wall_front(self.rgb, self.text, size=SIZE)
        for col, (kind, face, season) in enumerate(self.kinds):
            with self.subTest(f"{kind}{face}{season}"):
                excluded = [(y, x + season * SNOW_SHIFT) for y, x in EXCLUDED[kind, face]]
                got = self.cell(4, col, out)
                want = np.full((SIZE, SIZE, 3), CLEAR, dtype=np.uint8)
                want[10:12] = RAIL
                want[12:] = self.wall(col)
                for y, x in excluded:
                    want[y, x] = CLEAR
                if face in DIAMOND_X:  # 菱形の中は写さない。外は全部写る
                    cx = DIAMOND_X[face]
                    self.assertEqual(tuple(got[40, cx]), CLEAR)
                    box = (slice(25, 56), slice(max(cx - 24, 0), cx + 25))
                    want[box] = got[box]
                    self.assertEqual(tuple(got[24, cx]), self.wall(col))
                    self.assertEqual(tuple(got[56, cx]), self.wall(col))
                    for y, x in excluded:
                        self.assertEqual(tuple(got[y, x]), CLEAR)
                self.assertEqual(int((got != want).any(axis=2).sum()), 0)
        again = ami_way_hooks.bridge_wall_front(out, self.text, size=SIZE)
        self.assertTrue((again == out).all(), "2 回掛けると変わる")

    def test_wall_already_copied_under_a_neighbor_is_cleared(self):
        col = self.kinds.index(("start", "e", 0))
        self.cell(4, col)[28, 36] = self.wall(col)
        out = ami_way_hooks.bridge_wall_front(self.rgb, self.text, size=SIZE)
        self.assertEqual(tuple(self.cell(4, col, out)[28, 36]), CLEAR)

    def test_missing_neighbor_line_is_named(self):
        text = self.text.replace("backimage[ew][0]=", "x=")
        with self.assertRaisesRegex(ValueError, r"backimage\[ew\]\[0\]"):
            ami_way_hooks.bridge_wall_front(self.rgb, text, size=SIZE)


if __name__ == "__main__":
    unittest.main()
