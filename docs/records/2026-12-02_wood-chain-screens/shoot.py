"""#248: 植林地・製材所・家具工場・家具店を置いて撮り、貨物が順に動くことを読む。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-02_wood-chain-screens/shoot.py <検証環境> <ポート> <出力フォルダ> [--before-pak <変更前の pak のフォルダ>]

出力は <出力フォルダ> の PNG と、標準出力の読み取り。貨物を運ぶ車両がまだ無いので、石炭のトラックの絵で
木材・板・家具を運ぶ確かめ専用の車両を、<出力フォルダ>/testpak に組んで足す（pak にもリポジトリにも入れない）。
右側通行への切り替えは #226 の記録（2026-12-01_right-hand-screens/shoot.py）と同じ形。
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
import datgen  # noqa: E402
from game import Game  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("env")
ap.add_argument("port", type=int)
ap.add_argument("out")
ap.add_argument("--before-pak")
args = ap.parse_args()
OUT = args.out
os.makedirs(OUT, exist_ok=True)
SAVE = "flat_512_left_v64"
BOX_Y = 135  # drive_left のチェックの、設定の窓の上端からの y（x は左端から 14）
ON, OFF = (96, 144, 184), (248, 248, 248)
OY = 120
SUMMER, SNOW = 100, 300  # 区画の西の端。x が 256 以上は雪の気候
# (名前, 区画の中の原点 x, y, 一辺のタイル数, 窓を開くときに押す位置（拡大 7 で区画の x+10, OY+1 に飛んだ画面）)
FACTORIES = (
    ("pak256_forest_plantation", 0, 0, 3, (385, 295)),
    ("pak256_sawmill", 6, 1, 2, (625, 420)),
    ("pak256_furniture_factory", 12, 1, 2, (912, 570)),
    ("pak256_furniture_store", 18, 1, 2, (1200, 712)),
)


def path(name):
    return os.path.join(OUT, name + ".png")


def test_pak():
    """確かめ専用のトラック（石炭のトラックの絵で Holz・Bretter・Moebel を運ぶ）を組む。"""
    folder = os.path.join(OUT, "testpak")
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    src = os.path.join("objects", "vehicle", "road", "coal_truck")
    with open(os.path.join(src, "coal_truck.yaml"), encoding="utf-8") as f:
        base = f.read()
    shutil.copyfile(os.path.join(src, "coal_truck.png"), os.path.join(folder, "coal_truck.png"))
    for good in ("Holz", "Bretter", "Moebel"):
        table = os.path.join(folder, good + ".yaml")
        with open(table, "w", encoding="utf-8") as f:
            f.write(base.replace("name: pak256_coal_truck", f"name: test_truck_{good}")
                    .replace("freight: Kohle", f"freight: {good}"))
        with open(os.path.join(folder, good + ".dat"), "w", encoding="utf-8", newline="\n") as f:
            f.write(datgen.yaml_to_dat(table))
        os.remove(table)
    makeobj = os.environ.get("MAKEOBJ", "makeobj")
    subprocess.run([makeobj, "pak256", "test_trucks.pak", "./"], cwd=folder, check=True, capture_output=True)
    return os.path.join(folder, "test_trucks.pak")


# ---- 右側通行への切り替え ----
def open_settings(g):
    shot = path("setting")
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
        g.capture(shot)
        value = Image.open(shot).convert("RGB").getpixel((wx + 14, wy + BOX_Y))
        if value in (ON, OFF):
            return wx, wy, value == ON
    raise RuntimeError("設定の窓が読めない")


def drive_right(g):
    wx, wy, left = open_settings(g)
    if left:
        g.sq(f"gui.click({wx + 14}, {wy + BOX_Y}); return 1")
        time.sleep(1.5)
    g.sq("gui.close_all_windows(); return 1")  # 本体は窓を閉じたときに値を入れる
    time.sleep(1.5)
    value = g.sq("return settings.get_drive_on_left()")
    print("drive_on_left:", value)
    if value != "false":
        raise RuntimeError("右側通行に切り替わっていない")
    os.remove(path("setting"))


# ---- 置く・撮る ----
def at(x, y):
    return f"coord3d({x},{y},0)"


def place(g, ox):
    code = ['local pl=player_x(0); local s="";',
            f's+=command_x(tool_build_way).work(pl, {at(ox, OY + 3)}, {at(ox + 22, OY + 3)}, "ami_road_local")+" ";']
    for name, x, y, _, _ in FACTORIES:
        code.append(f's+=command_x(tool_build_factory).work(pl, {at(ox + x, OY + y)}, "0050,{name}")+" ";')
    for (_, x1, y1, _, _), (_, x2, y2, _, _) in zip(FACTORIES, FACTORIES[1:]):
        code.append(f's+=command_x(tool_link_factory).work(pl, {at(ox + x1, OY + y1)}, {at(ox + x2, OY + y2)}, "")+" ";')
    print("place:", g.sq(" ".join(code) + " return s", timeout=60))


def jump(g, x, y, zoom):
    g.sq(f"gui.close_all_windows(); gui.set_zoom({zoom}); gui.jump({at(x, y)}); return 1")
    time.sleep(1.5)


def crop(src, box, dst=None):
    Image.open(src).convert("RGB").crop(box).save(dst or src)


def join(files, dst, columns):
    """画像を columns 列に並べて 1 枚にし、元の画像は消す。"""
    images = [Image.open(f).convert("RGB") for f in files]
    w, h = max(i.width for i in images), max(i.height for i in images)
    rows = (len(images) + columns - 1) // columns
    out = Image.new("RGB", (columns * w + 8 * (columns - 1), rows * h + 8 * (rows - 1)), (255, 255, 255))
    for n, im in enumerate(images):
        out.paste(im, ((n % columns) * (w + 8), (n // columns) * (h + 8)))
    out.save(dst)
    for f in files:
        os.remove(f)


def window_box(g):
    """一番上の窓の (左, 上, 右, 下)。"""
    box = g.sq('local r=""; foreach (w in gui.get_windows()) if (w.top) '
               'r=w.bounds.x+","+w.bounds.y+","+w.bounds.w+","+w.bounds.h; return r')
    x, y, w, h = (int(v) for v in box.split(","))
    return x, y, x + w, y + h


def overview(g, ox, name):
    jump(g, ox + 10, OY + 1, 7)
    g.capture(path(name))
    crop(path(name), (180, 185, 1360, 875))


def close_ups(g, ox, name):
    files = []
    for i, (_, x, y, size, _) in enumerate(FACTORIES):
        f = path(f"{name}_{i}")
        if size == 3:
            jump(g, ox + x + 1, OY + y + 1, 3)
            g.capture(f)
            crop(f, (496, 274, 1296, 780))
        else:
            # 2x2 の足跡の中心は、原点のタイルの中心から 64px 下
            jump(g, ox + x, OY + y, 3)
            g.capture(f)
            crop(f, (496, 354, 1296, 860))
        files.append(f)
    join(files, path(name), 2)


def windows(g):
    files = []
    for i, (_, _, _, _, click) in enumerate(FACTORIES):
        jump(g, SUMMER + 10, OY + 1, 7)
        g.sq(f"gui.click({click[0]},{click[1]}); return 1")
        time.sleep(1.5)
        f = path(f"window_{i}")
        g.capture(f)
        crop(f, window_box(g))
        files.append(f)
    join(files, path("windows"), 4)
    g.sq("gui.close_all_windows(); return 1")


def windows_open(g):
    """開いている窓の (左, 上, 幅, 高さ) の並び。"""
    got = g.sq('local r=""; foreach (w in gui.get_windows()) r+=w.bounds.x+","+w.bounds.y+","+w.bounds.w+","+w.bounds.h+";"; return r')
    return [tuple(int(v) for v in item.split(",")) for item in got.split(";") if item]


def open_factory(g, x, y, number):
    """(x, y) の産業を、開いている窓に隠れない位置に出して押す。押した後に窓が number 個になったことを見る。"""
    boxes = windows_open(g)
    for shift in (0, 2, -2, 3):  # 飛ぶ先を斜めにずらすと、産業は画面の横に 256px ずつ動く
        px = 896 - shift * 256
        if not any(wx - 20 <= px <= wx + w + 20 and wy - 20 <= 575 <= wy + h + 20 for wx, wy, w, h in boxes):
            break
    else:
        raise RuntimeError(f"窓に隠れない位置が無い: {boxes}")
    g.sq(f"gui.jump({at(x + shift, y - shift)}); return 1")
    time.sleep(1.5)
    g.sq(f"gui.click({px},575); return 1")
    time.sleep(1.5)
    if len(windows_open(g)) != number:
        raise RuntimeError(f"({x},{y}) の窓が開かない: {windows_open(g)}")


def link_lines(g):
    """地図の窓に、つながりの線を出して撮る。本体は、開いている産業の窓の供給元（赤）と需要先（白）の線を引く。

    名札が線を隠さないように、この画像用の連鎖は斜めに離して置く。
    """
    spots = [(60, 200), (76, 216), (92, 232), (108, 248)]
    code = ['local pl=player_x(0); local s="";']
    for (name, _, _, _, _), (x, y) in zip(FACTORIES, spots):
        code.append(f's+=command_x(tool_build_factory).work(pl, {at(x, y)}, "0050,{name}")+" ";')
    for a, b in zip(spots, spots[1:]):
        code.append(f's+=command_x(tool_link_factory).work(pl, {at(*a)}, {at(*b)}, "")+" ";')
    print("far:", g.sq(" ".join(code) + " return s", timeout=60))
    g.settle(30)
    # 製材所の窓と家具工場の窓で、3 本の線がそろう
    g.sq("gui.set_zoom(3); gui.close_all_windows(); return 1")
    for number, (x, y) in enumerate((spots[1], spots[2]), 1):
        open_factory(g, x, y, number)
    g.sq("gui.open_dialog_tool(2); return 1")
    time.sleep(2)
    x, y, right, _ = window_box(g)
    for _ in range(4):  # 拡大の右向きの矢印。1:1 から 5:1 にする（4 つが窓に収まる）
        g.sq(f"gui.click({x + 92},{y + 67}); return 1")
        time.sleep(1)
    g.capture(path("links"))
    crop(path("links"), (x, y, right, y + 442))
    g.sq("gui.close_all_windows(); return 1")


def trucks(g):
    code = ['local pl=player_x(0); local s="";']
    for x in (1, 7, 12, 19):
        code.append(f's+=command_x(tool_build_station).work(pl, {at(SUMMER + x, OY + 3)}, "pak256_truck_stop")+" ";')
    code.append('local desc=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) '
                'if (d.get_waytype()==wt_road) { desc=d; break; }')
    code.append(f'command_x(tool_build_way).work(pl, {at(SUMMER + 10, OY + 3)}, {at(SUMMER + 10, OY + 4)}, "ami_road_local");')
    code.append(f's+=command_x.build_depot(pl, {at(SUMMER + 10, OY + 4)}, desc)+" ";')
    code.append(f'local depot=depot_x({SUMMER + 10}, {OY + 4}, 0);')
    for good, a, b in (("Holz", 1, 7), ("Bretter", 7, 12), ("Moebel", 12, 19)):
        # 積むのを待たない（停留所で待つ車両が、後ろの車両の道をふさぐ）
        code.append(f'{{ local veh=null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) '
                    f'if (v.get_name()=="test_truck_{good}") veh=v; depot.append_vehicle(pl, convoy_x(0), veh); '
                    f'local list=depot.get_convoy_list(); local cnv=list[list.len()-1]; '
                    f'cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x({at(SUMMER + a, OY + 3)},0,0), '
                    f'schedule_entry_x({at(SUMMER + b, OY + 3)},0,0)])); depot.start_convoy(pl, cnv); }}')
    print("trucks:", g.sq(" ".join(code) + " gui.close_all_windows(); return s", timeout=60))


def stocks(g):
    at_list = ",".join(f"[{SUMMER + x},{OY + y}]" for _, x, y, _, _ in FACTORIES)
    return g.sq(f'local s=""; foreach (a in [{at_list}]) {{ local f=factory_x(a[0],a[1]); s+=f.get_name()+":"; '
                'foreach (k,v in f.input) s+=" in_"+k+"="+v.get_storage()[0]; '
                'foreach (k,v in f.output) s+=" out_"+k+"="+v.get_storage()[0]; s+="; " } return s')


def run_chain(g):
    g.sq("debug.set_game_speed(16); return 1")
    for i in range(90):
        time.sleep(10)
        line = stocks(g)
        if i % 3 == 0:
            print(f"{(i + 1) * 10}s {line}", flush=True)
        store = line.split(";")[3]
        if "in_Moebel=" in store and not store.strip().endswith("in_Moebel=0"):
            print(f"家具店に着いた {(i + 1) * 10}s {line}")
            break
    else:
        raise RuntimeError("家具が家具店に着かない: " + stocks(g))
    g.sq("debug.set_game_speed(1); return 1")


def running(g):
    jump(g, SUMMER + 6, OY + 1, 3)
    g.capture(path("trucks"))
    crop(path("trucks"), (0, 60, 1600, 858))


def smoke(g):
    """製材所の煙突の上に煙が出た瞬間を撮る。煙は生産の量がたまったときだけ出るので、早送りして何枚か撮る。"""
    jump(g, SUMMER + 7, OY + 1, 3)
    box = (850, 350, 1250, 750)
    above = (60, 40, 160, 110)  # 切り抜きの中の、煙突の口の上
    base, best, best_n = None, None, -1
    g.sq("debug.set_game_speed(64); return 1")
    for _ in range(16):
        g.capture(path("smoke"))
        im = Image.open(path("smoke")).convert("RGB").crop(box)
        grey = sum(1 for r, gr, b in im.crop(above).getdata() if abs(r - gr) < 12 and abs(gr - b) < 12)
        if grey > best_n:
            best, best_n = im, grey
        if grey > 300:
            break
        time.sleep(2)
    g.sq("debug.set_game_speed(1); return 1")
    best.save(path("smoke"))
    print("煙の灰色の画素:", best_n)


def goods_window(g, name):
    g.sq("gui.click(1500,800); gui.close_all_windows(); return 1")
    time.sleep(1)
    g.dialog("list_goods")
    time.sleep(2)
    x, y, right, _ = window_box(g)
    g.capture(path(name))
    crop(path(name), (x, y, right, y + 320))


with Game(args.env, SAVE, args.port, extra_paks=[test_pak()], simuconf_extra=["show_names = 0"]) as g:
    drive_right(g)
    place(g, SUMMER)
    place(g, SNOW)
    g.settle(40)
    overview(g, SUMMER, "overview_summer")
    overview(g, SNOW, "overview_snow")
    close_ups(g, SUMMER, "closeup_summer")
    close_ups(g, SNOW, "closeup_snow")
    windows(g)
    link_lines(g)
    trucks(g)
    run_chain(g)
    running(g)
    smoke(g)
    goods_window(g, "goods_after")
    print("drive_on_left:", g.sq("return settings.get_drive_on_left()"))

if args.before_pak:
    with Game(args.env, SAVE, args.port, pak_dir=args.before_pak) as g:
        goods_window(g, "goods_before")
    join([path("goods_before"), path("goods_after")], path("goods"), 2)
shutil.rmtree(os.path.join(OUT, "testpak"))
