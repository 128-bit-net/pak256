"""会社の色（プレーヤーカラー）の画素を描く部品（docs/player-color.md）。MIT License。

本体は決まった RGB に完全に一致する画素だけを会社の色に置き換える。3 倍で描いて縮める道具では縁の色が混ざるので、
会社の色にする所を別のマスクに描き、縮めた後でマスクの所を 8 段の色にする。
"""
from collections import Counter

from PIL import Image, ImageDraw

from specialcolors import SPECIAL_COLORS

# 色1 の 8 段（暗い方から。表は tools/specialcolors.py）
PC1 = tuple((c >> 16, c >> 8 & 255, c & 255) for c in SPECIAL_COLORS[:8])
# 色2（補助色）の 8 段（暗い方から）。マスクの値は 1〜8 が色1、9〜16 が色2（段 + 1 + 8）
PC2 = tuple((c >> 16, c >> 8 & 255, c & 255) for c in SPECIAL_COLORS[8:16])
PALETTE = PC1 + PC2
KEEP_COLOR = (40, 46, 56)   # 守る面（舷窓・錨の穴）の色（舷窓の黒ずんだガラス。ferry の porthole と同じ値）
KEEP_BLEND = 254   # マスクの値: 縮めるとき、守る割合だけ KEEP_COLOR を混ぜる面（舷窓・錨の穴。common.player_keep）。255（KEEP）とは別


def step(k):
    """面の明るさの係数（道具の shade に渡す値）を、8 段の番号にする。"""
    if k > 1.05:
        return 6
    if k >= 0.95:
        return 5
    if k >= 0.8:
        return 4
    return 3


KEEP = 255   # マスクの値: 色にしない物（tools/blender/common.py の KEEP_VALUE と同じ）


class Mask:
    """会社の色にする所のマスク（値は 0 = 塗らない、1〜8 = 色1 の段 + 1、9〜16 = 色2 の段 + 9。`polygon` が書くのは色1 だけ）。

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
        """縮めた絵 img（RGBA か、透明色 clear の RGB）の、マスクが過半の画素を色1 か色2 にする。img を書き換えて返す。"""
        if self.im is None:
            return img
        src, px = self.im.load(), img.load()
        for y in range(img.height):
            for x in range(img.width):
                vals = [src[x * ss + i, y * ss + j] for j in range(ss) for i in range(ss)]
                if KEEP in vals:   # 前照灯など、色にしない小さな物が 1 つでも映る画素は、そのまま残す（縁が色に食われて灯りが欠けた。#820）
                    continue
                hit = [v for v in vals if v and v != KEEP_BLEND]
                kept = vals.count(KEEP_BLEND)   # 守る面（舷窓・錨の穴など。common.player_keep）の小画素の数
                if len(hit) * 2 <= ss * ss - kept or not hit:
                    continue
                if (px[x, y][3] == 0) if img.mode == "RGBA" else (px[x, y] == clear):
                    continue
                color = PALETTE[Counter(hit).most_common(1)[0][0] - 1]
                if kept:   # 守る面の割合だけ、会社の色に暗い色を混ぜる（元の絵の舷窓と同じ、縁がなめらかな丸い点）
                    c = kept / (ss * ss)
                    color = tuple(round(a * (1 - c) + b * c) for a, b in zip(color, KEEP_COLOR))
                px[x, y] = color + (255,) if img.mode == "RGBA" else color
        return img


# 描いた後の灰色の部品を色1の段に置き換える（架線柱。#1708。高架・橋の色付けでも使える形）。面の向きで違う明るさを段で残し、同じ面の
# 細かい濃淡（汚れの点と線）は 1 つの段にまとめる。街の中でも朱と黄がうるさくない暗めの段にする（docs/player-color.md の「部品への塗り方」）
TINT_CUTS = (101, 126)    # 元の画素の明るさ（R・G・B の平均）の境。下から影の面・中ほど・日の当たる面
TINT_STEPS = (1, 2, 3)    # 境で分けた 3 つの面の、色1の段


# 高架と橋の桁の側面の段（#1709）。目地と陰の線 = 0、面 = 1、柱形・張り出し・鋼の縦の継ぎ目 = 2、上の縁の細い明るい線 = 3。
DECK_STEPS = (0, 1, 2, 3)
# 境は kind（高速の線路は "kind/slab"）ごとに (段 1・段 2・段 3 の下の境, 壁の上の線の境)。塗る前の明るさ（R・G・B の平均）で決める。
# 日の当たる面は段 2 に収め、段 3 は細い明るい縁だけにする
DECK_CUTS = {
    "elevated": (101, 118, 188, 165),
    "elevated/slab": (80, 132, 190, 168),
    "bridge": (71, 83, 135, 115),
    "bridge/slab": (80, 132, 195, 168),
    "road_elevated": (84, 114, 178, 160),
    "monorail_elevated": (100, 130, 188, 188),
    "monorail_bridge": (100, 130, 188, 188),
}


def deck_cuts(kind, look=None):
    """way.json の kind と look の (段の境の 3 つ, 壁の上の線の境)。塗らない kind は None。"""
    found = DECK_CUTS.get(f"{kind}/{look}") or DECK_CUTS.get(kind)
    return (found[:3], found[3]) if found else None


def top_line(rgb, mask, cut, box, clear=(231, 255, 255)):
    """升 box（(y, x) の slice）の中の、壁の上の縁の 1 画素の線。上の面だけが残る列と横の面の明るい画素の列が 1 列おきに並び、
    そのままでは点線に見える（#1709）。上が透明・下が塗る所・元の明るさが cut 以上の画素を、マスクの内外を問わず拾う。rgb は塗る前の
    絵で、拾った画素を True にした配列（シートの大きさ）を返す。"""
    import numpy as np

    solid = (rgb[box] != np.array(clear, rgb.dtype)).any(axis=2)
    own = mask[box] & solid
    found = np.zeros_like(own)
    found[1:-1] = solid[1:-1] & ~solid[:-2] & own[2:]
    found &= rgb[box].astype(float).mean(axis=2) >= cut
    out = np.zeros(mask.shape, bool)
    out[box] = found
    return out


def unshift(rgb, steps=TINT_STEPS):
    """AMI の描き道具の後処理（sheetlib の finalize。特別な色を各色 1 だけ足してずらす）でずれた会社の色を、元の色1の段に戻す。"""
    import numpy as np

    out = rgb.copy()
    for s in steps:
        out[(rgb == np.array(PC1[s], rgb.dtype) + 1).all(axis=2)] = PC1[s]
    return out


def tint(rgb, mask, steps=TINT_STEPS, cuts=TINT_CUTS, clear=(231, 255, 255)):
    """rgb（H×W×3 の配列）の、mask（True が会社の色にする所）の不透明な画素を、元の明るさに応じた色1の段にする。ほかの画素は変えない。
    mask は rgb と同じ大きさ。"""
    import numpy as np

    own = mask.copy()
    own &= (rgb != np.array(clear, rgb.dtype)).any(axis=2)
    band = np.digitize(rgb.astype(float).mean(axis=2), cuts)
    colors = np.array([PC1[s] for s in steps], rgb.dtype)
    out = rgb.copy()
    out[own] = colors[band[own]]
    return out
