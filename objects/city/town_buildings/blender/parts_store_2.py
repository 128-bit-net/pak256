"""量販店・雑居ビルの 2 つめの絵（store_terrace.py・store_round.py）の部品: 連続窓・袖看板・円い水槽・日傘・ガラスの円い塔・屋上の車。MIT License。

store_*.py が読む（bpy が要る）。座標は「ゲームの座標」（x = 東、y = 南、z = 上。m）。材質は手続きだけ。
同じ面で部品を重ねない（前面を 0.01〜0.03m ずつずらす）。
"""
import math
import random

from common import G, box, cyl, light_mat
from parts import _make_consistent, flat_shade_caps, light_window, mesh_obj, wbox
from parts_town_a import cone


# ---------- 窓 ----------
def ribbon(P, side, p, a0, a1, z, h, n, frame, pal, sill, blind, seed, lit=None, blinds=0.3):
    """連続窓: a0〜a1 を n 枚に割った横長の窓。上下の枠と水切りは 1 本で通す。lit = {枚目: 灯り}（点く窓はブラインドを下ろさない）。
    ガラスは pal（(下, 上) の並び）から 1 枚ごとに選ぶ。blinds: ブラインドを下ろす割合"""
    rnd = random.Random(seed)
    lit = lit or {}
    pw = (a1 - a0) / n
    for i in range(n):
        g = pal[rnd.randrange(len(pal))]
        r, bh = rnd.random(), rnd.choice((0.35, 0.5, 0.65))
        c0, c1 = a0 + i * pw, a0 + (i + 1) * pw
        before = set(P.children)
        wbox(P, side, p, c0, c1, -0.1, 0.01, z, z + h * 0.62, g[0], name="glass")
        wbox(P, side, p, c0, c1, -0.1, 0.01, z + h * 0.62, z + h, g[1], name="glass")
        if i in lit:
            light_window(P, before, side, (c0 + c1) / 2, z, pw, h, "open", {m: lit[i] for m in g})
        elif r < blinds:
            wbox(P, side, p, c0, c1, -0.1, 0.02, z + h * (1 - bh), z + h, blind, name="blind")
        if i:
            wbox(P, side, p, c0 - 0.07, c0 + 0.07, -0.04, 0.07, z, z + h, frame, name="mull")
    for e0, e1 in ((a0 - 0.14, a0), (a1, a1 + 0.14)):
        wbox(P, side, p, e0, e1, -0.04, 0.09, z - 0.12, z + h + 0.12, frame, name="frame")
    wbox(P, side, p, a0, a1, -0.04, 0.09, z + h, z + h + 0.12, frame, name="frame")
    wbox(P, side, p, a0, a1, -0.04, 0.09, z - 0.12, z, frame, name="frame")
    wbox(P, side, p, a0 - 0.2, a1 + 0.2, -0.02, 0.16, z - 0.32, z - 0.11, sill, name="sill")


# ---------- 袖看板 ----------
def sleeve_sign(P, side, p, a, z0, z1, out, frame, board, blocks, t=0.44, gap=0.3):
    """壁から突き出す縦の看板（厚さ t、壁から gap〜gap + out）。見える面（+y の壁なら +x の面、+x の壁なら +y の面）に、
    借り手ごとの色の板 blocks（下から。字は書かない）を並べる。腕は 2 本"""
    wbox(P, side, p, a - t / 2, a + t / 2, gap, gap + out, z0, z1, board, name="sleeve")
    for z in (z0 + 0.8, z1 - 0.8):
        wbox(P, side, p, a - 0.09, a + 0.09, -0.02, gap + 0.05, z - 0.09, z + 0.09, frame, name="arm")
    n, m = len(blocks), 0.17
    h = (z1 - z0 - m) / n
    for i, mt in enumerate(blocks):
        c0, c1 = z0 + m + i * h, z0 + (i + 1) * h
        wbox(P, side, p, a + t / 2 - 0.05, a + t / 2 + 0.03, gap + 0.15, gap + out - 0.15, c0, c1, mt, name="slot")


# ---------- 屋上の物 ----------
def water_tank(P, x, y, z, r, h, body, lid, steel, leg=0.9):
    """円い水槽: 鋼の脚・胴・胴の帯・浅い円すいのふた。上端の高さ（ふたの頂点）を返す"""
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = r * 0.62
            box("leg", x + sx * q - 0.1, x + sx * q + 0.1, y + sy * q - 0.1, y + sy * q + 0.1, z, z + leg, steel, parent=P)
    box("tankbase", x - r * 0.85, x + r * 0.85, y - r * 0.85, y + r * 0.85, z + leg, z + leg + 0.16, steel, parent=P)
    zb = z + leg + 0.14
    objs = [cyl("tank", x, y, zb + h / 2, r, h, "z", body, verts=32, parent=P)]
    for k in (0.3, 0.7):
        objs.append(cyl("hoop", x, y, zb + h * k, r + 0.05, 0.13, "z", lid, verts=32, parent=P))
    flat_shade_caps(objs)
    cone("tanklid", P, x, y, zb + h - 0.02, zb + h + 0.45, r + 0.12, 0.12, lid)
    return zb + h + 0.45


def parasol(P, x, y, z, r, m, pole, table):
    """日傘と丸い卓"""
    cyl("pole", x, y, z + 1.15, 0.07, 2.3, "z", pole, verts=8, parent=P)
    flat_shade_caps([cyl("table", x, y, z + 0.72, r * 0.62, 0.08, "z", table, verts=16, parent=P)])
    o = cone("shade", P, x, y, z + 1.95, z + 2.55, r, 0.05, m, verts=8)
    for f in o.data.polygons:
        f.use_smooth = False


def roof_car(P, x, y, z, m, glass, tyre, turn=1, snow=None):
    """屋上に止めた車（長さ 4.2m は y の向き。turn = 1 で前が +y）。車体・ガラスの客室・屋根・車輪。snow: 上に載せる雪"""
    def b(n, dx, y0, y1, z0, z1, mt, bev):
        ya, yb = sorted((y + turn * y0, y + turn * y1))
        return box(n, x - dx, x + dx, ya, yb, z + z0, z + z1, mt, bevel=bev, parent=P)
    b("cwheel", 0.88, 0.95, 1.6, 0.0, 0.55, tyre, 0.0)
    b("cwheel", 0.88, -1.6, -0.95, 0.0, 0.55, tyre, 0.0)
    b("cbody", 0.92, -2.1, 2.1, 0.22, 0.86, m, 0.12)
    b("cglass", 0.78, -1.55, 0.85, 0.80, 1.32, glass, 0.10)
    b("croof", 0.74, -1.25, 0.5, 1.28, 1.44, m, 0.05)
    if snow is not None:
        b("csnow", 0.72, -1.22, 0.47, 1.42, 1.58, snow, 0.06)
        b("csnow", 0.80, 0.95, 2.0, 0.84, 0.97, snow, 0.05)


# ---------- ガラスの円い塔 ----------
def _ang_box(P, name, cx, cy, ang, r0, r1, a0, a1, z0, z1, m):
    """中心 (cx, cy) から角度 ang（x から y へ）の向きに r0〜r1、横に a0〜a1 の箱"""
    c, s = math.cos(ang), math.sin(ang)
    v = [G(cx + r * c - a * s, cy + r * s + a * c, z) for z in (z0, z1) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))]
    f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    o = mesh_obj(name, v, f, m, P)
    _make_consistent(o)
    return o


def glass_drum(P, cx, cy, r, levels, frame, spandrel, pal, core, seed, n=16, lit=None, faces=range(-2, 7)):
    """n 角のガラスの塔。levels = ((ガラスの下, 上), ...)。間は腰壁の帯（spandrel、円筒）。faces: ガラスを張る面（面 0 が +x、4 が +y）。
    lit = {(階, 面): 灯り}。r は角の半径"""
    rnd = random.Random(seed)
    step = 2 * math.pi / n
    ap, hw = r * math.cos(step / 2), r * math.sin(step / 2)
    lit = lit or {}
    objs = [cyl("drum", cx, cy, (levels[0][0] + levels[-1][1]) / 2, ap - 0.12, levels[-1][1] - levels[0][0], "z", core, verts=48, parent=P)]
    zs = [(levels[0][0] - 0.35, levels[0][0])] + [(levels[i][1], levels[i + 1][0]) for i in range(len(levels) - 1)]
    for z0, z1 in zs:
        objs.append(cyl("sp", cx, cy, (z0 + z1) / 2, r + 0.10, z1 - z0, "z", spandrel, verts=48, parent=P))
    flat_shade_caps(objs)
    for li, (z0, z1) in enumerate(levels):
        for k in faces:
            ang = k * step
            g = pal[rnd.randrange(len(pal))]
            zm = z0 + (z1 - z0) * 0.66
            _ang_box(P, "pane", cx, cy, ang, ap - 0.1, ap, -hw, hw, z0 - 0.02, zm, g[0])
            _ang_box(P, "pane", cx, cy, ang, ap - 0.1, ap, -hw, hw, zm, z1 + 0.02, g[1])
            name = lit.get((li, k))
            if name:
                _ang_box(P, "glow", cx, cy, ang, ap - 0.05, ap + 0.012, -hw + 0.27, hw - 0.27, z0 + 0.18, zm - 0.05, light_mat(g[0], name))
            _ang_box(P, "fin", cx, cy, ang + step / 2, r - 0.12, r + 0.07, -0.075, 0.075, z0 - 0.02, z1 + 0.02, frame)
