"""谷を渡る鉄橋の絵を Blender で描いて、infra/<種類>/<物>/<物>.png のシートに組む（#1445）。MIT License。

元の橋のシートに、床の下のトラス桁と鉄の塔の脚（形は trestle_parts.py）を足す。桁と脚は鋼の灰で、会社の色（色1）は手すりと床の縁だけ（#1748）。
床はコンクリートと砂利を、線路の下の枕木と暗いすき間・その外の線路に沿う木の板に描き替える（floor_art）。シートの大きさと並びは元の橋と同じ。
元にする仮の橋は tools/ami_way.py で描く（手すりと床の縁の会社の色は、ほかの鋼の橋と同じに付く）。
標準軌は低速の線路用（#1645）なので、仮の橋の線路の見た目も低速の線路（LIGHT）にする。仮の橋は描くときだけ infra/ に置いて消し、
シートは途中の絵の置き場に残す（配る物もコミットするシートも増やさない）。
dat は元の橋の dat の名前と絵の指定を替え（標準軌だけは VALUES の速さと値段も替える。#1645）、アイコン（セル 0.0）は新しい絵から tools/way_icons.py が描く。way.json は持たない。

    python -X utf8 objects/bridge/trestle/blender/render_trestle.py                 # 標準軌と狭軌（部材は同じ）
    python -X utf8 objects/bridge/trestle/blender/render_trestle.py narrow          # 種類を絞る
    python -X utf8 objects/bridge/trestle/blender/render_trestle.py --assemble      # 描かずに、途中の絵からシートを組む

シート（セルは 512）のうち描き替えるセル: 行 0・8 の列 2・3 = 桁（夏・雪）、行 2・10 の列 0・1 = 脚（夏・雪）、奥の絵の全部（DECK_CELLS）とカーソル = 床。
途中の絵とログは build/blender/trestle/（git 無視）。2 回流して同じ画素になるように、いつも CPU で描く（GPU は描くたびに少し違う）。
CI では流さない（Blender が要る）。
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import ami_way_hooks  # noqa: E402
import playercolor  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import way_icons  # noqa: E402

CELL, CLEAR = 512, post.CLEAR
SNOW_PIER_ROW = 10               # 雪の脚を置く行（元の橋のシートでは空き）
# 種類 → (元の橋, 書く物)
THINGS = {
    "rail": ("infra/rail/pak256_rail_bridge", "infra/rail/pak256_rail_bridge_trestle"),
    "narrow": ("infra/narrow/pak256_narrow_rail_bridge", "infra/narrow/pak256_narrow_rail_bridge_trestle"),
}
# 元の橋と違える dat の値（#1645）。標準軌は低速の線路用の橋。狭軌は登場年だけ違える（#1646）
VALUES = {"rail": {"intro_year": 1900, "topspeed": 80, "cost": 50000, "maintenance": 1100}, "narrow": {"intro_year": 1900}}
# 元の橋の線路の見た目を替える物: 種類 → 線路の見た目を借りる線路（#1645）
LIGHT = {"rail": "infra/rail/pak256_rail_light"}
AXES = ("ns", "ew")
PAINT = "p"                      # 会社の色の元にする塗り（trestle_parts.py の RUSTS。むらも錆も無い）
CLASS = "c"                      # 奥・手前・角の縁・下の弦の見分け用の絵（trestle_parts.py の CLASSES）
SNOW_DARK = 140                  # 雪の版で、これより暗い画素は雪でなく鋼
# 床の升 → (向き, 奥・右へ上がる画素（負は手前・左へ上がる）)。夏の行。雪は 8 行下
DECK_CELLS = {(0, 2): ("ns", 0), (0, 3): ("ew", 0),
              (1, 0): ("ns", 32), (1, 1): ("ew", -32), (1, 2): ("ns", -32), (1, 3): ("ew", 32),
              (1, 5): ("ns", 64), (1, 6): ("ew", -64), (1, 7): ("ns", -64), (1, 8): ("ew", 64),
              **{(3, c): ("ns" if c % 5 < 2 else "ew", 0) for c in (0, 1, 2, 3, 5, 6, 7, 8)}}
CURSOR, SNOW_ROWS = (0, 1), 8
MASKS = ("player", "deck")
# 床の寸法（タイルの 1/26.4 を 1 とする。幅 13・長さ 26.4）。レールの位置は絵の中で見える位置（高さの分だけ奥へ寄る）、tie は枕木の長さの半分
HALF, LENGTH = 6.5, 26.4
WINDOW = (128, 384)               # 床を描く升の中の範囲（縦・横とも。2 段の坂も入る）
TRACKS = {"rail": {"rails": (-1.05, 0.43), "tie": 1.55}, "narrow": {"rails": (-0.66, -0.04), "tie": 0.95}}
TIE_PITCH, TIE_WIDTH = LENGTH / 16, 0.94       # 枕木の間隔と幅。間隔と位相は地上の線路と同じ
TIE_PHASE = {"ns": 0.07, "ew": -0.14}
GAP_MORE = 0.35                                # 暗いすき間が、枕木の端より外へ出る幅
PLANK, PLANK_LENGTH = 0.72, 6.6                # 板の幅と長さ（継ぎ目は 1 枚おきに半分ずらす）
GAP_RGB, TIE_RGB, CURB_RGB, PLANK_RGB, SNOW_RGB = (50, 46, 43), (116, 90, 68), (92, 76, 60), (118, 106, 90), (212, 214, 222)
GAP_SNOW_RGB = (70, 67, 66)                   # 雪の版のすき間（横木に残った雪で少し明るい）
RAIL_DARK, RAIL_LIGHT = (50, 42, 38), (186, 178, 168)


def sheet_path(folder):
    return os.path.join(ROOT, folder, os.path.basename(folder) + ".png")


def names(rust):
    snows = ("",) if rust == CLASS else ("", "_snow")
    return tuple(f"{part}_{ax}_{rust}{snow}" for part in ("under", "pier") for ax in AXES for snow in snows)


def draw(work, rust, blender=None):
    os.makedirs(work, exist_ok=True)
    cmd = render.command(render.find_blender(blender), os.path.join(HERE, "trestle_parts.py"), work, names(rust))
    render.run_blender(cmd, os.path.join(work, f"blender_{rust}.log"), choice=("cpu", "2 回流して同じ画素にするため"))


def source_sheet(key, work):
    """部材を重ねる元の橋のシート（仮の橋を描いた途中の絵）。"""
    return os.path.join(work, os.path.basename(THINGS[key][0]) + "_plain.png")


def mask_sheet(key, work, part):
    """仮の橋の部品のマスク（ami_way_deck.own_mask が描いた途中の絵）。player = 部品ごとに色を分けた物、deck = 線路と道床のほかが白の物。"""
    return os.path.join(work, f"{os.path.basename(THINGS[key][0])}_{part}.png")


def draw_source(key, work, blender=None):
    """元の橋の way.json を写した仮の橋を描き、シートと部品のマスク（masks）を work に置く。LIGHT の物は、線路の見た目（look・dims・
    道床の足し物）を低速の線路の物にする。"""
    source = THINGS[key][0]
    # 仮の橋の名前は「LIGHT の線路の名前 + _bridge」。ami_way.level_ground が末尾の _bridge を落として、床の灰色をそろえる
    # 地上の線路（#954）を LIGHT の線路にする（ほかの名前だと仮の橋自身が手本になり、雪の床の灰色がそろわない）
    ground = os.path.basename(LIGHT.get(key, source.replace("_bridge", "")))
    # LIGHT でない物の地上の線路は今の橋の名前と同じなので、仮の橋の名前を分けて way.json の ground で指す
    name = ground + ("_bridge" if key in LIGHT else "_plain_bridge")
    folder = os.path.join(ROOT, os.path.dirname(source), name)
    with open(os.path.join(ROOT, source, "way.json"), encoding="utf-8") as f:
        spec = json.load(f)
    if "topspeed" in VALUES.get(key, {}):   # カーソルの速さの札は ami_way が way.json の速さで描く（#1710）
        spec["dat"] = {**spec["dat"], "topspeed": VALUES[key]["topspeed"]}
    if key in LIGHT:
        rail = LIGHT[key]
        with open(os.path.join(ROOT, rail, "way.json"), encoding="utf-8") as f:
            light = json.load(f)
        spec["look"] = light["look"]
        spec["dims"] = os.path.relpath(os.path.join(ROOT, rail, light["dims"]), folder).replace(os.sep, "/")
        spec["profile"]["bed_fills"] = light["profile"]["bed_fills"]
    else:
        spec["ground"] = ground
    mark = os.path.join(folder, "temporary")   # この道具が作った仮の置き場の印。無いフォルダは消さない
    if os.path.isdir(folder) and not os.path.isfile(mark):
        raise SystemExit(f"仮の橋の置き場と同じ名前のフォルダがある: {folder}")
    shutil.rmtree(folder, ignore_errors=True)
    if os.path.isfile(source_sheet(key, work)):
        os.remove(source_sheet(key, work))   # 描けなかったときに、前の途中の絵を --assemble が使わないようにする
    os.makedirs(folder)
    try:
        open(mark, "w").close()
        with open(os.path.join(folder, "way.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(spec, f, ensure_ascii=False, indent=2)
        cmd = [sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "ami_way.py"), "render", name, "--force", "--jobs", "1"]
        if blender:
            cmd += ["--blender", blender]
        subprocess.run(cmd, check=True, cwd=ROOT)
        for part in MASKS:
            shutil.copyfile(os.path.join(ROOT, "build", "ami_way", "out", name, "src256", f"{name}_{part}.png"), mask_sheet(key, work, part))
        shutil.copyfile(os.path.join(folder, name + ".png"), source_sheet(key, work))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def opaque(rgb):
    return (rgb != CLEAR).any(2)


def level(v):
    """本体は R・G・B を別々に 8 段きざみへ落とすので、緑の段を基準に赤と青の段を決め、色味のばらつきを消す。"""
    g = v[..., 1:2] // 8
    return ((g + np.rint((v - v[..., 1:2]) / 8)) * 8 + 4).clip(0, 255)


def special(rgb):
    return np.array(post.avoid_special(Image.fromarray(rgb.astype(np.uint8))))


def art(work, name):
    """描いた部材 → (RGB, 不透明)。"""
    rgb = np.array(post.cell(os.path.join(work, name + "_raw.png"), CELL))
    return special(level(rgb.astype(float))), opaque(rgb)


def floor_plane(axis, rise):
    """升の WINDOW の画素（4 倍の細かさ）→ 床の面の (線路を横切る位置 u, 線路に沿う位置 v)。"""
    y, x = (np.mgrid[WINDOW[0] * 4:WINDOW[1] * 4, WINDOW[0] * 4:WINDOW[1] * 4] + 0.5) / 4
    p, q = (x - CELL / 2) / 4.85, (y - CELL / 2 - 1) / 2.42
    k, s = abs(rise) / (LENGTH * 2.42), 1 if rise >= 0 else -1
    if axis == "ns":
        v = (p - q - LENGTH / 2 * k) / (2 + s * k)
        return p - v, v
    v = (p + q + LENGTH / 2 * k) / (2 - s * k)
    return v - p, v


def tone(*keys):
    """板・枕木の 1 本ごとの明るさの違い（0〜1）。同じ番号なら、どの升でも同じ。"""
    return np.modf(np.abs(np.sin(sum(np.asarray(k, float) * w for k, w in zip(keys, (12.9898, 78.233, 37.719)))) * 43758.5453))[0]


def floor_art(key, axis, rise, snow, shade=1.0):
    """床の絵（升の全面）と、床の範囲と、升の両端の帯（床の縁の上の面が見える所）。線路の下は枕木と暗いすき間、その外は線路に沿う木の板。雪の版は板と、枕木のレールの外に雪が積もる。"""
    track = TRACKS[key]
    u, v = floor_plane(axis, rise)
    middle = sum(track["rails"]) / 2
    side, across = np.sign(u - middle), np.abs(u - middle)
    bed = track["tie"] + GAP_MORE
    out = np.zeros(u.shape + (3,))

    def paint(where, rgb, k=1.0):
        out[where] = (np.asarray(rgb, float) * np.broadcast_to(k, u.shape)[..., None])[where]

    # 板（線路に沿う。升の境で続くように、継ぎ目は升の長さを割り切る間隔）
    row = np.floor((across - bed - 0.2) / PLANK)
    seam = (across - bed - 0.2) / PLANK - row
    along = (v + LENGTH / 2 + np.mod(row, 2) * PLANK_LENGTH / 2) / PLANK_LENGTH
    board = np.mod(np.floor(along), round(LENGTH / PLANK_LENGTH))
    paint(row >= -1, SNOW_RGB if snow else PLANK_RGB, 0.97 + 0.04 * tone(board, row, side) if snow else 0.91 + 0.16 * tone(board, row, side))
    out[(seam < 0.16) | (along - np.floor(along) < 0.03)] *= 0.93 if snow else 0.78
    # 線路の下
    paint(across < bed + 0.2, CURB_RGB, 1.0)
    paint(across < bed, GAP_SNOW_RGB if snow else GAP_RGB)
    at = (v - TIE_PHASE[axis]) / TIE_PITCH
    number = np.floor(at + 0.5)
    off = (at - number) * TIE_PITCH
    tie = (across < track["tie"]) & (np.abs(off) < TIE_WIDTH / 2)
    wood = 0.90 + 0.20 * tone(np.mod(number, 16), 3.1)
    paint(tie, TIE_RGB, wood)
    paint(tie & ((off < -0.22) if axis == "ew" else (off > 0.22)), TIE_RGB, wood * 1.15)
    if snow:
        gauge = (track["rails"][1] - track["rails"][0]) / 2
        paint(tie & (across > gauge + 0.15), SNOW_RGB, 0.95)
    for rail in track["rails"]:
        paint(np.abs(u - rail - 0.06) < 0.17, RAIL_DARK)
        paint(np.abs(u - rail + 0.11) < 0.11, RAIL_LIGHT)
    size = WINDOW[1] - WINDOW[0]
    grid = (size, 4, size, 4)
    small = (out * shade).reshape(*grid, 3).mean(axis=(1, 3))
    picture = np.full((CELL, CELL, 3), CLEAR, np.uint8)
    picture[WINDOW[0]:WINDOW[1], WINDOW[0]:WINDOW[1]] = special(level(small))
    past = np.abs(v) - LENGTH / 2
    areas = ((np.abs(u) < HALF + 0.1) & (past < 1.0), (np.abs(u) < HALF - 0.2) & (past > -3.0) & (past < 3.0))
    inside, ends = (np.pad(area.reshape(grid).any(axis=(1, 3)), (WINDOW[0], CELL - WINDOW[1])) for area in areas)
    return picture, inside, ends


def refloor(key, sheet, player, deck):
    """仮の橋のシートの床（コンクリートと、線路と砂利）を、全部の升とカーソルで floor_art に替える。"""
    out = sheet.copy()
    base = {}
    top = playercolor.deck_parts(player)["floor"]
    track = ~((deck[..., 0] >= 128) & (deck[..., 0] == deck[..., 2]))      # 線路・道床・床の雪は自分の部品でない
    painted = (sheet[:, :, None] == np.array(playercolor.PC1, sheet.dtype)).all(axis=3).any(axis=2)
    rim = np.logical_or.reduce([playercolor.shifted(painted, -n) for n in range(1, 6)])    # 会社の色の縁のすぐ上（床の縁の上の面）
    for season in (0, SNOW_ROWS):
        for (row, col), (axis, rise) in DECK_CELLS.items():
            at = np.s_[(row + season) * CELL:(row + season + 1) * CELL, col * CELL:(col + 1) * CELL]
            light = np.median(sheet[at][top[at] & opaque(sheet[at])].mean(axis=1)) if not season else 0   # 坂の床の明るさは平らな床との比で合わせる
            base.setdefault(axis, light)
            shade = light / base[axis] if not season else 1.0
            art_, inside, ends = floor_art(key, axis, rise, bool(season), shade)
            floor = ((top[at] | track[at]) & inside | ends & rim[at]) & opaque(sheet[at]) & ~painted[at]
            out[at][floor] = art_[floor]
            if (row, col, season) == (0, 2, 0):
                # カーソルは平らな南北の絵を写した物（AMI の icons.py）。同じ色の床の画素だけを替える（札と印は残す）
                y, x = CURSOR[0] * CELL, CURSOR[1] * CELL
                same = np.abs(sheet[y:y + CELL, x:x + CELL].astype(int) - sheet[at]).max(axis=2) <= 8
                out[y:y + CELL, x:x + CELL][floor & same] = art_[floor & same]
    return out


def grow(mask):
    """mask を周り 8 画素へ 1 画素広げる。"""
    padded = np.pad(mask, 1)
    return np.logical_or.reduce([padded[1 + dy:padded.shape[0] - 1 + dy, 1 + dx:padded.shape[1] - 1 + dx]
                                 for dy in (-1, 0, 1) for dx in (-1, 0, 1)])


def classes(work, name):
    """見分け用の絵 → {名前: その部材が見えている画素}。"""
    raw = np.array(post.cell(os.path.join(work, f"{name}_{CLASS}_raw.png"), CELL))
    keys = ("far", "near", "edge", "chord")
    colors = np.array([(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255)])
    nearest = ((raw.astype(int)[..., None, :] - colors) ** 2).sum(-1).argmin(-1)
    return {k: opaque(raw) & (nearest == i) for i, k in enumerate(keys)}


def straight_line(chord, mask):
    """下の弦の上の端を通る、2:1 の斜めのまっすぐな 1 画素の線（chord の列の範囲で、mask の画素だけ）。弦の上の端は節点の板や
    斜めの材に隠れる所で曲がったり切れたりするので、列ごとの一番上の画素で一番多い位置に引く。向き（右上がり・右下がり）も同じ数で決める。"""
    above = np.zeros_like(chord)
    above[1:] = chord[:-1]
    ys, xs = np.nonzero(chord & ~above)
    if not len(ys):
        return chord
    top = {}
    for y, x in zip(ys, xs):
        top[x] = min(y, top.get(x, y))
    x, y = np.array(list(top)), np.array(list(top.values()))
    best = max(((np.bincount(y - (s * x) // 2 + CELL), s) for s in (1, -1)), key=lambda c: c[0].max())
    offset, slope = int(best[0].argmax()) - CELL, best[1]
    cols = np.arange(x.min(), x.max() + 1)
    rows = offset + (slope * cols) // 2
    line = np.zeros_like(chord)
    line[rows, cols] = True
    return line & mask


def below(mask):
    """列ごとに、続いた画素の下から何画素目か（0 から）。"""
    out = np.zeros(mask.shape, int)
    for y in range(mask.shape[0] - 2, -1, -1):
        out[y] = np.where(mask[y] & mask[y + 1], out[y + 1] + 1, 0)
    return out


def steel_art(work, name, snow):
    """桁と脚の部材を鋼の灰（playercolor.STEEL_RAMP の段 0〜6）にする → (RGB, 不透明)。奥の部材は暗い段 0・1、手前の部材は明るさで分け、
    左の縁を 1 段明るく・右の縁を 1 段暗くする。手前の下の弦は面・上の端の 1 本の明るい線・下の影の線。
    雪の版は、夏の版と同じ画素（雪の掛かっていない鋼）だけを塗り、下の弦の上の端は雪の白い線にする。"""
    rgb, mask = art(work, f"{name}_{PAINT}")
    cls = classes(work, name)
    gray = rgb.astype(float).mean(axis=2)
    chord, near, far = mask & cls["chord"], mask & (cls["near"] | cls["edge"]), mask & cls["far"]
    step = np.digitize(gray, (58, 82, 100, 118, 134))
    step[far] = np.digitize(gray[far], (70, 104)).clip(0, 1)
    solid = near | chord
    left, right = np.zeros_like(mask), np.zeros_like(mask)
    left[:, 1:], right[:, :-1] = solid[:, :-1], solid[:, 1:]
    pier = name.startswith("pier")
    if pier:
        step[near] = np.digitize(gray[near], (66, 92, 112, 130)).clip(0, 3)
        step[mask & cls["edge"]] = 5
    step[near & ~left] += 1
    step[near & ~right & left] -= 1
    line = chord & False
    if not pier:
        lit = name.endswith("ew")                            # 東西の手前の面に日が当たる
        line = straight_line(chord, mask)
        step[chord] = 3 if lit else 2
        step[chord & (below(mask) <= 1)] = 1 if lit else 0
        under = np.zeros_like(line)
        under[1:] = line[:-1]
        step[under & chord] = 4
        step[line] = 5
    ramp = np.array(playercolor.STEEL_RAMP, float)[step.clip(0, len(playercolor.STEEL_RAMP) - 1)]
    keep = playercolor.STEEL_KEEP
    out = special((ramp * (1 - keep) + gray[..., None] * np.array((0.99, 1.02, 1.04)) * keep).clip(0, 255))
    if not snow:
        return out, mask
    white, white_mask = art(work, f"{name}_{PAINT}_snow")
    steel = mask & white_mask & (np.abs(rgb.astype(int) - white.astype(int)).max(2) <= 8)
    # 下の端などは、鋼の画素が夏の版と少し違い、塗る画素が 1 列おきになって点線に見える。塗る画素の隣の、雪でない暗い画素も塗る
    steel |= grow(steel) & mask & white_mask & (white.max(2) < SNOW_DARK)
    result = np.where(steel[..., None], out, white)
    bright = white[white_mask & (white.min(2) >= 150)]
    result[line & white_mask] = np.median(bright, 0).astype(result.dtype) if len(bright) else (204, 204, 212)
    return result, white_mask


def assemble(key, work):
    """仮の橋のシートと部品のマスクから、新しい橋のシートを組んで返す。"""
    sheet = np.array(Image.open(source_sheet(key, work)).convert("RGB"))
    player, deck = (np.array(Image.open(mask_sheet(key, work, part)).convert("RGB")) for part in MASKS)
    out = refloor(key, sheet, player, deck)
    for i, ax in enumerate(AXES):
        for row, col, name, snow in ((0, 2 + i, "under", ""), (8, 2 + i, "under", "_snow"),
                                     (2, i, "pier", ""), (SNOW_PIER_ROW, i, "pier", "_snow")):
            at = np.s_[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]
            deck = out[at].copy()
            if row == SNOW_PIER_ROW and opaque(deck).any():
                raise SystemExit(f"元の橋のシートの行 {row} が空いていない。雪の脚の行を変える")
            rgb, mask = steel_art(work, f"{name}_{ax}", bool(snow))
            new = np.full_like(deck, CLEAR)
            new[mask] = rgb[mask]
            if name == "under":                               # 床の絵は桁の上に重ねる
                new[opaque(deck)] = deck[opaque(deck)]
            out[at] = new
    return out


def write_dat(source, target, values=None):
    """元の橋の dat の名前と絵の指定を新しい名前に替え、雪の脚の指定を雪のセルに向けて書き、書いた文面を返す。"""
    old, new = os.path.basename(source), os.path.basename(target)
    with open(os.path.join(ROOT, source, old + ".dat"), encoding="utf-8") as f:
        lines = [ln for ln in f.read().split("\n") if not ln.startswith("#")]
    text = "\n".join(re.sub(re.escape(old) + r"(?=\.\d)", new, ln).replace(f"name={old}", f"name={new}") for ln in lines)
    text = re.sub(r"(?m)^(backpillar\[[sw]\]\[1\]=.*\.)2(?=\.[01],)", rf"\g<1>{SNOW_PIER_ROW}", text)
    for key, value in (values or {}).items():
        text, n = re.subn(rf"(?m)^{key}=.*$", f"{key}={value}", text)
        if n != 1:
            raise SystemExit(f"{old} の dat に {key} の行が 1 つでない（{n}）")
    head = f"# {new}: objects/bridge/trestle/blender/render_trestle.py が {old} の dat から書き出す。手で直さない\n"
    with open(os.path.join(ROOT, target, new + ".dat"), "w", encoding="utf-8", newline="\n") as f:
        f.write(head + text)
    return head + text


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", help=f"書く種類（既定は全部: {' '.join(THINGS)}）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "trestle"), help="途中の絵とログの置き場")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵からシートを組む")
    a = ap.parse_args(argv)
    unknown = [k for k in a.keys if k not in THINGS]
    if unknown:
        ap.error(f"知らない種類: {unknown}（{list(THINGS)}）")
    work = os.path.abspath(a.work)
    if not a.assemble:
        draw(work, PAINT, a.blender)
        draw(work, CLASS, a.blender)
    for k in a.keys or THINGS:
        source, target = THINGS[k]
        if not a.assemble:
            draw_source(k, work, a.blender)
        missing = [p for p in (source_sheet(k, work), *(mask_sheet(k, work, m) for m in MASKS)) if not os.path.isfile(p)]
        if missing:
            raise SystemExit(f"仮の元の橋の絵が無い（--assemble を外して描く）: {missing}")
        path = sheet_path(target)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        sheet = assemble(k, work)
        sheet = ami_way_hooks.bridge_wall_front(sheet, write_dat(source, target, VALUES.get(k)))  # 桁を足した後の隣に合わせる（#1556）
        Image.fromarray(sheet).save(path, optimize=True)
        name = os.path.basename(target)
        way_icons.write(path, name, {name: os.path.join(ROOT, target, "way.json")})   # 使うのは置き場のフォルダだけ
        print(f"[trestle] {os.path.relpath(path, ROOT)} を書いた", flush=True)


if __name__ == "__main__":
    main()
