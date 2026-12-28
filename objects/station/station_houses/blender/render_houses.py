"""駅舎 2 種と無人駅の待合の絵（4 つの向き × 夏・雪と、夜の灯り・道具の絵）を Blender で描いて書き出す（docs/stations.md・#1086）。MIT License。

敷地の全体を 1 枚に描き、升の番号の絵で升ごとのセルに切る（tools/blender/cells.py。会社の色のマスクも重ねる。戻した絵が全体の絵と同じことも、描くたびに確かめる）。
灯りは、灰色の段をそろえた全体の絵に置いてから、建物と同じ画素の分け方で切る（objects/industry/blender/lit.py の layers）。
シートの並びは ../draw_houses.py（列 = 向き × 升の数 + 升、行 = 建物の夏・雪、灯りの夏・雪、道具の絵）。表（.yaml）は書かない。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/station/station_houses/blender/render_houses.py
    python -X utf8 objects/station/station_houses/blender/render_houses.py station_house_large --only r0 r0_snow   # 途中の絵だけ描き直す（PNG は書かない）
    python -X utf8 objects/station/station_houses/blender/render_houses.py station_house_large --assemble          # 描かずに、途中の絵から PNG を組む
途中の絵とログは build/blender/station_houses/<名前>/（git 無視）。全体の 1 枚も、そこの full_<変種>.png に書く。
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)   # objects/station/station_houses/
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [OUT, os.path.join(ROOT, "objects", "industry", "blender"), os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import cells  # noqa: E402
import house_layout as D  # noqa: E402
import iconsize  # noqa: E402
import lit  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import shadow  # noqa: E402
import tool_art  # noqa: E402
from draw_houses import BACK, FRONT, ICON, LAYOUTS  # noqa: E402
from greys import level_art  # noqa: E402

CELL = 256
FULL = {1: 256, 2: 512}                          # 全体の絵の大きさ（モデルの CELL と同じ）
SITE_ORIGIN = {1: (128, 192), 2: (256, 320)}     # 全体の絵の中の、敷地の中心の地面（モデルの CELL / 2・ORIGIN_Y）
ICON_BG = (84, 104, 134)                         # 線路の駅の道具の絵と同じ地の色
VARIANTS = tuple(f"r{i}{w}" for w in ("", "_snow") for i in range(LAYOUTS)) + ("icon",)
SHADOWS = ("ref",) + tuple(f"r{i}_shadow" for i in range(LAYOUTS))   # 地面の影の元（HOUSES の shadow がある物だけ。tools/blender/shadow.py）


def variants(key):
    """物 key の描く変種。"""
    return VARIANTS + (SHADOWS if D.HOUSES[key].get("shadow") else ())


def sheet(key, work):
    """途中の絵から、物 key のシート（RGBA。透明は α 0）を組む。"""
    n = D.HOUSES[key]["tiles"]
    out = Image.new("RGBA", (CELL * n * LAYOUTS, CELL * (ICON + 1)), (0, 0, 0, 0))
    for v in VARIANTS[:-1]:
        i, season = int(v[1]), int(v.endswith("_snow"))
        nx, ny = D.size(key, i)
        full, parts, _ = cells.assemble(work, v, nx, ny, SITE_ORIGIN[n], player=D.HOUSES[key].get("company", True))
        full.save(os.path.join(work, f"full_{v}.png"))
        layers = lit.layers(level_art(full, f"station/station_houses/{key}"), parts, os.path.join(work, f"{v}_light.png"), nx, ny, SITE_ORIGIN[n],
                            os.path.join(work, f"{v}_glow.png"))
        for row, img in zip((BACK, FRONT), layers):
            for y in range(ny):
                for x in range(nx):
                    out.paste(img.crop((x * CELL, y * CELL, (x + 1) * CELL, (y + 1) * CELL)), (D.cell(key, i, x, y) * CELL, (row + season) * CELL))
    if D.HOUSES[key].get("shadow"):                    # 建物の絵の後ろに、地面の影（半透明の黒）を重ねる
        assert n == 1, f"{key}: 影の合成は 1 升の物だけ"
        for i in range(LAYOUTS):
            dark = shadow.picture(shadow.from_renders(os.path.join(work, "ref_raw.png"), os.path.join(work, f"r{i}_shadow_raw.png")))
            for season in range(2):
                at = (i * CELL, (BACK + season) * CELL)
                out.paste(shadow.under(dark, out.crop((*at, at[0] + CELL, at[1] + CELL))), at)
    size = FULL[n] * iconsize.scale("icon", FULL[n])
    art = post.cell(os.path.join(work, "icon_raw.png"), size, os.path.join(work, "icon_mask.png"))
    icon = tool_art.tool_icon(art, ICON_BG, key).convert("RGBA")
    if D.HOUSES[key].get("shadow"):                    # 道具の絵の石と土も灰色をそろえる（縮小で混ざるので、仕上げの後にかける）
        icon = level_art(icon, f"station/station_houses/{key}")
    out.paste(icon, (0, ICON * CELL), tool_art.mask(icon.convert("RGB")))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", help=f"描く物（既定は全部: {' '.join(D.HOUSES)}）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "station_houses"), help="途中の絵とログの置き場")
    ap.add_argument("--only", nargs="+", choices=VARIANTS + SHADOWS, help="描く変種。途中の絵だけを描く")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵（全部の変種）からシートを組む")
    a = ap.parse_args(argv)
    unknown = [k for k in a.keys if k not in D.HOUSES]
    if unknown:
        ap.error(f"知らない名前: {unknown}（{list(D.HOUSES)}）")
    if a.only and a.assemble:
        ap.error("--only と --assemble は一緒に使わない")
    for key in a.keys or D.HOUSES:
        wrong = [v for v in a.only or () if v not in variants(key)]
        if wrong:
            ap.error(f"{key} に無い変種: {wrong}")
        work = os.path.join(os.path.abspath(a.work), key)
        os.makedirs(work, exist_ok=True)
        if not a.assemble:
            render.run_blender(render.command(render.find_blender(a.blender), os.path.join(HERE, f"{key}.py"), work, a.only or variants(key)),
                               os.path.join(work, "blender.log"))
        if a.only:
            print(f"[station_houses] {key} の {' '.join(a.only)} を {work} に描いた（PNG は --assemble で組む）", flush=True)
            continue
        sheet(key, work).save(os.path.join(OUT, f"{key}.png"), optimize=True)
        print(f"[station_houses] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
