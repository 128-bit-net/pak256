"""街の建物の向きの番号と道の方角の対応（objects/city/town_buildings/blender/turns.py。#1051）。MIT License。

本体（OTRP の simcity.cc の orient_city_building と building_layout）が番号を選ぶので、絵の正面がその方角を向くかを見る。
座標はゲームの座標（x = 東、y = 南）。
"""
import ast
import glob
import math
import os
import sys
import unittest

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "objects", "city", "town_buildings", "blender"))
import turns  # noqa: E402

S, E, N, W = (0, 1), (1, 0), (0, -1), (-1, 0)
# 番号 → 道のある方角
ROADS = {0: (S,), 1: (E,), 2: (N,), 3: (W,), 4: (S, E), 5: (E, N), 6: (N, W), 7: (W, S)}
FACES = {"+y": S, "+x": E, "-y": N, "-x": W}


class Root:
    rotation_euler = (0.0, 0.0, 0.0)


def turned(n, v):
    """番号 n の回し方で、回す前のゲームの座標の向き v が向く先。Blender は y の符号が逆（北が +）。"""
    root = Root()
    turns.turn(root, n)
    a = root.rotation_euler[2]
    x, y = v[0], -v[1]
    return round(x * math.cos(a) - y * math.sin(a)), -round(x * math.sin(a) + y * math.cos(a))


class ModelLayoutTest(unittest.TestCase):
    def test_build_does_not_overwrite_layout_number(self):
        """build が配置の番号を n で持つモデルは、n を 1 回しか代入しない（ループの変数で上書きすると、回す角度と灯りの左右が狂う。#1432）。"""
        here = os.path.dirname(os.path.abspath(__file__))
        found = 0
        for path in glob.glob(os.path.join(here, "..", "objects", "city", "town_buildings", "blender", "*.py")):
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for fn in tree.body:
                if not (isinstance(fn, ast.FunctionDef) and fn.name == "build"):
                    continue
                if "turns.split(" not in ast.unparse(fn):
                    continue
                stores = [x.lineno for x in ast.walk(fn) if isinstance(x, ast.Name) and x.id == "n" and isinstance(x.ctx, ast.Store)]
                found += 1
                with self.subTest(model=os.path.basename(path)):
                    self.assertLessEqual(len(stores), 1, f"n への代入の行: {stores}")
        self.assertTrue(found, "turns.split を使うモデルが見つからない")


class TurnsTest(unittest.TestCase):
    def test_front_faces_the_road(self):
        """0〜3 は回す前の正面 +y が道を向き、4〜7 は回す前の +y と +x が角の 2 本の道を向く。"""
        for n, roads in ROADS.items():
            with self.subTest(n=n):
                front = ("+y", "+x") if turns.is_corner(n) else ("+y",)
                self.assertEqual({turned(n, FACES[f]) for f in front}, set(roads))

    def test_seen_faces(self):
        """seen(n) の 2 面は、回した後に画面の左（+y）と右（+x）になる。"""
        for n in ROADS:
            with self.subTest(n=n):
                left, right = turns.seen(n)
                self.assertEqual((turned(n, FACES[left]), turned(n, FACES[right])), (S, E))


if __name__ == "__main__":
    unittest.main()
