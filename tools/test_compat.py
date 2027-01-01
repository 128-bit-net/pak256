"""compat.tab（消した物の読み替え。docs/layout.md の「物を消す・名前を変えるとき」）の検査。MIT License。

読み替え先が pak に無いと、読み替えが効かず、本体は黙って別の物にする（道は同じ waytype の既定の物、建物は消える）。
"""
import glob
import os
import re
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import game  # noqa: E402

# 公開した版の保存データのための読み替え。組は消さない（消すと、その版の地図が黙って別の物になる）
EXPECTED = {("pak256_heliport", "pak256_runway"), ("pak256_heliport_stop", "pak256_heliport_single"),
            ("pak256_heliport_through", "pak256_heliport_single"),
            # 公開していないが、main の pak で遊んだ地図にある（#1778）
            ("pak256_airport_terminal_end_left", "pak256_airport_terminal_plaza"),
            ("pak256_airport_terminal_end_right", "pak256_airport_terminal_plaza")}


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

    def test_released_pairs_are_kept(self):
        self.assertLessEqual(EXPECTED, set(pairs()[1]))

    def test_game_tools_copy_it_into_the_pak(self):
        """手元の組み立てと install_local.py が入れる物にも compat.tab がある。"""
        self.assertTrue(game._is_runtime("compat.tab"))
        with tempfile.TemporaryDirectory() as pak_dir:
            open(os.path.join(pak_dir, "x.pak"), "wb").close()
            self.assertIn("compat.tab", [name for name, _ in game.pak_dir_sources(pak_dir, ROOT)])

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
