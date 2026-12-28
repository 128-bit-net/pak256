"""地面に落ちる影を、半透明の黒の画素にする部品（街の建物・木・舗装の無い駅の待合。#1010・#1489）。MIT License。

Blender の外で動く（numpy・Pillow）。決まりは docs/blender-art.md の「地面の影」。
- 影は黒 (0, 0, 0) の半透明。本体は下の地面に掛け算で重ねるので、草の模様が残り、夜も雪も地面なりに暗くなる（display/simgraph16.cc）。
- 濃さ（0〜1）は CAP まで。根元の細い濃い影は、縮小で区画の全部がその 1 画素になり、黒い点に見えるため。
- 建物の影は升の菱形の中だけに描き、升の端の FADE m でなだらかに消す。隣の升の道・線路・建物に重ならない。
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lights import alpha_of, fast_path  # noqa: E402

CAP = 0.42            # 影の濃さの上限
KNEE = 0.32           # ここから先を、CAP までなだらかに抑える
FADE = 1.8            # 建物の影を升の端で消す幅（m）
FAINT = (0.03, 0.10)  # これより薄い陰（建物から離れた所の、空の光の減り）は消す。残すと升の菱形が見える
CELL, ORIGIN_Y = 256, 192
TILE_M = 26.4
PXM = CELL / (2 * TILE_M)   # ゲームの x・y の 1m の、画面の横の px


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def alpha(w):
    """影の濃さ（0〜1 の配列）→ PNG の α。本体の重みは (段 + 1) / 32。下位ビットを捨てる速い経路の段は、隣の近い方の段にする。"""
    table = [0]
    for n in range(1, 32):
        table.append(alpha_of(n - 1))
    n = np.rint(np.asarray(w) * 32).astype(int).clip(0, 31)
    for k in range(1, 32):
        if fast_path(k - 1):
            at = n == k
            n = np.where(at, np.where(np.asarray(w) * 32 >= k, min(k + 1, 31), k - 1), n)
    return np.asarray(table, np.uint8)[n]


MAX_ALPHA = int(alpha(CAP))


def picture(w):
    """影の濃さの配列 → 半透明の黒の RGBA の絵。"""
    out = np.zeros((*np.shape(w), 4), np.uint8)
    out[..., 3] = alpha(w)
    return Image.fromarray(out)


def edge_distance():
    """セルの画素ごとの、升の端までの距離（m。升の外は負）。"""
    x, y = np.meshgrid(np.arange(CELL) + 0.5 - CELL / 2, np.arange(CELL) + 0.5 - ORIGIN_Y)
    gx, gy = (x / PXM + 2 * y / PXM) / 2, (2 * y / PXM - x / PXM) / 2
    return TILE_M / 2 - np.maximum(abs(gx), abs(gy))


def _luminance(path):
    small = Image.open(path).convert("RGB")
    return np.asarray(small.reduce(small.width // CELL).convert("L"), float)


def _blur(a, sigma=1.6):
    k = np.exp(-0.5 * (np.arange(-5, 6) / sigma) ** 2)
    for axis in (0, 1):
        a = np.apply_along_axis(np.convolve, axis, a, k / k.sum(), "same")
    return a


def _even(w):
    """描画の細かなむらをならす。むらが残ると、α の段の境目が点々になる。建物の底（真っ黒）は、まわりへにじまないよう平均に入れない。"""
    use = (w < 0.9).astype(float)
    return np.where(use > 0, _blur(w * use) / np.maximum(_blur(use), 1e-6), w)


def from_renders(ref_path, shadow_path):
    """何も無い地面の絵と、影だけを落とした同じ地面の絵の明るさの比から、影の濃さの配列（升の中だけ）を出す。"""
    ref = _luminance(ref_path)
    w = _even(np.where(ref > 1, 1 - _luminance(shadow_path) / np.maximum(ref, 1), 0).clip(0, 1))
    w = w * smooth((w - FAINT[0]) / (FAINT[1] - FAINT[0]))
    w = w * smooth(edge_distance() / FADE)
    return np.where(w > KNEE, KNEE + (CAP - KNEE) * np.tanh((w - KNEE) / (CAP - KNEE)), w)


def ellipse(cx, cy, rx, peak):
    """地面の上の円（画面で 2:1 の楕円）の影の濃さ。中は一様で、縁の 55% でなだらかに消える。"""
    x, y = np.meshgrid(np.arange(CELL) + 0.5, np.arange(CELL) + 0.5)
    return peak * smooth((1 - np.hypot((x - cx) / rx, (y - cy) / (rx / 2))) / 0.55)


def under(ground, art):
    """ground（RGBA）の上に art（RGBA。不透明か透明）を重ねた絵を返す。art の見える画素はそのまま残る。"""
    out = ground.copy()
    out.paste(art, (0, 0), art.getchannel("A").point(lambda a: 255 if a else 0))
    return out


def in_tile(img):
    """升の菱形の外の画素を透明にした RGBA を返す。"""
    a = np.array(img.convert("RGBA"))
    a[edge_distance() < 0] = 0
    return Image.fromarray(a)


def bottom_edge():
    """升の下の 2 辺で、in_tile の菱形が 1 画素おきに空ける画素（128 個）のマスク。
    地面と歩道の絵は、下の辺をこの画素まで塗り、代わりに上の辺を 1 画素おきに空ける。空けたままだと、隣の歩道との間に芝が点線で見える。"""
    x, y = np.meshgrid(np.arange(CELL), np.arange(CELL))
    return (y - ORIGIN_Y == np.minimum(x, CELL - 1 - x) // 2) & (edge_distance() < 0)


def edge_gaps(img):
    """下の辺の空いた画素のうち、升の内側の隣（上と横）が両方とも不透明な所のマスク。升の端まで塗った舗装の、点線に見えるすき間。"""
    solid = np.asarray(img.convert("RGBA"))[..., 3] == 255
    beside = solid[:, np.arange(CELL) ^ 1]
    return bottom_edge() & ~solid & np.roll(solid, 1, axis=0) & beside


def fill_edge(img):
    """edge_gaps の画素を、すぐ上の画素の色で塗った RGBA を返す。"""
    a, gaps = np.array(img.convert("RGBA")), edge_gaps(img)
    a[gaps] = np.roll(a, 1, axis=0)[gaps]
    return Image.fromarray(a)


TREE_PEAK, TREE_CORE, TREE_BARE = 0.25, 0.20, 0.55


def tree(crown_px, base, bare=False):
    """木の根元の影の濃さの配列。crown_px は樹冠の幅（px。育ちに比例）、base は根元の (x, y)。
    太陽は左上なので、樹冠の影を少し右へずらした楕円と、幹の際の小さい楕円を重ねる。bare: 葉を落とした木は薄くする。"""
    r = crown_px / 2
    crown = ellipse(base[0] + 0.32 * r, base[1] - 0.5, 0.72 * r + 2, TREE_PEAK * (TREE_BARE if bare else 1))
    foot = ellipse(base[0] + 0.04 * r + 1, base[1] - 0.5, 0.22 * r + 3, TREE_CORE)
    return 1 - (1 - crown) * (1 - foot)

