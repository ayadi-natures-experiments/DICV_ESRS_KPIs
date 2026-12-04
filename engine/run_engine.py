#!/usr/bin/env python3
"""
DICV multi-framework mapping engine.

Reads   - the ESRS crossmap workbook (datapoint spine + framework sheets)
        - DICV own-operations live data, supplier data (current + previous), location data
        - the value-chain exposure analysis (zip) for its 28-risk register
        - config/: mapping_rules.csv, risk_rules.csv, factors.json
Writes  - numbered CSVs plus run_summary.json into --out

Nothing about a framework is hard-coded here: every framework link is read from the
crossmap row of the ESRS datapoint a rule points to. Change a rule in config/ and re-run.
"""
import argparse, collections, csv, io, json, os, re, sys, zipfile
import openpyxl

MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
          'September', 'October', 'November', 'December']
MIDX = {m: i + 1 for i, m in enumerate(MONTHS)}


# ----------------------------------------------------------------------------- helpers
def num(v):
    if v is None:
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace('\xa0', '').strip()
    if not s:
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def txt(v):
    return '' if v is None else str(v).replace('\xa0', ' ').strip()


class Sheet:
    """A worksheet as header + rows, tolerant of duplicate and blank header names."""

    def __init__(self, ws):
        it = ws.iter_rows(values_only=True)
        self.header = [txt(c) for c in next(it)]
        while self.header and not self.header[-1]:
            self.header.pop()
        n = len(self.header)
        self.rows = []
        for r in it:
            r = list(r[:n]) + [None] * (n - len(r))
            if any(c is not None and txt(c) != '' for c in r):
                self.rows.append(r)

    def col(self, name, last=True):
        idx = [i for i, h in enumerate(self.header) if h == name]
        if not idx:
            raise KeyError(name)
        return idx[-1] if last else idx[0]

    def has(self, name):
        return name in self.header

    def dup_headers(self):
        c = collections.Counter(h for h in self.header)
        return sorted(k for k, v in c.items() if v > 1 or k == '')


def load_book(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    return {ws.title: Sheet(ws) for ws in wb.worksheets if ws.max_row and ws.max_row > 0
            and ws.max_column and ws.max_column > 0 and _nonempty(ws)}


def _nonempty(ws):
    for r in ws.iter_rows(values_only=True, max_row=1):
        return any(c is not None for c in r)
    return False


def write_csv(path, header, rows):
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            w.writerow(['' if c is None else c for c in r])
    return len(rows)


def rnd(v, d=2):
    return None if v is None else round(v, d)


# ----------------------------------------------------------------------------- periods
def periods_for(year, month, ytd_last):
    """Reporting periods a (calendar year, month number) belongs to."""
    out = []
    if year in (2024, 2025):
        out.append(f'CY{year}')
    if year == 2026 and month <= ytd_last:
        out.append(f'CY2026 Jan-{MONTHS[ytd_last - 1][:3]}')
    fy = year if month >= 4 else year - 1
    if fy in (2024, 2025):
        out.append(f'FY{fy}-{str(fy + 1)[2:]}')
    return out


def period_months(p, ytd_last):
    if p.startswith('CY2026'):
        return ytd_last
    return 12


class Agg:
    """value[(metric, dimension, period)] plus the set of months that carried data."""

    def __init__(self, ytd_last):
        self.v = collections.defaultdict(float)
        self.m = collections.defaultdict(set)
        self.n = collections.Counter()
        self.ytd = ytd_last

    def add(self, metric, dim, year, month, value, count=True):
        for p in periods_for(year, month, self.ytd):
            self.v[(metric, dim, p)] += value
            self.m[(metric, p)].add((year, month))
            if count:
                self.n[(metric, p)] += 1


# ----------------------------------------------------------------------------- own operations
def own_operations(live, factors, flags):
    ytd = factors['ytd_2026_last_month']
    A = Agg(ytd)
    GJ = factors['GJ_per_MWh']

    def ym(sh, r):
        return int(num(r[sh.col('year', last=False)])), MIDX[txt(r[sh.col('month', last=False)])]

    # --- stationary fuel (diesel): energy in GJ and tCO2e straight from the source system
    s = live['FuelStationaryCombustion']
    ce, cg, cp = s.col('emission_Fuel_Stationary_Combustion'), s.col('kpi_Fuel_Quality_multiply_by_Quantity_energy'), s.col('Point_of_Consumption')
    for r in s.rows:
        y, m = ym(s, r)
        A.add('S1_STATIONARY', txt(r[cp]), y, m, num(r[ce]))
        A.add('E_STATIONARY', txt(r[cp]), y, m, num(r[cg]) / GJ)
    # --- mobile fuel: litres -> MWh with factors.json, tCO2e from the source system
    s = live['FuelMobileCombustion']
    ce, cq, cf = s.col('Fuel_Mobile_Combustion'), s.col('Fuel_Consumed'), s.col('Fuel_Type')
    for r in s.rows:
        y, m = ym(s, r)
        f = factors['mobile_fuel'][txt(r[cf])]
        mwh = num(r[cq]) * f['density_kg_per_l'] / 1000 * f['ncv_gj_per_t'] / GJ
        A.add('S1_MOBILE', txt(r[cf]), y, m, num(r[ce]))
        A.add('E_MOBILE', txt(r[cf]), y, m, mwh)
    # --- auxiliary gases (propane, acetylene, argon-CO2)
    s = live['Fuel_Auxiliary']
    ce, cg, ct = s.col('emission_Fuel_Auxiliary'), s.col('kpi_Fuel_Quality_multiply_by_Quantity_energy'), s.col('Auxiliary_Fuel_Gas_Type')
    for r in s.rows:
        y, m = ym(s, r)
        g = txt(r[ct])
        A.add('S1_AUX', g, y, m, num(r[ce]))
        if g not in factors['non_energy_aux_gases']:
            A.add('E_AUX', g, y, m, num(r[cg]) / GJ)
    # --- fugitive
    s = live['Fugitive']
    ce, cg, cq = s.col('emission_fugitive_tco2e'), s.col('Gas_Type'), s.col('kpi_quantity_in_kg')
    for r in s.rows:
        y, m = ym(s, r)
        A.add('S1_FUGITIVE', txt(r[cg]), y, m, num(r[ce]))
        A.add('FUG_KG', txt(r[cg]), y, m, num(r[cq]))
    ids = collections.Counter(txt(r[s.col('Unique_Identifier')]) for r in s.rows)
    dup = sum(1 for v in ids.values() if v > 1)
    if dup:
        flags.append(('DQ01', 'Own operations', 'Fugitive', 'Medium', 'Record IDs are not unique',
                      f'{dup} Unique_Identifier values are shared by two rows (different gases in the same month). '
                      'Totals are unaffected, but an ID cannot be traced to one record.', dup))
    # --- grid electricity + monthly grid factor
    s = live['Grid electricity']
    ck, ce, cf = s.col('Total_Grid_Electricity_Consumed_kWh'), s.col('emission_Grid_Electricity'), s.col('emission_factor_Grid_Electricity')
    grid_ef = {}
    for r in s.rows:
        y, m = ym(s, r)
        grid_ef[(y, m)] = num(r[cf])
        A.add('EL_GRID', 'Grid (TNEB)', y, m, num(r[ck]) / 1000)
        A.add('S2_GRID', 'Grid (TNEB)', y, m, num(r[ce]))
        A.add('S2_LB', 'Grid (TNEB)', y, m, num(r[ck]) * num(r[cf]), count=False)
    latest_ef = grid_ef[max(grid_ef)]
    nz = sorted(k for k in grid_ef if any(num(r[ck]) > 0 and ym(s, r) == k for r in s.rows))
    flags.append(('DQ02', 'Own operations', 'Grid electricity', 'Medium', 'Grid electricity is zero in all but three months',
                  f'Grid consumption is recorded only for {", ".join(MONTHS[m-1][:3]+" "+str(y) for y, m in nz)}; '
                  f'the other {len(grid_ef)-len(nz)} months are zero. The exposure analysis states 100% renewable power '
                  'since February 2025; the data shows zero grid power from April 2024. Confirm which is right, and whether '
                  'zeros are true zeros or missing bills.', len(grid_ef) - len(nz)))
    # --- purchased renewable electricity
    s = live['ppa_renewable']
    ck, ci, cpv = s.col('Units_of_Power_Purchased'), s.col('Contractual_Instrument_Type'), s.col('PPA_Provider_Name')
    ccert = s.col('Certificate_Number')
    blank_cert = blank_prov = tiny = 0
    opex_lb = collections.defaultdict(float)
    for r in s.rows:
        y, m = ym(s, r)
        kwh = num(r[ck])
        ef = grid_ef.get((y, m), latest_ef)
        A.add('EL_PPA', txt(r[ci]), y, m, kwh / 1000)
        A.add('S2_LB', txt(r[ci]), y, m, kwh * ef)
        blank_cert += txt(r[ccert]) == ''
        blank_prov += txt(r[cpv]) == ''
        tiny += 0 < kwh < 1
        if 'OPEX' in txt(r[cpv]).upper():
            for p in periods_for(y, m, ytd):
                opex_lb[p] += kwh * ef
    flags.append(('DQ03', 'Own operations', 'ppa_renewable', 'High', 'No certificate evidence behind the zero market-based Scope 2',
                  f'Certificate_Number is blank on {blank_cert} of {len(s.rows)} rows, Renewable_Share_Percentage on all, and the provider '
                  f'name on {blank_prov}. Market-based Scope 2 of zero rests on these contracts; without instrument evidence an assurer '
                  'will fall back to the location-based figure.', blank_cert))
    if tiny:
        flags.append(('DQ04', 'Own operations', 'ppa_renewable', 'Low', 'Placeholder-sized electricity entries',
                      f'{tiny} rows record less than 1 kWh purchased (e.g. 0.1). They do not move totals but look like placeholders.', tiny))
    # --- on-site solar
    s = live['Captive_Technology_Renewable']
    ck = s.col('Energy_Consumed_kWh')
    for r in s.rows:
        y, m = ym(s, r)
        A.add('EL_CAPTIVE', txt(r[s.col('Technology_Type')]), y, m, num(r[ck]) / 1000)
    # --- hazardous waste
    s = live['Waste_Generated']
    cq, cs, cu = s.col('Quantity_Generated'), s.col('Waste_Type_Stream'), s.col('UDF_1')
    zero = 0
    cats = collections.Counter()
    for r in s.rows:
        y, m = ym(s, r)
        A.add('WASTE_HAZ', txt(r[cs]), y, m, num(r[cq]))
        zero += num(r[cq]) == 0
        cats[txt(r[s.col('Waste_Category')])] += 1
    flags.append(('DQ05', 'Own operations', 'Waste_Generated', 'High', 'Waste data is hazardous-only and has no treatment route',
                  f'All {len(s.rows)} rows are category {", ".join(cats)}. There is no non-hazardous waste and no recovery / disposal '
                  f'route, so total waste and the diverted / disposed split cannot be reported. {zero} rows ({zero*100//len(s.rows)}%) are zero. '
                  'No 2026 waste is loaded.', len(s.rows)))
    # --- downstream transport
    s = live['Downstream_Road']
    ce, cst = s.col('emission_Downstream_Road_Transport'), s.col('Customer_Location_City')
    dummy = sum(1 for r in s.rows if 'Dummy' in txt(r[s.col('Remarks')]))
    load = collections.Counter(txt(r[s.col('Load_Type')]) for r in s.rows)
    for r in s.rows:
        y, m = ym(s, r)
        A.add('S3_ROAD', 'Road', y, m, num(r[ce]))
        A.add('S3_ROAD_STATE', txt(r[cst]), y, m, num(r[ce]), count=False)
        A.add('ROAD_KM', 'Road', y, m, num(r[s.col('kpi_distance_travelled_in_km')]), count=False)
    road_n = len(s.rows)
    s = live['Downstream_Rail']
    ce = s.col('emission_Downstream_Rail_Transport')
    dist = collections.Counter(num(r[s.col('Distance_Between_Legs_km')]) for r in s.rows)
    for r in s.rows:
        y, m = ym(s, r)
        A.add('S3_RAIL', 'Rail', y, m, num(r[ce]))
    flags.append(('DQ06', 'Downstream', 'Downstream_Road / Downstream_Rail', 'Medium', 'Delivery data is three months and partly placeholder',
                  f'Road ({road_n} rows) and rail ({len(s.rows)} rows) cover January-March 2026 only. Every rail row carries the same '
                  f'distance ({list(dist)[0]:g} km) and weight (5 t); {dummy} road rows have a dummy route code; every road row is '
                  f'load type "{list(load)[0]}" with no weight. Usable as an estimate, not as a year.', road_n + len(s.rows)))
    flags.append(('DQ07', 'Downstream', 'Downstream_Road / Downstream_Rail', 'Medium', 'Scope 3 category needs confirming',
                  'The sheets are labelled downstream. Under the GHG Protocol, outbound delivery that DICV pays for is category 4 '
                  '(upstream transportation and distribution); category 9 applies only where the customer pays. Rail rows say '
                  'Managed_By = Self.', None))
    # --- structural issues in the workbook
    structural = []
    for name, sh in live.items():
        d = sh.dup_headers()
        if d:
            structural.append(f'{name}: {", ".join(x or "(blank header)" for x in d[:6])}{"…" if len(d) > 6 else ""}')
    if structural:
        flags.append(('DQ08', 'Own operations', 'Workbook structure', 'Low', 'Duplicate or blank column headers',
                      'Columns with repeated or blank names, which break name-based loads: ' + ' | '.join(structural)
                      + '. The engine reads the last occurrence of each name.', len(structural)))
    ev = []
    for name, sh in live.items():
        for cn in ('Evidence_Reference', 'Evidence_Ref'):
            if sh.has(cn):
                c = sh.col(cn)
                b = sum(1 for r in sh.rows if txt(r[c]) == '')
                ev.append((name, b, len(sh.rows)))
                break
    ev_x = [e for e in ev if e[0] != 'Downstream_Road']
    tb, tn = sum(e[1] for e in ev_x), sum(e[2] for e in ev_x)
    flags.append(('DQ09', 'Own operations', 'All sheets except road deliveries', 'High', 'No evidence reference outside road deliveries',
                  f'{tb} of {tn} rows across {len(ev_x)} sheets carry no evidence reference, and Data_Source_Type is mostly "NA". '
                  'Road deliveries are the exception (invoice numbers on most rows). Status is "approved" throughout, but an assurer '
                  'needs the document behind each figure.', tb))
    return A, grid_ef, opex_lb


def build_ledger(A, factors, opex_lb):
    """Compose reportable metrics from the raw aggregates. Returns ledger rows + lookup."""
    ytd = factors['ytd_2026_last_month']
    periods = ['CY2024', 'CY2025', f'CY2026 Jan-{MONTHS[ytd-1][:3]}', 'FY2024-25', 'FY2025-26']
    kyoto_x = set(factors['kyoto_excluded_gases'])
    petro = set(factors['petroleum_aux_gases'])
    other = set(factors['other_fossil_aux_gases'])

    def tot(metric, p, dims=None):
        return sum(v for (m, d, pp), v in A.v.items() if m == metric and pp == p and (dims is None or d in dims))

    def months(p, *metrics):
        return min(len(A.m.get((m, p), ())) for m in metrics)

    def rows_n(p, *metrics):
        return sum(A.n.get((m, p), 0) for m in metrics)

    L = []       # ledger rows
    V = {}       # (metric_id, period) -> value

    def put(mid, name, unit, boundary, p, value, dim, src, method, comps):
        mw = months(p, *comps)
        if mw == 0:
            value = None            # no rows for this period: absent, not zero
        L.append([mid, name, dim, p, rnd(value, 3), unit, boundary, mw, period_months(p, ytd),
                  rnd(mw / period_months(p, ytd), 2), rows_n(p, *comps), src, method])
        if dim == 'Total' and value is not None:
            V[(mid, p)] = (value, mw)

    for p in periods:
        e_stat, e_mob = tot('E_STATIONARY', p), tot('E_MOBILE', p)
        e_prop, e_other = tot('E_AUX', p, petro), tot('E_AUX', p, other)
        grid, ppa, cap = tot('EL_GRID', p), tot('EL_PPA', p), tot('EL_CAPTIVE', p)
        fuels_petro = e_stat + e_mob + e_prop
        fossil = fuels_petro + e_other + grid
        renew = ppa + cap
        total = fossil + renew
        fuel_c = ('E_STATIONARY', 'E_MOBILE', 'E_AUX')
        el_c = ('EL_GRID', 'EL_PPA', 'EL_CAPTIVE')
        OO = 'Own operations'
        put('EN30', 'Total energy consumption', 'MWh', OO, p, total, 'Total', 'Fuel + electricity sheets', 'Fossil + renewable', fuel_c + el_c)
        put('EN13', 'Energy consumption from fossil sources', 'MWh', OO, p, fossil, 'Total', 'Fuel sheets + Grid electricity', 'Fuels + grid electricity', fuel_c + ('EL_GRID',))
        put('EN14', 'Energy consumption from nuclear sources', 'MWh', OO, p, 0.0, 'Total', 'None', 'No nuclear source identified; grid not split', ('EL_GRID',))
        put('EN22', 'Energy consumption from renewable sources', 'MWh', OO, p, renew, 'Total', 'ppa_renewable + Captive_Technology_Renewable', 'Purchased renewable + on-site solar', ('EL_PPA', 'EL_CAPTIVE'))
        put('EN05', 'Fuel consumption from coal and coal products', 'MWh', OO, p, 0.0, 'Total', 'Fuel sheets', 'No coal in fuel data', fuel_c)
        put('EN10', 'Fuel consumption from crude oil and petroleum products', 'MWh', OO, p, fuels_petro, 'Total', 'FuelStationaryCombustion + FuelMobileCombustion + Fuel_Auxiliary', 'Diesel + gasoline + propane', fuel_c)
        put('EN10', 'Fuel consumption from crude oil and petroleum products', 'MWh', OO, p, e_stat, 'Stationary diesel', 'FuelStationaryCombustion', 'Source-system GJ / 3.6', ('E_STATIONARY',))
        put('EN10', 'Fuel consumption from crude oil and petroleum products', 'MWh', OO, p, e_mob, 'Mobile diesel and gasoline', 'FuelMobileCombustion', 'Litres x density x heat value (factors.json)', ('E_MOBILE',))
        put('EN10', 'Fuel consumption from crude oil and petroleum products', 'MWh', OO, p, e_prop, 'Propane', 'Fuel_Auxiliary', 'Source-system GJ / 3.6', ('E_AUX',))
        put('EN07', 'Fuel consumption from natural gas', 'MWh', OO, p, 0.0, 'Total', 'Fuel sheets', 'No natural gas in fuel data', fuel_c)
        put('EN11', 'Fuel consumption from other fossil sources', 'MWh', OO, p, e_other, 'Total', 'Fuel_Auxiliary', 'Acetylene, source-system GJ / 3.6', ('E_AUX',))
        put('EN12', 'Purchased electricity from fossil sources (grid)', 'MWh', OO, p, grid, 'Total', 'Grid electricity', 'kWh / 1000', ('EL_GRID',))
        put('EN20', 'Purchased renewable electricity (PPA and green tariff)', 'MWh', OO, p, ppa, 'Total', 'ppa_renewable', 'kWh / 1000', ('EL_PPA',))
        for d in sorted({d for (m, d, pp) in A.v if m == 'EL_PPA' and pp == p}):
            put('EN20', 'Purchased renewable electricity (PPA and green tariff)', 'MWh', OO, p, tot('EL_PPA', p, {d}), d, 'ppa_renewable', 'kWh / 1000', ('EL_PPA',))
        put('EN21', 'On-site solar electricity consumed', 'MWh', OO, p, cap, 'Total', 'Captive_Technology_Renewable', 'kWh / 1000', ('EL_CAPTIVE',))
        put('EN40', 'Renewable energy production (on-site solar)', 'MWh', OO, p, cap, 'Total', 'Captive_Technology_Renewable', 'Consumed kWh; exports blank', ('EL_CAPTIVE',))
        put('EN31', 'Renewable share of total energy', '%', OO, p, 100 * renew / total if total else 0, 'Total', 'Derived', 'EN22 / EN30', fuel_c + el_c)
        put('EN32', 'Renewable share of electricity', '%', OO, p, 100 * renew / (renew + grid) if renew + grid else 0, 'Total', 'Derived', '(EN20 + EN21) / all electricity', el_c)
        put('EN33', 'Non-renewable share of total energy', '%', OO, p, 100 * fossil / total if total else 0, 'Total', 'Derived', 'EN13 / EN30', fuel_c + el_c)

        s1 = {k: tot(k, p) for k in ('S1_STATIONARY', 'S1_MOBILE', 'S1_FUGITIVE', 'S1_AUX')}
        s1_total = sum(s1.values())
        s1c = tuple(s1)
        put('GH01', 'Gross Scope 1 GHG emissions (as recorded)', 'tCO2e', OO, p, s1_total, 'Total', 'Four Scope 1 sheets', 'Sum of source-system tCO2e', s1c)
        for k, lab in (('S1_STATIONARY', 'Stationary combustion (diesel)'), ('S1_MOBILE', 'Mobile combustion'),
                       ('S1_FUGITIVE', 'Fugitive refrigerants'), ('S1_AUX', 'Process and auxiliary gases')):
            put('GH01', 'Gross Scope 1 GHG emissions (as recorded)', 'tCO2e', OO, p, s1[k], lab, k, 'Source-system tCO2e', (k,))
        for d in sorted({d for (m, d, pp) in A.v if m == 'S1_STATIONARY' and pp == p}):
            put('GH01a', 'Scope 1 stationary diesel by point of use', 'tCO2e', OO, p, tot('S1_STATIONARY', p, {d}), d, 'FuelStationaryCombustion', 'Source-system tCO2e', ('S1_STATIONARY',))
        for d in sorted({d for (m, d, pp) in A.v if m == 'S1_FUGITIVE' and pp == p}):
            put('GH02', 'Fugitive emissions by gas', 'tCO2e', OO, p, tot('S1_FUGITIVE', p, {d}), d, 'Fugitive', 'kg x GWP in source system', ('S1_FUGITIVE',))
        r22 = tot('S1_FUGITIVE', p, kyoto_x)
        put('GH03', 'Scope 1 excluding R-22 (GHG Protocol basket)', 'tCO2e', OO, p, s1_total - r22, 'Total', 'Derived', 'GH01 minus R-22', s1c)
        put('GH04', 'R-22 (HCFC, ozone-depleting) topped up', 'kg', OO, p, tot('FUG_KG', p, kyoto_x), 'Total', 'Fugitive', 'kg recorded', ('S1_FUGITIVE',))
        put('GH04t', 'R-22 expressed as CO2e', 'tCO2e', OO, p, r22, 'Total', 'Fugitive', 'kg x 1960', ('S1_FUGITIVE',))
        put('GH05', 'Share of Scope 1 under the EU ETS', '%', OO, p, 0.0, 'Total', 'Daimler_location_data', 'Single facility in India', s1c)
        lb, mb = tot('S2_LB', p), tot('S2_GRID', p)
        put('GH10', 'Gross Scope 2 GHG emissions, location-based', 'tCO2e', OO, p, lb, 'Total', 'Grid electricity + ppa_renewable', 'All purchased kWh x monthly grid factor', ('EL_GRID', 'EL_PPA'))
        put('GH10x', 'Of which on-site third-party solar (OPEX Solar), if treated as grid-delivered', 'tCO2e', OO, p, opex_lb.get(p, 0.0), 'Total', 'ppa_renewable', 'Sensitivity: remove if direct-line supply', ('EL_PPA',))
        put('GH11', 'Gross Scope 2 GHG emissions, market-based', 'tCO2e', OO, p, mb, 'Total', 'Grid electricity + ppa_renewable', 'As recorded: PPA and green tariff at zero', ('EL_GRID', 'EL_PPA'))
        put('GH30', 'Scope 1 + 2 (location-based)', 'tCO2e', OO, p, s1_total + lb, 'Total', 'Derived', 'GH01 + GH10', s1c + ('EL_GRID', 'EL_PPA'))
        put('GH31', 'Scope 1 + 2 (market-based)', 'tCO2e', OO, p, s1_total + mb, 'Total', 'Derived', 'GH01 + GH11', s1c + ('EL_GRID', 'EL_PPA'))
        put('GH40', 'Biogenic CO2 from biomass', 'tCO2e', OO, p, 0.0, 'Total', 'Fuel sheets', 'No biomass fuel recorded', s1c)
        road, rail = tot('S3_ROAD', p), tot('S3_RAIL', p)
        DS = 'Downstream value chain'
        put('GH20', 'Scope 3: vehicle deliveries by road and rail', 'tCO2e', DS, p, road + rail, 'Total', 'Downstream_Road + Downstream_Rail', 'Source-system tCO2e', ('S3_ROAD', 'S3_RAIL'))
        put('GH20', 'Scope 3: vehicle deliveries by road and rail', 'tCO2e', DS, p, road, 'Road', 'Downstream_Road', 'Source-system tCO2e', ('S3_ROAD',))
        put('GH20', 'Scope 3: vehicle deliveries by road and rail', 'tCO2e', DS, p, rail, 'Rail', 'Downstream_Rail', 'Source-system tCO2e', ('S3_RAIL',))
        for d in sorted({d for (m, d, pp) in A.v if m == 'S3_ROAD_STATE' and pp == p}):
            put('GH21', 'Road delivery emissions by destination state', 'tCO2e', DS, p, tot('S3_ROAD_STATE', p, {d}), d, 'Downstream_Road', 'Source-system tCO2e', ('S3_ROAD',))
        w = tot('WASTE_HAZ', p)
        put('WS02', 'Hazardous waste generated', 't', OO, p, w, 'Total', 'Waste_Generated', 'Sum of tonnes', ('WASTE_HAZ',))
        for d in sorted({d for (m, d, pp) in A.v if m == 'WASTE_HAZ' and pp == p}):
            put('WS01', 'Hazardous waste by stream', 't', OO, p, tot('WASTE_HAZ', p, {d}), d, 'Waste_Generated', 'Sum of tonnes', ('WASTE_HAZ',))
        if months(p, 'WASTE_HAZ'):
            V[('WS01', p)] = (w, months(p, 'WASTE_HAZ'))
    # year-on-year change (a calendar-year pair)
    if ('GH31', 'CY2024') in V and ('GH31', 'CY2025') in V:
        d = V[('GH31', 'CY2025')][0] - V[('GH31', 'CY2024')][0]
        L.append(['GH50', 'Change in Scope 1 + 2 (market-based), CY2024 to CY2025', 'Total', 'CY2025', rnd(d, 3), 'tCO2e', 'Own operations',
                  12, 12, 1.0, None, 'Derived', 'GH31 CY2025 minus GH31 CY2024'])
        V[('GH50', 'CY2025')] = (d, 12)
        comp = [('Scope 1: stationary diesel', tot('S1_STATIONARY', 'CY2025') - tot('S1_STATIONARY', 'CY2024')),
                ('Scope 1: process and auxiliary gases', tot('S1_AUX', 'CY2025') - tot('S1_AUX', 'CY2024')),
                ('Scope 1: refrigerant top-ups', tot('S1_FUGITIVE', 'CY2025') - tot('S1_FUGITIVE', 'CY2024')),
                ('Scope 1: company vehicles', tot('S1_MOBILE', 'CY2025') - tot('S1_MOBILE', 'CY2024')),
                ('Scope 2 market-based: purchased power', V[('GH11', 'CY2025')][0] - V[('GH11', 'CY2024')][0])]
        for lab, v in comp:
            L.append(['GH51', 'Change in Scope 1 + 2 (market-based) by source, CY2024 to CY2025', lab, 'CY2025', rnd(v, 3), 'tCO2e', 'Own operations', 12, 12, 1.0, None,
                      'Derived', 'Year-on-year change per source. Which action caused it (a cut in use, a fuel switch or lower output) is for DICV to say.'])
        L.append(['GH51', 'Change in Scope 1 + 2 (market-based) by source, CY2024 to CY2025', 'Total', 'CY2025', rnd(sum(v for _, v in comp), 3), 'tCO2e', 'Own operations', 12, 12, 1.0, None,
                  'Derived', 'Sum of the five sources; equals GH50.'])
        V[('GH51', 'CY2025')] = (sum(v for _, v in comp), 12)
    return L, V, periods


# ----------------------------------------------------------------------------- suppliers
SUP_SHEETS = {  # canonical name -> (aliases, emission col, scope, energy kWh col or None)
    'Grid electricity':        (('Grid_Electricity', 'Grid'), 'kpi_em_Grid_Electricity', 2, 'Total_Grid_Electricity_Consumed_kWh'),
    'PPA renewable':           (('PPA Renewable', 'Ppa_Renewable'), 'kpi_em_powerpurchased_ppa_renewable', 2, 'Units_of_Power_Purchased'),
    'PPA non-renewable':       (('Non_Renewable',), 'kpi_em_powerpurchased_ppa_non_renewable', 2, 'Units_of_Power_Purchased'),
    'Captive renewable':       (('Captive_Technology_Renewable',), 'kpi_em_captive_technology_renewable', 0, 'Energy_Consumed_kWh'),
    'Stationary fuel':         (('FuelStationaryCombustion',), 'kpi_em_Fuel_Stationary_Combustion', 1, None),
    'Mobile fuel':             (('FuelMobileCombustion',), 'kpi_em_Fuel_Mobile_Combustion', 1, None),
    'Captive power fuel':      (('Captive_Fuel',), 'kpi_em_Captive_Fuel', 1, None),
    'Auxiliary gases':         (('Aux_fuel', 'Fuel_Auxiliary'), 'kpi_em_Fuel_Auxiliary', 1, None),
    'Water-heating fuel':      (('fuel_heating_water', 'Fuel_HeatingWater'), 'kpi_em_Fuel_Heating_Water', 1, None),
}


def pick(book, aliases):
    for a in aliases:
        if a in book:
            return book[a]
    return None


def suppliers(sup, sup_prev, loc, factors, flags):
    master = {}
    s = loc['Supplier']
    for r in s.rows:
        master[txt(r[s.col('code')])] = (txt(r[s.col('Supplier name')]), txt(r[s.col('Supplier location')]), txt(r[s.col('pincode')]))
    fac = collections.defaultdict(lambda: collections.defaultdict(float))
    fac_sheets = collections.defaultdict(set)
    fac_months = collections.defaultdict(set)
    fac_status = collections.defaultdict(collections.Counter)
    fac_name = {}
    tot = collections.defaultdict(float)
    status_all = collections.Counter()
    dup_ids = 0
    screen_rows = 0
    screen_over = 0.0
    screen_who = collections.Counter()
    no_ef = collections.Counter()
    units = collections.Counter()
    ncv_max = factors['supplier_ncv_screen_max_gj_per_t']
    sheet_rows = {}
    for name, (aliases, ecol, scope, kcol) in SUP_SHEETS.items():
        sh = pick(sup, aliases)
        if sh is None:
            continue
        sheet_rows[name] = len(sh.rows)
        ce, cy, cm = sh.col(ecol), sh.col('year', last=False), sh.col('month', last=False)
        cf, cs = sh.col('Facility_ID'), sh.col('status')
        cn = sh.col('supplier name', last=False) if sh.has('supplier name') else 0
        ids = collections.Counter(txt(r[sh.col('Unique_Identifier')]) for r in sh.rows)
        dup_ids += sum(v - 1 for v in ids.values() if v > 1)
        modal = {}
        if name == 'Stationary fuel':
            cncv, cft, ct, cef = sh.col('kpi_Fuel_Quality_Grade_GJ_per_Tonne'), sh.col('Fuel_Type'), sh.col('kpi_fuel_quantity_in_tonne'), sh.col('kpi_emf_Fuel_Quality_Grade')
            by = collections.defaultdict(collections.Counter)
            for r in sh.rows:
                if 0 < num(r[cncv]) <= ncv_max:
                    by[txt(r[cft]).lower()][num(r[cncv])] += 1
            modal = {k: v.most_common(1)[0][0] for k, v in by.items()}
            for r in sh.rows:
                units[txt(r[sh.col('Unit_of_Fuel_consumed')])] += 1
        for r in sh.rows:
            y = int(num(r[cy]))
            f = txt(r[cf])
            em = num(r[ce])
            em_s = em
            if name == 'Stationary fuel':
                if num(r[cncv]) > ncv_max:
                    em_s = num(r[ct]) * modal.get(txt(r[cft]).lower(), 43.0) * num(r[cef]) / 1000
                    screen_rows += 1
                    screen_over += em - em_s
                    screen_who[txt(r[cn])] += 1
                if txt(r[ce]) == '':
                    no_ef[txt(r[cft])] += 1
            st = txt(r[cs])
            status_all[st] += 1
            fac_sheets[f].add(name)
            fac_status[f][st] += 1
            fac_name[f] = txt(r[cn])
            if y == 2024:
                fac_months[f].add(txt(r[cm]))
            k = f'S{scope}' if scope else None
            if k:
                fac[f][(y, k)] += em
                fac[f][(y, k + '_screened')] += em_s
                tot[(y, k)] += em
                tot[(y, k + '_screened')] += em_s
                if st == 'approved':
                    tot[(y, k + '_approved')] += em_s
            if kcol:
                kwh = num(r[sh.col(kcol)])
                key = {'Grid electricity': 'grid_mwh', 'PPA renewable': 'ren_mwh', 'Captive renewable': 'ren_mwh',
                       'PPA non-renewable': 'nonren_mwh'}[name]
                fac[f][(y, key)] += kwh / 1000
                tot[(y, key)] += kwh / 1000
    reporting = set(fac_sheets)
    n_master = len(master)
    in_master = reporting & set(master)
    # ---- per-plant roll-up (CY2024, the one full supplier year)
    roll = []
    for code, (nm, locn, pin) in sorted(master.items()):
        d = fac.get(code, {})
        rep = code in reporting
        s1, s2 = d.get((2024, 'S1_screened'), 0.0), d.get((2024, 'S2'), 0.0)
        el = d.get((2024, 'grid_mwh'), 0) + d.get((2024, 'ren_mwh'), 0) + d.get((2024, 'nonren_mwh'), 0)
        roll.append([code, nm, locn, pin, 'Yes' if rep else 'No', len(fac_sheets.get(code, ())),
                     '; '.join(sorted(fac_sheets.get(code, ()))), len(fac_months.get(code, ())),
                     rnd(d.get((2024, 'grid_mwh'), 0), 1), rnd(d.get((2024, 'ren_mwh'), 0), 1), rnd(d.get((2024, 'nonren_mwh'), 0), 1),
                     rnd(100 * d.get((2024, 'ren_mwh'), 0) / el, 1) if el else None,
                     rnd(d.get((2024, 'S1'), 0), 1), rnd(s1, 1), rnd(s2, 1), rnd(s1 + s2, 1),
                     'Yes' if abs(d.get((2024, 'S1'), 0) - s1) > 0.5 else 'No',
                     '; '.join(f'{k}:{v}' for k, v in sorted(fac_status.get(code, {}).items()))])
    # ---- flags
    flags.append(('DQ10', 'Suppliers', 'All sheets', 'High', 'Fewer than half of supplier plants report',
                  f'{len(in_master)} of {n_master} supplier plants in the location file ({len(in_master)*100//n_master}%) have any energy return. '
                  f'Calendar 2024 is the only near-complete year; 2025 and 2026 hold a handful of plants.', n_master - len(in_master)))
    if screen_rows:
        flags.append(('DQ11', 'Suppliers', 'FuelStationaryCombustion', 'High', 'Heat value entered as quantity inflates supplier emissions',
                      f'{screen_rows} rows carry a fuel heat value above {ncv_max} GJ/t (the quantity was typed into the fuel-quality field): '
                      + ', '.join(f'{k} ({v} rows)' for k, v in screen_who.most_common(3))
                      + f'. They overstate supplier Scope 1 by about {screen_over:,.0f} tCO2e. The engine reports both the recorded and the screened total.',
                      screen_rows))
    if no_ef:
        flags.append(('DQ12', 'Suppliers', 'FuelStationaryCombustion', 'Medium', 'Fuels with no emission factor',
                      f'{sum(no_ef.values())} rows have no computed emission because the fuel has no factor: '
                      + ', '.join(f'{k} ({v})' for k, v in no_ef.most_common()) + '. Their emissions are missing from the totals.', sum(no_ef.values())))
    na = sum(v for k, v in status_all.items() if k != 'approved')
    flags.append(('DQ13', 'Suppliers', 'All sheets', 'Medium', 'Rows not yet approved',
                  f'{na} of {sum(status_all.values())} supplier rows are saved or submitted, not approved ('
                  + ', '.join(f'{k}: {v}' for k, v in status_all.most_common()) + '). Almost all 2025 and 2026 rows are unapproved.', na))
    if dup_ids:
        flags.append(('DQ14', 'Suppliers', 'All sheets', 'Medium', 'Repeated record IDs',
                      f'{dup_ids} supplier rows reuse a Unique_Identifier already present in the same sheet.', dup_ids))
    variants = [u for u in units if u and u != u.title() and u.title() in units or u in ('MMBtu', 'litre', 'Cubic metre')]
    if variants:
        flags.append(('DQ15', 'Suppliers', 'FuelStationaryCombustion', 'Low', 'Unit labels are inconsistent',
                      'The same unit is spelled several ways (' + ', '.join(sorted(set(variants))) + '), which risks a wrong conversion.', len(variants)))
    # ---- file-to-file comparison
    diff = []
    if sup_prev:
        for name, (aliases, *_x) in SUP_SHEETS.items():
            a, b = pick(sup, aliases), pick(sup_prev, aliases)
            if a is None or b is None:
                continue
            skip = {'supplier name', 'org', 'Supplier', 'source', 'ai_filedata_id'}
            common = [h for h in dict.fromkeys(a.header) if h in b.header and h not in skip]

            def norm(v):
                s = txt(v)
                try:
                    return f'{float(s):.6g}'
                except ValueError:
                    return s

            def key(sh):
                idx = [sh.col(h) for h in common]
                return collections.Counter(tuple(norm(r[i]) for i in idx) for r in sh.rows)
            ka, kb = key(a), key(b)
            diff.append([name, len(b.rows), len(a.rows), sum((ka - kb).values()), sum((kb - ka).values())])
        ch = [d for d in diff if d[3] or d[4]]
        if ch:
            flags.append(('DQ16', 'Suppliers', 'Two file versions', 'Low', 'The two supplier files differ',
                          'Used the 2-Dec-2026 file. Against the earlier file: '
                          + '; '.join(f'{d[0]} {d[1]}→{d[2]} rows ({d[3]} new or changed, {d[4]} dropped or changed)' for d in ch) + '.', len(ch)))
    stats = dict(n_master=n_master, n_reporting=len(in_master), tot=tot, status=status_all, screen_over=screen_over,
                 screen_rows=screen_rows, sheet_rows=sheet_rows, diff=diff)
    return roll, stats


def supplier_metrics(stats, L, V):
    t = stats['tot']
    UP = 'Upstream value chain'
    for y in (2024,):
        p = f'CY{y}'
        s1, s1s, s2 = t.get((y, 'S1'), 0), t.get((y, 'S1_screened'), 0), t.get((y, 'S2'), 0)
        appr = t.get((y, 'S1_approved'), 0) + t.get((y, 'S2_approved'), 0)
        el = t.get((y, 'grid_mwh'), 0) + t.get((y, 'ren_mwh'), 0) + t.get((y, 'nonren_mwh'), 0)
        rows = [
            ('VC10', 'Supplier-reported Scope 1 + 2, whole plants, screened (unallocated)', 'tCO2e', s1s + s2, 'Total', 'Recorded tCO2e; rows with impossible heat value recomputed'),
            ('VC10', 'Supplier-reported Scope 1 + 2, whole plants, screened (unallocated)', 'tCO2e', s1s, 'Scope 1 (screened)', 'Fuel sheets'),
            ('VC10', 'Supplier-reported Scope 1 + 2, whole plants, screened (unallocated)', 'tCO2e', s2, 'Scope 2', 'Grid + non-renewable PPA'),
            ('VC11', 'Supplier-reported Scope 1 + 2 as recorded (before screening)', 'tCO2e', s1 + s2, 'Total', 'Recorded tCO2e'),
            ('VC12', 'Supplier Scope 1 + 2 on approved rows only (screened)', 'tCO2e', appr, 'Total', 'status = approved'),
            ('VC20', 'Supplier electricity reported', 'MWh', el, 'Total', 'Grid + PPA + captive renewable'),
            ('VC21', 'Supplier renewable share of electricity', '%', 100 * t.get((y, 'ren_mwh'), 0) / el if el else 0, 'Total', 'Renewable MWh / all MWh'),
        ]
        for mid, name, unit, val, dim, method in rows:
            L.append([mid, name, dim, p, rnd(val, 3), unit, UP, None, 12, None, None, 'Supplier data (2-Dec-2026)', method])
            if dim == 'Total':
                V[(mid, p)] = (val, 12 if y == 2024 else 0)
    for p in ('CY2024',):
        cov = 100 * stats['n_reporting'] / stats['n_master']
        L.append(['VC01', 'Supplier plants with any energy return', 'Total', p, rnd(cov, 1), '% of plants', UP, None, 12, None,
                  stats['n_reporting'], 'Supplier data + location file', f"{stats['n_reporting']} of {stats['n_master']} plants"])
        V[('VC01', p)] = (cov, 12)
        L.append(['LOC1', 'Supplier plants located by PIN code', 'Total', p, stats['n_master'], 'plants', 'Value chain', None, 12, None,
                  stats['n_master'], 'Daimler_location_data', 'Count of supplier codes'])
        V[('LOC1', p)] = (stats['n_master'], 12)


# ----------------------------------------------------------------------------- crossmap
def clean(s):
    return re.sub(r'\s+', ' ', txt(s))


GRI_TIERS = ['Datapoint match', 'Paragraph match', 'Weaker link', 'DR level only (lead)']


def parse_gri(c):
    """Return (best status, codes, {code: tier}). A cell can hold several segments, each with its own strength."""
    if c.lower().startswith(('no gri', 'none', 'not ')):
        return 'None', [], {}
    code_re = r'(?<![\d.§(])(\d{1,3}-\d{1,2})(?![\d])'
    tiers = {}
    if c.startswith('DR level only'):
        for code in re.findall(code_re, c.split(':', 1)[-1]):
            tiers.setdefault(code, 'DR level only (lead)')
    else:
        for seg in re.split(r'; also ', c):
            t = ('Datapoint match' if 'datapoint match' in seg else 'Paragraph match' if 'paragraph match' in seg
                 else 'Weaker link' if 'weaker link' in seg else 'Paragraph match')
            for code in re.findall(code_re, seg.split('[')[0]):
                if code not in tiers or GRI_TIERS.index(t) < GRI_TIERS.index(tiers[code]):
                    tiers[code] = t
    if not tiers:
        return 'None', [], {}
    best_t = min(tiers.values(), key=GRI_TIERS.index)
    return best_t, list(tiers), tiers


def parse_ifrs(c):
    refs = list(dict.fromkeys(re.findall(r'IFRS S[12]\.[0-9A-Za-z]+(?:\([^)]{1,6}\))*(?:[–-]\w+)?', c)))
    if c.startswith('Not established'):
        return 'Not established', []
    if c.startswith('No direct equivalent'):
        return 'No equivalent (IFRS S2 is climate-only)', []
    if c.startswith('ESRS-only'):
        return 'ESRS-only (beyond IFRS)', []
    if c.startswith('Incremental'):
        return 'Incremental to IFRS', refs
    if '(Common)' in c or refs:
        return ('Common, with ESRS extras' if 'ESRS beyond IFRS' in c else 'Common'), refs
    return 'Other', refs


def lead(c):
    return re.split(r' — |: | \[|;', c)[0].strip()


def parse_yesno(c):
    l = lead(c)
    if l.startswith('Yes'):
        return 'Yes'
    if l.startswith('DR level only'):
        return 'DR level only (lead)'
    if l.startswith('Feeds'):
        return 'Feeds (DR level)'
    if l.startswith('Adjacent'):
        return 'Adjacent (informs)'
    return 'No'


def ref_after(c):
    m = re.split(r' — ', c, maxsplit=1)
    return clean(m[1])[:260] if len(m) > 1 else ''


def norm_para(p):
    m = re.match(r'\s*(\d+)\s*([a-z])?\s*([ivx]+)?\b', txt(p))
    return (m.group(1), m.group(2) or '', m.group(3) or '') if m else ('', '', '')


FRAMEWORKS = ['ESRS (2026)', 'ESRS (2023)', 'GRI', 'IFRS S1 / S2', 'Voluntary Standard (VSME)', 'Value-chain cap',
              'SFDR PAI', 'Pillar 3', 'EU Benchmark Regulation', 'EU Climate Law', 'EU Taxonomy Art. 8',
              'ESRS-40a (non-EU groups)', 'EMAS']


def load_crossmap(path):
    cm = load_book(path)
    dp = cm['ESRS datapoints']
    H = dp.header
    ix = {h: i for i, h in enumerate(H)}
    col = lambda r, startswith: txt(r[next(i for i, h in enumerate(H) if h.startswith(startswith))])
    # EMAS at DR level
    emas = collections.defaultdict(list)
    e = cm['EMAS to ESRS']
    for r in e.rows:
        if txt(r[4]) and txt(r[2]) and len([c for c in r if c]) > 3:
            for dr in re.findall(r'[A-Z]{1,3}\d?-\d+|[A-Z]{2,3}-\d', txt(r[4])):
                emas[dr].append((txt(r[2]), txt(r[3])))
    # 2023 vs 2026 identifier collisions
    coll = {}
    c = cm['DR codes 2023 vs 2026']
    for r in c.rows:
        if txt(r[0]) and txt(r[3]) and re.match(r'^[A-Z0-9]+-\d+$|^[A-Z]+-\d+$', txt(r[0])):
            coll[txt(r[0])] = (clean(r[2]), clean(r[3]))
    drs = {}
    d = cm['ESRS DRs']
    for r in d.rows:
        if txt(r[1]) and txt(r[2]) and len([c for c in r if c]) > 5:
            std = txt(r[0])
            drs[txt(r[1])] = dict(standard=std, title=clean(r[2]), was=clean(r[3]), applies=clean(r[9])[:160], change=clean(r[10])[:200])
    D = collections.OrderedDict()
    for r in dp.rows:
        eid = txt(r[0])
        if not eid.startswith('ESRS26_') or len([c for c in r if c is not None]) < 20:
            continue
        g = lambda s: clean(col(r, s))
        gri_s, gri_codes, gri_tiers = parse_gri(g('GRI'))
        ifrs_s, ifrs_refs = parse_ifrs(g('IFRS'))
        vs = g('Voluntary Standard')
        cap = g('Value-chain cap')
        dr = txt(r[2])
        em = emas.get(dr, [])
        em_best = ('Full correspondence' if any('Full' in x[0] for x in em) else 'Partial correspondence' if any('Partial' in x[0] for x in em)
                   else 'No correspondence (gap)' if em else 'Not assessed')
        D[eid] = dict(
            id=eid, standard=txt(r[1]), dr=dr, dr_title=clean(r[3]), para=clean(r[4]), name=clean(r[6]), kind=lead(clean(r[7])),
            dtype=clean(r[8]), disagg=clean(r[9]), cond=clean(r[10]), phase=clean(r[11]),
            f={
                'ESRS (2026)': ('Datapoint', f"{txt(r[1])} {dr} para {clean(r[4])}", clean(r[6])),
                'ESRS (2023)': ('Renumbered' if clean(g('ESRS (2023) DR')) != dr else 'Same identifier', clean(g('ESRS (2023) DR')), g('ESRS (2023) origin')),
                'GRI': (gri_s, '; '.join('GRI ' + x for x in gri_codes), g('GRI')),
                'IFRS S1 / S2': (ifrs_s, '; '.join(ifrs_refs), g('IFRS')),
                'Voluntary Standard (VSME)': ('No counterpart' if vs.startswith('No VS') else ('Partial counterpart' if 'partial' in vs.lower() or 'optional' in vs.lower() else 'Counterpart'),
                                              '' if vs.startswith('No VS') else lead(vs), vs),
                'Value-chain cap': (('In the cap (both size bands)' if 'both bands' in cap else 'In the cap (more than 10 employees)') if cap.startswith('In the cap') else 'Outside the cap', '', cap),
                'SFDR PAI': (parse_yesno(g('SFDR')), '; '.join(dict.fromkeys(re.findall(r'Table \d #\d+', g('SFDR')))), g('SFDR')),
                'Pillar 3': (parse_yesno(g('Pillar 3')), '; '.join(dict.fromkeys(re.findall(r'Template \d+|Table \d', g('Pillar 3')))), g('Pillar 3')),
                'EU Benchmark Regulation': (parse_yesno(g('EU Benchmark')), ref_after(g('EU Benchmark'))[:90] if parse_yesno(g('EU Benchmark')) == 'Yes' else '', g('EU Benchmark')),
                'EU Climate Law': (parse_yesno(g('EU Climate Law')), ref_after(g('EU Climate Law'))[:90] if parse_yesno(g('EU Climate Law')) == 'Yes' else '', g('EU Climate Law')),
                'EU Taxonomy Art. 8': (parse_yesno(g('EU Taxonomy')), '', g('EU Taxonomy')),
                'ESRS-40a (non-EU groups)': ('Not in ESRS-40a' if g('ESRS-40a').startswith('Not in') else ('Retained' if g('ESRS-40a') else 'Not stated'), lead(g('ESRS-40a')), g('ESRS-40a')),
                'EMAS': (em_best, '; '.join(dict.fromkeys(x[1] for x in em if x[1]))[:120], 'DR-level verdict from EFRAG EMAS mapping'),
            },
            gri_codes=gri_codes, gri_tiers=gri_tiers, ifrs_refs=ifrs_refs, pkey=norm_para(r[4]))
    return cm, D, drs, coll


POSITIVE = {
    'GRI': ('Datapoint match', 'Paragraph match', 'Weaker link'),
    'IFRS S1 / S2': ('Common', 'Common, with ESRS extras', 'Incremental to IFRS'),
    'Voluntary Standard (VSME)': ('Counterpart', 'Partial counterpart'),
    'Value-chain cap': ('In the cap (both size bands)', 'In the cap (more than 10 employees)'),
    'SFDR PAI': ('Yes',), 'Pillar 3': ('Yes',), 'EU Benchmark Regulation': ('Yes',), 'EU Climate Law': ('Yes',),
    'EU Taxonomy Art. 8': ('Feeds (DR level)',), 'ESRS-40a (non-EU groups)': ('Retained',),
    'EMAS': ('Full correspondence', 'Partial correspondence'),
    'ESRS (2023)': ('Renumbered', 'Same identifier'), 'ESRS (2026)': ('Datapoint',),
}
LEADS = {'GRI': ('DR level only (lead)',), 'Pillar 3': ('DR level only (lead)',), 'EU Taxonomy Art. 8': ('Adjacent (informs)',)}

FIT_RANK = {'Direct': 5, 'Derived': 5, 'Partial': 4, 'Input': 4, 'Evidence': 2}
STATUS = {5: 'Quantified', 4: 'Partly quantified', 2: 'Narrative evidence', 0: 'No DICV data'}


def strength(fw, status):
    if status in POSITIVE.get(fw, ()):
        return 'Mapped'
    if status in LEADS.get(fw, ()):
        return 'Lead only'
    return 'No link'


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    for a in ('crossmap', 'live', 'suppliers', 'locations', 'out', 'config'):
        ap.add_argument('--' + a, required=True)
    ap.add_argument('--suppliers-prev')
    for x in ('production', 'waste-haz', 'waste-nonhaz', 'water-withdrawal', 'water-use'):
        ap.add_argument('--' + x)
    ap.add_argument('--analysis-zip')
    ap.add_argument('--client-zip')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    factors = json.load(open(os.path.join(a.config, 'factors.json')))
    rules = list(csv.DictReader(open(os.path.join(a.config, 'mapping_rules.csv'))))
    risk_rules = list(csv.DictReader(open(os.path.join(a.config, 'risk_rules.csv'))))
    mat_cfg = list(csv.DictReader(open(os.path.join(a.config, 'materiality.csv'), encoding='utf-8-sig')))
    flags = []

    print('loading workbooks…', file=sys.stderr)
    cm, D, drs, coll = load_crossmap(a.crossmap)
    live = load_book(a.live)
    sup = load_book(a.suppliers)
    sup_prev = load_book(a.suppliers_prev) if a.suppliers_prev else None
    loc = load_book(a.locations)

    A, grid_ef, opex_lb = own_operations(live, factors, flags)
    L, V, periods = build_ledger(A, factors, opex_lb)
    roll, sstats = suppliers(sup, sup_prev, loc, factors, flags)
    supplier_metrics(sstats, L, V)
    fp = os.path.join(a.config, 'facts.csv')
    if os.path.exists(fp):
        for f in csv.DictReader(open(fp, encoding='utf-8-sig')):
            v = float(f['value'])
            L.append([f['metric_id'], f['metric'], 'Total', f['period'], rnd(v, 3), f['unit'], f['boundary'], 12, period_months(f['period'], factors['ytd_2026_last_month']), 1.0, None,
                      f"{f['basis']}: {f['source']}", (f['reference'] + '. ' + f['note']).strip()])
            V[(f['metric_id'], f['period'])] = (v, 12)
    xp = dict(production=a.production, waste_haz=a.waste_haz, waste_nonhaz=a.waste_nonhaz, water_withdrawal=a.water_withdrawal, water_use=a.water_use)
    xp = {k: v for k, v in xp.items() if v}
    cdata = None
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if a.client_zip:
        import client_inputs, extra_inputs as _ei
        _rt = {(r['category'], r['stream']): r for r in csv.DictReader(open(os.path.join(a.config, 'waste_routes.csv'), encoding='utf-8-sig'))}
        cdata = client_inputs.read(a.client_zip, _rt)
        xp['disposed_rows'] = cdata['disposed']
    if xp:
        import extra_inputs
        extra_inputs.apply(xp, a.config, a.out, L, V, Agg, periods_for, period_months, periods, factors['ytd_2026_last_month'], flags, rnd)
        if xp.get('waste_haz'):
            flags[:] = [f for f in flags if f[0] != 'DQ05']
    if cdata:
        client_inputs.apply(cdata, a.out, L, V, flags, rnd, period_months, factors['ytd_2026_last_month'])
        client_inputs.sow(a.config, a.out, L, flags, rules)
        client_inputs.recon(cdata, a.out, L, flags)
    names = {}
    units = {}
    for r in L:
        names.setdefault(r[0], r[1])
        units.setdefault(r[0], r[5])

    # risk register from the analysis zip
    register = []
    if a.analysis_zip:
        with zipfile.ZipFile(a.analysis_zip) as z:
            for n in z.namelist():
                if n.endswith('.js') and '/blob/' in n:
                    s = z.read(n).decode('utf-8', 'replace')
                    if '"register":[' in s:
                        register = json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))['register']
                        break
    R = {r['id']: r for r in register}

    # coverage flags that depend on the ledger
    ytd_lab = periods[2]
    flags.append(('DQ17', 'Own operations', 'All sheets', 'Medium', 'Sheets stop at different months',
                  'Fuels and fugitive gases run to May 2026, electricity to July 2026, deliveries cover January-March 2026 only' + (', production to May 2026 and waste and water to September 2026' if xp else ' and waste stops at December 2025') +
                  f'. The engine reports calendar 2024 and 2025 in full and "{ytd_lab}" for the months every '
                  'energy and emissions sheet covers.', None))
    r22 = V.get(('GH04t', factors['headline_period']), (0, 0))[0] or 0
    s1 = V.get(('GH01', factors['headline_period']), (0, 0))[0]
    flags.append(('DQ18', 'Own operations', 'Fugitive', 'Medium', 'R-22 is counted inside Scope 1',
                  f'R-22 is an HCFC: ozone-depleting and outside the seven-gas GHG Protocol basket, so it is normally reported separately. '
                  f'It adds {r22:,.0f} tCO2e ({100*r22/s1:.1f}%) to {factors["headline_period"]} Scope 1. The engine gives Scope 1 both ways (GH01, GH03).', None))
    flags.append(('DQ19', 'Own operations', 'Not in the files', 'High', 'Whole topics have no data',
                  ('No water discharge or stored volume metered; no air pollutants; no materials; no packaging data; no travel or commuting data; no occupational disease or health programme data; no age bands or incident counts; ' + ('workforce, safety and governance cover 2024 only. ' if cdata else 'no workforce, safety or governance metrics. ') if xp else 'No water withdrawal, discharge or consumption; no non-hazardous waste; no air pollutants; no materials; no workforce, health and safety or governance metrics; ') +
                  'These are absent from the files, not zero.', None))
    flags.sort(key=lambda f: ({'High': 0, 'Medium': 1, 'Low': 2}[f[3]], f[0]))

    # ---------------- 01 metric ledger
    write_csv(os.path.join(a.out, '01_metric_ledger.csv'),
              ['metric_id', 'metric', 'dimension', 'period', 'value', 'unit', 'boundary', 'months_with_data', 'months_in_period',
               'completeness', 'source_rows', 'source', 'method'], L)

    # ---------------- 02 metric -> ESRS, 03 multi-framework map
    def val(mid, p):
        v = V.get((mid, p))
        return (None, None) if v is None else v

    cov = collections.defaultdict(list)   # efrag id -> [(rank, rule)]
    m2e, fmap = [], []
    hp = factors['headline_period']
    for r in rules:
        d = D.get(r['efrag_id'])
        if d is None:
            raise SystemExit(f"rule {r['rule_id']} points at unknown datapoint {r['efrag_id']}")
        fit = r['fit']
        rank = FIT_RANK[fit]
        if r['source_type'] == 'metric':
            vals = [val(r['source_id'], p)[0] for p in periods]
            mw = val(r['source_id'], hp)[1]
            if all(v is None for v in vals):
                continue
            src_name, unit = names.get(r['source_id'], r['source_id']), units.get(r['source_id'], '')
        else:
            ids = [x for x in r['source_id'].split(';') if x in R]
            vals = [None] * len(periods)
            src_name = ('Exposure analysis: ' + '; '.join(f"{i} {R[i]['risk']}" for i in ids)) if ids else 'Exposure analysis (page)'
            unit = ''
        cov[d['id']].append((rank, r, src_name))
        base = [r['rule_id'], r['source_type'], r['source_id'], src_name, unit] + [rnd(v, 2) for v in vals] + [fit, r['boundary']]
        m2e.append(base + [d['id'], d['standard'], d['dr'], d['para'], d['name'], d['dtype'], d['cond'], d['disagg'], r['note']])
        for fw in FRAMEWORKS:
            st, ref, detail = d['f'][fw]
            warn = ''
            if fw == 'ESRS (2023)' and (d['dr'] in coll or ref in coll):
                k = d['dr'] if d['dr'] in coll else ref
                warn = f'Identifier {k} means different things in 2023 and 2026: {coll[k][1]}'
            if fw == 'GRI' and any(c.startswith(('302-', '305-1', '305-2', '305-3', '305-4', '305-5', '201-2')) for c in d['gri_codes']):
                warn = 'GRI 302 and GRI 305-1 to 305-5 / 201-2 are superseded by GRI 103 and GRI 102 for reports published from 1 January 2027'
            fmap.append(base + [d['id'], d['dr'], d['name'], fw, strength(fw, st), st, ref, detail[:400], warn])
    pv = [f'value_{p}' for p in periods]
    write_csv(os.path.join(a.out, '02_metric_to_esrs.csv'),
              ['rule_id', 'source_type', 'source_id', 'source', 'unit'] + pv + ['fit', 'boundary', 'efrag_id', 'standard', 'dr',
               'paragraph', 'esrs_datapoint', 'data_type', 'conditional', 'disaggregation_required', 'note'], m2e)
    write_csv(os.path.join(a.out, '03_multi_framework_map.csv'),
              ['rule_id', 'source_type', 'source_id', 'source', 'unit'] + pv + ['fit', 'boundary', 'efrag_id', 'esrs_dr', 'esrs_datapoint',
               'framework', 'link', 'link_status', 'framework_reference', 'crossmap_detail', 'warning'], fmap)

    # ---------------- materiality (provisional, group view + DICV risk-register check)
    # Group result is read from config/materiality.csv. It is NOT a DICV assessment: it is the group's
    # published result, used as the estimate for DICV. A topic the group calls not material is marked
    # "Review" when the DICV risk register has a risk that points at it.
    import re
    topic_std, risk_ids_by_std, risk_ids_by_dr = {}, collections.defaultdict(list), collections.defaultdict(list)
    for x in risk_rules:
        if x['risk_id'] not in R:
            continue
        for tok in re.findall(r'\b(E[1-5]|S[1-4]|G1)\b', x['esrs_topic']):
            risk_ids_by_std['ESRS ' + tok].append(x['risk_id'])
        for e in x['efrag_ids'].split(';'):
            if e in D:
                risk_ids_by_dr[(D[e]['standard'], D[e]['dr'])].append(x['risk_id'])
    cfg_std = {c['key']: c for c in mat_cfg if c['level'] == 'standard'}
    cfg_dr = {c['key']: c for c in mat_cfg if c['level'] == 'dr'}

    def materiality(d):
        if d['kind'].startswith('technical'):
            return 'Always reported (technical)', 'Technical row, not subject to materiality.'
        c = cfg_dr.get(d['dr']) or cfg_std.get(d['standard'])
        if not c:
            return 'Not assessed', 'No group result in config/materiality.csv for this standard.'
        gs = c['group_status']
        if gs == 'Mandatory':
            return 'Mandatory (ESRS 2)', c['basis']
        if gs == 'Material':
            return 'Material (group)', c['basis']
        ids = sorted(set(risk_ids_by_dr.get((d['standard'], d['dr']), []) if c is cfg_dr.get(d['dr']) else risk_ids_by_std.get(d['standard'], [])))
        if ids:
            return 'Review: group not material, DICV risks found', c['basis'] + ' DICV risk register entries: ' + ', '.join(ids) + '.'
        return 'Not material (group)', c['basis']

    mat_of = {eid: materiality(d) for eid, d in D.items()}

    # ---------------- 04 ESRS datapoint coverage (all 359)
    covrows, status_of = [], {}
    for eid, d in D.items():
        hits = sorted(cov.get(eid, []), key=lambda x: -x[0])
        rank = hits[0][0] if hits else 0
        st = STATUS[rank]
        status_of[eid] = st
        feeds = [fw for fw in FRAMEWORKS[2:] if fw != 'Value-chain cap' and strength(fw, d['f'][fw][0]) == 'Mapped']
        hv = None
        if hits and hits[0][1]['source_type'] == 'metric':
            hv = val(hits[0][1]['source_id'], hp)[0]
        covrows.append([eid, d['standard'], d['dr'], d['dr_title'], d['para'], d['name'], d['kind'], d['dtype'], d['cond'], st,
                        '; '.join(h[1]['rule_id'] for h in hits), '; '.join(dict.fromkeys(h[2] for h in hits))[:300],
                        rnd(hv, 2), units.get(hits[0][1]['source_id'], '') if hv is not None else '',
                        hits[0][1]['note'] if hits else '', len(feeds), '; '.join(feeds)]
                       + [d['f'][fw][0] for fw in FRAMEWORKS[1:]] + list(mat_of[eid]))
    write_csv(os.path.join(a.out, '04_esrs_datapoint_coverage.csv'),
              ['efrag_id', 'standard', 'dr', 'dr_title', 'paragraph', 'datapoint', 'kind', 'data_type', 'conditional', 'dicv_status',
               'rules', 'dicv_source', f'value_{hp}', 'unit', 'note', 'frameworks_fed', 'frameworks_fed_list']
              + ['link_' + fw for fw in FRAMEWORKS[1:]] + ['materiality', 'materiality_basis'], covrows)

    # ---------------- 05 framework index (framework-centric) + 06 summary
    ORDER = ['Quantified', 'Partly quantified', 'Narrative evidence', 'No DICV data']

    def best(eids):
        s = [status_of[e] for e in eids if e in status_of]
        return min(s, key=ORDER.index) if s else 'No ESRS datapoint'

    def vals_for(eids):
        out = []
        for e in eids:
            for rank, r, nm in sorted(cov.get(e, []), key=lambda x: -x[0]):
                if r['source_type'] == 'metric' and r['fit'] != 'Evidence':
                    v, lab = val(r['source_id'], hp)[0], ''
                    if v is None:
                        for p in ('FY2025-26', 'CY2024'):
                            if val(r['source_id'], p)[0] is not None:
                                v, lab = val(r['source_id'], p)[0], f' ({p})'
                                break
                    if v is not None:
                        out.append(f"{nm}: {v:,.1f} {units.get(r['source_id'], '')}{lab}".strip())
        return '; '.join(dict.fromkeys(out))[:400]

    findex = []
    overrides = {}
    op = os.path.join(a.config, 'framework_overrides.csv')
    if os.path.exists(op):
        for o in csv.DictReader(open(op)):
            overrides[(o['framework'], o['disclosure'])] = (o['status'], o['reason'])

    def add(fw, ref, title, eids, basis, note=''):
        eids = list(dict.fromkeys(eids))
        st, why = best(eids), ''
        if (fw, ref) in overrides:
            st, why = overrides[(fw, ref)]
        withdata = [f"{e.replace('ESRS26_', '')} ({status_of[e]})" for e in eids if status_of[e] != 'No DICV data']
        findex.append([fw, ref, title[:200], len(eids), st, len(withdata), '; '.join(withdata)[:300],
                       '; '.join(e.replace('ESRS26_', '') for e in eids)[:300], '' if st in ('No DICV data', 'No ESRS datapoint') else vals_for(eids),
                       basis, why, note[:260]])

    by_dr = collections.defaultdict(list)
    for eid, d in D.items():
        by_dr[d['dr']].append(eid)
        by_dr[d['standard'].replace('ESRS ', '') + ' ' + d['dr']].append(eid)

    def drs_in(text):
        found = []
        for m in re.findall(r'\b(?:[ESG]\d-\d+|BP-\d|GOV-\d|SBM-\d|IRO-\d|GDR-[PATM])\b', text):
            found += by_dr.get(m, [])
        return found

    # GRI: universe = the GRI sheet; each code is read at its strongest link tier only
    g = cm['GRI']
    inv = collections.defaultdict(lambda: collections.defaultdict(list))
    for eid, d in D.items():
        for c, t in d['gri_tiers'].items():
            inv[c][t].append(eid)
    for r in g.rows:
        m = re.match(r'(\d{1,3}-\d{1,2})\s+(.*)', txt(r[1]))
        if not m or not txt(r[0]).startswith('GRI'):
            continue
        code = m.group(1)
        tier = next((t for t in GRI_TIERS if inv.get(code, {}).get(t)), None)
        add('GRI', 'GRI ' + code, m.group(2), inv[code][tier] if tier else [],
            tier or 'No ESRS datapoint linked in the crossmap', clean(r[3]))
    # SFDR
    s = cm['SFDR PAI indicators']
    inv = collections.defaultdict(list)
    for eid, d in D.items():
        for c in d['f']['SFDR PAI'][1].split('; '):
            if c:
                inv[c].append(eid)
    for r in s.rows:
        if not re.match(r'Table \d #\d+', txt(r[1])):
            continue
        e = inv.get(txt(r[1]), [])
        basis = 'Datapoint link (Appendix A)' if e else ('DR-level link' if drs_in(txt(r[4])) else 'Not sourced from ESRS')
        add('SFDR PAI', txt(r[1]), txt(r[2]), e or drs_in(txt(r[4])), basis, clean(r[5]))
    # Pillar 3
    s = cm['Pillar 3']
    for r in s.rows:
        if not re.match(r'(Table|Template) \d+$', txt(r[0])):
            continue
        add('Pillar 3', txt(r[0]), clean(r[1]), drs_in(txt(r[2])), 'DR-level link' if drs_in(txt(r[2])) else 'No ESRS datapoint', clean(r[2]))
    # Taxonomy
    s = cm['Taxonomy Art 8']
    for r in s.rows:
        if txt(r[0]) and txt(r[3]) and len(txt(r[1])) > 20 and not txt(r[0]).startswith(('How', 'ESRS', 'What', 'Join', 'Four', 'Sources', 'Simpl')):
            add('EU Taxonomy Art. 8', txt(r[0]), clean(r[1]), drs_in(txt(r[3])), 'DR-level link' if drs_in(txt(r[3])) else 'No ESRS datapoint', clean(r[3]))
    # VSME
    s = cm['VSME']
    inv = collections.defaultdict(list)
    for eid, d in D.items():
        for c in re.findall(r'\b([BC]\d{1,2})\b', d['f']['Voluntary Standard (VSME)'][2].split(' — ')[0]):
            inv[c].append(eid)
    seen = collections.Counter()
    for r in s.rows:
        if not re.match(r'^[BC]\d{1,2}$', txt(r[1])):
            continue
        seen[txt(r[1])] += 1
        e = inv.get(txt(r[1]), [])
        named = set(drs_in(txt(r[4])))
        if txt(r[1]) == 'B3' and named & set(e):          # B3 is two rows (energy, GHG): keep each row's own DR
            e = [x for x in e if x in named]
        add('Voluntary Standard (VSME)', txt(r[1]) + (f' ({clean(r[2])})' if txt(r[1]) == 'B3' else ''), clean(r[2]), e,
            'Datapoint link' if e else 'No ESRS datapoint linked', 'Cap: ' + clean(r[7]))
    # IFRS S2
    s = cm['IFRS S1 and S2']
    for r in s.rows:
        if not txt(r[1]).startswith('IFRS S'):
            continue
        e = []
        for std, para, sub, rom in re.findall(r'ESRS (2|E1) \(2026\) para (\d+)(?:\(([a-z])\))?(?:\(([ivx]+)\))?', txt(r[3])):
            for eid, d in D.items():
                if d['standard'] == 'ESRS ' + std and d['pkey'][0] == para and (not sub or d['pkey'][1] in ('', sub)) \
                        and (not rom or d['pkey'][2] in ('', rom)):
                    e.append(eid)
        add('IFRS S1 / S2', txt(r[1]).replace(' *', '').strip(), clean(r[3]), e,
            'Paragraph link' if e else 'No 2026 datapoint paragraph (application guidance, ESRS 1 or deleted)', clean(r[5]))
    # EMAS (by 2026 DR)
    s = cm['EMAS to ESRS']
    for r in s.rows:
        if txt(r[2]) in ('Full correspondence', 'Partial correspondence', 'Gap', 'No correspondence') or 'correspondence' in txt(r[2]).lower() or txt(r[2]).lower().startswith('gap'):
            e = drs_in(txt(r[4]))
            add('EMAS', f"{txt(r[0]).replace('ESRS ', '')} {txt(r[1])} (2023) → {txt(r[4])}", txt(r[2]) + ' — ' + clean(r[3]), e,
                'DR-level link' if e else 'No 2026 successor', clean(r[5]))
    # ESRS itself, by DR
    for dr, info in drs.items():
        e = [eid for eid, d in D.items() if d['dr'] == dr and d['standard'].replace('ESRS ', '') == info['standard'].replace('ESRS ', '')]
        add('ESRS (2026)', f"{info['standard']} {dr}".replace('ESRS ', ''), info['title'], e, 'Datapoints in the DR', info['applies'])
    write_csv(os.path.join(a.out, '05_framework_index.csv'),
              ['framework', 'disclosure', 'title', 'esrs_datapoints_linked', 'dicv_status', 'n_datapoints_with_dicv_data',
               'datapoints_with_dicv_data', 'esrs_datapoints', f'dicv_values_{hp}_or_latest', 'link_basis', 'status_override_reason', 'crossmap_note'], findex)

    summ = []
    for fw in ['ESRS (2026)', 'GRI', 'IFRS S1 / S2', 'Voluntary Standard (VSME)', 'SFDR PAI', 'Pillar 3', 'EU Taxonomy Art. 8', 'EMAS']:
        rows = [r for r in findex if r[0] == fw]
        c = collections.Counter(r[4] for r in rows)
        summ.append([fw, 'disclosures', len(rows)] + [c.get(s, 0) for s in ORDER] + [c.get('No ESRS datapoint', 0)])
    for fw in FRAMEWORKS[2:]:
        eids = [e for e, d in D.items() if strength(fw, d['f'][fw][0]) == 'Mapped']
        c = collections.Counter(status_of[e] for e in eids)
        summ.append([fw, 'ESRS datapoints that feed it', len(eids)] + [c.get(s, 0) for s in ORDER] + [0])
    c = collections.Counter(status_of.values())
    summ.append(['ESRS (2026)', 'ESRS datapoints', len(D)] + [c.get(s, 0) for s in ORDER] + [0])
    write_csv(os.path.join(a.out, '06_framework_coverage_summary.csv'),
              ['framework', 'unit_counted', 'total'] + ORDER + ['No ESRS datapoint'], summ)

    # ---------------- 07 gap register
    need = {'energy': 'Meter or invoice data in MWh', 'ghgemissions': 'Activity data and emission factors, or a target value',
            'mass': 'Weighbridge / manifest tonnes with treatment route', 'volume': 'Water meter readings by source and discharge point',
            'monetary': 'Finance data (fixed-asset register, revenue, CapEx)', 'percent': 'Numerator and denominator from the owning function',
            'integer': 'HR / EHS / legal counts', 'decimal': 'Owning-function metric', 'narrative': 'Policy, process or plan text owned by DICV',
            'semi-narrative': 'A yes/no or categorical statement owned by DICV'}
    gaps = []
    for eid, d in D.items():
        st = status_of[eid]
        if st in ('Quantified',) or mat_of[eid][0] == 'Not material (group)':
            continue
        feeds = [fw for fw in ('SFDR PAI', 'Pillar 3', 'EU Benchmark Regulation', 'EU Climate Law') if d['f'][fw][0] == 'Yes']
        other = [fw for fw in ('GRI', 'IFRS S1 / S2', 'Voluntary Standard (VSME)') if strength(fw, d['f'][fw][0]) == 'Mapped']
        quant = d['dtype'].split(',')[0].split('/')[0].strip().lower() in ('energy', 'ghgemissions', 'mass', 'volume', 'monetary', 'percent', 'integer', 'decimal')
        score = 3 * len(feeds) + len(other) + (2 if d['cond'] == 'Unconditional' else 0) + (2 if quant else 0) \
            + (2 if d['standard'] in ('ESRS E1', 'ESRS E3', 'ESRS E5', 'ESRS E2') else 0) + (1 if d['f']['Value-chain cap'][0] != 'Outside the cap' else 0)
        hits = sorted(cov.get(eid, []), key=lambda x: -x[0])
        gaps.append([score, eid, d['standard'], d['dr'], d['para'], d['name'], d['dtype'], d['cond'], st,
                     hits[0][1]['note'] if hits else 'Nothing in the DICV files reaches this datapoint',
                     need.get(d['dtype'].split(',')[0].split('/')[0].strip().lower(), 'Owned by DICV; see the DR'),
                     '; '.join(feeds), '; '.join(other), d['f']['Value-chain cap'][0], d['phase'], mat_of[eid][0]])
    gaps.sort(key=lambda g: (-g[0], g[1]))
    write_csv(os.path.join(a.out, '07_gap_register.csv'),
              ['priority_score', 'efrag_id', 'standard', 'dr', 'paragraph', 'datapoint', 'data_type', 'conditional', 'dicv_status',
               'what_is_held', 'what_is_needed', 'feeds_sustainable_finance', 'also_maps_to', 'value_chain_cap', 'phase_in_wave_one', 'materiality'], gaps)

    # ---------------- 08 risk register -> ESRS
    rr = []
    for x in risk_rules:
        r = R.get(x['risk_id'])
        if not r:
            continue
        eids = [e for e in x['efrag_ids'].split(';') if e in D]
        fed = sorted({fw for e in eids for fw in ('GRI', 'IFRS S1 / S2', 'SFDR PAI', 'Pillar 3', 'EU Benchmark Regulation', 'Voluntary Standard (VSME)')
                      if strength(fw, D[e]['f'][fw][0]) == 'Mapped'})
        rr.append([r['id'], r['risk'], r['pillar'], r['level'], r['category'], r['likelihood'], r['impact'], r['certainty'], r['score'],
                   r['horizon'], r['inr_size'], x['esrs_topic'], x['iro_type'], x['primary_dr'],
                   '; '.join(e.replace('ESRS26_', '') for e in eids), x['link'],
                   '; '.join(sorted({D[e]['f']['GRI'][1] for e in eids if D[e]['f']['GRI'][1] and strength('GRI', D[e]['f']['GRI'][0]) == 'Mapped'}))[:200],
                   '; '.join(sorted({D[e]['f']['IFRS S1 / S2'][1] for e in eids if D[e]['f']['IFRS S1 / S2'][1]}))[:200],
                   '; '.join(fed), r['dicv_data_needed'], x['comment']])
    write_csv(os.path.join(a.out, '08_risk_register_to_esrs.csv'),
              ['risk_id', 'risk', 'pillar', 'level', 'category', 'likelihood', 'impact', 'certainty', 'score', 'horizon', 'size_inr',
               'esrs_topic', 'iro_type', 'primary_dr', 'esrs_datapoints', 'link', 'gri', 'ifrs', 'frameworks_reached',
               'dicv_data_needed', 'comment'], rr)

    # ---------------- 09 data quality, 10 supplier roll-up, 11 supplier fields vs cap, 12 DR code warnings
    write_csv(os.path.join(a.out, '09_data_quality_flags.csv'),
              ['flag_id', 'area', 'sheet', 'severity', 'issue', 'detail', 'rows_affected'], flags)
    write_csv(os.path.join(a.out, '10_supplier_rollup.csv'),
              ['supplier_code', 'supplier', 'location_label', 'pincode', 'reports_energy', 'sheets_reported', 'sheets', 'months_2024',
               'grid_mwh_2024', 'renewable_mwh_2024', 'nonrenewable_ppa_mwh_2024', 'renewable_share_pct_2024', 'scope1_recorded_t_2024',
               'scope1_screened_t_2024', 'scope2_t_2024', 'scope12_screened_t_2024', 'screening_applied', 'row_status'], roll)
    capmap = [
        ('Grid electricity', 'Grid_Electricity', 'ESRS26_E1-7_02'), ('PPA renewable', 'PPA Renewable', 'ESRS26_E1-7_04'),
        ('PPA non-renewable', 'Non_Renewable', 'ESRS26_E1-7_02'), ('Captive renewable', 'Captive_Technology_Renewable', 'ESRS26_E1-7_11'),
        ('Stationary fuel', 'FuelStationaryCombustion', 'ESRS26_E1-7_02'), ('Mobile fuel', 'FuelMobileCombustion', 'ESRS26_E1-7_02'),
        ('Captive power fuel', 'Captive_Fuel', 'ESRS26_E1-7_10'), ('Auxiliary gases', 'Aux_fuel', 'ESRS26_E1-8_01'),
        ('Water-heating fuel', 'fuel_heating_water', 'ESRS26_E1-7_02'),
        ('Total energy (sum of the above)', '(derived)', 'ESRS26_E1-7_01'), ('Scope 1 (derived from fuels)', '(derived)', 'ESRS26_E1-8_01'),
        ('Scope 2 location-based (derived)', '(derived)', 'ESRS26_E1-8_03'), ('Scope 2 market-based (derived from instruments)', '(derived)', 'ESRS26_E1-8_04'),
    ]
    write_csv(os.path.join(a.out, '11_supplier_fields_vs_value_chain_cap.csv'),
              ['what_dicv_collects_from_suppliers', 'supplier_sheet', 'rows', 'closest_esrs_datapoint', 'esrs_datapoint', 'vsme_counterpart',
               'value_chain_cap', 'crossmap_cap_text'],
              [[n, sh, sstats['sheet_rows'].get(n, ''), e.replace('ESRS26_', ''), D[e]['name'], D[e]['f']['Voluntary Standard (VSME)'][2][:140],
                D[e]['f']['Value-chain cap'][0], D[e]['f']['Value-chain cap'][2][:200]] for n, sh, e in capmap])
    touched = sorted({D[r['efrag_id']]['dr'] for r in rules})
    warn = []
    for dr in touched:
        info = next((v for k, v in drs.items() if k == dr), None)
        d0 = next(d for d in D.values() if d['dr'] == dr)
        was = d0['f']['ESRS (2023)'][1]
        hit = [k for k in {dr, was} if k in coll]
        warn.append([dr, d0['standard'], d0['dr_title'], was, 'Yes' if was != dr else 'No', 'Yes' if hit else 'No',
                     ' | '.join(f'{k}: 2023 meaning goes to {coll[k][0]}; in 2026 {coll[k][1]}' for k in hit)[:500],
                     info['change'] if info else ''])
    write_csv(os.path.join(a.out, '12_dr_code_warnings.csv'),
              ['esrs_2026_dr', 'standard', 'title', 'esrs_2023_dr', 'renumbered', 'identifier_reused_with_new_meaning', 'collision_detail', 'change_type'], warn)

    # ---------------- run summary (feeds the dashboard and the checks)
    def series(mid, dims=False):
        out = collections.OrderedDict()
        for r in L:
            if r[0] == mid and ((r[2] != 'Total') if dims else (r[2] == 'Total')):
                out.setdefault(r[2], {})[r[3]] = r[4]
        return out
    monthly = collections.defaultdict(dict)
    for (metric, p), months in A.m.items():
        pass
    summary = dict(
        periods=periods, headline_period=hp,
        metrics={mid: {'name': names[mid], 'unit': units[mid], 'total': series(mid).get('Total', {}), 'by': series(mid, True)} for mid in names},
        coverage=dict(collections.Counter(status_of.values())),
        materiality=dict(collections.Counter(m[0] for m in mat_of.values())),
        materiality_by_standard={std: dict(collections.Counter(mat_of[e][0] for e, d in D.items() if d['standard'] == std))
                                 for std in dict.fromkeys(d['standard'] for d in D.values())},
        gaps_excluded_not_material=sum(1 for e in D if status_of[e] != 'Quantified' and mat_of[e][0] == 'Not material (group)'),
        coverage_by_standard={std: dict(collections.Counter(status_of[e] for e, d in D.items() if d['standard'] == std))
                              for std in dict.fromkeys(d['standard'] for d in D.values())},
        framework_summary=summ, n_rules=len(m2e), n_framework_rows=len(fmap), n_gaps=len(gaps),
        supplier=dict(n_master=sstats['n_master'], n_reporting=sstats['n_reporting'], screen_over=round(sstats['screen_over']),
                      screen_rows=sstats['screen_rows'], status=dict(sstats['status']), diff=sstats['diff']),
        flags=[list(f) for f in flags], grid_ef={f'{y}-{m:02d}': v for (y, m), v in sorted(grid_ef.items())},
        register=[{k: r[k] for k in ('id', 'risk', 'pillar', 'level', 'likelihood', 'impact', 'certainty', 'score')} for r in register],
    )
    json.dump(summary, open(os.path.join(a.out, 'run_summary.json'), 'w'), indent=1, ensure_ascii=False, default=str)
    print(f'ok: {len(L)} ledger rows, {len(m2e)} metric→ESRS links, {len(fmap)} framework rows, {len(findex)} framework disclosures, '
          f'{len(gaps)} open datapoints, {len(flags)} flags, {len(rr)} risks', file=sys.stderr)


if __name__ == '__main__':
    main()
