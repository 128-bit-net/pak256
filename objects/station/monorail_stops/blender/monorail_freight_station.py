"""地上のモノレールの貨物の駅（#1114。案は docs/records/2026-12-24_rare-transport-ideas.md の 5）の Blender モデル。MIT License。

桁の脇のコンテナの置き場と、桁と置き場をまたぐ門形のクレーン。クレーンのある升と、置き場だけの升（事務所の小屋・荷を待つ車・街灯・駅名の板）の 2 通りで、
舗装・荷の車の帯・クレーンのレールは同じ位置なので、どの順に並べてもつながる。部品は parts_freight.py、寸法は ../layout.py。
変種は b0〜b7（後ろ）・f0〜f7（前）と雪（_snow）、icon。番号は layout.FREIGHT_COLUMNS（置き場が手前・奥 × クレーンの有無 × 南北・東西）。
- 会社の色1: クレーンの主げたと脚の下の梁の側面、小屋の屋根の縁。色2: 運転室の帯、駅名の板。コンテナは荷物の色（赤茶・青緑・砂色。印や文字は無い）。
- 夜の灯り: 運転室と小屋の窓・主げたの下の作業灯 4 つ・街灯の頭・駅名の板の文字の帯。
高さと列車の通る所は check_monorail_freight.py が見る。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts_freight as F  # noqa: E402
import parts_station  # noqa: E402

D, R = F.D, F.R
VARIANTS = R.SN.with_snow(tuple(f"{k}{i}" for k in "bf" for i in range(len(D.FREIGHT_COLUMNS))) + ("icon",))
CELL = 256
ORIGIN_Y = 192

parts_station.ICON_PAINT = (0.40, 0.117, 0.034)   # 道具の絵の会社の色の面（線路の貨物の駅と同じ橙）

GROUND_BOX = F.FLOOR + 0.01     # 舗装に置いたコンテナの底
STACK = F.BOX_H + 0.02          # 2 段目の底


def crane_tile(s):
    """クレーンのある升。北（西）にコンテナの山、南（東）でクレーンがコンテナをつる。"""
    c = D.STACK_C
    beam_leg, yard_leg = D.CRANE_LEG_C
    s.beam_side()
    F.leg_frame(s, beam_leg, house=s.far)
    s.yard_side()
    F.leg_frame(s, yard_leg, house=not s.far)
    s.container(-7.05, c, GROUND_BOX, "teal")
    if s.far:                    # 奥の向きは列車に隠れるので 2 段
        s.container(-7.05, c, GROUND_BOX + STACK, "rust")
    F.hoist(s, c, "sand")
    s.front()
    F.girders(s)
    F.trolley(s, c)
    F.cab(s, 4.9)


def yard_tile(s):
    """置き場だけの升。北（西）にコンテナの山、南（東）に事務所の小屋。荷の車の帯に、空の台車を引く車が待つ。"""
    c = D.STACK_C
    half = F.C.BOX_HALF_L
    s.yard_side()
    s.container(-9.85, c, GROUND_BOX, "sand", half)
    s.container(-3.45, c, GROUND_BOX, "rust", half)
    s.container(-9.85, c, GROUND_BOX + STACK, "teal", half)
    if s.far:
        s.container(-3.45, c, GROUND_BOX + STACK, "sand", half)
    F.office(s, 6.6, 12.2, 7.75, 11.15)
    F.tractor(s, 3.6, (D.TRUCK_LANE[0] + D.TRUCK_LANE[1]) / 2)
    if s.far:
        R.name_board_side(s, 3.2, 7.55, F.FLOOR, 4.2)
        R.lamp_post(s, 5.4, 12.95, 0.0, 6.6, -1.4, base=0.13)
    else:
        R.name_board_side(s, 3.2, 12.95, 0.0, 2.75)
        R.lamp_post(s, -12.4, 12.95, 0.0, 5.2, -1.4, base=0.13)


def build(variant):
    s = F.YardScene(variant)
    s.back()
    F.ground(s)
    if s.crane:
        F.slot(s, D.CRANE_A, D.STACK_C, 6.35)
    if s.layer == "b" and not s.icon:
        F.beam_cut(s)
    (crane_tile if s.crane else yard_tile)(s)
    return s.finish()
