import csv, json, sys, collections, html, math, os
raw, out, filled_csv, dst = sys.argv[1:5]
HERE = os.path.dirname(os.path.abspath(__file__))
E = html.escape
M = ['January','February','March','April','May','June','July','August','September','October','November','December']
INK = '#222222'; SIG = '#DF5900'; OR7 = '#B14600'; OW = '#FFF4E0'; PAPER = '#FFFFFF'
MINT, MINT7, SKY, VIO, AMB, RED, NAVY, PEACH, ROSE, PLUM, SKY2, WASTE = '#58CFAB', '#2EB28F', '#4DA9C9', '#9B8AD8', '#F5B25C', '#D34B4B', '#14405A', '#F5B59B', '#C77B7B', '#7C5C7C', '#C9E3EC', '#82CBA9'
def mix(h, p):
    h = h.lstrip('#'); r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return '#%02X%02X%02X' % tuple(round(255 + (c - 255) * p) for c in (r, g, b))
def lum(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
ON = lambda c: '#FFFFFF' if lum(c) < .2 else INK
STP = [1, .74, .52, .34, .18]
STH = {'ESRS 2': NAVY, 'ESRS E1': MINT7, 'ESRS E2': ROSE, 'ESRS E3': SKY, 'ESRS E4': WASTE, 'ESRS E5': AMB, 'ESRS S1': VIO, 'ESRS S2': PLUM, 'ESRS S3': PEACH, 'ESRS S4': SIG, 'ESRS G1': RED}
def rowvars(s): return '--h0:#14405A;--h1:#5B829C;--h2:#8FAAC0;--h3:#C6D3DD;--h4:#EEF1F4;--h5:#B9C4CC'
STN = ('Quantified', 'Partly quantified', 'Narrative evidence', 'No DICV data')
XRAMP = ['#14405A', '#5B829C', '#A9BCCB', '#EEF1F4']
STS = [(k, c) for k, c in zip(STN, XRAMP)]
STC = dict(STS)
def rd(fn):
    r = list(csv.reader(open(f'{raw}/daimler/{fn}', encoding='utf-8-sig'))); h = r[0]
    return h, [x + [''] * (len(h) - len(x)) for x in r[1:]]
last = lambda h, n: len(h) - 1 - h[::-1].index(n)
f = lambda v: float(v) if v not in ('', None, '\xa0') else 0.0
def mi(s):
    s = s.strip()
    for i, m in enumerate(M):
        if m.lower() == s.lower() or m[:3].lower() == s[:3].lower(): return i + 1
    raise ValueError(s)
def monthly(fn, col, scale=1.0):
    h, b = rd(fn); c = last(h, col); d = collections.defaultdict(float)
    for r in b: d[(int(r[3]), mi(r[2]))] += f(r[c]) * scale
    return d
MONTHS = [(y, m) for y in (2024, 2025, 2026) for m in range(1, 13) if (y, m) <= (2026, 5)]
def csvl(p): return list(csv.DictReader(open(p, encoding='utf-8-sig')))
led = csvl(out + '/01_metric_ledger.csv')
LR = {}
for r in led:
    if r['value'] != '': LR[(r['metric_id'], r['period'], r['dimension'])] = r
def Lr(m, p, d='Total'): return LR.get((m, p, d))
def L(m, p, d='Total'):
    r = LR.get((m, p, d)); return float(r['value']) if r else None
def dims(m, p): return [(r['dimension'], float(r['value'])) for r in led if r['metric_id'] == m and r['period'] == p and r['dimension'] != 'Total' and r['value'] != '']
cov = csvl(out + '/04_esrs_datapoint_coverage.csv')
fws = [r for r in csvl(out + '/06_framework_coverage_summary.csv') if r['unit_counted'] == 'disclosures']
fidx = csvl(out + '/05_framework_index.csv')
fm = [r for r in csvl(out + '/03_multi_framework_map.csv') if r['source_type'] == 'metric' and r['fit'] != 'Evidence']
risks = csvl(out + '/08_risk_register_to_esrs.csv')
flags = csvl(out + '/09_data_quality_flags.csv')
gaps = csvl(out + '/07_gap_register.csv')
n0 = lambda v: '—' if v is None else f'{v:,.0f}'
def pct(a, b): return None if not b else (a - b) / b * 100
# ------------------------------------------------------------------ svg helpers
def T(x, y, s, a='start', c='lab', extra=''): return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" class="{c}" {extra}>{E(str(s))}</text>'
def svg(W, h, body, label): return f'<svg viewBox="0 0 {W} {h:.0f}" role="img" aria-label="{E(label)}">{body}</svg>'
def legend(items): return '<div class="lg">' + ''.join(f'<span data-s="{i}"><i style="background:{c}"></i>{E(t)}</span>' for i, (c, t) in enumerate(items)) + '</div>'
def hbars(groups, series, label, unit='', lw=170, W=560, fmt=n0):
    mx = max([v for g in groups for v in g[1] if v] or [1]); sc = (W - lw - 96) / mx; y = 4; b = ''
    for g in groups:
        name, vs = g[0], g[1]; gc = g[2] if len(g) > 2 else None; gh = len(vs) * 15
        b += T(lw - 10, y + gh / 2 + 3.5, name, 'end')
        for j, v in enumerate(vs):
            yy = y + j * 15
            if v is None: b += T(lw + 6, yy + 10, 'No data', c='num mut'); continue
            w = max(v * sc, 1.5); fc = gc or series[j][1]
            b += f'<rect class="b bx" data-s="{j}" data-tip="{E(name)}|{E(series[j][0])}|{fmt(v)} {unit}" x="{lw}" y="{yy}" width="{w:.1f}" height="12" rx="2" fill="{fc}"/>' + T(lw + w + 6, yy + 10, fmt(v), c='num')
        y += gh + 9
    return svg(W, y, b, label)
def columns(stacks, series, label, unit, W=560, h=190):
    ml, mb, mt = 40, 30, 8; mx = max(sum(vs) for _, vs in stacks) or 1
    step = 10 ** math.floor(math.log10(mx)); step *= 5 if mx / step > 5 else 2 if mx / step > 2.5 else 1
    if mx / step < 2.5: step /= 2
    ticks = [i * step for i in range(0, math.ceil(mx / step) + 1)]; top = ticks[-1]; ph = h - mb - mt; bw = (W - ml - 4) / len(stacks); b = ''
    for t in ticks:
        y = mt + ph - t / top * ph
        b += f'<line x1="{ml}" x2="{W-4}" y1="{y:.1f}" y2="{y:.1f}" stroke="#B7B7B7" stroke-width="{1 if t == 0 else .5}" stroke-dasharray="{"" if t == 0 else "2 4"}"/>' + T(ml - 6, y + 3.5, f'{t:,.0f}', 'end', 'num mut')
    for i, ((yr, mo), vs) in enumerate(stacks):
        x = ml + i * bw + 1.5; y = mt + ph
        for j, v in enumerate(vs):
            hh = v / top * ph
            if hh > 0.4: b += f'<rect class="b by" data-s="{j}" data-tip="{M[mo-1][:3]} {yr}|{E(series[j][0])}|{v:,.0f} {unit}|Total {sum(vs):,.0f}" x="{x:.1f}" y="{y-hh:.1f}" width="{bw-3:.1f}" height="{max(hh-1.2,.6):.1f}" fill="{series[j][1]}"/>'
            y -= hh
        b += T(x + (bw - 3) / 2, mt + ph + 12, M[mo - 1][0], 'middle', 'num mut')
        if mo == 1 or i == 0: b += T(x, mt + ph + 25, yr, c='lab')
    return svg(W, h, b, label)
def hbar_html(parts, cls=''):
    tot = sum(p[1] for p in parts) or 1
    return f'<div class="hbar {cls}">' + ''.join(f'<div class="hb" style="flex:{v};background:{c};color:{ON(c)}" data-tip="{E(k)}|{v:g} of {tot:g}"><span>{(format(v, 'g') if v / tot > .07 else '')}</span></div>' for k, v, c in parts if v) + '</div>'
def pv(cy, fy): return f'<span data-v="cy">{cy}</span><span data-v="fy">{fy}</span>'
def pvd(cy, fy): return f'<div data-v="cy">{cy}</div><div data-v="fy">{fy}</div>'
def fnum(v, d=0): return '—' if v is None else f'{v:,.{d}f}'
def chg(a, b, word=('up', 'down')):
    p = pct(a, b)
    if p is None: return ''
    return f'{word[0] if p >= 0 else word[1]} {abs(p):.0f}%'
CP, FP = ('CY2024', 'CY2025'), ('FY2024-25', 'FY2025-26')
# ------------------------------------------------------------------ KPIs
cnt = lambda s: sum(1 for r in cov if r['dicv_status'] == s)
hasnum = {r['efrag_id'] for r in csvl(filled_csv) if any(r[k] for k in ('value_CY2024', 'value_CY2025', 'value_CY2026 Jan-May', 'value_FY2024-25', 'value_FY2025-26'))}
num = sum(1 for r in cov if r['dicv_status'] in STN[:2] and r['efrag_id'] in hasnum)
none = cnt('No DICV data'); ev = 359 - num - none
# ------------------------------------------------------------------ overview panels
stds = list(dict.fromkeys(r['standard'] for r in cov))
_STDX = {'ESRS 2': ('General disclosures', 'How the report is prepared, who governs it, the strategy, and how the material topics were chosen. Applies to every company, whatever the topic result.'),
         'ESRS E1': ('Climate change', 'Energy use, Scope 1, 2 and 3 emissions, climate targets and the transition plan.'),
         'ESRS E2': ('Pollution', 'Emissions to air, water and soil, and substances of concern.'),
         'ESRS E3': ('Water and marine resources', 'Water withdrawal, consumption and discharge.'),
         'ESRS E4': ('Biodiversity and ecosystems', 'Sites near sensitive areas and impacts on nature.'),
         'ESRS E5': ('Resource use and circular economy', 'Materials used, waste generated, recycling and reuse.'),
         'ESRS S1': ('Own workforce', 'Employees: numbers, pay, diversity, health and safety, training.'),
         'ESRS S2': ('Workers in the value chain', 'The workers of suppliers and partners.'),
         'ESRS S3': ('Affected communities', 'People living around DICV sites and along its value chain.'),
         'ESRS S4': ('Consumers and end-users', 'Product safety and information for customers.'),
         'ESRS G1': ('Business conduct', 'Ethics, anti-corruption, and how suppliers are treated.')}
def stdtip(code):
    k = code if str(code).startswith('ESRS') else 'ESRS ' + str(code)
    if k not in _STDX: return ''
    t, d = _STDX[k]
    return f' data-tip="{E(k.replace("ESRS ", "") + " · " + t)}|{E(d)}"'
c_status = hbar_html([(k, cnt(k), c) for k, c in STS], 'sm') + '<div class="lg">' + ''.join(f'<span><i style="background:{c}"></i>{k} · {cnt(k)}</span>' for k, c in STS) + '</div>'
MTS = [('Material (group)', SIG, 'Material'), ('Mandatory (ESRS 2)', NAVY, 'Mandatory'), ('Review: group not material, DICV risks found', PEACH, 'Review'), ('Not material (group)', '#D6D6D6', 'Not material'), ('Always reported (technical)', '#8B8B8B', 'Technical')]
MK_ = {k: x for (k, _, _), x in zip(MTS, 'mgrnt')}
mc = collections.Counter(r['materiality'] for r in cov)
c_mat = hbar_html([(l, mc[k], c) for k, c, l in MTS], 'sm') + '<div class="lg">' + ''.join(f'<span><i style="background:{c}"></i>{l} · {mc[k]}</span>' for k, c, l in MTS) + '</div>'
n_rev = mc['Review: group not material, DICV risks found']
FAMS = [('Grid electricity', 'Grid_electricity.csv', PLUM), ('Purchased renewable power', 'ppa_renewable.csv', MINT7), ('On-site solar', 'Captive_Technology_Renewable.csv', AMB), ('Stationary fuels', 'FuelStationaryCombustion.csv', ROSE),
        ('Auxiliary fuels', 'Fuel_Auxiliary.csv', PEACH), ('Vehicle fuels', 'FuelMobileCombustion.csv', SKY), ('Refrigerant top-ups', 'Fugitive.csv', VIO), ('Hazardous waste', 'Waste_Generated.csv', WASTE), ('Road deliveries', 'Downstream_Road.csv', NAVY), ('Rail deliveries', 'Downstream_Rail.csv', OR7)]
QC = {'Grid_electricity.csv': 'Total_Grid_Electricity_Consumed_kWh', 'ppa_renewable.csv': 'Units_of_Power_Purchased', 'Captive_Technology_Renewable.csv': 'Energy_Consumed_kWh', 'FuelStationaryCombustion.csv': 'kpi_Fuel_Quality_multiply_by_Quantity_energy',
      'Fuel_Auxiliary.csv': 'kpi_Fuel_Quality_multiply_by_Quantity_energy', 'FuelMobileCombustion.csv': 'Fuel_Consumed', 'Fugitive.csv': 'emission_fugitive_tco2e', 'Waste_Generated.csv': 'Quantity_Generated',
      'Downstream_Road.csv': 'emission_Downstream_Road_Transport', 'Downstream_Rail.csv': 'emission_Downstream_Rail_Transport'}
FAMS = [(a, b, SIG) for a, b, _ in FAMS]
AV = {}; AVV = {}
for nm, fn, c in FAMS:
    h, b = rd(fn); d = collections.Counter(); v = collections.defaultdict(float); qc = last(h, QC[fn])
    for r in b: k = (int(r[3]), mi(r[2])); d[k] += 1; v[k] += f(r[qc])
    AV[nm] = d; AVV[nm] = v
exec(open(HERE + '/ww_data.py', encoding='utf-8').read())

av_n = {nm: sum(1 for m in MONTHS if AVVX[nm][m] > 0) for nm, _, _ in FAMS}
topgaps = sorted(gaps, key=lambda r: -float(r['priority_score']))[:8]
g_html = ''.join(f'<div class="gap" data-id="{E(r["efrag_id"].replace("ESRS26_",""))}" data-tip="{E(r["datapoint"][:200])}|Needed: {E(r["what_is_needed"][:120])}"><b>{E(r["efrag_id"].replace("ESRS26_",""))}</b><span>{E(r["datapoint"][:78] + ("…" if len(r["datapoint"]) > 78 else ""))}</span><em>score {E(r["priority_score"])}</em></div>' for r in topgaps)
# ------------------------------------------------------------------ metrics
Y1 = [('2024', '#B7B7B7'), ('2025', SIG)]; Y1F = [('FY2024-25', '#B7B7B7'), ('FY2025-26', SIG)]
Y2 = [('2024', '#B7B7B7'), ('2025', SIG)]; Y2F = [('FY2024-25', '#B7B7B7'), ('FY2025-26', SIG)]
def two(groups, ys, yf, unit, lw=170, fmt=n0):
    mk = lambda P, Y: hbars([(l, [L(m, P[0]), L(m, P[1])]) for l, m in groups], Y, '', unit, lw, fmt=fmt)
    return pvd(legend([(c, t) for t, c in Y1 if False] or [(c, t) for t, c in ys]) + mk(CP, ys), legend([(c, t) for t, c in yf]) + mk(FP, yf))
e17 = [('Total energy', 'EN30'), ('Fossil sources', 'EN13'), ('Renewable sources', 'EN22'), ('Petroleum fuels', 'EN10'), ('Grid electricity', 'EN12'), ('On-site solar made', 'EN40')]
p_e17 = two(e17, Y1, Y1F, 'MWh')
grid, ppa, cap = (monthly('Grid_electricity.csv', 'Total_Grid_Electricity_Consumed_kWh', .001), monthly('ppa_renewable.csv', 'Units_of_Power_Purchased', .001), monthly('Captive_Technology_Renewable.csv', 'Energy_Consumed_kWh', .001))
st = monthly('FuelStationaryCombustion.csv', 'kpi_Fuel_Quality_multiply_by_Quantity_energy', 1 / 3.6); ax = monthly('Fuel_Auxiliary.csv', 'kpi_Fuel_Quality_multiply_by_Quantity_energy', 1 / 3.6)
h_, b_ = rd('FuelMobileCombustion.csv'); mob = collections.defaultdict(float)
for r in b_: mob[(int(r[3]), mi(r[2]))] += f(r[last(h_, 'Fuel_Consumed')]) * ((0.84 * 43) if r[h_.index('Fuel_Type')] == 'Diesel' else (0.74 * 44.3)) / 1000 / 3.6
ES = [('Fuels', SIG), ('Grid electricity', NAVY), ('Purchased renewable power', '#8B8B8B'), ('On-site solar', PEACH)]
p_emo = legend([(c, t) for t, c in ES]) + columns([(k, [st[k] + ax[k] + mob[k], grid[k], ppa[k], cap[k]]) for k in MONTHS], ES, 'Monthly energy by source', 'MWh')
gh = [('Scope 1', 'GH01'), ('Scope 2 · market-based', 'GH11'), ('Scope 2 · location-based', 'GH10')]
p_ghg = two(gh, Y2, Y2F, 'tCO₂e')
s1 = [monthly('FuelStationaryCombustion.csv', 'emission_Fuel_Stationary_Combustion'), monthly('Fuel_Auxiliary.csv', 'emission_Fuel_Auxiliary'), monthly('Fugitive.csv', 'emission_fugitive_tco2e'), monthly('FuelMobileCombustion.csv', 'Fuel_Mobile_Combustion')]
SS = [('Stationary diesel', SIG), ('Propane and process gases', PEACH), ('Refrigerant top-ups', NAVY), ('Company vehicles', '#8B8B8B')]
p_s1 = legend([(c, t) for t, c in SS]) + columns([(k, [d[k] for d in s1]) for k in MONTHS], SS, 'Monthly Scope 1 by source', 'tCO₂e')
g24, g25 = dict(dims('GH02', 'CY2024')), dict(dims('GH02', 'CY2025'))
gases = sorted(set(g24) | set(g25), key=lambda g: -(g25.get(g, 0)))
p_gas = legend([(c, t) for t, c in Y2]) + hbars([(g + (' · ozone-depleting' if g == 'R-22' else ''), [g24.get(g), g25.get(g)]) for g in gases if g != 'Carbon dioxide'], Y2, 'Fugitive emissions by gas', 'tCO₂e', 150, fmt=lambda v: f'{v:,.0f}')
w24, w25 = dict(dims('WS01', 'CY2024')), dict(dims('WS01', 'CY2025'))
ws = sorted(dims('WS01', 'CY2025'), key=lambda x: -x[1])
Y3 = [('2024', '#B7B7B7'), ('2025', SIG)]
import re as _re
def _scode(d):
    m = _re.match(r'^(\d+\.\d+)[\s-]+(.*)$', d.strip()); c, n = (m.group(1), m.group(2)) if m else ('', d)
    n = {'Process wastes, residues and sludge': 'Process wastes, residues, sludges', 'Empty barrels/containers/liners contaminated': 'Empty contaminated barrels/containers'}.get(n, n)
    return (c + ' ' + n).strip()[:44]
p_ws = legend([(c, t) for t, c in Y3]) + hbars([(_scode(d), [w24.get(d), v]) for d, v in ws if v > 0 or w24.get(d, 0) > 0], Y3, 'Hazardous waste by stream', 't', 280, 680, fmt=lambda v: f'{v:,.1f}')
wm = monthly('Waste_Generated.csv', 'Quantity_Generated')
p_wm = columns([(k, [wm[k]]) for k in MONTHS if k[0] < 2026], [('Hazardous waste', MINT7)], 'Monthly hazardous waste', 't', h=170)
stt = sorted(dims('GH21', 'FY2025-26'), key=lambda x: -x[1])
p_st = hbars([(d, [v]) for d, v in stt[:8]] + [('All other states', [sum(v for _, v in stt[8:])], '#D6D6D6')], [('Jan–Mar 2026', SIG)], 'Road delivery emissions by destination state', 'tCO₂e', 150)
p_vc = hbars([('Supplier Scope 1+2 · as recorded', [L('VC11', 'CY2024')], '#B7B7B7'), ('After screening 25 mis-keyed rows', [L('VC10', 'CY2024')], SIG)], [('2024', SIG)], 'Supplier Scope 1 and 2', 'tCO₂e', 210)
all_ids = [r['metric_id'] for r in led]; ids = list(dict.fromkeys(all_ids))
ID_EN = [i for i in ids if i.startswith('EN') or i in ('PR01', 'IN01')]; ID_GH = [i for i in ids if (i.startswith('GH') and i not in ('GH20', 'GH21', 'GH51')) or i in ('IN02', 'IN03')]; ID_WS = [i for i in ids if i.startswith('WS') or i in ('IN04', 'IN05')]; ID_WA = [i for i in ids if i.startswith('WA') or i == 'IN06']; ID_S3 = [i for i in ids if i in ('GH20', 'GH21') or i.startswith('VC') or i.startswith('LOC')]
def chg2(m):
    a, b = L(m, 'CY2024'), L(m, 'CY2025'); return a, b
e30a, e30b = chg2('EN30'); r31a, r31b = chg2('EN31'); s1a, s1b = chg2('GH01'); s2a, s2b = chg2('GH10'); m2b = L('GH11', 'CY2025'); w2a, w2b = chg2('WS02')
top_ws = ws[0] if ws else ('', 0)
INS = {
 'en': pv(f'Total energy was <b>{fnum(e30b)} MWh</b> in 2025, {chg(e30b, e30a, ("up", "down"))} on 2024. Renewables supplied <b>{fnum(r31b)}%</b>, against {fnum(r31a)}% the year before.', f'Total energy was <b>{fnum(L("EN30","FY2025-26"))} MWh</b> in FY2025-26 against {fnum(L("EN30","FY2024-25"))} in FY2024-25. Renewables supplied <b>{fnum(L("EN31","FY2025-26"))}%</b>.'),
 'gh': pv(f'Scope 1 was <b>{fnum(s1b)} tCO₂e</b> in 2025 ({chg(s1b, s1a, ("up", "down"))}). Scope 2 is <b>{fnum(s2b)} t</b> location-based and <b>{fnum(m2b)} t</b> market-based, because all purchased power is claimed as renewable.', f'Scope 1 was <b>{fnum(L("GH01","FY2025-26"))} tCO₂e</b> in FY2025-26 against {fnum(L("GH01","FY2024-25"))}. Scope 2 location-based was <b>{fnum(L("GH10","FY2025-26"))} t</b>; market-based <b>{fnum(L("GH11","FY2025-26"))} t</b>.'),
 'ws': pv(f'Hazardous waste was <b>{fnum(w2b)} t</b> in 2025 ({chg(w2b, w2a, ("up", "down"))}). The largest stream is <b>{E(top_ws[0].split("-",1)[-1].strip()[:36])}</b> at {fnum(top_ws[1])} t.', f'Hazardous waste was <b>{fnum(L("WS02","FY2025-26"),0)} t</b> in FY2025-26 (months held: {Lr("WS02","FY2025-26")["months_with_data"] if Lr("WS02","FY2025-26") else "—"} of 12). Non-hazardous waste is not in the files.'),
 's3': f'Deliveries by road and rail gave <b>{fnum(L("GH20","FY2025-26"))} tCO₂e</b> over Jan–Mar 2026 only: one category, one quarter. Supplier Scope 1+2 is <b>{fnum(L("VC10","CY2024"))} t</b> after screening, against {fnum(L("VC11","CY2024"))} as recorded.'}
def roll(title, body, meta='', wide=True):
    return f'<details class="roll{" wide" if wide else ""}"><summary><span class="rt">{title}</span><em>{meta}</em><span class="chev"></span></summary><div class="rbody">{body}</div></details>'
INFO_T = {'ESRS datapoints by how far': 'Counting rule|Each ESRS datapoint is counted once, at the strongest DICV evidence behind it: Quantified, Partly quantified, Narrative evidence or No DICV data.|359 rows = 323 datapoints + 30 virtual GDR rows + 6 technical rows (EFRAG draft, 28 Aug 2026).',
 'Double materiality assessment': 'Readiness check|Seven elements of a double materiality assessment, each rated Held, Partly or Missing against what the files contain. DICV has not run its own assessment; the group result is used as a provisional view.',
 'Monthly values by data family': 'Method|Each line is one family’s monthly value divided by its own peak, so different units share one 0 to 100% scale. The tooltip gives true values. A line stops where a month has no records.',
 'E1-7 energy datapoints': 'Method|Energy by source from the fuel and electricity sheets. Fuel in GJ is converted at 3.6 GJ per MWh. Renewable share = renewable MWh ÷ total MWh.',
 'E1-8 emissions datapoints': 'Method|Scope 1 is the source-system tCO₂e from four sheets. Scope 2 location-based applies the monthly grid factor to every purchased kWh; market-based uses the PPA and green-tariff factors as recorded.',
 'Change in Scope 1+2': 'Method|CY2025 minus CY2024 for each source. It shows where the fall came from, not which action caused it.',
 'Basis of the figures added': 'Tags|Public: a filing or announcement. Company statement: DICV says it, with no meter in the files. Modelled: output of the V4 loss model. Proxy: group intensity applied to DICV volume.',
 'Hazardous waste by stream': 'Method|Tonnes by waste stream from the hazardous-waste sheet. No recovery or disposal route is recorded, so diversion rate cannot be reported.',
 'Largest ESRS gaps': 'Priority|Ranked by the gap register score: how many frameworks the datapoint feeds and whether its standard is material. Click a row to open it in the explorer.'}
def info(t): return f'<span class="info" tabindex="0" role="note" aria-label="{E(t.replace("|", ". "))}" data-tip="{E(t)}">i</span>'
def panel(t, body, wide=False, extra='', inf=''): return f'<div class="panel{" wide" if wide else ""}"><div class="pt"><span>{t}{info(inf or next((v for k, v in INFO_T.items() if t.startswith(k)), "")) if (inf or any(t.startswith(k) for k in INFO_T)) else ""}</span>{extra}</div>{body}</div>'
def tabp(key, idl, insight, panels, on=False, csvlabel='CSV · this tab'):
    return f'<div class="tp{" on" if on else ""}" data-p="{key}" data-ids="{",".join(idl)}"><div class="tabhead"><p class="tip2" style="margin:0;flex:1;min-width:280px">{insight}</p><div class="ca"><button class="btn sm" data-dl="ledger" data-filter="ids">{csvlabel}</button><button class="btn sm ghost" data-kb="method">Know more</button></div></div><div class="grid2">{panels}</div></div>'
# ------------------------------------------------------------------ added data (documents and public reports)
facts = csvl('/home/claude/work/engine/config/facts.csv')
f2e = collections.defaultdict(list)
for r in csvl(out + '/02_metric_to_esrs.csv'):
    if r['rule_id'].startswith('M9'): f2e[r['source']].append(r['efrag_id'].replace('ESRS26_', ''))
BAS = {'Modelled estimate': 'Modelled', 'Public filing': 'Public', 'Public statement': 'Public', 'Company statement': 'Company statement', 'Estimate from group intensity': 'Proxy'}
def fv(r):
    v = float(r['value']); return f'{v:,.0f}' if abs(v) >= 100 or v == int(v) else f'{v:,.1f}'
frows = ''
for r in facts:
    if r['metric_id'] == 'FN03': continue
    ref = r['reference']; lab = 'Daimler Truck ESG Factbook FY2025, via the V4 deep-dive' if 'Factbook' in r['source'] else r['source'][:70]
    lk = f'<a class="src" href="{E(ref)}" target="_blank" rel="noopener">{E(lab)}</a>' if ref.startswith('http') else E(r['source'].split(':')[0] + ' · ' + ref.split(': ', 1)[-1])
    ids = ', '.join(dict.fromkeys(f2e.get(r['metric'], []))) or '—'
    frows += f'<tr><td class="id">{E(ids)}</td><td>{E(r["metric"])}<div class="small">{E(r["note"][:220])}</div></td><td class="r"><b>{('₹' + fv(r) + ' crore') if r['unit'].startswith('₹') else fv(r) + ' ' + E(r['unit'])}</b><div class="small">{E(r["period"])}</div></td><td><span class="pill">{E(BAS.get(r["basis"], r["basis"]))}</span></td><td>{lk}</td></tr>'
dec = [r for r in csvl(out + '/01_metric_ledger.csv') if r['metric_id'] == 'GH51' and r['dimension'] != 'Total']
dec.sort(key=lambda r: float(r['value']))
dmax = max(abs(float(r['value'])) for r in dec); db = ''; yy = 4
for r in dec:
    v = float(r['value']); w = abs(v) / dmax * 250
    db += T(230, yy + 13, r['dimension'], 'end', 'lab') + f'<rect class="b" x="236" y="{yy}" width="{w:.1f}" height="18" rx="2" fill="{SIG}" data-tip="{E(r["dimension"])}|{v:,.0f} tCO₂e, CY2024 to CY2025"/>' + T(242 + w, yy + 13, f'{v:,.0f}', 'start', 'lab')
    yy += 26
p_dec = svg(560, yy + 4, db, 'Change in Scope 1 and 2 market-based emissions by source, CY2024 to CY2025')
bm = collections.Counter(BAS.get(r['basis'], r['basis']) for r in facts if r['metric_id'] != 'FN03')
BMC = {'Public': NAVY, 'Company statement': '#8B8B8B', 'Modelled': SIG, 'Proxy': '#F4A878'}
p_bm = hbar_html([(k, v, BMC.get(k, '#D6D6D6')) for k, v in bm.most_common()]) + '<div class="lg" style="margin-top:10px">' + ''.join(f'<span><i class="dotc" style="background:{BMC.get(k, "#D6D6D6")}"></i>{E(k)} · {v}</span>' for k, v in bm.most_common()) + '</div><p class="small" style="margin-top:12px">Status of the ESRS datapoints these figures reach: E1-5_02, E1-11_01, E1-11_03, SBM-3_07, S1-5_01, E3-4_01, E3-4_04 and E3-4_06 moved from empty or input-held to <b>Partly quantified</b>. None reaches Quantified, because none is a measured DICV figure. Only E2-4_01 stays at input held.</p>'
ID_NW = [r['metric_id'] for r in facts] + ['GH51']
INS['nw'] = f'{sum(1 for r in facts if r['metric_id'] != 'FN03')} figures from the climate-risk analysis and public reports now reach {len(set(i for v in f2e.values() for i in v))} ESRS datapoints. Each is tagged Public, Company statement, Modelled or Proxy, so nothing reads as a measured DICV figure unless it is one. The 2,444 t fall in Scope 1+2 is now split by source; which action drove each part is for DICV to say.'
exec(open(HERE + '/ww_section.py', encoding='utf-8').read())
exec(open(HERE + '/client_section.py', encoding='utf-8').read())
INS['ws'] = INS_WS; INS['wa'] = INS_WA
tabs_html = ('<div class="tabs" data-for="mt"><button class="on" data-t="en">Energy</button><button data-t="gh">Emissions</button><button data-t="ws">Waste</button><button data-t="wa">Water</button><button data-t="sg">Social and governance</button><button data-t="s3">Scope 3</button><button data-t="nw">Documents and public data</button></div><div id="mt">'
    + tabp('en', ID_EN, INS['en'], panel('E1-7 energy datapoints · MWh', p_e17) + panel('Monthly energy by source · MWh', p_emo) + P_EN, True)
    + tabp('gh', ID_GH, INS['gh'], panel('E1-8 emissions datapoints · tCO₂e', p_ghg) + panel('Monthly Scope 1 by source · tCO₂e', p_s1) + panel('Refrigerant top-ups by gas · tCO₂e', p_gas) + P_GH)
    + tabp('ws', ID_WS, INS['ws'], P_WS).replace('class="tp"', 'class="tp" data-yr="2025" data-bd="haz"', 1)
    + tabp('wa', ID_WA, INS['wa'], P_WA).replace('class="tp"', 'class="tp" data-yr="2025" data-bd="src"', 1)
    + tabp('sg', ID_SG, INS['sg'], P_SG)
    + tabp('s3', ID_S3, INS['s3'], panel('Road deliveries by destination state · Jan–Mar 2026 · tCO₂e', p_st) + panel('Supplier Scope 1 and 2 · 2024 · tCO₂e', p_vc))
    + tabp('nw', ID_NW, INS['nw'], panel('Change in Scope 1+2 market-based by source · CY2024 to CY2025 · tCO₂e', p_dec) + panel('Basis of the figures added', p_bm) + roll('Figures added, the ESRS datapoints they fill, and sources', '<div class="tw"><table><thead><tr><th>ESRS datapoint</th><th>Figure</th><th class="r">Value</th><th>Basis</th><th>Source</th></tr></thead><tbody>' + frows + '</tbody></table></div>', f'{len(frows.split("<tr>")) - 1} figures'), csvlabel='CSV · this tab') + '</div>')
FDESC = collections.OrderedDict([
 ('ESRS (2026)', ('ESRS, 2026 draft', 'European Sustainability Reporting Standards, the EU rules for what a company must report under the CSRD. This is the EFRAG draft list of 28 Aug 2026 that the whole page maps against.')),
 ('ESRS (2023)', ('ESRS, 2023 set', 'The first ESRS set adopted in December 2023. The crossmap shows how each 2023 datapoint was renumbered or changed in the 2026 draft.')),
 ('GRI', ('GRI Standards', 'Global Reporting Initiative. Voluntary, widely used standards for reporting a company’s impacts on the economy, environment and people.')),
 ('IFRS S1 / S2', ('IFRS S1 and S2 (ISSB)', 'International standards for sustainability-related financial disclosure. S1 is the general requirements; S2 is climate. They focus on what affects the company’s value.')),
 ('Voluntary Standard (VSME)', ('VSME', 'EFRAG’s voluntary sustainability reporting standard for small and medium companies that are not in CSRD scope. A lighter list of datapoints.')),
 ('Value-chain cap', ('Value-chain cap', 'A limit on what a reporting company may ask smaller suppliers and customers for. The crossmap marks which datapoints sit inside the cap.')),
 ('SFDR PAI', ('SFDR principal adverse impacts', 'EU Sustainable Finance Disclosure Regulation. Investors must report these indicators for the companies they hold, so they ask companies like DICV for the data.')),
 ('Pillar 3', ('Pillar 3 ESG disclosures', 'Bank disclosures on environmental, social and governance risk, set by the European Banking Authority. Banks need this data from the companies they lend to.')),
 ('EU Benchmark Regulation', ('EU Benchmark Regulation', 'EU rules for climate and ESG investment benchmarks. Index providers disclose ESG factors, which draws on company data.')),
 ('EU Climate Law', ('EU Climate Law', 'EU Regulation 2021/1119, which sets the legal goal of climate neutrality by 2050. The crossmap links the climate datapoints that feed it.')),
 ('EU Taxonomy Art. 8', ('EU Taxonomy, Article 8', 'EU classification of environmentally sustainable activities. Article 8 asks companies to report the share of turnover, capex and opex that is taxonomy-aligned.')),
 ('ESRS-40a (non-EU groups)', ('ESRS for non-EU groups (Art. 40a)', 'Standards for non-EU groups with significant EU turnover, under Article 40a of the EU Accounting Directive. A column in the crossmap.')),
 ('EMAS', ('EMAS', 'EU Eco-Management and Audit Scheme. A voluntary scheme where a site publishes a verified environmental statement.')),
])
def FD(name): t, d = FDESC[name]; return E(t + '|' + d)
def trend():
    sr = {'Grid electricity': ({m: v / 1000 for m, v in AVVX['Grid electricity'].items()}, 'MWh'), 'Purchased renewable power': ({m: v / 1000 for m, v in AVVX['Purchased renewable power'].items()}, 'MWh'),
          'On-site solar': ({m: v / 1000 for m, v in AVVX['On-site solar'].items()}, 'MWh'), 'Stationary fuels': ({m: v / 3.6 for m, v in AVVX['Stationary fuels'].items()}, 'MWh'),
          'Auxiliary fuels': ({m: v / 3.6 for m, v in AVVX['Auxiliary fuels'].items()}, 'MWh'), 'Vehicle fuels': (dict(mob), 'MWh'), 'Refrigerant top-ups': (dict(AVVX['Refrigerant top-ups']), 'tCO₂e'),
          'Hazardous waste': (dict(AVVX['Hazardous waste']), 't'), 'Road deliveries': (dict(AVVX['Road deliveries']), 'tCO₂e'), 'Rail deliveries': (dict(AVVX['Rail deliveries']), 'tCO₂e')}
    sr.update(SRX)
    global SR_FAM; SR_FAM = sr
    W = 1100; H = 300; pl, pr, pt, pb = 46, 14, 12, 26; n = len(MONTHSF); pw = W - pl - pr; ph = H - pt - pb; ybase = pt + ph
    LC = ['#DF5900', '#14405A', '#222222', '#8B8B8B', '#F4A878']; DA = ['', '5 3', '1 3']
    X = lambda i: pl + pw * i / (n - 1); Y = lambda v: ybase - v / 100 * ph
    b = ''
    for g in (0, 50, 100):
        b += f'<line x1="{pl}" x2="{pl+pw}" y1="{Y(g):.1f}" y2="{Y(g):.1f}" stroke="{"#B7B7B7" if g == 0 else "#ECECEC"}" stroke-width="1"/>' + T(pl - 6, Y(g) + 4, f'{g}%', 'end', 'num mut')
    for i, m in enumerate(MONTHSF):
        if m[1] == 1: b += f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{pt}" y2="{ybase+4}" stroke="#D6D6D6" stroke-width=".7" stroke-dasharray="2 3"/>' + T(X(i) + 2, ybase + 16, m[0], c='num mut')
    data = []; btn = ''
    for k, (nm, fn, c) in enumerate(FAMS_ALL):
        ser, unit = sr[nm]; col = LC[k % 5]; dash = DA[k // 5]
        vals = [ser.get(m, 0) if AVX[nm][m] else None for m in MONTHSF]; pk = max([v for v in vals if v] or [1])
        data.append(dict(n=nm, u=unit, v=[None if v is None else round(v, 1) for v in vals]))
        segs = []; cur = []
        for i, v in enumerate(vals):
            if v is None:
                if cur: segs.append(cur); cur = []
            else: cur.append((i, v / pk * 100))
        if cur: segs.append(cur)
        g = f'<g class="fs" data-s="{k}" style="--c:{col}">'
        for sg in segs:
            if len(sg) > 1: g += f'<path d="M' + ' L'.join(f'{X(i):.1f},{Y(v):.1f}' for i, v in sg) + f'" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"' + (f' stroke-dasharray="{dash}"' if dash else '') + '/>'
            else: g += f'<circle cx="{X(sg[0][0]):.1f}" cy="{Y(sg[0][1]):.1f}" r="3" fill="{col}"/>'
        b += g + '</g>'
        sw = f'<svg width="22" height="8" viewBox="0 0 22 8" aria-hidden="true"><line x1="1" x2="21" y1="4" y2="4" stroke="{col}" stroke-width="2.5"' + (f' stroke-dasharray="{dash}"' if dash else '') + '/></svg>'
        btn += f'<button class="pillb on" data-s="{k}" aria-pressed="true">{sw}<span>{E(nm)}</span></button>'
    for i in range(n): b += f'<rect class="hit fh" data-mi="{i}" x="{X(i)-pw/(n-1)/2:.1f}" y="{pt}" width="{pw/(n-1):.1f}" height="{ph}" fill="transparent"/>'
    ch_ = svg(W, H, b, 'Monthly values by data family, January 2024 to September 2026, each scaled to its own peak')
    meta = E(json.dumps(dict(m=[f'{M[m[1]-1][:3]} {m[0]}' for m in MONTHSF], s=data), ensure_ascii=False))
    return f'<div class="sw" id="famsw"><span class="swl">Show</span>{btn}<button class="btn sm ghost" id="famall">Show all</button><button class="btn sm ghost" id="famnone">Hide all</button></div><div id="famchart" data-d="{meta}">{ch_}</div>'
c_av = trend()
exec(open(HERE + '/analysis_section.py', encoding='utf-8').read())
# ------------------------------------------------------------------ explorer
filled = collections.defaultdict(list)
for r in csvl(out + '/02_metric_to_esrs.csv'): filled[r['efrag_id']].append(r)
SK = {'Quantified': 'q', 'Partly quantified': 'p', 'Narrative evidence': 'n', 'No DICV data': 'x'}
FK = [('GRI', 'GRI'), ('IFRS S1 / S2', 'IFRS S2'), ('Voluntary Standard (VSME)', 'VSME'), ('Value-chain cap', 'VC CAP'), ('SFDR PAI', 'SFDR'), ('Pillar 3', 'PILLAR 3'), ('EU Benchmark Regulation', 'BENCHMARK'), ('EU Climate Law', 'CLIMATE LAW'), ('EU Taxonomy Art. 8', 'TAXONOMY'), ('EMAS', 'EMAS')]
POS = ('Datapoint match', 'Paragraph match', 'Weaker link', 'Common', 'Common, with ESRS extras', 'Incremental to IFRS', 'Counterpart', 'Partial counterpart', 'In the cap (both size bands)', 'In the cap (more than 10 employees)', 'Yes', 'Feeds (DR level)', 'Full correspondence', 'Partial correspondence')
BAS_BY = {r['metric']: BAS.get(r['basis'], r['basis']) for r in facts}
NEWR = {f'M{i}' for i in range(100, 115)}
XD = []; ex = ''
for s_ in stds:
    cells = ''
    for r in [r for r in cov if r['standard'] == s_]:
        fw = [i for i, (k, _) in enumerate(FK) if r['link_' + k] in POS]
        hs = filled.get(r['efrag_id'], [])
        XD.append(dict(nw=int(any(h['rule_id'] in NEWR for h in hs)), m=MK_[r['materiality']], mb=r['materiality_basis'], mt=r['materiality'], id=r['efrag_id'].replace('ESRS26_', ''), n=r['datapoint'], dr=r['dr'] + ' · ' + r['dr_title'], st=r['dicv_status'], c=r['conditional'], t=r['data_type'], f=fw,
                       h=[dict(b=BAS_BY.get(h['source'], ''), s=h['source'], fit=h['fit'], u=h['unit'], note=h['note'], v=[h['value_CY2024'], h['value_CY2025'], h['value_CY2026 Jan-May'], h['value_FY2024-25'], h['value_FY2025-26']]) for h in hs]))
        cells += f'<i class="dp {SK[r["dicv_status"]]}" data-i="{len(XD)-1}"></i>'
    ex += f'<div class="xr" style="{rowvars(s_)}"><span class="xl"{stdtip(s_)}>{E(s_.upper())}</span><div class="xc">{cells}</div></div>'
explorer = ('<div class="sw" id="xst"><span class="swl">Status</span><button class="pillb on" data-k="">All</button>' + ''.join(f'<button class="pillb" data-k="{SK[k]}"><i class="dotc" style="background:{c}"></i>{E(k)}</button>' for k, c in STS) + '</div>'
            + '<div class="sw" id="xmt"><span class="swl">Scope</span><button class="pillb on" data-k="">All</button>' + ''.join(f'<button class="pillb" data-k="{MK_[k]}">{l}</button>' for k, c, l in MTS[:4]) + '</div>'
            + '<div class="sw" id="xfw"><span class="swl">Feeds</span><button class="pillb on" data-k="">Any</button>' + ''.join(f'<button class="pillb" data-k="{i}" data-tip="{FD(k)}">{l}</button>' for i, (k, l) in enumerate(FK)) + '</div>'
            + f'<div class="sw" id="xnw"><span class="swl">Data</span><button class="pillb on" data-k="">All</button><button class="pillb" data-k="1"><i class="dotc" style="background:{SIG}"></i>Added by the production, waste and water files · {sum(x["nw"] for x in XD)}</button></div>' + '<div class="xcount"><span id="xn"></span></div><div class="xg">' + ex + '</div><div class="xd" id="xd"><span class="ov">Click a square to pin its detail</span></div>')
# ------------------------------------------------------------------ frameworks
def spill(s): c = STC.get(s, '#ECECEC'); return f'<span class="pill" style="background:{c};border-color:{c};color:{ON(c)}">{E(s)}</span>'
fwb = ''
FWN = {'ESRS (2026)': 'ESRS disclosure requirements', 'Voluntary Standard (VSME)': 'VSME'}
for fi, r in enumerate(fws):
    name = r['framework']; rows = [x for x in fidx if x['framework'] == name]; tot = int(r['total'])
    seg = [(k, float(r[k]), c) for k, c in STS] + [('No ESRS datapoint in the crossmap', float(r['No ESRS datapoint']), '#FFFFFF')]
    withd = int(sum(float(r[k]) for k in STN[:3]))
    body = ''.join(f'<tr data-has="{0 if x["dicv_status"] in ("No DICV data", "No ESRS datapoint") else 1}"><td class="id">{E(x["disclosure"])}</td><td>{E(x["title"])}</td><td>{spill(x["dicv_status"]) if x["dicv_status"] != "No ESRS datapoint" else "<span class=small>No ESRS datapoint</span>"}</td><td class="r">{E(x["n_datapoints_with_dicv_data"])} of {E(x["esrs_datapoints_linked"])}</td></tr>' for x in rows)
    hb = ''.join(f'<div class="hb" style="flex:{v};background:{c}" data-tip="{E(name)} · {E(k)}|{v:g} of {tot}"></div>' for k, v, c in seg if v)
    fwb += (f'<details class="fwd" style="--c:{STH.get("ESRS 2")}"><summary><span class="nm ft" data-tip="{FD(name)}">{E(FWN.get(name, name))}</span><div class="hbar">{hb}</div><span class="ct2">{withd} of {tot}</span><span class="chev"></span></summary>'
            f'<div class="fwb"><div class="top"><span>{withd} of {tot} disclosures have DICV data or evidence. The table lists those; the rest have none yet.</span><div class="ca"><button class="btn sm ghost fwall" data-n="{tot}">Show all {tot}</button><button class="btn sm" data-dl="fwidx" data-filter="fw" data-fw="{E(name)}">CSV · {E(FWN.get(name, name))}</button></div></div>'
            f'<div class="tw"><table><thead><tr><th>Disclosure</th><th>Title</th><th>DICV status</th><th class="r">Datapoints with data</th></tr></thead><tbody>{body}</tbody></table></div></div></details>')
FW = ['ESRS (2023)', 'GRI', 'IFRS S1 / S2', 'Voluntary Standard (VSME)', 'Value-chain cap', 'SFDR PAI', 'Pillar 3', 'EU Benchmark Regulation', 'EU Taxonomy Art. 8', 'ESRS-40a (non-EU groups)', 'EMAS']
FL = ['ESRS 2023', 'GRI', 'IFRS S2', 'VSME', 'VC CAP', 'SFDR', 'PILLAR 3', 'BENCHMARK', 'TAXONOMY', 'ESRS-40A', 'EMAS']
FAM = [('Reporting standards', 5, '#F4F4F4', INK), ('Sustainable finance', 3, '#F4F4F4', INK), ('Other frameworks', 3, '#F4F4F4', INK)]
famof = [0] * 5 + [1] * 3 + [2] * 3
mx = '<table class="mx" id="fxt"><thead><tr><th colspan="3"></th>' + ''.join(f'<th class="c fam" colspan="{n}" style="background:{bg};border-bottom:3px solid {dc}">{E(nm)}</th>' for nm, n, bg, dc in FAM) + '</tr><tr><th>Datapoint</th><th>DICV figure</th><th class="r">2025</th>' + ''.join(f'<th class="c ft" data-c="{i}" data-tip="{FD(FW[i])}" style="background:{FAM[famof[i]][2]}">{x}</th>' for i, x in enumerate(FL)) + '</tr></thead><tbody>'
for rid in dict.fromkeys(r['rule_id'] for r in fm):
    rs = [r for r in fm if r['rule_id'] == rid]; a = rs[0]
    v = a['value_CY2025'] or a['value_FY2025-26'] or a['value_CY2024'] or a['value_FY2024-25'] or a['value_CY2026 Jan-May']; per = '' if a['value_CY2025'] else (' · FY25-26' if a['value_FY2025-26'] else (' · 2024' if a['value_CY2024'] else (' · FY24-25' if a['value_FY2024-25'] else ' · Jan-May 2026')))
    if not v: continue
    cells = ''; mm = []
    for ci, fw in enumerate(FW):
        r = next(x for x in rs if x['framework'] == fw); ref = r['framework_reference'].replace('GRI ', '').replace('IFRS ', '').replace('Table ', 'T').replace('Template ', 'T').split(';')[0][:14]
        tip = E(fw + '|' + r['link_status'] + ('|' + r['framework_reference'] if r['framework_reference'] else ''))
        if r['link'] == 'Mapped': mm.append(str(ci))
        cells += f'<td class="c f{famof[ci]}" data-c="{ci}" data-tip="{tip}">' + ('<span class="dot"></span>' + (f'<br><span class="ref">{E(ref)}</span>' if ref and fw in ('ESRS (2023)', 'GRI', 'IFRS S1 / S2', 'Voluntary Standard (VSME)', 'SFDR PAI', 'Pillar 3') else '') if r['link'] == 'Mapped' else '<span class="dot ring"></span>' if r['link'] == 'Lead only' else '<span class="dash">·</span>') + '</td>'
    pill = {'Partial': '<span class="pill amb">Partial</span>', 'Input': '<span class="pill vio">Input</span>'}.get(a['fit'], '')
    mx += f"<tr data-m=\"{','.join(mm)}\"><td class='id'>{E(a['efrag_id'].replace('ESRS26_', ''))}</td><td>{E(a['source'])} {pill}</td><td class='r'><b>{float(v):,.0f}</b> {E(a['unit'])}{per}</td>{cells}</tr>"
mx += '</tbody></table>'
nfx = len(dict.fromkeys(r['rule_id'] for r in fm))
FXF = '<div class="sw" id="fxf" style="margin-top:12px"><span class="swl">Reaches</span><button class="pillb on" data-k="">Any</button>' + ''.join(f'<button class="pillb" data-k="{i}" data-tip="{FD(FW[i])}">{FL[i]}</button>' for i in range(1, 11)) + '</div><div class="xcount"><span id="fxc"></span><span>● mapped · ○ lead only</span></div>'
# ------------------------------------------------------------------ risks
rk = sorted(risks, key=lambda r: -float(r['score'])); PF = {'E': NAVY, 'S': SIG, 'G': '#8B8B8B'}
RW = 560; b = ''; y = 4
for ri, r in enumerate(rk):
    sc = float(r['score']); w = sc * 13; nm = r['risk'].split(' (')[0]; nm = nm[:34] + ('…' if len(nm) > 34 else ''); pd_ = f'data-p="{r["pillar"]}"'
    b += T(250, y + 11, f'{r["risk_id"]} · {nm}', 'end', 'lab', pd_) + f'<rect class="b bx rb" data-r="{ri}" {pd_} data-tip="{E(r["risk_id"]+" · "+r["risk"])}|Score {sc:g} = likelihood {r["likelihood"]} × impact {r["impact"]} × certainty {E(r["certainty"])}|{E(r["esrs_topic"])} · {E(r["iro_type"])}|{E(r["size_inr"][:140])}" x="260" y="{y}" width="{w:.1f}" height="14" rx="2" fill="{PF[r["pillar"]]}"/>' + T(260 + w + 6, y + 11, f'{sc:g} · {r["primary_dr"]}', c='num', extra=pd_); y += 21
RD = [dict(id=r['risk_id'], n=r['risk'], p=r['pillar'], lv=r['level'], cat=r['category'], h=r['horizon'], s=r['score'], l=r['likelihood'], i=r['impact'], c=r['certainty'], size=r['size_inr'], topic=r['esrs_topic'], iro=r['iro_type'], dr=r['primary_dr'], dps=r['esrs_datapoints'], gri=r['gri'], ifrs=r['ifrs'], fw=r['frameworks_reached'], need=r['dicv_data_needed'], cm=r['comment']) for r in rk]
c_rk = svg(RW, y, b, '28 risks by score')
pn = collections.Counter(r['pillar'] for r in risks)
rk_chips = '<div class="sw" id="rkf"><span class="swl">Pillar</span><button class="pillb on" data-k="">All · ' + str(len(risks)) + '</button>' + ''.join(f'<button class="pillb" data-k="{k}"><i class="dotc" style="background:{PF[k]}"></i>{n} · {pn[k]}</button>' for k, n in (('E', 'Environmental'), ('S', 'Social'), ('G', 'Governance'))) + '</div>'
# ------------------------------------------------------------------ quality
SEVC = {'High': INK, 'Medium': SIG, 'Low': '#B7B7B7'}; sevn = collections.Counter(r['severity'] for r in flags)
dq = ''.join(f'<details class="dq" data-sev="{r["severity"]}" style="--sc:{SEVC[r["severity"]]}"><summary><span class="pill sev-{r["severity"]}">{r["severity"]}</span><span class="is">{E(r["issue"])}</span><span class="wh">{E(r["area"])} · {E(r["sheet"])}</span></summary><div class="db">{E(r["detail"])}<br><span class="small">{E(r["rows_affected"])} rows affected · {E(r["flag_id"])}</span></div></details>' for r in flags)
sevf = '<div class="sw" id="sevf"><span class="swl">Severity</span><button class="pillb on" data-sev="">All · ' + str(len(flags)) + '</button>' + ''.join(f'<button class="pillb" data-sev="{k}"><i class="dotc" style="background:{c}"></i>{k} · {sevn[k]}</button>' for k, c in SEVC.items()) + '</div>'
# ------------------------------------------------------------------ decisions
NMR = len(csvl('/home/claude/work/engine/config/mapping_rules.csv'))
NEXT = [('Water and community scope', f'The group puts E3 and S3 below its threshold; the DICV register has water risks (R05, R14) and a community risk (R20). {n_rev} datapoints turn on this call.'),
        ('Grid electricity after March 2024', 'The data shows none from April 2024, while the exposure analysis dates the switch to February 2025. Scope 2 market-based and the renewable share depend on which is right.'),
        ('Certificates for purchased renewables', 'No certificate number sits on any of the 111 purchase rows, so market-based Scope 2 of zero cannot be evidenced yet.'),
        ('Reporting period', 'The headline uses calendar 2025. If DICV reports April to March, the financial-year figures become the headline. The toggle in the header switches every figure.'),
        ('Review the mapping rules', f'Which DICV figure answers which datapoint is set in {NMR} mapping rules and 28 risk rules. They are a judgement and need an owner’s sign-off.'),
        ('Data not yet supplied', 'Metered water, non-hazardous waste, workforce breakdown, governance and targets. Revenue, assets and head count need DICV finance and HR to replace the public figures.')]
nx = ''.join(f'<div class="nx"><span class="nn">{i+1:02d}</span><h4>{E(t)}</h4><p>{E(d)}</p></div>' for i, (t, d) in enumerate(NEXT))
# ------------------------------------------------------------------ datasets
DSM = collections.OrderedDict([
 ('filled', (filled_csv, 'DICV_ESRS_datapoints_filled.csv', 'All 359 datapoints with the DICV value, source, fit, materiality and the 11 frameworks each one feeds')),
 ('ledger', (out + '/01_metric_ledger.csv', 'DICV_01_metric_ledger.csv', 'Every computed DICV figure by metric, dimension and period, with completeness and method')),
 ('m2e', (out + '/02_metric_to_esrs.csv', 'DICV_02_metric_to_esrs.csv', 'Which DICV figure answers which ESRS datapoint, with fit and boundary')),
 ('map', (out + '/03_multi_framework_map.csv', 'DICV_03_multi_framework_map.csv', 'Each DICV figure fanned out to every framework it reaches')),
('dtreg', ('/home/claude/work/engine/config/daimler_regional_data.csv', 'DICV_daimler_regional_data_template.csv', 'Template for Daimler Truck regional values (Japan, Indonesia, Europe, North America, Latin America); fill value, year and source')),
('bench', ('/home/claude/work/engine/config/benchmarks.csv', 'DICV_industry_benchmarks.csv', 'India peer and global truck-maker figures used for the benchmark bands, with sources')),
 ('mat', ('/home/claude/work/engine/config/materiality.csv', 'DICV_materiality_group_result.csv', 'The group materiality result applied to DICV: status, confidence and basis per ESRS standard and disclosure requirement')),
 ('cov', (out + '/04_esrs_datapoint_coverage.csv', 'DICV_04_esrs_datapoint_coverage.csv', 'Per-datapoint status, link to each framework and group materiality')),
 ('fwidx', (out + '/05_framework_index.csv', 'DICV_05_framework_index.csv', 'Every disclosure in 8 frameworks with its DICV status')),
 ('fwsum', (out + '/06_framework_coverage_summary.csv', 'DICV_06_framework_coverage_summary.csv', 'Coverage counts per framework')),
 ('gaps', (out + '/07_gap_register.csv', 'DICV_07_gap_register.csv', 'Datapoints still to fill, ranked by priority, with what is held and what is needed')),
 ('risks', (out + '/08_risk_register_to_esrs.csv', 'DICV_08_risk_register_to_esrs.csv', '28 DICV risks mapped to ESRS topics, datapoints and frameworks')),
 ('flags', (out + '/09_data_quality_flags.csv', 'DICV_09_data_quality_flags.csv', f'{len(flags)} data-quality flags with severity and rows affected')),
 ('supp', (out + '/10_supplier_rollup.csv', 'DICV_10_supplier_rollup.csv', 'Supplier energy and Scope 1+2 rolled up by supplier code, with screening')),
 ('vccap', (out + '/11_supplier_fields_vs_value_chain_cap.csv', 'DICV_11_supplier_fields_vs_value_chain_cap.csv', 'Supplier fields against the value-chain cap')),
 ('wwdata', (out + '/13_monthly_production_waste_water.csv', 'DICV_13_monthly_production_waste_water.csv', 'Monthly vehicles built, hazardous and non-hazardous waste by stream and shop floor, water withdrawn by source and water used by purpose, Jan 2024 to Sep 2026')),
 ('wroutes', ('/home/claude/work/engine/config/waste_routes.csv', 'DICV_waste_routes.csv', 'Each waste stream with its ESRS treatment class, site route, statutory annual limit and vendor, as taken from the client tracking sheets')),
 ('kpi', (out + '/14_client_kpi_tracker.csv', 'DICV_14_client_kpi_tracker.csv', 'The client ESG KPI tracker, 23 KPIs by month for 2026: target, actual, year to date, status and achievement')),
 ('sow', (out + '/15_sow_metric_coverage.csv', 'DICV_15_sow_metric_coverage.csv', 'The 33 scope-of-work metrics against the files supplied: held, partly held or not held, with the value, source, ESRS datapoints and gap')),
 ('power', (out + '/16_power_source_split.csv', 'DICV_16_power_source_split.csv', 'Electricity by source and month, January 2023 to July 2026: on-site solar, third-party wind, solar and co-gen, TNEB, TNEB premium green and IEX')),
 ('recon', (out + '/17_kpi_reconciliation.csv', 'DICV_17_kpi_reconciliation.csv', 'Client tracker against the engine for January to May 2026: value, gap and reason')),
 ('safety', (out + '/18_safety_monthly.csv', 'DICV_18_safety_monthly.csv', 'Injury frequency by month: 2024 as supplied and 2026 from the tracker calculation sheet, with cases and man-hours')),
 ('sowmap', ('/home/claude/work/engine/config/sow_map.csv', 'DICV_sow_map.csv', 'How each scope-of-work metric is matched to the DICV figures behind it')),
 ('drw', (out + '/12_dr_code_warnings.csv', 'DICV_12_dr_code_warnings.csv', 'Disclosure-requirement codes that differ between sources')),
])
DS = {}; csvblocks = ''
for k, (p, fn, desc) in DSM.items():
    t = open(p, encoding='utf-8-sig').read().replace('\r\n', '\n')
    assert '</script' not in t.lower() and '<!--' not in t
    DS[k] = dict(file=fn, rows=max(0, t.count('\n') - 1 + (0 if t.endswith('\n') else 1)), desc=desc)
    csvblocks += f'<script type="text/csv" id="csv-{k}">{t}</script>\n'
# rows via csv module (quoted newlines)
for k, (p, fn, desc) in DSM.items(): DS[k]['rows'] = len(csvl(p))
dlmenu = '<h6>Download CSV</h6>' + ''.join(f'<button data-dl="{k}">{E(v["file"].replace("DICV_","").replace(".csv",""))}<small>{v["rows"]} rows</small></button>' for k, v in DS.items())
dlrows = ''.join(f'<div class="dl"><div><b>{E(v["file"])}</b><small>{v["rows"]:,} rows · {E(v["desc"])}</small></div><button class="btn sm" data-dl="{k}">CSV</button></div>' for k, v in DS.items())
# ------------------------------------------------------------------ know more
srcrows = ''.join(f'<li><code>{fn}</code> · {len(rd(fn)[1]):,} rows · {M[min(m for _, m in AV[nm] if _ == min(y for y, _ in AV[nm]))-1][:3]} {min(y for y, _ in AV[nm])} to {M[max(m for yy, m in AV[nm] if yy == max(y for y, _ in AV[nm]))-1][:3]} {max(y for y, _ in AV[nm])}</li>' for nm, fn, _ in FAMS)
KB = open(HERE + '/knowmore.html', encoding='utf-8').read()
_nm = {'production': 'Production_Daimler.xlsx', 'waste_haz': 'S3.Waste_Generated_Daimler_V3.xlsx', 'waste_nonhaz': 'Waste_Generated_Non-hazardous_v3.xlsx', 'water_withdrawal': 'Water_Withdrawal.csv', 'water_use': 'Water_Use_and_Utilization.csv'}
for _k, _fn in _nm.items():
    _r = [r for r in TD if r['dataset'] == _k]; _ms = sorted({(int(r['year']), int(r['month'])) for r in _r})
    srcrows += f'<li><code>{_fn}</code> · {len(_r):,} rows · {M[_ms[0][1]-1][:3]} {_ms[0][0]} to {M[_ms[-1][1]-1][:3]} {_ms[-1][0]}</li>'
_nsrc = len(FAMS) + len(_nm)
_nrules = len(csvl('/home/claude/work/engine/config/mapping_rules.csv'))
KB = KB.replace('__KPIHEAT__', roll('Month by month · year-to-date status, January to August 2026', c_heat, '23 KPIs', False)).replace('__FWDEFS__', ''.join(f'<li><b>{E(t)}</b>: {E(d)}</li>' for t, d in FDESC.values())).replace('__SRCROWS__', srcrows).replace('__DLROWS__', '__DLROWS2__').replace('__NREV__', str(n_rev)).replace('__NUM__', str(num)).replace('__NRULES__', str(_nrules)).replace('__NFLAGS__', str(len(flags))).replace('__NSRC__', str(_nsrc)).replace('__PROD25__', f'{L("PR01", "CY2025"):,.0f}').replace('__EV__', str(ev)).replace('__NONE__', str(none))
for k in ('Quantified', 'Partly quantified', 'Narrative evidence', 'No DICV data'): KB = KB.replace('__C_' + k.split(',')[0].split()[0].upper() + '__', STC[k])
# ------------------------------------------------------------------ page
ACC = [SIG]
stripe = '<div class="stripe">' + ''.join(f'<i style="background:{c}"></i>' for c in ACC) + '</div>'
def card(id_, acc, tag, title, ins, actions, *blocks, fold=False):
    acc = SIG
    if fold:
        return (f'<section class="card fold shut" id="{id_}" style="--acc:{acc};--tc:{ON(acc)}"><div class="ch foldh" role="button" tabindex="0" aria-expanded="false" aria-controls="{id_}-b"><div class="ct"><span class="tag">{tag}</span><h2>{title}</h2></div><div class="ca">{actions}</div><span class="chev fchev" aria-hidden="true"></span></div>'
                f'<div class="cb" id="{id_}-b">' + (f'<p class="ins">{ins}</p>' if ins else '') + ''.join(blocks) + '</div></section>')
    return f'<section class="card" id="{id_}" style="--acc:{acc};--tc:{ON(acc)}"><div class="ch"><div class="ct"><span class="tag">{tag}</span><h2>{title}</h2></div><div class="ca">{actions}</div></div>' + (f'<p class="ins">{ins}</p>' if ins else '') + ''.join(blocks) + '</section>'
matcfg = csvl('/home/claude/work/engine/config/materiality.csv')
SRC = {'AR25': ('Annual Report 2025', 'https://www.daimlertruck.com/fileadmin/user_upload/documents/investors/reports/annual-reports/2025/daimler-truck-ir-annual-report-2025-incl-combined-management-report-dth-ag.pdf'),
       'AR24': ('Annual Report 2024', 'https://www.daimlertruck.com/fileadmin/user_upload/documents/investors/reports/annual-reports/2024/daimler-truck-ir-annual-report-2024-incl-combined-management-report-dth-ag.pdf'),
       'BWD': ('BWD Strategic review', 'https://csrd.bwdstrategic.com/company/daimler-truck')}
STDSRC = {'ESRS 2': ['AR25'], 'ESRS E1': ['AR25', 'AR24'], 'ESRS E2': ['AR24', 'AR25'], 'ESRS E3': ['AR25', 'BWD'], 'ESRS E4': ['AR25', 'BWD'], 'ESRS E5': ['AR25', 'BWD'], 'ESRS S1': ['BWD', 'AR24'],
          'ESRS S2': ['BWD', 'AR24'], 'ESRS S3': ['AR25', 'BWD'], 'ESRS S4': ['BWD', 'AR24'], 'ESRS G1': ['AR24', 'AR25']}
TOPIC = {'ESRS 2': 'General disclosures', 'ESRS E1': 'Climate change', 'ESRS E2': 'Pollution', 'ESRS E3': 'Water and marine resources', 'ESRS E4': 'Biodiversity and ecosystems', 'ESRS E5': 'Resource use and circular economy',
         'ESRS S1': 'Own workforce', 'ESRS S2': 'Workers in the value chain', 'ESRS S3': 'Affected communities', 'ESRS S4': 'Consumers and end-users', 'ESRS G1': 'Business conduct'}
import re as _re
rkc = collections.defaultdict(list)
for r in risks:
    seen = set(_re.findall(r'\b(E[1-5]|S[1-4]|G1)\b', r['esrs_topic']))
    if r['esrs_topic'].startswith('ESRS 2'): seen = {'2'}
    for x in seen: rkc['ESRS ' + x if x != '2' else 'ESRS 2'].append(float(r['score']))
MCOL = {'Material': SIG, 'Mandatory': NAVY, 'Not material': '#D6D6D6'}
def mrow(std):
    c = next((r for r in matcfg if r['level'] == 'standard' and r['key'] == std), None)
    rows = [r for r in cov if r['standard'] == std]; n = len(rows); cc = collections.Counter(r['materiality'] for r in rows)
    parts = [(l, cc[k], col) for k, col, l in MTS]
    sp = [(k, sum(1 for r in rows if r['dicv_status'] == k), c) for k, c in STS]
    withd = sum(v for k, v, c in sp[:4])
    gs = c['group_status']; conf = c['confidence']
    colr = MCOL.get(gs, VIO)
    links = ' '.join(f'<a class="src" href="{SRC[k][1]}" target="_blank" rel="noopener" data-tip="{E(SRC[k][0] + "|" + c["basis"])}">{SRC[k][0].replace("Annual Report ", "AR ")} ↗</a>' for k in STDSRC[std])
    rs = rkc.get(std, []); mxr = max([len(v) for v in rkc.values()] or [1])
    rbar = (f'<div class="rkb" data-tip="{E(TOPIC[std] + "|" + str(len(rs)) + " DICV risks in the register|Highest score " + (f"{max(rs):g}" if rs else "none"))}"><i style="width:{len(rs)/mxr*100:.0f}%;background:{NAVY}"></i><em>{len(rs)} · max {max(rs):g}</em></div>') if rs else '<span class="small">None in the register</span>'
    return (f'<div class="mrow"><div{stdtip(std)}><b>{E(std.replace("ESRS ", ""))}</b> <span class="small">{TOPIC[std]}</span></div>'
            f'<div><span class="pill" style="background:{colr};border-color:{colr};color:{ON(colr)}">{E(gs)}</span><div class="small" style="margin-top:4px">{E(conf)}</div><div class="srcs">{links}</div></div>'
            f'<div>{hbar_html(parts, "sm")}</div><div>{hbar_html(sp, "sm")}<div class="small" style="margin-top:3px">{withd} of {n} with DICV data or evidence</div></div><div>{rbar}</div></div>')
mat_head = '<div class="mrow mh"><div>Topic</div><div>Group result and where it comes from</div><div>Provisional DICV view · its datapoints</div><div>DICV data held · its datapoints</div><div>DICV risks scored</div></div>'
mat_leg = ('<div class="lg" style="margin-top:4px"><span class="small" style="text-transform:none;letter-spacing:0;font-weight:400">DICV view:</span>' + ''.join(f'<span><i style="background:{c}"></i>{l}</span>' for k, c, l in MTS) + '</div>'
           '<div class="lg" style="margin-top:2px"><span class="small" style="text-transform:none;letter-spacing:0;font-weight:400">Data held:</span>' + ''.join(f'<span><i style="background:{c}"></i>{k}</span>' for k, c in STS) + '</div>')
mat_chart = '<div class="tw"><div class="mt">' + mat_head + ''.join(mrow(x) for x in stds) + '</div></div>'
dr_rows = [r for r in matcfg if r['level'] == 'dr']
dr_html = ''.join(f'<div class="gap" style="cursor:default"><b>{E(r["key"])}</b><span>{E(r["basis"])}</span><em>{E(r["confidence"])}</em></div>' for r in dr_rows)
nsize = sum(1 for r in risks if '₹' in r['size_inr'] and any(ch.isdigit() for ch in r['size_inr']))
DMA = [('Understand the business and value chain', 'Partly', 'Plant, supplier and delivery files are held. A mapped value chain is not.'),
       ('Engage stakeholders', 'Missing', 'Nothing in the files: no survey, interviews or engagement log.'),
       ('List impacts, risks and opportunities', 'Partly', f'{len(risks)} risks are listed, almost all risks. Positive impacts and opportunities are barely covered.'),
       ('Score impact materiality', 'Partly', 'Activity data gives the scale of climate and hazardous-waste impacts. No people-impact data for S1 to S4.'),
       ('Score financial materiality', 'Partly', f'All {len(risks)} risks are scored (likelihood × impact × certainty) and {nsize} carry a money estimate. Opportunities are not scored.'),
       ('Set thresholds and a decision rule', 'Missing', 'DICV has none. The group states its own threshold applies only at group level.'),
       ('Document and sign off', 'Missing', 'No DICV owner, method note or approval is on file.')]
DCOL = {'Held': NAVY, 'Partly': PEACH, 'Missing': '#ECECEC'}
dma_n = collections.Counter(x[1] for x in DMA)
dma_bar = hbar_html([(k, dma_n[k], DCOL[k]) for k in ('Held', 'Partly', 'Missing')], 'sm') + '<div class="lg">' + ''.join(f'<span><i style="background:{DCOL[k]}"></i>{k} · {dma_n[k]}</span>' for k in ('Held', 'Partly', 'Missing')) + '</div>'
dma_rows = ''.join(f'<div class="gap" style="cursor:default"><b style="min-width:60px"><span class="pill" style="background:{DCOL[st_]};border-color:{DCOL[st_]};color:{ON(DCOL[st_])}">{st_}</span></b><span><b>{E(t)}.</b> {E(d)}</span></div>' for t, st_, d in DMA)
exec(open(HERE + '/mat_select.py', encoding='utf-8').read())
_gsc = collections.Counter(r['group_status'] for r in matcfg if r['level'] == 'standard')
_app_n = mc['Material (group)'] + mc['Mandatory (ESRS 2)'] + mc['Always reported (technical)']
_apc8 = collections.Counter(r['dicv_status'] for r in cov if r['materiality'] in ('Material (group)', 'Mandatory (ESRS 2)', 'Always reported (technical)'))
_have8 = _apc8['Quantified'] + _apc8['Partly quantified']; _wr8 = _apc8['Narrative evidence']
def _fstep(n, eyebrow, big, of, sub, bar, leg):
    return (f'<div class="mfs"><div class="mfe"><b>{n}</b>{eyebrow}</div><div class="mfb">{big}<small>{of}</small></div><div class="mfsub">{sub}</div>{bar}'
            f'<div class="lg">{leg}</div></div>')
_arrow = '<div class="mfa" aria-hidden="true"><svg viewBox="0 0 24 24" width="22" height="22"><path d="M4 12h14M13 6l6 6-6 6" fill="none" stroke="#14405A" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></div>'
_n1 = len([1 for k_ in _gsc.elements() if k_ in ('Material', 'Mandatory')])
_f1 = _fstep(1, 'Group result', f'{_n1 / len(stds) * 100:.0f}%', f'{_n1} of {len(stds)} standards', 'Daimler Truck’s own assessment says these topics matter, or apply to every report.',
             hbar_html([(k_, v_, MCOL.get(k_, VIO)) for k_, v_ in _gsc.items()], 'sm'), ''.join(f'<span><i style="background:{MCOL.get(k_, VIO)}"></i>{k_} · {v_}</span>' for k_, v_ in _gsc.items()))
_f2 = _fstep(2, 'Applies to DICV', f'{_app_n / len(cov) * 100:.0f}%', f'{_app_n} of {len(cov)} datapoints', 'The group result turned into the ESRS datapoints DICV is asked to answer, as a provisional view.',
             hbar_html([(l_, mc[k_], c_) for k_, c_, l_ in MTS], 'sm'), ''.join(f'<span><i style="background:{c_}"></i>{l_} · {mc[k_]}</span>' for k_, c_, l_ in MTS))
_f3 = _fstep(3, 'DICV is ready', f'{_have8 / _app_n * 100:.0f}%', f'{_have8} of {_app_n} applicable', f'Applicable datapoints DICV can answer with a figure today, in full or in part. {_wr8} more have written evidence only.',
             hbar_html([(k_, _apc8[k_], c_) for k_, c_ in STS], 'sm'), ''.join(f'<span><i style="background:{c_}"></i>{k_} · {_apc8[k_]}</span>' for k_, c_ in STS))
MFLOW = f'<div class="mflow">{_f1}{_arrow}{_f2}{_arrow}{_f3}</div>'
matcard = card('materiality', MINT7, '08', 'ESRS readiness',
    f'<b>DICV has not run its own double materiality assessment.</b> The group result is applied as a provisional starting view. Where the group says not material but the DICV risk register shows a risk, the topic is marked Review: {n_rev} ESRS datapoints.',
    '<button class="btn sm" data-dl="mat">CSV · materiality</button><button class="btn sm ghost" data-kb="method">Know more</button>',
    MFLOW, MAT_SEL, roll('Know more · the group result by standard, and the seven assessment steps', mat_leg + mat_chart + '<div class="panel" style="margin-top:14px"><div class="pt"><span>Double materiality assessment · what the DICV data covers</span></div>' + dma_bar + roll('The seven elements, one by one', dma_rows, f'{dma_n["Partly"]} partly · {dma_n["Missing"]} missing', False) + '</div>' + roll('Disclosure requirements the group marks not material, inside a material standard', dr_html + '<p class="legend-note">Source links open the group reports. The group report names the seven material areas; DICV’s own list can differ once it is assessed.</p>', f'{len(dr_rows)} disclosure requirements'), 'provisional view, data held, assessment steps', True))

# ------------------------------------------------------------------ benchmarks
BM = csvl('/home/claude/work/engine/config/benchmarks.csv')
REV = 10430.9
DIC = {'en_veh': (L('IN01', 'CY2025'), 'CY2025', f'Total energy 2025 ÷ {L("PR01", "CY2025"):,.0f} vehicles built (production file)'),
       'sc12_veh': (L('IN02', 'CY2025'), 'CY2025', f'Scope 1+2 location-based 2025 ÷ {L("PR01", "CY2025"):,.0f} vehicles built'),
       'ren': (L('EN31', 'CY2025'), 'CY2025', 'Renewable share of total energy, 2025'),
       'sc12_rev': (L('GH30', 'FY2024-25') / REV, 'FY2024-25', 'Scope 1+2 location-based FY2024-25 ÷ revenue ₹10,431 crore'),
       'en_rev': (L('EN30', 'FY2024-25') * 3.6 / REV, 'FY2024-25', 'Total energy FY2024-25 in GJ ÷ revenue ₹10,431 crore')}
DIC['water_veh'] = (L('IN06', 'CY2025'), 'CY2025', 'Water withdrawn 2025 ÷ vehicles built. The group figure is water use, so the two are close but not the same measure.')
DIC['waste_veh'] = (L('IN04', 'CY2025'), 'CY2025', 'Hazardous and non-hazardous waste 2025 ÷ vehicles built. Group figure covers engine and axle plants too.')
DIC['divert'] = (L('WS09', 'CY2025'), 'CY2025', 'Share of waste with a recorded reuse, recycling or recovery route. The group measures recovery by its own definition, so read it as direction, not a ranking.')
DIC['ren_el'] = (L('EN32', 'CY2025'), 'CY2025', 'Share of electricity bought or generated from renewable sources, 2025')
DIC['plant_co2'] = (L('GH31', 'CY2025'), 'CY2025', 'Oragadam Scope 1+2 market-based, 2025. Market-based because the Japan filing counts purchased renewable certificates.')
BMK = [('en_veh', 'Energy per vehicle', 'MWh', 2), ('sc12_veh', 'Scope 1+2 per vehicle', 'tCO₂e', 2), ('ren', 'Renewable share of energy', '%', 0), ('sc12_rev', 'Scope 1+2 per ₹ crore of revenue', 'tCO₂e', 2), ('en_rev', 'Energy per ₹ crore of revenue', 'GJ', 1), ('plant_co2', 'Scope 1+2 at one production site', 'tCO₂e', 0), ('water_veh', 'Water per vehicle', 'm³', 1), ('waste_veh', 'Waste per vehicle', 'kg', 0), ('divert', 'Waste diverted from disposal', '%', 0)]
GB = {'India peers': NAVY, 'Global truck makers': '#E0803F'}
def bench():
    W = 1100; x0 = 290; x1 = 1010; rh = 64; y = 8; b = ''; H0 = 30
    for k, nm, un, dg in BMK:
        rows = [r for r in BM if r['key'] == k]; dv, dper, dnote = DIC[k]
        mx = max([float(r['value']) for r in rows] + [dv]) * 1.12; X = lambda v: x0 + (x1 - x0) * v / mx
        if k == 'sc12_rev': b += T(8, y + 12, 'PER ₹ CRORE OF REVENUE · India peers only; global makers report per € million, so no global band', 'start', 'num mut'); y += 22
        if k == 'en_veh': b += T(8, y + 12, 'PER VEHICLE · India peers and global truck makers', 'start', 'num mut'); y += 22
        if k == 'plant_co2': b += T(8, y + 12, 'GLOBAL TRUCK MAKERS ONLY · no India peer publishes these', 'start', 'num mut'); y += 22
        cy = y + 30
        b += T(8, cy - 2, nm, 'start', 'lab', 'style="font-weight:700"') + T(8, cy + 14, f'{un}{" per vehicle" if k.endswith("veh") else (" per ₹ crore" if k.endswith("rev") else (" per site · DICV market-based" if k == "plant_co2" else (" of waste" if k == "divert" else "")))} · DICV {dper}', 'start', 'num mut')
        b += f'<line x1="{x0}" x2="{x1}" y1="{cy+12}" y2="{cy+12}" stroke="#D6D6D6" stroke-width="1"/>' + T(x0, cy + 28, '0', 'middle', 'num mut') + T(x1, cy + 28, f'{mx:,.{dg if mx < 10 else 0}f}', 'end', 'num mut')
        for g, col in GB.items():
            vs = [(float(r['value']), r['entity']) for r in rows if r['group'] == g]
            if not vs: continue
            lo, hi = min(v for v, _ in vs), max(v for v, _ in vs); av = sum(v for v, _ in vs) / len(vs)
            tip = E(f'{g} · {len(vs)} compan{"y" if len(vs) == 1 else "ies"}|' + '|'.join(f'{e}: {v:,.{dg}f} {un}' for v, e in sorted(vs)) + f'|Average {av:,.{dg}f} {un}')
            wd = max(X(hi) - X(lo), 5)
            b += f'<rect class="bnd" x="{X(lo):.1f}" y="{cy-14}" width="{wd:.1f}" height="26" rx="2" fill="{col}" fill-opacity=".16" stroke="{col}" stroke-opacity=".5" data-tip="{tip}"/>'
            b += f'<line x1="{X(av):.1f}" x2="{X(av):.1f}" y1="{cy-18}" y2="{cy+16}" stroke="{col}" stroke-width="2.5" data-tip="{tip}"/>'
        b += f'<circle cx="{X(dv):.1f}" cy="{cy-1}" r="7.5" fill="{SIG}" stroke="#fff" stroke-width="2" class="dmk" data-tip="{E("DICV · " + dper + "|" + f"{dv:,.{dg}f} {un}" + "|" + dnote)}"/>' + T(X(dv), cy - 20, f'{dv:,.{dg}f}', 'middle', 'lab', f'style="font-weight:700;fill:{SIG}"')
        y += rh
    return svg(W, y + 6, b, 'DICV against India peer and global truck-maker averages, shaded bands show the peer range and the bar shows the average')
bench_leg = '<div class="lg" style="margin:4px 0 8px"><span><i style="background:' + SIG + ';border-radius:50%"></i>DICV</span><span><i style="background:' + NAVY + ';opacity:.35"></i>India peers · range, bar = average</span><span><i style="background:#E0803F;opacity:.4"></i>Global truck makers · range, bar = average</span></div>'
bm_tbl = '<div class="tw"><table><thead><tr><th>Measure</th><th>Company</th><th class="r">Value</th><th>Year</th><th>Basis</th><th>Source</th></tr></thead><tbody>' + ''.join(f'<tr><td>{E(r["metric"])}</td><td>{E(r["entity"])}<div class="small">{E(r["group"])}</div></td><td class="r"><b>{float(r["value"]):g}</b> <span class="small">{E(r["unit"])}</span></td><td>{E(r["year"])}</td><td><span class="pill">{E(r["basis"])}</span></td><td><a class="src" href="{E(r["url"])}" target="_blank" rel="noopener">{E(r["source"][:60])}</a><div class="small">{E(r["note"])}</div></td></tr>' for r in BM) + '</tbody></table></div>'
BMINFO = 'How to read this|Each row has its own scale. The shaded band is the range of the peers shown; the bar is their simple average (not weighted by size). The orange dot is DICV.|DICV per vehicle divides by the vehicles built in 2025 from the production file (trucks, buses and cabs are not split). Peer vehicle mixes differ: Tata Motors, Mahindra and Eicher include cars, tractors or motorcycles, so their per-vehicle values are lower than a truck maker would show.|Global makers report per € million, so per-revenue rows show India peers only.'
c_bench = bench()

# ---- industry-average strips shown on the metric and KPI cards (section 02) when the toggle is on
LOWER_B = {'en_veh', 'sc12_veh', 'sc12_rev', 'en_rev', 'plant_co2', 'water_veh', 'waste_veh'}
BMU = {'en_veh': 'MWh per vehicle', 'sc12_veh': 'tCO₂e per vehicle, location-based', 'ren': '% of total energy', 'water_veh': 'm³ per vehicle, water withdrawn', 'waste_veh': 'kg per vehicle, all waste', 'divert': '% of waste diverted'}
BMN = {k: (nm, dg) for k, nm, un, dg in BMK}
GKEY = {'in': 'India peers', 'gl': 'Global truck makers'}


def bm_block(k, g):
    nm, dg = BMN[k]; dv, dper, dnote = DIC[k]; rows = [r for r in BM if r['key'] == k and r['group'] == GKEY[g]]; col = GB[GKEY[g]]
    head = f'<div class="bmh">{E(nm)} <span>{E(BMU.get(k, ""))} · DICV {E(dper)}</span></div>'
    if not rows: return f'<div class="bmx" data-g="{g}">{head}<div class="bmn">No {"India peer" if g == "in" else "global truck maker"} publishes this measure.</div></div>'
    vs = [(float(r['value']), r['entity'], r['year']) for r in rows]; av = sum(v for v, _, _ in vs) / len(vs)
    W, h = 320, 34; mx = max([v for v, _, _ in vs] + [dv]) * 1.12; X = lambda v: 8 + (W - 16) * v / mx; b = f'<line x1="8" x2="{W - 8}" y1="20" y2="20" stroke="#D6D6D6"/>'
    for v, e, yr in vs: b += f'<circle cx="{X(v):.1f}" cy="20" r="4.5" fill="#fff" stroke="{col}" stroke-width="2" data-tip="{E(e + " · " + yr + "|" + f"{v:,.{dg}f}" + " " + BMU.get(k, ""))}"/>'
    b += f'<line x1="{X(av):.1f}" x2="{X(av):.1f}" y1="11" y2="29" stroke="{col}" stroke-width="2.5" data-tip="{E(GKEY[g] + " average|" + f"{av:,.{dg}f}" + " " + BMU.get(k, "") + "|Simple mean of " + str(len(vs)) + " compan" + ("y" if len(vs) == 1 else "ies"))}"/>'
    b += f'<circle cx="{X(dv):.1f}" cy="20" r="6.5" fill="{SIG}" stroke="#fff" stroke-width="2" data-tip="{E("DICV · " + dper + "|" + f"{dv:,.{dg}f}" + " " + BMU.get(k, "") + "|" + dnote)}"/>'
    b += T(X(dv), 9, f'{dv:,.{dg}f}', 'middle', 'lab', f'style="font-weight:700;fill:{SIG}"')
    good = (dv < av) if k in LOWER_B else (dv > av); pc = abs(dv - av) / av * 100 if av else 0
    lab, c_ = VCLS['better' if good else 'worse']; word = 'below' if dv < av else 'above'
    txt = f'DICV {dv:,.{dg}f} is {word} the {GKEY[g]} average of {av:,.{dg}f} ({len(vs)} compan{"y" if len(vs) == 1 else "ies"}), {pc:.0f}% {"lower" if dv < av else "higher"}. {"Lower" if k in LOWER_B else "Higher"} is better.'
    return (f'<div class="bmx" data-g="{g}">{head}<div class="bmr">{svg(W, h, b, "DICV against the " + GKEY[g] + " average")}<div class="bmv"><span class="pill" style="background:{c_};border-color:{c_};color:{ON(c_)}">{lab}</span><span>{E(txt)}</span></div></div></div>')


def ks_block(k, measure, g, rows, meta):
    col = GB[GKEY[g]]; dkey = meta.get('dicv_key'); dv = (KP[k]['act'] * (100 if KP[k]['unit'] == '%' else 1) if dkey == 'kpi' else float(DIC[dkey][0])) if dkey else float(meta['dicv_value']); dlab = ('tracker, to Aug 2026' if dkey == 'kpi' else DIC[dkey][1]) if dkey else meta['dicv_label']; dg = int(meta.get('dg') or 1); un = meta['unit']; lowb = meta.get('lower_better', '1') == '1'
    head = f'<div class="bmh">{E(measure)} <span>{E(un)} · DICV {E(dlab)}</span></div>'
    rr = [r for r in rows if r['group'] == GKEY[g]]
    if not rr: return f'<div class="bmx" data-g="{g}">{head}<div class="bmn">No {"India peer" if g == "in" else "global truck maker"} publishes this measure.</div></div>'
    vs = [(float(r['value']), r['entity'], r['year']) for r in rr]; av = sum(v for v, _, _ in vs) / len(vs)
    W, h = 320, 34; mx = max([v for v, _, _ in vs] + [dv]) * 1.12 or 1; X = lambda v: 8 + (W - 16) * v / mx; b = f'<line x1="8" x2="{W - 8}" y1="20" y2="20" stroke="#D6D6D6"/>'
    for v, e, yr in vs: b += f'<circle cx="{X(v):.1f}" cy="20" r="4.5" fill="#fff" stroke="{col}" stroke-width="2" data-tip="{E(e + " · " + yr + "|" + f"{v:,.{dg}f} {un}")}"/>'
    b += f'<line x1="{X(av):.1f}" x2="{X(av):.1f}" y1="11" y2="29" stroke="{col}" stroke-width="2.5" data-tip="{E(GKEY[g] + " average|" + f"{av:,.{dg}f} {un}" + "|Simple mean of " + str(len(vs)))}"/>'
    b += f'<circle cx="{X(dv):.1f}" cy="20" r="6.5" fill="{SIG}" stroke="#fff" stroke-width="2" data-tip="{E("DICV · " + dlab + "|" + f"{dv:,.{dg}f} {un}")}"/>' + T(X(dv), 9, f'{dv:,.{dg}f}', 'middle', 'lab', f'style="font-weight:700;fill:{SIG}"')
    good = (dv < av) if lowb else (dv > av); lab, c_ = VCLS['flat' if abs(dv - av) < 1e-9 else ('better' if good else 'worse')]
    txt = f'DICV {dv:,.{dg}f} against the {GKEY[g]} average of {av:,.{dg}f} ({len(vs)}). {"Lower" if lowb else "Higher"} is better.'
    return f'<div class="bmx" data-g="{g}">{head}<div class="bmr">{svg(W, h, b, "DICV against the " + GKEY[g] + " average")}<div class="bmv"><span class="pill" style="background:{c_};border-color:{c_};color:{ON(c_)}">{lab}</span><span>{E(txt)}</span></div></div></div>'


def ks_fill(html):
    """Under the toggle on a KPI card: a strip for each measure shown beside the chart, a note where a peer set publishes nothing."""
    def f(m):
        k = int(m.group(1)); allr = KPEER.get(k, []); o = ''
        for meas in dict.fromkeys(r['measure'] for r in allr):
            rs = [r for r in allr if r['measure'] == meas]
            for g in ('in', 'gl'):
                gr = [r for r in rs if PGK_R[r['group']] == g]
                ln = [r for r in gr if r['mode'] == 'line']
                if ln:
                    av = sum(float(r['kpi_value']) for r in ln) / len(ln); dg = 0 if av >= 100 else int(ln[0].get("dg") or 1)
                    o += (f'<div class="bmx" data-g="{g}"><div class="bmk"><i style="background:{GB[GKEY[g]]}"></i><b>{GKEY[g]} average {av:,.{dg}f}</b> {E(ln[0]["unit"])} on the chart · ' +
                          '; '.join(f'{E(r["entity"])} {float(r["kpi_value"]):,.{dg}f}' for r in ln) + f' · {E(ln[0]["year"])}. Annual figures, drawn as a reference line.</div></div>')
                if any(r['mode'] == 'strip' for r in gr): o += ks_block(k, meas, g, [r for r in gr if r['mode'] == 'strip'], [r for r in gr if r['mode'] == 'strip'][0])
                elif not gr: o += f'<div class="bmx" data-g="{g}"><div class="bmh">{E(meas)}</div><div class="bmn">{PNOTE.get((k, g)) or "No " + ("India peer" if g == "in" else "global truck maker") + " publishes this measure."}</div></div>'
        if not allr: o = KS_NONE.get(k, '')
        return f'<div class="bmz">{o}</div>' if o else ''
    return _re.sub(r'<!--KS:(\d+)-->', f, html)


PGK_R = {'India peers': 'in', 'Global truck makers': 'gl'}
PNOTE = {(15, 'gl'): 'Global truck makers report injuries on other definitions (rates of 1.4 to 17.8 per million hours), so no band is drawn.'}
_kn = {3: 'No peer publishes upstream and downstream transport emissions per vehicle or per tonne-kilometre. Peers give totals, which scale with company size.',
       4: 'Peers publish emissions from use of sold products as totals (Tata Motors 151 million t, Daimler Truck 306 million t), which scale with company size, so an average would mislead.',
       5: 'Only PACCAR publishes a figure per vehicle-kilometre (1,066 g CO2e, 2023). Scania gives an index and Iveco a percent change, so there is no like-for-like band.',
       7: 'This counts DICV’s own suppliers. No peer publishes the same count.', 8: 'This counts DICV’s own parts. No peer publishes the same count.',
       10: 'Peers publish the share of water recycled (Ashok Leyland 68%, Iveco 74.7%), which is a different measure from water neutrality, so no band is drawn.',
       12: 'Only VECV gives a figure (475 t of conventional packaging replaced by reusable), in tonnes and not parts, so it cannot be compared.',
       16: 'Peers give hours per employee (Daimler Truck 9.3, Iveco 9.7). The tracker counts man-days, so the units do not match. Indian peers give only the share of staff trained.',
       17: 'Peers report the share of suppliers assessed (Daimler Truck 76%, Volvo 93%). This KPI counts suppliers, so the two are not comparable.',
       20: 'Only three peers state how many board meetings they held (TVS 8, Bajaj 8, Volvo 12), too few for a band.',
       21: 'Peers report whether their sustainability data is assured, a yes or no. This KPI is a count, so there is no peer equivalent.',
       22: 'No peer publishes a count or share of product-safety features.',
       23: 'Peers report CSR spent against their 2% obligation (Eicher 50 of 67 crore, Mahindra 152 of 152 crore). The files hold no DICV obligation figure, so no band is drawn.'}
KS_NONE = {k: f'<div class="bmx" data-g="in"><div class="bmn">{E(v)}</div></div><div class="bmx" data-g="gl"><div class="bmn">{E(v)}</div></div>' for k, v in _kn.items()}


def bm_fill(html):
    def f(m):
        return '<div class="bmz">' + ''.join(bm_block(k, g) for k in m.group(1).split(',') for g in ('in', 'gl')) + '</div>'
    return _re.sub(r'<!--BM:([a-z0-9_,]+)-->', f, html)


# ---- Daimler Truck group view (same chart area, toggled)
DTR = csvl('/home/claude/work/engine/config/daimler_regions.csv')
DTD = [r for r in csvl('/home/claude/work/engine/config/daimler_regional_data.csv') if r['value'].strip()]
DTM = [('en_veh', 'Energy per vehicle', 'MWh', 2), ('sc12_veh', 'Scope 1+2 per vehicle · location-based', 'tCO₂e', 2), ('ren', 'Renewable share of energy', '%', 0), ('plant_co2', 'CO₂ at one plant', 'tCO₂e', 0), ('water_veh', 'Water per vehicle', 'm³', 1), ('waste_veh', 'Waste per vehicle', 'kg', 0), ('divert', 'Waste diverted from disposal', '%', 0)]
GONLY = ('water_veh', 'waste_veh', 'divert')
DTG = {r['key']: r for r in BM if r['entity'].startswith('Daimler Truck') and r['key'] in ('en_veh', 'sc12_veh', 'ren', 'plant_co2', 'water_veh', 'waste_veh', 'divert')}
RGC = {'Asia': NAVY, 'Global Daimler': '#8B8B8B'}
REGS = [('Japan', 'Japan', 'Asia'), ('Indonesia', 'Indonesia', 'Asia'), ('Europe', 'Europe', 'Global Daimler'), ('North America', 'USA', 'Global Daimler'), ('Latin America', 'LatAm', 'Global Daimler')]
NPT = {'Indonesia': 'No energy or CO₂ total found for KRM or MKM in Fuso, KTB or Daimler Truck Asia reports. KRM built about 25,000 trucks a year in Nov 2024 (45% utilisation).', 'North America': 'DTNA reports targets and plant awards only. No energy or CO₂ totals per plant or per truck found. Portland has been CO₂-neutral since 2020.', 'Europe': 'Not published for this measure.', 'Latin America': 'Not published for this measure.', 'Japan': 'Not published for this measure.'}
def bench_dt():
    W = 1100; x0 = 250; x1 = 700; rh = 92; y = 8; b = ''
    for k, nm, un, dg in DTM:
        g = float(DTG[k]['value']); dv, dper, dnote = DIC[k]; reg = {r['region']: r for r in DTD if r['metric_key'] == k}
        mx = max([g, dv] + [float(r['value']) for r in reg.values()]) * (1.0 if k == 'divert' else 1.15); X = lambda v: x0 + (x1 - x0) * v / mx; cy = y + 38
        sub = {'plant_co2': 'tCO₂e · bases differ, hover · DICV market-based', 'ren': '% · DICV CY2025', 'divert': '% of waste · definitions differ, hover', 'water_veh': 'm³ per vehicle · water withdrawn · DICV CY2025'}.get(k, f'{un} per vehicle · DICV {dper}')
        b += T(8, cy - 2, nm, 'start', 'lab', 'style="font-weight:700"') + T(8, cy + 14, sub, 'start', 'num mut')
        b += f'<line x1="{x0}" x2="{x1}" y1="{cy+12}" y2="{cy+12}" stroke="#D6D6D6"/>' + T(x0, cy + 28, '0', 'middle', 'num mut') + T(x1, cy + 28, f'{mx:,.{dg if mx < 10 else 0}f}', 'end', 'num mut')
        gl = 'Group avg per site' if k == 'plant_co2' else 'Group'
        gt = E(f'Daimler Truck group · 2025|{g:,.{dg}f} {un}|' + DTG[k]['note'] + '|All regions together: the group does not publish Asia, Europe, USA or Latin America separately.')
        b += f'<rect class="bnd" x="{x0}" y="{cy-14}" width="{X(g)-x0:.1f}" height="26" rx="2" fill="#8B8B8B" fill-opacity=".12" data-tip="{gt}"/><line x1="{X(g):.1f}" x2="{X(g):.1f}" y1="{cy-18}" y2="{cy+16}" stroke="#222" stroke-width="3" data-tip="{gt}"/>' + T(X(g), cy - 22, f'{gl} {g:,.{dg}f}', 'middle', 'lab', 'style="font-weight:700"')
        for ri, r in enumerate(sorted(reg.values(), key=lambda q: float(q['value']))):
            v = float(r['value']); c_ = RGC.get(r['group'], '#8B8B8B')
            b += f'<path d="M{X(v):.1f},{cy-10} l8,10 l-8,10 l-8,-10 z" fill="{c_}" stroke="#fff" stroke-width="1.5" data-tip="{E(r["region"] + " · " + r["year"] + "|" + f"{v:,.{dg}f} {un}" + "|" + r["metric"] + "|" + r["source"])}"/>' + T(X(v), cy + 40 + (ri % 2) * 14, f'{r["region"]} {v:,.{dg}f}', 'middle', 'lab', f'style="font-weight:700;fill:{c_}"')
        lab_y = cy - 22 if abs(X(dv) - X(g)) > 120 else cy + 40
        b += f'<circle cx="{X(dv):.1f}" cy="{cy-1}" r="7.5" fill="{SIG}" stroke="#fff" stroke-width="2" class="dmk" data-tip="{E("DICV · " + dper + "|" + f"{dv:,.{dg}f} {un}" + "|" + dnote)}"/>' + T(X(dv), lab_y, f'DICV {dv:,.{dg}f}', 'middle', 'lab', f'style="font-weight:700;fill:{SIG}"')
        # region slots: every region is on the chart, filled or marked not published
        for i, (rk, rl, rg) in enumerate([] if k in GONLY else REGS):
            sx = 735 + i * 72; c_ = RGC[rg]; r = reg.get(rk)
            if r:
                b += f'<path d="M{sx+22},{cy-18} l9,11 l-9,11 l-9,-11 z" fill="{c_}" data-tip="{E(rk + " · " + r["year"] + "|" + f"{float(r["value"]):,.{dg}f} {un}" + "|" + r["source"])}"/>' + T(sx + 22, cy + 18, f'{float(r["value"]):,.{dg}f}', 'middle', 'lab', f'style="font-weight:700;fill:{c_}"')
            else:
                b += f'<path d="M{sx+22},{cy-18} l9,11 l-9,11 l-9,-11 z" fill="#fff" stroke="{c_}" stroke-width="1.5" stroke-dasharray="3 2" data-tip="{E(rk + "|Not published|" + NPT.get(rk, "Not published"))}"/>' + T(sx + 22, cy + 18, 'n/p', 'middle', 'num mut')
            if k == DTM[0][0]: b += T(sx + 22, y + 6, rl.upper(), 'middle', 'num mut', f'style="fill:{c_}"')
        if k in GONLY: b += T(735, cy + 4, 'Group figure only · no regional split is published', 'start', 'num mut')
        y += rh
    return svg(W, y + 4, b, 'DICV against the Daimler Truck group average, with Japan, Indonesia, Europe, USA and Latin America shown on the right')
LVL = {'full': ('#DF5900', 'Reported'), 'partial': ('#F4A878', 'Partial'), 'none': ('#FFFFFF', 'Not published')}
def rgcard(r):
    c_, lab = LVL[r['level']]
    return f'<div class="rg"><div class="rgt"><i style="background:{c_};border:1px solid {SIG if r["level"] != "full" else c_}"></i><b>{E(r["region"])}</b><span class="small">{E(r["group"])}</span></div><div class="rgs">{E(r["status"])}</div><p class="small">{E(r["fact"])}</p><a class="src" href="{E(r["url"])}" target="_blank" rel="noopener">{E(r["source"][:48])}</a></div>'
dwin = [x for x in DTM if x[0] in ('en_veh', 'sc12_veh') and float(DTG[x[0]]['value']) > DIC[x[0]][0]] + [x for x in DTM if x[0] == 'ren' and DIC['ren'][0] > float(DTG['ren']['value'])]
dt_msg = f'DICV is below the Daimler Truck group on energy and Scope 1+2 per vehicle, and above it on renewable share. Regions: Europe (Wörth, 2022) used 3.51 MWh per vehicle, about {3.51 / DIC["en_veh"][0]:.1f} times DICV, and bought green power covering about 19% of its energy against DICV’s 67%. Japan (Kawasaki) and Latin America (two Brazilian plants, estimate) report 21,547 t and about 20,000 t of CO₂, roughly four times DICV’s 5,508 t, but their units built are not published, so those are totals, not per-vehicle. Indonesia and the USA publish no energy or CO₂ totals (n/p). Water, waste and diversion exist for the group only: DICV withdraws {DIC["water_veh"][0]:.1f} m³ per vehicle against the group’s {float(DTG["water_veh"]["value"]):.1f} m³ of water use, and generates {DIC["waste_veh"][0]:.0f} kg of waste per vehicle against {float(DTG["waste_veh"]["value"]):.0f} kg across a wider plant scope.' if len(dwin) == 3 else 'Regional values are partly published; see the markers.'
dt_leg = '<div class="lg" style="margin:4px 0 8px"><span><i style="background:' + SIG + ';border-radius:50%"></i>DICV</span><span><i style="background:#222;width:4px"></i>Daimler Truck group, all regions · shaded up to the average</span><span><i style="background:' + NAVY + ';transform:rotate(45deg)"></i>Asia region value</span><span><i style="background:#8B8B8B;transform:rotate(45deg)"></i>Europe, USA, Latin America value</span></div>'
dt_blk = (dt_leg + bench_dt() + f'<p class="legend-note" style="margin-top:6px">{dt_msg}</p><div class="rgs-grid">' + ''.join(rgcard(r) for r in DTR) + '</div>'
          + roll('Regional data file · add Daimler values here', '<p class="small">Daimler Truck publishes group and production-site totals, plus truck and bus per-vehicle values. It does not publish Japan, Indonesia, Europe, USA or Latin America on their own. The group controlling or sustainability team can supply them: energy (MWh), Scope 1+2 and units built per plant. Download the template, fill the value, year and source columns, and the dashboard plots them on the next build.</p><button class="btn sm" data-dl="dtreg">CSV · regional data template</button>', f'{len(DTD)} of 20 values filled', False))
bench_wrap = ('<div class="sw" id="bmsw" style="margin:2px 0 10px"><span class="swl">Compare with</span><button class="pillb on" data-m="ind">Industry peers · India and global</button><button class="pillb" data-m="dt">Daimler Truck group · Asia and global regions</button></div>'
              '<div id="bmwrap" data-bm="ind"><div class="bm-ind">' + bench_leg + c_bench + '</div><div class="bm-dt">' + dt_blk + '</div></div>')
# KPI tiles: frozen from the last reviewed build (kpis.snapshot.html); regenerate by hand if the data changes
exec(open(HERE + '/kpi_patch.py', encoding='utf-8').read())
exec(open(HERE + '/kpi_tiles.py', encoding='utf-8').read())
ov_ins = f'The DICV files give a number for <b>{num}</b> of the 359 ESRS datapoints, and written evidence or a raw input for <b>{ev}</b> more. The other <b>{none}</b> ESRS datapoints have no DICV data behind them yet. The data covers energy, emissions, production, waste and water. Grid electricity has a value in {av_n["Grid electricity"]} of {len(MONTHS)} months to May 2026 and road deliveries in {av_n["Road deliveries"]}; production, waste and water run to September 2026.'
_sowblk = ('<div class="pt" style="margin-top:20px"><span>Scope of work · the 33 metrics</span></div>' + cov_bar(SWR)
           + f'<p class="legend-note">{SCN["Delivered"]} delivered with the data held, {SCN["Data pending"]} waiting on data from the client, {SCN["Not delivered"]} not delivered. <a data-jump="#sow" tabindex="0" style="cursor:pointer">See all 33</a>.</p>')
_apn = [r for r in cov if r['materiality'] in ('Material (group)', 'Mandatory (ESRS 2)', 'Always reported (technical)')]
_apc = collections.Counter(r['dicv_status'] for r in _apn)
_sowblk += ('<div class="pt" style="margin-top:20px"><span>ESRS datapoints · ' + str(len(_apn)) + ' applicable to DICV</span></div>' + hbar_html([(k, _apc[k], STC[k]) for k in STN], 'sm')
            + '<div class="lg">' + ''.join(f'<span><i style="background:{STC[k]}"></i>{k} · {_apc[k]}</span>' for k in STN) + '</div>'
            + '<p class="legend-note"><a data-jump="#overview-c" tabindex="0" style="cursor:pointer">See applicable against completed</a>.</p>')
_anc = '</div><div class="panel"><div class="pt"><span>Behind target'
assert _anc in KPI_BODY
KPI_BODY = KPI_BODY.replace(_anc, _sowblk + _anc, 1)
kpicard = card('kpis', SIG, '01', 'Scorecard', '', '<button class="btn sm" data-dl="kpi">CSV · KPI tracker</button><button class="btn sm ghost" data-dl="recon">CSV · engine check</button><button class="btn sm ghost" data-kb="method">Know more</button>', kpis_html, KPI_BODY)
SOW_BODY = bm_fill(SOW_BODY); KPIT_BODY = ks_fill(ins_fill(bm_fill(KPIT_BODY)))
ktcard = card('kpitab', SIG, '02', 'KPIs against target', f'<b>{len(KP)} KPIs</b>, each charted against its year-to-date target' + info('KPIs against target|One card per client KPI: the dashed line is the target, dots show whether each month met it, shading is the gap, and the line under the chart says since when and by how much. Cards are grouped by pillar.|The industry-average toggle adds peer figures to 10 of the 23 KPIs; the rest say why no like-for-like figure exists.'), '<button class="btn sm" data-dl="kpi">CSV · KPI tracker</button><button class="btn sm ghost" data-kb="method">Know more</button>', KPIT_BODY)
sowcard = card('sow', NAVY, '04', 'Metrics asked · 33', '', '<button class="btn sm" data-dl="sow">CSV · scope-of-work metrics</button><button class="btn sm ghost" data-kb="method">Know more</button>', SOW_BODY)
_NEED_ = ('Material (group)', 'Mandatory (ESRS 2)', 'Always reported (technical)')
_ap = [r for r in cov if r['materiality'] in _NEED_]
_ac = collections.Counter(r['dicv_status'] for r in _ap); _al = collections.Counter(r['dicv_status'] for r in cov)
_appl_html = (f'<div class="small" style="margin:2px 0 6px"><b>{len(_ap)}</b> of the {len(cov)} datapoints apply to DICV: material for the group, mandatory, or always reported</div>' + hbar_html([(k, _ac[k], STC[k]) for k in STN], 'sm')
              + f'<p class="legend-note">{_ac[STN[0]]} complete, {_ac[STN[1]]} partial, {_ac[STN[2]]} written evidence only, {_ac[STN[3]]} no data yet.</p>')
_ESC = [('ESRS 2', 'General disclosures', 'How the report is prepared, governance, strategy, how topics were chosen'), ('E1', 'Climate change', 'Energy, Scope 1, 2 and 3 emissions, targets, transition plan'), ('E2', 'Pollution', 'Air, water and soil emissions, substances of concern'), ('E3', 'Water and marine resources', 'Water withdrawal, consumption, discharge'), ('E4', 'Biodiversity and ecosystems', 'Sites near sensitive areas, impacts on nature'), ('E5', 'Resource use and circular economy', 'Materials, waste, recycling'), ('S1', 'Own workforce', 'Employees, pay, diversity, health and safety, training'), ('S2', 'Workers in the value chain', 'Suppliers’ workers'), ('S3', 'Affected communities', 'People living around operations'), ('S4', 'Consumers and end-users', 'Product safety and customer information'), ('G1', 'Business conduct', 'Ethics, anti-corruption, supplier relations')]
ESX_HTML = ('<p class="small"><b>What ESRS is.</b> The European Sustainability Reporting Standards set out what a company must disclose on environment, people and governance. This dashboard uses the 2026 version: 359 datapoints, each one a figure or a written answer.</p>'
            '<p class="small"><b>Materiality and the DMA.</b> A topic is material if the company affects people or the environment through it (impact), or it affects the company’s finances (financial). The double materiality assessment (DMA) checks both. A topic that is not material drops out of the reporting, so the DMA decides how many datapoints are applicable.</p>'
            '<p class="small"><b>Group against DICV.</b> Daimler Truck, the group, has run the DMA and reports at group level. Here its result is applied to DICV as a provisional view. Where the group says a topic is not material but DICV’s own risks point the other way, the datapoint is marked to review. DICV has not set targets of its own, so whether it adopts the group’s targets and materiality, or reports separately, is an open decision for the group.</p>'
            '<div class="tw"><table class="st vt"><thead><tr><th>Code</th><th>Standard</th><th>What it covers</th></tr></thead><tbody>' + ''.join(f'<tr><td><b>{E(a)}</b></td><td>{E(b)}</td><td>{E(c)}</td></tr>' for a, b, c in _ESC) + '</tbody></table></div>')
overview = card('overview-c', SIG, '07', 'ESRS coverage', ov_ins, '<button class="btn sm ghost" data-kb="method">Know more</button>',
    '<div class="grid2">' + panel('Applicable against completed', _appl_html) + panel('ESRS datapoints by how far DICV data answers them', c_status + '<p class="legend-note">Each of the 359 ESRS datapoints is counted once, at the strongest DICV evidence behind it. “No DICV data” means nothing in the files supplied reaches it.</p>') + panel('Double materiality assessment · what the DICV data covers', dma_bar + f'<p class="legend-note">The group result is applied to DICV as a provisional view. <a href="#materiality" style="color:{OR7}">See the topic-by-topic result and sources</a>.</p>')
    + '<div class="wide">' + roll('New to ESRS? · what it is, materiality, group against DICV, and the codes E1 to G1', ESX_HTML, '11 standards', False) + roll('Largest ESRS gaps and open decisions', '<div class="grid2">' + panel('Largest ESRS gaps to close', g_html + '<p class="legend-note">Click a row to open that ESRS datapoint in the explorer. Full register is in the downloads.</p>', False, '<button class="btn sm ghost" data-dl="gaps">CSV</button>') + panel('Open decisions', ''.join(f'<div class="gap" style="cursor:default"><b style="color:{SIG}">{i+1:02d}</b><span><strong>{E(t)}</strong><br><small>{E(d.split(". ")[0].rstrip(".")[:150])}</small></span></div>' for i, (t, d) in enumerate(NEXT)) + '<p class="legend-note">Full text under Open decisions.</p>') + '</div>', f'{len(topgaps)} gaps · {len(NEXT)} decisions') + '</div></div>')

dpcard = card('datapoints', VIO, '09', 'ESRS datapoints · 359', 'Each square is one datapoint. Shade shows how far DICV data answers it.', '<button class="btn sm" data-dl="filled" data-filter="shown">CSV · shown datapoints</button><button class="btn sm ghost" data-dl="filled">CSV · all datapoints</button><button class="btn sm ghost" data-kb="defs">Know more</button>', explorer)
mtcard = card('metrics', MINT7, '03', 'Monthly data', 'Every family against last year, with output and its KPI.',
    '<button class="btn sm ghost" data-dl="ledger">CSV · full ledger</button>',
    roll('Data pulse · every monthly family against last year, output and its KPI', PULSE_HTML + '<p class="small" style="margin-top:8px">Year to date compares the months of the latest year with the same months of the year before. Link to output is the correlation with vehicles built; a correlation is not a cause. The KPI is the client KPI the family feeds, with its tracker status.</p>', f'{len(PL)} families', False)
    + '<div class="wide">' + roll('Know more · every chart behind it', tabs_html, 'energy, emissions, waste, water, social and governance, scope 3, documents', True) + '</div>')
fwcard = card('frameworks', NAVY, '06', 'Frameworks · 8', f'One DICV figure answers a datapoint, and that datapoint feeds other frameworks. Open a framework to see its disclosures.', '<button class="btn sm ghost" data-dl="fwsum">CSV · summary</button><button class="btn sm ghost" data-dl="map">CSV · cross-map</button><button class="btn sm ghost" data-kb="defs">Know more</button>',
    '<div class="lg" style="margin-top:14px">' + ''.join(f'<span><i style="background:{c}"></i>{k}</span>' for k, c in STS) + '<span><i style="background:#FFFFFF"></i>No ESRS datapoint linked</span></div><div>' + fwb + '</div>', f'<details class="more"><summary>The {nfx} DICV figures and every framework they reach</summary><div class="mb">{FXF}<div class="tw">{mx}</div></div></details>')
rkcard = card('risks', ROSE, '10', 'Risks · 28', f'Bar length is score (likelihood × impact × certainty). Click a bar for the datapoints it feeds and the data DICV would need.', '<button class="btn sm" data-dl="risks" data-filter="pillar">CSV · shown pillar</button>', rk_chips, f'<div class="rk"><div class="panel">{c_rk}</div><div class="xd" id="rkd"></div></div>')
dqcard = card('quality', RED, '11', f'Data quality · {len(flags)} flags', 'Each flag is something an assurer would ask about. Open one for the detail.', '<button class="btn sm ghost" id="dqall">Expand all</button><button class="btn sm" data-dl="flags">CSV</button>', sevf, '<div style="margin-top:6px">' + dq + '</div>', fold=True)
exec(open('/home/claude/work/scripts/dash/verify_section.py').read())
_NEWCSV = [('dprob', _CSV_PROB, 'DICV_19_data_problems.csv', 'Every place two sources disagree: one side and the other side with file, sheet, cells, folder and link, the gap, the figure used and the cause'),
           ('ddec', _CSV_DEC, 'DICV_20_open_decisions.csv', 'The calls that are still to be made, and what each one affects'),
           ('drev', _CSV_REV, 'DICV_21_esrs_datapoints_to_decide.csv', 'ESRS datapoints where the group says not material but DICV risks point the other way: a decision is needed')]
for _k, _t, _fn, _ds in _NEWCSV:
    assert '</script' not in _t.lower() and '<!--' not in _t
    DS[_k] = dict(file=_fn, rows=len(list(csv.reader(_t.splitlines()))) - 1, desc=_ds)
    csvblocks += f'<script type="text/csv" id="csv-{_k}">{_t}</script>\n'
    open(f'{out}/{_fn.replace("DICV_", "")}', 'w', encoding='utf-8-sig', newline='').write(_t)
dlmenu = '<h6>Download CSV</h6>' + ''.join(f'<button data-dl="{k}">{E(v["file"].replace("DICV_","").replace(".csv",""))}<small>{v["rows"]} rows</small></button>' for k, v in DS.items())
dlrows = ''.join(f'<div class="dl"><div><b>{E(v["file"])}</b><small>{v["rows"]:,} rows · {E(v["desc"])}</small></div><button class="btn sm" data-dl="{k}">CSV</button></div>' for k, v in DS.items())
KB = KB.replace('__DLROWS2__', dlrows)
vcard = card('verify', AMB, '13', f'Check the data · {len(REG)} discrepancies', 'Each one names the sheets to check on both sides.' + info('Check the data|Each row is one place where two sources disagree: the client KPI tracker and its calculation sheets on one side, the raw meter, fuel, water and HR files on the other. Cells that disagree are shaded yellow. Every download is a copy of the client or raw sheet with those cells marked and a note on the first one.|The tracker is the client’s own KPI workbook. Raw data is what the engine rebuilds the figures from. Neither is assumed right.|Cells are named so the check can be redone by hand. Flags with no cell to mark are labelled.'), '<button class="btn sm" data-dl="dprob">CSV · data problems</button><button class="btn sm ghost" data-jump="#quality">Data quality flags</button>', REG_HTML,
              roll('Where every file came from', SRC_HTML, f'{len(_SRC)} sources, from Devu’s drive and uploads', False).replace('<details class="roll"', '<details class="roll" open', 1), roll('Energy, month by month · KPI 6', _etab(), 'tracker, client sheet, split-up file and ours', False), roll('Emissions · KPI 2', _stab(), 'year to date', False), roll('Water · KPI 9', _wtab(), 'tracker, withdrawn, used', False),
              roll('Pond water · withdrawn against used', _ptab(), 'two files that should agree', False), roll('Checked and matching', CHK_HTML, f'{len(CHK)} checks', False), roll('Every source sheet, marked', FILES_HTML, f'{len(VF)} downloads', False), fold=True)
dccard = card('decisions', AMB, '12', f'Open decisions · {len(NEXT)}', f'{len(NEXT)} calls move the numbers. None is an engine fault.', '<button class="btn sm" data-dl="ddec">CSV · open decisions</button><button class="btn sm ghost" data-dl="drev">CSV · ESRS datapoints to decide</button>', f'<div class="next">{nx}</div>', fold=True)
pcard = card('peers', NAVY, '05', 'Peers', 'Open to compare DICV with India peers, global truck makers and the Daimler Truck group, measure by measure.' + info(BMINFO), '<button class="btn sm ghost" data-dl="bench">CSV</button><button class="btn sm ghost" data-kb="method">Know more</button>',
    bench_wrap + roll('Peer figures and sources', bm_tbl + '<p class="small" style="margin-top:8px">Peers report in their own financial or calendar years. Figures are as published or as converted here; conversions are noted per row. The average is a simple mean of the companies shown, not a sector statistic.</p>', f'{len(BM)} figures · 10 companies', False), fold=True)
NAVM = (('kpis', 'Scorecard'), ('kpitab', 'KPIs'), ('sow', 'Metrics'), ('overview-c', 'ESRS'), ('datapoints', 'Datapoints'), ('risks', 'Risks'), ('verify', 'Check the data'))
nav = ''.join(f'<a href="#{i}" data-nav="{i}">{t}</a>' for i, t in NAVM)
header = f'''<header class="bar">{stripe}<div class="in"><div class="brand"><span>DICV · Oragadam · DI001</span><b>Sustainability Data Map</b></div>
<div class="seg" data-per role="group" aria-label="Period"><button class="on" data-k="cy" aria-pressed="true">Calendar year</button><button data-k="fy" aria-pressed="false">April–March</button></div>
<div class="menu"><button class="btn" id="dlbtn" aria-haspopup="true">Downloads ▾</button><div class="pop" id="dlpop">{dlmenu}</div></div><button class="btn pri" data-kb="method">Know more</button></div>
<nav class="nav" aria-label="Sections">{nav}</nav></header>'''
GB1 = '<div class="grp"><span>KPI dashboard</span><em>Where DICV stands against each target, with what the data says beside each KPI.</em></div>'
GB1B = '<div class="grp"><span>Data</span><em>The monthly data, the 33 metrics asked in the scope of work, and how peers compare.</em></div>'
GB2 = '<div class="grp"><span>Reporting views</span><em>The same data read through the frameworks DICV may report under, ESRS first.</em></div>'
GB3 = '<div class="grp"><span>Review</span><em>Risks, data quality flags, the calls still to be made and every place two sources disagree.</em></div>'
main = f'<main>{GB1}{kpicard}{ktcard}{GB1B}{mtcard}{sowcard}{pcard}{GB2}{fwcard}{overview}{matcard}{dpcard}{GB3}{rkcard}{dqcard}{dccard}{vcard}</main><footer><span>ESRS crossmap v158 · EFRAG draft list 28 Aug 2026</span><span>Materiality is the Daimler Truck group result, provisional</span><span>3 December 2026</span></footer>'
drawer = f'<div class="scrim" id="scrim"></div><aside class="drawer" id="kb" aria-hidden="true" role="dialog" aria-label="Know more"><header><div class="hd"><h3>Know more</h3><button class="btn sm" id="kbx">Close ✕</button></div><div class="tabs" data-for="kbb"><button class="on" data-t="method">Method</button><button data-t="defs">Definitions</button><button data-t="src">Sources</button><button data-t="dls">Downloads</button><button data-t="chk">Checks</button></div></header><div class="dbody" id="kbb">{KB}</div></aside>'
STCD = {k: [c, ON(c)] for k, c in STS}; MCD = {x: [c, ON(c)] for (k, c, l), x in zip(MTS, 'mgrnt')}
JS = open(HERE + '/app.js', encoding='utf-8').read()
J = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
JS = JS.replace('__XD__', J(XD)).replace('__FK__', J([l for _, l in FK])).replace('__DS__', J(DS)).replace('__RD__', J(RD)).replace('__FXL__', J(FL)).replace('__STC__', J(STCD)).replace('__MC__', J(MCD)).replace('__FKD__', J([FD(k).replace('&amp;', '&').replace('&#x27;', chr(39)) for k, _ in FK]))
CSS = open(HERE + '/style.css', encoding='utf-8').read()
doc = f'<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DICV Sustainability Data Map</title><style>{CSS}</style></head><body data-per="cy">{header}{main}{drawer}<div class="tip" id="tip"></div>{csvblocks}<script>{JS}</script></body></html>'
# whitespace between adjacent controls and headings: invisible in the flex layouts, but keeps copied and read-aloud text apart
for _a, _b in (('</button><button', '</button> <button'), ('</h2></div><div class="ca">', '</h2></div>\n<div class="ca">'), ('</span><h2>', '</span> <h2>'), ('</a><a ', '</a> <a '), ('</button><a ', '</button> <a '), ('</a><button', '</a> <button')):
    doc = doc.replace(_a, _b)
# general pass: a line break between any two adjacent elements (outside script, style and svg) so that copied or read-aloud text never runs words together
import re as _re2
_parts = _re2.split(r'(<script.*?</script>|<style.*?</style>|<svg.*?</svg>)', doc, flags=_re2.S)
for _k in range(0, len(_parts), 2):
    _t = _parts[_k]
    _t = _re2.sub(r'(</(?:button|a|span|div|b|small|em|strong|h[1-6]|li|p|label|summary|td|th|ul|ol|details|section|article|header|nav|table|tr|thead|tbody)>)(?=<(?!/))', r'\1\n', _t)
    _t = _re2.sub(r'(class="v">[^<>]*[0-9A-Za-z%.,)])(<small)', r'\1 \2', _t)
    _t = _re2.sub(r'(<div class="kct"><b>[^<]*</b>)(?=[A-Za-z0-9])', r'\1 ', _t)
    _t = _re2.sub(r'(<div class="mi">\s*<b>[^<]*</b>)(?=[A-Za-z0-9])', r'\1 ', _t)
    _parts[_k] = _t
doc = ''.join(_parts)
open(dst, 'w', encoding='utf-8').write(doc)
print('wrote', dst, len(doc) // 1024, 'KB')
