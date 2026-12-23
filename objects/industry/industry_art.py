"""産業を描く部品と、表を書き出す部品（docs/industry.md）。MIT License。単独では何も書かない。

連鎖ごとのスクリプト（coal_chain/draw_industry.py・wood_chain/draw_wood_chain.py）が読み込む。

- 縮尺・タイルの座標は objects/city/town_buildings/draw_buildings.py と同じ（1 タイル = 26.4m、高さ 1m = 5.94px）。
- 産業は複数のタイルにまたがる。物はメートルの座標 (x, y)（x は右下の向き、y は左下の向き）で並べ、タイルごとに、
  そのタイルの上に立つ部分だけを 256x256 のセルに描く。シートは (列 = x のタイル, 行 = y のタイル) の並びで、
  セルの名前は <名前>.<行>.<列>。季節の絵がある物は、夏の h 行の下に雪の h 行を続ける。
- 壁は、壁の端があるタイルにだけ描く。屋根は、タイルの範囲で切って描く。
"""
import importlib.util
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
_B = os.path.join(os.path.dirname(HERE), "city", "town_buildings", "draw_buildings.py")
_spec = importlib.util.spec_from_file_location("draw_buildings", _B)
db = importlib.util.module_from_spec(_spec)
sys.modules["draw_buildings"] = db
_spec.loader.exec_module(db)

CELL = db.CELL
TILE_M = db.TILE_M

SMOKE_ABOVE_PX = 10  # 煙の粒の中心を、煙突の口より何 px 上に出すか
SMOKE_CENTER = (128, 128)  # 煙の絵のセルの中の粒の中心（objects/smoke/smoke_spec.py の chimney）


class Tile:
    """1 タイル分のセル。(tx, ty) は産業の中でのタイルの位置。物はメートルの座標で渡す。"""

    def __init__(self, tx, ty):
        self.tx, self.ty = tx, ty
        self.cv = db.Canvas()
        self.top = 10**9  # 描いた点の一番上（y の最小値）。セルをはみ出していないかの確かめ

    def _poly(self, pts, rgb):
        for _, y in pts:
            self.top = min(self.top, y)
        self.cv.poly(pts, rgb)

    def _clip(self, m0, m1, t):
        a = max(m0 / TILE_M, t) - t
        b = min(m1 / TILE_M, t + 1) - t
        return (a, b) if b > a + 1e-9 else None

    def box(self, x0, x1, y0, y1, z0, z1, wall, roof):
        """平らな屋根の箱。x が u の向き、y が v の向き（m）。"""
        cu, cv_ = self._clip(x0, x1, self.tx), self._clip(y0, y1, self.ty)
        if not (cu and cv_):
            return
        (u0, u1), (v0, v1) = cu, cv_
        # 壁は、壁の端が（右下は x1、左下は y1）このタイルの中にあるときだけ
        if self.ty < y1 / TILE_M <= self.ty + 1 + 1e-9:
            self._poly([db.P(u0, v1, z0), db.P(u1, v1, z0), db.P(u1, v1, z1), db.P(u0, v1, z1)],
                       db.shade(wall, db.LIT_SW))
        if self.tx < x1 / TILE_M <= self.tx + 1 + 1e-9:
            self._poly([db.P(u1, v0, z0), db.P(u1, v1, z0), db.P(u1, v1, z1), db.P(u1, v0, z1)],
                       db.shade(wall, db.LIT_SE))
        self._poly([db.P(u0, v0, z1), db.P(u1, v0, z1), db.P(u1, v1, z1), db.P(u0, v1, z1)],
                   db.shade(roof, db.LIT_ROOF))

    def pile(self, x0, x1, y0, y1, h, rgb):
        """石炭の山。段を重ねた箱で描く（上へ向けて小さくなる 3 段）。"""
        for i, k in enumerate((0.0, 0.18, 0.34)):
            z0, z1 = h * i / 3, h * (i + 1) / 3
            dx, dy = (x1 - x0) * k, (y1 - y0) * k
            self.box(x0 + dx, x1 - dx, y0 + dy, y1 - dy, z0, z1, db.shade(rgb, 1.0 + 0.12 * i), db.shade(rgb, 1.25 + 0.12 * i))

    def finish(self):
        return self.cv.finish()


def sheet(w, h, scene, seasons=1):
    """w x h タイルの産業のシート。scene(tile) が、そのタイルに立つ物を描く。

    seasons が 2 なら scene(tile, snow) を呼び、夏の h 行の下に雪の h 行を続ける。
    """
    out = Image.new("RGB", (CELL * w, CELL * h * seasons), db.CLEAR)
    tops = []
    for s in range(seasons):
        for ty in range(h):
            for tx in range(w):
                t = Tile(tx, ty)
                if seasons > 1:
                    scene(t, s == 1)
                else:
                    scene(t)
                out.paste(t.finish(), (tx * CELL, (s * h + ty) * CELL))
                tops.append(((tx, ty), t.top))
    for pos, top in tops:
        assert top >= 0, f"タイル {pos} の絵がセルの上をはみ出す（y={top:.1f}）。高さを下げるか cell_size を使う"
    return out


def smoke_place(chimney):
    """煙突の口から、dat の smoketile（産業の中のタイル）と smokeoffset（タイル幅の 1/64 単位 = 4px）を出す。

    chimney は (x0, x1, y0, y1, 上端の高さ)（m）。本体は煙の絵の左上を、タイルのセルの左上から smokeoffset だけ
    ずらして置く（docs/smoke.md）。
    """
    x0, x1, y0, y1, z = chimney
    tx, ty = int((x0 + x1) / 2 // TILE_M), int((y0 + y1) / 2 // TILE_M)
    sx, sy = db.P((x0 + x1) / 2 / TILE_M - tx, (y0 + y1) / 2 / TILE_M - ty, z)
    off = (round((sx - SMOKE_CENTER[0]) / 4), round((sy - SMOKE_ABOVE_PX - SMOKE_CENTER[1]) / 4))
    return f"{tx},{ty}", f"{off[0]},{off[1]}"


def fmt(v):
    if isinstance(v, dict):  # 添字つきのキー（smoketile[0] など）。値は引用符で囲んで文字のまま渡す
        return "{" + ", ".join(f'{k}: "{x}"' for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(str(x) for x in v) + "]"
    return str(v)


def table(o, script):
    """物 o の表（.yaml）の中身。script は表を書き出すスクリプトの名前。"""
    lines = [
        f"# 産業。この表は {script} が書き出す（絵は Blender）。直すときはスクリプトを直して流し直す。"
        if o.get("png_by") else f"# 産業（絵は仮）。この表と PNG は {script} が書き出す。直すときはスクリプトを直して流し直す。",
        "# 1 タイル = 26.4m の縮尺（docs/industry.md）。",
        "obj: factory",
        f"name: {o['name']}",
        "copyright: pak256.LongScale チーム",
        f"# {o['note']}",
    ]
    for k, v in o["dat"].items():
        lines.append(f"{k}: {fmt(v)}")
    if o.get("anim"):  # 動き（コマ送り）。tools/blender/motion.py
        lines.append(f"animation_time: {o['anim']['time']}")
    seasons = o.get("seasons", 1)
    lit = o.get("lit")  # 夜の灯り（docs/blender-art.md）。back の行の下に、同じ並びの front の行がある
    lines += [
        f"dims: {o['w']},{o['h']}",
        f"backimage:        # backimage[配置][y][x][高さ][コマ]{'[季節 0〜3。0・1・3 = 夏、2 = 雪]' if seasons > 1 else ''}。絵は {script} が描く",
        "  0:",
    ]
    lines += images(o)
    if lit:
        lines.append("frontimage:       # 夜の灯り（半透明の光る色。tools/lights.py）。添字は backimage と同じ")
        lines.append("  0:")
        lines += images(o, front=True)
    return "\n".join(lines) + "\n"


def images(o, front=False):
    """backimage か frontimage の [配置 0] の中身の行。front の行は、back の全部の季節の下にある"""
    seasons = o.get("seasons", 1)
    lines = []
    for y in range(o["h"]):
        cells = []
        for x in range(o["w"]):
            if seasons > 1:
                # 本体は季節の絵が 4 枚のとき、冬（季節 2）に 2 番を出し、2 枚だと冬にも 0 番（夏）を出す
                # （街の建物と同じ並び。docs/buildings.md の「季節の絵（冬）」）。0・1・3 = 夏、2 = 雪
                leaves = []
                anim = o.get("anim")
                for p in range(anim["phases"] if front and anim and (x, y) in anim["tiles"] else 1):
                    refs = [f"{o['key']}.{(seasons * (front + p) + (s == 2)) * o['h'] + y}.{x}" for s in range(4)]
                    leaves.append("{" + ", ".join(f"{s}: {ref}" for s, ref in enumerate(refs)) + "}")
            else:
                leaves = [f"{o['key']}.{front * o['h'] + y}.{x}"]
            phase = ", ".join(f"{p}: {leaf}" for p, leaf in enumerate(leaves))
            cells.append(f"{x}: {{0: {{{phase}}}}}")
        lines.append(f"    {y}: {{{', '.join(cells)}}}")
    return lines


def write(folder, objects, script):
    """objects の PNG と表を folder に書き出す。"""
    for o in objects:
        if not o.get("png_by"):  # png_by: PNG を別のスクリプト（Blender）が書く物は、表だけ書く
            sheet(o["w"], o["h"], o["scene"], o.get("seasons", 1)).save(os.path.join(folder, f"{o['key']}.png"))
        with open(os.path.join(folder, f"{o['key']}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(o, script))
