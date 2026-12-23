"""mix.py の出力（<組>_<on|off|…>_<回>.json）を、街の大きさごとの表にする（#1025）。MIT License。

  python -X utf8 tab.py <mix.py の出力のフォルダ>
"""
import collections, glob, json, os, sys
L={'house_small':('r',1),'house_wide':('r',1),'row_house':('r',2),'apartment':('r',3),'shop':('c',1),'store':('c',2),'office':('c',3),'workshop':('i',1),'warehouse':('i',2),'factory':('i',3),'townhall':('t',0)}
COL=[('住1',['house_small','house_wide']),('住2',['row_house']),('住3',['apartment']),('商1',['shop']),('商2',['store']),('商3',['office']),('工1',['workshop']),('工2',['warehouse']),('工3',['factory'])]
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
            low=sum(c.get(k,0) for k in ('house_small','house_wide','row_house'))
            vals.append([d['pop'],tot,d['level_sum'],100*d['same']/d['pairs'],100*low/ct]+[100*sum(b.get(k,0) for k in ks)/tot for _,ks in COL])
        m=[sum(v)/len(v) for v in zip(*vals)]
        diff=[abs(vals[0][i]-vals[-1][i]) for i in range(len(m))]
        print(s,t,'|',' '.join(f'{x:.0f}' if x>100 else f'{x:.1f}' for x in m),'| 幅 bld',diff[1],'住1',round(diff[5],1),'住3',round(diff[7],1))
