# #706 区画 A: 運賃の式で、#704 と #698 の実測の収入を再現する計算（走り始め = --year の年の 1 月と置き、13〜36 か月目を月ごとの基準の速さで足す）。
# 使い方: python -I A_income_check.py（docs/records/ の JSON を読む）。tab = speedbonus.tab の行、avg = 買える機の最高速さの平均（飛行機。OTRP の air_wt）。
import json,sys,glob
import os
base=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'')  # docs/records/
TAB={'track':[(1903,48),(1950,85),(2040,210)],'air':[(1925,150),(1942,220),(1966,400),(1978,600),(2020,670),(2021,790)]}
AIR=[('pak256_airliner',211,1930,1957),('pak256_airliner_prop',507,1947,1965),('pak256_airliner_jet',880,1958,9999),('pak256_airliner_large',905,1998,9999)]
def ref_tab(wt,my):
    b=[(y*12,s) for y,s in TAB[wt]]
    i=0
    while i<len(b) and my>=b[i][0]: i+=1
    if i==len(b): return b[-1][1]
    if i==0: return b[0][1]
    return (b[i][1]-b[i-1][1])*(my-b[i-1][0])//(b[i][0]-b[i-1][0])+b[i-1][1]
def ref_air_avg(my):
    v=[s for n,s,a,r in AIR if a*12<=my<r*12]
    return sum(v)//len(v)
def fac(kmh,ref,sb=18,val=14):
    k=100*kmh//ref-100
    return val*max(125,1000+k*sb)
def pred(path,kmh,wt,d,mode):
    r=json.load(open(path,encoding='utf-8'))
    Y=r['year']
    out=[]
    for name,ms in r['months'].items():
        rev=0;pax=0;prv=0
        for m,v in ms.items():
            my=Y*12+int(m)  # 走り始め = Y年1月と仮定
            ref=ref_tab(wt,my) if mode=='tab' else ref_air_avg(my)
            prv+=fac(kmh,ref)*d*v['transported']/3000/100
            rev+=v['revenue'];pax+=v['transported']
        out.append((name,pax,rev,round(prv),round(rev/pax/d,4),round(prv/pax/d,4)))
    return out
for f,kmh,wt,d in [('2026-12-19_air-balance-data/air_airliner.json',211,'air',90),('2026-12-19_air-balance-data/air_airliner_prop.json',507,'air',90),('2026-12-19_air-balance-data/air_airliner_jet.json',880,'air',90),('2026-12-19_air-balance-data/air_airliner_large.json',905,'air',90)]:
    for mode in ('tab','avg'):
        print(f.split('/')[-1],mode,pred(base+f,kmh,wt,d,mode))
for f,kmh in [('2026-12-19_air-balance-data/rail_1930.json',60),('2026-12-19_air-balance-data/rail1_1930.json',60),('2026-12-19_air-balance-data/rail_1958.json',60),('2026-12-19_air-balance-data/rail_1998.json',60),('2026-12-19_diesel-loco-gen2-carry/new_1960.json',115),('2026-12-19_diesel-loco-gen2-carry/old_1960.json',90)]:
    for d in (46,48):
        print(f.split('/')[-1],d,pred(base+f,kmh,'track',d,'tab'))
