"""路面電車の新しい車両の見本（#1807。1982 年の高床の連結車と、2030 年の架線の要らない電車）の形。MIT License。

各車両の blender/ のモデルが `high(車体, 向き)` か `battery(車体, 向き)` を呼ぶ。座標は body_parts と同じ（x = 前。前の端 0、後ろの端 −L）。
- 外の端は gap.GAP_TRIM_M（0.146m）だけ内に描く。車体のつなぎ目は低床の路面電車と同じで、幌を半分ずつ（BEL）持ち、幌は車両の端まで届く。
- 高床の連結車: 裾 0.9m。下に台車と車輪が見え、窓の下端は 1.95m。つなぎ目の台車は 1 軸ずつ持つ。屋根に抵抗器の箱、後ろの車体に菱形のパンタグラフ。
- 架線の要らない電車: 裾 0.2m、窓の下端 0.98m。屋根に電池の覆い（幅いっぱいの低い山）。
"""
import math

import litwin
import vehicles as V
from body_parts import dome, face_panel, plan, side_box, stack
from common import box, cyl, keep_color, mat
from rail_body_parts import bellows, company, quiet, rail_basics, rail_bogie, rail_parent, window
from vehicle_parts import bar, hull

HW = 1.1                          # 幅の半分（今の路面電車と同じ）
END = V.GAP_TRIM_M                # 外の端を内へ寄せる量
BEL = 0.42                        # 幌の、片側の車体が持つ長さ（低床の路面電車と同じ）
WIRE_Z = 36 / (V.PX_PER_M_Z * V.RAIL_HEIGHT_SCALE)                 # 架線の高さ（今の路面電車と同じ画面の 36px）
SHOE_HALF = 0.055 * V.M_PER_TILE / V.RAIL_WIDTH_SCALE


def materials(prefix):
    m = rail_basics(prefix)
    m["pc"] = company(prefix + "_pc")
    m["pc_door"] = company(prefix + "_pc_door", -2)
    for k in ("lamp", "tail"):
        m[k] = keep_color(m[k])
    m["pale"] = mat(prefix + "_pale", (0.60, 0.595, 0.56), rough=0.45, spec=0.4)      # 電池の覆い（車体より明るい）
    m["deck"] = mat(prefix + "_deck", (0.11, 0.115, 0.125), rough=0.5, spec=0.3)        # 覆いの上の暗い板
    m["grid"] = mat(prefix + "_grid", (0.40, 0.395, 0.37), rough=0.55, spec=0.3)       # 抵抗器の箱の枠
    return m


def flipper(flip):
    """前後を裏返す車体の x（flip は車体の長さ。0 なら裏返さない）"""
    return (lambda x: -flip - x) if flip else (lambda x: x)


def gangway(P, m, tag, x, sgn, z0, belt, z1):
    """幌の外の端の面（枠・扉・扉の窓）。x は端、sgn は外の向き"""
    def plate(name, hw, a, b, mt, out):
        box(f"{name}{tag}", *sorted((x - sgn * 0.05, x + sgn * out)), -hw, hw, a, b, mt, parent=P)
    plate("gp", 0.98, z0, belt, m["pc"], 0.01)
    plate("gf", 0.98, belt, z1, m["light"], 0.01)
    plate("gh", 0.55, z0 + 0.04, z1 - 0.16, m["dark"], 0.02)
    plate("gd", 0.46, z0 + 0.08, z1 - 0.24, m["gear"], 0.03)
    plate("gw", 0.32, belt + 0.1, z1 - 0.46, m["glass"], 0.04)


def joint(P, m, tag, L, at_front, z0, belt, z1, top):
    """つなぎ目の幌（端まで）と端の面"""
    a, b = (0.0, -BEL - 0.02) if at_front else (-L + BEL + 0.02, -L)
    bellows(P, m, tag, a, b, HW - 0.07, z0, top, pitch=0.21)
    gangway(P, m, tag, a if at_front else b, 1 if at_front else -1, z0 + 0.02, belt, z1)


def windows(P, m, spans, z0, z1, fx, pillar=0.06):
    """側面の窓の帯: 暗い帯の中に窓を並べる。spans = (前, 後ろ, 枚数)"""
    for s in (-1, 1):
        for k, (a, b, n) in enumerate(spans):
            side_box(P, f"wr{s}{k}", s, HW, fx(a), fx(b), z0, z1 + 0.05, m["dark"], 0.012, bevel=0.015)
            w = (a - b) / n
            for i in range(n):
                window(P, m, f"{s}{k}{i}", s, HW, fx(a - i * w - pillar), fx(a - (i + 1) * w + pillar), z0 + 0.06, z1, out=0.024)


def doors(P, m, spans, z0, belt, z1, glass0, fx):
    """両開きの扉（両側面）。glass0 は扉のガラスの下の端"""
    for s in (-1, 1):
        for k, (a, b) in enumerate(spans):
            side_box(P, f"dl{s}{k}", s, HW, fx(a), fx(b), z0, belt, m["pc_door"], 0.02)
            side_box(P, f"du{s}{k}", s, HW, fx(a), fx(b), belt, z1 + 0.14, m["gear"], 0.02)
            mid = (a + b) / 2
            for i, (u, v) in enumerate(((a - 0.1, mid + 0.06), (mid - 0.06, b + 0.1))):
                side_box(P, f"dg{s}{k}{i}", s, HW, fx(u), fx(v), glass0, z1 + 0.04, m["glass"], 0.034, depth=0.028)


# ---------------- 高床の連結車（1982 年） ----------------
H_L = 6 * V.M_PER_UNIT
H_SKIRT, H_BELT, H_EAVE, H_TOP = 0.9, 1.95, 3.3, 3.5
H_WIN = (1.95, 3.02)
H_CREASE = 1.72                   # 前の面の折れ目（いちばん前へ出る高さ）


def h_face(y, z):
    if z < H_CREASE:
        return -END - 0.16 * (H_CREASE - z) / (H_CREASE - H_SKIRT)
    return -END - 0.5 * (z - H_CREASE) / (H_EAVE - H_CREASE)


def resistor(P, m, tag, a, b, fx):
    """抵抗器の箱: 明るい枠の中に、暗い格子のすき間（側面と上の面）"""
    z0, z1, hw = H_TOP + 0.1, H_TOP + 0.56, 0.72
    x0, x1 = sorted((fx(a), fx(b)))
    for k, x in enumerate((x0 + 0.3, x1 - 0.3)):
        box(f"rl{tag}{k}", x - 0.1, x + 0.1, -hw + 0.08, hw - 0.08, H_TOP - 0.04, z0 + 0.02, m["dark"], parent=P)
    box(f"rb{tag}", x0, x1, -hw, hw, z0, z1, m["grid"], bevel=0.02, parent=P)
    n = max(2, round((x1 - x0 - 0.16) / 0.44))
    w = (x1 - x0 - 0.16) / n
    for i in range(n):
        u = x0 + 0.08 + i * w + w * 0.24
        v = u + w * 0.52
        for s in (-1, 1):
            side_box(P, f"rs{tag}{i}{s}", s, hw, u, v, z0 + 0.08, z1 - 0.08, m["dark"], 0.012)
        box(f"rt{tag}{i}", u, v, -hw + 0.14, hw - 0.14, z1 - 0.03, z1 + 0.012, m["fan"], parent=P)


def diamond(P, m, c, roof_z):
    """菱形のパンタグラフ（中心 c）: 台・碍子・菱形の枠・舟。菱形は、中の空きが等倍で見える広さにする"""
    z0, half = roof_z + 0.24, 1.35
    knee = z0 + (WIRE_Z - z0) * 0.5
    objs = [box("pbase", c - 0.8, c + 0.8, -0.5, 0.5, roof_z + 0.1, roof_z + 0.2, m["panto"], bevel=0.02, parent=P)]
    for sx in (-0.62, 0.62):
        for sy in (-0.4, 0.4):
            objs.append(cyl(f"pins{sx}{sy}", c + sx, sy, roof_z + 0.04, 0.09, 0.16, "z", m["insul"], verts=10, parent=P))
    for k in (-1, 1):
        objs.append(bar(f"plo{k}", (c + k * 0.2, z0), (c + k * half, knee), -0.09, 0.09, m["panto"], P, t=0.14))
        objs.append(bar(f"phi{k}", (c + k * half, knee), (c + k * 0.06, WIRE_Z - 0.16), -0.078, 0.078, m["panto"], P, t=0.14))
    objs.append(box("pshoe", c - 0.14, c + 0.14, -SHOE_HALF, SHOE_HALF, WIRE_Z - 0.12, WIRE_Z + 0.02, m["panto"], parent=P))
    quiet(objs)


def high_section(P, m, part):
    """高床の連結車の車体 1 つ（part = "front" か "rear"）"""
    L, rear = H_L, part == "rear"
    flip = L if rear else 0.0
    fx = flipper(flip)
    x1 = -L + BEL
    r = (0.16, 0.14)
    zs = (H_SKIRT, 1.3, H_CREASE, H_BELT, 2.6, H_EAVE)
    rings = [(z, plan(h_face(0, z), x1, HW, r, (0.03, 0.03), n=4)) for z in zs]
    rings += [(z, plan(h_face(0, H_EAVE) - d, x1, HW - d, r, (0.03, 0.03), n=4)) for z, d in dome(H_EAVE, H_TOP, 0.2, k=3)[1:]]

    def pick(x, y, z, k):
        if x < x1 + 0.02:
            return "frame"
        return "pc" if z < H_BELT else "light" if z < H_EAVE else "roof"
    stack("shell", rings, pick, m, P, flip=flip, cap="roof")
    # 前の面: 大きい 1 枚の窓・行き先の表示・灯り・下の緩衝梁
    face_panel(P, "ff", h_face, -0.98, 0.98, 1.9, 3.03, m["dark"], 0.012, 0.05, flip, trim=(0.05, 0.05))
    face_panel(P, "fg", h_face, -0.9, 0.9, 1.98, 2.96, m["fglass"], 0.03, 0.04, flip, trim=(0.05, 0.05))
    face_panel(P, "sign", h_face, -0.5, 0.5, 3.07, 3.24, m["amber"], 0.025, 0.05, flip)
    for s in (-1, 1):
        face_panel(P, f"lf{s}", h_face, *sorted((s * 0.38, s * 0.86)), 1.2, 1.56, m["dark"], 0.012, 0.05, flip)
        face_panel(P, f"la{s}", h_face, *sorted((s * 0.46, s * 0.78)), 1.26, 1.5, m["tail" if rear else "lamp"], 0.032, 0.05, flip)
    box("beam", *sorted((fx(-END - 0.1), fx(-END - 0.6))), -0.86, 0.86, H_SKIRT - 0.2, H_SKIRT + 0.1, m["dark"], bevel=0.03, parent=P)
    # 側面
    doors(P, m, ((-1.42, -2.62), (-6.9, -8.1)), H_SKIRT + 0.03, H_BELT, H_WIN[1], H_BELT + 0.02, fx)
    windows(P, m, ((-0.72, -1.32, 1), (-2.72, -6.8, 4), (-8.2, x1 - -0.1, 1)), *H_WIN, fx)
    # 下回り: 前の台車・つなぎ目の台車の半分（1 軸）・床下の機器
    box("uframe", *sorted((fx(-0.8), fx(x1))), -0.72, 0.72, 0.62, H_SKIRT + 0.02, m["frame"], parent=P)
    rail_bogie(P, m, "b", fx(-2.35), 1.7, 0.36, HW - 0.02)
    xw = fx(-L + 0.85)
    for s in (-1, 1):   # 台車の枠と車体の裾の間を、枕ばねの暗い箱で埋める（空けると台車が浮いて見える）
        side_box(P, f"bt{s}", s, HW - 0.12, fx(-1.35), fx(-3.35), 0.5, H_SKIRT + 0.01, m["frame"], 0.03, depth=0.4)
        side_box(P, f"jt{s}", s, HW - 0.12, fx(-L + 0.03), fx(-L + 1.25), 0.5, H_SKIRT + 0.01, m["frame"], 0.03, depth=0.4)
        cyl(f"jw{s}", xw, s * (HW - 0.16), 0.36, 0.36, 0.12, "y", m["steel"], verts=24, parent=P)
        side_box(P, f"jb{s}", s, HW - 0.07, xw - 0.2, xw + 0.2, 0.25, 0.52, m["under"], 0.05)
        side_box(P, f"jf{s}", s, HW - 0.07, fx(-L + 0.02), fx(-L + 1.25), 0.41, 0.63, m["under"], 0.03, bevel=0.04, depth=0.1)
        side_box(P, f"eq{s}", s, HW - 0.1, fx(-4.1), fx(-5.5), 0.4, H_SKIRT + 0.01, m["under"], 0.02, bevel=0.03, depth=0.5)
        side_box(P, f"er{s}", s, HW - 0.1, fx(-5.75), fx(-6.7), 0.5, H_SKIRT + 0.01, m["frame"], 0.02, bevel=0.03, depth=0.5)
    joint(P, m, "j", L, rear, H_SKIRT + 0.02, H_BELT, 3.12, H_TOP - 0.06)
    # 屋根
    if rear:
        resistor(P, m, "a", -2.1, -4.6, fx)
        diamond(P, m, fx(-8.35), H_TOP)      # 真後ろ（nw）の絵で舟がつなぎ目の幌から離れる位置（-6.4 は幌の黒い線と重なり、-7.5 は接する）
    else:
        resistor(P, m, "a", -1.7, -4.2, fx)
        resistor(P, m, "b", -4.8, -7.3, fx)      # 後ろの端を空ける（nw で、後ろの車体の舟がここに重なって映る）


def high(part, d):
    """高床の連結車の車体 1 つ（part = "front" か "rear"）"""
    P = rail_parent(d)
    high_section(P, materials("tg3"), part)
    litwin.align(P, edge=False)
    return P


# ---------------- 架線の要らない電車（2030 年） ----------------
B_SKIRT, B_BELT, B_EAVE, B_TOP = 0.2, 0.98, 2.86, 3.08
B_WIN = (0.98, 2.6)
B_R = (0.95, 0.86)                # 先頭の平面の角の丸み
B_RAKE = 1.55                     # 先頭の窓の後退（腰から肩まで）
B_COVER = 3.58                    # 電池の覆いの頂（3 車体で同じ。3.98 だと先頭の山が運転席より盛り上がり、新幹線の先頭に見えた）
B_LEN = {"front": 4, "middle": 6, "rear": 4}


def b_rake(z):
    if z <= 0.62:
        return 0.2 * ((0.62 - z) / 0.42) ** 1.6
    return B_RAKE * ((z - 0.62) / (B_EAVE - 0.62)) ** 1.3


def b_face(y, z):
    """丸い先頭の面の x（平面の角の丸みも入れる）"""
    t = max(0.0, abs(y) - (HW - B_R[1])) / B_R[1]
    return -END - b_rake(z) - B_R[0] * (1 - math.sqrt(max(0.0, 1 - t * t)))


def cover(P, m, x0, x1, ramp, flip, vents):
    """電池の覆い: 屋根の幅いっぱいの低い山。ramp = (前, 後ろ) の斜面の長さ。上に暗い板"""
    z0 = B_TOP - 0.1
    fx = flipper(flip)

    def ring(t, inset, dz=0.0):
        z = z0 + (B_COVER - z0) * t + dz
        k = 0.5 * t + 0.5 * t ** 2.5        # 下は立て、上で寝かせる
        return z, plan(x0 - ramp[0] * k - inset, x1 + ramp[1] * k + inset, 0.99 - 0.1 * t - inset, (0.3, 0.3), n=5)
    rings = [ring(t, 0.0) for t in (0.0, 0.2, 0.4, 0.6, 0.8)]
    rings += [ring(0.8 + 0.2 * math.sin(math.radians(a)), 0.2 * (1 - math.cos(math.radians(a)))) for a in (30, 60, 90)]
    stack("cover", rings, lambda *_: "pale", m, P, flip=flip)
    for s in (-1, 1):   # 側面の送風口（斜面を除いた所に並べる）
        for i in range(vents):
            c = x0 - ramp[0] + (x1 - x0 + sum(ramp)) * (i + 0.5) / vents
            side_box(P, f"cv{s}{i}", s, 0.95, fx(c - 0.85), fx(c + 0.85), z0 + 0.2, z0 + 0.4, m["fan"], 0.015)
    a, b = x0 - ramp[0] - 0.25, x1 + ramp[1] + 0.25
    n = max(1, round((a - b) / 1.25))
    w = (a - b) / n
    for i in range(n):
        box(f"cdeck{i}", *sorted((fx(a - i * w - 0.09), fx(a - (i + 1) * w + 0.09))), -0.5, 0.5, B_COVER - 0.03, B_COVER + 0.015, m["deck"], parent=P)


def b_bogie(P, m, tag, c):
    for s in (-1, 1):
        side_box(P, f"cut{tag}{s}", s, HW, c - 1.2, c + 1.2, B_SKIRT - 0.02, 0.48, m["dark"], 0.012, depth=0.3)
    rail_bogie(P, m, tag, c, 1.5, 0.26, HW + 0.05)


def b_body(P, m, L, x0, x1, flip, cab):
    """車体の殻。cab なら前の端が丸く傾く（窓は側面の帯へ続く）"""
    zs = [B_SKIRT, 0.34, 0.48, 0.62, 0.8, B_BELT, 1.3, 1.65, 2.0, 2.35, B_WIN[1] + 0.05, B_EAVE]

    def ring(z, back, inset):
        if cab:
            return plan(-END - back, x1, HW - inset, B_R, (0.03, 0.03), n=10)
        return plan(x0, x1, HW - inset, (0.03, 0.03), n=10)
    rings = [(z, ring(z, b_rake(z), 0.0)) for z in zs]
    rings += [(z, ring(z, B_RAKE + d * 1.6, d)) for z, d in dome(B_EAVE, B_TOP, 0.26)[1:]]

    def pick(x, y, z, k):
        if x < x1 + 0.02 or (not cab and x > x0 - 0.02):
            return "frame"
        if z < B_BELT:
            return "pc"
        if cab and z < B_WIN[1] + 0.05 and x > -END - b_rake(z) - B_R[0] - 0.05:
            return "fglass"
        return "light" if z < B_EAVE else "roof"
    stack("shell", rings, pick, m, P, flip=flip, cap="roof")


def b_cab(P, m, flip, rear, back):
    """先頭: 側面の帯の始まり（前の窓の傾きに沿う）・細い灯り・行き先の表示。back は帯の後ろの端"""
    fx = flipper(flip)
    top = B_WIN[1] + 0.05
    for s in (-1, 1):
        edge = [(-END - b_rake(z) - B_R[0] + 0.03, z) for z in (B_BELT, 1.5, 2.0, top)] + [(back, B_BELT), (back, top)]
        hull(f"cs{s}", [(fx(x), s * (HW + o), z) for x, z in edge for o in (-0.03, 0.012)], m["dark"], P)
        for i, (u, v) in enumerate(((0.3, 0.5), (0.5, 0.7))):
            face_panel(P, f"la{s}{i}", b_face, *sorted((s * u, s * v)), 0.64, 0.86, m["tail" if rear else "lamp"], 0.02, 0.12, flip)
    face_panel(P, "sign", b_face, -0.42, 0.42, 2.42, 2.58, m["amber"], 0.03, 0.2, flip)


def battery(part, d):
    """架線の要らない電車（3 車体）の車体 1 つ（part = "front"・"middle"・"rear"）"""
    P = rail_parent(d)
    m = materials("tg5")
    L = B_LEN[part] * V.M_PER_UNIT
    rear = part == "rear"
    flip = L if rear else 0.0
    fx = flipper(flip)
    x1 = -L + BEL
    jz = (0.34, B_BELT, 2.72, B_TOP - 0.06)
    if part == "middle":
        b_body(P, m, L, -BEL, x1, 0.0, False)
        doors(P, m, ((-1.75, -3.25), (-L + 3.25, -L + 1.75)), B_SKIRT + 0.06, B_BELT, B_WIN[1], 0.5, fx)
        windows(P, m, ((-BEL - 0.1, -1.65, 1), (-3.35, -L + 3.35, 2), (-L + 1.65, x1 + 0.1, 1)), *B_WIN, fx)
        joint(P, m, "f", L, True, *jz)
        joint(P, m, "r", L, False, *jz)
        cover(P, m, -BEL - 0.05, x1 + 0.05, (0.12, 0.12), 0.0, 3)
    else:
        b_body(P, m, L, 0.0, x1, flip, True)
        first = -END - B_RAKE - B_R[0] - 0.2          # 客室の窓の前の端
        b_cab(P, m, flip, rear, first + 0.02)
        windows(P, m, ((first, x1 + 0.1, 2),), *B_WIN, fx)
        cover(P, m, -END - B_RAKE - 0.85, x1 + 0.05, (0.6, 0.12), flip, 1)      # 運転席の上は空け、屋根の機器の箱に見せる
        b_bogie(P, m, "b", fx(-3.6))
        joint(P, m, "j", L, rear, *jz)
    litwin.align(P, edge=False)
    return P
