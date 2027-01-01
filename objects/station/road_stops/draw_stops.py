"""道路の停留所（バス停・トラックの荷役所）の表を書き出す（docs/stations.md）。pak256 の物（#94。AMI の停留所には頼らない）。MIT License。

絵（PNG）は Blender で描く（blender/render_bus_stop.py・render_truck_stop.py。#846）。このスクリプトは表（.yaml）と、両側に待合室のあるバス停の絵（bus_stop_both.png。バス停の絵を組む）を書く。下の cell・sheet（箱を PIL で描く部品）は
路面電車の停留所と、道具の絵の検査（tools/test_tool_art.py）が読むので残してある。置き場の決まり（LINE_FAR・FAR・NEAR など）は Blender のモデルもこれに合わせる。

- 縮尺・タイルの座標は objects/city/town_buildings/draw_buildings.py と同じ（1 タイル = 26.4m、高さ 1m = 5.94px）。
- 停留所は 1x1 タイル。道路の向きごとに 8 通り（本体の決まり。0 NS 中、1 EW 中、2 NS 南端、3 EW 東端、4 NS 北端、5 EW 西端、
  6 NS 両端、7 EW 両端）。NS は v の向き（左下）、EW は u の向き（右下）。南は +v、東は +u。
  バス停は 16 通り（#1319）。8〜15 は 0〜7 と同じ並びで、待合室が道の手前の側にある（本体は、道路に直交する向きの隣に向きのある
  停留所があれば、その反対の側を選ぶ。無ければ 0〜7）。荷役所は 8 通りのまま。
- 絵は 後ろ（車の下）と 前（車の上）の 2 枚に分ける。シートは 8 列（向き。バス停は 16 列）× 5 行（0 行 = 後ろ、1 行 = 前、2 行 = 道具の絵、3・4 行 = 雪の後ろ・前）。
  セルの名前は <名前>.<行>.<列>。道具の絵（icon）は 2 行 0 列。
- 道路そのものは描かない（道路は infra/ の pak256 の物）。街の道路（pak256_road_city）の縁石の外端は中心から 9.0m、軸に直交する
  c で 0.159 と 0.841。街どうしの道路（pak256_road_inter）の白線は 0.172 で、より内側にある（#334）。設備はこの外（歩道・路肩）に置く。
  奥の側（c が小さい側）に待合・小屋を置く（高い物は画面の上へ伸びるので、道路に重ならない。車より奥なので後ろの絵）。
  手前の側（c が大きい側）には何も置かない（前の絵は空）。背の高い物は画面で道路に重なり、低い歩道の帯は歩道の無い道で草の上に浮く（#1697）。
  バス停の 8〜15 だけは、手前の側に壁の無い待合室を置く（屋根の道路側の縁が、手前の車線の足元に少し重なる。#1319）。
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
import lights  # noqa: E402（tools/）

CELL = db.CELL
CLEAR = db.CLEAR
LAYOUTS = 8  # 道路の向きと連なりの端の組の数。停留所の向きの数は STOPS の layouts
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
# 縁石の外の帯（c の範囲）。FAR = 奥の側（待合・小屋）、NEAR = 手前の側（表の帯。描く絵は空）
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
        name="pak256_bus_stop", back=bus_back, front=near_walk, layouts=16,
        dat={"waytype": "road", "enables_pax": 1, "enables_post": 1, "level": 2, "intro_year": 1950},
        note="バス停。旅客と郵便。道路の片側に会社の色の屋根の待合（高さ 2.9m）のある歩道、反対の側には何も置かない。向き 0〜7 は待合が奥、8〜15 は手前",
        glow=True,
    ),
    "truck_stop": dict(
        name="pak256_truck_stop", back=truck_back, front=near_walk, layouts=8,
        dat={"waytype": "road", "enables_ware": 1, "level": 3, "intro_year": 1950},
        note="トラックの荷役所。貨物。道路の奥の側に高さ 1m の積み降ろし場と会社の色の屋根の小屋と木箱",
    ),
}

# 1900〜1949 年の古い姿（#1476）。値は今の物と同じで、名前・絵・建てられる年だけが違う。今の物は 1950 年から
OLD_YEARS = {"intro_year": 1900, "retire_year": 1950}
STOPS["bus_stop_wood"] = dict(STOPS["bus_stop"], name="pak256_bus_stop_wood", dat=dict(STOPS["bus_stop"]["dat"], **OLD_YEARS),
                              note="バス停（木造）。れんがの腰と板壁の待合小屋。破風と軒の縁が会社の色。向き 0〜7 は待合が奥、8〜15 は手前")
STOPS["truck_stop_brick"] = dict(STOPS["truck_stop"], name="pak256_truck_stop_brick", dat=dict(STOPS["truck_stop"]["dat"], **OLD_YEARS),
                                 note="トラックの荷役所（れんが）。れんがの積み降ろし場と荷小屋。破風と軒の縁が会社の色")


# 両側に待合室のあるバス停（#1319）。絵は描かず、バス停のシートの升を組む: 後ろ = 向き 0〜7 の後ろ（奥の待合室）、前 = 向き 8〜15 の前（手前の待合室）。
# バス停の絵を描き直したら、このスクリプトを流し直す。値段と容量は level 4（pak128 の旅客と郵便の両方を扱う大きいバス停）。
BOTH = dict(
    name="pak256_bus_stop_both", layouts=LAYOUTS, png="draw_stops.py（バス停の絵を組む） ",
    dat={"waytype": "road", "enables_pax": 1, "enables_post": 1, "level": 4, "intro_year": 1950},
    note="両側に待合室のあるバス停。旅客と郵便。1 車線の道の奥と手前の両方に会社の色の屋根の待合室がある",
    glow=True,
)


ICON_NEAR_SHIFT = (-64, -32)   # 道具の絵: 手前の待合室を、道と直交する向きに画面で左上へ寄せる
ICON_CROP = (38, 90, 166, 218)  # 道具の絵: 2 つの待合室の所を切り出す


BOTH_OLD = dict(BOTH, name="pak256_bus_stop_both_wood", dat=dict(BOTH["dat"], **OLD_YEARS),
                png="draw_stops.py（木造のバス停の絵を組む） ", note="両側に待合室のあるバス停（木造）。旅客と郵便")


def both_sheet(path=None, icon_shift=ICON_NEAR_SHIFT, icon_crop=ICON_CROP):
    """停留所のシート（16 列。既定はバス停）から、両側に待合室のある停留所のシート（8 列 × 5 行）を組む（路面電車の停留所も使う）。道具の絵は向き 0 の奥の後ろと手前の前を重ねた物。
    道具の絵の床には、灯りの重ねる絵を昼の見え方で重ねる（下の絵の打ち消しで床が明るく出るのを戻す。#1359・#1363）。"""
    src = Image.open(path or os.path.join(HERE, "bus_stop.png")).convert("RGB")
    box = lambda row, col: (col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL)
    glow = stop_glow(path)
    out = Image.new("RGB", (CELL * LAYOUTS, CELL * (SNOW_ROW + 2)), CLEAR)
    for row, shift in ((0, 0), (1, LAYOUTS), (SNOW_ROW, 0), (SNOW_ROW + 1, LAYOUTS)):
        for i in range(LAYOUTS):
            out.paste(src.crop(box(row, i + shift)), box(row, i)[:2])

    def floor(season, i):
        """手前の待合室の向き（8 + i）の後ろの絵へ移した床（光の掛かる画素。render_bus_stop.py。#1288）と、その印。"""
        cell = src.crop(box(season * SNOW_ROW, LAYOUTS + i))
        mask = glow.crop(box(season, LAYOUTS + i)).getchannel("A").point(lambda a: 255 if a else 0)
        return cell, mask

    for season in (0, 1) if glow else ():
        for i in range(LAYOUTS):
            cell, mask = floor(season, i)
            out.paste(cell, box(season * SNOW_ROW, i)[:2], mask)
    art = src.crop(box(0, 0))
    front = src.crop(box(1, LAYOUTS))
    if glow:
        cell, mask = floor(0, 0)
        front.paste(cell, (0, 0), mask)
    if glow:
        day_glow(art, glow.crop(box(0, 0)))
        day_glow(front, glow.crop(box(0, LAYOUTS)))
    near = Image.new("RGB", (CELL, CELL), CLEAR)
    near.paste(front, icon_shift)  # 車道の幅を詰めて、2 つの待合室を寄せる
    art.paste(near, (0, 0), Image.frombytes("L", near.size, bytes(0 if px == CLEAR else 255 for px in near.get_flattened_data())))
    out.paste(tool_art.tool_icon(art.crop(icon_crop), ICON_BG), (0, CELL * 2))
    return out


def day_glow(img, over):
    """RGB の升 img に、床の灯りの重ねる絵 over を本体の式で重ねる（昼の見え方）。"""
    px, src = img.load(), over.load()
    color = lights._rgb(lights.GLOW_COLOR)
    for y in range(img.height):
        for x in range(img.width):
            a = src[x, y][3]
            if a and px[x, y] != CLEAR:
                px[x, y] = tuple(lights._blend(px[x, y][c], color[c], lights.level(a)) for c in range(3))


def stop_glow(path=None):
    """停留所のシート path（既定はバス停）の床の灯りのシート（16 列 × 夏・雪の 2 行）。灯りの絵の無い停留所は None。"""
    path = os.path.splitext(path or os.path.join(HERE, "bus_stop.png"))[0] + "_glow.png"
    return Image.open(path).convert("RGBA") if os.path.isfile(path) else None


def both_glow(path=None):
    """両側に待合室のある停留所の床の灯りのシート: 向き 0〜7（奥の待合室の下）と 8〜15（手前の待合室の下）を重ねる。"""
    src = stop_glow(path)
    far, near = (src.crop((x, 0, x + CELL * LAYOUTS, src.height)) for x in (0, CELL * LAYOUTS))
    return Image.alpha_composite(far, near)


def cell(draw_fn, layout):
    axis, s, n = LAYOUT[layout % LAYOUTS]
    cv = db.Canvas()
    draw_fn(cv, axis, s, n)
    return cv.finish()


def sheet(stop):
    """向き 0〜7 の 8 列 × 5 行のシート（箱を PIL で描く古い作り。検査が読む）。0 行 = 後ろ、1 行 = 前、2 行 = 道具の絵（2 行 0 列）、3・4 行 = 雪の後ろ・前。"""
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
        "# 道路の停留所（docs/stations.md）。この表は draw_stops.py が、PNG は " + o.get("png", "blender/render_<物>.py（Blender）") + "が書き出す。",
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
    layouts = o.get("layouts", LAYOUTS)
    lines += [
        "noinfo: 1",
        "allow_underground: 2",
        f"dims: 1,1,{layouts}",
        f"icon: \"> {key}.2.0\"",
        f"cursor: {key}_cursor.0.0,0,-16",
        "backimage:        # backimage[向き][y][x][高さ][コマ][季節]。向きの順は draw_stops.py の先頭に書いた",
    ]
    for i in range(layouts):
        upper = f", 1: {{0: {glow_image(key, i)}}}" if glow else ""
        lines.append(f"  {i}: {{0: {{0: {{0: {{0: {image(key, 0, i)}}}{upper}}}}}}}")
    lines.append("frontimage:")
    for i in range(layouts):
        lines.append(f"  {i}: {{0: {{0: {{0: {{0: {image(key, 1, i)}}}}}}}}}")
    return "\n".join(lines) + "\n"


def main():
    for base, key in (("bus_stop", "bus_stop_both"), ("bus_stop_wood", "bus_stop_both_wood")):
        path = os.path.join(HERE, f"{base}.png")
        both_sheet(path).save(os.path.join(HERE, f"{key}.png"))
        both_glow(path).save(os.path.join(HERE, f"{key}_glow.png"))
    for key, o in (*STOPS.items(), ("bus_stop_both", BOTH), ("bus_stop_both_wood", BOTH_OLD)):
        out = HERE
        with open(os.path.join(out, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key, o))


if __name__ == "__main__":
    main()
