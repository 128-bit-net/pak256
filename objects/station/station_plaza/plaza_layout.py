"""駅前広場の部品（線路の駅の付属の建物。1×1。#1302）の寸法・目地・色の値。MIT License。bpy も Pillow も読み込まない。表を書く draw_plaza.py と Blender のモデル（blender/）が読む。

長さはメートル。x = 線路に沿う向き、y = 線路から離れる向き、z = 上。升の中心が原点。向きは駅舎（station_houses/house_layout.py）と同じ。
舗装の面だけは、どの向きでも回さず、ゲームの座標のまま描く（向きの違う升が隣り合っても、目地と帯がつながる）。
"""
TILE = 26.4
T = TILE / 2
LAYOUTS = 4
SEASONS = ("summer", "snow")
PAVE_Z = 0.05                    # 舗装の面（駅舎の敷地の舗装と同じ高さ）
PAD = 1.65                       # 舗装を升の外まで描く幅。絵は升の地面の画素で切り抜く（辺の色が下に寄らない）

# 平板と目地。平板 1.65m は升を割り切り、画面で横 8px・縦 4px ちょうどなので、どの目地も同じ太さに描ける
PITCH = 1.65                     # 平板の 1 辺
JOINT = (0.05, 0.11)             # 目地の線の (芯の半幅, 消える所までの半幅)
JOINT_DARK = 0.70                # 目地の芯の明るさ（面 = 1）
TONE = 0.030                     # 平板ごとの明るさの違い（±）
BAND = 0.74                      # 模様入りの帯の明るさ（面 = 1）
BAND_EVERY = 4                   # 帯の間隔（平板の数。6.6m）。帯は升の 4 辺の上にも通り、升の中には半分の幅だけが入る
OVERLAP_M = 0.20625              # 升の絵は奥へ 1px 重ねる（render_plaza.py の footprint）。模様はその分だけ奥へずらし、4 辺の帯の太さをそろえる

# 名前 → 帯の有無・舗装の上の物・夜の灯りの有無
PLAZAS = {
    "station_plaza": dict(pattern=False, item=None, lit=False, note="駅前広場の舗装（無地）"),
    "station_plaza_pattern": dict(pattern=True, item=None, lit=False, note="駅前広場の舗装（濃い平板の帯の格子の模様入り）"),
    "station_plaza_flowerbed": dict(pattern=False, item="flowerbed", lit=True, note="駅前広場の舗装の上の花壇とベンチ。足元灯つき"),
    "station_plaza_lamp": dict(pattern=False, item="lamp", lit=True, intro_year=1950, note="駅前広場の舗装と街灯。夜は足元が明るい"),
    "station_plaza_planter": dict(pattern=False, item="planter", lit=True, note="駅前広場の舗装と、低い木のある植え込み。足元灯つき"),
    "station_plaza_benches": dict(pattern=False, item="benches", lit=True, note="駅前広場の舗装と、背もたれのあるベンチの列。足元灯つき"),
}
# 足元灯（低い灯。夜に部品のそばを照らす。#1421）の (x, y)。部品ごとに位置をずらし、並べても等間隔の列に見えないようにする
BOLLARDS = {"flowerbed": ((-0.4, 3.8), (3.6, -3.8)), "planter": ((-3.0, 1.4), (6.0, -0.4)), "benches": ((-4.4, 0.2), (4.8, -0.3))}
LEVEL = 1


def rows(key):
    """シートの行: (建物の夏, 夜の灯りの夏か None, 道具の絵)。雪は夏の次の行。"""
    return (0, 2, 4) if PLAZAS[key]["lit"] else (0, None, 2)
