"""谷を渡る鉄橋の絵を Blender で描いて、infra/<種類>/<物>/<物>.png のシートに組む（#1445）。MIT License。

元の橋のシートに、床の下のトラス桁と鉄の塔の脚（形は trestle_parts.py）を足し、床の縁と欄干の青い鋼・桁・脚を会社の色（色1）にする（#1710）。
シートの大きさと並びは元の橋と同じ。線路・道床・コンクリート・雪の画素は元のまま。
今の橋の桁の側面は会社の色（#1709）なので、鉄橋の元には、色を付けない仮の橋（way.json の company_color: false）を tools/ami_way.py で描いて使う。
標準軌は低速の線路用（#1645）なので、仮の橋の線路の見た目も低速の線路（LIGHT）にする。仮の橋は描くときだけ infra/ に置いて消し、
シートは途中の絵の置き場に残す（配る物もコミットするシートも増やさない）。
dat は元の橋の dat の名前と絵の指定を替え（標準軌だけは VALUES の速さと値段も替える。#1645）、アイコン（セル 0.0）は新しい絵から tools/way_icons.py が描く。way.json は持たない。

    python -X utf8 objects/bridge/trestle/blender/render_trestle.py                 # 標準軌と狭軌（部材は同じ）
    python -X utf8 objects/bridge/trestle/blender/render_trestle.py narrow          # 種類を絞る
    python -X utf8 objects/bridge/trestle/blender/render_trestle.py --assemble      # 描かずに、途中の絵からシートを組む

シート（セルは 512）のうち描き替えるセル: 行 0・8 の列 2・3 = 桁（夏・雪）、行 2・10 の列 0・1 = 脚（夏・雪）。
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
TRUSS_CUTS = (64, 104, 128)      # 部材の明るさ（R・G・B の平均）の境。影と斜めの奥 = 段 0、面 = 段 1、明るい面 = 段 2、明るい縁 = 段 3
SNOW_DARK = 140                  # 雪の版で、これより暗い画素は雪でなく鋼
PIER_CUTS = (80, 120, 256)       # 脚の柱は面が広く明るいので、段 2 までにする
CURSOR_SIGN = 188                # カーソルのセル（0.1）で、これより上は道具の印。塗り替えない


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


def draw_source(key, work, blender=None):
    """元の橋の way.json を写して会社の色を付けない仮の橋を描き、シートを source_sheet に置く。LIGHT の物は、線路の見た目（look・dims・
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
    spec["company_color"] = False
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


def steel_pixels(sheet):
    """元の橋のシートの青い鋼（床の縁・欄干）。青（B − R ≥ 12）は鋼と、鋼の混ざった縁だけにある（線路・コンクリートは暖色か灰、雪は明るい）。"""
    v = sheet.astype(int)
    steel = opaque(sheet) & (v[..., 2] - v[..., 0] >= 12) & (v.max(2) < 172)
    steel[:CELL, :CELL] = False                              # アイコン
    steel[:CURSOR_SIGN, CELL:2 * CELL] = False
    return steel


def repaint(sheet):
    """床の縁と欄干の青い鋼を会社の色にする。段と境はコンクリートの橋の桁の側面（#1709）と同じ。"""
    cuts, _ = playercolor.deck_cuts("bridge")
    return playercolor.tint(sheet, steel_pixels(sheet), steps=playercolor.DECK_STEPS, cuts=cuts)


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


def painted_art(work, name, snow, cuts):
    """桁と脚の部材を会社の色にする → (RGB, 不透明)。段は明るさで分けた後、奥の部材を段 0、脚の手前の面を段 1・角の縁を段 2、手前の下の弦を
    段 1 と上の端の 1 本の線（段 2）にする。雪の版は、夏の版と同じ画素（雪の掛かっていない鋼）だけを塗り、下の弦の上の端は雪の白い線にする。"""
    rgb, mask = art(work, f"{name}_{PAINT}")
    cls = classes(work, name)
    out = playercolor.tint(rgb, mask, steps=playercolor.DECK_STEPS, cuts=cuts)
    colors = np.array(playercolor.PC1, out.dtype)
    if name.startswith("pier"):
        out[mask & cls["near"]] = colors[1]
        out[mask & cls["edge"]] = colors[2]
    out[mask & cls["far"]] = colors[0]
    chord = mask & cls["chord"]
    out[chord] = colors[1]
    line = straight_line(chord, mask) if name.startswith("under") else chord & False
    out[line] = colors[2]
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


def assemble(source, work):
    """元の橋のシート（RGB の配列）から、新しい橋のシートを組んで返す。"""
    out = repaint(source)
    for i, ax in enumerate(AXES):
        for row, col, name, snow in ((0, 2 + i, "under", ""), (8, 2 + i, "under", "_snow"),
                                     (2, i, "pier", ""), (SNOW_PIER_ROW, i, "pier", "_snow")):
            at = np.s_[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]
            deck = out[at].copy()
            if row == SNOW_PIER_ROW and opaque(deck).any():
                raise SystemExit(f"元の橋のシートの行 {row} が空いていない。雪の脚の行を変える")
            rgb, mask = painted_art(work, f"{name}_{ax}", bool(snow), PIER_CUTS if name == "pier" else TRUSS_CUTS)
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
        elif not os.path.isfile(source_sheet(k, work)):
            raise SystemExit(f"仮の元の橋のシートが無い（--assemble を外して描く）: {source_sheet(k, work)}")
        path = sheet_path(target)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        sheet = assemble(np.array(Image.open(source_sheet(k, work)).convert("RGB")), work)
        sheet = ami_way_hooks.bridge_wall_front(sheet, write_dat(source, target, VALUES.get(k)))  # 桁を足した後の隣に合わせる（#1556）
        Image.fromarray(sheet).save(path, optimize=True)
        name = os.path.basename(target)
        way_icons.write(path, name, {name: os.path.join(ROOT, target, "way.json")})   # 使うのは置き場のフォルダだけ
        print(f"[trestle] {os.path.relpath(path, ROOT)} を書いた", flush=True)


if __name__ == "__main__":
    main()
