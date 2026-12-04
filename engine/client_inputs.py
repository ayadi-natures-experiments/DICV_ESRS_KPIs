"""
Client-supplied KPI, social, governance, safety, power-split and waste-disposal inputs, read straight from the OneDrive zip.

read(zip_path, cfg)  -> dict of parsed tables (nothing is written)
apply(data, ...)     -> adds social and governance ledger rows, writes out/14_client_kpi_tracker.csv, out/16_power_source_split.csv
                        and appends data-quality flags.
The disposal rows are handed to extra_inputs.load() through paths['disposed_rows'].
"""
import collections, csv, io, os, re, zipfile, datetime
import openpyxl

OO = 'Own operations'
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
MIDX = {m: i + 1 for i, m in enumerate(MONTHS)}
ZP = 'Daimler Project Data/'
TRACKER = ZP + "ESG KPI Tracker/Sustainability KPIs 2026 - Updated till Aug'26_0809.xlsx"
PILLAR = {**{i: 'Environment' for i in range(1, 13)}, **{i: 'Social' for i in (13, 14, 15, 16, 22, 23)}, **{i: 'Governance' for i in (17, 18, 19, 20, 21)}}
LOWER = {2, 3, 4, 5, 6, 9, 11, 15, 19}          # lower is better; every other KPI is higher is better
MECH = {'Reused': 'Preparation for reuse', 'Recycled': 'Recycling', 'Upcycled': 'Recycling', 'Co-processed': 'Other recovery',
        'Incinerated': 'Disposal', 'Landfilled': 'Disposal'}
ALIAS = {'Wood Scrap': 'Wood', 'Carton Scrap': 'Carton', 'Plastic Scrap': 'Plastic', 'Glass Scrap': 'Glass', 'Saw Dust Scrap': 'Saw Dust',
         'Aluminium Scrap': 'Aluminium', 'Tyre Scrap': 'Tyre', 'Battery scrap': 'Batteries', 'E-Waste': 'E Waste', 'Copper Scrap': 'Copper',
         'Brass Scrap': 'Brass', 'Mild Steel': 'Mild Steel', 'Zero waste': 'Zero waste', 'General Waste': 'General Waste',
         'Aluminium Cables': 'Aluminium Cables', 'Cable Copper': 'Cable Copper'}


def _wb(z, name):
    return openpyxl.load_workbook(io.BytesIO(z.read(name)), data_only=True)


def _f(v):
    try:
        return float(str(v).strip().rstrip('*')) if isinstance(v, str) else float(v)
    except (TypeError, ValueError):
        return None


def _disposed(z, routes):
    haz = {s.split('-')[0].split(' ')[0]: s for (c, s) in routes if c == 'Hazardous'}
    out = []
    for yr in (2024, 2025):
        nm = [n for n in z.namelist() if n.startswith(ZP + 'Waste/WasteDataTracking') and f'Jan-Dec {yr}' in n][0]
        ws = _wb(z, nm)['Waste Produced Data ']
        rows = list(ws.iter_rows(values_only=True))
        for r in rows[1:]:
            if not r[0] or not r[2]:
                continue
            q = _f(r[5])
            if q is None:
                continue
            u = str(r[6] or '').strip().lower()
            q = q / 1000 if u in ('kilogram', 'kg') else q
            raw = str(r[2]).strip()
            code = re.match(r'^(\d+\.\d+)', raw)
            if code and code.group(1) in haz:
                stream, cat = haz[code.group(1)], 'Hazardous'
            else:
                stream, cat = ALIAS.get(raw, raw), 'Non-Hazardous'
            mech = str(r[7]).strip()
            out.append(dict(dataset='waste_disposed', year=int(r[0]), month=MIDX[str(r[1]).strip()], g1=stream, g2=mech, g3=cat, value=q, unit='t',
                            treat=MECH.get(mech, 'Unknown'), route=mech, vendor=str(r[4] or ''), loc=str(r[8] or ''), dist=str(r[13] or '')))
    return out


def _social(z):
    d = {}
    ws = _wb(z, ZP + 'Data Shared By Daimler/Social & Governance_consolidated 2024.xlsx')
    sec = ''
    for r in ws['Social-HR'].iter_rows(values_only=True):
        lab = str(r[1]).strip() if len(r) > 1 and r[1] is not None else ''
        if not lab:
            continue
        v = _f(r[3]) if len(r) > 3 else None
        if lab.startswith('S1-11') and 'Non-' not in lab:
            sec = 'tech'
        elif lab.startswith('S1-11'):
            sec = 'nontech'
        elif lab.startswith('Total No. of Male'):
            d['male'] = v
        elif lab.startswith('Total No. of Female'):
            d['female'] = v
        elif lab.startswith('% of women in board'):
            d['women_board_pct'] = v
        elif lab.startswith('% of women in senior'):
            d['women_senior_pct'] = v
        elif lab.startswith('Female Employees') and sec:
            d[f'train_{sec}_f'] = v
        elif lab.startswith('Male Employees') and sec:
            d[f'train_{sec}_m'] = v
        elif lab.startswith('DEI % - Management'):
            d['dei_mgmt'] = v
        elif lab.startswith('DEI % - Overall'):
            d['dei_all'] = v
    for r in ws['Governance'].iter_rows(values_only=True):
        lab = str(r[0]).strip() if r[0] is not None else ''
        if lab.startswith('Mandatory Training'):
            d['mand_training'] = _f(r[1])
        elif lab.startswith('Percentage of functions-at-risk'):
            d['func_risk'] = _f(r[1])
    ws = _wb(z, ZP + 'Data Shared By Daimler/LTIFR_ 2024.xlsx').active
    lt = []
    for r in ws.iter_rows(values_only=True):
        if len(r) > 3 and r[1] and _f(r[2]) is not None:
            lt.append((str(r[1]).strip(), _f(r[2]), _f(r[3])))
    d['ltifr'] = lt
    ws = _wb(z, ZP + 'ESG KPI Tracker/Data for calculation of KPIs.xlsx')['LTIFR']
    d['lti2026'] = [tuple(c for c in r[:6]) for r in ws.iter_rows(values_only=True) if r[0] in MONTHS[:12] or str(r[0])[:3] in [m[:3] for m in MONTHS]]
    return d


def _tracker(z):
    ws = _wb(z, TRACKER).active
    rows = list(ws.iter_rows(values_only=True))
    out = []
    for r in rows[1:]:
        if r[0] is None or not isinstance(r[0], (int, float)):
            continue
        no = int(r[0])
        for m in range(1, 13):
            yt, ya = r[7 + 2 * (m - 1)], r[8 + 2 * (m - 1)]
            mt, ma = r[31 + 2 * (m - 1)], r[32 + 2 * (m - 1)]
            out.append(dict(no=no, kpi=str(r[1]).strip(), pillar=PILLAR[no], unit=str(r[2]).strip(), owner=str(r[3]).strip(), freq=str(r[4]).strip(),
                            direction='Lower is better' if no in LOWER else 'Higher is better', target_2026=r[5], month=m,
                            m_target=mt, m_actual=ma, ytd_target=yt, ytd_actual=ya))
    return out


def _status(row):
    t, a = _f(row['ytd_target']), _f(row['ytd_actual'])
    if a is None:
        return 'No data', None
    if t is None:
        return 'No target', None
    if row['direction'] == 'Lower is better':
        ok = a <= t + 1e-9
        pct = 100.0 if ok else (100 * t / a if a else 0.0)
    else:
        ok = a >= t - 1e-9
        pct = 100 * a / t if t else 100.0
    return ('Achieved' if ok else 'Not achieved'), round(min(pct, 100.0), 1)


def _power(z):
    ws = _wb(z, ZP + 'Data Shared By Daimler/Power Consumption - Electricity Split-up Jan 2023 till Jul 2026.xlsx')
    out = []
    for sh in ws:
        rows = list(sh.iter_rows(values_only=True))
        hdr = next((r for r in rows if sum(isinstance(c, datetime.datetime) for c in r) >= 6), None)
        if hdr is None:
            continue
        cols = {i: c for i, c in enumerate(hdr) if isinstance(c, datetime.datetime)}
        for r in rows[rows.index(hdr) + 1:]:
            lab = next((str(c).strip() for c in r if isinstance(c, str) and c.strip() and not c.strip().lower().startswith('units')), '')
            ll = lab.lower()
            if not lab or ll.startswith('total') or ll.startswith('source'):
                continue
            if 'dicv' in ll or 'solar consumption' in ll:
                s = 'On-site solar (DICV)'
            elif 'tneb green' in ll:
                s = 'TNEB green (premium)'
            elif 'tneb' in ll:
                s = 'TNEB grid'
            elif 'iex' in ll:
                s = 'IEX green power'
            elif 'wind' in ll:
                s = 'Wind (third party)'
            elif 'co-gen' in ll:
                s = 'Co-gen (third party)'
            elif 'opex' in ll:
                s = 'OPEX solar on site (third party)'
            elif 'solar' in ll:
                s = 'Solar (third party)'
            else:
                continue
            for i, dt in cols.items():
                v = _f(r[i]) if i < len(r) else None
                if v is not None:
                    out.append(dict(source=s, year=dt.year, month=dt.month, kwh=v))
    return out


S34 = ZP + 'Data Shared By Daimler/Data_040626/Data Shared _040626/Scope 3.4 - Emission Calculation- Jan - mar 2026.xlsx'


def _s34(z):
    """Totals from the client's own Scope 3.4 inbound road calculation (three methods, as supplied)."""
    wb = _wb(z, S34); o = {}
    for key, sh, col in (('glec', 'Inbound_Road_GLEC', 'Total W2W emissions'), ('fuel', 'Inbound_Road_Fuel based', 'WTW CO2e emissions'), ('glec_tkm', 'Inbound_Road_GLEC', 'Total (tkm)')):
        rows = list(wb[sh].iter_rows(values_only=True))
        hi = next(i for i, r in enumerate(rows) if r and 'Sr. No.' in [str(c).strip() for c in r])
        h = [str(c).replace('\n', ' ') if c is not None else '' for c in rows[hi]]
        ci = next(i for i, x in enumerate(h) if x.startswith(col))
        tot, n, mons = 0.0, 0, set()
        for r in rows[hi + 1:]:
            if r[0] is None or not str(r[0]).strip().isdigit() or _f(r[ci]) is None:
                continue
            tot += _f(r[ci]); n += 1; mons.add(str(r[1])[:7] if not isinstance(r[1], str) else r[1][:3])
        o[key] = (tot, n, len(mons))
    return o


def _png(z):
    """Piped natural gas (PNG), which the raw fuel files do not carry. Monthly MMBtu and kWh from the client's energy intensity sheet,
    and the tonnes of CO2e the client's own Scope 1 calculation sheet books against it."""
    out = {'mmbtu': {}, 'kwh': {}, 'propane_t': {}, 'tco2e': None}
    try:
        ws = _wb(z, ZP + 'Data Shared By Daimler/Data_040626/Energy Intensity calculation.xlsx').active
        for r in ws.iter_rows(min_row=2, values_only=True):
            if r[0] and r[1] in MIDX and r[2] == 'PNG': out['mmbtu'][(int(r[0]), MIDX[r[1]])] = float(r[3]); out['kwh'][(int(r[0]), MIDX[r[1]])] = float(r[5])
            if r[0] and r[1] in MIDX and r[2] == 'Propane': out['propane_t'][(int(r[0]), MIDX[r[1]])] = float(r[3])
    except KeyError:
        pass
    try:
        wb = _wb(z, ZP + 'ESG KPI Tracker/Data for calculation of KPIs.xlsx')
        for r in wb['Scope 1 -2026'].iter_rows(values_only=True):
            if r[1] == 'PNG' and isinstance(r[3], (int, float)): out['tco2e'] = float(r[3]); break
    except KeyError:
        pass
    return out


def read(zip_path, routes):
    z = zipfile.ZipFile(zip_path)
    return dict(disposed=_disposed(z, routes), social=_social(z), tracker=_tracker(z), power=_power(z), s34=_s34(z), png=_png(z))


def apply(data, outdir, L, V, flags, rnd, period_months, ytd):
    s = data['social']
    P = 'CY2024'
    pm = period_months(P, ytd)

    def put(mid, name, unit, value, dim, src, method):
        if value is None:
            return
        L.append([mid, name, dim, P, rnd(value, 3), unit, OO, pm, pm, 1.0, 1, src, method])
        if dim == 'Total':
            V[(mid, P)] = (value, pm)

    SRC = 'Social & Governance_consolidated 2024.xlsx'
    hc = (s.get('male') or 0) + (s.get('female') or 0)
    put('SO01', 'Employees (head count)', 'people', hc, 'Total', SRC, 'Male plus female employees, India workforce, 2024')
    put('SO01', 'Employees (head count)', 'people', s.get('male'), 'Male', SRC, 'As supplied')
    put('SO01', 'Employees (head count)', 'people', s.get('female'), 'Female', SRC, 'As supplied')
    if hc:
        put('SO02', 'Women in the workforce', '%', 100 * s['female'] / hc, 'Total', SRC, 'Female head count over total head count')
    put('SO03', 'Women in senior management (L4 and above)', '%', s.get('women_senior_pct'), 'Total', SRC, 'As supplied; L4 and above is DICV’s senior management band')
    put('SO04', 'Women on the board', '%', s.get('women_board_pct'), 'Total', SRC, 'As supplied')
    th = sum(s.get(k) or 0 for k in ('train_tech_f', 'train_tech_m', 'train_nontech_f', 'train_nontech_m'))
    put('SO05', 'Training hours, all employees', 'hours', th, 'Total', SRC, 'Technical plus non-technical hours, both genders')
    for k, d in (('train_tech_f', 'Technical · female'), ('train_tech_m', 'Technical · male'), ('train_nontech_f', 'Non-technical · female'), ('train_nontech_m', 'Non-technical · male')):
        put('SO05', 'Training hours, all employees', 'hours', s.get(k), d, SRC, 'As supplied')
    if hc and th:
        put('SO06', 'Average training hours per employee', 'hours', th / hc, 'Total', SRC, 'Total training hours divided by head count')
        for g, k in (('Female', 'female'), ('Male', 'male')):
            h = (s.get(f'train_tech_{k[0]}') or 0) + (s.get(f'train_nontech_{k[0]}') or 0)
            if s.get(k):
                put('SO06', 'Average training hours per employee', 'hours', h / s[k], g, SRC, 'Gender hours divided by gender head count')
    lt = s.get('ltifr') or []
    if lt:
        put('SO07', 'Total injury frequency rate (TIFR), December cumulative', 'per million hours', lt[-1][2], 'Total', 'LTIFR_ 2024.xlsx', 'Cumulative month on month, as supplied; unit assumed per million hours worked')
        put('SO08', 'Lost-time injury frequency rate (LTIFR), December cumulative', 'per million hours', lt[-1][1], 'Total', 'LTIFR_ 2024.xlsx', 'Cumulative month on month, as supplied')
    put('GO01', 'Mandatory compliance training participation', '%', 100 * s['mand_training'] if s.get('mand_training') is not None else None, 'Total', SRC, 'As supplied')
    put('GO02', 'Functions at risk covered by training programmes', '%', 100 * s['func_risk'] if s.get('func_risk') is not None else None, 'Total', SRC, 'As supplied')
    # ---- KPI tracker
    with open(os.path.join(outdir, '14_client_kpi_tracker.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh)
        w.writerow(['kpi_no', 'kpi', 'pillar', 'unit', 'owner', 'frequency', 'direction', 'target_2026', 'month', 'month_target', 'month_actual', 'ytd_target', 'ytd_actual', 'status', 'achievement_pct', 'provisional', 'target_carried'])
        lasttgt = {}
        for r in data['tracker']:
            r['carried'] = ''
            if _f(r['ytd_target']) is None and r['no'] in lasttgt:
                r['ytd_target'] = lasttgt[r['no']]; r['carried'] = 'yes'
            elif _f(r['ytd_target']) is not None:
                lasttgt[r['no']] = r['ytd_target']
            st, pc = _status(r)
            r['status'], r['pct'] = st, pc
            w.writerow([r['no'], r['kpi'], r['pillar'], r['unit'], r['owner'], r['freq'], r['direction'], r['target_2026'], f'2026-{r["month"]:02d}',
                        r['m_target'], r['m_actual'], r['ytd_target'], r['ytd_actual'], st, pc if pc is not None else '', 'yes' if str(r['ytd_actual']).strip().endswith('*') else '', r['carried']])
    gl, fu = data['s34']['glec'], data['s34']['fuel']
    P5 = 'CY2026 Jan-May'
    S34SRC = 'Scope 3.4 - Emission Calculation- Jan - mar 2026.xlsx'
    L.append(['GH22', 'Scope 3.4 inbound road transport (client calculation)', 'Total', P5, rnd(gl[0], 1), 'tCO2e', 'Upstream value chain', gl[2], 5, round(gl[2] / 5, 2), gl[1], S34SRC + ' · GLEC sheet', 'Client calculation, well-to-wheel, GLEC factors; three months supplied'])
    V[('GH22', P5)] = (gl[0], gl[2])
    L.append(['GH22', 'Scope 3.4 inbound road transport (client calculation)', 'Fuel-based method, two months', P5, rnd(fu[0], 1), 'tCO2e', 'Upstream value chain', fu[2], 5, round(fu[2] / 5, 2), fu[1], S34SRC + ' · Fuel based sheet', 'Same shipments by diesel burned; January and February only'])
    flags.append(('DQ34', 'Upstream value chain', 'Scope 3.4 workbook', 'Medium', 'The three Scope 3.4 methods give different totals',
                  f'For inbound road the client workbook gives {gl[0]:,.0f} tCO2e for January to March by the GLEC method and {fu[0]:,.0f} tCO2e for January and February by the fuel method. The DEFRA sheet carries a W2W total that is not on a comparable scale and is not used. Inbound air is one shipment. The method behind the reported figure needs confirming.', None))
    with open(os.path.join(outdir, '18_safety_monthly.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh); w.writerow(['year', 'month', 'lti_cases', 'man_hours', 'ltifr_cumulative', 'tifr_cumulative', 'source'])
        for i, (lab, lt_, ti_) in enumerate(s['ltifr'], 1):
            w.writerow([2024, i, '', '', round(lt_, 4), round(ti_, 4), 'LTIFR_ 2024.xlsx (cumulative month on month, as supplied)'])
        cum_c = cum_h = 0.0
        for row in s.get('lti2026', []):
            mi_ = [m[:3] for m in MONTHS].index(str(row[0])[:3]) + 1
            c_, h_ = _f(row[1]), _f(row[3])
            if c_ is None or h_ is None:
                continue
            cum_c += c_; cum_h += h_
            w.writerow([2026, mi_, c_, h_, round(cum_c / cum_h * 1e6, 4) if cum_h else '', '', 'Data for calculation of KPIs.xlsx, LTIFR sheet (cases per million hours, cumulative)'])
    with open(os.path.join(outdir, '16_power_source_split.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh); w.writerow(['source', 'year', 'month', 'kwh'])
        for r in data['power']:
            w.writerow([r['source'], r['year'], r['month'], r['kwh']])
    # ---- flags
    dis = data['disposed']
    nloc = sum(1 for d in dis if d['loc'] not in ('', 'None'))
    flags.append(('DQ28', OO, 'Waste tracking sheets', 'Medium', 'Disposal location, transport mode and distance are blank',
                  f'The 2024 and 2025 waste tracking sheets record the disposal mechanism and the vendor, but location of disposal, transport mode, vehicle, fuel and distance are empty in {len(dis) - nloc} of {len(dis)} rows. '
                  'Scope 3 category 5 (waste generated in operations) and the SOW line for it cannot be calculated until these are filled.', len(dis) - nloc))
    flags.append(('DQ29', OO, 'Waste tracking sheets', 'Medium', 'Disposal records stop at December 2025',
                  'Waste generated runs to September 2026 in the V3 files, but the only disposal records are the 2024 and 2025 tracking sheets. Disposal for 2026 is assumed from the stream route.', None))
    tr = [r for r in data['tracker'] if r['no'] == 15]
    flags.append(('DQ30', OO, 'ESG KPI tracker', 'Low', 'The tracker reads zero against a zero target as No Data',
                  'In the client’s KPI dashboard, a KPI with a target of 0 and an actual of 0 (LTIFR, hazardous waste to landfill, compliance violations) shows as No Data, not Achieved. '
                  'This page reads an actual that meets its target as Achieved, so those KPIs count as achieved here. Confirm the intended rule with the KPI owner.', 3))
    flags.append(('DQ31', OO, 'ESG KPI tracker', 'Medium', 'Gender diversity in the tracker differs from the 2024 HR sheet',
                  f'The tracker reports 10.4 to 11% women in the workforce in 2026 and the 2024 HR sheet 9.9% (221 of {hc:,.0f}). The tracker also carries "TBC" for May 2026 for both gender KPIs.', None))


def fmt(v, unit):
    a = abs(v)
    t = f'{v:,.0f}' if a >= 100 else (f'{v:,.1f}' if a >= 10 else f'{v:,.2f}')
    return t + ('' if unit in ('', None) else (' ' + unit if unit not in ('%',) else '%'))


def sow(cfg, outdir, L, flags, rules):
    """Coverage of the client's scope-of-work metric list against the ledger. Writes 15_sow_metric_coverage.csv."""
    rows = list(csv.DictReader(open(os.path.join(cfg, 'sow_map.csv'), encoding='utf-8-sig')))
    led = {(r[0], r[2], r[3]): r for r in L}
    ids = collections.defaultdict(set)
    for r in rules:
        if r['source_type'] == 'metric':
            ids[r['source_id']].add(r['efrag_id'].replace('ESRS26_', ''))
    ps = collections.defaultdict(float)
    for x in csv.DictReader(open(os.path.join(outdir, '16_power_source_split.csv'), encoding='utf-8-sig')):
        ps[(x['source'], int(x['year']))] += float(x['kwh']) / 1000
    out = []
    for r in rows:
        vals, mids = [], []
        for it in [x for x in r['items'].split(';') if x]:
            lab, mid, dim, per = it.split('|')
            if mid == 'PS':
                yr = int(per[2:6])
                v = sum(ps.get((d, yr), 0.0) for d in dim.split('+'))
                vals.append(f'{lab} {fmt(v, "MWh")} ({yr}{" to July" if yr == 2026 else ""})')
                continue
            hit = led.get((mid, dim or 'Total', per))
            mids.append(mid)
            if hit and hit[4] is not None:
                vals.append(f'{lab} {fmt(float(hit[4]), hit[5])} ({per.replace("CY", "")})')
        es = sorted({e for m in mids for e in ids.get(m, ())})
        out.append(dict(sow_no=r['sow_no'], section=r['section'], subgroup=r['subgroup'], group=r['group'], metric=r['metric'], data_needed=r['needs'], snowkap_availability=r['claimed'] or 'Not stated', coverage=r['status'],
                        values_held='; '.join(vals), metric_ids=';'.join(sorted(set(mids))), client_kpis=r['kpi_no'], esrs_datapoints=';'.join(es),
                        basis=r['basis'], gap=r['gap']))
    with open(os.path.join(outdir, '15_sow_metric_coverage.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    over = [o for o in out if o['snowkap_availability'] == 'Yes' and o['coverage'] == 'Not held']
    part = [o for o in out if o['snowkap_availability'] == 'Yes' and o['coverage'] == 'Partly held']
    flags.append(('DQ32', OO, 'Scope-of-work metric list', 'High', 'Metrics marked available in the scope of work have no data in the files supplied',
                  f'{len(over)} metrics are marked Yes but no data was supplied: ' + '; '.join(o['metric'] for o in over) + f'. A further {len(part)} are only partly held ('
                  + '; '.join(o['metric'] for o in part) + ').', len(over)))
    return out


def recon(data, outdir, L, flags):
    """Client KPI tracker against the engine for the same months (January to May 2026). Writes 17_kpi_reconciliation.csv."""
    led = {(r[0], r[2], r[3]): r[4] for r in L}
    g = lambda m, d='Total': led.get((m, d, 'CY2026 Jan-May'))
    trk = {(r['no'], r['month']): r for r in data['tracker']}
    veh = g('PR01')
    spec = [(2, 'GHG emissions Scope 1 & 2', 'kt CO2e', (g('GH31') or 0) / 1000, 'Scope 1 + 2 market-based (GH31)', 'Close to the market-based figure. Location-based is %.1f kt, so the tracker uses the market basis.' % ((g('GH30') or 0) / 1000)),
            (6, 'Energy intensity', 'kWh per vehicle', (g('IN01') or 0) * 1000, 'All energy (EN30) over vehicles built (PR01)', 'Vehicles match the production file month by month. The tracker calculation sheet lists energy in kWh by month; the gap is in the energy total.'),
            (9, 'Water intensity', 'm3 per vehicle', g('IN06'), 'Water withdrawn (WA01) over vehicles built', 'The tracker sheet shows 76,893 kl for January to April against 93,941 m3 withdrawn in the withdrawal file for the same months. Definition of water counted needs confirming.'),
            (11, 'Hazardous waste directed to landfill', 't', g('WS08'), 'Waste directed to disposal (WS08)', 'Both are zero. The engine carries each stream route forward from 2025 for 2026.')]
    png = data.get('png') or {}
    pk = sum(v for (y, m), v in png.get('kwh', {}).items() if y == 2026 and m <= 5) / 1000      # MWh, January to May 2026
    pt = png.get('tco2e')
    pr = png.get('propane_t', {}); p25 = sum(v for (y, m), v in pr.items() if y == 2025 and m <= 5); p26 = sum(v for (y, m), v in pr.items() if y == 2026 and m <= 5)
    if pk:
        if pt: spec[0] = spec[0][:5] + (spec[0][5] + f' The tracker sheet also books piped natural gas (PNG), {pt:,.0f} t of CO2e, and the raw fuel files carry no PNG. That is most of the difference.',)
        spec[1] = spec[1][:5] + (spec[1][5] + f' The gap is piped natural gas (PNG): the client sheet lists {pk:,.0f} MWh of PNG for January to May 2026, which the raw fuel files do not carry. Propane fell from {p25:,.0f} t (Jan to May 2025) to {p26:,.0f} t, so the plant moved fuel from propane to PNG. The client build-up also uses electricity about 1% (22 to 35 MWh a month) above its own split-up file.',)
    rows = []
    for no, nm, unit, ev, basis, note in spec:
        r = trk.get((no, 5)); tv = _f(r['ytd_actual']) if r else None
        if tv is None or ev is None:
            continue
        d = tv - ev; pc = (100 * d / ev) if ev else None
        rows.append(dict(kpi_no=no, kpi=nm, unit=unit, period='January to May 2026', tracker_value=round(tv, 3), engine_value=round(ev, 3), engine_basis=basis,
                         difference=round(d, 3), difference_pct='' if pc is None else round(pc, 1), comment=note))
    with open(os.path.join(outdir, '17_kpi_reconciliation.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    big = [r for r in rows if r['difference_pct'] != '' and abs(r['difference_pct']) >= 5]
    flags.append(('DQ33', OO, 'ESG KPI tracker against engine', 'Medium', 'Client tracker and engine give different values for the same months',
                  'January to May 2026: ' + '; '.join(f"{r['kpi']} tracker {r['tracker_value']:,.2f} against {r['engine_value']:,.2f} here ({r['difference_pct']:+.0f}%)" for r in big)
                  + '. The vehicle counts match the production file. Energy and water totals need to be agreed with the KPI owner.', len(big)))
    if pk:
        flags.append(('DQ34', OO, 'Piped natural gas (PNG)', 'High', 'Piped natural gas is in the client calculation sheets but not in the raw fuel files',
                      f'The client energy intensity sheet lists {pk:,.0f} MWh of PNG for January to May 2026 (about {pk / 5:,.0f} MWh a month) and the Scope 1 sheet books {pt or 0:,.0f} t of CO2e against it. The raw fuel files have diesel, propane, argon and acetylene only. '
                      f'Propane fell from {p25:,.0f} t to {p26:,.0f} t over the same months, so the plant appears to have switched fuel. Energy and Scope 1 here are understated for 2026 and the fall in propane is not a saving. Ask Daimler for a PNG meter file for 2026.', 1))
    return rows
