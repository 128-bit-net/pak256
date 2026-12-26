"""Blender で描く船のモデルが共有する部品（#765）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る）。モデルは自分のフォルダから
`sys.path` にこのフォルダ（objects/vehicle/water/blender）を足して `import parts_ship` する（docs/blender-art.md の「モデルの決まり」）。
座標はモデルの座標（親のローカル。m）: x = 前（船首が +L/2、船尾が −L/2）、y = 右、z = 上（喫水線が 0）。
船ごとに違う値（長さ・幅・甲板の高さ・上部構造の位置・窓の作り）は引数で受ける。旅客船のほか、貨物船・大型フェリー（0.47 倍・768 のセル）・
大型客船でも使う前提で、寸法は全部引数にしてある。形や材質を変えると、読み込む船の絵が全部変わる（直したら `tools/redraw_check.py --blender`）。

- 船体 `Hull`: 上から見た甲板の縁の輪郭（draw_ships.hull_of と同じ点: 船首の先・船首のとがりの半ば・肩・船尾）を
  なめらかにし、船首の反り（sheer）・船首の傾き（rake）・船尾の張り出し（counter）・舷側の開き（flare）を付けて張る。
  `Hull.build` が船体の側面と甲板、`Hull.edge` が甲板の縁の点の輪（ブルワーク・手すりが沿う）、`Hull.side_point` が舷側の面の点と法線を返す。
- 甲板の縁: 低い白い壁 `bulwark`（案 A）・柱と横棒の手すり `railing`（案 B）。どちらも閉じた点の輪に沿う。
- 上部構造: 箱 `deckhouse`（屋根の張り出し付き）と、窓の列 `windows`（"framed" = 枠つきの 1 枚ずつ、"band" = 横長のガラスの帯と縦の方立）。
- 煙突 `funnel`（楕円の断面・後ろへの傾き・上の暗い帯・口の穴）、舷窓 `portholes`、救命艇 `lifeboat`、救命浮き輪 `life_ring`、錨の穴 `hawse`。
- 会社の色（#822）: `company_hull`（船体の側面。喫水線の帯より上を色1）・`company_funnel`（煙突の本体を色2）・`keep`（舷窓・錨の穴を会社の色から守る）。
  会社の色の面の下は灰 `UNDER`（縮めた縁に混ざる色。どの会社の色にも合う）。
- 描き込み（#1241。甲板・屋上・船体の小さな部品。寸法は全部引数）: 塗り `deck_seams`（甲板の継ぎ目）・`hull_seams`（外板の継ぎ目。会社の色を 1 段下げる）、
  換気 `vent_box`・`mushroom`、扉 `door`、煙突 `funnel_ring`（帯と台）・`funnel_pipes`、甲板の道具 `stairs`・`bollards`・`winch`・`hatch`・`anchor`・
  `davits`・`radar`・`stern_door`、屋上の `skylight`・`aircon`・`cross_seams`、部品の材質 `fittings`、客の甲板 `pool`・`loungers`・`bench`・`awning`・`roof_house`。甲板に置く物の z は `Hull.zd` に反りのふくらみを足した `deck_at` で取る。
- 夜の灯り（#963）: `night`（材質の辞書に、灯る窓・前の灯・後ろの灯を足す）・`lamp`（前か後ろだけを向く灯）。窓は、部品を全部置いた後に
  `litwin.align(P)` で画素の境にそろえる（tools/blender/litwin.py）。
- 材質: 船体の塗装 `hull_paint`（喫水線の帯と水際の汚れ）、甲板の板目 `deck_planks`、塗装 `paint`、上下で 2 色の塗装 `two_tone`、窓のガラス `glass`。
細い物は 3px 前後の面になる太さに誇張する（docs/art-style.md の 1.3）。部品は同じ面に重ねない（0.01〜0.03m ずらす）。
"""
import math

import bpy
import litwin

from common import G, box, light_mat, mat, player_keep, player_mat, player_zone, principled


# ---------------- 形の下ごしらえ ----------------
def _sub(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def _norm(a):
    n = math.sqrt(_dot(a, a)) or 1.0
    return tuple(c / n for c in a)


def solid(name, verts, faces, m, parent, inside, smooth=()):
    """頂点（モデルの座標）と面から物を作る。面の向きは、inside(面の中心) -> 中の点 から離れる向きにそろえる
    （開いた面でも外を向く。bmesh の向きの推定に頼らない）。m は材質 1 つか、材質の並び（面ごとの番号は faces の要素 (面, 番号)）。
    smooth はなめらかにする面の番号"""
    mats = m if isinstance(m, (list, tuple)) else [m]
    idx = []
    fixed = []
    for f in faces:
        if isinstance(f[0], (list, tuple)):
            f, k = f
        else:
            k = 0
        pts = [verts[i] for i in f]
        c = tuple(sum(p[q] for p in pts) / len(pts) for q in range(3))
        n = (0.0, 0.0, 0.0)
        for a in range(len(pts)):   # Newell の法線
            p, q = pts[a], pts[(a + 1) % len(pts)]
            n = (n[0] + (p[1] - q[1]) * (p[2] + q[2]), n[1] + (p[2] - q[2]) * (p[0] + q[0]), n[2] + (p[0] - q[0]) * (p[1] + q[1]))
        if _dot(n, _sub(c, inside(c))) < 0:
            f = tuple(reversed(f))
        fixed.append(tuple(f))
        idx.append(k)
    me = bpy.data.meshes.new(name)
    # モデルの座標の面の向きは、G（y を返す）で裏返るので、頂点の順を逆にして渡す
    me.from_pydata([G(*p) for p in verts], [], [tuple(reversed(f)) for f in fixed])
    me.update()
    for k, p in enumerate(me.polygons):
        p.use_smooth = k in smooth
        p.material_index = idx[k]
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for mm in mats:
        o.data.materials.append(mm)
    o.parent = parent
    return o


def loft(name, rings, m, parent, inside, close=True, tip0=None, tip1=None, smooth=True):
    """同じ点の数の輪を順に張る。close は輪を閉じる。tip0・tip1 は両端をふさぐ扇の頂点（省くと開いたまま）"""
    k = len(rings[0])
    verts = [p for r in rings for p in r]
    faces = []
    span = k if close else k - 1
    for i in range(len(rings) - 1):
        for j in range(span):
            a, b = i * k + j, i * k + (j + 1) % k
            faces.append((a, b, b + k, a + k))
    nside = len(faces)
    for idx, tip in ((0, tip0), (len(rings) - 1, tip1)):
        if tip is None:
            continue
        verts.append(tip)
        ci = len(verts) - 1
        for j in range(span):
            faces.append((idx * k + j, idx * k + (j + 1) % k, ci))
    return solid(name, verts, faces, m, parent, inside, smooth=range(nside) if smooth else ())


def offset_loop(pts, d):
    """閉じた点の輪（x, y）を内へ d だけずらす（凸の輪。角は斜めに伸ばすが、伸びは 2 倍まで）"""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sgn = 1.0 if area > 0 else -1.0     # 左回り（面積が正）なら内は辺の左
    out = []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        normals = []
        for a, b in ((p0, p1), (p1, p2)):
            ex, ey = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(ex, ey) or 1.0
            normals.append((-ey / ln * sgn, ex / ln * sgn))
        nx, ny = normals[0][0] + normals[1][0], normals[0][1] + normals[1][1]
        ln = math.hypot(nx, ny) or 1.0
        nx, ny = nx / ln, ny / ln
        cosh = max(0.5, nx * normals[0][0] + ny * normals[0][1])
        out.append((p1[0] + nx * d / cosh, p1[1] + ny * d / cosh))
    return out


def loop_length(pts):
    return sum(math.dist(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts)))


def along_loop(pts, s):
    """閉じた輪の上で、始めから長さ s の点と、その辺の番号"""
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        d = math.dist(a, b)
        if s <= d or i == n - 1:
            t = min(1.0, s / d) if d else 0.0
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), i
        s -= d
    return pts[0], 0


# ---------------- 船体 ----------------
class Hull:
    """船体。上から見た甲板の縁は draw_ships.hull_of の輪郭（船首の先 0、船首のとがり bow の半ばで幅の 0.7、肩 bow で幅いっぱい、
    船尾で幅の stern 倍）をなめらかにした形。b は船首の先から後ろへの距離（m）、t は高さの割合（0 = 喫水線、1 = 甲板）。

    length・half: 長さと幅の半分。bow: 船首のとがる部分の長さ。deck_z: 甲板の高さ（船体の真ん中）。
    sheer = (船首の上がり, 船尾の上がり)（m。船首から 0.4 の長さ・船尾から 0.3 の長さで 2 次で上がる）。
    rake: 喫水線での船首の先の後退（m。船首の傾き）。counter: 喫水線での船尾の前進（m。船尾の張り出し）。
    flare = (真ん中の開き, 船首の開きの足し)（喫水線の幅が甲板の幅より狭くなる割合）。stern_r: 船尾の角の丸み（m）"""

    def __init__(self, length, half, bow, stern=0.92, deck_z=1.6, sheer=(0.5, 0.2), rake=0.9, counter=0.5,
                 flare=(0.05, 0.3), stern_r=0.6, n_bow=12, n_side=12, n_arc=4):
        self.L, self.h, self.bow, self.stern = length, half, bow, stern
        self.deck_z, self.sheer, self.rake, self.counter, self.flare, self.r = deck_z, sheer, rake, counter, flare, stern_r
        # 船首のとがり: 幅 = half·(1 − (1 − u)^p)。u = 0.5 で幅の 0.7（hull_of の点）になる p
        self.p = math.log(0.3) / math.log(0.5)
        self.n_bow, self.n_side, self.n_arc = n_bow, n_side, n_arc

    def X(self, b):
        return self.L / 2 - b

    def hw(self, b):
        """甲板の縁の幅の半分"""
        if b <= self.bow:
            return self.h * (1 - (1 - b / self.bow) ** self.p)
        return self.h + (self.h * self.stern - self.h) * (b - self.bow) / (self.L - self.bow)

    def zd(self, b):
        """甲板の縁の高さ（反り）"""
        f = max(0.0, 1 - b / (0.4 * self.L))
        a = max(0.0, (b - 0.7 * self.L) / (0.3 * self.L))
        return self.deck_z + self.sheer[0] * f * f + self.sheer[1] * a * a

    def plan(self):
        """右舷の甲板の縁の点 (b, y)（船首の先は含めない）。船首は先に寄せて細かく、船尾の角は丸める"""
        pts = [(self.bow * (i / self.n_bow) ** 1.4, 0.0) for i in range(1, self.n_bow + 1)]
        pts = [(b, self.hw(b)) for b, _ in pts]
        end = self.L - self.r
        pts += [(self.bow + (end - self.bow) * i / self.n_side, 0.0) for i in range(1, self.n_side + 1)]
        pts = [(b, self.hw(b)) for b, _ in pts]
        ys = self.hw(self.L)
        for j in range(1, self.n_arc + 1):
            th = math.pi / 2 * j / self.n_arc
            pts.append((end + self.r * math.sin(th), ys - self.r + self.r * math.cos(th)))
        return pts

    def point(self, b, y, t):
        """甲板の縁の点 (b, y) の真下の、高さの割合 t の舷側の点（モデルの座標）"""
        s = 1 - t
        fb = max(0.0, 1 - b / self.bow)
        fs = max(0.0, (b - (self.L - 4.0)) / 4.0)
        b2 = b + self.rake * s ** 1.3 * fb - self.counter * s ** 1.3 * fs
        y2 = y * (1 - (self.flare[0] + self.flare[1] * fb) * s ** 1.5)
        return (self.X(b2), y2, t * self.zd(b))

    def ring(self, t):
        pl = self.plan()
        return [self.point(0.0, 0.0, t)] + [self.point(b, y, t) for b, y in pl] + [self.point(b, -y, t) for b, y in reversed(pl)]

    def edge(self, z_off=0.0):
        """甲板の縁の点の輪 (x, y, z)（船首の先から右舷を後ろへ、左舷を前へ）"""
        return [(x, y, z + z_off) for x, y, z in self.ring(1.0)]

    def inside(self, c):
        # 船首の先・船尾の板（真ん中の線の近くの面）も外を向くよう、中の点は両端から 3m 内に取る
        return (max(-self.L / 2 + 3.0, min(self.L / 2 - 3.0, c[0])), 0.0, self.deck_z * 0.5)

    def build(self, name, m_side, m_deck, parent, camber=0.08, levels=(0.0, 0.12, 0.3, 0.55, 0.8, 1.0)):
        """船体の側面（なめらか）と甲板（平ら。真ん中が camber だけ高い）。甲板は側面と別の物（頂点を共有すると陰が混ざる。#774）"""
        rings = [self.ring(t) for t in levels]
        side = loft(name, rings, m_side, parent, self.inside)
        pl = self.plan()
        verts = [self.point(0.0, 0.0, 1.0)]
        for b, y in pl:
            x, ys, z = self.point(b, y, 1.0)
            verts += [(x, ys, z), (x, 0.0, z + camber * min(1.0, y / self.h)), (x, -ys, z)]
        faces = [(0, 1, 2), (0, 2, 3)]
        for i in range(len(pl) - 1):
            a, b = 1 + 3 * i, 4 + 3 * i
            faces += [(a, a + 1, b + 1, b), (a + 1, a + 2, b + 2, b + 1)]
        n = len(pl)
        last = 1 + 3 * (n - 1)
        faces.append((last, last + 1, last + 2))
        deck = solid(f"{name}_deck", verts, faces, m_deck, parent, lambda c: (c[0], c[1], c[2] - 1.0))
        return side, deck

    def side_point(self, b, z, side):
        """舷側の、船首から b・高さ z の点と外向きの法線（side = +1 右舷、−1 左舷）"""
        y = side * self.hw(b)
        t = min(1.0, max(0.0, z / self.zd(b)))
        p = self.point(b, y, t)
        db = _sub(self.point(b + 0.05, side * self.hw(b + 0.05), t), self.point(b - 0.05, side * self.hw(b - 0.05), t))
        dt = _sub(self.point(b, y, min(1.0, t + 0.05)), self.point(b, y, max(0.0, t - 0.05)))
        n = _norm(_cross(db, dt))
        if n[1] * side < 0:
            n = tuple(-c for c in n)
        return p, n


class Draft:
    """喫水の変わる船体（Hull を継ぐ船体の前に混ぜる: `class X(Draft, Hull)`）。積んだ絵では、親（pivot）を sink だけ下げ、
    船体は水面（モデルの座標で z = sink）から上だけを張る。船体の線（反り・傾き）と喫水線の帯の高さは空の絵と同じで、帯が sink の分だけ水に隠れる（#1277）"""

    sink = 0.0

    def ring(self, t):
        def at(b, y):
            top = self.zd(b)
            return self.point(b, y, (self.sink + (top - self.sink) * t) / top)
        pl = self.plan()
        return [at(0.0, 0.0)] + [at(b, y) for b, y in pl] + [at(b, -y) for b, y in reversed(pl)]


def disc(name, center, normal, r, m, parent, off=0.02, k=12, thick=0.0):
    """面に沿わせた円（舷窓・錨の穴）。面の点 center から法線 normal の向きへ off だけ出す。thick > 0 なら厚みを付ける"""
    n = _norm(normal)
    up = (0.0, 0.0, 1.0)
    u = _cross(up, n)
    if _dot(u, u) < 1e-6:
        u = (1.0, 0.0, 0.0)
    u = _norm(u)
    v = _norm(_cross(n, u))
    rings = []
    for d in ((off, off + thick) if thick else (off,)):
        c = tuple(center[q] + n[q] * d for q in range(3))
        rings.append([tuple(c[q] + r * (math.cos(2 * math.pi * i / k) * u[q] + math.sin(2 * math.pi * i / k) * v[q]) for q in range(3))
                      for i in range(k)])
    inner = tuple(center[q] - n[q] * 1.0 for q in range(3))
    if thick:
        return loft(name, rings, m, parent, lambda c: inner, tip1=tuple(center[q] + n[q] * (off + thick) for q in range(3)), smooth=False)
    verts = rings[0]
    return solid(name, verts, [tuple(range(k))], m, parent, lambda c: inner)


def portholes(name, hull, b_list, z, r, m, parent, sides=(-1, 1)):
    """舷窓の列（船首からの位置 b_list・高さ z・半径 r）"""
    for side in sides:
        for i, b in enumerate(b_list):
            p, n = hull.side_point(b, z, side)
            disc(f"{name}{side}_{i}", p, n, r, m, parent)


def hawse(name, hull, b, z, r, m, parent):
    """船首の両舷の錨の穴（暗い円）"""
    for side in (-1, 1):
        p, n = hull.side_point(b, z, side)
        disc(f"{name}{side}", p, n, r, m, parent)


# ---------------- 甲板の縁 ----------------
def _band(name, loop, z_lo, z_hi, thick, m, parent, out=0.0):
    """閉じた輪（x, y）に沿う、厚さ thick の壁。外の面は輪から out だけ内。z_lo・z_hi は点ごとの高さの並び"""
    outer = offset_loop(loop, out) if out else list(loop)
    inner = offset_loop(loop, out + thick)
    n = len(loop)
    verts = []
    for i in range(n):
        verts += [(outer[i][0], outer[i][1], z_lo[i]), (outer[i][0], outer[i][1], z_hi[i]),
                  (inner[i][0], inner[i][1], z_hi[i]), (inner[i][0], inner[i][1], z_lo[i])]
    faces = []
    for i in range(n):
        a, b = 4 * i, 4 * ((i + 1) % n)
        faces += [(a, a + 1, b + 1, b), (a + 1, a + 2, b + 2, b + 1), (a + 2, a + 3, b + 3, b + 2), (a + 3, a, b, b + 3)]
    mid = offset_loop(loop, out + thick / 2)

    def inside(c):
        # 面の中心に一番近い、壁の真ん中の線の点（厚さの真ん中・高さの真ん中）
        j = min(range(n), key=lambda q: (mid[q][0] - c[0]) ** 2 + (mid[q][1] - c[1]) ** 2)
        return (mid[j][0], mid[j][1], (z_lo[j] + z_hi[j]) / 2)
    return solid(name, verts, faces, m, parent, inside)


def bulwark(name, edge, height, thick, m, parent, sink=0.08, out=0.01):
    """甲板の縁の低い壁（案 A）。edge は甲板の縁の点の輪 (x, y, z)。壁は z − sink から z + height"""
    loop = [(x, y) for x, y, _ in edge]
    return _band(name, loop, [z - sink for *_, z in edge], [z + height for *_, z in edge], thick, m, parent, out)


def railing(name, edge, height, m, parent, pitch=1.5, post=0.16, top=(0.24, 0.12), mid=(0.16, 0.1), mid_z=0.5, out=0.03):
    """柱と横棒の手すり（案 B）。縮めても点線にならないよう太さを誇張する（上の横棒 0.24m・柱 0.16m 角）。
    top・mid = (横棒の高さ, 厚さ)。mid_z は中の横棒の高さの割合。柱は輪に沿って pitch ごと"""
    loop = [(x, y) for x, y, _ in edge]
    zs = [z for *_, z in edge]
    objs = [_band(f"{name}_top", loop, [z + height - top[0] for z in zs], [z + height for z in zs], top[1], m, parent, out)]
    objs.append(_band(f"{name}_mid", loop, [z + height * mid_z - mid[0] / 2 for z in zs], [z + height * mid_z + mid[0] / 2 for z in zs],
                      mid[1], m, parent, out + (top[1] - mid[1]) / 2))
    total = loop_length(loop)
    n = max(3, round(total / pitch))
    line = offset_loop(loop, out + top[1] / 2)
    for i in range(n):
        (x, y), seg = along_loop(line, total * i / n)
        z = zs[seg]
        objs.append(box(f"{name}_p{i}", x - post / 2, x + post / 2, y - post / 2, y + post / 2, z - 0.05, z + height - 0.02, m, parent=parent))
    return objs


def rect_loop(x0, x1, hw):
    """長方形の輪（x0 < x1、幅の半分 hw）"""
    return [(x1, hw), (x0, hw), (x0, -hw), (x1, -hw)]


def rect_edge(x0, x1, hw, z, step=1.0):
    """長方形の輪を step ごとに区切った点の輪 (x, y, z)（手すりの柱を角でも辺でも置けるように）"""
    corners = rect_loop(x0, x1, hw)
    out = []
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        n = max(1, round(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, z) for k in range(n)]
    return out


# ---------------- 上部構造 ----------------
def deckhouse(name, x0, x1, hw, z0, z1, m_wall, m_roof, parent, eave=0.14, roof_t=0.12, bevel=0.06):
    """甲板の上の箱（壁）と、屋根の板（壁より eave だけ張り出す。軒の下に陰の線ができる）"""
    wall = box(name, x0, x1, -hw, hw, z0, z1, m_wall, bevel=bevel, parent=parent)
    roof = box(f"{name}_roof", x0 - eave, x1 + eave, -hw - eave, hw + eave, z1 - 0.04, z1 + roof_t, m_roof, bevel=0.03, parent=parent)
    return wall, roof


def _wall_box(name, along, a0, a1, fixed, out, d0, d1, z0, z1, m, parent):
    """壁の面（along の向きに a0..a1、面の位置 fixed、外の向き out = ±1）から d0..d1 だけ外の箱"""
    f0, f1 = sorted((fixed + out * d0, fixed + out * d1))
    if along == "x":
        return box(name, a0, a1, f0, f1, z0, z1, m, parent=parent)
    return box(name, f0, f1, a0, a1, z0, z1, m, parent=parent)


def house_walls(x0, x1, hw, faces="spfa"):
    """箱の壁の面の並び (名前, along, a0, a1, fixed, out)。s = 右舷、p = 左舷、f = 前、a = 後ろ"""
    walls = {"s": ("x", x0, x1, hw, 1), "p": ("x", x0, x1, -hw, -1), "f": ("y", -hw, hw, x1, 1), "a": ("y", -hw, hw, x0, -1)}
    return [(k, *walls[k]) for k in faces]


def windows(name, x0, x1, hw, zlo, zhi, style, m, parent, faces="spfa", pitch=1.8, width=0.9, margin=0.6,
            frame=0.13, mullion=0.16, skip=()):
    """箱（x0..x1・幅の半分 hw）の壁の窓の列（高さ zlo..zhi）。m は材質の辞書（"glass"・"frame"・"wall"）。
    style "framed": 1 枚ずつの窓（幅 width、pitch ごと）に、frame の太さの枠（壁から 0.05 出す。ガラスは枠より 0.02 出す）。
    style "band": 横長のガラスの帯（端から margin を残す）に、pitch ごとの縦の方立（太さ mullion。壁の色で、ガラスより 0.03 出す）。
    skip は窓を置かない区間 [(面, a0, a1), ...]（救命浮き輪などを置く所）"""
    for wname, along, a0, a1, fixed, out in house_walls(x0, x1, hw, faces):
        lo, hi = a0 + margin, a1 - margin
        if hi - lo < width:
            continue
        holes = [(s0, s1) for f, s0, s1 in skip if f == wname]
        if style == "framed":
            n = max(1, int((hi - lo - width) / pitch) + 1)
            span = (n - 1) * pitch
            for i in range(n):
                c = (lo + hi) / 2 - span / 2 + i * pitch
                if any(s0 - width / 2 < c < s1 + width / 2 for s0, s1 in holes):
                    continue
                _wall_box(f"{name}{wname}f{i}", along, c - width / 2 - frame, c + width / 2 + frame, fixed, out, -0.01, 0.05,
                          zlo - frame, zhi + frame, m["frame"], parent)
                _wall_box(f"{name}{wname}g{i}", along, c - width / 2, c + width / 2, fixed, out, -0.01, 0.07, zlo, zhi, m["glass"], parent)
        else:
            cuts = [lo] + [v for s0, s1 in holes for v in (s0, s1)] + [hi]
            for k in range(0, len(cuts), 2):
                g0, g1 = cuts[k], cuts[k + 1]
                if g1 - g0 < 0.5:
                    continue
                _wall_box(f"{name}{wname}g{k}", along, g0, g1, fixed, out, -0.01, 0.04, zlo, zhi, m["glass"], parent)
                n = max(1, round((g1 - g0) / pitch))
                for i in range(1, n):
                    c = g0 + (g1 - g0) * i / n
                    _wall_box(f"{name}{wname}m{k}_{i}", along, c - mullion / 2, c + mullion / 2, fixed, out, -0.01, 0.07,
                              zlo - 0.02, zhi + 0.02, m["wall"], parent)


def funnel(name, x0, x1, hw, z0, z1, m, parent, rake=0.35, n=2.4, k=28, mouth=0.82, depth=0.5, m_hole=None):
    """煙突。楕円の断面（前後 x0..x1・幅の半分 hw）を z0..z1 に立て、上ほど後ろへ rake だけ傾ける。
    口は内へ mouth の大きさの縁から depth だけ下がった穴。m は two_tone（上の帯の色）の材質、m_hole は穴の中（煤の暗い色。省くと m）"""
    cx, hl = (x0 + x1) / 2, (x1 - x0) / 2

    def rg(z, s=1.0):
        c = cx - rake * (z - z0) / (z1 - z0)
        return [(c + hl * s * math.copysign(abs(math.cos(2 * math.pi * i / k)) ** (2 / n), math.cos(2 * math.pi * i / k)),
                 hw * s * math.copysign(abs(math.sin(2 * math.pi * i / k)) ** (2 / n), math.sin(2 * math.pi * i / k)), z) for i in range(k)]

    def axis(z):
        return (cx - rake * (z - z0) / (z1 - z0), 0.0, z)
    zs = [z0 + (z1 - z0) * f for f in (0.0, 0.25, 0.5, 0.75, 0.92, 1.0)]
    shell = loft(name, [rg(z) for z in zs], m, parent, lambda c: axis(c[2]))
    lip = loft(f"{name}_lip", [rg(z1), rg(z1, mouth)], m, parent, lambda c: (c[0], c[1], c[2] - 1.0), smooth=False)
    zb = z1 - depth

    def hole_in(c):
        if c[2] < zb + 0.01:
            return (c[0], c[1], c[2] - 1.0)     # 穴の底は上を向く
        a = axis(c[2])
        return (2 * c[0] - a[0], 2 * c[1] - a[1], c[2])   # 穴の壁は真ん中を向く
    hole = loft(f"{name}_hole", [rg(z1, mouth), rg(zb, mouth)], m_hole or m, parent, hole_in, tip1=axis(zb))
    return shell, lip, hole


def lifeboat(name, xc, yc, z0, length, width, height, m, m_chock, parent, deck_z=None):
    """救命艇（両端のとがった艇体と、上の覆い。m は two_tone の材質で、下が白・上が覆いの色）。z0 は艇の底。
    deck_z を渡すと、艇の下に台（暗い 2 つの箱）を置く"""
    rings = []
    k = 20
    for i in range(13):
        u = -1 + 2 * i / 12
        f = math.sqrt(max(0.0, 1 - abs(u) ** 2.6))
        hwid = width / 2 * max(f, 0.06)
        hh = height / 2 * (0.75 + 0.25 * f)
        zc = z0 + height / 2 + (1 - f) * height * 0.15
        x = xc + u * length / 2
        rings.append([(x, yc + hwid * math.copysign(abs(math.cos(2 * math.pi * j / k)) ** (2 / 2.6), math.cos(2 * math.pi * j / k)),
                       zc + hh * math.copysign(abs(math.sin(2 * math.pi * j / k)) ** (2 / 2.6), math.sin(2 * math.pi * j / k))) for j in range(k)])
    boat = loft(name, rings, m, parent, lambda c: (c[0], yc, z0 + height / 2),
                tip0=(xc - length / 2 - 0.02, yc, z0 + height * 0.6), tip1=(xc + length / 2 + 0.02, yc, z0 + height * 0.6))
    if deck_z is not None:
        for s in (-1, 1):
            xs = xc + s * length * 0.28
            box(f"{name}_c{s}", xs - 0.18, xs + 0.18, yc - width * 0.3, yc + width * 0.3, deck_z - 0.02, z0 + 0.12, m_chock, parent=parent)
    return boat


def life_ring(name, x, y, z, normal_axis, m, parent, r=0.36, tube=0.1, flat=0.3):
    """救命浮き輪（輪の面が壁に沿う）。normal_axis は壁の法線の向き "x" か "y"（モデルの座標）。
    輪の厚さ（壁の法線の向き）は flat 倍に薄くする。真横から見る向き（船の前後の向き）で、壁の外へ 1px の橙の線として
    はみ出さないよう、壁から出るのは 0.03m ほどにする（#765。se・nw で客室の壁の外に縦の線が出た）"""
    rot = (0.0, math.radians(90), 0.0) if normal_axis == "x" else (math.radians(90), 0.0, 0.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=tube, major_segments=20, minor_segments=8,
                                     location=G(x, y, z), rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = (1.0, 1.0, flat)   # 輪の軸（ローカルの z）の向きだけ薄くする
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    o.parent = parent
    # 親の下でもモデルの座標の位置になるよう、位置と回りはそのまま（親の行列の逆を掛けない。box と同じ扱い）
    return o


# ---------------- 描き込み（#1241）----------------
# どれも置く面の高さ z を受け、根元を面の下へ沈める（同じ平面にしない。深さは多くが SINK、台のある道具は台の厚みに合わせる）。画面の 1m は、真横の向きで横 6.9px・奥行き 3.4px・高さ 5.9px。
SINK = 0.04


def deck_at(hull, b, y=0.0, camber=0.08):
    """船体の甲板の、船首から b・横 y の点の高さ（反りと、真ん中のふくらみ。camber は Hull.build に渡した値）"""
    hw = hull.hw(b)
    return hull.zd(b) + camber * min(1.0, hw / hull.h) * max(0.0, 1 - abs(y) / hw)


def _calc(N, L, op, a, b=0.0):
    n = N.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L.new(v, n.inputs[i])
    return n.outputs[0]


def _axes_of(N, L, obj):
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(obj, sep.inputs["Vector"])
    return sep.outputs


def deck_seams(m, pitch=1.75, width=0.3, dark=0.78, length=0.0, butt=0.2):
    """甲板の材質 m（deck_planks）に、前後に走る継ぎ目の線を足す。真ん中の線から pitch/2, 3·pitch/2, … の位置に、幅 width・地の色の dark 倍（線形）。
    length > 0 なら、板の端の短い線（幅 butt）を length ごとに、隣の列と半分ずらして入れる。
    pitch 1.75m は真横の向きで 6px。dark が 0.85 より淡いと、ゲームの色の 1 段に収まって消える"""
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    base = next(n for n in N if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    src = base.links[0].from_socket
    ax = _axes_of(N, L, N.new("ShaderNodeTexCoord").outputs["Object"])
    row = _calc(N, L, "ADD", _calc(N, L, "DIVIDE", ax["Y"], pitch), 100.5)
    # 線の位置（row が整数）からの距離
    line = _calc(N, L, "LESS_THAN", _calc(N, L, "PINGPONG", row, 0.5), width / 2 / pitch)
    if length:
        shift = _calc(N, L, "MULTIPLY", _calc(N, L, "MODULO", _calc(N, L, "FLOOR", row), 2.0), 0.5)
        along = _calc(N, L, "ADD", _calc(N, L, "ADD", _calc(N, L, "DIVIDE", ax["X"], length), 100.0), shift)
        line = _calc(N, L, "MAXIMUM", line, _calc(N, L, "LESS_THAN", _calc(N, L, "PINGPONG", along, 0.5), butt / 2 / length))
    L.new(_mix(N, L, line, src, _mix(N, L, 1.0, src, _rgb(N, (dark, dark, dark)), "MULTIPLY")), base)
    return m


def cross_seams(m, xs, width=0.24, dark=0.75):
    """材質 m に、横（左右）に通る継ぎ目の線を足す。xs は物の座標の x の並び（箱は箱の真ん中が 0、solid・grid はモデルの座標）"""
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    base = next(n for n in N if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    src = base.links[0].from_socket
    ax = _axes_of(N, L, N.new("ShaderNodeTexCoord").outputs["Object"])
    line = 0.0
    for x in xs:
        line = _calc(N, L, "MAXIMUM", line, _calc(N, L, "LESS_THAN", _calc(N, L, "ABSOLUTE", _calc(N, L, "SUBTRACT", ax["X"], x)), width / 2))
    L.new(_mix(N, L, line, src, _mix(N, L, 1.0, src, _rgb(N, (dark, dark, dark)), "MULTIPLY")), base)
    return m


def fittings(p, vent=(206, 208, 200)):
    """描き込みの部品の材質（船どうしで同じ色）。p は船ごとの名前の頭。vent は換気の部品の色（白い屋上に置く船は暗くして、屋上から浮かせる）。
    mark は船体の側面に置く暗い物（錨・車の扉の枠）。会社の色1 の一番暗い段にする。keep（暗い色を混ぜる）だと、混ざった画素が会社の色に置き換わらない青で残る（#1241）"""
    return {
        "mark": player_mat(paint(f"{p}_mark", srgb((46, 46, 50)), rough=0.6), 0),
        "door": paint(f"{p}_door", srgb((122, 84, 54)), rough=0.5),
        "band": paint(f"{p}_band", srgb((226, 222, 210)), rough=0.5),
        "vent": paint(f"{p}_vent", target(vent, TOP), rough=0.6, spec=0.2),   # 換気（白い客室より 1〜2 段暗い。日の当たる蓋が白く飛ばない）
        "fit": paint(f"{p}_fit", srgb((150, 150, 148)), rough=0.6, spec=0.2),            # 甲板の金具・台の灰
        "iron": paint(f"{p}_iron", srgb((66, 68, 70)), rough=0.6, spec=0.2),             # 係船の道具・吹き出し口
        "rope": paint(f"{p}_rope", srgb((176, 152, 110)), rough=0.8, spec=0.1),
        "canvas": paint(f"{p}_canvas", srgb((224, 216, 194)), rough=0.8, spec=0.1),
    }


def hull_seams(m, boot_z, xs, width=0.3, drop=1.0):
    """company_hull の船体に、外板の継ぎ目を足す（会社の色を drop 段下げる）。xs は、喫水線の帯から甲板まで通る縦の線の x の並び。
    横の線は入れない: 会社の色は縮小で平均されず 1 画素が選ばれるので、斜めの向きの 1px の横線は 3/8・1/4 で点線になる（#1241）。
    縦の線は画面でも縦のままなので、縮めても 1 本の線で残るか、丸ごと消える"""
    def extra(N, L, obj, v):
        ax = _axes_of(N, L, obj)
        out = 0.0
        for x in xs:
            out = _calc(N, L, "MAXIMUM", out, _calc(N, L, "LESS_THAN", _calc(N, L, "ABSOLUTE", _calc(N, L, "SUBTRACT", ax["X"], x)), width / 2))
        return _calc(N, L, "SUBTRACT", v, _calc(N, L, "MULTIPLY", out, drop))
    return player_zone(m, 4, False, z=(boot_z + 0.02, 99.0), shade=True, k=0.7, extra=extra)   # 段の決め方は company_hull と同じ


def post(name, x, y, z0, z1, r, m, parent, r1=None, k=12):
    """縦の丸い棒（r1 は上の半径）"""
    rings = [[(x + q * math.cos(2 * math.pi * i / k), y + q * math.sin(2 * math.pi * i / k), z) for i in range(k)]
             for z, q in ((z0, r), (z1, r if r1 is None else r1))]
    return loft(name, rings, m, parent, lambda c: (x, y, (z0 + z1) / 2), tip1=(x, y, z1))


def drum(name, x, y0, y1, z, r, m, parent, k=14):
    """横（y の向き）の丸い胴"""
    rings = [[(x + r * math.cos(2 * math.pi * i / k), y, z + r * math.sin(2 * math.pi * i / k)) for i in range(k)] for y in (y0, y1)]
    return loft(name, rings, m, parent, lambda c: (x, (y0 + y1) / 2, z), tip0=(x, y0, z), tip1=(x, y1, z))


def mushroom(name, x, y, z, m_cap, m_stem, parent, r=0.52, h=0.85):
    """きのこ形の換気筒（細い首と、丸い笠。笠の下が陰になる）"""
    post(f"{name}_s", x, y, z - SINK, z + h * 0.6, r * 0.55, m_stem, parent)
    k = 14
    rings = [[(x + r * q * math.cos(2 * math.pi * i / k), y + r * q * math.sin(2 * math.pi * i / k), z + h * f) for i in range(k)]
             for f, q in ((0.52, 0.94), (0.66, 1.0), (0.86, 0.78))]
    return loft(f"{name}_c", rings, m_cap, parent, lambda c: (x, y, z + h * 0.6), tip0=(x, y, z + h * 0.52), tip1=(x, y, z + h))


def vent_box(name, x, y, z, lx, ly, h, m, m_dark, parent, lid=0.1):
    """換気箱（箱と、軒のある蓋。蓋の下に暗い吹き出し口の帯）"""
    box(f"{name}_b", x - lx / 2, x + lx / 2, y - ly / 2, y + ly / 2, z - SINK, z + h * 0.45, m, parent=parent)
    box(f"{name}_g", x - lx / 2 + 0.05, x + lx / 2 - 0.05, y - ly / 2 + 0.05, y + ly / 2 - 0.05, z + h * 0.4, z + h - 0.12, m_dark, parent=parent)
    box(f"{name}_l", x - lx / 2 - lid, x + lx / 2 + lid, y - ly / 2 - lid, y + ly / 2 + lid, z + h - 0.16, z + h, m, bevel=0.03, parent=parent)


def aircon(name, x, y, z, lx, ly, h, m, m_dark, parent, fan=0.36):
    """空調の室外機（換気箱と同じ箱の上に、暗い丸い羽根の口）。fan は短い辺に対する半径の割合"""
    vent_box(name, x, y, z, lx, ly, h, m, m_dark, parent, lid=0.06)
    disc(f"{name}_f", (x, y, z + h), (0.0, 0.0, 1.0), min(lx, ly) * fan, m_dark, parent, k=16)


def skylight(name, x, y, z, lx, ly, h, m_frame, m_glass, parent, base=0.22, bar=0.2, bars=1):
    """天窓（低い枠の上の、前後に棟の通る山形のガラス）。棟と、間の bars 本の桟は枠の色"""
    x0, x1, hw, zb = x - lx / 2, x + lx / 2, ly / 2, z + base
    box(f"{name}_b", x0 - 0.12, x1 + 0.12, y - hw - 0.12, y + hw + 0.12, z - SINK, zb, m_frame, parent=parent)

    def prism(key, a, b, up, m):
        verts = [(q, y + s * (hw - (0.03 if up == 0 else 0.0)), zb - 0.03) for q in (a, b) for s in (-1, 1)] + [(q, y, z + h + up) for q in (a, b)]
        solid(f"{name}_{key}", verts, [(0, 2, 5, 4), (1, 3, 5, 4), (0, 1, 4), (2, 3, 5)], m, parent, lambda c: (x, y, zb - 0.2))
    prism("g", x0, x1, 0.0, m_glass)
    for i in range(bars):
        c = x0 + lx * (i + 1) / (bars + 1)
        prism(f"m{i}", c - bar / 2, c + bar / 2, 0.04, m_frame)
    box(f"{name}_r", x0 - 0.04, x1 + 0.04, y - bar / 2, y + bar / 2, z + h - 0.12, z + h + 0.06, m_frame, parent=parent)


def stern_door(name, hull, hw, z0, z1, m, m_line, m_rib, parent, rim=0.2, ribs=2, rib=0.28):
    """船尾の板の車の扉（暗い縁と、横の桟のある明るい扉）。船尾の板の傾きに沿わせるので、真横の輪郭から出ない。m_line は fittings の mark"""
    def quad(key, half, za, zb, off, mat_):
        zt = hull.zd(hull.L)
        pts = []
        for y, z in ((-half, za), (half, za), (half, zb), (-half, zb)):
            p = hull.point(hull.L, y, z / zt)
            pts.append((p[0] - off, y, z))
        solid(f"{name}_{key}", pts, [(0, 1, 2, 3)], mat_, parent, lambda c: (c[0] + 1.0, c[1], c[2]))
    quad("f", hw + rim, z0 - rim, z1 + rim, 0.02, m_line)
    quad("d", hw, z0, z1, 0.032, m)
    for i in range(ribs):
        zc = z0 + (z1 - z0) * (i + 1) / (ribs + 1)
        quad(f"r{i}", hw, zc - rib / 2, zc + rib / 2, 0.044, m_rib)


def door(name, x, wall_y, z0, z1, side, m, m_pane, parent, width=0.72, pane=0.34):
    """側面の壁（y = side·wall_y）の扉。上に小さな窓。壁から出すのは 0.05m まで（前後の向きで筋にしない）"""
    _wall_box(name, "x", x - width / 2, x + width / 2, side * wall_y, side, -0.01, 0.04, z0, z1, m, parent)
    if pane:
        zc = z0 + (z1 - z0) * 0.74
        _wall_box(f"{name}_p", "x", x - pane / 2, x + pane / 2, side * wall_y, side, -0.02, 0.06, zc - pane / 2, zc + pane / 2, m_pane, parent)


def _funnel_ring(x0, x1, hw, z0, z1, rake, z, out, n=2.4, k=28):
    """funnel と同じ断面の、高さ z で外へ out だけ広い輪"""
    c, hl = (x0 + x1) / 2 - rake * (z - z0) / (z1 - z0), (x1 - x0) / 2 + out
    return [(c + hl * math.copysign(abs(math.cos(2 * math.pi * i / k)) ** (2 / n), math.cos(2 * math.pi * i / k)),
             (hw + out) * math.copysign(abs(math.sin(2 * math.pi * i / k)) ** (2 / n), math.sin(2 * math.pi * i / k)), z) for i in range(k)]


def funnel_ring(name, x0, x1, hw, z0, z1, za, zb, m, parent, rake=0.35, n=2.4, out=0.03):
    """煙突（x0〜rake は funnel に渡した値）に沿う輪（高さ za..zb）。out 0.03 で帯、0.2 ほどで根元の台。上の面は煙突の中まで張る"""
    ra, rb = (_funnel_ring(x0, x1, hw, z0, z1, rake, z, out, n) for z in (za, zb))
    cx = (x0 + x1) / 2 - rake * (zb - z0) / (z1 - z0)
    return loft(name, [ra, rb], m, parent, lambda c: (cx, 0.0, (za + zb) / 2 - 0.01), tip1=(cx, 0.0, zb))


def funnel_pipes(name, x0, x1, z1, m, m_hole, parent, rake=0.35, r=0.42, gap=1.5, drop=0.12, depth=0.5):
    """煙突の口の中の排気管 2 本（前後に gap）。上の端は口の縁より drop だけ下（輪郭と煙の出る高さを変えない）"""
    cx = (x0 + x1) / 2 - rake
    for s in (-1, 1):
        x = cx + s * gap / 2
        post(f"{name}{s}", x, 0.0, z1 - depth - 0.1, z1 - drop, r, m, parent, k=16)
        disc(f"{name}{s}_h", (x, 0.0, z1 - drop), (0.0, 0.0, 1.0), r * 0.58, m_hole, parent)


def stairs(name, x_top, y0, y1, z0, z1, run, m_side, m_tread, m_riser, parent, sgn=-1, n=5, string=0.14):
    """外の階段。x_top（壁の側の上の端、高さ z1）から sgn の向き（−1 = 後ろ）へ run だけ進んで z0 に下りる。踏み板は明るく、蹴込みは暗く"""
    dz, dx = (z1 - z0) / n, run / n
    for i in range(n):
        xa, xb = sorted((x_top + sgn * dx * i, x_top + sgn * dx * (i + 1)))
        top = z1 - dz * (i + 1) + dz * 0.5
        lo = max(z0 - SINK, top - dz - 0.1)
        box(f"{name}_r{i}", xa + 0.02, xb - 0.02, y0 + string - 0.02, y1 - string + 0.02, lo, top - 0.08, m_riser, parent=parent)
        box(f"{name}_t{i}", xa + (0.03 if sgn > 0 else -0.05), xb + (0.05 if sgn > 0 else -0.03), y0 + string - 0.03, y1 - string + 0.03, top - 0.1, top, m_tread, parent=parent)
    xe = x_top + sgn * run
    for s, (a, b) in enumerate(((y0, y0 + string), (y1 - string, y1))):
        prof = [(x_top, z1 - 0.2), (xe, z0 + 0.32), (xe, z0 - SINK), (x_top, z1 - 0.45)]
        verts = [(x, a, z) for x, z in prof] + [(x, b, z) for x, z in prof]
        faces = [(0, 1, 2, 3), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
        mid = (sum(p[0] for p in prof) / 4, (a + b) / 2, sum(p[1] for p in prof) / 4)
        solid(f"{name}_s{s}", verts, faces, m_side, parent, lambda c, mid=mid: mid)


def bollards(name, x, y, z, m, parent, r=0.2, h=0.55, gap=0.8, base=(1.5, 0.6)):
    """係船柱（前後に並ぶ 2 本と台）"""
    box(f"{name}_b", x - base[0] / 2, x + base[0] / 2, y - base[1] / 2, y + base[1] / 2, z - 0.1, z + 0.1, m, parent=parent)
    for s in (-1, 1):
        post(f"{name}_p{s}", x + s * gap / 2, y, z + 0.05, z + h, r, m, parent, r1=r * 1.2)


def winch(name, x, y, z, m, m_base, m_rope, parent, r=0.36, width=2.0):
    """巻き上げ機（台・綱を巻いた胴・円板 3 枚（両脇と真ん中））。胴は横向き"""
    box(f"{name}_b", x - r - 0.25, x + r + 0.25, y - width / 2 - 0.2, y + width / 2 + 0.2, z - 0.1, z + 0.14, m_base, parent=parent)
    zc = z + 0.2 + r
    drum(f"{name}_d", x, y - width / 2, y + width / 2, zc, r * 0.8, m_rope, parent)
    for i, f in enumerate((-0.5, 0.0, 0.5)):
        c = y + width * f
        drum(f"{name}_f{i}", x, c - 0.13, c + 0.13, zc, r * 1.1, m, parent)


def hatch(name, x0, x1, y0, y1, z, h, m, m_rim, parent, rim=0.16, parts=2):
    """倉口（縁の枠と、parts 枚の蓋。蓋の間に枠の色の線が出る）"""
    box(f"{name}_r", x0 - rim, x1 + rim, y0 - rim, y1 + rim, z - 0.2, z + h - 0.12, m_rim, parent=parent)
    w = (x1 - x0) / parts
    for i in range(parts):
        box(f"{name}_c{i}", x0 + w * i + 0.09, x0 + w * (i + 1) - 0.09, y0, y1, z + h - 0.2, z + h, m, parent=parent)


def hull_patch(name, hull, b, z, side, poly, m, parent, off=0.04):
    """舷側の面に沿わせた板。poly は (後ろへの m, 上への m) の点の輪で、凸の形。点ごとに舷側の面へ載せるので、曲がった船首でも浮かない"""
    pts = []
    for db, dz in poly:
        p, n = hull.side_point(b + db, z + dz, side)
        pts.append(tuple(p[q] + n[q] * off for q in range(3)))
    p, n = hull.side_point(b, z, side)
    inner = tuple(p[q] - n[q] * 2.0 for q in range(3))
    return solid(name, pts, [tuple(range(len(pts)))], m, parent, lambda c: inner)


def anchor(name, hull, b, z, m, parent, h=1.15, w=1.5, t=0.26):
    """両舷の錨（錨の穴 hawse の下に引き上げた形。縦の軸と、上へ開く 2 本の爪）。(b, z) は軸の上の端。m は fittings の mark"""
    for s in (-1, 1):
        hull_patch(f"{name}{s}_a", hull, b, z, s, [(-t / 2, 0), (t / 2, 0), (t / 2, -h), (-t / 2, -h)], m, parent)
        for q in (-1, 1):
            hull_patch(f"{name}{s}_f{q}", hull, b, z, s, [(0, -h - t * 0.5), (q * w / 2, -h + 0.32), (q * w / 2, -h + 0.32 + t), (0, -h + t * 0.6)], m, parent, off=0.055)


def davits(name, x, yc, z, side, m, m_base, parent, span=2.7, y_in=0.7, h=1.6, reach=0.2, t=0.28, bed=(3.0, 0.9)):
    """救命艇（真ん中 (x, side·yc)）の吊り柱 2 本と、艇の下の台。柱は艇の内側（真ん中の線の側）へ y_in、上の腕は艇の上へ reach だけ出す。
    外側に立てると、向こうの舷で輪郭から出る"""
    if bed:
        box(f"{name}_bed", x - bed[0] / 2, x + bed[0] / 2, side * yc - bed[1] / 2, side * yc + bed[1] / 2, z - SINK, z + 0.16, m_base, parent=parent)
    y = side * (yc - y_in)
    for s in (-1, 1):
        px = x + s * span / 2
        box(f"{name}_p{s}", px - t / 2, px + t / 2, y - t / 2, y + t / 2, z - SINK, z + h, m, parent=parent)
        a, b = sorted((y + side * (t / 2 - 0.03), y + side * (t / 2 + reach)))
        box(f"{name}_a{s}", px - t / 2 + 0.02, px + t / 2 - 0.02, a, b, z + h - 0.26, z + h - 0.02, m, parent=parent)


def radar(name, x, y, z, m, m_bar, parent, h=0.9, bar=2.4, base=1.0):
    """レーダー（台・柱・横に長い回転する板）"""
    box(f"{name}_b", x - base / 2, x + base / 2, y - base / 2, y + base / 2, z - SINK, z + 0.3, m, parent=parent)
    post(f"{name}_p", x, y, z + 0.25, z + h, 0.2, m, parent)
    box(f"{name}_s", x - 0.2, x + 0.2, y - bar / 2, y + bar / 2, z + h - 0.02, z + h + 0.36, m_bar, bevel=0.03, parent=parent)


def pool(name, x0, x1, hw, z, m_rim, m_water, parent, rim=0.36, h=0.26, y=0.0):
    """プール（外の大きさ x0..x1・幅の半分 hw。白い縁と、縁より低い水面）"""
    for k, (a, b, c, d) in enumerate(((x0, x1, y - hw, y - hw + rim), (x0, x1, y + hw - rim, y + hw),
                                      (x0, x0 + rim, y - hw + rim, y + hw - rim), (x1 - rim, x1, y - hw + rim, y + hw - rim))):
        box(f"{name}_r{k}", a, b, c, d, z - SINK, z + h, m_rim, parent=parent)
    box(f"{name}_w", x0 + rim - 0.05, x1 - rim + 0.05, y - hw + rim - 0.05, y + hw - rim + 0.05, z - SINK, z + h - 0.12, m_water, parent=parent)


def loungers(name, xs, ys, z, m, parent, head=(0, 1), size=(1.7, 0.72), h=0.3):
    """寝椅子の列（真ん中の x・y の並びを掛け合わせて置く）。head は頭の向き（(±1, 0) か (0, ±1)）で、頭の側の 1/3 を起こす"""
    ln, w = size
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            for part, a, b, top, d in (("s", -ln / 2, ln * 0.18, h, 0.0), ("h", ln * 0.16, ln / 2, h + 0.28, 0.02)):   # d: 横の面をずらす
                if head[0]:
                    u0, u1 = sorted((x + head[0] * a, x + head[0] * b))
                    e = (u0, u1, y - w / 2 + d, y + w / 2 - d)
                else:
                    v0, v1 = sorted((y + head[1] * a, y + head[1] * b))
                    e = (x - w / 2 + d, x + w / 2 - d, v0, v1)
                box(f"{name}_{i}_{j}{part}", *e, z - SINK, z + top, m, parent=parent)


def bench(name, x, y0, y1, z, m, parent, sgn=-1, seat=0.55, h=0.42):
    """横（y の向き）に長い長椅子。背もたれは座る向き sgn（−1 = 後ろを向いて座る）の反対の側"""
    a, b = sorted((x, x + sgn * seat))
    box(f"{name}_s", a, b, y0, y1, z - SINK, z + h, m, parent=parent)
    a, b = sorted((x - sgn * 0.2, x + sgn * 0.02))
    box(f"{name}_b", a, b, y0 + 0.02, y1 - 0.02, z - SINK, z + h + 0.35, m, parent=parent)


def awning(name, x0, x1, hw, z, h, m_a, m_b, m_post, parent, stripes=5, t=0.14, post_r=0.13):
    """日よけ（4 本の柱と、前後に走る縞の布。両端の縞は m_a）"""
    w = 2 * hw / stripes
    for i in range(stripes):
        box(f"{name}_c{i}", x0, x1, -hw + w * i, -hw + w * (i + 1), z + h - t, z + h, m_b if i % 2 else m_a, parent=parent)
    for i, x in enumerate((x0 + 0.25, x1 - 0.25)):
        for s in (-1, 1):
            post(f"{name}_p{i}{s}", x, s * (hw - 0.25), z - SINK, z + h - t + 0.03, post_r, m_post, parent)


def roof_house(name, x0, x1, hw, z, h, m_wall, m_roof, m_pane, parent, eave=0.16, y=0.0, pane=0.55):
    """屋上の小さな箱（階段室・機械室）。屋根は m_roof、側面と前後に暗い窓を 1 つずつ（pane は窓の幅の割合。0 で無し）"""
    box(name, x0, x1, y - hw, y + hw, z - SINK, z + h, m_wall, parent=parent)
    box(f"{name}_r", x0 - eave, x1 + eave, y - hw - eave, y + hw + eave, z + h - 0.03, z + h + 0.12, m_roof, bevel=0.03, parent=parent)
    if pane:
        zc, cx, a, b = z + h * 0.6, (x0 + x1) / 2, (x1 - x0) * pane / 2, hw * pane
        box(f"{name}_ps", cx - a, cx + a, y - hw - 0.03, y + hw + 0.03, zc - 0.2, zc + 0.2, m_pane, parent=parent)
        box(f"{name}_pe", x0 - 0.03, x1 + 0.03, y - b, y + b, zc - 0.21, zc + 0.19, m_pane, parent=parent)


# ---------------- 夜の灯り（#963。docs/player-color.md の「夜と灯りの色」）----------------
def night(m):
    """材質の辞書 m に、夜に灯る窓 "window"・前の白い灯 "lamp"・後ろの赤い灯 "tail" を足した辞書を返す。
    窓の光る色は、昼の色が下の絵に近い方が選ばれる（tools/lights.py）。船の窓は青いので、光る面の下の色を青みの灰にして、どの向きでも
    57656F（青みの灰）を選ばせる（元のガラスのままだと、向きによって 4D4D4D の灰色になり、昼に窓の青みが消えた）"""
    pane = glass("s_pane", target((95, 112, 126)))
    window = light_mat(pane, "window")
    window["under"] = m["glass"].name
    lamp_m = paint("s_lamp", (0.72, 0.70, 0.60), rough=0.25, noise=None, spec=0.6)
    tail_m = paint("s_tail", (0.30, 0.03, 0.025), rough=0.3, noise=None, spec=0.5)
    return dict(m, window=window, lamp=light_mat(lamp_m, "lamp"), tail=light_mat(tail_m, "tail"))


def even_panes(m, name):
    """night の辞書の灯る窓を、昼の色が 4 隻でそろう物に替える（#1241）。光る面の下の青みの灰を night の (95, 112, 126) より 1 段明るくする。
    甲板に物を置くと後ろの窓が陰になり、昼の色が 4D4D4D の灰に落ちて青い窓と混ざった。夜の色はどちらも同じ。name は船ごとの材質の名前"""
    window = light_mat(glass(name, target((108, 126, 140))), "window")
    window["under"] = m["glass"].name
    return dict(m, window=window)


def lamp(name, x, z, sgn, m_light, m_house, parent, w=0.46, h=0.42, rim=0.12):
    """真ん中の線の上の灯。x の面から、前（sgn = +1）か後ろ（−1）へ 0.05m 出した暗い囲いと、その前の光る面（幅 w・高さ h、真ん中の高さ z）。
    光る面は厚みの無い 1 枚で、その面が見える向きにだけ置く（真横の向き（sw・ne）には無い）"""
    box(f"{name}_h", min(x - sgn * 0.03, x + sgn * 0.05), max(x - sgn * 0.03, x + sgn * 0.05), -w / 2 - rim, w / 2 + rim, z - h / 2 - rim, z + h / 2 + rim,
        m_house, parent=parent)
    bpy.context.view_layer.update()
    if litwin.facing(parent, (sgn, 0)) > 0:
        litwin.lamp_face(name, parent, x + sgn * 0.06, 0.0, z, w, h, m_light)


# ---------------- 材質 ----------------
def _rgb(N, c):
    n = N.new("ShaderNodeRGB")
    n.outputs[0].default_value = (*c, 1)
    return n.outputs[0]


def _mix(N, L, fac, a, b, blend="MIX"):
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = blend
    if isinstance(fac, (int, float)):
        mx.inputs["Factor"].default_value = fac
    else:
        L.new(fac, mx.inputs["Factor"])
    L.new(a, mx.inputs["A"])
    L.new(b, mx.inputs["B"])
    return mx.outputs["Result"]


def _noise(N, L, vec, scale, amount, detail=3):
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    L.new(vec, nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 1 - amount
    mr.inputs["To Max"].default_value = 1 + amount
    L.new(nz.outputs["Fac"], mr.inputs["Value"])
    c = N.new("ShaderNodeCombineColor")
    for k in ("Red", "Green", "Blue"):
        L.new(mr.outputs[0], c.inputs[k])
    return c.outputs[0]


def _scaled(N, L, vec, sx, sy, sz):
    vm = N.new("ShaderNodeVectorMath")
    vm.operation = "MULTIPLY"
    L.new(vec, vm.inputs[0])
    vm.inputs[1].default_value = (sx, sy, sz)
    return vm.outputs["Vector"]


def _step_z(N, L, obj, z, soft=0.0):
    """物の座標の z が z を超えると 1（soft > 0 は幅 soft でなめらかに）"""
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(obj, sep.inputs["Vector"])
    if soft:
        mr = N.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = z - soft / 2
        mr.inputs["From Max"].default_value = z + soft / 2
        mr.clamp = True
        L.new(sep.outputs["Z"], mr.inputs["Value"])
        return mr.outputs[0]
    gt = N.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = z
    L.new(sep.outputs["Z"], gt.inputs[0])
    return gt.outputs[0]


UNDER = (0.2, 0.2, 0.2)   # 会社の色の面の下に描く灰（線形。common.PLAYER_UNDER と同じ）


def company_hull(m, boot_z):
    """船体の側面（喫水線の帯の上の端 boot_z より上）を会社の色1 にする。段は法線で決まり（前 +、後ろ −）、差は 0.7 に抑える
    （1.0 だと船首で段の境が縦の直線で切れ、板を貼ったように見えた。#822 の見本）。"""
    return player_zone(m, 4, False, z=(boot_z + 0.02, 99.0), shade=True, k=0.7)


def company_funnel(m, z_top):
    """煙突の本体（z_top より下。上の暗い帯は決まった色）を会社の色2 にする。段は画面の左右の向きで決め、縦の円柱が 2〜3 本の縦の帯になる。"""
    return player_zone(m, 4, True, z=(0.0, z_top), shade="screen", k=1.0)


def keep(*ms):
    """舷窓・錨の穴の材質を、会社の色の面の上でも描いた色のまま残す。"""
    for m in ms:
        player_keep(m)


def paint(name, color, rough=0.5, noise=(5.0, 0.03), spec=0.3):
    """塗装（上部構造の白・屋根・煙突の台など）。色は線形の値"""
    return mat(name, color, rough=rough, spec=spec, noise=noise)


def two_tone(name, lower, upper, z_split, rough=0.45, spec=0.35, noise=0.03):
    """物の座標の高さ z_split を境に、下 lower・上 upper の 2 色の塗装（煙突の上の帯、救命艇の覆い）"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    nt, N, L, b = principled(m)
    obj = N.new("ShaderNodeTexCoord").outputs["Object"]
    col = _mix(N, L, _step_z(N, L, obj, z_split), _rgb(N, lower), _rgb(N, upper))
    col = _mix(N, L, 1.0, col, _noise(N, L, obj, 4.0, noise), "MULTIPLY")
    L.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    return m


def hull_paint(name, top, boot, boot_z, grime=0.15, plate=0.04, streak=0.06, rough=0.55, spec=0.25):
    """船体の塗装: 喫水線から boot_z までが帯（boot）、その上が船体の色（top）。色は線形の値。
    水際（z が 0〜0.12m）を grime だけ暗くする（水際の汚れ）。plate は板の継ぎ目の段（高さ 0.8m ごとの淡い横の線）、
    streak は縦に伸びた錆・雨だれのむら（縦の面だけに効く）。spec は映り込みの強さ（強いと、日の当たる船首の面が空の色で淡くなる）"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    nt, N, L, b = principled(m)
    obj = N.new("ShaderNodeTexCoord").outputs["Object"]
    col = _mix(N, L, _step_z(N, L, obj, boot_z), _rgb(N, boot), _rgb(N, top))
    # 縦に伸びたむら（x・y は細かく、z は粗く）
    col = _mix(N, L, 1.0, col, _noise(N, L, _scaled(N, L, obj, 1.6, 1.6, 0.15), 3.0, streak, detail=4), "MULTIPLY")
    col = _mix(N, L, 1.0, col, _noise(N, L, obj, 0.7, 0.03), "MULTIPLY")
    # 板の継ぎ目（高さ 0.8m ごと。幅 0.08m の淡い暗い線）
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(obj, sep.inputs["Vector"])
    md = N.new("ShaderNodeMath")
    md.operation = "PINGPONG"
    L.new(sep.outputs["Z"], md.inputs[0])
    md.inputs[1].default_value = 0.4
    lt = N.new("ShaderNodeMath")
    lt.operation = "LESS_THAN"
    L.new(md.outputs[0], lt.inputs[0])
    lt.inputs[1].default_value = 0.04
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 1 - plate
    L.new(lt.outputs[0], mr.inputs["Value"])
    c = N.new("ShaderNodeCombineColor")
    for k in ("Red", "Green", "Blue"):
        L.new(mr.outputs[0], c.inputs[k])
    col = _mix(N, L, 1.0, col, c.outputs[0], "MULTIPLY")
    # 水際の汚れ
    wr = N.new("ShaderNodeMapRange")
    wr.inputs["From Min"].default_value = 0.0
    wr.inputs["From Max"].default_value = 0.12
    wr.inputs["To Min"].default_value = 1 - grime
    wr.inputs["To Max"].default_value = 1.0
    wr.clamp = True
    L.new(sep.outputs["Z"], wr.inputs["Value"])
    c2 = N.new("ShaderNodeCombineColor")
    for k in ("Red", "Green", "Blue"):
        L.new(wr.outputs[0], c2.inputs[k])
    col = _mix(N, L, 1.0, col, c2.outputs[0], "MULTIPLY")
    L.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    return m


def deck_planks(name, color, plank=0.33, length=5.0, tint=0.07, seam=0.86, rough=0.75):
    """甲板の板目（前後に走る板。幅 plank・長さ length の煉瓦の模様。継ぎ目は seam 倍に暗い）。色は線形の値"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    nt, N, L, b = principled(m)
    obj = N.new("ShaderNodeTexCoord").outputs["Object"]
    br = N.new("ShaderNodeTexBrick")
    br.offset = 0.37
    br.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1)
    br.inputs["Color2"].default_value = (1 - tint, 1 - tint * 1.1, 1 - tint * 1.3, 1)
    br.inputs["Mortar"].default_value = (seam, seam, seam, 1)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.025
    br.inputs["Brick Width"].default_value = length
    br.inputs["Row Height"].default_value = plank
    L.new(obj, br.inputs["Vector"])
    col = _mix(N, L, 1.0, _rgb(N, color), br.outputs["Color"], "MULTIPLY")
    col = _mix(N, L, 1.0, col, _noise(N, L, obj, 1.2, 0.05), "MULTIPLY")
    L.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.25
    return m


def glass(name, color, graze=(0.30, 0.33, 0.37)):
    """窓のガラス。正面から見ると暗く（color）、浅い角度では空を映して graze に寄せる（浅い角度の窓の列が点線にならない）"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    nt, N, L, b = principled(m)
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.6
    mr.inputs["From Max"].default_value = 0.9
    mr.clamp = True
    L.new(lw.outputs["Facing"], mr.inputs["Value"])
    L.new(_mix(N, L, mr.outputs[0], _rgb(N, color), _rgb(N, graze)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.15
    b.inputs["Specular IOR Level"].default_value = 0.4
    return m


def _lin(v):
    v /= 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def srgb(c, k=1.0):
    """sRGB の 0〜255 の色を、材質の線形の値にする（k 倍。日陰の面で狙いの色になるよう上げるとき）"""
    return tuple(min(1.0, _lin(v) * k) for v in c)


# 描いた色 ≈ a × 材質の色 + w（線形）。共通の光（common.setup）で、つやの塗装を描いて測った値（#765、2026-12-20）。
# w は空の映り込み（白）で、これが色を淡くする。縦の面（日の当たる側の舷側・壁）と、日の当たる水平の面（屋根）で違う。
SIDE = (0.61, 0.019)
TOP = (0.95, 0.03)


def target(c, face=SIDE, k=1.0):
    """描いた面で sRGB の色 c（0〜255。k 倍）になる材質の線形の値（測った a・w から逆に求める。0〜1 に収める）。
    空の映り込みで淡くなる分を、材質の側で先に濃くしておく（前の仮の絵の色より淡くしない）"""
    a, w = face
    return tuple(min(1.0, max(0.0, (_lin(v * k) - w) / a)) for v in c)

