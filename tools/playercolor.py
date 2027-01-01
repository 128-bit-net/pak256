"""会社の色（プレーヤーカラー）の画素を描く部品（docs/player-color.md）。MIT License。

本体は決まった RGB に完全に一致する画素だけを会社の色に置き換える。3 倍で描いて縮める道具では縁の色が混ざるので、
会社の色にする所を別のマスクに描き、縮めた後でマスクの所を 8 段の色にする。
"""
from collections import Counter

try:
    from PIL import Image, ImageDraw
except ImportError:  # Blender の Python には無い。tools/ami_way_deck.py が読むのは色の表だけ
    Image = ImageDraw = None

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

# 高架と橋の会社の色（#1709・#1748）。コンクリートは壁の上の縁の細い線だけ、鋼の橋は主桁の凹凸を段で描く。使う段は 0〜5
DECK_STEPS = (0, 1, 2, 3, 4, 5)
# 部品のマスク（tools/ami_way_deck.py の own_mask）の色。1 回の描画で部品を分ける。top は壁の上の面、edge は床の縁と床の下の桁、
# lip は橋の足元の細い縁、floor は床の上の面
DECK_PARTS = {"wall": (255, 0, 0), "top": (255, 0, 255), "edge": (0, 255, 0), "lip": (0, 0, 255), "floor": (0, 255, 255)}
LINE_STEP = 2       # コンクリートの壁の上の縁の線の段
LINE_WIDTH = 2      # その太さ（画素）。1 画素の青は等倍で見えない。鋼の橋の上の明るい縁（rim）と同じ太さで、高さも続く
# 鋼の橋の主桁の段。web は面（日の当たる側・影の側）、rim は上の縁の 2 画素、under はその影の 2 画素（面との差）、foot は面の下の縁の 2 画素、
# rib・rib_side は縦の補剛材の明るい列と右隣の暗い列（面との差）、flange は床の縁と床の下の桁（面との差）、lip は足元の細い縁
RELIEF = {"web": (2, 1), "rim": (5, 4), "under": -1, "foot": 0, "rib": 2, "rib_side": -1, "flange": 1, "lip": 0}
# 鉄橋のトラス桁と脚（objects/bridge/trestle）: 会社の色は付けず、暗い方から 7 段の鋼の灰にする。塗りの絵の明るさを STEEL_KEEP の割合で残す
STEEL_RAMP = ((52, 56, 60), (74, 79, 83), (97, 102, 106), (119, 124, 127), (141, 145, 147), (166, 169, 169), (182, 184, 183))
STEEL_KEEP = 0.25
# kind（高速の線路は "kind/slab"）ごとの塗り方。line = 線だけ。数 = 凹凸で、主桁の面がこの明るさ（R・G・B の平均）以上なら日の当たる側
DECK_STYLES = {"elevated": "line", "road_elevated": "line", "monorail_elevated": "line", "monorail_bridge": "line", "bridge": 95, "bridge/slab": 147}


def deck_style(kind, look=None):
    """way.json の kind と look の塗り方（DECK_STYLES）。塗らない kind は None。"""
    return DECK_STYLES.get(f"{kind}/{look}") or DECK_STYLES.get(kind)


def deck_parts(mask):
    """部品のマスクの絵（H×W×3）→ {部品: True の配列}。縁の混ざった画素は、濃さ（直線の明るさ）でいちばん近い色の部品にする。"""
    import numpy as np

    keys = list(DECK_PARTS)
    own = (mask.max(axis=2) >= 128) & (mask != np.array((231, 255, 255), mask.dtype)).any(axis=2)
    light = (mask[own] / 255.0) ** 2.2
    light /= light.max(axis=1, keepdims=True)
    near = ((light[:, None] - np.array(list(DECK_PARTS.values())) / 255.0) ** 2).sum(axis=2).argmin(axis=1)
    out = {}
    for n, key in enumerate(keys):
        out[key] = np.zeros(own.shape, bool)
        out[key][own] = near == n
    return out


def shifted(mask, n):
    """mask を n 画素下へ（負は上へ）ずらす。"""
    import numpy as np

    out = np.zeros_like(mask)
    if n > 0:
        out[n:] = mask[:-n]
    else:
        out[:n] = mask[-n:]
    return out


def wall_rims(rgb, wall, top, gap=4, far=20, dark=80, least=4):
    """壁の上の縁の画素（列ごとに、壁か壁の上の面が始まる画素）。物に隠れて切れただけの続きは除く: 上の gap 画素に壁があるか、上の far 画素に
    壁があって、すぐ上の 3 画素に暗い物（モノレールの電車線と金具）がある所。明るい物の下は、別の桁の下から出た壁なので残す。
    横に least 列に満たない切れ端も除く。"""
    import numpy as np

    own = wall | top
    rim = own & ~shifted(own, 1)
    above = np.zeros_like(own)
    for n in range(1, far + 1):
        above |= shifted(own, n)
        if n == gap:
            rim &= ~above
    shade = rgb.astype(float).mean(axis=2) < dark
    rim &= ~(above & (shifted(shade, 1) | shifted(shade, 2) | shifted(shade, 3)))
    width = np.zeros(rim.shape, int)
    for columns in (range(1, rim.shape[1]), range(rim.shape[1] - 2, -1, -1)):   # 左から・右から、上下 2 画素までのずれで続く列の数
        run = rim.astype(int)
        back = -1 if columns.step > 0 else 1
        for x in columns:
            before = np.pad(run[:, x + back], 2)
            run[:, x] += np.where(rim[:, x], np.maximum.reduce([before[k:len(before) - 4 + k] for k in range(5)]), 0)
        width += run
    return rim & (width - 1 >= least)


def paint_line(rgb, parts, step=None, width=None):
    """コンクリートの高架と橋: 壁の上の縁に細い線だけを引く。面は描いたまま。上の面は斜めの向きで 1 列おきに 1〜2 画素見え、線の太さが
    ばらついて見えるので、線のすぐ下に残る上の面の画素は、その下の横の面の色にする。
    画面で縦に走る斜めのコマは、床の端だけで壁の絵が無いので、線も無い。"""
    wall, top = parts["wall"], parts["top"]
    line = wall_rims(rgb, wall, top)
    for _ in range((LINE_WIDTH if width is None else width) - 1):
        line |= shifted(line, 1) & (wall | top)
    out = rgb.copy()
    for n in (2, 1):       # 線の下の 2 画素。下から直す
        left = line.copy()
        for k in range(n):
            left = shifted(left, 1) & ~line & top
        below = shifted(wall | top, -1) & left
        out[below] = one_below(out)[below]
    out[line] = PC1[LINE_STEP if step is None else step]
    return out


def one_below(a):
    """1 画素下の色の配列。"""
    import numpy as np

    return np.concatenate([a[1:], a[-1:]])


def ribs(light, lit):
    """列ごとの主桁の面の明るさ（面の無い列は nan）→ 縦の補剛材を置く列。元の絵の補剛材（影の側は明るい列、日の当たる側は右の暗い列）の
    位置から取り、1/2 の表示で消えないように偶数の列に寄せる（本体は 2×2 の左上の会社の色を拾う）。"""
    import numpy as np

    found = []
    size = len(light)
    at, best = None, 0
    for x in range(size + 1):
        value = 0
        if x < size and not np.isnan(light[x]):
            base = np.nanmedian(light[max(0, x - 12):x + 13])
            value = (base - light[x]) / base - 0.16 if lit else (light[x] - base) / base - 0.12
        if value > best:
            at, best = x, value
        elif at is not None and x - at > 4:
            found.append(at - 2 if lit else at)
            at, best = None, 0
    return [x - x % 2 for x in found if x >= 0]


def paint_relief(rgb, parts, lit_cut, size=512):
    """鋼の橋: 主桁（壁）の凹凸を段（RELIEF）で描き、床の縁・床の下の桁・足元の縁も段で塗る。升（size 四方）ごとに描く。"""
    import numpy as np
    import warnings

    out = rgb.copy()
    colors = np.array(PC1, rgb.dtype)
    gray = rgb.astype(float).mean(axis=2)
    r = RELIEF
    for y in range(0, rgb.shape[0], size):
        for x in range(0, rgb.shape[1], size):
            at = np.s_[y:y + size, x:x + size]
            own = parts["wall"][at] | parts["top"][at]
            flange, lip = parts["edge"][at], parts["lip"][at]
            if not (own | flange | lip).any():
                continue
            up, down = np.zeros(own.shape, int), np.zeros(own.shape, int)   # 列の中で、上の縁・下の縁から何画素目か
            for n in range(1, size):
                up[n] = np.where(own[n] & own[n - 1], up[n - 1] + 1, 0)
                down[size - 1 - n] = np.where(own[size - 1 - n] & own[size - n], down[size - n] + 1, 0)
            face = own & (up >= 4) & (down >= 2)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                light = np.nanmean(np.where(face, gray[at], np.nan), axis=0)
                lit = bool(np.nanmedian(light) >= lit_cut) if face.any() else False
            web = r["web"][0 if lit else 1]
            step = np.full(own.shape, -1)
            step[own] = web
            for c in ribs(light, lit):
                step[face[:, c], c] = web + r["rib"]
                if c + 1 < size:
                    step[face[:, c + 1], c + 1] = web + r["rib_side"]
            step[own & ((up == 2) | (up == 3))] = web + r["under"]
            step[own & (down <= 1)] = r["foot"]
            step[own & (up == 1)] = r["rim"][1]
            step[own & (up == 0)] = r["rim"][0]
            step[flange] = web + r["flange"]
            step[lip] = r["lip"]
            # 塗る面との境の画素に残る、鋼の青の混ざった色も、隣の段にする（ほかの会社でも青く残るため）
            pixel = rgb[at].astype(int)
            blue = (step < 0) & (pixel[..., 2] - pixel[..., 0] >= 12) & (pixel.max(axis=2) < 172)
            source = step.copy()
            for axis, n in ((0, 1), (0, -1), (1, 1), (1, -1)):
                near = np.roll(source, n, axis)
                take = blue & (step < 0) & (near >= 0)
                step[take] = near[take]
            step[blue & (step < 0)] = r["lip"]                # 坂の床の縁の、足元の細い線
            hit = step >= 0
            out[at][hit] = colors[step[hit]]
    return out


def paint_deck(rgb, mask, style, clear=(231, 255, 255)):
    """高架と橋のシート rgb に、部品のマスクの絵 mask と塗り方 style（deck_style）で会社の色を付ける。"""
    import numpy as np

    solid = (rgb != np.array(clear, rgb.dtype)).any(axis=2)
    parts = {key: part & solid for key, part in deck_parts(mask).items()}
    return paint_line(rgb, parts) if style == "line" else paint_relief(rgb, parts, style)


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
