"""車両を描くスクリプト（objects/vehicle/）の共通の部品: 描く面・仕上げ・試験の印・dat の行・試し描きの引数。MIT License。"""
import sys

from PIL import Image, ImageDraw

import playercolor
import vehicles as V
from specialcolors import SPECIAL

SS = 3  # 描くときの拡大（縁をなめらかにしてから、半透明を切る）
MARK = (230, 0, 150)  # 試験の印
MARK2 = (0, 150, 230)


def finish(img, size, channel=0):
    """SS 倍で描いた絵を size 四方に縮め、半透明を切る（α ≥ 128 を不透明）。特別な色に当たった画素は channel の色を 1 ずらす
    （0 = 赤。船だけ 2 = 青。コミット済みの絵を変えないため、そのまま残す）。"""
    img = img.resize((size, size), Image.LANCZOS)
    opaque = img.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img.convert("RGB").convert("RGBA"), mask=opaque)
    # 画素を 1 つずつ見るのは遅いので、特別な色があるときだけ置き換える
    colors = out.getcolors(1 << 16) or out.getcolors(size * size)
    bad = {c for _, c in colors if c[3] and (c[0] << 16 | c[1] << 8 | c[2]) in SPECIAL}
    if bad:
        px = out.load()
        for y in range(size):
            for x in range(size):
                if px[x, y] in bad:
                    rgb = list(px[x, y][:3])
                    rgb[channel] += 1 if rgb[channel] < 255 else -1
                    px[x, y] = (*rgb, 255)
    return out


class Canvas:
    """タイルの座標で描くセル。SS 倍に拡大して描き、finish で size 四方に縮める。

    shift は画面の座標に足すずれ（px。大きいセルの余白・レールの上の車輪の下がり・試験の絵のずれ）。
    height_scale は高さ（m）に掛ける倍率。
    """

    def __init__(self, shift=(0.0, 0.0), height_scale=1.0, size=V.CELL):
        self.size = size
        self.height_scale = height_scale
        self.img = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.shift = shift
        self.mask = playercolor.Mask()

    def scr(self, p, z):
        sx, sy = V.to_screen(p[0], p[1], z * self.height_scale)
        return (sx + self.shift[0]) * SS, (sy + self.shift[1]) * SS

    def poly(self, pts, color, player=None):
        """player は会社の色にする面の明るさの係数（None は普通の色）。"""
        self.d.polygon(pts, fill=color)
        self.mask.polygon(self.img.size, pts, player)

    def quad(self, p0, p1, z0, z1, color, player=None):
        self.poly([self.scr(p0, z0), self.scr(p1, z0), self.scr(p1, z1), self.scr(p0, z1)], color, player)

    def top(self, box, z, color):
        self.poly([self.scr(p, z) for p in box], color)

    def finish(self):
        return self.mask.apply(finish(self.img, self.size), SS)


def draw_marker(d, corners, origin, lane=None):
    """試験の印。corners は車体の地面の四隅（前の右・前の左・後の左・後の右）、origin は基準点、lane は車線の点。
    どれも SS 倍の絵の画面の座標。"""
    fr, fl = corners[0], corners[1]
    d.line(list(corners) + [corners[0]], fill=MARK, width=SS)
    d.line([fr, fl], fill=MARK2, width=2 * SS)
    if lane:
        d.ellipse([lane[0] - 2 * SS, lane[1] - 2 * SS, lane[0] + 2 * SS, lane[1] + 2 * SS], fill=MARK2)
    ox, oy = origin
    d.line([ox - 4 * SS, oy, ox + 4 * SS, oy], fill=MARK, width=SS)
    d.line([ox, oy - 2 * SS, ox, oy + 2 * SS], fill=MARK, width=SS)


def drive_lines(spec):
    """dat の動力・発車の音・煙の行。車両の表に無い項目は書かない。"""
    lines = []
    if "engine_type" in spec:
        lines.append(f"engine_type: {spec['engine_type']}")
    if "sound" in spec:
        lines.append(f"sound: {spec['sound']}  # 停留所から発車するときの音（docs/sound.md）")
    if "smoke" in spec:
        when = "走っている間いつも出る" if spec.get("engine_type") == "steam" else "加速中に出る"
        lines.append(f"smoke: {spec['smoke']}  # {when}（objects/smoke/。docs/smoke.md）")
    return lines


def dat_lines(spec, waytype, length, name=None, cell_size=None, freight=None):
    """dat の共通の中身（obj: vehicle から length まで）。車両を描くスクリプトはみなこれを使う。

    cell_size は 256 でないセルの表だけ（waytype の次に書く。船は length の後に書くので渡さない）。
    name・freight は表と違う値を書くとき（試験の絵の名前・旅客だけの車両）。
    """
    return [
        "obj: vehicle",
        f"name: {name or spec['name']}",
        "copyright: pak256.LongScale チーム",
        f"waytype: {waytype}",
        *([f"cell_size: {cell_size}"] if cell_size else []),
        f"freight: {freight or spec['freight']}",
        f"payload: {spec['payload']}",
        *drive_lines(spec),
        f"power: {spec['power']}",
        f"speed: {spec['speed']}",
        f"gear: {spec['gear']}",
        f"intro_year: {spec['intro_year']}",
        *([f"retire_year: {spec['retire_year']}"] if "retire_year" in spec else []),
        f"cost: {spec['cost']}",
        f"runningcost: {spec['runningcost']}",
        f"weight: {spec['weight']}",
        *([f"fixed_cost: {spec['fixed_cost']}"] if "fixed_cost" in spec else []),
        f"length: {length}",
    ]


BULK_TYPES = ("Kohle", "Eisenerz", "grain")   # ばら積み（分類 2）の車両の freight_types。材質は tools/blender/bulk_loads.py（#1185・#1607）
PIECE_TYPES = ("Moebel", "canned_food")   # 混載（分類 1）で家具の絵を持つ車両の freight_types。箱は tools/blender/food_boxes.py（#1607）。0 番は家具


def freight_rows(spec):
    """シートの行の名前（0 行 = 空、続いて積んだ絵）。モデルの ROWS と同じ並び。

    freight_types（積み荷ごとの絵の貨物の名前）があればその全部、freight_image だけなら freight の 1 つ、どちらも無ければ空の 1 行。
    """
    if spec.get("freight_types"):
        return ("empty", *spec["freight_types"])
    return ("empty", spec["freight"]) if spec.get("freight_image") else ("empty",)


def freight_lines(ref, types=None, has_image=False, comment="積み荷を積んだ絵（1 行）"):
    """dat の積んだ絵の行。ref(行, 向きの番号) はシートの行の絵の参照。

    types（貨物の名前の並び）があれば積み荷ごとの絵（freightimage[番号][向き] と freightimagetype[番号]。シートの 1 行目から）、
    has_image なら 1 行の積んだ絵、どちらも無ければ何も書かない。
    本体は、名前の合う絵が無い貨物に 0 番の絵を使う。同じ分類の貨物が 2 つ以上あるときは、全部を types に並べる。
    """
    lines = []
    if types:
        lines.append("freightimage:     # 積み荷ごとの絵（番号は下の freightimagetype の順。シートの 1 行目から）")
        for n in range(len(types)):
            lines.append(f"  {n}:")
            lines += [f"    {d}: {ref(n + 1, i)}" for i, d in enumerate(V.DIRECTIONS)]
        lines.append("freightimagetype: # どの積み荷にどの絵を使うか（貨物の名前）")
        lines += [f"  {n}: {goods}" for n, goods in enumerate(types)]
    elif has_image:
        lines.append(f"freightimage:     # {comment}")
        lines += [f"  {d}: {ref(1, i)}" for i, d in enumerate(V.DIRECTIONS)]
    return lines


def add_trial_args(ap):
    """試し描きの引数（--marker・--out・--only）を足す。"""
    ap.add_argument("--marker", action="store_true", help="試験の印を重ねる（git に入れない）")
    ap.add_argument("--out", default=None, help="書き出す場所（既定は、車両ごとのこのフォルダの下）")
    ap.add_argument("--only", action="append", default=[], help="書く車両の name（何回でも。既定は全部）")


def select(specs, only):
    """--only で選んだ車両。表に無い名前は止める。"""
    names = {s["name"] for s in specs}
    for n in only:
        if n not in names:
            sys.exit(f"車両が無い: {n}（{sorted(names)}）")
    return [s for s in specs if not only or s["name"] in only]
