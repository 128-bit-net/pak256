"""大型の貨物ドローンの回転翼の置き方（#1169）。MIT License。モデル（cargo_drone_heavy.py。Blender の中）と描くスクリプト（外）が読む。

角度は度で、前が 0、右回り（上から見て）。腕は 60° おきの 6 本。
"""
import math

LENGTH = 11.1                      # 差し渡し（m。回転翼の端から端。2 × (ARM + RADIUS)）
ARM = 3.7                          # 胴の真ん中から回転翼の軸まで
RADIUS = 1.85                      # 回転翼の半径
ROTOR_Z = 4.45                     # 羽根の回る面の高さ
ANGLES = (30, 90, 150, 210, 270, 330)
BLADES = 3                         # 2 枚だと、向きによって 1 本の細い棒に見える
BLADE_HALF = 0.22
# 向きごとの羽根の位相（6 つとも同じ）。どの向きでも画面で同じ傾きになる角
PHASES = {"s": 15, "w": 105, "sw": 150, "se": 60, "n": 15, "e": 105, "ne": 150, "nw": 60}


def centre(k):
    """腕 k の回転翼の軸の (前, 右, 上)。"""
    t = math.radians(ANGLES[k])
    return ARM * math.cos(t), ARM * math.sin(t), ROTOR_Z
