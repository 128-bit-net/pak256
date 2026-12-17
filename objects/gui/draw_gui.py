"""GUI の絵（ツールバーのアイコン・記号・カーソル・その他）と dat を書き出す。MIT License。

使い方（このフォルダで）:
    python -X utf8 draw_gui.py [出力先]     出力先の既定はこのフォルダ

絵はすべてこのスクリプトが描く（他の pak の絵は使わない）。決め事は docs/gui.md。
書き出すもの（dat の Obj と Name ＝ 本体が探す名前）:
    menu    GeneralTools / SimpleTools / DialogeTools / BarTools   ツールバーのアイコン（128px）
    cursor  GeneralTools / Builder / Marked                        タイルの上のカーソル（256px）
    symbol  Seasons / MessageOptions / ColorOptions / Logo / BigLogo / NewYear / NewWorld / Flags /
            Message / Electricity / InTown / Passagiere / Post / Waren
    symbol  Happy / Unhappy / NoRoute / timelinesym / networksym / pausesym / fastforwardsym / station_type /
            CompassMap / CompassIso                                (gui_marks.py。無くても起動する小さい印。#568)
    misc    RibiArrow / PowerSource / PowerDest / Construction / Sidewalk / TunnelTexture

アイコンの番号は config/menuconf.tab が使う番号。menuconf.tab を読んで、使われる番号だけ描く。
ただし OTRP 専用の番号（OTRP_ONLY_ICONS。dialog 37〜40）は menuconf.tab に無いので、このファイルの一覧から描く。
番号を足す・変えたら、menuconf.tab の物は流し直すだけ、OTRP 専用の物は OTRP_ONLY_ICONS を直す（tools/test_gui.py が、番号の範囲と menuconf.tab に無いことを検査する）。
アイコンの表示の大きさは menuconf.tab の icon_height で決まる（幅も同じ値になり、icon_width は読まれない）。
本体が絵をその大きさへ縮める（小さい絵は最大 2 倍に拡大する）ので、元の絵（128px）とは別に決められる。
"""
import math
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "objects", "ground", "temperate"))
import draw_ground as dg  # noqa: E402  タイルの形（column_span など）を借りる

sys.path.insert(0, HERE)
import gui_art  # noqa: E402  記号・カーソルの中身・地面の模様
import gui_icons  # noqa: E402  ツールバーのアイコンの絵
import gui_marks  # noqa: E402  駅の評価の顔・状態の行の印・方位の印など
import logo as logo_art  # noqa: E402  起動のロゴ（BigLogo・Logo）

COPYRIGHT = dg.COPYRIGHT
ICON = 128          # アイコンの元の絵
TILE = 256
# 本体は GeneralTools のカーソルを Z_PLAN（4/64 タイル = 16px）下げて描く。タイルの強調表示に重なるよう、絵を 16px 上に描く
CURSOR_DY = -16
PLAYER_PRIMARY = (96, 132, 167)     # 本体がプレイヤーの色に塗り替える色（色の設定の印だけで使う）
PLAYER_SECONDARY = (180, 157, 7)

TYPE_STYLE = {      # 種類: (表示の記号, 色)
    "general": ("G", (46, 125, 110)),
    "simple": ("S", (190, 110, 30)),
    "dialog": ("D", (52, 96, 170)),
    "bar": ("B", (120, 70, 150)),
}
MENU_NAME = {"general": "GeneralTools", "simple": "SimpleTools", "dialog": "DialogeTools", "bar": "BarTools"}


def special_safe(c):
    """makeobj の特別な色を避ける（draw_ground の rgba と同じ決まり）。"""
    return dg.rgba(*c)


def safe(im):
    """絵のある画素の特別な色をずらす。"""
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if px[x, y][3]:
                px[x, y] = special_safe(px[x, y])
    return im


class Sheet:
    """cell px のマスを cols 列に並べた PNG。"""

    def __init__(self, name, count, cell, cols=10):
        self.name, self.cell, self.cols = name, cell, cols
        self.rows = max(1, -(-count // cols))
        self.im = Image.new("RGBA", (cols * cell, self.rows * cell), (0, 0, 0, 0))

    def put(self, i, img):
        self.im.paste(img, ((i % self.cols) * self.cell, (i // self.cols) * self.cell))

    def ref(self, i):
        return f"{self.name}.{i // self.cols}.{i % self.cols}"

    def save(self, outdir):
        self.im.save(os.path.join(outdir, self.name + ".png"))


def write_dat(outdir, filename, obj, name, lines, cell, comment=""):
    text = ["# " + comment] if comment else []
    text += [f"Obj={obj}", f"Name={name}", f"copyright={COPYRIGHT}", f"cell_size={cell}"]
    text += lines
    with open(os.path.join(outdir, filename), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(text) + "\n")


def image_lines(sheet, images, unzoom):
    """images: 番号 -> 絵 or None（空き）。"""
    lines = []
    last = max(images) if images else -1
    for i in range(last + 1):
        if images.get(i) is None:
            lines.append(f"Image[{i}]=-")
        else:
            lines.append(f"Image[{i}]={'> ' if unzoom else ''}{sheet.ref(i)}")
    return lines


# ---------------------------------------------------------------- menuconf.tab から使う番号を読む

# OTRP 専用の番号（本家 125.0.1 では別の道具なので menuconf.tab に入れない。docs/config.md の「ツールの番号」）の絵。
# 道具の窓は gui.open_dialog_tool(番号) などで開き、絵は menu_dialog の同じ番号に入る（#611）。
OTRP_ONLY_ICONS = {"dialog": {37, 38, 39, 40}}


def used_icons(otrp_only=True):
    """menuconf.tab で使われるアイコンの番号を、種類ごとに返す。otrp_only=True なら OTRP 専用の番号（OTRP_ONLY_ICONS）も足す。"""
    path = os.path.join(ROOT, "config", "menuconf.tab")
    used = {k: set() for k in TYPE_STYLE}
    defaults = {}
    kind_of = {"general_tool": "general", "simple_tool": "simple", "dialog_tool": "dialog"}
    with open(path, encoding="utf-8") as f:
        text = f.read().splitlines()
    for ln in text:
        ln = ln.split("#")[0].strip()
        m = re.match(r"(general_tool|simple_tool|dialog_tool)\[(\d+)\]\s*=\s*(.*)", ln)
        if m:
            first = m.group(3).split(",")[0].strip()
            kind = kind_of[m.group(1)]
            defaults[(kind, int(m.group(2)))] = int(first) if first else None
            if first:
                used[kind].add(int(first))
            continue
        m = re.match(r"toolbar\[\d+\]\[\d+\]\s*=\s*(general_tool|simple_tool|dialog_tool|toolbar)\[(\d+)\](.*)", ln)
        if m:
            # ツールバーの行の 2 つめの値（アイコンの番号）は、道具の種類に関わらず BarTools の番号（本体の tool_t::read_menu）
            parts = m.group(3).split(",")
            icon = parts[1].strip() if len(parts) > 1 else ""
            kind = kind_of.get(m.group(1))
            if icon:
                used["bar"].add(int(icon))
            elif kind and defaults.get((kind, int(m.group(2)))) is not None:
                used[kind].add(defaults[(kind, int(m.group(2)))])
    if otrp_only:
        for kind, nums in OTRP_ONLY_ICONS.items():
            used[kind] |= nums
    return used


# ---------------------------------------------------------------- アイコン

def tool_icon(kind, n):
    """道具の絵（gui_icons.py。番号だけの絵は作らない）。makeobj の特別な色は避ける。"""
    return safe(gui_icons.draw_icon(kind, n))


def build_menu(outdir, used):
    for kind, nums in used.items():
        if not nums:
            continue
        name = "menu_" + kind
        sheet = Sheet(name, max(nums) + 1, ICON)
        images = {}
        for n in sorted(nums):
            sheet.put(n, tool_icon(kind, n))
            images[n] = True
        sheet.save(outdir)
        write_dat(outdir, name + ".dat", "menu", MENU_NAME[kind], image_lines(sheet, images, True), ICON,
                  "ツールバーのアイコン。番号は config/menuconf.tab のもの（道具の既定のアイコンは種類ごとの表、ツールバーの行で指定した番号は BarTools）。使われない番号は空き（-）")


# ---------------------------------------------------------------- タイルの上の絵

def outline_diamond(color, width=6, fill=None, dy=0):
    """平らなタイルの菱形の輪郭（カーソル）。輪郭は地面の縁の画素の内側 width 行（dg.edge_pixels。横 2px・縦 1px の階段）。

    fill があれば菱形の中をその色で塗る。タイルの菱形は行 129〜255（dy の分だけずらす）。
    """
    pix = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    if fill:
        f = special_safe(fill)
        for x, (t, b) in enumerate(dg.column_span(0, 0, 0, 0)):
            for y in range(math.ceil(t), math.ceil(b)):
                pix.putpixel((x, y + dy), f)
    line = special_safe(color)
    for front in (False, True):
        for xy in dg.edge_pixels(0, 0, 0, 0, front, width, dy):
            pix.putpixel(xy, line)
    return pix


def cursor_image(n, color=(255, 230, 0, 255)):
    im = outline_diamond(color, dy=CURSOR_DY)
    im.alpha_composite(gui_art.cursor_symbol(n, (128, 192 + CURSOR_DY)))
    return safe(im)


def builder_image(color=(255, 160, 0, 255)):
    """Builder: 薄い塗りと細い枠に、4 隅の太いかぎ。"""
    im = outline_diamond(color, 2, (*color[:3], 60))
    im.alpha_composite(gui_art.corner_marks(outline_diamond(color, 14), outline_diamond(color, 2)))
    return safe(im)


def build_cursors(outdir, count):
    sheet = Sheet("cursor_general", count, TILE, cols=8)
    for i in range(count):
        sheet.put(i, cursor_image(i))
    sheet.save(outdir)
    write_dat(outdir, "cursor_general.dat", "cursor", "GeneralTools",
              image_lines(sheet, {i: True for i in range(count)}, False), TILE,
              "道具のカーソル。タイルの菱形の輪郭に道具の印。番号は menuconf.tab の general_tool の 2 つめ")

    # Builder: 道などを引く 1 点目と、信号を並べる下見の印（橙の 4 隅のかぎ）。Marked: 印を付けた所（赤の菱形）
    for fname, name, image in (
        ("cursor_builder", "Builder", builder_image()),
        ("cursor_marked", "Marked", outline_diamond((230, 40, 40, 255), 8, (230, 40, 40, 50))),
    ):
        s = Sheet(fname, 1, TILE)
        s.put(0, image)
        s.save(outdir)
        write_dat(outdir, fname + ".dat", "cursor", name, image_lines(s, {0: True}, False), TILE)


# 番号ごとの地面の色（0 は建てた直後の土）
CONSTRUCTION_COLORS = [(150, 112, 72), (170, 140, 180), (128, 160, 100), (180, 178, 170), (140, 138, 140),
                       (176, 128, 116), (140, 116, 92), (128, 164, 108), (112, 136, 170), (172, 148, 100)]


def flat_ground(base, line, seed, amp):
    return gui_art.noise(paved_tile((0, 0, 0, 0), base, line), seed, amp)


def construction_image(i):
    base = CONSTRUCTION_COLORS[i]
    im = flat_ground(base, tuple(v - 30 for v in base), 10 + i, 8 if i else 14)
    if i == 0:
        im.alpha_composite(gui_art.site_overlay())
    else:
        im.alpha_composite(gui_art.grid_overlay(tuple(v - 16 for v in base)))
    return safe(im)


def build_construction(outdir):
    # 0 建てた直後の地面・1〜5 建物をすべて隠したときの地面（1 観光地(街)・2 観光地(田舎)・3 記念物・4 産業・5 役場）・
    # 6 本体が使う場面は見つかっていない・7〜9 街の建物を隠したときの地面（7 住宅・8 商業・9 工業）
    sheet = Sheet("construction", 10, TILE, cols=5)
    for i in range(10):
        sheet.put(i, construction_image(i))
    sheet.save(outdir)
    write_dat(outdir, "construction.dat", "misc", "Construction",
              image_lines(sheet, {i: True for i in range(10)}, False), TILE,
              "建てた直後の地面と、建物を隠したときの地面。0 建てた直後・1 観光地(街)・2 観光地(田舎)・3 記念物・4 産業・5 役場"
              "（1〜5 は建物をすべて隠したとき）・6 本体が使う場面は見つかっていない・7 住宅・8 商業・9 工業（7〜9 は街の建物を隠したとき）")


SINGLE_SLOPES = [0, 1, 3, 4, 9, 10, 12, 13, 27, 28, 30, 31, 36, 37, 39]   # 本体の slopetable の順（単段の坂 15 通り）


def slope_corners(code, mul=1):
    return (code % 3) * mul, ((code // 3) % 3) * mul, ((code // 9) % 3) * mul, (code // 27) * mul


def paved_tile(corners, base, line):
    """坂 corners=(sw, se, ne, nw) の面を base で塗り、縁に line の細い線を引く。"""
    spans = dg.column_span(*corners)
    pix = [(0, 0, 0, 0)] * (TILE * TILE)
    for y in range(40, TILE):
        for x in range(TILE):
            if dg.covered(spans, x, y):
                t, b = spans[x]
                edge = (y - t < 4) or (b - y <= 4)
                pix[y * TILE + x] = special_safe((*(line if edge else base), 255))
    return dg.from_pixels(pix)


def patterned_tile(corners, base, line, overlay):
    """paved_tile に、平らな面の模様 overlay を坂の面へ移して重ねる。"""
    if any(corners):
        overlay = gui_art.on_slope(overlay, dg.column_span(0, 0, 0, 0), dg.column_span(*corners))
    return safe(gui_art.clip_over(paved_tile(corners, base, line), overlay))


def imageid_corners(i):
    """本体の imageid（単段は slopetable の値 0〜14、複段は slopetable + 12 で 15〜26）の坂の 4 隅。"""
    if i < 15:
        return slope_corners(SINGLE_SLOPES[i])
    return slope_corners(SINGLE_SLOPES[i - 12], 2)


# 道の乗る坂の imageid（平ら、単段 4 向き、複段 4 向き）。3 の倍数で、本体は +1 を雪、+2 を雪線のすぐ下の坂の絵に引く（boden.cc）
WAY_IMAGEIDS = tuple(range(0, 27, 3))


def build_sidewalk(outdir):
    """Sidewalk。Image[imageid] が夏、imageid+1 が雪、imageid+2（雪線のすぐ下）は空き（本体は夏の絵を使う）。"""
    sheet = Sheet("sidewalk", 2 * len(WAY_IMAGEIDS), TILE, cols=len(WAY_IMAGEIDS))
    images = {}
    for k, imageid in enumerate(WAY_IMAGEIDS):
        corners = imageid_corners(imageid)
        for row, (base, line) in enumerate((((164, 160, 152), (130, 126, 118)), ((212, 220, 236), (178, 186, 202)))):
            n = row * len(WAY_IMAGEIDS) + k
            sheet.put(n, patterned_tile(corners, base, line, gui_art.paving_overlay(line)))
            images[imageid + row] = sheet.ref(n)
    sheet.save(outdir)
    lines = [f"Image[{i}]={images.get(i, '-')}" for i in range(27)]
    write_dat(outdir, "sidewalk.dat", "misc", "Sidewalk", lines, TILE,
              "歩道つきの道の下の地面。番号は 坂（0・3・…・24）+ 0 夏・1 雪・2 雪線のすぐ下（空き）。docs/gui.md の「坂の番号」")


def build_ground_like(outdir, fname, name, base, line, note):
    """TunnelTexture。本体は坂の imageid の絵だけを引く（tunnelboden.cc）。雪の絵は無い。"""
    sheet = Sheet(fname, 27, TILE, cols=9)
    for i in range(27):
        sheet.put(i, patterned_tile(imageid_corners(i), base, line, gui_art.rock_overlay()))
    sheet.save(outdir)
    write_dat(outdir, fname + ".dat", "misc", name, image_lines(sheet, {i: True for i in range(27)}, False), TILE, note)


# 矢印の向き（ribi の 1 ビット）ごとの、地面の上の「前」と「横」の 1 単位が画面で何 px か。
# 1 単位 = タイルの中心から辺の中点まで。画面では北が右上、東が右下、南が左下、西が左上
RIBI_AXES = {1: ((64, -32), (64, 32)), 2: ((64, 32), (-64, 32)), 4: ((-64, 32), (-64, -32)), 8: ((-64, -32), (64, -32))}
# 矢印の形（前, 横）。中心と辺の間を空けるので、向きどうしも、隣のタイルの矢印とも離れる
RIBI_SHAPE = [(0.20, -0.07), (0.48, -0.07), (0.48, -0.22), (0.76, 0), (0.48, 0.22), (0.48, 0.07), (0.20, 0.07)]
RIBI_FILL, RIBI_LINE = (255, 208, 0), (24, 24, 24)
RIBI_OUTLINE = 3    # 縁取りの幅（px）。暗い道でも雪でも形が読めるように


def arrow_image(bit):
    """1 方向の矢印。道の面に寝かせた形（中心 (128, 192) のまわりの回転で 4 向き）に濃い縁取り。"""
    (fx, fy), (sx, sy) = RIBI_AXES[bit]
    mask = Image.new("L", (TILE, TILE), 0)
    ImageDraw.Draw(mask).polygon([(128 + u * fx + v * sx, 192 + u * fy + v * sy) for u, v in RIBI_SHAPE], fill=255)
    im = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    im.paste(special_safe((*RIBI_LINE, 255)), mask=mask.filter(ImageFilter.MaxFilter(2 * RIBI_OUTLINE + 1)))
    im.paste(special_safe((*RIBI_FILL, 255)), mask=mask)
    return im


def ribi_image(r):
    """番号 r（北 1・東 2・南 4・西 8 の和）の絵。通れる向きの矢印を重ねる。0 は空。"""
    im = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    for bit in RIBI_AXES:
        if r & bit:
            im.alpha_composite(arrow_image(bit))
    return im


def build_ribi_arrow(outdir):
    sheet = Sheet("ribi_arrow", 16, TILE, cols=4)
    for r in range(16):
        sheet.put(r, ribi_image(r))
    sheet.save(outdir)
    write_dat(outdir, "ribi_arrow.dat", "misc", "RibiArrow", image_lines(sheet, {i: True for i in range(16)}, False), TILE,
              "一方通行などの向き。番号 = ribi（北 1・東 2・南 4・西 8 の和）。中心から通れる向きへ寄せた矢印。0 は空")


def build_power(outdir):
    # 本体は動作中の絵を番号 1 で引く（leitung2.cc）。0 = 止まっている（くすんだ色）、1 = 動いている
    for fname, name, source in (("power_source", "PowerSource", True), ("power_dest", "PowerDest", False)):
        s = Sheet(fname, 2, TILE, cols=2)
        for frame in (0, 1):
            s.put(frame, safe(gui_art.power_mark(frame, source)))
        s.save(outdir)
        write_dat(outdir, fname + ".dat", "misc", name, image_lines(s, {0: True, 1: True}, False), TILE,
                  "発電所と使う側の印（送電網の表示）。0 止まっている・1 動いている")


# ---------------------------------------------------------------- 記号（小さな絵。絵は gui_art.py）

def build_symbols(outdir):
    def single(fname, name, im, note=""):
        s = Sheet(fname, 1, im.width)
        s.put(0, im)
        s.save(outdir)
        write_dat(outdir, fname + ".dat", "symbol", name, image_lines(s, {0: True}, True), im.width, note)

    def several(fname, name, images, note=""):
        cell = images[0].width
        s = Sheet(fname, len(images), cell, cols=len(images))
        for i, im in enumerate(images):
            s.put(i, im)
        s.save(outdir)
        write_dat(outdir, fname + ".dat", "symbol", name,
                  image_lines(s, {i: True for i in range(len(images))}, True), cell, note)

    for fname, name in (("sym_passengers", "Passagiere"), ("sym_mail", "Post"), ("sym_goods", "Waren"),
                        ("sym_electricity", "Electricity"), ("sym_intown", "InTown")):
        single(fname, name, safe(gui_art.pixels(*gui_art.SMALL[name])))
    # 色の設定の印はプレイヤーの色（特別な色）のまま書き出す
    single("sym_coloroptions", "ColorOptions", gui_art.player_colors(PLAYER_PRIMARY, PLAYER_SECONDARY))
    single("sym_flags", "Flags", safe(gui_art.language()))
    single("sym_message", "Message", safe(gui_art.news()))
    single("sym_newworld", "NewWorld", safe(gui_art.world()))
    single("sym_newyear", "NewYear", safe(gui_art.new_year()))
    single("sym_logo", "Logo", logo_art.small(128))
    # BigLogo: 起動の読み込み中の画面（本体は 4 枚を 2×2 に並べる。simloadingscreen.cc）
    cells = logo_art.big_cells()
    cell = logo_art.BIG // 2
    s = Sheet("sym_biglogo", 4, cell, cols=2)
    for i, im in enumerate(cells):
        s.put(i, im)
    s.save(outdir)
    write_dat(outdir, "sym_biglogo.dat", "symbol", "BigLogo", image_lines(s, {i: True for i in range(4)}, True), cell,
              "0 左上・1 右上・2 左下・3 右下")

    # 駅の種類の記号。駅・車庫の窓が NULL を確かめずに使う（本体は無くても起動するが、窓を開くと落ちる）
    for name, art in gui_art.STOPS.items():
        single("sym_" + name.lower(), name, safe(gui_art.pixels(*art)))

    # 駅の窓の「旅客の評価」の顔と、状態の行の印（無ければ文字の表示になる）
    for name, rows in list(gui_marks.FACES.items()) + list(gui_marks.STATUS.items()):
        single("sym_" + name.lower(), name, safe(gui_marks.dots(rows)))
    # 地図の駅の種類の印（番号 = 駅の種類のビット）
    s = Sheet("sym_station_type", 9, 16, cols=9)
    for i in gui_marks.STATION_SHOWN:
        s.put(i, safe(gui_marks.station_type(i)))
    s.save(outdir)
    write_dat(outdir, "sym_station_type.dat", "symbol", "station_type",
              image_lines(s, {i: True if i in gui_marks.STATION_SHOWN else None for i in range(9)}, True), 16,
              "地図の駅の種類の印（番号 = 駅の種類のビット）。11×11 まで")
    # 方位の印。地図の隅と画面の隅
    several("sym_compassiso", "CompassIso", [safe(gui_marks.compass(64, r, True)) for r in range(4)],
            "画面の隅の方位の印（番号 = 回転。表示の設定で出すときだけ）")
    # 平面（番号 0〜3）だけ描く。斜め（4〜7）は空: 本体は回転の道具のアイコンの上に斜めの絵を重ねるので、
    # 描くと回転の矢印と重なる（#568）
    s = Sheet("sym_compassmap", 4, 48, cols=4)
    for r in range(4):
        s.put(r, safe(gui_marks.compass(48, r, False)))
    s.save(outdir)
    write_dat(outdir, "sym_compassmap.dat", "symbol", "CompassMap",
              image_lines(s, {**{r: True for r in range(4)}, **{r: None for r in range(4, 8)}}, True), 48,
              "地図の窓の隅の方位の印。0〜3 平面（番号 = 回転）。4〜7 斜めは空（回転のボタンに重なるため）")

    # Seasons: 状態の行に出る季節の印（番号 = 季節。0 夏・1 秋・2 冬・3 春）
    several("sym_seasons", "Seasons", [safe(gui_art.pixels(*art)) for art in gui_art.SEASONS])
    # MessageOptions: 通知の窓の 3 つの印（番号 0〜2）
    several("sym_messageoptions", "MessageOptions", [safe(gui_art.message_option(i)) for i in range(3)])


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else HERE
    os.makedirs(outdir, exist_ok=True)
    used = used_icons()
    build_menu(outdir, used)
    build_cursors(outdir, 16)
    build_construction(outdir)
    build_sidewalk(outdir)
    build_ground_like(outdir, "tunnel_texture", "TunnelTexture", (78, 68, 62), (46, 38, 34),
                      "トンネルの中の地面。番号は坂の imageid（本体が引くのは 0・3・…・24）")
    build_ribi_arrow(outdir)
    build_power(outdir)
    build_symbols(outdir)
    print("書き出した:", outdir)


if __name__ == "__main__":
    main()
