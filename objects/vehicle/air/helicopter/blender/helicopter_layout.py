"""旅客ヘリの回転翼の置き方（#1081）。MIT License。モデル（helicopter.py。Blender の中）と描くスクリプト（render_helicopter.py。外）が読む。

位相は、羽根が尾の胴と 1 本の線に見えず、窓・会社の色・灯りをなるべく隠さない角を向きごとに選んだ（度。前が 0、右回り）。
"""
LENGTH = 13.2                      # 胴の長さ（m。helicopter.py の REAL_LENGTH_M と同じ）
MAST_A = 4.75                      # 主の回転翼の軸の、機首の先からの距離
MAST_Z = 4.26                      # 羽根の回る面の高さ
RADIUS = 7.0
BLADE_HALF = 0.3
HUB_R = 0.40                       # 羽根の付け根（内側は軸の絵が見える）
PHASES = {"s": 57, "w": 39, "sw": 60, "se": 36, "n": 51, "e": 33, "ne": 30, "nw": 54}
