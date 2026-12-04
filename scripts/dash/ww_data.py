# Production, waste and water series for the dashboard. Executed inside build_dash.py (shares its names).
TD = csvl(out + '/13_monthly_production_waste_water.csv')
MONTHSF = [(y, m) for y in (2024, 2025, 2026) for m in range(1, 13) if (y, m) <= (2026, 9)]


def tser(ds, pred=lambda r: True):
    d = collections.defaultdict(float); n = collections.Counter()
    for r in TD:
        if r['dataset'] == ds and pred(r):
            k = (int(r['year']), int(r['month'])); d[k] += float(r['value']); n[k] += 1
    return d, n


PRODm, PRODn = tser('production')
WHm, WHn = tser('waste_haz'); WNm, WNn = tser('waste_nonhaz'); WWm, WWn = tser('water_withdrawal'); WUm, WUn = tser('water_use')
THIRD = ('SIPCOT treated water', 'Third-party DWRO permeate', 'Third-party water (other)')
AVX = dict(AV); AVVX = dict(AVV)
AVX['Hazardous waste'] = WHn; AVVX['Hazardous waste'] = WHm
FAMS_ALL = list(FAMS)
for nm, d, n in (('Non-hazardous waste', WNm, WNn), ('Vehicles built', PRODm, PRODn), ('Water withdrawn', WWm, WWn), ('Water used', WUm, WUn)):
    FAMS_ALL.append((nm, '', SIG)); AVX[nm] = n; AVVX[nm] = d
SRX = {'Non-hazardous waste': (dict(WNm), 't'), 'Vehicles built': (dict(PRODm), 'vehicles'), 'Water withdrawn': (dict(WWm), 'm³'), 'Water used': (dict(WUm), 'm³')}
