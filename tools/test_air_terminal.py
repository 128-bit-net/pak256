"""空港のターミナル（objects/airport/terminal。#1450）を並べたとき、升の境に線や抜けた画素が出ないことの検査。MIT License。

コミットする PNG を読むだけで、Blender は使わない。
    python -X utf8 tools/test_air_terminal.py
"""
import os
import statistics
import sys
import unittest

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
HERE = os.path.join(ROOT, "objects", "airport", "terminal")
sys.path.insert(0, HERE)
import terminal_layout as D  # noqa: E402
import yaml  # noqa: E402

CELL = 256
MAIN, WING, PIER = "air_terminal", "air_terminal_wing", "air_terminal_pier"
PAIRS = ((WING, WING), (WING, MAIN), (MAIN, WING))
PX = CELL / (D.TILE * 2 ** 0.5)      # 地面の 1m（画面で横向き）の px
UP = PX * 3 ** 0.5 / 2               # 高さ 1m の px
# 翼の屋根の面（モデルは blender/parts_term.py の DW・FY・BY）: 季節ごとの高さと、パラペットの内側の奥行き（表が負）
ROOF_Z = (8.22, 8.46)                # 夏・雪（雪の板の上）
ROOF_Y = (0.2, 12.0)
PIER_ROOF_Y = (-4.9, 4.9)           # 搭乗棟の屋根の、長い辺の縁の内側（term_pier.py の幅 11m）
GROUND_Y = (-12.6, 12.6)            # 地面は、升の角のすぐ手前まで
STEP = 12                            # 両側のどちらとも、これより明るさが違う画素を線とみなす（直す前の雪の点線は 20 ほど）
ALLOW = 3                            # 屋根の境の約 30 行のうち、模様（目地など）で越えてよい行。直す前の雪は 27〜29 行


class Joined:
    """a の次に b を、建物の長い向きに並べた絵（0・2 は右下へ、1・3 は左下へ続く。奥の升から重ねる）。"""
    def __init__(self, sheets, a, b, layout, season, right=None):
        self.seam = D.THINGS[a]      # 境 = この番号の升の手前
        n = self.seam + D.THINGS[b]
        self.right = layout % 2 == 0 if right is None else right
        self.layout = layout
        self.pair_is_wing = a != PIER
        w, h = CELL + 128 * (n - 1), CELL + 64 * (n - 1)
        self.size = w, h
        img = Image.new("RGBA", (w, h))
        own = Image.new("L", (w, h), 0)          # 画素を持つ升の番号 + 1（0 = 透明）
        cells = [(k, layout * D.THINGS[k] + j) for k in (a, b) for j in range(D.THINGS[k])]
        for t, (key, col) in enumerate(cells):
            cell = sheets[key].crop((col * CELL, season * CELL, (col + 1) * CELL, (season + 1) * CELL))
            at = (128 * t if self.right else w - CELL - 128 * t, 64 * t)
            solid = cell.getchannel("A").point(lambda v: 255 if v else 0)
            img.paste(cell, at, solid)
            own.paste(t + 1, at, solid)
        self.own = own.load()
        self.light = img.convert("RGB").convert("L").load()

    def line(self, z, near, far):
        """境の線（高さ z、奥行き near〜far。表が負）が通る画素 [(x, y)]（1 行に 1 つ）。"""
        if self.layout in (2, 3) and self.pair_is_wing:    # 表が手前
            near, far = -far, -near
        along = (self.seam - 0.5) * D.TILE
        rows = {}
        for i in range(int((far - near) * 50) + 1):
            v = near + i / 50
            dx = (along - v) * 128 / D.TILE
            x = 128 + dx if self.right else self.size[0] - 128 - dx
            rows.setdefault(int(192 + (along + v) * 64 / D.TILE - z * UP), []).append(x)
        return [(round(statistics.mean(xs)), y) for y, xs in rows.items()]

    def gaps(self):
        """境の面（敷地の地面の端から端までと、翼の壁の下から屋根まで）の両側 2px に残った、透明の画素。"""
        area = set(self.line(0, *GROUND_Y))
        for i in range(int(ROOF_Z[0] * 5) + 1):
            area.update(self.line(i / 5, *ROOF_Y))
        return sorted({(x + d, y) for x, y in area for d in range(-2, 3) if not self.own[x + d, y]})

    def marked(self, x, y):
        """(x, y) の近くに、左の並びとも右の並びとも同じ側に STEP を越えて違う画素があるか。"""
        for q in range(x - 2, x + 2):
            a = self.light[q, y] - statistics.median(self.light[i, y] for i in range(q - 5, q))
            b = self.light[q, y] - statistics.median(self.light[i, y] for i in range(q + 1, q + 6))
            if a * b > 0 and min(abs(a), abs(b)) > STEP:
                return True
        return False


class SeamTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sheets = {}
        for key in D.THINGS:
            with Image.open(os.path.join(HERE, f"{key}.png")) as im:
                cls.sheets[key] = im.convert("RGBA")

    def joined(self):
        # 搭乗棟は向き 0 が南北（画面の左下へ続く）、向き 1 が東西（右下へ続く）
        for layout in range(D.LAYOUT_COUNT[PIER]):
            for season, name in enumerate(D.SEASONS):
                j = Joined(self.sheets, PIER, PIER, layout, season, right=layout == 1)
                yield dict(layout=layout, season=name, pair="pier + pier"), season, j, PIER_ROOF_Y
        for layout in range(D.LAYOUTS):
            for season, name in enumerate(D.SEASONS):
                for a, b in PAIRS:
                    yield dict(layout=layout, season=name, pair=f"{a} + {b}"), season, Joined(self.sheets, a, b, layout, season), ROOF_Y

    def test_no_missing_pixels(self):
        """升の境に、透明のまま抜けた画素が無い。"""
        for case, _, j, _ in self.joined():
            with self.subTest(**case):
                self.assertEqual(j.gaps(), [])

    def test_no_line_on_the_roof(self):
        """翼の屋根の升の境に、両側のどちらとも違う色の画素が並ばない（妻の壁の色が混ざった点線）。"""
        for case, season, j, roof_y in self.joined():
            with self.subTest(**case):
                seam = j.line(ROOF_Z[season], *roof_y)
                self.assertGreater(len(seam), 25 if roof_y == ROOF_Y else 20)
                marks = [p for p in seam if j.marked(*p)]
                self.assertLessEqual(len(marks), ALLOW, marks[:5])


class PlazaTest(unittest.TestCase):
    """前の広場（#1692・#1778）: 値は舗装の升と同じで、本館・ウイングの前は車道の絵でなく歩道。"""

    def test_values_are_those_of_paving(self):
        with open(os.path.join(ROOT, "objects", "airport", "air_paving", "air_paving.yaml"), encoding="utf-8") as f:
            paving = yaml.safe_load(f)
        with open(os.path.join(HERE, "air_terminal_plaza.yaml"), encoding="utf-8") as f:
            plaza = yaml.safe_load(f)
        for k in ("level", "intro_year", "enables_pax", "enables_post", "waytype", "type", "noinfo", "needs_ground"):
            self.assertEqual(plaza[k], paving[k], k)

    def test_no_carriageway_in_front(self):
        """表が南の向き 2 の本館・ウイング・広場で、前の車道があった帯が、舗装の灰色（明るさ 85〜134）の一面でない。

        車道の絵では帯の画素の 7〜8 割がこの明るさで、歩道の絵では 4 割以下（舗装・植え込み・影が混じる）。
        """
        for key, col in ((MAIN, 4), (MAIN, 5), (WING, 2), ("air_terminal_plaza", 2)):   # 本館は 2 升
            with Image.open(os.path.join(HERE, f"{key}.png")) as im:
                light = im.convert("RGB").crop((col * CELL, 0, (col + 1) * CELL, CELL)).convert("L").load()
            band = [light[x, 178 + (x - 30) // 2 + d] for x in range(30, 110) for d in range(-1, 14)]
            road = sum(1 for v in band if 85 <= v < 135) / len(band)
            self.assertLess(road, 0.6, (key, col))


if __name__ == "__main__":
    unittest.main()
