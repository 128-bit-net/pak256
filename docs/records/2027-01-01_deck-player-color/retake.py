"""#1709: 桁の会社の色で変わったサイトの画面（gui-screen-toolbar・gui-infra-icons・rail-fast）を撮り直す。MIT License。

リポジトリの直下で、先に tools/build.py を流してから（Pillow が要る。見出しの文字は Windows のメイリオ）:
    python -X utf8 docs/records/2027-01-01_deck-player-color/retake.py <検証環境> <ポート> <出力フォルダ>
play-depot・play-stop は ../2027-01-01_stop-lamps-screens/play.py、rail-monorail は tools/vehicle_check/monorail_run.py の elevated から
切り出す（crop.py と同じ箱）。撮った画像は開いて確かめる。
"""
import os
import sys
import time

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)
SPEC = os.path.join("site", "public", "spec")
OX, OY = 60, 100


def toolbar():
    """線路のツールバーを開いた画面（#921 の site_shot.py の toolbar と同じ）から、2 枚を切り出す。"""
    with Game(env, "flat_1024_left_3", port, drive="right", work=os.path.join(out, "_w"), simuconf_extra=["show_names = 0"]) as g:
        g.sq("gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d(100,100,0)); return 1")
        time.sleep(2.5)
        g.sq("gui.click(264, 24); return 1")
        time.sleep(1.5)
        g.capture(os.path.join(out, "toolbar.png"), keep_mark=True)
    bar = Image.open(os.path.join(out, "toolbar.png")).convert("RGB")
    font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)

    def labelled(im, label):
        cell = Image.new("RGB", (im.width, im.height + 28), (0, 0, 0))
        cell.paste(im, (0, 28))
        ImageDraw.Draw(cell).text((7, 2), label, font=font, fill=(255, 255, 255))
        return cell

    top = labelled(bar.crop((0, 0, 1152, 48)), "上のツールバー（左の部分）")
    rail = labelled(bar.crop((0, 58, 1440, 176)), "線路のツールバー")
    sheet = Image.new("RGB", (rail.width, top.height + rail.height + 6), (255, 255, 255))
    sheet.paste(top, (0, 0))
    sheet.paste(rail, (0, top.height + 6))
    sheet.save(os.path.join(out, "gui-screen-toolbar.png"), optimize=True)
    bar.crop((0, 80, 576, 128)).resize((1152, 96), Image.NEAREST).save(os.path.join(out, "gui-infra-icons.png"), optimize=True)


def fast():
    """高速の線路の地上の駅に停まる超高速の電車と、奥の高速の線路の高架（2 倍）。"""
    with Game(env, "flat_1024_left_3", port, drive="right", work=os.path.join(out, "_w2"), screensize="1600x1270",
              simuconf_extra=["show_names = 0"]) as g:
        def way(a, b, name):
            print("way", g.sq(f'return "" + command_x(tool_build_way).work(player_x(0), coord3d({a[0]},{a[1]},0), '
                              f'coord3d({b[0]},{b[1]},0), "{name}")'), flush=True)

        def wire(a, b, z):
            print("wire", g.sq(f'return "" + command_x.build_wayobj(player_x(0), coord3d({a[0]},{a[1]},{z}), coord3d({b[0]},{b[1]},{z}), '
                               'wayobj_desc_x("pak256_rail_catenary"))'), flush=True)

        way((OX, OY), (OX + 40, OY), "pak256_rail_fast")
        wire((OX, OY), (OX + 40, OY), 0)
        for x in (OX + 10, OX + 11, OX + 12, OX + 30, OX + 31, OX + 32):
            print("station", g.station(x, OY, "pak256_train_station"), flush=True)
        way((OX + 20, OY + 1), (OX + 20, OY), "pak256_rail_fast")
        print("depot", g.sq(f'return "" + command_x.build_depot(player_x(0), coord3d({OX+20},{OY+1},0), '
                            'building_desc_x("pak256_rail_depot"))'), flush=True)
        wire((OX + 20, OY + 1), (OX + 20, OY), 0)
        way((OX - 12, OY - 4), (OX + 30, OY - 4), "pak256_rail_fast_elev")
        wire((OX - 12, OY - 4), (OX + 30, OY - 4), 2)
        print(g.sq(f'''
local pl = player_x(0); local d = depot_x({OX+20}, {OY+1}, 0);
local pick = function(n) {{ foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) if (v.get_name() == n) return v; return null; }};
d.append_vehicle(pl, convoy_x(0), pick("pak256_super_express_emu_lead"));
local l = d.get_convoy_list(); local c = l[l.len() - 1];
for (local i = 0; i < 2; i++) d.append_vehicle(pl, c, pick("pak256_super_express_emu_middle"));
d.append_vehicle(pl, c, pick("pak256_super_express_emu_tail"));
c.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(coord3d({OX+11},{OY},0), 100, 0), schedule_entry_x(coord3d({OX+31},{OY},0), 0, 0)]));
d.start_convoy(pl, c); return "ok";'''), flush=True)
        g.settle(10)
        # 1 つ目の駅は満載まで待つ指定なので、着いたら停まり続ける
        for _ in range(120):
            pos = g.sq('foreach (c in world.get_convoy_list()) return c.get_pos().x + " " + c.get_speed(); return "none"').split()
            print(pos, flush=True)
            if len(pos) == 2 and OX + 9 <= int(pos[0]) <= OX + 14 and int(pos[1]) == 0:
                break
            g.settle(3)
        g.sq("debug.set_game_speed(1); return 1")
        full = os.path.join(out, "rail-fast-full.png")
        g.capture_at(full, OX + 12, OY, 0)
    # 上の道具の欄と下の状態の行を落とす
    Image.open(full).convert("RGB").crop((0, 58, 1600, 1248)).save(os.path.join(out, "rail-fast.png"), optimize=True)


if __name__ == "__main__":
    for job in (sys.argv[4:] or ["toolbar", "fast"]):
        {"toolbar": toolbar, "fast": fast}[job]()
