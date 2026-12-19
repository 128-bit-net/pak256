"""街の商業の建物（商店・量販店）の Blender モデルが共有する部品: 縞の庇・店先のガラス・看板・窓・屋上の縁・屋上の雪。MIT License。

tools/blender/run.py がモデル（shop.py・store.py）を読むときに、同じフォルダのこのファイルを import する（bpy が要る）。
座標は tools/blender/common.py と同じ「ゲームの座標」（x = 東、y = 南、z = 上。m）。材質は手続きだけ（写真のテクスチャは使わない）。
戸建て・オフィスの部品（parts.py）の上に作る。同じ面で部品を重ねない（前面を 0.01〜0.03m ずつずらす。docs/art-style.md の 1.3）。
"""
import math
import random

from common import G, box, cyl
from parts import flat_shade_caps, mesh_obj, snow_cap, wbox


# ---------- 縞の庇 ----------
def awning(P, side, p, a0, a1, z_top, depth, drop, n, m_a, m_b, bulge=0.05, valance=0.3, scallop=0.1, seg=4):
    """壁（side の面、位置 p）から張り出す布の縞の庇。1 つのメッシュで、縞ごとに材質を替える（箱を並べると縁が同じ面で重なる）。
    a0〜a1 を n 本の縞に割る（m_a・m_b を交互。両端は m_a）。上端は壁の z_top、前の縁は出 depth・drop m 下。
    布の波: 縞ごとに斜面が bulge m ふくらむ（縞の中ほどが高い。滑らかな陰影で、縞ごとに明るい側と暗い側ができる）。
    前の垂れ（valance m）の下端は、縞ごとに scallop m の弧に切る。両端は縞の色 m_a の三角の袖でふさぐ。"""
    sgn = 1 if side in ("+y", "+x") else -1

    def W(a, d, z):
        """面に沿った a・壁から外への d・高さ z をゲームの座標に"""
        if side in ("+y", "-y"):
            return G(a, p + sgn * d, z)
        return G(p + sgn * d, a, z)

    # 斜面の法線（上外向き。壁から外へ d、下へ drop の斜面）
    ln = math.hypot(depth, drop)
    nd, nz = drop / ln, depth / ln
    sw = (a1 - a0) / n
    verts, faces, fmat, smooth = [], [], [], []
    rows = 4                                  # 斜面を壁 → 前で割る数（ふくらみを前後でも滑らかに）
    for i in range(n):
        mi = 0 if i % 2 == 0 else 1
        cols = []
        for k in range(seg + 1):
            t = k / seg
            a = a0 + sw * (i + t)
            h = bulge * math.sin(math.pi * t)     # 縞の中ほどがふくらむ
            col = []
            for r in range(rows + 1):
                s = r / rows
                hh = h * (0.35 + 0.65 * math.sin(math.pi * min(1.0, s * 1.15 + 0.05)))   # 壁際は浅く
                d = depth * s + nd * hh
                z = z_top - drop * s + nz * hh
                col.append(len(verts))
                verts.append(W(a, d, z))
            cols.append(col)
        for k in range(seg):
            for r in range(rows):
                faces.append((cols[k][r], cols[k + 1][r], cols[k + 1][r + 1], cols[k][r + 1]))
                fmat.append(mi)
                smooth.append(True)
        # 前の垂れ: 斜面の前の縁から下へ。下端は縞ごとの弧
        zf = z_top - drop
        top, bot = [], []
        for k in range(seg + 1):
            t = k / seg
            a = a0 + sw * (i + t)
            top.append(len(verts))
            verts.append(W(a, depth + 0.005, zf + 0.01))
            bot.append(len(verts))
            verts.append(W(a, depth + 0.005, zf - valance - scallop * math.sin(math.pi * t)))
        for k in range(seg):
            faces.append((top[k], top[k + 1], bot[k + 1], bot[k]))
            fmat.append(mi)
            smooth.append(False)
    # 両端の袖（三角に、垂れの高さの帯を足した形）。縞の端から 0.01m 内側
    zf = z_top - drop
    for a in (a0 + 0.01, a1 - 0.01):
        base = len(verts)
        for d, z in ((0.0, z_top), (depth, zf), (depth, zf - valance), (0.0, zf - valance)):
            verts.append(W(a, d, z))
        faces.append((base, base + 1, base + 2, base + 3))
        fmat.append(0)
        smooth.append(False)
    o = mesh_obj("awning", verts, faces, m_a, P)
    o.data.materials.append(m_b)
    for poly, mi, sm in zip(o.data.polygons, fmat, smooth):
        poly.material_index = mi
        poly.use_smooth = sm
    return o


# ---------- 店先のガラス ----------
def storefront(P, side, p, a0, a1, z0, z1, frame, glasses, kick, panes, doors=(), goods=None, seed=0, kick_h=0.3):
    """店先のガラス（ショーウィンドウ）。a0〜a1・z0〜z1 の開口に、下の腰（kick、高さ kick_h）・方立で panes 枚に割ったガラス・
    上の無目（0.15m）。doors: (中心, 幅, 高さ)。戸の所は腰を切り、ガラスの両開きの戸（框 0.12m・中央の召し合わせ）にする。
    goods: 材質の並び。ガラスの枠ごとに、種で選んだ商品の塊（0.6〜1.0×0.45〜0.7m。3px 以上）をガラスの前面の 0.01m 前に置く。
    ガラスは glasses から枠ごとに選ぶ（下 62% を濃く、上を空の映りで明るく。glasses の要素は (下, 上)）。"""
    rnd = random.Random(seed)
    fw = 0.12
    zg0 = z0 + kick_h

    def in_door(a):
        return any(abs(a - c) < w / 2 + fw for c, w, _ in doors)

    # 腰（戸の所は切る）
    cuts = sorted((c - w / 2 - fw, c + w / 2 + fw) for c, w, _ in doors)
    s = a0
    for c0, c1 in cuts + [(a1, a1)]:
        if c0 > s + 0.01:
            wbox(P, side, p, s, c0, -0.04, 0.06, z0, zg0, kick, name="kick")
        s = max(s, c1)
    # 上の無目と、両端の縦の枠
    wbox(P, side, p, a0 - fw, a1 + fw, -0.04, 0.08, z1, z1 + 0.15, frame, name="head")
    wbox(P, side, p, a0 - fw, a0, -0.04, 0.08, z0, z1, frame, name="jamb")
    wbox(P, side, p, a1, a1 + fw, -0.04, 0.08, z0, z1, frame, name="jamb")
    # ガラスの枠（方立の間）
    pw = (a1 - a0) / panes
    for k in range(panes):
        c0, c1 = a0 + k * pw, a0 + (k + 1) * pw
        cm = (c0 + c1) / 2
        g_lo, g_hi = glasses[rnd.randrange(len(glasses))]
        if in_door(cm):
            continue
        wbox(P, side, p, c0, c1, -0.1, 0.01, zg0, zg0 + (z1 - zg0) * 0.62, g_lo, name="sglass")
        wbox(P, side, p, c0, c1, -0.1, 0.01, zg0 + (z1 - zg0) * 0.62, z1, g_hi, name="sglass")
        if goods:
            # 商品の塊: 枠の幅に 1〜2 個。腰の上に並べる
            nb = 1 if pw < 1.6 else 2
            for j in range(nb):
                if rnd.random() < 0.25:
                    continue
                gw = rnd.uniform(0.6, min(1.0, pw / nb - 0.2))
                gh = rnd.uniform(0.45, 0.7)
                gc = c0 + pw * (j + 0.5) / nb + rnd.uniform(-0.1, 0.1)
                wbox(P, side, p, gc - gw / 2, gc + gw / 2, 0.011, 0.02, zg0 + 0.05, zg0 + 0.05 + gh,
                     goods[rnd.randrange(len(goods))], name="goods")
        if k > 0 and not any(abs(c0 - c) < w / 2 + fw + 0.15 for c, w, _ in doors):   # 戸の枠の脇には方立を置かない
            wbox(P, side, p, c0 - 0.05, c0 + 0.05, -0.04, 0.06, zg0, z1, frame, name="mull")
    # 戸: 枠・2 枚のガラスの戸（框はガラスより 0.03m 前）・中央の召し合わせ
    for c, w, h in doors:
        g_lo, g_hi = glasses[0]
        wbox(P, side, p, c - w / 2 - fw, c - w / 2, -0.04, 0.08, z0, z1, frame, name="dj")
        wbox(P, side, p, c + w / 2, c + w / 2 + fw, -0.04, 0.08, z0, z1, frame, name="dj")
        wbox(P, side, p, c - w / 2, c + w / 2, -0.04, 0.08, z0 + h, z0 + h + fw, frame, name="dh")
        wbox(P, side, p, c - w / 2, c + w / 2, -0.1, 0.01, z0 + 0.1, z0 + h, g_lo, name="dglass")
        if z0 + h + fw < z1:
            wbox(P, side, p, c - w / 2, c + w / 2, -0.1, 0.01, z0 + h + fw, z1, g_hi, name="dtran")
        wbox(P, side, p, c - w / 2, c + w / 2, -0.04, 0.05, z0, z0 + 0.1, frame, name="dsill")
        wbox(P, side, p, c - 0.06, c + 0.06, -0.04, 0.05, z0 + 0.1, z0 + h, frame, name="dmeet")
        for e in (c - w / 2, c + w / 2 - 0.1):
            wbox(P, side, p, e, e + 0.1, -0.04, 0.04, z0 + 0.1, z0 + h, frame, name="dstile")


# ---------- 看板 ----------
def sign_board(P, side, p, a0, a1, z0, z1, base, band, out=0.15, inset=(0.5, 0.25)):
    """壁に付けた看板の板（明るい地 base、厚さ out）と、前面の濃い帯 band（字は省く。左右 inset[0]・上下 inset[1] 内側、0.03m 前）。"""
    wbox(P, side, p, a0, a1, -0.02, out, z0, z1, base, name="sign")
    wbox(P, side, p, a0 + inset[0], a1 - inset[0], out, out + 0.03, z0 + inset[1], z1 - inset[1], band, name="signband")


# ---------- 窓 ----------
def window_alu(P, side, p, a, z, w, h, frame, g_lo, g_hi, sill, blind=None, blind_h=0.5):
    """アルミの窓（雑居ビル）。枠 0.12m・中央の方立 0.1m（2 枚の引き違い）・ガラスは 2 段（下 62% を濃く、上を空の映りで）。
    blind: ブラインドの材質。上から blind_h の割合を明るい灰に（ガラスの前面の 0.01m 前）。sill: 明るい水切り（0.07m・0.14m 出）。"""
    fw = 0.12
    wbox(P, side, p, a - w / 2, a + w / 2, -0.1, 0.01, z, z + h * 0.62, g_lo, name="glass")
    wbox(P, side, p, a - w / 2, a + w / 2, -0.1, 0.01, z + h * 0.62, z + h, g_hi, name="glass")
    if blind is not None:
        wbox(P, side, p, a - w / 2, a + w / 2, -0.1, 0.02, z + h * (1 - blind_h), z + h, blind, name="blind")
    wbox(P, side, p, a - w / 2 - fw, a - w / 2, -0.04, 0.08, z - fw, z + h + fw, frame, name="frame")
    wbox(P, side, p, a + w / 2, a + w / 2 + fw, -0.04, 0.08, z - fw, z + h + fw, frame, name="frame")
    wbox(P, side, p, a - w / 2, a + w / 2, -0.04, 0.08, z - fw, z, frame, name="frame")
    wbox(P, side, p, a - w / 2, a + w / 2, -0.04, 0.08, z + h, z + h + fw, frame, name="frame")
    wbox(P, side, p, a - 0.05, a + 0.05, -0.05, 0.06, z, z + h, frame, name="mull")
    wbox(P, side, p, a - w / 2 - 0.14, a + w / 2 + 0.14, -0.02, 0.14, z - fw - 0.07, z - fw + 0.01, sill, name="sill")


# ---------- 屋上の縁・縦樋 ----------
def parapet_ring(P, x0, x1, y0, y1, z0, z1, t, out, wall_m, cap_m, cap_h=0.08, cap_out=0.06):
    """屋上の縁（パラペット）を 4 枚の壁で（角で箱を重ねない）。外面は壁の外 out m、厚さ t、z0〜z1 − cap_h。
    上に笠木（cap_h、外へ cap_out 出す。4 枚、角は重ねない）。笠木の外形の矩形の並びを返す（雪を載せるため）。"""
    X0, X1, Y0, Y1 = x0 - out, x1 + out, y0 - out, y1 + out
    zc = z1 - cap_h
    walls = ((X0, X1, Y0, Y0 + t), (X0, X1, Y1 - t, Y1), (X0, X0 + t, Y0 + t, Y1 - t), (X1 - t, X1, Y0 + t, Y1 - t))
    for (ax0, ax1, ay0, ay1) in walls:
        box("parapet", ax0, ax1, ay0, ay1, z0, zc, wall_m, parent=P)
    c = cap_out
    caps = ((X0 - c, X1 + c, Y0 - c, Y0 + t), (X0 - c, X1 + c, Y1 - t, Y1 + c),
            (X0 - c, X0 + t, Y0 + t, Y1 - t), (X1 - t, X1 + c, Y0 + t, Y1 - t))
    for (ax0, ax1, ay0, ay1) in caps:
        box("coping", ax0, ax1, ay0, ay1, zc, z1, cap_m, parent=P)
    return caps


def wall_pipe(P, side, p, a, z0, z1, m):
    """屋上の縁の排水口から下りる縦樋（0.14m 角に誇張）。壁から 0.03〜0.17m、上に受け口（0.3m 角・0.3m）"""
    wbox(P, side, p, a - 0.07, a + 0.07, 0.03, 0.17, z0, z1, m, name="dsp")
    wbox(P, side, p, a - 0.15, a + 0.15, 0.02, 0.3, z1, z1 + 0.3, m, name="dsphead")


def roof_unit(P, x, y, z, m_body, m_fan, flat):
    """屋上の室外機（1.0×0.8×0.75m）。上に暗いファンの口。flat: ファンの円柱を足す並び（flat_shade_caps に渡す）"""
    box("ru", x - 0.5, x + 0.5, y - 0.4, y + 0.4, z, z + 0.75, m_body, parent=P)
    flat.append(cyl("rufan", x, y, z + 0.765, 0.32, 0.03, "z", m_fan, verts=16, parent=P))


def roof_snow(P, x0, x1, y0, y1, out, t, zr, caps, z_cap, snow_roof, snow, units=(), z_unit=None, m_fan=None):
    """平らな屋根の雪: 屋上の面（縁の内側に 0.02m 食い込ませる）に 0.22m、笠木の上（z_cap）に 0.08m、
    室外機（units の (x, y)、上面 z_unit）の上に 0.1m。室外機のファンの口は暗い円として雪の上に残す（オフィスと同じ）。"""
    X0, X1, Y0, Y1 = x0 - out + t - 0.02, x1 + out - t + 0.02, y0 - out + t - 0.02, y1 + out - t + 0.02
    box("snowRoof", X0, X1, Y0, Y1, zr - 0.02, zr + 0.22, snow_roof, parent=P)
    for (ax0, ax1, ay0, ay1) in caps:
        snow_cap("snowCap", P, ax0, ax1, ay0, ay1, z_cap, 0.08, snow, inset=0.02, bevel=0.03)
    flat = []
    for (x, y) in units:
        snow_cap("snowUnit", P, x - 0.5, x + 0.5, y - 0.4, y + 0.4, z_unit, 0.10, snow, inset=0.04)
        flat.append(cyl("snowUnitFan", x, y, z_unit + 0.115, 0.27, 0.03, "z", m_fan, verts=16, parent=P))
    flat_shade_caps(flat)
