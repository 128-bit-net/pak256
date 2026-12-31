"""play-depot.png・play-stop.png の場面を、前の画像から読んだ升と向きで組み直して撮る。リポジトリの直下で: python -X utf8 docs/records/2026-12-27_apartment-prewar-retake-screens/play.py <env> <port> <out>"""
import os,sys,time
sys.path.insert(0,"tools")
from game import Game
env,port,out=sys.argv[1],int(sys.argv[2]),os.path.abspath(sys.argv[3]); os.makedirs(out,exist_ok=True)
D=[("apartment",3,-1,0),("store",2,-1,0),("house_wide",3,1,0),("house_wide",1,1,0),("house_wide",3,-2,0),("shop",1,-1,0),("house_small",4,-2,0),("house_small",4,-1,0),
   ("house_small",2,1,0),("row_house",0,-1,0),("workshop",2,-2,0),("workshop",0,1,0),("office_brick",1,-2,0)]
S=[("office_brick",4,1,0),("townhall",4,-1,0),("factory",2,1,0),("apartment",2,-1,0),("apartment",6,-1,0),("factory",3,-1,0),("apartment",4,-2,1),("factory",1,-1,0),
   ("apartment",5,2,2),("row_house",3,-3,1),("row_house",6,1,6),("row_house",2,-2,0),("warehouse",1,1,0),("warehouse",3,1,0),("row_house",7,-1,0),("house_wide",3,-2,0),
   ("apartment",7,1,2),("house_wide",6,-2,3),("house_wide",4,-4,4),("warehouse",0,-1,0),("workshop",0,1,2),("house_wide",1,-2,0),("house_small",6,2,0)]
def name(g,x,y): return g.sq(f'local b=square_x({x},{y}).get_ground_tile().find_object(mo_building); return b==null?"none":b.get_desc().get_name()').strip()
def houses(g,X,Y,T):
    for n,a,b,r in T:
        e=g.sq(f'return command_x(tool_build_house).work(player_x(1),coord3d({X+a},{Y+b},0),"1{r}pak256_{n}")',player_nr=1)
        if e not in ("None","null",""): print("NG",n,a,b,e,flush=True)
def way(g,X,Y,a,b,c,d):
    print(g.sq(f'return command_x(tool_build_way).work(player_x(0),coord3d({X+a},{Y+b},0),coord3d({X+c},{Y+d},0),"pak256_road_city")'),end=" ")
with Game(env,"flat_1024_left_3",port,work=os.path.join(out,"_w"),drive="right",simuconf_extra=["show_names = 0"]) as g:
    g.sq("return command_x(tool_add_city).work(player_x(1), coord3d(300,300,0))",player_nr=1)
    g.sq("foreach (c in city_list_x()) c.set_citygrowth_enabled(false); return 1",player_nr=1)
    A=(100,100); B=(140,100)
    way(g,*A,-6,0,6,0)
    for q in ((4,0,4,1),(4,1,5,1),(5,1,5,2),(5,2,6,2),(6,2,6,3),(6,3,7,3)): way(g,*A,*q)
    X,Y=A
    print(g.sq(f'return command_x(tool_build_depot).work(player_x(0),coord3d({X+6},{Y},0),"pak256_road_depot_brick")'))
    houses(g,X,Y,D)
    X,Y=B
    for q in ((-1,0,10,0),(-1,0,-1,4),(5,-6,5,1),(4,-3,10,-3)): print(g.city_road(X+q[0],Y+q[1],X+q[2],Y+q[3]),end=" ")
    way(g,X,Y,4,2,4,7)
    houses(g,X,Y,S)
    g.station(X+6,Y,"pak256_bus_stop_wood")
    g.settle(25); g.wait_month(6,timeout=520); time.sleep(5)
    for (X,Y),T in ((A,D),(B,S)):
        for n,a,b,r in T:
            m=name(g,X+a,Y+b)
            if m!="pak256_"+n: print("違う",n,a,b,m,flush=True)
    g.sq("gui.close_all_windows(); gui.set_zoom(3); gui.click(216,24); return 1"); time.sleep(2)
    for f,(X,Y) in (("play-depot",A),("play-stop",B)):
        g.sq(f"gui.jump(coord3d({X+6},{Y},0)); return 1"); time.sleep(2)
        
        for i in range(1 if f=="play-depot" else 16): g.capture(os.path.join(out,f"{f}_{i:02d}.png")); time.sleep(4)
sys.exit(1 if g.left_over else 0)
