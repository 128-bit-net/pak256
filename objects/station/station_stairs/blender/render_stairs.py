"""高架の駅の階段（#1693）の絵（4 つの向き × 夏・雪と、夜の灯り・道具の絵）を Blender で描いて書き出す。MIT License。

物の一覧と寸法は ../stairs_layout.py の STAIRS。モデルは stairs_roof.py・stairs_brick.py・stairs_lift.py・stairs_low.py。床の高さは標準軌（std）・モノレールのホームの側（mono）・線路の側（low）。
シートの並びは駅舎（station_houses/blender/render_houses.py）と同じ: 列 = 向き 0〜3、行 = 建物の夏・雪、灯りの夏・雪、道具の絵。表（.yaml）は書かない。
舗装は駅前広場の部品と同じ物で、升の形に切る（station_plaza/blender/render_plaza.py の footprint・same_tint）。

使い方（Blender と Pillow・numpy が要る。CI では流さない）:
    python -X utf8 objects/station/station_stairs/blender/render_stairs.py station_stairs                     # 1 つ描く（省くと全部）
    python -X utf8 objects/station/station_stairs/blender/render_stairs.py station_stairs --only r0 r0_snow   # 途中の絵だけ描き直す（PNG は書かない）
    python -X utf8 objects/station/station_stairs/blender/render_stairs.py station_stairs --assemble          # 描かずに、途中の絵から PNG を組む
途中の絵とログは build/blender/station_stairs/<名前>/（git 無視）。
"""
import argparse
import os
import sys
from collections import Counter, deque

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)   # objects/station/station_stairs/
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [OUT, os.path.join(ROOT, "objects", "station", "station_plaza", "blender"), os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import iconsize  # noqa: E402
import lights  # noqa: E402
import playercolor  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import render_plaza as plaza  # noqa: E402
import shadow  # noqa: E402
import stairs_layout as L  # noqa: E402
import tool_art  # noqa: E402
from greys import level_greys  # noqa: E402

CELL = 256
ICON_BG = plaza.ICON_BG
BACK, FRONT, ICON = 0, 2, 4      # シートの行（BACK・FRONT は + 季節）
VARIANTS = tuple(f"r{i}{w}" for w in ("", "_snow") for i in range(L.LAYOUTS)) + ("icon",)
BARE = tuple(f"{v}_bare" for v in VARIANTS[:-1])          # 物の無い舗装だけの絵
SPECK = 8                        # これより少ない画素の、離れた会社の色のかけらは塗らない
RING = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]


def name(rail, v):
    """モデルの変種の名前。"""
    return f"{rail}-icon" if v == "icon" else f"{rail}_{v}"


def channel(path):
    with Image.open(path) as im:
        return np.array(im.convert("RGBA"))[..., 0]


def blocks(a):
    """3 倍のマスク → (CELL, CELL, 9)。"""
    ss = a.shape[0] // CELL
    return a.reshape(CELL, ss, CELL, ss).transpose(0, 2, 1, 3).reshape(CELL, CELL, ss * ss)


def groups(on):
    """True の画素の、8 方向につながるかたまりの番号（0 = 外）と、かたまりごとの画素。"""
    label, parts = np.zeros(on.shape, int), []
    for y, x in zip(*np.nonzero(on)):
        if label[y, x]:
            continue
        label[y, x] = len(parts) + 1
        part, todo = [], [(x, y)]
        while todo:
            px, py = todo.pop()
            part.append((px, py))
            for dx, dy in RING:
                q = (px + dx, py + dy)
                if 0 <= q[0] < on.shape[1] and 0 <= q[1] < on.shape[0] and on[q[1], q[0]] and not label[q[1], q[0]]:
                    label[q[1], q[0]] = label[y, x]
                    todo.append(q)
        parts.append(part)
    return label, parts


def company_steps(path):
    """会社の色のマスクから、画素ごとの値（0 = 塗らない）。過半の画素を塗り、細い線が過半に届かず途切れた所（3 画素まで）は、線の映る画素で埋めてつなぐ。"""
    px = blocks(channel(path))
    cover = (px > 0).sum(2)
    on = cover * 2 > px.shape[2]
    while True:
        label, parts = groups(on)
        bridge = None
        for part in parts:                     # かたまりから、線が少しでも映る画素だけを通って、別のかたまりへ届く一番短い道
            home = label[part[0][1], part[0][0]]
            seen, todo = {p: None for p in part}, deque((p, 0) for p in part)
            while todo and bridge is None:
                (x, y), far = todo.popleft()
                for dx, dy in RING:
                    q = (x + dx, y + dy)
                    if q in seen or not (0 <= q[0] < CELL and 0 <= q[1] < CELL):
                        continue
                    if label[q[1], q[0]] not in (0, home):
                        bridge, at = [], (x, y)
                        while at is not None and not on[at[1], at[0]]:
                            bridge.append(at)
                            at = seen[at]
                        break
                    if cover[q[1], q[0]] and far < 3:
                        seen[q] = (x, y)
                        todo.append((q, far + 1))
            if bridge:
                break
        if not bridge:
            break
        for x, y in bridge:
            on[y, x] = True
    for part in parts:
        if len(part) < SPECK:
            for x, y in part:
                on[y, x] = False
    out = np.zeros(on.shape, int)
    for y, x in zip(*np.nonzero(on)):
        out[y, x] = Counter(int(v) for v in px[y, x] if v).most_common(1)[0][0]
    return out


def picture(work, v):
    """変種 v の (建物, 夜の灯り)。"""
    at = os.path.join(work, v)
    with Image.open(f"{at}_raw.png") as im:
        raw = np.array(im.convert("RGBA"))
    ss = raw.shape[0] // CELL
    ground, foot = channel(f"{at}_ground.png") > 0, plaza.footprint()
    with Image.open(f"{at}_bare_raw.png") as im:                 # 舗装に落ちる影を、升の縁の手前でなだらかに消す（隣の舗装との境で影がまっすぐ切れて見えない）
        bare = np.array(im.convert("RGBA")).astype(float)
    t = shadow.smooth(shadow.edge_distance() / shadow.FADE).repeat(ss, 0).repeat(ss, 1)[..., None]
    raw = np.where(ground[..., None], np.rint(raw * t + bare * (1 - t)).astype(np.uint8), raw)
    raw[ground & ~foot.repeat(ss, 0).repeat(ss, 1)] = 0          # 升の外の舗装は、縮める前に消す（駅へ渡る通路の縁に混ざらない）
    small, _ = post.downsample(Image.fromarray(raw), CELL, rgba=True)
    px = np.array(small)
    if not (px[foot][:, 3] == 255).all():
        raise SystemExit(f"{v}: 升の地面に透けた画素がある")
    floor = (blocks(ground).mean(2) > 0.5) & foot
    rest = np.array(level_greys(small.copy()))
    px[~floor] = rest[~floor]
    px[floor, :3] = plaza.same_tint(px[floor, :3])
    safe = np.array(post.avoid_special(Image.fromarray(px).convert("RGB")))
    px[..., :3] = np.where(px[..., 3:] > 0, safe, 0)
    steps = company_steps(f"{at}_mask.png")
    on = steps > 0
    px[on, :3] = np.array(playercolor.PALETTE, np.uint8)[steps[on] - 1]
    px[on, 3] = 255
    for edge in (px[0], px[:, 0], px[:, -1]):
        if (edge[:, 3] > 0).sum() > 2:
            raise SystemExit(f"{v}: 絵がセルの端で切れている")
    mask = channel(f"{at}_light.png").copy()
    mask[on.repeat(ss, 0).repeat(ss, 1)] = 0                     # 会社の色の画素には灯りを重ねない
    back, front = lights.apply(Image.fromarray(px), Image.fromarray(mask), ss)
    lights.ground_glow(back, front, Image.fromarray(channel(f"{at}_glow.png")), ss)
    return back, front


def sheet(key, work):
    """途中の絵から、物 key のシート（RGBA。透明は α 0）を組む。"""
    rail = L.STAIRS[key]["rail"]
    out = Image.new("RGBA", (CELL * L.LAYOUTS, CELL * (ICON + 1)), (0, 0, 0, 0))
    for v in VARIANTS[:-1]:
        i, season = int(v[1]), int(v.endswith("_snow"))
        for row, img in zip((BACK, FRONT), picture(work, name(rail, v))):
            out.paste(img, (i * CELL, (row + season) * CELL))
    at = os.path.join(work, name(rail, "icon"))
    art = post.cell(f"{at}_raw.png", CELL * iconsize.scale("icon", CELL), f"{at}_mask.png")
    icon = level_greys(tool_art.tool_icon(art, ICON_BG, key).convert("RGBA"))
    out.paste(icon, (0, ICON * CELL), tool_art.mask(icon.convert("RGB")))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", help=f"描く物（既定は全部: {' '.join(L.STAIRS)}）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "station_stairs"), help="途中の絵とログの置き場")
    ap.add_argument("--only", nargs="+", choices=VARIANTS + BARE, help="描く変種。途中の絵だけを描く")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵（全部の変種）からシートを組む")
    a = ap.parse_args(argv)
    unknown = [k for k in a.keys if k not in L.STAIRS]
    if unknown:
        ap.error(f"知らない名前: {unknown}（{list(L.STAIRS)}）")
    if a.only and a.assemble:
        ap.error("--only と --assemble は一緒に使わない")
    for key in a.keys or L.STAIRS:
        o, work = L.STAIRS[key], os.path.join(os.path.abspath(a.work), key)
        os.makedirs(work, exist_ok=True)
        if not a.assemble:
            render.run_blender(render.command(render.find_blender(a.blender), os.path.join(HERE, f"{o['model']}.py"), work,
                                              [name(o["rail"], v) for v in a.only or VARIANTS + BARE]), os.path.join(work, "blender.log"))
        if a.only:
            print(f"[station_stairs] {key} の {' '.join(a.only)} を {work} に描いた（PNG は --assemble で組む）", flush=True)
            continue
        sheet(key, work).save(os.path.join(OUT, f"{key}.png"), optimize=True)
        print(f"[station_stairs] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
