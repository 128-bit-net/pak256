"""サイトの air-heliport.png を撮って札を付ける（#1197）。MIT License。

    python -X utf8 docs/records/2026-12-31_heliport-compat-screens/site_shot.py <地図の置き場の環境> <ポート>

環境は OTRP v65 の exe（sim-WinGDI64-OTRPv65.exe）と地図 flat_1024_left_3 のある、ゲームの確かめの環境（docs/game-check.md）。
先に tools/build.py で pak を組む。
"""
import os
import sys
import time

sys.path.insert(0, "tools")
from PIL import Image, ImageDraw, ImageFont

from game import Game

A, B, D = (100, 100), (99, 103), (102, 100)   # 格納庫とつながる乗り場、離れた乗り場、格納庫
OUT = "site/public/spec/air-heliport.png"

SCENE = ('local pl=player_x(0); local w=command_x(tool_build_way); local rm=command_x(tool_remove_way);'
         ' local st=command_x(tool_build_station); local tw="pak256_taxiway"; local s="pak256_heliport_single";'
         ' local dd=null; foreach(q in building_desc_x.get_building_list(building_desc_x.depot)) if(q.get_name()=="pak256_hangar") dd=q;'
         f' local a=coord3d({A[0]},{A[1]},0), b=coord3d({B[0]},{B[1]},0), d=coord3d({D[0]},{D[1]},0), n=coord3d({B[0] + 1},{B[1]},0);'
         ' w.work(pl,b,n,tw); st.work(pl,b,s); rm.work(pl,n,n,""+wt_air);'
         ' w.work(pl,a,d,tw); st.work(pl,a,s); command_x.build_depot(pl,d,dd);'
         ' local plane=null; foreach(v in vehicle_desc_x.get_available_vehicles(wt_air)) if(v.get_name()=="pak256_helicopter") plane=v;'
         f' local dp=depot_x({D[0]},{D[1]},0); dp.append_vehicle(pl,convoy_x(0),plane); local l=dp.get_convoy_list(); local c=l[l.len()-1];'
         ' local sc=schedule_x(wt_air,[schedule_entry_x(b,0,0), schedule_entry_x(a,100,0)]); sc.flags=sc.flags|128;'
         ' c.change_schedule(pl,sc); dp.start_convoy(pl,c); return "ok"')
STATE = 'local c=world.get_convoy_list(); foreach(v in c) { local p=v.get_pos(); return p.x+","+p.y+","+v.get_state(); }'

LABELS = [((590, 40), "格納庫と誘導路でつないだ乗り場"), ((40, 40), "離れた行き先の乗り場（滑走路は要らない）")]


def main(env, port):
    shot = "work/heliport-site.png"
    with Game(env, "flat_1024_left_3", port, exe="sim-WinGDI64-OTRPv65.exe", simuconf_extra=["show_names = 0"]) as g:
        g.sq("debug.pause(); return 1")
        g.sq(SCENE, timeout=60)
        g.sq("debug.set_game_speed(16); gui.close_all_windows(); return 1")
        end = time.time() + 120
        while time.time() < end and g.sq(STATE) != f"{A[0]},{A[1]},7":
            time.sleep(3)
        g.sq("debug.pause(); return 1")
        g.capture_at(shot, 100, 101, zoom=3)
    im = Image.open(shot).crop((330, 340, 1470, 740)).convert("RGB")
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", 22)
    for (x, y), text in LABELS:
        d.rectangle((x - 14, y - 8, x + d.textlength(text, font) + 14, y + 34), fill="white")
        d.text((x, y), text, font=font, fill="black")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    im.save(OUT, optimize=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
