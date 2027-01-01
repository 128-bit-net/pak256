"""狭軌の駅（旅客・貨物。地上だけ）の表を書き出す（docs/stations.md・#635）。MIT License。

PNG は線路の駅と同じ Blender のモデル（objects/station/rail_stops/blender/）を rail_stops/blender/render_rail.py が描く（#848）。
違うのは waytype（narrowgauge_track）と名前、道具の絵の地の色だけ。ホームは標準軌と同じ位置（線路の中心から 2.1m）に置く
（狭軌の道は道床・まくらぎが標準軌と同じ幅で、標準軌のレールだけの道を重ねたときに標準軌の車両が通れる）。高架の駅は作らない。

使い方（書き出した表は git に入れる）:
    python -X utf8 objects/station/narrow_stops/draw_stops.py
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_R = os.path.join(os.path.dirname(HERE), "rail_stops", "draw_stops.py")
_spec = importlib.util.spec_from_file_location("rail_draw_stops", _R)
rs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rs)

STOPS = {
    "narrow_train_station": dict(
        name="pak256_narrow_train_station",
        dat={"waytype": "narrowgauge_track", "enables_pax": 1, "enables_post": 1, "level": 2, "intro_year": 1900},
        note="狭軌の駅（旅客・郵便）。線路の脇の高さ 0.9m のホームに、屋根つきの待合",
        glow=True,
    ),
    "narrow_freight_station": dict(
        name="pak256_narrow_freight_station",
        dat={"waytype": "narrowgauge_track", "enables_ware": 1, "level": 2, "intro_year": 1900},
        note="狭軌の貨物の駅。線路の脇の高さ 0.9m のホームに、れんがの壁の倉庫と荷",
        glow=True,
    ),
    **rs.variants("narrowgauge_track", "narrow_", "狭軌の"),   # 行き止まり・両側ホーム・跨線橋（#1086）
    **rs.side_bridge("narrowgauge_track", "narrow_", "狭軌の"),   # 跨線橋の駅（片側ホーム。#1505）
    **rs.platforms("narrowgauge_track", "narrow_", "狭軌の"),   # 屋根の無いホーム・待合室のあるホーム（#1303・#1381）
    **rs.old("narrowgauge_track", "narrow_", "狭軌の"),   # 1900〜1949 年の古い姿（#1520）
    **rs.old_platforms("narrowgauge_track", "narrow_", "狭軌の"),   # 屋根なし・待合の古い姿（#1524）
    **rs.halts("narrowgauge_track", "narrow_", "狭軌の"),   # 小さい無人駅のホーム（#1698）
}
rs.modern(STOPS, "narrow_")


def main():
    for key, o in STOPS.items():
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(rs.table(key, o))


if __name__ == "__main__":
    main()
