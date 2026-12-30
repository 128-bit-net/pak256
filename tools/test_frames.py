"""地面の印・格子の線・タイルのカーソルの枠の検査（#112。docs/ground.md の「枠の線」）。MIT License。

コミットしてある PNG を見る（描き直しはしない）。
- 枠の外側の画素が、列ごとに、地面の絵（texture-lightmap.png の同じ坂）の縁の画素と一致する。
- 両端の高さが同じ辺は、横 2px・縦 1px の階段になる（両端の高さが違う辺は、坂の傾きの階段になるので 2:1 にならない）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import os
import unittest

from PIL import Image, ImageDraw

from specialcolors import PLAYER1, SPECIAL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GROUND = os.path.join(ROOT, "objects", "ground", "temperate")
GUI = os.path.join(ROOT, "objects", "gui")
CELL = 256
HALF = CELL // 2
ORANGE = (255, 128, 0, 255)     # 直線で引いた線が落ちることを確かめる色
# 帯の色は、外の端の行から内へ順（draw_ground.py の MARKER_COLORS・BORDER_COLORS）
MARKER = ((255, 214, 90, 255), (255, 138, 0, 255), (70, 28, 0, 255))
GRID = ((32, 32, 32, 208), (64, 64, 64, 208))
NUMBER_COLUMNS = (86, 171)  # GeneralTools の中身の印（縁取りつき）が入る列


def cell(path, index, cols):
    with Image.open(path) as f:
        x, y = (index % cols) * CELL, (index // cols) * CELL
        return f.convert("RGBA").crop((x, y, x + CELL, y + CELL))


def column_rows(img, color):
    """列ごとに、color（None なら透明でない画素）の行の一覧。"""
    px = img.load()
    return [[y for y in range(CELL) if (px[x, y] == color if color else px[x, y][3])] for x in range(CELL)]


def ground_edges(sw, se, ne, nw):
    """地面の絵（LightTexture）の、列ごとの上の端と下の端の行。地面の画素が無い列（急な坂の尖った角）は None。"""
    img = cell(os.path.join(GROUND, "texture-lightmap.png"), sw + 3 * se + 9 * ne + 27 * nw, 9)
    rows = column_rows(img, None)
    return [r[0] if r else None for r in rows], [r[-1] if r else None for r in rows]


def stair_problems(edge, start):
    """列 start から 128 列の端の行が、横 2px・縦 1px の階段（2 列ずつ同じ行で、1 行ずつ同じ向きに進む）か。"""
    rows = edge[start:start + HALF]
    steps = [rows[i + 2] - rows[i] for i in range(0, HALF - 2, 2)]
    if any(rows[i] != rows[i + 1] for i in range(0, HALF, 2)):
        return [f"列 {start}〜: 2 列ずつ同じ行になっていない"]
    if not (all(s == 1 for s in steps) or all(s == -1 for s in steps)):
        return [f"列 {start}〜: 2 列で 1 行ずつ進んでいない"]
    return []


def line_problems(img, color, top, bottom, front, width):
    """列ごとの枠の色の行が、地面の端（front は下の端）から内側へちょうど width 行（地面がそれより薄い列は地面の全部）か。"""
    problems = []
    for x, rows in enumerate(column_rows(img, color)):
        if top[x] is None:
            want = []
        elif front:
            want = list(range(max(top[x], bottom[x] - width + 1), bottom[x] + 1))
        else:
            want = list(range(top[x], min(bottom[x], top[x] + width - 1) + 1))
        if rows != want:
            problems.append(f"列 {x}: 線の行が {rows}（{want} のはず）")
    return problems


class GroundFrameTest(unittest.TestCase):
    def check(self, img, colors, corners, front):
        top, bottom = ground_edges(*corners)
        self.assertEqual(line_problems(img, None, top, bottom, front, len(colors)), [])
        self.assertEqual({c for _, c in img.getcolors() if c[3]}, set(colors))
        px = img.load()
        for x, rows in enumerate(column_rows(img, None)):
            for y in rows:
                i = bottom[x] - y if front else y - top[x]
                self.assertEqual(px[x, y], colors[i], (x, y))
        sw, se, ne, nw = corners
        mid = se if front else nw
        for start, end in ((0, sw), (HALF, ne)):
            if end == mid:
                got = [r[-1 if front else 0] if r else None for r in column_rows(img, None)]
                self.assertEqual(stair_problems(got, start), [])

    def test_marker(self):
        path = os.path.join(GROUND, "marker.png")
        for i in range(27):
            with self.subTest(front=i):
                self.check(cell(path, i, 9), MARKER, (i % 3, i // 3 % 3, i // 9, 0), True)
            with self.subTest(back=i):
                self.check(cell(path, 27 + i, 9), MARKER, (i % 3, 0, i // 3 % 3, i // 9), False)

    def test_borders(self):
        path = os.path.join(GROUND, "borders.png")
        for i in range(27):
            with self.subTest(index=i):
                self.check(cell(path, i, 9), GRID, (i % 3, 0, i // 3 % 3, i // 9), False)


class CursorFrameTest(unittest.TestCase):
    """カーソルの枠は平らなタイルの菱形。GeneralTools は本体が 16px 下げて描くので、16px 上に描いてある（土地を上げる・下げるだけは下げないので、升と同じ高さ。#1162）。"""

    CORNER = (2, 3)            # 土地を上げる・下げるの番号
    MARK_COLUMNS = (104, 152)  # 上の頂点の点と矢印が枠に重なる列

    def check(self, img, rings, dy):
        """rings = [(外の端からの行の数, 色)]（狭い順。外から内へ色の段が並ぶ）。"""
        top, bottom = ground_edges(0, 0, 0, 0)
        rows = column_rows(img, rings[0][1])
        for edge, front in ((top, False), (bottom, True)):
            got = [r[-1 if front else 0] if r else None for r in rows]
            self.assertEqual(got, [y + dy for y in edge])
            for start in (0, HALF):
                self.assertEqual(stair_problems(got, start), [])
        # 枠の色は上下の端から width 行ずつだけ（角の細い列は菱形の高さまで）。道具のカーソルの中央の列は中身の印があるので、埋まっていることだけ見る
        outer = [set()] * CELL
        for width, color in rings:
            for x, got in enumerate(column_rows(img, color)):
                n = min(width, bottom[x] - top[x] + 1)
                band = set(range(top[x] + dy, top[x] + dy + n)) | set(range(bottom[x] + dy - n + 1, bottom[x] + dy + 1))
                want, outer[x] = band - outer[x], band
                if dy and NUMBER_COLUMNS[0] <= x < NUMBER_COLUMNS[1]:
                    self.assertLessEqual(want, set(got), (x, color))
                else:
                    self.assertEqual(set(got), want, (x, color))

    def test_general_tools(self):
        with open(os.path.join(GUI, "cursor_general.dat"), encoding="utf-8") as f:
            count = sum(1 for line in f if line.startswith("Image["))
        self.assertGreater(count, 0)
        for i in range(count):
            with self.subTest(index=i):
                img = cell(os.path.join(GUI, "cursor_general.png"), i, 8)
                if i in self.CORNER:
                    self.check_corner(img)
                else:
                    self.check(img, [(6, (255, 230, 0, 255))], -16)

    def check_corner(self, img):
        top, bottom = ground_edges(0, 0, 0, 0)
        for x, got in enumerate(column_rows(img, (255, 230, 0, 255))):
            n = min(6, bottom[x] - top[x] + 1)
            low = set(range(bottom[x] - n + 1, bottom[x] + 1))
            if self.MARK_COLUMNS[0] <= x < self.MARK_COLUMNS[1]:
                self.assertLessEqual(low, set(got), x)
            else:
                self.assertEqual(set(got), low | set(range(top[x], top[x] + n)), x)

    def test_marked(self):
        """Marked は、升の中央に立つ看板と根元の影だけ（#1226）。板の面は持ち主の会社の色になる（#1623）。地面の塗りと枠は無い。
        会社の色でない色は 8 の倍数（本体が切り捨てても変わらない）。"""
        img = cell(os.path.join(GUI, "cursor_marked.png"), 0, 10)
        x0, y0, x1, y1 = img.getbbox()
        self.assertTrue(96 <= x0 and x1 <= 160 and y0 >= 128 and 194 <= y1 <= 204, (x0, y0, x1, y1))    # 升の中央の小さな看板
        self.assertEqual({c[3] for _, c in img.getcolors()} - {0, 255}, {72, 120})                  # 半透明は影だけ
        opaque = [(n, c) for n, c in img.getcolors() if c[3] == 255]
        player = [(n, c) for n, c in opaque if (c[0] << 16 | c[1] << 8 | c[2]) in SPECIAL]
        self.assertTrue(all((c[0] << 16 | c[1] << 8 | c[2]) in PLAYER1 for _, c in player), "会社の色1 でない特別な色がある")
        self.assertGreater(sum(n for n, _ in player), 800, "会社の色の板が無い")
        self.assertFalse([c for _, c in opaque if (c[0] << 16 | c[1] << 8 | c[2]) not in SPECIAL and any(v % 8 for v in c[:3])])
        self.assertEqual(img.getpixel((128, 180))[3], 255, "升の中心の上に柱が無い")
        board = img.crop((97, 132, 160, 162))
        self.assertGreater(sum(n for n, c in board.getcolors() if c == (248, 248, 248, 255)), 200, "板の白い縁が無い")
        self.assertGreater(sum(n for n, c in board.getcolors() if c == (48, 56, 72, 255)), 250, "板の濃い外の縁が無い（夜の雪で形が溶ける）")

    def test_builder(self):
        """Builder は細い枠（2 行）と、4 隅の太いかぎ（14 行まで。橙に、明るい段と暗い段。#943）。橙の外の端は地面の縁のままで、濃い縁取りだけが外へ少し出る（#552）。"""
        img = cell(os.path.join(GUI, "cursor_builder.png"), 0, 10)
        top, bottom = ground_edges(0, 0, 0, 0)
        frame = column_rows(img, (255, 160, 0, 255))
        rows = [sorted(sum(r, [])) for r in zip(frame, column_rows(img, (255, 206, 104, 255)), column_rows(img, (198, 98, 22, 255)))]
        for col in ((255, 160, 0, 255), (255, 206, 104, 255), (198, 98, 22, 255)):   # かぎの 3 色がそれぞれ出る（#943）
            self.assertGreater(sum(len(r) for r in column_rows(img, col)), 100, col)
        thick = 0
        for x, (orange, drawn) in enumerate(zip(rows, column_rows(img, None))):
            def band(width):
                n = min(width, bottom[x] - top[x] + 1)
                return set(range(top[x], top[x] + n)) | set(range(bottom[x] - n + 1, bottom[x] + 1))
            self.assertLessEqual(band(2), set(frame[x]), x)
            self.assertLessEqual(set(orange), band(14), x)
            self.assertTrue(top[x] - 6 <= drawn[0] and drawn[-1] <= bottom[x] + 6, x)
            thick += len(orange) > 4
            if 58 <= x < 75 or 181 <= x < 198:    # かぎの無い列は細い枠だけ
                self.assertLessEqual(len(orange), 4, x)
        self.assertGreater(thick, 60, "4 隅のかぎが無い")


class CheckerSelfTest(unittest.TestCase):
    """検査そのものが、直す前の描き方（端の点を結ぶ線）で失敗することの確かめ。"""

    def test_polyline_fails(self):
        img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
        ImageDraw.Draw(img).line([(1, 192), (128, 255), (254, 192)], fill=ORANGE, width=3, joint="curve")
        top, bottom = ground_edges(0, 0, 0, 0)
        self.assertTrue(line_problems(img, ORANGE, top, bottom, True, 3))
        self.assertTrue(stair_problems([r[-1] if r else 0 for r in column_rows(img, ORANGE)], 0))

    def test_ground_edge_is_a_stair(self):
        top, bottom = ground_edges(0, 0, 0, 0)
        for edge in (top, bottom):
            for start in (0, HALF):
                self.assertEqual(stair_problems(edge, start), [])


if __name__ == "__main__":
    unittest.main()
