"""カーソル（問い合わせ・撤去）の案を描く（#912）。MIT License。plan_a.py の途中の絵（query・remove_red）が要る。

寸法は objects/gui/draw_gui.py の cursor_general と同じ: 256px のセル、菱形の輪郭は黄で内側 6 行、絵は 16px 上（行 113〜239）。
印は 84px 四方（今は 76px）で、外側に 3px の濃い縁取り。半透明は使わない。
"""
import os
import sys

from PIL import Image, ImageFilter

import icon_game as ig
import plan_b
from icon_game import WORK

import draw_gui  # noqa: E402  objects/gui

SIZE = 84
NAMES = ("query", "remove")


def small(big):
    """768px の下地の絵を SIZE 四方に縮めて、縁取りを付けた 256px のセル。"""
    sym = ig.master(big, SIZE)
    a = Image.new("L", (256, 256), 0)
    pos = (128 - SIZE // 2, 176 - SIZE // 2)
    a.paste(sym.getchannel("A"), pos)
    out = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    out.paste((24, 24, 24, 255), mask=a.filter(ImageFilter.MaxFilter(7)))
    out.paste(sym, pos, sym.getchannel("A"))
    return out


def art(plan, name):
    if plan == "a":
        return Image.open(os.path.join(WORK, "a", ("remove_red" if name == "remove" else name) + "_raw.png")).convert("RGBA")
    c = plan_b.Cv()
    if name == "remove":
        plan_b.remove(c, plan_b.RED, plan_b.RED2)
    else:
        plan_b.query(c)
    return c.im


def cursor(plan, name):
    im = draw_gui.outline_diamond((255, 230, 0, 255), dy=draw_gui.CURSOR_DY)
    im.alpha_composite(small(art(plan, name)))
    return draw_gui.safe(im)


def main():
    for plan in "ab":
        for name in NAMES:
            cursor(plan, name).save(os.path.join(ig.HERE, plan, f"cursor_{name}.png"))


if __name__ == "__main__":
    sys.exit(main())
