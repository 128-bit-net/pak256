"""モノレールの駅の寸法（docs/stations.md の「モノレールの駅」・#848）。MIT License。bpy も Pillow も読み込まない。Blender のモデル（blender/）と draw_stops.py と検査が読む。

単位はメートル。a は桁に沿う向き、c は桁に直交する向き（どちらもタイルの中心から。c は手前の側が正）、z は道の高さから。
奥の向き（8〜15）は、c の符号を替える。位置と大きさは、前の簡単な絵（箱を数式で描いた物。#156・#424）と同じ。
"""
TILE = 26.4
T = TILE / 2

# ホームの上面の高さ。車両の床（draw_monorail.py の FLOOR_M 2.0 × 高さの倍率 1.2）に合わせる
PLATFORM_Z = 2.4
DECK_M = 0.4                      # ホームの床板の厚み
NEAR = (0.62, 0.96)               # ホームの c の範囲（タイルの割合。0.5 が中心）。車両の車体は 0.42〜0.58
PLATFORM_C = (round((NEAR[0] - 0.5) * TILE, 3), round((NEAR[1] - 0.5) * TILE, 3))   # 3.168〜12.144
END_A = 0.05 * TILE               # 連なりの端で、ホームを手前で止める長さ
END_UP = 0.2                      # 連なりの端の縁を、ホームより上げる高さ

# 地上の駅の、ホームを支える柱（a の位置・太さ。c は線路の側と外の側の 2 列）
COLUMN_A = tuple(round((a - 0.5) * TILE, 3) for a in (0.08, 0.5, 0.92))
COLUMN_HALF = 0.015 * TILE        # 半分の太さ（約 0.4m）
COLUMN_C = (PLATFORM_C[0] + 0.02 * TILE, PLATFORM_C[0] + 0.05 * TILE), (PLATFORM_C[1] - 0.05 * TILE, PLATFORM_C[1] - 0.02 * TILE)

# 屋根（c = 0.74〜0.94、a = 0.12〜0.88）
ROOF_C = (6.336, 11.616)
ROOF_A = 10.0
ROOF_Z = (PLATFORM_Z + 2.7, PLATFORM_Z + 3.0)

# 駅名の板（a = 0.04）
SIGN_A = -12.1
SIGN_TOP = PLATFORM_Z + 3.2

# 高架の駅（#424）。ホームの四隅の脚が、タイルの両端の門（pak256_monorail_track_elev）の梁の上に立つ
LEG_M = 0.9                       # 脚の 1 辺（門の脚と同じ）
ELEV_HEIGHT_M = 10.78             # 高架の高さ（2 段）
GIRDER_BOTTOM_M = 8.40            # 桁の下面（地面から）
LEG_BOTTOM = GIRDER_BOTTOM_M - ELEV_HEIGHT_M   # 脚の下端（道の高さから。負）
LEG_TOP = PLATFORM_Z
# 手前の角の脚の下端は、セル（256px）の下端を越える。越える分だけ絵を上へずらして描き、dat の画像の指定（yoff）で戻す（検査が値を確かめる）
ELEV_SHIFT = 12
