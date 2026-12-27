"""building-town・building-winter・station-tram・road-citycars の場面を、前の画像から読んだ升と向きで組み直して撮る。リポジトリの直下で: python -X utf8 docs/records/2026-12-27_apartment-prewar-retake-screens/scenes.py <env> <port> <out> town|winter|tram|cars"""
import os,sys,time
sys.path.insert(0,"tools"); sys.path.insert(0,"tools/vehicle_check")
from game import Game
env,port,out,what=sys.argv[1],int(sys.argv[2]),os.path.abspath(sys.argv[3]),sys.argv[4]; os.makedirs(out,exist_ok=True)
T=[("townhall",0,0,0),("house_small",1,1,0),("house_wide",3,1,0),("row_house",5,1,0),("apartment",7,1,0),("shop",5,3,0),("store",7,3,0),("office",1,5,0),("workshop",3,5,0),
   ("warehouse",5,5,0),("factory",7,5,0),("office_campanile",3,3,3),("apartment_gable",1,2,3),("apartment",1,4,6),("apartment_tile",0,6,2),("apartment",-1,4,1),("apartment_gable",-1,3,1),("apartment_tile",-1,2,1)]
W=[("apartment",6,-4,0),("office",9,-2,0),("house_bungalow",4,-4,0),("house_wide",2,-4,0),("house_small",0,-4,0),("shop",8,-4,0)]
def name(g,x,y): return g.sq(f'local b=square_x({x},{y}).get_ground_tile().find_object(mo_building); return b==null?"none":b.get_desc().get_name()').strip()
def put(g,n,x,y,r,z=0):
    e=g.sq(f'return command_x(tool_build_house).work(player_x(1),coord3d({x},{y},{z}),"1{r}pak256_{n}")',player_nr=1)
    if e not in ("None","null",""): print("NG",n,x,y,e,flush=True)
def run(g,c,p=0):
    r=g.sq(c,player_nr=p); print(r) if r not in ("None","null","","1") else None
def check(g,X,Y,L):
    for n,a,b,r in L:
        m=name(g,X+a,Y+b)
        if m!="pak256_"+n: print("違う",n,a,b,m,flush=True)
with Game(env,"flat_1024_left_3",port,work=os.path.join(out,"_w"),drive="right",screensize="1600x1100" if what=="town" else "1600x900",simuconf_extra=["show_names = 0"]) as g:
    run(g,"return command_x(tool_add_city).work(player_x(1), coord3d(300,300,0))",1)
    run(g,"foreach (c in city_list_x()) c.set_citygrowth_enabled(false); return 1",1)
    def view(x,y,z=0,zoom=3): run(g,f"gui.close_all_windows(); gui.set_zoom({zoom}); gui.jump(coord3d({x},{y},{z})); return 1"); time.sleep(2)
    if what=="town":
        X,Y=60,140
        for q in ((0,1,0,5),(0,3,2,3)): run(g,f'return command_x(tool_build_cityroad).work(player_x(1),coord3d({X+q[0]},{Y+q[1]},0),coord3d({X+q[2]},{Y+q[3]},0),"")',1)
        for n,a,b,r in T: put(g,n,X+a,Y+b,r)
        g.settle(25); g.wait_month(6,timeout=520); time.sleep(5); check(g,X,Y,T)
        view(X+3,Y+3,zoom=4)
        for i in range(10): g.capture(os.path.join(out,f"town_{i:02d}.png")); time.sleep(4)
    elif what=="winter":
        X,Y,z=620,140,8
        for b in (0,-3): run(g,f'return command_x(tool_build_way).work(player_x(0),coord3d({X-8},{Y+b},{z}),coord3d({X+16},{Y+b},{z}),"pak256_road_city")')
        run(g,f'return command_x(tool_build_way).work(player_x(0),coord3d({X-4},{Y-6},{z}),coord3d({X+16},{Y-6},{z}),"pak256_rail")')
        for a in (6,7): g.station(X+a,Y-6,"pak256_train_station",z=z)
        g.station(X+4,Y-3,"pak256_bus_stop",z=z)
        for n,a,b,r in W+[("department_store_corner",0,-2,0),("office_tower_white",3,-2,0),("hq_1",6,-2,0)]: put(g,n,X+a,Y+b,r,z)
        # 製材所
        r=g.sq(f'return command_x(tool_build_factory).work(player_x(1),coord3d({X+1},{Y+3},{z}),"1050,pak256_sawmill")',player_nr=1); print("sawmill",r)
        g.settle(25); g.wait_month(1,timeout=520); time.sleep(5); check(g,X,Y,W)
        view(X+5,Y-1,z)
        for i in range(16): g.capture(os.path.join(out,f"winter_{i:02d}.png")); time.sleep(4)
    elif what=="cars":
        X,Y=100,200
        C=[("apartment_tile",1,1,3),("apartment_gable",1,0,6),("apartment_tile",0,-2,0),("apartment",2,-2,4),("apartment",2,0,5),("apartment_tile",-1,0,5),("house_small",2,1,1),("row_house",1,2,3),
           ("apartment_gable",-1,-2,7),("house_flat_roof",4,0,6),("house_dormer",2,2,1),("house_solar",1,-2,0),("row_house",4,1,3)]
        for q in ((-6,-1,12,-1),(0,-1,0,9),(3,-9,3,9),(-6,-1,-6,9),(-6,9,12,9),(12,-9,12,9),(3,-9,12,-9)): run(g,f'return command_x(tool_build_cityroad).work(player_x(1),coord3d({X+q[0]},{Y+q[1]},0),coord3d({X+q[2]},{Y+q[3]},0),"")',1)
        for n,a,b,r in C: put(g,n,X+a,Y+b,r)
        g.settle(25); g.wait_month(6,timeout=520); time.sleep(3); check(g,X,Y,C)
        view(X+3,Y-1)
        cars=("pak256_citycar_small","pak256_citycar_sedan","pak256_citycar_large"); k=0
        for i in range(40):
            if i%4==0:
                for a,b in ((-2,-1),(3,3),(7,-1),(3,-5),(0,4)):
                    run(g,f'command_x(tool_add_citycar).work(player_x(1),coord3d({X+a},{Y+b},0),"{cars[k%3]}"); return 1',1); k+=1
            time.sleep(1.2); g.capture(os.path.join(out,f"c_{i:02d}.png"))
    else:
        head='OX <- 60; OY <- 60; CARS <- 1; CATENARY <- 1; CAR <- "pak256_tram";\n'
        print(g.sq(head+open("tools/vehicle_check/tram.nut",encoding="utf-8").read(),timeout=90)[-60:])
        put(g,"apartment",98,70,0)
        g.settle(25); g.wait_month(6,timeout=520); time.sleep(3)
        view(96,69); n=0; t=time.time()
        while n<4 and time.time()-t<500:
            p=g.sq('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s=p.x+" "+p.y+" "+c.get_speed(); } return s').split()
            if p[0]=="96" and p[1] in("69","70"):
                g.capture(os.path.join(out,f"own_{n}.png")); print(n,p,flush=True); n+=1
            time.sleep(.3)
sys.exit(1 if g.left_over else 0)
