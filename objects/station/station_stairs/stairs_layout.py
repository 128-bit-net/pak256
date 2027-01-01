"""高架の駅の階段と入口（付属の建物。1×1。#1693）の寸法。MIT License。bpy も Pillow も読み込まない。Blender のモデル（blender/）と描くスクリプトが読む。

長さはメートル。座標は駅舎（station_houses/house_layout.py）と同じ: x = 線路に沿う向き、y = 線路から離れる向き（-y の辺が駅に接する）、z = 地面から。階段の升の中心が原点。
向き 0〜3 = 駅が北・西・南・東。向き k は (x, y) → (y, -x) を k 回。
"""
TILE = 26.4
T = TILE / 2
LAYOUTS = 4
SEASONS = ("summer", "snow")     # 表の季節 0・1

# 名前 → モデル（blender/<model>.py）と、床の高さの種類（下の RAILS）
STAIRS = {
    "station_stairs": dict(model="stairs_roof", rail="std"),
    "monorail_station_stairs": dict(model="stairs_roof", rail="mono"),
    "station_stairs_old": dict(model="stairs_brick", rail="std"),
}

# 駅の種類ごとの、渡りの床の上面と、通路の終わりの y。車両は通らないが、駅の升では欄干・ホームの縁より内側に入れない
RAILS = {
    "std": dict(floor=11.68, end=-(TILE - 6.6)),       # 標準軌: 高架 10.78 + ホーム 0.9。欄干の外側（駅の中心から 6.6m）
    "mono": dict(floor=13.18, end=-(T + 1.06)),        # モノレール: 高架 10.78 + ホーム 2.4。ホームの外の縁
}

FOOT_X, TOP_X = -11.4, 3.3       # 階段の上り口と、踊り場の手前の端
STAIR_Y = (-12.1, -9.5)          # 階段の幅
MID = 1.1                        # 途中の踊り場の長さ
RISE = 0.53                      # 1 段の高さの目安。実物の 3 段を 1 段にまとめる（等倍で 1 段が約 3px。実物の段は 1px で、読めない）

WALK_X = (3.3, 5.9)              # 渡りの通路の床（x の範囲）。踊り場も同じ
LAND_Y = (-12.3, -9.3)           # 踊り場
ROOF_OUT = 0.35                  # 通路の屋根の出。画面の右端は、向き 0 で 128 + 128 * (5.9 + 0.35 + 19.8) / 26.4 = 254.3px（セルの中）
HEAD = 2.65                      # 床から屋根の下面まで


def steps(floor):
    """階段の段 [(x0, x1, 上面の z)] と、途中の踊り場 (x0, x1, z)。最後の 1 段は踊り場の床に上がる段なので、並びに入れない。"""
    n = round(floor / RISE)
    rise, run = floor / n, (TOP_X - FOOT_X - MID) / (n - 1)
    half = n // 2
    out, x = [], FOOT_X
    for i in range(1, n):
        w = run + (MID if i == half else 0)
        out.append((x, x + w, rise * i))
        x += w
    return out, out[half - 1]


def slope(floor):
    """段の鼻を結ぶ線 [(x, z)]（上り口・途中の踊り場の両端・上の踊り場）。手すりと屋根が沿う。"""
    st, (m0, m1, mz) = steps(floor)
    rise = st[0][2]
    return [(FOOT_X, rise), (m0, mz), (m1 - (st[0][1] - st[0][0]), mz), (TOP_X, floor)]
