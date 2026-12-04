"""Builds engine/config/benchmarks_kpi.csv: the peer figures that sit under the industry-average toggle on each KPI card.
Reads the peer research files (env.csv, soc.csv) and the per-vehicle rows in benchmarks.csv, keeps the rows that measure the same thing as the KPI,
and writes one row per peer. Usage: python3 -I scripts/make_kpi_bench.py <research_dir> <engine/config>"""
import csv, sys, os
rd, cfg = sys.argv[1], sys.argv[2]
rows = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig')))
env, soc, bm = rows(os.path.join(rd, 'env.csv')), rows(os.path.join(rd, 'soc.csv')), rows(os.path.join(cfg, 'benchmarks.csv'))
COLS = ['kpi_no', 'mode', 'measure', 'unit', 'group', 'entity', 'value', 'year', 'basis', 'source', 'url', 'note', 'kpi_value', 'dicv_key', 'lower_better', 'dg']
out = []
IN, GL = 'India peers', 'Global truck makers'


def add(kpi, mode, measure, unit, grp, src, entity, value, year, basis, key, lb, dg, mult=1, note=None):
    out.append({'kpi_no': kpi, 'mode': mode, 'measure': measure, 'unit': unit, 'group': grp, 'entity': entity, 'value': f'{value:g}', 'year': year, 'basis': basis,
                'source': src['source'], 'url': src['url'], 'note': note if note is not None else src.get('note', ''), 'kpi_value': f'{value * mult:g}', 'dicv_key': key, 'lower_better': lb, 'dg': dg})


E = lambda i: env[i]; S = lambda i: soc[i]
# KPI 1: renewable share of electricity (higher is better)
for i, n in ((0, 'Tata Motors (CV)'), (2, 'Ashok Leyland'), (4, 'TVS Motor')): add(1, 'strip', 'Renewable share of electricity', '%', IN, E(i), n, float(E(i)['value']), E(i)['year'], E(i)['basis'], 'ren_el', 0, 0)
for i, n in ((9, 'Iveco Group'), (10, 'Scania (Traton)'), (11, 'Traton Group')): add(1, 'strip', 'Renewable share of electricity', '%', GL, E(i), n, float(E(i)['value']), E(i)['year'], E(i)['basis'], 'ren_el', 0, 0)
# KPI 2: Scope 1+2 per vehicle (per-vehicle rows already checked in benchmarks.csv, plus Ashok Leyland)
for r in bm:
    if r['key'] == 'sc12_veh' and not r['entity'].startswith('Eicher'): add(2, 'strip', 'Scope 1+2 per vehicle', 'tCO2e per vehicle', r['group'], r, r['entity'], float(r['value']), r['year'], r['basis'], 'sc12_veh', 1, 2, note=r['note'])
add(2, 'strip', 'Scope 1+2 per vehicle', 'tCO2e per vehicle', IN, E(17), 'Ashok Leyland', 0.34, E(17)['year'], E(17)['basis'], 'sc12_veh', 1, 2)
# KPI 6: energy per vehicle. India drawn on the chart in kWh, global as a strip in MWh
for r in bm:
    if r['key'] == 'en_veh' and r['group'] == IN: add(6, 'line', 'Energy per vehicle', 'kWh / Vehicle', IN, r, r['entity'], float(r['value']), r['year'], r['basis'], 'en_veh', 1, 2, 1000, r['note'])
    if r['key'] == 'en_veh' and r['group'] == GL: add(6, 'strip', 'Energy per vehicle', 'MWh per vehicle', GL, r, r['entity'], float(r['value']), r['year'], r['basis'], 'en_veh', 1, 2, 1, r['note'])
add(6, 'line', 'Energy per vehicle', 'kWh / Vehicle', IN, E(53), 'Ashok Leyland', 1.289, E(53)['year'], 'Company report (BRSR); 4.64 GJ per vehicle converted at 3.6 GJ per MWh', 'en_veh', 1, 2, 1000)
add(6, 'strip', 'Energy per vehicle', 'MWh per vehicle', GL, E(58), 'Scania (Traton)', 5.9, E(58)['year'], E(58)['basis'], 'en_veh', 1, 2)
# KPI 9: water per vehicle, drawn on the chart (m3 per vehicle)
for i, n, g in ((62, 'Tata Motors (CV)', IN), (64, 'Ashok Leyland', IN), (67, 'Daimler Truck (trucks)', GL), (68, 'Scania (Traton)', GL)):
    add(9, 'line', 'Water use per vehicle', 'm3 / Vehicle', g, E(i), n, float(E(i)['value']), E(i)['year'], E(i)['basis'], 'water_veh', 1, 2)
# KPI 11: share of hazardous waste that goes to landfill (calculated from the tonnes each group publishes)
for i, n, tot in ((82, 'Volvo Group', 34372), (83, 'Traton Group', 67996), (84, 'Iveco Group', 8204)):
    add(11, 'strip', 'Hazardous waste to landfill', '% of hazardous waste', GL, E(i), n, float(E(i)['value']) / tot * 100, E(i)['year'], f'Calculated: {float(E(i)["value"]):,.0f} t to landfill ÷ {tot:,} t hazardous waste generated', 'kpi', 1, 1)
# KPI 13: women in management (higher is better)
for i, n in ((7, 'Daimler Truck'), (10, 'Volvo Group'), (12, 'Iveco Group')): add(13, 'strip', 'Women in management', '%', GL, S(i), n, {7: 21.3, 10: 27.0, 12: 25.4}[i], S(i)['year'], S(i)['basis'], 'kpi', 0, 1)
# KPI 14: women in the workforce
for i, n, v in ((14, 'Tata Motors (CV)', 9), (18, 'Ashok Leyland', 8.71), (20, 'Eicher Motors', 10), (22, 'Mahindra and Mahindra', 13.7), (24, 'Bajaj Auto', 8), (26, 'TVS Motor', 19.14)):
    add(14, 'strip', 'Women in the workforce', '% of employees', IN, S(i), n, v, S(i)['year'], 'BRSR, permanent employees', 'kpi', 0, 1)
for i, n, v in ((29, 'Daimler Truck', 16.9), (30, 'Volvo Group', 24), (31, 'Traton Group', 20.4), (32, 'Iveco Group', 20.5)): add(14, 'strip', 'Women in the workforce', '% of employees', GL, S(i), n, v, S(i)['year'], S(i)['basis'], 'kpi', 0, 1)
# KPI 15: lost-time injury frequency, India only (BRSR, per million person-hours, workers)
for i, n, v in ((34, 'Tata Motors (CV)', .14), (36, 'Ashok Leyland', .18), (38, 'Mahindra and Mahindra', .07), (40, 'Bajaj Auto', 0), (42, 'TVS Motor', .09), (43, 'Eicher Motors', .05)):
    add(15, 'strip', 'Lost-time injury frequency', 'per million hours', IN, S(i), n, v, S(i)['year'], 'BRSR, workers' if i != 43 else 'BRSR, employees and workers combined', 'kpi', 1, 2)
# KPI 18: compliance or ethics training coverage (higher is better)
for i, n, v in ((57, 'Mahindra and Mahindra', 100), (58, 'Bajaj Auto', 100), (59, 'TVS Motor', 100), (60, 'Eicher Motors', 93), (61, 'Ashok Leyland', 74.35), (62, 'Tata Motors (CV)', 61)):
    add(18, 'strip', 'Staff trained in compliance', '% of employees', IN, S(i), n, v, S(i)['year'], 'BRSR training coverage; may span several principles, not ethics alone', 'kpi', 0, 0)
add(18, 'strip', 'Staff trained in compliance', '% of employees', GL, S(64), 'Daimler Truck', 91.5, S(64)['year'], S(64)['basis'], 'kpi', 0, 0)
add(18, 'strip', 'Staff trained in compliance', '% of employees', GL, S(65), 'Traton Group', 80, S(65)['year'], 'Target group, not all employees', 'kpi', 0, 0)
# KPI 19: fines or penalty cases (lower is better)
for i, n in ((67, 'Tata Motors (PV)'), (68, 'Ashok Leyland'), (69, 'Eicher Motors'), (70, 'Mahindra and Mahindra'), (71, 'Bajaj Auto'), (72, 'TVS Motor')): add(19, 'strip', 'Fines and penalty cases', 'cases', IN, S(i), n, 0, S(i)['year'], S(i)['basis'], 'kpi', 1, 0)
for i, n in ((74, 'Daimler Truck'), (75, 'Volvo Group'), (76, 'Traton Group'), (77, 'Iveco Group')): add(19, 'strip', 'Fines and penalty cases', 'cases', GL, S(i), n, 0, S(i)['year'], S(i)['basis'], 'kpi', 1, 0)
w = csv.DictWriter(open(os.path.join(cfg, 'benchmarks_kpi.csv'), 'w', newline='', encoding='utf-8-sig'), fieldnames=COLS); w.writeheader(); w.writerows(out)
print(len(out), 'rows;', sorted({int(r['kpi_no']) for r in out}))
