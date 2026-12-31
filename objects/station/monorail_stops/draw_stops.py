"""モノレールの駅の表を書き出す（docs/stations.md の「モノレールの駅」・#156）。MIT License。

旅客の駅の PNG は blender/monorail_station*.py を objects/station/rail_stops/blender/render_rail.py が描き（#848）、貨物の駅は blender/render_monorail_freight.py が描く。寸法は layout.py。
向きの 16 通り・シートの並び・表の形は、線路の駅の道具（objects/station/rail_stops/draw_stops.py）を読んで使う。
違うのは、ホームを跨座式の車両の床の高さ（地面から 2.4m）に、柱の上の台として置くこと。

使い方（書き出した表は git に入れる）:
    python -X utf8 objects/station/monorail_stops/draw_stops.py
"""
import importlib.util
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rs = _load("rail_draw_stops", os.path.join(os.path.dirname(HERE), "rail_stops", "draw_stops.py"))
D = _load("monorail_station_layout", os.path.join(HERE, "layout.py"))
PLATFORM_Z = D.PLATFORM_Z    # ホームの上面の高さ（車両の検査が読む）
ELEV_SHIFT = D.ELEV_SHIFT    # 高架の駅の絵を上へずらした分（検査が読む）

def freight_column(layout):
    """貨物の駅の絵の番号（0〜15。8 以上が線路の奥。向きとの対応は rail_stops/draw_stops.py の column_of）→ シートの列（layout.py の FREIGHT_COLUMNS）。

    クレーンのある升は、単独（両端）と南・東の端。北・西の端と長い駅の中間は、クレーンの無い升（#1080）。
    """
    shape, side = layout % 8, "far" if layout >= 8 else "near"
    crane = shape in (2, 3, 6, 7)
    return D.FREIGHT_COLUMNS.index((side, ("NS", "EW")[shape % 2], crane))


STOPS = {
    "monorail_freight_station": dict(
        name="pak256_monorail_freight_station",
        clearance=1,  # 絵の上の端から数えた段数（本体の式。#1463）
        dat={"waytype": "monorail_track", "enables_ware": 1, "level": 2, "intro_year": 1930},
        note="モノレールの貨物の駅。桁の脇のコンテナの置き場と門形のクレーン（地上だけ）",
        columns=[freight_column(i) for i in range(16)],
        glow=True,
    ),
    "monorail_station": dict(
        name="pak256_monorail_station",
        dat={"waytype": "monorail_track", "enables_pax": 1, "level": 4, "intro_year": 1930},
        note="モノレールの駅（旅客）。跨座式の桁の脇の、高さ 2.4m の柱の上のホームと屋根",
        summer_back=range(8),  # 手前のホームの向きの後ろの絵は柱の脚だけで雪が載らないので、夏の絵を指す
        glow=True,
    ),
    "monorail_station_elev": dict(
        name="pak256_monorail_station_elev",
        dat={"waytype": "monorail_track", "enables_pax": 1, "level": 4, "intro_year": 1930},
        note="高架のモノレールの駅（旅客）。ホームの四隅の脚が、タイルの両端の門の梁の上に立つ",
        summer_back=range(8),  # 同じ並びで、後ろの絵は空
        glow=True,
    ),
}


def table(key, stop):
    """表の全文。高架の駅は、絵を上へずらした分（ELEV_SHIFT）を画像の指定で下げて戻す。"""
    text = rs.table(key, stop)
    if stop is STOPS["monorail_station_elev"]:
        # カーソルは 16px のずれと合わせる（tools/station_cursors.py の cursor_value）
        text = text.replace(f"cursor: {key}_cursor.0.0,0,-16", f"cursor: {key}_cursor.0.0,0,{ELEV_SHIFT - 16}")
        # 夏と雪の絵の指定（道具の絵の「"> 名前"」は当たらない）
        text = re.sub(rf": ({key}\.\d\.\d+)(?=[,}}])", rf': "\1,0,{ELEV_SHIFT}"', text)
        text = text.replace(',0,256"', f',0,{256 + ELEV_SHIFT}"')   # 床の光の絵（#1288）も同じだけ下げる
    if stop is STOPS["monorail_freight_station"]:  # 貨物の駅だけは自分の描画スクリプトを持つ
        text = text.replace("rail_stops/blender/render_rail.py", "monorail_stops/blender/render_monorail_freight.py")
    return text.replace("# 駅（docs/stations.md）", "# モノレールの駅（docs/stations.md）", 1)


def main():
    for key, stop in STOPS.items():
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key, stop))


if __name__ == "__main__":
    main()
