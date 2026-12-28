"""前の版の保存データを今の pak で読んで比べ、地図を回して撮る台本（#1431）。MIT License。

リポジトリの直下で、先に tools/build.py を流し、前の版（main）の pak を別の worktree で組んでから:
    python -X utf8 docs/records/2026-12-28_iron-wood-directions-screens/compat.py <検証環境> <ポート> <出力フォルダ> <前の版の build/pak>
前の版の pak で 8 件を建てて保存し、同じ保存データを前の版と今の pak で読んで、名前・在庫・上限と画面の画素を比べる。
続けて今の pak で 4 向きを建て、地図を 90 度ずつ回して撮る（rot-<回した数>.png は行 = 産業、列 = 置いた向き）。
"""
import os
import shutil
import sys
import time

from PIL import Image, ImageChops

sys.path.insert(0, os.path.abspath("tools"))
import game  # noqa: E402

env, port, out, old_pak = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
os.makedirs(out, exist_ok=True)
OBJECTS = ("steel_mill", "iron_mine", "builders_yard", "builders_yard_1880", "forest_plantation", "furniture_factory",
           "furniture_store", "furniture_store_1900")
WIDTHS = (4, 3, 2, 2, 3, 2, 2, 2)     # 一辺のタイル
SAVE = "issue1431_old"
FULL = os.path.join(out, "full-compat.png")
STATE = ('local f=factory_x({x},{y}); if(f==null) return "none"; local s=f.get_raw_name(); '
         'foreach (k,v in f.input) s+=" in_"+k+"="+v.get_storage()[0]+"/"+v.max_storage; '
         'foreach (k,v in f.output) s+=" out_"+k+"="+v.get_storage()[0]+"/"+v.max_storage; return s')


def pos(row, col=0):
    return 40 + col * 8, 60 + row * 8


def build(g, cols):
    g.sq("return command_x(tool_add_city).work(player_x(1), coord3d(200,200,0))", player_nr=1)
    for row, name in enumerate(OBJECTS):
        for col in range(cols):
            x, y = pos(row, col)
            r = g.sq(f'return command_x(tool_build_factory).work(player_x(0), coord3d({x},{y},0), "0{col}200,pak256_{name}")')
            if r not in ("", "null", "OK"):
                print("build", name, col, r)


def cell(g, x, y, w, box=(1000, 800)):
    cx, cy = g.capture_at(FULL, x + w // 2, y + w // 2, 3)
    with Image.open(FULL) as img:
        return img.convert("RGB").crop((cx - box[0] // 2, cy - 560, cx + box[0] // 2, cy - 560 + box[1]))


def look(pak):
    """保存データを pak で読み、8 件の状態と画面を返す（読んですぐ止めて、動く前の値を読む）"""
    with game.Game(env, SAVE, port, pak_dir=pak, simuconf_extra=["show_names = 0"]) as g:
        g.sq("debug.pause(); return 1")
        states = [g.sq(STATE.format(x=pos(r)[0], y=pos(r)[1])) for r in range(len(OBJECTS))]
        images = [cell(g, *pos(r), WIDTHS[r]) for r in range(len(OBJECTS))]
    return states, images


with game.Game(env, "flat_1024_left_3", port, pak_dir=old_pak, simuconf_extra=["show_names = 0"]) as g:
    build(g, 1)
    g.settle(20)
    g.sq(f'return world.save_game("{SAVE}")', timeout=300)
    shutil.copyfile(os.path.join(g.work, "save", SAVE + ".sve"), os.path.join(env, "save", SAVE + ".sve"))
try:
    old, new = look(old_pak), look(None)
finally:
    os.remove(os.path.join(env, "save", SAVE + ".sve"))
for r, name in enumerate(OBJECTS):
    diff = ImageChops.difference(old[1][r], new[1][r]).convert("L").point(lambda v: 255 if v > 8 else 0)
    n = diff.histogram()[255]
    print("compat", name, "state", "same" if old[0][r] == new[0][r] else "DIFF", new[0][r], "| old", old[0][r],
          "| pixels>8", n, "bbox", diff.getbbox())
    old[1][r].save(os.path.join(out, f"compat-{name}-old.png"))
    new[1][r].save(os.path.join(out, f"compat-{name}-new.png"))

with game.Game(env, "flat_1024_left_3", port, simuconf_extra=["show_names = 0"]) as g:
    build(g, 4)
    g.settle(20)
    for turn in range(4):
        sheet = Image.new("RGB", (1000 * 4, 800 * len(OBJECTS)), (255, 255, 255))
        for row, name in enumerate(OBJECTS):
            for col in range(4):
                state = g.sq(STATE.format(x=pos(row, col)[0], y=pos(row, col)[1]))
                if not state.startswith("pak256_" + name):
                    print("turn", turn, name, col, "->", state)
                sheet.paste(cell(g, *pos(row, col), WIDTHS[row]), (1000 * col, 800 * row))
        sheet.resize((1600, 320 * len(OBJECTS)), Image.LANCZOS).save(os.path.join(out, f"rot-{turn}.png"))
        print("turn", turn, "done")
        g.sq("return gui.click(1511, 24)")    # 地図を 90 度回すボタン（1600×900 の画面）。台本の座標は変わらない
        time.sleep(3)
os.remove(FULL)
