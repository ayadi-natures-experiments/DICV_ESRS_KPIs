"""Add materiality columns to DICV_ESRS_datapoints_filled.csv from out/04. Usage: python3 -I add_materiality_to_filled.py filled.csv out_dir"""
import csv, sys
f, out = sys.argv[1], sys.argv[2]
m = {r['efrag_id']: r for r in csv.DictReader(open(out + '/04_esrs_datapoint_coverage.csv', encoding='utf-8-sig'))}
rows = list(csv.DictReader(open(f, encoding='utf-8-sig')))
cols = [c for c in rows[0].keys() if c not in ('materiality', 'materiality_basis')]
i = cols.index('conditional') + 1
cols = cols[:i] + ['materiality', 'materiality_basis'] + cols[i:]
with open(f, 'w', newline='', encoding='utf-8-sig') as h:
    w = csv.DictWriter(h, cols); w.writeheader()
    for r in rows:
        r['materiality'] = m[r['efrag_id']]['materiality']; r['materiality_basis'] = m[r['efrag_id']]['materiality_basis']; w.writerow(r)
print(len(rows), 'rows')
