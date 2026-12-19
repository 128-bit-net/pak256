"""広軌の気動車 2 形（単車）とディーゼル機関車 2 形の損益分岐の乗車率 L*（%）の表（docs/records/2026-12-19_wide-gen2.md。式は docs/balance.md の 5.1）。MIT License。
実行: python -X utf8 lstar.py
"""
import math
def vref(y):
    pts=[(1903,48),(1950,85),(2040,210)]
    for (a,b),(c,d) in zip(pts,pts[1:]):
        if a<=y<=c: return b+(d-b)*(y-a)/(c-a)
    return 48 if y<1903 else 210
def R(v,y):
    f=math.floor(100*v/vref(y))
    return 14*max(125,1000+(f-100)*18)/3000/100
def L(rc,cap,v,y): return rc/100/(R(v,y)*cap)*100
years=[1953,1960,1970,1980,1990,2000,2010,2020,2030,2040]
def row(name,rc,cap,v):
    print(f"{name:28s}"+" ".join(f"{L(rc,cap,v,y):5.0f}" for y in years))
print(" "*28+" ".join(f"{y:5d}" for y in years))
# check against record: railcar gen1 after 1930/1953/1961
print("check railcar gen1 100:", [round(L(100,52,60,y)) for y in (1930,1953,1961)], "expect 55 101 157")
for m in (1.0,0.8,0.6,0.5,0.4,0.3):
    row(f"wide railcar_2 single x{m}",263*1.25*m,70,100)
row("rc=329 (1.0 倍の実値)",329,70,100)
row("rc=165 (選んだ値)",165,70,100)
# find max multiplier so max over 1953..2040 <= 100 / 80
for lim in (100,80):
    m=1.0
    while max(L(263*1.25*m,70,100,y) for y in range(1953,2041))>lim: m-=0.001
    print("single: runningcost mult for max<=",lim,"=",round(m,3),"-> runningcost",round(263*1.25*m))
# retire-year variants: max over 1953..Y with m=0.6,1.0
for m in (1.0,0.6):
    for Y in (1975,1985,1990,2000):
        print("x",m,"to",Y,"max L*",round(max(L(263*1.25*m,70,100,y) for y in range(1953,Y+1))))
# loco 2 (+ equivalent wide coach? passenger_coach_2 values)
print("---- loco 2 + coach_2 x4 (標準軌の比で。広軌は ×1.25 で同じ比)")
for m in (1.0,0.8,0.6):
    row(f"loco2 x{m} + 4 coach(rc72,cap100,v120)",(129*m+72*4),400,120)
print("loco2 + 4 coach x1.0, max 1960..2040:", round(max(L(129+72*4,400,120,y) for y in range(1960,2041))))
for m in (1.0,0.8,0.6,0.5,0.4):
    print("railcar_2 x%.1f: first year L*>80:"%m, next((y for y in range(1953,2041) if L(263*1.25*m,70,100,y)>80),None), " >100:", next((y for y in range(1953,2041) if L(263*1.25*m,70,100,y)>100),None))
