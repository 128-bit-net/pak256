"""mix.py の出力（<組>_<on|off|…>_<回>.json）を、街の大きさごとの表にする（#1025）。MIT License。

  python -X utf8 tab.py <mix.py の出力のフォルダ>
"""
import collections, glob, json, os, sys
COL=[('住1','res1'),('住2','res2'),('住3','res3'),('商1','com1'),('商2','com2'),('商3','com3'),('工1','ind1'),('工2','ind2'),('工3','ind3')]
data=collections.defaultdict(dict)
for f in sorted(glob.glob(os.path.join(sys.argv[1], '*.json'))):
    s,t,r=os.path.basename(f)[:-5].split('_')
    data[(s,t)][r]=json.load(open(f))
for st in ('small','medium','large'):
    print('==',st)
    print('set tl | pop bld lvsum same% centre_low% |', ' '.join(c for c,_ in COL))
    for (s,t),runs in sorted(data.items()):
        vals=[]
        for r,d in sorted(runs.items()):
            d=d[st]; b=d['buildings']; tot=sum(b.values())
            c=d['centre']; ct=sum(c.values())
            low=c.get('res1',0)+c.get('res2',0)
            vals.append([d['pop'],tot,d['level_sum'],100*d['same']/d['pairs'],100*low/ct]+[100*b.get(k,0)/tot for _,k in COL])
        m=[sum(v)/len(v) for v in zip(*vals)]
        diff=[abs(vals[0][i]-vals[-1][i]) for i in range(len(m))]
        print(s,t,'|',' '.join(f'{x:.0f}' if x>100 else f'{x:.1f}' for x in m),'| 幅 bld',diff[1],'住1',round(diff[5],1),'住3',round(diff[7],1))
