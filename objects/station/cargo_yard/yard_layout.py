"""港の荷さばき場の部品（停留所の付属の建物。1×1。#1391）の寸法と物の一覧。MIT License。bpy も Pillow も読み込まない。表を書く draw_yard.py と Blender のモデル（blender/）が読む。

長さはメートル。x = 升の画面右下の向き、y = 画面左下の向き、z = 上。升の中心が原点。向きは 4 つ（0 = 停留所が北、1 = 西、2 = 南、3 = 東。駅前広場の部品と同じ）。
床の面は、どの向きでも回さず、ゲームの座標のまま描く（隣り合う升の目地がつながる）。床は地面の高さ（坂の岸の大型の船着き場の床と同じ高さ）。
"""
TILE = 26.4
T = TILE / 2
LAYOUTS = 4
SEASONS = ("summer", "snow")
PAVE_Z = 0.05                    # 舗装の面
PAD = 1.65                       # 舗装を升の外まで描く幅（絵は升の地面の画素で切り抜く。駅前広場と同じ）

# 名前 → 上に置く物・建てられる年・夜の灯りの有無
YARDS = {
    "cargo_yard": dict(item=None, intro_year=1900, lit=False, note="港の荷さばき場の舗装（無地）"),
    "cargo_yard_containers": dict(item="containers", intro_year=1957, lit=False, note="港の荷さばき場のコンテナ置き場"),
    "cargo_yard_goods": dict(item="goods", intro_year=1900, lit=False, note="港の荷さばき場の野積み（木箱・袋・樽）"),
    "cargo_yard_lamp": dict(item="lamp", intro_year=1900, lit=True, note="港の荷さばき場の舗装と灯（1 升に 1 本。夜は足元が明るい）"),
    "cargo_yard_containers_low": dict(item="containers_low", intro_year=1957, lit=False, note="港の荷さばき場のコンテナ置き場（低い積み。向きをそろえた列と通路）"),
    "cargo_yard_tanks": dict(item="tanks", intro_year=1900, lit=False, note="港の荷さばき場のタンク置き場（小〜中の円筒 2〜3 基）"),
    "cargo_yard_bulk": dict(item="bulk", intro_year=1900, lit=False, note="港の荷さばき場のばら積みの山（石炭と、砂か鉱石）"),
}
LEVEL = 1


def rows(key):
    """シートの行: (建物の夏, 夜の灯りの夏か None, 道具の絵)。雪は夏の次の行。"""
    return (0, 2, 4) if YARDS[key]["lit"] else (0, None, 2)
