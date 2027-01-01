"""空港の建物（駅・ヘリポートの乗り場・格納庫・大型の駐機場・3×3 の格納庫と口の升の車庫）の絵を Blender で描いて、シートに組む（docs/airport.md・#901）。MIT License。

モデルはこのフォルダの <物>.py。表（.yaml）と、道・標識の絵は draw_airport.py・draw_airport_large.py が書く（このスクリプトは PNG だけ）。

    python -X utf8 objects/airport/blender/render_airport.py                       # 全部（CPU 4 コアで約 1 時間。ほとんどが 3×3 の格納庫）
    python -X utf8 objects/airport/blender/render_airport.py air_stop air_depot    # 物を絞る
    python -X utf8 objects/airport/blender/render_airport.py hangar_3x3 --variants f0 f0w   # その変種だけを描く（シートは書かない）
    python -X utf8 objects/airport/blender/render_airport.py hangar_3x3 --assemble # 描かずに、途中の絵からシートを組む

シート（1 升 = 256px。列は向き 0〜3 = 誘導路が南・東・北・西）:
- air_stop・air_stop_no_tower・air_stop_large・air_floodlight・air_paving・air_tower: 行 0 = 夏、1 = 雪、2 = 道具の絵（0 列）。飛行機の上に描く物は無いので、後ろの絵だけ。
  夜の灯りのある物（LIT）は、行 3 = 灯り（夏。後ろの絵のすぐ上に重ねる）、4 = 灯り（雪）が足り、シートは RGBA（#964）。駐機場と照明塔の床の淡い光も同じ行（#1449）。管制塔の床の光は入口の前だけ（#1451）。
  air_paving は灯りが無いので、行 3・4 は空（表は指さない）。
  前の絵のある物（格納庫）の灯りは、窓の画素の置き換えなので、行は増えない。
- heliport_single: 列は向き 0・1（0 = 南北、1 = 東西）の 2 つ。行は air_stop と同じ並び。
- air_depot・hangar_3x3_bay: 行 0 = 後ろの絵（夏と雪で共通）、1 = 前の絵（夏）、2 = 道具の絵（0 列）、3 = 前の絵（雪）。
- airfield_stop（#1716）: air_stop と同じ並び。敷地の踏み跡（../grass_field.py。夏と雪）と、半透明の黒の影（shadow.py）が、後ろの絵の一番下に入る。床の光は無い。
- airfield_depot（#1716）: air_depot の並びに、行 4 = 後ろの絵（雪）が足る（踏み跡が後ろの絵にあるため）。シートは RGBA。
- hangar_3x3: 向きごとに 3 列。行 0〜2 = 後ろの絵、3〜5 = 前の絵（夏）、6 = 道具の絵（0 列）、7〜9 = 前の絵（雪）。口の升は空（車庫の物が持つ）。\n  口が手前を向く向き 0・1 には、口の中の作業灯（#1692）の床の光が行 10〜12（車庫の物は行 4）にあり、後ろの絵の高さ 1 に置く。シートは RGBA。
3×3 の格納庫は全体を 1 枚で描き、升ごとのセルに切る。戻した絵が元と画素まで同じことを、描くたびに確かめる。
途中の絵とログは build/blender/airport/<物>/（git 無視）。CI では流さない（Blender が要る）。
"""
import argparse
import importlib.util
import os
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
AIRPORT = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(AIRPORT, "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import cells  # noqa: E402
import lights  # noqa: E402
import shadow  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import tool_art  # noqa: E402
from greys import level_greys  # noqa: E402

_spec = importlib.util.spec_from_file_location("draw_airport_large", os.path.join(AIRPORT, "draw_airport_large.py"))
large = importlib.util.module_from_spec(_spec)
sys.modules["draw_airport_large"] = large
_spec.loader.exec_module(large)

CELL, CLEAR = 256, post.CLEAR
GROUND_CONCRETE, GROUND_FLOOR = 1, 2   # 地面のマスクの値（parts_airport.py の同じ名前と同じ。tools/test_pavement.py が見る）
SITE = (384, 540)            # 3×3 の全体の絵の中の、敷地の中心（モデルの CELL = 768・ORIGIN_Y = 540）
STOP = tuple(f"a{i}{w}" for w in ("", "w") for i in range(4)) + ("icon",)
THROUGH = ("a0", "a1", "a0w", "a1w", "icon")
DEPOT = tuple(f"{k}{i}{w}" for k, w in (("b", ""), ("f", ""), ("f", "w")) for i in range(4)) + ("icon",)
FIELD_STOP = ("a0", "a1", "a0w", "a1w", "s0", "s1", "ref", "icon")   # 草の発着場。s<向き>・ref は影の元（parts_airfield.py）。向き 2・3 は 0・1 と同じ
FIELD_DEPOT = DEPOT + tuple(f"s{i}" for i in range(4)) + ("ref",)
# 物 → (描く変種, 1 枚の絵の px)
THINGS = {
    "air_stop": (STOP, CELL),
    "air_stop_no_tower": (STOP, CELL),
    "air_depot": (DEPOT, CELL),
    "air_stop_large": (STOP, CELL),
    "air_stop_large_busy": (STOP, CELL),
    "air_floodlight": (STOP, CELL),
    "air_paving": (STOP, CELL),
    "air_tower": (STOP, CELL),
    "heliport_single": (THROUGH, CELL),
    "airfield_stop": (FIELD_STOP, CELL),
    "airfield_depot": (FIELD_DEPOT, CELL),
    "hangar_3x3": (DEPOT + ("icon_dark",), CELL * 3),
}

# 半透明の灯りを重ねる物（tools/lights.py）→ 細い灯り（inner の thin）。表の側は draw_airport.py の BUILDINGS・draw_airport_large.py の STOPS の lit
LIT = {"air_stop": (), "air_stop_no_tower": (), "air_stop_large": ("warm_dim", "lamp"), "air_stop_large_busy": ("warm_dim", "lamp"),
       "heliport_single": ("warm", "lamp", "tail", "worklamp"),
       "air_floodlight": ("lamp",), "air_paving": (), "air_tower": ("tail",), "airfield_stop": ("warm",)}
UNLIT = ("air_paving",)   # 灯りが無く、灯りのマスク（<変種>_light.png）を書かない物
GLOW = ("air_stop", "air_stop_no_tower", "air_stop_large", "air_stop_large_busy", "air_floodlight", "air_tower")   # 床の淡い光のマスク（<変種>_glow.png）を書く物


def draw(key, names, work, blender=None):
    """変種を描く。3×3 は 1 枚が長いので、1 枚ずつ Blender を呼ぶ（途中で止めても、描けた絵が残る）。"""
    exe = render.find_blender(blender)
    for group in ([names] if THINGS[key][1] == CELL else [(n,) for n in names]):
        t = time.time()
        render.run_blender(render.command(exe, os.path.join(HERE, key + ".py"), work, group), os.path.join(work, "blender.log"))
        print(f"[airport] {key} {' '.join(group)}: {time.time() - t:.0f} 秒", flush=True)


def full(work, name, px):
    return post.cell(os.path.join(work, f"{name}_raw.png"), px, os.path.join(work, f"{name}_mask.png"))


def grained(work, name, px=CELL):
    """full の絵の、舗装と格納庫の床に粒を入れる（#1202）。面は、描くときに書いた地面のマスク（<変種>_ground.png）で決める。
    舗装は過半、床は全部の点が床の画素だけ（床は色を置き換えるので、黄色い線との混ざりを含めると線の縁が灰色になる）。
    灰色の段は、粒を入れる前にそろえる（そろえる前だと、舗装の 3 割が粒の対象から外れる）。
    道具の絵には入れない。3×3 の全体の絵は、升 (0, 0) のセルの左上に粒の表を合わせる。"""
    img = level_greys(full(work, name, px))
    with Image.open(os.path.join(work, f"{name}_ground.png")) as raw:
        mask = np.asarray(raw.convert("RGBA").getchannel("R"))
    ss = mask.shape[0] // px
    blocks = mask.reshape(px, ss, px, ss)
    concrete = (blocks == GROUND_CONCRETE).sum((1, 3)) * 2 > ss * ss
    floor = (blocks == GROUND_FLOOR).all((1, 3))
    origin = (0, 0) if px == CELL else cells.window(0, 0, 3, 3, SITE)
    rgb = np.asarray(img.convert("RGB"))
    out = large.pv.grain_floor(large.pv.grain_concrete(rgb, concrete, origin), floor, origin)
    return Image.fromarray(out)


def inner(mask, ss, thin=()):
    """灯りのマスク mask から、昼の絵を変える画素を外す（#964）。
    - 不透明の置き換えと thin の灯りで、白い桟や枠が少しでも混ざる画素。ほかの半透明の灯りは、桟の上でも昼の色を打ち消せるので外さない。
    - 上下左右のどれかが灯りでない画素（窓の縁の 1px）。縮小の表示は、区画に光る画素が 1 つでもあると区画全体を光らせるので、縁まで光らせると、
      昼に隣の黄色い枠と白い柱が欠ける。thin の灯り（高さが 3px ほどの物）は、外すと無くなるので縁も残す。"""
    px, w, h = mask.load(), mask.width // ss, mask.height // ss
    on = {}
    for y in range(h):
        for x in range(w):
            values = [px[x * ss + i, y * ss + j] for j in range(ss) for i in range(ss)]
            name = lights.pick(values)
            if name and (lights.LIGHTS[name][2] == "over" and name not in thin or all(values)):
                on[(x, y)] = name
    out = Image.new("L", mask.size, 0)
    for (x, y), name in on.items():
        if name in thin or {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)} <= on.keys():
            box = (x * ss, y * ss, (x + 1) * ss, (y + 1) * ss)
            out.paste(mask.crop(box), box)
    return out


def lit(work, name, px=CELL, front=True, thin=(), source=full, floor=False, unlit=False):
    """灯りのある絵の (灯りを入れた絵, その上に重ねる灯りだけの絵)。front=False は、画素を不透明の光る色に置き換えるだけ（重ねる絵は None）。
    灰色の段は、昼の打ち消しを崩さないように、灯りを置く前にそろえる。"""
    img = level_greys(source(work, name, px))
    if unlit:                                # 灯りの無い物（舗装の升）
        mask = Image.new("L", (px * 3, px * 3), 0)
    else:
        mask = Image.open(os.path.join(work, f"{name}_light.png")).convert("RGBA").getchannel("R")
    ss = mask.width // px
    back, light = lights.apply(img, inner(mask, ss, thin), ss, front=front)
    if floor:   # 駐機場の床の淡い光（#1449）。灯りと同じ、後ろの絵のすぐ上の層に置く
        with Image.open(os.path.join(work, f"{name}_glow.png")) as im:
            g = im.convert("RGBA").getchannel("R")
        lights.ground_glow(back, light, g, g.width // px)
    return back, light


def lit_front(work, name, px=CELL):
    """格納庫の前の絵。飛行機の手前に描くので、半透明の灯りは機体に透ける。窓の画素を不透明の光る色に置き換え、透明色の RGB で返す（#964）。"""
    img, _ = lit(work, name, px, front=False)
    out = Image.new("RGB", img.size, CLEAR)
    out.paste(img.convert("RGB"), (0, 0), img.getchannel("A"))
    return out


def lamp_back(work, name):
    """3×3 の格納庫の、口が手前を向く後ろの絵: (作業灯を光る色に置き換えた透明色の RGB, 床の淡い光の層 RGBA)。"""
    img, _ = lit(work, name, CELL * 3, front=False, source=grained)
    light = Image.new("RGBA", img.size, (0, 0, 0, 0))
    with Image.open(os.path.join(work, f"{name}_glow.png")) as im:
        g = im.convert("RGBA").getchannel("R")
    lights.ground_glow(img, light, g, g.width // img.width)
    out = Image.new("RGB", img.size, CLEAR)
    out.paste(img.convert("RGB"), (0, 0), img.getchannel("A"))
    return out, light


def cut(img, work, name):
    """3×3 の 1 枚の絵（会社の色を入れた後）を {(x, y): セル} に切る。升の決め方と窓は tools/blender/cells.py。"""
    tiles = cells.tile_map(img, Image.open(os.path.join(work, f"{name}_tiles.png")), img.width)
    out = {(x, y): Image.new("RGB", (CELL, CELL), CLEAR) for y in range(3) for x in range(3)}
    windows = {t: cells.window(*t, 3, 3, SITE) for t in out}
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            if px[x, y] == CLEAR:
                continue
            k = tiles[y * img.width + x]
            if k < 0:
                sys.exit(f"[airport] {name}: 画素 ({x}, {y}) の升が分からない")
            t = (k % 3, k // 3)
            cx, cy = x - windows[t][0], y - windows[t][1]
            if not (0 <= cx < CELL and 0 <= cy < CELL):
                sys.exit(f"[airport] {name}: 升 {t} の画素 ({x}, {y}) が 256 のセルの外（{cx}, {cy}）")
            out[t].putpixel((cx, cy), px[x, y])
    if cells.reassemble(out, img.width, 3, 3, SITE).tobytes() != img.tobytes():
        sys.exit(f"[airport] {name}: 升に切って戻した絵が、元と違う")
    return out


def icon(work, name, mark, key):
    """道具の絵。大きい物も、元の絵から 1 回で縮める（透明色を縁に混ぜない）。"""
    with Image.open(os.path.join(work, f"{name}_raw.png")) as raw:
        px = raw.width // 3  # 3 倍で描いた絵を、そのまま 1 倍にする（道具の絵の元は大きい。iconsize.py）
    art = tool_art.tool_icon(full(work, name, px), large.da.ICON_BG, key)
    return large.large_mark(art) if mark else art


def paste_row(out, row, images):
    for i, im in enumerate(images):
        out.paste(im, (i * CELL, row * CELL))


def filled(img, left=True, right=True):
    """升の端まで塗った舗装の下の 2 辺で 1 画素おきに空く画素を塞ぐ（shadow.fill_edge。空けると隣の歩道との間に芝が点線で見える。#1494）。
    left・right は左下・右下の辺を塞ぐか（複数の升の建物は、内側の辺を塞ぐと隣の升の絵と重なるので、外側の辺だけ）。RGB の絵は透明色のまま返す。"""
    if img.mode == "RGBA":
        out = shadow.fill_edge(img)
        half = img.width // 2
        for keep, box in ((left, (0, 0, half, img.height)), (right, (half, 0, img.width, img.height))):
            if not keep:
                out.paste(img.crop(box), box)
        return out
    a = np.array(img.convert("RGBA"))
    a[(a[..., :3] == CLEAR).all(2)] = 0
    a = filled(Image.fromarray(a), left, right)
    out = Image.new("RGB", img.size, CLEAR)
    out.paste(a.convert("RGB"), (0, 0), a.getchannel("A"))
    return out


def field_ground(key, work, layout, shade):
    """草の発着場の敷地の地面 (夏, 雪)。shade は影を落とす向き（描いた変種 s<shade>）。踏み跡は暗くし、草の上は半透明の黒にする。"""
    w = shadow.from_renders(os.path.join(work, "ref_raw.png"), os.path.join(work, f"s{shade}_raw.png"))
    out = []
    for yard in large.da.gf.yard(key, layout):
        a, img = np.asarray(yard), np.array(shadow.picture(w))
        on = a[..., 3] > 0
        dark = level_greys(Image.fromarray(np.rint(a[..., :3] * (1 - w)[..., None]).astype(np.uint8)))
        img[on] = np.dstack([np.asarray(post.avoid_special(dark)), np.full(w.shape, 255, np.uint8)])[on]
        out.append(Image.fromarray(img))
    return out


def cutout(img):
    """透明色の RGB → RGBA（透明は α 0）。"""
    a = np.array(img.convert("RGBA"))
    a[(a[..., :3] == CLEAR).all(2)] = 0
    return Image.fromarray(a)


def assemble_field(key, work):
    """草の発着場の乗り場・格納庫のシート（RGBA）。"""
    out = Image.new("RGBA", (CELL * 4, CELL * 5), (0, 0, 0, 0))
    for i in range(4):
        if key == "airfield_stop":
            grounds = field_ground(key, work, i, i % 2)
            for r, w in ((0, ""), (1, "w")):
                back, light = lit(work, f"a{i % 2}{w}", thin=LIT[key])
                out.paste(shadow.under(grounds[r], back), (i * CELL, r * CELL))
                out.paste(light, (i * CELL, (r + 3) * CELL))
        else:
            back = cutout(level_greys(full(work, f"b{i}", CELL)))
            for r, ground in zip((0, 4), field_ground(key, work, i, i)):
                out.paste(shadow.under(ground, back), (i * CELL, r * CELL))
            for r, w in ((1, ""), (3, "w")):
                out.paste(cutout(lit_front(work, f"f{i}{w}")), (i * CELL, r * CELL))
    out.paste(cutout(level_greys(icon(work, "icon", False, key))), (0, CELL * 2))
    return {f"{key}/{key}.png": out}


def assemble(key, work):
    """途中の絵からシートを組む。{書くファイル（objects/airport/ から）: 絵} を返す。"""
    if key.startswith("airfield_"):
        return assemble_field(key, work)
    if key in LIT:
        out = Image.new("RGBA", (CELL * 4, CELL * 5), (0, 0, 0, 0))
        for r, w in ((0, ""), (1, "w")):
            pairs = [lit(work, f"a{i}{w}", thin=LIT[key], source=grained, floor=key in GLOW, unlit=key in UNLIT) for i in range(2 if key == "heliport_single" else 4)]
            paste_row(out, r, [filled(back) for back, _ in pairs])
            paste_row(out, r + 3, [light for _, light in pairs])
        out.paste(level_greys(icon(work, "icon", key.startswith("air_stop_large"), key)), (0, CELL * 2))
        return {f"{key}/{key}.png": out}
    if key == "air_depot":
        out = Image.new("RGB", (CELL * 4, CELL * 4), CLEAR)
        for r, images in ((0, [filled(full(work, f"b{i}", CELL)) for i in range(4)]), (1, [lit_front(work, f"f{i}") for i in range(4)]),
                          (3, [lit_front(work, f"f{i}w") for i in range(4)])):
            paste_row(out, r, images)
        out.paste(icon(work, "icon", False, key), (0, CELL * 2))
        return {"air_depot/air_depot.png": out}
    wide, bay = Image.new("RGB", (CELL * 12, CELL * 10), CLEAR), Image.new("RGB", (CELL * 4, CELL * 4), CLEAR)
    glows = {}   # {(向き, x, y): 床の淡い光の層のセル}。向き 0・1（口が手前）の後ろの絵だけ
    for layout in range(4):
        for r, bay_row, name in ((0, 0, f"b{layout}"), (3, 1, f"f{layout}"), (7, 3, f"f{layout}w")):
            light = None
            if name in ("b0", "b1"):                      # 口の中の作業灯（灯具は光る色への置き換え、床の光は重ねる層）
                img, light = lamp_back(work, name)
            else:
                img = (grained if name[0] == "b" else lit_front)(work, name, CELL * 3)
            for (x, y), im in cut(img, work, name).items():
                if light is not None:
                    win = cells.window(x, y, 3, 3, SITE)
                    own = cutout(im).getchannel("A")      # この升の画素の上だけに置く
                    part = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
                    part.paste(light.crop((*win[:2], win[0] + CELL, win[1] + CELL)), (0, 0), own)
                    if part.getchannel("A").getbbox():
                        glows[layout, x, y] = part
                if name[0] == "b":
                    im = filled(im, left=y == 2, right=x == 2)
                if (x, y) == large.WIDE_MOUTH[layout]:
                    bay.paste(im, (layout * CELL, bay_row * CELL))
                else:
                    wide.paste(im, ((layout * 3 + x) * CELL, (r + y) * CELL))
    wide.paste(icon(work, "icon", True, "hangar_3x3"), (0, CELL * 6))
    bay.paste(icon(work, "icon_dark", True, "hangar_3x3_bay"), (0, CELL * 2))
    # シートは RGBA。床の光の層は、建物は行 10〜12（列は向き*3 + x、行は 10 + y）、口の升は行 4（列は向き）
    wide_out = Image.new("RGBA", (CELL * 12, CELL * 13), (0, 0, 0, 0))
    wide_out.paste(cutout(level_greys(wide)), (0, 0))
    bay_out = Image.new("RGBA", (CELL * 4, CELL * 5), (0, 0, 0, 0))
    bay_out.paste(cutout(level_greys(bay)), (0, 0))
    for (layout, x, y), part in glows.items():
        if (x, y) == large.WIDE_MOUTH[layout]:
            bay_out.paste(part, (layout * CELL, 4 * CELL))
        else:
            wide_out.paste(part, ((layout * 3 + x) * CELL, (10 + y) * CELL))
    return {"hangar_3x3/hangar_3x3.png": wide_out, "hangar_3x3/hangar_3x3_bay.png": bay_out}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", help=f"描く物（既定は全部: {' '.join(THINGS)}）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "airport"), help="途中の絵とログの置き場")
    ap.add_argument("--variants", nargs="+", help="この変種だけを描く（シートは書かない）")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵からシートを組む")
    a = ap.parse_args(argv)
    unknown = [k for k in a.keys if k not in THINGS]
    if unknown:
        ap.error(f"知らない名前: {unknown}（{list(THINGS)}）")
    for key in a.keys or THINGS:
        work = os.path.join(os.path.abspath(a.work), key)
        os.makedirs(work, exist_ok=True)
        if not a.assemble:
            draw(key, tuple(a.variants or THINGS[key][0]), work, a.blender)
        if a.variants:
            continue
        for path, img in assemble(key, work).items():
            os.makedirs(os.path.dirname(os.path.join(AIRPORT, path)), exist_ok=True)
            (img if key in LIT or key == "hangar_3x3" else level_greys(img)).save(os.path.join(AIRPORT, path))
            print(f"[airport] {path} を書いた {img.size}", flush=True)


if __name__ == "__main__":
    main()
