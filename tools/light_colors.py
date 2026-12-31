"""組んだ pak の画像から、色つきの光る色の画素を物ごとに数えて一覧にする（#1727）。MIT License。

色つきの光る色は意味のある物だけに使う（docs/player-color.md の「夜と灯りの色」）。新しい絵を足したら、この一覧に増えた物を決まりと照らす。

    python -X utf8 tools/build.py
    python -X utf8 tools/light_colors.py            # 既定は build/pak。pak のファイル・フォルダも渡せる
"""
import collections
import sys

import pakimage
from specialcolors import SPECIAL_COLORS

# 昼にも色が付いて見える光る色（白・灰・暖色の窓は数えない）
WATCH = (0xFFFF53, 0xFF211D, 0x01DD01, 0x7F9BF1, 0xFF017F, 0x0101FF)


def index_of(color):
    """pak の 16bit の色が特別な色なら、その番号。不透明（0x8000〜）と半透明（0x8020〜）の両方を読む。"""
    if color < 0x8000:
        return None
    index = color - 0x8000 if color < 0x8020 else (color - 0x8020) // 31
    return index if index < len(SPECIAL_COLORS) else None


def count(places):
    """{(pak の名前, 種類, 物の名前): {色: 画素の数}}。watch の色のある物だけ。"""
    found = collections.defaultdict(collections.Counter)
    for path, obj in pakimage.objects(places):
        name = pakimage.object_name(obj)
        for _, node in pakimage.images(obj):
            for color in pakimage.Picture(node.body).pixels.values():
                index = index_of(color)
                if index is not None and SPECIAL_COLORS[index] in WATCH:
                    found[(path.replace("\\", "/").rsplit("/", 1)[-1], obj.kind, name)][SPECIAL_COLORS[index]] += 1
    return found


def main(argv=None):
    found = count((argv if argv is not None else sys.argv[1:]) or None)
    for (pak, kind, name), colors in sorted(found.items()):
        print(pak, kind, name, " ".join(f"{c:06X}={n}" for c, n in sorted(colors.items())), sep="\t")


if __name__ == "__main__":
    main()
