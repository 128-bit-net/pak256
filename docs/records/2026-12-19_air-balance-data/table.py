"""#704: 同じフォルダの結果（balance_run.py の JSON）から、飛行機・鉄道・船の収支の表を作る。使い方（リポジトリの根から）:
    python -X utf8 docs/records/2026-12-19_air-balance-data/table.py
定員は表（PAY）、距離は場面の停留所の間の升（DIST）。運んだ人数・収入・走る費用・走ったタイルは、JSON の 24 か月ぶんの合計。"""
import json, glob
PAY = {'pak256_airliner': 18, 'pak256_airliner_prop': 102, 'pak256_airliner_jet': 179, 'pak256_airliner_large': 450,
       'pak256_railcar': 52, 'pak256_railcar_trailer': 70, 'pak256_ferry': 310}
RUN = {}  # 運行費は測った値から出す
DIST = {'air': 90, 'rail': 46, 'rail1': 46, 'ship': {'(1)': 14, '(3)': 23}}  # 船は編成ごと: (1) 海の旅客船 桟橋 (49,79)-(49,93)、(3) 運河の旅客船 (75,104)-(97,104)
rows = []
for p in sorted(glob.glob('docs/records/2026-12-19_air-balance-data/*.json')):
    r = json.load(open(p, encoding='utf-8'))
    for name, ms in r['months'].items():
        veh = r['consists'][name]
        if r['scene'] == 'ship' and 'cargo' in veh[0][0]:
            continue
        tot = {k: sum(m[k] for m in ms.values()) for k in ('revenue', 'cost', 'transported', 'distance')}
        pay = sum(PAY[v] for v, _ in veh)
        price = sum(c for _, c in veh)
        d = DIST[r['scene']]
        d = d[name[:3]] if isinstance(d, dict) else d
        rev_pt = tot['revenue'] / (tot['transported'] * d)
        c_tile = -tot['cost'] / tot['distance']
        be = c_tile / (rev_pt * pay)
        profit50 = 0.5 * pay * rev_pt - c_tile
        tiles_y = tot['distance'] / 2
        pay_back = price / 100 / (profit50 * tiles_y) if profit50 > 0 else None
        rows.append((r['scene'], r['year'], ' + '.join(v.replace('pak256_', '') for v, _ in veh), pay, price / 100, round(rev_pt, 4), round(c_tile, 2),
                     round(c_tile / pay, 4), round(be * 100), round(profit50, 2), round(tiles_y), pay_back, round(r['load'][name]), tot['transported'], tot['revenue'], tot['cost']))
print('scene year consist pay price(credit) rev/pax-tile cost/tile cost/seat-tile breakeven% profit50/tile tiles/yr payback load% pax rev cost')
for x in rows: print(*x)
