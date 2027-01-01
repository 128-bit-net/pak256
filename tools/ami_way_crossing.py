"""踏切（線路 × 道路）・運河の跳ね橋・架線（線路と路面電車）の、精細な部品（Blender の中で使う。#955）。MIT License。

AMI の踏切の板・警報機・遮断機と、架線の片側の柱・腕を、pak256 の部品に差し替える。位置と高さ（警報機の柱・遮断機・遮断かんの長さ・
標識と灯の高さ・踏板の幅・停止線・架線の線と柱）は AMI の値（way.json の dims と ami_way_blender の SIGN_M など）をそのまま使う。
柱・遮断かん・標識・灯・溝・架線の柱の太さは、画面で 2〜3px の形に見える値にしてある（前は 1〜2px の線に見えた）。同じく dims と SIGN_M から読む。
AMI に無い部品の大きさ（背板・腕の太さなど）はここで決める。規格の表は site/spec/rail.md、照らす検査は tools/test_crossing_art.py。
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

# AMI に無い部品の大きさ（m）
DISC_D, DISC_T, LAMP_T = 0.84, 0.18, 0.12  # 灯の後ろの丸い板の直径と厚さ、板の面から灯の面まで
CABINET, CABINET_OFF = (1.05, 0.65, 1.66), 2.4  # 制御の箱（幅・奥行き・屋根の上端）と、警報機の柱から道路と反対の側への距離
NEAR_EXT = 0.8  # 下の道を見せる踏切の、踏板の手前の縁を広げる量（m。#1638）
PIVOT_DROP = 0.13  # 遮断かんの軸の、箱の上端からの下がり
MAST_ARM_H = 0.21  # 架線の腕の高さ（縦の太さ。横は dims の catenary.beam_t）


def grey(v, tint=(1.0, 0.985, 0.94)):
    """描いた色が灰色になるように、少し暖かくした灰色（空の光が青いため）"""
    return tuple(v * t for t in tint)


def snowy(rgb, k):
    """rgb の上に、雪が k（0〜1）の割合で残った色"""
    return tuple(v + (w - v) * k for v, w in zip(rgb, SNOW))


SNOW = (0.80, 0.85, 0.92)
YELLOW, BLACK = (0.95, 0.66, 0.035), grey(0.035)
DARK = grey(0.105)  # 遮断かんの黒い縞。路面（ほぼ黒）の上で竿が途切れて見えないように、柱の黒より明るくする

# 踏切。コンクリートの踏板（明るい板と鋼の縁）、黄黒の警報機、クリーム色の箱。stripes は警報機の柱、arm は遮断かんの縞（色, 長さ m）の組、
# sign は X 字の板、box は遮断機の箱、cabinet は制御の箱
CROSSINGS = {
    "concrete": dict(stripes=(YELLOW, BLACK), arm=((YELLOW, 1.0), (DARK, 0.65)), sign=YELLOW, box=(0.60, 0.53, 0.36), cabinet=(0.60, 0.53, 0.36)),
    # 手で開け閉めする門（#1676。1949 年までの姿）。灯りも停止線も制御の箱も無い
    "gate": dict(gate=True),
}


# 門の踏切（CROSSINGS の gate）の色と大きさ
GATE_WHITE, GATE_POST, GATE_RED = grey(0.72), grey(0.52), (0.42, 0.028, 0.020)
GATE_LEN = 9.3  # 扉の長さ（m）。道路の中心の手前 0.3 まで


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

    def __init__(self, scope, look, lined=True, below_half=None):
        if look not in CROSSINGS:
            raise SystemExit(f"[ami_way] 踏切の look は {'・'.join(CROSSINGS)}: {look}")
        self.s, self.name, self.look = scope, look, CROSSINGS[look]
        self.lined = lined  # 停止線を引くか（白線の無い道には引かない）
        # 下地の路面を写さず、下の道の絵を見せる踏切（way.json の road_below。#1638）の、踏板の半幅（線路の道床の裾。描く単位）。
        # None なら、今までどおり道路のセルを写す
        self.below_half = below_half
        self.road = None  # 下地の道路のセルの、絵のある所
        self.lit = self.split = 0
        self.snow = False

    def paint(self, name, rgb, rough=0.8, **kw):
        return self.s["make_material"]((f"pak256_crossing_{self.name}_{name}", rgb, rough, *kw.values()), name)

    def solid(self, name, geo, mat):
        verts, faces = geo
        return self.s["mesh_object"](name, verts, faces, mat)

    # ---------------------------------------------------------------- 踏板
    def deck(self, track_path, snow, datums, rail, *_):
        """踏板・溝・レールの頭。踏板は crossing_panel の 1 枚（trim_deck が側面を消す）と、その上に重ねる板の面"""
        s = self.s
        self.snow = snow
        top, half = rail[2], s["PANEL_HALF"]
        d = (track_path[1] - track_path[0]).normalized()
        d = Vector((d.x, d.y, 0))
        n = Vector((d.y, -d.x, 0))
        base = grey(0.060)
        if snow:
            base = snowy(base, 0.15)
        panel = self.paint("gap_snow" if snow else "gap", base, 0.9)
        # ext は踏板の横の端（n の向きの正・負の側）。下の道を見せる踏切は、画面の手前の側だけ広げる
        # （道床の手前の斜面が、踏板の下に細い帯で残る。#1638）
        ext = {1: half, -1: half}
        if self.below_half is not None:
            ext[1 if n.x - n.y > 0 else -1] = half + NEAR_EXT * M
        obs = [s["_strip"](track_path, -ext[-1], ext[1], top, top + 0.3, panel, "crossing_panel")]
        faces = {}  # 材質 → [(s0, s1, u0, u1, 高さの段)]

        def put(rgb, s0, s1, u0, u1, level=1):
            if snow and level < 4:  # 路肩は雪、車道は除雪されて板が見える（道路の雪の絵と同じ）
                at = (s0 + s1) / 2
                rgb = snowy(rgb, 0.80 if abs(at) > 7.0 or s1 - s0 > 20 else 0.14 if self.worn(at) else 0.36)
            faces.setdefault((rgb, level), []).append((s0 * M, s1 * M, u0 * M, u1 * M))

        a, b = rail[0] / M, rail[1] / M
        groove = s["FLANGE_W"] / M
        self.deck_concrete(put, a - groove, b, {k: v / M for k, v in ext.items()})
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

    def deck_concrete(self, put, a, b, w):
        """明るいコンクリートの板。外の縁にさびた鋼のアングル。車輪の通る所は少しだけ暗い。w は横の端 {1: m, -1: m}"""
        rnd, size = random.Random(9552), 2.2
        for u0, u1 in ((-w[-1] + 0.22, -b), (-a, a), (b, w[1] - 0.22)):
            for i in range(-6, 6):
                x = i * size
                # 描いた明るさが、本体の 8 段きざみの段の真ん中に来る値（段の境だと、1 枚の板の中にむらが出る）
                v = rnd.choice((0.232, 0.232, 0.271) if self.worn(x + size / 2) else (0.271, 0.314, 0.360))
                put(grey(v), x + 0.12, x + size - 0.12, u0, u1)
        for side in (-1, 1):
            put((0.095, 0.060, 0.042), -20, 20, *sorted((side * (w[side] - 0.22), side * w[side])), 2)

    def stop_lines(self, assemblies):
        """停止線。線路の両側に、道の幅いっぱい（両方の路側線まで）に引く（#1555）。位置・太さ・白は AMI と同じ（分け方は ami_way_hooks.stop_line_boxes）"""
        s = self.s
        if not self.lined or "gate" in self.look:
            return []
        boxes = ami_way_hooks.stop_line_boxes(assemblies, s["STOP_D"], s["STOP_W"], s["EDGE_LINE"])
        return [self.solid("crossing_stop_line", s["box"](x, y, s["LINE_TOP"] / 2, sx, sy, s["LINE_TOP"]),
                           s["make_material"](s["_M_LINE"], "road_line")) for x, y, sx, sy in boxes]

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

    def gate(self, pos, a, f, closed):
        """門 1 枚と、その柱。閉じると道路の中心の手前まで道をふさぎ、開くと柱を軸に 90 度回して、線路と反対の側へ道に沿って立てる"""
        s, obs = self.s, []
        p, a, f = Vector((*pos, 0.0)), Vector((*a, 0.0)), Vector((*f, 0.0))
        d = a if closed else f
        side = d.cross(UP).normalized()

        def add(name, geo, rgb):
            obs.append(self.solid(name, geo, self.paint(name, rgb, 0.8)))

        def block(at, x, y, z0, z1, rgb, name):
            c = p + d * at * M
            add(name, beam(c - d * (x / 2) * M + UP * (z0 + z1) / 2 * M, c + d * (x / 2) * M + UP * (z0 + z1) / 2 * M, y * M, (z1 - z0) * M), rgb)

        cap = lambda at, x, y, z: block(at, x, y, z, z + 0.14, SNOW, "gate_snow") if self.snow else None
        block(0, 0.55, 0.55, 0, 0.22, grey(0.30), "crossing_foot")
        block(0, 0.40, 0.40, 0.22, 2.0, GATE_POST, "gate_post")
        block(0, 0.52, 0.52, 2.0, 2.18, GATE_POST, "gate_cap")
        cap(0, 0.56, 0.56, 2.18)
        low, high = 0.45, 1.35
        for z in (low, high):
            add("gate_rail", beam(p + d * 0.2 * M + UP * z * M, p + d * GATE_LEN * M + UP * z * M, 0.16 * M, 0.20 * M), GATE_WHITE)
        n = 10
        for i in range(n):
            at = 0.75 + (GATE_LEN - 0.95) * i / (n - 1)
            block(at, 0.36, 0.14, 0.25, 1.62, GATE_WHITE, "gate_picket")
            cap(at, 0.40, 0.20, 1.62)
        # 赤い丸い板（塗り。光らない）: 扉の道の側の端の寄りの両面
        c = p + d * (GATE_LEN * 0.62) * M + UP * ((low + high) / 2) * M
        for face in (-1, 1):
            q = c + side * face * 0.11 * M
            add("gate_disc", cylinder(q, side * face, 0.52 * M, 0.08 * M, 14), GATE_RED)
        return obs

    def assembly(self, pos, a, f, closed, lamp=None):
        if "gate" in self.look:
            return self.gate(pos, a, f, closed)
        s, look, obs = self.s, self.look, []
        p, a, f = Vector((*pos, 0.0)), Vector((*a, 0.0)), Vector((*f, 0.0))
        add = lambda name, geo, rgb, rough=0.7: obs.append(self.solid(name, geo, self.paint(name, rgb, rough)))
        tall = s["POST_H"]
        block = lambda c, x, y, z0, z1: beam(c - a * (x / 2) + UP * ((z0 + z1) / 2), c + a * (x / 2) + UP * ((z0 + z1) / 2), y, z1 - z0)
        # 警報機: コンクリートの根元、縞の柱、頭のスピーカー
        add("crossing_foot", block(p, 0.85 * M, 0.85 * M, 0, 0.28 * M), grey(0.36))
        long = s["POST_STRIPE"] / M
        obs += self.striped("crossing_post", p + UP * 0.28 * M, UP, tall - 0.28 * M, s["POST_W"] / 2, [(c, long) for c in look["stripes"]])
        add("crossing_horn", cylinder(p + UP * tall, UP, 0.30 * M, 0.34 * M, r2=0.16 * M), grey(0.22))
        # X 字の標識: 柱の、画面の手前を向く側に 1 組だけ付ける（両側に付けると、ずれて重なり X に見えない）
        face = f if f.x - f.y > 0 else -f
        wide = Vector((1, 1, 0)).normalized()  # 画面の横の向き
        wide = (a + wide * (0.8 if a.dot(wide) > 0 else -0.8)).normalized()  # 板を約 20 度だけ画面の手前へ向ける（真横からでは X が潰れる）
        for sgn in (-1, 1):
            t = math.radians(s["SIGN_ANGLE"]) * sgn
            v = (wide * math.cos(t) + UP * math.sin(t)) * (s["SIGN_L"] / 2)
            q = p + UP * s["SIGN_Z"] + face * (0.28 + 0.03 * sgn) * M
            add("crossing_sign", beam(q - v, q + v, s["SIGN_T"], s["SIGN_W"]), look["sign"], 0.5)
        # 赤い灯 2 つ: 黒い丸い背板と、両面の灯
        c = p + UP * s["LAMP_Z"]
        gap = s["LAMP_GAP"]
        add("crossing_bar", beam(c - a * gap, c + a * gap, 0.12 * M), BLACK)
        glow = self.lamp(closed)
        for side in (-1, 1):
            q = c + a * side * gap
            add("crossing_disc", cylinder(q - f * (DISC_T / 2) * M, f, DISC_D / 2 * M, DISC_T * M, 12), BLACK)
            for face in (-1, 1):
                obs.append(self.solid("crossing_lamp", cylinder(q + f * face * (DISC_T / 2) * M, f * face, s["LAMP_SIZE"] / 2, LAMP_T * M, 10), glow))
        # 遮断機: 根元、箱、ふた、縞の帯、重り、竿
        g = p + a * s["GATE_IN"]
        bx, by, bz = s["GATE_BOX"]
        add("crossing_foot", block(g, bx + 0.2 * M, by + 0.2 * M, 0, 0.18 * M), grey(0.36))
        add("crossing_box", block(g, bx, by, 0.18 * M, bz), look["box"])
        add("crossing_lid", block(g, bx + 0.12 * M, by + 0.12 * M, bz, bz + 0.14 * M), tuple(v * 0.45 for v in look["box"]))
        pivot = g + UP * (bz - PIVOT_DROP * M)
        d = a if closed else UP
        obs += self.striped("crossing_arm", pivot, d, s["ARM_LEN"], s["ARM_W"] / 2, look["arm"], square=True)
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
        """制御の箱（線路の奥の側だけ。列車に掛からない）。警報機から道路と反対の側へ離して立てる（近いと、警報灯の後ろに重なる）"""
        a, f = Vector((*a, 0.0)), Vector((*f, 0.0))
        c = Vector((*pos, 0.0)) - a * CABINET_OFF * M
        block = lambda x, y, z0, z1, off=0.0: beam(c + f * off - a * (x / 2) + UP * ((z0 + z1) / 2), c + f * off + a * (x / 2) + UP * ((z0 + z1) / 2), y, z1 - z0)
        rgb = self.look["cabinet"]
        x, y, top = (v * M for v in CABINET)
        parts = [("crossing_foot", block(x + 0.2 * M, y + 0.2 * M, 0, 0.2 * M), grey(0.36)),
                 ("crossing_cabinet", block(x, y, 0.2 * M, top - 0.16 * M), rgb),
                 ("crossing_roof", block(x + 0.2 * M, y + 0.2 * M, top - 0.16 * M, top), tuple(v * 0.55 for v in rgb))]
        obs = [self.solid(n, g, self.paint(n, c, 0.7)) for n, g, c in parts]
        return obs

    # ---------------------------------------------------------------- 描く
    def layer(self, plain):
        def drawn(cname, obs_on, all_obs, mask=None, alpha=0):
            if cname.endswith(("_open_back", "_open_front")):  # 開いた絵の柱は、AMI の分け方（線路の奥・手前）でなく、道路の奥・手前で分ける
                obs_on = [ob for ob in all_obs if ob.get("open_layer") == cname.rsplit("_", 1)[1]]
                self.split += len(obs_on) > 0
            img = plain(cname, obs_on, all_obs, mask, alpha)
            if cname.endswith("_stop"):  # 停止線は AMI の白のまま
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
            if self.below_half is not None:  # 下の道の絵が見えるように、何も写さない（#1638）
                self.road = np.zeros(cell.shape[:2], bool)
                return np.zeros_like(cell)
            self.road = cell[..., 3] > 0
            if "gate" in self.look:  # 停止線が無いので、道の中央線は踏板まで残す
                return cell
            return erase(cell, *args)

        def assembly(pos, a, f, closed, lamp=None):
            obs = self.assembly(pos, a, f, closed, lamp)
            if "gate" not in self.look and pos in ami_way_hooks.cabinet_posts(s["_ASSEMBLIES"]):
                obs += self.cabinet(pos, a, f)
            if not closed:
                for ob in obs:
                    ob["open_layer"] = "front" if ami_way_hooks.open_front(a) else "back"
            return obs

        s.update(_deck=self.deck, _stop_lines=self.stop_lines, _assembly=assembly, _layer=self.layer(s["_layer"]), _erase_center=road_cell)
        if self.below_half is not None:
            over = s["_over"]

            def clear_over(dst, src):  # 透明な所の上では、重ねる絵の色のまま（黒と混ぜると、停止線の縁が暗くなる。#1638）
                out = over(dst, src)
                empty = dst[..., 3] == 0
                out[empty, :3] = src[empty, :3]
                return out

            s.update(_over=clear_over, PANEL_HALF=self.below_half)

        def check():
            if self.lit != (0 if "gate" in self.look else 8):  # 夏と雪 × 2 向き × 奥と手前の、閉じた絵
                raise SystemExit(f"[ami_way] 踏切の警報灯の光る色が入らない（8 枚のはずが {self.lit} 枚）")
            if self.split != 8:  # 同じく、開いた絵
                raise SystemExit(f"[ami_way] 踏切の開いた絵の柱が、道路の奥と手前に分かれない（8 枚のはずが {self.split} 枚）")
        return check


# ---------------------------------------------------------------- 運河の跳ね橋
LEAF_RGB = (0.0976, 0.0976, 0.0976)  # 起こした桁の路面の、描いた後の色（線形。画面で 88）。下りた床（96）より 1 段暗くして、折れ目が見えるようにする
# railing は欄干、girder は縁の桁、thick は欄干の太さ（m。道路は欄干が低いので、太くすると手すりの間が埋まる）。
# 道路の欄干は暗めにする。雪の絵で床の縁に積もる雪と同じ明るさになると、手前の欄干が雪の帯に紛れる（#1697）
DRAWBRIDGES = {"concrete": dict(railing={"road": grey(0.36), "rail": grey(0.56)}, girder=(0.10, 0.165, 0.225), thick={"road": 0.16, "rail": 0.28})}


def leaf_face():
    """起こした桁の路面の材質。立つと、日の当たる向きは道路より明るく、陰の向きは黒く見えるので、光によらず同じ色に描く（#988。色は下りた床に合わせる。#1657）"""
    import bpy
    name = "pak256_surface_leaf"
    found = bpy.data.materials.get(name)
    if found:
        return found
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    tree.nodes.clear()
    light, out = tree.nodes.new("ShaderNodeEmission"), tree.nodes.new("ShaderNodeOutputMaterial")
    light.inputs["Color"].default_value = (*LEAF_RGB, 1)
    tree.links.new(light.outputs[0], out.inputs["Surface"])
    return m


DECK = 96        # 道路の橋の床の明るさ（昼）。石畳の道の平均（約 97）に合わせる（#1657）
DECK_GRAIN = 8   # 粒の濃淡（8 段きざみの 1 段）
DECK_SEAM_STEP, DECK_SEAM_W = 3.3, 0.14  # 鋼板の合わせ目の間隔と太さ（タイル 1 辺 = 10）
DECK_JOINT_FROM, DECK_JOINT = 4.82, 128  # 床の両端の伸縮装置（道と床の切り替わる所）の内側の端と明るさ
DECK_SNOW = 232  # 雪の色（道の雪の絵の濃さに合わせて混ぜる）


def deck_texture(shape, way_dir):
    """道路の跳ね橋の床（鋼板に薄い舗装。白線なし）。道の種類によらず同じ床にする（橋は速さで選ばれ、道を見分けられない。#1657）。
    タイルの座標の縮尺（タイル 1 辺 = 10）は drawbridge_track と同じ（南北の s は符号が逆で、手前が正）。道路のセルの中心の行は shape の半分より 1px 上"""
    h, w = shape
    py, px = np.mgrid[0:h, 0:w]
    sx, sy = px + 0.5 - w / 2, py + 0.5 - (h / 2 - 1)
    x, y = (sx / 12.8 + sy / 6.4) / 2, (sy / 6.4 - sx / 12.8) / 2
    s = y if way_dir == "ns" else x  # 道に沿う向き
    deck = np.full(shape, DECK, np.int16)
    cx, cy = px // 2, py // 2
    mix = ((cx * 73856093) ^ (cy * 19349663)) % 997  # 2px の粒。位置だけで決め、描くたびに同じにする
    deck[mix < 120] = DECK - DECK_GRAIN
    deck[mix > 900] = DECK + DECK_GRAIN
    deck[(s % DECK_SEAM_STEP) < DECK_SEAM_W] = DECK - 2 * DECK_GRAIN
    deck[s > DECK_JOINT_FROM] = DECK_JOINT  # 手前の端だけ。奥の端は deck_cells が埋めた帯の外へ描く
    return deck


def deck_cells(func):
    """差し替え: 道路の橋が写す道路のセル（_road_cell）の色を、橋の床（deck_texture）に替える。形（不透明な画素）は道のセルのまま。
    雪のセルは、夏のセルより明るい分（道の雪の付き方）だけ白を混ぜる。
    奥の端の継ぎ目の板は、AMI が奥の辺の外を手前の画素で埋める帯（_fill_far_edge）の、いちばん外の 2px に描く
    （セルに描くと帯の内側に残り、奥だけ縁が二重に見える）。返す関数は当たったことを確かめる。"""
    done = set()
    fill = func.__globals__["_fill_far_edge"]

    def far_edge(img, way_dir, road=None):
        out = fill(img, way_dir, road)
        if road is None:
            return out
        filled = (img[..., 3] == 0) & (out[..., 3] > 0)
        outer = filled & ~np.roll(filled, 2, axis=0)
        if not outer.any():
            return out
        now = out[outer][:, :3].astype(np.float32).mean(-1)
        snow_left = np.clip((DECK_SNOW - now) / (DECK_SNOW - DECK), 0, 1)  # 雪の積もった分は板も白いまま
        joint = np.round((now + (DECK_JOINT - DECK) * snow_left) / DECK_GRAIN) * DECK_GRAIN
        out[..., :3][outer] = joint[:, None].astype(out.dtype)
        done.add(("far", way_dir))
        return out

    original = func.__globals__["_road_cell"]
    snow_rows = func.__globals__["CANAL_SNOW_ROWS"]

    def cell(path, row, col, stamp=None):
        pixels = original(path, row, col, stamp)
        if col not in (2, 3) or "_road_" not in os.path.basename(path):
            return pixels
        snow = row >= snow_rows
        way_dir = "ns" if col == 2 else "ew"
        deck = deck_texture(pixels.shape[:2], way_dir).astype(np.float32)
        if snow:
            summer = original(path, row - snow_rows, col, [])[..., :3].astype(np.float32).mean(-1)
            now = pixels[..., :3].astype(np.float32).mean(-1)
            weight = np.clip((now - summer) / np.maximum(DECK_SNOW - summer, 1), 0, 1)
            deck = deck + weight * (DECK_SNOW - deck)
        deck = (np.round(deck / DECK_GRAIN) * DECK_GRAIN).astype(pixels.dtype)
        pixels = pixels.copy()
        pixels[..., :3] = deck[..., None]
        done.add((way_dir, snow))
        return pixels

    func.__globals__["_road_cell"] = cell
    func.__globals__["_fill_far_edge"] = far_edge

    def check():
        if len(done) != 6:  # 夏と雪 × 2 向きのセルと、2 向きの奥の端
            raise SystemExit(f"[ami_way] 道路の跳ね橋の床の差し替えが当たらない: {sorted(map(str, done))}")

    return check


def drawbridge(func, look, road):
    """跳ね橋の部品の差し替え。形（床の幅・桁の軸・欄干の高さ）は AMI の値のまま、線路の欄干を画面で 2px の太さにし、跳ね上げた桁の裏に横桁と縦桁を描く。
    道路の橋は、写す道路の絵の代わりに deck_cells の床にする（白線は描かない）。func は canal_crossing_sheet。返すのは func に渡す引数。"""
    if look not in DRAWBRIDGES:
        raise SystemExit(f"[ami_way] 跳ね橋の look は {'・'.join(DRAWBRIDGES)}: {look}")
    s, look = func.__globals__, DRAWBRIDGES[look]
    if {"RAILING_W", "_layer", "_M_ASPHALT"} - set(s):
        raise SystemExit("[ami_way] 跳ね橋の部品の差し替えが当たらない（AMI の跳ね橋の作りが変わった）")
    s["RAILING_W"] = look["thick"]["road" if road else "rail"] * M
    s["_M_ASPHALT"] = leaf_face
    plain = s["_layer"]

    def layer(tag, *args, **kwargs):
        img = plain(tag, *args, **kwargs)
        if tag.endswith("_bankmask"):  # 岸に写す路面の範囲（不透明度 1 以上で見る）。2 値にすると、隣の升との境の 1 列が欠けて地面が透ける
            return img
        img[..., :3] = ami_way_hooks.level_track(img[..., :3], clear=(-1, -1, -1))
        img[..., 3] = np.where(img[..., 3] >= 128, 255, 0)  # 下の絵が透明の所で、透明の色と混ざって白い点になるのを防ぐ
        return img

    s["_layer"] = layer
    return dict(cut_edges=True, under_grid=True, railing_rgb=look["railing"]["road" if road else "rail"], girder_rgb=look["girder"])


# ---------------------------------------------------------------- 架線の柱
ZINC, WIRE, CONTACT = grey(0.40), grey(0.145), grey(0.115)  # 線は、AMI の茶色い線と同じ明るさの灰色（茶色だと、8 段の色で赤紫に寄る）
TRAM_WIRE, TRAM_CONTACT = grey(0.40), grey(0.34)  # 路面電車の線は、黒い舗装の上で見えるように明るい（AMI と同じくらい）
# 亜鉛めっきの鋼管。細い腕と斜めの支え、茶色のがいし。tone は柱、arm は腕、disc はがいし
MASTS = {
    "tube": dict(tone=ZINC, arm=ZINC, disc=(0.27, 0.095, 0.035)),
}


class Mast:
    """架線の片側の柱と腕。scope は AMI の catenary_parts.py の名前の表。柱の横の位置・上端・下端と、線の位置は AMI の値"""

    NAMES = ("cat_pole_mast", "cat_arm_mast", "cat_foot_mast", "cat_disc_mast")

    def __init__(self, scope, look):
        if look not in MASTS:
            raise SystemExit(f"[ami_way] 架線の look は {'・'.join(MASTS)}: {look}")
        self.s, self.name, self.look = scope, look, MASTS[look]

    @staticmethod
    def painted(look):
        """会社の色を入れる部品（柱・腕）の材質の名前の頭。土台のコンクリートと、がいしと線には付けない（#1708）。"""
        return (f"pak256_cat_{look}_pole", f"pak256_cat_{look}_arm")

    def pole(self, c, inward, u, d, k, merge):
        """c は柱の足元（高さ 0）、inward は線路の側への向き、u は柱から線路の中心まで、d は線路の向き"""
        z0, z1 = self.base, self.s["CAT_POLE_TOP"]
        r = self.width / 2
        return merge([cylinder(c + UP * z0, UP, r, z1 - z0, 10), cylinder(c + UP * z1, UP, r + 0.05 * M, 0.10 * M, 10)])

    def foot(self, c, inward, u, d, k, merge):
        return cylinder(c + UP * (self.base - 0.1 * M), UP, 0.52 * M, 0.42 * M, 8, r2=0.46 * M)

    def stay(self, u):
        """(腕の高さ, 斜めの支えの柱の側の高さ, 支えが腕に届く所の柱からの距離)"""
        top = self.s["CAT_POLE_TOP"] - self.s["CAT_BEAM_H"] / 2
        return top, top - 1.45 * M, min(u * 0.74, 4.2 * M)

    def arm(self, c, inward, u, d, k, merge):
        top, low, reach = self.stay(u)
        parts = [beam(c + UP * top, c + inward * (u + self.over) + UP * top, self.thick, MAST_ARM_H * M),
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
        self.width, self.thick = s["CAT_POLE_S"], s["CAT_BEAM_T"]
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
        self.width, self.thick = s["CAT_MAST_S"], s["CAT_MAST_ARM_T"]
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
