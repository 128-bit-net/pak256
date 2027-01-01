"""空港のターミナル（本館 2×1・ウイング 1×1。#1450。両側の搭乗棟 1×1。#1468）の寸法と升の並び。MIT License。bpy も Pillow も読み込まない。表を書く draw_terminal.py・Blender のモデル（blender/）・検査が読む。

搭乗棟は向き 2 つで、0 が棟の長さを南北、1 が東西にする（下の LAYOUT_COUNT）。以下の「表」は本館とウイングの話。
長さはメートル。座標は x = 建物の長さの向き、y = 表（道の側、-y）から裏（駐機場の側、+y）、z = 上。敷地の中心が原点。
向き 0〜3 は、表が北・西・南・東（本体の付属の建物の向きと同じ順）。建物は裏の升の辺まで寄せ、表に約 12m の車寄せを残す。
"""
TILE = 26.4
T = TILE / 2

SEASONS = ("summer", "snow")   # 表の季節 0・1
LAYOUTS = 4

# 名前 → 建物の長さに沿う升の数
THINGS = {"air_terminal": 2, "air_terminal_wing": 1, "air_terminal_pier": 1, "air_terminal_end_left": 1, "air_terminal_end_right": 1}
# 名前 → 向きの数（搭乗棟は両側が同じなので、伸ばす向きの 2 通り。0 = 南北、1 = 東西）
LAYOUT_COUNT = {"air_terminal": 4, "air_terminal_wing": 4, "air_terminal_pier": 2, "air_terminal_end_left": 4, "air_terminal_end_right": 4}


def size(key, layout):
    """向き layout の (東西の升の数, 南北の升の数)。向き 1・3 は本体が dims の縦と横を入れ替える。"""
    n = THINGS[key]
    return (n, 1) if layout % 2 == 0 else (1, n)


def cell(key, layout, x, y):
    """向き layout の升 (x, y) の、シートの列（向き × 升の数 + 升の番号）。"""
    return layout * THINGS[key] + x + y


def tiles(key, variant):
    """升の番号の絵（common.render_tile_ids）の (cx, cy, nx, ny)。"""
    nx, ny = size(key, 0 if variant == "icon" else int(variant[1]))
    return nx * T, ny * T, nx, ny
