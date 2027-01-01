"""線路の車両の世代 3（ディーゼル機関車 3 形・電気機関車 3 形・電車 3 形。#1791）が共有する部品。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る）。
車体は「高さごとの前面の位置 face(z)」と、前が弓なりの平面の輪郭の凸包で作る。同じ輪郭を少し外へ出して高さと前後の範囲を
切った `wrap` が、前面から側面へ回り込む黒い窓の面・会社の色の縁取りになる（板を貼り合わせた継ぎ目が出ない）。
座標はモデルの座標（親のローカル。m）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import math

import bmesh

from common import PLAYER_UNDER, box, cyl, keep_color, light_mat, mat
from gap import GAP_TRIM_M
from roof_parts import FANBOX, SLOT, VENT, roof_mat
from vehicle_parts import extrude_roof, hull, roof_profile, side_y

SEG = 9   # 前の弓なりの片側の分割


def materials(prefix, **roof):
    """世代 3 の共通の材質。roof は屋根の継ぎ目・煤（roof_parts.roof_marks の seams・soot・origin）"""
    def q(name, color, **kw):
        return mat(f"{prefix}_{name}", color, **kw)
    m = {
        "body": q("body", PLAYER_UNDER, rough=0.42, spec=0.6),       # 会社の色1（player_paint で面の向きごとの段に替える）
        "door": q("door", PLAYER_UNDER, rough=0.5),                  # 戸（2 段下）
        "panel": q("panel", PLAYER_UNDER, rough=0.5),                # 格子の枠・継ぎ目（1 段下）
        "slit": q("slit", PLAYER_UNDER, rough=0.5),                  # 格子の暗い横線
        "silver": q("silver", (0.72, 0.713, 0.678), rough=0.4, spec=0.5),      # 電車の銀の車体（空の青みの分だけ青を引く。屋根の灰より明るく）
        "silver_d": q("silver_d", (0.56, 0.554, 0.528), rough=0.45, spec=0.5),  # 電車の戸（車体より少しだけ暗く。暗いと銀の面が戸ごとに途切れて見える）
        "light": q("light", (0.60, 0.595, 0.56), rough=0.5, spec=0.5),        # 淡い灰の帯
        "roof": roof_mat(f"{prefix}_roof", **roof),
        "cover": q("cover", FANBOX, rough=0.6, spec=0.3),            # 屋根の機器の箱
        "pale": q("pale", VENT, rough=0.6, spec=0.3),                # 屋根の機器のうち明るい物
        "slot": q("slot", SLOT, rough=0.7),
        "bar": keep_color(q("bar", (0.55, 0.545, 0.52), rough=0.5)),  # 手すり
        "mask": q("mask", (0.014, 0.015, 0.018), rough=0.3, spec=0.5),         # 前面の黒い面
        "fglass": q("fglass", (0.075, 0.108, 0.14), rough=0.1, spec=0.5),      # 前の窓（空を映す）
        "glass": q("glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25),
        "dark": q("dark", (0.02, 0.02, 0.022), rough=0.7),
        "frame": q("frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08)),
        "deck": q("deck", (0.10, 0.10, 0.105), rough=0.6, noise=(4.0, 0.06)),
        "bogie": q("bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1)),
        "tank": q("tank", (0.075, 0.075, 0.08), rough=0.6),
        "steel": q("steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9),
        "bellows": q("bellows", (0.035, 0.035, 0.04), rough=0.8),
        "panto": q("panto", (0.035, 0.037, 0.043), rough=0.5, metal=0.4),
        "insul": q("insul", (0.42, 0.40, 0.36), rough=0.4, spec=0.5),
        "lamp": keep_color(q("lamp", (0.80, 0.78, 0.68), rough=0.25, spec=0.6)),
        "tail": keep_color(q("tail", (0.34, 0.035, 0.028), rough=0.3, spec=0.5)),
    }
    m["lamp_lit"], m["tail_lit"] = light_mat(m["lamp"], "lamp"), light_mat(m["tail"], "tail")
    m["window"] = light_mat(m["glass"], "window")
    return m


class Shell:
    """前後対称の車体の外形。L 長さ・hw 半幅・face(z) 前面の真ん中の x（0 以下）・bow 前面の弓なりの深さ・e 弓なりの指数（大きいほど角張る）"""

    def __init__(self, P, L, hw, face, bow, e):
        self.P, self.L, self.hw, self.face, self.bow, self.e = P, L, hw, face, bow, e

    def x(self, y, z, off=0.0, sgn=1):
        """前（sgn = +1）か後ろ（−1）の面の、横の位置 y・高さ z での x（外へ off）"""
        t = min(1.0, abs(y) / (self.hw + off))
        v = self.face(z) + off - self.bow * (1 - (1 - t ** self.e) ** (1 / self.e))
        return v if sgn > 0 else -self.L - v

    def half(self, z, off=0.0, hw=None):
        """前の端の輪郭の点 (x, y, z)。hw を渡すと、その半幅まで絞った輪郭（屋根の肩の丸み）"""
        w = (self.hw if hw is None else hw) + off
        out = []
        for i in range(-SEG, SEG + 1):
            a = math.pi / 2 * i / SEG
            s, c = math.copysign(abs(math.sin(a)) ** (2 / self.e), a), abs(math.cos(a)) ** (2 / self.e)
            out.append((self.face(z) + off - self.bow * (1 - c), w * s, z))
        return out

    def _both(self, pts):
        return pts + [(-self.L - x, y, z) for x, y, z in pts]

    def full(self, name, zs, m, off=0.0):
        """両端まで続く車体・帯（高さ zs の輪郭の凸包）"""
        return hull(name, self._both([p for z in zs for p in self.half(z, off)]), m, self.P)

    def wrap(self, name, sgn, z0, z1, back, m, off, back1=None, n=4):
        """端の面から側面へ、x = back（下の端。上の端は back1）まで回り込む面。back は車体が全幅になる x より後ろに置く"""
        back1 = back if back1 is None else back1
        pts = []
        for i in range(n + 1):
            t = i / n
            z, xb = z0 + (z1 - z0) * t, back + (back1 - back) * t
            pts += [p for p in self.half(z, off) if p[0] > xb] + [(xb, s * (self.hw + off), z) for s in (-1, 1)]
        if sgn < 0:
            pts = [(-self.L - x, y, z) for x, y, z in pts]
        return hull(name, pts, m, self.P)

    def roof(self, name, eave, top, m, cut, n=4.0, segs=12, grow=0.0):
        """丸い断面の屋根（肩 eave から頂 top。端は face(z) に沿って下がる）。cut は端の丸い部分が終わる x。
        端と真ん中を別の物にする（1 つの凸包だと、端の傾いた面の法線が全長に補間されて、屋根に斜めの筋が出た）。
        真ん中は gap.trim_ends で動かないので、端が寄る分だけ先に短くしておく"""
        prof = roof_profile(self.hw + grow, eave, top - eave, n, segs)
        extrude_roof(name, prof, -self.L - cut + GAP_TRIM_M, cut - GAP_TRIM_M, m, self.P)
        pts = [(cut, y, z) for y, z in prof]
        for y, z in prof[:segs + 1]:
            pts += self.half(z, grow, max(-y - grow, 0.02))
        for tag, fx in (("f", lambda x: x), ("r", lambda x: -self.L - x)):
            o = hull(f"{name}{tag}", [(fx(x), y, z) for x, y, z in pts], m, self.P, smooth=True)
            bm = bmesh.new()
            bm.from_mesh(o.data)
            for e in bm.edges:   # 切り口と下の面は、上の面の陰に混ぜない
                if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(40):
                    e.smooth = False
            bm.to_mesh(o.data)
            bm.free()

    def panel(self, name, sgn, y0, y1, z0, z1, m, off, r=0.0, depth=0.05):
        """前面の弓なりに沿う板（面から外へ off）。r は四隅の丸め"""
        rows = [z0 + (z1 - z0) * j / 6 for j in range(7)]
        if r:
            rows += [e for k in range(1, 6) for d in (r * (1 - math.sin(math.pi / 2 * k / 6)),) for e in (z0 + d, z1 - d)]
        pts = []
        for z in rows:
            d = min(z - z0, z1 - z)
            cut = r - math.sqrt(max(0.0, r * r - (r - d) ** 2)) if d < r else 0.0
            a, b = y0 + cut, y1 - cut
            for i in range(9):
                y = a + (b - a) * i / 8
                pts += [(self.x(y, z, o, sgn), y, z) for o in (-depth, off)]
        return hull(name, pts, m, self.P)


def side(P, name, s, hw, x0, x1, z0, z1, m, out=0.02, depth=0.03, bevel=0.0):
    """側面 s に貼る板。out = 面から外へ出る量"""
    y0, y1 = side_y(s, hw, -depth, out)
    return box(name, min(x0, x1), max(x0, x1), y0, y1, z0, z1, m, bevel=bevel, parent=P)


def bogie(P, m, tag, c, axles, r, frame_y):
    """台車（中心 c）。axles は軸の位置（中心から）、frame_y は側枠の内と外（片側）"""
    reach = max(axles)
    for s in (-1, 1):
        y0, y1 = side_y(s, frame_y[0], 0.0, frame_y[1] - frame_y[0])
        box(f"sf{tag}{s}", c - reach - 0.5, c + reach + 0.5, y0, y1, 0.52, 0.93, m["bogie"], bevel=0.05, parent=P)
        for k in axles:
            ya, yb = side_y(s, frame_y[1], -0.03, 0.02)
            box(f"ab{tag}{s}{k}", c + k - 0.22, c + k + 0.22, ya, yb, 0.22, 0.62, m["bogie"], bevel=0.03, parent=P)
            cyl(f"wh{tag}{s}{k}", c + k, s * (frame_y[0] - 0.08), r, r, 0.14, "y", m["steel"], verts=24, parent=P)
            cyl(f"wc{tag}{s}{k}", c + k, s * frame_y[0], r, r * 0.55, 0.03, "y", m["dark"], verts=16, parent=P)
        for a, b in zip(axles, axles[1:]):
            ya, yb = side_y(s, frame_y[1], -0.02, 0.03)
            box(f"sp{tag}{s}{a}", c + (a + b) / 2 - 0.3, c + (a + b) / 2 + 0.3, ya, yb, 0.42, 0.88, m["bogie"], bevel=0.04, parent=P)


def ends(P, m, L, xe, hw):
    """両端の緩衝梁・下の覆い・連結器（梁と連結器は 2 形と同じ寸法）"""
    for sgn, tag in ((1, "f"), (-1, "r")):
        def xr(a, b, sgn=sgn):
            return (-xe + a, -xe + b) if sgn > 0 else (-L + xe - b, -L + xe - a)
        box(f"beam{tag}", *xr(-0.3, xe - 0.03), -hw + 0.02, hw - 0.02, 0.8, 1.06, m["frame"], bevel=0.04, parent=P)
        box(f"plow{tag}", *xr(-0.35, xe - 0.14), -hw + 0.35, hw - 0.35, 0.5, 0.82, m["dark"], bevel=0.05, parent=P)
        box(f"cph{tag}", *xr(xe - 0.09, xe - 0.01), -0.28, 0.28, 0.84, 1.0, m["dark"], bevel=0.01, parent=P)
