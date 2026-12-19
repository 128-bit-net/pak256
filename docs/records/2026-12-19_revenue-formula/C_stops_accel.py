# #706 区画 C の計算の写し。OTRP f201998 の simconvoi.cc の calc_acceleration（1106〜1294 行）・
# res_power（1092〜1096 行）・calc_max_speed（1301〜1338 行）を Python に移した近似（delta_t を小さく刻む）。
# 使い方: python -I C_stops_accel.py
def kmh2sp(k): return (k*64)//5            # simunits.h 124 行
def sp2kmh(s): return (s*5+31)>>6          # simunits.h 118 行
def res_power(v,P,fw,W): return P - ((v*((fw*v)//3125+1))//2048 + (W*64)//1000)
def calc_max_speed(P,W,lim):
    if res_power(lim,P,W,W)>=0: return lim
    lo,hi=1,lim
    while hi-lo>kmh2sp(1)//2:
        m=(lo+hi)//2
        if res_power(m,P,W,W)>0: lo=m
        else: hi=m
    return lo
TICKS_MONTH=1<<19; YARDS_TILE=1<<20        # bits_per_month 19。1 タイル = 256 歩 × 4096
def accel(P,W,fric_fn,soll_kmh,dt=16,maxticks=10**7,tiles_limit=None):
    """0 から soll まで加速。fric_fn(タイル番号)->摩擦の係数。戻り: (ticks, タイル, 速さ)"""
    v=0;pos=0;t=0;prev=0;soll=kmh2sp(soll_kmh)
    while t<maxticks:
        tile=pos//YARDS_TILE
        fw=fric_fn(tile)*W
        rp=res_power(v, 0 if v>soll else P, fw, W)
        dv=(rp*dt*1000)//W + prev
        prev=dv & 0xFFF
        v=max(soll>>4, v+(dv>>12))
        if v>soll: v=soll if v<=soll+24 else max(soll, v-24)
        pos+=v*dt; t+=dt
        if v>=soll or (tiles_limit and pos>=tiles_limit*YARDS_TILE): break
    return t,pos/YARDS_TILE,sp2kmh(v)
def peak(P,W,soll_kmh,dt,n=20000):
    """1 歩（delta_t）ごとに calc_acceleration を回したときの最高の速さ（行き過ぎの確かめ。1269〜1280 行の抑え方）"""
    v=0;prev=0;soll=kmh2sp(soll_kmh);pk=0
    for _ in range(n):
        rp=res_power(v, 0 if v>soll else P, W, W)
        dv=(rp*dt*1000)//W+prev; prev=dv&0xFFF
        v=max(soll>>4, v+(dv>>12))
        if v>soll:
            if v>soll+24:
                v-=24
                if v>soll+kmh2sp(20): v=soll+kmh2sp(20)
            else: v=soll
        pk=max(pk,v)
    return pk*80/1024
if __name__=="__main__":
    pax=85  # Passagiere の weight_per_unit（kg）
    P=1195*((100*64)//100); W=101000+2*24000+88*pax     # ディーゼル機関車 2 形 + 客車 2 両（満員）
    print("loco2+2coach max_speed kmh", sp2kmh(calc_max_speed(P,W,kmh2sp(115))), "limit300", sp2kmh(calc_max_speed(P,W,kmh2sp(300))))
    t,d,v=accel(P,W,lambda i:1,115); print("loco2+2coach 0->115 ticks",t,"tiles",round(d,1),"month",round(t/TICKS_MONTH,4))
    P0=1000*64; W0=89000+48000+88*pax                    # ディーゼル機関車 + 客車 2 両
    print("loco1+2coach max", sp2kmh(calc_max_speed(P0,W0,kmh2sp(90))), sp2kmh(calc_max_speed(P0,W0,kmh2sp(300))))
    t,d,v=accel(P0,W0,lambda i:1,90); print("loco1+2coach 0->90 ticks",t,"tiles",round(d,1))
    Pr=181*((110*64)//100); Wr=23000*2+122*pax           # 気動車 + 付随車
    print("railcar+trailer max", sp2kmh(calc_max_speed(Pr,Wr,kmh2sp(60))), sp2kmh(calc_max_speed(Pr,Wr,kmh2sp(300))))
    t,d,v=accel(Pr,Wr,lambda i:1,60); print("railcar+trailer 0->60 ticks",t,"tiles",round(d,1))
    for n in (5,8,10,15,20):                             # ディーゼル機関車 + 石炭の貨車 n 両（満載 20t）
        Wc=89000+n*(13000+20000)
        print("loco1+coal x%d"%n, "max", sp2kmh(calc_max_speed(P0,Wc,kmh2sp(50))), "uncapped", sp2kmh(calc_max_speed(P0,Wc,kmh2sp(300))))
    for name,Pp,Wp,s in (('new',1195*64,101000+48000+20*85,115),('old',1000*64,89000+48000+20*85,90)):
        print("overshoot",name,[(dt, round(peak(Pp,Wp,s,dt),1)) for dt in (16,500,1000,2000,3000,5000)])
