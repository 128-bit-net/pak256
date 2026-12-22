"""線路の駅の寸法（docs/stations.md・#847）。MIT License。bpy も Pillow も読み込まない。Blender のモデル（blender/）と検査が読む。

単位はメートル。a は線路に沿う向き、c は線路に直交する向き（どちらもタイルの中心から。c は線路の手前の側が正）、z は高さ。
大きさと位置は draw_stops.py の箱（c = 0.5 + m / 26.4）と同じ。奥の向き（8〜15）は、c の符号を替える。
"""
TILE = 26.4
T = TILE / 2                     # タイルの半分

# ---- ホーム（draw_stops.py の platform・RAIL_NEAR・PLATFORM_Z） ----
PLATFORM_Z = 0.9                 # ホームの高さ
PLATFORM_C = (2.1, T)            # 線路の側の端（c = 0.58）からタイルの端まで
END_A = 1.32                     # 連なりの端で、ホームを手前で止める長さ（0.05 タイル）
END_UP = 0.2                     # 連なりの端の縁を、ホームより上げる高さ

# ---- 屋根（draw_stops.py の station_front。c = 0.68〜0.88・a = 0.12〜0.88） ----
ROOF_C = (4.75, 10.03)
ROOF_A = 10.0                    # 沿う向きの半長
ROOF_Z = (3.6, 3.9)              # 屋根の板の下面・上面

# ---- 駅名の板（draw_stops.py の標識。a = 0.04・c = 0.84） ----
SIGN_A = -12.1
SIGN_C = 8.98
SIGN_TOP = PLATFORM_Z + 3.2      # 板の上端
