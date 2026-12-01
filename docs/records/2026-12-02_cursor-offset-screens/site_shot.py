"""#236: サイトの gui-screen-cursor.png の 4 枚を撮り直して、切り出して並べる。MIT License。

リポジトリの直下で、先に tools/build.py を流してから（Pillow が要る）:
    python -X utf8 docs/records/2026-12-02_cursor-offset-screens/site_shot.py <検証環境> <ポート> <出力フォルダ>
撮り方は #211 の shoot.py の cursors と同じ（右側通行。4 枚は 1 回の起動で撮る）。サブメニューの中の位置は、窓の左上からの差で持つ。
出力は site/public/spec/gui-screen-cursor.png。撮った画像は開いて確かめる。
"""
import os
import sys
import time

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)
BOXES = {"drive_left": 135, "signals_on_left": 157}
ON, OFF = (96, 144, 184), (248, 248, 248)
CENTER = (896, 575)
INQUIRY, RAIL_BAR, ROAD_BAR, SPECIAL_BAR = (120, 24), (216, 24), (264, 24), (552, 24)
ROAD_ICON, MARKER_ICON, SIGNAL_ICON = (24, 46), (120, 46), (647, 142)


def cap(name):
    g.capture(os.path.join(out, name + ".png"))


def click(x, y, wait=1.5):
    g.sq(f"gui.click({x}, {y}); return 1")
    time.sleep(wait)


def close():
    g.sq("gui.close_all_windows(); return 1")
    time.sleep(1.5)


def jump(x, y):
    g.sq(f"gui.set_zoom(3); gui.jump(coord3d({x},{y},0)); return 1")
    time.sleep(2.5)


def right_hand():
    def settings():
        for attempt in range(8):
            if attempt % 3 == 0:
                g.sq("gui.close_all_windows(); gui.open_dialog_tool(27); return 1")
                time.sleep(2)
            time.sleep(1)
            box = g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y+","+w.bounds.h; return r')
            if not box:
                continue
            wx, wy, wh = (int(v) for v in box.split(","))
            if wh < 600:
                continue
            cap("setting")
            im = Image.open(os.path.join(out, "setting.png")).convert("RGB")
            if all(im.getpixel((wx + 14, wy + y)) in (ON, OFF) for y in BOXES.values()):
                return im, wx, wy
        raise RuntimeError("設定の窓が読めない")

    im, wx, wy = settings()
    for y in BOXES.values():
        if im.getpixel((wx + 14, wy + y)) == ON:
            click(wx + 14, wy + y)
    close()
    value = g.sq("return settings.get_drive_on_left()")
    print("drive_on_left", value)
    if value != "false":
        raise RuntimeError("右側通行に切り替わっていない")


def tool(bar, icon, name):
    click(*bar)
    cap("menu_" + name)
    wx, wy = (int(v) for v in g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y; return r').split(","))
    click(wx + icon[0], wy + icon[1])


def shots():
    # 問い合わせ
    close()
    jump(200, 100)
    click(*INQUIRY, wait=1)
    click(*CENTER)
    close()
    cap("cursor_inquiry")
    # 道路を引き始めた所
    jump(220, 100)
    tool(ROAD_BAR, ROAD_ICON, "road")
    click(*CENTER, wait=2)
    cap("cursor_builder")
    # 目印
    close()
    jump(230, 100)
    tool(SPECIAL_BAR, MARKER_ICON, "special")
    click(*CENTER)
    close()
    click(*INQUIRY, wait=1)
    click(300, 800)  # カーソルを目印の外へ
    close()
    jump(230, 100)
    cap("cursor_marked")
    # 信号（草の上なので、知らせの窓が出てカーソルが残る）
    close()
    jump(210, 106)
    tool(RAIL_BAR, SIGNAL_ICON, "rail")
    click(*CENTER, wait=2)
    cap("cursor_signal")


with Game(env, "flat_512_left_v64", port, work=os.path.join(out, "_w"), simuconf_extra=["show_names = 0"]) as g:
    right_hand()
    shots()
    print("done")
if g.left_over:
    sys.exit(1)

FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
GAP = 6
BOX = (746, 450, 1046, 670)
cells = []
for name, label in (("cursor_inquiry", "GeneralTools（0 番）"), ("cursor_builder", "Builder と道路の cursor="),
                    ("cursor_marked", "Marked"), ("cursor_signal", "信号の cursor=")):
    im = Image.open(os.path.join(out, name + ".png")).convert("RGB").crop(BOX)
    cell = Image.new("RGB", (im.width, im.height + 28), (0, 0, 0))
    cell.paste(im, (0, 28))
    ImageDraw.Draw(cell).text((7, 2), label, font=FONT, fill=(255, 255, 255))
    cells.append(cell)
sheet = Image.new("RGB", (sum(c.width for c in cells) + GAP * 3, cells[0].height), (255, 255, 255))
x = 0
for c in cells:
    sheet.paste(c, (x, 0))
    x += c.width + GAP
sheet.save(os.path.join("site", "public", "spec", "gui-screen-cursor.png"), optimize=True)
