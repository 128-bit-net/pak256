"""tools/blender/cells.py の検査（Blender 無し）: 切ったセルを戻すと元の絵と同じ、窓の外に出る画素は止まる。"""
import os
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender"))
import cells  # noqa: E402
import post  # noqa: E402


class CellsTest(unittest.TestCase):
    def make(self, tmp, ids_for):
        size = 768
        raw = Image.new("RGBA", (size * 3, size * 3), (0, 0, 0, 0))
        ids = Image.new("RGBA", raw.size, (0, 0, 0, 0))
        # 敷地の中心 (384, 320) の周りの矩形を、(0,0)・(2,2) のタイルに振り分ける
        for (x0, y0, x1, y1, k) in ids_for:
            raw.paste((200, 100, 50, 255), (x0 * 3, y0 * 3, x1 * 3, y1 * 3))
            ids.paste(((k + 1) * cells.STEP, 0, 0, 255), (x0 * 3, y0 * 3, x1 * 3, y1 * 3))
        rp, ip = os.path.join(tmp, "r.png"), os.path.join(tmp, "i.png")
        raw.save(rp)
        ids.save(ip)
        return rp, ip

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            rp, ip = self.make(tmp, [(300, 180, 330, 230, 0), (440, 400, 470, 440, 8), (380, 300, 400, 320, 4)])
            full, cs = cells.cut(rp, ip, 3, 3, (384, 320))
            back = cells.reassemble(cs, full.width, 3, 3, (384, 320))
            self.assertEqual(back.tobytes(), full.tobytes())
            self.assertEqual(len(cs), 9)

    def test_window_values(self):
        # 中央のタイル (1,1) の足元の中心は、全体の絵の敷地の中心。セルの (128, 192) がそこに来る
        self.assertEqual(cells.window(1, 1, 3, 3, (384, 320)), (256, 128))
        self.assertEqual(cells.window(2, 0, 3, 3, (384, 320)), (512, 128))   # 右上（x が増えると右下、y が増えると左下）
        self.assertEqual(cells.window(0, 2, 3, 3, (384, 320)), (0, 128))
        self.assertEqual(cells.window(0, 0, 3, 3, (384, 320)), (256, 0))

    def test_tile_index_not_swapped(self):
        with tempfile.TemporaryDirectory() as tmp:   # 番号 1 = タイル (1, 0)、番号 3 = タイル (0, 1)
            rp, ip = self.make(tmp, [(500, 130, 520, 160, 1), (260, 250, 280, 280, 3)])
            full, cs = cells.cut(rp, ip, 3, 3, (384, 320))
            wx, wy = cells.window(1, 0, 3, 3, (384, 320))
            self.assertEqual(cs[(1, 0)].getpixel((510 - wx, 140 - wy)), (200, 100, 50))
            wx, wy = cells.window(0, 1, 3, 3, (384, 320))
            self.assertEqual(cs[(0, 1)].getpixel((270 - wx, 260 - wy)), (200, 100, 50))

    def test_majority(self):
        with tempfile.TemporaryDirectory() as tmp:   # 縮めた 1 画素の 3x3 が 5 対 4 に分かれたら、多い側のタイル
            rp, ip = self.make(tmp, [])
            raw, ids = Image.open(rp), Image.open(ip)
            for k in range(9):
                xy = (1200 + k % 3, 600 + k // 3)
                raw.putpixel(xy, (200, 100, 50, 255))
                ids.putpixel(xy, ((1 if k < 5 else 2) * cells.STEP, 0, 0, 255))   # 番号 0 が 5 画素、番号 1 が 4 画素
            raw.save(rp)
            ids.save(ip)
            _, cs = cells.cut(rp, ip, 3, 3, (384, 320))
            wx, wy = cells.window(0, 0, 3, 3, (384, 320))
            self.assertEqual(cs[(0, 0)].getpixel((400 - wx, 200 - wy)), (200, 100, 50))
            ox, oy = cells.window(1, 0, 3, 3, (384, 320))
            self.assertEqual(cs[(1, 0)].getpixel((400 - ox, 200 - oy)), post.CLEAR)

    def test_player_mask(self):
        """会社の色のマスクを渡すと、全体の絵とセルの両方が同じ画素だけ会社の色になる。渡さなければ元のまま（#920）"""
        with tempfile.TemporaryDirectory() as tmp:
            rp, ip = self.make(tmp, [(300, 180, 330, 230, 0)])
            mask = Image.new("RGBA", Image.open(rp).size, (0, 0, 0, 255))
            mask.paste((5, 5, 5, 255), (310 * 3, 200 * 3, 340 * 3, 210 * 3))   # 段 4。右の 10px は透明な所
            mp = os.path.join(tmp, "m.png")
            mask.save(mp)
            plain, _ = cells.cut(rp, ip, 3, 3, (384, 320))
            full, cs = cells.cut(rp, ip, 3, 3, (384, 320), mask_path=mp)
            blue = (0x74, 0x97, 0xBD)
            wx, wy = cells.window(0, 0, 3, 3, (384, 320))
            self.assertEqual({(x, y) for y in range(768) for x in range(768) if full.getpixel((x, y)) != plain.getpixel((x, y))},
                             {(x, y) for y in range(200, 210) for x in range(310, 330)})
            self.assertEqual((full.getpixel((315, 205)), cs[(0, 0)].getpixel((315 - wx, 205 - wy))), (blue, blue))
            self.assertEqual(full.getpixel((335, 205)), post.CLEAR)
            self.assertEqual(cells.reassemble(cs, 768, 3, 3, (384, 320)).tobytes(), full.tobytes())

    def test_512_cells(self):
        """512 のセル（足元の中心 (256, 320)）は、256 の窓より上へ 128px 高い所まで入る"""
        with tempfile.TemporaryDirectory() as tmp:
            wx, wy = cells.window(0, 0, 3, 3, (384, 448))
            x, y = wx + 128, wy - 20                                     # 256 のセルの上から 20px 上
            rp, ip = self.make(tmp, [(x, y, x + 6, y + 6, 0)])
            with self.assertRaises(SystemExit):
                cells.cut(rp, ip, 3, 3, (384, 448))
            full, cs = cells.cut(rp, ip, 3, 3, (384, 448), 512, (256, 320))
            self.assertEqual(cs[(0, 0)].getpixel((258, 110)), (200, 100, 50))
            self.assertEqual(cells.reassemble(cs, 768, 3, 3, (384, 448), 512, (256, 320)).tobytes(), full.tobytes())

    def test_outside_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            rp, ip = self.make(tmp, [(10, 10, 20, 20, 8)])   # タイル (2,2) の窓から遠い
            with self.assertRaises(SystemExit):
                cells.cut(rp, ip, 3, 3, (384, 320))


if __name__ == "__main__":
    unittest.main()
