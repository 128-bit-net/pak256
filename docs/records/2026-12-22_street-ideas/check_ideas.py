"""#929 の案の絵を数で確かめる（Pillow だけ）。MIT License。

    python -X utf8 docs/records/2026-12-22_street-ideas/check_ideas.py

- 特別な色（会社の色・夜の灯り）と同じ画素が無い。半透明の画素が無い。
- 外接の枠を、今の絵の同じ向きの枠と比べる（左・上・右・下のずれの最大）。
- 離れた画素のかたまり（浮き）が無い（斜めのつながりも 1 つと数える）。
"""
import os

from PIL import Image

import compose as C
from specialcolors import SPECIAL_COLORS

SPECIAL = set(SPECIAL_COLORS)


def islands(im):
    a = im.getchannel("A").load()
    left = {(x, y) for x in range(im.width) for y in range(im.height) if a[x, y]}
    n = 0
    while left:
        todo, n = [left.pop()], n + 1
        while todo:
            x, y = todo.pop()
            for q in ((x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                if q in left:
                    left.remove(q)
                    todo.append(q)
    return n


def colors(im):
    px = [p for p in im.getdata() if p[3]]
    return sum((r << 16 | g << 8 | b) in SPECIAL for r, g, b, _ in px), sum(p[3] != 255 for p in px)


def main():
    for kinds, get in ((C.CARS, C.car), (C.PEOPLE, C.person)):
        for key, _ in kinds:
            for look in "ab":
                bad = half = loose = 0
                worst = [0, 0, 0, 0]
                sizes = []
                for d in C.DIRS:
                    im, now = get(look, key, d), get("now", key, d).getbbox()
                    b = im.getbbox()
                    s, h = colors(im)
                    bad, half, loose = bad + s, half + h, loose + islands(im) - 1
                    worst = [max(w, abs(p - q)) for w, p, q in zip(worst, b, now)]
                    sizes.append(f"{b[2] - b[0]}x{b[3] - b[1]}({now[2] - now[0]}x{now[3] - now[1]})")
                print(f"{key} {look}: 特別な色 {bad}、半透明 {half}、離れたかたまり {loose}、枠のずれの最大 左{worst[0]} 上{worst[1]} 右{worst[2]} 下{worst[3]}、大きさ（今） {' '.join(sizes)}")
    for look in "ab":
        im = Image.open(os.path.join(C.HERE, f"walk_{look}.png"))
        print(f"walk {look}: 特別な色・半透明 {colors(im)}")


if __name__ == "__main__":
    main()
