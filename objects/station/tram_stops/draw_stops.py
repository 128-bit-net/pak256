"""路面電車の停留所の表を書き出す（docs/stations.md の「路面電車の停留所」・#153）。pak256 の物。MIT License。

絵（PNG）は Blender で描く（blender/render_tram_stop.py。#846）。このスクリプトは表（.yaml）と、両側の待合室の停留所の絵（tram_stop_both.png と床の灯りの tram_stop_both_glow.png。停留所のシートの升を組む）を書く（下の tram_back・ROOFS は位置の決まりの元で、Blender のモデルが同じ値を使う）。

- 道路の停留所（objects/station/road_stops/draw_stops.py）の作りに合わせる（#94・#115・#139）。タイルの座標・向き 0〜7 の並び・
  後ろと前の 2 層・道具の絵・白線の外の帯は、そのスクリプトの関数と定数を読んで使う（写して増やさない）。
- 路面軌道は道路の上にも土の上にも敷けるので、設備はタイルの両脇（道路の縁石の外）に置き、中央（軌道）は空ける。
- 道路の停留所と見分けられるように、待合を 2 つに分け、間に緑の標識を立てる（屋根は会社の色）。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/station/tram_stops/draw_stops.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_R = os.path.join(os.path.dirname(HERE), "road_stops", "draw_stops.py")
_spec = importlib.util.spec_from_file_location("road_draw_stops", _R)
rs = importlib.util.module_from_spec(_spec)
sys.modules["road_draw_stops"] = rs
_spec.loader.exec_module(rs)

ROOF_TRAM = (62, 128, 92)


# 屋根 2 つ（軸の向き a の範囲）。間に停留所の標識を立てる。架線の柱（pak256_tram_catenary。a ≒ 0.064・c ≒ 0.144）は
# 屋根の外（連なりの端の側）に立つ（docs/stations.md の「路面電車の停留所」）
ROOFS = ((0.14, 0.39), (0.61, 0.86))


def tram_back(cv, axis, s, n):
    rs.platform(cv, axis, s, n, 0.15, rs.CONCRETE, rs.CONCRETE, rs.BUS_FAR)  # 奥の歩道（乗り場）
    c0, c1 = 0.030, 0.120
    for a0, a1 in ROOFS:  # 奥（a が小さい側）から描く
        for a in (a0 + 0.02, a1 - 0.02):  # 柱 4 本
            for c in (c0, c1 - 0.02):
                rs.box_a_c(cv, axis, a - 0.01, a + 0.01, c, c + 0.02, 0.15, 2.6, rs.POST, rs.POST)
        rs.box_a_c(cv, axis, a0 + 0.05, a1 - 0.05, c0 + 0.005, c0 + 0.035, 0.15, 0.6, (140, 100, 70), (150, 110, 80))  # ベンチ
        rs.box_a_c(cv, axis, a0, a1, c0 - 0.012, c1 + 0.012, 2.6, 2.9, ROOF_TRAM, ROOF_TRAM)  # 屋根
    rs.box_a_c(cv, axis, 0.50, 0.505, 0.125, 0.130, 0.15, 3.2, rs.POST, rs.SIGN)  # 停留所の標識（判断 262）


STOPS = {
    "tram_stop": dict(
        name="pak256_tram_stop", back=tram_back, layouts=16, glow=True,
        dat={"waytype": "tram_track", "enables_pax": 1, "level": 2, "intro_year": 1950},
        note="路面電車の停留所。旅客。道の片側に会社の色の屋根の待合（高さ 2.9m）2 つのある乗り場（間は停留所の標識）、反対の側には何も置かない。向き 0〜7 は待合が奥、8〜15 は手前",
    ),
}

# 両側に待合室のある停留所（#1320）。絵は描かず、路面電車の停留所のシートの升を組む（rs.both_sheet。向き 0〜7 の後ろと向き 8〜15 の前）。
BOTH = dict(
    name="pak256_tram_stop_both", layouts=rs.LAYOUTS, png="tram_stops/draw_stops.py（路面電車の停留所の絵を組む）が", glow=True,
    dat={"waytype": "tram_track", "enables_pax": 1, "level": 4, "intro_year": 1950},
    note="両側に待合室のある路面電車の停留所。旅客。1 本の軌道の奥と手前の両方に会社の色の屋根の待合室がある",
)


# 1900〜1949 年の古い姿（#1476）。値は今の物と同じ。今の物は 1950 年から
STOPS["tram_stop_wood"] = dict(STOPS["tram_stop"], name="pak256_tram_stop_wood", dat=dict(STOPS["tram_stop"]["dat"], **rs.OLD_YEARS),
                               note="路面電車の停留所（木造）。れんがの腰と板壁の待合小屋 2 つと間の標識。破風と軒の縁が会社の色。向き 0〜7 は待合が奥、8〜15 は手前")
BOTH_OLD = dict(BOTH, name="pak256_tram_stop_both_wood", dat=dict(BOTH["dat"], **rs.OLD_YEARS),
                png="tram_stops/draw_stops.py（木造の停留所の絵を組む）が", note="両側に待合室のある路面電車の停留所（木造）。旅客")


ICON_CROP = (8, 64, 200, 256)  # 道具の絵: 4 つの待合室が入る所を切り出す（寄せ方は rs.ICON_NEAR_SHIFT）


def both_sheet(base="tram_stop"):
    return rs.both_sheet(os.path.join(HERE, f"{base}.png"), icon_crop=ICON_CROP)


def table(key, o):
    lines = rs.table(key, o).split("\n")
    assert lines[0].startswith("# 道路の停留所")
    lines[0] = "# 路面電車の停留所（docs/stations.md）。この表は tram_stops/draw_stops.py が、PNG は " + o.get("png", "blender/render_tram_stop.py（Blender）が") + "書き出す。"
    return "\n".join(lines)


def main():
    for base, key in (("tram_stop", "tram_stop_both"), ("tram_stop_wood", "tram_stop_both_wood")):
        both_sheet(base).save(os.path.join(HERE, f"{key}.png"))
        rs.both_glow(os.path.join(HERE, f"{base}.png")).save(os.path.join(HERE, f"{key}_glow.png"))
    for key, o in (*STOPS.items(), ("tram_stop_both", BOTH), ("tram_stop_both_wood", BOTH_OLD)):
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key, o))


if __name__ == "__main__":
    main()
