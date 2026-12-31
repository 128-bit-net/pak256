"""Blender で描く貨車（石炭・長物・混載）と郵便車のモデルが共有する部品（#762）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る。モデルは `from wagon_parts import ...`）。
標準軌（objects/vehicle/rail/）・広軌（wide/）・狭軌（narrow/）の貨車が使う。座標はモデルの座標（親のローカル。m。拡大前）:
x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。親の拡大は (1, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)（機関車・客車と同じ）。
形を変えると、読み込む車両の絵が全部変わる（直したら `tools/redraw_check.py --blender`）。

外接枠は今の Pillow の箱の絵（draw_trains.py・draw_wide.py・draw_narrow.py の boxes_rows と dims）と ±2px に収める
（tools/test_vehicle_rail.py の check_sheet）。そのため:
- 車体の全幅の物は床の下面（floor_m）より下に出さない。床より下の物（台車・軸箱・下回り）は台車の箱（前から 1.5 単位・
  長さ − 3 単位・幅 bogie_width_m）の中に置く。車輪の下端は地面（z = 0）。
- 積み荷の色と形は道路のトラック（tools/blender/road_vehicle_parts.py）と同じ材質・同じ部品（丸太の俵積み・石炭の山）にそろえる。
灯りは光らせない（docs/art-style.md の 1.3）。会社の色1 は、貨車の側板だけ（石炭車は壁の外の面と戸、平らな貨車は側板・妻板とその縁。#819）。
柱・側ばり・補強・台車は暗い決まった色で、軸箱だけ明るくする（会社の色の塊に見えないように。#1012）。
"""
import bulk_loads
import gap
from common import FACE_STEPS, box, cyl, mat, pivot, player_paint
from road_vehicle_parts import lin, log_pile
from vehicle_parts import hull, side_y

import food_boxes
import vehicles as V

BOGIE_FRONT = -1.5 * V.M_PER_UNIT   # 台車の箱の前の端（外接の決まり。前から 1.5 単位）


def parse(variant):
    """変種 "<行>_<向き>" か "<向き>" を (行, 向き) にする。"""
    if "_" in variant:
        row, d = variant.rsplit("_", 1)
        return row, d
    return "", variant


def place(name, direction):
    """親の空オブジェクト。線路の中心の基準点に前の端を置き、V.HEADING に前を向け、幅と高さを線路の車両の倍率で拡げる。"""
    heading = V.HEADING[direction]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot(name, (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    return P


def length_m(real_length_m):
    """描く長さ（length の単位 × 1.65m。連結のすき間を出さない長さ）"""
    return V.length_units(real_length_m) * V.M_PER_UNIT


def gear_materials(prefix):
    """下回り（台枠・台車・車輪・連結器）の材質。色は機関車・客車の下回りと同じ値"""
    return {
        "frame": mat(prefix + "_frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08)),
        "dark": mat(prefix + "_dark", (0.02, 0.02, 0.022), rough=0.7),
        "beam": mat(prefix + "_beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06)),
        "bogie": mat(prefix + "_bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1)),
        "steel": mat(prefix + "_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05)),
        "glass": mat(prefix + "_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25),
    }


def wheelset(P, m, tag, x, wheel_y, r, t=0.13):
    """1 軸の車輪 2 つ（鋼の輪 + 暗いハブ）。下端は地面"""
    for s in (-1, 1):
        cyl(f"wh{tag}{s}", x, s * wheel_y, r, r, t, "y", m["steel"], verts=24, parent=P)
        cyl(f"whh{tag}{s}", x, s * (wheel_y + t / 2 + 0.01), r, r * 0.55, 0.03, "y", m["dark"], verts=16, parent=P)


def bogie(P, m, tag, xc, half_wb, wheel_y, r, hw, z_top):
    """2 軸台車 1 つ（貨車の菱形の台車）: 暗い側枠（車輪の外、半幅 hw まで）・軸箱 2 つ・真ん中のばね箱・車輪 2 軸・
    車輪の間の暗い枕ばり（z_top まで。下の地面が車体の下から透けて浮いて見えないように）"""
    for s in (-1, 1):
        y0, y1 = side_y(s, hw, -0.11, 0.0)
        box(f"bsf{tag}{s}", xc - half_wb - 0.42, xc + half_wb + 0.42, y0, y1, r * 0.85, r * 0.85 + 0.2, m["bogie"], bevel=0.03, parent=P)
        # 菱形の下の弦（軸箱から真ん中のばね箱の下へ）
        y0, y1 = side_y(s, hw, -0.11, -0.012)   # 外面は側枠より 1.2cm 内（同じ平面で重ねない。#799）
        box(f"bsl{tag}{s}", xc - half_wb, xc + half_wb, y0, y1, r * 0.55, r * 0.55 + 0.1, m["bogie"], parent=P)
        for k in (-half_wb, half_wb):
            y0, y1 = side_y(s, hw, -0.13, -0.024)
            box(f"bab{tag}{s}{k}", xc + k - 0.17, xc + k + 0.17, y0, y1, r - 0.2, r + 0.17, m.get("axle", m["bogie"]), bevel=0.03, parent=P)
        y0, y1 = side_y(s, hw, -0.13, -0.036)
        box(f"bsp{tag}{s}", xc - 0.3, xc + 0.3, y0, y1, r * 0.55, z_top - 0.02, m["bogie"], bevel=0.03, parent=P)
    box(f"bbol{tag}", xc - 0.35, xc + 0.35, -hw + 0.12, hw - 0.12, r * 0.9, z_top, m["frame"], parent=P)
    for k in (-half_wb, half_wb):
        wheelset(P, m, f"{tag}{k}", xc + k, wheel_y, r)


def bogies(P, m, L, half_wb, wheel_y, r, hw, z_top):
    """前後対称の 2 軸台車 2 つ。前の軸は台車の箱の前の端から 0.1m 内（外接の下の端を台車の箱の角にそろえる）"""
    c = BOGIE_FRONT - 0.1 - half_wb
    for i, xc in enumerate((c, -L - c)):
        bogie(P, m, i, xc, half_wb, wheel_y, r, hw, z_top)
    return c, -L - c


def two_axle(P, m, L, wheel_y, r, hw, z_top):
    """2 軸貨車の走り装置: 車輪 2 軸（台車の箱の両端の 0.1m 内）・軸箱守（W 形の板。車輪の外、半幅 hw まで）と軸箱・
    重ね板ばね。軸の間は暗い下回り（ブレーキの装置。地面が透けないように）"""
    xa = BOGIE_FRONT - 0.1
    axles = (xa, -L - xa)
    for k, x in enumerate(axles):
        wheelset(P, m, k, x, wheel_y, r)
        for s in (-1, 1):
            y0, y1 = side_y(s, hw, -0.1, 0.0)
            box(f"wiron{k}{s}", x - 0.42, x + 0.42, y0, y1, r + 0.12, z_top, m["frame"], parent=P)
            y0, y1 = side_y(s, hw, -0.14, -0.012)   # 軸箱守の外面より 1.2cm 内（同じ平面で重ねない。#799）
            box(f"axbox{k}{s}", x - 0.16, x + 0.16, y0, y1, r - 0.18, r + 0.16, m.get("axle", m["bogie"]), bevel=0.03, parent=P)
            y0, y1 = side_y(s, hw, -0.12, -0.02)
            box(f"spring{k}{s}", x - 0.6, x + 0.6, y0, y1, r + 0.18, r + 0.3, m["bogie"], bevel=0.02, parent=P)
    # 軸の間の下回りは軸箱守の内まで広げる（車輪の内に寄せると、車体の下に隠れて地面が透けた。狭軌の 2 軸で見た）
    under(P, m, axles[0] - r - 0.12, axles[1] + r + 0.12, hw - 0.12, r * 0.7, z_top)
    return axles


def under(P, m, x0, x1, hw, z0, z1):
    """台車の間の暗い下回り（x0 > x1）: ブレーキ筒・空気溜め・中ばりの影。地面が床の下から透けて車体が浮いて見えないようにふさぐ"""
    if x0 - x1 > 0.1:
        box(f"under{x0:.2f}", x1, x0, -hw, hw, z0, z1, m["frame"], parent=P)


def ends(P, m, L, hw, z0, z1, xe=0.0):
    """両端の端ばり（緩衝梁）と連結器の頭。車両の端（xe 内）から外へ出さない"""
    for tag, (a, b) in (("f", (-0.3 - xe, -xe)), ("r", (-L + xe, -L + 0.3 + xe))):
        ca, cb = (b - 0.1, b) if tag == "f" else (a, a + 0.1)
        # 緩衝梁の外の端は連結器の頭より 2cm 内（同じ平面で重ねない。#799）
        bb, ba = (b - 0.02, a) if tag == "f" else (b, a + 0.02)
        box(f"beam{tag}", ba, bb, -hw, hw, z0, z1, m["beam"], bevel=0.03, parent=P)
        box(f"cph{tag}", ca, cb, -0.26, 0.26, z0 + 0.02, z0 + 0.18, m["dark"], bevel=0.01, parent=P)


def fish_belly(P, m, x0, x1, hw, z_low, z_top):
    """台車の間の魚腹形の側ばり（x0 > x1。両側の板、下の縁が真ん中で z_low まで下がる）と、間の暗い下回り（ブレーキ筒・空気溜め）。
    側ばりは台車の箱の幅（hw）の内に置く（外接の下の端を変えない）。台車の間の床の下から地面が透け、車体が浮いて見えないようにふさぐ"""
    if x0 - x1 < 0.5:
        return
    k = min(1.5, (x0 - x1) * 0.25)   # 両端の斜めの長さ
    zb = z_top - 0.18
    for s in (-1, 1):
        y0, y1 = side_y(s, hw, -0.06, 0.0)
        pts = [(x, y, z) for y in (y0, y1) for (x, z) in ((x0, z_top), (x1, z_top), (x0, zb), (x1, zb),
                                                          (x0 - k, z_low), (x1 + k, z_low))]
        hull(f"fish{s}", pts, m["frame"], P)
    box("brakecyl", x0 - k - 0.2, x1 + k + 0.2, -hw + 0.25, hw - 0.25, z_low + 0.12, z_top, m["dark"], parent=P)


# ---- 低い側板と四隅の柱の平らな貨車（長物用・混載用）----

def flat_materials(prefix, deck_rgb):
    """板の床・側板（今の絵の DECK の色。道路のトラックの荷台と同じ作り）と、暗い鋼の側ばり・柱。
    side（側板・妻板の外の面）と rim（その上の縁）だけが会社の色になる（finish_flat）。内の面（inner）は板の色、
    台車は、灰のままだと道床の砂利に紛れてぼやけるので、側枠と車輪を暗くし、軸箱（axle）だけを明るくして形を見せる（#1012）"""
    return {
        "deck": mat(prefix + "_deck", lin(deck_rgb, 1.2), rough=0.8, noise=(5.0, 0.12), bump=(30, 0.15)),
        "side": mat(prefix + "_side", lin(deck_rgb, 0.78), rough=0.8, noise=(5.0, 0.12), bump=(30, 0.12)),
        "rim": mat(prefix + "_rim", lin(deck_rgb, 0.78), rough=0.8),
        "inner": mat(prefix + "_inner", lin((96, 82, 66), 1.0), rough=0.85, noise=(5.0, 0.12)),
        **dark_gear(prefix),
    }


def dark_gear(prefix):
    """貨車の暗い柱・側ばり（sill）と、暗い側枠・車輪に明るい軸箱（axle）の走り装置の材質（#1012。石炭車・平らな貨車）"""
    return {
        "sill": mat(prefix + "_sill", lin((62, 60, 60), 1.0), rough=0.65, noise=(4.0, 0.08)),
        "bogie": mat(prefix + "_bogie_dark", (0.035, 0.035, 0.038), rough=0.7),
        "steel": mat(prefix + "_steel_dark", (0.10, 0.10, 0.105), rough=0.6, metal=0.3),
        "axle": mat(prefix + "_axle_light", (0.50, 0.50, 0.51), rough=0.6),
    }


def flat_wagon(P, m, L, hw, z_floor, slab, rail_h, top, post=0.3, stanchions=(), joints=()):
    """平らな板の床（z_floor〜z_floor + slab）に、低い側板（床の上 rail_h。前後の端にも回す）と四隅の柱（top まで）。
    柱は今の絵の柱（前後 0.04・横 0.08 の割合）より細い 0.3m 角（約 2px。1px 未満にしない。art-style 1.3）。
    stanchions は側板の途中に立てる杭の x の並び（長物用。柱と同じ太さで低い）。
    joints は側板を区切る短い柱の x の並び（混載用。側板の縁と同じ高さ。#1012）。"""
    zt = z_floor + slab
    # 側ばり（暗い鋼。全幅・床の下面から）と板の床
    for s in (-1, 1):
        y0, y1 = side_y(s, hw - 0.02, -0.06, 0.0)   # 外面は柱（hw）・側板（hw - 0.01）より 2cm・1cm 内、端は柱の端より 1cm 内（同じ平面で重ねない。#799）
        box(f"sill{s}", -L + 0.01, -0.01, y0, y1, z_floor, zt, m["sill"], parent=P)
    for tag, (a, b) in (("f", (-0.08, -0.01)), ("r", (-L + 0.01, -L + 0.08))):
        box(f"hs{tag}", a, b, -hw + 0.08, hw - 0.08, z_floor, zt, m["sill"], parent=P)
    box("deck", -L + 0.08, -0.08, -hw + 0.08, hw - 0.08, z_floor + 0.03, zt, m["deck"], parent=P)
    # 低い側板（外面は車体の幅 hw の 0.01 内。柱は外面 hw）と前後の妻板
    e = hw - 0.01
    for s in (-1, 1):
        y0, y1 = side_y(s, e, -0.03, 0.0)
        box(f"rail{s}", -L + post, -post, y0, y1, zt - 0.02, zt + rail_h - 0.02, m["side"], parent=P)   # 上は縁（railtop）の下に隠れる（同じ平面で重ねない。#799）
        y0, y1 = side_y(s, e, -0.06, -0.03)
        box(f"railin{s}", -L + post, -post, y0, y1, zt - 0.02, zt + rail_h - 0.03, m["inner"], parent=P)   # 内の面は板の色
        y0, y1 = side_y(s, e, -0.13, 0.012)   # 奥の側の縁が切れ切れの点にならない太さ（約 1px。#1012）
        box(f"railtop{s}", -L + post - 0.01, -post + 0.01, y0, y1, zt + rail_h - 0.11, zt + rail_h, m["rim"], bevel=0.015, parent=P)
        for x in joints:
            y0, y1 = side_y(s, hw, -0.05, 0.014)   # 縁（hw + 0.002）より外へ出し、縁まで区切る
            box(f"joint{x:.2f}{s}", x - 0.14, x + 0.14, y0, y1, z_floor + 0.01, zt + rail_h - 0.01, m["sill"], parent=P)
    for tag, (a, b) in (("f", (-0.07, -0.02)), ("r", (-L + 0.02, -L + 0.07))):   # 前後の梁（hs）の端より 1cm 内（同じ平面で重ねない。#799）
        mid = (a + b) / 2
        (oa, ob), (ia, ib) = ((mid, b), (a, mid)) if tag == "f" else ((a, mid), (mid, b))
        box(f"endb{tag}", oa, ob, -e + post, e - post, zt - 0.02, zt + rail_h, m["side"], parent=P)
        box(f"endin{tag}", ia, ib, -e + post, e - post, zt - 0.02, zt + rail_h - 0.01, m["inner"], parent=P)
    # 四隅の柱（全高）と、側板の途中の杭
    for x0, x1 in ((-post, 0.0), (-L, -L + post)):
        for s in (-1, 1):
            y0, y1 = side_y(s, hw, -post * 0.8, 0.0)
            box(f"post{x0:.2f}{s}", x0, x1, y0, y1, z_floor, top, m["sill"], parent=P)
    for x in stanchions:
        for s in (-1, 1):
            y0, y1 = side_y(s, hw - 0.03, -0.16, 0.0)   # 外面は柱より 3cm 内（同じ平面で重ねない。#799）
            box(f"stan{x:.2f}{s}", x - 0.1, x + 0.1, y0, y1, z_floor, top - 0.35, m["sill"], parent=P)


def finish_flat(P, m, L):
    """平らな貨車（長物用・混載用）の連結のすき間 2px（車体を前後で縮める）と会社の色1（#819）。積み荷を置く前に呼ぶ。
    会社の色は側板・妻板の外の面（side）と上の縁（rim）だけ。側ばり・柱・杭（sill）は暗い決まった色、床の板（deck）は茶のまま（#1012）。
    縁の上の面は幅 1px に満たず、上の段（6）だと斜めの向きで明るい点の並びになるので、側面と同じ段にする"""
    gap.trim_ends(P, L)
    player_paint(P, {m["side"]: 0})
    player_paint(P, {m["rim"]: 0}, steps=dict(FACE_STEPS, top=FACE_STEPS["side"]))


# ---- 積み荷（道路のトラックと同じ材質・同じ形）----

def load_materials(prefix):
    """積み荷の材質（tools/blender/road_vehicle_parts.py を使う道路の長物用・混載用のトラックと同じ値）"""
    return {
        "bark": mat(prefix + "_bark", lin((92, 62, 38), 1.25), rough=0.9, noise=(12.0, 0.3), bump=(45, 0.6)),
        "cut": mat(prefix + "_cut", lin((214, 176, 120), 1.05), rough=0.8, noise=(20.0, 0.12)),
        "plank": mat(prefix + "_plank", lin((216, 182, 116), 1.08), rough=0.75, noise=(6.0, 0.08), bump=(80, 0.08)),
        "dunnage": mat(prefix + "_dunnage", lin((80, 62, 44), 1.0), rough=0.85),
        "strap": mat(prefix + "_strap", (0.035, 0.035, 0.038), rough=0.6),
        "wood": mat(prefix + "_wood", lin((176, 130, 80), 1.15), rough=0.45, spec=0.5, noise=(8.0, 0.08), bump=(60, 0.05)),
        "wood_dk": mat(prefix + "_wood_dk", lin((130, 92, 54), 1.15), rough=0.45, spec=0.5, noise=(8.0, 0.08)),
        "cloth": mat(prefix + "_cloth", lin((96, 132, 100), 1.2), rough=0.95, noise=(10.0, 0.08), bump=(90, 0.2)),
        "crate": mat(prefix + "_crate", lin((178, 100, 84), 1.15), rough=0.7, noise=(6.0, 0.1), bump=(50, 0.08)),
        "crate_dk": mat(prefix + "_crate_dk", lin((128, 70, 58), 1.1), rough=0.7),
    }


def logs(P, m, x0, x1, z0, layers, d):
    """丸太の俵積み（道路の長物用のトラックと同じ log_pile）。x0 > x1"""
    log_pile(P, m, m["bark"], m["cut"], x0, x1, z0, layers, d=d)


def planks(P, m, x0, x1, hw, z0, z1, bundles=2, layers=2):
    """板の束（道路の長物用のトラックと同じ作り）: 前後 bundles 束 × layers 段。束の下に暗い敷き木、束ごとに 2 本の締め金"""
    step = (x0 - x1) / bundles
    zs = [z0 + 0.08 + (z1 - z0 - 0.08) * i / layers for i in range(layers + 1)]
    for t in range(layers):
        za, zb = zs[t] + (0.08 if t else 0.0), zs[t + 1]
        for b in range(bundles):
            bx0, bx1 = x0 - b * step - 0.04, x0 - (b + 1) * step + 0.04
            box(f"bundle{t}{b}", bx1, bx0, -hw, hw, za, zb, m["plank"], bevel=0.015, parent=P)
            for xs in (bx0 - min(0.45, step * 0.2), bx1 + min(0.45, step * 0.2)):
                box(f"dun{t}{b}{xs:.2f}", xs - 0.09, xs + 0.09, -hw - 0.02, hw + 0.02, za - 0.08, za, m["dunnage"], parent=P)
                box(f"strap{t}{b}{xs:.2f}", xs - 0.06, xs + 0.06, -hw - 0.012, hw + 0.012, za + 0.02, zb + 0.012, m["strap"], parent=P)


def furniture(P, m, L, z0, spans):
    """家具の 3 つ（今の絵の 3 つの箱と同じ位置・高さ・色。道路の混載用のトラックと同じ作り）。
    spans は前から (前の割合, 後の割合, 半幅 m, 高さ m（床の上）) を 3 つ: 衣装だんす・長椅子・木箱 2 段"""
    (wa, wb, whw, wh), (sa, sb, shw, sh), (ca, cb, chw, ch) = spans
    # 衣装だんす: 本体・上の飾りの縁・台輪・両側面の扉の板 2 枚
    x0, x1, top = -wa * L, -wb * L, z0 + wh
    box("wardrobe", x1, x0, -whw, whw, z0, top - 0.1, m["wood"], bevel=0.02, parent=P)
    # 上の飾りの縁は明るい木（上から見える面が今の絵の衣装だんすの色に見えるように。暗い木にすると上の面が茶に沈んだ）
    box("cornice", x1 - 0.03, x0 + 0.03, -whw, whw, top - 0.12, top, m["wood"], bevel=0.02, parent=P)
    box("plinth", x1 + 0.03, x0 - 0.03, -whw + 0.02, whw - 0.02, z0, z0 + 0.1, m["wood_dk"], parent=P)
    for s in (-1, 1):
        for k, (a, b) in enumerate(((x1 + 0.12, (x0 + x1) / 2 - 0.05), ((x0 + x1) / 2 + 0.05, x0 - 0.12))):
            y0, y1 = side_y(s, whw, -0.01, 0.02)
            box(f"wpanel{s}{k}", a, b, y0, y1, z0 + 0.2, top - 0.25, m["wood_dk"], bevel=0.01, parent=P)
    # 長椅子: 座面・左の側面の背もたれ・前後の肘掛け
    x0, x1, top = -sa * L, -sb * L, z0 + sh
    seat = z0 + sh * 0.55
    box("sofabase", x1 + 0.15, x0 - 0.15, -shw, shw, z0, seat, m["cloth"], bevel=0.08, seg=3, parent=P)
    box("sofaback", x1 + 0.15, x0 - 0.15, -shw, -shw + 0.4, seat - 0.15, top, m["cloth"], bevel=0.1, seg=3, parent=P)
    for k, (xa, xb) in enumerate(((x0 - 0.3, x0), (x1, x1 + 0.3))):
        box(f"sofaarm{k}", xa, xb, -shw, shw, z0, seat + 0.2, m["cloth"], bevel=0.1, seg=3, parent=P)
    # 木箱 2 段: 箱ごとに上下の縁の帯と前後の柱（暗い板）
    x0, x1, top = -ca * L, -cb * L, z0 + ch
    zm = (z0 + top) / 2
    for k, (za, zb) in enumerate(((z0, zm - 0.01), (zm + 0.01, top))):
        box(f"crate{k}", x1 + 0.03, x0 - 0.03, -chw + 0.03, chw - 0.03, za, zb, m["crate"], parent=P)
        for zz in (za + 0.02, zb - 0.12):
            box(f"crband{k}{zz:.2f}", x1, x0, -chw, chw, zz, zz + 0.1, m["crate_dk"], parent=P)
        for x in (x1, x0 - 0.1):
            box(f"crpost{k}{x:.2f}", x, x + 0.1, -chw + 0.01, chw - 0.01, za + 0.12, zb - 0.12, m["crate_dk"], parent=P)


# ---- 混載用の貨車（標準軌・広軌・狭軌で同じ形。大きさと家具の高さだけが違う）----

MIX_DECK = (94, 70, 48)      # 床の板の茶（長物車も同じ）。前の灰（104, 96, 88）は道床の砂利と同じ色で、空の貨車の床が抜けて見えた（#1012）
SLAB = 0.15                  # 床の厚み（draw_trains.py の _SLAB）
RAIL_H = 0.45                # 低い側板の高さ（draw_trains.py の _RAIL）


def running_gear(P, m, L, floor, gear):
    """床より下: gear = (車輪の半径, 車輪の横の位置, 台車の半幅, 2 軸台車の軸距の半分。None なら 2 軸貨車)"""
    r, wheel_y, hw, half_wb = gear
    if half_wb is None:
        two_axle(P, m, L, wheel_y, r, hw, floor)
    else:
        c0, c1 = bogies(P, m, L, half_wb, wheel_y, r, hw, floor)
        fish_belly(P, m, c0 - half_wb - r - 0.1, c1 + half_wb + r + 0.1, hw - 0.04, floor * 0.4, floor)
    ends(P, m, L, 0.5, floor - 0.12, floor + 0.02)   # 連結器の頭は床の下面のすぐ下（下に下げると端の下に黒い点が出た）


def build_mixed(variant, name, real_length_m, width_m, floor_m, top_m, gear, loads):
    """混載用の貨車 1 両（行 empty・Moebel・canned_food）。loads は家具の (前の割合, 後の割合, 半幅の割合, 床の上の高さ m) の 3 つ
    （今の絵の MIX_ROWS の箱と同じ。半幅の割合は車体の幅に掛ける）"""
    row, d = parse(variant)
    P = place(name, d)
    L = length_m(real_length_m)
    hw = width_m / 2
    m = gear_materials(name)
    m.update(flat_materials(name, MIX_DECK))
    m.update(load_materials(name))
    running_gear(P, m, L, floor_m, gear)
    flat_wagon(P, m, L, hw, floor_m, SLAB, RAIL_H, top_m, joints=tuple(-L * t for t in (0.27, 0.5, 0.73)))
    finish_flat(P, m, L)
    if row == "Moebel":
        furniture(P, m, L, floor_m + SLAB, [(a, b, f * width_m, h) for a, b, f, h in loads])
    elif row == "canned_food":   # 家具の 3 つの箱の範囲と、一番高い箱の高さ
        z0 = floor_m + SLAB
        food_boxes.stack(P, name, -loads[0][0] * L, -loads[-1][1] * L, min(max(f for _, _, f, _ in loads) * width_m, hw - 0.16), z0, z0 + max(h for *_, h in loads))
    return P


# ---- 上の開いた鋼の箱の 2 軸の石炭車（標準軌・狭軌。#762・#826）----

COAL_STEEL = (118, 124, 132)   # 今の絵の車体（draw_vehicles.py の BED の色）
COAL_INSIDE = (84, 88, 96)     # 今の絵の空の中の床
COAL_WALL = 0.07               # 壁の厚み


def coal_materials(prefix):
    """会社の色になるのは、壁の外の面（body）と下ろし戸（door。1 段下）だけ。上の縁・縦の補強・側ばりは暗い決まった色（rib・sill）、
    壁の内の面は中の床と同じ暗い鋼（inside）（#1012。平らな貨車と同じ考え）"""
    m = gear_materials(prefix)
    m.update(dark_gear(prefix))
    for k in ("body", "door"):
        m[k] = mat(f"{prefix}_{k}", lin(COAL_STEEL, 1.4), rough=0.5, metal=0.35, noise=(4.0, 0.05), grime=0.25, height=2.1, bump=(30, 0.04))
    m["rib"] = mat(prefix + "_rib", lin((98, 97, 99), 1.0), rough=0.65, noise=(4.0, 0.06))   # 石炭の黒・中の暗い床と分かれる暗さ
    m["inside"] = mat(prefix + "_inside", lin(COAL_INSIDE, 1.15), rough=0.8, noise=(6.0, 0.12), bump=(60, 0.1))
    return m


def coal_body(P, m, L, hw, z0, z1, sole, end_rib_y):
    """上の開いた鋼の箱（z0〜z1）: 床・4 枚の壁（外面 hw − 0.03）・縦の補強と上の縁（外面 hw）・側面の下ろし戸。
    sole は側ばりの高さ（z0 から）、end_rib_y は妻の縦の補強の横の位置（±）"""
    WALL = COAL_WALL
    e = hw - 0.03
    box("floor", -L + 0.04, -0.04, -e + 0.01, e - 0.01, z0, z0 + 0.15, m["body"], parent=P)   # 壁の外面・端より 1cm 内（同じ平面で重ねない。#799）
    # 側ばり（暗い鋼。壁の下の 0.22m。下の走り装置と一続きの暗い帯に見せ、車輪の上を区切る）
    for s in (-1, 1):
        y0, y1 = side_y(s, hw, -0.06, 0.0)
        box(f"sole{s}", -L + 0.02, -0.02, y0, y1, z0, z0 + sole, m["frame"], parent=P)
    box("inside", -L + WALL, -WALL, -e + WALL, e - WALL, z0 + 0.15, z0 + 0.25, m["inside"], parent=P)
    for s in (-1, 1):
        y0, y1 = side_y(s, e, -WALL / 2, 0.0)
        box(f"wall{s}", -L + 0.03, -0.03, y0, y1, z0, z1 - 0.08, m["body"], parent=P)
        y0, y1 = side_y(s, e, -WALL, -WALL / 2)
        box(f"wallin{s}", -L + 0.05, -0.05,y0, y1, z0 + 0.01, z1 - 0.09, m["inside"], parent=P)
        y0, y1 = side_y(s, e, -WALL - 0.05, 0.03)   # 奥の縁が点線にならない太さ（約 1px。#1012）
        box(f"rim{s}", -L + 0.01, -0.01, y0, y1, z1 - 0.13, z1, m["rib"], bevel=0.02, parent=P)
        # 縦の補強（両端に 2 本ずつ）と、真ん中の下ろし戸（板を少し浮かせ、両脇に補強の形の柱）
        for x in (-0.15, -1.3, -L + 1.3, -L + 0.15):
            y0, y1 = side_y(s, e, 0.0, 0.03)
            box(f"rib{s}{x:.2f}", x - 0.1, x + 0.1, y0, y1, z0 + sole, z1 - 0.13, m["rib"], parent=P)
        y0, y1 = side_y(s, e, 0.0, 0.015)
        dx = (-L / 2 - 0.85, -L / 2 + 0.85)
        box(f"door{s}", dx[0], dx[1], y0, y1, z0 + sole + 0.05, z1 - 0.18, m["door"], parent=P)
        for x in dx:
            y0, y1 = side_y(s, e, 0.0, 0.03)
            box(f"dpost{s}{x:.2f}", x - 0.09, x + 0.09, y0, y1, z0 + sole, z1 - 0.13, m["rib"], parent=P)
    for tag, (a, b) in (("f", (-WALL - 0.03, -0.03)), ("r", (-L + 0.03, -L + WALL + 0.03))):
        mid = (a + b) / 2
        (oa, ob), (ia, ib) = ((mid, b), (a, mid)) if tag == "f" else ((a, mid), (mid, b))
        box(f"endw{tag}", oa, ob, -e + WALL, e - WALL, z0, z1 - 0.08, m["body"], parent=P)
        box(f"endin{tag}", ia, ib, -e + WALL, e - WALL, z0 + 0.01, z1 - 0.09, m["inside"], parent=P)
        ra, rb = (a - 0.05, b + 0.01) if tag == "f" else (a - 0.01, b + 0.05)   # 側の縁の端（0.01）より 1cm 内、上も 1cm 低い（同じ平面で重ねない。#799）
        box(f"endrim{tag}", ra, rb, -e, e, z1 - 0.12, z1 - 0.01, m["rib"], bevel=0.02, parent=P)
        for y in (-end_rib_y, end_rib_y):
            xa, xb = (b, b + 0.02) if tag == "f" else (a - 0.02, a)
            box(f"endrib{tag}{y}", xa, xb, y - 0.08, y + 0.08, z0, z1 - 0.1, m["rib"], parent=P)


def build_coal(variant, name, prefix, real_length_m, width_m, floor_m, body_z, top_m, gear, sole, end_rib_y):
    """石炭車 1 両（行 empty と、bulk_loads.BULK の貨物の名前）。gear は running_gear と同じ並びで、2 軸だけ（4 つ目は None）。
    floor_m は辞書の床の下面（端ばりの下の端）、body_z は車体（側ばり）の下端、top_m は壁の上。prefix は材質の名前の頭"""
    row, d = parse(variant)
    P = place(name, d)
    L = length_m(real_length_m)
    hw = width_m / 2
    m = coal_materials(prefix)
    r, wheel_y, bogie_hw, _ = gear
    two_axle(P, m, L, wheel_y, r, bogie_hw, body_z)
    # 端ばりは全幅で、辞書の床の下面まで下ろす（斜めの向きの外接の下の端が、決まりの箱の床の角で決まる）
    ends(P, m, L, hw - 0.02, floor_m, body_z + 0.02, xe=0.02)
    coal_body(P, m, L, hw, body_z, top_m, sole, end_rib_y)
    # 連結のすき間 2px（車体を前後で縮める）と、会社の色1（壁の外の面。戸は 1 段下。#819・#1012）
    gap.trim_ends(P, L)
    player_paint(P, {m["body"]: 0, m["door"]: -1})
    if row != "empty":
        # 縮めた壁（前後 GAP_TRIM_M ずつ内側）の内に収める
        bulk_loads.heap(P, bulk_loads.bulk_mat(prefix, row), -0.12 - V.GAP_TRIM_M, -L + 0.12 + V.GAP_TRIM_M, hw - 0.14, top_m)
    return P
