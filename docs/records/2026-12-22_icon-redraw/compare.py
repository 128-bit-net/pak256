"""描き直しの前と後を並べる絵（#921）。MIT License。

    python -X utf8 tools/build.py                                       （dat を作る。段の並びに要る）
    python -X utf8 docs/records/2026-12-22_icon-redraw/compare.py

- list_<種類>_<n>.png: 種類ごとの「今・新しい絵」。48px の等倍と 3 倍。
- toolbar_<n>.png: ツールバーの段ごと（config/menuconf.tab の並び）。道・信号・駅などの物のアイコンと混ぜる。
- cursors.png: 地面の上のカーソル（等倍）。
前の絵は git の BASE から読む。縮め方と地面は、案の記録（2026-12-22_icon-ideas）の道具。ゲームの画面ではなく、手元で並べた絵。
"""
import glob
import io
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "2026-12-22_icon-ideas"))
import compare as ideas  # noqa: E402  font・ground_tile
import icon_game as ig  # noqa: E402
import draw_gui  # noqa: E402

ROOT = ig.ROOT
BASE = "befc245"        # 描き直す前の main
GREY, INK = (236, 236, 236), (30, 30, 30)
NAMES = {
    "general": {0: "問い合わせ", 1: "撤去", 2: "土地を上げる", 3: "土地を下げる", 5: "自然な坂に戻す", 6: "目印", 9: "街を足す", 11: "木を植える", 28: "ゲームをロック",
                29: "街の車を足す", 30: "森を作る", 33: "架線の撤去", 35: "街の建物を買う"},
    "simple": {0: "一時停止", 1: "早送り", 2: "画面の撮影", 4: "元に戻す", 5: "会社を替える", 8: "拡大", 9: "縮小", 10: "停留所の範囲", 11: "地名の表示", 12: "格子の表示",
               13: "木の表示", 14: "建物の表示", 15: "地下の断面", 16: "回転", 17: "終わる", 20: "車両の吹き出し", 33: "線路の予約", 34: "持ち主の表示"},
    "dialog": {0: "ヘルプ", 1: "オプション", 2: "地図", 3: "路線", 4: "知らせ", 5: "財務", 6: "会社の一覧", 7: "表示の設定", 8: "音", 9: "言語", 10: "会社の色", 11: "位置へ移る",
               12: "読み込み", 13: "保存", 14: "停留所の一覧", 15: "編成の一覧", 16: "街の一覧", 17: "貨物の一覧", 18: "産業の一覧", 19: "名所の一覧", 21: "名所の編集",
               22: "建物の編集", 23: "木の編集", 24: "地図を広げる", 25: "目印の一覧", 27: "設定", 28: "ゲームの情報", 30: "シナリオ", 31: "シナリオの情報", 32: "車庫の一覧",
               33: "車両の一覧", 34: "スクリプト", 35: "地面の物の編集", 37: "way の一覧", 38: "wayobj の一覧", 39: "駅の一覧", 40: "標識の一覧"},
    "bar": {0: "地形の道具", 1: "線路", 3: "路面電車", 4: "道路", 7: "特殊", 8: "一覧", 9: "編集", 10: "坂 S", 11: "坂 N", 12: "坂 W", 13: "坂 E", 14: "全体を上げる",
            15: "全体を下げる", 20: "道路の撤去", 22: "断面を上へ", 23: "断面を下へ", 25: "街を広げる", 26: "街を縮める", 27: "街の道路", 29: "設定の段", 30: "水位を上げる",
            31: "水位を下げる", 32: "気候: 水", 33: "気候: 砂漠", 34: "気候: 熱帯", 35: "気候: 地中海", 36: "気候: 温帯", 37: "気候: ツンドラ", 38: "気候: 岩", 39: "気候: 北極",
            40: "坂 S 2 段", 41: "坂 N 2 段", 42: "坂 W 2 段", 43: "坂 E 2 段", 44: "地下の表示", 45: "新しいゲーム", 46: "線路の撤去", 47: "信号の撤去", 48: "船",
            49: "運河の撤去", 52: "飛行機", 53: "滑走路の撤去", 56: "モノレール撤去", 57: "モノレール", 58: "狭軌の撤去", 59: "狭軌", 60: "広軌の撤去", 61: "広軌"},
}
KIND_NAME = {"general": "一般", "simple": "1 回押す", "dialog": "窓", "bar": "ツールバーの行"}
WAYTYPE = {1: "road", 2: "track", 3: "water", 5: "monorail_track", 6: "maglev_track", 7: "tram_track", 8: "narrowgauge_track", 16: "air"}
BAR_NAME = ["上の段", "設定・保存", "地形", "線路", "道路", "路面電車", "船", "飛行機", "モノレール", "狭軌", "広軌", "特殊", "編集", "一覧"]


def sheets():
    """(前・後) の、種類 → シートの絵。"""
    old = {}
    for name in ("menu_general", "menu_simple", "menu_dialog", "menu_bar", "cursor_general"):
        data = subprocess.run(["git", "show", f"{BASE}:objects/gui/{name}.png"], cwd=ROOT, capture_output=True, check=True).stdout
        old[name] = Image.open(io.BytesIO(data)).convert("RGBA")
    new = {name: Image.open(os.path.join(ROOT, "objects", "gui", name + ".png")).convert("RGBA") for name in old}
    return old, new


def cell(sheet, n, size, cols):
    return sheet.crop((n % cols * size, n // cols * size, n % cols * size + size, n // cols * size + size))


def icon(sheet, kind, n):
    return ig.game_shrink(cell(sheet["menu_" + kind], n, 128, 10))


def lists(old, new):
    per, cw, ch, top = 6, 48 + 6 + 144 + 14, 2 * 150 + 34, 26
    for kind, names in NAMES.items():
        nums = sorted(names)
        for part in range(0, len(nums), 18):
            page = nums[part:part + 18]
            out = Image.new("RGB", (per * cw + 40, -(-len(page) // per) * ch + top), GREY)
            d = ImageDraw.Draw(out)
            d.text((8, top / 2), f"{KIND_NAME[kind]}（{kind}）  上: 今  下: 新しい絵  左: 等倍  右: 3 倍", font=ideas.font(15), fill=INK, anchor="lm")
            for i, n in enumerate(page):
                x, y = 40 + i % per * cw, top + i // per * ch
                d.text((x, y + 14), f"{n} {names[n]}", font=ideas.font(15), fill=INK, anchor="lm")
                for j, sheet in enumerate((old, new)):
                    im, y0 = icon(sheet, kind, n), y + 26 + j * 150
                    out.paste(im, (x, y0), im)
                    big = im.resize((144, 144), Image.NEAREST)
                    out.paste(big, (x + 54, y0), big)
                    if i % per == 0:
                        d.text((20, y0 + 72), "今新"[j], font=ideas.font(17), fill=INK, anchor="mm")
            out.save(os.path.join(HERE, f"list_{kind}_{part // 18 + 1}.png"))


def things():
    """物のアイコン: [(dat の項目, 48px の絵)]。build/dat・build/dat_infra（tools/build.py が作る）から。"""
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "build", "dat*", "**", "*.dat"), recursive=True)):
        with open(path, encoding="utf-8") as f:
            for text in re.split(r"^-+\s*$", f.read(), flags=re.M):
                dat = {k.strip().lower(): v.strip() for k, v in re.findall(r"^([^#=\n]+)=(.*)$", text, re.M)}
                m = re.match(r">?\s*(?:.*/)?([\w]+)\.(\d+)\.(\d+)", dat.get("icon", ""))
                if not m:
                    continue
                rel = os.path.relpath(os.path.dirname(path), os.path.join(ROOT, "build"))
                src = os.path.join(ROOT, rel.replace("dat_infra", "infra", 1) if rel.startswith("dat_infra") else rel.replace("dat", "objects", 1), m.group(1) + ".png")
                size = int(dat.get("cell_size", 256))
                with Image.open(src) as im:
                    r, c = int(m.group(2)), int(m.group(3))
                    pic = im.convert("RGBA").crop((c * size, r * size, (c + 1) * size, (r + 1) * size))
                if rel.startswith("dat_infra"):
                    pic = ig.five_bits(pic.crop((0, 0, 48, 48)))
                else:       # 192px の絵は、本体が 1/4 に縮める
                    pic = ig.game_shrink(pic.crop((0, 0, 192, 192)), 1, 4)
                out.append((dat, pic))
    return sorted(out, key=lambda t: int(t[0].get("topspeed", 0)))


def expand(call, args, found):
    """ways(2,0) などの行に並ぶ物の絵。"""
    kinds = {"ways": "way", "bridges": "bridge", "tunnels": "tunnel", "wayobjs": "way-object", "signs": "roadsign", "buildings": "building"}
    a = [int(v) for v in args.split(",")]
    way = WAYTYPE.get(a[1] if call == "buildings" else a[0])
    building = {33: ("depot",), 34: ("stop",), 35: ("extension",), 11: ("habour",), 36: ("dock",)}
    both = ("track", "tram_track")
    for dat, pic in found:
        if dat["obj"] != kinds[call]:
            continue
        w = dat.get("waytype")
        if call == "buildings":
            if dat.get("type") in building[a[0]] and (w == way or (w is None and a[0] in (11, 36))):
                yield pic
        elif call == "ways":
            if w == "tram_track":       # 本体では、路面電車の軌道は線路（track）の system_type 7
                w, system = "track", "7"
            else:
                system = dat.get("system_type")
            if w == way and system == str(a[1]):
                yield pic
        elif w == way or call in ("wayobjs", "signs") and w in both and way in both:
            yield pic


def rows(sheet, found):
    """段 → 48px の絵の並び（区切りは None）。"""
    kind_of = {"general_tool": "general", "simple_tool": "simple", "dialog_tool": "dialog"}
    out = {}
    with open(os.path.join(ROOT, "config", "menuconf.tab"), encoding="utf-8") as f:
        for ln in f:
            m = re.match(r"toolbar\[(\d+)\]\[\d+\]=(.*)", ln.split("#")[0].strip())
            if not m:
                continue
            row, value = out.setdefault(int(m.group(1)), []), m.group(2)
            t = re.match(r"(\w+)\[(\d+)\](.*)", value)
            call = re.match(r"(\w+)\(([\d,]+)\)", value)
            if call:
                row.extend(expand(call.group(1), call.group(2), found))
            elif t:
                parts = t.group(3).split(",")
                n = parts[1].strip() if len(parts) > 1 else ""
                if n:
                    row.append(icon(sheet, "bar", int(n)))
                elif t.group(1) in kind_of and int(t.group(2)) in NAMES[kind_of[t.group(1)]]:
                    row.append(icon(sheet, kind_of[t.group(1)], int(t.group(2))))
            else:
                row.append(None)
    return out


def toolbars(old, new):
    found = things()
    both, wide = (rows(old, found), rows(new, found)), 20
    for page, bars in enumerate(((0, 1, 2), (3, 4, 5, 6), (7, 8, 9), (10, 11, 12, 13))):
        blocks = []
        for b in bars:
            for row, label in zip((both[0][b], both[1][b]), "今新"):
                n = -(-len(row) // wide)
                im = Image.new("RGB", (wide * 48 + 8, 18 + n * 48 + 6), GREY)
                d = ImageDraw.Draw(im)
                d.rectangle((3, 0, 4 + min(len(row), wide) * 48, 17), fill=(56, 84, 128))
                d.text((10, 9), f"{label}  toolbar[{b}] {BAR_NAME[b]}", font=ideas.font(12), fill=(255, 255, 255), anchor="lm")
                for i, pic in enumerate(row):
                    if pic:
                        im.paste(pic, (4 + i % wide * 48, 18 + i // wide * 48), pic)
                blocks.append(im)
        out = Image.new("RGB", (blocks[0].width, sum(im.height for im in blocks) + 4), GREY)
        y = 4
        for im in blocks:
            out.paste(im, (0, y))
            y += im.height
        out.save(os.path.join(HERE, f"toolbar_{page + 1}.png"))


CURSOR = {0: "問い合わせ", 1: "撤去", 2: "上げる", 3: "下げる", 4: "坂", 5: "目印", 7: "ロック", 8: "建てる", 9: "木", 11: "気候", 12: "駅を追加", 13: "買う", 14: "駅を挿入"}


def cursors(old, new):
    w, h, left = 264, 150, 30
    nums = sorted(CURSOR)
    out = Image.new("RGB", (left + 4 * w, -(-len(nums) // 4) * (2 * h + 30)), GREY)
    d = ImageDraw.Draw(out)
    tiles = [ideas.ground_tile(c) for c in (4, 7, 1, 2)]      # 温帯・雪・砂漠・熱帯
    for i, n in enumerate(nums):
        x, y = left + i % 4 * w, i // 4 * (2 * h + 30)
        d.text((x + w / 2, y + 14), f"{n} {CURSOR[n]}", font=ideas.font(15), fill=INK, anchor="mm")
        for j, sheet in enumerate((old, new)):
            view = Image.new("RGBA", (w, h), (0, 0, 0, 255))
            ox, oy, tile = (w - 256) // 2, h // 2 - 192, tiles[i % 4]
            for a in range(-2, 3):
                for b in range(-2, 3):
                    view.paste(tile, (ox + (a - b) * 128, oy + (a + b) * 64), tile)
            view.alpha_composite(ig.five_bits(cell(sheet["cursor_general"], n, 256, 8)), (ox, 0), (0, -(oy + 16)))
            out.paste(view.convert("RGB"), (x, y + 28 + j * h))
            if i % 4 == 0:
                d.text((left / 2, y + 28 + j * h + h / 2), "今新"[j], font=ideas.font(15), fill=INK, anchor="mm")
    out.quantize(256, dither=Image.Dither.NONE).save(os.path.join(HERE, "cursors.png"), optimize=True)      # 地面の模様でファイルが大きいので 256 色に落とす


def main():
    old, new = sheets()
    for kind, nums in draw_gui.used_icons().items():
        assert sorted(nums) == sorted(NAMES[kind]), f"{kind}: 名前の表と使う番号が違う"
    lists(old, new)
    toolbars(old, new)
    cursors(old, new)


if __name__ == "__main__":
    main()
