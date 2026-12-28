"""地面の飾り（ground_obj）の検査（docs/scenery.md）。MIT License。

- config/menuconf.tab の地面の飾りの道具（general_tool[44]）の名前が、objects/ の表に全部あること。
  無い名前の行を押すと本体が落ちうるので、欄に書いた名前は pak にある物にする。
- 地面の飾りの表が、地図に散らばらず（distributionweight 0）、1 段の坂 14 種と平地の 15 の絵を持つこと。
"""
import glob
import os
import re
import unittest

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# general_tool[44],<アイコン>,<説明>,<引数>,<名前>。引数の 2 文字（気候・向き）の後が名前
TOOL_LINE = re.compile(r"^\s*toolbar\[\d+\]\[\d+\]\s*=\s*general_tool\[44\]((?:,[^,#]*)*)")
# 絵のある坂の番号（sw + 3*se + 9*ne + 27*nw。全部の角が上がる形は使わない）
SLOPES = {sw + 3 * se + 9 * ne + 27 * nw
          for sw in (0, 1) for se in (0, 1) for ne in (0, 1) for nw in (0, 1) if not (sw and se and ne and nw)}


def tool_names(menuconf):
    """menuconf.tab の地面の飾りの欄の名前。引数の無い行（地面の飾りの一覧の道具）は数えない。"""
    names = []
    for line in menuconf.splitlines():
        m = TOOL_LINE.match(line)
        if not m:
            continue
        parts = m.group(1).split(",")[1:]
        if len(parts) >= 3:
            param = ",".join(parts[2:]).strip()
            name = re.sub(r"^\d{2},|^\d{3}", "", param)
            if name:
                names.append(name)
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

    def test_tables(self):
        objects = ground_objects()
        self.assertTrue(objects)
        for name, d in objects.items():
            with self.subTest(name=name):
                self.assertEqual(d["distributionweight"], 0)
                images = d["image"]
                self.assertEqual(sorted(images), list(range(max(SLOPES) + 1)))
                have = {n for n, v in images.items() if v[0] != "-"}
                self.assertEqual(have, SLOPES)


if __name__ == "__main__":
    unittest.main()
