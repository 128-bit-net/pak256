"""#224: 仕様の川のページの画面（site/public/spec/river-screen.png）を、右側通行で撮る。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-01_river-cut-screens/shoot_page.py <検証環境> <ポート> <川の保存データ> <出力> [x,y …]
川の保存データは run224.py が書く river224.sve（先に川が無い向きの無い地図を使う）。
地図の drive_left を設定の窓で 0 に切り替え、確かめてから撮る。x,y を省くと、近くに 3 段の川がそろう合流を探して撮る。
x,y を 1 つだけ渡すと、切り出して site/public/spec/river-screen.png に書く（載せたのは 41,259）。
撮るたびに川の形は変わるので、地図を作り直したときは場所を選び直す。
"""
import glob
import os
import shutil
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
from game import ENV_DIRS, EXE, Game  # noqa: E402

env, port, sve, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], os.path.abspath(sys.argv[4])
spots = [tuple(int(v) for v in a.split(",")) for a in sys.argv[5:]]
ON = (96, 144, 184)  # 設定の窓のチェックの中心の画素

# 保存データを読むための、検証環境の写し（記録の「読み直し」の手順）
fake = out + "/_env"
os.makedirs(fake + "/save", exist_ok=True)
for name in ENV_DIRS:
    shutil.copytree(os.path.join(env, name), os.path.join(fake, name), dirs_exist_ok=True)
for path in [os.path.join(env, EXE), *glob.glob(os.path.join(env, "*.dll"))]:
    shutil.copy(path, fake)
shutil.copy(sve, fake + "/save/river224page.sve")

FIND = (
    'local s=""; local found=[]; for (local x=30; x<186; x++) for (local y=60; y<340; y++) {'
    ' local g=square_x(x,y).get_ground_tile(); local w=g.get_way(wt_water); if (w==null) continue;'
    ' local d=g.get_way_dirs(wt_water); if (d!=7 && d!=11 && d!=13 && d!=14) continue;'
    ' local near=false; foreach (p in found) if (abs(p[0]-x)+abs(p[1]-y)<12) near=true; if (near) continue;'
    ' local t={}; for (local i=-3; i<=3; i++) for (local j=-3; j<=3; j++) {'
    ' local v=square_x(x+i,y+j).get_ground_tile().get_way(wt_water); if (v!=null) t[v.get_desc().get_name()] <- 1; }'
    ' if (t.len()==3 && found.len()<8) { found.append([x,y]); s+=x+","+y+" "; } } return s'
)


def settings_window(g):
    """設定の窓を開き、(drive_left のチェックの画素, 窓の x, y) を返す。"""
    path = out + "/_settings.png"
    for attempt in range(8):
        if attempt % 3 == 0:
            g.sq("gui.close_all_windows(); gui.open_dialog_tool(27); return 1")
        time.sleep(2.5)
        box = g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) r=w.bounds.x+","+w.bounds.y+","+w.bounds.h; return r')
        if not box:
            continue
        wx, wy, wh = (int(v) for v in box.split(","))
        if wh < 600:
            continue
        g.capture(path)
        return Image.open(path).convert("RGB").getpixel((wx + 14, wy + 135)), wx, wy
    raise RuntimeError("設定の窓が読めない")


def close(g):
    g.sq("gui.close_all_windows(); return 1")  # 本体は窓を閉じたときに値を入れる
    time.sleep(1.5)


with Game(fake, "river224page", port, work=out + "/_w", simuconf_extra=["show_names = 0"]) as g:
    pixel, wx, wy = settings_window(g)
    if pixel == ON:
        g.sq(f"gui.click({wx + 14}, {wy + 135}); return 1")
        time.sleep(1.5)
    close(g)
    value = g.sq("return settings.get_drive_on_left()")
    if value != "false":
        raise SystemExit(f"右側通行に切り替わっていない: {value}")
    print("drive_on_left", value, flush=True)
    if not spots:
        found = g.sq(FIND, timeout=250)
        print("candidates", found, flush=True)
        spots = [tuple(int(v) for v in a.split(",")) for a in found.split()]
    for x, y in spots:
        z = g.sq(f"return square_x({x},{y}).get_ground_tile().z")
        g.sq(f"gui.set_zoom(3); gui.close_all_windows(); gui.jump(coord3d({x},{y},{z})); return 1")
        time.sleep(1.5)
        g.capture(f"{out}/page_{x}_{y}.png")
    if len(spots) == 1:  # ページに載せる切り出し（ツールバーと下の帯を除く。256 色）
        im = Image.open(f"{out}/page_{spots[0][0]}_{spots[0][1]}.png").convert("RGB").crop((240, 60, 1600, 870))
        im.quantize(256).save("site/public/spec/river-screen.png", optimize=True)
    if g.left_over:
        sys.exit(1)
