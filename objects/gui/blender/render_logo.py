"""起動のロゴの見本を作る（#807）。Blender（logo_scene.py）の絵に、紺の地と字を Pillow で重ねる。MIT License。

使い方: python -X utf8 objects/gui/blender/render_logo.py <出力のフォルダ> [--skip-render]
出力: <変種>_384.png（BigLogo の全体）と <変種>_128.png（Logo）。途中の絵は <出力>/r/。
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))

BIG = 384
NAVY = (20, 40, 78)
NAVY2 = (36, 84, 140)
WHITE = (245, 245, 240)
GOLD = (240, 190, 60)


def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def shrink(im, size):
    """乗算済みの α で縮める（縁に黒い輪が出ない）。"""
    a = np.asarray(im.convert("RGBA"), dtype=np.float32) / 255.0
    a[..., :3] *= a[..., 3:4]
    pre = Image.fromarray((a * 255 + 0.5).astype(np.uint8), "RGBA").resize((size, size), Image.LANCZOS)
    b = np.asarray(pre, dtype=np.float32) / 255.0
    al = b[..., 3:4]
    b[..., :3] = np.where(al > 0, b[..., :3] / np.maximum(al, 1e-6), 0)
    return Image.fromarray((np.clip(b, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def compose(scene_rgba, ss=3):
    w = BIG * ss
    bg = Image.new("RGBA", (w, w))
    d = ImageDraw.Draw(bg)
    for y in range(w):
        t = y / (w - 1)
        d.line((0, y, w, y), fill=tuple(int(NAVY[i] * (1 - t) + NAVY2[i] * t) for i in range(3)) + (255,))
    bg.alpha_composite(scene_rgba.resize((w, w), Image.LANCZOS) if scene_rgba.size != (w, w) else scene_rgba)
    d = ImageDraw.Draw(bg)
    d.text((w / 2, 50 * ss), "pak256", font=_font(64 * ss), fill=WHITE, anchor="mm")
    d.text((w / 2, 335 * ss), "LongScale", font=_font(60 * ss), fill=GOLD, anchor="mm", stroke_width=2 * ss, stroke_fill=GOLD)
    return bg.resize((BIG, BIG), Image.LANCZOS).convert("RGB")


def main():
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    if "--skip-render" not in sys.argv:
        import render
        cmd = render.command(render.find_blender(), os.path.join(HERE, "logo_scene.py"), os.path.join(out, "r"))
        render.run_blender(cmd, os.path.join(out, "blender.log"))
    for v in ("a", "b", "c"):
        raw = os.path.join(out, "r", f"{v}_raw.png")
        if not os.path.isfile(raw):
            continue
        big = compose(Image.open(raw).convert("RGBA"))
        big.save(os.path.join(out, f"{v}_384.png"))
        big.resize((128, 128), Image.LANCZOS).save(os.path.join(out, f"{v}_128.png"))
        print("書いた", v)


if __name__ == "__main__":
    main()


# ---- 案 B（等倍。#807）: 字を絵に重ねる 3 通り ----
from PIL import ImageFilter  # noqa: E402

SHIFT_X = -12   # 絵を左へ（等倍の px。整数なのでぼけない）。先頭の車両を全部見せる


def _gradient(w):
    bg = Image.new("RGBA", (w, w))
    d = ImageDraw.Draw(bg)
    for y in range(w):
        t = y / (w - 1)
        d.line((0, y, w, y), fill=tuple(int(NAVY[i] * (1 - t) + NAVY2[i] * t) for i in range(3)) + (255,))
    return bg


def compose_b(scene_rgba, style, ss=3):
    """style: 1 縁取り / 2 縁取り + 影 / 3 字の後ろの帯。"""
    w = BIG * ss
    bg = _gradient(w)
    sc = Image.new("RGBA", (w, w))
    sc.paste(scene_rgba, (SHIFT_X * ss, 0))
    bg.alpha_composite(sc)
    texts = (("pak256", (372 * ss, 34 * ss), "rm", 60 * ss, WHITE), ("LongScale", (10 * ss, 352 * ss), "lm", 56 * ss, GOLD))
    if style == 3:
        band = Image.new("RGBA", (w, w), (0, 0, 0, 0))
        px = band.load()
        for y in range(w):
            t = y / ss
            a = 0.0
            if t < 56:
                a = 0.75 * (1 - t / 56)
            elif t > 322:
                a = 0.85 * min(1.0, (t - 322) / 40)
            if a:
                for x in range(w):
                    px[x, y] = NAVY + (int(255 * a),)
        bg.alpha_composite(band)
    if style == 2:
        sh = Image.new("RGBA", (w, w), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        for s, xy, anc, size, col in texts:
            sd.text((xy[0] + 3 * ss, xy[1] + 4 * ss), s, font=_font(size), fill=(5, 12, 30, 200), anchor=anc, stroke_width=4 * ss, stroke_fill=(5, 12, 30, 200))
        bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4 * ss)))
    d = ImageDraw.Draw(bg)
    stroke = {1: 4, 2: 3, 3: 0}[style]
    for s, xy, anc, size, col in texts:
        if style == 3:   # 金の LongScale は今と同じく縁取りで太らせる
            d.text(xy, s, font=_font(size), fill=col, anchor=anc, stroke_width=2 * ss if col == GOLD else 0, stroke_fill=col)
        else:
            d.text(xy, s, font=_font(size), fill=col, anchor=anc, stroke_width=stroke * ss, stroke_fill=NAVY)
            if col == GOLD:   # 縁取りの内側で金を太らせる（今と同じ）
                d.text(xy, s, font=_font(size), fill=col, anchor=anc, stroke_width=2 * ss, stroke_fill=col)
    return bg.resize((BIG, BIG), Image.LANCZOS).convert("RGB")


def compose_small_crop(scene_rgba, box=(250, 215), size=128, ss=3):
    """小さい Logo の (a): 等倍の絵を切り取る（box は等倍の px の左上）。先頭の車両と建物の一部。字は縮めて縁取りで重ねる。"""
    w = BIG * ss
    bg = _gradient(w)
    sc = Image.new("RGBA", (w, w))
    sc.paste(scene_rgba, (SHIFT_X * ss, 0))
    bg.alpha_composite(sc)
    x, y = box
    c = bg.crop((x * ss, y * ss, (x + size) * ss, (y + size) * ss))
    d = ImageDraw.Draw(c)
    W = size * ss
    for s_, xy, anc, sz, col in (("pak256", (W - 6 * ss, 15 * ss), "rm", 24 * ss, WHITE), ("LongScale", (6 * ss, size * ss - 14 * ss), "lm", 22 * ss, GOLD)):
        d.text(xy, s_, font=_font(sz), fill=col, anchor=anc, stroke_width=2 * ss, stroke_fill=NAVY)
        if col == GOLD:
            d.text(xy, s_, font=_font(sz), fill=col, anchor=anc, stroke_width=1 * ss, stroke_fill=col)
    return c.resize((size, size), Image.LANCZOS).convert("RGB")
