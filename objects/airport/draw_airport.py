"""空港の道（滑走路・誘導路）の絵と、道・駅・格納庫の表を書き出す（docs/airport.md・#155）。MIT License。
道の絵は、形をこのスクリプトの way_colour、質感を pavement.py が決める（夏と雪。#940）。他の pak の絵は使わない。
駅と格納庫の絵は Blender で描く（blender/render_airport.py。#901）。このスクリプトは表だけを書く。

- 縮尺・タイルの座標は objects/city/town_buildings/draw_buildings.py と同じ（1 タイル = 26.4m、高さ 1m = 5.94px）。
  u は右下（東）、v は左下（南）。北の辺は v = 0（右上）、西の辺は u = 0（左上）。
- 滑走路・誘導路の絵は、画素の中心がタイルの中（0 <= u < 1, 0 <= v < 1）にある画素だけを塗る。隣のタイルと隙間も重なりも出ない。
- 駅・格納庫は誘導路の行き止まりに置く（向き 4 通り。本体の並びは 0 = 南につながる、1 = 東、2 = 北、3 = 西）。
- 道のカーソルは、置く絵（南北の直線）を 16px 上げて描く。本体は道具のカーソルを地面の菱形より 16px 下げて描く（site/spec/gui.md）。

使い方（numpy と Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/airport/draw_airport.py
"""
import functools
import importlib.util
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OBJECTS = os.path.dirname(HERE)


def _load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(OBJECTS, *path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


db = _load("draw_buildings", "city", "town_buildings", "draw_buildings.py")
pv = _load("pavement", "airport", "pavement.py")
import tool_art  # noqa: E402（tools/。道を足すのは draw_buildings）

CELL = db.CELL
CLEAR = db.CLEAR
COPYRIGHT = "pak256.LongScale チーム"
ICON_BG = (96, 112, 128)
WAY_ICON_BG = (92, 150, 80)  # 道の道具の絵の地は草の色（灰色の舗装が見分けられるように）

# ---- 滑走路・誘導路 ----

# ribi の名前（本体の makeobj の並び。番号は 北 1・東 2・南 4・西 8 の和）
RIBI = ["-", "n", "e", "ne", "s", "ns", "se", "nse", "w", "nw", "ew", "new", "sw", "nsw", "sew", "nsew"]
N, E, S, W = 1, 2, 4, 8

# 形を描く関数が返す色。舗装の色は材料の目印で、絵の色と質感は pavement.py が決める
ASPHALT = (96, 96, 100)
ASPHALT_TAXI = (132, 130, 126)
EDGE_LINE = (226, 226, 222)
YELLOW = (232, 196, 48)

WAYS = {
    # 値は pak128 の初期の滑走路・誘導路（old_runway・old_taxiway）の機能上の数値（docs/airport.md）
    "runway": dict(
        name="pak256_runway", half=0.36, surface=ASPHALT,
        dat={"system_type": 1, "cost": 175000, "maintenance": 3000, "topspeed": 100, "max_weight": 20, "intro_year": 1900},
        note="滑走路（system_type=1）。離着陸する道",
    ),
    "taxiway": dict(
        name="pak256_taxiway", half=0.20, surface=ASPHALT_TAXI,
        dat={"system_type": 0, "cost": 30000, "maintenance": 500, "topspeed": 30, "max_weight": 20, "intro_year": 1900},
        note="誘導路（system_type=0）。地上を走る道。駅と格納庫は誘導路に置く",
    ),
}


def _branch(sides, u, v):
    """滑走路の脇へ出る枝（誘導路の幅）。sides はつながる側のビット。"""
    half = WAYS["taxiway"]["half"]
    for bit, along, across, near in ((N, v, u, v < 0.5), (S, v, u, v >= 0.5), (W, u, v, u < 0.5), (E, u, v, u >= 0.5)):
        if sides & bit and near and abs(across - 0.5) <= half:
            return YELLOW if abs(across - 0.5) < 0.016 else ASPHALT_TAXI
    return None


# 曲がる線の弧の半径（升）。0.5 = 升の辺の真ん中どうしを 1/4 の円で結ぶ
TURN_R = 0.5
AXIS = {N: (0, -1), E: (1, 0), S: (0, 1), W: (-1, 0)}
TURNS = ((N, E), (E, S), (S, W), (W, N))


def turn_line(ribi, u, v, wide):
    """ribi の直角に隣り合う 2 辺の組ごとに、辺の真ん中どうしを弧で結ぶ線（幅の半分 wide）の上か（#1467）。
    半径が 0.5 より小さければ、辺から弧の始まりまではまっすぐ。"""
    r = TURN_R
    for a, b in TURNS:
        if ribi & a and ribi & b:
            x, y = ((u - 0.5) * AXIS[s][0] + (v - 0.5) * AXIS[s][1] for s in (a, b))
            if x >= r:
                hit = abs(y) < wide
            elif y >= r:
                hit = abs(x) < wide
            else:
                hit = abs(math.hypot(x - r, y - r) - r) < wide
            if hit:
                return True
    return False


def junction_line(ribi, u, v, wide):
    """曲がり・T 字・十字の線: まっすぐ抜ける線と、曲がる弧。"""
    if ribi & (N | S) == N | S and abs(u - 0.5) < wide:
        return True
    if ribi & (E | W) == E | W and abs(v - 0.5) < wide:
        return True
    return turn_line(ribi, u, v, wide)


def way_colour(key, ribi, u, v):
    """タイルの座標 (u, v) の色。道でなければ None。"""
    half = WAYS[key]["half"]
    lo, hi = 0.5 - half, 0.5 + half
    runway = key == "runway"
    in_u = lo <= u <= hi
    in_v = lo <= v <= hi
    end = runway and ribi in (N, E, S, W)  # 滑走路の端: つながる側の反対へ延ばし、端の印を描く
    if runway:
        # まっすぐ抜ける滑走路に脇からつながる枝（T 字・十字）は、誘導路の幅と色で描く
        for axis in (N | S, E | W):
            if ribi & axis == axis and ribi != axis:
                main = way_colour(key, axis, u, v)
                return main if main is not None else _branch(ribi & ~axis, u, v)

    if key == "taxiway" and ribi in (N, E, S, W):
        # 行き止まり: 帯の幅はそのままで、升の端まで四角く伸ばす（#1161）。黄色の線はつながる辺から升の真ん中まで
        d = {N: v, S: 1 - v, W: u, E: 1 - u}[ribi]
        across = u if ribi in (N, S) else v
        if not lo <= across <= hi:
            return None
        if d <= 0.5 and abs(across - 0.5) < 0.016 or abs(u - 0.5) < 0.03 and abs(v - 0.5) < 0.03:
            return YELLOW
        return WAYS[key]["surface"]

    arms = []  # 塗る長方形ごとの (軸, 進んだ位置, 軸に直交する位置)。位置はつながる辺からタイルの中へ
    if end:
        d = {N: v, S: 1 - v, W: u, E: 1 - u}[ribi]  # つながる辺からの距離
        across = u if ribi in (N, S) else v
        if d <= 0.94 and lo <= across <= hi:
            arms.append(("end", d, across))
    else:
        if ribi & N and in_u and v < 0.5:
            arms.append(("v", v, u))
        if ribi & S and in_u and v >= 0.5:
            arms.append(("v", v, u))
        if ribi & W and in_v and u < 0.5:
            arms.append(("u", u, v))
        if ribi & E and in_v and u >= 0.5:
            arms.append(("u", u, v))
    centre = in_u and in_v
    if not arms and not centre:
        return None
    if end and not arms:
        return None

    base = WAYS[key]["surface"]
    if end:
        _, d, across = arms[0]
        side = min(across - lo, hi - across)
        if 0.70 <= d <= 0.86 and side > 0.06 and int((across - lo) / 0.08) % 2 == 0:
            return EDGE_LINE  # 滑走路の端の縦じま
        if 0.015 <= side < 0.045:
            return EDGE_LINE
        if abs(across - 0.5) < 0.018 and d < 0.62 and (d * 4) % 1 < 0.6:
            return EDGE_LINE  # 中心の破線
        return base

    if runway:
        # 中心の破線（つながる向きだけ）と、両側の縁の線
        for axis, pos, across in arms:
            if abs(across - 0.5) < 0.018 and (pos * 4) % 1 < 0.6:
                return EDGE_LINE
        if ribi in (N | S, E | W):
            across = u if ribi == (N | S) else v
            if 0.015 <= min(across - lo, hi - across) < 0.045:
                return EDGE_LINE
    else:
        turning = bin(ribi).count("1") > 1 and ribi not in (N | S, E | W)
        corner = turning and bin(ribi).count("1") == 2
        if turning:
            if junction_line(ribi, u, v, 0.016):
                return YELLOW  # 誘導の黄色い線（曲がる所は弧。#1467）
        else:
            for axis, pos, across in arms:
                if abs(across - 0.5) < 0.016:
                    return YELLOW  # 誘導の黄色い線
        if not corner and centre and abs(u - 0.5) < 0.03 and abs(v - 0.5) < 0.03 and ribi:
            return YELLOW
    return base


def ground_cell(colour):
    """colour(u, v) -> 色か None を、画素の中心で調べて地面の菱形に塗る。"""
    img = Image.new("RGB", (CELL, CELL), CLEAR)
    px = img.load()
    for y in range(128, 256):
        for x in range(CELL):
            a, b = (x + 0.5 - 128) / 128, (y + 0.5 - 128) / 64  # a = u - v, b = u + v
            u, v = (b + a) / 2, (b - a) / 2
            if 0 <= u < 1 and 0 <= v < 1:
                c = colour(u, v)
                if c is not None:
                    px[x, y] = db.safe(c)
    return img


MATERIALS = {ASPHALT: pv.ASPHALT, ASPHALT_TAXI: pv.TAXI, EDGE_LINE: pv.WHITE, YELLOW: pv.YELLOW}
WINTER_ROW = 5          # 道のシートの、雪の絵の始めの行


def pave_axis(ribi, corner="bend"):
    """舗装の帯の向き。T 字・十字はまっすぐ抜ける向き（十字は南北）、曲がりは corner。"""
    if ribi & (N | S) == N | S or ribi in (0, N, S):
        return "ns"
    if ribi & (E | W) == E | W or ribi in (E, W):
        return "ew"
    return corner


def way_look(key, ribi):
    """pavement.py に渡す、1 升の形と材料。"""
    half = WAYS[key]["half"]
    colour = functools.partial(way_colour, key, ribi)
    if key == "taxiway":
        return pv.Look(colour, MATERIALS, ribi, under=pv.TAXI)
    return pv.Look(colour, MATERIALS, ribi, pave_axis(ribi), branch=pv.TAXI, rubber=(0.105, 0.055, 0.46, 0.80), guard=(0.015, half))


@functools.lru_cache(maxsize=None)
def way_tiles(key, ribi):
    """1 升の絵 (夏, 雪)。"""
    return pv.tiles(way_look(key, ribi))


def lay_ways(tiles, straight, icon, winter=True, key=None, icon_art=None):
    """道のシート。4 列で、0〜3 行 = 夏（ribi の番号順。行 = 番号 // 4、列 = 番号 % 4）、4 行 = 道具の絵（4.0）とカーソル（4.1）、
    5〜8 行 = 雪（夏と同じ並び。winter = False の物には無い）。"""
    out = Image.new("RGB", (CELL * 4, CELL * (9 if winter else 5)), CLEAR)
    for ribi in range(16):
        for season in range(2 if winter else 1):
            out.paste(tiles(ribi)[season], ((ribi % 4) * CELL, (ribi // 4 + WINTER_ROW * season) * CELL))
    out.paste(icon(tool_art.tool_icon(icon_art or tiles(straight)[0], WAY_ICON_BG, key)), (0, CELL * 4))
    out.paste(tool_art.raised(tiles(straight)[0]), (CELL, CELL * 4))
    return out


def way_images(key, winter=True):
    """道の表の、絵の行。雪の絵は image[向き][1]（書き方は infra/ の道と同じ）。"""
    lines = ["image:            # つながる向き（n 北・e 東・s 南・w 西）ごとの絵" + ("。0 = 夏、1 = 雪" if winter else "（雪でも同じ）")]
    for i, r in enumerate(RIBI):
        ref = f"{key}.{i // 4}.{i % 4}"
        lines.append(f"  \"{r}\": " + (f"{{0: {ref}, 1: {key}.{i // 4 + WINTER_ROW}.{i % 4}}}" if winter else ref))
    return lines + [f"icon: \"> {key}.4.0\"", f"cursor: {key}.4.1"]


def way_sheet(key):
    return lay_ways(functools.partial(way_tiles, key), N | S, lambda icon: icon, key=key)


def way_table(key):
    o = WAYS[key]
    lines = [
        "# 空港の道。この表と PNG は ../draw_airport.py が書き出す（docs/airport.md）。",
        f"# {o['note']}",
        "obj: way",
        f"name: {o['name']}",
        f"copyright: {COPYRIGHT}",
        "waytype: air",
    ]
    lines += [f"{k}: {v}" for k, v in o["dat"].items()] + way_images(key)
    return "\n".join(lines) + "\n"


# ---- ヘリポートの離着陸場（#1081） ----
# 滑走路と同じ扱いの道（system_type=1）。1 升の離着陸場 2 本を通り抜けの乗り場でつなぐか、3 升の真ん中の升の横に誘導路をつなぐ
# （置き方は docs/airport.md）。丸と H は、誘導路がつながる丁字・十字の升（と 1 升だけの離着陸場）に、着地の区域の点線の四角は
# 端の升に描く。ほかの升は、縁の線と灯だけの舗装。

PAD_M = 26.4
PAD_GAP = (13.2 - 12.3) / PAD_M                          # 舗装の縁から升の辺まで（草を残す）
PAD_LINE = (PAD_GAP + 1.0 / PAD_M, PAD_GAP + 1.5 / PAD_M)  # 縁の白い線（升の辺からの距離）
PAD_WHITE_RING = (7.7 / PAD_M, 8.5 / PAD_M)
PAD_YELLOW_RING = (4.75 / PAD_M, 5.3 / PAD_M)
PAD_H = (2.9 / PAD_M, 2.05 / PAD_M, 0.85 / PAD_M)        # H の縦棒の長さの半分・棒の間の半分・線の太さ
PAD_BOX = (0.25, 0.014)   # 端の升の点線の四角（升の中央）: 一辺の長さの半分・線の太さの半分（升）
LAMP = (255, 255, 83)    # 夜に光る特別な色（specialcolors.py の 0xFFFF53）
LAMP_BASE = (60, 62, 66)


def pad_parts(ribi):
    """(舗装が升の辺まで延びる向き, 誘導路の枝の向き, 丸と H を描くか)。"""
    for axis in (N | S, E | W):
        if ribi & axis == axis and ribi != axis:
            return axis, ribi & ~axis, True
    return ribi, 0, ribi == 0


def pad_end_box(ribi, u, v):
    """端の升（つながる向きが 1 つ）の、着地の区域の白い点線の四角の上か（#1168）。"""
    if ribi not in (N, E, S, W):
        return False
    half, wide = PAD_BOX
    du, dv = u - 0.5, v - 0.5
    if abs(max(abs(du), abs(dv)) - half) > wide:
        return False
    t = dv if abs(du) > abs(dv) else du
    return int((t + half + wide) / (2 * (half + wide) / 9)) % 2 == 0     # 1 辺を 9 つに分け、角が線になる


def heliport_colour(ribi, u, v):
    """離着陸場のタイルの座標 (u, v) の色。舗装の外は None。"""
    full, branch, mark = pad_parts(ribi)
    gap = {N: v, S: 1 - v, W: u, E: 1 - u}          # 升の辺からの距離
    along = {N: u, S: u, W: v, E: v}
    closed = [side for side in (N, E, S, W) if not full & side]
    if mark:
        du, dv = u - 0.5, v - 0.5
        if branch & (E | W):                        # H の棒は、誘導線の向きに合わせる
            du, dv = dv, du
        half, wide, w = PAD_H
        if abs(dv) <= half and abs(abs(du) - wide) <= w / 2 or abs(du) <= wide and abs(dv) <= w / 2:
            return EDGE_LINE
        r = ((u - 0.5) ** 2 + (v - 0.5) ** 2) ** 0.5
        if PAD_YELLOW_RING[0] <= r <= PAD_YELLOW_RING[1]:
            return YELLOW
        if PAD_WHITE_RING[0] <= r <= PAD_WHITE_RING[1]:
            return EDGE_LINE
        for side in (N, E, S, W):                   # 誘導路からの線は、外の丸で止める
            if branch & side and abs(along[side] - 0.5) < 0.016 and gap[side] < 0.5 - PAD_WHITE_RING[1]:
                return YELLOW
    if all(gap[side] >= PAD_GAP for side in closed):
        for side in closed:
            cut = branch & side and abs(along[side] - 0.5) <= WAYS["taxiway"]["half"]
            if not cut and PAD_LINE[0] <= gap[side] < PAD_LINE[1] and all(gap[other] >= PAD_LINE[0] for other in closed):
                return EDGE_LINE
        return EDGE_LINE if pad_end_box(ribi, u, v) else ASPHALT
    return _branch(branch, u, v) if branch else None


def pad_lamps(ribi):
    """灯の位置 (u, v)。舗装が升の辺まで延びない辺の縁と、その辺どうしの角。"""
    full = pad_parts(ribi)[0]
    at = (PAD_GAP + 0.48 / PAD_M, 1 - PAD_GAP - 0.48 / PAD_M)
    out = []
    for side, point in ((N, lambda t: (t, at[0])), (S, lambda t: (t, at[1])), (W, lambda t: (at[0], t)), (E, lambda t: (at[1], t))):
        if not full & side:
            out += [point(t) for t in (0.25, 0.75)]
    for a, u in ((W, at[0]), (E, at[1])):
        for b, v in ((N, at[0]), (S, at[1])):
            if not full & (a | b):
                out.append((u, v))
    return out


@functools.lru_cache(maxsize=None)
def heliport_tiles(ribi):
    """1 升の絵 (夏, 雪)。舗装に、低い灯を足す。"""
    look = pv.Look(functools.partial(heliport_colour, ribi), MATERIALS, ribi, under=pv.ASPHALT, branch=pv.TAXI)
    out = []
    for img in pv.tiles(look):
        img = img.copy()
        for u, v in pad_lamps(ribi):
            x, y = round(128 + (u - v) * 128), round(128 + (u + v) * 64)
            img.paste(LAMP_BASE, (x - 2, y - 2, x + 2, y + 1))
            img.paste(LAMP, (x - 1, y - 4, x + 1, y - 2))
        out.append(img)
    return tuple(out)


def heliport_sheet():
    return lay_ways(heliport_tiles, N | S, lambda icon: icon, key="runway", icon_art=heliport_tiles(0)[0])


def heliport_table():
    lines = [
        "# ヘリポートの離着陸場。この表と PNG は ../draw_airport.py が書き出す（docs/airport.md）。",
        "# 滑走路（system_type=1）と同じ扱い。置き方は docs/airport.md",
        "obj: way",
        "name: pak256_heliport",
        f"copyright: {COPYRIGHT}",
        "waytype: air",
    ]
    lines += [f"{k}: {v}" for k, v in WAYS["runway"]["dat"].items()] + way_images("heliport")
    return "\n".join(lines) + "\n"


# ---- 駅（駐機場）と格納庫 ----

# 向きごとの、誘導路がつながる側
SIDES = ["s", "e", "n", "w"]
# 停止の線の位置（つながる辺からの距離。タイル）。どの向きでも升の中央（#1221。ヘリポートの丸〔#1168〕と同じ）。
# 本体は、南・東の辺につながる駅では機体の基準点（胴の真ん中。#560）を升の真ん中で止めるが、北・西の辺につながる駅では
# 出口の辺（ゲームで 0.98）で止めるので、後の向きでは機体が線より半升ほど先に止まる（vehicle_t::hop。docs/airport.md）。
# 駅の絵のモデル（blender/air_stop.py の STOP）も同じ値を持つ（tools/test_air.py が見る）
STOP_AT = 0.50


def from_open(side, along, across):
    """つながる辺からの距離 along と、それに直交する位置 across を (u, v) にする。"""
    return {"s": (across, 1 - along), "n": (across, along), "e": (1 - along, across), "w": (along, across)}[side]


BUILDINGS = {
    "air_stop": dict(
        name="pak256_airport", front=False, lit=True,   # 後ろの絵の 2 枚目が夜の灯り（#964）
        dat=["type: stop", "waytype: air", "enables_pax: 1", "enables_post: 1", "level: 2", "intro_year: 1900", "noinfo: 1",
             "height_clearance: 1  # 上に空けておく段数。絵の上の端から数えた値（本体の式。32px で 1 段。#1463）"],
        note="空港の駅（駐機場とターミナル）。誘導路の行き止まりに置く。向き 4 通り",
    ),
    "heliport_stop": dict(
        name="pak256_heliport_stop", front=False, lit=True,
        dat=["type: stop", "waytype: air", "enables_pax: 1", "enables_post: 1", "enables_ware: 1", "level: 2", "intro_year: 1968", "noinfo: 1",
             "height_clearance: 1  # 上に空けておく段数。絵の上の端から数えた値（本体の式。32px で 1 段。#1463）"],
        note="ヘリポートの乗り場（待合の小屋と吹き流し。#1081）。誘導路の行き止まりに置く。向き 4 通り",
    ),
    "heliport_through": dict(
        name="pak256_heliport_through", front=False, lit=True, layouts=2,
        dat=["type: stop", "waytype: air", "enables_pax: 1", "enables_post: 1", "enables_ware: 1", "level: 2", "intro_year: 1968", "noinfo: 1",
             "height_clearance: 1  # 上に空けておく段数。絵の上の端から数えた値（本体の式。32px で 1 段。#1463）"],
        note="ヘリポートの通り抜けの乗り場（#1168）。まっすぐな誘導路の途中に置く。向き 2 通り（南北・東西）",
    ),
    "heliport_single": dict(
        name="pak256_heliport_single", front=False, lit=True, layouts=2,
        dat=["type: stop", "waytype: air", "enables_pax: 1", "enables_post: 1", "enables_ware: 1", "level: 2", "intro_year: 1968", "noinfo: 1",
             "height_clearance: 1  # 上に空けておく段数。絵の上の端から数えた値（本体の式。32px で 1 段。#1463）"],
        note="ヘリポートの 1 タイルの乗り場（#1197。滑走路なしで離着陸する機体用。OTRP v65 から）。つながりの無い誘導路 1 タイルに置く。向き 2 通り（南北・東西）",
    ),
    "air_floodlight": dict(
        name="pak256_airport_floodlight", front=False, lit=True,
        dat=["type: extension", "waytype: air", "enables_pax: 1", "enables_post: 1", "level: 1", "intro_year: 1950", "noinfo: 1", "needs_ground: 1",
             "height_clearance: 2  # 上に空けておく段数。灯りの絵を足す前に本体が塔の絵から決める値"],
        note="駐機場の照明塔（#1449）。大型の駐機場の角の升などに置く付属の建物。床は駐機場と同じ舗装。向き 4 通り",
    ),
    "air_paving": dict(
        name="pak256_airport_paving", front=False,
        dat=["type: extension", "waytype: air", "enables_pax: 1", "enables_post: 1", "level: 1", "intro_year: 1950", "noinfo: 1", "needs_ground: 1"],
        note="空港の舗装（#1449）。大型の駐機場と同じ舗装だけの付属の建物。照明塔とターミナルの間を続ける。向き 4 通り（絵は同じ）",
    ),
    "air_tower": dict(
        name="pak256_airport_tower", front=False, lit=True, facing="向きは入口（表）の側で、0 北・1 西・2 南・3 東（ターミナルと同じ）",
        dat=["type: extension", "waytype: air", "enables_pax: 1", "enables_post: 1", "level: 2", "intro_year: 1950", "noinfo: 1", "needs_ground: 1",
             "height_clearance: 3  # 上に空けておく段数。灯りの絵を足す前に本体が塔の絵から決める値"],
        note="管制塔（#1451）。角の軸と、外へ開いたガラスの管制室。床は駐機場と同じ舗装。向き 4 通り",
    ),
    "air_depot": dict(
        name="pak256_hangar", front=True,  # 屋根・手前の壁・扉は 4 つの向きとも飛行機の上（#529・#901）
        dat=["type: depot", "waytype: air", "intro_year: 1900", "noinfo: 1"],
        note="格納庫（飛行機の車庫）。誘導路の行き止まりに置く。向き 4 通り",
    ),
}


def seasons(summer, winter):
    """季節ごとの絵の参照。0 = 夏、1 = 雪（雪の気候・雪線の上だけ。街の建物と同じ。docs/buildings.md の「季節の絵（冬）」）。"""
    return f"{{0: {summer}, 1: {winter}}}"


def building_images(key, front, lit=False, layouts=4):
    """1 升の建物の絵の行（シートの並びは blender/render_airport.py）。
    前の絵が無い物は行 0 = 夏・1 = 雪。ある物は、後ろの絵（行 0。舗装と口の中なので雪が無い）が季節で同じ、前の絵が行 1 = 夏・3 = 雪。
    lit の物は、後ろの絵の高さ 1 に、灯りだけの絵（行 3 = 夏・4 = 雪）が足る。本体は高さ 1 の絵を 256px 上に、飛行機より先に描くので、
    256px 下げて高さ 0 の絵に重ねる。前の絵に置くと、駐機中の飛行機の翼と尾翼に灯りが透けて出る（#964）。"""
    lines = ["backimage:        # backimage[向き][y][x][高さ][コマ][季節 0 = 夏、1 = 雪]。向きは 0 南につながる・1 東・2 北・3 西"]
    if layouts == 2:
        lines = [lines[0].split("向きは")[0] + "向きは 0 南北・1 東西"]
    for i in range(layouts):
        light = ", 1: {0: " + seasons(f'"{key}.3.{i},0,{CELL}"', f'"{key}.4.{i},0,{CELL}"') + "}" if lit else ""   # 夜の灯り
        lines.append(f"  {i}: {{0: {{0: {{0: {{0: {seasons(f'{key}.0.{i}', f'{key}.0.{i}' if front else f'{key}.1.{i}')}}}{light}}}}}}}")
    if front:
        lines.append("frontimage:       # 飛行機の上に描く")
        for i in range(4):
            lines.append(f"  {i}: {{0: {{0: {{0: {{0: {seasons(f'{key}.1.{i}', f'{key}.3.{i}')}}}}}}}}}")
    return lines


def building_table(key):
    o = BUILDINGS[key]
    lines = [
        "# 空港の建物。この表は ../draw_airport.py が、PNG は ../blender/render_airport.py（Blender）が書き出す（docs/airport.md）。",
        f"# {o['note']}",
        "obj: building",
        f"name: {o['name']}",
        f"copyright: {COPYRIGHT}",
    ] + o["dat"] + [
        f"dims: 1,1,{o.get('layouts', 4)}",
        f"icon: \"> {key}.2.0\"",
        f"cursor: {key}_cursor.0.0,0,-16",  # tools/station_cursors.py
    ] + building_images(key, o["front"], o.get("lit", False), o.get("layouts", 4))
    text = "\n".join(lines) + "\n"
    return text.replace("向きは 0 南につながる・1 東・2 北・3 西", o["facing"]) if "facing" in o else text


def write(folder, key, img, table):
    out = os.path.join(HERE, folder)
    os.makedirs(out, exist_ok=True)
    if img is not None:   # None は、PNG を Blender で描く物（表だけを書く）
        img.save(os.path.join(out, key + ".png"))
    with open(os.path.join(out, key + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(table)
    print("wrote", folder, key)


def main():
    for key in WAYS:
        write(key, key, way_sheet(key), way_table(key))
    write("heliport", "heliport", heliport_sheet(), heliport_table())
    for key in BUILDINGS:
        write(key, key, None, building_table(key))


if __name__ == "__main__":
    main()
