"""役場の段 2・段 3（townhall_2・townhall_3）の共通の部品。MIT License。#1652。

材質の値は段 1（townhall.py）と同じ。座標は升の中心が原点、正面が +y。高いのでセルは 512。
- 配置 1〜3 は、配置 0 で見えない裏（-y）と左の横（-x）にも窓と部品を足して回す（sides。配置 0 には足さない）。
- 冬（winter）は屋上・笠木・塔とポーチの屋根・植え込みに雪を載せる。壁と窓は夏と同じ。窓の乱数は窓ごとの種なので、配置と季節で変わらない。
- 夜に点く窓は、モデルの LIT = {(窓の組, 面): {(階, 列): 灯り}}。点く窓はカーテンを開ける（LIT の無い窓は点かない）。
面に付ける部品の出（壁から外へ）: ガラス 0.01、腰壁 0.05、窓枠 0.08、帯 0.14〜、付け柱 PIER、角の石 PIER + 0.03。同じ面で重ねない。
"""
import math
import random

import bpy

import turns
from common import box, cyl, light_mat, mat
from parts import bmat, flat_shade_caps, light_inside, light_window, shrub, snow_cap, snow_mat, wbox, window_cur
from parts_industrial import steel_window
from parts_town_a import cone
from parts_town_b import parapet_ring, roof_snow, roof_unit
from parts_town_c import _make_consistent, clock, column, gable_y, hip_courses, hip_snow, mesh_obj, slab_y, window_hood
from common import G

CELL, ORIGIN_Y = 512, 320
VARIANTS = turns.variants(("summer", "winter"))
BASE, PIER = 0.6, 0.3
KINDS = ("open", "top", "left", "right", "open", "top", "both")


def spread(a0, a1, n):
    return [a0 + (a1 - a0) * (i + 0.5) / n for i in range(n)]


class Hall:
    def __init__(self, name, variant, seed, lit):
        self.season, self.n = turns.split(variant)
        self.seed, self.lit = seed, lit
        self.sides = turns.SIDES if self.n else ("+y", "+x")
        self.P = P = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(P)
        self.flat = []
        winter = self.season == "winter"
        self.snow = snow_mat(P) if winter else None
        self.snow_roof = snow_mat(P, "snow_roof", drift=True) if winter else None
        st = dict(streak=(1.4, 0.07, True), grime=(0.12, 0.6, 1.6))
        self.wall = bmat("th_wall", (0.68, 0.62, 0.50), P, rough=0.9, spec=0.15, noise=(2.2, 0.05), bump=(60, 0.1), **st)
        self.wall1 = bmat("th_wall1", (0.60, 0.56, 0.47), P, rough=0.9, spec=0.15, noise=(2.5, 0.06), bump=(70, 0.15), **st)
        self.trim = bmat("th_trim", (0.62, 0.58, 0.49), P, rough=0.8, spec=0.2, noise=(2, 0.05), streak=(0.9, 0.18, True))
        self.blockm = bmat("th_block", (0.496, 0.464, 0.392), P, rough=0.85, spec=0.2, noise=(2, 0.05))
        self.plinth = bmat("th_plinth", (0.33, 0.32, 0.29), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3))
        self.roofm = bmat("th_roof", (0.17, 0.165, 0.15), P, rough=0.85, noise=(0.8, 0.10), bump=(40, 0.15), noise2=(0.35, 0.14, 0.44, 0.56))
        self.terrace = bmat("th_terrace", (0.33, 0.31, 0.265), P, rough=0.9, noise=(1.2, 0.07))
        self.slate = bmat("th_slate", (0.056, 0.083, 0.105), P, rough=0.6, spec=0.3, noise=(2.5, 0.08), bump=(30, 0.2))
        self.butt = bmat("th_slatebutt", (0.018, 0.025, 0.032), P, rough=0.8)
        self.sash = bmat("th_sash", (0.42, 0.42, 0.40), P, rough=0.35, metal=0.6)
        self.g_lo = bmat("th_glass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5)
        self.g_hi = bmat("th_glass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5)
        self.sill = bmat("th_sill", (0.66, 0.63, 0.55), P, rough=0.6)
        self.curtains = (bmat("th_blind", (0.50, 0.50, 0.47), P, rough=0.8), bmat("th_curtain_red", (0.26, 0.10, 0.075), P, rough=0.9),
                         bmat("th_curtain", (0.62, 0.56, 0.44), P, rough=0.9))
        self.span = bmat("th_span", (0.27, 0.27, 0.255), P, rough=0.8, noise=(2, 0.05))      # 縦の窓の帯の腰壁
        self.wood = bmat("th_door", (0.17, 0.085, 0.045), P, rough=0.55, noise=(20, 0.15))
        self.mech = bmat("th_mech", (0.60, 0.60, 0.57), P, rough=0.5, noise=(2, 0.05))
        self.dark = mat("th_dark", (0.02, 0.02, 0.022), rough=0.7)
        self.louvre = bmat("th_louvre", (0.075, 0.085, 0.09), P, rough=0.7)
        self.slat = bmat("th_slat", (0.20, 0.21, 0.21), P, rough=0.8)
        self.dial = light_mat(bmat("th_dial", (0.80, 0.78, 0.68), P, rough=0.5, spec=0.3), "dial")
        self.bronze = bmat("th_bronze", (0.06, 0.055, 0.05), P, rough=0.5, metal=0.3)
        self.leaf = bmat("th_leaf", (0.07, 0.15, 0.045), P, rough=0.9, noise=(8, 0.25), bump=(25, 0.6))
        self.navy = bmat("th_navy", (0.045, 0.085, 0.21), P, rough=0.8, noise=(3, 0.08))
        self.gold = bmat("th_gold", (0.60, 0.42, 0.10), P, rough=0.6)
        self.pane = light_mat(mat("th_pane", (0.11, 0.16, 0.20), rough=0.2, spec=0.3), "warm")
        self.gut = bmat("th_gutter", (0.36, 0.35, 0.34), P, rough=0.5, spec=0.4)
        self.pot = bmat("th_plantpot", (0.40, 0.17, 0.09), P, rough=0.9)
        self.rod = bmat("th_rod", (0.60, 0.61, 0.60), P, rough=0.5)
        self.seam = bmat("th_seam", tuple(0.8 * c for c in (0.17, 0.165, 0.15)), P, rough=0.85, noise=(0.8, 0.10), noise2=(0.35, 0.14, 0.44, 0.56))
        self.skyglass = bmat("th_skyglass", (0.13, 0.17, 0.20), P, rough=0.25)

    def box(self, r, z0, z1, m, out=0.0, name="b"):
        return box(name, r[0] - out, r[1] + out, r[2] - out, r[3] + out, z0, z1, m, parent=self.P)

    def on(self, side, p, a0, a1, d0, d1, z0, z1, m, name="w"):
        return wbox(self.P, side, p, a0, a1, d0, d1, z0, z1, m, name=name)

    def light(self, group, side, f, i):
        return self.lit.get((group, side), {}).get((f, i))

    def cap_snow(self, r, z, t=0.1, inset=0.03):
        """小さな平らな面に載る雪（夏は無し）"""
        if self.snow:
            snow_cap("snowCap", self.P, *r, z, t, self.snow, inset=inset, bevel=0.03)

    # ---------- 量塊 ----------
    def corners(self, r, z0, z1, size=0.9, out=0.09, stones=True):
        """角の付け柱と、1 つおきの石積み（高さ 0.7m、間 0.55m）"""
        for x, sx in ((r[0], -1), (r[1], 1)):
            for y, sy in ((r[2], -1), (r[3], 1)):
                def sq(o, s):
                    return (*sorted((x - sx * s, x + sx * o)), *sorted((y - sy * s, y + sy * o)))
                self.box(sq(out, size), z0, z1, self.trim, name="quoin")
                n = int((z1 - z0 - 0.3) / 1.25) if stones else 0
                for k in range(n):
                    z = z0 + 0.3 + (z1 - z0 - 0.3) / n * k
                    self.box(sq(out + 0.02, size - 0.01), z, z + 0.7, self.blockm, name="block")

    def band(self, r, z, h=0.26, out=0.16):
        self.box(r, z - h / 2, z + h / 2, self.trim, out, "string")

    def cornice(self, r, z, out=0.4):
        """軒の蛇腹: 下の帯と張り出す板。上端は z + 0.45（持ち送りは等倍で点々になるので付けない）"""
        self.box(r, z - 0.35, z + 0.12, self.trim, out * 0.45, "frieze")
        self.box(r, z + 0.1, z + 0.45, self.trim, out, "cornice")

    def roof(self, r, z, h=0.75, floor=None, t=0.35):
        """軒の蛇腹（上端 z）の上のパラペットと屋上の面。屋上の面の高さを返す"""
        caps = parapet_ring(self.P, *r, z - 0.02, z + h, t, 0.0, self.wall, self.trim, cap_h=0.16, cap_out=0.08)
        self.box((r[0] + t - 0.01, r[1] - t + 0.01, r[2] + t - 0.01, r[3] - t + 0.01), z - 0.05, z + 0.12, floor or self.roofm, name="roof")
        if self.snow:
            roof_snow(self.P, *r, 0.0, t, z + 0.12, caps, z + h, self.snow_roof, self.snow)
        return z + 0.12

    # ---------- 窓 ----------
    def window(self, side, p, a, zb, w=1.4, h=2.0, tone=0, hood=True, lit=None):
        kind = "open" if lit else random.Random(f"{self.seed} {side} {a:.2f} {zb:.2f}").choice(KINDS)
        before = set(self.P.children)
        window_cur(self.P, side, p, a, zb, w, h, self.sash, self.g_lo, self.g_hi, self.sill, kind, self.curtains[tone])
        if lit:
            light_window(self.P, before, side, a, zb, w, h, kind, {self.g_lo: lit, self.g_hi: lit})
        if hood:
            window_hood(self.P, side, p, a, zb + h + 0.12, w, self.trim)

    def bays(self, group, side, p, a0, a1, n, z0, floors, fl, pier=0.7, top=0.0, sill=0.95):
        """縦の窓の帯: a0〜a1 を n に割り、石の付け柱の間に腰壁とガラスを階ごとに積む。上端は z0 + floors·fl + top。
        灯りは階ごと（縦に続けて点けると、夜に光る板に見える）"""
        z1 = z0 + floors * fl + top
        pitch = (a1 - a0) / n
        for i in range(1, n):
            a = a0 + pitch * i
            self.on(side, p, a - pier / 2, a + pier / 2, -0.02, PIER, z0, z1, self.wall, "pier")
        for i, a in enumerate(spread(a0, a1, n)):
            c0, c1 = a - pitch / 2 + pier / 2 - 0.02, a + pitch / 2 - pier / 2 + 0.02
            for f in range(floors):
                zf, zt = z0 + f * fl, z0 + (f + 1) * fl
                zg = zf + sill + (zt - zf - sill) * 0.58
                self.on(side, p, c0, c1, -0.05, 0.06, zf, zf + sill, self.span, "spandrel")
                lit, before = self.light(group, side, f, i), set(self.P.children)
                self.on(side, p, c0, c1, -0.05, 0.01, zf + sill, zg, self.g_lo, "glass")
                self.on(side, p, c0, c1, -0.05, 0.01, zg, zt, self.g_hi, "glass")
                if lit:
                    light_inside(self.P, before, side, c0 + 0.18, c1 - 0.18, zf + sill + 0.17, zt - 0.27, {self.g_lo: lit, self.g_hi: lit})
                elif random.Random(f"{self.seed} {side} {a:.2f} {zf:.2f}").random() < 0.25:         # 灰色のブラインドだけ（淡い布は壁に見えて、窓が抜ける）
                    self.on(side, p, c0, c1, -0.05, 0.03, zt - 0.8, zt, self.curtains[0], "blind")
            self.on(side, p, a - 0.09, a + 0.09, -0.04, 0.12, z0, z1 - top, self.sash, "mullion")
            if top:
                self.on(side, p, c0, c1, -0.05, 0.12, z1 - top, z1, self.trim, "bayhead")

    def _fan(self, side, p, a, z, r0, r1, d0, d1, m, n=12, name="fan"):
        """上半分の円板（r0 = 0）か、半円の輪（r0 > 0）を d0〜d1 に押し出す"""
        def at(b, d, zz):
            s = 1 if side in ("+y", "+x") else -1
            return G(b, p + s * d, zz) if side[1] == "y" else G(p + s * d, b, zz)
        ring = [(math.cos(math.pi * i / n), math.sin(math.pi * i / n)) for i in range(n + 1)]
        pts = [(a + r1 * c, z + r1 * s) for c, s in ring] + ([(a + r0 * c, z + r0 * s) for c, s in reversed(ring)] if r0 else [])
        k = len(pts)
        v = [at(b, d, zz) for d in (d0, d1) for b, zz in pts]
        if r0:
            f = []
            for i in range(n):
                q = (i, i + 1, k - 2 - i, k - 1 - i)
                f += [q, tuple(j + k for j in reversed(q))]
        else:
            f = [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))]
        f += [(i, (i + 1) % k, (i + 1) % k + k, i + k) for i in range(k)]
        o = mesh_obj(name, v, f, m, self.P)
        _make_consistent(o)
        return o

    def arched(self, side, p, a, w, z0, zs, louvre=False, ny=3, frame=0.3, lit=None, span=None):
        """丸い頭の窓（louvre = 鐘の階のよろい戸）。頂は zs + w/2 + frame。lit は灯り、span = (下, 上) は点く高さ（省くと窓の全部）"""
        r = w / 2
        before = set(self.P.children)
        if louvre:
            self.on(side, p, a - r, a + r, -0.05, 0.01, z0, zs, self.louvre, "louvre")
            self._fan(side, p, a, zs, 0, r, -0.05, 0.01, self.louvre)
            k = max(2, round((zs - z0) / 0.55))
            for z in spread(z0, zs + 0.2, k):
                self.on(side, p, a - r + 0.02, a + r - 0.02, -0.04, 0.05, z - 0.1, z + 0.1, self.slat, "slat")
        else:
            steel_window(self.P, side, p, a, z0, w, zs - z0, 2, ny, self.sash, self.g_lo, self.g_hi)
            self._fan(side, p, a, zs + 0.11, 0, r, -0.05, 0.015, self.g_hi)
            self.on(side, p, a - 0.07, a + 0.07, -0.04, 0.06, zs + 0.1, zs + r, self.sash, "mull")
            if lit:
                lo, hi = span or (z0, zs + r)
                light_inside(self.P, before, side, a - r + 0.24, a + r - 0.24, lo + 0.17, hi - 0.25,
                             {self.g_lo: lit, self.g_hi: lit, self.sash: "floor"})     # 桟も薄く点ける（暗いままだと、灯りが点々に割れる）
        self._fan(side, p, a, zs, r - 0.02, r + frame, -0.04, 0.18, self.trim, name="archivolt")
        for s in (-1, 1):
            self.on(side, p, *sorted((a + s * (r - 0.02), a + s * (r + frame))), -0.04, 0.179, z0 - 0.1, zs, self.trim, "jamb")
        self.on(side, p, a - r - frame - 0.1, a + r + frame + 0.1, -0.04, 0.24, z0 - 0.32, z0 - 0.08, self.sill, "sill")

    # ---------- 玄関 ----------
    def porch(self, ea, y1, w=5.4, cols=4, h=3.1, depth=2.4, rise=1.0, doors=1, r=0.27):
        """列柱のポーチ: 石の床・3 段の階段・柱・梁・ペディメントと屋根。奥に木の戸。梁の上端の高さを返す"""
        P, x0, x1, py = self.P, ea - w / 2, ea + w / 2, y1 + depth
        for a in spread(ea - w / 2 + 0.3, ea + w / 2 - 0.3, doors) if doors > 1 else (ea,):
            dh = h - 0.75
            self.on("+y", y1, a - 1.2, a + 1.2, -0.02, 0.1, BASE, BASE + h - 0.02, self.trim, "doorframe")
            self.on("+y", y1, a - 0.95, a + 0.95, -0.02, 0.12, BASE, BASE + dh, self.wood, "door")
            self.on("+y", y1, a - 0.06, a + 0.06, -0.02, 0.14, BASE, BASE + dh, self.dark, "doormeet")
            self.on("+y", y1, a - 0.95, a + 0.95, -0.02, 0.115, BASE + dh + 0.12, BASE + h - 0.2, self.g_hi, "doorlight")
        box("porchfloor", x0 + 0.1, x1 - 0.1, y1 + 0.2, py + 0.1, 0, BASE - 0.01, self.plinth, parent=P)
        for k in range(3):
            box("porchstep", x0 + 0.08 - 0.05 * k, x1 - 0.08 + 0.05 * k, py + 0.08 + 0.35 * k, py + 0.1 + 0.35 * (k + 1), 0, BASE * (3 - k) / 4, self.plinth, parent=P)
        z = BASE + h
        for i in range(cols):
            self.flat.append(column(P, x0 + 0.5 + (w - 1.0) * i / (cols - 1), py - 0.42, BASE - 0.02, z + 0.01, r, self.trim, self.trim))
        box("porchbeam", x0, x1, y1 - 0.02, py, z, z + 0.6, self.trim, parent=P)
        zp, run = z + 0.6, w / 2
        gable_y("pediment", P, x0 + 0.06, x1 - 0.06, y1 - 0.02, py - 0.08, zp - 0.01, zp + rise - 0.06 * rise / run, self.wall)
        k, ov = rise / run, 0.16
        for s in (-1, 1):
            slab_y("porchroof", P, ea + s * (run + ov), zp - ov * k + 0.02, ea, zp + rise + 0.02, y1 - 0.02, py + ov, 0.18, self.slate)
            if self.snow:
                slab_y("porchSnow", P, ea + s * (run + ov - 0.02), zp - ov * k + 0.2, ea, zp + rise + 0.2, y1 + 0.02, py + ov - 0.02, 0.16, self.snow)
        self.flat.append(cyl("pedmark", ea, py - 0.05, zp + rise * 0.38, 0.29, 0.1, "y", self.gold, verts=24, parent=P))    # 妻の丸い飾り（段 1 の裏と同じ）
        return zp

    def shrubs(self, pts, r=0.6, h=0.95, seed=60):
        for i, (x, y) in enumerate(pts):
            shrub(self.P, x, y, r, h, self.leaf, seed + i)
            if self.snow:
                shrub(self.P, x, y, r * 0.72, h * 1.18, self.snow, seed + i)

    # ---------- 裏と左の横（配置 1〜3） ----------
    def entrance(self, side, p, a, w, h):
        """石の枠・木の両開きの戸・点く明かり取り（w は戸の半分の幅）"""
        self.on(side, p, a - w - 0.28, a + w + 0.28, -0.05, 0.1, BASE, BASE + h + 0.75, self.trim, "doorframe")
        self.on(side, p, a - w, a + w, -0.05, 0.13, BASE, BASE + h, self.wood, "door")
        self.on(side, p, a - 0.07, a + 0.07, -0.05, 0.15, BASE, BASE + h, self.dark, "doormeet")
        self.on(side, p, a - w + 0.1, a + w - 0.1, -0.05, 0.13, BASE + h + 0.12, BASE + h + 0.58, self.pane, "doorlight")

    def back_center(self, y0, z1, zc, z0, zs, floors=(), span=None):
        """裏の中央の張り出し（段 1 の裏と同じ作り）: ペディメント・階段室の丸い頭の大窓（z0〜zs。floors は階の境の腰壁の高さ、span は点く高さ）・
        垂れ幕 2 枚・柱 2 本の玄関・鉢の刈り込み。zc は軒の蛇腹（cornice）の z。本体の帯・蛇腹とは 0.012m ずらして重ねない"""
        P, S, hb, o, e = self.P, "-y", 3.4, 0.6, 0.012
        p = y0 - o
        self.on(S, y0, -hb - 0.26, hb + 0.26, 0.0, o + 0.26, 0.0, BASE + e, self.plinth, "plinth")
        self.on(S, y0, -hb, hb, -0.05, o, BASE - 0.05, z1, self.wall1, "wall1")
        self.on(S, y0, -hb, hb, -0.05, o, z1 - 0.05, zc + 0.12, self.wall, "wall")
        for s in (-1, 1):
            self.on(S, y0, *sorted((s * (hb - 0.6), s * (hb + 0.08))), 0.0, o + 0.08, BASE, zc - 0.3, self.trim, "quoin")
        self.on(S, y0, -hb - 0.15, hb + 0.15, 0.0, o + 0.15, z1 - 0.13 - e, z1 + 0.13 + e, self.trim, "string")
        self.on(S, y0, -hb - 0.18, hb + 0.18, 0.0, o + 0.18, zc - 0.35 - e, zc + 0.12, self.trim, "frieze")
        self.on(S, y0, -hb - 0.4, hb + 0.4, 0.0, o + 0.4, zc + 0.1 - e, zc + 0.45 + e, self.trim, "cornice")
        zb, rise, ov = zc + 0.45, 1.6, 0.44
        k = rise / hb
        gable_y("bped", P, -hb, hb, p, y0 + 0.3, zb - 0.02, zb + rise, self.wall)
        for s in (-1, 1):
            slab_y("bpedroof", P, s * (hb + ov), zb - ov * k + 0.02, 0.0, zb + rise + 0.02, p - 0.42, y0 + 0.4, 0.22, self.slate)
            if self.snow:
                slab_y("snowPed", P, s * (hb + ov - 0.04), zb - ov * k + 0.24, 0.0, zb + rise + 0.24, p - 0.37, y0 + 0.36, 0.14, self.snow)
        self.flat.append(cyl("pedmark", 0, p - 0.03, zb + 0.62, 0.38, 0.1, "y", self.gold, verts=24, parent=P))
        self.arched(S, p, 0.0, 1.9, z0, zs, ny=max(3, round((zs - z0) / 1.3)), frame=0.28, lit="warm", span=span)
        for z in floors:
            self.on(S, p, -0.95, 0.95, -0.04, 0.1, z - 0.35, z + 0.35, self.trim, "landing")
        zt = zs + 0.6
        for a in (-2.05, 2.05):
            self.on(S, p, a - 0.55, a + 0.55, 0.0, 0.3, zt, zt + 0.2, self.rod, "bannerrod")
            self.on(S, p, a - 0.45, a + 0.45, 0.1, 0.2, z1 + 1.3, zt + 0.05, self.navy, "banner")
            self.on(S, p, a - 0.46, a + 0.46, 0.09, 0.22, z1 + 1.28, z1 + 1.6, self.gold, "bannerhem")
            zm = z1 + 1.3 + (zt - z1 - 1.3) * 0.68
            self.on(S, p, a - 0.24, a + 0.24, 0.1, 0.22, zm - 0.28, zm + 0.28, self.gold, "bannermark")
        # 玄関: 戸・柱 2 本・平らな屋根・石段
        self.entrance(S, p, 0.0, 1.05, 2.3)
        self.on(S, p, -2.3, 2.3, 0.2, 1.6, 0.0, BASE - 0.01, self.plinth, "porchfloor")
        for j in range(2):
            self.on(S, p, -2.0 - 0.03 * j, 2.0 + 0.03 * j, 1.58, 1.95 + 0.4 * j, 0.0, 0.4 - 0.2 * j, self.plinth, "porchstep")
        for a in (-1.85, 1.85):
            self.flat.append(column(P, a, p - 1.25, BASE - 0.02, BASE + 3.16, 0.26, self.trim, self.trim))
        self.on(S, p, -2.35, 2.35, -0.02, 1.65, BASE + 3.15, BASE + 3.6, self.trim, "porchbeam")
        self.cap_snow((-2.35, 2.35, p - 1.65, p), BASE + 3.6, 0.12)
        for a in (-3.25, 3.25):
            y = p - 1.1
            box("pot", a - 0.45, a + 0.45, y - 0.45, y + 0.45, 0.0, 0.6, self.pot, parent=P)
            cone("topiary", P, a, y, 0.55, 2.5, 0.62, 0.08, self.leaf, verts=16)
            if self.snow:
                cone("snowTopiary", P, a, y, 1.65, 2.58, 0.36, 0.08, self.snow, verts=16)

    def pipes(self, side, p, cols, z1):
        for a in cols:
            self.on(side, p, a - 0.12, a + 0.12, 0.03, 0.27, BASE, z1, self.gut, "dsp")

    def side_door(self, x0, a, z1, balcony):
        """左の横の入口: 戸と石段。上は、手すりのある石のバルコニー（z1 = 2 階の床）か、石の庇"""
        S = "-x"
        self.entrance(S, x0, a, 0.85, 2.2)
        self.on(S, x0, a - 1.5, a + 1.5, 0.2, 0.85, 0.0, BASE - 0.01, self.plinth, "sidestep")
        self.on(S, x0, a - 1.53, a + 1.53, 0.83, 1.25, 0.0, 0.3, self.plinth, "sidestep")
        zb, d = (z1 - 0.14, 1.05) if balcony else (BASE + 3.1, 1.0)
        for s in (-1, 1):
            self.on(S, x0, *sorted((a + s * 1.45, a + s * 1.1)), 0.0, 0.75, zb - 0.55, zb + 0.01, self.trim, "bracket")
        self.on(S, x0, a - 1.75, a + 1.75, 0.0, d, zb, zb + 0.3, self.trim, "balcony")
        if not balcony:
            self.cap_snow((x0 - d, x0, a - 1.75, a + 1.75), zb + 0.3)
            return
        for j in range(6):
            b = a - 1.65 + 0.61 * j
            self.on(S, x0, b, b + 0.25, 0.78, 1.0, zb + 0.29, zb + 0.97, self.trim, "baluster")
        for b in (a - 1.74, a + 1.49):
            self.on(S, x0, b, b + 0.25, 0.0, 0.77, zb + 0.29, zb + 0.96, self.trim, "balconyside")
        self.on(S, x0, a - 1.8, a + 1.8, 0.72, 1.08, zb + 0.95, zb + 1.13, self.trim, "balconyrail")
        self.cap_snow((x0 - 1.08, x0 - 0.72, a - 1.8, a + 1.8), zb + 1.13)

    # ---------- 時計塔の頂 ----------
    def crown(self, cx, cy, h, z0, z_eave, rise, clock_r, belfry=0.0, arches=2, ov=0.45, corner=0.75):
        """時計の階（と、その下の鐘の階）と、瓦の段の四角錐の屋根。h = 塔の半分の幅、belfry = 鐘の階の高さ"""
        r = (cx - h, cx + h, cy - h, cy + h)
        self.box(r, z0 - 0.1, z_eave - 0.2, self.wall, name="tower")
        self.corners(r, z0, z_eave - 0.4, corner, 0.12, stones=False)
        zc0 = z0 + belfry
        if belfry:
            self.band(r, zc0, 0.36, 0.26)
        cz = (zc0 + z_eave - 0.35) / 2 + 0.05
        face = {"+y": (r[3], cx), "+x": (r[1], cy), "-y": (r[2], cx), "-x": (r[0], cy)}
        for side in self.sides:
            p, c = face[side]
            clock(self.P, side, p, c, cz, clock_r, self.bronze, self.dial, self.bronze, hand_w=0.26, ring=0.16)
            if belfry:
                aw = (2 * h - 2 * corner) / arches
                w = aw - 0.85
                for a in spread(c - h + corner, c + h - corner, arches):
                    self.arched(side, p, a, w, z0 + 0.65, zc0 - 0.65 - w / 2, louvre=True, frame=0.24)
        self.box(r, z_eave - 0.55, z_eave - 0.18, self.trim, 0.24, "tcornice")
        self.box(r, z_eave - 0.2, z_eave + 0.02, self.trim, ov - 0.08, "tcornice2")
        hip_courses("troof", self.P, cx, cy, h + ov, z_eave, rise, 0.66, 0.14, 0.13, self.slate, self.butt)
        q = (cx - 0.3, cx + 0.3, cy - 0.3, cy + 0.3)
        self.box(q, z_eave + rise - 0.42, z_eave + rise + 0.18, self.slate, name="cap")
        if self.snow:
            hip_snow("troofSnow", self.P, cx, cy, h + ov - 0.02, z_eave, rise, 0.66, 0.02, 0.13, 0.03, 0.03, self.snow)
            self.box(q, z_eave + rise - 0.3, z_eave + rise + 0.24, self.snow, 0.05, "snowCap")     # 頂の石は雪で包む（側面だけ残すと黒い点に見える）

    # ---------- 屋上の物 ----------
    def seams(self, r, z, xs):
        """屋上の防水の継ぎ目（段 1 と同じ薄く暗い帯。冬は雪の下）"""
        for x in xs:
            box("seam", x - 0.12, x + 0.12, r[2] + 0.36, r[3] - 0.36, z - 0.01, z + 0.012, self.seam, parent=self.P)

    def skylight(self, x, y, z, w=2.0, d=1.4):
        r = (x - w / 2, x + w / 2, y - d / 2, y + d / 2)
        self.box(r, z - 0.02, z + 0.5, self.trim)
        self.box(r, z + 0.4, z + 0.53, self.skyglass, -0.2)

    def chimney(self, x, y, z, h=1.7, r=0.5):
        q = (x - r, x + r, y - r, y + r)
        self.box(q, z - 0.02, z + h - 0.2, self.wall)
        self.box(q, z + h - 0.21, z + h, self.trim, 0.12)
        self.box(q, z + h - 0.02, z + h + 0.03, self.dark, -0.18)

    def units(self, pts, z):
        for x, y in pts:
            roof_unit(self.P, x, y, z, self.mech, self.dark, self.flat)
            if self.snow:
                self.cap_snow((x - 0.5, x + 0.5, y - 0.4, y + 0.4), z + 0.75, inset=0.04)
                self.flat.append(cyl("snowUnitFan", x, y, z + 0.865, 0.27, 0.03, "z", self.dark, verts=16, parent=self.P))

    def garden(self, r, z):
        """テラスの植え込み: 石の縁と刈り込んだ生け垣"""
        self.box(r, z - 0.02, z + 0.4, self.trim)
        box("hedge", r[0] + 0.2, r[1] - 0.2, r[2] + 0.2, r[3] - 0.2, z + 0.2, z + 1.05, self.leaf, bevel=0.22, parent=self.P)
        if self.snow:
            box("snowHedge", r[0] + 0.28, r[1] - 0.28, r[2] + 0.28, r[3] - 0.28, z + 0.85, z + 1.15, self.snow, bevel=0.12, parent=self.P)

    def pedestal(self, r, z, s=1.1, h=0.8):
        """段の角の石の台（正面の 2 つと右奥。段の終わりを締める）"""
        for x, y in ((r[0] + s / 2, r[3] - s / 2), (r[1] - s / 2, r[3] - s / 2), (r[1] - s / 2, r[2] + s / 2), (r[0] + s / 2, r[2] + s / 2)):
            q = (x - s / 2, x + s / 2, y - s / 2, y + s / 2)
            self.box(q, z - 0.1, z + h, self.trim, 0.03)
            self.box(q, z + h - 0.02, z + h + 0.26, self.trim, 0.17)
            self.cap_snow((q[0] - 0.17, q[1] + 0.17, q[2] - 0.17, q[3] + 0.17), z + h + 0.26)

    def done(self):
        flat_shade_caps(self.flat)
        return turns.turn(self.P, self.n)
