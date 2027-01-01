"""標準軌の大型ホッパ貨車の案 A（#1791。1980 年）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle・Eisenerz・grain）。
腹の下がった箱: 台車を両端に寄せ、その間で側板が地面の近くまで下がる（側面の輪郭は幅の広い T の形）。
2 軸の石炭車（短い箱）と、広軌のホッパ（両端が斜めに切れ上がり、排出口が 3 つ出る）の両方と輪郭で分かれる。
空の絵は、中の両端の棚と、真ん中の深い穴が見える。積んだ絵は bulk_loads の山。
会社の色1 は側板と妻板の外の面だけ（石炭車と同じ決まり）。
"""
import bulk_loads
import gap
import vehicles as V
from common import box, mat, player_paint
from vehicle_parts import hull, side_y
from wagon_parts import bogie, coal_materials, ends, length_m, parse, place

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Kohle", "Eisenerz", "grain")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

# 実物の大きさ（HEIGHT_M は壁の上、FLOOR_M は台枠の下面）
REAL_LENGTH_M = 13.2
WIDTH_M = 2.6
HEIGHT_M = 3.3
FLOOR_M = 0.95
BOGIE_WIDTH_M = 2.0
WHEEL_R, WHEEL_Y, HALF_WB = 0.43, 0.72, 0.8
BOGIE_X = 2.15            # 台車の中心の、車両の端からの位置
SHELF = 1.5               # 台車の上の床の下面（側板の両端の下の縁）
BELLY = 0.36              # 腹の下の縁
BX = (3.5, 4.6)           # 腹の斜めの縁の上・下の、車両の端からの位置
WALL = 0.07


def prism(name, xz, y0, y1, m, P):
    """(x, z) の凸の多角形を y0〜y1 に伸ばした立体"""
    return hull(name, [(x, y, z) for x, z in xz for y in (y0, y1)], m, P)


def hopper(P, m, L, hw):
    e = hw - 0.03
    y = e - WALL
    top = HEIGHT_M - 0.1
    belly = [(-BX[0], SHELF), (-L + BX[0], SHELF), (-BX[1], BELLY), (-L + BX[1], BELLY)]
    for s in (-1, 1):
        for name, ys, mt, d in (("wall", side_y(s, e, -WALL / 2, 0.0), m["body"], 0.0), ("wallin", side_y(s, e, -WALL, -WALL / 2), m["inside"], 0.01)):
            box(f"{name}{s}", -L + 0.03 + d, -0.03 - d, *ys, SHELF, top - d, mt, parent=P)
            prism(f"{name}b{s}", belly, *ys, mt, P)
        box(f"rim{s}", -L + 0.01, -0.01, *side_y(s, e, -WALL - 0.09, 0.03), HEIGHT_M - 0.19, HEIGHT_M, m["light"], bevel=0.02, parent=P)
        for i in range(-3, 4):   # 縦の補強。腹では下まで通す
            x = -L / 2 + 1.72 * i
            box(f"rib{s}{i}", x - 0.1, x + 0.1, *side_y(s, e, 0.0, 0.03), BELLY + 0.1 if abs(i) < 2 else SHELF, HEIGHT_M - 0.19, m["rib"], parent=P)
        for tag, sg, x in (("f", -1, 0.0), ("r", 1, -L)):   # 下の縁（両端の横の縁と、腹の斜めの縁）
            a, b = sorted((x + sg * 0.03, x + sg * BX[0]))
            box(f"low{tag}{s}", a, b, *side_y(s, e, -0.05, 0.025), SHELF - 0.12, SHELF + 0.06, m["sill"], parent=P)
            prism(f"slant{tag}{s}", [(x + sg * (BX[0] - 0.05), SHELF + 0.06), (x + sg * (BX[0] + 0.14), SHELF + 0.06), (x + sg * (BX[1] - 0.05), BELLY - 0.02), (x + sg * (BX[1] + 0.14), BELLY - 0.02)], *side_y(s, e, -0.05, 0.022), m["sill"], P)
            a, b = sorted((x + sg * 0.02, x + sg * 0.24))
            box(f"post{tag}{s}", a, b, *side_y(s, e, -0.2, 0.028), SHELF - 0.1, HEIGHT_M - 0.19, m["rib"], parent=P)
        box(f"keel{s}", -L + BX[1], -BX[1], *side_y(s, e, -0.05, 0.027), BELLY - 0.04, BELLY + 0.12, m["sill"], parent=P)
    # 床: 両端の棚・斜面・腹の底
    for tag, sg, x in (("f", -1, 0.0), ("r", 1, -L)):
        a, b = sorted((x + sg * 0.05, x + sg * BX[0]))
        box(f"shelf{tag}", a, b, -y, y, SHELF - 0.1, SHELF + 0.08, m["slopein"], parent=P)
        prism(f"slope{tag}", [(x + sg * (BX[0] - 0.02), SHELF + 0.078), (x + sg * (BX[0] - 0.02), SHELF - 0.08), (x + sg * BX[1], BELLY), (x + sg * (BX[1] + 0.1), BELLY + 0.1)], -y, y, m["slopelit"], P)
        xs = sorted((x + sg * 0.03, x + sg * 0.065))
        box(f"endw{tag}", *xs, -y, y, SHELF - 0.08, top, m["body"], parent=P)
        xs = sorted((x + sg * 0.065, x + sg * 0.1))
        box(f"endin{tag}", *xs, -y, y, SHELF, top - 0.01, m["inside"], parent=P)
        xs = sorted((x + sg * 0.02, x + sg * 0.2))
        box(f"endrim{tag}", *xs, -e, e, HEIGHT_M - 0.18, HEIGHT_M - 0.01, m["light"], bevel=0.02, parent=P)
        xs = sorted((x + sg * 0.01, x + sg * 0.05))
        for k in (-0.5, 0.5):
            box(f"endrib{tag}{k}", *xs, k - 0.09, k + 0.09, SHELF - 0.05, HEIGHT_M - 0.18, m["rib"], parent=P)
        xs = sorted((x + sg * 0.05, x + sg * 3.5))
        box(f"stub{tag}", *xs, -0.75, 0.75, FLOOR_M, SHELF - 0.09, m["frame"], parent=P)   # 台車の上の短い台枠
    box("pit", -L + BX[1], -BX[1], -y, y, BELLY, BELLY + 0.1, m["inside"], parent=P)
    for k in (-0.5, 0.5):   # 穴の中の横ばり（側板の突っ張り）
        x = -L / 2 + k * 3.44
        box(f"brace{k}", x - 0.11, x + 0.11, -y, y, 2.6, 2.8, m["light"], parent=P)


def build(variant):
    row, d = parse(variant)
    P = place("hopper_wagon", d)
    L = length_m(REAL_LENGTH_M)
    hw = WIDTH_M / 2
    p = "hopa"
    m = coal_materials(p)
    m["light"] = mat(p + "_light", (0.40, 0.41, 0.42), rough=0.55, noise=(4.0, 0.05))
    m["slopein"] = mat(p + "_slopein", (0.17, 0.175, 0.185), rough=0.7, noise=(5.0, 0.1))
    m["slopelit"] = mat(p + "_slopelit", (0.24, 0.245, 0.255), rough=0.7, noise=(5.0, 0.1))
    for k, xc in enumerate((-BOGIE_X, -L + BOGIE_X)):
        bogie(P, m, k, xc, HALF_WB, WHEEL_Y, WHEEL_R, BOGIE_WIDTH_M / 2, FLOOR_M)
    ends(P, m, L, 0.5, FLOOR_M - 0.1, FLOOR_M + 0.06)
    hopper(P, m, L, hw)
    gap.trim_ends(P, L)
    player_paint(P, {m["body"]: 0})
    if row != "empty":   # 縮めた壁の内に収める
        bulk_loads.heap(P, bulk_loads.bulk_mat(p, row), -0.14 - V.GAP_TRIM_M, -L + 0.14 + V.GAP_TRIM_M, hw - 0.14, HEIGHT_M)
    return P
