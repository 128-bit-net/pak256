"""大型の港の升ごとの辺と向き（#537・#849）。MIT License。依存なし（Blender の中でも Pillow の外でも読める）。

辺は n・e・s・w（+v が南、+u が東）。値: "berth"（船が着く辺）・"open"（隣の無い脇）・"land"（陸の側）・"join"（隣へ続く）。
"""
OPPOSITE = {"n": "s", "s": "n", "e": "w", "w": "e"}
WATER_DIRS = ("s", "e", "n", "w")  # 桟橋・岸壁・突堤の向き 0〜3 の水のある側
JETTY_TILES = 5  # 坂の 1 升と水の 4 升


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


def berth_edges(layout):
    """(辺の表, 陸の側)。"""
    water, sides = berth_layout(layout)
    land = OPPOSITE[water]
    edges = {water: "berth", land: "land"}
    for side, is_open in sides.items():
        edges[side] = "open" if is_open else "join"
    return edges, land


def jetty_edges(layout, k):
    """1×5 の突堤の k 番目の升（0 = 坂の升、4 = 先端）の (辺の表, 陸の側（坂の升だけ。ほかは None））。"""
    water = WATER_DIRS[layout]
    land = OPPOSITE[water]
    edges = {side: "open" if k == 0 else "berth" for side in "nesw" if side not in (water, land)}
    edges[land] = "land" if k == 0 else "join"
    edges[water] = "berth" if k == JETTY_TILES - 1 else "join"
    return edges, (land if k == 0 else None)
