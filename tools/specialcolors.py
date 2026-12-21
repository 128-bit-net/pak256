"""makeobj が特別な色として読む色の表と、描いた色が当たらないように避ける部品。MIT License。

本体は、決まった RGB に完全に一致する画素を会社の色・光る色に置き換える（descriptor/image.cc の rgbtab）。
表はここ 1 か所に置き、描くスクリプト・pak を読む道具・検査が読み込む。
コミット済みの絵に、狙っていない特別な色が無いかは tools/test_special_colors.py が見る。
"""
import functools

# rgbtab の並び（pak の中の番号はこの順。並べ替えない）。先頭の 8 色が会社の色1（暗い方から）
SPECIAL_COLORS = (
    0x244B67, 0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB0D2FF,
    0x7B5803, 0x8E6F04, 0xA18605, 0xB49D07, 0xC6B408, 0xD9CB0A, 0xECE20B, 0xFFF90D,
    0x57656F, 0x7F9BF1, 0xFFFF53, 0xFF211D, 0x01DD01, 0x6B6B6B, 0x9B9B9B, 0xB3B3B3,
    0xC9C9C9, 0xDFDFDF, 0xE3E3FF, 0xC1B1D1, 0x4D4D4D, 0xFF017F, 0x0101FF,
)
TRANSPARENT = 0xE7FFFF  # RGB の絵の透明色
SPECIAL = frozenset(SPECIAL_COLORS) | {TRANSPARENT}  # 描いた色が避ける色
PLAYER1 = frozenset(SPECIAL_COLORS[:8])
PLAYER2 = frozenset(SPECIAL_COLORS[8:16])   # 会社の色2（補助色）の 8 段（暗い方から。#819）


def safe(rgb):
    """色を整数にして、特別な色に当たれば青を 1 ずらす。"""
    return _safe(*rgb)


@functools.lru_cache(maxsize=1 << 16)  # 描くスクリプトは同じ色を画素の数だけ呼ぶので、結果を使い回す
def _safe(r, g, b):
    r, g, b = (max(0, min(255, int(round(v)))) for v in (r, g, b))
    if (r << 16 | g << 8 | b) in SPECIAL:
        b = b + 1 if b < 255 else b - 1
    return (r, g, b)
