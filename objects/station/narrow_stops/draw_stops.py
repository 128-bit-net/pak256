"""狭軌の駅（旅客・貨物。地上だけ）の絵と表を書き出す（docs/stations.md・#635）。MIT License。

絵・向きの 16 通り・シートの並び・表の形は、線路の駅の道具（objects/station/rail_stops/draw_stops.py）を読んで使う。
違うのは waytype（narrowgauge_track）と名前、道具の絵の地の色だけ。ホームは標準軌と同じ位置（線路の中心から 2.1m）に置く
（狭軌の道は道床・まくらぎが標準軌と同じ幅で、標準軌のレールだけの道を重ねたときに標準軌の車両が通れる）。高架の駅は作らない。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/station/narrow_stops/draw_stops.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_R = os.path.join(os.path.dirname(HERE), "rail_stops", "draw_stops.py")
_spec = importlib.util.spec_from_file_location("rail_draw_stops", _R)
rs = importlib.util.module_from_spec(_spec)
sys.modules["rail_draw_stops"] = rs
_spec.loader.exec_module(rs)

rs.ICON_BG = (96, 124, 84)  # 狭軌の信号の道具の絵と同じ地の色

STOPS = {
    "narrow_train_station": dict(
        name="pak256_narrow_train_station", back=rs.station_back, front=rs.station_front,
        dat={"waytype": "narrowgauge_track", "enables_pax": 1, "enables_post": 1, "level": 2, "intro_year": 1900},
        note="狭軌の駅（旅客・郵便）。線路の脇の高さ 0.9m のホームに、屋根つきの待合",
    ),
    "narrow_freight_station": dict(
        name="pak256_narrow_freight_station", back=rs.freight_back, front=rs.freight_front,
        dat={"waytype": "narrowgauge_track", "enables_ware": 1, "level": 2, "intro_year": 1900},
        note="狭軌の貨物の駅。線路の脇の高さ 0.9m のホームに、橙の屋根の倉庫と木箱",
    ),
}


def main():
    for key, o in STOPS.items():
        rs.sheet(o).save(os.path.join(HERE, f"{key}.png"))
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(rs.table(key, o))


if __name__ == "__main__":
    main()
