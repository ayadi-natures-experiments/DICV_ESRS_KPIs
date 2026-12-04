"""Independent check: recompute headline figures from the raw CSV dumps (a separate code path from the engine)."""
import csv, json, sys, collections
raw, out = sys.argv[1], sys.argv[2]
S = json.load(open(out + '/run_summary.json'))
M = {'January':1,'February':2,'March':3,'April':4,'May':5,'June':6,'July':7,'August':8,'September':9,'October':10,'November':11,'December':12}
def rd(fn):
    r = list(csv.reader(open(f'{raw}/daimler/{fn}'))); h = r[0]
    return h, [x + [''] * (len(h) - len(x)) for x in r[1:]]
def last(h, n): return len(h) - 1 - h[::-1].index(n)
f = lambda v: float(v) if v not in ('', None, '\xa0') else 0.0
def tot(fn, col, year, pred=lambda h, r: True, scale=1.0):
    h, b = rd(fn); c = last(h, col)
    return sum(f(r[c]) for r in b if r[3] == str(year) and pred(h, r)) * scale
checks = []
def chk(name, mine, mid, period='CY2025', tol=0.005):
    eng = S['metrics'][mid]['total'].get(period)
    ok = eng is not None and abs(mine - eng) <= tol * max(1, abs(mine))
    checks.append((name, round(mine, 2), eng, 'OK' if ok else 'MISMATCH'))
y = 2025
s1 = tot('FuelStationaryCombustion.csv', 'emission_Fuel_Stationary_Combustion', y) + tot('FuelMobileCombustion.csv', 'Fuel_Mobile_Combustion', y) \
   + tot('Fugitive.csv', 'emission_fugitive_tco2e', y) + tot('Fuel_Auxiliary.csv', 'emission_Fuel_Auxiliary', y)
chk('Scope 1 CY2025', s1, 'GH01')
chk('Scope 2 market-based CY2024', tot('Grid_electricity.csv', 'emission_Grid_Electricity', 2024), 'GH11', 'CY2024')
# location-based: every purchased kWh x that month's grid factor
h, b = rd('Grid_electricity.csv'); ef = {(r[3], r[2]): f(r[last(h, 'emission_factor_Grid_Electricity')]) for r in b}
lb = sum(f(r[last(h, 'Total_Grid_Electricity_Consumed_kWh')]) * ef[(r[3], r[2])] for r in b if r[3] == str(y))
h, b = rd('ppa_renewable.csv'); lb += sum(f(r[last(h, 'Units_of_Power_Purchased')]) * ef[(r[3], r[2])] for r in b if r[3] == str(y))
chk('Scope 2 location-based CY2025', lb, 'GH10')
# energy
stat = tot('FuelStationaryCombustion.csv', 'kpi_Fuel_Quality_multiply_by_Quantity_energy', y) / 3.6
h, b = rd('FuelMobileCombustion.csv')
mob = sum(f(r[last(h, 'Fuel_Consumed')]) * (0.84 * 43 if r[h.index('Fuel_Type')] == 'Diesel' else 0.74 * 44.3) / 1000 / 3.6 for r in b if r[3] == str(y))
aux = tot('Fuel_Auxiliary.csv', 'kpi_Fuel_Quality_multiply_by_Quantity_energy', y, lambda h, r: r[h.index('Auxiliary_Fuel_Gas_Type')] != 'Argon-CO2 Mixture') / 3.6
grid = tot('Grid_electricity.csv', 'Total_Grid_Electricity_Consumed_kWh', y) / 1000
ppa = tot('ppa_renewable.csv', 'Units_of_Power_Purchased', y) / 1000
cap = tot('Captive_Technology_Renewable.csv', 'Energy_Consumed_kWh', y) / 1000
chk('Total energy CY2025 (MWh)', stat + mob + aux + grid + ppa + cap, 'EN30')
chk('Renewable energy CY2025 (MWh)', ppa + cap, 'EN22')
chk('Hazardous waste CY2025 (t)', tot('Waste_Generated.csv', 'Quantity_Generated', y), 'WS02')
chk('Deliveries Jan-Mar 2026 (tCO2e)', tot('Downstream_Road.csv', 'emission_Downstream_Road_Transport', 2026) + tot('Downstream_Rail.csv', 'emission_Downstream_Rail_Transport', 2026), 'GH20', 'CY2026 Jan-May')
# FY check: Apr 2025 - Mar 2026 scope 1
def fy(fn, col):
    h, b = rd(fn); c = last(h, col)
    return sum(f(r[c]) for r in b if (r[3] == '2025' and M[r[2]] >= 4) or (r[3] == '2026' and M[r[2]] <= 3))
chk('Scope 1 FY2025-26', fy('FuelStationaryCombustion.csv', 'emission_Fuel_Stationary_Combustion') + fy('FuelMobileCombustion.csv', 'Fuel_Mobile_Combustion')
    + fy('Fugitive.csv', 'emission_fugitive_tco2e') + fy('Fuel_Auxiliary.csv', 'emission_Fuel_Auxiliary'), 'GH01', 'FY2025-26')
for c in checks: print(*c, sep=' | ')
# structural checks on the outputs
cov = list(csv.DictReader(open(out + '/04_esrs_datapoint_coverage.csv', encoding='utf-8-sig')))
print('datapoints in coverage file:', len(cov), '| unique ids:', len({r['efrag_id'] for r in cov}))
fm = list(csv.DictReader(open(out + '/03_multi_framework_map.csv', encoding='utf-8-sig')))
print('framework rows:', len(fm), '| frameworks:', len({r['framework'] for r in fm}), '| links per rule:', collections.Counter(collections.Counter(r['rule_id'] for r in fm).values()))
# compare the framework cells for one datapoint against the crossmap dump
cm = {r[0]: r for r in csv.reader(open(f'{raw}/crossmap/ESRS_datapoints.csv')) if len(r) > 20}
for eid, fw, col in (('ESRS26_E1-8_01', 'SFDR PAI', 20), ('ESRS26_E1-7_01', 'Voluntary Standard (VSME)', 18), ('ESRS26_E5-5_06', 'GRI', 16), ('ESRS26_E1-8_04', 'Value-chain cap', 19)):
    row = next(r for r in fm if r['efrag_id'] == eid and r['framework'] == fw)
    print(eid, fw, '->', row['link'], '|', row['link_status'], '|', row['framework_reference'][:50], '|| crossmap:', cm[eid][col][:90])
print('prior analysis cross-check: Scope 1 2025 stated 5,461 t vs engine', S['metrics']['GH01']['total']['CY2025'],
      '| supplier emissions stated 2.48 Mt vs engine screened', S['metrics']['VC10']['total']['CY2024'], '| hazardous waste stated 337 t vs', S['metrics']['WS02']['total']['CY2025'])
