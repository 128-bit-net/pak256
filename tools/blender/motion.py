"""複数のタイルの建物・産業の動き（コマ送り）を、back と front のコマに分ける。MIT License。Pillow だけ。

モデルは、コマ 0 の絵（変種の名前は今のまま）と、動く部品を作らない絵（`<変種>_base`）と、コマ 1 以降（`<変種>_p<番号>`）を持つ。
動く所（どれかのコマが base と違う画素）は back を base の画素にし、全部のコマ（0 も）を front に描く。
輪郭の外へ動く部品（旗・車輪の輻）は、back に残すと前のコマの画素が消えないため。
街灯の足元の光がある画素は、部品の無いコマには光を残す（その画素の色は base になり、コマ 0 との差は MOVED 以下）。コマ 0 を重ねた絵は、今の絵と画素まで同じになる
（違えば止める）。動く所のほかの画素は今の絵のまま。決まりは docs/blender-art.md の「夜の灯り」の動く部品の項。
"""
from PIL import Image, ImageChops

from collections import Counter

import cells
import lights
import playercolor
import post

# コマの間で、これより色が違う画素だけを動いた部品とする（それ以下は描画のノイズ）。
# objects/city/town_buildings/blender/render_buildings.py の MOVED と同じ値。
MOVED = 16
LIGHT_HIDDEN_PIXELS = 8   # 動く所の灯りを黙って外してよい画素の数（部品の隙間から覗く分。超えれば灯りか部品を離す）


def moved(base, frame):
    """base と frame（RGB、透明は post.CLEAR）で動いた画素の L のマスク。"""
    r, g, b = ImageChops.difference(base, frame).split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v > MOVED else 0)


def opaque(img):
    """RGB の絵の、透明色でない画素の L のマスク。"""
    out = Image.new("L", img.size, 0)
    out.putdata([0 if p == post.CLEAR else 255 for p in img.getdata()])
    return out


def color_edges(base, frame, mask_path):
    """動く布の縁の灰色の 1px を会社の色にする。frame（RGB）を書き換えて返す。

    会社の色は、画素の 3 x 3 の標本の過半が会社の色の面のときだけ置く（playercolor.Mask.apply）。縁の画素は、絵は不透明でも
    過半に届かず、下の灰色が残る。後ろに何も無い（base が透明な）画素は灰色が点に見えるので、面の標本が 1 つでもあれば色にする。"""
    mask = Image.open(mask_path).convert("RGBA").getchannel("R")
    ss = mask.width // frame.width
    src, px, under = mask.load(), frame.load(), base.load()
    player = set(playercolor.PALETTE)
    for y in range(frame.height):
        for x in range(frame.width):
            if under[x, y] != post.CLEAR or px[x, y] == post.CLEAR or px[x, y] in player:
                continue
            hit = [v for j in range(ss) for i in range(ss) if 0 < (v := src[x * ss + i, y * ss + j]) <= len(playercolor.PALETTE)]
            if hit:
                px[x, y] = playercolor.PALETTE[Counter(hit).most_common(1)[0][0] - 1]
    return frame


def split(base, frames, light_mask, glow_path=None):
    """全体の 1 枚の絵（灰色の段をそろえた後）から (動く所のマスク, back, [front のコマ]) を返す。back と front は RGBA。

    base = 動く部品の無い絵、frames = コマ 0 からの絵、light_mask = コマ 0 の灯りのマスク（`_light.png`）。
    glow_path = 街灯の足元の光のマスク（`_glow.png`。無ければ置かない）。"""
    mask = Image.new("L", base.size, 0)
    for f in frames:
        mask = ImageChops.lighter(mask, moved(base, f))
    still = frames[0].copy()
    still.paste(base, (0, 0), mask)
    back, over = lights.apply(still, light_mask, light_mask.width // still.width)
    if ImageChops.multiply(mask, over.getchannel("A").point(lambda a: 255 if a else 0)).getbbox():
        raise SystemExit("灯りが動く部品に重なっている")
    # 灯りの光は無くても、昼の色を置き換える灯りの画素（本体の特別色）が、動く部品の縁の画素にかかることがある
    # （灯りのマスクは 3 倍の標本で、部品の隙間から灯りが覗く。#1418 の炭鉱の配置 1 の 1px）。動く所では灯りを置かない。
    ss = light_mask.width // still.width
    size = mask.resize(light_mask.size, Image.NEAREST)
    hidden = ImageChops.multiply(light_mask.convert("L").point(lambda a: 255 if a else 0), size)
    count = sum(hidden.resize(still.size, Image.BOX).histogram()[1:])      # 標本が 1 つでも掛かる画素の数
    if count > LIGHT_HIDDEN_PIXELS:
        raise SystemExit(f"灯りが動く部品に掛かっている（{count} 画素）")
    if count:
        print(f"[motion] 動く所の灯りを {count} 画素ぶん置かない", flush=True)
    light_mask = light_mask.copy()
    light_mask.paste(0, (0, 0), size)
    back, _ = lights.apply(still, light_mask, ss)
    if glow_path:
        lights.ground_glow_file(back, over, glow_path)
    lit = over.getchannel("A").point(lambda a: 255 if a else 0)

    def drawn(f):
        """コマ f の front にコマの画素を置く所。足元の光がある画素は、そのコマで部品が無ければ光のままにする（旗の通り道で光が欠けない）。"""
        return ImageChops.subtract(mask, ImageChops.multiply(lit, ImageChops.invert(moved(base, f))))

    fronts = []
    for f in frames:
        front = over.copy()
        front.paste(f.convert("RGBA"), (0, 0), ImageChops.multiply(drawn(f), opaque(f)))
        if ImageChops.multiply(mask, ImageChops.multiply(opaque(still), ImageChops.invert(opaque(f)))).getbbox():
            raise SystemExit("動く所で、コマが透明なのに back が不透明（前のコマの画素が消えない）")
        fronts.append(front)
    # コマ 0 を重ねた絵は、動きを分ける前の絵と同じ
    want = lights.apply(frames[0], light_mask, light_mask.width // still.width)
    if glow_path:
        lights.ground_glow_file(*want, glow_path)
        cover = ImageChops.multiply(drawn(frames[0]), opaque(frames[0]))     # 光は動く部品の下
        want[0].paste(frames[0].convert("RGBA"), (0, 0), cover)
        want[1].paste((0, 0, 0, 0), (0, 0), cover)
    got, whole = Image.alpha_composite(back, fronts[0]), Image.alpha_composite(*want)
    kept = ImageChops.subtract(mask, drawn(frames[0]))     # 光を残した画素は base の色（コマ 0 との差は MOVED 以下）
    for img in (got, whole):
        img.paste((0, 0, 0, 0), (0, 0), kept)
    if got.tobytes() != whole.tobytes():
        raise SystemExit("back にコマ 0 を重ねた絵が、分ける前の絵と違う")
    return mask, back, fronts


def owners(still, other, mask):
    """タイル番号の並び。動く所（mask）は other の番号、ほかは still の番号。"""
    return [o if m else s for s, o, m in zip(still, other, mask.getdata())]


def cut(layer, tmap, nx, ny, site_origin, cell, origin):
    """RGBA の全体の絵を、タイル番号の並び tmap でセルに切り、(列 = タイル x、行 = タイル y) の 1 枚にする。
    不透明な画素がタイル番号を持たない・セルの窓をはみ出すと止まる。"""
    size = layer.width
    out = Image.new("RGBA", (cell * nx, cell * ny), (0, 0, 0, 0))
    src = layer.load()
    dst = out.load()
    for y in range(size):
        for x in range(size):
            px = src[x, y]
            if not px[3]:
                continue
            k = tmap[y * size + x]
            if k < 0:
                raise SystemExit(f"タイル番号の無い画素 ({x}, {y})")
            tx, ty = k % nx, k // nx
            wx, wy = cells.window(tx, ty, nx, ny, site_origin, cell, origin)
            cx, cy = x - wx, y - wy
            if not (0 <= cx < cell and 0 <= cy < cell):
                raise SystemExit(f"タイル ({tx}, {ty}) の画素 ({x}, {y}) がセルの窓の外")
            dst[tx * cell + cx, ty * cell + cy] = px
    return out


def moving_tiles(front_sheets, nx, ny, cell):
    """コマごとの front のシート（同じ大きさ）で、コマの間で違う画素のあるタイル (tx, ty) の並び。"""
    out = []
    for ty in range(ny):
        for tx in range(nx):
            box = (tx * cell, ty * cell, (tx + 1) * cell, (ty + 1) * cell)
            first = front_sheets[0].crop(box).tobytes()
            if any(f.crop(box).tobytes() != first for f in front_sheets[1:]):
                out.append((tx, ty))
    return out
