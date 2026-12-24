"""低床の路面電車（pak256_lowfloor_tram_front・middle・rear。#1089）の形。MIT License。

3 つは別の車両で、つなぎ目の幌を半分ずつ持つ。`build(part, 向き)` を各車両の blender/ のモデルが呼ぶ。
- 幅は今の路面電車と同じ実物 2.2m、屋根の頂 3.3m（冷房の覆いまで 3.54m）。length は 5・3・5（合わせて 13 = 21.5m。1 升の停留所に収まる）。
- 床が低いので窓の下の会社の色の面が地面の近くまで下がる。真ん中の車体にシングルアームのパンタグラフ、前後の車体に冷房の箱。
"""
import litwin
import vehicles as V
from common import box, cyl, keep_color
from body_parts import dome, face_panel, plan, side_box, stack
from rail_body_parts import bellows, company, rail_basics, rail_bogie, rail_parent, single_arm, window

PARTS = {"front": 5, "middle": 3, "rear": 5}     # length

HW = 1.1
SKIRT, BELT, EAVE, TOP = 0.26, 1.28, 2.98, 3.3
WIN = (1.3, 2.72)
BEL = 0.42                        # 幌の、片側の車体が持つ長さ
WIRE_Z = 36 / (V.PX_PER_M_Z * V.RAIL_HEIGHT_SCALE)                 # 架線の高さ（今の路面電車と同じ画面の 36px）
SHOE_HALF = 0.055 * V.M_PER_TILE / V.RAIL_WIDTH_SCALE
NOSE = 0.1                        # 前の端の内（前の端を基準点に置き、連結のすき間の決まりの分だけ内に描く）
BOGIE = {"front": (-4.7, 1.7), "middle": None, "rear": (-V.M_PER_UNIT * 5 + 4.7, 1.7)}


def materials():
    m = rail_basics("lft")
    m["pc"] = company("lft_pc")
    m["pc_door"] = company("lft_pc_door", -2)
    m["lamp"] = keep_color(m["lamp"])
    return m


def rake(z):
    """前の面の後退: 腰は少し丸く出て、窓は大きく後ろへ傾く"""
    if z <= 0.95:
        return 0.22 * ((0.95 - z) / 0.7) ** 1.6
    return 0.95 * ((z - 0.95) / (EAVE - 0.95)) ** 1.25


def cab_shell(P, m, L, flip):
    """運転台のある車体（前の端が丸く、後ろの端に幌）"""
    x1 = -L + BEL
    zs = [SKIRT, 0.45, 0.7, 0.95, BELT, 1.6, 2.0, 2.4, 2.75, EAVE]
    rings = [(z, plan(-NOSE - rake(z), x1, HW, (0.55, 0.45), (0.03, 0.03), n=9)) for z in zs]
    rings += [(z, plan(-NOSE - rake(EAVE) - d * 1.2, x1, HW - d, (0.55, 0.45), (0.03, 0.03), n=9)) for z, d in dome(EAVE, TOP, 0.26)[1:]]

    def pick(x, y, z, k):
        if x < x1 + 0.02:
            return "frame"
        if z < BELT:
            return "pc"
        if z < 2.75 and x > -NOSE - rake(z) - 0.62:     # 前の窓は、丸い角を回って側面まで続く
            return "fglass"
        return "light" if z < EAVE else "roof"
    stack("shell", rings, pick, m, P, flip=flip, cap="roof")

    def face(y, z):
        return -NOSE - rake(z)
    return face


def side_glass(P, m, spans, flip, L):
    """側面の窓: 黒いガラスの帯の中に窓を並べる"""
    def fx(a):
        return -L - a if flip else a
    for s in (-1, 1):
        for k, (a, b, n) in enumerate(spans):
            side_box(P, f"wr{s}{k}", s, HW, fx(a), fx(b), WIN[0], WIN[1] + 0.05, m["dark"], 0.012, bevel=0.02)
            w = (a - b) / n
            for i in range(n):
                window(P, m, f"{s}{k}{i}", s, HW, fx(a - i * w - 0.06), fx(a - (i + 1) * w + 0.06), WIN[0] + 0.06, WIN[1], out=0.024)


def doors(P, m, spans, flip, L):
    """両開きの扉（両側面）。ガラスが裾の近くまで下がる"""
    def fx(a):
        return -L - a if flip else a
    for s in (-1, 1):
        for k, (a, b) in enumerate(spans):
            side_box(P, f"dl{s}{k}", s, HW, fx(a), fx(b), SKIRT + 0.06, BELT, m["pc_door"], 0.02)
            side_box(P, f"du{s}{k}", s, HW, fx(a), fx(b), BELT, WIN[1] + 0.16, m["gear"], 0.02)
            mid = (a + b) / 2
            for i, (u, v) in enumerate(((a - 0.09, mid + 0.05), (mid - 0.05, b + 0.09))):
                side_box(P, f"dg{s}{k}{i}", s, HW, fx(u), fx(v), 0.62, WIN[1] + 0.06, m["glass"], 0.034, depth=0.028)


def fairing(P, m, x0, x1, fans=()):
    """屋根の機器の箱（角の丸い覆い）と、上の面の送風口"""
    box("fair", min(x0, x1), max(x0, x1), -0.78, 0.78, TOP - 0.06, TOP + 0.24, m["gear"], bevel=0.09, seg=3, parent=P)
    for k, x in enumerate(fans):
        cyl(f"fan{k}", x, 0.0, TOP + 0.245, 0.36, 0.02, "z", m["fan"], verts=24, parent=P)


def gangway(P, m, tag, x, sgn):
    """幌の外の端の面: 灰の枠・扉・扉の窓。幌の暗い面だけだと、角で黒い板に見える（x は端、sgn は外の向き）"""
    def plate(name, hw, z0, z1, mt, out):
        box(f"{name}{tag}", *sorted((x - sgn * 0.05, x + sgn * out)), -hw, hw, z0, z1, mt, parent=P)
    plate("gp", 0.98, 0.42, BELT, m["pc"], 0.01)          # 窓の下は車体と同じ会社の色
    plate("gf", 0.98, BELT, 2.86, m["light"], 0.01)
    plate("gh", 0.55, 0.46, 2.7, m["dark"], 0.02)
    plate("gd", 0.46, 0.5, 2.62, m["gear"], 0.03)
    plate("gw", 0.32, 1.45, 2.4, m["glass"], 0.04)


def build(part, d):
    P = rail_parent(d)
    m = materials()
    L = PARTS[part] * V.M_PER_UNIT
    flip = L if part == "rear" else 0.0
    if part == "middle":
        x0, x1 = -BEL, -L + BEL
        rings = [(z, plan(x0, x1, HW, (0.03, 0.03), n=9)) for z in (SKIRT, BELT, EAVE)]
        rings += [(z, plan(x0, x1, HW - i, (0.03, 0.03), n=9)) for z, i in dome(EAVE, TOP, 0.26)[1:]]
        stack("shell", rings, lambda x, y, z, k: "frame" if x > x0 - 0.02 or x < x1 + 0.02 else ("pc", "light")[k] if k < 2 else "roof", m, P, cap="roof")
        doors(P, m, ((-L / 2 + 0.8, -L / 2 - 0.8),), 0.0, L)
        side_glass(P, m, ((x0 - 0.1, -L / 2 + 0.92, 1), (-L / 2 - 0.92, x1 + 0.1, 1)), 0.0, L)
        bellows(P, m, "f", 0.0, x0 - 0.02, HW - 0.07, 0.4, TOP - 0.08, pitch=0.21)
        bellows(P, m, "r", x1 + 0.02, -L, HW - 0.07, 0.4, TOP - 0.08, pitch=0.21)
        gangway(P, m, "f", 0.0, 1)
        gangway(P, m, "r", -L, -1)
        single_arm(P, m, -L / 2, TOP, WIRE_Z, SHOE_HALF, reach=1.25)
    else:
        face = cab_shell(P, m, L, flip)
        doors(P, m, ((-2.05, -3.55),), flip, L)
        side_glass(P, m, ((-1.6, -1.98, 1), (-3.68, -L + BEL + 0.12, 3)), flip, L)
        fairing(P, m, *((-3.0, -6.9) if not flip else (-L + 3.0, -L + 6.9)), fans=(-L / 2 - 0.05 - 1.0 * (1 if not flip else -1), -L / 2 - 0.05 + 0.5 * (1 if not flip else -1)))
        a, b = (-L + BEL + 0.02, -L) if not flip else (0.0, -BEL - 0.02)
        bellows(P, m, "j", a, b, HW - 0.07, 0.4, TOP - 0.08, pitch=0.21)
        gangway(P, m, "j", b if not flip else a, -1 if not flip else 1)
        lamp = "lamp" if part == "front" else "tail"
        for s in (-1, 1):   # 灯り: 前の端は前照灯、後ろの端は尾灯だけ
            face_panel(P, f"lf{s}", face, *sorted((s * 0.3, s * 0.74)), 0.72, 1.02, m["dark"], 0.01, 0.3, flip)
            face_panel(P, f"la{s}", face, *sorted((s * 0.36, s * 0.68)), 0.76, 0.98, m[lamp], 0.03, 0.3, flip)
        face_panel(P, "sign", face, -0.5, 0.5, 2.78, 2.94, m["amber"], 0.03, 0.4, flip)
        c, base = BOGIE[part]
        for s in (-1, 1):
            side_box(P, f"cut{s}", s, HW, c - 1.35, c + 1.35, SKIRT - 0.02, 0.6, m["dark"], 0.012, depth=0.3)
        rail_bogie(P, m, "b", c, base, 0.3, HW + 0.05)
    litwin.align(P, edge=False)
    return P
