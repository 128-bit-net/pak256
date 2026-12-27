"""トンネルの口の上の、土の盛り上がりの形（#1357 の案 A・C）。numpy だけ（Blender の中からも外からも読む）。MIT License。

長さは描く単位（1 = 2.64m、升の 1 辺 = 10）。s は口の面から奥へ（0〜10）、t は横（−5〜5）。坂の面は s = 0 で高さ 0、s = 10 で TOP。
むら（field）は升の 1 辺を周期にするので、並べた口の境で切れない。
"""
import numpy as np

TILE = 10.0
TOP = 4.0826  # 2 段の高さ（sheetlib の 2 × H）
WING = 2.55   # 案 C の正面の壁の、上の縁が下がり始める所（中心から）
WING_END = 0.46  # 案 C の壁の端の高さ（TOP に対する割合）
SHIFT = 20.0  # 座標の絵に足してある数（負の色は 0 に切られるため）
BEYOND = 9.0  # 隣に坑口のある側で、境の向こうの続きを置く所（中心から）
DEEP = 0.42   # 笠石の奥行き（置き場の絵と同じ）


def field(x, y, cells, seed):
    """升の 1 辺を cells 個に割った、なめらかなむら（0〜1）。ami_way_portal_look.field と同じ"""
    grid = np.random.default_rng(seed).random((cells, cells))
    u, v = (np.asarray(x) / TILE + 0.5) * cells, (np.asarray(y) / TILE + 0.5) * cells
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    f, g = u - i, v - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    at = lambda a, b: grid[a % cells, b % cells]
    return (at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g


def ease(v, lo, hi):
    k = np.clip((np.asarray(v, float) - lo) / (hi - lo), 0, 1)
    return k * k * (3 - 2 * k)


def ragged(x, y):
    """縁を不ぞろいにするむら（−1〜1）。大きい出入りに、草の葉先の細かさを足す"""
    return 2 * (0.42 * field(x, y, 9, 71) + 0.33 * field(x, y, 23, 72) + 0.25 * field(x, y, 61, 73)) - 1


def slope(s):
    return TOP * np.asarray(s) / TILE


def wall_top(t, opened=()):
    """案 C の正面の壁の上の縁の高さ。隣に坑口のある側は下げない"""
    t = np.asarray(t, float)
    k = np.ones_like(t)
    for u in (1, -1):
        if u not in opened:
            k = np.minimum(k, 1 - (1 - WING_END) * np.clip((t * u - WING) / (TILE / 2 - WING), 0, 1))
    return TOP * k


def mound(s, t, x, y, opened=()):
    """案 C の土の (高さ, 坂の面からの高さ)。中ほどは壁の上と同じ高さで、両脇は坂の面へ落ちる。奥は坂の面（と上の平地）につながる"""
    s, t = np.asarray(s, float), np.asarray(t, float)
    bend = 0.75 * (field(x, y, 5, 81) - 0.5) + 0.45 * (field(x, y, 11, 82) - 0.5)
    k, back = np.ones_like(t), np.ones_like(t)
    for u in (1, -1):
        if u not in opened:
            k = k * (1 - ease(t * u + bend, 1.75, 5.15))
            back = back * (1 - ease(t * u, 4.5, 4.95))
    crown = TOP - 0.02 - (0.08 + 0.24 * field(x, y, 7, 83)) * ease(s, 0.6, 2.4) * (1 - ease(s, 7.0, 9.6))
    base = slope(s)
    above = (crown - base) * k
    wall = wall_top(t, opened) - base
    # 壁のすぐ後ろは、壁の上の縁に沿って盛る（笠石を半分埋め、袖の裏も埋める）
    near = np.maximum(np.minimum(above, wall + 0.02), (wall - 0.30) * back)
    mix = ease(s, 0.5, 2.1)
    above = near * (1 - mix) + above * mix
    return base + above, above


def cap(s, t, x, y, opened=(), front=True, sides=(1, -1)):
    """案 A の土の高さ: 箱の上の面のまま、画面の手前を向く縁だけを丸く落とす。front は正面、sides は側面の、手前を向く縁"""
    edge = np.asarray(s, float) if front else np.full_like(np.asarray(s, float), 9.0)
    for u in sides:
        if u not in opened:
            edge = np.minimum(edge, TILE / 2 - t * u)
    bump = 0.09 * (field(x, y, 9, 84) - 0.5) + 0.05 * (field(x, y, 21, 85) - 0.5)
    return TOP - 0.06 + bump * (1 - ease(s, 8.6, 10)) - 0.55 * (1 - ease(edge, -0.05, 0.75)) ** 2
