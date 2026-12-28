"""駅舎（付属の建物）の寸法と向きの値（docs/stations.md・#1086）。MIT License。bpy も Pillow も読み込まない。表を書く draw_houses.py・Blender のモデル（blender/）・検査が読む。

長さはメートル。駅舎の座標は x = 線路に沿う向き、y = 線路から離れる向き（-y の辺が線路の駅に接し、+y が駅前）、z = 上。敷地の中心が原点。
線路の側の床と庇の高さは、線路の駅（rail_stops/layout.py の PLATFORM_Z・ROOF_Z）と同じ。
"""
TILE = 26.4
T = TILE / 2                     # 升の半分

FLOOR_Z = 0.9                    # 線路の側の床と建物の床（ホームと同じ高さ）
CANOPY_Z = (3.6, 3.9)            # 線路の側の庇の板の下面・上面（ホームの屋根と同じ）

SEASONS = ("summer", "snow")     # 表の季節 0・1。雪は、雪の気候と雪線の上（線路の駅と同じ）

# 名前 → 線路に沿う升の数・level（pak128 の同じ役の物。docs/stations.md の「level の決め方」）
HOUSES = {
    "station_house_small": dict(tiles=1, level=2),
    "station_house_large": dict(tiles=2, level=8),
    "station_shelter": dict(tiles=1, level=1, shadow=True, company=False),    # 無人駅の待合（#1489）。舗装しないので、草の地面に落ちる影を描く。会社の色は持たない
}


def size(key, layout):
    """向き layout の (東西の升の数, 南北の升の数)。向き 1・3 は本体が dims の縦と横を入れ替える。"""
    n = HOUSES[key]["tiles"]
    return (n, 1) if layout % 2 == 0 else (1, n)


def cell(key, layout, x, y):
    """向き layout の升 (x, y) の、シートの列。升は長い向きの順に並ぶ（列 = 向き × 升の数 + 升の番号）。"""
    return layout * HOUSES[key]["tiles"] + x + y
