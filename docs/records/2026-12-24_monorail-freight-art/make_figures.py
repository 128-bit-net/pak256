"""モノレールの貨物の列車と駅（#1114）の図を作る（numpy と Pillow。Blender は要らない）。MIT License。

    python -X utf8 docs/records/2026-12-24_monorail-freight-art/make_figures.py [仕事 ...]

コミットしたシートを、本体の組み立てと色の落とし方（8 段きざみ・夜の色）をまねて重ねる。ゲームの画面ではない。
重ねる作り（View・cell・label など）は、案の記録の compose.py（../2026-12-24_rare-transport-ideas/）をそのまま使う。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-12-24_rare-transport-ideas"))
import compose as C  # noqa: E402

CAR = "objects/vehicle/monorail"
STATION = "objects/station/monorail_stops/monorail_freight_station.png"
PASSENGER_STATION = "objects/station/monorail_stops/monorail_station.png"
NEAR, FAR, NEAR_YARD, FAR_YARD = 0, 4, 2, 6          # 南北の列（東西は + 1）
SEASONS = (("夏", False, False), ("雪", True, False), ("夜", False, True))


def motor(d):
    return C.cell(f"{CAR}/cargo_motor/cargo_motor.png", C.DIRS.index(d))


def wagon(row):
    return lambda d: C.cell(f"{CAR}/container_wagon/container_wagon.png", C.DIRS.index(d), row)


FREIGHT = [(motor, 6), (wagon(1), 9), (wagon(0), 9), (wagon(1), 9)]       # 動力車 + 貨車 3 両（積・空・積）
PASSENGER = [C.PASSENGER] * 3


def save(im, name):
    im.save(os.path.join(HERE, name), optimize=True)
    print("wrote", name, im.size, flush=True)


def line(v, axis, x, y0, y1, cars, front, tiles=None, snow=False, sheet=STATION, step=1):
    """1 本の線: 桁（y0〜y1 の升）・列車（先頭の前の端が front）・駅（tiles = {升: 列}）。奥の升から、道 → 後ろの絵 → 列車 → 前の絵。
    axis が "NS" なら升は (x, y)、"EW" なら (y, x)。sheet の行は、後ろ 0・前 1・雪の後ろ 3・雪の前 4。"""
    at = (lambda p: (x, p)) if axis == "NS" else (lambda p: (p, x))
    d = "s" if axis == "NS" else "e"
    placed = C.place(cars, front)
    for q in range(y0, y1 + 1, step):
        v.put(C.mono_way(2 if axis == "NS" else 3, snow), *at(q))
        col = (tiles or {}).get(q)
        row = 3 if snow else 0
        if col is not None:
            v.put(C.cell(sheet, col, 0 if sheet == PASSENGER_STATION else row), *at(q))
        for art, _, p in reversed(placed):
            if round(p) == q:
                v.put(art(d), *at(p))
        if col is not None:
            v.put(C.cell(sheet, col, row + 1), *at(q))


def train_view(cars, snow, night, w=340, h=216, ox=52, oy=180):
    v = C.View(w, h, ox, oy, snow, night)
    line(v, "NS", 0, -4, 2, cars, 0.25, snow=snow)
    return v.image()


def trains():
    """編成（動力車 + 貨車 3 両）と、今の旅客のモノレール。"""
    for scale in (1, 3):
        f = C.lab3 if scale == 3 else C.label
        rows = [[f(train_view(cars, s, n), f"{t}（{k}）") for k, s, n in SEASONS] for cars, t in ((FREIGHT, "動力車 + 貨車 3 両"), (PASSENGER, "今の旅客の車両"))]
        if scale == 1:
            save(C.grid(rows), "train_1x.png")
        else:
            for row, name in zip(rows, ("train_3x.png", "train_passenger_3x.png")):
                save(C.grid([row]), name)


def station_view(tiles, axis, snow, night, w=320, h=236, ox=196, oy=104, cars=FREIGHT, front=1.42):
    v = C.View(w, h, ox, oy, snow, night)
    line(v, axis, 0, -4, 4, cars, front, dict(enumerate(tiles)), snow)
    return v.image()


def stations():
    """駅（クレーンの無い升とある升の 2 升）と編成。手前・奥 × 夏・雪・夜。"""
    for scale in (1, 3):
        f = C.lab3 if scale == 3 else C.label
        for side, a, b in (("手前", NEAR_YARD, NEAR), ("奥", FAR_YARD, FAR)):
            row = [f(station_view((a, b), "NS", s, n), f"置き場が{side}（{k}）") for k, s, n in SEASONS]
            save(C.grid([row]), f"station_{'near' if side == '手前' else 'far'}_{scale}x.png")


def station_shapes():
    """列車の無い駅。南北・東西 × 手前・奥。クレーンのある升を北（西）に置いた並びと、3 升の並び。"""
    r = []
    for side, a, b in (("手前", NEAR, NEAR_YARD), ("奥", FAR, FAR_YARD)):
        r.append([C.lab3(station_view((a, b), "NS", False, False, cars=[]), f"南北・{side}（クレーンが北）"),
                  C.lab3(station_view((b + 1, a + 1), "EW", False, False, ox=124, cars=FREIGHT), f"東西・{side}（列車あり）")])
    save(C.grid(r), "station_axes_3x.png")
    r = [C.label(station_view((a, b, a), "NS", s, False, w=420, h=280, ox=260, oy=90, front=2.42), f"3 升（クレーン・置き場・クレーン。{t}・{k}）")
         for t, a, b in (("手前", NEAR, NEAR_YARD), ("奥", FAR, FAR_YARD)) for k, s, _ in SEASONS[:2]]
    save(C.grid([r[:2], r[2:]]), "station_three_1x.png")


def beside_passenger():
    """今の旅客の駅と車両の横に並べる。"""
    for (k, snow, night), name in zip(SEASONS, ("summer", "snow", "night")):
        v = C.View(1080, 470, 520, 160, snow, night)
        lines = ((-2, PASSENGER, 1.3, {0: 4, 1: 2}, PASSENGER_STATION), (0, FREIGHT, 1.42, {0: NEAR_YARD, 1: NEAR}, STATION),
                 (2, FREIGHT, 1.42, {0: FAR_YARD, 1: FAR}, STATION))
        for x, cars, front, tiles, sheet in lines:
            line(v, "NS", x, -5, 6, cars, front, tiles, snow, sheet)
        save(C.label(v.image(), f"左から 今の旅客の駅・貨物の駅（置き場が手前）・貨物の駅（置き場が奥）（等倍・{k}）", 1, 20, 34), f"beside_{name}_1x.png")


def directions():
    """8 方向（動力車・貨車の空と積み）。真横（sw・ne）は斜めの桁の上、正面（se・nw）は桁なし。"""
    rows = []
    for art, t in ((motor, "動力車"), (wagon(0), "貨車・空"), (wagon(1), "貨車・積み")):
        r = []
        for d in C.DIRS:
            ox, oy = {"s": (48, 86), "n": (92, 66), "w": (48, 66), "e": (92, 86), "sw": (28, 78), "ne": (112, 78), "se": (70, 92), "nw": (70, 66)}[d]
            v = C.View(140, 112, ox, oy)
            if d in "sn":
                C.beam_ns(v, -2, 2)
            elif d in "we":
                for x in range(-2, 3):
                    v.put(C.mono_way(3), x, 0)
            elif d in ("sw", "ne"):
                for i in range(-2, 3):
                    v.put(C.mono_way(1, row=2), -i, i)
                    v.put(C.mono_way(3, row=2), -i - 1, i)
            v.put(art(d), *((-0.25, -0.25) if d in ("sw", "ne") else (0, 0)))
            r.append(C.label(v.image(), f"{t} {d}", 2, 16, 26))
        rows += [r[:4], r[4:]]
    save(C.grid(rows), "directions_2x.png")


def colors():
    """会社の色を替えた組。"""
    table = [*zip(C.PC1, C.RED), *zip(C.PC2, C.GREY)]
    r = []
    for t, k in ((None, "青 + 黄"), (table, "赤 + 灰")):
        v = C.View(320, 236, 196, 104, table=t)
        line(v, "NS", 0, -4, 4, FREIGHT, 1.42, {0: NEAR_YARD, 1: NEAR})
        r.append(C.label(v.image(), f"会社の色 {k}", 2, 18, 28))
    save(C.grid([r]), "colors_2x.png")


JOBS = {f.__name__: f for f in (trains, stations, station_shapes, beside_passenger, directions, colors)}
if __name__ == "__main__":
    for n in sys.argv[1:] or JOBS:
        JOBS[n]()
