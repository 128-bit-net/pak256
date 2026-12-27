"""集合住宅（pak256_apartment。1900〜1949 年に建つ）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋上に雪）と、
向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py。番号の無い名前は番号 0 と同じ）。
夜の灯り（住戸の窓・玄関・階段）は tools/lights.py。
- 大きさ: 幅 22m（x）× 奥行き 12m（y）、5 階建て（階高 3m）15m、屋上の縁 15.6m。中心は原点。正面は +y（画面の左の面）。
- 戦前の形（#1290）: 黄土のれんがの壁、淡い石の 1 階（横の目地 2 本）・階の帯・軒の蛇腹・笠木・角の隅石。通しのバルコニーは無い。
  色は、隣に並ぶ長屋（薄い橙の壁・濃い灰の瓦）と店（赤れんが）から離した。
- 窓は縦長の上げ下げ窓（tall）。2 つ 1 組か 1 つで、石のまぐさと窓台にまとめ、日よけとカーテンの掛け方を種で選ぶ。
- 正面の 2 か所に、2〜4 階を通す箱の張り出し窓（oriel）。壁の端の面には、屋上の縁を越える煙突（breast）。
- 屋上は階段の小屋・煙突・天窓・木の水の樽・換気の筒だけ。冷房の室外機や太陽光の板は載せない（town_blocks と同じ決まり）。
- 冬は、屋上の面・笠木・屋上の物・張り出し窓の屋根・玄関の庇に雪。壁と窓は夏と同じ。
- 裏（-y）と裏側の妻（-x）は、番号 1〜3 だけに作る（番号 0 では見えない）: 台所と浴室の窓、張り出す階段室と勝手口。
- 番号 4〜7 は角の形（corner_block）: 角を 45° に落とした L 字。+y の道の側は 5 階、+x の道の側は 4 階で屋上へ出られる。
  角の 45° の面に玄関と 3 連の窓と、縁の上の立ち上がり。中庭の側に階段室の張り出し。
足元の敷地は、番号 0 が ground.py、裏と角の形が site_apartment_2.py。
"""
import math
import random

import bmesh
import bpy

import turns
from common import G, box
from parts import bmat, decal_mat, flat_shade_caps, light_inside, mesh_obj, prism, shrub, snow_cap, snow_mat, wbox
from parts_apartment_2 import side_door, snowy_leaves, tree
from parts_corner import clip, outset, place, poly, ring
from parts_town_a import glass_doors
from parts_town_b import wall_pipe

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

W, D, H = 22.0, 12.0, 15.0             # 幅（x）・奥行き（y）・屋上の面の高さ
PAR = 0.6                               # 屋上の縁の高さ
FL, NF = 3.0, 5                         # 階高・階の数
SKIN = 0.06                             # 1 階の石の出（1 階の窓と戸は、この面から測る）
ENTRANCE = -W / 2 + W / 6 * 3.5         # 玄関の中心（x。敷地の道と同じ）
SHADES = ("open", "blind", "drape", "open", "open", "drape", "short", "drape")

# 窓の列: (面に沿った位置, 種類, 始めの階, {階: 灯り})。種類は column。灯る窓は、日よけの無い暗いガラスにする（#1004）
FRONT = ((-8.9, "pair", 0, {1: "warm"}), (-5.2, "oriel", 0, {2: "warm"}), (-1.83, "pair", 0, {4: "warm"}),
         (ENTRANCE, "pair", 1, {1: "warm_dim"}), (5.2, "oriel", 0, {3: "warm"}), (8.9, "pair", 0, {2: "warm"}))
RIGHT = ((-4.1, "one", 0, {3: "warm"}), (-2.0, "one", 0, {1: "warm_dim"}), (2.0, "one", 0, {2: "warm"}), (4.1, "one", 0, {4: "warm", 0: "warm_dim"}))
BACK = ((-9.3, "one", 0, {1: "warm"}), (-7.4, "bath", 0, {}), (-5.0, "pair", 0, {3: "warm", 0: "warm_dim"}), (-2.2, "one", 0, {2: "warm"}), (-0.5, "bath", 0, {}),
        (5.6, "pair", 0, {1: "warm", 4: "warm_dim"}), (7.8, "bath", 0, {}), (9.5, "one", 0, {2: "warm"}))
LEFT = ((-4.2, "one", 0, {2: "warm"}), (0.4, "bath", 1, {}), (2.5, "one", 0, {1: "warm", 3: "warm_dim"}), (4.4, "one", 0, {4: "warm"}))
STAIR, STAIR_W, STAIR_D = 2.3, 3.0, 0.9     # 階段室の張り出し（中心・幅・出）
END_DOOR = 0.4
END_STACK = -2.2                            # -x の妻の煙突

# 角の形（番号 4〜7。番号 4 の向き）
CO, CN, CE, CT = -11.0, 1.0, 9.0, 3.6       # 妻の面・くぼんだ角（中庭）・道の側の面・45° に落とす辺
CLX = 3.4                                   # 窓の下の土の右端（x。敷地が読む）
CF5, CF4 = 5, 4                             # 階の数: +y の棟と角・+x の棟
CDOOR = -3.4                                # +x の道の側の入口（y）
CFP = (2 * CE - CT) / math.sqrt(2)          # 45° の面（升の中心から）
CSTAIR = -5.9                               # 中庭の階段室の張り出し（x）
CYDOOR = -8.0                               # +x の棟の中庭側の戸（y）
CEND = 5.0                                  # +x の棟の妻の通用口（x）
CSTACK = 5.0                                # +y の棟の妻の煙突（y）
# 面ごとの列: (面, 壁の位置, 階の数, 列)
CORNER = (
    ("+y", CE, CF5, ((-8.9, "pair", 0, {1: "warm", 4: "warm"}), (-4.9, "oriel", 0, {2: "warm"}), (-1.0, "pair", 0, {3: "warm"}), (3.0, "pair", 0, {1: "warm_dim"}))),
    ("+x", CE, CF4, ((-8.0, "oriel", 0, {2: "warm"}), (-5.4, "one", 0, {1: "warm"}), (-1.2, "one", 0, {3: "warm_dim"}))),
    ("+x", CE, CF5, ((3.1, "pair", 0, {1: "warm", 4: "warm"}),)),
    ("-x", CO, CF5, ((2.75, "pair", 0, {1: "warm", 3: "warm_dim"}), (7.25, "pair", 0, {2: "warm"}))),
    ("-y", CO, CF4, ((2.75, "pair", 0, {1: "warm_dim"}), (CEND, "bath", 1, {}), (7.25, "pair", 0, {2: "warm"}))),
    ("-y", CN, CF5, ((-9.2, "pair", 0, {3: "warm"}), (-2.9, "one", 0, {1: "warm"}), (-1.0, "bath", 0, {}))),
    ("-x", CN, CF4, ((CYDOOR, "pair", 1, {2: "warm"}), (-5.4, "bath", 0, {}), (-2.6, "pair", 0, {1: "warm_dim", 3: "warm"}))),
    ("-y", CN, CF5, ((5.3, "one", 4, {}), (7.4, "one", 4, {4: "warm"}))),
)


def build(variant):
    season, n = turns.split(variant)
    P = bpy.data.objects.new("apartment", None)
    bpy.context.scene.collection.objects.link(P)
    m, winter = all_materials(P), season == "winter"
    if turns.is_corner(n):
        corner_block(P, m, winter)
    else:
        straight_block(P, m, winter, n)
    return turns.turn(P, n)


def all_materials(P):
    """材質。れんがは、ゲームの色の段（8 きざみ）でも濃淡が残るよう、細かい斑と大きな斑を重ねる"""
    def b(name, color, **k):
        return bmat(f"a_{name}", color, P, **k)
    stone = dict(rough=0.9, spec=0.15, noise=(2.0, 0.06), bump=(60, 0.1), streak=(1.3, 0.10, True))
    m = dict(
        wall=b("wall", (0.335, 0.222, 0.125), rough=0.95, spec=0.1, noise=(3.2, 0.10), bump=(45, 0.2), streak=(1.4, 0.12, True), noise2=(0.45, 0.05, 0.42, 0.58)),
        base=b("base", (0.52, 0.475, 0.385), grime=(0.18, 0.4, 1.4), **stone),
        joint=b("joint", (0.30, 0.27, 0.215), rough=0.95, spec=0.1),
        trim=b("trim", (0.62, 0.575, 0.475), **stone),
        cap=b("cap", (0.50, 0.475, 0.41), rough=0.8, spec=0.2, noise=(2, 0.05), streak=(0.9, 0.2, True)),
        conc=b("conc", (0.30, 0.29, 0.27), rough=0.95, noise=(6, 0.1), bump=(60, 0.3)),
        sash=b("sash", (0.60, 0.58, 0.52), rough=0.5, spec=0.3),
        rail=b("rail", (0.33, 0.32, 0.29), rough=0.5, spec=0.3),
        g_lo=b("glass_lo", (0.050, 0.070, 0.090), rough=0.08, spec=0.5),
        g_hi=b("glass_hi", (0.125, 0.165, 0.205), rough=0.08, spec=0.5),
        cur0=b("curtain", (0.42, 0.34, 0.225), rough=0.9),
        cur1=b("curtain2", (0.33, 0.35, 0.33), rough=0.9),
        roof=b("roof", (0.165, 0.158, 0.148), rough=0.9, noise=(0.8, 0.10), bump=(40, 0.15), noise2=(0.35, 0.12, 0.44, 0.56)),
        lead=b("lead", (0.20, 0.215, 0.225), rough=0.6, spec=0.3, noise=(1.2, 0.05)),
        gut=b("gutter", (0.17, 0.155, 0.135), rough=0.6, spec=0.3),
        wood=b("wood", (0.150, 0.075, 0.036), rough=0.6, spec=0.3),
        cask=b("cask", (0.34, 0.195, 0.095), rough=0.75, spec=0.2, noise=(2.2, 0.09)),
        terra=b("terra", (0.46, 0.20, 0.115), rough=0.85),
        leaf=b("leaf", (0.07, 0.15, 0.045), rough=0.9, noise=(8, 0.25), bump=(25, 0.6)),
        stain=decal_mat("a_stain", (0.17, 0.115, 0.065), 0.34, 0.0, streaky=0.55),
    )
    m["doors"] = (b("door", (0.055, 0.105, 0.075), rough=0.5, spec=0.3),)
    return m


def out(side, p, d):
    """面 side の位置 p を、外へ d ずらす"""
    return p + d if side[0] == "+" else p - d


# ---------- 窓 ----------
def tall(P, m, side, p, a, zb, w, h, n, seed, lit=None, gap=0.5, sill=True):
    """縦長の上げ下げ窓 n 枚を、1 つの石のまぐさと窓台にまとめる。中ほどに横の桟、上のガラスは空の映りで明るく"""
    rnd = random.Random(seed)
    half = (n * w + (n - 1) * gap) / 2
    if sill:
        wbox(P, side, p, a - half - 0.2, a + half + 0.2, -0.04, 0.11, zb + h, zb + h + 0.17, m["trim"], name="lintel")
        wbox(P, side, p, a - half - 0.22, a + half + 0.22, -0.04, 0.17, zb - 0.17, zb, m["trim"], name="sill")
    mid, cm = zb + h * 0.5, m[f"cur{rnd.randrange(2)}"]
    for i in range(n):
        c = a - half + w / 2 + i * (w + gap)
        kind = "open" if lit else SHADES[rnd.randrange(len(SHADES))]
        before = set(P.children)
        wbox(P, side, p, c - w / 2, c + w / 2, -0.04, 0.065, zb, mid, m["g_lo"], name="glass")
        wbox(P, side, p, c - w / 2, c + w / 2, -0.04, 0.065, mid, zb + h, m["g_hi"], name="glass")
        for s0, s1 in ((c - w / 2 - 0.09, c - w / 2), (c + w / 2, c + w / 2 + 0.09)):
            wbox(P, side, p, s0, s1, -0.03, 0.085, zb, zb + h, m["sash"], name="frame")
        # 灯る窓の桟は暗くする（明るい桟は、昼の打ち消しで窓の中に桃色の横線が残る）
        # 灯りはガラスと同じ強さにする。桟は 1px より細く、弱い灯り（floor）だと、桟が過半を取った画素だけが窓の中の暗い点になる（#1373）
        wbox(P, side, p, c - w / 2, c + w / 2, -0.03, 0.085, mid - 0.04, mid + 0.04, m["gut"] if lit else m["rail"], name="rail")
        if lit:
            light_inside(P, before, side, c - w / 2 + 0.14, c + w / 2 - 0.14, zb + 0.17, zb + h - 0.2, {m["g_lo"]: lit, m["g_hi"]: lit, m["gut"]: lit})
        elif kind == "drape":
            for s0, s1 in ((c - w / 2 + 0.01, c - w / 2 + 0.23), (c + w / 2 - 0.23, c + w / 2 - 0.01)):
                wbox(P, side, p, s0, s1, -0.02, 0.075, zb + 0.15, zb + h - 0.01, cm, name="cur")
        elif kind != "open":
            wbox(P, side, p, c - w / 2 + 0.01, c + w / 2 - 0.01, -0.02, 0.075, zb + h * (0.62 if kind == "blind" else 0.8), zb + h - 0.01, cm, name="cur")


def column(P, m, side, p, a, kind, first, nf, seed, lit, winter):
    """窓の列（first 階から nf 階まで）。kind: one・pair（縦長の窓 1 つ・2 つ）、bath（浴室の小窓）、oriel（張り出し窓。1 階と最上階は pair）"""
    if kind == "oriel":
        oriel(P, m, side, p, a, 1, nf - 1, seed + 40, lit, winter)
    for f in range(first, nf):
        if kind == "oriel" and 0 < f < nf - 1:
            continue
        z, q = FL * f, p if f else out(side, p, SKIN)
        if kind == "bath":
            tall(P, m, side, q, a, z + 1.35, 0.6, 1.15, 1, seed + f)
        else:
            n = 1 if kind == "one" else 2
            tall(P, m, side, q, a, z + 0.72, 0.95 if n == 1 else 0.88, 1.92, n, seed + f, lit.get(f))
            if f:   # 窓台の下の雨だれ（縦の面だけ）
                wbox(P, side, p, a - 0.6 * n, a + 0.6 * n, 0.006, 0.012, z + 0.2, z + 0.55, m["stain"], name="stain")


def oriel(P, m, side, p, a, f0, f1, seed, lit, winter):
    """箱の張り出し窓（f0 階から f1 階の手前まで）: 段の付いた持ち送り・淡い石の枠・階の間の腰の板・前に 2 枚と脇に細い窓・鉛の屋根"""
    h, d, t = 1.36, 0.72, m["trim"]
    z0, z1 = FL * f0 + 0.2, FL * f1 - 0.1
    wbox(P, side, p, a - h + 0.36, a + h - 0.36, -0.02, d - 0.40, z0 - 0.46, z0 - 0.22, t, name="corbel")
    wbox(P, side, p, a - h + 0.16, a + h - 0.16, -0.02, d - 0.18, z0 - 0.22, z0, t, name="corbel")
    wbox(P, side, p, a - h, a + h, -0.02, d, z0, z1, t, name="oriel")
    for f in range(f0, f1):
        z, q = FL * f, out(side, p, d)
        wbox(P, side, p, a - h - 0.05, a + h + 0.05, 0.0, d + 0.06, z + 0.62, z + 0.78, m["cap"], name="osill")
        tall(P, m, side, q, a, z + 0.80, 0.98, 1.84, 2, seed + f, lit.get(f), 0.34, sill=False)
        for s in (-1, 1):   # 脇の細い窓
            s0, s1 = sorted((a + s * (h - 0.05), a + s * (h + 0.02)))
            wbox(P, side, p, s0, s1, 0.17, d - 0.15, z + 0.80, z + 1.72, m["g_lo"], name="oglass")
            wbox(P, side, p, s0, s1, 0.17, d - 0.15, z + 1.72, z + 2.64, m["g_hi"], name="oglass")
    wbox(P, side, p, a - h - 0.12, a + h + 0.12, -0.02, d + 0.13, z1, z1 + 0.16, m["cap"], name="ocornice")
    wbox(P, side, p, a - h - 0.02, a + h + 0.02, -0.02, d + 0.02, z1 + 0.16, z1 + 0.30, m["lead"], name="oroof")
    if winter:
        wbox(P, side, p, a - h - 0.05, a + h + 0.05, 0.0, d + 0.05, z1 + 0.29, z1 + 0.42, snow_mat(P), name="snowOriel")


# ---------- 壁の飾り ----------
def band_rings(P, m, pts, floors):
    """階の帯。1 階の上は太い石の段、ほかは細い帯（窓台の高さでなく、床の高さ）"""
    for f in floors:
        if f == 1:
            ring("string", pts, 0.16, 0.17, FL - 0.1, FL + 0.16, m["trim"], P)
        else:
            ring("band", pts, 0.1, 0.075, FL * f - 0.07, FL * f + 0.17, m["trim"], P)


def stone_floor(P, m, pts):
    """1 階の石: 横の目地 2 本を、奥の暗い面で見せる"""
    ring("plinth", pts, 0.14, 0.13, 0.0, 0.38, m["conc"], P)
    ring("joint", pts, 0.1, 0.02, 0.3, FL - 0.08, m["joint"], P)
    for z0, z1 in ((0.36, 1.14), (1.24, 2.02), (2.12, FL - 0.09)):
        ring("course", pts, 0.12, SKIN, z0, z1, m["base"], P)


def eaves(P, m, pts, h, winter):
    """軒の蛇腹（2 段）・屋上の縁・笠木・屋上の面と、その雪"""
    ring("bed", pts, 0.13, 0.14, h - 0.18, h + 0.02, m["trim"], P)
    ring("cornice", pts, 0.18, 0.30, h + 0.02, h + 0.22, m["trim"], P)
    ring("parapet", pts, 0.25, 0.0, h - 0.01, h + PAR - 0.12, m["wall"], P)
    ring("coping", pts, 0.28, 0.06, h + PAR - 0.12, h + PAR, m["cap"], P)
    poly("roofin", outset(pts, -0.24), h - 0.02, h + 0.08, m["roof"], P)
    if winter:
        poly("snowRoof", outset(pts, -0.23), h + 0.06, h + 0.33, snow_mat(P, "snow_roof", drift=True), P)
        ring("snowPar", pts, 0.26, 0.03, h + PAR, h + PAR + 0.1, snow_mat(P), P)


def quoins(P, m, x, y, sx, sy, h):
    """直角の角の隅石（長短を交互に）。sx・sy は角から外への向き"""
    k, z = 0, FL + 0.17
    while z < h - 0.3:
        lx, ly = (0.62, 0.40) if k % 2 else (0.40, 0.62)
        xs, ys = sorted((x + sx * 0.055, x - sx * lx)), sorted((y + sy * 0.055, y - sy * ly))
        box("quoin", *xs, *ys, z, min(z + 0.6, h - 0.19), m["trim"], parent=P)
        z, k = z + 0.6, k + 1


def rod(P, x, y, z0, z1, r0, r1, m, n=14):
    """縦の円柱・円錐台。側面だけ滑らかに"""
    c = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    v = [G(x + r * a, y + r * b, z) for r, z in ((r0, z0), (r1, z1)) for a, b in c]
    o = mesh_obj("rod", v, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, P)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()
    if r1 > 0.1:
        flat_shade_caps([o])


def stack_top(P, m, x0, x1, y0, y1, z, winter):
    """煙突の頭: 首の帯・笠石・素焼きの煙出し"""
    box("stackcap", x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, z, z + 0.2, m["cap"], parent=P)
    n = 3 if max(x1 - x0, y1 - y0) > 1.6 else 2
    for i in range(n):
        f = (i + 0.5) / n
        x, y = (x0 + (x1 - x0) * f, (y0 + y1) / 2) if x1 - x0 > y1 - y0 else ((x0 + x1) / 2, y0 + (y1 - y0) * f)
        rod(P, x, y, z + 0.18, z + 0.75, 0.24, 0.19, m["terra"], 10)
    if winter:
        snow_cap("snowStack", P, x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, z + 0.2, 0.13, snow_mat(P))


def breast(P, m, side, p, a, h, winter):
    """外の壁に付いた煙突。地面から屋上の縁の上まで通す"""
    top = h + 1.75
    wbox(P, side, p, a - 0.82, a + 0.82, -0.02, 0.50, 0.0, 0.40, m["conc"], name="bplinth")
    wbox(P, side, p, a - 0.76, a + 0.76, -0.02, 0.44, 0.40, FL - 0.1, m["base"], name="bbase")
    wbox(P, side, p, a - 0.84, a + 0.84, -0.02, 0.52, FL - 0.1, FL + 0.16, m["trim"], name="bstring")
    wbox(P, side, p, a - 0.70, a + 0.70, -0.42, 0.38, FL + 0.16, top, m["wall"], name="breast")
    wbox(P, side, p, a - 0.78, a + 0.78, -0.50, 0.46, h + PAR + 0.1, h + PAR + 0.32, m["trim"], name="bneck")
    x0, x1 = sorted((out(side, p, -0.42), out(side, p, 0.38)))
    ends = (x0, x1, a - 0.7, a + 0.7) if side[1] == "x" else (a - 0.7, a + 0.7, x0, x1)
    stack_top(P, m, *ends, top, winter)


def porch(P, m, side, p, a, w, winter, name="porch"):
    """玄関: 石の柱 2 本と平らな庇、木の両開きの戸（ガラス入り）、欄間、段"""
    q = out(side, p, SKIN)
    before = set(P.children)
    glass_doors(P, side, q, a, w, 2.15, m["wood"], m["g_hi"], m["wood"])
    light_inside(P, before, side, a - w / 2 + 0.2, a + w / 2 - 0.2, 0.75, 1.85, {m["g_hi"]: "warm_dim"})
    wbox(P, side, q, a - w / 2, a + w / 2, -0.06, 0.11, 0.1, 0.55, m["wood"], name="kick")
    h = w / 2 + 0.42
    for s in (-1, 1):   # 庇の下を壁までふさぐ（横から見て宙に浮かない）
        s0, s1 = sorted((a + s * (h - 0.28), a + s * h))
        wbox(P, side, p, s0, s1, -0.02, 0.95, 0.0, 2.5, m["trim"], name=f"{name}pier")
    wbox(P, side, p, a - h - 0.12, a + h + 0.12, -0.02, 1.10, 2.5, 2.88, m["trim"], name=name)
    wbox(P, side, p, a - h - 0.02, a + h + 0.02, 0.18, 1.0, 2.88, 2.94, m["lead"], name=f"{name}top")
    wbox(P, side, p, a - h + 0.29, a + h - 0.29, 0.0, 1.05, 0.0, 0.15, m["conc"], name="step")
    if winter:
        wbox(P, side, p, a - h - 0.08, a + h + 0.08, 0.18, 1.06, 2.87, 3.02, snow_mat(P), name="snowPorch")


def stair_bay(P, m, side, p, a, nf, winter, lit, top=0.9):
    """裏の階段室: 壁から張り出し、屋上の縁より高い箱。踊り場の窓は住戸の窓と半階ずれ、足元が勝手口"""
    w, h = STAIR_W / 2, FL * nf + top
    wbox(P, side, p, a - w - 0.13, a + w + 0.13, 0.0, STAIR_D + 0.13, 0.0, 0.38, m["conc"], name="bplinth")
    wbox(P, side, p, a - w - SKIN, a + w + SKIN, 0.0, STAIR_D + SKIN, 0.38, FL - 0.1, m["base"], name="bbase")
    wbox(P, side, p, a - w - 0.15, a + w + 0.15, 0.0, STAIR_D + 0.15, FL - 0.1, FL + 0.16, m["trim"], name="bstring")
    wbox(P, side, p, a - w, a + w, -2.4, STAIR_D, FL + 0.1, h, m["wall"], name="bay")
    wbox(P, side, p, a - w - 0.16, a + w + 0.16, -2.56, STAIR_D + 0.16, h, h + 0.2, m["cap"], name="baycap")
    wbox(P, side, p, a - w + 0.1, a + w - 0.1, -2.3, STAIR_D - 0.1, h + 0.17, h + 0.23, m["roof"], name="bayroof")
    q = out(side, p, STAIR_D)
    for k in range(nf - 1):
        tall(P, m, side, q, a, FL * k + 3.85, 0.95, 1.75, 2, 900 + k, "warm_dim" if k in lit else None, 0.2)
    side_door(P, m, side, out(side, q, SKIN), a, (2.0, 0.9), winter)
    if winter:
        wbox(P, side, p, a - w - 0.12, a + w + 0.12, -2.52, STAIR_D + 0.12, h + 0.2, h + 0.33, snow_mat(P), name="snowBay")


# ---------- 屋上の物 ----------
def stair_hut(P, m, x0, x1, y0, y1, z, door, a, winter):
    """屋上へ出る階段の小屋（れんが・笠木・木の戸・小窓）"""
    box("hut", x0, x1, y0, y1, z - 0.02, z + 2.25, m["wall"], parent=P)
    box("hutcap", x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, z + 2.25, z + 2.43, m["cap"], parent=P)
    box("hutroof", x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, z + 2.4, z + 2.46, m["roof"], parent=P)
    p = {"+y": y1, "-y": y0, "+x": x1, "-x": x0}[door]
    wbox(P, door, p, a - 0.58, a + 0.58, -0.02, 0.05, z, z + 2.06, m["trim"], name="hutframe")
    wbox(P, door, p, a - 0.45, a + 0.45, -0.01, 0.08, z + 0.01, z + 1.94, m["wood"], name="hutdoor")
    if winter:
        snow_cap("snowHut", P, x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, z + 2.43, 0.15, snow_mat(P), inset=0.05)


def chimney(P, m, x0, x1, y0, y1, z, h, winter):
    box("stack", x0, x1, y0, y1, z - 0.02, z + h, m["wall"], parent=P)
    stack_top(P, m, x0, x1, y0, y1, z + h, winter)


def skylight(P, m, x0, x1, y0, y1, z, winter):
    """切妻の天窓（棟が x の向き）: 立ち上がり・ガラス・太い桟"""
    zb, zr = z + 0.45, z + 1.2
    box("skycurb", x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, z - 0.02, zb, m["trim"], parent=P)
    prism("skyglass", x0, x1, y0, y1, zb - 0.01, zr, m["g_hi"], P)
    n = max(2, round((x1 - x0) / 1.0))
    for i in range(n + 1):
        c = x0 + (x1 - x0) * i / n
        prism("skybar", c - 0.08, c + 0.08, y0 - 0.05, y1 + 0.05, zb - 0.02, zr + 0.06, m["sash"], P)
    ym = (y0 + y1) / 2
    box("skyridge", x0 - 0.09, x1 + 0.09, ym - 0.1, ym + 0.1, zr - 0.05, zr + 0.12, m["sash"], parent=P)
    if winter:
        box("snowSky", x0 - 0.07, x1 + 0.07, ym - 0.22, ym + 0.22, zr - 0.12, zr + 0.2, snow_mat(P), bevel=0.06, parent=P)


def barrel(P, m, x, y, z, winter):
    """木の水の樽（台・鉄のたが・円錐の蓋）"""
    for i in (-1, 1):
        box("bleg", x + i * 0.6 - 0.14, x + i * 0.6 + 0.14, y - 0.9, y + 0.9, z - 0.02, z + 0.5, m["wood"], parent=P)
    rod(P, x, y, z + 0.48, z + 0.62, 1.12, 1.12, m["wood"], 18)
    rod(P, x, y, z + 0.6, z + 2.1, 1.02, 0.96, m["cask"], 18)
    for f in (0.95, 1.6):
        rod(P, x, y, z + f, z + f + 0.13, 1.05, 1.04, m["gut"], 18)
    rod(P, x, y, z + 2.1, z + 2.65, 1.14, 0.05, m["snow"] if winter else m["lead"], 18)


def vent(P, m, x, y, z):
    """換気の筒（円い笠）"""
    rod(P, x, y, z - 0.02, z + 1.0, 0.26, 0.26, m["lead"], 12)
    rod(P, x, y, z + 1.0, z + 1.32, 0.5, 0.06, m["snow"] if "snow" in m else m["lead"], 12)


# ---------- 番号 0〜3 ----------
def straight_block(P, m, winter, layout):
    """正面 +y の棟。裏の部品は番号 1〜3 だけに足す"""
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if winter:
        m["snow"] = snow_mat(P)
    box("core", x0, x1, y0, y1, 0.3, H, m["wall"], parent=P)
    stone_floor(P, m, pts)
    band_rings(P, m, pts, range(1, NF))
    eaves(P, m, pts, H, winter)
    for x, y in pts:
        quoins(P, m, x, y, 1 if x > 0 else -1, 1 if y > 0 else -1, H)

    faces = [("+y", y1, FRONT), ("+x", x1, RIGHT)] + ([("-y", y0, BACK), ("-x", x0, LEFT)] if layout else [])
    for k, (side, p, cols) in enumerate(faces):
        for i, (a, kind, first, lit) in enumerate(cols):
            column(P, m, side, p, a, kind, first, NF, 1000 * k + 50 * i + 7, lit, winter)
    porch(P, m, "+y", y1, ENTRANCE, 1.8, winter)
    breast(P, m, "+x", x1, 0.0, H, winter)
    breast(P, m, "-x", x0, END_STACK, H, winter)

    z = H + 0.08
    stair_hut(P, m, -8.0, -4.9, -3.6, -0.7, z, "+y", -6.4, winter)
    chimney(P, m, -3.1, -2.3, 1.2, 3.2, z, 1.6, winter)
    skylight(P, m, -0.6, 3.4, -1.7, 0.7, z, winter)
    barrel(P, m, 7.0, -2.4, z, winter)
    for x, y in ((-8.4, 2.9), (5.4, 2.7), (-1.8, -3.9)):
        vent(P, m, x, y, z)
    for i in range(6):                  # 1 階の窓の前の植え込み
        if i != 3:
            for k, (da, r, h) in enumerate(((-0.6, 0.5, 0.8), (0.6, 0.45, 0.75))):
                shrub(P, x0 + W / 6 * (i + 0.5) + da, y1 + 0.62, r, h, m["leaf"], 80 + 10 * k + i)
    if layout:
        back_side(P, m, winter)


def back_side(P, m, winter):
    y0, x0 = -D / 2, -W / 2
    stair_bay(P, m, "-y", y0, STAIR, NF, winter, (0, 2))
    side_door(P, m, "-x", out("-x", x0, SKIN), END_DOOR, winter=winter)
    for a in (-6.75, 8.6):
        wall_pipe(P, "-y", out("-y", y0, 0.13), a, 0.38, H - 0.2, m["gut"])
    for i, x in enumerate((-10.2, -9.0, -5.6, -4.4, -3.2, -2.0, 5.0, 6.2, 9.6)):
        shrub(P, x, y0 - 0.65, 0.5, 0.78, m["leaf"], 110 + i)
    for i, y in enumerate((-4.6, -3.4, 2.4, 3.6, 4.8)):
        shrub(P, x0 - 0.65, y, 0.5, 0.75, m["leaf"], 125 + i)


# ---------- 角の形（番号 4〜7） ----------
def corner_block(P, m, winter):
    """角を 45° に落とした L 字。番号 4 の向き（+y と +x が道）で作る"""
    h5, h4 = FL * CF5, FL * CF4
    if winter:
        m["snow"] = snow_mat(P)
    whole = [(CO, CN), (CN, CN), (CN, CO), (CE, CO), (CE, CE - CT), (CE - CT, CE), (CO, CE)]
    tall_ = [(CO, CN), (CE, CN), (CE, CE - CT), (CE - CT, CE), (CO, CE)]
    low = [(CN, CO), (CE, CO), (CE, CN + 0.5), (CN, CN + 0.5)]   # 角の棟の中へ 0.5m 入れて、壁の所で切る（壁の際に縁を作らない）
    poly("core", tall_, 0.3, h5, m["wall"], P)
    box("core4", CN, CE, CO, CN, 0.3, h4, m["wall"], parent=P)
    stone_floor(P, m, whole)
    band_rings(P, m, whole, range(1, CF4))
    band_rings(P, m, tall_, (CF4,))
    eaves(P, m, tall_, h5, winter)
    before = set(P.children)
    eaves(P, m, low, h4, winter)
    for o in set(P.children) - before:
        clip(o, (0, CN), (0, 1))
    for x, y, sx, sy, h in ((CO, CE, -1, 1, h5), (CO, CN, -1, -1, h5), (CN, CO, -1, -1, h4), (CE, CO, 1, -1, h4)):
        quoins(P, m, x, y, sx, sy, h)

    for k, (side, p, nf, cols) in enumerate(CORNER):
        for i, (a, kind, first, lit) in enumerate(cols):
            column(P, m, side, p, a, kind, first, nf, 3000 + 300 * k + 50 * i, lit, winter)
    corner_face(P, m, winter)
    road_stair(P, m, winter)
    breast(P, m, "-x", CO, CSTACK, h5, winter)
    stair_bay(P, m, "-y", CN, CSTAIR, CF5, winter, (1, 3))
    side_door(P, m, "-x", out("-x", CN, SKIN), CYDOOR, (1.8, 0.9), winter)
    side_door(P, m, "-y", out("-y", CO, SKIN), CEND, winter=winter)
    wall_pipe(P, "+x", out("+x", CE, 0.13), CN - 0.5, 0.38, h4 - 0.2, m["gut"])
    corner_roof(P, m, winter, h5, h4)

    for i in range(10):
        shrub(P, -10.4 + 1.4 * i, CE + 0.67, 0.5, 0.8, m["leaf"], 80 + i)
    for i, y in enumerate((-10.2, -8.9, -7.6, -6.3, -1.1, 0.2, 1.5, 2.8, 4.1)):
        shrub(P, CE + 0.67, y, 0.5, 0.8, m["leaf"], 95 + i)
    for i, y in enumerate((1.8, 3.0, 6.4, 7.6)):
        shrub(P, CO - 0.67, y, 0.5, 0.75, m["leaf"], 105 + i)
    m.update(trunk=bmat("a_trunk", (0.15, 0.10, 0.062), P, rough=0.95),
             leaf0=bmat("a_leaf0", (0.095, 0.185, 0.050), P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)),
             leaf1=bmat("a_leaf1", (0.125, 0.225, 0.062), P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)))
    tree(P, m, -7.6, -7.6, 4.6, 1.7, 25)
    if winter:
        snowy_leaves(P, m)


def corner_face(P, m, winter):
    """角の 45° の面: 玄関、2 階から上は付け柱の間に 3 連の窓、屋上の縁の上に石の立ち上がり"""
    before, h = set(P.children), FL * CF5
    for s in (-1, 1):
        wbox(P, "+y", CFP, s * 2.05 - 0.24, s * 2.05 + 0.24, -0.02, 0.2, FL + 0.16, h - 0.18, m["trim"], name="pier")
    for f in range(1, CF5):
        tall(P, m, "+y", CFP, 0.0, FL * f + 0.72, 0.88, 1.92, 3, 700 + f, "warm_dim" if f in (1, 3) else None, 0.3)
    wbox(P, "+y", CFP, -2.3, 2.3, -0.32, 0.10, h + PAR - 0.13, h + PAR + 0.62, m["trim"], name="crown")
    wbox(P, "+y", CFP, -1.25, 1.25, -0.30, 0.08, h + PAR + 0.62, h + PAR + 1.05, m["trim"], name="crown2")
    wbox(P, "+y", CFP, -1.05, 1.05, 0.0, 0.13, h + PAR + 0.05, h + PAR + 0.45, m["joint"], name="crownpanel")   # 字の無い石の彫り込み（銘板ではない）
    caps = ((-2.4, -1.25, 0.62), (1.25, 2.4, 0.62), (-1.37, 1.37, 1.05))
    for a0, a1, z in caps:
        wbox(P, "+y", CFP, a0, a1, -0.40, 0.18, h + PAR + z, h + PAR + z + 0.14, m["cap"], name="crowncap")
        if winter:
            wbox(P, "+y", CFP, a0 + 0.03, a1 - 0.03, -0.37, 0.15, h + PAR + z + 0.14, h + PAR + z + 0.24, snow_mat(P), name="snowCrown")
    porch(P, m, "+y", CFP, 0.0, 1.9, winter)
    place(P, before, (0, 0), 45)


def road_stair(P, m, winter):
    """+x の道の側の入口: 半階ずれた階段の窓の列と玄関"""
    for k in range(CF4 - 1):
        tall(P, m, "+x", CE, CDOOR, FL * k + 3.95, 1.1, 1.6, 1, 800 + k, "warm_dim" if k == 1 else None)
    porch(P, m, "+x", CE, CDOOR, 1.5, winter, "sideporch")


def corner_roof(P, m, winter, h5, h4):
    """屋上: 5 階の面に階段の小屋・煙突・天窓、4 階の面は角の棟からの戸・水の樽・換気の筒"""
    z5, z4 = h5 + 0.08, h4 + 0.08
    stair_hut(P, m, 1.6, 4.6, 2.6, 5.4, z5, "-x", 4.0, winter)
    chimney(P, m, -3.4, -1.4, 4.4, 5.2, z5, 1.5, winter)
    skylight(P, m, -9.0, -5.6, 3.8, 6.2, z5, winter)
    for x, y, z in ((-1.2, 7.4, z5), (6.4, 3.0, z5), (2.8, -3.4, z4), (6.8, -1.6, z4)):
        vent(P, m, x, y, z)
    wbox(P, "-y", CN, 2.5, 3.7, -0.02, 0.06, z4, z4 + 2.2, m["trim"], name="rdframe")   # 4 階の屋上へ出る戸
    wbox(P, "-y", CN, 2.64, 3.56, -0.01, 0.09, z4 + 0.01, z4 + 2.06, m["wood"], name="rdoor")
    barrel(P, m, 5.4, -7.6, z4, winter)
