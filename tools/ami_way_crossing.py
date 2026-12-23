"""踏切（線路 × 道路）・運河の跳ね橋・架線（線路と路面電車）の、精細な部品（Blender の中で使う。#955）。MIT License。

AMI の踏切の板・停止線・警報機・遮断機と、架線の片側の柱・腕を、pak256 の部品に差し替える。位置と高さ（警報機の柱・遮断機・遮断かんの長さ・
標識と灯の高さ・踏板の幅・停止線・架線の線と柱）は AMI の値（way.json の dims と ami_way_blender の SIGN_M など）をそのまま使う。
柱・遮断かん・標識・灯の太さだけは、画面で 2〜3px の形に見えるようにここで決める（下の POST_R など。前は 1〜2px の線に見えた）。
見た目は way.json の look（踏切は CROSSINGS、跳ね橋は DRAWBRIDGES、架線は MASTS の名前）。省くと AMI の部品のまま。

- 踏板の模様は、レールの頭と同じ高さの面の上に、板 1 枚ずつの平らな面を重ねて描く（車両が乗る高さは変わらない）。
- 警報機・遮断機の影は描かない。根元は道路の外の草の上にあり、そこは踏切の絵が透明なので、影を根元からつなげられない。
- 閉じた絵の警報灯は、夜も光る赤（docs/player-color.md の「尾灯」と同じ FF211D）。本体の踏切に点滅の仕組みは無く、[0]・[1] は夏と雪の絵なので、
  閉じている間は点いたままになる。
"""
import dataclasses
import math
import os
import random
import shutil

import numpy as np
from mathutils import Vector

import ami_way_hooks

M = 1 / 2.64  # 1m（AMI の描く単位）
UP = Vector((0, 0, 1))

# 画面で 2〜3px に見せる太さ（m）
POST_R, ARM_W, SIGN_W, LAMP_R, DISC_R = 0.21, 0.36, 0.30, 0.27, 0.42


def grey(v, tint=(1.0, 0.985, 0.94)):
    """描いた色が灰色になるように、少し暖かくした灰色（空の光が青いため）"""
    return tuple(v * t for t in tint)


def snowy(rgb, k):
    """rgb の上に、雪が k（0〜1）の割合で残った色"""
    return tuple(v + (w - v) * k for v, w in zip(rgb, SNOW))


SNOW = (0.80, 0.85, 0.92)
YELLOW, BLACK, WHITE, RED = (0.95, 0.66, 0.035), grey(0.035), grey(0.80), (0.62, 0.045, 0.03)
DARK = grey(0.105)  # 遮断かんの黒い縞。路面（ほぼ黒）の上で竿が途切れて見えないように、柱の黒より明るくする
STEEL = grey(0.42)

# 踏切。deck は踏板の作り、stripes は警報機の柱、arm は遮断かんの縞（色, 長さ m）の組、sign は X 字の板、box は遮断機の箱、cabinet は制御の箱、
# line は停止線の濃さの段（1 区切りごとに選ぶ）
CROSSINGS = {
    # ゴムの踏板（黒灰のブロック）、黄黒の警報機、銀色の箱
    "rubber": dict(deck="rubber", stripes=(YELLOW, BLACK), arm=((YELLOW, 1.0), (DARK, 0.65)), sign=YELLOW, box=grey(0.52), cabinet=grey(0.62),
                   line=(1.0, 1.0, 0.86)),
    # コンクリートの踏板（明るい板と鋼の縁）、黄黒の警報機、クリーム色の箱
    "concrete": dict(deck="concrete", stripes=(YELLOW, BLACK), arm=((YELLOW, 1.0), (DARK, 0.65)), sign=YELLOW, box=(0.60, 0.53, 0.36), cabinet=(0.60, 0.53, 0.36),
                     line=(1.0,)),
    # 木の踏板（茶色の厚板）、白い柱と白赤の竿、緑の箱
    "timber": dict(deck="timber", stripes=(WHITE, BLACK), arm=((WHITE, 1.0), (RED, 1.0)), sign=WHITE, box=(0.10, 0.20, 0.13), cabinet=(0.10, 0.20, 0.13),
                   line=(0.90, 0.66, 0.45)),
}


# ---------------------------------------------------------------- 形
def cylinder(p, axis, r, length, n=10, r2=None):
    """p から axis の向きへ length の柱（r2 は先の半径）"""
    axis = axis.normalized()
    e = axis.cross(UP if abs(axis.z) < 0.9 else Vector((1, 0, 0))).normalized()
    g = axis.cross(e)
    ring = lambda q, k: [q + (e * math.cos(2 * math.pi * i / n) + g * math.sin(2 * math.pi * i / n)) * k for i in range(n)]
    verts = ring(p, r) + ring(p + axis * length, r if r2 is None else r2)
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    return verts, faces


def beam(a, b, w, h=None):
    """a から b への角材（w は横、h は縦の太さ）"""
    d = (b - a).normalized()
    side = d.cross(UP)
    side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    up = side.cross(d).normalized()
    s, u = side * (w / 2), up * ((h or w) / 2)
    verts = [q + s * i + u * j for q in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return verts, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]


class Crossing:
    """踏切 1 つの部品を作る。scope は AMI の crossing.py の名前の表"""

    def __init__(self, scope, look):
        if look not in CROSSINGS:
            raise SystemExit(f"[ami_way] 踏切の look は {'・'.join(CROSSINGS)}: {look}")
        self.s, self.name, self.look = scope, look, CROSSINGS[look]
        self.road = None  # 下地の道路のセルの、絵のある所
        self.lit = 0

    def paint(self, name, rgb, rough=0.8, **kw):
        return self.s["make_material"]((f"pak256_crossing_{self.name}_{name}", rgb, rough, *kw.values()), name)

    def solid(self, name, geo, mat):
        verts, faces = geo
        return self.s["mesh_object"](name, verts, faces, mat)

    # ---------------------------------------------------------------- 踏板
    def deck(self, track_path, snow, datums, rail, *_):
        """踏板・溝・レールの頭。踏板は crossing_panel の 1 枚（trim_deck が側面を消す）と、その上に重ねる板の面"""
        s = self.s
        top, half = rail[2], s["PANEL_HALF"]
        d = (track_path[1] - track_path[0]).normalized()
        d = Vector((d.x, d.y, 0))
        n = Vector((d.y, -d.x, 0))
        base = {"rubber": grey(0.030), "concrete": grey(0.060), "timber": (0.045, 0.030, 0.020)}[self.look["deck"]]
        if snow:
            base = snowy(base, 0.15)
        panel = self.paint("gap_snow" if snow else "gap", base, 0.9)
        obs = [s["_strip"](track_path, -half, half, top, top + 0.3, panel, "crossing_panel")]
        faces = {}  # 材質 → [(s0, s1, u0, u1, 高さの段)]

        def put(rgb, s0, s1, u0, u1, level=1):
            if snow and level < 4:  # 路肩は雪、車道は除雪されて板が見える（道路の雪の絵と同じ）
                at = (s0 + s1) / 2
                rgb = snowy(rgb, 0.80 if abs(at) > 7.0 or s1 - s0 > 20 else 0.14 if self.worn(at) else 0.36)
            faces.setdefault((rgb, level), []).append((s0 * M, s1 * M, u0 * M, u1 * M))

        a, b, w = rail[0] / M, rail[1] / M, half / M
        groove = 0.20
        getattr(self, "deck_" + self.look["deck"])(put, a - groove, b, w)
        for side in (-1, 1):
            put(grey(0.010), -20, 20, *sorted((side * (a - groove), side * a)), 4)
        for (rgb, level), quads in faces.items():
            verts, polys = [], []
            z = top + 0.0006 * level
            for s0, s1, u0, u1 in quads:
                k = len(verts)
                verts += [d * p + n * q + UP * z for p, q in ((s0, u0), (s0, u1), (s1, u1), (s1, u0))]
                polys.append((k, k + 1, k + 2, k + 3) if (d.cross(n)).z > 0 else (k + 3, k + 2, k + 1, k))
            mat = self.paint("deck_" + "_".join(f"{v:.3f}" for v in rgb), rgb, 0.9)
            obs.append(self.solid("crossing_board", (verts, polys), mat))
        for side in (-1, 1):
            u = sorted((side * rail[0], side * rail[1]))
            obs.append(s["_strip"](track_path, *u, top + 0.004, 0.01, s["make_material"](s["_M_RAIL_HEAD"], "rail_head"), "rail_head"))
        move = s["datum_move"](datums["rail"])
        for ob in obs:
            for v in ob.data.vertices:
                v.co += move
        return obs

    @staticmethod
    def worn(at):
        """道路の車輪の通る所（中心から 3.6〜6.2m）か"""
        return 3.6 < abs(at) < 6.2

    def deck_rubber(self, put, a, b, w):
        """黒灰のゴムのブロック。1 枚ごとに、すべり止めの高い所と目地。外の縁は鋼"""
        rnd, size = random.Random(9551), 1.65
        for u0, u1 in ((-w + 0.24, -b), (-a, a), (b, w - 0.24)):
            for i in range(-8, 8):
                x = i * size
                v = (0.062 if self.worn(x + size / 2) else 0.082) * rnd.choice((0.90, 1.0, 1.10))
                put(grey(v), x + 0.11, x + size - 0.11, u0 + 0.06, u1 - 0.06)
                inset = 0.20 if u0 < 0 < u1 else 0.36  # レールの間は幅が狭い
                put(grey(v * 1.55), x + 0.42, x + size - 0.42, u0 + inset, u1 - inset, 2)
        for side in (-1, 1):
            put(grey(0.20), -20, 20, *sorted((side * (w - 0.24), side * w)), 2)

    def deck_concrete(self, put, a, b, w):
        """明るいコンクリートの板。外の縁にさびた鋼のアングル。車輪の通る所は少しだけ暗い"""
        rnd, size = random.Random(9552), 2.2
        for u0, u1 in ((-w + 0.22, -b), (-a, a), (b, w - 0.22)):
            for i in range(-6, 6):
                x = i * size
                # 描いた明るさが、本体の 8 段きざみの段の真ん中に来る値（段の境だと、1 枚の板の中にむらが出る）
                v = rnd.choice((0.232, 0.232, 0.271) if self.worn(x + size / 2) else (0.271, 0.314, 0.360))
                put(grey(v), x + 0.12, x + size - 0.12, u0, u1)
        for side in (-1, 1):
            put((0.095, 0.060, 0.042), -20, 20, *sorted((side * (w - 0.22), side * w)), 2)

    def deck_timber(self, put, a, b, w):
        """線路に沿って敷いた厚い木の板。長さと色が 1 枚ずつ違い、端を犬釘で留める"""
        rnd = random.Random(9553)
        tones = ((0.165, 0.100, 0.055), (0.235, 0.150, 0.088), (0.110, 0.064, 0.036))
        for u0, u1, count in ((-w, -b, 3), (-a, a, 2), (b, w, 3)):
            step = (u1 - u0) / count
            for j in range(count):
                x = -14 + rnd.uniform(0, 2.5)
                while x < 12:
                    long = rnd.uniform(3.2, 4.8)
                    rgb = rnd.choice(tones)
                    if self.worn(x + long / 2):
                        rgb = tuple(v * 0.78 for v in rgb)
                    put(rgb, x + 0.09, x + long - 0.09, u0 + j * step + 0.07, u0 + (j + 1) * step - 0.07)
                    for h in (0.42, long - 0.42):
                        c = u0 + (j + 0.5) * step
                        put((0.035, 0.030, 0.028), x + h - 0.13, x + h + 0.13, c - 0.13, c + 0.13, 2)
                    x += long

    # ---------------------------------------------------------------- 停止線
    def stop_lines(self, assemblies):
        """停止線。位置と太さは AMI と同じで、look の line の段が 2 つ以上なら 0.9m ごとに塗料の濃さを変える（concrete は全部同じ白）"""
        s, rnd, obs = self.s, random.Random(9554), []
        dist, wide, long = s["STOP_D"], s["STOP_W"], s["EDGE_LINE"]
        for _, a, f, _ in assemblies:
            a, f = Vector((*a, 0.0)), Vector((*f, 0.0))
            n = 10
            for i in range(n):
                c = f * dist - a * (long * (i + 0.5) / n)
                tone = rnd.choice(self.look["line"])
                sx, sy = (wide, long / n) if f.x else (long / n, wide)
                mat = s["make_material"](s["_M_LINE"], "road_line") if tone == 1.0 else self.paint(f"line{tone}", grey(tone * 0.8), 0.8)
                obs.append(self.solid("crossing_stop_line", s["box"](c.x, c.y, s["LINE_TOP"] / 2, sx, sy, s["LINE_TOP"]), mat))
        return obs

    # ---------------------------------------------------------------- 警報機・遮断機
    def striped(self, name, p, d, length, r, bands, square=False):
        """p から d へ、色の帯（色, 長さ m）をくり返す棒"""
        obs, at, i = [], 0.0, 0
        while at < length - 1e-6:
            rgb, long = bands[i % len(bands)]
            long = min(long * M, length - at)
            if length - at - long < 0.25 * M:
                long = length - at
            geo = beam(p + d * at, p + d * (at + long), r * 2) if square else cylinder(p + d * at, d, r, long)
            obs.append(self.solid(name, geo, self.paint(f"{name}{i % len(bands)}", rgb, 0.55)))
            at, i = at + long, i + 1
        return obs

    def assembly(self, pos, a, f, closed, lamp=None):
        s, look, obs = self.s, self.look, []
        p, a, f = Vector((*pos, 0.0)), Vector((*a, 0.0)), Vector((*f, 0.0))
        add = lambda name, geo, rgb, rough=0.7: obs.append(self.solid(name, geo, self.paint(name, rgb, rough)))
        tall = s["POST_H"]
        block = lambda c, x, y, z0, z1: beam(c - a * (x / 2) + UP * ((z0 + z1) / 2), c + a * (x / 2) + UP * ((z0 + z1) / 2), y, z1 - z0)
        # 警報機: コンクリートの根元、縞の柱、頭のスピーカー
        add("crossing_foot", block(p, 0.85 * M, 0.85 * M, 0, 0.28 * M), grey(0.36))
        long = s["POST_STRIPE"] / M
        obs += self.striped("crossing_post", p + UP * 0.28 * M, UP, tall - 0.28 * M, POST_R * M, [(c, long) for c in look["stripes"]])
        add("crossing_horn", cylinder(p + UP * tall, UP, 0.30 * M, 0.34 * M, r2=0.16 * M), grey(0.22))
        # X 字の標識: 柱の、画面の手前を向く側に 1 組だけ付ける（両側に付けると、ずれて重なり X に見えない）
        face = f if f.x - f.y > 0 else -f
        wide = Vector((1, 1, 0)).normalized()  # 画面の横の向き
        wide = (a + wide * (0.8 if a.dot(wide) > 0 else -0.8)).normalized()  # 板を約 20 度だけ画面の手前へ向ける（真横からでは X が潰れる）
        for sgn in (-1, 1):
            t = math.radians(s["SIGN_ANGLE"]) * sgn
            v = (wide * math.cos(t) + UP * math.sin(t)) * (s["SIGN_L"] / 2)
            q = p + UP * s["SIGN_Z"] + face * (0.28 + 0.03 * sgn) * M
            add("crossing_sign", beam(q - v, q + v, 0.10 * M, SIGN_W * M), look["sign"], 0.5)
        # 赤い灯 2 つ: 黒い丸い背板と、両面の灯
        c = p + UP * s["LAMP_Z"]
        gap = s["LAMP_GAP"] + 0.04 * M
        add("crossing_bar", beam(c - a * gap, c + a * gap, 0.12 * M), BLACK)
        glow = self.lamp(closed)
        for side in (-1, 1):
            q = c + a * side * gap
            add("crossing_disc", cylinder(q - f * 0.09 * M, f, DISC_R * M, 0.18 * M, 12), BLACK)
            for face in (-1, 1):
                obs.append(self.solid("crossing_lamp", cylinder(q + f * face * 0.09 * M, f * face, LAMP_R * M, 0.12 * M, 10), glow))
        # 遮断機: 根元、箱、ふた、縞の帯、重り、竿
        g = p + a * s["GATE_IN"]
        bx, by, bz = s["GATE_BOX"]
        add("crossing_foot", block(g, bx + 0.2 * M, by + 0.2 * M, 0, 0.18 * M), grey(0.36))
        add("crossing_box", block(g, bx, by, 0.18 * M, bz), look["box"])
        add("crossing_lid", block(g, bx + 0.12 * M, by + 0.12 * M, bz, bz + 0.14 * M), tuple(v * 0.45 for v in look["box"]))
        pivot = g + UP * (bz - s["ARM_W"] / 2)
        d = a if closed else UP
        obs += self.striped("crossing_arm", pivot, d, s["ARM_LEN"], ARM_W * M / 2, look["arm"], square=True)
        if closed:
            add("crossing_weight", beam(pivot - d * 0.75 * M, pivot, 0.34 * M, 0.40 * M), grey(0.16))
        return obs

    def lamp(self, closed):
        if not closed:
            return self.paint("lamp_off", (0.26, 0.018, 0.015), 0.4)
        m = self.paint("lamp_on", (1.0, 0.016, 0.012), 0.4, metal=0.0, emit=0.9)
        m["special"] = "light_red"
        return m

    def cabinet(self, pos, a, f):
        """制御の箱（線路の奥の側だけ。車両に掛からない）。警報機から道路と反対の側へ離して立てる（近いと、警報灯の後ろに重なる）"""
        a, f = Vector((*a, 0.0)), Vector((*f, 0.0))
        c = Vector((*pos, 0.0)) - a * 2.4 * M
        block = lambda x, y, z0, z1, off=0.0: beam(c + f * off - a * (x / 2) + UP * ((z0 + z1) / 2), c + f * off + a * (x / 2) + UP * ((z0 + z1) / 2), y, z1 - z0)
        rgb = self.look["cabinet"]
        parts = [("crossing_foot", block(1.25 * M, 0.85 * M, 0, 0.2 * M), grey(0.36)),
                 ("crossing_cabinet", block(1.05 * M, 0.65 * M, 0.2 * M, 1.5 * M), rgb),
                 ("crossing_roof", block(1.25 * M, 0.85 * M, 1.5 * M, 1.66 * M), tuple(v * 0.55 for v in rgb))]
        obs = [self.solid(n, g, self.paint(n, c, 0.7)) for n, g, c in parts]
        return obs

    # ---------------------------------------------------------------- 描く
    def layer(self, plain):
        def drawn(cname, obs_on, all_obs, mask=None, alpha=0):
            img = plain(cname, obs_on, all_obs, mask, alpha)
            if cname.endswith("_stop"):
                return img
            img[..., :3] = ami_way_hooks.level_track(img[..., :3], clear=(-1, -1, -1))
            # 道路の絵の外では、縁の半透明を無くす（下が透明の色なので、混ぜると白い点が並ぶ）
            img[..., 3] = np.where(self.road, img[..., 3], np.where(img[..., 3] >= 128, 255, 0))
            if cname.endswith("_deck"):
                return img
            work = self.s["_s"].WORK
            mask_png = os.path.join(work, cname + "_mask.png")
            if os.path.exists(mask_png):  # 光る灯の画素。make_sheet が、シートにした後で特殊色を入れる
                shutil.copyfile(mask_png, os.path.join(work, cname + "_full_mask.png"))
                self.lit += 1
            return img
        return drawn

    def install(self):
        """差し替え: AMI の踏切の部品と層の描き方。返す関数は、描いた後に呼んで、当たったことを確かめる。trim_deck より前に呼ぶ"""
        s = self.s
        missing = [n for n in ("_deck", "_stop_lines", "_assembly", "_layer", "_erase_center", "_ASSEMBLIES", "_over", "_strip") if n not in s]
        if missing:
            raise SystemExit(f"[ami_way] 踏切の部品の差し替えが当たらない（AMI の踏切の作りが変わった）: {' '.join(missing)}")
        erase = s["_erase_center"]

        def road_cell(cell, *args):
            self.road = cell[..., 3] > 0
            return erase(cell, *args)

        def assembly(pos, a, f, closed, lamp=None):
            obs = self.assembly(pos, a, f, closed, lamp)
            front = next(fr for _, posts in s["_ASSEMBLIES"].values() for q, b, _, fr in posts if q == pos and b == a)
            return obs if front else obs + self.cabinet(pos, a, f)

        s.update(_deck=self.deck, _stop_lines=self.stop_lines, _assembly=assembly, _layer=self.layer(s["_layer"]), _erase_center=road_cell)

        def check():
            if self.lit != 8:  # 夏と雪 × 2 向き × 奥と手前の、閉じた絵
                raise SystemExit(f"[ami_way] 踏切の警報灯の光る色が入らない（8 枚のはずが {self.lit} 枚）")
        return check


# ---------------------------------------------------------------- 運河の跳ね橋
# railing は欄干、girder は縁の桁、thick は欄干の太さ（m。道路は欄干が低いので、太くすると手すりの間が埋まる）
DRAWBRIDGES = {"concrete": dict(railing=grey(0.56), girder=(0.10, 0.165, 0.225), thick={"road": 0.16, "rail": 0.28})}


def drawbridge(func, look, road):
    """跳ね橋の部品の差し替え。形（床の幅・桁の軸・欄干の高さ）は AMI の値のまま、線路の欄干を画面で 2px の太さにし、跳ね上げた桁の裏に横桁と縦桁、
    道路の桁の表に白線を描く。func は canal_crossing_sheet。返すのは func に渡す引数。"""
    if look not in DRAWBRIDGES:
        raise SystemExit(f"[ami_way] 跳ね橋の look は {'・'.join(DRAWBRIDGES)}: {look}")
    s, look = func.__globals__, DRAWBRIDGES[look]
    if {"RAILING_W", "_layer", "_M_ASPHALT"} - set(s):
        raise SystemExit("[ami_way] 跳ね橋の部品の差し替えが当たらない（AMI の跳ね橋の作りが変わった）")
    s["RAILING_W"] = look["thick"]["road" if road else "rail"] * M
    name, rgb, rough = s["_M_ASPHALT"]
    s["_M_ASPHALT"] = ("pak256_" + name, tuple(v * 0.9 for v in rgb), rough)  # 起こした桁の路面。明るさが 8 段の境に乗り、むらになるのを避ける
    plain = s["_layer"]

    def layer(tag, *args, **kwargs):
        img = plain(tag, *args, **kwargs)
        if tag.endswith("_bankmask"):  # 岸に写す路面の範囲（不透明度 1 以上で見る）。2 値にすると、隣の升との境の 1 列が欠けて地面が透ける
            return img
        img[..., :3] = ami_way_hooks.level_track(img[..., :3], clear=(-1, -1, -1))
        img[..., 3] = np.where(img[..., 3] >= 128, 255, 0)  # 下の絵が透明の所で、透明の色と混ざって白い点になるのを防ぐ
        return img

    s["_layer"] = layer
    return dict(cut_edges=True, under_grid=True, face_lines=road, railing_rgb=look["railing"], girder_rgb=look["girder"])


# ---------------------------------------------------------------- 架線の柱
ZINC, WIRE, CONTACT = grey(0.40), grey(0.145), grey(0.115)  # 線は、AMI の茶色い線と同じ明るさの灰色（茶色だと、8 段の色で赤紫に寄る）
TRAM_WIRE, TRAM_CONTACT = grey(0.40), grey(0.34)  # 路面電車の線は、黒い舗装の上で見えるように明るい（AMI と同じくらい）
# pole は柱の作り、tone は柱、arm は腕、disc はがいし
MASTS = {
    # 亜鉛めっきの鋼管。細い腕と斜めの支え、茶色のがいし
    "tube": dict(pole="tube", tone=ZINC, arm=ZINC, disc=(0.27, 0.095, 0.035)),
    # 太いコンクリートの丸い柱。鋼の腕、白いがいし
    "concrete": dict(pole="concrete", tone=grey(0.52), arm=grey(0.26), disc=grey(0.85)),
    # 緑の塗装の、鉄骨を組んだ柱（2 本の山形鋼と斜めの材）。白いがいし
    "lattice": dict(pole="lattice", tone=(0.115, 0.185, 0.140), arm=(0.115, 0.185, 0.140), disc=grey(0.85)),
}


class Mast:
    """架線の片側の柱と腕。scope は AMI の catenary_parts.py の名前の表。柱の横の位置・上端・下端と、線の位置は AMI の値"""

    NAMES = ("cat_pole_mast", "cat_arm_mast", "cat_foot_mast", "cat_disc_mast")

    def __init__(self, scope, look):
        if look not in MASTS:
            raise SystemExit(f"[ami_way] 架線の look は {'・'.join(MASTS)}: {look}")
        self.s, self.name, self.look = scope, look, MASTS[look]

    def pole(self, c, inward, u, d, k, merge):
        """c は柱の足元（高さ 0）、inward は線路の側への向き、u は柱から線路の中心まで、d は線路の向き"""
        z0, z1 = self.base, self.s["CAT_POLE_TOP"]
        kind = self.look["pole"]
        if kind == "tube":
            return merge([cylinder(c + UP * z0, UP, 0.21 * M, z1 - z0, 10), cylinder(c + UP * z1, UP, 0.26 * M, 0.10 * M, 10)])
        if kind == "concrete":
            return cylinder(c + UP * z0, UP, 0.29 * M, z1 - z0, 12)
        # 線路を横切る向きに 2 本の山形鋼を立て、斜めの材でつなぐ
        half, parts, count = 0.45 * M, [], 5
        for side in (-1, 1):
            parts.append(beam(c + inward * side * half + UP * z0, c + inward * side * half + UP * z1, 0.17 * M))
        step = (z1 - z0) / count
        for i in range(count):
            side = half if i % 2 else -half
            parts.append(beam(c + inward * side + UP * (z0 + i * step), c - inward * side + UP * (z0 + (i + 1) * step), 0.27 * M))
        parts.append(beam(c - inward * (half + 0.08 * M) + UP * z1, c + inward * (half + 0.08 * M) + UP * z1, 0.2 * M))
        return merge(parts)

    def foot(self, c, inward, u, d, k, merge):
        r = 0.68 if self.look["pole"] == "lattice" else 0.52  # 組んだ柱は幅が広い
        return cylinder(c + UP * (self.base - 0.1 * M), UP, r * M, 0.42 * M, 8, r2=(r - 0.06) * M)

    def stay(self, u):
        """(腕の高さ, 斜めの支えの柱の側の高さ, 支えが腕に届く所の柱からの距離)"""
        top = self.s["CAT_POLE_TOP"] - self.s["CAT_BEAM_H"] / 2
        return top, top - 1.45 * M, min(u * 0.74, 4.2 * M)

    def arm(self, c, inward, u, d, k, merge):
        top, low, reach = self.stay(u)
        parts = [beam(c + UP * top, c + inward * (u + self.over) + UP * top, 0.17 * M, 0.21 * M),
                 beam(c + UP * low, c + inward * reach + UP * (top - 0.02 * M), 0.15 * M, 0.19 * M)]
        if not self.tram:  # 曲引金具: 支えの途中から、トロリ線を横から押さえる（路面電車は柱が遠いので付けない）
            wire = self.s["_line_z"]([-d, d], k, self.s["CAT_WIRE_Z"]) + self.s["CAT_WIRE_H"]
            parts.append(beam(c + inward * (u * 0.40) + UP * (low + (top - low) * 0.54), c + inward * u + UP * wire, 0.10 * M, 0.13 * M))
        return merge(parts)

    def discs(self, c, inward, u, d, k, merge):
        """がいし: 腕と支えの、柱に近い所"""
        top, low, reach = self.stay(u)
        slope = (inward * reach + UP * (top - low)).normalized()
        return merge([cylinder(q + v * 0.42 * M, v, 0.24 * M, 0.52 * M, 8) for q, v in ((c + UP * top, inward), (c + UP * low, slope))])

    def looks(self, wire, contact):
        """(部品の名前 → 材質, 線の材質の差し替え)"""
        tag = f"pak256_cat_{self.name}"
        colors = {"cat_pole_mast": (f"{tag}_pole", self.look["tone"], 0.7), "cat_arm_mast": (f"{tag}_arm", self.look["arm"], 0.7),
                  "cat_foot_mast": (f"{tag}_foot", grey(0.36), 0.9), "cat_disc_mast": (f"{tag}_disc", self.look["disc"], 0.4)}
        wire = (f"{tag}_wire", wire, 0.6)
        return colors, {"cat_wire": (f"{tag}_contact", contact, 0.5), "cat_messenger": wire, "cat_dropper": wire, "cat_hanger": wire}

    def install_tram(self, profile):
        """差し替え: 路面電車の架線の柱・腕の部品（描き分け profile の cell_fills）と、線の色。柱を立てる所と、手前の絵・奥の絵の分けは AMI のまま"""
        s = self.s
        self.tram, self.base, self.over = True, 0.0, s["TRAM_CAT_ARM_OVER"]
        old = profile.get("cell_fills") or ()
        if {part.name for part, _ in old} != {"cat_pole_tram", "cat_arm_tram", "cat_hanger", "cat_brace_tram"}:
            raise SystemExit("[ami_way] 路面電車の架線の柱の部品の差し替えが当たらない（AMI の部品の名前が変わった）")
        colors, skin = self.looks(TRAM_WIRE, TRAM_CONTACT)
        fills = []
        for name, build, sides in (("cat_pole_mast", self.pole, (False, True)), ("cat_foot_mast", self.foot, (False, True)),
                                   ("cat_arm_mast", self.arm, (None,)), ("cat_disc_mast", self.discs, (None,))):
            def shape(p, d, n, u, k, build=build):
                c = p + n * u
                return build(Vector((c.x, c.y, 0)), Vector((-n.x, -n.y, 0)), u, d, k, s["merge"])
            for side in sides:
                part = s["Part"](name, "tram_bed", "bed", colors[name], None, "catenary", tall=True, thin=True, front=side is not False)
                fills.append((part, s["_tram_support_make"](shape, side)))
        profile["cell_fills"] = (*fills, *((part, make) for part, make in old if part.name == "cat_hanger"))
        profile["skin"] = dict(profile.get("skin") or {}, **skin)

    def install(self, sheetlib):
        """差し替え: 片側の柱の部品の表（CAT_MAST_FILLS）と、線の材質。sheetlib は track_sheet のある所の名前の表"""
        s = self.s
        self.tram, self.base, self.over = False, s["CAT_MAST_BASE"], s["CAT_MAST_ARM_OVER"]
        old = {part.name: (part, make) for part, make in s["CAT_MAST_FILLS"]}
        if set(old) != {"cat_pole_mast", "cat_arm_mast", "cat_hanger"}:
            raise SystemExit("[ami_way] 架線の柱の部品の差し替えが当たらない（AMI の部品の名前が変わった）")
        colors, skin = self.looks(WIRE, CONTACT)

        def make(build):
            def shape(p, d, n, k):
                u = s["_mast_u"](k)
                q = p + n * u
                return build(Vector((q.x, q.y, 0)), Vector((-n.x, -n.y, 0)), u, d, k, s["merge"])
            return s["_mast_make"](shape)

        shapes = dict(zip(self.NAMES, (self.pole, self.arm, self.foot, self.discs)))
        fills = [(s["Part"](name, "bed", "bed", colors[name], None, "catenary", tall=True, thin=True), make(shapes[name])) for name in self.NAMES]
        hanger, hang = old["cat_hanger"]
        sheetlib["CAT_MAST_FILLS"] = (*fills, (dataclasses.replace(hanger, material=skin["cat_hanger"]), hang))
        return skin
