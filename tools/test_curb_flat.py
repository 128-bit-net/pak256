"""高架・橋の床の縁石の、東西の帯を下げる計算の確かめ（#1589）。MIT License。

縁石は道の端の帯を高さ分だけ押し出した形。T 字（通り抜ける帯と角が 2 つ）と十字（角が 4 つ）を同じ寸法で作り、Blender の代わりに
面を x の位置で切ってから下げる。通り抜ける帯に高い頂点が残ると点になり（T 字）、南北の帯の頂点が下がると線が角へ向けて消える（十字）。
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import ami_way_hooks as hooks  # noqa: E402

IN, OUT, END, H = 3.333, 3.409, 5.6, 0.057  # 縁石の内の端・外の端・升の端・高さ（Blender の単位）
# 北東の角の L 字（ew の腕は y = IN〜OUT、ns の腕は x = IN〜OUT）
CORNER = [(IN, IN), (END, IN), (END, OUT), (OUT, OUT), (OUT, END), (IN, END)]
THROUGH = [(-END, -OUT), (END, -OUT), (END, -IN), (-END, -IN)]  # 枝の無い側の、まっすぐ通る東西の帯


def mirror(poly, sx, sy):
    return [(x * sx, y * sy) for x, y in poly]


def extrude(polys):
    """(頂点, 面)。上の面と、辺ごとの縦の面。"""
    verts, faces, index = [], [], {}

    def v(x, y, z):
        if (x, y, z) not in index:
            index[x, y, z] = len(verts)
            verts.append((x, y, z))
        return index[x, y, z]

    for poly in polys:
        faces.append([v(x, y, H) for x, y in poly])
        for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
            faces.append([v(ax, ay, 0.0), v(bx, by, 0.0), v(bx, by, H), v(ax, ay, H)])
    return verts, faces


def cut(verts, faces, x):
    """面を x の平面で 2 つに切る（bmesh の bisect_plane の代わり）。"""
    verts, out, index = list(verts), [], {p: i for i, p in enumerate(verts)}

    def v(p):
        if p not in index:
            index[p] = len(verts)
            verts.append(p)
        return index[p]

    for face in faces:
        left, right = [], []
        for i, j in zip(face, face[1:] + face[:1]):
            a, b = verts[i], verts[j]
            if a[0] <= x:
                left.append(i)
            if a[0] >= x:
                right.append(i)
            if (a[0] - x) * (b[0] - x) < 0:
                t = (x - a[0]) / (b[0] - a[0])
                n = v((x, round(a[1] + (b[1] - a[1]) * t, 6), round(a[2] + (b[2] - a[2]) * t, 6)))
                left.append(n)
                right.append(n)
        out += [f for f in (left, right) if len(f) > 2]
    return verts, out


def lowered(polys):
    """切って下げた後の頂点の列と、下げた面の数。東西の長い面に高い頂点が残っていたら落とす。"""
    verts, faces = extrude(polys)
    for x in hooks.curb_cuts(verts, faces):
        verts, faces = cut(verts, faces, x)
    new, count = hooks.curb_lowered(verts, faces)
    out = [(x, y, new.get(i, z)) for i, (x, y, z) in enumerate(verts)]
    for n in hooks.curb_long_faces(out, faces, 1):
        assert max(out[i][2] for i in faces[n]) <= hooks.CURB_FLAT_H, f"東西の長い面に高い頂点が残る: {[out[i] for i in faces[n]]}"
    return out, count


class CurbFlatTest(unittest.TestCase):
    def test_t_junction_leaves_no_high_vertex_on_the_through_curb(self):
        verts, count = lowered([CORNER, mirror(CORNER, -1, 1), THROUGH])
        self.assertGreater(count, 0)
        high = [p for p in verts if p[1] < 0 and p[2] > hooks.CURB_FLAT_H]
        self.assertEqual(high, [], "まっすぐ通る東西の帯に高い頂点が残ると、点になる")

    def test_cross_keeps_the_north_south_curbs_up_to_the_corner(self):
        verts, count = lowered([mirror(CORNER, sx, sy) for sx in (1, -1) for sy in (1, -1)])
        self.assertGreater(count, 0)
        tops = [p for p in verts if p[2] > 0 and round(abs(p[0]), 3) in (IN, OUT)]
        self.assertTrue(tops)
        self.assertEqual([p for p in tops if p[2] != H], [], "南北の帯の頂点が下がると、線が角へ向けて消える")
        arm_end = [p for p in verts if abs(p[0]) == END and p[2] > hooks.CURB_FLAT_H]
        self.assertEqual(arm_end, [], "東西の腕の先は下げる")

    def test_flat_height_is_far_below_the_curb(self):
        self.assertLess(hooks.CURB_FLAT_H, 0.01, "下げた帯を高くすると、縦の面が点の列になる")

    def test_straight_curbs(self):
        verts, count = lowered([THROUGH])
        self.assertEqual({p[2] for p in verts}, {0.0, hooks.CURB_FLAT_H})
        verts, count = lowered([[(-OUT, -END), (-IN, -END), (-IN, END), (-OUT, END)]])
        self.assertEqual((count, {p[2] for p in verts}), (0, {0.0, H}), "南北の直線は変えない")


if __name__ == "__main__":
    unittest.main()
