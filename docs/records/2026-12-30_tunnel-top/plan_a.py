"""#1615 で選んだ案（道路 = 平らな覆い板、狭軌 = 枠の高さまで満たした盛り）の下書き。MIT License。

tools/ami_way_mound.py の Shape と Mouth を差し替えて、土を塗る前のシートを塗り替える。本番では tools/ami_way_mound.py へ移し、
way.json のキーで分ける。リポジトリの直下から、素材（build/ami_way/out/<名前>/mound/）と土を塗る前のシートを用意して流す:
python -X utf8 docs/records/2026-12-30_tunnel-top/plan_a.py <土を塗る前のシートのフォルダ> <書き出すフォルダ>
土を塗る前のシートは、ami_way_mound.apply が受け取る sheet を保存した <名前>.png。"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.abspath("tools"))
import ami_way  # noqa: E402
import ami_way_mound as m  # noqa: E402
import greys  # noqa: E402

TOP, TILE, DEEP = m.TOP, m.TILE, m.DEEP
VISIBLE = {"n": -1, "s": 1, "e": -1, "w": 1}  # 画面に見える側面の、横の座標の符号
Mouth, Shape = m.Mouth, m.Shape


# ---------------------------------------------------------------- 草地（低規格。狭軌・運河）
class Mound(Shape):
    """枠の上の縁の高さまで満たし、奥へ沈まない盛り"""

    def height(self, s, t, x, y, opened=(), seen=False):
        s, t = np.asarray(s, float), np.asarray(t, float)
        bend = 0.75 * (m.field(x, y, 5, 81) - 0.5) + 0.45 * (m.field(x, y, 11, 82) - 0.5)
        k, back = np.ones_like(t), np.ones_like(t)
        for u in (1, -1):
            if u not in opened:
                k = k * (1 - m.ease(t * u + bend, self.wing - 0.7, 5.15))
                back = back * (1 - m.ease(t * u + 0.5 * bend, 3.9, 4.98))
        base = m.slope(s)
        above = (TOP - 0.02 - 0.07 * m.field(x, y, 7, 83) * m.ease(s, 0.6, 2.4) - base) * k
        fill = np.maximum(self.wall_top(t, opened) - 0.03 - base, 0) * back
        mix = m.ease(s, 0.5, 3.4)  # 壁の裏の土が、山の形へ移る奥行き
        return base + fill * (1 - mix) + above * mix


class Grass(Mouth):
    def _bank(self):
        self._mound(np.isfinite(m.hit(self.face, self.shape, self.opened)) & ~self.wall)

    def _mound(self, hill):
        super()._mound(hill)
        for u in self.opened:  # 雪の光の寄せを、隣との境では効かせない（境に明るい線が出る）
            self.blend = np.where(self.t * u > 2.5, self.thick, self.blend)

    def _lay(self):
        super()._lay()
        if self.face in m.SEEN:  # 盛りの丸みが分かるように、光の差を残す
            high = lambda a, b: self.shape.height(*m.along(self.face, a, b), a, b, self.opened)
            self.shade = m.calm(m.relief(high, self.x, self.y, 0.35), self.earth)
            self.shade = self.ground + 0.85 * (self.shade - self.ground)


# ---------------------------------------------------------------- コンクリートの覆い（中〜高規格）
class Slab(Shape):
    """平らな覆い板。両脇の縁は、正面の壁の袖と同じ形に面を取り、側面はまっすぐな擁壁"""

    def height(self, s, t, x, y, opened=(), seen=False):
        return np.maximum(self.wall_top(t, opened), m.slope(s))


def light(nx, ny, nz):
    """コンクリートの明るさ。描いた壁を測った値（上の面 180・左下を向く面 150・右下を向く面 100）を通る"""
    v = 60 + 40 * np.maximum(nx, 0) + 90 * np.maximum(-ny, 0) + 120 * np.maximum(nz, 0)
    return np.where(v > 180, 180 + 0.4 * (v - 180), v)  # 日なたへ傾いた縁だけが白く光らないように


def line(v, gap, start, width=0.09):
    """gap おきの目地の濃さ（0〜1）"""
    d = np.abs((np.asarray(v) - start + gap / 2) % gap - gap / 2)
    return np.clip(1.4 * (1 - d / width), 0, 1)


class Concrete(Mouth):
    def _lay(self):
        face, shape, opened = self.face, self.shape, self.opened
        pos = self.parts["wall_pos"].astype(float)
        self.wx, self.wy, self.wz = pos[..., 0], pos[..., 1], pos[..., 2]
        self.ws, self.wt = m.along(face, self.wx, self.wy)
        z = m.hit(face, shape, opened)
        # まっすぐな側面（見える側だけ）
        (sa, ta), (sb, tb) = m.along(face, *m.point(0.0)), m.along(face, *m.point(1.0))
        u, k = VISIBLE[face], TOP / TILE
        zs = (u * TILE / 2 - ta) / (tb - ta)
        ss = sa + (sb - sa) * zs
        self.side = (np.isnan(z) | (z < zs + 0.10)) & (ss < TILE) & (u not in opened) & (ss > DEEP * 0.5) & (zs > m.slope(ss) - 0.09) & (zs < shape.wall_top(u * TILE / 2, opened) + 0.03)
        z = np.where(self.side, zs, z)
        found = np.isfinite(z)
        self.wall = (pos[..., 3] > 0.5) & (self.parts["wall"][..., 3] > 0.35) & ~(found & (z > self.wz + 0.04))
        self.z = np.where(found, z, k * sa / (1 - k * (sb - sa)))
        self.x, self.y = m.point(self.z)
        s, t = self.s, self.t = m.along(face, self.x, self.y)
        self.rag = m.ragged(self.x, self.y)
        top = shape.wall_top(t, opened)
        self.apron = found & ~self.side & (top <= m.slope(s) + 0.02) & ((s < TILE - 0.1) | (top < TOP - 0.15))  # 擁壁の足元の、坂に沿う犬走り
        keep = (t * u > 0) & (s > 8.3) | self.need | self.bare  # 向こう側の犬走りは、要る所だけ（地面を見せる）
        self.body = body = found & (~self.apron | keep) & self.outer & ~self.wall
        lost = spread = (self.need | self.bare) & self.outer & ~self.wall & ~body
        for i in range(2):  # 覆いの外で必ず塗る所は、土にして裾を不ぞろいに広げる
            spread = m.grow(spread)
            lost = lost | (spread & (self.rag > -0.4 + 0.5 * i))
        rest = self.outer & ~self.wall & ~body
        self.lost = lost & rest | rest & (s > 9.5) & np.roll(body, -1, 0)  # 奥の縁に 1 画素おきに残る隙間も塞ぐ（坂の光が点線に見える）
        self.earth = self.grass = body | self.lost
        dx, dy = m.DIRS[face]
        n = np.hypot(TILE, TOP)
        self.ground = float(m.daylight(-dx * TOP / n, -dy * TOP / n, TILE / n))

    def _tone(self):
        """(コンクリートの明るさ, 上を向く度合い nz)"""
        shape, s, t, z, x, y = self.shape, self.s, self.t, self.z, self.x, self.y
        dx, dy = m.DIRS[self.face]
        e = 0.03
        q = np.where(t < 0, -1.0, 1.0)
        # 傾きは外側の折れ線で測る（折れ目をまたいで測ると、間の向きが光って点線になる）
        g = (shape.wall_top(t + 2 * e * q, self.opened) - shape.wall_top(t, self.opened)) / (2 * e) * q
        n = np.sqrt(1 + g * g)
        u = VISIBLE[self.face]
        nt, nz = np.where(self.side, u, -g / n), np.where(self.side, 0.0, 1 / n)
        v = light(-dy * nt, dx * nt, nz)
        flat = nz > 0.95
        away = np.min([TILE - t * q if q in self.opened else TILE / 2 - t * q for q in (1, -1)], axis=0)  # 脇の縁から内側へ
        grain = 0.5 * m.field(x, y, 97, 11) + 0.5 * m.field(x, y, 61, 12) - 0.5
        blot = 0.6 * m.field(x, y, 6, 13) + 0.4 * m.field(x, y, 17, 14) - 0.5
        # 上の面: 縁の笠石は明るく、中の床板は一段暗い。床板は 1 枚ごとにわずかに色が違う
        rim = 0.70
        kerb = away < rim + 0.42
        panel = np.random.default_rng(15).random((8, 8))[np.floor(s / 2.5).astype(int) % 8, np.floor((t + 1.25) / 2.5).astype(int) % 4]
        deck = 0.86 + 0.07 * (panel - 0.5) + 0.10 * blot + 0.08 * grain
        deck = deck - 0.11 * np.maximum(line(s, 5.0, 0.0), line(t, 5.0, 0.0))
        groove = np.clip(1.3 * (1 - np.abs(away - rim - 0.50) / 0.11), 0, 1)  # 笠石の内側の溝
        deck = deck - 0.17 * groove
        self.drift = np.where(kerb, 1.05, 1 - 0.10 * (np.abs(away - rim - 0.58) < 0.17))  # 雪の明るさ。縁の笠石の段を残す
        # 換気口の格子（床とそろえた高さ。街の歩道にある物）
        ds, dt = np.abs(s - 2.6), np.abs(np.abs(t) - 2.3)
        deck = np.where((ds < 0.66) & (dt < 1.26), 0.98, deck)
        self.vent = flat & ~self.apron & (ds < 0.50) & (dt < 1.10)  # 暖かい風が出るので、雪が積もらない
        deck = np.where((ds < 0.50) & (dt < 1.10), 0.50 + 0.16 * (np.floor(t / 0.22) % 2), deck)
        curb = 1.0 + 0.05 * grain - 0.12 * line(s, 2.5, 0.0, 0.07)
        top = np.where(kerb, curb, deck)
        # 側面: 縦の目地、上から垂れる水の跡、足元の汚れ、水抜きの穴
        streak = m.field(s * 1.0, 0 * s, 53, 16) * m.ease(m.field(s, 0 * s, 9, 17), 0.35, 0.8)
        lip = shape.wall_top(np.full_like(t, u * TILE / 2), self.opened)
        drop = lip - z
        foot = z - m.slope(s)
        face = 1.0 + 0.06 * grain + 0.06 * blot - 0.16 * line(s, 2.5, 0.0) - 0.20 * streak * (1 - m.ease(drop, 0.6, 3.2)) - 0.12 * (1 - m.ease(foot, 0.0, 0.7))
        face = np.where(drop < 0.26, 1.16, face - 0.22 * (np.abs(drop - 0.33) < 0.08))
        hole = (np.abs((s % 2.5) - 1.25) < 0.10) & (np.abs(foot - 0.75) < 0.12) & (drop > 0.8)
        face = np.where(hole, 0.62, face)
        v = v * np.where(flat, top, np.where(nz > 0.5, curb, face))
        v = v * (1 - 0.10 * (1 - m.ease(s, DEEP, 0.9)) * flat)
        n = np.hypot(TILE, TOP)
        sloped = light(-dx * TOP / n, -dy * TOP / n, TILE / n) * (0.84 + 0.10 * blot + 0.08 * grain - 0.12 * line(s, 2.5, 0.0))
        v, nz = np.where(self.apron, sloped, v), np.where(self.apron, 1.0, nz)
        # 面の境の 1 画素の歯こぼれ・点を、まわりの中央値でならす
        part = self.apron + 8 * self.side
        around = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        border = self.body & np.any([(np.roll(part, d, (0, 1)) != part) & np.roll(self.body, d, (0, 1)) for d in around], axis=0)
        ok = np.stack([np.roll(self.body, d, (0, 1))[border] for d in around])
        smooth = lambda a: np.nanmedian(np.where(ok, np.stack([np.roll(a, d, (0, 1))[border] for d in around]), np.nan), axis=0)
        v, nz = v.copy(), nz.copy()
        v[border], nz[border] = smooth(v), smooth(nz)
        return v, nz

    def color(self, paint, snow, now):
        v, nz = self._tone()
        s, t, x, y = self.s, self.t, self.x, self.y
        out = v[..., None] * (1.0, 1.006, 0.97)
        one = np.ones_like(s)
        if snow:
            white = (nz > 0.5) & ~self.vent
            for q in (1, -1):  # 面を取った縁の外側は、雪が落ちてコンクリートが出る
                if q not in self.opened:
                    white &= (t * q < 4.80 + 0.10 * self.rag) | self.apron
            out = np.where(white[..., None], paint.snow(np.where(self.apron, self.ground, self.drift)), out)
        done = self.body
        for _ in range(4):  # 端に残る細い隙間は、すぐ下のコンクリート（雪）の色で埋める
            fill = self.lost & ~done & np.roll(done, -1, 0)
            out, done = np.where(fill[..., None], np.roll(out, -1, 0), out), done | fill
        g = self.ground
        soil = paint.snow(g * one) if snow else paint.earth(x, y, 0.3 * one, 0.8 * one) * (1 + 0.85 * (g - 1))
        soil = np.where((s > 9.0)[..., None], paint.snow(one) if snow else 172 * np.array((1.0, 1.006, 0.97)), soil)  # 奥の縁は床の続き
        out = np.where((self.lost & ~done)[..., None], soil, out)
        wall = greys.level_steps(np.clip(self.parts["wall_snow" if snow else "wall"][..., :3] * 255 + 0.5, 0, 255).astype(np.uint8))
        edge = self.shape.wall_top(self.wt, self.opened)
        same = self.wall & self.front & (self.wz < edge - m.COPING - 0.10)
        final = np.where(self.wall[..., None], wall, out)
        final = np.where((same & m.solid(now))[..., None], now, final)
        if self.face not in m.SEEN:  # 笠石の裏の角の暗い点の線を、すぐ下の色で覆う（元の式と同じ）
            corner = self.wall & (edge > TOP - 0.01) & (self.wz > TOP - 0.4) & np.roll(self.body, -1, 0)
            final, same = np.where(corner[..., None], np.roll(out, -1, 0), final), same & ~corner
        return final, same


# ---------------------------------------------------------------- 流す
LOOKS = {"pak256_road_tunnel": ("road", Slab, Concrete), "pak256_narrow_rail_tunnel": ("narrow", Mound, Grass)}


def rgb(path):
    with Image.open(path) as im:
        return np.array(im.convert("RGB"))


def run(name, premound, path):
    """塗り替えて path に書く。境の道の帯は本番と同じ関数で写し、アイコンのセルはコミット済みの絵のまま"""
    kind, shape, mouth = LOOKS[name]
    dat = os.path.join("infra", kind, name, name + ".dat")
    at = lambda face, end, season, front: ami_way.dat_cell(dat, f"{'front' if front else 'back'}image[{face}{end}][{season}]")
    m.Shape, m.Mouth = shape, mouth
    try:
        sheet = m.apply(rgb(premound), rgb(m.GROUND), f"build/ami_way/out/{name}/mound", at, ami_way.mouth_ends(dat))
    finally:
        m.Shape, m.Mouth = Shape, Mouth
    Image.fromarray(sheet).save(path)
    ami_way.extend_mouths(path, name, ami_way.specs())
    sheet, now = rgb(path), rgb(dat[:-4] + ".png")
    sheet[:512, :1024] = now[:512, :1024]
    Image.fromarray(sheet).save(path)


def main():
    source, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    for name in LOOKS:
        run(name, os.path.join(source, name + ".png"), os.path.join(out, name + ".png"))
        print(os.path.join(out, name + ".png"))


if __name__ == "__main__":
    main()
