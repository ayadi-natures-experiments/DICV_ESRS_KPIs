"""Refresh DICV_ESRS_datapoints_filled.csv from the engine output. Usage: python3 -I rebuild_filled.py filled.csv out_dir"""
import csv, sys
f, out = sys.argv[1:3]
RANK = {'Direct': 5, 'Derived': 5, 'Partial': 4, 'Input': 3, 'Evidence': 2}
rd = lambda n: list(csv.DictReader(open(f'{out}/{n}', encoding='utf-8-sig')))
cov = {r['efrag_id']: r for r in rd('04_esrs_datapoint_coverage.csv')}
best = {}
for r in rd('02_metric_to_esrs.csv'):
    cur = best.get(r['efrag_id'])
    hasv = any(r[k] for k in r if k.startswith('value_'))
    key = (RANK.get(r['fit'], 0), hasv)
    if cur is None or key > cur[0]: best[r['efrag_id']] = (key, r)
rows = list(csv.DictReader(open(f, encoding='utf-8-sig')))
cols = list(rows[0].keys())
for r in rows:
    c = cov[r['efrag_id']]
    r['dicv_status'] = c['dicv_status']; r['dicv_source'] = c['dicv_source']; r['note'] = c['note'] or r['note']
    b = best.get(r['efrag_id'])
    for k in cols:
        if k.startswith('value_'): r[k] = ''
    if b:
        b = b[1]
        r['fit'] = b['fit']; r['unit'] = b['unit']; r['boundary'] = b['boundary']
        for k in cols:
            if k.startswith('value_'): r[k] = b.get(k, '')
    else:
        r['fit'] = r['unit'] = r['boundary'] = ''
with open(f, 'w', newline='', encoding='utf-8-sig') as h:
    w = csv.DictWriter(h, cols); w.writeheader(); w.writerows(rows)
import collections
print(len(rows), collections.Counter(r['dicv_status'] for r in rows), sum(1 for r in rows if any(r[k] for k in cols if k.startswith('value_'))), 'with a number')
