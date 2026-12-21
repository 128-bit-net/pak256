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
