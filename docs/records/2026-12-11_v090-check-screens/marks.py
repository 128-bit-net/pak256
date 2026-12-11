"""道路の上に AMI の路面標示を重ねた場面（歩道は重ねられなかった）を v0.8.0 の zip で作り、今の zip で読む。MIT License。
作業ディレクトリは work/337/src。使い方: python -X utf8 ../marks.py <検証環境> <ポート> <make|load>"""
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, mode = sys.argv[1], int(sys.argv[2]), sys.argv[3]
OVER = ["ami_mark_center_yellow", "ami_mark_lane4", "ami_sidewalk", "ami_describe_red"]
DUMP = ('local r=""; foreach(y in [40,46,52,58]) { local t=tile_x(53,y,0); foreach(o in t.get_objects()) { local n=""; '
        'try { n=o.get_desc().get_name() } catch(e) {} r+=o.get_type()+":"+n+" " } r+="| " } return r')
if mode == "make":
    with Game(env, "flat_512_left_v64", port, work="work/marks_make", keep=True, drive="right", simuconf_extra=["show_names = 0"],
              pak_dir="work/a08/v070/x/pak256") as g:
        for i, w in enumerate(OVER):
            y = 40 + i * 6
            print(w, g.sq(f'local pl=player_x(0); local a=command_x(tool_build_way).work(pl, coord3d(50,{y},0), coord3d(57,{y},0), "ami_road_local"); '
                          f'local b=command_x(tool_build_way).work(pl, coord3d(50,{y},0), coord3d(57,{y},0), "{w}"); return a+" "+b'), flush=True)
        g.settle(30)
        print(g.sq(DUMP))
        g.sq("gui.jump(coord3d(54,49,0)); return 1")
        time.sleep(1)
        g.capture("work/marks_make.png")
        g.sq('world.save_game("marks"); return 1', timeout=90)
        time.sleep(8)
else:
    with Game(env, "marks", port, work="work/marks_load", keep=True, rewrite_roads=False, simuconf_extra=["show_names = 0"],
              pak_dir="work/a08/ci/x/pak256") as g:
        print(g.sq(DUMP))
        g.sq("gui.jump(coord3d(54,49,0)); return 1")
        time.sleep(1)
        g.capture("work/marks_load.png")
