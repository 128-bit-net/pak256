"""Blender で描く飛行機のモデルが共有する部品（#766）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る）。モデルは自分のフォルダから
`sys.path` にこのフォルダ（objects/vehicle/air/blender）を足して `import parts_air` する（docs/blender-art.md の「モデルの決まり」）。
座標はモデルの座標（親のローカル。m）: x = 前、y = 右、z = 上。機体ごとに違う値（断面・翼の平面形・エンジンの位置）は引数で受ける。
形や材質を変えると、読み込む機の絵が全部変わる（直したら `tools/redraw_check.py --blender`）。

- 胴・ナセル・スピナー: 断面（超楕円）を x に沿って並べて張る `body`。断面は prof(x) -> (中心の y, 幅の半分, 下, 上)。
- 窓: 胴の面に沿わせた薄い面 `body_patch`（胴から off だけ外。同じ面に重ねない）。
  客室の窓の列は `cabin_windows`（ガラスと、夜に灯る面。光る面は向きごとに画素の境にそろえる。tools/blender/litwin.py・#963）。
- 夜の灯り（#963）: `night`（材質の辞書に足す）・`nav_lights`（翼の端の灯。左が赤・右が白。と、尾の白い灯）。
- 翼・尾翼: 翼型の断面を並べて張る `surface`（水平の翼と垂直の尾翼）。
- プロペラ `propeller`・車輪 `wheel`・脚 `gear_leg`。脚と車輪は、固定脚の機体（Ju 52 級の主脚と尾輪、DC-3 級の尾輪）だけが使う。格納式の機体は脚を描かない（#805。飛行中も絵に出るため）。
- ジェット（#767）: ナセル `jet_nacelle`、翼の下の柱 `pylon`、胴の後ろのエンジンの横の柱 `stub`。
- 会社の色（#822）: `company_tail`（尾翼を色1。区切り線・前の縁の帯は 1 段下で残す）・`company_band`（窓の下の帯の材質を色1）・`company_fus_band`（帯の無い機は、胴の窓の下に高さと前後の範囲で帯を入れる）。
  会社の色の面の下は灰 `UNDER`。脚は描かない（#805）。
- 材質: 地肌の仕上げ `skin`（磨いたアルミ・つや消しの銀・上半分が白の塗装）。
"""
import math

import bpy
import litwin

from common import G, box, light_mat, mat, player_zone, principled
from vehicle_parts import mesh


# ---------------- 形 ----------------
def interp(table, a):
    """表 [(a, v0, v1, ...), ...]（a は昇順）を a で Catmull-Rom で補う。端の外は端の値"""
    if a <= table[0][0]:
        return table[0][1:]
    if a >= table[-1][0]:
        return table[-1][1:]
    i = max(j for j in range(len(table) - 1) if table[j][0] <= a)
    p0, p1, p2, p3 = table[max(i - 1, 0)], table[i], table[i + 1], table[min(i + 2, len(table) - 1)]
    t = (a - p1[0]) / (p2[0] - p1[0])
    out = []
    for k in range(1, len(p1)):
        m1 = (p2[k] - p0[k]) / (p2[0] - p0[0]) * (p2[0] - p1[0]) if p2[0] != p0[0] else 0.0
        m2 = (p3[k] - p1[k]) / (p3[0] - p1[0]) * (p2[0] - p1[0]) if p3[0] != p1[0] else 0.0
        t2, t3 = t * t, t * t * t
        out.append((2 * t3 - 3 * t2 + 1) * p1[k] + (t3 - 2 * t2 + t) * m1 + (-2 * t3 + 3 * t2) * p2[k] + (t3 - t2) * m2)
    return tuple(out)


def _se(c, e):
    """超楕円の成分: sign(c)·|c|^e"""
    return math.copysign(abs(c) ** e, c)


def ring(cx, cy, cz, hw, hh, n=2.2, k=32):
    """x = cx の面の超楕円の輪（右 (y > 0) から上へ回る k 点）。hw は幅の半分、hh は高さの半分"""
    return [(cx, cy + hw * _se(math.cos(2 * math.pi * i / k), 2 / n), cz + hh * _se(math.sin(2 * math.pi * i / k), 2 / n))
            for i in range(k)]


def loft(name, rings, m, parent, tip0=None, tip1=None, smooth=True):
    """輪（同じ点の数）を順に張った立体。両端は tip0・tip1（省くと輪の重心）への扇でふさぐ"""
    k = len(rings[0])
    verts = [G(*p) for r in rings for p in r]
    faces = []
    for i in range(len(rings) - 1):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k
            faces.append((a, b, b + k, a + k))
    for idx, tip in ((0, tip0), (len(rings) - 1, tip1)):
        r = rings[idx]
        c = tip or tuple(sum(p[q] for p in r) / k for q in range(3))
        verts.append(G(*c))
        ci = len(verts) - 1
        for j in range(k):
            faces.append((idx * k + j, idx * k + (j + 1) % k, ci))
    return mesh(name, verts, faces, m, parent, smooth=range(len(faces)) if smooth else ())


def body(name, xs, prof, m, parent, n=2.2, k=32, tip0=None, tip1=None):
    """x の並び xs（前から後ろへでも後ろから前へでもよい）で、断面 prof(x) -> (cy, hw, zb, zt) を張った立体"""
    rings = []
    for x in xs:
        cy, hw, zb, zt = prof(x)
        rings.append(ring(x, cy, (zb + zt) / 2, hw, (zt - zb) / 2, n, k))
    return loft(name, rings, m, parent, tip0, tip1)


def body_point(prof, x, th, n=2.2, off=0.0):
    """断面 prof の x の輪の、角 th（0 = 右、π/2 = 上）の点を外へ off だけ出した点"""
    cy, hw, zb, zt = prof(x)
    hh = (zt - zb) / 2
    return (x, cy + (hw + off) * _se(math.cos(th), 2 / n), (zb + zt) / 2 + (hh + off) * _se(math.sin(th), 2 / n))


def theta_for_z(prof, x, z, side, n=2.2):
    """断面 prof の x の輪で、高さ z になる角。side = +1（右）か −1（左）"""
    cy, hw, zb, zt = prof(x)
    t = max(-1.0, min(1.0, (z - (zb + zt) / 2) / ((zt - zb) / 2)))
    th = math.asin(_se(t, n / 2))
    return th if side > 0 else math.pi - th


def body_patch(name, prof, x0, x1, th_range, m, parent, n=2.2, off=0.015, nx=4, nt=4):
    """胴の面に沿わせた薄い面（窓）。x0..x1、角は th_range(x) -> (th0, th1)"""
    verts, faces = [], []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        t0, t1 = th_range(x)
        for j in range(nt + 1):
            verts.append(G(*body_point(prof, x, t0 + (t1 - t0) * j / nt, n, off)))
    for i in range(nx):
        for j in range(nt):
            a = i * (nt + 1) + j
            faces.append((a, a + 1, a + nt + 2, a + nt + 1))
    return mesh(name, verts, faces, m, parent, smooth=range(len(faces)))


def side_window(name, prof, x0, x1, z0, z1, side, m, parent, n=2.2, off=0.015, nx=4):
    """胴の側面（side = ±1）の高さ z0..z1 の窓。長い帯（塗り分けの帯）は nx を増やして胴の絞りに沿わせる"""
    def th(x):
        a, b = theta_for_z(prof, x, z0, side, n), theta_for_z(prof, x, z1, side, n)
        return (a, b)
    return body_patch(name, prof, x0, x1, th, m, parent, n, off, nx=nx)


LIT_OFF = 0.06   # 灯る面を胴から離す量（m）。ガラス（0.015m）は 4 つに割った平らな面なので、近いと同じ平面で重なる（coplanar.py）


def cabin_windows(prof, spans, z0, z1, m, parent, n=2.2):
    """客室の窓の列（両側）。spans は窓ごとの (後ろの x, 前の x)、高さ z0..z1。ガラス（m["glass"]）を張り、カメラの側の列には、その手前に
    夜に灯る面（m["window"]）を、画素の境にそろえて張る（litwin.row）。正面・真後ろ（se・nw）は胴の側面が線になるので光らせない"""
    for side in (-1, 1):
        for i, (x0, x1) in enumerate(spans):
            side_window(f"win{side}{i}", prof, x0, x1, z0, z1, side, m["glass"], parent, n=n)
    bpy.context.view_layer.update()
    side = 1 if litwin.facing(parent, (0, 1)) > 0 else -1

    def point(x, z):
        return litwin.ground(parent, body_point(prof, x, theta_for_z(prof, x, z, side, n), n, LIT_OFF))
    mid = spans[len(spans) // 2]
    (ax, ay), (bx, by) = (litwin.screen(point(x, z0)) for x in mid)
    if abs(bx - ax) < 1:
        return
    slope = math.floor((by - ay) / (bx - ax) * 2 + 0.5) / 2
    h = litwin.height(litwin.screen(point(mid[0], z0))[1] - litwin.screen(point(mid[0], z1))[1])
    ends = [sorted(litwin.screen(point(x, z0))[0] for x in s) for s in spans]

    def base(i):
        sx, sy = litwin.screen(point(sum(spans[i]) / 2, z0))
        return sy - slope * sx
    width = max(2, round(abs(bx - ax)))
    for i, (left, right, y, _, tilt) in enumerate(litwin.row(ends, base, slope, h, width=width)):
        verts, k = [], 3
        for a in range(k + 1):
            for b in range(k + 1):
                sx = left + (right - left) * a / k
                p = litwin.solve(point, (sx, y + tilt * (sx - left) - h * b / k), (sum(spans[i]) / 2, (z0 + z1) / 2))
                verts.append(G(*body_point(prof, p[0], theta_for_z(prof, p[0], p[1], side, n), n, LIT_OFF)))
        faces = [(a * (k + 1) + b, a * (k + 1) + b + 1, (a + 1) * (k + 1) + b + 1, (a + 1) * (k + 1) + b) for a in range(k) for b in range(k)]
        mesh(f"winlit{i}", verts, faces, m["window"], parent, smooth=range(len(faces)))


def night(m):
    """材質の辞書 m に、夜に灯る窓 "window"（昼は m["glass"] と同じ）・白い灯 "lamp"・赤い灯 "red" を足した辞書を返す"""
    lamp = mat("air_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)
    red = mat("air_red", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)
    return dict(m, window=light_mat(m["glass"], "window"), lamp=light_mat(lamp, "lamp"), red=light_mat(red, "tail"))


def nav_lights(edges, wing_z, half, tail, m, parent):
    """翼の端の灯（左が赤、右が白。右の緑は、灯りの色の表（tools/lights.py）に無いので白にする）と、尾の先の後ろを向く白い灯。
    edges(s)・wing_z(s) は主翼の平面形と高さ、half は翼の幅の半分、tail = (x, z) は尾の灯の面（後ろが見える向き w・n・nw だけに置く）。
    翼の端の灯は、どの向きでも横 3・縦 2 画素の長方形。
    絵は飛行中も地上も同じなので、どちらでもおかしくない灯だけにする（着陸灯は付けない）"""
    bpy.context.view_layer.update()
    s = half - 0.3
    le, te = edges(s)
    x, z = (le + te) / 2, wing_z(s)
    for sign, key in ((-1, "red"), (1, "lamp")):
        litwin.spot(f"nav{sign}", parent, (x, sign * s, z), 3, 2, m[key])
    if litwin.facing(parent, (-1, 0)) > 0:
        litwin.spot("navt", parent, (tail[0], 0.0, tail[1]), 2, 2, m["lamp"])


def airfoil(t, camber=0.0, k=10):
    """翼型の断面（u = 前の縁 0 から後ろの縁 1、v = 厚さの向き。弦の長さを 1 とする）。後ろの縁の上から前の縁を回って下へ"""
    us = [0.5 * (1 - math.cos(math.pi * i / k)) for i in range(k + 1)]   # 前の縁に寄せる

    def yt(u):
        return 5 * t * (0.2969 * math.sqrt(u) - 0.1260 * u - 0.3516 * u ** 2 + 0.2843 * u ** 3 - 0.1036 * u ** 4)

    def yc(u):
        return camber * 4 * u * (1 - u)

    upper = [(u, yc(u) + yt(u)) for u in reversed(us)]          # 1 → 0
    lower = [(u, yc(u) - yt(u)) for u in us[1:-1]]              # 0 → 1（両端は上と共有）
    return upper + lower


def surface(name, stations, m, parent, vertical=False, camber=0.0, k=10):
    """翼型の断面を並べて張った翼。station = (翼の幅の向きの位置, 前の縁の x, 弦, 基準の高さ（垂直の尾翼は y）, 厚さの比)。
    水平の翼: 断面の点 = (x_le − u·弦, 位置, 基準 + v·弦)。垂直の尾翼（vertical）: (x_le − u·弦, 基準 + v·弦, 位置)"""
    rings = []
    for s, xle, c, base, t in stations:
        foil = airfoil(t, camber, k)
        if vertical:
            rings.append([(xle - u * c, base + v * c, s) for u, v in foil])
        else:
            rings.append([(xle - u * c, s, base + v * c) for u, v in foil])
    return loft(name, rings, m, parent)


def rounded_tip(s, s_round, s_end, le, te, front=0.7):
    """翼の端を丸める: s_round から s_end へ弦を楕円で縮める。縮める量のうち front の割合を前の縁から、残りを後ろの縁から取る。(le, te) を返す"""
    if abs(s) <= s_round:
        return le, te
    u = min(1.0, (abs(s) - s_round) / (s_end - s_round))
    f = math.sqrt(max(0.0, 1 - u * u))
    c = le - te
    return le - (1 - f) * front * c, te + (1 - f) * (1 - front) * c


def propeller(name, x, y, z, radius, m, parent, angles=(90, 210, 330), chord=0.4, root=0.24, thick=0.05, pitch=(62, 24)):
    """羽根の板（ねじれ付き）。x は回る面、(y, z) は軸。angles は羽根の向き（0 = 右、90 = 上。度）。
    pitch = (付け根の角, 先までに減らす角)（度。回る面からの傾き）。傾きが大きいと、見る向きで羽根ごとに幅が違って見える（#766。
    南・南東で 1 枚だけ太く見えた）。小さくして、真横の向きの幅は厚さ thick で出す"""
    objs = []
    for deg in angles:
        ph = math.radians(deg)
        d = (0.0, math.cos(ph), math.sin(ph))        # 羽根の向き
        tg = (0.0, -math.sin(ph), math.cos(ph))      # 回る向き
        rings = []
        steps = 8
        for i in range(steps + 1):
            u = i / steps
            r = root + (radius - root) * u
            beta = math.radians(pitch[0] - pitch[1] * u)
            c = chord * (0.75 + 0.25 * math.sin(math.pi * u))     # 中ほどが広いへら形
            if u > 0.85:
                c *= 1 - ((u - 0.85) / 0.15) ** 2 * 0.6        # 先を丸める
            cd = tuple(math.cos(beta) * tg[q] + math.sin(beta) * (1.0, 0.0, 0.0)[q] for q in range(3))   # 弦の向き
            td = tuple(-math.sin(beta) * tg[q] + math.cos(beta) * (1.0, 0.0, 0.0)[q] for q in range(3))  # 厚さの向き
            ctr = (x + d[0] * r, y + d[1] * r, z + d[2] * r)
            rings.append([tuple(ctr[q] + a * c / 2 * cd[q] + b * thick / 2 * td[q] for q in range(3))
                          for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
        objs.append(loft(f"{name}{deg}", rings, m, parent, smooth=False))
    return objs


def radial_engine(name, X, y, z, cowl_a, prof, stations, tail_tip, m, parent, prop_r, cowl_r=0.55,
                  chord=0.42, thick=0.3, pitch=(15, 5)):
    """翼の星型エンジン（DC-3 の engines と同じ作り）: カウリングの口 → 外の面 → ナセルを後ろへ細らせ、暗い前の面、ハブ、3 枚の羽根。
    X(a) は機首からの距離 a を x にする関数、prof(a) -> (幅の半分, 下, 上)、stations はナセルの輪を置く a の並び（cowl_a の後ろ）、
    tail_tip はナセルの尾の点の (a, z)。m は "skin"・"engine"・"hub"・"blade" の材質。羽根の値は DC-3 で 3 枚がそろって見えたもの"""
    rings = [ring(X(cowl_a + 0.1), y, z, cowl_r - 0.08, cowl_r - 0.08), ring(X(cowl_a), y, z, cowl_r, cowl_r)]
    for a in stations:
        hw, zb, zt = prof(a)
        rings.append(ring(X(a), y, (zb + zt) / 2, hw, (zt - zb) / 2))
    loft(f"{name}n", rings, m["skin"], parent, tip1=(X(tail_tip[0]), y, tail_tip[1]))
    er = cowl_r - 0.05
    loft(f"{name}e", [ring(X(cowl_a + 0.09), y, z, er, er), ring(X(cowl_a + 0.2), y, z, er, er)], m["engine"], parent)
    pa = cowl_a - 0.25
    hub = ((pa - 0.26, 0.02), (pa - 0.21, 0.11), (pa - 0.13, 0.17), (pa - 0.02, 0.2), (pa + 0.14, 0.21), (cowl_a + 0.12, 0.21))
    loft(f"{name}h", [ring(X(a), y, z, r, r, 2.0, 16) for a, r in hub], m["hub"], parent)
    propeller(f"{name}p", X(pa), y, z, prop_r, m["blade"], parent, chord=chord, thick=thick, pitch=pitch)


def gear_leg(name, x, y, r, width, top, m, parent):
    """固定脚（Ju 52 級の主脚と尾輪）: 車輪（車軸の高さ r）と、両脇の 2 本の柱（top の高さまで）と車軸。
    m は "tire"・"hub"・"strut" の材質"""
    wheel(f"{name}w", x, y, r, r, width, m["tire"], m["hub"], parent)
    h = width / 2 + 0.1
    for d in (-h, h):
        box(f"{name}s{d}", x - 0.08, x + 0.08, y + d - 0.07, y + d + 0.07, r - 0.05, top, m["strut"], parent=parent)
    ax = h + 0.04
    box(f"{name}a", x - 0.06, x + 0.06, y - ax, y + ax, r - 0.05, r + 0.05, m["strut"], parent=parent)


def edge_at(edges, s, k):
    """翼の平面形 edges(s) -> (前の縁の x, 後ろの縁の x) で、後ろの縁から弦の k の割合の所の x"""
    le, te = edges(s)
    return te + k * (le - te)


def chord_line(edges, ss, k, plane="xy"):
    """横の位置の並び ss を通る、弦の k の所の折れ線（_marks の線分の並び）。k = 1 は前の縁"""
    pts = [(edge_at(edges, s, k), s) for s in ss]
    return list(zip(pts[:-1], pts[1:]))


def wing_marks(edges, flap, aileron, boot, kinks=(), flap_c=0.2, aileron_c=0.28, line_w=0.34, boot_w=0.8, cut=0.2):
    """主翼の細部の印（DC-3 と同じ作り）: 補助翼の区切り（前の線と両端）、フラップの区切り、前の縁の防氷の帯。
    flap・aileron・boot は横の範囲 (s0, s1)、kinks は平面形の折れ目の s（線を折る）"""
    a0, a1 = aileron

    def ss(s0, s1):
        return [s0] + [k for k in kinks if s0 < k < s1] + [s1]
    ends = [((edge_at(edges, s, aileron_c), s), (edges(s)[1] - cut, s)) for s in (a0, a1)]
    return [
        (LINE, chord_line(edges, ss(a0, a1), aileron_c) + ends, line_w, "xy"),
        (LINE, chord_line(edges, ss(*flap), flap_c), line_w, "xy"),
        (BOOT, chord_line(edges, ss(*boot), 1.0), boot_w, "xy"),
    ]


def stab_marks(edges, s0, s1, elevator_c=0.35, line_w=0.34, boot_w=0.8, kinks=()):
    """水平尾翼の細部の印: 昇降舵の区切りと前の縁の防氷の帯"""
    ss = [s0] + [k for k in kinks if s0 < k < s1] + [s1]
    return [(LINE, chord_line(edges, ss, elevator_c), line_w, "xy"), (BOOT, chord_line(edges, ss, 1.0), boot_w, "xy")]


def fin_marks(le_pts, rudder, line_w=0.34, boot_w=0.8, front=False):
    """垂直尾翼の細部の印（(x, z) の面）: 方向舵の区切り rudder = ((x0, z0), (x1, z1)) と、前の縁の点の並び le_pts の防氷の帯。
    front（正面の向き）では帯を付けない（前の縁が正面を向き、尾翼が黒い線に見える。DC-3 で確かめた）"""
    out = [(LINE, [rudder], line_w, "xz")]
    if not front:
        out.append((BOOT, list(zip(le_pts[:-1], le_pts[1:])), boot_w, "xz"))
    return out


def wheel(name, x, y, z, r, width, m_tire, m_hub, parent, k=24):
    """軸が y の車輪（タイヤの丸い肩と、外の面のハブ）"""
    rings = []
    for dy, rr in ((-width / 2, r * 0.62), (-width / 2 + 0.05, r * 0.93), (-width / 4, r), (width / 4, r),
                   (width / 2 - 0.05, r * 0.93), (width / 2, r * 0.62)):
        rings.append([(x + rr * math.cos(2 * math.pi * i / k), y + dy, z + rr * math.sin(2 * math.pi * i / k)) for i in range(k)])
    t = loft(f"{name}t", rings, m_tire, parent)
    hubs = []
    for sgn in (-1, 1):
        hr = [[(x + rr * math.cos(2 * math.pi * i / k), y + sgn * (width / 2 + dy), z + rr * math.sin(2 * math.pi * i / k))
               for i in range(k)] for dy, rr in ((-0.01, r * 0.6), (0.01, r * 0.45))]
        hubs.append(loft(f"{name}h{sgn}", hr, m_hub, parent, tip1=(x, y + sgn * (width / 2 + 0.02), z)))
    return t, hubs


# ---------------- ジェット機の部品（#767。上の関数の動きは変えない）----------------
def jet_nacelle(name, xf, y, z, length, r, m, parent, lip=0.86, back=0.72, fan=0.78, cone=0.5, k=32):
    """ジェットのエンジンのナセル（軸が x の筒）。xf は前の口の x（後ろは xf − length）、(y, z) は軸、r は一番太い所の半径。
    前の口: 縁（r·lip）から内へ巻き込み、奥に暗いファンの面（r·fan）。後ろ: 細った口（r·back）の奥に暗い排気の輪と、尾の円錐（r·cone）。
    m は "skin"（外の面）・"engine"（ファンと排気の暗い面）・"hub"（尾の円錐）の材質。形の前後の割合は長さに比例させる"""
    xb = xf - length
    outer = [(xf - 0.28, r * fan + 0.02), (xf - 0.06, r * lip - 0.05), (xf, r * lip), (xf - 0.04 * length, r * 0.95),
             (xf - 0.14 * length, r), (xf - 0.45 * length, r * 0.99), (xf - 0.8 * length, r * (back + (1 - back) * 0.45)),
             (xb, r * back), (xb + 0.12, r * back - 0.06)]
    loft(f"{name}n", [ring(x, y, z, rr, rr, 2.0, k) for x, rr in outer], m["skin"], parent)
    # ファンの暗い面（口の奥。外の面の前の扇をふさぐ）
    loft(f"{name}f", [ring(xf - 0.24, y, z, r * fan + 0.03, r * fan + 0.03, 2.0, k), ring(xf - 0.34, y, z, r * fan + 0.03, r * fan + 0.03, 2.0, k)],
         m["engine"], parent)
    # 排気: 暗い輪の面と、尾の円錐
    loft(f"{name}x", [ring(xb + 0.2, y, z, r * back - 0.04, r * back - 0.04, 2.0, k), ring(xb + 0.08, y, z, r * back - 0.04, r * back - 0.04, 2.0, k)],
         m["engine"], parent)
    cr = r * cone
    loft(f"{name}c", [ring(xb + 0.3, y, z, cr, cr, 2.0, 16), ring(xb - 0.1, y, z, cr * 0.85, cr * 0.85, 2.0, 16),
                      ring(xb - 0.4, y, z, cr * 0.45, cr * 0.45, 2.0, 16)], m["hub"], parent, tip1=(xb - 0.62, y, z))


def pylon(name, y, bottom, top, m, parent, t=0.16):
    """エンジンを翼の下に吊る柱（パイロン）。縦の板（surface の vertical）。bottom・top は (z, 前の縁の x, 弦)。
    下はナセルの中、上は翼の中へ入れて、隙間を作らない"""
    st = [(z, xle, c, y, min(0.3, t / c)) for z, xle, c in (bottom, top)]
    return surface(name, st, m, parent, vertical=True)


def stub(name, x_le, chord, s0, s1, z0, z1, m, parent, t=0.14):
    """胴の後ろのエンジンを胴につなぐ横の短い翼（s0 は胴の中、s1 はナセルの中）。z0・z1 はその高さ"""
    st = [(s, x_le, chord, z, t) for s, z in ((s0, z0), (s1, z1))]
    return surface(name, st, m, parent)


# ---------------- 材質 ----------------
def _rgb(N, c):
    n = N.new("ShaderNodeRGB")
    n.outputs[0].default_value = (*c, 1)
    return n.outputs[0]


def _mix(N, L, fac, a, b, blend="MIX"):
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = blend
    if isinstance(fac, float):
        mx.inputs["Factor"].default_value = fac
    else:
        L.new(fac, mx.inputs["Factor"])
    L.new(a, mx.inputs["A"])
    L.new(b, mx.inputs["B"])
    return mx.outputs["Result"]


def _panels(N, L, obj, seam=0.94, tint=0.05, mortar=0.012):
    """板の継ぎ目と板ごとの色むら（煉瓦の模様。物の座標の (x, y + z)。胴の側面は縦に、翼の上面は横に段が並ぶ）"""
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(obj, sep.inputs["Vector"])
    add = N.new("ShaderNodeMath")
    add.operation = "ADD"
    L.new(sep.outputs["Y"], add.inputs[0])
    L.new(sep.outputs["Z"], add.inputs[1])
    comb = N.new("ShaderNodeCombineXYZ")
    L.new(sep.outputs["X"], comb.inputs["X"])
    L.new(add.outputs[0], comb.inputs["Y"])
    br = N.new("ShaderNodeTexBrick")
    br.offset = 0.5
    br.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1)
    br.inputs["Color2"].default_value = (1 - tint, 1 - tint, 1 - tint * 0.6, 1)
    br.inputs["Mortar"].default_value = (seam, seam, seam, 1)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = mortar
    br.inputs["Bias"].default_value = 0.0
    br.inputs["Brick Width"].default_value = 1.7
    br.inputs["Row Height"].default_value = 0.62
    L.new(comb.outputs[0], br.inputs["Vector"])
    return br.outputs["Color"]


def _sky(N, L, amount):
    """空と地面の映り（磨いた金属）。面の向き（世界の法線の z）で、下向きは地面の暖かい暗さ、横は明るい地平、上は淡い空の青。
    共通の光（common.setup の一様な空）を変えずに、地肌の色だけで映りを出す"""
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Normal"], sep.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1.0
    mr.inputs["From Max"].default_value = 1.0
    L.new(sep.outputs["Z"], mr.inputs["Value"])
    ramp = N.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0.45, 0.42, 0.38, 1)
    els[1].position, els[1].color = 1.0, (0.94, 0.96, 1.0, 1)
    # 横向き（前の縁）を上向きより明るくしない（前の縁が 1px の白い線になった）
    for pos, col in ((0.38, (0.70, 0.68, 0.65, 1)), (0.55, (0.94, 0.95, 0.97, 1))):
        e = els.new(pos)
        e.color = col
    L.new(mr.outputs[0], ramp.inputs["Fac"])
    return _mix(N, L, amount, _rgb(N, (1.0, 1.0, 1.0)), ramp.outputs["Color"])


def _noise(N, L, obj, scale, amount):
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 3
    L.new(obj, nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 1 - amount
    mr.inputs["To Max"].default_value = 1 + amount
    L.new(nz.outputs["Fac"], mr.inputs["Value"])
    c = N.new("ShaderNodeCombineColor")
    for k in ("Red", "Green", "Blue"):
        L.new(mr.outputs[0], c.inputs[k])
    return c.outputs[0]


# 地肌の仕上げ（#766 の見本の 3 案）
FINISHES = {
    # 磨いたアルミ: 金属の映り（空と地面）・板ごとの色むら・継ぎ目
    # 映り込みは弱く（金属感 0.85・粗さ 0.24〜0.38・映り 1.0 では、胴・尾翼の映り込みが翼のむら・水平尾翼の桃色の楕円・前の縁の 1px の白い線に見えた。#766）
    # 板ごとの明るさの差（tint）は、3 倍の拡大で板の並びと読める強さ（B と見分けるため。#766）
    "A": dict(color=(0.71, 0.72, 0.74), metal=0.4, rough=0.55, sky=0.3, tint=0.10, seam=0.9, mortar=0.04, noise=0.03),
    # つや消しの銀: 映りは弱く、むらは小さい
    "B": dict(color=(0.62, 0.635, 0.655), metal=0.3, rough=0.6, sky=0.1, tint=0.02, seam=0.98, mortar=0.012, noise=0.03),
    # C の下半分と翼の銀: 板の色むらは控えめ（A の強さでは、正面の向きで胴の縁が点線になり、翼がまだらに見えた）
    "C": dict(color=(0.70, 0.71, 0.73), metal=0.4, rough=0.6, sky=0.3, tint=0.035, seam=0.97, mortar=0.012, noise=0.04),
}
PAINT_WHITE = (0.80, 0.80, 0.78)


def glass(name, color, graze=(0.42, 0.44, 0.47)):
    """窓のガラス。正面から見ると暗く、浅い角度（機首が画面の縦の向きの胴の側面）では空を映して graze の明るさに寄せる。
    浅い角度の窓の列が、胴の縁の暗い点線にならないようにする"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    nt, N, L, b = principled(m)
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.55
    mr.inputs["From Max"].default_value = 0.85
    mr.clamp = True
    L.new(lw.outputs["Facing"], mr.inputs["Value"])
    L.new(_mix(N, L, mr.outputs[0], _rgb(N, color), _rgb(N, graze)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.12
    return m


def skin(name, finish, upper_white=None, marks=(), corrugation=None):
    """地肌の材質。finish は "A"（磨いたアルミ）・"B"（つや消しの銀）・"C"（upper_white の高さより上を白の塗装、下は控えめな銀）。
    upper_white は胴だけに渡す（翼・ナセルは C でも銀）。marks は印（_marks）。corrugation は波板（_corrugation の (間隔, 強さ)）"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    f = FINISHES[finish]
    m = bpy.data.materials.new(name)
    nt, N, L, b = principled(m)
    tc = N.new("ShaderNodeTexCoord")
    obj = tc.outputs["Object"]
    col = _rgb(N, f["color"])
    col = _mix(N, L, 1.0, col, _panels(N, L, obj, f["seam"], f["tint"], f["mortar"]), "MULTIPLY")
    col = _mix(N, L, 1.0, col, _noise(N, L, obj, 0.8, f["noise"]), "MULTIPLY")
    col = _mix(N, L, 1.0, col, _sky(N, L, f["sky"]), "MULTIPLY")
    if finish == "C" and upper_white is not None:
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(obj, sep.inputs["Vector"])
        gt = N.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = upper_white
        L.new(sep.outputs["Z"], gt.inputs[0])
        white = _mix(N, L, 1.0, _rgb(N, PAINT_WHITE), _noise(N, L, obj, 0.8, 0.02), "MULTIPLY")
        col = _mix(N, L, gt.outputs[0], col, white)
        for key, lo, hi in (("Metallic", f["metal"], 0.0), ("Roughness", f["rough"], 0.5)):
            mr = N.new("ShaderNodeMapRange")
            mr.inputs["To Min"].default_value = lo
            mr.inputs["To Max"].default_value = hi
            L.new(gt.outputs[0], mr.inputs["Value"])
            L.new(mr.outputs[0], b.inputs[key])
    else:
        b.inputs["Metallic"].default_value = f["metal"]
        b.inputs["Roughness"].default_value = f["rough"]
    b.inputs["Specular IOR Level"].default_value = 0.3
    if corrugation:
        col = _mix(N, L, 1.0, col, _corrugation(N, L, obj, *corrugation), "MULTIPLY")
    L.new(_marks(N, L, obj, col, marks), b.inputs["Base Color"])
    return m


def _corrugation(N, L, obj, pitch, amount):
    """波板（Ju 52）: 前後に走る畝の明暗。物の座標の |y| + z を間隔 pitch の正弦で 1 ± amount にする
    （胴の側面は高さで、胴の上と翼は横の位置で段が並ぶ。畝は前後に走る）。画素より細かい間隔は縞（むら）になるので、3〜4px 以上の間隔にする"""
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(obj, sep.inputs["Vector"])
    ab = N.new("ShaderNodeMath")
    ab.operation = "ABSOLUTE"
    L.new(sep.outputs["Y"], ab.inputs[0])
    add = N.new("ShaderNodeMath")
    add.operation = "ADD"
    L.new(ab.outputs[0], add.inputs[0])
    L.new(sep.outputs["Z"], add.inputs[1])
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    L.new(add.outputs[0], mul.inputs[0])
    mul.inputs[1].default_value = 2 * math.pi / pitch
    sn = N.new("ShaderNodeMath")
    sn.operation = "SINE"
    L.new(mul.outputs[0], sn.inputs[0])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1.0
    mr.inputs["To Min"].default_value = 1 - amount
    mr.inputs["To Max"].default_value = 1 + amount
    L.new(sn.outputs[0], mr.inputs["Value"])
    c = N.new("ShaderNodeCombineColor")
    for k in ("Red", "Green", "Blue"):
        L.new(mr.outputs[0], c.inputs[k])
    return c.outputs[0]


def paint(name, color, marks=(), rough=0.75, spec=0.15):
    """映り込みの少ない塗装（尾翼の色）。marks は印（_marks）"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    nt, N, L, b = principled(m)
    obj = N.new("ShaderNodeTexCoord").outputs["Object"]
    col = _mix(N, L, 1.0, _rgb(N, color), _noise(N, L, obj, 2.0, 0.02), "MULTIPLY")
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    L.new(_marks(N, L, obj, col, marks), b.inputs["Base Color"])
    return m


# ---------------- 印（区切り線・防氷の帯）----------------
LINE = "line"   # 区切り線: 地の色を LINE_K 倍に暗くする
BOOT = "boot"   # 防氷の帯: 黒いゴムの色にする
LINE_K = 0.55
BOOT_COLOR = (0.03, 0.03, 0.034)


def _seg_mask(N, L, obj, segs, width, plane):
    """物の座標の面（plane "xy" は (x, |y|)、"xz" は (x, z)）で、線分の並び segs = [((u0, v0), (u1, v1)), ...] から
    width / 2 以内を 1 にする"""
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(obj, sep.inputs["Vector"])
    comb = N.new("ShaderNodeCombineXYZ")
    L.new(sep.outputs["X"], comb.inputs["X"])
    if plane == "xy":
        ab = N.new("ShaderNodeMath")
        ab.operation = "ABSOLUTE"
        L.new(sep.outputs["Y"], ab.inputs[0])
        L.new(ab.outputs[0], comb.inputs["Y"])
    else:
        L.new(sep.outputs["Z"], comb.inputs["Y"])
    P = comb.outputs[0]
    acc = None
    for (u0, v0), (u1, v1) in segs:
        d = (u1 - u0, v1 - v0, 0.0)
        l2 = d[0] ** 2 + d[1] ** 2
        ap = N.new("ShaderNodeVectorMath")
        ap.operation = "SUBTRACT"
        L.new(P, ap.inputs[0])
        ap.inputs[1].default_value = (u0, v0, 0.0)
        dot = N.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        L.new(ap.outputs["Vector"], dot.inputs[0])
        dot.inputs[1].default_value = d
        t = N.new("ShaderNodeMath")
        t.operation = "DIVIDE"
        t.use_clamp = True
        L.new(dot.outputs["Value"], t.inputs[0])
        t.inputs[1].default_value = l2
        sc = N.new("ShaderNodeVectorMath")
        sc.operation = "SCALE"
        sc.inputs[0].default_value = d
        L.new(t.outputs[0], sc.inputs["Scale"])
        q = N.new("ShaderNodeVectorMath")
        q.operation = "ADD"
        L.new(sc.outputs["Vector"], q.inputs[0])
        q.inputs[1].default_value = (u0, v0, 0.0)
        dist = N.new("ShaderNodeVectorMath")
        dist.operation = "DISTANCE"
        L.new(P, dist.inputs[0])
        L.new(q.outputs["Vector"], dist.inputs[1])
        lt = N.new("ShaderNodeMath")
        lt.operation = "LESS_THAN"
        L.new(dist.outputs["Value"], lt.inputs[0])
        lt.inputs[1].default_value = width / 2
        if acc is None:
            acc = lt.outputs[0]
        else:
            mx = N.new("ShaderNodeMath")
            mx.operation = "MAXIMUM"
            L.new(acc, mx.inputs[0])
            L.new(lt.outputs[0], mx.inputs[1])
            acc = mx.outputs[0]
    return acc


def _marks(N, L, obj, col, marks):
    """色 col に印を重ねる。marks = [(種類 LINE|BOOT, 線分の並び, 幅 m, 面 "xy"|"xz"), ...]。
    幅は 3px 程度の面になる太さにする（1px の線は α で点線になる。docs/art-style.md の 1.3）"""
    for kind, segs, width, plane in marks:
        mask = _seg_mask(N, L, obj, segs, width, plane)
        mark = _mix(N, L, 1.0, col, _rgb(N, (LINE_K,) * 3), "MULTIPLY") if kind == LINE else _rgb(N, BOOT_COLOR)
        col = _mix(N, L, mask, col, mark)
    return col


# ---------------- 会社の色（#822）----------------
UNDER = (0.2, 0.2, 0.2)   # 会社の色の面の下に描く灰（線形。縮めた縁に混ざる色。common.PLAYER_UNDER と同じ）


def _marks_down(marks):
    """player_zone の extra: 印（区切り線・前の縁の帯。_marks と同じ指定）の所の段を 1 つ下げる（平たく消えないよう、線を残す）。"""
    def extra(N, L, obj, v):
        acc = None
        for _kind, segs, width, plane in marks:
            mk = _seg_mask(N, L, obj, segs, width, plane)
            if acc is None:
                acc = mk
            else:
                mx = N.new("ShaderNodeMath")
                mx.operation = "MAXIMUM"
                L.new(acc, mx.inputs[0])
                L.new(mk, mx.inputs[1])
                acc = mx.outputs[0]
        if acc is None:
            return v
        sub = N.new("ShaderNodeMath")
        sub.operation = "SUBTRACT"
        L.new(v, sub.inputs[0])
        L.new(acc, sub.inputs[1])
        return sub.outputs[0]
    return extra


def company_tail(m, fin_marks):
    """尾翼の材質 m（paint で作った物。色は UNDER）を会社の色1 にする。fin_marks の線は 1 段下の色で残す。"""
    return player_zone(m, 4, False, shade=True, k=0.7, extra=_marks_down(fin_marks) if fin_marks else None)


def company_band(m):
    """窓の下の帯の材質 m（paint で作った物。色は UNDER）を会社の色1 にする。"""
    return player_zone(m, 4, False, shade=True, k=0.7)


def company_fus_band(m, z, x):
    """帯の無い機の胴の材質 m（skin）に、高さ z = (下, 上)・前後 x = (後ろ, 前) の範囲の帯を会社の色1 で入れる。
    x を窓の列に限ると、機首・尾の細る所で帯が横に広がって見えない。"""
    return player_zone(m, 4, False, z=z, x=x, shade=True, k=0.7)
