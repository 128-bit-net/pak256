"""本体が煙の絵を画面に重ねる計算を、手元でまねる部品（numpy と Pillow）。ゲームの画面ではない。MIT License。

根拠は本体のソース（読んだ版は記録の「本体の動き」）:
- 半透明の画素: 色は赤 3・緑 4・青 3 ビット、不透明度は 1〜31 の 31 段。画面へは 5・6・5 ビットの色で
  `(絵 × 不透明度 + 画面 × (32 − 不透明度)) >> 5`（descriptor/writer/image_writer.cc、display/simgraph16.cc）。
- 不透明の画素: 各色 5 ビット。
- 煙の位置とコマ: obj/wolke.cc（昇る量は 4px 刻み、1 刻みごとに左へ 0 か 4px）。
"""
import numpy as np

STEP = 4            # 256px のタイルで、位置の最小の刻み（タイル幅の 1/64）
VEHICLE_LIFE, VEHICLE_UPLIFT = 2497, 16


def to565(rgb):
    v = np.asarray(rgb).astype(np.int32)
    return np.stack([v[..., 0] >> 3, v[..., 1] >> 2, v[..., 2] >> 3], -1)


def to888(c):
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    return np.stack([r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2], -1).astype(np.uint8)


def pack(rgba):
    """絵の画素を、本体が重ねる値（5・6・5 ビットの色, 不透明度 0〜32）にする。32 は不透明。"""
    v = np.asarray(rgba).astype(np.int32)
    a8 = v[..., 3]
    low = np.stack([v[..., 0] & 0xE0, v[..., 1] & 0xF0, v[..., 2] & 0xE0], -1)
    full = v[..., :3] & 0xF8
    solid = a8 == 255
    alpha = np.where(solid, 32, np.where(a8 < 8, 0, 31 - (255 - a8) // 8))
    return to565(np.where(solid[..., None], full, low)), alpha


class Screen:
    def __init__(self, rgb):
        self.c = to565(rgb)

    def blend(self, packed, x, y):
        """packed の左上を (x, y) に置いて重ねる。"""
        col, al = packed
        h, w = self.c.shape[:2]
        x0, y0, x1, y1 = max(0, x), max(0, y), min(w, x + al.shape[1]), min(h, y + al.shape[0])
        if x0 >= x1 or y0 >= y1:
            return
        s = np.s_[y0 - y:y1 - y, x0 - x:x1 - x]
        a, f, d = al[s][..., None], col[s], self.c[y0:y1, x0:x1]
        self.c[y0:y1, x0:x1] = (f * a + d * (32 - a)) >> 5

    def rgb(self):
        return to888(self.c)


def drift(age, life, uplift, rnd):
    """生まれてから age ミリ秒の煙の (左右のずれ, 上下のずれ, 寿命の割合)。左への流れは乱数。"""
    ups = (age * uplift * 16) >> 16
    return -STEP * sum(rnd.random() < 0.5 for _ in range(ups)), -STEP * ups, age / (life + 1)
