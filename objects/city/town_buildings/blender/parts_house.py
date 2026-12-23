"""切妻の住宅（やや大きな戸建て・長屋）の Blender モデルが共有する部品: 切妻の屋根一式・屋根の雪・玄関・窓・染み・バルコニー。MIT License。

tools/blender/run.py がモデル（house_wide.py・row_house.py）を読むときに、同じフォルダのこのファイルを import する（bpy が要る）。
戸建て（house_small.py）で採った形（瓦の段 course4・鼻隠し・軒樋・縦樋・破風板・袖壁の付いた深い庇の玄関・窓ごとのカーテン・
窓の下の染み・補修跡・瓦の段と同じ 0.5m ごとの雪）を、寸法を引数にして写した。部品の下の形は parts.py（直さない）。
座標は「ゲームの座標」（x = 東、y = 南、z = 上。m）。切妻の棟は x の向き（棟が y の向きの建物は、親を 90° 回して作る）。
"""
import random

from common import box, cyl
from parts import (LIT_IN_A, LIT_IN_Z, decal_mat, light_inside, roof_courses, slab, slope, snow_courses, snow_edge, snow_mat, wbox,
                   window_cur)

# カーテンの掛け方（house_small.py と同じ並び）。窓ごとに、面・階・窓の整数の種で選ぶ
CURTAINS = ("left", "open", "both", "right", "both", "top", "left", "right")
SIDE_ID = {"+y": 1, "-y": 2, "+x": 3, "-x": 4}


def gable_roof(P, x0, x1, y0, y1, H, RH, OV, EAVE, PITCH, tile, butt, fas, gut, ds_x):
    """切妻の屋根一式（棟は x の向き）: 2 枚の板・瓦の段（形で。浮き 0.14m）・棟・鼻隠し・軒樋・縦樋・破風板。
    ds_x: 縦樋の x の位置（両方の軒の側に同じ位置で付ける。壁に沿わせ、上で軒樋へ横に渡す）。(ym, ze, zr) を返す。"""
    ym = (y0 + y1) / 2
    drop = EAVE * RH / ((y1 - y0) / 2)   # 軒の出の分だけ軒先が下がる
    ze = H - drop                        # 軒先の高さ（斜面の中心線）
    zr = H + RH + 0.06                   # 棟の高さ（斜面の中心線）
    slab("roofA", x0 - OV, x1 + OV, y0 - EAVE, ym, ze, zr, 0.14, tile, P)
    slab("roofB", x0 - OV, x1 + OV, ym, y1 + EAVE, zr, ze, 0.14, tile, P)
    roof_courses("crsA", P, x0 - OV, x1 + OV, y0 - EAVE, ze, ym, zr, 0.06, PITCH, 0.14, tile, butt, 0.1)
    roof_courses("crsB", P, x0 - OV, x1 + OV, y1 + EAVE, ze, ym, zr, 0.06, PITCH, 0.14, tile, butt, 0.1)
    box("ridge", x0 - OV, x1 + OV, ym - 0.2, ym + 0.2, H + RH - 0.02, H + RH + 0.24, tile, bevel=0.06, parent=P)
    for sgn, ye in ((-1, y0 - EAVE), (1, y1 + EAVE)):
        box("fascia", x0 - OV, x1 + OV, min(ye, ye - 0.06 * sgn), max(ye, ye - 0.06 * sgn), ze - 0.2, ze + 0.06, fas, parent=P)
        cyl("gut", (x0 + x1) / 2, ye + 0.1 * sgn, ze - 0.12, 0.12, x1 - x0 + 2 * OV, "x", gut, verts=12, parent=P)
        yw = y1 if sgn > 0 else y0
        for xd in ds_x:
            box("dsp", xd - 0.07, xd + 0.07, min(yw + 0.03 * sgn, yw + 0.17 * sgn), max(yw + 0.03 * sgn, yw + 0.17 * sgn),
                0.3, ze - 0.36, gut, parent=P)
            box("dsp2", xd - 0.07, xd + 0.07, min(ye + 0.1 * sgn, yw), max(ye + 0.1 * sgn, yw),
                ze - 0.5, ze - 0.36, gut, parent=P)
    for xe in (x0 - OV - 0.02, x1 + OV - 0.06):
        for (ya_, za_, yb_, zb_) in ((y0 - EAVE, ze, ym, zr), (ym, zr, y1 + EAVE, ze)):
            slab("verge", xe, xe + 0.08, ya_, yb_, za_ - 0.12, zb_ - 0.12, 0.3, fas, P)
    return ym, ze, zr


def roof_snow(P, x0, x1, y0, y1, OV, EAVE, PITCH, ym, ze, zr):
    """屋根の雪（house_small.py の add_snow と同じ作り）。瓦の段を覆う 0.5m ごとの塊・軒先の垂れ・棟の丸い塊。"""
    snow = snow_mat(P)
    nb, depth, lip = 0.05, 0.21, 0.04
    over = 0.10
    xs0, xs1 = x0 - OV + 0.02, x1 + OV - 0.02
    snow_courses("snowA", P, xs0, xs1, y0 - EAVE, ze, ym, zr, nb, depth, PITCH, lip, over, snow)
    snow_courses("snowB", P, xs0, xs1, y1 + EAVE, ze, ym, zr, nb, depth, PITCH, lip, over, snow)
    for name, ya in (("snowEaveA", y0 - EAVE), ("snowEaveB", y1 + EAVE)):
        _, uy, uz, ny, nz = slope(ya, ze, ym, zr)
        s, n = -over + 0.04, nb + 0.08
        snow_edge(name, P, xs0, xs1, ya + uy * s + ny * n, ze + uz * s + nz * n, 0.10, snow)
    box("snowRidge", xs0, xs1, ym - 0.32, ym + 0.32, zr - 0.1, zr + 0.42, snow, bevel=0.14, parent=P, seg=3)
    return snow


LIT_GAP = 0.08      # 光る面をカーテン・縦の桟から離す幅（m）。窓が小さいので parts.light_window（0.2m）より狭くする


def lit_glass(P, before, side, a, zb, w, h, g_lo, g_hi, sash, kind, lit):
    """点く窓: before（窓を作る前の set(P.children)）より後に作ったガラスのうち、カーテンの無い暗い所の、窓枠から離れた内側だけを光らせる
    （parts.light_inside）。カーテンは光らせない（夜は引いたカーテンに見える）。kind は parts.window_cur と同じ。
    左右のガラスが両方光る窓（open・both・top）は、間の縦の桟 sash も弱く光らせる（消すと、等倍で幅 1px の縦線 2 本に見えた。#1004）。"""
    a0, a1, z1 = a - w / 2 + LIT_IN_A, a + w / 2 - LIT_IN_A, zb + h - LIT_IN_Z
    if kind == "left":
        a0 = a + LIT_GAP
    elif kind == "right":
        a1 = a - LIT_GAP
    elif kind == "both":
        a0, a1 = a - w / 2 + 0.24 + LIT_GAP, a + w / 2 - 0.24 - LIT_GAP
    elif kind == "top":
        z1 = zb + h * 0.55 - LIT_GAP
    light_inside(P, before, side, a0, a1, zb + LIT_IN_Z, z1, {g_lo: lit, g_hi: lit, sash: "floor"})


def lit_step(P, before, side, p, a, stone):
    """玄関の上の段（before より後に作った、材質 stone の物。壁から 0.6m まで）の、戸の前だけに当たる灯り。
    段の縁からは離す（段の全体を光らせると、窓より大きな明るい面になる）。"""
    d = sorted((p + 0.1, p + 0.5) if side[0] == "+" else (p - 0.1, p - 0.5))
    light_inside(P, before, side, a - 0.55, a + 0.55, None, None, {stone: "floor"}, *d)


def window(P, side, p, a, zb, w, h, m, seed, lit=None):
    """引き違いの窓（parts.window_cur）に、種で選んだカーテン。m は材質の辞書（sash・g_lo・g_hi・trim・curtain）。
    lit: 夜の灯りの名前（tools/lights.py。省くと点かない）。光る面は lit_glass。"""
    kind = CURTAINS[random.Random(seed).randrange(len(CURTAINS))]
    before = set(P.children)
    window_cur(P, side, p, a, zb, w, h, m["sash"], m["g_lo"], m["g_hi"], m["trim"], kind, m["curtain"])
    if lit:
        lit_glass(P, before, side, a, zb, w, h, m["g_lo"], m["g_hi"], m["sash"], kind, lit)


def porch(P, side, p, a, m, door_mat, wing=-1, canopy=(0.85, 0.9), steps=True, lit=False):
    """玄関（house_small.py と同じ作り）: 戸 1.0×2.1m・白い枠・縦長の明かり取り・2 段の階段・深い庇・袖壁。
    wing: 袖壁を置く側（-1 = a の小さい側、+1 = 大きい側、0 = 置かない）。canopy = (庇の半幅, 出)。
    lit: 夜に、庇の下の灯りが当たる上の段を光らせる（lit_step）。戸の明かり取りは幅 1px で枠から離せないので光らせない。"""
    hw, dp = canopy
    wbox(P, side, p, a - 0.62, a + 0.62, -0.02, 0.08, 0.45, 2.75, m["trim"])
    wbox(P, side, p, a - 0.5, a + 0.5, -0.06, 0.1, 0.5, 2.62, door_mat)
    wbox(P, side, p, a + 0.12, a + 0.32, -0.06, 0.12, 0.8, 2.35, m["g_hi"])
    if steps:
        wbox(P, side, p, a - 0.9, a + 0.9, 0.0, 1.0, 0.0, 0.25, m["stone"])
        before = set(P.children)
        wbox(P, side, p, a - 0.75, a + 0.75, 0.0, 0.6, 0.25, 0.45, m["stone"])
        if lit:
            lit_step(P, before, side, p, a, m["stone"])
    wbox(P, side, p, a - hw, a + hw, -0.02, dp, 2.9, 3.06, m["trim"])
    if wing:
        # 庇の横に 0.01m 離し、地面から庇の下面まで（下端を浮かせると階段の外で浮く。art-style.md 2.5）
        wa = a - hw - 0.17 if wing < 0 else a + hw + 0.01
        wbox(P, side, p, wa, wa + 0.16, 0.0, dp + 0.05, 0.0, 2.9, m["wall"], name="wing")


def stains(P, wins, repairs, stain_mat=None, repair_mat=None):
    """窓の下の染み（水切りから下へ、縦の筋）と補修跡（明るい斑）。壁から 0.006〜0.012m 浮かせた半透明の薄い板（縦の面だけ）。
    wins: (面, 壁の位置, 面に沿った位置, 窓の下端, 窓の幅)。repairs: (面, 壁の位置, 位置, 下, 上, 半幅)。"""
    stain = stain_mat or decal_mat("stain", (0.42, 0.37, 0.30), 0.42, 0.0, streaky=0.55)
    repair = repair_mat or decal_mat("repair", (0.97, 0.93, 0.83), 0.5, 0.5)
    for side, p, a, zb, w in wins:
        hw = w / 2 + 0.02
        wbox(P, side, p, a - hw, a + hw, 0.006, 0.012, max(0.5, zb - 1.1), zb - 0.19, stain, name="stain")
    for side, p, a, z0, z1, hw in repairs:
        wbox(P, side, p, a - hw, a + hw, 0.006, 0.012, z0, z1, repair, name="repair")


def gable_vent(P, side, p, a, z, m_frame, m_dark):
    """妻の換気口（0.7×0.5m の暗い面に白い枠。256 で約 4×3px。羽根は 1px になるので描かない）。"""
    wbox(P, side, p, a - 0.43, a + 0.43, -0.02, 0.06, z - 0.08, z + 0.58, m_frame, name="vent")
    wbox(P, side, p, a - 0.35, a + 0.35, -0.02, 0.08, z, z + 0.5, m_dark, name="ventin")


def balcony(P, side, p, a0, a1, depth, zf, m_slab, m_wall, m_cap):
    """2 階のバルコニー（片持ちの床 0.15m・腰壁 1.0m）。腰壁の前は depth の位置、横の腰壁は前の腰壁の裏で 0.01m 止める
    （同じ面で重ねない）。笠木は腰壁より 0.02m 外へ出す。"""
    t = 0.12
    wbox(P, side, p, a0, a1, 0.0, depth, zf - 0.15, zf, m_slab, name="balc_slab")
    wbox(P, side, p, a0, a1, depth - t, depth, zf, zf + 1.0, m_wall, name="balc_front")
    for s0, s1 in ((a0, a0 + t), (a1 - t, a1)):
        wbox(P, side, p, s0, s1, 0.0, depth - t - 0.01, zf, zf + 1.0, m_wall, name="balc_side")
    wbox(P, side, p, a0 - 0.02, a1 + 0.02, depth - t - 0.02, depth + 0.02, zf + 1.0, zf + 1.06, m_cap, name="balc_cap")
