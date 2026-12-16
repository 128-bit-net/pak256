"""会社の色（プレーヤーカラー）の画素を描く部品（docs/player-color.md）。MIT License。

本体は決まった RGB に完全に一致する画素だけを会社の色に置き換える。3 倍で描いて縮める道具では縁の色が混ざるので、
会社の色にする所を別のマスクに描き、縮めた後でマスクの所を 8 段の色にする。
"""
from collections import Counter

from PIL import Image, ImageDraw

# 色1 の 8 段（暗い方から。本体の descriptor/image.cc の rgbtab）
PC1 = (
    (0x24, 0x4B, 0x67), (0x39, 0x5E, 0x7C), (0x4C, 0x71, 0x91), (0x60, 0x84, 0xA7),
    (0x74, 0x97, 0xBD), (0x88, 0xAB, 0xD3), (0x9C, 0xBE, 0xE9), (0xB0, 0xD2, 0xFF),
)


def step(k):
    """面の明るさの係数（道具の shade に渡す値）を、8 段の番号にする。"""
    if k > 1.05:
        return 6
    if k >= 0.95:
        return 5
    if k >= 0.8:
        return 4
    return 3


class Mask:
    """会社の色にする所のマスク（値は 0 = 塗らない、1〜8 = 段 + 1）。

    絵と同じ順に全部の多角形を渡す（後から描いた面が、下の会社の色を隠す）。会社の色の面が 1 つも無ければ何もしない。
    """

    def __init__(self):
        self.im = None
        self.draw = None

    def polygon(self, size, pts, k=None):
        """size は拡大した絵の大きさ、pts はその絵の座標。k が None の面は会社の色にしない。"""
        if k is not None and self.im is None:
            self.im = Image.new("L", size, 0)
            self.draw = ImageDraw.Draw(self.im)
        if self.draw is not None:
            self.draw.polygon(pts, fill=0 if k is None else step(k) + 1)

    def apply(self, img, ss, clear=None):
        """縮めた絵 img（RGBA か、透明色 clear の RGB）の、マスクが過半の画素を色1 にする。img を書き換えて返す。"""
        if self.im is None:
            return img
        src, px = self.im.load(), img.load()
        for y in range(img.height):
            for x in range(img.width):
                hit = [v for j in range(ss) for i in range(ss) if (v := src[x * ss + i, y * ss + j])]
                if len(hit) * 2 <= ss * ss:
                    continue
                if (px[x, y][3] == 0) if img.mode == "RGBA" else (px[x, y] == clear):
                    continue
                color = PC1[Counter(hit).most_common(1)[0][0] - 1]
                px[x, y] = color + (255,) if img.mode == "RGBA" else color
        return img
