"""大型の路肩の道具（tool/large_shoulder。#1632）の、手で組んだ正しい形の表。tools/shoulder_check.py が読む。

場面は、大型の誘導路と滑走路を引く線（core）と、引いた後の路肩の升（expect）。座標は場面の中の升で、x が東、y が南。
expect の 1 つは "x,y 種類 つながる向き"。種類は t = 誘導路の路肩、r = 滑走路の路肩、o = 曲がりの外側の端の後ろに、舗装を寄せる辺
（N・E・S・W）。滑走路どうしの交差の隅の路肩は c*。内の隅は、北西の物と南東の物の絵が同じなので、辺を * にする（tC のかわりに t*）。向きは NESW の組。
回した場面は、ここの座標と辺と向きを時計回りに回して作る（rotate）。
"""

SIDE_NAME = {  # 舗装を寄せる辺 → 物の名前
    "t": {"S": "taxiway_shoulder_nw", "E": "taxiway_shoulder_nw", "N": "taxiway_shoulder_se", "W": "taxiway_shoulder_se"},
    "o": {"S": "taxiway_shoulder_outer_nw", "E": "taxiway_shoulder_outer_nw", "N": "taxiway_shoulder_outer_se", "W": "taxiway_shoulder_outer_se"},
    "r": {"S": "runway_shoulder_ew_n", "N": "runway_shoulder_ew_s", "E": "runway_shoulder_ns_w", "W": "runway_shoulder_ns_e"},
    "c": {"*": "runway_shoulder_corner"},
}
BITS = {"N": 1, "E": 2, "S": 4, "W": 8}
CW = {"N": "E", "E": "S", "S": "W", "W": "N", "*": "*"}

T = "pak256_taxiway_large"
R = "pak256_runway_large"

# 東西のまっすぐ（両端は行き止まり）
STRAIGHT = {
    "core": [(T, 0, 0, 3, 0)],
    "expect": ["0,-1 tS E", "1,-1 tS EW", "2,-1 tS EW", "3,-1 tS W",
               "0,1 tN E", "1,1 tN EW", "2,1 tN EW", "3,1 tN W"],
}
# 西から南へ曲がる
BEND = {
    "core": [(T, 0, 0, 2, 0), (T, 2, 0, 2, 2)],
    "expect": ["0,-1 tS E", "1,-1 tS EW", "2,-1 oS W",
               "3,0 oW S", "3,1 tW NS", "3,2 tW N",
               "0,1 tN E", "1,1 t* SW", "1,2 tE N"],
}
# 東西の通りから南へ分かれる三差路
TEE = {
    "core": [(T, 0, 0, 4, 0), (T, 2, 0, 2, 2)],
    "expect": ["0,-1 tS E", "1,-1 tS EW", "2,-1 tS EW", "3,-1 tS EW", "4,-1 tS W",
               "0,1 tN E", "1,1 t* SW", "3,1 t* ES", "4,1 tN W",
               "1,2 tE N", "3,2 tW N"],
}
# 十字
CROSS = {
    "core": [(T, 0, 0, 4, 0), (T, 2, -2, 2, 2)],
    "expect": ["0,-1 tS E", "1,-1 t* NW", "3,-1 t* NE", "4,-1 tS W",
               "0,1 tN E", "1,1 t* SW", "3,1 t* ES", "4,1 tN W",
               "1,-2 tE S", "3,-2 tW S", "1,2 tE N", "3,2 tW N"],
}
# 滑走路の両側から口が出る（南に x=2、北に x=4）
MOUTH = {
    "core": [(R, 0, 0, 6, 0), (T, 2, 0, 2, 2), (T, 4, 0, 4, -2)],
    "expect": ["0,-1 rS E", "1,-1 rS EW", "2,-1 rS EW", "3,-1 rS WN", "5,-1 rS EN", "6,-1 rS W",
               "0,1 rN E", "1,1 rN WS", "3,1 rN ES", "4,1 rN EW", "5,1 rN EW", "6,1 rN W",
               "1,2 tE N", "3,2 tW N", "3,-2 tE S", "5,-2 tW S"],
}
# 滑走路の端の口。本体は滑走路の端から直角に引かせないが、口のある滑走路を口まで撤去して縮めると、この形になる
REMOVE = "remove"
# 滑走路の西の端から、誘導路が南へ直角に出る
END_L = {
    "core": [(R, -2, 0, 4, 0), (T, 0, 0, 0, 2), (REMOVE, -2, 0, -1, 0)],
    "expect": ["0,-1 rS E", "1,-1 rS EW", "2,-1 rS EW", "3,-1 rS EW", "4,-1 rS W",
               "1,1 rN ES", "2,1 rN EW", "3,1 rN EW", "4,1 rN W",
               "1,2 tW N", "-1,1 tE S", "-1,2 tE N"],
}
# 滑走路の西の端を、誘導路が南北に通り抜ける
END_T = {
    "core": [(R, -2, 0, 4, 0), (T, 0, -2, 0, 2), (REMOVE, -2, 0, -1, 0)],
    "expect": ["1,-1 rS EN", "2,-1 rS EW", "3,-1 rS EW", "4,-1 rS W",
               "1,1 rN ES", "2,1 rN EW", "3,1 rN EW", "4,1 rN W",
               "1,-2 tW S", "1,2 tW N",
               "-1,-2 tE S", "-1,-1 tE NS", "-1,0 tE NS", "-1,1 tE NS", "-1,2 tE N"],
}
# 斜め（曲がりが交互に続く）を含む。路肩はまっすぐな所と、斜めの区間の両端の丸め（外側の端の物）だけ
DIAG = {
    "core": [(T, 0, 0, 2, 0), (T, 2, 0, 2, 1), (T, 2, 1, 3, 1), (T, 3, 1, 3, 2), (T, 3, 2, 4, 2), (T, 4, 2, 4, 3),
             (T, 4, 3, 5, 3), (T, 5, 3, 5, 4), (T, 5, 4, 8, 4)],
    "expect": ["0,-1 tS E", "1,-1 tS EW", "2,-1 oS W", "0,1 tN E", "1,1 tN W",
               "6,3 tS E", "7,3 tS EW", "8,3 tS W", "5,5 oN E", "6,5 tN EW", "7,5 tN EW", "8,5 tN W"],
}

# 滑走路どうしの十字（#1691）。四隅は交差の隅の路肩
RCROSS = {
    "core": [(R, -3, 0, 3, 0), (R, 0, -3, 0, 3)],
    "expect": ["-3,-1 rS E", "-2,-1 rS EW", "-1,-1 c* NW", "1,-1 c* NE", "2,-1 rS EW", "3,-1 rS W",
               "-3,1 rN E", "-2,1 rN EW", "-1,1 c* SW", "1,1 c* ES", "2,1 rN EW", "3,1 rN W",
               "-1,-3 rE S", "-1,-2 rE NS", "1,-3 rW S", "1,-2 rW NS", "-1,2 rE NS", "-1,3 rE N", "1,2 rW NS", "1,3 rW N"],
}
# 腕が中央から 2 升の十字。隅の隣が滑走路の端の路肩の升になる
RSHORT = {
    "core": [(R, -2, 0, 2, 0), (R, 0, -2, 0, 2)],
    "expect": ["-2,-1 rS E", "-1,-1 c* NW", "1,-1 c* NE", "2,-1 rS W", "-2,1 rN E", "-1,1 c* SW", "1,1 c* ES", "2,1 rN W",
               "-1,-2 rE S", "1,-2 rW S", "-1,2 rE N", "1,2 rW N"],
}
# 滑走路どうしの丁字（北へ分かれる）。本体は丁字を引けないので、十字を引いて南の腕を撤去する
RTEE = {
    "core": [(R, 0, -3, 0, 3), (R, -3, 0, 3, 0), (REMOVE, 0, 1, 0, 3)],
    "expect": ["-3,-1 rS E", "-2,-1 rS EW", "-1,-1 c* NW", "1,-1 c* NE", "2,-1 rS EW", "3,-1 rS W",
               "-3,1 rN E", "-2,1 rN EW", "-1,1 rN EW", "0,1 rN EW", "1,1 rN EW", "2,1 rN EW", "3,1 rN W",
               "-1,-3 rE S", "-1,-2 rE NS", "1,-3 rW S", "1,-2 rW NS"],
}

BASE = {"straight": STRAIGHT, "bend": BEND, "tee": TEE, "cross": CROSS, "mouth": MOUTH, "endl": END_L, "endt": END_T, "diag": DIAG,
        "rcross": RCROSS, "rshort": RSHORT, "rtee": RTEE}
ROTATIONS = {"straight": 2, "bend": 4, "tee": 4, "cross": 1, "mouth": 2, "endl": 4, "endt": 4, "diag": 4, "rcross": 1, "rshort": 1, "rtee": 4}
NAMES_JA = {"straight": "まっすぐ", "bend": "曲がり", "tee": "三差路", "cross": "十字", "mouth": "滑走路の口",
            "endl": "滑走路の端の口（直角）", "endt": "滑走路の端の口（通り抜け）", "diag": "斜め",
            "rcross": "滑走路の十字", "rshort": "短い腕の十字", "rtee": "滑走路の丁字"}


def rot_xy(x, y, n):
    for _ in range(n):
        x, y = -y, x
    return x, y


def rot_side(s, n):
    for _ in range(n):
        s = CW[s]
    return s


def rot_dirs(dirs, n):
    return sum(BITS[rot_side(c, n)] for c in dirs)


def parse(entry, n, view=0):
    """expect の 1 行を (x, y, 物の名前の組, 向き) にする。物の名前の組は、どれでも合格の名前。view は地図を回した数。

    地図を回しても升の座標と向きは台本の側では変わらず、道具が名前を選ぶ画面の側の辺だけが時計回りに回る。
    """
    xy, kind, dirs = entry.split()
    x, y = map(int, xy.split(","))
    side = rot_side(kind[1], n + view)
    k = kind[0]
    if k == "c":
        names = {SIDE_NAME[k]["*"]}
    else:
        names = ({SIDE_NAME[k]["S"], SIDE_NAME[k]["N"]} if side == "*" else {SIDE_NAME[k][side]})
    x, y = rot_xy(x, y, n)
    return x, y, {"pak256_" + v for v in names}, rot_dirs(dirs, n)


def scene(name, n=0, view=0):
    """場面 name を n × 90 度（時計回り）回した {core: […], expect: {(x, y): (名前の組, 向き)}}。"""
    s = BASE[name]
    core = []
    for way, x1, y1, x2, y2 in s["core"]:
        a, b = rot_xy(x1, y1, n), rot_xy(x2, y2, n)
        core.append((way, a[0], a[1], b[0], b[1]))
    expect = None
    if s["expect"] is not None:
        expect = {}
        for e in s["expect"]:
            x, y, names, dirs = parse(e, n, view)
            expect[(x, y)] = (names, dirs)
    # click は道具を押す升（撤去で無くなる升を避ける）
    click = core[1 if any(c[0] == REMOVE for c in core) else 0][3:5]
    return {"core": core, "expect": expect, "click": click}


def all_scenes():
    return [(f"{k}-{n}", k, n) for k, cnt in ROTATIONS.items() for n in range(cnt)]
