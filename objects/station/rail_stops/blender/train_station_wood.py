"""1900〜1949 年の旅客駅（pak256_train_station_wood。#1520）の Blender モデル。MIT License。

れんがの擁壁と敷石のホームに、木の柱・スレートの切妻・波形の飾り板の上屋。向き・隣の升とのつなぎ・物の位置は今の駅（train_station.py）と同じ。
会社の色: 軒の帯・飾り板・破風板 = 色1、駅名の板の面 = 色2。部品は parts_rail_old.py。狭軌・広軌の駅も同じモデル。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_rail_old as W  # noqa: E402

VARIANTS = W.SN.with_snow(W.R.VARIANTS)
CELL, ORIGIN_Y = 256, 192


def build(variant):
    s = W.R.RailScene(variant)
    if s.icon:                  # 道具の絵は、単独で置いた形（向き 6）
        s.south = s.north = True
    k = W.RailKit(s)

    def fixtures():
        W.passenger_fixtures(s, k, s.foot)

    s.back()
    W.platform(s, k)
    s.front()
    fixtures()
    s.neighbors(fixtures)
    return s.finish()
