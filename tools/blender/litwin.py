"""夜に灯る窓を、画素の境にそろえる部品（#963）。Blender の中で動く（計算の部分は bpy を使わず、tools/test_litwin.py が検査する）。MIT License。

灯りは、3 倍の絵の 9 つの標本の過半で 1 画素ずつ選ぶ（tools/lights.py の pick）。窓のガラスをそのまま光らせると、端が画素の途中に来た窓は
角の画素が光らず、夜に欠けた窓になる。柱が画素の半分より細くなる向きでは、隣の窓とつながって 1 枚に見える。
ここでは、窓のガラスは元の材質のまま残し、その手前に、向きごとに画素の境へそろえた薄い光る面を置く。

- 真横・正面・真後ろ（sw・ne・se・nw）では、光る所は横 W・縦 H 画素の長方形。
- 斜め（s・w・n・e）では、横 2 画素ごとに 1 画素ずれる平行四辺形で、どの列も縦 H 画素。
- 幅が SMALL 画素以下の小さな窓は、斜めでも傾けずに画素の長方形にする（傾けると、段の付く位置が窓ごとに違い、形がそろわない）。
- 同じ列の窓は同じ大きさで、隣の窓との間に光らない列を 1 画素以上残す。

    m["window"] = light_mat(m["glass"], "window")   # 光らせる窓の箱に使う
    ...（部品を全部置き、gap.trim_ends などで動かした後）
    litwin.align(P)                                  # 箱を元のガラスに戻し、手前に光る面を置く

曲面の窓（飛行機の胴）は `align` を使えない。objects/vehicle/air/blender/parts_air.py の `cabin_windows` が、ここの計算（`row`・`solve`）で面を張る。
"""
import math

import vehicles as V

SX = V.CELL / 2 / V.M_PER_TILE    # ゲームの座標の x・−y の 1m の、画面の横の px
SY = V.CELL / 4 / V.M_PER_TILE    # 同じく x・y の 1m の、画面の縦の px（下が正）
SZ = V.PX_PER_M_Z                 # 高さ 1m の px
EDGE_MIN = 4       # 縦がこの画素の数以上の窓は、上の端の 1 画素を元のガラスのまま残す（昼に灰色一色で平らに見えないように）
SMALL = 3          # 横がこの画素の数以下の窓は、斜めの向きでも長方形にする
OUT = 0.008        # 光る面を、ガラスの面から外へ出す量（m。同じ平面にしない。tools/blender/coplanar.py の eps 0.005 より大きく）


def screen(p):
    """ゲームの座標の点（m）の、画面の px（基準点が 0。セルの原点は整数の画素なので、画素の境は整数）"""
    return SX * (p[0] - p[1]), SY * (p[0] + p[1]) - SZ * p[2]


def _round(v):
    return math.floor(v + 0.5)


def height(px, edge=True):
    """窓の縦（px）から、光らせる縦の画素の数。edge なら、高い窓は上の端の 1 画素を残す"""
    h = max(2, _round(px))
    return h - 1 if edge and h >= EDGE_MIN else h


def row(spans, base, slope, h, gap=1, width=None):
    """同じ列の窓を画素の境にそろえる。spans は窓ごとの画面の横の範囲 (左, 右)、base(i) は窓 i の下の端の、横の位置 0 での画面の縦、
    slope は下の端の傾き（縦 / 横。0 か ±0.5）、h は光らせる縦の画素の数。[(左, 右, 左の端での下の端の縦, h, 傾き)] を spans の順に返す。
    width は全部の窓を同じ幅（画素）にするときに渡す。
    左右は整数。下の端は、斜めなら 0.5 の倍数（列の真ん中で画素の 1/4 か 3/4 になり、過半の判定がどの列でも同じになる）、水平なら整数。
    重なるか、間が gap 画素より狭い隣どうしは、向かい合う端を半分ずつ削る（連結のすき間で寄せた車両の真ん中の 2 枚など）。"""
    if not spans:
        return []
    out = [None] * len(spans)
    q = 2 if slope else 1
    cells = []                # [窓の番号, 左, 右]（画面の左から）
    for i in sorted(range(len(spans)), key=lambda k: spans[k][0]):
        a, b = spans[i]
        w = width or max(1, _round(b - a))
        left = _round((a + b - w) / 2)
        right = left + w
        if cells and cells[-1][2] + gap > left:
            cut = cells[-1][2] + gap - left
            cells[-1][2] -= cut // 2
            left += cut - cut // 2
        cells.append([i, left, right])
    for i, left, right in cells:
        w = right - left
        if slope and w <= SMALL:
            out[i] = (left, right, _round(base(i) + slope * (left + right) / 2), h, 0)
        else:
            out[i] = (left, right, _round((base(i) + slope * left) * q) / q, h, slope)
    return out


def solve(point, target, start, steps=12, d=1e-4):
    """面の上の点 point(u, v)（ゲームの座標）が、画面の target に来る (u, v)（start から、数値の微分で詰める）"""
    u, v = start
    for _ in range(steps):
        x, y = screen(point(u, v))
        ex, ey = target[0] - x, target[1] - y
        if abs(ex) + abs(ey) < 1e-7:
            break
        ux, uy = screen(point(u + d, v))
        vx, vy = screen(point(u, v + d))
        a, b, c, e = (ux - x) / d, (vx - x) / d, (uy - y) / d, (vy - y) / d
        det = a * e - b * c
        if abs(det) < 1e-9:
            raise ValueError("面が画面で縦か横につぶれている")
        u, v = u + (e * ex - b * ey) / det, v + (a * ey - c * ex) / det
    return u, v


def corners(px):
    """row の 1 つ分の、画面の四隅（左下・右下・右上・左上）"""
    x0, x1, y, h, slope = px
    y1 = y + slope * (x1 - x0)
    return (x0, y), (x1, y1), (x1, y1 - h), (x0, y - h)


def rect(center, w, h):
    """画面の点 center を中心にした、横 w・縦 h 画素の長方形の四隅（画素の境にそろえる。corners と同じ並び）"""
    x, y = _round(center[0] - w / 2), _round(center[1] + h / 2)
    return corners((x, x + w, y, h, 0))


# ---------------- Blender の中 ----------------
def ground(P, p):
    """親 P の下のモデルの座標の点 → ゲームの座標"""
    w = P.matrix_world @ type(P.location)((p[0], -p[1], p[2]))
    return w[0], -w[1], w[2]


def facing(P, n):
    """モデルの座標の水平の向き n（例: 前は (1, 0)）が、どれだけカメラを向くか（正 = 手前の面が見える、0 = 真横）"""
    a, b = ground(P, (0, 0, 0)), ground(P, (n[0], n[1], 0))
    return round((b[0] - a[0]) + (b[1] - a[1]), 5)


def lamp_face(name, P, x, y, z, w, h, m):
    """前か後ろを向く灯の光る面（モデルの座標の x の面。真ん中 (y, z)・横 w・高さ h（m））を、画素の長方形にそろえて置く"""
    def point(u, v):
        return ground(P, (x, u, v))
    a, b = screen(point(y - w / 2, z)), screen(point(y + w / 2, z))
    size = max(2, _round(abs(b[0] - a[0]))), max(2, _round(h * SZ))
    return quad(name, [point(*solve(point, c, (y, z))) for c in rect(screen(point(y, z)), *size)], m, P)


def spot(name, P, p, w, h, m, near=0.8):
    """モデルの座標の点 p の、どの向きからも見える小さな灯。画面を向く横 w・縦 h 画素の長方形を、点からカメラの側へ near（m）寄せて置く。影は落とさない"""
    c = ground(P, p)
    k = near / math.sqrt(8 / 3)              # カメラの向きは (1, 1, √(2/3))（60° の正射影）
    c = (c[0] + k, c[1] + k, c[2] + k * math.sqrt(2 / 3))

    def point(u, v):                         # 画面に平行な面
        r = math.sqrt(0.5)
        return c[0] + (u - v / 2) * r, c[1] + (-u - v / 2) * r, c[2] + v * math.sqrt(3) / 2
    o = quad(name, [point(*solve(point, q, (0.0, 0.0))) for q in rect(screen(c), w, h)], m, P)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    return o


def quad(name, pts, m, parent):
    """ゲームの座標の 4 点の面を、親 parent の下に置く"""
    import bpy
    from mathutils import Vector

    inv = parent.matrix_world.inverted()
    me = bpy.data.meshes.new(name)
    me.from_pydata([inv @ Vector((x, -y, z)) for x, y, z in pts], [], [(0, 1, 2, 3)])
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m)
    o.parent = parent
    return o


def align(P, edge=True, skip=None, low=()):
    """親 P の下の、窓の灯り（light_mat(..., "window")）の箱を元の材質に戻し、画面の手前を向く縦の面の前に、画素の境にそろえた光る面を置く。
    光る面の昼の色を元のガラスと変える材質は、"under" に元の材質の名前を入れておく（parts_ship.night）。
    箱は面に沿って薄いこと（薄い向きを面の法線と見る）。同じ平面で同じ高さの窓を 1 つの列としてそろえる。
    skip(部品の名前, 部品の真ん中の x（モデルの座標）) が真の窓は光らせない（手前の物に一部が隠れて、夜に形の欠けた窓になる所）。
    low は、下の端の 1 画素も光らせない窓の、部品の名前の頭の並び（手前の低い壁に下の端が所々隠れる列）。
    物の置き場を動かす処理（gap.trim_ends）の後に呼ぶ。edge=False は、上の端の元のガラスを別の箱で作ってあるモデル（線路の車両の WIN_EDGE）。"""
    import bpy

    bpy.context.view_layer.update()
    rows = {}
    for o in [o for o in P.children if o.type == "MESH" and o.data.materials]:
        lit = o.data.materials[0]
        if lit is None or lit.get("light") != "window":
            continue
        o.data.materials[0] = bpy.data.materials[lit.get("under") or lit.name.rsplit("_lit_", 1)[0]]
        lo = [min(c[k] for c in o.bound_box) for k in range(3)]
        hi = [max(c[k] for c in o.bound_box) for k in range(3)]
        if skip and skip(o.name, (P.matrix_world.inverted() @ o.matrix_world @ type(o.location)([(p + q) / 2 for p, q in zip(lo, hi)]))[0]):
            continue
        n = min((0, 1), key=lambda k: hi[k] - lo[k])     # 薄い向き
        t = 1 - n

        def world(a, b, z, o=o, n=n, t=t):   # 箱の座標 → ゲームの座標
            p = [0.0, 0.0, z]
            p[n], p[t] = a, b
            w = o.matrix_world @ type(o.location)(p)
            return w[0], -w[1], w[2]
        mid = [(lo[k] + hi[k]) / 2 for k in range(3)]
        c0, c1 = world(lo[n], mid[t], mid[2]), world(hi[n], mid[t], mid[2])
        facing = (c1[0] - c0[0]) + (c1[1] - c0[1])       # カメラは x・y の正の側
        if abs(facing) < 1e-6:
            continue
        s = 1 if facing > 0 else -1
        a = (hi if s > 0 else lo)[n]
        k = math.dist(c0, c1) / (hi[n] - lo[n])          # 親の拡大
        a += s * OUT / k
        bl, br = world(a, lo[t], lo[2]), world(a, hi[t], lo[2])
        if screen(bl)[0] > screen(br)[0]:
            bl, br = br, bl
        if screen(br)[0] - screen(bl)[0] < 1:            # 横から見て線になる面
            continue
        top = world(a, lo[t], hi[2])[2]
        nx, ny = (c1[0] - c0[0]) * s, (c1[1] - c0[1]) * s
        ln = math.hypot(nx, ny)
        plane = round((bl[0] * nx + bl[1] * ny) / ln, 2)
        rows.setdefault((round(nx / ln, 2), round(ny / ln, 2), plane, round(bl[2], 2), round(top, 2)), []).append((o.name, bl, br, lit))
    for (_, _, _, z0, z1), items in rows.items():
        spans = [(screen(bl)[0], screen(br)[0]) for _, bl, br, _ in items]
        (ax, ay), (bx, by) = screen(items[0][1]), screen(items[0][2])
        slope = _round((by - ay) / (bx - ax) * 2) / 2
        cut = 1 if items[0][0].startswith(tuple(low)) else 0
        h = height((z1 - z0) * SZ, edge) - cut
        for (name, bl, br, lit), px in zip(items, row(spans, lambda i: screen(items[i][1])[1] - cut - slope * spans[i][0], slope, h)):
            def point(u, v, bl=bl, br=br):
                return tuple(bl[k] + (br[k] - bl[k]) * u for k in (0, 1)) + (bl[2] + v,)
            quad(f"{name}_lit", [point(*solve(point, c, (0.5, 0.5))) for c in corners(px)], lit, P)
