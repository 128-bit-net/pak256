"""高架の運河・運河の橋の、升の継ぎ目の検査（ami_way_canal_deck.py。#1276）。Blender は使わない。MIT License。

絵のコマをゲームと同じ置き方で並べ、床の下の縁の切れ目と、壁の外へはみ出した柱を探す。
"""
import os
import re
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_way  # noqa: E402

CELL, CLEAR = ami_way.CELL_SIZE, (231, 255, 255)
ELEV, BRIDGE = "pak256_canal_elev", "pak256_canal_bridge"
# 升 (東, 南) と絵のキー
LINES = {"横の斜め": [((i + k, -i), key) for i in range(3) for k, key in ((0, "diagonal[se]"), (1, "diagonal[nw]"))],
         "東西": [((i, 0), "image[ew]") for i in range(3)], "南北": [((0, -i), "image[ns]") for i in range(3)]}
CURVES = {"右": ([((0, 0), "image[ew]"), ((1, 0), "image[sw]"), ((1, 1), "image[ns]")], (1, 0), 1),
          "左": ([((0, -1), "image[ns]"), ((0, 0), "image[ne]"), ((1, 0), "image[ew]")], (0, 0), -1)}


def cells(name, season=0):
    """dat のキー → コマの (画素, 絵のある所)"""
    folder = os.path.dirname(ami_way.specs()[name])
    with open(os.path.join(folder, name + ".dat"), encoding="utf-8") as f:
        found = re.findall(rf"^(\S+)\[{season}\]={name}\.(\d+)\.(\d+)", f.read(), re.M)
    with Image.open(os.path.join(folder, name + ".png")) as image:
        sheet = np.array(image.convert("RGB"))
    out = {}
    for key, row, col in found:
        cell = sheet[int(row) * CELL:(int(row) + 1) * CELL, int(col) * CELL:(int(col) + 1) * CELL]
        out[key.replace("backimage", "image")] = (cell, (cell != CLEAR).any(axis=2))
    return out


def lay(parts, tiles):
    """奥の升から順に並べた図の、絵のある所と、升 (0, 0) のコマの左上"""
    seen, ox, oy = np.zeros((1400, 2200), bool), 600, 450
    for (x, y), key in sorted(tiles, key=lambda t: sum(t[0])):
        for k in (key, "front" + key):
            if k in parts:
                left, top = ox + (x - y) * 128, oy + (x + y) * 64
                seen[top:top + CELL, left:left + CELL] |= parts[k][1]
    return seen, ox, oy


def notches(view, slope, drop):
    """道の中心から下へ続く絵の下の端が、両脇（4 px 以内）のどちらよりも 3 px 以上へこんだ列の数。
    slope は 1 列ごとの線の傾き、drop は升 (0, 0) の中心から道の中心までの px"""
    seen, ox, oy = view
    low = {}
    for x in range(ox + 200, seen.shape[1]):
        y = round(oy + 256 + drop + (x - ox - 256) * slope)
        if not seen[y, x]:
            break
        low[x] = y + int(np.argmin(seen[y:, x])) - slope * x
    cols = sorted(low)[8:-8]
    assert len(cols) > 300, "並べた道が途中で切れている"
    return sum(1 for x in cols if min(max(low[x - d] for d in range(1, 5)), max(low[x + d] for d in range(1, 5))) - low[x] >= 3)


class CanalDeckTest(unittest.TestCase):
    def test_no_notch_under_the_deck(self):
        """つながった床の下の縁に、後ろの地面が見える切れ目が無い"""
        for name in (ELEV, BRIDGE):
            for season in (0, 1):
                parts = cells(name, season)
                for line, tiles in LINES.items():
                    if name == BRIDGE and line == "横の斜め":
                        continue
                    slope, drop = {"横の斜め": (0, 32), "東西": (0.5, 0), "南北": (-0.5, 0)}[line]
                    with self.subTest((name, season, line)):
                        self.assertEqual(notches(lay(parts, tiles), slope, drop), 0)

    def test_slope_start_floor_matches_flat(self):
        """坂から始まる端の絵の床は、平らな升の絵と同じ高さ（本体が坂の段の数だけ上へずらして描くので、絵は持ち上げない。#1342）"""
        def top(parts, *keys):
            seen = np.logical_or.reduce([parts[k][1] for k in keys if k in parts])
            return {x: int(np.argmax(seen[:, x])) for x in np.flatnonzero(seen.any(axis=0))}

        for season in (0, 1):
            parts = cells(BRIDGE, season)
            for toward in "nsew":
                axis = "ns" if toward in "ns" else "ew"
                flat = top(parts, f"image[{axis}]", f"frontimage[{axis}]")
                for steps in ("", "2"):
                    start = top(parts, f"backstart{steps}[{toward}]", f"frontstart{steps}[{toward}]")
                    with self.subTest((season, toward, steps or "1")):
                        self.assertLessEqual(abs(np.median([start[x] - flat[x] for x in flat.keys() & start.keys()])), 2)

    def test_no_pier_beside_the_curve(self):
        """曲がりの外側の縦の壁の外へ、隣の升の柱が細い線になって出ない（柱の頭の小さな角は、道路の高架にもあるので許す）"""
        for season in (0, 1):
            parts = cells(ELEV, season)
            for side, (tiles, corner, sign) in CURVES.items():
                seen, ox, oy = lay(parts, tiles)
                own = parts[dict(tiles)[corner]][1]
                left, top = ox + (corner[0] - corner[1]) * 128, oy + sum(corner) * 64
                edge = [np.flatnonzero(own[y])[-1 if sign > 0 else 0] for y in range(215, 300)]
                wall = max(set(edge), key=edge.count)
                out = [y for y in range(200, 310) if (seen[top + y, left + wall + 1:] if sign > 0 else seen[top + y, :left + wall]).any()]
                with self.subTest((season, side)):
                    self.assertLess(len(out), 12)


if __name__ == "__main__":
    unittest.main()
