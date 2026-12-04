"""
Extra own-operations inputs: production volume, hazardous and non-hazardous waste, water withdrawal and water use.

Called from run_engine.py when the matching files are passed on the command line. Everything is optional.
It adds ledger rows (PR01, WS01-WS13, WA01-WA07, IN01-IN06), writes a tidy monthly file for charts,
and appends data-quality flags. Nothing about a datapoint is decided here; the mapping rules in config/ do that.
"""
import collections, csv, os
import openpyxl

MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
MIDX = {m: i + 1 for i, m in enumerate(MONTHS)}
KG = {'Tonne': 1.0, 'Kilogram': 0.001, 'Gram': 1e-6}
OO = 'Own operations'


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _xlsx_rows(path, sheet, header_row=0, skip=0):
    ws = openpyxl.load_workbook(path, data_only=True, read_only=True)[sheet]
    rows = list(ws.iter_rows(values_only=True))
    h = [str(c).strip() if c is not None else '' for c in rows[header_row]]
    return [dict(zip(h, r)) for r in rows[header_row + 1 + skip:] if any(c is not None for c in r)]


def _csv_rows(path, skip=0):
    rows = list(csv.reader(open(path, encoding='utf-8-sig')))
    h = [c.strip() for c in rows[0]]
    return [dict(zip(h, r)) for r in rows[1 + skip:] if any(c.strip() for c in r)]


def load(paths, cfg):
    """Return tidy rows: dict(dataset, year, month, g1, g2, g3, value, unit, treat, route)."""
    T = []
    routes = {}
    rp = os.path.join(cfg, 'waste_routes.csv')
    if os.path.exists(rp):
        for r in csv.DictReader(open(rp, encoding='utf-8-sig')):
            routes[(r['category'], r['stream'])] = r
    if paths.get('production'):
        for r in _xlsx_rows(paths['production'], 'Production'):
            if r.get('Year') is None or r.get('Month') is None:
                continue
            T.append(dict(dataset='production', year=int(r['Year']), month=MIDX[str(r['Month']).strip()], g1='Vehicles built', g2='', g3='',
                          value=_num(r['Units of SKU Manufactured']), unit='units', treat='', route=''))
    for key, ds in (('waste_haz', 'waste_haz'), ('waste_nonhaz', 'waste_nonhaz')):
        if not paths.get(key):
            continue
        for r in _xlsx_rows(paths[key], 'Waste Generated', 0, 1):
            if r.get('Reporting Year') is None:
                continue
            cat, stream = str(r['Waste Category']).strip(), str(r['Waste Type / Stream']).strip()
            ro = routes.get((cat, stream), {})
            q = _num(r['Quantity Generated']) * KG.get(str(r['Unit of Measurement']).strip(), 1.0)
            T.append(dict(dataset=ds, year=int(r['Reporting Year']), month=MIDX[str(r['Reporting Month']).strip()], g1=stream,
                          g2=str(r.get('Facility Unit ID') or '').strip(), g3=cat, value=q, unit='t',
                          treat=ro.get('esrs_treatment', 'Unknown'), route=ro.get('site_route', 'Unknown')))
    if paths.get('water_withdrawal'):
        for r in _csv_rows(paths['water_withdrawal'], 1):
            if r['Remarks'].strip().lower() == 'duplicate':
                continue
            src, sub = r['Source of Water Withdrawal'].strip(), r['Water Source Sub-Type'].strip()
            T.append(dict(dataset='water_withdrawal', year=int(r['Reporting Year']), month=MIDX[r['Reporting Month'].strip()], g1=src, g2=sub, g3='',
                          value=_num(r['Total Water Withdrawal']), unit='m3', treat='', route=''))
    if paths.get('water_use'):
        for r in _csv_rows(paths['water_use'], 1):
            T.append(dict(dataset='water_use', year=int(r['Reporting Year']), month=MIDX[r['Reporting Month'].strip()], g1=r['Water Type'].strip(),
                          g2=r['Water Use Purpose/ Point'].strip(), g3=r['Remarks'].strip(), value=_num(r['Quantity of Water Used']), unit='m3', treat='', route=''))
    T.extend(paths.get('disposed_rows') or [])
    return T, routes


def water_group(src, sub):
    if src == 'Other Source':
        return 'Harvested rainwater (pond)'
    if src == 'Third-party Water':
        return 'SIPCOT treated water' if sub == 'SIPCOT TTRO' else ('Third-party DWRO permeate' if sub == 'DWRO Permeate' else 'Third-party water (other)')
    return src


REUSE = {'STP Treated Water', 'Truck STP Treated Water', 'Bus STP Treated Water', 'ETP RO Reject', 'ETP RO Permeate'}


def apply(paths, cfg, outdir, L, V, Agg, periods_for, period_months, periods, ytd, flags, rnd):
    T, routes = load(paths, cfg)
    if not T:
        return
    # ---- tidy monthly file (all months supplied, including those after the YTD cut-off)
    with open(os.path.join(outdir, '13_monthly_production_waste_water.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh)
        w.writerow(['dataset', 'year', 'month', 'group_1', 'group_2', 'group_3', 'value', 'unit', 'esrs_treatment', 'site_route'])
        for t in T:
            w.writerow([t['dataset'], t['year'], t['month'], t['g1'], t['g2'], t['g3'], round(t['value'], 3), t['unit'], t['treat'], t['route']])
    B = Agg(ytd)
    for t in T:
        d, y, m, v = t['dataset'], t['year'], t['month'], t['value']
        if d == 'production':
            B.add('PROD', 'Units', y, m, v)
        elif d in ('waste_haz', 'waste_nonhaz'):
            tag = 'WH' if d == 'waste_haz' else 'WN'
            B.add(tag, t['g1'], y, m, v)
            B.add(tag + '_T', t['treat'], y, m, v)
            B.add('WTOT_T', t['treat'], y, m, v)
            if t['route'] in ('Recycled', 'Reused', 'Co-processed'):
                B.add('WDIV', 'All', y, m, v)
            elif t['route'] == 'Unknown':
                B.add('WUNK', 'All', y, m, v)
            if d == 'waste_haz':
                B.add('WH_SHOP', t['g2'], y, m, v)
        elif d == 'waste_disposed':
            B.add('WD', t['g1'], y, m, v)
            B.add('WD_T', t['treat'], y, m, v)
            B.add('WD_C', t['g3'], y, m, v)
            B.add('WD_M', t['g2'], y, m, v)
            if t['route'] in ('Recycled', 'Reused', 'Co-processed', 'Upcycled'):
                B.add('WDREC', 'All', y, m, v)
        elif d == 'water_withdrawal':
            B.add('WWD', water_group(t['g1'], t['g2']), y, m, v)
        elif d == 'water_use':
            B.add('WUSE_P', t['g2'], y, m, v)
            B.add('WUSE_S', t['g3'], y, m, v)
            if t['g3'] in REUSE:
                B.add('WREUSE', t['g3'], y, m, v)
    # existing hazardous rows from the older live sheet are replaced when the V3 file is supplied
    if paths.get('waste_haz'):
        L[:] = [r for r in L if r[0] not in ('WS01', 'WS02')]
        for p in periods:
            V.pop(('WS01', p), None)
            V.pop(('WS02', p), None)

    def tot(m, p, dims=None):
        return sum(v for (mm, d, pp), v in B.v.items() if mm == m and pp == p and (dims is None or d in dims))

    def mw(p, *ms):
        return min(len(B.m.get((m, p), ())) for m in ms)

    def put(mid, name, unit, p, value, dim, src, method, comps):
        n = mw(p, *comps)
        if n == 0:
            value = None
        L.append([mid, name, dim, p, rnd(value, 3), unit, OO, n, period_months(p, ytd), rnd(n / period_months(p, ytd), 2),
                  sum(B.n.get((c, p), 0) for c in comps), src, method])
        if dim == 'Total' and value is not None:
            V[(mid, p)] = (value, n)

    def dim_names(m, p):
        return sorted({d for (mm, d, pp) in B.v if mm == m and pp == p})

    SRC_P, SRC_W, SRC_U = 'Production_Daimler.xlsx', 'Waste_Generated V3 files', 'Water files'
    for p in periods:
        prod = tot('PROD', p)
        put('PR01', 'Vehicles built', 'units', p, prod, 'Total', SRC_P, 'Sum of monthly units; one product line, no truck / bus split', ('PROD',))
        wh, wn = tot('WH', p), tot('WN', p)
        if paths.get('waste_haz'):
            put('WS02', 'Hazardous waste generated', 't', p, wh, 'Total', SRC_W, 'Sum of tonnes, nine streams, by shop floor', ('WH',))
            for d in dim_names('WH', p):
                put('WS01', 'Hazardous waste by stream', 't', p, tot('WH', p, {d}), d, SRC_W, 'Sum of tonnes', ('WH',))
            for d in dim_names('WH_SHOP', p):
                put('WS06', 'Hazardous waste by shop floor', 't', p, tot('WH_SHOP', p, {d}), d, SRC_W, 'Sum of tonnes by Facility Unit ID', ('WH',))
            if months_ok(B, p, 'WH'):
                V[('WS01', p)] = (wh, mw(p, 'WH'))
        if paths.get('waste_nonhaz'):
            put('WS03', 'Non-hazardous waste generated', 't', p, wn, 'Total', SRC_W, 'Sum of tonnes, sixteen streams', ('WN',))
            for d in dim_names('WN', p):
                put('WS04', 'Non-hazardous waste by stream', 't', p, tot('WN', p, {d}), d, SRC_W, 'Sum of tonnes', ('WN',))
        if paths.get('waste_haz') and paths.get('waste_nonhaz'):
            comps = ('WH', 'WN')
            wt = wh + wn
            put('WS05', 'Total waste generated', 't', p, wt, 'Total', SRC_W, 'Hazardous plus non-hazardous tonnes', comps)
            full = bool(paths.get('disposed_rows')) and mw(p, 'WD') == period_months(p, ytd)
            if full:
                dsp, rec = tot('WD', p), tot('WDREC', p)
                div = min(rec, wt); unk = max(0.0, round(wt - dsp, 6))
                srcd = 'Waste tracking sheets (disposal mechanism) + V3 files'
                mtd = 'Tonnes disposed through reuse, recycling or co-processing, capped at tonnes generated'
            else:
                div, unk = tot('WDIV', p), tot('WUNK', p)
                srcd = SRC_W + ' + route config'
                mtd = 'Tonnes whose stream has a recorded reuse, recycling or recovery route (no disposal records for every month of this period)'
            disp = max(0.0, round(wt - div - unk, 6))
            put('WS07', 'Waste diverted from disposal', 't', p, div, 'Total', srcd, mtd, comps)
            put('WS08', 'Waste directed to disposal', 't', p, disp, 'Total', srcd, 'Total minus diverted minus unknown; no landfill or incineration is recorded', comps)
            if wt:
                put('WS09', 'Share of waste diverted from disposal', '%', p, 100 * div / wt, 'Total', srcd, 'Diverted tonnes over tonnes generated', comps)
                put('WS12', 'Share of waste directed to disposal', '%', p, 100 * disp / wt, 'Total', srcd, 'Disposal tonnes over tonnes generated', comps)
                put('WS13', 'Share of waste with unknown destination', '%', p, 100 * unk / wt, 'Total', srcd, 'Generated but not yet disposed (held on site) over tonnes generated' if full else 'Tonnes with no route in the config over total tonnes', comps)
            if paths.get('disposed_rows') and full:
                put('WS14', 'Waste disposed', 't', p, tot('WD', p), 'Total', 'Waste tracking sheets', 'Sum of quantities disposed by stream and month, all mechanisms', ('WD',))
                for d in dim_names('WD_M', p):
                    put('WS14', 'Waste disposed', 't', p, tot('WD_M', p, {d}), d, 'Waste tracking sheets', 'Disposal mechanism recorded for the stream', ('WD',))
                for d in dim_names('WD_C', p):
                    put('WS15', 'Waste disposed by category', 't', p, tot('WD_C', p, {d}), d, 'Waste tracking sheets', 'Hazardous or non-hazardous, as classed in the sheet', ('WD',))
                if full:
                    put('WS16', 'Waste generated and not yet disposed (held on site)', 't', p, wt - tot('WD', p), 'Total', 'WS05 minus WS14', 'Tonnes generated minus tonnes disposed in the period; negative means stock was cleared', ('WD', 'WH', 'WN'))
                    put('WS16', 'Waste generated and not yet disposed (held on site)', 't', p, wh - tot('WD_C', p, {'Hazardous'}), 'Hazardous', 'WS02 minus hazardous disposed', 'As above, hazardous only', ('WD', 'WH'))
                    put('WS16', 'Waste generated and not yet disposed (held on site)', 't', p, wn - tot('WD_C', p, {'Non-Hazardous'}), 'Non-hazardous', 'WS03 minus non-hazardous disposed', 'As above, non-hazardous only', ('WD', 'WN'))
            if full:
                for d in dim_names('WD_T', p):
                    put('WS10', 'Waste by ESRS treatment', 't', p, tot('WD_T', p, {d}), d, 'Waste tracking sheets', 'Tonnes disposed by treatment class (reuse, recycling, other recovery)', ('WD',))
                if unk > 0:
                    put('WS10', 'Waste by ESRS treatment', 't', p, unk, 'Held on site, not yet disposed', 'WS05 minus WS14', 'Generated but not yet disposed', ('WD',))
            else:
                for d in dim_names('WTOT_T', p):
                    put('WS10', 'Waste by ESRS treatment', 't', p, tot('WTOT_T', p, {d}), d, SRC_W + ' + route config', 'Tonnes by treatment class in waste_routes.csv', comps)
            if p in ('CY2024', 'CY2025'):
                lim = {s: float(r['limit_t_per_year']) for (c, s), r in routes.items() if c == 'Hazardous' and r['limit_t_per_year']}
                for s, lv in lim.items():
                    put('WS11', 'Hazardous waste as % of statutory annual limit', '%', p, 100 * tot('WH', p, {s}) / lv, s, 'Waste - Targets and Statutory Limits', f'Stream tonnes over the {lv:g} t per year limit', ('WH',))
                put('WS11', 'Hazardous waste as % of statutory annual limit', '%', p, 100 * wh / sum(lim.values()), 'Total', 'Waste - Targets and Statutory Limits', f'All streams over the {sum(lim.values()):.1f} t per year total', ('WH',))
        # ---- water
        ww = tot('WWD', p)
        put('WA01', 'Total water withdrawn', 'm3', p, ww, 'Total', SRC_U, 'Sum of monthly kilolitres; duplicate-flagged rows excluded (1 kL = 1 m3)', ('WWD',))
        for d in dim_names('WWD', p):
            put('WA01', 'Total water withdrawn', 'm3', p, tot('WWD', p, {d}), d, SRC_U, 'Sum of monthly kilolitres', ('WWD',))
        put('WA04', 'Total water consumption', 'm3', p, ww, 'Total', SRC_U, 'Withdrawal minus discharge; discharge taken as zero (company states zero liquid discharge, no metered discharge)', ('WWD',))
        use = tot('WUSE_P', p)
        put('WA02', 'Water used on site, by purpose', 'm3', p, use, 'Total', SRC_U, 'Sum of monthly kilolitres across the purposes recorded', ('WUSE_P',))
        for d in dim_names('WUSE_P', p):
            put('WA02', 'Water used on site, by purpose', 'm3', p, tot('WUSE_P', p, {d}), d, SRC_U, 'Sum of monthly kilolitres', ('WUSE_P',))
        reuse = tot('WREUSE', p)
        put('WA03', 'Total water recycled and reused', 'm3', p, reuse, 'Total', SRC_U, 'Sum of the five treated-effluent streams (sewage treatment, truck and bus plant treatment, effluent-plant RO reject and permeate)', ('WREUSE',))
        for d in dim_names('WREUSE', p):
            put('WA03', 'Total water recycled and reused', 'm3', p, tot('WREUSE', p, {d}), d, SRC_U, 'Sum of monthly kilolitres', ('WREUSE',))
        if use:
            put('WA06', 'Share of water used that is recycled', '%', p, 100 * reuse / use, 'Total', SRC_U, 'Reused over used', ('WREUSE', 'WUSE_P'))
        if ww:
            third = tot('WWD', p, {'SIPCOT treated water', 'Third-party DWRO permeate', 'Third-party water (other)'})
            put('WA07', 'Share of withdrawal bought from third parties', '%', p, 100 * third / ww, 'Total', SRC_U, 'Third-party kilolitres over total withdrawn', ('WWD',))
        # ---- intensities (vehicle based)
        if prod:
            def ratio(mid, name, unit, num, scale, src, comps):
                if num is not None:
                    put(mid, name, unit, p, num * scale / prod, 'Total', src, 'Value divided by vehicles built in the same period', comps)
            en = V.get(('EN30', p), (None,))[0]
            if en is not None:
                put('IN01', 'Energy per vehicle built', 'MWh', p, en / prod, 'Total', 'EN30 / PR01', 'Total energy divided by vehicles built', ('PROD',))
            g1 = V.get(('GH30', p), (None,))[0]
            if g1 is not None:
                put('IN02', 'Scope 1+2 (location-based) per vehicle built', 'tCO2e', p, g1 / prod, 'Total', 'GH30 / PR01', 'Scope 1+2 divided by vehicles built', ('PROD',))
            g2 = V.get(('GH31', p), (None,))[0]
            if g2 is not None:
                put('IN03', 'Scope 1+2 (market-based) per vehicle built', 'tCO2e', p, g2 / prod, 'Total', 'GH31 / PR01', 'Scope 1+2 divided by vehicles built', ('PROD',))
            if paths.get('waste_haz') and paths.get('waste_nonhaz'):
                put('IN04', 'Waste per vehicle built', 'kg', p, (wh + wn) * 1000 / prod, 'Total', 'WS05 / PR01', 'Tonnes times 1000 over vehicles built', ('PROD', 'WH', 'WN'))
                put('IN05', 'Hazardous waste per vehicle built', 'kg', p, wh * 1000 / prod, 'Total', 'WS02 / PR01', 'Tonnes times 1000 over vehicles built', ('PROD', 'WH'))
            put('IN06', 'Water withdrawn per vehicle built', 'm3', p, ww / prod, 'Total', 'WA01 / PR01', 'Cubic metres over vehicles built', ('PROD', 'WWD'))

    # ---- data-quality flags from the new files
    ym = lambda t: (t['year'], t['month'])
    wd = [t for t in T if t['dataset'] == 'water_withdrawal']
    us = [t for t in T if t['dataset'] == 'water_use']
    if wd and us:
        wp = collections.defaultdict(float)
        for t in wd:
            if t['g1'] == 'Other Source':
                wp[ym(t)] += t['value']
        up = collections.defaultdict(float)
        for t in us:
            if t['g3'] == 'Pond Water':
                up[ym(t)] += t['value']
        diffs = [(k, wp[k], up[k]) for k in sorted(wp) if up.get(k) is not None and abs(wp[k] - up[k]) >= 1]
        txt = '; '.join(f'{MONTHS[k[1]-1][:3]} {k[0]}: withdrawn {a:,.0f}, used {b:,.0f}' for k, a, b in diffs) or 'none'
        flags.append(('DQ20', OO, 'Water files', 'Medium', 'Pond water withdrawn and used do not agree in some months',
                      f'Harvested water in the withdrawal file should equal pond water in the use file. Differences of 1 kL or more: {txt}. '
                      'January 2025 pond water is also labelled Treated Effluent instead of Harvested Water.', len(diffs)))
        purposes = sorted({t['g2'] for t in us})
        flags.append(('DQ21', OO, 'Water Use file', 'High', 'No process water line; pond water is entered as domestic',
                      f'The use file has only {", ".join(purposes)}. Process water, which the dashboard brief asks for, is absent, and all pond water is booked '
                      'as Domestic / Sanitation. A split of pond water by end use is needed before process, cooling and domestic shares can be trusted.', len(us)))
        last_use = max(ym(t) for t in us)
        late = [t for t in wd if ym(t) > last_use or (t['g1'] == 'Third-party Water' and t['value'] > 0 and ym(t) >= (2026, 6))]
        unmatched = sum(t['value'] for t in wd if t['g1'] == 'Third-party Water' and ym(t) >= (2026, 6))
        flags.append(('DQ22', OO, 'Water files', 'Medium', 'Third-party water from June 2026 has no matching use',
                      f'Third-party water (SIPCOT treated water and DWRO permeate) of {unmatched:,.0f} kL is withdrawn from June to September 2026, but the use file '
                      'has no line for it. Harvested water meanwhile falls to the lowest levels in the series. Where this water goes, and whether the third-party share is rising by design, needs confirming.', len(late)))
        flags.append(('DQ23', OO, 'Water Withdrawal file', 'Medium', 'Water stress status and quality are blank',
                      'The withdrawal file has Water Stress Status and Water Quality columns, both empty, so ESRS E3-4 water consumption in areas with water stress cannot be reported. '
                      'Five rows for January to May 2026 are marked Duplicate and are excluded.', len(wd)))
    if paths.get('waste_haz') or paths.get('waste_nonhaz'):
        n_unknown = sum(1 for t in T if t['dataset'].startswith('waste') and t['treat'] == 'Unknown')
        dis = paths.get('disposed_rows') or []
        flags.append(('DQ24', OO, 'Waste files', 'Medium', 'Disposal route is recorded only for 2024 and 2025',
                      'The V3 waste files give tonnes generated but no treatment route. For months in the 2024 and 2025 tracking sheets the recorded disposal mechanism (recycled, reused, co-processed) is used. '
                      f'From January 2026 the route of each stream is carried forward from 2025. {n_unknown} rows have no route. Nothing is recorded as landfilled or incinerated, so no waste is directed to disposal. '
                      'Third-party certificates would confirm this.', None))
        if dis:
            gen = collections.defaultdict(float); dsp = collections.defaultdict(float)
            for t in T:
                if t['dataset'] in ('waste_haz', 'waste_nonhaz') and t['year'] in (2024, 2025):
                    gen[(t['year'], t['g3'])] += t['value']
                if t['dataset'] == 'waste_disposed':
                    dsp[(t['year'], t['g3'])] += t['value']
            gh = {y: gen[(y, 'Hazardous')] for y in (2024, 2025)}; dh = {y: dsp[(y, 'Hazardous')] for y in (2024, 2025)}
            gn = {y: gen[(y, 'Non-Hazardous')] for y in (2024, 2025)}; dn = {y: dsp[(y, 'Non-Hazardous')] for y in (2024, 2025)}
            flags.append(('DQ25', OO, 'Waste files', 'Medium', 'Hazardous waste generated and disposed do not match',
                          f'Hazardous waste: 2024 generated {gh[2024]:,.1f} t, disposed {dh[2024]:,.1f} t, so {gh[2024] - dh[2024]:,.1f} t stayed on site; 2025 generated {gh[2025]:,.1f} t, disposed {dh[2025]:,.1f} t, so {dh[2025] - gh[2025]:,.1f} t of stock was cleared. '
                          f'About {gh[2024] + gh[2025] - dh[2024] - dh[2025]:,.1f} t generated since January 2024 is still not disposed at the end of 2025. Non-hazardous waste matches within {max(abs(gn[2024] - dn[2024]), abs(gn[2025] - dn[2025])):,.1f} t. '
                          'The unknown-destination share in ESRS E5-5 uses this gap.', None))
        if paths.get('waste_haz'):
            lim_over = []
            for p in ('CY2024', 'CY2025'):
                for (c, s), r in routes.items():
                    if c == 'Hazardous' and r['limit_t_per_year'] and tot('WH', p, {s}) > float(r['limit_t_per_year']):
                        lim_over.append(f'{s} {p[2:]}: {tot("WH", p, {s}):.1f} t against {r["limit_t_per_year"]} t')
            flags.append(('DQ26', OO, 'Waste files', 'High' if lim_over else 'Low', 'Hazardous streams against statutory annual limits',
                          ('Over the limit: ' + '; '.join(lim_over) + '.') if lim_over else 'No hazardous stream exceeds its statutory annual limit in 2024 or 2025.', None))
    if paths.get('production'):
        flags.append(('DQ27', OO, 'Production file', 'Medium', 'One product line, no truck and bus split',
                      'Production is a single monthly count with product code NA. Per-vehicle values mix trucks, buses and cabs, and the dashboard brief notes that shop floors count different units '
                      '(per bus, per truck, per cab). Production stops at May 2026 while waste and water run to September.', None))
    # outdated flags are rewritten by the caller


def months_ok(B, p, m):
    return bool(B.m.get((m, p)))
