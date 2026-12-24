"""貨物ドローンの回転翼の置き方（#1081）。MIT License。モデル（cargo_drone.py。Blender の中）と描くスクリプト（render_cargo_drone.py。外）が読む。

角度は度で、前が 0、右回り（上から見て）。腕は 45° おきで向きも 45° おきなので、回転翼の並びは画面の上ではどの向きでも同じになる。
"""
import math

LENGTH = 8.4                       # 差し渡し（m。実物の 2 倍。回転翼の端から端。cargo_drone.py の REAL_LENGTH_M と同じ）
ARM = 3.1                          # 胴の真ん中から回転翼の軸まで
RADIUS = 1.1                       # 回転翼の半径（ARM + RADIUS = LENGTH / 2）
ROTOR_Z = 5.22                     # 羽根の回る面の高さ
ANGLES = tuple(22.5 + 45 * k for k in range(8))   # 腕の向き。0・7 が前、3・4 が後ろ
BLADES = 2
BLADE_HALF = 0.17                  # 等倍で 1〜2px の太さ（ヘリの 0.3m だと固まりに見える）
# 向きごとの羽根の位相（8 つとも同じ）。どの向きでも画面では同じ傾きになり、隣の羽根・腕とつながらず、灯を隠さない角（地面の上で、画面の右から左回りに 30°）
PHASES = {"s": 15, "w": 105, "sw": 150, "se": 60, "n": 15, "e": 105, "ne": 150, "nw": 60}


def centre(k):
    """腕 k の回転翼の軸の (前, 右, 上)。"""
    t = math.radians(ANGLES[k])
    return ARM * math.cos(t), ARM * math.sin(t), ROTOR_Z
