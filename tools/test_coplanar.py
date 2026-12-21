"""tools/blender/coplanar.py の、Blender（bpy）無しで流せる部分（面の平面・重なりの面積・組の探し方）の検査（#799）。MIT License。

coplanar.py は `blender -b -P tools/blender/coplanar.py -- <モデル>` で流す道具で、モデルの組み上がった座標は bpy が要る。
ここでは、面を頂点の並びで渡して、`plane`・`overlap`・`find`・`summarize` だけを確かめる。
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "blender"))

import coplanar as C  # noqa: E402


def rect_x(x, y0, y1, z0, z1, flip=False):
    """x = 一定の面（法線 +x。flip なら −x）。"""
    pts = [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
    return pts[::-1] if flip else pts


class PlaneTest(unittest.TestCase):
    def test_normal_follows_the_vertex_order(self):
        n, d = C.plane(rect_x(2.0, 0, 1, 0, 1))
        self.assertAlmostEqual(n[0], 1.0)
        self.assertAlmostEqual(d, 2.0)
        n, d = C.plane(rect_x(2.0, 0, 1, 0, 1, flip=True))
        self.assertAlmostEqual(n[0], -1.0)
        self.assertAlmostEqual(d, -2.0)

    def test_degenerate_face_is_none(self):
        self.assertIsNone(C.plane([(0, 0, 0), (1, 0, 0), (2, 0, 0)]))


class OverlapTest(unittest.TestCase):
    def test_partial_overlap_area_and_centre(self):
        a = rect_x(1.0, 0, 2, 0, 2)
        b = rect_x(1.0, 1, 3, 1, 3)
        area, point = C.overlap(a, b, (1.0, 0.0, 0.0))
        self.assertAlmostEqual(area, 1.0)
        self.assertAlmostEqual(point[0], 1.0)
        self.assertAlmostEqual(point[1], 1.5)
        self.assertAlmostEqual(point[2], 1.5)

    def test_disjoint_and_edge_touching_have_no_area(self):
        a = rect_x(1.0, 0, 1, 0, 1)
        self.assertEqual(C.overlap_area(a, rect_x(1.0, 2, 3, 0, 1), (1.0, 0.0, 0.0)), 0.0)
        self.assertAlmostEqual(C.overlap_area(a, rect_x(1.0, 1, 2, 0, 1), (1.0, 0.0, 0.0)), 0.0)


class FindTest(unittest.TestCase):
    def test_same_plane_of_two_objects_is_found(self):
        faces = [("body", rect_x(1.0, 0, 2, 0, 2)), ("roof", rect_x(1.0, 1, 3, 1, 3))]
        found = C.find(faces)
        self.assertEqual(len(found), 1)
        self.assertAlmostEqual(found[0][0], 1.0)
        self.assertEqual({found[0][1], found[0][2]}, {"body", "roof"})
        self.assertEqual(found[0][5], "same")

    def test_a_gap_over_eps_is_not_found(self):
        faces = [("body", rect_x(1.0, 0, 2, 0, 2)), ("roof", rect_x(1.0 + 0.011, 0, 2, 0, 2))]
        self.assertEqual(C.find(faces, eps=0.005), [])

    def test_a_gap_within_eps_is_found(self):
        faces = [("body", rect_x(1.0, 0, 2, 0, 2)), ("roof", rect_x(1.004, 0, 2, 0, 2))]
        self.assertEqual(len(C.find(faces, eps=0.005)), 1)

    def test_faces_of_one_object_are_not_paired(self):
        faces = [("body", rect_x(1.0, 0, 2, 0, 2)), ("body", rect_x(1.0, 1, 3, 1, 3))]
        self.assertEqual(C.find(faces), [])

    def test_opposite_faces_only_with_the_option(self):
        faces = [("a", rect_x(1.0, 0, 2, 0, 2)), ("b", rect_x(1.0, 0, 2, 0, 2, flip=True))]
        self.assertEqual(C.find(faces), [])
        found = C.find(faces, opposite=True)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][5], "opposite")

    def test_faces_turned_away_from_the_camera_are_skipped(self):
        faces = [("a", rect_x(1.0, 0, 2, 0, 2)), ("b", rect_x(1.0, 0, 2, 0, 2))]
        self.assertEqual(len(C.find(faces, toward=(1.0, 0.0, 0.0))), 1)
        self.assertEqual(C.find(faces, toward=(-1.0, 0.0, 0.0)), [])

    def test_small_overlap_below_min_area_is_ignored(self):
        faces = [("a", rect_x(1.0, 0, 1, 0, 1)), ("b", rect_x(1.0, 0.995, 2, 0.995, 2))]
        self.assertEqual(C.find(faces, min_area=1e-4), [])

    def test_summarize_groups_by_name_without_digits(self):
        faces = [("rib1", rect_x(1.0, 0, 1, 0, 1)), ("wall", rect_x(1.0, 0, 1, 0, 1)),
                 ("rib2", rect_x(1.0, 2, 3, 0, 1)), ("wall2", rect_x(1.0, 2, 3, 0, 1))]
        rows = C.summarize(C.find(faces))
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0][1], rows[0][2], rows[0][4]), ("rib", "wall", 2))


if __name__ == "__main__":
    unittest.main()
