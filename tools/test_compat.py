"""compat.tab（消した物の読み替え。docs/layout.md の「物を消す・名前を変えるとき」）の検査。MIT License。

読み替え先が pak に無いと、読み替えが効かず、本体は黙って別の物にする（道は同じ waytype の既定の物、建物は消える）。
"""
import glob
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def pairs():
    with open(os.path.join(ROOT, "compat.tab"), encoding="utf-8") as f:
        lines = [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
    return lines, list(zip(lines[::2], lines[1::2]))


def object_names():
    """objects/ の表にある物の名前。"""
    names = set()
    for path in glob.glob(os.path.join(ROOT, "objects", "**", "*.yaml"), recursive=True):
        with open(path, encoding="utf-8") as f:
            names.update(re.findall(r"(?m)^name: *(\S+)", f.read()))
    return names


class Compat(unittest.TestCase):
    def test_pairs(self):
        lines, found = pairs()
        self.assertEqual(len(lines) % 2, 0, "古い名前と新しい名前の 2 行で 1 組")
        self.assertEqual(len({old for old, _ in found}), len(found), "同じ古い名前は 1 回（後の行が勝つ）")

    def test_targets_exist_and_old_names_are_gone(self):
        names = object_names()
        with open(os.path.join(ROOT, "tools", "removed_names.txt"), encoding="utf-8") as f:
            removed = {line.split()[1] for line in f if line.strip() and not line.startswith("#")}
        for old, new in pairs()[1]:
            self.assertIn(new, names, f"読み替え先が pak に無い: {old} → {new}")
            self.assertNotIn(old, names, f"古い名前の物が残っている（読み替えは効かない）: {old}")
            self.assertIn(old, removed, f"removed_names.txt に理由が無い: {old}")


if __name__ == "__main__":
    unittest.main()
