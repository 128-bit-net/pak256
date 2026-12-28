"""港の荷さばき場の部品（#1391）の絵（4 つの向き × 夏・雪と、道具の絵）を Blender で描いて書き出す。MIT License。

舗装の切り抜きと雪の床の色の段は駅前広場（../../station_plaza/blender/render_plaza.py）、夏の床の色の段は岸壁と同じ関数を使う。
シートの並びは ../draw_yard.py。表（.yaml）は書かない。

使い方（Blender・Pillow・numpy が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/station/cargo_yard/blender/render_yard.py
    python -X utf8 objects/station/cargo_yard/blender/render_yard.py cargo_yard --only r0 r0_snow   # 途中の絵だけ描き直す
    python -X utf8 objects/station/cargo_yard/blender/render_yard.py --assemble                     # 描かずに、途中の絵から PNG を組む
途中の絵とログは build/blender/cargo_yard/<名前>/（git 無視）。
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)   # objects/station/cargo_yard/
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [OUT, os.path.join(ROOT, "objects", "station", "station_plaza", "blender"), os.path.join(ROOT, "objects", "gui"),
                os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import greys  # noqa: E402
import iconsize  # noqa: E402
import lights  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import render_plaza as RP  # noqa: E402
import tool_art  # noqa: E402
import yard_layout as D  # noqa: E402

CELL = 256
ICON_BG = RP.ICON_BG
VARIANTS = tuple(f"r{i}{w}" for w in ("", "_snow") for i in range(D.LAYOUTS)) + ("icon",)
UPPER = tuple(f"r{i}_up{w}" for w in ("", "_snow") for i in range(D.LAYOUTS))      # 背の高い物（tall）の上の段（セルの真上の 256px）


def variants(key):
    return VARIANTS + (UPPER if D.upper_row(key) is not None else ())


def picture(key, work, v):
    """変種 v の (建物, 夜の灯りか None)。"""
    raw = Image.open(os.path.join(work, f"{v}_raw.png"))
    art, _ = post.downsample(raw, CELL, rgba=True)
    share, foot = RP.ground_share(os.path.join(work, f"{v}_ground.png")), RP.footprint()
    px = np.array(art)
    floor = share > 0.5
    # 夏の床は岸壁（ports/blender/render_ports.py）と同じ greys.level_art を通す。same_tint だと青が 8 段に丸まり、岸壁の床と色味がずれる
    px[floor, :3] = RP.same_tint(px[floor, :3]) if v.endswith("_snow") else np.array(greys.level_art(art.convert("RGB"), "station/ports/quay_plain"))[floor]
    px[~foot & (share > 0)] = 0                 # 升の外の舗装と、それに少しでも混ざる物の縁を消す
    if not (px[foot][:, 3] == 255).all():
        raise SystemExit(f"{key} {v}: 升の地面に透けた画素がある")
    art = Image.fromarray(px)
    safe = post.avoid_special(art.convert("RGB")).convert("RGBA")
    safe.putalpha(art.getchannel("A"))
    clean = Image.new("RGBA", art.size, (0, 0, 0, 0))
    clean.paste(safe, mask=art.getchannel("A"))
    if not D.YARDS[key]["lit"]:
        return clean, None
    mask = Image.open(os.path.join(work, f"{v}_light.png")).convert("RGBA").getchannel("R")
    back, front = lights.apply(clean, mask, mask.width // CELL)
    glow = Image.open(os.path.join(work, f"{v}_glow.png")).convert("RGBA").getchannel("R")
    lights.ground_glow(back, front, glow, glow.width // CELL)
    return back, front


def upper_picture(work, v):
    """上の段の絵（RGBA）。地面が写らないので切り抜きと床の色そろえは無く、灯りは不透明の物だけ。特別な色は downsample がよける。"""
    art, _ = post.downsample(Image.open(os.path.join(work, f"{v}_raw.png")), CELL, rgba=True)
    mask = Image.open(os.path.join(work, f"{v}_light.png")).convert("RGBA").getchannel("R")
    return lights.apply(art, mask, mask.width // CELL, front=False)[0]


def sheet(key, work):
    """途中の絵から、物 key のシート（RGBA。透明は α 0）を組む。"""
    back_row, front_row, icon_row = D.rows(key)
    up = D.upper_row(key)
    out = Image.new("RGBA", (CELL * D.LAYOUTS, CELL * (icon_row + 1 if up is None else up + 2)), (0, 0, 0, 0))
    for v in UPPER if up is not None else ():
        out.paste(upper_picture(work, v), (int(v[1]) * CELL, (up + v.endswith("_snow")) * CELL))
    for v in VARIANTS[:-1]:
        i, season = int(v[1]), int(v.endswith("_snow"))
        back, front = picture(key, work, v)
        out.paste(back, (i * CELL, (back_row + season) * CELL))
        if front is not None:
            out.paste(front, (i * CELL, (front_row + season) * CELL))
    art = post.cell(os.path.join(work, "icon_raw.png"), CELL * iconsize.scale("icon", CELL))
    icon = tool_art.tool_icon(art, ICON_BG, key).convert("RGBA")
    out.paste(icon, (0, icon_row * CELL), tool_art.mask(icon.convert("RGB")))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", help=f"描く物（既定は全部: {' '.join(D.YARDS)}）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "cargo_yard"), help="途中の絵とログの置き場")
    ap.add_argument("--only", nargs="+", choices=VARIANTS + UPPER, help="描く変種（_up は背の高い物の上の段）。途中の絵だけを描く")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵（全部の変種）からシートを組む")
    a = ap.parse_args(argv)
    unknown = [k for k in a.keys if k not in D.YARDS]
    if unknown:
        ap.error(f"知らない名前: {unknown}（{list(D.YARDS)}）")
    if a.only and a.assemble:
        ap.error("--only と --assemble は一緒に使わない")
    for key in a.keys or D.YARDS:
        work = os.path.join(os.path.abspath(a.work), key)
        os.makedirs(work, exist_ok=True)
        if not a.assemble:
            render.run_blender(render.command(render.find_blender(a.blender), os.path.join(HERE, f"{key}.py"), work, a.only or variants(key)),
                               os.path.join(work, "blender.log"))
        if a.only:
            print(f"[cargo_yard] {key} の {' '.join(a.only)} を {work} に描いた（PNG は --assemble で組む）", flush=True)
            continue
        sheet(key, work).save(os.path.join(OUT, f"{key}.png"), optimize=True)
        print(f"[cargo_yard] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
