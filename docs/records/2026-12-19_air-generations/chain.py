import csv,sys,math
sys.path.insert(0,'docs/records/2026-12-19_air-kappa')
import analyze as a
rows={r['name']:r for r in csv.DictReader(open('docs/records/2026-12-19_revenue-range/dist/input/values.csv',encoding='utf-8')) if r['pak']=='pak128' and r['waytype']=='air' and r['freight']=='Passagiere'}
def kap(v): return 1.74 if v<400 else 1.87 if v<700 else 2.05
def L(rc,cap,v,ym): return kap(v)*rc/100/(a.fare(v,ym)[0]*cap)
def plane(key,intro,target=0.8,pakname=None,use=None):
    if pakname:
        r=rows['SAC-'+pakname]; cap,v,rc=float(r['payload']),float(r['speed']),float(r['runningcost'])
        if use: cap,v,rc=use.get('cap',cap),use.get('speed',v),use.get('rc',rc)
    l0=L(rc,cap,v,intro*12); rc2=round(rc*target/l0) if l0>target else rc
    t100=next((ym/12 for ym in range(intro*12,2060*12) if L(rc2,cap,v,ym)>1.0),2060)
    return dict(key=key,intro=intro,cap=cap,v=v,rc0=rc,rc=rc2,t100=t100,pak=pakname)
CUR=[('small(現)',1930,dict(cap=18,speed=211,rc=55),'Junkers_Ju-52_128_set'),('prop(現)',1947,dict(cap=102,speed=507,rc=560),'Douglas_DC-6_128_set'),('jet(現)',1958,dict(cap=179,speed=880,rc=1250),'Boeing_707-120_128_set'),('large(現)',1998,dict(cap=450,speed=905,rc=1440),'Boeing_777-300_128_set')]
NEW_FULL=[('DC-3',1935,'Douglas_DC-3_128_set'),('Constellation',1942,'Lockheed_Constellation_128_set'),('Comet',1952,'De_Havilland_Comet_128_set'),('727-100',1966,'Boeing_727-100_128_set'),('DC-10',1971,'McDonnell_Douglas_DC-10_128_set'),('A300-B4',1975,'Airbus_A300-B4_128_set'),('MD-90',1993,'McDonnell_Douglas_MD-90_128_set'),('A350-900',2018,'Airbus_A350-900_128_set')]
def show(title,planes):
    print('###',title)
    print('| 機 | 手本 | 登場 | 定員 | 速さ | 運行費（手本→案） | 100% を超え始める年 |'); print('|---|---|---|---|---|---|---|')
    for p in planes: print(f"| {p['key']} | {p['pak'] or ''} | {p['intro']} | {p['cap']:.0f} | {p['v']:.0f} | {p['rc0']:.0f}→{p['rc']:.0f} | {p['t100']:.1f} |")
cur=[]
for k,i,u,pn in CUR:
    p=plane(k,i,pakname=pn,use=u); p['rc']=u['rc']; p['rc0']=u['rc']; p['t100']=next((ym/12 for ym in range(i*12,2060*12) if L(p['rc'],p['cap'],p['v'],ym)>1.0),2060); cur.append(p)
new=[plane(k,i,pakname=pn) for k,i,pn in NEW_FULL]
# last gen target 0.7 so it survives the 2021 jump
new[-1]=plane('A350-900',2018,0.68,'Airbus_A350-900_128_set')
show('現行 4 機（#731 後）',cur); show('案の新機',new)
# availability / L* by year: planes = those with intro<=y and y< t100 (retire when >100%)
allp=cur+new
print('| 年 | '+' | '.join(p['key'] for p in allp)+' |')
for y in list(range(1930,2041,5))+[1936,2020,2021]:
    cells=[]
    for p in sorted(allp,key=lambda p:p['intro']):
        pass
    best=[]
    for p in allp:
        if p['intro']<=y<p['t100']: best.append((p['key'],L(p['rc'],p['cap'],p['v'],y*12+6)))
    print(y, ', '.join(f"{k} {l*100:.0f}%" for k,l in best) or 'なし')
