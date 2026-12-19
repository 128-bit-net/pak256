# #706 区画 C: 飛行機の 1 往復の時間と走るタイルの見積もり（モデル。幾何は仮定）。
# 場面は #704 の air（tools/vehicle_check/air.nut、滑走路 19 タイル、停留所の間 90 升）。
# 使い方: python -I C_stops_air.py（同じフォルダの C_stops_accel.py を使う）
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from C_stops_accel import res_power, kmh2sp, TICKS_MONTH, YARDS_TILE
PLANES = {  # 名前: (最高速さ km/h, 出力 kW, gear, 重さ t, 定員, 実測の走ったタイル/月, 実測の積載率 %)
 'airliner': (211,1599,50,7,18,615.5,38.2),
 'prop': (507,6800,65,25,102,939.0,6.7),
 'jet': (880,10500,70,56,179,1094.9,6.2),
 'large': (905,30200,80,161,450,1125.8,2.9)}
R=19  # 滑走路のタイル数（LEN 18 → x..x+18）
def takeoff_roll(top,P,W):
    """departing: 摩擦 120/(1+2k)（vehicle/simvehicle.cc 7728 行）。top/3 を超えたら flying（摩擦 0）。"""
    v=0;pos=0;t=0;prev=0;dt=16;lift=None
    while pos < R*YARDS_TILE:
        k=pos//YARDS_TILE
        fr = 0 if lift is not None else max(1,120//(1+2*k))
        rp=res_power(v,P,fr*W,W)
        dv=(rp*dt*1000)//W+prev; prev=dv&0xFFF
        v=min(kmh2sp(top), v+(dv>>12)); pos+=v*dt; t+=dt
        if lift is None and v>kmh2sp(top)//3: lift=pos/YARDS_TILE
    return t, lift
for n,(top,pw,gear,wt,pay,meas,load) in PLANES.items():
    alt=min(30,max(5,top//33)); ld=alt-2                       # calc_altitude_level（7945〜7956 行）
    P=pw*((gear*64)//100); W=wt*1000+round(pay*load/100)*85
    taxi_v=min(60,top//4)                                      # 7839 行
    rt_tiles = 313 + 2*ld + 2*(ld//3)   # 仮定: 往路 137 + 復路 176 + 2ld + 2(ld/3)（メモの 2.3）
    taxi_tiles=56; app_tiles=2*(R+ld); roll_tiles=2*R
    fly_tiles=rt_tiles-taxi_tiles-app_tiles-roll_tiles
    tpm=lambda kmh: 6.4*kmh             # 1 か月に走るタイル（bits_per_month 19）
    t_taxi=taxi_tiles/tpm(taxi_v); t_app=app_tiles/tpm(top/3)
    tr,lift=takeoff_roll(top,P,W); t_roll=2*tr/TICKS_MONTH
    t_fly=fly_tiles/tpm(top); t_stop=2*2000/TICKS_MONTH
    T=t_taxi+t_app+t_roll+t_fly+t_stop
    print(f"{n}: ld={ld} rt_tiles={rt_tiles} flown/paid={rt_tiles/180:.2f} T={T:.3f}mo (taxi {t_taxi:.3f} app {t_app:.3f} roll {t_roll:.3f} lift@{lift:.1f}tile fly {t_fly:.3f} stop {t_stop:.4f}) pred tiles/mo={rt_tiles/T:.0f} meas={meas}")
