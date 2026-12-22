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

# ---- 貨物の駅（draw_stops.py の freight_front） ----
HOUSE_A = (-9.5, 2.11)           # 倉庫（屋根の縁まで）。a = 0.14〜0.58・c = 0.70〜0.86
HOUSE_C = (5.28, 9.5)
HOUSE_Z = (3.8, PLATFORM_Z + 3.2)   # 倉庫の屋根の板の下面・上面
LOAD_A = (4.22, 8.98)            # 荷。a = 0.66〜0.84・c = 0.72〜0.84
LOAD_C = (5.81, 8.98)
LOAD_H = 1.0                     # 荷の高さの上限
FREIGHT_SIGN_C = 8.45            # 駅名の板。c = 0.82

# ---- 高架の駅（draw_stops.py の ELEV_NEAR・ELEV_FLOOR_Z・elev_*）。全部の物が欄干の内側（c ≦ 6.2m）に収まる ----
ELEV_FLOOR_Z = -0.6              # 高架の床の上面（ホームの下面）
ELEV_WALL = 6.3                  # 高架の欄干（infra/rail/dims.json の wall.u）。高架の駅の物はこの内側に置く
ELEV_PLATFORM_C = (2.1, 6.2)     # c = 0.58〜0.735
ELEV_ROOF_C = (3.17, 6.2)        # c = 0.62〜0.735
ELEV_HOUSE_C = (3.17, 5.81)      # c = 0.62〜0.72
ELEV_LOAD_C = (3.43, 5.54)       # c = 0.63〜0.71
ELEV_SIGN_C = 5.0                # 板の幅 2.3m が 6.2m に収まるよう、今の標識（5.28）より線路の側へ寄せる
ELEV_SIGN_HALF = 1.15
