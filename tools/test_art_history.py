"""tools/art_history.py の検査: 位置だけの違いは同じ画像になり、変わった物にだけ線が付く。MIT License。"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

import art_history


def sheet_with(x, color):
    img = Image.new("RGBA", (32, 32), art_history.CLEAR + (255,))
    img.paste(color + (255,), (x, 4, x + 6, 10))
    return img


class ArtHistoryTest(unittest.TestCase):
    def data(self, *sheets):
        item = {"cell": 32, "col": 0, "row": 0}
        config = {"items": [item], "versions": [{"name": str(n)} for n in range(len(sheets))]}
        data = {str(n): [None if s is None else art_history.cut(s, item)] for n, s in enumerate(sheets)}
        return config, data

    def test_changed_ignores_position_and_missing_versions(self):
        config, data = self.data(None, sheet_with(2, (200, 0, 0)), None, sheet_with(20, (200, 0, 0)), sheet_with(20, (0, 0, 200)))
        marks = art_history.changed(config, data)
        self.assertEqual([marks[str(n)][0] for n in range(5)], [False, True, False, False, True])

    def test_compose_centres_each_picture_and_marks_only_the_changed(self):
        parts = [Image.new("RGBA", (4, 4), (200, 0, 0, 255)), Image.new("RGBA", (6, 2), (0, 0, 200, 255))]
        sizes = [(10, 8), (8, 8)]   # 物より大きい枠の中央に置く
        out = art_history.compose([parts], sizes, 1, marks=[False, True])
        left = art_history.SIDE, art_history.SIDE + 10 + art_history.GAP
        top = art_history.TOP
        self.assertEqual(out.getpixel((left[0] + 3, top + 2)), (200, 0, 0))
        self.assertEqual(out.getpixel((left[0] + 2, top + 2)), art_history.BACKGROUND)
        self.assertEqual(out.getpixel((left[1] + 1, top + 3)), (0, 0, 200))
        line = top + 8 + art_history.LINE_DROP
        self.assertEqual(out.getpixel((left[1] + 1, line)), (255, 255, 255))
        self.assertEqual(out.getpixel((left[0] + 3, line)), art_history.BACKGROUND)

    def test_scale_below_one_shrinks_the_picture(self):
        part = Image.new("RGBA", (40, 40), (200, 0, 0, 255))
        full = art_history.compose([[part]], [(40, 40)], 1)
        half = art_history.compose([[part]], [(40, 40)], 0.5)
        self.assertEqual(half.size, (full.width // 2, full.height // 2))
        self.assertEqual(half.getpixel((half.width // 2, half.height // 2)), (200, 0, 0))

    def test_night_darkens_and_keeps_lit_window_colour(self):
        lit = art_history.night_of(sheet_with(2, (0x57, 0x65, 0x6F)))
        self.assertEqual(lit.getpixel((2, 4))[:3], (0xD3, 0xC3, 0x80))
        plain = art_history.night_of(sheet_with(2, (200, 100, 200)))
        self.assertEqual(plain.getpixel((2, 4))[:3], (63, 31, 94))

    def test_main_keeps_published_images_unless_the_version_is_named(self):
        config = {"items": [{"cell": 32, "col": 0, "row": 0, "sheet": "s.png"}], "first_and_last": True,
                  "versions": [{"name": "v1", "ref": "a"}, {"name": "v2", "ref": "b", "night": True}],
                  "slots": [[20, 12]]}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(art_history, "sheet", lambda ref, path: sheet_with(2, (200, 0, 0) if ref == "a" else (0, 0, 200))):
            path = Path(tmp) / "c.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            old = Path(tmp) / "v1.png"
            old.write_bytes(b"old")
            art_history.main(path, tmp)
            self.assertEqual(old.read_bytes(), b"old")
            self.assertTrue((Path(tmp) / "v2.png").exists())
            with Image.open(Path(tmp) / "v2-night.png") as night:
                self.assertEqual(night.getpixel((night.width // 2, art_history.TOP + 6)), art_history.darken((0, 0, 200)))
            with Image.open(Path(tmp) / "first-and-last.png") as both:
                self.assertEqual(both.width, 20 + art_history.SIDE * 2)   # slots の幅
                middle = both.width // 2, art_history.TOP + 6
                self.assertEqual(both.getpixel(middle), (200, 0, 0))      # 上が最初の版
                self.assertEqual(both.getpixel((middle[0], both.height // 2 + middle[1])), (0, 0, 200))
            (Path(tmp) / "v2.png").write_bytes(b"old")
            art_history.main(path, tmp, ["v1"])
            self.assertNotEqual(old.read_bytes(), b"old")
            self.assertEqual((Path(tmp) / "v2.png").read_bytes(), b"old")

    def test_mosaic_shifts_tiles_and_crops_a_fixed_window(self):
        # cell 8・tile 8: 東のマスは右下へ (4, 2)。切り抜きは、中身に関係なく決まった大きさと位置になる
        img = Image.new("RGBA", (16, 8), art_history.CLEAR + (255,))
        img.paste((200, 0, 0, 255), (3, 3, 5, 5))     # 1 コマ目の中心
        img.paste((0, 0, 200, 255), (11, 3, 13, 5))   # 2 コマ目の中心
        item = {"cell": 8, "tile": 8, "tiles": [{"x": 0, "y": 0, "cells": [[0, 0]]}, {"x": 1, "y": 0, "cells": [[0, 1]]}]}
        whole = art_history.mosaic([img], item)
        self.assertEqual(whole.size, (6, 4))
        self.assertEqual((whole.getpixel((0, 0)), whole.getpixel((5, 3))), ((200, 0, 0, 255), (0, 0, 200, 255)))
        part = art_history.mosaic([img], {**item, "crop": {"tile": [1, 0], "size": [10, 6]}})
        self.assertEqual(part.size, (10, 6))
        self.assertEqual(part.getpixel((4, 2)), (0, 0, 200, 255))

    def test_height_lifts_a_tile_and_null_skips_a_layer(self):
        img = Image.new("RGBA", (16, 8), art_history.CLEAR + (255,))
        img.paste((200, 0, 0, 255), (3, 3, 5, 5))
        img.paste((0, 0, 200, 255), (11, 3, 13, 5))
        # tile 8 は 1 段が 1px。同じマスの高さ 2 の物は 2px 上で、低い方より手前に描く
        item = {"cell": 8, "tile": 8, "tiles": [{"x": 0, "y": 0, "z": 2, "cells": [[0, 1]]}, {"x": 0, "y": 0, "cells": [[0, 0]]}]}
        got = art_history.mosaic([img], item)
        self.assertEqual(got.size, (2, 4))
        self.assertEqual((got.getpixel((0, 0)), got.getpixel((0, 3))), ((0, 0, 200, 255), (200, 0, 0, 255)))
        near = art_history.mosaic([img], {**item, "tiles": [{"x": 0, "y": 0, "z": 1, "cells": [[0, 1]]}, item["tiles"][1]]})
        self.assertEqual(near.getpixel((0, 1)), (0, 0, 200, 255))   # 重なる画素は高い方
        layered = {"cell": 8, "tile": 8, "tiles": [{"x": 0, "y": 0, "cells": [[0, 0], None]}]}
        self.assertEqual(art_history.mosaic([img, img], layered).getpixel((0, 0)), (200, 0, 0, 255))
        with self.assertRaises(SystemExit):
            art_history.mosaic([img], {**item, "tiles": [{"x": 0, "y": 0, "height": 2, "cells": [[0, 0]]}]})

    def test_frames_places_southern_tiles_shades_layers_and_skips_missing_sheets(self):
        def one(color):
            img = Image.new("RGBA", (8, 8), art_history.CLEAR + (255,))
            img.paste(color + (255,), (3, 3, 5, 5))
            return img
        sheets = {"a": one((200, 0, 0)), "b": one((0, 0, 200))}
        item = {"cell": 8, "tile": 8, "layers": ["a", "b"],
                "tiles": [{"x": 0, "y": 0, "cells": [[0, 0], [0, 0]]}, {"x": 0, "y": 1, "cells": [[0, 0], [0, 0]]}]}
        config = {"items": [item], "versions": [{"name": "v1", "ref": "r"}]}
        with mock.patch.object(art_history, "sheet", lambda ref, path: sheets.get(path)):
            got = art_history.frames(config, art_history.night_of)["v1"][0]
            self.assertEqual(got.size, (6, 4))   # 南のマスは左下
            self.assertEqual(got.getpixel((4, 0))[:3], art_history.darken((0, 0, 200)))   # 後の層が上
            self.assertEqual(got.getpixel((0, 2))[:3], art_history.darken((0, 0, 200)))
            del sheets["b"]
            self.assertIsNone(art_history.frames(config)["v1"][0])

    def test_wrapped_rows_take_their_own_height(self):
        low, high = Image.new("RGBA", (4, 2), (200, 0, 0, 255)), Image.new("RGBA", (6, 8), (0, 0, 200, 255))
        out = art_history.compose([[low, high]], [(4, 2), (6, 8)], 1, columns=1)
        self.assertEqual(out.height, 2 + 8 + 2 * (art_history.TOP + art_history.BOTTOM))
        self.assertEqual(out.width, art_history.SIDE * 2 + 6)

    def test_parts_stand_on_one_line_and_zoom(self):
        def one(h):
            img = Image.new("RGBA", (8, 8), art_history.CLEAR + (255,))
            img.paste((200, 0, 0, 255), (0, 0, 2, h))
            return img
        sheets = {"low": one(2), "high": one(5)}
        item = {"parts": [{"sheet": n, "cell": 8, "row": 0, "col": 0} for n in ("low", "high")], "gap": 1, "zoom": 2}
        config = {"items": [item], "versions": [{"name": "v1", "ref": "r"}]}
        with mock.patch.object(art_history, "sheet", lambda ref, path: sheets.get(path)):
            got = art_history.frames(config)["v1"][0]
            self.assertEqual(got.size, (10, 10))
            self.assertEqual(got.getpixel((0, 0))[3], 0)           # 低い方は下にそろう
            self.assertEqual(got.getpixel((0, 9))[3], 255)
            self.assertEqual(got.getpixel((4, 9))[3], 0)           # 間
            del sheets["high"]
            self.assertIsNone(art_history.frames(config)["v1"][0])

    def test_scene_lights_the_climate_and_lays_water_on_the_shore(self):
        def diamond(color):
            img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
            for y in range(128, 256):
                half = 2 * min(y - 128, 255 - y)
                img.paste(color + (255,), (128 - half, y, 128 + half, y + 1))
            return img
        light = Image.new("RGBA", (2304, 2304), (0, 0, 0, 0))
        for n in (0, 36):                       # 平らな坂の形と、南の 2 隅が低い坂の形
            light.paste(diamond((64, 64, 64)), (n % 9 * 256, n // 9 * 256))
        water = Image.new("RGBA", (2048, 1536), (0, 0, 0, 0))
        water.paste(diamond((0, 0, 200)), (0, 0))
        climate = Image.new("RGBA", (2048, 256), (200, 0, 0, 255))
        climate.paste((100, 200, 50, 255), (1024, 0, 1280, 256))          # 4 番（温帯）だけ緑
        sheets = {"g/texture-climate.png": climate,
                  "g/texture-lightmap.png": light, "g/water.png": water,
                  "g/texture-shore.png": Image.new("RGBA", (1024, 768), (248, 0, 0, 255))}
        spec = {"folder": "g", "tiles": 2, "coast": 0, "crop": {"center": [384, 300], "size": [768, 600]}}
        with mock.patch.object(art_history, "sheet", lambda ref, path: sheets.get(path)):
            got = art_history.scene("r", spec)
            colors = {c[:3] for _, c in got.getcolors(1 << 16) if c[3]}
            self.assertIn((50, 100, 25), colors)        # 陸: 明るさ 64 は 8/16
            self.assertIn((0, 0, 200), colors)
            self.assertNotIn((100, 200, 50), colors)    # 光を掛ける前の色は残らない
            self.assertNotIn((100, 0, 0), colors)       # 温帯の列を読む
            shore = art_history.scene("r", {**spec, "coast": 1})
            sheets["g/texture-shore.png"] = Image.new("RGBA", (1024, 768), (0, 0, 0, 255))
            bare = art_history.scene("r", {**spec, "coast": 1})
            self.assertNotEqual(shore.tobytes(), bare.tobytes())    # 海岸の坂の赤い所に水が出る
            del sheets["g/water.png"]
            self.assertIsNone(art_history.scene("r", spec))

    def test_night_lights_a_translucent_window_over_its_wall(self):
        img = Image.new("RGBA", (16, 8), art_history.CLEAR + (255,))
        img.paste((200, 200, 200, 255), (0, 0, 8, 8))          # 1 コマ目は壁
        img.paste((0x57, 0x65, 0x6F, 128), (10, 2, 14, 6))     # 2 コマ目は半透明の窓の灯り
        item = {"cell": 8, "tile": 8, "tiles": [{"x": 0, "y": 0, "cells": [[0, 0], [0, 1]]}]}
        r, g, b, _ = art_history.mosaic([img, img], item, art_history.night_of).getpixel((3, 3))
        self.assertGreater(r, art_history.darken((200, 200, 200))[0] + 50)
        self.assertGreater(r, b)   # 窓の灯りは黄色

    def test_pairs_and_columns_wrap_items(self):
        parts = [Image.new("RGBA", (4, 4), (200, 0, 0, 255))] * 3
        sizes = [(4, 4)] * 3
        one = art_history.compose([parts], sizes, 1)
        wrapped = art_history.compose([parts], sizes, 1, marks=[False, False, True], columns=2)
        self.assertEqual(wrapped.height, one.height * 2)
        self.assertEqual(wrapped.width, art_history.SIDE * 2 + 8 + art_history.GAP)
        line = one.height + art_history.TOP + 4 + art_history.LINE_DROP
        self.assertEqual(wrapped.getpixel((art_history.SIDE + 1, line)), (255, 255, 255))
        config = {"items": [{"cell": 32, "col": 0, "row": 0, "sheet": "s.png"}] * 2, "first_and_last": "pairs",
                  "versions": [{"name": "v1", "ref": "a"}, {"name": "v2", "ref": "b"}]}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(art_history, "sheet", lambda ref, path: sheet_with(2, (200, 0, 0) if ref == "a" else (0, 0, 200))):
            path = Path(tmp) / "c.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            art_history.main(path, tmp)
            with Image.open(Path(tmp) / "first-and-last.png") as both:
                y = art_history.TOP + 3
                self.assertEqual(both.getpixel((art_history.SIDE + 3, y)), (200, 0, 0))                        # 左が最初
                self.assertEqual(both.getpixel((art_history.SIDE + 6 + art_history.GAP + 3, y)), (0, 0, 200))  # 右が最後


if __name__ == "__main__":
    unittest.main()
