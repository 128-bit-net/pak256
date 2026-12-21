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

    def test_outside_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            rp, ip = self.make(tmp, [(10, 10, 20, 20, 8)])   # タイル (2,2) の窓から遠い
            with self.assertRaises(SystemExit):
                cells.cut(rp, ip, 3, 3, (384, 320))


if __name__ == "__main__":
    unittest.main()
