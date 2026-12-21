"""pak256.LongScale のロゴの絵（BigLogo・Logo）。MIT License。

draw_gui.py から使う。意匠（2026-12-21、#807）: 街の建物（役場・集合住宅・オフィス）の手前を、電車 4 両（約 80m）が走る。
絵は **等倍**（ゲームの 1px = 絵の 1px。1 タイル = 256px）で、車両の長さが実物に比例する pak256 の売りがそのまま見える。
字（pak256・LongScale）は絵に重ね、紺の縁取りで浮かせる。字は Pillow が同梱するフォントで描いて焼き込む。

絵（logo_scene.png。背景が透明の 1152×1152）は Blender で描いて git に入れてある（blender/logo_scene.py を make_logo_scene.py が流す）。
素材を固定してあるので、車両・建物のモデルが変わってもロゴは勝手に変わらない。ロゴを新しくするときだけ make_logo_scene.py を流し直す。
このファイルは Pillow だけで動く（CI でも流れる）。
本体は BigLogo を 4 枚（左上・右上・左下・右下）で 2×2 に並べる（simloadingscreen.cc）。
絵は全面が不透明な四角（makeobj が透明な縁を切って 4 枚の位置がずれないように）。
"""
import os

import draw_ground as dg  # draw_gui.py が path に足す。特別な色を避ける rgba を借りる
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = os.path.join(HERE, "logo_scene.png")
BIG = 384          # 4 枚を並べた全体の一辺
SS = 3             # 場面を描いた倍率（logo_scene.png は BIG × SS 四方）
NAVY = (20, 40, 78)
NAVY2 = (36, 84, 140)
WHITE = (245, 245, 240)
GOLD = (240, 190, 60)

# 字の置き場（等倍の px。anchor は PIL の。電車の先頭車と役場の時計塔には重ねない）
TITLE = dict(text="pak256", xy=(372, 34), anchor="rm", size=60, fill=WHITE)
SUBTITLE = dict(text="LongScale", xy=(10, 336), anchor="lm", size=56, fill=GOLD)
OUTLINE = 4        # 紺の縁取りの太さ（字の外へ）
# 小さい Logo は、大きい絵の等倍の切り取り（左上の位置と一辺）。先頭の車両とオフィスの一部
SMALL_BOX = (250, 215)
SMALL = 128
SMALL_TITLE = dict(text="pak256", xy=(122, 15), anchor="rm", size=24, fill=WHITE)
SMALL_SUBTITLE = dict(text="LongScale", xy=(6, 106), anchor="lm", size=22, fill=GOLD)
SMALL_OUTLINE = 2


def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _safe(im):
    """makeobj の特別な色（プレイヤー色など）を避ける（draw_ground の rgba と同じ決まり）。"""
    data = [dg.rgba(*p[:3])[:3] for p in im.convert("RGB").getdata()]
    out = Image.new("RGB", im.size)
    out.putdata(data)
    return out


def _stage(ss=SS):
    """紺のグラデーションの地に、場面を重ねた物（ss 倍）。全面が不透明。"""
    w = BIG * ss
    bg = Image.new("RGBA", (w, w))
    d = ImageDraw.Draw(bg)
    for y in range(w):
        t = y / (w - 1)
        d.line((0, y, w, y), fill=tuple(int(NAVY[i] * (1 - t) + NAVY2[i] * t) for i in range(3)) + (255,))
    with Image.open(SCENE) as f:
        scene = f.convert("RGBA")
    if scene.size != (w, w):
        raise ValueError(f"logo_scene.png は {w}×{w} のはず: {scene.size}")
    bg.alpha_composite(scene)
    return bg


def _label(d, spec, ss, outline, offset=(0, 0)):
    xy = ((spec["xy"][0] - offset[0]) * ss, (spec["xy"][1] - offset[1]) * ss)
    font = _font(spec["size"] * ss)
    d.text(xy, spec["text"], font=font, fill=spec["fill"], anchor=spec["anchor"], stroke_width=outline * ss, stroke_fill=NAVY)
    if spec["fill"] == GOLD:   # LongScale は大きく、太く（金で縁取りして太らせる）
        d.text(xy, spec["text"], font=font, fill=GOLD, anchor=spec["anchor"], stroke_width=max(1, outline // 2) * ss, stroke_fill=GOLD)


def label_boxes():
    """字（縁取りを含む）の外接枠を、等倍の px で返す。{名前: (左, 上, 右, 下)}。検査用（絵の端に触れていないか）。"""
    out = {}
    probe = ImageDraw.Draw(Image.new("L", (8, 8)))
    for name, spec, outline, scale in (("title", TITLE, OUTLINE, 1), ("subtitle", SUBTITLE, OUTLINE, 1),
                                       ("small_title", SMALL_TITLE, SMALL_OUTLINE, 1), ("small_subtitle", SMALL_SUBTITLE, SMALL_OUTLINE, 1)):
        x0, y0, x1, y1 = probe.textbbox((spec["xy"][0] * 4, spec["xy"][1] * 4), spec["text"], font=_font(spec["size"] * 4),
                                        anchor=spec["anchor"], stroke_width=outline * 4)
        out[name] = (x0 / 4, y0 / 4, x1 / 4, y1 / 4)
    return out


def draw_big():
    """BIG×BIG の絵（全面不透明）。"""
    im = _stage()
    d = ImageDraw.Draw(im)
    _label(d, TITLE, SS, OUTLINE)
    _label(d, SUBTITLE, SS, OUTLINE)
    return _safe(im.resize((BIG, BIG), Image.LANCZOS)).convert("RGBA")


def big_cells():
    """BigLogo の 4 枚（左上・右上・左下・右下）。"""
    im = draw_big()
    h = BIG // 2
    return [im.crop((x, y, x + h, y + h)) for y in (0, h) for x in (0, h)]


def small(size=SMALL):
    """小さな Logo。大きな絵の等倍の切り取り（先頭の車両とオフィスの一部）に、字を縮めて重ねたもの。"""
    if size != SMALL:
        raise ValueError("小さな Logo は 128px（切り取りの位置を決めてある）")
    ox, oy = SMALL_BOX
    st = _stage().crop((ox * SS, oy * SS, (ox + size) * SS, (oy + size) * SS))
    d = ImageDraw.Draw(st)
    _label(d, SMALL_TITLE, SS, SMALL_OUTLINE)
    _label(d, SMALL_SUBTITLE, SS, SMALL_OUTLINE)
    return _safe(st.resize((size, size), Image.LANCZOS)).convert("RGBA")
