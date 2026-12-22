"""#921: サイトの gui-screen-toolbar.png と gui-screen-cursor.png を撮り直す。MIT License。

リポジトリの直下で、先に tools/build.py を流してから（Pillow が要る）:
    python -X utf8 docs/records/2026-12-22_icon-check/site_shot.py <検証環境> <ポート> <出力フォルダ>
撮り方は #236 の site_shot.py と同じ形で、地図だけ flat_1024_left_3 にした。
出力は site/public/spec/ の 2 枚。撮った画像は開いて確かめる。
"""
import os
import sys
import time

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)
CENTER = (800, 450)
INQUIRY, RAIL_BAR, ROAD_BAR, SPECIAL_BAR = (120, 24), (216, 24), (264, 24), (600, 24)
ROAD_ITEM, MARKER_ITEM, SIGNAL_ITEM = 0, 2, 6


def cap(name):
    g.capture(os.path.join(out, name + ".png"), keep_mark=True)


def click(x, y, wait=1.5):
    g.sq(f"gui.click({x}, {y}); return 1")
    time.sleep(wait)


def close():
    g.sq("gui.close_all_windows(); return 1")
    time.sleep(1.5)


def jump(x, y):
    g.sq(f"gui.set_zoom(3); gui.jump(coord3d({x},{y},0)); return 1")
    time.sleep(2.5)


def tool(bar, item):
    click(*bar)
    click(24 + 48 * item, 103)


def shots():
    # ツールバー（線路の段を開いた所）
    close()
    jump(100, 100)
    click(*RAIL_BAR)
    cap("toolbar")
    close()
    # 問い合わせ
    jump(100, 200)
    click(*INQUIRY, wait=1)
    click(*CENTER)
    close()
    cap("cursor_inquiry")
    # 道路を引き始めた所
    jump(120, 200)
    tool(ROAD_BAR, ROAD_ITEM)
    click(*CENTER, wait=2)
    cap("cursor_builder")
    # 目印
    close()
    jump(130, 200)
    tool(SPECIAL_BAR, MARKER_ITEM)
    click(*CENTER)
    close()
    click(*INQUIRY, wait=1)
    click(300, 800)  # カーソルを目印の外へ
    close()
    jump(130, 200)
    cap("cursor_marked")
    # 信号（草の上なので、知らせの窓が出てカーソルが残る）
    close()
    jump(150, 200)
    tool(RAIL_BAR, SIGNAL_ITEM)
    click(*CENTER, wait=2)
    cap("cursor_signal")


with Game(env, "flat_1024_left_3", port, drive="right", work=os.path.join(out, "_w"),
          simuconf_extra=["show_names = 0"]) as g:
    shots()
    print("done")
if g.left_over:
    sys.exit(1)

FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
SPEC = os.path.join("site", "public", "spec")


def labelled(im, label, width=None):
    cell = Image.new("RGB", (width or im.width, im.height + 28), (0, 0, 0))
    cell.paste(im, (0, 28))
    ImageDraw.Draw(cell).text((7, 2), label, font=FONT, fill=(255, 255, 255))
    return cell


bar = Image.open(os.path.join(out, "toolbar.png")).convert("RGB")
top = labelled(bar.crop((0, 0, 1152, 48)), "上のツールバー（左の部分）", 1296)
rail = labelled(bar.crop((0, 58, 1296, 128)), "線路のツールバー（青灰色の地は、pak256 の信号と駅の 192px のアイコン）")
sheet = Image.new("RGB", (1296, top.height + rail.height + 6), (255, 255, 255))
sheet.paste(top, (0, 0))
sheet.paste(rail, (0, top.height + 6))
sheet.save(os.path.join(SPEC, "gui-screen-toolbar.png"), optimize=True)

cells = [labelled(Image.open(os.path.join(out, name + ".png")).convert("RGB").crop((746, 348, 1046, 568)), label)
         for name, label in (("cursor_inquiry", "GeneralTools（問い合わせ）"), ("cursor_builder", "Builder と道路の cursor="),
                             ("cursor_marked", "Marked"), ("cursor_signal", "信号の cursor="))]
sheet = Image.new("RGB", (sum(c.width for c in cells) + 18, cells[0].height), (255, 255, 255))
for i, c in enumerate(cells):
    sheet.paste(c, (i * 306, 0))
sheet.save(os.path.join(SPEC, "gui-screen-cursor.png"), optimize=True)
