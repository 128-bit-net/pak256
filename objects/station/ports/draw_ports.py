"""港（桟橋・岸壁・運河の船着き場・大型船の港）の絵と表を書き出す（docs/stations.md の「港」・#154）。MIT License。絵は仮（箱を数式で描いた物）。

- 縮尺・タイルの座標は objects/city/town_buildings/draw_buildings.py と同じ（1 タイル = 26.4m、高さ 1m = 5.94px）。
- 向き（桟橋・岸壁・突堤は 4 通り）は水のある側。本体の決まりで 0 = 南（+v。画面の左下）、1 = 東（+u。右下）、2 = 北（-v。右上）、
  3 = 西（-u。左上）。
- 桟橋（type=habour）は水に面した 1 段の坂に建てる。水の反対側の辺が 1 段（SLOPE_M）高い。坂の上の端から板の斜路で下り、
  水の側は杭の上の平らな板にする。
- 岸壁（type=dock）は水に面した平らな土地に建てる。コンクリートの敷き面と、水の側の係船柱、陸の側の上屋。
- 運河の船着き場（type=stop・waytype=water）は運河の道の上に建てる。向きは道路の停留所と同じ 8 通り。運河の両脇に板を張る。
- 大型船の船着き場（type=habour・16 通り）と突堤（type=habour・1×5・4 通り）は、床が坂の上の地面と同じ高さ。
  1×5 は 16 通りにできない（本体が奇数の番号で縦横を入れ替えるので、岸に沿って建つ。#537）。
- シートは 向きの数の列 × 3 行（0 行 = 後ろ、1 行 = 前、2 行 = 道具の絵）。突堤は升ごとの 5 行と道具の絵の行。
  セルの名前は <名前>.<行>.<列>。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/station/ports/draw_ports.py
"""
import importlib.util
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


stops = _load("road_draw_stops_for_ports", os.path.join(HERE, "..", "road_stops", "draw_stops.py"))
db = stops.db
import tool_art  # noqa: E402（tools/。道を足すのは draw_buildings）
CELL, CLEAR = db.CELL, db.CLEAR

SLOPE_M = 32 / db.PX_Z  # 地形の 1 段（32px）の高さ（m）
WATER_DIRS = ("s", "e", "n", "w")  # 向き 0〜3 の水のある側
TIMBER = (150, 112, 76)
TIMBER_LIGHT = (176, 138, 98)
PILE = (88, 66, 48)
CONCRETE = (172, 170, 164)
CONCRETE_DARK = (128, 126, 122)
BOLLARD = (52, 54, 60)
SHED = (190, 176, 150)
SHED_ROOF = (112, 76, 64)
POST, SIGN = stops.POST, stops.SIGN


def to_uv(water, s, t):
    """水の向きに合わせた座標。s は陸の端 0 → 水の端 1、t は岸に沿った座標 0〜1。"""
    if water == "s":
        return t, s
    if water == "n":
        return t, 1 - s
    if water == "e":
        return s, t
    return 1 - s, t


def poly(cv, water, pts, rgb):
    """pts は (s, t, 高さ m) の並び。"""
    cv.poly([db.P(*to_uv(water, s, t), z) for s, t, z in pts], rgb)


def box(cv, water, s0, s1, t0, t1, z0, z1, wall, roof):
    u0, v0 = to_uv(water, s0, t0)
    u1, v1 = to_uv(water, s1, t1)
    db.flat_box(cv, min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1), z0, z1, wall, roof)


def boxes_far_to_near(cv, water, items):
    """(s0, s1, t0, t1, z0, z1, 壁, 屋根) を、画面の奥の物から描く。"""
    def depth(item):
        u, v = to_uv(water, (item[0] + item[1]) / 2, (item[2] + item[3]) / 2)
        return u + v

    for item in sorted(items, key=depth):
        box(cv, water, *item)


# ---- 桟橋（坂の岸）----

PIER_DECK = 2.4  # 平らな板の高さ（m。水面から）
PIER_RAMP_END = 0.55  # 斜路の下の端（s）


def pier_back(cv, water):
    t0, t1 = 0.22, 0.78
    # 水の側の板の下の杭
    piles = [(s - 0.02, s + 0.02, t - 0.02, t + 0.02, 0.0, PIER_DECK - 0.4, PILE, PILE)
             for s in (0.70, 0.96) for t in (t0 + 0.03, t1 - 0.03)]
    boxes_far_to_near(cv, water, piles)
    # 坂の上の端から下る斜路
    poly(cv, water, [(0.0, t0, SLOPE_M + 0.1), (0.0, t1, SLOPE_M + 0.1),
                     (PIER_RAMP_END, t1, PIER_DECK), (PIER_RAMP_END, t0, PIER_DECK)], TIMBER)
    # 斜路の横板
    for i in range(1, 8):
        s = PIER_RAMP_END * i / 8
        z = SLOPE_M + 0.1 + (PIER_DECK - SLOPE_M - 0.1) * i / 8
        poly(cv, water, [(s, t0, z), (s, t1, z), (s + 0.008, t1, z), (s + 0.008, t0, z)], PILE)
    # 水の側の平らな板
    box(cv, water, PIER_RAMP_END, 1.0, t0, t1, PIER_DECK - 0.4, PIER_DECK, PILE, TIMBER_LIGHT)
    # 待合の小屋と標識
    items = [(0.60, 0.74, t0 + 0.04, t0 + 0.20, PIER_DECK, PIER_DECK + 2.6, SHED, SHED_ROOF),
             (0.93, 0.945, t1 - 0.06, t1 - 0.045, PIER_DECK, PIER_DECK + 3.0, POST, SIGN)]
    items += [(0.95, 0.99, t - 0.015, t + 0.015, PIER_DECK, PIER_DECK + 0.6, BOLLARD, BOLLARD)
              for t in (t0 + 0.12, t1 - 0.14)]
    boxes_far_to_near(cv, water, items)


# ---- 岸壁（平らな岸）----

QUAY_Z = 1.0


def quay_back(cv, water):
    # 敷き面（タイル全体）。水の側の端は暗い帯
    box(cv, water, 0.0, 1.0, 0.0, 1.0, 0.0, QUAY_Z, CONCRETE_DARK, CONCRETE)
    poly(cv, water, [(0.90, 0.0, QUAY_Z), (0.90, 1.0, QUAY_Z), (1.0, 1.0, QUAY_Z), (1.0, 0.0, QUAY_Z)], CONCRETE_DARK)
    items = [(0.08, 0.38, 0.12, 0.88, QUAY_Z, QUAY_Z + 4.0, SHED, SHED_ROOF)]  # 上屋（陸の側）
    items += [(0.92, 0.96, t - 0.02, t + 0.02, QUAY_Z, QUAY_Z + 0.7, BOLLARD, BOLLARD) for t in (0.12, 0.38, 0.62, 0.88)]
    items += [(0.52, 0.64, 0.20, 0.34, QUAY_Z, QUAY_Z + 1.2, (170, 126, 82), (184, 140, 94)),  # 荷
              (0.56, 0.70, 0.62, 0.74, QUAY_Z, QUAY_Z + 1.0, (170, 126, 82), (184, 140, 94)),
              (0.80, 0.815, 0.90, 0.915, QUAY_Z, QUAY_Z + 4.0, POST, SIGN)]
    boxes_far_to_near(cv, water, items)


# ---- 運河の船着き場（運河の道の上）----

WHARF_FAR = (0.0, 0.14)
WHARF_NEAR = (0.86, 1.0)
WHARF_Z = 0.5


def wharf_back(cv, axis, south_end, north_end):
    stops.platform(cv, axis, south_end, north_end, WHARF_Z, PILE, TIMBER_LIGHT, WHARF_FAR)
    stops.box_a_c(cv, axis, 0.36, 0.60, 0.015, 0.11, WHARF_Z, WHARF_Z + 2.4, SHED, SHED_ROOF)  # 待合の小屋
    stops.box_a_c(cv, axis, 0.14, 0.145, 0.10, 0.115, WHARF_Z, WHARF_Z + 3.0, POST, SIGN)
    for a in (0.24, 0.76):
        stops.box_a_c(cv, axis, a - 0.012, a + 0.012, 0.115, 0.135, WHARF_Z, WHARF_Z + 0.5, BOLLARD, BOLLARD)


def wharf_front(cv, axis, south_end, north_end):
    stops.platform(cv, axis, south_end, north_end, WHARF_Z, PILE, TIMBER_LIGHT, WHARF_NEAR, kerb_up=0.05)


# ---- 大型の船向けの港（#537。水に面した 1 段の坂に建てる）----

# 床は坂の上の地面と同じ高さ（SLOPE_M。水面から）。辺は n/s/e/w（+v が南、+u が東）
LARGE_DECK = (178, 174, 166)
LARGE_JOINT = (160, 156, 148)
LARGE_CURB = (206, 202, 190)
LARGE_WALL = (150, 146, 138)
FENDER = (38, 38, 42)
LARGE_BOLLARD = (44, 46, 52)
BERTH_LINE = (224, 196, 70)
LAMP_POST = (90, 94, 100)
LAMP_HEAD = (236, 232, 200)
OPPOSITE = {"n": "s", "s": "n", "e": "w", "w": "e"}
JETTY_TILES = 5  # 坂の 1 升と水の 4 升


def top(cv, u0, u1, v0, v1, rgb):
    """床の高さの長方形。"""
    cv.poly([db.P(u0, v0, SLOPE_M), db.P(u1, v0, SLOPE_M), db.P(u1, v1, SLOPE_M), db.P(u0, v1, SLOPE_M)], rgb)


def strip(cv, side, width, rgb, inset=0.0, lo=0.0, hi=1.0):
    """床の辺 side に沿った帯。inset は辺からの距離、lo〜hi は辺に沿った範囲。"""
    a, b = inset, inset + width
    u0, u1, v0, v1 = {"n": (lo, hi, a, b), "s": (lo, hi, 1 - b, 1 - a),
                      "w": (a, b, lo, hi), "e": (1 - b, 1 - a, lo, hi)}[side]
    top(cv, u0, u1, v0, v1, rgb)


def wall(cv, side, kind, land):
    """画面に見える面（南と東）の壁。land は陸の側（坂の升だけ。脇の壁は三角になる）。"""
    k = 1.0 if side == "s" else 0.78

    def pt(t, z):
        return db.P(t, 1, z) if side == "s" else db.P(1, t, z)

    # 坂の升の脇は、陸の端で地面が床と同じ高さになる
    low = [0.0, 0.0]
    if land is not None and land not in (side, OPPOSITE[side]):
        low[0 if land in ("w", "n") else 1] = SLOPE_M
    cv.poly([pt(0, low[0]), pt(1, low[1]), pt(1, SLOPE_M), pt(0, SLOPE_M)], db.shade(LARGE_WALL, k))
    cv.poly([pt(0, SLOPE_M - 0.5), pt(1, SLOPE_M - 0.5), pt(1, SLOPE_M), pt(0, SLOPE_M)], db.shade(LARGE_CURB, k))
    if kind == "berth":  # 防舷材
        for t in (0.12, 0.37, 0.63, 0.88):
            z0 = max(1.0, low[0] + (low[1] - low[0]) * t + 0.4)
            if z0 < SLOPE_M - 1.0:
                cv.poly([pt(t - 0.035, z0), pt(t + 0.035, z0),
                         pt(t + 0.035, SLOPE_M - 0.6), pt(t - 0.035, SLOPE_M - 0.6)], FENDER)


def bollards(cv, side, at):
    for t in at:
        u, v = {"n": (t, 0.07), "s": (t, 0.93), "w": (0.07, t), "e": (0.93, t)}[side]
        db.flat_box(cv, u - 0.018, u + 0.018, v - 0.018, v + 0.018, SLOPE_M, SLOPE_M + 0.7,
                    LARGE_BOLLARD, LARGE_BOLLARD)


def deck_tile(cv, edges, land=None):
    """1 升の床と壁。edges の値: "berth"（船が着く辺）・"open"（隣の無い脇）・"land"・"join"（隣へ続く）。"""
    # 隣へ続く脇にも壁を描く。隣がある間は隠れる。隣を壊しても本体は向きを替えないので、そのとき壁が抜けない
    for side in ("e", "s"):
        if edges[side] != "land":
            wall(cv, side, edges[side], land)
    top(cv, 0, 1, 0, 1, LARGE_DECK)
    for x in (0.25, 0.5, 0.75):  # 目地
        top(cv, x - 0.003, x + 0.003, 0, 1, LARGE_JOINT)
        top(cv, 0, 1, x - 0.003, x + 0.003, LARGE_JOINT)

    def ends(side):
        """辺の両端で交わる辺。"""
        return ("w", "e") if side in ("n", "s") else ("n", "s")

    for side, kind in edges.items():
        if kind in ("berth", "open"):
            strip(cv, side, 0.04, LARGE_CURB)
        if kind == "berth":
            first, last = ends(side)
            strip(cv, side, 0.018, BERTH_LINE, inset=0.13, lo=0.13 if edges[first] == "berth" else 0.0,
                  hi=0.87 if edges[last] == "berth" else 1.0)
    for side in ("n", "w", "e", "s"):
        if edges[side] != "berth":
            continue
        first, last = ends(side)
        at = [0.14, 0.5, 0.86]
        # 角の係船柱が重ならないよう、南北の辺の端を内へ寄せる
        if side in ("n", "s") and edges[first] == "berth":
            at[0] = 0.28
        if side in ("n", "s") and edges[last] == "berth":
            at[2] = 0.72
        bollards(cv, side, at)


def lamp(cv, u, v):
    db.flat_box(cv, u - 0.008, u + 0.008, v - 0.008, v + 0.008, SLOPE_M, SLOPE_M + 7.0, LAMP_POST, LAMP_POST)
    db.flat_box(cv, u - 0.025, u + 0.025, v - 0.025, v + 0.025, SLOPE_M + 7.0, SLOPE_M + 7.5, LAMP_HEAD, LAMP_POST)


def berth_layout(layout):
    """1 升の港の向き 16 通りを、水のある側と、脇の辺が開いているかに分ける。

    本体は隣に同じ種類の港があると向きの番号を替える。水の側は 南 15・13・11・9、東 14・12・10・8、
    北 7・5・3・1、西 6・4・2・0。ビット 2（値 2）が立つと東（水が南北）か南（水が東西）の脇が開き、
    ビット 4 が立つと反対の脇が開く。
    """
    water = "s" if layout in (15, 13, 11, 9) else "e" if layout in (14, 12, 10, 8) else \
        "n" if layout in (7, 5, 3, 1) else "w"
    first, second = ("e", "w") if water in ("s", "n") else ("s", "n")
    return water, {first: bool(layout & 2), second: bool(layout & 4)}


def berth_back(cv, layout, k):
    """坂の 1 升の港。"""
    water, sides = berth_layout(layout)
    land = OPPOSITE[water]
    edges = {water: "berth", land: "land"}
    for side, is_open in sides.items():
        edges[side] = "open" if is_open else "join"
    deck_tile(cv, edges, land)


def jetty_back(cv, layout, k):
    """1×5 の突堤の k 番目の升（0 = 坂の升、4 = 先端）。向きは 4 通り。"""
    water = WATER_DIRS[layout]
    land = OPPOSITE[water]
    edges = {side: "open" if k == 0 else "berth" for side in "nesw" if side not in (water, land)}
    edges[land] = "land" if k == 0 else "join"
    edges[water] = "berth" if k == JETTY_TILES - 1 else "join"
    deck_tile(cv, edges, land if k == 0 else None)
    if k in (2, 4):
        lamp(cv, 0.5, 0.5)


PORTS = {
    "pier": dict(
        name="pak256_pier", level=5, type="habour", layouts=4, back=pier_back, front=None,
        note="桟橋。水に面した 1 段の坂に建てる。坂の上から下る斜路と、杭の上の平らな板・待合",
    ),
    "quay": dict(
        name="pak256_quay", level=6,  # ゲームでは 5。makeobj 60.12 は type=dock の level を 1 引いて書く（docs/stations.md）
        type="dock", layouts=4, back=quay_back, front=None,
        note="岸壁。水に面した平らな土地に建てる。高さ 1m の敷き面と上屋・係船柱",
    ),
    "canal_wharf": dict(
        name="pak256_canal_wharf", level=2, type="stop", layouts=8, back=wharf_back, front=wharf_front,
        note="運河の船着き場。運河の道の上に建てる。運河の両脇の板と待合の小屋",
    ),
    "large_berth": dict(
        name="pak256_large_berth", level=5, type="habour", layouts=16, back=berth_back, front=None, by_tile=True,
        icon=15,  # 水が南で、両脇が開いた向き
        note="大型船の船着き場。水に面した 1 段の坂に建てる 1 升。隣に並べると脇がつながる",
    ),
    "large_jetty": dict(
        name="pak256_large_jetty", level=5, type="habour", layouts=4, back=jetty_back, front=None, by_tile=True,
        tiles=JETTY_TILES,
        note="大型船の突堤。水に面した 1 段の坂から水の上へ 4 升のびる（1×5）",
    ),
}


def cell(port, key, layout, k=0, player=True):
    fn = port[key]
    cv = db.Canvas(player=player)
    if fn is not None:
        if port["type"] == "stop":
            fn(cv, *stops.LAYOUT[layout])
        elif port.get("by_tile"):
            fn(cv, layout, k)
        else:
            fn(cv, WATER_DIRS[layout])
    return cv.finish()


def icon_art(port):
    """道具の絵の元。長い港は、水が南の向きの全部の升を画面の並びに重ねる。"""
    n = port.get("tiles", 1)
    if n == 1:
        return cell(port, "back", port.get("icon", 0), player=False)
    art = Image.new("RGB", (CELL + (n - 1) * CELL // 2, CELL + (n - 1) * CELL // 4), CLEAR)
    for k in range(n):  # 奥の升から
        part = cell(port, "back", 0, k, player=False)
        art.paste(part, ((n - 1 - k) * CELL // 2, k * CELL // 4), tool_art.mask(part))
    return art


def icon_row(port):
    """シートの道具の絵の行。1 升の港は後ろ・前・道具の 3 行、長い港は升ごとの行と道具の行。"""
    return port.get("tiles", 1) if port.get("tiles", 1) > 1 else 2


def sheet(port):
    n = port["layouts"]
    out = Image.new("RGB", (CELL * n, CELL * (icon_row(port) + 1)), CLEAR)
    for i in range(n):
        if port.get("tiles", 1) > 1:
            for k in range(port["tiles"]):
                out.paste(cell(port, "back", i, k), (i * CELL, k * CELL))
        else:
            out.paste(cell(port, "back", i), (i * CELL, 0))
            out.paste(cell(port, "front", i), (i * CELL, CELL))
    out.paste(tool_art.tool_icon(icon_art(port), stops.ICON_BG), (0, CELL * icon_row(port)))
    return out


def table(key, o):
    lines = [
        "# 港（絵は仮。docs/stations.md の「港」）。この表と PNG は draw_ports.py が書き出す。",
        "# 1 タイル = 26.4m の縮尺（docs/buildings.md）。",
        "obj: building",
        f"name: {o['name']}",
        "copyright: pak256.LongScale チーム",
        f"# {o['note']}",
        f"type: {o['type']}",
    ]
    if o["type"] == "stop":
        lines.append("waytype: water")
    lines += [
        "enables_pax: 1",
        "enables_post: 1",
        "enables_ware: 1",
        f"level: {o['level']}",  # pak128 の同じ役の港の値（docs/stations.md）
        "intro_year: 1900",
        "noinfo: 1",
        f"dims: 1,{o.get('tiles', 1)},{o['layouts']}",
        f"icon: \"> {key}.{icon_row(o)}.0\"",
        "backimage:        # backimage[向き][y][x][高さ][コマ]",
    ]
    tiles = o.get("tiles", 1)
    for i in range(o["layouts"]):
        if tiles == 1:
            lines.append(f"  {i}: {{0: {{0: {{0: {{0: {key}.0.{i}}}}}}}}}")
            continue
        # 長い港は、奇数の向きで本体が縦横を入れ替える。北・西の向きは、坂の升が並びの終わりになる
        cells = {}
        for k in range(tiles):
            pos = k if i < 2 else tiles - 1 - k
            y, x = (pos, 0) if i % 2 == 0 else (0, pos)
            cells.setdefault(y, {})[x] = f"{key}.{k}.{i}"
        rows = ", ".join(
            f"{y}: {{" + ", ".join(f"{x}: {{0: {{0: {name}}}}}" for x, name in sorted(row.items())) + "}"
            for y, row in sorted(cells.items()))
        lines.append(f"  {i}: {{{rows}}}")
    if o["front"] is not None:
        lines.append("frontimage:")
        for i in range(o["layouts"]):
            lines.append(f"  {i}: {{0: {{0: {{0: {{0: {key}.1.{i}}}}}}}}}")
    return "\n".join(lines) + "\n"


def main():
    for key, o in PORTS.items():
        sheet(o).save(os.path.join(HERE, f"{key}.png"))
        with open(os.path.join(HERE, f"{key}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(key, o))
        print("wrote", o["name"])


if __name__ == "__main__":
    main()
