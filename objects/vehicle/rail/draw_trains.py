"""線路の車両の表を書き出す（docs/vehicles.md の「線路の車両」・#46）。MIT License。
絵（PNG）はすべて Blender で描く（各車両の <名前>/blender/。docs/blender-art.md）。このスクリプトは表（.yaml）を書き、
車体の箱は外接の検査と試し描き（--out）に使う。

- 画面の大きさは pak128.Japan の手本（`yoshi_kiha35_m`）の 2 倍（docs/standards.md の 4 章「大きさ」）。長さは実物の換算のままで、
  幅と高さは実物の値に `tools/vehicles.py` の `RAIL_WIDTH_SCALE`・`RAIL_HEIGHT_SCALE` を掛けて描く。
- 長さと描画位置は tools/vehicles.py の決まりで決める。線路の車両は車線のずれを付けず、線路の中心（基準点）に描く
  （`footprint(centered=True)`）。20m の車体は length=12 で、横の斜めでは 1 タイルのセル（256）に収まらないので、512 のセルに描く
  （表に cell_size: 512 と位置合わせ -128,-128 を書く。docs/layout.md の「セルの大きさ」）。
- 8 方向を 512px のセルに横に並べたシート（4096x512）を車両ごとに `<名前>/<名前>.png` に、表を `<名前>.yaml` に書く。
- 道路の車両の描く道具（objects/vehicle/road/draw_vehicles.py）の箱を組む関数と色の決まりを読んで使う（道具を写して増やさない）。
- 車輪の下端の高さは `V.RAIL_WHEEL_DROP_PX`（地面より何 px 下に描くか。今は 0 = 地面の高さ。docs/vehicles.md）。

使い方（Pillow が要る。書き出した表は git に入れる）:
    python -X utf8 objects/vehicle/rail/draw_trains.py
試験の印（車体の地面の枠と基準点）を重ねた絵を別の場所に書くとき（git に入れない）:
    python -X utf8 objects/vehicle/rail/draw_trains.py --marker --out build/train_marker
"""
import argparse
import importlib.util
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import vehicle_art  # noqa: E402
import vehicles as V  # noqa: E402

_DV = os.path.join(HERE, "..", "road", "draw_vehicles.py")
_spec = importlib.util.spec_from_file_location("draw_vehicles", _DV)
dv = importlib.util.module_from_spec(_spec)
sys.modules["draw_vehicles"] = dv
_spec.loader.exec_module(dv)

CELL = 512  # 20m の車体が収まるセル
PAD = (CELL - V.CELL) // 2  # 256 のセルの絵を 512 のセルの真ん中に置く（256 のセルの座標 + PAD）。位置合わせは -PAD
CHASSIS = (44, 44, 50)  # 台車のあたりの暗い帯

WIDTH_M = 2.8
HEIGHT_M = 3.6
FLOOR_M = 0.9  # 床の下面（台車の上）
BOGIE_WIDTH_M = 2.2

# --- 貨車の箱（#250）。色は道路のトラックの荷台・積み荷と同じ（draw_vehicles.py の定数を読む。箱の並びと積んだ絵の色をそろえる） ---
_SLAB = 0.15  # 床の厚み（m）
_RAIL = 0.45  # 柱の間の低い側板の高さ（床の上。m）


def _floor(z, color):
    return (0.0, 1.0, 0.0, 1.0, z, z + _SLAB, color, "floor")


def _posts(z, top, color):
    """四隅の柱（長物用・混載用の貨車の枠）。外側の角が車体の四隅に来る。"""
    return tuple((t0, t1, s0, s1, z, top, color, "wall")
                 for t0, t1 in ((0.0, 0.04), (0.96, 1.0)) for s0, s1 in ((0.0, 0.08), (0.92, 1.0)))


def _sides(z, color):
    """柱の間の低い側板（前後の板と、左右の板）。"""
    return ((0.0, 0.04, 0.0, 1.0, z, z + _RAIL, color, "wall"), (0.96, 1.0, 0.0, 1.0, z, z + _RAIL, color, "wall"),
            (0.0, 1.0, 0.0, 0.08, z, z + _RAIL, color, "wall"), (0.0, 1.0, 0.92, 1.0, z, z + _RAIL, color, "wall"))


# 石炭の貨車: 上の開いた箱（灰色の鉄。荷台と同じ色）。空は底（INSIDE）が見え、積むと石炭の山が壁より少し高く盛る
COAL_BODY = dv.BED[5]
_CZ = 0.7  # 床の下面
COAL_TOP = 2.1  # 壁の上
COAL_EMPTY = (
    _floor(_CZ, dv.INSIDE),
    (0.0, 0.06, 0.0, 1.0, _CZ, COAL_TOP, COAL_BODY, "wall"), (0.94, 1.0, 0.0, 1.0, _CZ, COAL_TOP, COAL_BODY, "wall"),
    (0.06, 0.94, 0.0, 0.06, _CZ, COAL_TOP, COAL_BODY, "wall"), (0.06, 0.94, 0.94, 1.0, _CZ, COAL_TOP, COAL_BODY, "wall"),
)
COAL_ROWS = (COAL_EMPTY, *(COAL_EMPTY + ((0.08, 0.92, 0.1, 0.9, _CZ + _SLAB, COAL_TOP + 0.15, color, "load"),) for color in (dv.COAL[5], dv.ORE[5], dv.GRAIN[5])))

# タンク車（#1087）: 台枠・横に倒した円筒（角が空くので、上ほど幅を狭めた箱を重ねる）・上のドームと手すり。積み荷は見えないので 1 行
OIL_Z, OIL_TOP = 0.92, 3.6  # 台枠の下面と、手すりの上
OIL_ROWS = ((
    (0.0, 1.0, 0.0, 1.0, OIL_Z, 1.2, (40, 40, 44), "floor"),
    (0.047, 0.953, 0.04, 0.96, 1.6, 2.7, (74, 76, 80), "wall"),
    (0.06, 0.94, 0.2, 0.8, 2.7, 3.15, (74, 76, 80), "wall"),
    (0.39, 0.61, 0.07, 0.93, 3.15, OIL_TOP, (126, 129, 130), "wall"),
),)

# 長物用の貨車: 平らな床と四隅の柱。木材は丸太を 2 段に、板は淡い色の束を高く積む（トラックと同じ色）
LOG_DECK, LOG_Z, LOG_TOP = dv.LOG_DECK[5], 0.8, 2.4
_LZ = LOG_Z + _SLAB
LOG_FRAME = (_floor(LOG_Z, LOG_DECK),) + _posts(_LZ, LOG_TOP, LOG_DECK) + _sides(_LZ, LOG_DECK)
LOG_ROWS = (
    LOG_FRAME,
    LOG_FRAME + ((0.06, 0.94, 0.12, 0.88, _LZ, _LZ + 0.75, dv.LOG_LOGS[0][5], "load"),
                 (0.10, 0.90, 0.26, 0.74, _LZ + 0.75, _LZ + 1.3, dv.LOG_LOGS[1][5], "load")),
    LOG_FRAME + ((0.06, 0.94, 0.16, 0.84, _LZ, _LZ + 1.25, dv.LOG_PLANKS[0][5], "load"),),
)

# 鋼材の貨車（#1185）: 側板も柱も無い低い床と、両端の低い板。積むとコイル（丸めた鋼板）が並ぶ。箱はコイルの列の、前後の中心の間・頂まで
STEEL_DECK, STEEL_Z, STEEL_TOP = (92, 90, 88), 0.82, 1.44
STEEL_FRAME = ((0.0, 1.0, 0.0, 1.0, STEEL_Z, 1.22, STEEL_DECK, "floor"),
               (0.0, 0.01, 0.0, 1.0, STEEL_Z, STEEL_TOP, STEEL_DECK, "wall"), (0.99, 1.0, 0.0, 1.0, STEEL_Z, STEEL_TOP, STEEL_DECK, "wall"))
STEEL_ROWS = (STEEL_FRAME, STEEL_FRAME + ((0.155, 0.845, 0.16, 0.84, 1.1, 2.49, (150, 154, 160), "load"),))

# 混載用の貨車: 長物用と同じ枠で、色の違う箱を 3 つ並べる
MIX_DECK, MIX_Z, MIX_TOP = dv.MIX_DECK[5], 0.8, 2.4
_MZ = MIX_Z + _SLAB
MIX_FRAME = (_floor(MIX_Z, MIX_DECK),) + _posts(_MZ, MIX_TOP, MIX_DECK) + _sides(_MZ, MIX_DECK)
MIX_ROWS = (
    MIX_FRAME,
    MIX_FRAME + ((0.06, 0.34, 0.14, 0.86, _MZ, _MZ + 1.0, dv.MIX_LOAD[0][5], "load"),
                 (0.37, 0.64, 0.17, 0.83, _MZ, _MZ + 0.7, dv.MIX_LOAD[1][5], "load"),
                 (0.67, 0.94, 0.14, 0.86, _MZ, _MZ + 1.1, dv.MIX_LOAD[2][5], "load")),
)
MIX_ROWS = (*MIX_ROWS, MIX_ROWS[1])  # 空・家具・加工食品の箱（家具の範囲と高さまで。#1607）

# 世代 2 の貨車（#1791。Blender の絵）の外接の検査用の箱。値は各モデル（<dir>/blender/<stem>.py）と合わせる
CONT_Z, CONT_TOP = 0.84, 3.75  # 台枠の下面と、コンテナの上
_CONT_FRAME = ((0.0, 1.0, 0.0, 1.0, CONT_Z, 1.27, (44, 44, 50), "floor"),)
CONT_ROWS = (
    _CONT_FRAME,
    _CONT_FRAME + ((0.07, 0.49, 0.03, 0.97, 1.27, CONT_TOP, dv.MIX_LOAD[0][5], "load"), (0.51, 0.93, 0.03, 0.97, 1.27, CONT_TOP, dv.MIX_LOAD[1][5], "load")),
    _CONT_FRAME + ((0.1, 0.9, 0.03, 0.97, 1.27, CONT_TOP, dv.MIX_LOAD[2][5], "load"),),
)
HOP_Z, HOP_TOP = 0.95, 3.3  # 台枠の下面と、壁の上
_HOP_EMPTY = ((0.0, 1.0, 0.0, 1.0, HOP_Z, HOP_TOP, COAL_BODY, "wall"),)
HOP_ROWS = (_HOP_EMPTY, *(_HOP_EMPTY + ((0.05, 0.95, 0.07, 0.93, 1.5, HOP_TOP + 0.15, color, "load"),) for color in (dv.COAL[5], dv.ORE[5], dv.GRAIN[5])))
TANK2_Z, TANK2_TOP = 0.95, 4.1  # 端の台の下面と、弁の箱の上
TANK2_ROWS = ((
    (0.0, 1.0, 0.0, 1.0, TANK2_Z, 1.22, (44, 44, 50), "floor"),
    (0.08, 0.92, 0.08, 0.92, 1.3, 3.75, (168, 172, 174), "wall"),
    (0.47, 0.53, 0.3, 0.7, 3.75, TANK2_TOP, (44, 44, 50), "wall"),
),)

# 蒸気機関車（炭水車を含む 1 両）: 前（t=0）から煙室・ボイラー・運転室・炭水車。箱を組んだ物（貨車と同じ組み方）。
# 位置は車体の長さ・幅の 0〜1、高さは m。煙突・ドーム・石炭の山・動輪（横の黒い円盤の代わりの薄い箱）で蒸気機関車に読ませる。
STEAM_BLACK = (44, 44, 50)
STEAM_BOILER = (84, 88, 100)
STEAM_BRASS = (176, 142, 64)
STEAM_CAB = (126, 52, 40)
STEAM_WHEEL = (170, 40, 36)  # 動輪の縁（赤）
_SZ = 1.0  # 台枠の上面（床の下面は 0.9。台車の帯の上）


def _wheels(spans, z0, z1):
    """動輪・従輪（両側の薄い箱）。spans は (前からの位置の始め, 終わり) の並び。"""
    return tuple((t0, t1, s0, s1, z0, z1, STEAM_WHEEL, "wall")
                 for t0, t1 in spans for s0, s1 in ((0.06, 0.12), (0.88, 0.94)))


STEAM_BODY = (
    (0.0, 1.0, 0.0, 1.0, 0.9, _SZ, STEAM_BLACK, "floor"),                       # 台枠
    (0.02, 0.50, 0.18, 0.82, _SZ, 3.2, STEAM_BOILER, "wall"),                      # ボイラーと煙室
    (0.02, 0.10, 0.16, 0.84, _SZ, 3.25, STEAM_BLACK, "wall"),                      # 煙室
    (0.04, 0.12, 0.36, 0.64, 3.25, 4.5, STEAM_BLACK, "wall"),                       # 煙突
    (0.26, 0.36, 0.34, 0.66, 3.2, 3.85, STEAM_BRASS, "wall"),                       # 蒸気ドーム
    (0.50, 0.72, 0.08, 0.92, _SZ, 3.7, STEAM_CAB, "wall"),                         # 運転室
    (0.48, 0.74, 0.05, 0.95, 3.7, 3.9, (60, 60, 68), "floor"),                     # 運転室の屋根
    (0.72, 1.0, 0.10, 0.90, _SZ, 2.3, (66, 70, 82), "wall"),                        # 炭水車
    (0.74, 0.98, 0.17, 0.83, 2.3, 2.75, dv.COAL[5], "load"),                       # 石炭の山
) + _wheels(((0.10, 0.18), (0.26, 0.38), (0.40, 0.50), (0.78, 0.86), (0.90, 0.98)), 0.1, 1.0)
STEAM_ROWS = (STEAM_BODY,)

# 1900 年の小型のタンク式の蒸気機関車（#1407）の外接の検査の箱。長さ 9.9m
STEAM_1900_BODY = (
    (0.0, 1.0, 0.0, 1.0, 0.72, 1.28, STEAM_BLACK, "floor"),                        # 前後の梁と歩み板
    (0.04, 0.66, 0.22, 0.78, 1.28, 2.75, STEAM_BOILER, "wall"),                    # ボイラーと煙室
    (0.08, 0.16, 0.34, 0.66, 2.6, 4.0, STEAM_BLACK, "wall"),                       # 煙突
    (0.28, 0.64, 0.03, 0.97, 1.42, 2.42, STEAM_CAB, "wall"),                       # 水槽
    (0.64, 0.82, 0.04, 0.96, 1.3, 3.2, STEAM_CAB, "wall"),                         # 運転室
    (0.62, 0.86, 0.0, 1.0, 3.2, 3.52, (60, 60, 68), "floor"),                      # 運転室の屋根
    (0.82, 0.97, 0.05, 0.95, 1.3, 2.4, STEAM_CAB, "wall"),                         # 石炭庫
) + _wheels(((0.26, 0.34), (0.42, 0.50), (0.58, 0.66)), 0.0, 1.2)
STEAM_1900_ROWS = (STEAM_1900_BODY,)

# 電気機関車（#669）: 前後対称の箱形。両端に運転台（前面ガラス）、屋根の両端に菱形のパンタグラフ（上げた形）、真ん中に屋根の機器。
# 絵は Blender。ここの箱（boxes_rows）は外接の検査の箱で、試し描き（--out）もこの箱を描く。
ELEC_BODY_COLOR = (98, 40, 46)  # 外接の検査用の色。旧い絵の濃い赤茶（絵は #817 で会社の色に。ディーゼル機関車の青灰・蒸気機関車の黒・気動車のクリームと見分ける）
ELEC_ROOF = (124, 124, 130)
ELEC_FRAME = (44, 44, 50)  # 台枠
ELEC_PANTO = (52, 54, 60)  # パンタグラフ（暗い灰色）
ELEC_EQUIP = (96, 98, 106)  # 屋根の機器
ELEC_ROOF_Z = 3.75  # 屋根の板の上面
ELEC_SHELL = (0.01, 0.99, 0.03, 0.97)  # 車体の箱（前から・横から）。台枠は全幅で、両横に少し張り出す
_EZ = 1.15  # 台枠の上面（車体の下面）
_PANTO_LO, _PANTO_MID, _PANTO_HI = 3.83, 4.45, 5.0  # 菱形の下の頂点・左右の頂点・上の頂点の高さ
ELEC_TOP = 5.08  # 集電舟の上（箱の最高点。辞書の height_m）


def _pantograph(tc, half=0.095, arm=0.014, steps=6, frames=((0.33, 0.38), (0.62, 0.67))):
    """菱形のパンタグラフ 1 基（屋根の上の台・菱形の枠 2 枚・集電舟）。tc は前からの位置。枠は細い箱を段に積んで斜めの腕にする。"""
    parts = [(tc - 0.04, tc + 0.04, 0.28, 0.72, ELEC_ROOF_Z, _PANTO_LO, ELEC_PANTO, "floor")]  # 台（碍子の上の枠）
    zs = [_PANTO_LO + (_PANTO_MID - _PANTO_LO) * i / steps for i in range(steps + 1)]
    zs += [_PANTO_MID + (_PANTO_HI - _PANTO_MID) * i / steps for i in range(1, steps + 1)]
    for z0, z1 in zip(zs, zs[1:]):
        zc = (z0 + z1) / 2
        w = half * (1 - abs(zc - _PANTO_MID) / ((_PANTO_MID - _PANTO_LO) if zc < _PANTO_MID else (_PANTO_HI - _PANTO_MID)))
        for s0, s1 in frames:  # 枠は両側の 2 枚（端から見ると門の形）
            for t in (tc - w, tc + w):
                parts.append((t - arm, t + arm, s0, s1, z0, z1, ELEC_PANTO, "wall"))
    parts.append((tc - 0.016, tc + 0.016, 0.18, 0.82, _PANTO_HI, ELEC_TOP, ELEC_PANTO, "wall"))  # 集電舟（横いっぱいの棒）
    return tuple(parts)


ELEC_BODY = (
    (0.0, 1.0, 0.0, 1.0, 0.9, _EZ, ELEC_FRAME, "floor"),                                   # 台枠
    ELEC_SHELL + (_EZ, 3.6, ELEC_BODY_COLOR, "wall"),                                       # 車体
    ELEC_SHELL + (3.6, ELEC_ROOF_Z, ELEC_ROOF, "floor"),                                    # 屋根の板
    (0.36, 0.64, 0.22, 0.78, ELEC_ROOF_Z, 4.0, ELEC_EQUIP, "wall"),                         # 屋根の機器
) + _pantograph(0.19) + _pantograph(0.81)
ELEC_ROWS = (ELEC_BODY,)
# 電車の電動車（#714。Blender の絵）。外接の検査の箱: 車体（床 〜 屋根 3.6m）・パンタグラフの菱形の枠・集電舟（今の電気機関車の ELEC_TOP と同じ高さ）。
# 位置は前からの割合（20m の車体。パンタグラフは屋根の真ん中 9.9m）。窓・帯などは貼らない（絵は Blender。このスクリプトは表と検査の箱だけ）
_EMU_L = 12 * 1.65  # 描く長さ 19.8m
EMU_BODY = (
    (0.0, 1.0, 0.0, 1.0, 0.9, 3.6, ELEC_FRAME, "wall"),  # 車体（台枠の下面 〜 屋根の頂）
    ((9.9 - 1.254) / _EMU_L, (9.9 + 1.254) / _EMU_L, 0.5 - 0.41 / 2.8, 0.5 + 0.41 / 2.8, 3.6, 4.57, ELEC_PANTO, "wall"),  # 菱形の枠
    ((9.9 - 0.21) / _EMU_L, (9.9 + 0.21) / _EMU_L, 0.5 - 0.77 / 2.8, 0.5 + 0.77 / 2.8, 4.9, ELEC_TOP, ELEC_PANTO, "wall"),  # 集電舟
)
EMU_ROWS = (EMU_BODY,)
# 世代 3（#1791。Blender の絵）の外接の検査用の箱
# 電気機関車 3 形: 前面が傾くので上の箱を短くする。シングルアームのパンタグラフ 2 基は前後の端から 2.7m（electric_loco_2000.py の PANTO）
_EL3_L = 8 * 1.65
ELEC3_BODY = (
    (0.0, 1.0, 0.0, 1.0, 0.9, 1.5, ELEC_FRAME, "floor"),
    (1.7 / _EL3_L, 1 - 1.7 / _EL3_L, 0.0, 1.0, 1.5, 3.2, ELEC_BODY_COLOR, "wall"),
    (1.9 / _EL3_L, 1 - 1.9 / _EL3_L, 0.15, 0.85, 3.2, 3.6, ELEC_ROOF, "floor"),
) + tuple((c - 0.14 / _EL3_L, c + 0.14 / _EL3_L, 0.5 - 0.77 / 2.4, 0.5 + 0.77 / 2.4, 4.9, ELEC_TOP, ELEC_PANTO, "wall")
          for c in (2.7 / _EL3_L, 1 - 2.7 / _EL3_L))
ELEC3_ROWS = (ELEC3_BODY,)
# 電車 3 形の電動車: 車体と、後ろ寄り（後ろの端から 4.6m。parts_emu_2005.py の PANTO_X）のシングルアームのパンタグラフ
EMU3_ROWS = ((
    (0.0, 1.0, 0.0, 1.0, 0.9, 3.2, ELEC_FRAME, "wall"),
    (0.02, 0.98, 0.1, 0.9, 3.2, 3.6, ELEC_FRAME, "wall"),
    (1 - 4.74 / _EMU_L, 1 - 4.46 / _EMU_L, 0.5 - 0.77 / 2.8, 0.5 + 0.77 / 2.8, 4.9, ELEC_TOP, ELEC_PANTO, "wall"),
),)
# 高速の電車（#1089。Blender の絵。tools/blender/express_emu_parts.py）の外接の検査用の箱。先頭車はパンタグラフが後ろ寄り（後ろの端から 5.6m）、
# 後ろの先頭車は前後を裏返した位置。中間車は屋根の冷房の覆いまで


# 先頭の長い鼻は、鼻の先へ向かって細く低くなる箱を重ねる（角の丸い平面の輪郭は、斜めの向きで四角の箱より内に出る）。
# （先の端からの距離 2 つ m, 幅の片側の引っ込み（全幅に対する割合）, 上の高さ m）。先の端は車両の前の端から少し内
_NOSE = ((0.2, 0.9, 0.24, 1.4), (0.9, 2.0, 0.11, 1.9), (2.0, 3.4, 0.04, 2.5), (3.4, 5.0, 0.0, 2.9))


# 超高速の電車（#1522。tools/blender/super_express_emu_parts.py）。鼻が長く、台車まで車体が覆う（下面 0.34m）。屋根の肩 3.22m、頂 3.5m
_SUPER_NOSE = ((0.2, 0.9, 0.3, 1.15), (0.9, 1.6, 0.16, 1.35), (1.6, 2.5, 0.12, 1.45), (2.5, 4.4, 0.1, 1.65), (4.4, 5.6, 0.04, 2.3), (5.6, 6.8, 0.04, 2.65))
_SUPER_BODY = ((6.8, 7.6, 0.0, 2.85), (7.6, _EMU_L, 0.0, 3.22), (7.6, _EMU_L, 0.25, 3.5))


def _express_head(panto_t, flip, nose=_NOSE, body=((5.0, _EMU_L, 0.0, 3.1), (5.0, _EMU_L, 0.25, 3.6)), floor=0.42, roof=3.6):
    """先頭車（flip=False）と後ろの先頭車（True = 前後を裏返す）の箱。t は車両の前の端から後ろへの割合"""
    d = 0.77 / 2.8
    rows = []
    # 屋根は丸いので、全幅の箱は肩の高さまで、屋根の頂は真ん中の細い箱にする
    for near, far, inset, top in (*nose, *body):
        t0, t1 = near / _EMU_L, far / _EMU_L
        if flip:
            t0, t1 = 1.0 - t1, 1.0 - t0
        rows.append((t0, t1, inset, 1.0 - inset, floor, top, ELEC_FRAME, "wall"))
    rows += [(panto_t - 1.1 / _EMU_L, panto_t + 1.1 / _EMU_L, 0.5 - 0.42 / 2.8, 0.5 + 0.42 / 2.8, roof, 4.6, ELEC_PANTO, "wall"),
             (panto_t - 0.14 / _EMU_L, panto_t + 0.14 / _EMU_L, 0.5 - d, 0.5 + d, 4.9, ELEC_TOP, ELEC_PANTO, "wall")]
    return (tuple(rows),)


EXPRESS_LEAD_ROWS = _express_head((_EMU_L - 5.6) / _EMU_L, False)
EXPRESS_TAIL_ROWS = _express_head(5.6 / _EMU_L, True)
EXPRESS_MID_TOP = 3.72
EXPRESS_MID_ROWS = (((0.0, 1.0, 0.0, 1.0, 0.42, 3.1, ELEC_FRAME, "wall"),
                     (0.0, 1.0, 0.25, 0.75, 0.42, EXPRESS_MID_TOP, ELEC_FRAME, "wall")),)
SUPER_LEAD_ROWS = _express_head((_EMU_L - 4.6) / _EMU_L, False, _SUPER_NOSE, _SUPER_BODY, 0.34, 3.5)
SUPER_TAIL_ROWS = _express_head(4.6 / _EMU_L, True, _SUPER_NOSE, _SUPER_BODY, 0.34, 3.5)
SUPER_MID_TOP = 3.53
SUPER_MID_ROWS = (((0.0, 1.0, 0.0, 1.0, 0.34, 3.22, ELEC_FRAME, "wall"),
                   (0.0, 1.0, 0.25, 0.75, 0.34, SUPER_MID_TOP, ELEC_FRAME, "wall")),)


def _express(part, title, rows, height_m, inset, **values):
    """高速の電車の 3 両の共通の項目（手本は pak128 の Haru-IR4。速さは線路の制限 160km/h に下げた）。"""
    return {"name": f"pak256_express_emu_{part}", "role": f"express_{part}", "dir": f"express_emu_{part}", "stem": f"express_emu_{part}",
            "title": title, "style": "electric", "real_length_m": 20.0, "standards": "高速の電車の中間車" if part == "middle" else "高速の電車の先頭車（パンタグラフ込み。後ろの先頭車も同じ）", "width_m": 2.8, "height_m": height_m,
            "floor_m": 0.42, "bogie_width_m": 2.2, "boxes_rows": rows, "freight": "Passagiere",
            **({"sound": "pak256_railcar.wav"} if values.get("engine_type") else {}),
            "speed": 160, "intro_year": 1990, "blender": True, "player_body": True, "night_lights": True,
            "gap_trim_m": V.GAP_TRIM_M, "body_inset_m": inset, **values}


def _super(part, title, rows, height_m, **values):
    """超高速の電車の 3 両の共通の項目（手本は pak128 の Haru_E3_KOMACHI。#1522。走行費は手本の 0.6 倍）。中間車も動力を持つ。"""
    return {"name": f"pak256_super_express_emu_{part}", "role": f"super_{part}", "dir": f"super_express_emu_{part}", "stem": f"super_express_emu_{part}",
            "title": title, "style": "electric", "real_length_m": 20.0,
            "standards": "超高速の電車の中間車" if part == "middle" else "超高速の電車の先頭車（パンタグラフ込み。後ろの先頭車も同じ）",
            "width_m": 2.8, "height_m": height_m, "floor_m": 0.34, "bogie_width_m": 2.2, "boxes_rows": rows, "freight": "Passagiere",
            "engine_type": "electric", "sound": "pak256_railcar.wav",
            "speed": 240, "intro_year": 2000, "gear": 167, "blender": True, "player_body": True, "night_lights": True,
            "gap_trim_m": V.GAP_TRIM_M, "body_inset_m": 0.2, **values}


# 連結器の頭（電車の parts_emu.py・parts_emu_2.py の cph。幅 0.56m・高さ 0.84〜1.0m）。gap_trim_m の車両は、車体を短くしても頭を車両の端に残す
COUPLER_WIDTH_M = 0.56
COUPLER_Z = (0.84, 1.0)
# 車両の表。値は pak128 の同じ時代の手本の機能上の数値に合わせた（手本の名前は docs/vehicles.md の表）。
# 表を書く所と検査（tools/test_vehicle_rail.py）は、次の項目から表と絵の期待値を出す。郵便・貨物の車両も同じ項目で足す。
# - freight: 積む物（dat の freight）。docs/vehicles.md の表の freight と同じにする。
# - engine_type / sound / smoke: 動力のある車両だけに書く（無ければ dat にも書かない）。音と煙の名前は objects/smoke/・sound/ にあるもの。
# - role: 連結と時代の役。railcar（気動車）・railcar_trailer（気動車の付随車）・loco（機関車。engine_type で蒸気・ディーゼル・電気を分ける）・
#   coach（客車）・mailvan（郵便車）・wagon（貨車）・emu（電車の電動車）・emu_trailer（電車の付随車）。連結の指定（dat の constraint[prev]）は、
#   手で書かず couple が role から埋める（PREV_ROLES）。
# - freight_image: True なら、積んだ絵（freightimage）の行をシートの 2 行目以降に描いて表に書く（無ければ空の絵の 1 行だけ）。
# - standards: docs/standards.md の 4 章「大きさ」の表の、この車両の行の名前（目標の画面の大きさと length は、そこから引く）。
# - style: 車体の描き方。coach（既定。客車・気動車）・loco（機関車）・mailvan（郵便車）は車体の色の箱（draw_body）、wagon（貨車）・tank（タンク車）・
#   steam（蒸気機関車。前後が非対称）・electric（電気機関車・電車の電動車。前後対称）は boxes_rows の箱を組む。絵はすべて Blender で描くので、
#   このスクリプトの箱は表と外接の検査、試し描きに使う。
# - body / band / cab: 車体の色・帯の色・運転室の有無。箱の色（body）のほかは描かない（Blender の絵の色の目安と、2 形・広軌の値の検査に残す）。
# - blender: True なら、絵（PNG）は Blender で描く（<dir>/blender/render_<stem>.py。docs/blender-art.md）。このスクリプトは表（.yaml）だけを書き、
#   PNG は書かない（街の建物の draw_buildings.py が表だけを書くのと同じ）。表の検査と絵の検査（tools/test_vehicle_rail.py）は、コミットした PNG を見る。
# - width_m / height_m / floor_m / bogie_width_m: 車体の幅・屋根（壁の上）の高さ・床の下面・台車の幅（実物の m）。書かなければ上の既定
#   （気動車の値）。検査は `dims(spec)` で同じ値を読む。
# - boxes_rows（wagon）: シートの行ごとの箱の並び（0 行 = 空、1 行から積んだ絵）。箱は
#   (前からの位置の始め, 終わり, 横の位置の始め, 終わり, 下の高さ m, 上の高さ m, 色, 種類)。位置は車体の長さ・幅の 0〜1。
#   種類は floor（床。上の面も描く）・wall（壁・柱）・load（積み荷）。
# - freight_types（wagon）: 積み荷ごとに絵を分けるときの貨物の名前（1 行目から。表に freightimagetype が出る）。
# - player_body: True なら、車体の主な塗りを会社の色1 で描く（docs/player-color.md の「車両の種類ごとの面」）。検査は会社の色1 の 8 段を許し、
#   8 方向すべてに会社の色の画素を求める。
# - gap_trim_m: 連結のすき間（#808・#814）。車体を前後でこの m ずつ短く描く（値は vehicles.GAP_TRIM_M。length は変えない）。
#   外接枠の検査は、車体（床〜屋根）を前後で gap_trim_m + body_inset_m ずつ短くし、連結器の頭（車両の端の、幅 0.56m・高さ 0.84〜1.0m）を
#   足した外接で見る。連結器の頭の幅・高さが電車と違う車両は coupler_width_m・coupler_z に書く（検査が見るのは、すき間を入れた車両の外接が全長より短いことと、端の位置。すき間の量は tools/test_vehicle_gap.py が PNG の画素で見る）。body_inset_m は、車体の端の面の、車両の端からの引っ込み（すき間を入れる前からある。書かなければ 0）。
VEHICLES = [
    {
        "name": "pak256_railcar", "role": "railcar", "dir": "railcar", "stem": "railcar", "title": "気動車",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 52, "power": 181, "speed": 60, "gear": 110, "weight": 23,
        "cost": 4468000, "runningcost": 100, "intro_year": 1930, "retire_year": 1961,  # 引退年 = 後継（railcar_2）の登場年 1953 + 8（#713）
        "body": (214, 196, 150), "band": (52, 112, 84), "cab": True,
        "blender": True,  # 絵は Blender（railcar/blender/render_railcar.py。#761）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#815。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓・前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#815）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.03,  # 車体の端（屋根・前面の窓・緩衝梁の出）の、車両の端からの引っ込み（parts_gen1.py の XE − Car.end_out）
        "coupler_width_m": 0.5, "coupler_z": (0.82, 0.98),  # 連結器の頭（parts_gen1.py の cph。幅 0.5m、高さ z(0.82)〜z(0.98)）
    },
    {
        "name": "pak256_railcar_trailer", "role": "railcar_trailer", "dir": "railcar_trailer", "stem": "railcar_trailer", "title": "気動車の付随車",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere",
        "payload": 70, "power": 0, "speed": 82, "gear": 100, "weight": 23,
        "cost": 2582000, "runningcost": 43, "intro_year": 1930, "retire_year": 1961,  # 引退年 = 後継（railcar_trailer_2）の登場年 1953 + 8（#713）
        "body": (214, 196, 150), "band": (52, 112, 84), "cab": False,
        "blender": True,  # 絵は Blender（railcar_trailer/blender/render_railcar_trailer.py。#761）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#815。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#815）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.03,  # 車体の端（屋根・前面の窓・緩衝梁の出）の、車両の端からの引っ込み（parts_gen1.py の XE − Car.end_out）
        "coupler_width_m": 0.5, "coupler_z": (0.82, 0.98),  # 連結器の頭（parts_gen1.py の cph。幅 0.5m、高さ z(0.82)〜z(0.98)）
    },
    # 以下は #250。値は pak128 の同じ種類の手本（docs/vehicles.md の表）の機能上の数値。手本の大きさは docs/standards.md の 4 章。
    {
        "name": "pak256_diesel_loco", "role": "loco", "dir": "diesel_loco", "stem": "diesel_loco", "title": "ディーゼル機関車", "style": "loco",
        "real_length_m": 13.2, "standards": "ディーゼル機関車",
        "width_m": 2.2, "height_m": 3.5, "floor_m": 0.9, "bogie_width_m": 1.7,
        "freight": "None", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 0, "power": 1000, "speed": 90, "gear": 100, "weight": 89,
        "cost": 26248000, "runningcost": 176, "intro_year": 1930, "retire_year": 1968,  # 引退年 = 後継（diesel_loco_2）の登場年 1960 + 8（#698）
        "body": (64, 88, 120), "band": (44, 44, 52), "cab": True,
        "blender": True,  # 絵は Blender（diesel_loco/blender/render_diesel_loco.py。#683）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#818。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#818）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.2,  # 車体の端の面（運転室の前面・屋根）の、車両の端からの引っ込み（Blender のモデルの XE。連結器と緩衝梁は端近くまで）
        "coupler_width_m": 0.56, "coupler_z": (0.84, 1.0),  # 連結器の頭（diesel_loco.py の cph）
    },
    {
        "name": "pak256_mail_van", "role": "mailvan", "dir": "mail_van", "stem": "mail_van", "title": "郵便車", "style": "mailvan",
        "real_length_m": 13.2, "standards": "郵便車",
        "width_m": 2.4, "height_m": 3.4, "floor_m": 0.9, "bogie_width_m": 1.8,
        "freight": "Post",
        "payload": 65, "power": 0, "speed": 112, "gear": 100, "weight": 26,
        "cost": 5294000, "runningcost": 64, "intro_year": 1900,
        "body": (200, 62, 52), "band": (236, 220, 120), "cab": False,
        "blender": True,  # 絵は Blender（mail_van/blender/render_mail_van.py。#762）。このスクリプトは表だけ書く
        "player_body": True,  # 裾の帯が会社の色1（#819。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "player_sub": True,  # 車体の側面と妻が会社の色2（補助色。郵便を表す色。#819）。検査は色2 の画素も許し、8 方向すべてに求める
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#819）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.12,  # 車体の端（妻・屋根）の、車両の端からの引っ込み（mail_van.py の XE）
        "coupler_width_m": 0.52, "coupler_z": (0.80, 0.96),  # 連結器の頭（wagon_parts.ends の cph。幅 ±0.26m、床の下面 0.9m − 0.12m + 0.02〜0.18m）
    },
    {
        "name": "pak256_coal_wagon", "role": "wagon", "dir": "coal_wagon", "stem": "coal_wagon", "title": "石炭の貨車", "style": "wagon",
        "real_length_m": 8.25, "standards": "石炭の貨車",
        "width_m": 2.6, "height_m": COAL_TOP, "floor_m": _CZ, "bogie_width_m": 2.0,
        "freight": "Kohle", "freight_image": True, "boxes_rows": COAL_ROWS, "freight_types": vehicle_art.BULK_TYPES,
        "payload": 20, "power": 0, "speed": 50, "gear": 100, "weight": 13,
        "cost": 350000, "runningcost": 10, "intro_year": 1900, "retire_year": 1988,
        "blender": True,  # 絵は Blender（coal_wagon/blender/render_coal_wagon.py。#762）。このスクリプトは表と外接の検査の箱（boxes_rows）だけ
        "player_body": True,  # 側面が会社の色1（#819。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#819）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.02,  # 車体の端（柱・壁）の、車両の端からの引っ込み
        "coupler_width_m": 0.52, "coupler_z": (0.72, 0.88),  # 連結器の頭（幅 ±0.26m、高さ coal_wagon.py の ends（床の下面 0.7m + 0.02〜0.18m））
    },
    {
        "name": "pak256_oil_wagon", "role": "wagon", "dir": "oil_wagon", "stem": "oil_wagon", "title": "石油のタンク車", "style": "tank",
        "real_length_m": 13.2, "standards": "石油のタンク車",
        "width_m": 2.4, "height_m": OIL_TOP, "floor_m": OIL_Z, "bogie_width_m": 2.0,
        "freight": "Oel", "boxes_rows": OIL_ROWS,
        "payload": 15, "power": 0, "speed": 70, "gear": 100, "weight": 7,
        "cost": 359000, "runningcost": 7, "intro_year": 1921, "retire_year": 1988,  # 油田・製油所・給油所の登場年（#1407）
        "blender": True,  # 絵は Blender（oil_wagon/blender/render_oil_wagon.py。#1087）。このスクリプトは表と外接の検査の箱（boxes_rows）だけ
        "player_body": True,  # 胴の真ん中の帯が会社の色1（docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間）
        "body_inset_m": 0.02,  # 端ばりの、車両の端からの引っ込み
        "coupler_width_m": 0.52, "coupler_z": (0.70, 0.86),  # 連結器の頭（wagon_parts.running_gear の ends）
    },
    {
        "name": "pak256_log_wagon", "role": "wagon", "dir": "log_wagon", "stem": "log_wagon", "title": "長物用の貨車", "style": "wagon",
        "real_length_m": 13.2, "standards": "長物用の貨車",
        "width_m": 2.2, "height_m": LOG_TOP, "floor_m": LOG_Z, "bogie_width_m": 1.8,
        "freight": "Holz", "freight_image": True, "boxes_rows": LOG_ROWS, "freight_types": ("Holz", "Bretter"),
        "payload": 12, "power": 0, "speed": 50, "gear": 100, "weight": 4,
        "cost": 258000, "runningcost": 7, "intro_year": 1900,
        "blender": True,  # 絵は Blender（log_wagon/blender/render_log_wagon.py。#762）。このスクリプトは表と外接の検査の箱（boxes_rows）だけ
        "player_body": True,  # 側面が会社の色1（#819。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#819）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.02,  # 車体の端（柱・壁）の、車両の端からの引っ込み
        "coupler_width_m": 0.52, "coupler_z": (0.70, 0.86),  # 連結器の頭（幅 ±0.26m、高さ wagon_parts.running_gear の ends（床の下面 0.8m − 0.12m + 0.02〜0.18m））
    },
    {
        "name": "pak256_steel_wagon", "role": "wagon", "dir": "steel_wagon", "stem": "steel_wagon", "title": "鋼材の貨車", "style": "wagon",
        "real_length_m": 13.2, "standards": "鋼材の貨車",
        "width_m": 2.4, "height_m": STEEL_TOP, "floor_m": STEEL_Z, "bogie_width_m": 1.8,
        "freight": "Stahl", "freight_image": True, "boxes_rows": STEEL_ROWS,
        "payload": 30, "power": 0, "speed": 70, "gear": 100, "weight": 8,
        "cost": 490000, "runningcost": 10, "intro_year": 1900,
        "blender": True,  # 絵は Blender（steel_wagon/blender/render_steel_wagon.py。#1185）。このスクリプトは表と外接の検査の箱（boxes_rows）だけ
        "player_body": True,  # 側ばりと両端の板が会社の色1（docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間）
        "body_inset_m": 0.02,  # 両端の板の、車両の端からの引っ込み
        "coupler_width_m": 0.52, "coupler_z": (0.76, 0.92),  # 連結器の頭（wagon_parts.running_gear の ends。床 0.86m − 0.12m + 0.02〜0.18m）
    },
    {
        "name": "pak256_mixed_wagon", "role": "wagon", "dir": "mixed_wagon", "stem": "mixed_wagon", "title": "混載用の貨車", "style": "wagon",
        "real_length_m": 13.2, "standards": "混載用の貨車",
        "width_m": 2.2, "height_m": MIX_TOP, "floor_m": MIX_Z, "bogie_width_m": 1.8,
        "freight": "Moebel", "freight_image": True, "boxes_rows": MIX_ROWS, "freight_types": vehicle_art.PIECE_TYPES,
        "payload": 20, "power": 0, "speed": 90, "gear": 100, "weight": 16,
        "cost": 999000, "runningcost": 15, "intro_year": 1900, "retire_year": 1993,
        "blender": True,  # 絵は Blender（mixed_wagon/blender/render_mixed_wagon.py。#762）。このスクリプトは表と外接の検査の箱（boxes_rows）だけ
        "player_body": True,  # 側面が会社の色1（#819。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#819）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.02,  # 車体の端（柱・壁）の、車両の端からの引っ込み
        "coupler_width_m": 0.52, "coupler_z": (0.70, 0.86),  # 連結器の頭（幅 ±0.26m、高さ wagon_parts.running_gear の ends（床の下面 0.8m − 0.12m + 0.02〜0.18m））
    },
    # 以下は #1791 の貨車（1980 年より後の世代。手本は pak128 の登場年に走る貨車）
    {
        "name": "pak256_rail_container_wagon", "role": "wagon", "dir": "container_wagon", "stem": "container_wagon", "title": "コンテナ貨車", "style": "wagon",
        "real_length_m": 16.5, "standards": "コンテナ貨車",
        "width_m": 2.6, "height_m": CONT_TOP, "empty_height_m": 1.27, "floor_m": CONT_Z, "bogie_width_m": 2.0,
        "freight": "Moebel", "freight_image": True, "boxes_rows": CONT_ROWS, "freight_types": vehicle_art.PIECE_TYPES,
        "payload": 26, "speed": 145, "weight": 16, "cost": 1505000, "runningcost": 14, "intro_year": 1985,
        "coupler_width_m": 0.52, "coupler_z": (0.82, 0.98),
        "blender": True, "player_body": True, "gap_trim_m": V.GAP_TRIM_M, "body_inset_m": 0.02,
        "power": 0, "gear": 100,
    },
    {
        "name": "pak256_rail_hopper_wagon", "role": "wagon", "dir": "hopper_wagon", "stem": "hopper_wagon", "title": "大型ホッパ貨車", "style": "wagon",
        "real_length_m": 13.2, "standards": "大型ホッパ貨車",
        "width_m": 2.6, "height_m": HOP_TOP, "floor_m": HOP_Z, "bogie_width_m": 2.0,
        "freight": "Kohle", "freight_image": True, "boxes_rows": HOP_ROWS, "freight_types": vehicle_art.BULK_TYPES,
        "payload": 30, "speed": 110, "weight": 19, "cost": 897000, "runningcost": 11, "intro_year": 1980,
        "coupler_width_m": 0.52, "coupler_z": (0.85, 1.01),
        "blender": True, "player_body": True, "gap_trim_m": V.GAP_TRIM_M, "body_inset_m": 0.02,
        "power": 0, "gear": 100,
    },
    {
        "name": "pak256_rail_oil_wagon_1980", "role": "wagon", "dir": "oil_wagon_1980", "stem": "oil_wagon_1980", "title": "大型タンク車", "style": "tank",
        "real_length_m": 16.5, "standards": "大型タンク車",
        "width_m": 2.6, "height_m": TANK2_TOP, "floor_m": TANK2_Z, "bogie_width_m": 2.0,
        "freight": "Oel", "boxes_rows": TANK2_ROWS,
        "payload": 28, "speed": 100, "weight": 17, "cost": 774000, "runningcost": 10, "intro_year": 1980,
        "coupler_width_m": 0.52, "coupler_z": (0.90, 1.06),
        "blender": True, "player_body": True, "gap_trim_m": V.GAP_TRIM_M, "body_inset_m": 0.02,
        "power": 0, "gear": 100,
    },
    # 以下は #668（蒸気機関車と客車。方針は docs/vehicle-eras.md の 3.1 の順 1）。
    {
        "name": "pak256_steam_loco", "role": "loco", "dir": "steam_loco", "stem": "steam_loco", "title": "蒸気機関車", "style": "steam",
        "blender": True,  # 絵は Blender（steam_loco/blender/render_steam_loco.py。#760）。このスクリプトは表だけ書く
        "player_body": True,  # 運転室と炭水車の車体が会社の色1（#817。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#817）。外接枠の検査は短くした車体で見る
        "player_min_px": {"se": -1, "nw": -1},  # 前と後ろの面は会社の色にしない（側面だけ）ので、前後から見る se・nw は 0 画素でよい（検査の既定は 30）
        "body_inset_m": 0.05,  # 前後の梁の、車両の端からの引っ込み（steam_loco.py の XE。連結器の頭だけが端まで出る）
        "coupler_width_m": 0.44, "coupler_z": (0.98, 1.16),  # 連結器の頭（steam_loco.py の cplf・cplr）
        "real_length_m": 16.5, "standards": "蒸気機関車（炭水車を含む 1 両）",
        "width_m": 2.6, "height_m": 4.5, "floor_m": 0.9, "bogie_width_m": 1.9, "boxes_rows": STEAM_ROWS,
        "freight": "None", "engine_type": "steam", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_steam",
        "payload": 0, "power": 1348, "speed": 112, "gear": 95, "weight": 92,
        "cost": 33722000, "runningcost": 242, "intro_year": 1930, "retire_year": 1968,  # 後継はディーゼル機関車 2 形（1960）・電気機関車 2 形（1956）（#751）
    },
    # 1900 年の小型の蒸気機関車（#1407。案 A のタンク式）。値は pak128 の 3Dampflokomotive（1874 年）。引退年 = 後継（steam_loco）の登場年 1930 + 8
    {
        "name": "pak256_steam_loco_1900", "role": "loco", "dir": "steam_loco_1900", "stem": "steam_loco_1900", "title": "タンク式蒸気機関車", "style": "steam",
        "blender": True,  # 絵は Blender（steam_loco_1900/blender/render_steam_loco_1900.py。#1407）。このスクリプトは表だけ書く
        "player_body": True,  # 水槽・運転室・石炭庫が会社の色1（docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の前照灯・尾灯
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間）
        "body_inset_m": 0.05,  # 前後の梁の、車両の端からの引っ込み（steam_loco_1900.py の XE）
        "coupler_width_m": 0.44, "coupler_z": (0.84, 1.0),  # 連結器の頭（steam_loco_1900.py の cpl。今の客車と同じ高さ）
        "real_length_m": 9.9, "standards": "タンク式蒸気機関車",
        "width_m": 2.4, "height_m": 4.0, "floor_m": 0.72, "bogie_width_m": 1.9, "boxes_rows": STEAM_1900_ROWS,
        "freight": "None", "engine_type": "steam", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_steam",
        "payload": 0, "power": 390, "speed": 55, "gear": 85, "weight": 48,
        "cost": 5147000, "runningcost": 110, "intro_year": 1900, "retire_year": 1938,
    },
    {
        "name": "pak256_passenger_coach", "role": "coach", "dir": "passenger_coach", "stem": "passenger_coach", "title": "客車", "style": "coach",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere",
        "payload": 44, "power": 0, "speed": 115, "gear": 100, "weight": 24,
        "cost": 2969000, "runningcost": 35, "intro_year": 1900, "retire_year": 1961,  # 引退年 = 後継（passenger_coach_2）の登場年 1951 + 10（#699）
        "body": (70, 96, 72), "band": (186, 160, 100), "cab": False,
        "blender": True,  # 絵は Blender（passenger_coach/blender/render_passenger_coach.py。#761）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#815。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#815）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.03,  # 車体の端（屋根・前面の窓・緩衝梁の出）の、車両の端からの引っ込み（parts_gen1.py の XE − Car.end_out）
        "coupler_width_m": 0.5, "coupler_z": (0.82, 0.98),  # 連結器の頭（parts_gen1.py の cph。幅 0.5m、高さ z(0.82)〜z(0.98)）
    },
    # 以下は #669（電気機関車。手本は pak128 の Renfe_270）。煙は出ないので smoke を書かない。
    {
        "name": "pak256_electric_loco", "role": "loco", "dir": "electric_loco", "stem": "electric_loco", "title": "電気機関車", "style": "electric",
        "blender": True,  # 絵は Blender（electric_loco/blender/render_electric_loco.py。#760）。このスクリプトは表だけ書く
        "real_length_m": 13.2, "standards": "電気機関車（パンタグラフ込み）",
        "width_m": 2.4, "height_m": ELEC_TOP, "floor_m": 0.9, "bogie_width_m": 1.8, "boxes_rows": ELEC_ROWS,
        "freight": "None", "engine_type": "electric", "sound": "pak256_railcar.wav",
        "payload": 0, "power": 1323, "speed": 70, "gear": 100, "weight": 102,
        "cost": 42400000, "runningcost": 284, "intro_year": 1930, "retire_year": 1964,  # 引退年 = 後継（electric_loco_2）の登場年 1956 + 8（#734）
        "player_body": True,  # 車体の側面と前面が会社の色1（#817。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓・前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#817）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.15,  # 車体の端の面（運転台の前面）の、車両の端からの引っ込み（electric_loco.py の XE。連結器と緩衝梁は端近くまで）
        "coupler_width_m": 0.56, "coupler_z": (0.84, 1.0),  # 連結器の頭（electric_loco.py の cph）
    },
    {
        # 世代 2（#698）。手本は pak128 の Renfe_Series_316_(Player_Colors)（1955〜1975。docs/vehicles.md の「値の手本」）。
        # gear は手本の dat に書かれていない（makeobj の既定が 100 なので、手本のとおり 100）。大きさ・length は今のディーゼル機関車と同じ（standards.md の 4 章）。
        # 色は朱と淡い灰（今の青の箱形と分ける。見本の承認 2026-12-19）。
        "name": "pak256_diesel_loco_2", "role": "loco", "dir": "diesel_loco_2", "stem": "diesel_loco_2", "title": "ディーゼル機関車 2 形", "style": "loco",
        "real_length_m": 13.2, "standards": "ディーゼル機関車",
        "width_m": 2.2, "height_m": 3.5, "floor_m": 0.9, "bogie_width_m": 1.7,
        "freight": "None", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 0, "power": 1195, "speed": 120, "gear": 100, "weight": 101,
        "cost": 23802000, "runningcost": 129, "intro_year": 1960, "retire_year": 2003,  # 引退年 = 後継（diesel_loco_1995）の登場年 1995 + 8（#1791）
        "body": (160, 80, 52), "band": (172, 176, 176), "cab": True,
        "blender": True,  # 絵は Blender（diesel_loco_2/blender/render_diesel_loco_2.py。#698）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#818。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#818）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.2,  # 車体の端の面（運転室の前面・屋根）の、車両の端からの引っ込み（Blender のモデルの XE。連結器と緩衝梁は端近くまで）
        "coupler_width_m": 0.56, "coupler_z": (0.84, 1.0),  # 連結器の頭（diesel_loco_2.py の cph）
    },
    {
        # 旅客車の世代 2 ① 客車（#699）。手本は pak128 の Passagierwagen（1951〜。docs/vehicles.md の「値の手本」）。値は手本のまま（gear は手本の dat に無く、makeobj の既定 100）。
        # 大きさ・length は今の客車と同じ（20m・2.8m・3.6m。standards.md の「気動車・付随車」）。色は #699 の時点では淡い灰の車体に朱の帯（承認 2026-12-19）。#816 で車体は会社の色1、帯は淡い灰になった（"body"・"band" の値は広軌の検査が使う）。
        "name": "pak256_passenger_coach_2", "role": "coach", "dir": "passenger_coach_2", "stem": "passenger_coach_2", "title": "客車 2 形", "style": "coach",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere",
        "payload": 100, "power": 0, "speed": 140, "gear": 100, "weight": 34,
        "cost": 7462000, "runningcost": 72, "intro_year": 1951,
        "body": (172, 176, 176), "band": (204, 76, 40), "cab": False,
        "blender": True,  # 絵は Blender（passenger_coach_2/blender/render_passenger_coach_2.py。#699）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#816。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#816）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.25,  # 車体の端の、車両の端からの引っ込み（passenger_coach_2.py の XE）
        "coupler_width_m": 0.56, "coupler_z": (0.84, 1.0),  # 連結器の頭（cph。幅 0.56m）
    },
    # 世代 2（#713）。手本は pak128 の Evil_P-100_(front_engine)（動力車。1944〜1974。docs/vehicles.md の「値の手本」）と Evil_P-100_(carriage)（付随車）。
    # 大きさ・length は今の気動車・付随車と同じ（standards.md の 4 章）。色は #713 の時点では朱と淡い灰（承認 2026-12-19）。#816 で車体は会社の色1 になった（"body" の値は広軌の検査が使う）。
    {
        "name": "pak256_railcar_2", "role": "railcar", "dir": "railcar_2", "stem": "railcar_2", "title": "気動車 2 形",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 56, "power": 400, "speed": 100, "gear": 116, "weight": 40,
        "cost": 11498000, "runningcost": 132, "intro_year": 1953, "retire_year": 1985,  # 運行費は手本の 263 の半分（切り上げ）。引退年は広軌の気動車 2 形と同じ（#751）
        "body": (160, 80, 52), "band": (172, 176, 176), "cab": True,
        "blender": True,  # 絵は Blender（railcar_2/blender/render_railcar_2.py。#713）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#816。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓・前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#816）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.04,  # 車体の端の、車両の端からの引っ込み（parts_dmu.py の XE）
        "coupler_width_m": 0.56, "coupler_z": (0.82, 0.98),  # 連結器の頭（cph。幅 0.56m）
    },
    {
        "name": "pak256_railcar_trailer_2", "role": "railcar_trailer", "dir": "railcar_trailer_2", "stem": "railcar_trailer_2", "title": "気動車の付随車 2 形",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere",
        "payload": 102, "power": 0, "speed": 100, "gear": 100, "weight": 25,
        "cost": 3760000, "runningcost": 51, "intro_year": 1953, "retire_year": 1985,  # 気動車 2 形とともに引退（#751）
        "body": (160, 80, 52), "band": (172, 176, 176), "cab": False,
        "blender": True,  # 絵は Blender（railcar_trailer_2/blender/render_railcar_trailer_2.py。#713）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#816。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#816）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.04,  # 車体の端の、車両の端からの引っ込み（parts_dmu.py の XE）
        "coupler_width_m": 0.56, "coupler_z": (0.82, 0.98),  # 連結器の頭（cph。幅 0.56m）
    },
    {
        # 旅客車の世代 2 ③ 電車の電動車（#714）。手本は pak128 の SMC_XT-300_Toasted_Duck（1946〜1973。docs/vehicles.md の「値の手本」）。値は手本のまま（登場年だけ 1950）。
        # 両端運転台・前後同形・屋根の真ん中にパンタグラフ 1 つ。電気の動力種別なので、架線の下でしか走らない。連結の指定は書かない（先頭にも末尾にもなれる。気動車と同じ）。
        # 色は淡い水色の車体に白の帯（見本の承認 2026-12-19）。パンタグラフの先は今の電気機関車と同じ 5.08m（外接枠の高さ）。
        "name": "pak256_emu", "role": "emu", "dir": "emu", "stem": "emu", "title": "電車（電動車）", "style": "electric",
        "real_length_m": 20.0, "standards": "電車の電動車（パンタグラフ込み）",
        "width_m": 2.8, "height_m": ELEC_TOP, "floor_m": 0.9, "bogie_width_m": 2.2, "boxes_rows": EMU_ROWS,
        "freight": "Passagiere", "engine_type": "electric", "sound": "pak256_railcar.wav",
        "payload": 64, "power": 550, "speed": 100, "gear": 110, "weight": 39,
        "cost": 14531000, "runningcost": 252, "intro_year": 1950, "retire_year": 1979,  # 引退年 = 後継（emu_2）の登場年 1971 + 8（#735）
        "blender": True,  # 絵は Blender（emu/blender/render_emu.py。#714）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#814。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓・前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#814）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.2,  # 車体の端の面（運転台の前面）の、車両の端からの引っ込み（parts_emu.py・parts_emu_2.py の xe。連結器と緩衝梁は端まで）
    },
    {
        # 電車の付随車（#714）。手本は pak128 の SMC_XT-301_(car)。動力なし・運転台なし。電動車・付随車の後ろだけにつながる。
        "name": "pak256_emu_trailer", "role": "emu_trailer", "dir": "emu_trailer", "stem": "emu_trailer", "title": "電車の付随車", "style": "coach",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere",
        "payload": 82, "power": 0, "speed": 100, "gear": 100, "weight": 23,
        "cost": 2924000, "runningcost": 39, "intro_year": 1950, "retire_year": 1979,  # 引退年 = 後継（emu_trailer_2）の登場年 1971 + 8（#735）
        "body": (96, 150, 170), "band": (230, 232, 236), "cab": False,
        "blender": True,  # 絵は Blender（emu_trailer/blender/render_emu_trailer.py。#714）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#814。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#814）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.25,  # 車体の端の面（妻）の、車両の端からの引っ込み（parts_emu.py・parts_emu_2.py の xe。連結器と緩衝梁は端まで）
    },
    {
        # 電気機関車の世代 2（#734）。手本は pak128 の Renfe_276_(French)（1956〜1997。120km/h・2208kW・length 8）。値は手本のまま（登場年は手本と同じ 1956）。
        # 前後対称・両端運転台・屋根にパンタグラフ 2 基（先は今の電気機関車と同じ 5.08m。外接枠・boxes_rows は今の電気機関車と同じ）。
        # 色は、もとはからし色の車体に濃い灰の帯と屋根（見本の承認 2026-12-19）。今は会社の色1の車体と淡い灰の帯（#817）。電気の動力種別なので架線の下でしか走らない。煙は出ない。
        "name": "pak256_electric_loco_2", "role": "loco", "dir": "electric_loco_2", "stem": "electric_loco_2", "title": "電気機関車 2 形", "style": "electric",
        "real_length_m": 13.2, "standards": "電気機関車（パンタグラフ込み）",
        "width_m": 2.4, "height_m": ELEC_TOP, "floor_m": 0.9, "bogie_width_m": 1.8, "boxes_rows": ELEC_ROWS,
        "freight": "None", "engine_type": "electric", "sound": "pak256_railcar.wav",
        "payload": 0, "power": 2208, "speed": 120, "gear": 100, "weight": 120,
        "cost": 57442000, "runningcost": 236, "intro_year": 1956, "retire_year": 2008,  # 引退年 = 後継（electric_loco_2000）の登場年 2000 + 8（#1791）
        "blender": True,  # 絵は Blender（electric_loco_2/blender/render_electric_loco_2.py。#734）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#817。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#817）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.2,  # 車体の端の面（運転台の前面）の、車両の端からの引っ込み（electric_loco_2.py の XE。連結器と緩衝梁は端近くまで）
        "coupler_width_m": 0.56, "coupler_z": (0.84, 1.0),  # 連結器の頭（electric_loco_2.py の cph）
    },
    {
        # 電車の世代 2 の電動車（#735）。手本は pak128 の SMC_XT-500_Hot_Duck（1971〜。130km/h・620kW・length 12）。値は手本のまま（登場年は手本と同じ 1971）。
        # 両端運転台・前後同形・屋根の真ん中にパンタグラフ 1 つ（先は今の電車と同じ 5.08m）。電気の動力種別なので、架線の下でしか走らない。連結の指定は書かない（先頭にも末尾にもなれる）。
        # 色は灰緑の銀の車体に赤い帯・濃い灰の屋根（見本の承認 2026-12-20。今の淡い水色と別）。冷房の箱は屋根の色に寄せた（承認の条件）。
        "name": "pak256_emu_2", "role": "emu", "dir": "emu_2", "stem": "emu_2", "title": "電車 2 形（電動車）", "style": "electric",
        "real_length_m": 20.0, "standards": "電車の電動車（パンタグラフ込み）",
        "width_m": 2.8, "height_m": ELEC_TOP, "floor_m": 0.9, "bogie_width_m": 2.2, "boxes_rows": EMU_ROWS,
        "freight": "Passagiere", "engine_type": "electric", "sound": "pak256_railcar.wav",
        "payload": 87, "power": 620, "speed": 130, "gear": 110, "weight": 41,
        "cost": 17865000, "runningcost": 247, "intro_year": 1971, "retire_year": 2013,  # 引退年 = 後継（emu_2005）の登場年 2005 + 8（#1791）
        "blender": True,  # 絵は Blender（emu_2/blender/render_emu_2.py。#735）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#814。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓・前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#814）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.2,  # 車体の端の面（運転台の前面）の、車両の端からの引っ込み（parts_emu.py・parts_emu_2.py の xe。連結器と緩衝梁は端まで）
    },
    {
        # 電車の世代 2 の付随車（#735）。手本は pak128 の SMC_XT-501_(car)。動力なし・運転台なし。電動車・付随車（今のも 2 形も）の後ろだけにつながる。
        "name": "pak256_emu_trailer_2", "role": "emu_trailer", "dir": "emu_trailer_2", "stem": "emu_trailer_2", "title": "電車 2 形の付随車", "style": "coach",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere",
        "payload": 112, "power": 0, "speed": 130, "gear": 100, "weight": 25,
        "cost": 4382000, "runningcost": 45, "intro_year": 1971, "retire_year": 2013,  # 電車 2 形とともに引退（#1791）
        "body": (150, 172, 160), "band": (170, 40, 44), "cab": False,
        "blender": True,  # 絵は Blender（emu_trailer_2/blender/render_emu_trailer_2.py。#735）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#814。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#814）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.25,  # 車体の端の面（妻）の、車両の端からの引っ込み（parts_emu.py・parts_emu_2.py の xe。連結器と緩衝梁は端まで）
    },
    # 世代 3（#1791）。大きさ・length は 2 形と同じ。絵は Blender（形の部品は tools/blender/rail_gen3_parts.py）
    {
        "name": "pak256_rail_diesel_loco_1995", "role": "loco", "dir": "diesel_loco_1995", "stem": "diesel_loco_1995", "title": "ディーゼル機関車 3 形", "style": "loco",
        "real_length_m": 13.2, "standards": "ディーゼル機関車",
        "width_m": 2.2, "height_m": 3.5, "floor_m": 0.9, "bogie_width_m": 1.7,
        "freight": "None", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 0, "power": 1970, "speed": 150, "gear": 95, "weight": 98,
        "cost": 22177000, "runningcost": 98, "intro_year": 1995, "retire_year": 2043,  # 引退年 = 後継（rail_hydrogen_loco）の登場年 2035 + 8（#1791）
        "body": (96, 130, 170), "band": (190, 188, 180), "cab": True,
        "blender": True, "player_body": True, "night_lights": True,
        "gap_trim_m": V.GAP_TRIM_M, "body_inset_m": 0.2,
        "coupler_width_m": 0.56, "coupler_z": (0.84, 1.0),
    },
    # 水素の機関車（#1791 の区切り 3。2035 年）。ディーゼル 3 形の後継。engine_type は diesel のまま（機関車の動力は蒸気・ディーゼル・電気だけ）で、煙は出さない
    {
        "name": "pak256_rail_hydrogen_loco", "role": "loco", "dir": "hydrogen_loco", "stem": "hydrogen_loco", "title": "水素の機関車", "style": "tank",
        # 外接の検査の箱（前から・右からの割合、高さ m）: 車体と、屋根の上のタンクと運転室の屋根（4.1m）。上の端が 8 方向とも絵に合う値
        "boxes_rows": ([(0.0, 1.0, 0.0, 1.0, 0.9, 2.6, (96, 130, 170), "body"), (0.15, 0.85, 0.08, 0.92, 2.6, 4.1, (196, 198, 200), "load")],),
        "real_length_m": 13.2, "standards": "水素の機関車",
        "width_m": 2.2, "height_m": 4.1, "floor_m": 0.9, "bogie_width_m": 1.7,
        "freight": "None", "engine_type": "diesel", "sound": "pak256_railcar.wav",
        "payload": 0, "power": 2100, "speed": 150, "gear": 95, "weight": 98,
        "cost": 26846000, "runningcost": 92, "intro_year": 2035,
        "body": (96, 130, 170), "band": (190, 188, 180), "cab": True,
        "blender": True, "player_body": True, "night_lights": True,
        "gap_trim_m": V.GAP_TRIM_M, "body_inset_m": 0.2,
        "coupler_width_m": 0.56, "coupler_z": (0.84, 1.0),
    },
    {
        "name": "pak256_rail_electric_loco_2000", "role": "loco", "dir": "electric_loco_2000", "stem": "electric_loco_2000", "title": "電気機関車 3 形", "style": "electric",
        "real_length_m": 13.2, "standards": "電気機関車（パンタグラフ込み）",
        "width_m": 2.4, "height_m": ELEC_TOP, "floor_m": 0.9, "bogie_width_m": 1.8, "boxes_rows": ELEC3_ROWS,
        "freight": "None", "engine_type": "electric", "sound": "pak256_railcar.wav",
        "payload": 0, "power": 4680, "speed": 160, "gear": 95, "weight": 117,
        "cost": 43903000, "runningcost": 118, "intro_year": 2000,
        "blender": True, "player_body": True, "night_lights": True,
        "gap_trim_m": V.GAP_TRIM_M, "body_inset_m": 0.2,
        "coupler_width_m": 0.56, "coupler_z": (0.84, 1.0),
    },
    {
        "name": "pak256_rail_emu_2005", "role": "emu", "dir": "emu_2005", "stem": "emu_2005", "title": "電車 3 形（電動車）", "style": "electric",
        "real_length_m": 20.0, "standards": "電車の電動車（パンタグラフ込み）",
        "width_m": 2.8, "height_m": ELEC_TOP, "floor_m": 0.9, "bogie_width_m": 2.2, "boxes_rows": EMU3_ROWS,
        "freight": "Passagiere", "engine_type": "electric", "sound": "pak256_railcar.wav",
        "payload": 88, "power": 1280, "speed": 140, "gear": 110, "weight": 42,
        "cost": 19067000, "runningcost": 188, "intro_year": 2005,
        "blender": True, "player_body": True, "night_lights": True,
        "gap_trim_m": V.GAP_TRIM_M, "body_inset_m": 0.2,
    },
    {
        # 連結の指定は電車 2 形の付随車と同じ（role から couple が埋める）
        "name": "pak256_rail_emu_trailer_2005", "role": "emu_trailer", "dir": "emu_trailer_2005", "stem": "emu_trailer_2005", "title": "電車 3 形の付随車", "style": "coach",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere",
        "payload": 122, "power": 0, "speed": 140, "gear": 100, "weight": 23,
        "cost": 5057000, "runningcost": 37, "intro_year": 2005,
        "body": (190, 190, 184), "band": (96, 130, 170), "cab": False,
        "blender": True, "player_body": True, "night_lights": True,
        "gap_trim_m": V.GAP_TRIM_M, "body_inset_m": 0.25,
    },
    # 高速の電車（#1089）。先頭車 → 中間車（1 両以上。0 両だと収支の上限を超えるので組めない）→ 後ろの先頭車の順にだけつながる
    _express("lead", "高速の電車の先頭車", EXPRESS_LEAD_ROWS, ELEC_TOP, 0.2, engine_type="electric", nose_end="front",
             payload=41, power=840, gear=136, weight=34, cost=12694000, runningcost=130),
    _express("middle", "高速の電車の中間車", EXPRESS_MID_ROWS, EXPRESS_MID_TOP, 0.2, payload=63, power=0, gear=100, weight=29,
             cost=2943000, runningcost=22),
    _express("tail", "高速の電車の後ろの先頭車", EXPRESS_TAIL_ROWS, ELEC_TOP, 0.2, engine_type="electric", nose_end="rear",
             payload=60, power=840, gear=136, weight=44, cost=14885000, runningcost=185),
    # 超高速の電車（#1522）。並びは高速の電車と同じ決まり
    _super("lead", "超高速の電車の先頭車", SUPER_LEAD_ROWS, ELEC_TOP, nose_end="front",
           payload=23, power=1200, weight=46, cost=29124000, runningcost=169),
    _super("middle", "超高速の電車の中間車", SUPER_MID_ROWS, SUPER_MID_TOP, payload=63, power=600, weight=42,
           cost=26487500, runningcost=137),
    _super("tail", "超高速の電車の後ろの先頭車", SUPER_TAIL_ROWS, ELEC_TOP, nose_end="rear",
           payload=56, power=1200, weight=46, cost=38930000, runningcost=226),
]


# 役（role）ごとの、前につなげる役。ここに無い役（loco・railcar・emu）は先頭になれる（連結の指定を書かない）。
# 機関車は engine_type ごとに分ける（loco_steam・loco_diesel・loco_electric）。
LOCO_KINDS = ("loco_steam", "loco_diesel", "loco_electric")
PREV_ROLES = {
    "railcar_trailer": ("railcar", "railcar_trailer", "loco_diesel", "mailvan"),  # 気動車の付随車は、蒸気・電気の機関車と客車の後ろにつながない
    "coach": LOCO_KINDS + ("coach", "mailvan"),
    "mailvan": LOCO_KINDS + ("railcar", "railcar_trailer", "coach", "mailvan"),
    "wagon": LOCO_KINDS + ("mailvan", "wagon"),  # 気動車・付随車・客車の後ろにはつながない
    "emu_trailer": ("emu", "emu_trailer"),  # 電車は電車だけ
    "express_lead": (),  # 高速の電車の先頭車は、前に何もつながない
    "express_middle": ("express_lead", "express_middle"),
    "express_tail": ("express_middle",),
    "super_lead": (),
    "super_middle": ("super_lead", "super_middle"),
    "super_tail": ("super_middle",),
}
# 役ごとの、後ろにつなげる役（ここに無い役は、後ろを指定しない）。() は後ろに何もつながない
NEXT_ROLES = {
    "express_lead": ("express_middle",),
    "express_middle": ("express_middle", "express_tail"),
    "express_tail": (),
    "super_lead": ("super_middle",),
    "super_middle": ("super_middle", "super_tail"),
    "super_tail": (),
}


def kind_of(spec):
    """連結で区別する役。機関車は動力の種類を付ける。"""
    return f"loco_{spec['engine_type']}" if spec["role"] == "loco" else spec["role"]


def couple(vehicles):
    """constraint_prev を、表の並びの順で役（role）から埋める。"""
    for spec in vehicles:
        if spec["role"] in PREV_ROLES:
            spec["constraint_prev"] = [s["name"] for s in vehicles if kind_of(s) in PREV_ROLES[spec["role"]]] or ["none"]
        if spec["role"] in NEXT_ROLES:
            spec["constraint_next"] = [s["name"] for s in vehicles if kind_of(s) in NEXT_ROLES[spec["role"]]] or ["none"]


couple(VEHICLES)


def length_of(spec):
    return V.length_units(spec["real_length_m"])


def dims(spec):
    """車体の (幅, 屋根の高さ, 床の下面, 台車の幅)（実物の m）。辞書に書かなければ気動車の値。検査も同じ値を読む。"""
    return (spec.get("width_m", WIDTH_M), spec.get("height_m", HEIGHT_M), spec.get("floor_m", FLOOR_M),
            spec.get("bogie_width_m", BOGIE_WIDTH_M))


def rows_of(spec):
    """シートの行数（空の絵 + 積んだ絵）。boxes_rows のある貨車はその数、それ以外は積んだ絵の有無で 1 か 2。"""
    if "boxes_rows" in spec:
        return len(spec["boxes_rows"])
    return len(vehicle_art.freight_rows(spec))


def draw_body(c, spec, whole, cx, cy, floor_m, height_m):
    """客車（coach）・機関車（loco）・郵便車（mailvan）の車体の試し描きの箱（絵は Blender）。床から屋根まで車体の長さいっぱいの、車体の色の箱。
    窓・運転室・帯は描かない（世代 1 の気動車・付随車・客車が Blender になって、Pillow の絵を描く車両が無くなった。#761）。"""
    for a, b, k, _ in dv.visible_faces(whole, cx, cy):
        c.quad(a, b, floor_m, height_m, dv.shade(spec["body"], k))
    c.top(whole, height_m, dv.shade(spec["body"], 1.1))  # 屋根


def box_corners(whole, t0, t1, s0, s1):
    """車体の地面の四隅（前の右・前の左・後の左・後の右）から、前から t0〜t1・右から s0〜s1 の箱の四隅を出す（同じ並び）。"""
    fr, fl, bl, br = whole

    def point(t, s):
        return dv.lerp(dv.lerp(fr, br, t), dv.lerp(fl, bl, t), s)

    return (point(t0, s0), point(t0, s1), point(t1, s1), point(t1, s0))


def draw_wagon_parts(c, whole, direction, parts):
    """貨車の箱を奥から重ねる。奥の壁 → 床 → 積み荷 → 手前の壁の順になるよう、中心の奥行き（x + y）、同じなら下の高さの順に描く。"""
    def depth(p):
        box = box_corners(whole, *p[:4])
        return sum(q[0] + q[1] for q in box) / 4

    for part in sorted(parts, key=lambda p: (depth(p), p[4])):
        t0, t1, s0, s1, z0, z1, color, kind = part
        box = box_corners(whole, t0, t1, s0, s1)
        cx = (box[0][0] + box[2][0]) / 2
        cy = (box[0][1] + box[2][1]) / 2
        for a, b, k, _ in dv.visible_faces(box, cx, cy):
            c.quad(a, b, z0, z1, dv.shade(color, k))
        c.top(box, z1, dv.shade(color, 1.0 if kind == "floor" else 1.3 if kind == "load" else 1.15))


def draw_cell(spec, direction, marker, loaded=0):
    """1 方向のセル（512x512、RGBA）を描く。蒸気機関車（style: steam）以外は前後が同じ形で、逆向きに走っても崩れない（蒸気機関車は逆向きだと炭水車が前に出る）。
    loaded は行の番号（0 = 空の絵、1 から積んだ絵）。貨車（style: wagon）だけが行ごとに荷を描き分け、
    客車・機関車・郵便車は空の絵と同じ（積んだ絵を持たない）。"""
    length = length_of(spec)
    width_m, height_m, floor_m, bogie_width_m = dims(spec)
    style = spec.get("style", "coach")
    whole = V.footprint(direction, length, width_m * V.RAIL_WIDTH_SCALE, V.FRONT_UNITS, centered=True)
    bogie = V.footprint(direction, length - 3, bogie_width_m * V.RAIL_WIDTH_SCALE, V.FRONT_UNITS - 1.5, centered=True)
    cx = (whole[0][0] + whole[2][0]) / 2
    cy = (whole[0][1] + whole[2][1]) / 2
    c = vehicle_art.Canvas((PAD, PAD + V.RAIL_WHEEL_DROP_PX), V.RAIL_HEIGHT_SCALE, CELL)
    # 台車のあたり（暗い帯）。車体より狭く、車体の下に隠れる
    for a, b, k, _ in dv.visible_faces(bogie, cx, cy):
        c.quad(a, b, 0.0, floor_m, dv.shade(CHASSIS, k))
    if style == "electric":  # 屋根の上の箱（パンタグラフ・機器）は車体の後に描く（奥行きの順だけだと屋根の板に潜る）
        for above in (False, True):
            draw_wagon_parts(c, whole, direction, [p for p in spec["boxes_rows"][int(loaded)] if (p[4] >= ELEC_ROOF_Z) == above])
    elif "boxes_rows" in spec:
        draw_wagon_parts(c, whole, direction, spec["boxes_rows"][int(loaded)])
    else:
        draw_body(c, spec, whole, cx, cy, floor_m, height_m)
    if marker:
        vehicle_art.draw_marker(c.d, [c.scr(p, 0.0) for p in whole], c.scr((0.0, 0.0), 0.0))
    return c.finish()


def yaml_lines(spec):
    # Blender でない車両（Pillow で描く物）を足すときの分岐も残してある（今の全車両は blender: True）
    length = length_of(spec)
    stem = spec["stem"]
    lines = [
        (f"# {spec['title']}。この表は draw_trains.py が、PNG は {spec['dir']}/blender/render_{stem}.py（Blender）が書き出す。直すときはスクリプトを直して流し直す。"
         if spec.get("blender") else
         f"# {spec['title']}（絵は仮）。この表と PNG は draw_trains.py が書き出す。直すときはスクリプトを直して流し直す。"),
        f"# 実物 {spec['real_length_m']:g}m ÷ 1.65 = {spec['real_length_m'] / V.M_PER_UNIT:.2f} → length {length}（docs/vehicles.md）。",
        ("# 20m の車体は 256 のセルに収まらないので 512 のセルに描く（cell_size と、各絵の位置合わせ）。"
         if spec.get("style", "coach") == "coach" else
         "# 線路の車両は 512 のセルに描く（気動車と同じ。cell_size と、各絵の位置合わせ）。"),
    ]
    lines += vehicle_art.dat_lines(spec, "track", length, cell_size=CELL)
    if "constraint_prev" in spec:  # 先頭にならない車両（連結の指定した物の後ろだけにつながる）
        lines += ["constraint:", "  prev:"]
        lines += [f"    {i}: {name}" for i, name in enumerate(spec["constraint_prev"])]
        if "constraint_next" in spec:
            lines += ["  next:"]
            lines += [f"    {i}: {name}" for i, name in enumerate(spec["constraint_next"])]
    lines += [
        "emptyimage:       # 向きごとの絵（画像名,x の位置合わせ,y の位置合わせ）",
    ]
    for i, direction in enumerate(V.DIRECTIONS):
        lines.append(f"  {direction}: \"{stem}.0.{i},{-PAD},{-PAD}\"")
    lines += vehicle_art.freight_lines(lambda row, i: f'"{stem}.{row}.{i},{-PAD},{-PAD}"', spec.get("freight_types"),
                                       spec.get("freight_image"), "積み荷を積んだ絵（シートの 2 行目）")
    return "\n".join(lines) + "\n"


def draw_sheet(spec, marker=False):
    rows = rows_of(spec)
    sheet = Image.new("RGBA", (CELL * len(V.DIRECTIONS), CELL * rows), (0, 0, 0, 0))
    for row in range(rows):
        for i, direction in enumerate(V.DIRECTIONS):
            sheet.paste(draw_cell(spec, direction, marker, loaded=row), (i * CELL, row * CELL))
    return sheet


def write_vehicle(spec, out, marker=False, trial=False):
    """表と PNG を書く。Blender で描く物（blender: True）は、表だけ書く（PNG は Blender の絵のまま）。
    ただし試し描き（trial。--out で別の場所に書く）では、箱の絵に印を入れた PNG も書く。"""
    os.makedirs(out, exist_ok=True)
    pillow = trial or not spec.get("blender")
    if pillow:
        draw_sheet(spec, marker).save(os.path.join(out, spec["stem"] + ".png"))
    with open(os.path.join(out, spec["stem"] + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(yaml_lines(spec))
    print("wrote", os.path.join(out, spec["stem"] + (".png" if pillow else ".yaml（PNG は Blender）")))


def main():
    ap = argparse.ArgumentParser()
    vehicle_art.add_trial_args(ap)
    args = ap.parse_args()
    for spec in vehicle_art.select(VEHICLES, args.only):
        write_vehicle(spec, args.out or os.path.join(HERE, spec["dir"]), args.marker, trial=args.out is not None)


if __name__ == "__main__":
    main()
