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

# 地上の駅の、ホームを支える柱（a の位置・太さ。c は線路の側と外の側の 2 列）
COLUMN_A = tuple(round((a - 0.5) * TILE, 3) for a in (1 / 6, 0.5, 5 / 6))   # 8.8m ごと（隣のマスとの間も同じ。#850）
COLUMN_HALF = 0.015 * TILE        # 半分の太さ（約 0.4m）
COLUMN_C = (PLATFORM_C[0] + 0.02 * TILE, PLATFORM_C[0] + 0.05 * TILE), (PLATFORM_C[1] - 0.05 * TILE, PLATFORM_C[1] - 0.02 * TILE)

# 屋根（c = 0.74〜0.94）。沿う向きの長さと、柱・ベンチ・板・街灯・時計の a は、線路の旅客の駅（rail_stops/layout.py の TRAIN_*）と同じ（#850）
ROOF_C = (6.336, 11.616)
ROOF_Z = (PLATFORM_Z + 2.7, PLATFORM_Z + 3.0)

KERB_M = 0.3                      # ホームの外の縁（線路と反対の側）の幅と、ホームからの高さ
KERB_UP = 0.12

# 駅名の板（桁に平行）と街灯
SIGN_C = 11.98                    # 手前の向き。ホームの外の縁の上
SIGN_FAR_C = 6.05                 # 奥の向き。外の縁だと屋根に隠れるので、桁の側の屋根の縁の外
SIGN_TOP = PLATFORM_Z + 2.45      # 板の上端。屋根の縁の下
LAMP_C = 4.8                      # 街灯。外の側は屋根の縁との間が狭いので、桁の側（点字ブロックと屋根の間）。島式で隣のホームの街灯と離れる

# 高架の駅（#424）。ホームの四隅の脚が、タイルの両端の門（pak256_monorail_track_elev）の梁の上に立つ
LEG_M = 0.9                       # 脚の 1 辺（門の脚と同じ）
ELEV_HEIGHT_M = 10.78             # 高架の高さ（2 段）
GIRDER_BOTTOM_M = 8.40            # 桁の下面（地面から）
LEG_BOTTOM = GIRDER_BOTTOM_M - ELEV_HEIGHT_M   # 脚の下端（道の高さから。負）。桁の下面も同じ高さ
BEAM_W = 2.24                     # 桁の幅と上面（道の高さから）。infra/monorail/dims.json の monorail.beam_w・beam_top（検査が突き合わせる）
BEAM_TOP = 1.85
# 手前の角の脚の下端は、セル（256px）の下端を越える。越える分だけ絵を上へずらして描き、dat の画像の指定（yoff）で戻す（検査が値を確かめる）
ELEV_SHIFT = 12

# 地上の貨物の駅（#1114。絵だけで、表はまだ無い）。c は、桁の中心から置き場の側が正。奥の向きは c の符号を替える
CAR_HALF = 2.1                    # 列車の通る所の半幅と高さ（描いた車両。draw_monorail.py の WIDTH_M・HEIGHT_M × 倍率）。駅の物を入れない
CAR_TOP = 6.0
DECK_UNDER = 9.18                 # 上を通る線路と道路の高架の床の下面。駅の物の上端は、これより低くする（車庫と同じ。site/spec/canal-monorail-depot.md）
YARD_C = (2.95, T)                # 置き場の舗装
TRUCK_LANE = (3.75, 7.15)         # 荷の車の通る帯（白線の内）
STACK_C = 9.30                    # コンテナを置く列の中心
CRANE_A = 5.5                     # 門形のクレーンの中心（沿う向き）。升の境をまたがない
CRANE_LEG_C = (-3.75, 12.10)      # クレーンの脚とレールの中心（桁の向こう側・置き場の外側）
CRANE_LEG_HALF = 0.50             # 脚の台車の半幅（一番広い所）
GIRDER_Z = (7.50, 8.42)           # 主げたの下面・上面。積んだ列車（CAR_TOP）より高い
LIFT_Z = 1.95                     # つったコンテナの底。低くして、手前の向きで後ろの列車を隠しすぎない
FREIGHT_COLUMNS = (("near", "NS", True), ("near", "EW", True), ("near", "NS", False), ("near", "EW", False),
                   ("far", "NS", True), ("far", "EW", True), ("far", "NS", False), ("far", "EW", False))   # シートの列: (置き場の側, 桁の向き, クレーンがあるか)
