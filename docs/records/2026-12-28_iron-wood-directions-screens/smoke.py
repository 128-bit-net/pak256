"""製鉄所の煙を 4 向きで撮る台本（#1431）。MIT License。
煙は生産が進むときにだけ出るので、撮る間だけ steel_mill.yaml の inputgood・inputcapacity・inputsupplier・inputfactor の 4 行を消して
tools/build.py を流し、撮った後で yaml を戻して組み直す。鋼材はトラックで建材店へ運び出す（在庫が満杯だと止まる）。
    python -X utf8 docs/records/2026-12-28_iron-wood-directions-screens/smoke.py <検証環境> <ポート> <出力フォルダ>
出力は smoke-turn-<地図を回した数>.png。60 コマを明るい方で重ねた絵（煙の通り道が写る）で、左上・右上・左下・右下が置いた向き 0〜3。
"""
import os, sys, time
from PIL import Image, ImageChops
sys.path.insert(0, os.path.abspath("tools"))
import game  # noqa: E402
env, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
def at(x, y): return f"coord3d({x},{y},0)"
with game.Game(env, "flat_1024_left_3", port, simuconf_extra=["show_names = 0"]) as g:
    g.sq("return command_x(tool_add_city).work(player_x(1), coord3d(200,200,0))", player_nr=1)
    for col in range(4):
        x = 40 + col * 14
        code = ['local pl=player_x(0); local s="";',
                f's+=command_x(tool_build_factory).work(pl, {at(x,60)}, "0{col}2000,pak256_steel_mill")+" ";',
                f's+=command_x(tool_build_factory).work(pl, {at(x,72)}, "002000,pak256_builders_yard")+" ";',
                f's+=command_x(tool_link_factory).work(pl, {at(x,60)}, {at(x,72)}, "")+" ";',
                f's+=command_x(tool_build_way).work(pl, {at(x,64)}, {at(x,71)}, "pak256_road_city")+" ";',
                f'command_x(tool_build_way).work(pl, {at(x,67)}, {at(x+1,67)}, "pak256_road_city");',
                f's+=command_x(tool_build_station).work(pl, {at(x,64)}, "pak256_truck_stop")+" ";',
                f's+=command_x(tool_build_station).work(pl, {at(x,71)}, "pak256_truck_stop")+" ";',
                'local desc=null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name()=="pak256_road_depot") desc=d;',
                f's+=command_x.build_depot(pl, {at(x+1,67)}, desc)+" ";',
                f'local depot=depot_x({x+1}, 67, 0);',
                'local veh=null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) if (v.get_name()=="pak256_steel_truck") veh=v;',
                'for (local i=0;i<3;i++) { depot.append_vehicle(pl, convoy_x(0), veh); local l=depot.get_convoy_list(); local c=l[l.len()-1];',
                f'c.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x({at(x,64)},0,0), schedule_entry_x({at(x,71)},0,0)])); depot.start_convoy(pl, c); }}',
                'return s']
        print(g.sq(" ".join(code), timeout=90))
    g.settle(10)
    g.sq("debug.set_game_speed(4); return 1")
    time.sleep(30)
    full = os.path.join(out, "full-smoke.png")
    for turn in range(4):                    # 地図を 90 度ずつ回す
        cells = []
        for col in range(4):
            x = 40 + col * 14
            g.jump(x + 2, 62, 3)
            cx, cy = g.jump(x + 2, 62, 3)
            trail = None
            for _ in range(60):
                time.sleep(0.4)
                g.capture(full)
                with Image.open(full) as img:
                    c = img.convert("RGB").crop((cx - 500, cy - 560, cx + 500, cy + 250))
                trail = c if trail is None else ImageChops.lighter(trail, c)
            print("turn", turn, "col", col, g.sq(f'local f=factory_x({x},60); local s=""; foreach (k,v in f.output) s+=" out="+v.get_storage()[0]; return s'))
            cells.append(trail.crop((0, 43, 1000, 810)))
        page = Image.new("RGB", (2006, 1540), (255, 255, 255))
        for i, c in enumerate(cells):
            page.paste(c, (1006 * (i % 2), 773 * (i // 2)))
        page.save(os.path.join(out, f"smoke-turn-{turn}.png"))
        g.sq("return gui.click(1511, 24)")   # 地図を 90 度回すボタン（1600×900 の画面）
        time.sleep(3)
    os.remove(full)
