"""駅前広場の部品（#1302）の絵（4 つの向き × 夏・雪と、夜の灯り・道具の絵）を Blender で描いて書き出す。MIT License。

舗装は升の外まで描き、本体の地面・歩道の絵と同じ画素（下の 2 辺は全部、上の 2 辺は 1 画素おき。objects/gui/tile_art.py の shape）で切り抜く。
上の 2 辺は 1 画素だけ奥の升に重ねる（footprint）。並べた升にすき間は無く、下の芝が点線で出ない。舗装の色は、本体の 8 段きざみで赤紫・緑に寄らないよう段をそろえる（same_tint）。
シートの並びは ../draw_plaza.py。表（.yaml）は書かない。

使い方（Blender・Pillow・numpy が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/station/station_plaza/blender/render_plaza.py
    python -X utf8 objects/station/station_plaza/blender/render_plaza.py station_plaza --only r0 r0_snow   # 途中の絵だけ描き直す（PNG は書かない）
    python -X utf8 objects/station/station_plaza/blender/render_plaza.py --assemble                        # 描かずに、途中の絵から PNG を組む
途中の絵とログは build/blender/station_plaza/<名前>/（git 無視）。
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)   # objects/station/station_plaza/
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [OUT, os.path.join(ROOT, "objects", "gui"), os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import iconsize  # noqa: E402
import lights  # noqa: E402
import plaza_layout as D  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import tile_art  # noqa: E402
import tool_art  # noqa: E402

CELL = 256
ICON_BG = (84, 104, 134)                         # 線路の駅の道具の絵と同じ地の色
VARIANTS = tuple(f"r{i}{w}" for w in ("", "_snow") for i in range(D.LAYOUTS)) + ("icon",)


def ground_share(path):
    """画素ごとの、舗装の面が写っている割合（0〜1）。"""
    with Image.open(path) as im:
        v = np.asarray(im.convert("RGBA"))[..., 0] > 0
    ss = v.shape[0] // CELL
    return v.reshape(CELL, ss, CELL, ss).mean((1, 3))


def footprint():
    """舗装を塗る画素。升の地面の画素に、上の 2 辺の外の 1 画素を足した形。奥の升の駅舎とホームは下の辺が 1 画素おきに透けていて、
    そのままだと境に芝が点線で見えるので、後から描かれる手前の升（この部品）の舗装で塞ぐ。"""
    inside = tile_art.shape()
    return inside | np.vstack((inside[1:], np.zeros((1, CELL), bool)))


def same_tint(rgb):
    """舗装の画素 (n, 3) の赤と青を、緑との差が 8 の倍数になるようにそろえる。本体の 8 段きざみで 3 色が同時に切り替わり、赤紫や緑に寄らない。
    tools/greys.py の level_steps と同じ考えで、散った点をならす処理だけを外した物（1 画素の太さの目地が、点線や、升の辺だけ実線になるため）。"""
    v = rgb.astype(np.int32)
    tint = (v - v[:, 1:2] + 4) // 8 * 8
    return np.clip(v[:, 1:2] + tint, 0, 255).astype(np.uint8)


def picture(key, work, v):
    """変種 v の (建物, 夜の灯りか None)。"""
    raw = Image.open(os.path.join(work, f"{v}_raw.png"))
    art, _ = post.downsample(raw, CELL, rgba=True)
    share, inside = ground_share(os.path.join(work, f"{v}_ground.png")), footprint()
    px = np.array(art)
    floor = share > 0.5
    px[floor, :3] = same_tint(px[floor, :3])
    px[~inside & (share > 0)] = 0                 # 升の外の舗装と、それに少しでも混ざる物の縁を消す
    if not (px[inside][:, 3] == 255).all():
        raise SystemExit(f"{key} {v}: 升の地面に透けた画素がある")
    art = Image.fromarray(px)
    safe = post.avoid_special(art.convert("RGB")).convert("RGBA")
    safe.putalpha(art.getchannel("A"))
    clean = Image.new("RGBA", art.size, (0, 0, 0, 0))
    clean.paste(safe, mask=art.getchannel("A"))
    if not D.PLAZAS[key]["lit"]:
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
    art = post.cell(os.path.join(work, "icon_raw.png"), CELL * iconsize.scale("icon", CELL))
    icon = tool_art.tool_icon(art, ICON_BG, key).convert("RGBA")
    out.paste(icon, (0, icon_row * CELL), tool_art.mask(icon.convert("RGB")))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", help=f"描く物（既定は全部: {' '.join(D.PLAZAS)}）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "station_plaza"), help="途中の絵とログの置き場")
    ap.add_argument("--only", nargs="+", choices=VARIANTS, help="描く変種。途中の絵だけを描く")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵（全部の変種）からシートを組む")
    a = ap.parse_args(argv)
    unknown = [k for k in a.keys if k not in D.PLAZAS]
    if unknown:
        ap.error(f"知らない名前: {unknown}（{list(D.PLAZAS)}）")
    if a.only and a.assemble:
        ap.error("--only と --assemble は一緒に使わない")
    for key in a.keys or D.PLAZAS:
        work = os.path.join(os.path.abspath(a.work), key)
        os.makedirs(work, exist_ok=True)
        if not a.assemble:
            render.run_blender(render.command(render.find_blender(a.blender), os.path.join(HERE, f"{key}.py"), work, a.only or VARIANTS),
                               os.path.join(work, "blender.log"))
        if a.only:
            print(f"[station_plaza] {key} の {' '.join(a.only)} を {work} に描いた（PNG は --assemble で組む）", flush=True)
            continue
        sheet(key, work).save(os.path.join(OUT, f"{key}.png"), optimize=True)
        print(f"[station_plaza] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
