"""垂直離着陸の旅客機（#1814 の見本の案 A・案 B）の回転翼の置き方。MIT License。モデル（Blender の中）と描くスクリプト（外）が読む。

座標は機体の座標（m）: 前・右・上。位相は度で、前が 0、右回り（上から見て）。
"""
import math

LENGTH = 11.0          # 胴の長さ（案 A・案 B とも）
RADIUS = 1.95          # 回転翼の半径（rotor_blades.SMALL_RADIUS より小さいので、羽根の幅の下限は 0.1m）
BLADES, BLADE_HALF, HUB_R = 3, 0.25, 0.2
# 案 A: 翼の端の 2 基と、尾の端の 2 基
TILT_A = ((1.9, 5.05, 3.62), (-4.35, 3.15, 4.12))                       # (前, 横の大きさ, 高さ)。差し渡し 2 × (5.05 + 1.95) = 14.0m
CENTRES_A = tuple((x, s * y, z) for x, y, z in TILT_A for s in (-1, 1))
# 案 B: 客室のまわりの 6 基（前から 30° ずらした 60° おき）
HUB_X, ARM, ROTOR_Z = 0.9, 5.05, 3.88
ANGLES_B = tuple(30 + 60 * k for k in range(6))
CENTRES_B = tuple((HUB_X + ARM * math.cos(math.radians(t)), ARM * math.sin(math.radians(t)), ROTOR_Z) for t in ANGLES_B)
_ORDER = ("s", "sw", "w", "nw", "n", "ne", "e", "se")                   # 右回り（45° ずつ）


def phase(direction, k):
    """羽根の位相。どの向きでも画面の上の傾きが同じになるように、機首の向きの分を引く。隣どうしは 60° ずらす。
    45 は、羽根の 1 枚が画面の横を向く角（15 だと 1 枚が画面の縦を向き、筒の上の棒に見えた）"""
    return 45 - 45 * _ORDER.index(direction) + 60 * (k % 2)
