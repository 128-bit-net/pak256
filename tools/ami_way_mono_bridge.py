"""モノレールの橋の、高架の桁に足す部品（柱・門・橋台）と、桁を地面で切る処理（Blender の中で使う。#1222）。MIT License。

桁（ami_way_mono.Mono の高架の桁）はそのまま使い、ここは橋の描き分けの bridge_dress と橋脚のセルだけを受け持つ。
- 橋脚の絵は「1 段分の輪切り」で、本体が地面から床の高さ（way の高さ）まで同じ絵を積む。段ごとにくり返すので、基礎や地際の汚れは
  入れず、打ち継ぎの線を段の境と段の半分に引いて、積んだ境を打ち継ぎに見せる。上の面は抜く（積んだときに下の段の上の面が見えない）。
- way.json の pillar: "column" は桁の下の 1 本の角柱（2 升に 1 本）、"gate" は高架と同じ位置・太さの門の脚（毎升、両端）。
  門の梁と桁受けは段ごとにくり返せないので、床の絵の側に描く。脚は本体が床の高さまで積み、桁の下面より上へ出るので、
  門の柱も床の高さまで延ばして、梁へ斜めにつなぐ。
- 端（ramp・ramp2・start・start2）は、桁の地面より下の部分を切り、桁が地面から離れた所に、地面から立ち上がる台（橋台）を置く。
"""
import bmesh
import bpy
from mathutils import Vector

from ami_way_concrete import concrete, snowed
from sheetlib.core import clear_models, mesh_object

COLUMN = 1.05 / 2.64   # 角柱の半幅（描く単位。2.1m 角。桁の半幅 1.12m より内側で、上端が桁に隠れる）
COLUMN_CUT = 0.11      # 角柱の角の面取り（約 0.3m = 1.5px）
HAUNCH = 0.42          # 門の隅のハンチ（高架の門と同じ）
EAR = 0.95             # 床の高さの柱の頭から梁の上面へ下る斜めの長さ
LAP = 0.13             # 橋脚の 1 段を上へ延ばす重ね（2px）。段ちょうどで切ると、段の境で角の画素が欠ける
PAST = 0.06            # 門を升の辺の外へ出す長さ（1px）。辺ちょうどで切ると、隣の門との境に暗い点の線が出る
CRADLE = 0.25          # 橋台が桁の下面より上へ包む高さ
ABUT_GAP = 1.70        # 橋台の前の面を置く所の、桁の下のすき間（約 4.5m）。低いと、桁にぶら下がったくさびに見える
ABUT_REACH = 3.6       # 橋台の前の面の、升の中心から橋の側への限り（1 段の坂では、すき間が ABUT_GAP になる前にここで止める）
ABUT_LONG, ABUT_OUT = 1.20, 0.26  # 台の、橋に沿う長さと、桁の外の面からの出
FOOT_OUT, FOOT_H = 0.26, 0.24  # 台の基礎の、台の面からの出と、坂の上の側の地面からの高さ。上の面が見えて、地面に立つと分かる
PILLARS = ("column", "gate")


class Bridge:
    """mono は高架の桁の ami_way_mono.Mono、pillar は PILLARS のどれか"""

    def __init__(self, mono, pillar):
        self.mono, self.p, self.pillar = mono, mono.p, pillar
        self.step = self.p.H  # 1 段の高さ
        self.beam_bot = mono.ground + self.p.MONO_GATE_BEAM_BOT  # 門の梁の下面（高架と同じ高さ）
        self.hits = set()

    def pier_material(self):
        """高架の門の柱と同じ色・型枠。高さごとの明暗は付けず、模様は 1 段の周期にする"""
        s = self.step
        return concrete("pak256_mono_bridge_pier", self.mono.pier_rgb, cloud=0.035, lifts=(-s, -s / 2, 0.0, s / 2, s), lift_dark=0.16,
                        panel=dict(length=10 / 6, tone=0.04, line=0.20, width=0.09, at=10 / 12))

    # ---------------------------------------------------------------- 橋脚（1 段の輪切り）
    def legs(self, col):
        """橋脚の平面の多角形の一覧。col 0 は南北の橋、1 は東西の橋"""
        if self.pillar == "column":
            a, c = COLUMN, COLUMN - COLUMN_CUT
            return [[(a, -c), (a, c), (c, a), (-c, a), (-a, c), (-a, -c), (-c, -a), (c, -a)]]
        post, inner, half = self.mono.post, self.p.MONO_GATE_INNER, self.p.TILE / 2
        out = []
        for along in (half - post / 2, post / 2 - half):
            for across in (inner + post / 2, -inner - post / 2):
                x, y = (across, along) if col == 0 else (along, across)
                r = post / 2
                out.append([(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)])
        return out

    def draw_pier(self, col):
        """場面を橋脚だけにする。側面は地面から 1 段と LAP、上の面は抜き（holdout）"""
        clear_models()
        mat = self.pier_material()()
        for ring in self.legs(col):
            n = len(ring)
            verts = [Vector((x, y, z)) for z in (0.0, self.step + LAP) for x, y in ring]
            mesh_object("pier", verts, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], mat)
            lid = mesh_object("pier_lid", [Vector((x, y, self.step + LAP)) for x, y in ring], [tuple(range(n))], mat)
            lid.is_holdout = True
        self.hits.add(f"pier{col}")

    # ---------------------------------------------------------------- 床の絵に足す部品
    def add(self, obs, name, geo, make):
        ob = mesh_object(name, *geo, make())
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(ob.data)
        bm.free()
        ob["tall"] = True  # 桁と同じ層・同じ持ち分で描く
        obs.append(ob)

    def gate(self, c, o):
        """門 1 つ。梁・ハンチは高架の門と同じ。柱は 1 段下（橋脚の打ち継ぎの線）から床の高さまで"""
        a = self.p.MONO_GATE_INNER
        b, top, bot, h = a + self.mono.post, self.mono.bottom + self.p.MONO_ARM_EMBED, self.beam_bot, HAUNCH
        left = [(-b, -self.step), (-a, -self.step), (-a, bot - h), (-a + h, bot)]
        crown = [(b, LAP + 0.02), (a, LAP + 0.02), (a - EAR, top)]
        shape = left + [(-u, z) for u, z in reversed(left)] + crown + [(-u, z) for u, z in reversed(crown)]
        o, t, c = Vector((o.x, o.y, 0)), Vector((-o.y, o.x, 0)), Vector((c.x, c.y, 0))
        n = len(shape)
        verts = [c + o * (self.mono.post * s / 2 + PAST * (s > 0)) + t * u + Vector((0, 0, z)) for s in (-1, 1) for u, z in shape]
        return verts, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]

    def abutment(self, d, deck, ground):
        """橋台。桁を受ける台と、その基礎。どちらも下の辺は地面、上の面は水平。
        d は橋の側を向く向き、deck(s)・ground(s) は橋に沿う位置 s の way と地面の高さ（どちらも一次式）"""
        half = self.p.TILE / 2
        under = lambda s: deck(s) + self.mono.bottom - ground(s)  # 桁の下のすき間
        s2 = min(-half + (ABUT_GAP - under(-half)) * 2 * half / (under(half) - under(-half)), ABUT_REACH)
        s1, n = s2 - ABUT_LONG, Vector((d.y, -d.x, 0))

        def block(a, b, w, top):
            ring = [(a, ground(a)), (b, ground(b)), (b, top), (a, top)]
            verts = [d * s + n * u + Vector((0, 0, z)) for u in (-w, w) for s, z in ring]
            return verts, [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]

        w = self.mono.half + ABUT_OUT
        return self.p.merge([block(s1, s2, w, max(deck(s1), deck(s2)) + self.mono.bottom + CRADLE),
                             block(s1 - FOOT_OUT, s2 + FOOT_OUT, w + FOOT_OUT, max(ground(s1), ground(s2)) + FOOT_H)])

    def cut(self, ob, height):
        """ob の、地面 height(x, y)（平面）より下を取り除く"""
        z = height(0, 0)
        normal = Vector((z - height(1, 0), z - height(0, 1), 1)).normalized()
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=normal, clear_inner=True)
        bm.to_mesh(ob.data)
        bm.free()

    def dress(self, obs, path, end, slope, ground):
        """描き分けの bridge_dress に渡す関数（AMI の _track_sheet が、橋のセルごとに呼ぶ）"""
        snow = any(m and m.name.startswith("mono_snow") for ob in obs if ob.get("pname") == "mono_top" for m in ob.data.materials)
        self.hits.add((end, snow))
        pier, seat = self.pier_material(), self.mono.seat_material()
        if snow:
            pier, seat = snowed(pier, "pak256_mono_bridge_pier_snow"), snowed(seat, "pak256_mono_bridge_seat_snow")
        d = (Vector(path[-1]) - Vector(path[0])).normalized()
        d = Vector((d.x, d.y, 0))
        if not end:
            if self.pillar == "gate":
                for o in (d, -d):
                    c = o * (self.p.TILE / 2 - self.mono.post / 2)
                    self.add(obs, "bridge_gate", self.gate(c, o), pier)
                    self.add(obs, "bridge_seat", self.mono.seat((c + o * PAST).to_2d(), o.to_2d(), self.mono.bottom), seat)
            return
        level = lambda x, y: 0.0
        deck, land = (slope, level) if end == "ramp" else (level, ground)
        gap = lambda s: deck(d.x * s, d.y * s) - land(d.x * s, d.y * s)
        if gap(1) < gap(-1):
            d = -d
        for ob in obs:
            if not ob.get("solid"):  # solid は影だけの桁。カメラに写らない
                self.cut(ob, land)
        self.add(obs, "bridge_abutment", self.abutment(d, lambda s: deck(d.x * s, d.y * s), lambda s: land(d.x * s, d.y * s)), seat)

    def check(self):
        """差し替えが、平らな橋・2 種の端 × 夏・雪と、2 向きの橋脚に当たったことを確かめる"""
        want = {(end, snow) for end in (None, "ramp", "start") for snow in (False, True)} | {"pier0", "pier1"}
        if self.hits != want:
            raise SystemExit(f"[ami_way] モノレールの橋の部品が当たらない（AMI の _track_sheet の呼び方が変わった）: {sorted(map(str, want ^ self.hits))}")
