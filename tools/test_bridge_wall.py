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
                self.assertEqual(diff, 0, f"{name}: 手前の絵に欄干の下の壁が無い（ami_way_hooks.bridge_wall_front_file を掛ける）")
        self.assertIn("pak256_road_bridge", names)


if __name__ == "__main__":
    unittest.main()
