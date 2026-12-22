"""木の案（#884）の部品: 葉の塊・枝・針葉樹の枝の房・ヤシの葉。MIT License。

同じフォルダの tree_ideas.py が読む（bpy が要る）。写真・質感の画像は使わず、式と決めた種の乱数で作る。
座標は Blender の座標（X = 画面の右下、Y = 画面の右上、Z = 上。m）。根元が原点。
針葉樹の枝の房（bough）は、植林地の案（#867）の parts_forest.py の作り（房を 1 枚の面にして縁に歯を付ける）を下敷きにした。

- 葉は「葉の房」（画面で 3〜5px の、ひし形の面）で作る。1 枚ずつの葉は 1px に満たず、縮めるとざらつくため。
- 葉の面の法線は、面そのものの向きではなく、葉の塊の丸みの向きを主にする（soft）。塊ごとに 1 つの大きな陰影になり、林にしてもちらつかない。
"""
import math
import random

import bpy
import numpy as np

PXM = 256 / (26.4 * math.sqrt(2))      # 画面で水平の 1m の px（tools/blender/common.py と同じ）


CAM = np.array((math.sin(math.radians(60)) / math.sqrt(2), -math.sin(math.radians(60)) / math.sqrt(2), 0.5))   # カメラのある向き


def rgb(r, g, b):
    """sRGB 0〜255 を線形にする"""
    return np.array([(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in (r / 255, g / 255, b / 255)])


def lerp(a, b, t):
    return a + (b - a) * t


def unit(v):
    v = np.asarray(v, float)
    return v / max(1e-9, math.sqrt(float(v @ v)))


def screen(p):
    """頂点（N×3）の、根元から見た画面の位置（px。x は右、y は下）"""
    p = np.asarray(p)
    return (p[:, 0] + p[:, 1]) / math.sqrt(2) * PXM, (p[:, 0] - p[:, 1]) / math.sqrt(2) * 0.5 * PXM - p[:, 2] * math.cos(math.radians(30)) * PXM


class Tree:
    """頂点・面・面の角の色と法線を集めて、1 つのメッシュにする"""

    def __init__(self, seed):
        self.v, self.f, self.c, self.n = [], [], [], []
        self.light = []          # 影を落とさない面か（calm の葉の房）
        self.calm = False
        self.rnd = random.Random(seed)

    def add(self, pts, faces, cols, normals=None):
        """cols・normals は頂点ごと（normals が None なら面なりのなめらかな法線）"""
        b = len(self.v)
        self.v += [tuple(p) for p in pts]
        for f in faces:
            self.f.append(tuple(b + i for i in f))
            self.light.append(self.calm)
            self.c.append([cols[i] for i in f])
            self.n.append([normals[i] if normals is not None else (0, 0, 0) for i in f])

    def card(self, pts, faces, cols, normals):
        """葉の面。面の表を、渡した法線の側にそろえる（食い違うと Cycles が光を捨てて、黒く抜ける）"""
        P = np.asarray(pts, float)
        a, b, c = (P[i] for i in faces[0][:3])
        if np.cross(b - a, c - a) @ np.asarray(normals[faces[0][0]]) < 0:
            faces = [tuple(reversed(f)) for f in faces]
        self.add(pts, faces, cols, normals)

    # ---------- 幹と枝 ----------
    def limb(self, pts, r0, r1, col, n=9):
        """折れ線に沿った先細りの丸い幹・枝"""
        P = [np.asarray(p, float) for p in pts]
        ring, verts, cols, faces = [], [], [], []
        for i, p in enumerate(P):
            d = unit(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)])
            u = unit(np.cross(d, (0.3, 0.95, 0.05)))
            w = np.cross(d, u)
            r = lerp(r0, r1, i / (len(P) - 1))
            for k in range(n):
                a = 2 * math.pi * k / n
                verts.append(p + u * (math.cos(a) * r) + w * (math.sin(a) * r))
                cols.append(col * (1.0 + 0.10 * math.sin(3 * a + i)))
            if i:
                b = (i - 1) * n
                faces += [(b + k, b + (k + 1) % n, b + n + (k + 1) % n, b + n + k) for k in range(n)]
        faces.append(tuple(range(n)))
        self.add(verts, faces, cols)

    # ---------- 葉の塊 ----------
    def blob(self, c, r, col, nu=16, nv=10):
        """葉の奥の芯（向こうが抜けないための、暗い楕円体）"""
        c, r = np.asarray(c, float), np.asarray(r, float)
        verts, faces = [], []
        for j in range(nv + 1):
            t = math.pi * j / nv
            for i in range(nu):
                a = 2 * math.pi * i / nu
                verts.append(c + r * (math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
        for j in range(nv):
            for i in range(nu):
                a, b = j * nu + i, j * nu + (i + 1) % nu
                faces.append((a, a + nu, b + nu, b))
        self.add(verts, faces, [col] * len(verts))

    def spray(self, p, along, nrm, ln, w, col, tip):
        """葉の房 1 つ（先のとがったひし形）。along は先の向き、nrm は光の当たり方を決める法線"""
        s = unit(np.cross(along, nrm))
        face = unit(np.cross(s, along))
        if face @ CAM < 0:
            face = -face
        if nrm @ CAM > -0.35:       # 縁の房は裏が見えて黒い点になるので、法線をカメラと面の表の側へ起こす
            nrm = unit(nrm + CAM * max(0.0, 0.12 - nrm @ CAM))
            nrm = unit(nrm + face * max(0.0, 0.25 - nrm @ face))
        q = [p - along * ln * 0.45, p + s * w * 0.5 - along * ln * 0.05, p + along * ln * 0.55, p - s * w * 0.5 - along * ln * 0.05]
        self.card(q, [(0, 1, 2, 3)], [col, lerp(col, tip, 0.5), tip, lerp(col, tip, 0.5)], [nrm] * 4)

    def foliage(self, masses, size, cover, dark, light, soft=0.8, centre=None, whole=0.0, vary=0.06, core=0.86, low=-0.75, hang=0.35, out=0.3, fill=0.0, depth=0.09, calm=False):
        """葉の塊の並び（中心・半径 3 つ・明るさ）を、葉の房で覆う。
        size: 房の長さ（m）、cover: 面積の何倍を房で覆うか、soft: 法線に塊の丸みをどれだけ使うか、
        whole: 塊の法線に、樹冠全体の丸み（centre から外）を混ぜる量、low: 塊の下のどこまで葉を付けるか、
        hang: 房の先が垂れる量、out: 房の先が外へ出る量、
        core・fill: 房のすき間に見える芯の大きさと色（fill 1 で葉と同じ色。小さいと黒い点が散る）、depth: 房の浮き沈みの幅、
        calm: 房は影を落とさない（影は芯の塊だけが落とす。房どうしの細かい影が消えて、大きな陰影だけが残る）"""
        rnd = self.rnd
        M = [(np.asarray(c, float), np.asarray(r, float), k) for c, r, k in masses]
        for c, r, k in M:
            self.blob(c, r * core, lerp(dark * 0.8, lerp(dark, light, 0.45), fill) * k)
        self.calm = calm
        for i, (c, r, k) in enumerate(M):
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
                self.spray(p, t, nn, ln, ln * rnd.uniform(0.5, 0.72), col * 0.93, col * 1.05)
        self.calm = False

    # ---------- 針葉樹の枝の房（植林地の案と同じ作り） ----------
    def bough(self, phi, zb, r0, ln, w, rise, droop, c_in, c_tip, teeth, soft):
        """幹から外へ伸びて垂れる、山形の断面の葉の面。縁は teeth 個の小枝の歯"""
        cx, cy = math.cos(phi), math.sin(phi)
        n = teeth * 2
        pts, cols, nrm, faces = [], [], [], []
        for k in range(n + 1):
            t = k / n
            d = r0 + ln * t
            z = zb + ln * (rise * t - droop * t * t)
            ww = w * 1.5 * (t + 0.12) ** 0.5 * max(0.0, 1.02 - t) ** 0.6 * (1.0 if k % 2 else 0.72)
            c = lerp(c_in, c_tip, t ** 1.1)
            for s in (-1, 0, 1):
                pts.append((cx * d - cy * ww * s / 2, cy * d + cx * ww * s / 2, z + (0.16 * w if s == 0 else -0.2 * ww)))
                cols.append(c * (1.0 if s == 0 else 1.08))
                nrm.append(unit((cx * soft - cy * s * 0.35, cy * soft + cx * s * 0.35, 0.75)))
            if k:
                a = (k - 1) * 3
                faces += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
        self.card(pts, faces, cols, nrm)

    # ---------- 仕上げ ----------
    def fit(self, height_px, width_px, root):
        """画面での高さ（根元の点から上の端）と幅が決めた px になるように、横と縦の大きさを合わせる。
        幹の下の端（root = 幹の半径の m）は、手前の縁が根元の点に来るように持ち上げる。左右は樹冠の幅の真ん中ではなく幹が根元に来る"""
        v = np.array(self.v)
        v[:, 2] += root * 0.5 / math.cos(math.radians(30))
        for _ in range(12):
            x, y = screen(v)
            v[:, :2] *= width_px / (x.max() - x.min())
            x, y = screen(v)
            v[:, 2] *= 1 + (height_px + y.min()) / (v[:, 2].max() * math.cos(math.radians(30)) * PXM)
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
