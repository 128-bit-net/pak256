"""高架の運河（canal_elevated）と運河の橋（canal_bridge）の、水槽・歩廊・欄干・橋の柱・橋台（Blender の中で使う。#1276）。MIT License。

水面・護岸・笠石は、地上の運河（AMI の canal_build。材質は ami_way_surface.install_canal）と同じ部品をそのまま使うので、地上の運河と継ぎ目なくつながる。
ここでは、その外側のコンクリートの部品だけを作る。形は「つながらない辺」と「つながる 2 辺のあいだの角」で決めるので、直線・曲がり・分岐・斜め・行き止まりが
同じ断面になる（斜めは AMI の運河と同じく 1/√2 に縮む）。

- 高さは水面が 0（橋の柱の部品だけは地面を 0 にして作り、置く高さで合わせる）。床の下面 SOFFIT は、下の道から 8.38m（道路・線路の高架の 9.18m より水の深さの分低い）
- 手前の欄干だけを手前の絵（船の後に描かれる）に分ける。奥の絵には、手前の欄干も描いておく（切り抜きの端で床がのぞかないように）。
  直線と行き止まりの dat は手前の絵を指さない（ami_way_hooks.canal_deck_dat。#1308）
- 橋の柱は本体が 1 段ずつ積む。高架の運河の橋脚と同じ形・位置（升の両端、道の中心の左右。台座は除く）にする（#1313）
- 隣の升の絵が上から重なる南と東の辺だけ、OVER はみ出させる（境の画素が半透明になって地面が透けるのを防ぐ）
長さは m で書き、描くときに AMI の単位（1 = 2.64m）にする。
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from ami_way_concrete import concrete, snowed
from ami_way_deck import JOINT, LAND_EDGE, WARM, Look

M = 1 / 2.64
TILE_M = 26.4
T = TILE_M / 2
OVER = 0.12              # 南・東の辺の外へ出す量（1px 弱）
OUT, WALL_IN, RAIL_H = 11.7, 11.4, 1.1  # 欄干の外の面・内の面・高さ
WALK_IN = 9.9            # 歩廊の内の端（笠石 9.5〜10.0 の下にもぐらせる）
EDGE_D = 0.4             # 床の縁の厚み
SOFFIT = -2.4            # 水槽の下面。水の深さの分、道路の高架（床の板と桁で 1.6）より厚くする（#1313）
BODY = 11.1              # 水槽の横の面（道路の高架の桁と同じ半幅）
LEG_ALONG = 2.0          # 橋の柱の、橋に沿う長さ。高架の運河の橋脚（way.json の pier.along）と同じで、升の両端に立てる
LEG = T - LEG_ALONG      # 橋の柱の、升の中心の側の面
LEG_U = (8.9, 11.5)      # 橋の柱の、橋を横切る向きの範囲（高架の橋脚と同じく、中心 10.2・幅 2.6）
# 柱頭の段（広げる幅・下・上。AMI の単位。上下は水槽の下面から）。ami_way_deck.install_piers が高架の橋脚に足すのと同じ。
# 台座は付けない。本体は橋の柱の同じ絵を段ごとに積むので、2 段の橋で柱の中ほどに台座の段が出る
HEAD = ((0.07, -0.42, -0.22), (0.16, -0.22, 0.01))
LAP = 0.15               # 柱の 1 段の絵を、上の段へ重ねる量
FILL = 11.4              # 橋の端の躯体の横の面
CUTOFF = 110             # これより薄い画素は透明にする（輪郭が外へ太らないように）
SIDES = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}
TURN = {"e": 0, "n": 1, "w": 2, "s": 3}  # 東向きに作った部品を回す回数（90 度ずつ）
STARTS = "nsew"          # 橋のシートの行 3 の列の並び（AMI の BRIDGE_STARTS）
SNOW = (0.828, 0.905, 0.985)  # 歩廊の雪（道路の高架の歩道と同じ）


def grey(v):
    return tuple(v * t for t in WARM)


def is_near(x, y):
    """外向きの向き (x, y) の壁が、水面より手前（画面の下の側）か。カメラは南東。画面で縦に延びる斜めの壁は、船と重ならないので奥にする"""
    return x - y > 1e-6


def rows(*pairs):
    return [(z * M, k) for z, k in pairs]


class Deck:
    """部品の材質と形。canal は AMI の sheetlib の canal の名前空間、core は sheetlib の core"""

    def __init__(self, canal, core, wall_parts):
        self.canal, self.core = canal, core
        h, n = RAIL_H, "pak256_deck_canal_"
        self.floor = concrete(n + "floor", grey(0.50), cloud=0.04, top_grid=(2.5, 0.08, 0.14))
        self.floor_snow = snowed(self.floor, n + "floor_snow", SNOW)
        self.gutter = concrete(n + "gutter", grey(0.24), cloud=0.0)
        self.wall = concrete(n + "wall", grey(0.62), cloud=0.0, joint=dict(JOINT, inset=0.0, dark=0.55), panel=dict(length=2.5, tone=0.0, line=0.18, width=0.09),
                             bands=rows((0, 0.80), (0.3, 0.92), (h - 0.42, 0.96), (h - 0.34, 0.68), (h - 0.30, 0.68), (h - 0.28, 1.10), (h, 1.16)))
        self.edge = concrete(n + "edge", grey(0.58), cloud=0.0, joint=dict(JOINT, inset=0.0, dark=0.55),
                             bands=rows((-EDGE_D, 0.62), (-EDGE_D + 0.1, 0.96), (-0.15, 1.0), (-0.1, 0.6), (0, 0.58)))
        self.tank = concrete(n + "tank", grey(0.52), cloud=0.03, joint=dict(JOINT, inset=0.0, dark=0.55), panel=dict(length=2.5, tone=0.03, line=0.24, width=0.09),
                             bands=rows((SOFFIT, 0.74), (SOFFIT + 0.15, 0.98), (-0.95, 0.94), (-0.6, 0.64), (-EDGE_D, 0.52)))
        # 橋の柱は、高架の運河の橋脚と同じ材質。高さは地面が 0（柱の部品は地面を 0 にして作り、置く高さで合わせる）
        look = Look((0, 0, 1.0, wall_parts.BASE_H, wall_parts.ELEV_BODY_D), True, False)
        self.under = wall_parts.ELEV_STEPS * core.H + SOFFIT * M
        self.pier, self.seat = look.pier(self.under, legs=(sum(LEG_U) / 2 * M,)), look.seat()
        self.abutment = concrete(n + "abutment", grey(0.50), cloud=0.03, panel=dict(length=2.5, tone=0.03, line=0.20, width=0.09),
                                 lifts=tuple(1.35 * M * i for i in range(1, 7)), lift_dark=0.14)
        self.post = concrete(n + "post", grey(0.60), cloud=0.0,
                             bands=rows((0, 0.8), (0.4, 0.96), (0.95, 0.96), (1.05, 0.70), (1.1, 1.08), (1.45, 1.14)))

    # ------------------------------------------------------------ 形の道具
    def solid(self, name, ring, a, b, make, axis):
        """平面の輪 ring を a から b へ押し出す。axis が x なら ring は (y, z)、y なら (x, z)、z なら (x, y)"""
        put = {"x": lambda p, q, t: (t, p, q), "y": lambda p, q, t: (p, t, q), "z": lambda p, q, t: (p, q, t)}[axis]
        n = len(ring)
        verts = [tuple(v * M for v in put(p, q, t)) for t in (a, b) for p, q in ring]
        faces = [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
        ob = self.core.mesh_object(name, verts, faces, make())
        edit(ob, lambda bm: bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]))
        return ob

    def box(self, name, x0, x1, y0, y1, z0, z1, make):
        y0, y1 = sorted((y0, y1))
        return self.solid(name, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1, make, "x")

    def ring(self, name, cell, u0, u1, z0, z1, make):
        """水路に沿う帯（中心から u0〜u1）。AMI の笠石と同じ作り方なので、どの形の升でも笠石と平行になる"""
        half = TILE_M / 2
        return self.canal["_shell"](name, cell, (half - u1) * M, z0 * M, z1 * M, make(), (half - u0) * M, None, self.canal["CANAL_PAD"])

    def rails(self, cell):
        """欄干を、外向きの向きごとに分けて作る。(奥の部品, 手前の部品)"""
        far, near = [], []

        def add(outward, x0, x1, y0, y1):
            (near if is_near(*outward) else far).append(self.box("rail", x0, x1, y0, y1, 0.0, RAIL_H, self.wall))

        reach = T + 1.0
        if cell in self.canal["_DIAG_CORNERS"]:
            for dx, dy in self.canal["_DIAG_CORNERS"][cell]:
                frame = [(-reach, -reach), (reach, -reach), (reach, reach), (-reach, reach)]
                for sign, a, b in ((-1, T - OUT, T - WALL_IN), (1, TILE_M - T + WALL_IN, TILE_M - T + OUT)):
                    poly = self.canal["_clip"](self.canal["_clip"](frame, -dx, -dy, -a), dx, dy, b)
                    if len(poly) >= 3:
                        ob = self.solid("rail", poly, 0.0, RAIL_H, self.wall, "z")
                        (near if is_near(sign * dx, sign * dy) else far).append(ob)
            return far, near
        arms = self.canal["exits_of"](cell)
        for d, (ox, oy) in SIDES.items():
            if d in arms:
                continue
            beside = ("s", "n") if ox else ("w", "e")  # 辺に沿う向きの、小さい側と大きい側
            lo, hi = (-reach if beside[0] in arms else -OUT), (reach if beside[1] in arms else OUT)
            across = sorted((WALL_IN * (ox + oy), OUT * (ox + oy)))
            add((ox, oy), *((*across, lo, hi) if ox else (lo, hi, *across)))
        for a, (ax, ay) in SIDES.items():  # つながる 2 辺のあいだの角
            for b, (bx, by) in SIDES.items():
                if a in arms and b in arms and ax * bx + ay * by == 0:  # 腕 a の、辺 b の側の壁
                    along, across = sorted((WALL_IN * (ax + ay), reach * (ax + ay))), sorted((WALL_IN * (bx + by), OUT * (bx + by)))
                    add((bx, by), *((*along, *across) if ax else (*across, *along)))
        return far, near

    def deck(self, cell, snow, body=True):
        """水槽と歩廊と欄干。(奥の部品, 手前の欄干)。body は床の下の水槽を付けるか（橋の端では躯体が代わる）"""
        obs = [self.ring("walk", cell, WALK_IN, WALL_IN, -EDGE_D, 0.02, self.floor_snow if snow else self.floor),
               self.ring("edge", cell, WALL_IN - 0.02, OUT, -EDGE_D, 0.0, self.edge)]
        if not snow:
            obs.append(self.ring("gutter", cell, WALL_IN - 0.25, WALL_IN, -0.1, 0.035, self.gutter))
        if body:
            inset = (T - BODY) * M
            obs.append(self.canal["_joined"]("tank", self.canal["canal_water_pieces"](cell, inset, self.canal["CANAL_PAD"]),
                                             SOFFIT * M, (-EDGE_D + 0.02) * M, self.tank()))
        far, near = self.rails(cell)
        return obs + far, near

    def lids(self, arms):
        """つながる南・東の辺で、水面より下の端の面（日陰で暗い）を抜く板。橋の端と高架の道は、地面の道より後に描かれるので、
        辺の外へ OVER 出した分の端の面が、隣の地上の運河の水の上に暗い線で残る"""
        obs, at = [], T + OVER + 0.005  # 端の面に付ける。離すと、手前の側の壁の端まで斜めに隠れて、継ぎ目に切れ目ができる
        for d in arms:
            if d not in "se":
                continue
            x, y = SIDES[d]
            for half, z0, z1 in ((OUT, -EDGE_D, 0.0), (BODY, SOFFIT, -EDGE_D)):  # 床の縁と、その下の水槽
                box = (at, at + 0.002, -half, half) if x else (-half, half, -at - 0.002, -at)
                ob = self.box("lid_end", *box, z0, z1, self.pier)
                ob.is_holdout, ob.visible_shadow = True, False
                obs.append(ob)
        return obs

    # ------------------------------------------------------------ 橋（東西の橋として作り、turned が回す）
    def legs(self, a, b, z0, z1):
        return [self.box("leg", a, b, s * LEG_U[0], s * LEG_U[1], z0, z1, self.pier) for s in (-1, 1)]

    def seats(self, a, b, blocks):
        """柱の柱頭。blocks は (広げる幅, 下, 上)（AMI の単位。上下は地面から）。升の辺の側へは広げない（隣の升の柱と合わせて 1 本になる）"""
        obs = []
        for grow, z0, z1 in blocks:
            g = grow / M
            x0, x1 = max(a - g, -T), min(b + g, T)
            obs += [self.box("seat", x0, x1, s * (LEG_U[0] - g), s * (LEG_U[1] + g), z0 / M, z1 / M, self.seat) for s in (-1, 1)]
        return obs

    def heads(self):
        """平らな升の床の下の、柱の頭と、床から 1 段下までの柱（その下は本体が柱の絵を積む）。高さは地面が 0"""
        obs, step, under = [], self.core.H, self.under
        for a, b in ((-T, -LEG), (LEG, T + OVER)):
            obs += self.legs(a, b, step / M, (under - 0.01) / M)
            obs += self.seats(a, b, [(grow, under + z0, under + z1) for grow, z0, z1 in HEAD])
        return obs

    def column(self, turn):
        """橋の柱の 1 段の輪切り。下端は地面（0）で、上の面は抜き（holdout）"""
        obs, step = [], self.core.H / M
        # 西・北の端は OVER 内側で止める（辺の上の画素が、先に描かれた隣の升の水面に点で出る。隣の升の柱がそこまで延びて覆う）
        for a, b in ((OVER - T, -LEG), (LEG, T + OVER)):
            obs += self.legs(a, b, 0.0, step + LAP)
            for s in (-1, 1):
                lid = self.box("lid", a, b, s * LEG_U[0], s * LEG_U[1], step + LAP, step + LAP + 0.01, self.pier)
                lid.is_holdout = True
                obs.append(lid)
        turned(obs, turn)

    def newels(self):
        """陸の側の辺の親柱（橋は東へ延びる）。[(外向きの向き, 部品)]"""
        return [((0, s), self.box("post", -T, 1.1 - T, s * (WALL_IN - 0.2), s * (OUT + 0.12), 0.0, 1.45, self.post)) for s in (-1, 1)]

    def abutments(self, top, ground):
        """橋の端の、床の下を地面まで埋める躯体と、橋の側の柱型。top・ground は橋に沿う位置の、床の高さと地面の高さ"""
        ring = [(-T, ground(-T)), (T, ground(T)), (T, top(T) - EDGE_D + 0.02), (-T, top(-T) - EDGE_D + 0.02)]
        obs = [self.solid("fill", ring, -FILL, FILL, self.abutment, "y")]
        for s in (-1, 1):
            obs.append(self.box("tip", LEG, T, s * (FILL - 0.5), s * (FILL + 0.2), ground(T), top(LEG) - EDGE_D + 0.02, self.pier))
        return obs


def edit(ob, change):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    change(bm)
    bm.to_mesh(ob.data)
    bm.free()


def turned(obs, times):
    """部品の形を、z 軸のまわりに 90 度 × times 回す（材質は部品の座標で模様を決めるので、物でなく形を回す）"""
    for ob in obs:
        ob.data.transform(Matrix.Rotation(times * math.pi / 2, 4, "Z"))
        ob.data.update()


def cut(ob, point, normal):
    """平面の normal の側を取り除き、切り口をふさぐ"""
    def change(bm):
        got = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=point, plane_no=normal, clear_outer=True)
        edges = [e for e in got["geom_cut"] if isinstance(e, bmesh.types.BMEdge) and e.is_boundary]
        if edges:
            bmesh.ops.triangle_fill(bm, edges=edges, use_beauty=True, use_dissolve=False)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    edit(ob, change)


def trim(ob, land=None):
    """升の外を切る。隣の絵が後から重なる南・東の辺だけ OVER 外まで残す。land は陸の側の辺の向き（橋の端の床は、そこで止める）"""
    for d, (x, y) in SIDES.items():
        reach = T + (OVER if d in "se" and (x, y) != land else 0.0)
        cut(ob, Vector((x, y, 0)) * reach * M, Vector((x, y, 0)))


def beyond(rail, d):
    """欄干 rail の、辺 d の外へ続く部分の写し。カメラには写さず影だけを落とす（隣の升の欄干の影が無いと、升の境で歩廊に明るい点が出る）"""
    ob = rail.copy()
    ob.data = rail.data.copy()
    ob.name = "shade"
    bpy.context.scene.collection.objects.link(ob)
    out = Vector((*SIDES[d], 0))
    cut(ob, out * (T + 0.01) * M, -out)
    ob.visible_camera = False
    return ob


class Sheet:
    """シートを描く。R は AMI の描く道具、bridge は橋か"""

    def __init__(self, R, name, bridge):
        from sheetlib import cells, core, wall_parts
        self.R, self.name, self.bridge = R, name, bridge
        self.core, self.cells = core, cells
        self.canal = R.canal_sheet.__globals__
        self.part = Deck(self.canal, core, wall_parts)
        self.levels = wall_parts.ELEV_STEPS
        self.scene = bpy.context.scene

    def water(self, cell, snow):
        """地上の運河と同じ、水面・護岸・笠石。地面の抜き（holdout）は使わない"""
        kept = []
        for ob in self.canal["canal_build"](cell, None, snow, self.canal["ROAD_STYLE"], None):
            if ob.name.startswith(("canal_water", "canal_wall", "canal_coping")):
                kept.append(ob)
            else:
                bpy.data.objects.remove(ob, do_unlink=True)
        for ob in kept:  # 床の下面から下へ出さない
            cut(ob, Vector((0, 0, (SOFFIT + 0.02) * M)), Vector((0, 0, -1)))
        if len(kept) != 3:
            raise SystemExit("[ami_way] 運河の水面・護岸・笠石がそろわない（AMI の canal_build の部品の名前が変わった）")
        return kept

    def shoot(self, cname, visible=None):
        """今の場面を描き、輪郭の薄い画素を捨てる。visible があれば、その部品だけを写す"""
        for ob in self.scene.objects:
            if ob.type == "MESH":
                ob.hide_render = visible is not None and ob not in visible
        # 部品のマスク（ami_way_deck.own_mask）が包んだ render_cell を通す
        path = self.R.track_sheet.__globals__["render_cell"](cname)
        img = self.cells.load_rgba8(path).copy()
        img[..., 3] = (img[..., 3] >= CUTOFF) * 255
        self.cells.save_rgba(path, img)
        return path

    def lift(self, path, cname, parts):
        """parts を、床の影の無い光で描き直して path の絵に重ねる。橋の柱の絵（column）も床の無い場面で描くので、床の下の 1 段だけ暗いと継ぎ目が見える"""
        others = [ob for ob in self.scene.objects if ob.type == "MESH" and ob not in parts]
        for ob in others:
            ob.is_holdout, ob.visible_shadow = True, False
        bare = self.cells.load_rgba8(self.shoot(cname + "_lit", others + parts))
        for ob in others:
            ob.is_holdout, ob.visible_shadow = False, True
        img = self.cells.load_rgba8(path).copy()
        img[bare[..., 3] > 0] = bare[bare[..., 3] > 0]
        self.cells.save_rgba(path, img)

    def pair(self, cname, near):
        return self.shoot(cname), self.shoot(cname + "_near", near)

    def flat(self, cname, cell, slope, snow):
        """平らな升と坂の升"""
        self.core.clear_models()
        wet = self.water(cell, snow)
        obs, near = self.part.deck(cell, snow)
        lids, heads = self.part.lids(self.canal["exits_of"](cell)), []
        if self.bridge:
            heads = self.part.heads()
            turned(heads, 0 if cell == "ew" else -1)  # −1 は、東へ延ばした分（OVER）が南へ来る向き
        shades = [beyond(ob, d) for ob in obs + near if ob.name.startswith("rail") for d in self.canal["exits_of"](cell)]
        for ob in heads:  # 柱は地面を 0 にして作る（水面は地面から 2 段上）
            ob.location.z = -self.levels * self.core.H
        for ob in wet + obs + near + heads + shades + lids:
            if slope:
                self.core.apply_slope(ob, slope)
            if ob not in shades + lids:
                trim(ob)
        images = self.pair(cname, near)
        if heads:
            self.lift(images[0], cname, heads)
        return images

    def end(self, cname, start, toward, steps, snow):
        """橋の端。toward は橋の延びる向き、steps は段の数。start は坂から始まる端（床は平らで、地面が橋の側へ下がる）、ほかは平地からの坂"""
        self.core.clear_models()
        (dx, dy), step = SIDES[toward], self.core.H / M
        axis = "ew" if dx else "ns"
        rise = lambda s: steps * step * (s + T) / (2 * T)      # 橋に沿う位置 s（m）での坂の高さ
        full = steps * step
        top, ground = (lambda s: full, lambda s: full - rise(s)) if start else (rise, lambda s: 0.0)
        wet = self.water(axis, snow)
        obs, near = self.part.deck(axis, snow, body=False)
        lids = self.part.lids(axis)
        shades = [beyond(ob, toward) for ob in obs + near if ob.name.startswith("rail")]
        for ob in wet:
            trim(ob)
        for ob in obs + near:
            trim(ob, land=(-dx, -dy))
        for (ox, oy), post in self.part.newels():
            turned([post], TURN[toward])
            for _ in range(TURN[toward]):
                ox, oy = -oy, ox
            (near if is_near(ox, oy) else obs).append(post)
        for ob in wet + obs + near + shades + lids:
            if start:
                ob.location.z += full * M      # 模様の高さが変わらないように、形でなく置く高さを上げる
            else:
                self.core.apply_slope(ob, lambda x, y: rise((x * dx + y * dy) / M) * M)
        fill = self.part.abutments(top, ground)
        turned(fill, TURN[toward])
        # 地面より下を切る。水面は陸の側の辺で地面と同じ高さなので、欠けないように少し下で切る
        lean = (ground(T) - ground(-T)) / (2 * T)
        for ob in wet + obs + near + fill:
            low = 0.2 if ob in wet else 0.0
            cut(ob, Vector((0, 0, (ground(0.0) - low) * M - ob.location.z)), Vector((lean * dx, lean * dy, -1)).normalized())
        bpy.context.view_layer.update()
        obs += fill
        if not start:
            return self.pair(cname, near)
        # 坂から始まる端は、本体が坂の段の数だけ絵を上へずらして描く（bruecke_t::calc_image の get_weg_yoff）ので、絵をその分下げて写す。
        # 形を下げないのは、躯体の打ち継ぎと柱型の帯の模様が高さで決まるため
        anchor = self.canal["ROAD_CY"]
        self.core.set_anchor(anchor + steps * self.core.CELL // 16)      # 1 段は 1 升の幅（セルの半分）の 1/8
        images = self.pair(cname, near)
        self.core.set_anchor(anchor)
        return images

    def draw(self):
        from sheet_rows import WAY_FRONT_ROW, WAY_FRONT_SNOW_ROWS
        self.core.set_anchor(self.canal["ROAD_CY"])
        out = {}
        for snow in (False, True):
            tag, down = f"{self.name}{'_snow' if snow else ''}_", WAY_FRONT_SNOW_ROWS if snow else 0

            def put(row, col, images):
                for shift, path in zip((0, WAY_FRONT_ROW), images):
                    out[(row + down + shift, col)] = path

            if not self.bridge:
                for (row, col), (cell, slope) in self.canal["_jobs"]().items():
                    put(row, col, self.flat(tag + cell, cell, slope, snow))
                continue
            for col, cell in ((2, "ns"), (3, "ew")):
                put(0, col, self.flat(tag + cell, cell, None, snow))
            for steps, first in ((1, 0), (2, 5)):
                for col, cell in enumerate(("up12", "up9", "up3", "up6")):
                    land = LAND_EDGE[cell]
                    toward = next(d for d, v in SIDES.items() if v == (-land[0], -land[1]))
                    put(1, first + col, self.end(f"{tag}{cell}_{steps}", False, toward, steps, snow))
                for col, toward in enumerate(STARTS):
                    put(3, first + col, self.end(f"{tag}start_{toward}_{steps}", True, toward, steps, snow))
        if self.bridge:
            for col, turn in ((0, -1), (1, 0)):  # 列 0 は南北の橋（backpillar[s]）、列 1 は東西の橋（[w]）
                self.core.clear_models()
                self.part.column(turn)
                out[(2, col)] = self.shoot(f"{self.name}_pier{col}")
        out[(0, 1)] = out[(0, 2)]  # カーソルは後で icons.py が書く
        self.cells.make_sheet(out, 2 * WAY_FRONT_SNOW_ROWS, 10, self.R.sheet_path(self.name + ".png"))


def install(R, name, bridge):
    """シートを描く関数を返す。運河の材質（install_canal）と、部品のマスク（own_mask）を当てた後に呼ぶ"""
    return lambda: Sheet(R, name, bridge).draw()
