"""港の護岸の部品（#1392）の絵（4 つの向き × 夏・雪と、夜の灯り・道具の絵）を Blender で描いて書き出す。MIT License。

舗装の切り抜きと床の色の段は駅前広場（../../station_plaza/blender/render_plaza.py）と荷さばき場（../../cargo_yard/blender/render_yard.py）と同じ。
違うのは升の辺に立つ縁石と柵の扱い: 升の外へ立ち上がる画素は残して、混ざった床の色だけを抜き（lift）、手前の辺より下の画素は消す。
シートの並びは ../draw_seawall.py。表（.yaml）は書かない。

使い方（Blender・Pillow・numpy が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/station/seawall/blender/render_seawall.py
    python -X utf8 objects/station/seawall/blender/render_seawall.py seawall --only r0 r0_snow   # 途中の絵だけ描き直す
    python -X utf8 objects/station/seawall/blender/render_seawall.py --icons-only             # 道具の絵だけを描き、今の PNG のその行だけを替える
    python -X utf8 objects/station/seawall/blender/render_seawall.py --assemble                  # 描かずに、途中の絵から PNG を組む
途中の絵とログは build/blender/seawall/<名前>/（git 無視）。
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)   # objects/station/seawall/
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [OUT, os.path.join(ROOT, "objects", "station", "station_plaza", "blender"), os.path.join(ROOT, "objects", "gui"),
                os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import greys  # noqa: E402
import iconsize  # noqa: E402
import seawall_layout as D  # noqa: E402
import lights  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import render_plaza as RP  # noqa: E402
import tool_art  # noqa: E402

CELL = 256
ICON_BG = RP.ICON_BG
VARIANTS = tuple(f"r{i}{w}" for w in ("", "_snow") for i in range(D.LAYOUTS)) + ("icon",)


def lift(px, share, foot):
    """升の外の画素から舗装を消す。縁石・柵と舗装が混ざった画素は、近くの舗装だけの画素の色を割合の分だけ引いて、物の色に戻す。"""
    src = px.copy()
    for y, x in zip(*np.nonzero(~foot & (share > 0))):
        part = share[y, x]
        box = np.s_[max(0, y - 3):y + 4, max(0, x - 3):x + 4]
        bare = src[box][share[box] > 0.99]
        if part > 0.5 or not len(bare):
            px[y, x] = 0
            continue
        own = (src[y, x, :3] - part * bare[:, :3].mean(0)) / (1 - part)
        pure = src[box][(share[box] == 0) & (src[box][..., 3] == 255)][:, :3]     # 引きすぎて黒い点にならないよう、近くの物だけの画素の色の幅に収める
        lo, hi = (pure.min(0), pure.max(0)) if len(pure) else (0, 255)
        px[y, x, :3] = np.clip(own, lo, hi).round()


def picture(key, work, v):
    """変種 v の (建物, 夜の灯りか None)。"""
    raw = Image.open(os.path.join(work, f"{v}_raw.png"))
    art, _ = post.downsample(raw, CELL, rgba=True)
    share, foot = RP.ground_share(os.path.join(work, f"{v}_ground.png")), RP.footprint()
    px = np.array(art)
    lift(px, share, foot)
    paved = foot & (share > 0.5)
    if D.SEAWALLS[key]["kind"] == "quay" and not v.endswith("_snow"):
        px[paved, :3] = np.array(greys.level_art(art.convert("RGB"), "station/ports/quay_plain"))[paved]      # 荷さばき場・岸壁の床と同じ
    else:
        px[paved, :3] = RP.same_tint(px[paved, :3])
    below = np.cumsum(foot[::-1], 0)[::-1] == 0  # 列ごとに、升の一番下の画素より下
    px[below] = 0
    if not (px[foot][:, 3] == 255).all():
        raise SystemExit(f"{key} {v}: 升の地面に透けた画素がある（{int((px[foot][:, 3] != 255).sum())} 個）")
    art = Image.fromarray(px)
    safe = post.avoid_special(art.convert("RGB")).convert("RGBA")
    clean = Image.new("RGBA", art.size, (0, 0, 0, 0))
    clean.paste(safe, mask=art.getchannel("A"))
    if not D.SEAWALLS[key]["lit"]:
        return clean, None
    mask = Image.open(os.path.join(work, f"{v}_light.png")).convert("RGBA").getchannel("R")
    back, front = lights.apply(clean, mask, mask.width // CELL)
    glow = Image.open(os.path.join(work, f"{v}_glow.png")).convert("RGBA").getchannel("R")
    lights.ground_glow(back, front, glow, glow.width // CELL)
    return back, front


def sheet(key, work):
    """途中の絵から、物 key のシート（RGBA。透明は α 0）を組む。"""
    back_row, front_row, icon_row = D.rows(key)
    out = Image.new("RGBA", (CELL * D.LAYOUTS, CELL * (icon_row + 1)), (0, 0, 0, 0))
    for v in VARIANTS[:-1]:
        i, season = int(v[1]), int(v.endswith("_snow"))
        back, front = picture(key, work, v)
        out.paste(back, (i * CELL, (back_row + season) * CELL))
        if front is not None:
            out.paste(front, (i * CELL, (front_row + season) * CELL))
    put_icon(out, key, work)
    return out


def put_icon(out, key, work):
    """シート out の道具の絵のセルに、途中の絵から組んだ道具の絵を入れる。"""
    art = post.cell(os.path.join(work, "icon_raw.png"), CELL * iconsize.scale("icon", CELL))
    icon = tool_art.tool_icon(art, ICON_BG, key).convert("RGBA")
    out.paste((0, 0, 0, 0), (0, D.rows(key)[2] * CELL, CELL, (D.rows(key)[2] + 1) * CELL))
    out.paste(icon, (0, D.rows(key)[2] * CELL), tool_art.mask(icon.convert("RGB")))


def replace_icon(key, work):
    """今の <物>.png の、道具の絵のセルだけを描き直した物に替える。全部を描き直すと、GPU の描画の揺れで地図に置く絵の画素も変わる。"""
    path = os.path.join(OUT, f"{key}.png")
    out = Image.open(path).convert("RGBA")
    put_icon(out, key, work)
    out.save(path, optimize=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", help=f"描く物（既定は全部: {' '.join(D.SEAWALLS)}）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "seawall"), help="途中の絵とログの置き場")
    ap.add_argument("--only", nargs="+", choices=VARIANTS, help="描く変種。途中の絵だけを描く")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵（全部の変種）からシートを組む")
    ap.add_argument("--icons-only", action="store_true", help="道具の絵だけを描き、今の PNG のその行だけを替える")
    a = ap.parse_args(argv)
    if a.icons_only and (a.only or a.assemble):
        ap.error("--icons-only は --only・--assemble と一緒に使わない")
    unknown = [k for k in a.keys if k not in D.SEAWALLS]
    if unknown:
        ap.error(f"知らない名前: {unknown}（{list(D.SEAWALLS)}）")
    if a.only and a.assemble:
        ap.error("--only と --assemble は一緒に使わない")
    for key in a.keys or D.SEAWALLS:
        work = os.path.join(os.path.abspath(a.work), key)
        os.makedirs(work, exist_ok=True)
        if not a.assemble:
            render.run_blender(render.command(render.find_blender(a.blender), os.path.join(HERE, f"{key}.py"), work, a.only or (("icon",) if a.icons_only else VARIANTS)),
                               os.path.join(work, "blender.log"))
        if a.icons_only:
            replace_icon(key, work)
            print(f"[seawall] {key}.png の道具の絵を替えた", flush=True)
            continue
        if a.only:
            print(f"[seawall] {key} の {' '.join(a.only)} を {work} に描いた（PNG は --assemble で組む）", flush=True)
            continue
        sheet(key, work).save(os.path.join(OUT, f"{key}.png"), optimize=True)
        print(f"[seawall] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
