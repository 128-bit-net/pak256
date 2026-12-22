"""アイコンの案の検査（#912）。MIT License。objects/gui の検査（tools/test_gui.py）と同じ見方を、案の絵に当てる。

    python -X utf8 docs/records/2026-12-22_icon-ideas/check.py
"""
import os

from PIL import Image

import icon_game as ig
from icon_game import HERE, ICONS

import draw_gui  # noqa: E402


def slow_shrink(im):
    """本体の数え方を、1 点ずつの繰り返しで書いた物（ig.game_shrink の答え合わせ）。"""
    src, out = im.convert("RGBA").load(), Image.new("RGBA", (48, 48), (0, 0, 0, 0))
    for y in range(48):
        for x in range(48):
            px = [src[(x * 8 + i) // 3, (y * 8 + j) // 3] for j in range(8) for i in range(8)]
            px = [p for p in px if p[3]]
            if px:
                out.putpixel((x, y), (*[sum(p[c] >> 3 for p in px) // len(px) << 3 for c in range(3)], 255))
    return out


def colors_ok(im, label):
    for _, (r, g, b, a) in im.getcolors(1 << 20):
        assert a in (0, 255), f"{label}: 半透明"
        assert not a or (r << 16 | g << 8 | b) not in ig.specialcolors.SPECIAL, f"{label}: 特別な色 {(r, g, b)}"


def main():
    for plan in "ab":
        seen = {}
        for name, _, _, _ in ICONS:
            im = Image.open(os.path.join(HERE, plan, name + ".png")).convert("RGBA")
            assert im.size == (128, 128) and im.getchannel("A").getbbox() == (0, 0, 128, 128), f"{plan}/{name}: 大きさか、見える範囲"
            colors_ok(im, f"{plan}/{name}")
            small = ig.game_shrink(im)
            assert small.tobytes() not in seen, f"{plan}/{name}: {seen.get(small.tobytes())} と同じ絵"
            seen[small.tobytes()] = name
        assert slow_shrink(im).tobytes() == small.tobytes(), "縮め方の答えが違う"
        frame = draw_gui.outline_diamond((255, 230, 0, 255), dy=draw_gui.CURSOR_DY)
        for name in ("query", "remove"):
            im = Image.open(os.path.join(HERE, plan, f"cursor_{name}.png")).convert("RGBA")
            colors_ok(im, f"{plan}/cursor_{name}")
            assert im.getbbox() == frame.getbbox(), f"{plan}/cursor_{name}: 印が菱形の外へ出ている"
            bare = [(x, y) for y in range(256) for x in range(256) if frame.getpixel((x, y))[3] and im.getpixel((x, y)) != frame.getpixel((x, y))]
            assert not bare, f"{plan}/cursor_{name}: 印が菱形の線に重なる（{len(bare)} 画素）"
    print("案 A・案 B: アイコン 16 枚とカーソル 2 つは、半透明・特別な色・同じ絵なし。縮め方の答え合わせも一致")


if __name__ == "__main__":
    main()
