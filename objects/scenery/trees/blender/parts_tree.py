"""木のモデルの部品: 葉の塊・幹と枝・葉を落とした枝・針葉樹の枝の房・雪。MIT License。

同じフォルダの trees.py が読む（bpy が要る）。#884 の案 A の部品（docs/records/2026-12-22_tree-ideas/parts_tree.py）に、雪と冬の枝を足した物（#896）。写真・質感の画像は使わず、式と決めた種の乱数で作る。
座標は Blender の座標（X = 画面の右下、Y = 画面の右上、Z = 上。m）。根元が原点。
針葉樹の枝の房（bough）と雪の載せ方は、植林地の parts_forest.py の作り（房を 1 枚の面にして縁に歯を付ける・房の頂点に雪の載りやすさを持たせる）を下敷きにした。

- 葉は「葉の房」（画面で 3〜5px の、ひし形の面）で作る。1 枚ずつの葉は 1px に満たず、縮めるとざらつくため。
- 葉の面の法線は、面そのものの向きではなく、葉の塊の丸みの向きを主にする（soft）。塊ごとに 1 つの大きな陰影になり、林にしてもちらつかない。
- 雪は、頂点ごとの上向きの度合い（up）と載りやすさ（load）で、頂点の色を雪の色へ寄せる。塊の丸みの向きを使うので、塊の上だけがまとまって白くなり、細かい白黒にならない。
"""
import math
import random

import bpy
import numpy as np

PXM = 256 / (26.4 * math.sqrt(2))      # 画面で水平の 1m の px（tools/blender/common.py と同じ）


SNOW = np.array((0.75, 0.78, 0.81))     # 雪の色（線形。街の建物・産業の雪と同じ）
THIN = 0.115                            # 画面で途切れない、一番細い枝の半径（m。直径 約 1.6px）
CAM = np.array((math.sin(math.radians(60)) / math.sqrt(2), -math.sin(math.radians(60)) / math.sqrt(2), 0.5))   # カメラのある向き


def rgb(r, g, b):
    """sRGB 0〜255 を線形にする"""
    return np.array([(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in (r / 255, g / 255, b / 255)])


def lerp(a, b, t):
    return a + (b - a) * t


def ramp(v, lo, hi):
    """lo〜hi で 0 → 1 のなめらかな段"""
    t = min(1.0, max(0.0, (v - lo) / (hi - lo)))
    return t * t * (3 - 2 * t)


def unit(v):
    v = np.asarray(v, float)
    return v / max(1e-9, math.sqrt(float(v @ v)))


def screen(p):
    """頂点（N×3）の、根元から見た画面の位置（px。x は右、y は下）"""
    p = np.asarray(p)
    return (p[:, 0] + p[:, 1]) / math.sqrt(2) * PXM, (p[:, 0] - p[:, 1]) / math.sqrt(2) * 0.5 * PXM - p[:, 2] * math.cos(math.radians(30)) * PXM


class Tree:
    """頂点・面・面の角の色と法線を集めて、1 つのメッシュにする"""

    def __init__(self, seed, snow=None):
        """snow = (量, 上向きの度合いの下, 上)。None なら雪は無い"""
        self.snow = snow
        self.white = SNOW                       # 載せる雪の色（針葉樹は、枝の向きごとに替える）
        self.srnd = random.Random(seed + 7)     # 雪の乱数（形の乱数と分ける。雪の絵も、形は夏と同じになる）
        self.v, self.f, self.c, self.n = [], [], [], []
        self.light = []          # 影を落とさない面か（calm の葉の房）
        self.calm = False
        self.rnd = random.Random(seed)

    def add(self, pts, faces, cols, normals=None, up=None, load=None):
        """cols・normals・up・load は頂点ごと（normals が None なら面なりのなめらかな法線）。
        up: 雪を決める上向きの度合い（省くと normals の z。normals も無ければ雪は載らない）、load: 雪の載りやすさ（省くと 1）"""
        b = len(self.v)
        if self.snow:
            amt, lo, hi = self.snow
            up = up if up is not None else [n[2] for n in normals] if normals is not None else [-1.0] * len(cols)
            cols = [lerp(c, self.white, amt * ramp(u, lo, hi) * (load[i] if load is not None else 1.0)) for i, (c, u) in enumerate(zip(cols, up))]
        self.v += [tuple(p) for p in pts]
        for f in faces:
            self.f.append(tuple(b + i for i in f))
            self.light.append(self.calm)
            self.c.append([cols[i] for i in f])
            self.n.append([normals[i] if normals is not None else (0, 0, 0) for i in f])

    def card(self, pts, faces, cols, normals, up=None, load=None):
        """葉の面。面の表を、渡した法線の側にそろえる（食い違うと Cycles が光を捨てて、黒く抜ける）"""
        P = np.asarray(pts, float)
        a, b, c = (P[i] for i in faces[0][:3])
        if np.cross(b - a, c - a) @ np.asarray(normals[faces[0][0]]) < 0:
            faces = [tuple(reversed(f)) for f in faces]
        self.add(pts, faces, cols, normals, up, load)

    # ---------- 幹と枝 ----------
    def limb(self, pts, r0, r1, col, n=9, cap=0.0):
        """折れ線に沿った先細りの丸い幹・枝。cap を渡すと、雪の絵で、上に半径の cap 倍の雪の帯を載せる（立った枝には載せない）"""
        P = [np.asarray(p, float) for p in pts]
        verts, cols, faces, up = [], [], [], []
        for i, p in enumerate(P):
            d = unit(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)])
            u = unit(np.cross(d, (0.3, 0.95, 0.05)))
            w = np.cross(d, u)
            r = lerp(r0, r1, i / (len(P) - 1))
            for k in range(n):
                a = 2 * math.pi * k / n
                verts.append(p + u * (math.cos(a) * r) + w * (math.sin(a) * r))
                cols.append(col * (1.0 + 0.10 * math.sin(3 * a + i)))
                up.append(float(u[2] * math.cos(a) + w[2] * math.sin(a)))
            if i:
                b = (i - 1) * n
                faces += [(b + k, b + (k + 1) % n, b + n + (k + 1) % n, b + n + k) for k in range(n)]
        faces.append(tuple(range(n)))
        self.add(verts, faces, cols, up=up)
        run = P[-1] - P[0]
        if cap and self.snow and math.hypot(run[0], run[1]) > 0.35 * abs(run[2]):
            q = [p + (0, 0, lerp(r0, r1, i / (len(P) - 1)) * 0.75) for i, p in enumerate(P)]
            keep, self.snow = self.snow, None
            self.limb(q, r0 * cap, r1 * cap, SNOW, n)
            self.snow = keep

    # ---------- 葉の塊 ----------
    def blob(self, c, r, col, nu=16, nv=10):
        """葉の奥の芯（向こうが抜けないための、暗い楕円体）"""
        c, r = np.asarray(c, float), np.asarray(r, float)
        verts, faces, up = [], [], []
        for j in range(nv + 1):
            t = math.pi * j / nv
            for i in range(nu):
                a = 2 * math.pi * i / nu
                verts.append(c + r * (math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
                up.append(math.cos(t))
        for j in range(nv):
            for i in range(nu):
                a, b = j * nu + i, j * nu + (i + 1) % nu
                faces.append((a, a + nu, b + nu, b))
        self.add(verts, faces, [col] * len(verts), up=up)

    def spray(self, p, along, nrm, ln, w, col, tip, up=None):
        """葉の房 1 つ（先のとがったひし形）。along は先の向き、nrm は光の当たり方を決める法線、up は雪を決める上向きの度合い"""
        s = unit(np.cross(along, nrm))
        face = unit(np.cross(s, along))
        if face @ CAM < 0:
            face = -face
        if nrm @ CAM > -0.35:       # 縁の房は裏が見えて黒い点になるので、法線をカメラと面の表の側へ起こす
            nrm = unit(nrm + CAM * max(0.0, 0.12 - nrm @ CAM))
            nrm = unit(nrm + face * max(0.0, 0.25 - nrm @ face))
        q = [p - along * ln * 0.45, p + s * w * 0.5 - along * ln * 0.05, p + along * ln * 0.55, p - s * w * 0.5 - along * ln * 0.05]
        self.card(q, [(0, 1, 2, 3)], [col, lerp(col, tip, 0.5), tip, lerp(col, tip, 0.5)], [nrm] * 4, None if up is None else [up] * 4)

    def foliage(self, masses, size, cover, dark, light, soft=0.8, centre=None, whole=0.0, vary=0.06, core=0.86, low=-0.75, hang=0.35, out=0.3, fill=0.0, depth=0.09, calm=False, other=None):
        """葉の塊の並び（中心・半径 3 つ・明るさ）を、葉の房で覆う。
        size: 房の長さ（m）、cover: 面積の何倍を房で覆うか、soft: 法線に塊の丸みをどれだけ使うか、
        whole: 塊の法線に、樹冠全体の丸み（centre から外）を混ぜる量、low: 塊の下のどこまで葉を付けるか、
        hang: 房の先が垂れる量、out: 房の先が外へ出る量、
        core・fill: 房のすき間に見える芯の大きさと色（fill 1 で葉と同じ色。小さいと黒い点が散る）、depth: 房の浮き沈みの幅、
        calm: 房は影を落とさない（影は芯の塊だけが落とす。房どうしの細かい影が消えて、大きな陰影だけが残る）、
        other: もう 1 組の葉の色（暗・明）。塊ごとに、決めた割合で混ぜる（紅葉のむら）"""
        rnd = self.rnd
        M = [(np.asarray(c, float), np.asarray(r, float), k) for c, r, k in masses]
        tone = [(dark, light)] * len(M)
        if other is not None:
            tone = [(lerp(dark, other[0], q), lerp(light, other[1], q)) for q in [self.srnd.random() for _ in M]]
        for (c, r, k), (dark, light) in zip(M, tone):
            self.blob(c, r * core, lerp(dark * 0.8, lerp(dark, light, 0.45), fill) * k)
        self.calm = calm
        for i, (c, r, k) in enumerate(M):
            dark, light = tone[i]
            n = int(cover * 4 * math.pi * float(np.mean(r ** 1.6)) ** (2 / 1.6) / (size * size * 0.35))
            for j in range(n):
                z = 1 - (j + rnd.random()) * (1 - low) / n
                a = j * 2.399963 + rnd.uniform(-0.5, 0.5)
                h = math.sqrt(max(0.0, 1 - z * z))
                d = np.array((h * math.cos(a), h * math.sin(a), z))
                p = c + r * d * rnd.uniform(1.02 - depth, 1.02)
                if any(m != i and float((((p - M[m][0]) / M[m][1]) ** 2).sum()) < 0.72 for m in range(len(M))):
                    continue        # ほかの塊の奥に埋まる房は作らない
                nr = unit(d / r)
                if whole and centre is not None:
                    nr = unit(nr * (1 - whole) + unit(p - centre) * whole)
                t = np.array((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)))
                t = unit(unit(t - nr * float(t @ nr)) + nr * out + np.array((0, 0, -hang)))
                jit = np.array((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)))
                nn = unit(nr * soft + unit(jit) * (1 - soft))
                e = min(1.0, max(0.0, 0.5 + 0.5 * z))
                g = k * rnd.uniform(1 - vary, 1 + vary)
                col = lerp(dark, light, e ** 1.2) * g
                ln = size * rnd.uniform(0.75, 1.25)
                up = float(d[2]) + self.srnd.uniform(-0.12, 0.12) if self.snow else None      # 塊の上に載る
                self.spray(p, t, nn, ln, ln * rnd.uniform(0.5, 0.72), col * 0.93, col * 1.05, up)
        self.calm = False

    # ---------- 葉を落とした枝 ----------
    def twigs(self, c, R, start, primary, n2, n3, r0, col, cap=0.0, lift=0.10, droop=0.0, tip=THIN):
        """楕円体（中心 c・半径 R。夏の樹冠と同じ）の中へ広がる枝を 3 段に分ける。
        start: 太い枝の付け根の並び、primary: 太い枝の先の並び（楕円体の中の位置。-1〜1）、n2・n3: 中の枝と小枝の数、r0: 太い枝の付け根の半径、
        lift・droop: 枝の途中を持ち上げる量・先を垂らす量（R の倍率）。どの枝も画面で途切れない太さ（tip）より細くしない"""
        rnd = self.rnd
        c, R = np.asarray(c, float), np.asarray(R, float)
        up = np.array((0, 0, R[2]))
        r1, r2 = max(tip * 1.25, r0 * 0.55), max(tip * 1.1, r0 * 0.36)
        nodes = []      # (位置, 付け根からの道)

        def curve(a, b, bow, n=4):
            side = np.array((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * float(np.linalg.norm(b - a)) * 0.07
            return [lerp(a, b, t) + (up * bow + side) * math.sin(math.pi * t) for t in [i / n for i in range(n + 1)]]
        for s, p in zip(start, primary):
            path = curve(np.asarray(s, float), c + R * p, lift)
            self.limb(path, r0, r1, col, 7, cap)
            nodes.append(path)

        def spread(n, rad, low):
            off = rnd.uniform(0, 6.28)
            for i in range(n):
                z = 1 - (i + 0.5) * (1 - low) / n
                a = off + i * 2.399963
                h = math.sqrt(max(0.0, 1 - z * z))
                yield c + R * rad * rnd.uniform(0.93, 1.0) * (np.array((h * math.cos(a), h * math.sin(a), z)) + [rnd.uniform(-0.08, 0.08) for _ in range(3)])

        def near(paths, e, lo):
            """枝の先 e に一番近い枝の、途中の点（付け根寄りから出して、先へ流れるようにする）"""
            best = min(paths, key=lambda q: float(((q[-1] - e) ** 2).sum()))
            return best[max(1, min(len(best) - 1, int(len(best) * rnd.uniform(lo, 1.0))))]
        mids = []
        for e in spread(n2, 0.72, -0.35):
            path = curve(near(nodes, e, 0.5), e, lift * 0.6)
            self.limb(path, r1, r2, col, 6, cap)
            mids.append(path)
        for e in spread(n3, 0.98, -0.45):
            path = curve(near(mids or nodes, e, 0.35), e - up * droop, lift * 0.4 + droop * 0.6)
            self.limb(path, r2, tip, col, 5, cap)

    # ---------- 針葉樹の枝の房（植林地の木と同じ作り） ----------
    def bough(self, phi, zb, r0, ln, w, rise, droop, c_in, c_tip, teeth, soft, edge=0.12, full=1.0):
        """幹から外へ伸びて垂れる、山形の断面の葉の面。縁は teeth 個の小枝の歯。edge: 縁の小枝の雪の載りやすさ（小さいと縁に緑が残る）、full: 枝ごとの雪の量"""
        cx, cy = math.cos(phi), math.sin(phi)
        n = teeth * 2
        pts, cols, nrm, faces, load = [], [], [], [], []
        for k in range(n + 1):
            t = k / n
            q = min(1.0, 0.35 + 2.6 * t) * min(1.0, 0.25 + 2.4 * (1 - t))      # 雪: 枝の中ほどの背に載り、付け根と先は少ない
            d = r0 + ln * t
            z = zb + ln * (rise * t - droop * t * t)
            ww = w * 1.5 * (t + 0.12) ** 0.5 * max(0.0, 1.02 - t) ** 0.6 * (1.0 if k % 2 else 0.72)
            c = lerp(c_in, c_tip, t ** 1.1)
            for s in (-1, 0, 1):
                pts.append((cx * d - cy * ww * s / 2, cy * d + cx * ww * s / 2, z + (0.16 * w if s == 0 else -0.2 * ww)))
                cols.append(c * (1.0 if s == 0 else 1.08))
                nrm.append(unit((cx * soft - cy * s * 0.35, cy * soft + cx * s * 0.35, 0.75)))
                load.append(full * (q if s == 0 else lerp(q, 1.0, edge) * edge))
            if k:
                a = (k - 1) * 3
                faces += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
        self.card(pts, faces, cols, nrm, [1.0] * len(pts), load)

    # ---------- 仕上げ ----------
    def drawn(self, v):
        """頂点が v のときの、縮めた後の絵の高さ（根元の点から上）と幅（px）の見積もり。面を 6 倍の升に塗り、0.55 より多く埋まる画素を数える（描いた絵の端は少しにじむので、半分より少し厳しくする。描いた絵と比べて決めた）"""
        x, y = screen(v)
        x, y = (x + 128) * 6, (y + 192) * 6
        grid = np.zeros((1536, 1536), bool)
        for f in self.f:
            for i in range(1, len(f) - 1):
                px, py = x[[f[0], f[i], f[i + 1]]], y[[f[0], f[i], f[i + 1]]]
                x0, x1, y0, y1 = int(px.min()), int(px.max()) + 1, int(py.min()), int(py.max()) + 1
                gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
                e = [(px[(j + 1) % 3] - px[j]) * (gy - py[j]) - (py[(j + 1) % 3] - py[j]) * (gx - px[j]) for j in range(3)]
                grid[y0:y1, x0:x1] |= ((e[0] >= 0) & (e[1] >= 0) & (e[2] >= 0)) | ((e[0] <= 0) & (e[1] <= 0) & (e[2] <= 0))
        on = grid.reshape(256, 6, 256, 6).sum((1, 3)) >= 20
        xs, ys = np.nonzero(on.any(0))[0], np.nonzero(on.any(1))[0]
        return 192 - int(ys[0]), int(xs[-1]) + 1 - int(xs[0])

    def fit(self, height_px, width_px, root, more=(0.3, 0.6)):
        """画面での高さ（根元の点から上の端）と幅が決めた px になるように、横と縦の大きさを合わせる。more: 端の半透明を切る分の足し分（高さ・幅）。
        幹の下の端（root = 幹の半径の m）は、手前の縁が根元の点に来るように持ち上げる。左右は樹冠の幅の真ん中ではなく幹が根元に来る。
        葉や枝の先は細くて縮めると消えるので、消えた後の大きさを見積もり、3% か 1px の半分より外れていれば直す"""
        base = np.array(self.v)
        base[:, 2] += root * 0.5 / math.cos(math.radians(30))
        dh, dw = more
        for turn in range(10):
            v = base.copy()
            for _ in range(12):
                x, y = screen(v)
                v[:, :2] *= (width_px + dw) / (x.max() - x.min())
                x, y = screen(v)
                v[:, 2] *= 1 + (height_px + dh + y.min()) / (v[:, 2].max() * math.cos(math.radians(30)) * PXM)
            h, w = self.drawn(v)
            if abs(h - height_px) <= max(0.5, height_px * 0.03) and abs(w - width_px) <= max(0.5, width_px * 0.03):
                break
            step = 0.7 if turn < 4 else 0.25
            dh += (height_px - h) * step if abs(h - height_px) > 0.5 else 0.0
            dw += (width_px - w) * step if abs(w - width_px) > 0.5 else 0.0
        self.v = v.tolist()

    def done(self, name, m):
        """影を落とす面と落とさない面を、別の物にして置く"""
        for calm in (False, True):
            pick = [i for i, v in enumerate(self.light) if v == calm]
            if not pick:
                continue
            me = bpy.data.meshes.new(name)
            me.from_pydata(self.v, [], [self.f[i] for i in pick])
            me.update()
            at = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
            at.data.foreach_set("color", np.array([(*np.clip(c, 0, 1), 1.0) for i in pick for c in self.c[i]], dtype=np.float32).ravel())
            me.polygons.foreach_set("use_smooth", [True] * len(pick))
            me.normals_split_custom_set([tuple(n) for i in pick for n in self.n[i]])
            me.materials.append(m)
            o = bpy.data.objects.new(name, me)
            o.visible_shadow = not calm
            bpy.context.scene.collection.objects.link(o)


def leaf_mat():
    """頂点の色をそのまま基本色にする、つやの無い材質"""
    m = bpy.data.materials.new("tree")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 0.95
    b.inputs["Specular IOR Level"].default_value = 0.08
    at = N.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    L.new(at.outputs["Color"], b.inputs["Base Color"])
    return m
