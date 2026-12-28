"""山里の無人駅の待合（1×1。#1489）の Blender モデル。MIT License。

妻が線路を向く切妻の板張りの小屋（5 × 3m）。焦げ茶の下見板に茶の板葺きで、線路の側が開き、中に長いベンチ。
ホームと同じ高さの野石の台に載り、裏の土の坂から升の端まで、草の混じる細い踏み跡がゆるく曲がって続く。脇に薪の山と薪割り台と茂み。
敷地は舗装せず、下の草の地面を見せる。寸法と部品は parts_shelter.py。
夜は、線路の側の軒に下げた弱い灯り 1 つと、その足元の淡い光。光は開いた側の両脇から小屋の脇の台の上へも少し漏れ、裏を向いた向きではそこだけが見える。会社の色は使わない。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_shelter as S  # noqa: E402
from common import light_mat  # noqa: E402

VARIANTS, CELL, ORIGIN_Y, TILES = S.VARIANTS, 256, 192, (S.E, S.E, 1, 1)
HX, YF, YB, PZ = S.HX, S.YF, S.YB, S.PZ
EAVE, RIDGE = PZ + 2.45, PZ + 4.15   # 壁の線での屋根の下面・棟
K = (RIDGE - EAVE) / HX
OV, Y0, Y1 = 0.55, YF - 0.50, YB + 0.45   # 軒の出・屋根の前と後ろの端

WALL, TRIM = (0.250, 0.150, 0.088), (0.40, 0.29, 0.175)   # 板・柱と破風
ROOF = (0.285, 0.196, 0.126)


def span(z):
    w = HX if z <= EAVE else max(0.02, (RIDGE - z) / K)
    return -w, w


def walls(s):
    b = s.b
    s.tones("wall", WALL, (0.82, 1.0, 1.18), rough=0.85, spec=0.12, noise=(2.0, 0.10), streak=(2.0, 0.12, True))
    s.tones("lining", (0.58, 0.42, 0.25), (0.88, 1.0, 1.1), rough=0.9, spec=0.08, noise=(2.0, 0.08))
    s.m["trim"] = S.bmat("x_trim", TRIM, s.P, rough=0.85, spec=0.1, noise=(3.0, 0.08))
    b(-HX, HX, YB - 0.06, YB, PZ, EAVE, "gap", name="backing")
    for p0, p1 in ((YB - 0.06, YB), (YF, YF + 0.08)):
        s.ext("y", [(-HX, EAVE), (HX, EAVE), (0, RIDGE - 0.03)], p0, p1, "gap", "gableback")
    s.laps("+y", YB, PZ, EAVE, span, "wall")
    s.laps("+y", YB, EAVE, RIDGE - 0.15, span, "wall")
    s.laps("-y", YF, EAVE + 0.02, RIDGE - 0.15, span, "wall")
    for side, p in (("-x", -HX), ("+x", HX)):
        s.on(side, p, YF, YB, -0.06, 0.0, PZ, EAVE, "gap", "backing")
        s.on(side, p, YF + 0.1, YB - 0.1, -0.12, -0.06, PZ, EAVE - 0.05, "lining1", "lining")
        s.laps(side, p, PZ, EAVE, lambda z: (YF, YB), "wall")
        for y in (YF, YB):                                    # 角の柱
            b(p - 0.11, p + 0.11, y - 0.11, y + 0.11, PZ, EAVE - 0.02, "trim", name="corner")
    b(-HX - 0.08, HX + 0.08, YF - 0.13, YF + 0.10, EAVE - 0.20, EAVE + 0.03, "trim", name="beam")
    for sx in (-1, 1):                                        # 開いた側の筋交い
        s.ext("y", [(sx * (HX - 0.05), EAVE - 0.85), (sx * (HX - 0.05), EAVE - 0.62), (sx * (HX - 0.62), EAVE - 0.15), (sx * (HX - 0.85), EAVE - 0.15)], YF - 0.08, YF + 0.06, "trim", "brace")
    s.on("+y", YB, -0.36, 0.36, 0.02, 0.09, EAVE + 0.30, EAVE + 0.86, "trim", "ventframe")   # 裏の妻の風抜き
    s.on("+y", YB, -0.24, 0.24, 0.05, 0.11, EAVE + 0.40, EAVE + 0.76, "gap", "vent")
    for i in range(6):                                        # 床板と、奥の壁の明るい内張り
        d = (YB - YF - 0.1) / 6
        b(-HX + 0.08, HX - 0.08, YF + 0.02 + d * i, YF + 0.02 + d * (i + 1) - 0.03, PZ, PZ + 0.05, f"lining{i % 3}", name="floorboard")
    b(-HX + 0.1, HX - 0.1, YB - 0.13, YB - 0.06, PZ + 0.05, PZ + 2.0, "lining2", name="liningback")


def roofs(s):
    s.tones("shake", ROOF, (0.84, 1.0, 1.17), rough=0.93, spec=0.08, noise=(2.4, 0.12))
    s.m["butt"] = S.bmat("x_butt", tuple(c * 0.42 for c in ROOF), s.P, rough=0.95, spec=0.05)
    s.m["moss"] = S.bmat("x_moss", (0.155, 0.170, 0.078), s.P, rough=0.97, spec=0.05, noise=(3.0, 0.2))
    low = EAVE - OV * K
    r = s.rnd
    for sx in (-1, 1):
        s.roof((sx * (HX + OV), low), (0.0, RIDGE), Y0, Y1, "shake")
        for y in (Y0 - 0.05, Y1 - 0.05):                      # 破風板
            s.ext("y", [(sx * (HX + OV), low - 0.12), (0, RIDGE - 0.12), (0, RIDGE + 0.14), (sx * (HX + OV), low + 0.14)], y, y + 0.10, "trim", "barge")
        if not s.winter:                                      # 軒の近くのこけ
            for _ in range(5):
                q, y, w, d = r.uniform(0.2, 1.3), r.uniform(Y0 + 0.2, Y1 - 0.6), r.uniform(0.2, 0.45), r.uniform(0.12, 0.2)
                s.ext("y", [s.at(q - d, 0.15), s.at(q + d, 0.15), s.at(q + d, 0.27), s.at(q - d, 0.27)], y, y + w, "moss", "moss")
    if s.winter:
        s.ext("y", [(-0.4, RIDGE + 0.1), (0.4, RIDGE + 0.1), (0.15, RIDGE + 0.50), (-0.15, RIDGE + 0.50)], Y0 - 0.03, Y1 + 0.03, "snow", "ridgesnow")
    else:
        s.ext("y", [(-0.28, RIDGE + 0.02), (0.28, RIDGE + 0.02), (0.0, RIDGE + 0.34)], Y0 - 0.06, Y1 + 0.06, "shake2", "ridge")


def lantern(s):
    """線路の側の軒の下に下げた、笠つきの弱い灯り 1 つと、足元の床の淡い光（台の上だけに収まる半径）。
    両脇の光は、開いた側から小屋の脇の台へ漏れた分。台の上面にだけ当て（height・depth）、壁・野石の側面・地面には置かない。"""
    y, z = YF - 0.30, EAVE - 0.62
    s.m["amber"] = S.bmat("x_amber", (0.46, 0.35, 0.18), s.P, rough=0.6)      # 昼は白い点に見えないよう、くすんだ色
    s.b(-0.03, 0.03, y - 0.03, y + 0.03, z + 0.45, EAVE + 0.75, "iron", name="hook")
    s.b(-0.27, 0.27, y - 0.22, y + 0.22, z + 0.40, z + 0.48, "iron", name="shade")
    s.b(-0.19, 0.19, y - 0.17, y + 0.17, z, z + 0.40, light_mat(s.m["amber"], "warm"), name="lamp")
    S.H.glow_point(0.0, y - 0.1, PZ, parent=s.P, radius=1.7)
    for x in (-2.3, 2.3):       # 中心は小屋の角の内側。外へ向かって薄くなり、軒の下の光とつながる
        e = S.H.glow_point(x, YF + 0.3, PZ, parent=s.P, height=0.12, radius=2.2)
        e["depth"] = 0.08


def props(s):
    if s.icon:
        return
    s.woodpile(-3.7, -0.5, S.TY1 + 0.75)
    s.stump(-3.0, S.TY1 + 3.0)
    s.bush(-6.6, -6.2, 0.95, 21)


def build(variant):
    s = S.begin(variant)
    if s is None:
        return
    s.terrace()
    walls(s)
    s.bench(-9.65)
    roofs(s)
    lantern(s)
    for z, r, h, m in ((0.46, 0.32, 0.92, "log2"), (0.20, 0.335, 0.09, "iron"), (0.70, 0.335, 0.09, "iron"), (0.925, 0.26, 0.02, "snow" if s.winter else "glass")):   # 裏の雨水のたる
        S.cyl("barrel", -1.75, YB + 0.42, PZ + z, r, h, "z", s.m[m], verts=18, parent=s.P)
    s.board(3.35 if s.rot in (1, 2) else -3.35)     # 隣のホームの駅名の板（layout.py の TRAIN_SIGN_A）と反対の端。板の側は向きで入れ替わる
    s.trail(s.ramp() - 0.1, bend=-1.7, half=0.50, core=0.22, verge=0.22, flare=0.62, wob=0.14, worn="earth1", green=34, tufts=7)
    s.skirt()
    props(s)
    return s.done()
