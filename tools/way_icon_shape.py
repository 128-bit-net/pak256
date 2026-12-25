"""道のアイコン（way_icons.py）の角の形と色の丸め。MIT License。

objects/ の描くスクリプトを読み込むと、それを直したときに描き直すインフラを選べない（#1195）ので、ここに置く。
objects/gui/icon_parts.py の角の丸み・objects/ground/temperate/draw_ground.py の rgba と同じであることは test_way_icons.py が見る。
"""
import functools

from PIL import Image, ImageDraw

from specialcolors import SPECIAL

U = 16           # 下地の 1px（48px の座標）の画素
BIG = 48 * U
R = 6            # 地の四角の角の丸み（px）


def rgba(r, g, b, a=255):
    """色を 0..255 に丸め、特別な色に当たるときは青を 1 ずらす。"""
    r, g, b = (max(0, min(255, int(round(v)))) for v in (r, g, b))
    if (r << 16 | g << 8 | b) in SPECIAL:
        b = b + 1 if b < 255 else b - 1
    return r, g, b, a


@functools.lru_cache(maxsize=2)
def rounded(margin):
    """角を丸めた四角のマスク（BIG 四方）。margin は縁からの px。"""
    m = Image.new("L", (BIG, BIG), 0)
    ImageDraw.Draw(m).rounded_rectangle((margin * U, margin * U, BIG - 1 - margin * U, BIG - 1 - margin * U), (R - margin) * U, fill=255)
    return m
