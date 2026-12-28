"""地面の飾り（ground_obj）の検査（docs/scenery.md）。MIT License。

- config/menuconf.tab の地面の飾りの道具（general_tool[44]）の名前が、objects/ の表に全部あること。
  無い名前の行を押すと本体が落ちうるので、欄に書いた名前は pak にある物にする。
- 地面の飾りの表が、地図に散らばらず（distributionweight 0）、木が生えず（trees_on_top 0）、夏と雪の両方で
  1 段の坂 14 種と平地の 15 の絵を持つこと。
- 表が指す絵の上下の端が、その坂の形の地面に合うこと（行と列の取り違えを見つける）。
"""
import glob
import os
import re
import sys
import unittest

import numpy as np
import yaml
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# general_tool[44],<アイコン>,<説明>,<引数>,<名前>。引数の 2 文字（気候・向き）の後が名前
TOOL_LINE = re.compile(r"^\s*toolbar\[\d+\]\[\d+\]\s*=\s*general_tool\[44\]((?:,[^,#]*)*)")
sys.path.insert(0, os.path.join(ROOT, "objects", "scenery", "decor"))
import ground_decor as G  # noqa: E402

# 本体は引数の 1 文字目を 0 か 1 と読み、4 文字目からを名前にする
PARAM = re.compile(r"^[01]\d,(.+)$")
# 絵のある坂の番号（sw + 3*se + 9*ne + 27*nw。全部の角が上がる形は使わない）
SLOPES = {sw + 3 * se + 9 * ne + 27 * nw
          for sw in (0, 1) for se in (0, 1) for ne in (0, 1) for nw in (0, 1) if not (sw and se and ne and nw)}


def tool_names(menuconf):
    """menuconf.tab の地面の飾りの欄の名前。引数の無い行（地面の飾りの一覧の道具）は数えない。
    引数の書き方が違う行はボタンが効かないので、「引数の書き方: …」を返して「名前が無い」に数える。"""
    names = []
    for line in menuconf.splitlines():
        m = TOOL_LINE.match(line)
        if not m:
            continue
        parts = m.group(1).split(",")[1:]
        param = ",".join(parts[2:]).strip()
        if param:
            ok = PARAM.match(param)
            names.append(ok.group(1) if ok else f"引数の書き方: {param}")
    return names


def ground_objects():
    """{name: 表}。objects/ の表（.yaml）のうち obj が ground_obj の物。"""
    found = {}
    for path in glob.glob(os.path.join(ROOT, "objects", "**", "*.yaml"), recursive=True):
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        for d in data if isinstance(data, list) else [data]:
            if isinstance(d, dict) and d.get("obj") == "ground_obj":
                found[d["name"]] = d
    return found


def missing(menuconf, names):
    return sorted(set(tool_names(menuconf)) - set(names))


class SceneryTest(unittest.TestCase):
    def test_menu_names_are_in_the_pak(self):
        with open(os.path.join(ROOT, "config", "menuconf.tab"), encoding="utf-8") as f:
            menuconf = f.read()
        self.assertTrue(tool_names(menuconf), "menuconf.tab に地面の飾りの欄が無い")
        self.assertEqual(missing(menuconf, ground_objects()), [], "欄の名前が objects/ の地面の飾りに無い")

    def test_broken_name_is_found(self):
        line = "toolbar[11][0]=general_tool[44],10,,00,pak256_no_such_field"
        self.assertEqual(missing(line, ground_objects()), ["pak256_no_such_field"])

    def test_broken_param_is_found(self):
        line = "toolbar[11][0]=general_tool[44],10,,pak256_field_greens_rise"
        self.assertEqual(missing(line, ground_objects()), ["引数の書き方: pak256_field_greens_rise"])

    def test_tables(self):
        objects = ground_objects()
        self.assertTrue(objects)
        for name, d in objects.items():
            with self.subTest(name=name):
                self.assertEqual(d["distributionweight"], 0)
                self.assertEqual(d["trees_on_top"], 0)
                self.assertEqual(d["seasons"], 2)
                images = d["image"]
                self.assertEqual(sorted(images), list(range(max(SLOPES) + 1)))
                for season in (0, 1):
                    self.assertEqual({n for n, v in images.items() if v[season] != "-"}, SLOPES)

    def test_images_fit_their_slope(self):
        for path in glob.glob(os.path.join(ROOT, "objects", "scenery", "fields", "*.yaml")):
            with open(path, encoding="utf-8") as f:
                d = yaml.safe_load(f)
            sheet = np.asarray(Image.open(path[:-len("yaml")] + "png").convert("RGB"))
            for slope in SLOPES:
                for season in (0, 1):
                    with self.subTest(name=d["name"], slope=slope, season=season):
                        _, row, col = d["image"][slope][season].rsplit(".", 2)
                        cell = sheet[int(row) * G.CELL:, int(col) * G.CELL:][:G.CELL, :G.CELL]
                        opaque = (cell != np.array(G.CLEAR)).any(-1)
                        spans = np.ceil(G.draw_ground.column_span(*G.corners(slope))).astype(int)
                        top = opaque.argmax(0)
                        bottom = G.CELL - opaque[::-1].argmax(0)
                        # 上は葉が少し出て、下は手前の辺を抜くので、REACH px までのずれは許す。
                        # 菱形の左右の端は地面が数 px しか無く全部抜けることがあるので、見ない
                        inner = slice(16, G.CELL - 16)
                        self.assertLessEqual(np.abs(top - spans[:, 0])[inner].max(), G.REACH)
                        self.assertLessEqual(np.abs(bottom - spans[:, 1])[inner].max(), G.REACH)


class OpenDecorTest(unittest.TestCase):
    """地面が透ける飾り（茂み・下草・岩）の部品 ground_decor.open_cell。"""

    def cell(self, slope):
        # 升の中央に、半径 6px・根元から 0m の塊を 1 つ立てる。影は置かない
        points = {"u": np.array([0.5]), "v": np.array([0.5]), "z": np.array([0.0]), "root": np.array([[0.5, 0.5]]),
                  "r": np.array([6.0]), "colour": np.array([[60.0, 120.0, 40.0]])}
        return np.asarray(G.open_cell(points, np.zeros((8, 8)), slope))

    def test_only_the_point_is_painted(self):
        img = self.cell(0)
        opaque = img[..., 3] == 255
        self.assertTrue(opaque.any())
        self.assertLess(int(opaque.sum()), 140)          # 半径 6px の円の面積ほど。菱形は塗らない
        self.assertTrue((img[~opaque][:, 3] == 0).all())
        self.assertTrue((img[~opaque][:, :3] == np.array(G.CLEAR)).all())

    def test_slope_moves_the_point_up_without_stretching(self):
        flat, high = self.cell(0), self.cell(1 + 3 + 9)  # sw・se・ne が 1 段高い
        rows = [np.nonzero((c[..., 3] == 255).any(1))[0] for c in (flat, high)]
        self.assertLess(rows[1].min(), rows[0].min())
        self.assertLessEqual(abs(len(rows[1]) - len(rows[0])), 1)

    def test_table_can_allow_trees(self):
        self.assertIn("trees_on_top: 1", G.table("x", "x", 1, "temperate", "#", trees_on_top=1))
        self.assertIn("trees_on_top: 0", G.table("x", "x", 1, "temperate", "#"))


if __name__ == "__main__":
    unittest.main()
