"""モノレールの駅の表を書き出す（docs/stations.md の「モノレールの駅」・#156）。MIT License。

PNG は blender/monorail_station*.py を objects/station/rail_stops/blender/render_rail.py が描く（#848）。寸法は layout.py。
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

STOPS = {
    "monorail_station": dict(
        name="pak256_monorail_station",
        dat={"waytype": "monorail_track", "enables_pax": 1, "level": 4, "intro_year": 1900},
        note="モノレールの駅（旅客）。跨座式の桁の脇の、高さ 2.4m の柱の上のホームと屋根",
    ),
    "monorail_station_elev": dict(
        name="pak256_monorail_station_elev",
        dat={"waytype": "monorail_track", "enables_pax": 1, "level": 4, "intro_year": 1900},
        note="高架のモノレールの駅（旅客）。ホームの四隅の脚が、タイルの両端の門の梁の上に立つ",
    ),
}


def table(key, stop):
    """表の全文。高架の駅は、絵を上へずらした分（ELEV_SHIFT）を画像の指定で下げて戻す。"""
    text = rs.table(key, stop)
    # 線路の手前のホームの向き（0〜7）の後ろの絵は、柱の脚か空で雪が載らないので、雪の季節も夏の絵を指す
    text = re.sub(rf"1: {key}\.3\.([0-7])(?!\d)", rf"1: {key}.0.\1", text)
    if stop is STOPS["monorail_station_elev"]:
        # 夏と雪の絵の指定（道具の絵の「"> 名前"」は当たらない）
        text = re.sub(rf": ({key}\.\d\.\d+)(?=[,}}])", rf': "\1,0,{ELEV_SHIFT}"', text)
    return text.replace("# 駅（docs/stations.md）", "# モノレールの駅（docs/stations.md）", 1)


def main():
    for key, stop in STOPS.items():
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key, stop))


if __name__ == "__main__":
    main()
