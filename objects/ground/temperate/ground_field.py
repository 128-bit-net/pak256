"""地面・水・川・壁の絵が使う、周期つきの面の部品（numpy と Pillow）。MIT License。

地面の模様は (128, 64) と (128, -64) のずれで一周する。この 2 つのずれを足し引きすると (256, 0) と (0, 128) になるので、
横 256・縦 128 の輪（トーラス）の上で作り、半分ずれた (128, 64) でも同じになるようにそろえれば、周期は必ず合う。
- 面は SS 倍の細かさ（4 倍）で作り、箱で縮める。輪の上の計算だけなので、縮めても周期は崩れない。
- 横の 1px を長さの単位にした地面の座標: p = 画面の右、q = 画面の手前（画面の縦 1px = 2）、z = 上。
- 光と視点は tools/blender/common.py と同じ向き（太陽は画面の左、高さ 40 度。見下ろす角は 30 度）。
"""
import functools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
from specialcolors import SPECIAL  # noqa: E402

W, H, SS = 256, 128, 4
SUN = np.array((-0.766, 0.0, 0.643))     # 面から太陽へ (p, q, z)
VIEW = np.array((0.0, 0.866, 0.5))       # 面から目へ
SPECIALS = np.array(sorted(SPECIAL))


def grid(ss=SS):
    """細かい画素の中心の画面の座標 (x, y)。"""
    y, x = np.mgrid[0:H * ss, 0:W * ss]
    return (x + 0.5) / ss, (y + 0.5) / ss


def lattice(x, y):
    """画面の座標 → 斜め格子の座標 (a, b)。a・b とも 1 で一周（a は画面の右下、b は右上へ進む）。"""
    return (x + 2 * y) / 256.0, (x - 2 * y) / 256.0


def symmetric(f):
    """(128, 64) ずらしても同じになるようにする（乱数の面だけに使う）。"""
    return (f + np.roll(f, (f.shape[0] // 2, f.shape[1] // 2), (0, 1))) / np.sqrt(2)


def freq(shape):
    """輪の上の周波数。(横の周波数, 手前への周波数)。単位は 1 / 横の px（地面の上の長さ）。"""
    ss = shape[1] // W
    fx = np.fft.fftfreq(shape[1], 1 / ss)[None, :]
    fy = np.fft.fftfreq(shape[0], 1 / ss)[:, None]
    return fx, fy / 2


def band(seed, lo, hi, ss=SS, angle=None, stretch=1.0, tilt=0.0):
    """波長 lo〜hi（横の px）の雑音。平均 0・標準偏差 1。angle（度。p から q へ）の向きに stretch 倍だけ伸ばす。
    tilt は長い波ほど強くする指数。"""
    rng = np.random.default_rng(seed)
    white = np.fft.fft2(symmetric(rng.standard_normal((H * ss, W * ss))))
    fp, fq = freq(white.shape)
    if angle is not None:
        c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        fp, fq = (fp * c + fq * s) * stretch, (-fp * s + fq * c)
    k = np.hypot(fp, fq)
    k[0, 0] = 1e-9
    gain = np.exp(-(k * lo) ** 4 * 0.5) * (1 - np.exp(-(k * hi) ** 4)) * k ** -tilt
    gain[0, 0] = 0
    f = np.fft.ifft2(white * gain).real
    return f / f.std()


def flatten(rgb, cutoff=40.0, keep=0.25):
    """波長が cutoff（横の px）より長いむらを keep 倍に弱める。タイルごとに同じ染みが並んで見えるのを抑える。"""
    fp, fq = freq(rgb.shape)
    k = np.hypot(fp, fq)
    k[0, 0] = 1e9                         # 平均の色は変えない
    gain = keep + (1 - keep) * (1 - np.exp(-(k * cutoff) ** 4))
    return np.stack([np.fft.ifft2(np.fft.fft2(rgb[..., i]) * gain).real for i in range(3)], -1)


def even(rgb, radius=14.0, amount=0.8):
    """明暗の強い所と弱い所をならす。1 か所だけ目立つ波や粒があると、タイルごとに並んで見えるため。"""
    fp, fq = freq(rgb.shape)
    blur = np.exp(-2 * (np.pi * radius * np.hypot(fp, fq)) ** 2)
    mean = rgb.mean((0, 1))
    d = rgb - mean
    v = d.mean(-1)
    local = np.sqrt(np.clip(np.fft.ifft2(np.fft.fft2(v * v) * blur).real, 1e-6, None))
    return mean + d * ((v.std() / local) ** amount)[..., None]


def slopes(h):
    """高さ h（横の px が単位）の、p と q の傾き。"""
    ss = h.shape[1] // W
    hp = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * ss / 2
    hq = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * ss / 4
    return hp, hq


def lit(h, ambient=0.42, shadow=True, soft=1.0):
    """高さ h の面の明るさ（平らな所が 1）。太陽の向きの陰と、左から落ちる影。"""
    hp, hq = slopes(h)
    ndl = (-hp * SUN[0] - hq * SUN[1] + SUN[2]) / np.sqrt(1 + hp ** 2 + hq ** 2)
    sun = np.clip(ndl, 0, None) / SUN[2]
    if shadow:
        ss = h.shape[1] // W
        tan = SUN[2] / -SUN[0]
        over = np.full(h.shape, -9.0)
        for i in range(1, int(max(2, (h.max() - h.min()) / tan * ss)) + 1):
            over = np.maximum(over, np.roll(h, i, 1) - h - i / ss * tan)
        sun = sun * (1 - np.clip(over / soft + 0.5, 0, 1))
    sky = 1 / np.sqrt(1 + hp ** 2 + hq ** 2)
    return ambient * sky + (1 - ambient) * sun


def seen(h, *layers):
    """盛り上がった面を、見下ろす角 30 度の目で見た絵にする（手前の株や石が、奥の地面を隠す）。
    画面の画素ごとに、手前から視線をたどって、始めに当たる面の点を引く。layers は h と同じ大きさの面（色は最後の軸）。"""
    ss = h.shape[1] // W
    z = h - h.min()
    rows, cols = np.arange(h.shape[0])[:, None], np.arange(h.shape[1])[None, :]
    lift = z * VIEW[1] * ss                      # 高さが画面の上へずらす細かい画素
    hit = np.zeros(h.shape, int)
    found = np.zeros(h.shape, bool)
    for k in range(int(np.ceil(lift.max())), -1, -1):   # 手前の点ほど、画面の下の行にある
        ok = ~found & (np.roll(lift, -k, 0) >= k)
        hit[ok] = k
        found |= ok
    src = (rows + hit) % h.shape[0]
    return [f[src, cols] for f in layers]


def scatter(count, seed, tries=10):
    """斜め格子の 1 周の正方形（1 辺 181px）に、count 個の点を散らす。どの点も、先に置いた点から一番離れた候補を選ぶので、
    升目に並ばず、固まりや大きな空きもできない。(a, b) の並び（0〜1）を返す。"""
    rng = np.random.default_rng(seed)
    pts = rng.random((1, 2))
    while len(pts) < count:
        c = rng.random((tries, 2))
        d = np.abs(c[:, None] - pts[None])
        d = np.minimum(d, 1 - d)
        pts = np.concatenate([pts, c[np.argmax((d ** 2).sum(-1).min(1))][None]])
    return pts


def cells(count, seed):
    """count 個の点を散らし、画素ごとに近い点を探す（細胞雑音）。count は 21 以上（少ないと 1 つの点の箱が輪より広くなり、同じ画素が 2 回入る）。
    (最も近い点までの距離, 2 番目までの距離, 最も近い点の番号, その点からの p, q)。長さは横の px。"""
    shape = (H * SS, W * SS)
    size = shape[0] * shape[1]                    # 面は 1 次元で持ち、書き換わる画素だけを触る（箱の全部を読み書きすると約 3 倍かかる）
    d1, d2 = np.full(size, 1e9), np.full(size, 1e9)
    index, dp, dq = np.zeros(size, int), np.zeros(size), np.zeros(size)
    reach = 3.2 * W / np.sqrt(2 * count)          # 点の間の平均の 3 倍あまり。この外の点は、近い 2 つに入らない
    assert 2 * reach < W                          # 箱の添字が重なると、まとめて書き込めない
    for i, (a, b) in enumerate(scatter(count, seed)):
        for turn in (0, 1):                       # 輪の中には、同じ点が (128, 64) ずれて 2 回出る
            p, q = 128 * (a + turn + b), 128 * (a + turn - b)
            cx, cy = np.arange(int((p - reach) * SS), int((p + reach) * SS)), np.arange(int((q - reach) / 2 * SS), int((q + reach) / 2 * SS))
            box = ((cy % shape[0])[:, None] * shape[1] + cx % shape[1]).ravel()
            x, y = (cx + 0.5) / SS - p, 2 * (cy + 0.5) / SS - q
            d = np.hypot(x[None, :], y[:, None]).ravel()
            near = np.flatnonzero(d < d2.take(box))           # 2 番目までに入る画素
            at, d = box.take(near), d.take(near)
            old = d1.take(at)
            new = d < old
            d2[at] = np.where(new, old, d)
            at, near = at[new], near[new]                     # 最も近くなる画素
            d1[at] = d[new]
            index[at] = i
            row, col = np.divmod(near, len(cx))
            dp[at], dq[at] = x.take(col), y.take(row)
    return tuple(f.reshape(shape) for f in (d1, d2, index, dp, dq))


def mix(c0, c1, t):
    t = np.clip(t, 0, 1)[..., None]
    return np.asarray(c0, float) * (1 - t) + np.asarray(c1, float) * t


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def shrink(f, ss=SS):
    s = f.shape
    return f.reshape(s[0] // ss, ss, s[1] // ss, ss, *s[2:]).mean((1, 3))


def match_mean(rgb, target):
    return rgb * (np.asarray(target, float) / rgb.reshape(-1, 3).mean(0))


def avoid_special(rgb8):
    """会社の色・光る色・透明色に完全に一致した画素の青を 1 ずらす（tools/specialcolors.py の safe と同じ）。"""
    v = rgb8.astype(np.int64)
    hit = np.isin(v[..., 0] << 16 | v[..., 1] << 8 | v[..., 2], SPECIALS)
    v[..., 2] = np.where(hit, np.where(v[..., 2] < 255, v[..., 2] + 1, 254), v[..., 2])
    return v.astype(np.uint8)


@functools.lru_cache(maxsize=None)
def dither_mask(seed=905):
    """0〜1 の、細かい所だけでばらつく並び（周期つき）。ゲームは 1 色 5 ビットなので、ゆるい色の変化が段の縞になるのを散らす。"""
    m = band(seed, 0.4, 2.6, ss=1)[:H // 2]          # 残りの半分は (128, 64) ずらした同じ物
    order = np.empty(m.size)
    order[np.argsort(m, axis=None, kind="stable")] = np.arange(m.size)
    half = (order.reshape(m.shape) + 0.5) / m.size
    return np.concatenate([half, np.roll(half, W // 2, 1)], 0)


def to_bytes(rgb, mask):
    """色（0〜255 の小数）を、点の並び mask（0〜1）で散らしてから整数にする。"""
    return avoid_special(np.clip(np.round(rgb + (mask[..., None] - 0.5) * 8), 0, 255).astype(np.uint8))


def finish(rgb):
    """輪の色（H×W×3、0〜255）を整数にする。周期の丸めの差が出ないように、半分の輪から残りを写す
    （rgb そのものが周期かは tools/test_ground.py が見る）。"""
    v = to_bytes(rgb, dither_mask())
    v[H // 2:] = np.roll(v[:H // 2], W // 2, 1)
    return v


def square(torus):
    """輪（128 行）を、本体が読む 256×256 の模様にする。"""
    return np.concatenate([torus, torus], 0)
