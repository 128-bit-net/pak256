"""標準軌のレールだけの重ねる道（pak256_rail_overlay。#364）を、狭軌・広軌の上に重ねた画面で撮る。MIT License。

使い方（リポジトリの直下から。build/pak は tools/build.py で組んでおく）:
    python -X utf8 docs/records/2026-12-18_overlay-track-screens/shoot.py --env <検証環境> --port <ポート> --out <出力先> [--snow] [--only ground|struct] [--probe]
場面は overlay_ground.nut（地上）と overlay_struct.nut（橋・高架・トンネル）。狭軌・広軌それぞれ「下の道だけ」と「下の道 + 重ねる道」を
x 方向に 4 つ並べて作り、同じ位置・同じ拡大（等倍。拡大 3）で撮って、最近傍で 2 倍に拡大し、パネルごとに名前を焼き込んで並べる。
右側通行（drive="right"）。出力: <out>/<plain|snow>_<narrow|wide>_<ground|struct>.png と、撮った画面の生の画像（<out>/raw/）。
--probe は、撮影の道具（切り抜きの位置・ラベル）だけを 1 場面で試す（本番の前に 1 度流す）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
from game import Game  # noqa: E402
from shot_compare import _font  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

OVER = "pak256_rail_overlay"
GAUGES = (
    ("narrow", "狭軌", dict(way="pak256_narrow_rail", br="pak256_narrow_rail_bridge", el="pak256_narrow_rail_elev",
                          tn="pak256_narrow_rail_tunnel", wt="wt_narrowgauge")),
    ("wide", "広軌", dict(way="pak256_wide_rail", br="pak256_wide_rail_bridge", el="pak256_wide_rail_elev",
                         tn="pak256_wide_rail_tunnel", wt="wt_maglev")),
)
STRUCT_DY = 100  # 橋・高架・トンネルの列は、地上の場面の 100 升南に置く
# (名前, 中心の x の差, 中心の y の差, 切り抜く幅, 高さ)。拡大は等倍。差は 1 つの場面の西端・北端から
GROUND = (("直線（東西）", 4, 0, 320, 200), ("直線（南北）", 12, 4, 320, 200), ("曲がり", 22, 0, 320, 240), ("T 字", 4, 12, 320, 240),
          ("十字", 16, 14, 320, 240), ("斜め", 29, 3, 320, 240), ("斜めの分岐", 30, 12, 320, 240),
          ("1 段の坂", 5, 26, 320, 240), ("2 段の坂", 17, 26, 320, 240))
STRUCT = (("橋（東西）", 7, 0, 400, 280), ("橋（南北）", 7, 15, 400, 280), ("高架（東西）", 7, 26, 400, 280), ("高架（南北）", 7, 37, 400, 280),
          ("トンネル（東西）", 2, 50, 400, 280), ("トンネル（南北）", 7, 60, 400, 280))
BAND, GAP, SCALE = 30, 8, 2
BACK, LINE = (235, 235, 235), (120, 120, 120)


def head(ox, oy, z, spec, over):
    return ('OX <- %d; OY <- %d; Z <- %d; WAY <- "%s"; BR <- "%s"; EL <- "%s"; TN <- "%s"; WT <- %s; OVER <- "%s";\n'
            % (ox, oy, z, spec["way"], spec["br"], spec["el"], spec["tn"], spec["wt"], over))


def panel(raw, center, size, label, font):
    with Image.open(raw) as im:
        im = im.convert("RGB")
        w, h = min(size[0], im.width), min(size[1], im.height)
        left = max(0, min(center[0] - w // 2, im.width - w))
        top = max(0, min(center[1] - h // 2, im.height - h))
        part = im.crop((left, top, left + w, top + h)).resize((w * SCALE, h * SCALE), Image.NEAREST)
    out = Image.new("RGB", (part.width, part.height + BAND), BACK)
    out.paste(part, (0, BAND))
    ImageDraw.Draw(out).text((8, 4), label, font=font, fill=(0, 0, 0))
    return out


def sheet(pairs, path):
    """pairs: [(左のパネル, 右のパネル)]。2 組ずつ 1 行に並べて path に書く。"""
    cols = 2
    pw, ph = pairs[0][0].size
    rows = (len(pairs) + cols - 1) // cols
    width = cols * (2 * pw + GAP) + (cols - 1) * GAP * 3
    out = Image.new("RGB", (width, rows * (ph + GAP * 2)), LINE)
    for i, (a, b) in enumerate(pairs):
        x = (i % cols) * (2 * pw + GAP + GAP * 3)
        y = (i // cols) * (ph + GAP * 2)
        out.paste(a, (x, y))
        out.paste(b, (x + pw + GAP, y))
    out.save(path)
    print("書いた", path, out.size, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--snow", action="store_true")
    ap.add_argument("--only", choices=("ground", "struct"))
    ap.add_argument("--probe", action="store_true")
    a = ap.parse_args()
    raw_dir = os.path.join(a.out, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    OX, OY, Z, tag = (612, 100, 8, "snow") if a.snow else (100, 100, 0, "plain")
    font, _ = _font()
    groups = [("ground", GROUND, 0, "overlay_ground.nut"), ("struct", STRUCT, STRUCT_DY, "overlay_struct.nut")]
    if a.only:
        groups = [g for g in groups if g[0] == a.only]
    with Game(a.env, "flat_1024_left_3", a.port, drive="right", simuconf_extra=["show_names = 0"]) as g:
        # 場面: 狭軌（下だけ・+重ねる道）、広軌（下だけ・+重ねる道）を 40 升おきに東へ
        for gname, views, dy, nut in groups:
            for gi, (key, jp, spec) in enumerate(GAUGES):
                for oi, over in enumerate(("", OVER)):
                    x0 = OX + (gi * 2 + oi) * 40
                    out = g.sq_file(os.path.join(HERE, nut), head=head(x0, OY + dy, Z, spec, over), timeout=240)
                    print(gname, key, over or "下だけ", out.strip().replace("\n", " | "), flush=True)
        g.settle(5)
        for gname, views, dy, nut in groups:
            for gi, (key, jp, spec) in enumerate(GAUGES):
                pairs = []
                for vname, cx, cy, cw, ch in views:
                    if a.probe and vname != views[0][0]:
                        continue
                    panels = []
                    for oi, label in enumerate(("単独", "+ 重ねる道")):
                        x0 = OX + (gi * 2 + oi) * 40
                        raw = os.path.join(raw_dir, "%s_%s_%s_%d_%s.png" % (tag, key, gname, oi, vname.replace(" ", "").replace("（", "_").replace("）", "")))
                        center = g.capture_at(raw, x0 + cx, OY + dy + cy, 3)
                        panels.append(panel(raw, center, (cw, ch), "%s %s  %s" % (jp, label, vname), font))
                    pairs.append(tuple(panels))
                if pairs:
                    sheet(pairs, os.path.join(a.out, "%s_%s_%s.png" % (tag, key, gname)))


main()
