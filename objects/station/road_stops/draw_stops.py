"""道路の停留所（バス停・トラックの荷役所）の表を書き出す（docs/stations.md）。pak256 の物（#94。AMI の停留所には頼らない）。MIT License。

絵（PNG）は Blender で描く（blender/render_bus_stop.py・render_truck_stop.py。#846）。このスクリプトは表（.yaml）だけを書く。下の cell・sheet（箱を PIL で描く部品）は
路面電車の停留所と、道具の絵の検査（tools/test_tool_art.py）が読むので残してある。置き場の決まり（LINE_FAR・FAR・NEAR など）は Blender のモデルもこれに合わせる。

- 縮尺・タイルの座標は objects/city/town_buildings/draw_buildings.py と同じ（1 タイル = 26.4m、高さ 1m = 5.94px）。
- 停留所は 1x1 タイル。道路の向きごとに 8 通り（本体の決まり。0 NS 中、1 EW 中、2 NS 南端、3 EW 東端、4 NS 北端、5 EW 西端、
  6 NS 両端、7 EW 両端）。NS は v の向き（左下）、EW は u の向き（右下）。南は +v、東は +u。
- 絵は 後ろ（車の下）と 前（車の上）の 2 枚に分ける。シートは 8 列（向き）× 5 行（0 行 = 後ろ、1 行 = 前、2 行 = 道具の絵、3・4 行 = 雪の後ろ・前）。
  セルの名前は <名前>.<行>.<列>。道具の絵（icon）は 2 行 0 列。
- 道路そのものは描かない（道路は infra/ の pak256 の物）。街の道路（pak256_road_city）の縁石の外端は中心から 9.0m、軸に直交する
  c で 0.159 と 0.841。街どうしの道路（pak256_road_inter）の白線は 0.172 で、より内側にある（#334）。設備はこの外（歩道・路肩）に置く。
  奥の側（c が小さい側）に待合・小屋を置く（高い物は画面の上へ伸びるので、道路に重ならない。車より奥なので後ろの絵）。
  手前の側（c が大きい側）には低い歩道の帯だけを置く（前の絵）。手前に背の高い物を置くと、画面で道路に重なる。
  バス停の奥の歩道はタイルの端（c = 0）まで伸ばす（BUS_FAR。#139）。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/station/road_stops/draw_stops.py
"""
import importlib.util
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
_B = os.path.join(os.path.dirname(os.path.dirname(HERE)), "city", "town_buildings", "draw_buildings.py")
_spec = importlib.util.spec_from_file_location("draw_buildings", _B)
db = importlib.util.module_from_spec(_spec)
sys.modules["draw_buildings"] = db
_spec.loader.exec_module(db)
import tool_art  # noqa: E402（tools/。道を足すのは draw_buildings）

CELL = db.CELL
CLEAR = db.CLEAR
LAYOUTS = 8  # 向きの数
# 向きごとの (道路の軸, 南（+v）または東（+u）が連なりの端か, 北（-v）または西（-u）が連なりの端か)
LAYOUT = [
    ("NS", False, False), ("EW", False, False),
    ("NS", True, False), ("EW", True, False),
    ("NS", False, True), ("EW", False, True),
    ("NS", True, True), ("EW", True, True),
]

CONCRETE = (172, 170, 164)
KERB = (190, 188, 182)
POST = (88, 92, 98)
ROOF_TRUCK = (96, 104, 112)
# 会社の色にする面の下に描く色。縁の画素は下の色が混ざって残るので、どの会社の色にも合う灰色にする
PLAYER_BASE = (120, 120, 124)
SIGN = (232, 200, 60)

# 街の道路の縁石の外端（c。中心から 9.0m）。この内側（道路の中央の側）には何も置かない
LINE_FAR, LINE_NEAR = 0.159, 0.841
# 縁石の外の帯（c の範囲）。FAR = 奥の側（待合・小屋）、NEAR = 手前の側（低い歩道だけ）
FAR = (0.015, 0.140)
NEAR = (0.860, 0.985)
# バス停の奥の歩道は、タイルの端（c = 0。タイルの外へは出さない）まで伸ばす（#139）。荷役所の積み降ろし場は高さ 1m で
# 奥の縁を覆うので、FAR のまま
BUS_FAR = (0.0, FAR[1])
KERB_UP = 0.2  # 連なりの端の縁の高さ（帯の上へ。m）


def box_a_c(cv, axis, a0, a1, c0, c1, z0, z1, wall, roof, player=False):
    """道路の軸 a（along）と、軸に直交する c（across）で書いた箱を、向きに合わせて描く。player は会社の色にするか。"""
    extra = (True,) if player else ()
    if axis == "NS":  # a = v, c = u
        db.flat_box(cv, c0, c1, a0, a1, z0, z1, wall, roof, *extra)
    else:  # a = u, c = v
        db.flat_box(cv, a0, a1, c0, c1, z0, z1, wall, roof, *extra)


def platform(cv, axis, south_end, north_end, z, wall, roof, band, kerb_up=KERB_UP):
    """道路の脇の帯 band（c の範囲）。連なりの端では、端の手前で止め、帯の上だけに小さな縁を置く（道路はふさがない）。"""
    a0 = 0.05 if north_end else 0.0
    a1 = 0.95 if south_end else 1.0
    box_a_c(cv, axis, a0, a1, band[0], band[1], 0, z, wall, roof)
    if north_end:
        box_a_c(cv, axis, 0.0, 0.05, band[0], band[1], 0, z + kerb_up, KERB, KERB)
    if south_end:
        box_a_c(cv, axis, 0.95, 1.0, band[0], band[1], 0, z + kerb_up, KERB, KERB)


# 手前の側の歩道の帯（前の絵）。高くすると白線に重なって見えるので、低くする
def near_walk(cv, axis, s, n):
    platform(cv, axis, s, n, 0.15, CONCRETE, CONCRETE, NEAR, kerb_up=0.05)


# ---- バス停: 低い歩道に、屋根つきの待合 ----

def bus_back(cv, axis, s, n):
    platform(cv, axis, s, n, 0.15, CONCRETE, CONCRETE, BUS_FAR)  # 奥の歩道
    c0, c1 = 0.030, 0.120
    for a in (0.34, 0.66):  # 柱 4 本
        for c in (c0, c1 - 0.02):
            box_a_c(cv, axis, a - 0.01, a + 0.01, c, c + 0.02, 0.15, 2.6, POST, POST)
    box_a_c(cv, axis, 0.40, 0.60, c0 + 0.005, c0 + 0.035, 0.15, 0.6, (140, 100, 70), (150, 110, 80))  # ベンチ（道路を向く）
    box_a_c(cv, axis, 0.30, 0.70, c0 - 0.012, c1 + 0.012, 2.6, 2.9, PLAYER_BASE, PLAYER_BASE, player=True)  # 屋根は会社の色
    box_a_c(cv, axis, 0.14, 0.145, 0.125, 0.130, 0.15, 3.2, POST, SIGN)  # 停留所の標識


# ---- 荷役所: 高い荷台の高さの積み降ろし場に、小屋と荷 ----

def truck_back(cv, axis, s, n):
    platform(cv, axis, s, n, 1.0, (150, 148, 142), CONCRETE, FAR)  # 奥の積み降ろし場（高さ 1m）
    box_a_c(cv, axis, 0.30, 0.62, 0.022, 0.118, 1.0, 4.2, (150, 160, 170), ROOF_TRUCK)  # 小屋
    box_a_c(cv, axis, 0.68, 0.80, 0.050, 0.126, 1.0, 2.0, (170, 126, 82), (184, 140, 94))  # 荷（木箱）
    box_a_c(cv, axis, 0.14, 0.145, 0.110, 0.125, 1.0, 4.0, POST, SIGN)  # 標識


STOPS = {
    "bus_stop": dict(
        name="pak256_bus_stop", back=bus_back, front=near_walk,
        dat={"waytype": "road", "enables_pax": 1, "enables_post": 1, "level": 2, "intro_year": 1900},
        note="バス停。旅客と郵便。道路の奥の側に会社の色の屋根の待合（高さ 2.9m）のある歩道、手前の側に低い歩道",
        glow=True,
    ),
    "truck_stop": dict(
        name="pak256_truck_stop", back=truck_back, front=near_walk,
        dat={"waytype": "road", "enables_ware": 1, "level": 3, "intro_year": 1900},
        note="トラックの荷役所。貨物。道路の奥の側に高さ 1m の積み降ろし場と会社の色の屋根の小屋と木箱、手前の側に低い歩道",
    ),
}


def cell(draw_fn, layout):
    axis, s, n = LAYOUT[layout]
    cv = db.Canvas()
    draw_fn(cv, axis, s, n)
    return cv.finish()


def sheet(stop):
    """8 列 × 5 行のシート。0 行 = 後ろ、1 行 = 前、2 行 = 道具の絵（2 行 0 列）、3・4 行 = 雪の後ろ・前。"""
    out = Image.new("RGB", (CELL * LAYOUTS, CELL * 3), CLEAR)
    for i in range(LAYOUTS):
        out.paste(cell(stop["back"], i), (i * CELL, 0))
        out.paste(cell(stop["front"], i), (i * CELL, CELL))
    # 道具の絵: 向き 0（NS 中）の後ろ（待合・小屋のある側）だけを使う。手前の歩道まで入れると、収める倍率が下がって小さくなる。
    out.paste(tool_art.tool_icon(cell(stop["back"], 0), ICON_BG), (0, CELL * 2))
    return out


ICON_BG = (84, 104, 134)


def fmt(v):
    return str(v)


SNOW_ROW = 3  # シートの雪の絵の最初の行（道具の絵の行の下）


def image(key, row, i):
    """夏（0）と雪（1）の 2 枚。雪の絵は、雪の気候と雪線の上で使われる（本体の季節の絵の選び方）。"""
    return f"{{0: {key}.{row}.{i}, 1: {key}.{row + SNOW_ROW}.{i}}}"


def glow_image(key, i):
    """床の灯り（#1288）の絵。夏と雪。backimage の高さ 1 に置き、256px 下げて下の絵に重ねる。"""
    return f'{{0: "{key}_glow.0.{i},0,256", 1: "{key}_glow.1.{i},0,256"}}'


def table(key, o):
    lines = [
        "# 道路の停留所（docs/stations.md）。この表は draw_stops.py が、PNG は blender/render_<物>.py（Blender）が書き出す。",
        "# 1 タイル = 26.4m の縮尺（docs/buildings.md）。",
        "obj: building",
        f"name: {o['name']}",
        "copyright: pak256.LongScale チーム",
        f"# {o['note']}",
        "type: stop",
    ]
    for k, v in o["dat"].items():
        lines.append(f"{k}: {fmt(v)}")
    glow = o.get("glow")
    if glow:
        lines.append("height_clearance: 0  # 上に空けておく段数。床の灯りの絵を足す前に本体が絵から決めていた値（2 枚目の絵があると本体は数え直して高くする。#1288）")
    lines += [
        "noinfo: 1",
        "allow_underground: 2",
        f"dims: 1,1,{LAYOUTS}",
        f"icon: \"> {key}.2.0\"",
        f"cursor: {key}_cursor.0.0,0,-16",
        "backimage:        # backimage[向き][y][x][高さ][コマ][季節]。向きの順は draw_stops.py の先頭に書いた",
    ]
    for i in range(LAYOUTS):
        upper = f", 1: {{0: {glow_image(key, i)}}}" if glow else ""
        lines.append(f"  {i}: {{0: {{0: {{0: {{0: {image(key, 0, i)}}}{upper}}}}}}}")
    lines.append("frontimage:")
    for i in range(LAYOUTS):
        lines.append(f"  {i}: {{0: {{0: {{0: {{0: {image(key, 1, i)}}}}}}}}}")
    return "\n".join(lines) + "\n"


def main():
    for key, o in STOPS.items():
        out = HERE
        with open(os.path.join(out, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key, o))


if __name__ == "__main__":
    main()
