import csv, json, sys, collections, html
raw, out, dst = sys.argv[1], sys.argv[2], sys.argv[3]
E = html.escape
M = ['January','February','March','April','May','June','July','August','September','October','November','December']
INK, G1, G2, MK, PAPER, SIG = '#222222', '#5C5C5C', '#8B8B8B', '#D6D6D6', '#FFFFFF', '#DF5900'
MINT, MINT7, SKY, VIO, AMB, RED, NAVY, PEACH, ROSE, PLUM, SKY2, LIGHT, OW, WASTE, OR7 = '#58CFAB', '#2EB28F', '#4DA9C9', '#9B8AD8', '#F5B25C', '#D34B4B', '#14405A', '#F5B59B', '#C77B7B', '#7C5C7C', '#C9E3EC', '#ECECEC', '#FFF4E0', '#82CBA9', '#B14600'
def mix(h, p):
    h = h.lstrip('#'); r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return '#%02X%02X%02X' % tuple(round(255 + (c - 255) * p) for c in (r, g, b))
def lum(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
STP = [1, .74, .52, .34, .18]
STH = {'ESRS 2': NAVY, 'ESRS E1': MINT7, 'ESRS E2': ROSE, 'ESRS E3': SKY, 'ESRS E4': WASTE, 'ESRS E5': AMB, 'ESRS S1': VIO, 'ESRS S2': PLUM, 'ESRS S3': PEACH, 'ESRS S4': SIG, 'ESRS G1': RED}
def rowvars(s): return ';'.join(f'--h{j}:{mix(STH[s], p)}' for j, p in enumerate(STP + [.5]))
LF = (PAPER, MK, LIGHT, OW, SKY2, PEACH)
Y1S = [('2024', AMB), ('2025', SIG)]; Y1F = [('FY2024-25', AMB), ('FY2025-26', SIG)]
Y2S = [('2024', PEACH), ('2025', ROSE)]; Y2F = [('FY2024-25', PEACH), ('FY2025-26', ROSE)]
Y3S = [('2024', WASTE), ('2025', MINT7)]

def rd(fn):
    r = list(csv.reader(open(f'{raw}/daimler/{fn}'))); h = r[0]
    return h, [x + [''] * (len(h) - len(x)) for x in r[1:]]
last = lambda h, n: len(h) - 1 - h[::-1].index(n)
f = lambda v: float(v) if v not in ('', None, '\xa0') else 0.0
def monthly(fn, col, key=None, scale=1.0):
    h, b = rd(fn); c = last(h, col); k = h.index(key) if key else None
    d = collections.defaultdict(lambda: collections.defaultdict(float))
    for r in b: d[(int(r[3]), M.index(r[2]) + 1)][r[k] if key else 'x'] += f(r[c]) * scale
    return d
MONTHS = [(y, m) for y in (2024, 2025, 2026) for m in range(1, 13) if (y, m) <= (2026, 5)]
led = list(csv.DictReader(open(out + '/01_metric_ledger.csv', encoding='utf-8-sig')))
def L(mid, p, dim='Total'):
    for r in led:
        if r['metric_id'] == mid and r['period'] == p and r['dimension'] == dim and r['value'] != '': return float(r['value'])
def dims(mid, p): return [(r['dimension'], float(r['value'])) for r in led if r['metric_id'] == mid and r['period'] == p and r['dimension'] != 'Total' and r['value'] != '']
cov = list(csv.DictReader(open(out + '/04_esrs_datapoint_coverage.csv', encoding='utf-8-sig')))
fws = [r for r in csv.DictReader(open(out + '/06_framework_coverage_summary.csv', encoding='utf-8-sig')) if r['unit_counted'] == 'disclosures']
fm = [r for r in csv.DictReader(open(out + '/03_multi_framework_map.csv', encoding='utf-8-sig')) if r['source_type'] == 'metric' and r['fit'] != 'Evidence']
risks = list(csv.DictReader(open(out + '/08_risk_register_to_esrs.csv', encoding='utf-8-sig')))
flags = list(csv.DictReader(open(out + '/09_data_quality_flags.csv', encoding='utf-8-sig')))
n0 = lambda v: '—' if v is None else f'{v:,.0f}'
W = 1040
def T(x, y, s, a='start', c='lab', extra=''): return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" class="{c}" {extra}>{E(str(s))}</text>'
PAT = ''
def svg(h, body, label): return f'<svg viewBox="0 0 {W} {h:.0f}" role="img" aria-label="{E(label)}">{PAT}{body}</svg>'
def legend(items): return '<div class="lg">' + ''.join(f'<span data-s="{i}"><i style="background:{c}"></i>{E(t)}</span>' for i, (c, t) in enumerate(items)) + '</div>'
def hbars(groups, series, label, unit='', lw=330, fmt=n0):
    """groups=[(label,[v per series])]; series=[(name, fill)]"""
    mx = max([v for grp in groups for v in grp[1] if v] or [1]); sc = (W - lw - 120) / mx; y = 6; b = ''
    for grp in groups:
        g, vs = grp[0], grp[1]; gc = grp[2] if len(grp) > 2 else None
        gh = len(vs) * 17
        b += T(lw - 12, y + gh / 2 + 4, g, 'end')
        for j, v in enumerate(vs):
            yy = y + j * 17
            if v is None: b += T(lw + 6, yy + 11, 'NO DATA', c='num mut'); continue
            w = max(v * sc, 1.5)
            b += f'<rect class="b bx s{j}" data-s="{j}" data-tip="{E(g)}|{E(series[j][0])}|{fmt(v)} {unit}" x="{lw}" y="{yy}" width="{w:.1f}" height="14" fill="{gc or series[j][1]}" stroke="#B7B7B7" stroke-width="{1 if (gc or series[j][1]) in (PAPER, OW) else 0}"/>' + T(lw + w + 7, yy + 11.5, fmt(v) + (' ' + unit if unit else ''), c='num fade')
        y += gh + 12
    return svg(y, b, label)
def columns(stacks, series, label, unit, h=250):
    """stacks=[((y,m),[v per series])] monthly stacked columns"""
    ml, mb, mt = 64, 44, 10; mx = max(sum(vs) for _, vs in stacks) or 1
    import math
    step = 10 ** math.floor(math.log10(mx)); step *= 5 if mx / step > 5 else 2 if mx / step > 2.5 else 1
    if mx / step < 2.5: step /= 2
    ticks = [i * step for i in range(0, math.ceil(mx / step) + 1)]
    top = ticks[-1]; ph = h - mb - mt; bw = (W - ml - 10) / len(stacks); b = ''
    for t in ticks:
        y = mt + ph - t / top * ph
        b += f'<line x1="{ml}" x2="{W-10}" y1="{y:.1f}" y2="{y:.1f}" stroke="{INK}" stroke-width="{1 if t == 0 else .5}" stroke-dasharray="{"" if t == 0 else "2 4"}"/>' + T(ml - 8, y + 4, n0(t), 'end', 'num mut')
    for i, ((yr, mo), vs) in enumerate(stacks):
        x = ml + i * bw + 3; y = mt + ph
        for j, v in enumerate(vs):
            hh = v / top * ph
            if hh > 0.4: b += f'<rect class="b by s{j}" data-s="{j}" data-tip="{M[mo-1][:3].upper()} {yr}|{E(series[j][0])}|{v:,.0f} {unit}|TOTAL {sum(vs):,.0f}" x="{x:.1f}" y="{y-hh:.1f}" width="{bw-6:.1f}" height="{max(hh-1.5,0.6):.1f}" fill="{series[j][1]}" stroke="#B7B7B7" stroke-width="{.75 if series[j][1] in (PAPER, OW) else 0}"/>'
            y -= hh
        b += T(x + (bw - 6) / 2, mt + ph + 14, M[mo - 1][0], 'middle', 'num mut')
        if mo == 1: b += T(x, mt + ph + 32, yr, c='lab') + f'<line x1="{x-3:.1f}" x2="{x-3:.1f}" y1="{mt+ph}" y2="{mt+ph+36}" stroke="{INK}" stroke-width=".5"/>'
    return svg(h, b, label)
def stack100(rows, series, label, lw=190, rm=150):
    """rows=[(label,[counts],end[,hue])]. With a hue, series j is drawn as that hue at shade STP[j]."""
    b = ''; y = 4
    for row in rows:
        lab, vs, end = row[0], row[1], row[2]; hue = row[3] if len(row) > 3 else None
        tot = sum(vs) or 1; x = lw; b += T(lw - 12, y + 14, lab, 'end')
        for j, v in enumerate(vs):
            w = v / tot * (W - lw - rm); fc = mix(hue, STP[j]) if hue and j < len(STP) else series[j][1]
            if v:
                b += f'<rect class="b bx s{j}" data-s="{j}" data-tip="{E(lab)}|{E(series[j][0])}|{int(v)} of {int(tot)}" x="{x:.1f}" y="{y}" width="{max(w-2,1):.1f}" height="20" rx="2" fill="{fc}" stroke="#B7B7B7" stroke-width="{1 if fc in (PAPER, OW) else 0}"/>'
                if w > 24: b += T(x + w / 2 - 1, y + 14, int(v), 'middle', 'num fade pe', f'style="fill:{"#FFFFFF" if lum(fc) < .2 else INK}"')
            x += w
        b += T(x + 8, y + 14, end, c='num'); y += 28
    return svg(y, b, label)
# ------------------------------------------------------------------ data for charts
e17 = [('E1-7_01 · TOTAL ENERGY', 'EN30'), ('E1-7_02 · FROM FOSSIL SOURCES', 'EN13'), ('E1-7_04 · FROM RENEWABLE SOURCES', 'EN22'),
       ('E1-7_06 · CRUDE OIL AND PETROLEUM FUELS', 'EN10'), ('E1-7_09 · PURCHASED GRID ELECTRICITY', 'EN12'), ('E1-7_11 · RENEWABLE PRODUCTION (ON-SITE SOLAR)', 'EN40')]
c_e17 = '<div data-v="cy">' + hbars([(l, [L(m, 'CY2024'), L(m, 'CY2025')]) for l, m in e17], Y1S, 'E1-7 energy datapoints, 2024 and 2025', 'MWh', lw=400) + '</div><div data-v="fy" hidden>' + hbars([(l, [L(m, 'FY2024-25'), L(m, 'FY2025-26')]) for l, m in e17], Y1F, 'E1-7 energy datapoints by financial year', 'MWh', lw=400) + '</div>'
grid, ppa, cap = monthly('Grid_electricity.csv', 'Total_Grid_Electricity_Consumed_kWh', scale=.001), monthly('ppa_renewable.csv', 'Units_of_Power_Purchased', scale=.001), monthly('Captive_Technology_Renewable.csv', 'Energy_Consumed_kWh', scale=.001)
st = monthly('FuelStationaryCombustion.csv', 'kpi_Fuel_Quality_multiply_by_Quantity_energy', scale=1 / 3.6)
ax = monthly('Fuel_Auxiliary.csv', 'kpi_Fuel_Quality_multiply_by_Quantity_energy', scale=1 / 3.6)
h_, b_ = rd('FuelMobileCombustion.csv'); mob = collections.defaultdict(float)
for r in b_: mob[(int(r[3]), M.index(r[2]) + 1)] += f(r[last(h_, 'Fuel_Consumed')]) * ((0.84 * 43) if r[h_.index('Fuel_Type')] == 'Diesel' else (0.74 * 44.3)) / 1000 / 3.6
ES = [('Fuels (diesel, propane, gasoline)', ROSE), ('Grid electricity', PLUM), ('Purchased renewable electricity', MINT7), ('On-site solar', AMB)]
c_emo = columns([(k, [st[k]['x'] + ax[k]['x'] + mob[k], grid[k]['x'], ppa[k]['x'], cap[k]['x']]) for k in MONTHS], ES, 'Monthly energy by source', 'MWH / MONTH')
ghg = [('E1-8_01 · SCOPE 1', 'GH01'), ('E1-8_04 · SCOPE 2, MARKET-BASED', 'GH11'), ('E1-8_03 · SCOPE 2, LOCATION-BASED', 'GH10')]
c_ghg = '<div data-v="cy">' + hbars([(l, [L(m, 'CY2024'), L(m, 'CY2025')]) for l, m in ghg], Y2S, 'E1-8 emissions datapoints, 2024 and 2025', 'tCO2e', lw=400) + '</div><div data-v="fy" hidden>' + hbars([(l, [L(m, 'FY2024-25'), L(m, 'FY2025-26')]) for l, m in ghg], Y2F, 'E1-8 emissions datapoints by financial year', 'tCO2e', lw=400) + '</div>'
s1 = [monthly('FuelStationaryCombustion.csv', 'emission_Fuel_Stationary_Combustion'), monthly('Fuel_Auxiliary.csv', 'emission_Fuel_Auxiliary'), monthly('Fugitive.csv', 'emission_fugitive_tco2e'), monthly('FuelMobileCombustion.csv', 'Fuel_Mobile_Combustion')]
SS = [('Stationary diesel (engine and R&D testing, DG sets)', ROSE), ('Propane and process gases', PEACH), ('Refrigerant top-ups', VIO), ('Company vehicles', SKY)]
c_s1 = columns([(k, [d[k]['x'] for d in s1]) for k in MONTHS], SS, 'Monthly Scope 1 by source', 'TCO2E / MONTH')
gases = sorted({d for d, _ in dims('GH02', 'CY2024')} | {d for d, _ in dims('GH02', 'CY2025')}, key=lambda g: -(dict(dims('GH02', 'CY2025')).get(g, 0)))
c_gas = hbars([(g.upper() + (' · OZONE-DEPLETING' if g == 'R-22' else ''), [dict(dims('GH02', 'CY2024')).get(g), dict(dims('GH02', 'CY2025')).get(g)]) for g in gases if g != 'Carbon dioxide'], Y2S, 'Fugitive emissions by gas', 'tCO2e', lw=400, fmt=lambda v: f'{v:,.0f}')
ws = sorted(dims('WS01', 'CY2025'), key=lambda x: -x[1])
c_ws = hbars([(d.split('-', 1)[-1].strip().upper()[:44], [dict(dims('WS01', 'CY2024')).get(d), v]) for d, v in ws if v > 0 or dict(dims('WS01', 'CY2024')).get(d, 0) > 0], Y3S, 'Hazardous waste by stream', 't', lw=400, fmt=lambda v: f'{v:,.1f}')
wm = monthly('Waste_Generated.csv', 'Quantity_Generated')
c_wm = columns([(k, [wm[k]['x']]) for k in MONTHS if k[0] < 2026], [('Hazardous waste', MINT7)], 'Monthly hazardous waste', 'TONNES / MONTH', h=200)
stt = sorted(dims('GH21', 'FY2025-26'), key=lambda x: -x[1])
c_st = hbars([(d.upper(), [v]) for d, v in stt[:10]] + [('ALL OTHER STATES', [sum(v for _, v in stt[10:])], SKY2)], [('Jan-Mar 2026', SKY)], 'Road delivery emissions by destination state', 'tCO2e', lw=400)
c_vc = hbars([('SUPPLIERS · AS RECORDED', [L('VC11', 'CY2024')], AMB), ('SUPPLIERS · AFTER SCREENING 25 MIS-KEYED ROWS', [L('VC10', 'CY2024')], MINT7)], [('2024', SKY)], 'Supplier Scope 1+2', 'tCO2e', lw=400)
STS = [(k, mix(SIG, p)) for k, p in zip(('Quantified', 'Partly quantified', 'Input held, work needed', 'Narrative evidence', 'No DICV data'), STP)]
stds = list(dict.fromkeys(r['standard'] for r in cov))
c_cov = stack100([(s.upper() + (' · GENERAL' if s == 'ESRS 2' else ''), [sum(1 for r in cov if r['standard'] == s and r['dicv_status'] == k) for k, _ in STS],
                  f"{sum(1 for r in cov if r['standard'] == s and r['dicv_status'] != 'No DICV data')} OF {sum(1 for r in cov if r['standard'] == s)}", STH[s]) for s in stds], STS, 'ESRS datapoints by standard and status')
MTS = [('Material (group)', MINT7), ('Mandatory (ESRS 2)', SKY), ('Review: group not material, DICV risks found', SIG), ('Not material (group)', PEACH), ('Always reported (technical)', VIO)]
MK_ = {'Material (group)': 'm', 'Mandatory (ESRS 2)': 'g', 'Review: group not material, DICV risks found': 'r', 'Not material (group)': 'n', 'Always reported (technical)': 't'}
c_mat = stack100([(s.upper() + (' · GENERAL' if s == 'ESRS 2' else ''), [sum(1 for r in cov if r['standard'] == s and r['materiality'] == k) for k, _ in MTS],
                  f"{sum(1 for r in cov if r['standard'] == s and r['materiality'] in ('Material (group)', 'Mandatory (ESRS 2)', 'Always reported (technical)'))} IN SCOPE" + (f" · {sum(1 for r in cov if r['standard'] == s and r['materiality'].startswith('Review'))} TO REVIEW" if any(r['standard'] == s and r['materiality'].startswith('Review') for r in cov) else '')) for s in stds], MTS, 'ESRS datapoints by standard and group materiality result', rm=250)
FS = STS + [('No ESRS datapoint in the crossmap', OW)]
FWH = [SIG, NAVY, MINT7, SKY, AMB, ROSE, VIO, PLUM, PEACH, RED, WASTE, OR7, MINT]
c_fw = stack100([(r['framework'].replace('Voluntary Standard (VSME)', 'VSME').replace('ESRS (2026)', 'ESRS DISCLOSURE REQS').upper(),
                 [float(r[k]) for k in ('Quantified', 'Partly quantified', 'Input held, work needed', 'Narrative evidence', 'No DICV data', 'No ESRS datapoint')],
                 f"{int(sum(float(r[k]) for k in ('Quantified','Partly quantified','Input held, work needed','Narrative evidence')))} OF {r['total']}", FWH[fi % len(FWH)]) for fi, r in enumerate(fws)], FS, 'Disclosures per framework by status', lw=210)
rk = sorted(risks, key=lambda r: -float(r['score']))
PF = {'E': MINT7, 'S': VIO, 'G': SKY}
b = ''; y = 4
for ri, r in enumerate(rk):
    sc = float(r['score']); w = sc * 34; nm = r['risk'].split(' (')[0]; nm = nm[:42] + ('…' if len(nm) > 42 else ''); pd = 'data-p="' + r['pillar'] + '"'
    b += T(388, y + 12, (r['risk_id'] + ' · ' + nm).upper(), 'end', 'lab', pd) + f'<rect class="b bx rb s{"ESG".index(r["pillar"])}" data-r="{ri}" {pd} data-s="{"ESG".index(r["pillar"])}" data-tip="{E(r["risk_id"]+" · "+r["risk"])}|SCORE {sc:g} = LIKELIHOOD {r["likelihood"]} × IMPACT {r["impact"]} × CERTAINTY {E(r["certainty"].upper())}|{E(r["esrs_topic"])} · {E(r["iro_type"])}|DATAPOINTS {E(r["esrs_datapoints"])}|{E(r["size_inr"][:140])}" x="400" y="{y}" width="{w:.1f}" height="14" rx="2" fill="{PF[r["pillar"]]}"/>' + T(400 + w + 8, y + 12, f"{sc:g}  →  {r['esrs_topic'].split(' / ')[0].split(' ')[0]} · {r['primary_dr']}", c='num', extra=pd); y += 22
RD = [dict(id=r['risk_id'], n=r['risk'], p=r['pillar'], lv=r['level'], cat=r['category'], h=r['horizon'], s=r['score'], l=r['likelihood'], i=r['impact'], c=r['certainty'], size=r['size_inr'], topic=r['esrs_topic'], iro=r['iro_type'],
           dr=r['primary_dr'], dps=r['esrs_datapoints'], gri=r['gri'], ifrs=r['ifrs'], fw=r['frameworks_reached'], need=r['dicv_data_needed'], cm=r['comment']) for r in rk]
c_rk = svg(y, b, '28 risks by score with the ESRS disclosure requirement each feeds')
# matrix
FW = ['ESRS (2023)', 'GRI', 'IFRS S1 / S2', 'Voluntary Standard (VSME)', 'Value-chain cap', 'SFDR PAI', 'Pillar 3', 'EU Benchmark Regulation', 'EU Taxonomy Art. 8', 'ESRS-40a (non-EU groups)', 'EMAS']
FL = ['ESRS 2023', 'GRI', 'IFRS S2', 'VSME', 'VC CAP', 'SFDR', 'PILLAR 3', 'BENCH&shy;MARK', 'TAXO&shy;NOMY', 'ESRS-40A', 'EMAS']
FAM = [('REPORTING STANDARDS', 5, '#E6F1F6', NAVY), ('SUSTAINABLE FINANCE', 3, '#ECE7F8', VIO), ('OTHER FRAMEWORKS', 3, '#E4F7EF', MINT7)]
famof = [0] * 5 + [1] * 3 + [2] * 3
mx = '<table class="mx" id="fxt"><thead><tr><th colspan="3"></th>' + ''.join(f'<th class="c fam" colspan="{n}" style="background:{bg};border-bottom:3px solid {dc}">{E(nm)}</th>' for nm, n, bg, dc in FAM) + '</tr><tr><th>ESRS DATAPOINT</th><th>DICV FIGURE</th><th class="r">2025</th>' + ''.join(f'<th class="c" data-c="{i}" style="background:{FAM[famof[i]][2]}">{x}</th>' for i, x in enumerate(FL)) + '</tr></thead><tbody>'
for rid in dict.fromkeys(r['rule_id'] for r in fm):
    rs = [r for r in fm if r['rule_id'] == rid]; a = rs[0]
    v = a['value_CY2025'] or a['value_FY2025-26'] or a['value_CY2024']; per = '' if a['value_CY2025'] else (' · FY25-26' if a['value_FY2025-26'] else ' · 2024')
    cells = ''; mm = []
    for ci, fw in enumerate(FW):
        r = next(x for x in rs if x['framework'] == fw); ref = ('Table 2 #3' if 'Table 2 #3' in r['framework_reference'] else r['framework_reference']).replace('GRI ', '').replace('IFRS ', '').replace('Table ', 'T').replace('Template ', 'T').split(';')[0][:14]
        tip = E(fw.upper() + '|' + r['link_status'] + ('|' + r['framework_reference'] if r['framework_reference'] else ''))
        if r['link'] == 'Mapped': mm.append(str(ci))
        cells += f'<td class="c f{famof[ci]}" data-c="{ci}" data-tip="{tip}">' + ('<span class="dot"></span>' + (f'<br><span class="ref">{E(ref)}</span>' if ref and fw in ('ESRS (2023)', 'GRI', 'IFRS S1 / S2', 'Voluntary Standard (VSME)', 'SFDR PAI', 'Pillar 3') else '') if r['link'] == 'Mapped' else '<span class="dot ring"></span>' if r['link'] == 'Lead only' else '<span class="dash">·</span>') + '</td>'
    pill = {'Partial': '<span class="pill amb">PARTIAL</span>', 'Input': '<span class="pill vio">INPUT</span>'}.get(a['fit'], '')
    mx += f"<tr data-m=\"{','.join(mm)}\"><td class='id'>{E(a['efrag_id'].replace('ESRS26_', ''))}</td><td>{E(a['source'])} {pill}</td><td class='r'><b>{float(v):,.0f}</b> {E(a['unit'])}{per}</td>{cells}</tr>"
mx += '</tbody></table>'
FXF = '<div class="sw" id="fxf"><span class="swl">REACHES</span><button class="pillb on" data-k="">ANY</button>' + ''.join(f'<button class="pillb" data-k="{i}">{FL[i].replace("&shy;", "")}</button>' for i in range(1, 11)) + '</div><div class="xcount" id="fxc"></div>'

SEVC = {'High': RED, 'Medium': AMB, 'Low': SKY}
fl = '<table><thead><tr><th>SEVERITY</th><th>WHERE</th><th>ISSUE</th><th>DETAIL</th></tr></thead><tbody>' + ''.join(
    f"<tr data-sev='{r['severity']}' style='--sc:{SEVC[r['severity']]}'><td><span class='pill sev-{r['severity']}'>{r['severity'].upper()}</span></td><td class='id'>{E(r['area'].upper())}<br>{E(r['sheet'])}</td><td><b>{E(r['issue'])}</b></td><td>{E(r['detail'])}</td></tr>" for r in flags) + '</tbody></table>'
sevn = collections.Counter(r['severity'] for r in flags)
dq_tiles = '<div class="stats tiles">' + ''.join(f'<div class="stat" style="--c:{SEVC[k]}"><div class="n" data-n="{sevn[k]}">{sevn[k]}</div><div class="k">{k.upper()} SEVERITY</div></div>' for k in ('High', 'Medium', 'Low')) + '</div>'
pn = collections.Counter(r['pillar'] for r in risks)
rk_tiles = '<div class="stats tiles">' + ''.join(f'<div class="stat" style="--c:{c}"><div class="n" data-n="{n}">{n}</div><div class="k">{k}</div></div>' for n, k, c in [(len(risks), 'RISKS IN THE REGISTER', NAVY), (pn['E'], 'ENVIRONMENTAL', MINT7), (pn['S'], 'SOCIAL', VIO), (pn['G'], 'GOVERNANCE', SKY), (f"{max(float(r['score']) for r in risks):g}", 'HIGHEST SCORE', SIG)]) + '</div>'
rk_chips = '<div class="sw" id="rkf"><span class="swl">PILLAR</span><button class="pillb on" data-k="">ALL</button><button class="pillb" data-k="E">ENVIRONMENTAL</button><button class="pillb" data-k="S">SOCIAL</button><button class="pillb" data-k="G">GOVERNANCE</button></div>'
filled = collections.defaultdict(list)
for r in csv.DictReader(open(out + '/02_metric_to_esrs.csv', encoding='utf-8-sig')): filled[r['efrag_id']].append(r)
SK = {'Quantified': 'q', 'Partly quantified': 'p', 'Input held, work needed': 'i', 'Narrative evidence': 'n', 'No DICV data': 'x'}
FK = [('GRI', 'GRI'), ('IFRS S1 / S2', 'IFRS S2'), ('Voluntary Standard (VSME)', 'VSME'), ('Value-chain cap', 'VC CAP'), ('SFDR PAI', 'SFDR'), ('Pillar 3', 'PILLAR 3'), ('EU Benchmark Regulation', 'BENCHMARK'), ('EU Climate Law', 'CLIMATE LAW'), ('EU Taxonomy Art. 8', 'TAXONOMY'), ('EMAS', 'EMAS')]
POS = ('Datapoint match', 'Paragraph match', 'Weaker link', 'Common', 'Common, with ESRS extras', 'Incremental to IFRS', 'Counterpart', 'Partial counterpart', 'In the cap (both size bands)', 'In the cap (more than 10 employees)', 'Yes', 'Feeds (DR level)', 'Full correspondence', 'Partial correspondence')
XD = []
ex = ''
for s_ in stds:
    cells = ''
    for r in [r for r in cov if r['standard'] == s_]:
        fw = [i for i, (k, _) in enumerate(FK) if r['link_' + k] in POS]
        hs = filled.get(r['efrag_id'], [])
        XD.append(dict(m=MK_[r['materiality']], mb=r['materiality_basis'], mt=r['materiality'], id=r['efrag_id'].replace('ESRS26_', ''), n=r['datapoint'], dr=r['dr'] + ' · ' + r['dr_title'], st=r['dicv_status'], c=r['conditional'], t=r['data_type'], f=fw,
                       h=[dict(s=h['source'], fit=h['fit'], u=h['unit'], note=h['note'], v=[h['value_CY2024'], h['value_CY2025'], h['value_CY2026 Jan-May'], h['value_FY2024-25'], h['value_FY2025-26']]) for h in hs]))
        cells += f'<i class="dp {SK[r["dicv_status"]]}" data-i="{len(XD)-1}"></i>'
    ex += f'<div class="xr" style="{rowvars(s_)}"><span class="xl">{E(s_.upper())}</span><div class="xc">{cells}</div></div>'
explorer = ('<div class="sw" id="xst"><span class="swl">STATUS</span><button class="pillb on" data-k="">ALL</button>' + ''.join(f'<button class="pillb" data-k="{SK[k]}"><i class="dotc" style="background:{c}"></i>{E(k.upper())}</button>' for k, c in STS) + '</div>'
            + '<div class="sw" id="xmt"><span class="swl">SCOPE</span><button class="pillb on" data-k="">ALL</button>' + ''.join(f'<button class="pillb" data-k="{MK_[k]}"><i class="dotc" style="background:{dict(MTS)[k]}"></i>{l}</button>' for k, l in [('Material (group)', 'MATERIAL'), ('Mandatory (ESRS 2)', 'MANDATORY'), ('Review: group not material, DICV risks found', 'REVIEW'), ('Not material (group)', 'NOT MATERIAL')]) + '</div>'
            + '<div class="sw" id="xfw"><span class="swl">FEEDS</span><button class="pillb on" data-k="">ANY</button>' + ''.join(f'<button class="pillb" data-k="{i}">{l}</button>' for i, (_, l) in enumerate(FK)) + '</div>'
            + '<div class="xcount" id="xcount"></div><div class="xg">' + ex + '</div><div class="xd" id="xd"><span class="lbl">CLICK A SQUARE TO PIN ITS DETAIL</span></div>')
cnt = lambda s: sum(1 for r in cov if r['dicv_status'] == s)
num = cnt('Quantified') + cnt('Partly quantified') + cnt('Input held, work needed') - 1
stats = [(f"{num}", 'OF 359 ESRS DATAPOINTS CARRY A NUMBER'), (n0(L('GH01', 'CY2025')), 'T CO2E · SCOPE 1 · 2025'), (n0(L('GH10', 'CY2025')), 'T CO2E · SCOPE 2 LOCATION-BASED · 2025'),
         (n0(L('EN30', 'CY2025')), 'MWH · TOTAL ENERGY · 2025'), (f"{L('EN31', 'CY2025'):.0f}%", 'RENEWABLE SHARE OF ENERGY · 2025'), (n0(L('WS02', 'CY2025')), 'T · HAZARDOUS WASTE · 2025')]
SW = '<div class="sw" role="group" aria-label="Period"><button class="pillb on" data-set="cy">CALENDAR YEAR</button><button class="pillb" data-set="fy">APRIL TO MARCH</button></div>'
def sec(no, tag, title, sub, *blocks):
    a, t, tc = ACC[no]
    return f'<section style="--acc:{a};--tint:{t};--tc:{tc}"><div class="sh"><span class="tag">{no}</span><span class="lbl">{tag}</span></div><h2>{title}</h2><p class="sub">{sub}</p>' + ''.join(blocks) + '</section>'
ACC = {'01': (AMB, '#FDF1DE', INK), '02': (ROSE, '#FDEBE3', INK), '03': (MINT7, '#E4F7EF', INK), '04': (SKY, '#E6F1F6', INK), '05': (SIG, OW, '#FFFFFF'), '06': (VIO, '#ECE7F8', INK), '07': (NAVY, '#E9EEF2', '#FFFFFF'), '08': (RED, '#FBE4E3', '#FFFFFF')}
SC = [SIG, ROSE, PLUM, AMB, SKY, WASTE]
HB = ''.join(f'<div class="hb" style="flex:{cnt(k)};background:{c};color:{"#FFFFFF" if lum(c) < .2 else INK}" data-tip="{E(k.upper())}|{cnt(k)} of 359 datapoints"><span>{cnt(k) if cnt(k) > 17 else ""}</span></div>' for k, c in STS)
STRIPE = '<div class="stripe">' + ''.join(f'<i style="background:{ACC[k][0]}"></i>' for k in ACC) + '</div>'
HERO = f'''<header class="hero">{STRIPE}<div class="top ov"><span>DICV · ORAGADAM · DI001</span><span>ESRS CROSSMAP V158</span><span>3 December 2026</span></div>
<h1>Multi-Framework Map<span>What the Data Fills</span></h1>
<p class="lead">The DICV files put a number on <b class="sig">{num}</b> of the <b>359</b> ESRS datapoints: energy, greenhouse gases and hazardous waste. Another <b>{cnt('Narrative evidence')}</b> have written evidence from the exposure analysis. The remaining <b>{cnt('No DICV data')}</b> have nothing behind them in the files supplied. Every chart below is one of the datapoints that does have a value.</p>
<div class="hbw"><div class="ft">All 359 ESRS datapoints by what the DICV files hold</div><div class="hbar">{HB}</div>{legend([(c, t) for t, c in STS])}</div>
<div class="stats">{''.join(f'<div class="stat" style="--c:{c}"><div class="n" data-n="{n}">{n}</div><div class="k">{k}</div></div>' for (n, k), c in zip(stats, SC))}</div></header>'''
n_rev = sum(1 for r in cov if r['materiality'].startswith('Review'))
NEXT = [('Water and community scope', f'The group puts E3 and S3 below its threshold; the DICV register has water risks (R05, R14) and a community risk (R20). {n_rev} datapoints turn on this call.'),
        ('Grid electricity after March 2024', 'The data shows none from April 2024, while the exposure analysis dates the switch to February 2025. Scope 2 market-based and the renewable share depend on which is right.'),
        ('Certificates for purchased renewables', 'No certificate number sits on any of the 111 purchase rows, so market-based Scope 2 of zero cannot be evidenced yet.'),
        ('Reporting period', 'The headline uses calendar 2025. If DICV reports April to March, the financial-year figures become the headline.'),
        ('Review the mapping rules', 'Which DICV figure answers which datapoint is set in 61 metric rules and 28 risk rules. They are a judgement and need an owner’s sign-off.'),
        ('Data not yet supplied', 'Water, non-hazardous waste, workforce, governance and targets. Each unlocks datapoints that are empty today.')]
CLOSE = '<section class="dark" style="--acc:#DF5900;--tint:#222222;--tc:#FFFFFF"><div class="sh"><span class="tag">09</span><span class="lbl">OPEN DECISIONS</span></div><h2>Six Calls That Move the Numbers</h2><p class="sub">Each one changes what the map can report. None is a data-engine fault.</p><div class="next">' + ''.join(f'<div class="nx"><span class="nn">{i+1:02d}</span><h4>{E(t)}</h4><p>{E(d)}</p></div>' for i, (t, d) in enumerate(NEXT)) + '</div></section>'
def fig(title, body, lg=''): return f'<div class="fig"><div class="ft">{title}</div>{lg}{body}</div>'
CSS = ''
JS = '<div class="tip" id="tip"></div><script>\n(function(){document.documentElement.classList.add(\'js\');const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)],tip=$(\'#tip\'),X=__XD__,FK=__FK__,PER=[\'CY2024\',\'CY2025\',\'2026 JAN-MAY\',\'FY2024-25\',\'FY2025-26\'];\nconst esc=s=>String(s).replace(/[&<>]/g,c=>({\'&\':\'&amp;\',\'<\':\'&lt;\',\'>\':\'&gt;\'}[c]));\nfunction show(e,parts){tip.innerHTML=\'<b>\'+esc(parts[0])+\'</b>\'+parts.slice(1).map(esc).join(\'<br>\');tip.style.display=\'block\';const w=tip.offsetWidth,h=tip.offsetHeight;let x=e.clientX+16,y=e.clientY+16;if(x+w>innerWidth-8)x=e.clientX-w-12;if(y+h>innerHeight-8)y=e.clientY-h-12;tip.style.left=Math.max(4,x)+\'px\';tip.style.top=Math.max(4,y)+\'px\'}\nconst hide=()=>tip.style.display=\'none\';\n$$(\'[data-tip]\').forEach(el=>{el.addEventListener(\'mousemove\',e=>{show(e,el.dataset.tip.split(\'|\'));el.classList.add(\'hi\')});el.addEventListener(\'mouseleave\',()=>{hide();el.classList.remove(\'hi\')})});\n$$(\'.lg span\').forEach(sp=>{const fig=sp.closest(\'.fig\');if(!fig)return;sp.addEventListener(\'mouseenter\',()=>{fig.classList.add(\'dim\');fig.querySelectorAll(\'.b\').forEach(b=>b.classList.toggle(\'lit\',b.dataset.s===sp.dataset.s));fig.querySelectorAll(\'.dp\').forEach((d,i)=>{})});sp.addEventListener(\'mouseleave\',()=>{fig.classList.remove(\'dim\')})});\n$$(\'.sw [data-set]\').forEach(bt=>bt.addEventListener(\'click\',()=>{const fig=bt.closest(\'.fig\');fig.querySelectorAll(\'[data-set]\').forEach(b=>b.classList.toggle(\'on\',b===bt));fig.querySelectorAll(\'[data-v]\').forEach(d=>d.hidden=d.dataset.v!==bt.dataset.set);const sec=bt.closest(\'section\');sec.classList.remove(\'in\');void sec.offsetWidth;sec.classList.add(\'in\')}));\n$$(\'#sevf button\').forEach(bt=>bt.addEventListener(\'click\',()=>{$$(\'#sevf button\').forEach(b=>b.classList.toggle(\'on\',b===bt));$$(\'tr[data-sev]\').forEach(tr=>tr.hidden=bt.dataset.sev&&tr.dataset.sev!==bt.dataset.sev)}));\n// explorer\nconst dps=$$(\'.dp\');dps.forEach((d,i)=>d.style.setProperty(\'--d\',i));let fs=\'\',ff=\'\',fm=\'\';const SK={Quantified:\'q\',\'Partly quantified\':\'p\',\'Input held, work needed\':\'i\',\'Narrative evidence\':\'n\',\'No DICV data\':\'x\'};\nfunction apply(){let n=0,wd=0;dps.forEach(d=>{const x=X[+d.dataset.i],ok=(!fs||SK[x.st]===fs)&&(!fm||x.m===fm)&&(ff===\'\'||x.f.includes(+ff));d.classList.toggle(\'off\',!ok);if(ok){n++;if(x.st!==\'No DICV data\')wd++}});$(\'#xcount\').textContent=n+\' DATAPOINTS SHOWN · \'+wd+\' WITH DICV DATA OR EVIDENCE\'+(fm?\' · SCOPE FILTER ON\':\'\')+(ff!==\'\'?\' · FEEDING \'+FK[+ff]:\'\')}\n[[\'#xst\',v=>fs=v],[\'#xmt\',v=>fm=v],[\'#xfw\',v=>ff=v]].forEach(([id,set])=>$$(id+\' button\').forEach(bt=>bt.addEventListener(\'click\',()=>{$$(id+\' button\').forEach(b=>b.classList.toggle(\'on\',b===bt));set(bt.dataset.k);apply()})));apply();\nfunction detail(x){const rows=x.h.map(h=>\'<tr><td>\'+esc(h.s)+\' <span class="pill">\'+esc(h.fit.toUpperCase())+\'</span></td>\'+h.v.map(v=>\'<td class="r">\'+(v===\'\'?\'—\':Number(v).toLocaleString(\'en-US\',{maximumFractionDigits:0})+\' \'+esc(h.u))+\'</td>\').join(\'\')+\'</tr><tr><td colspan="6" style="font-size:12.5px">\'+esc(h.note)+\'</td></tr>\').join(\'\');\n $(\'#xd\').innerHTML=\'<span class="tag">\'+esc(x.id)+\'</span> <span class="lbl">\'+esc(x.dr)+\'</span><h4>\'+esc(x.n)+\'</h4><span class="pill\'+(x.st===\'No DICV data\'?\'\':\' inv\')+\'">\'+esc(x.st.toUpperCase())+\'</span> <span class="pill">\'+esc(x.c.toUpperCase())+\'</span> <span class="pill">\'+esc(x.t.toUpperCase())+\'</span> <span class="pill\'+(x.m===\'r\'?\' inv\':\'\')+\'">\'+esc(x.mt.toUpperCase())+\'</span><p style="margin:8px 0 0;font-size:12.5px">\'+esc(x.mb)+\'</p>\'+(rows?\'<div class="tw"><table><thead><tr><th>DICV SOURCE</th>\'+PER.map(p=>\'<th class="r">\'+p+\'</th>\').join(\'\')+\'</tr></thead><tbody>\'+rows+\'</tbody></table></div>\':\'<p style="margin:10px 0 0">Nothing in the DICV files reaches this datapoint.</p>\')+\'<div class="fw"><span class="lbl" style="align-self:center">FEEDS</span>\'+(x.f.length?x.f.map(i=>\'<span class="pill">\'+FK[i]+\'</span>\').join(\'\'):\'<span class="lbl">NO OTHER FRAMEWORK</span>\')+\'</div>\'}\ndps.forEach(d=>{const x=X[+d.dataset.i];d.addEventListener(\'mousemove\',e=>show(e,[x.id,x.n,x.st.toUpperCase()].concat(x.h.length&&x.h[0].v[1]!==\'\'?[Number(x.h[0].v[1]).toLocaleString(\'en-US\',{maximumFractionDigits:0})+\' \'+x.h[0].u+\' · 2025\']:[])));d.addEventListener(\'mouseleave\',hide);d.addEventListener(\'click\',()=>{dps.forEach(o=>o.classList.remove(\'sel\'));d.classList.add(\'sel\');detail(x)})});\nconst first=dps.find(d=>X[+d.dataset.i].id===\'E1-8_01\');if(first){first.classList.add(\'sel\');detail(X[+first.dataset.i])}\n// reveal + count-up\nconst rm=matchMedia(\'(prefers-reduced-motion: reduce)\').matches;\nif(\'IntersectionObserver\' in window){const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add(\'in\');io.unobserve(e.target)}}),{threshold:.08});$$(\'section\').forEach(s=>io.observe(s))}else $$(\'section\').forEach(s=>s.classList.add(\'in\'));\nsetTimeout(()=>$$(\'section\').forEach(s=>{const r=s.getBoundingClientRect();if(r.top<innerHeight)s.classList.add(\'in\')}),50);\nif(!rm)$$(\'.stat .n\').forEach(el=>{const raw=el.dataset.n,pct=raw.endsWith(\'%\'),t=parseFloat(raw.replace(/[,%]/g,\'\'));let k=0;const id=setInterval(()=>{k++;el.textContent=Math.round(t*k/12).toLocaleString(\'en-US\')+(pct?\'%\':\'\');if(k>=12){clearInterval(id);el.textContent=raw}},40)});\n})();</script>'
import os, json
_P = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'parts')
_rd = lambda n: open(os.path.join(_P, n), encoding='utf-8').read()
STCD = {k: [c, '#FFFFFF' if lum(c) < .2 else INK] for k, c in STS}
MCD = {MK_[k]: [c, '#FFFFFF' if lum(c) < .2 else INK] for k, c in MTS}
JS = JS.replace("const dps=$$('.dp');", "const STC=" + json.dumps(STCD) + ",MC=" + json.dumps(MCD) + ";const dps=$$('.dp');")
for blk in _rd('js_patches.txt').split('\n=====\n'):
    old, new = blk.strip('\n').split('\n-----\n')
    assert old in JS, 'js patch not found: ' + old[:60]
    JS = JS.replace(old, new)
JS = JS.replace('// reveal + count-up', _rd('newjs.js') + '\n// reveal + count-up', 1)
JS = JS.replace('__FXL__', json.dumps([x.replace('&shy;', '') for x in FL])).replace('__RD__', json.dumps(RD, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'))
HEAD2 = _rd('head2.css')

HEAD = '\n:root{color-scheme:light only;--sk-orange:#DF5900;--sk-white:#FFFFFF;--sk-dark:#222222;--sk-offwhite:#FFF4E0;--sk-orange-700:#B14600;--sk-orange-100:#FBE0CC;\n--d700:#3A3A3A;--d500:#5C5C5C;--d400:#8B8B8B;--d300:#B7B7B7;--d200:#D6D6D6;--d100:#ECECEC;--ow300:#F2E5C9;\n--font-sans:"Trebuchet MS","Open Sans",system-ui,-apple-system,sans-serif;--sh-2:0 6px 16px -8px rgba(34,34,34,.14),0 2px 4px rgba(34,34,34,.04);--sh-3:0 18px 40px -16px rgba(34,34,34,.18),0 4px 8px rgba(34,34,34,.06);--sh-pop:0 24px 60px -24px rgba(34,34,34,.32);\n--ease:cubic-bezier(.22,1,.36,1)}\n*{box-sizing:border-box}\nhtml,body{margin:0;background:#fff;color:var(--sk-dark);font-family:var(--font-sans);-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}\n.wrap{max-width:1200px;margin:0 auto;padding:40px 32px 96px;font-size:16px;line-height:1.55}\np{margin:0;color:var(--d700);text-wrap:pretty}\n.ov{font-size:12px;line-height:1.3;letter-spacing:.16em;text-transform:uppercase;font-weight:700}\n.top{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;border-bottom:1px solid var(--sk-dark);padding-bottom:12px;font-size:11px;letter-spacing:.16em;text-transform:uppercase;font-weight:700}\nh1{font-size:56px;line-height:1.02;letter-spacing:-.025em;font-weight:700;margin:48px 0 0;text-wrap:balance}h1 span{display:block;color:var(--sk-orange)}\n.lead{font-size:18px;line-height:1.55;max-width:820px;margin:24px 0 0;color:var(--d700)}.lead b{font-weight:700;color:var(--sk-dark)}.lead .sig{color:var(--sk-orange);font-weight:800}\n.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(176px,1fr));gap:16px;margin-top:40px}\n.stat{background:#fff;border:1px solid var(--d100);border-radius:4px;padding:20px;box-shadow:var(--sh-2);transition:box-shadow 200ms var(--ease)}.stat:hover{box-shadow:var(--sh-3)}\n.stat .n{font-size:38px;font-weight:800;letter-spacing:-.03em;color:var(--sk-orange);line-height:1;font-variant-numeric:tabular-nums}\n.stat .k{font-size:11px;line-height:1.4;letter-spacing:.1em;font-weight:700;color:var(--d500);margin-top:10px;text-transform:uppercase}\nsection{margin-top:96px}\n.sh{display:flex;align-items:center;gap:12px;border-top:1px solid var(--sk-dark);padding-top:14px}\n.tag{font-size:12px;letter-spacing:.16em;font-weight:800;color:var(--sk-orange)}.lbl{font-size:12px;letter-spacing:.16em;text-transform:uppercase;font-weight:700}\nh2{font-size:36px;line-height:1.1;letter-spacing:-.025em;font-weight:700;margin:18px 0 10px;max-width:880px;text-wrap:balance}.sub{max-width:780px;margin:0;font-size:16px}\n.fig{margin-top:32px;background:#fff;border:1px solid var(--d100);border-radius:4px;padding:24px 28px 28px;box-shadow:var(--sh-2);transition:box-shadow 200ms var(--ease)}.fig:hover{box-shadow:var(--sh-3)}\n.ft{font-size:11.5px;line-height:1.4;letter-spacing:.14em;text-transform:uppercase;font-weight:700;color:var(--d500);margin-bottom:16px}\nsvg{display:block;width:100%;height:auto}svg text{font-family:var(--font-sans);fill:var(--sk-dark);font-variant-numeric:tabular-nums}text.lab{font-size:11.5px;letter-spacing:.03em;font-weight:600}text.num{font-size:11.5px;font-weight:600}text.mut{fill:var(--d500);font-weight:400}\n.lg{display:flex;flex-wrap:wrap;gap:6px 20px;font-size:11px;letter-spacing:.08em;text-transform:uppercase;font-weight:700;color:var(--d700);margin:0 0 14px}.lg i{display:inline-block;width:11px;height:11px;margin-right:7px;vertical-align:-1px;border:1px solid var(--d300);border-radius:2px}\n.lg span{cursor:default;padding:3px 6px;border-radius:4px;transition:background 200ms var(--ease)}.lg span:hover{background:var(--sk-offwhite)}\n.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13.5px}\nth{font-size:10.5px;line-height:1.3;letter-spacing:.12em;text-transform:uppercase;font-weight:700;text-align:left;padding:8px;border-bottom:1px solid var(--sk-dark);vertical-align:bottom;color:var(--sk-dark)}\ntd{padding:9px 8px;border-bottom:1px solid var(--d100);vertical-align:top}td.id,td.r,.ref{font-variant-numeric:tabular-nums;font-size:12px;font-weight:600}th.r,td.r{text-align:right;white-space:nowrap}th.c,td.c{text-align:center}td.id{white-space:nowrap}\n.mx th.c{min-width:46px}.mx tbody tr{transition:background 120ms var(--ease)}.mx tbody tr:hover{background:var(--sk-offwhite)}.dot{display:inline-block;width:11px;height:11px;border-radius:50%;background:var(--sk-dark)}.dot.ring{background:none;border:1.5px solid var(--sk-dark)}.dash{color:var(--d300)}.ref{font-size:9.5px;white-space:nowrap;color:var(--d500)}\n.pill{display:inline-flex;align-items:center;border:1px solid var(--d200);border-radius:999px;font-size:10.5px;line-height:1;font-weight:700;letter-spacing:.06em;padding:5px 10px;white-space:nowrap;background:#fff;color:var(--sk-dark)}.pill.inv{background:var(--sk-dark);border-color:var(--sk-dark);color:#fff}\n.sw{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 14px}.swl{font-size:11px;letter-spacing:.14em;font-weight:700;width:64px;color:var(--d500)}\n.pillb{font-family:inherit;font-size:11px;line-height:1;font-weight:700;letter-spacing:.08em;border:1px solid var(--d200);border-radius:999px;background:#fff;color:var(--sk-dark);padding:9px 14px;cursor:pointer;transition:all 200ms var(--ease)}\n.pillb:hover{border-color:var(--sk-dark)}.pillb.on{background:var(--sk-dark);border-color:var(--sk-dark);color:#fff}.pillb:focus-visible{outline:2px solid rgba(223,89,0,.28);border-color:var(--sk-orange)}\n.b{cursor:crosshair;transition:opacity 200ms var(--ease)}.b:hover{opacity:.82}.b.hi{stroke:var(--sk-dark)!important;stroke-width:2!important}.dim .b:not(.lit){opacity:.22}\n.tip{position:fixed;z-index:9;pointer-events:none;background:var(--sk-dark);color:#fff;font-size:12px;line-height:1.5;letter-spacing:.02em;padding:10px 13px;max-width:340px;display:none;border-radius:4px;box-shadow:var(--sh-pop)}.tip b{display:block;font-weight:700;border-bottom:1px solid rgba(255,255,255,.28);padding-bottom:5px;margin-bottom:5px;text-transform:uppercase;letter-spacing:.08em;font-size:11px}\n.xg{border-top:1px solid var(--sk-dark)}.xr{display:flex;gap:16px;align-items:flex-start;border-bottom:1px solid var(--d100);padding:10px 0}.xl{font-size:11px;line-height:16px;letter-spacing:.12em;font-weight:700;width:78px;flex:none}.xc{display:flex;flex-wrap:wrap;gap:4px}\n.dp{width:16px;height:16px;border:1px solid var(--d300);border-radius:2px;cursor:pointer;display:block;transition:transform 120ms var(--ease)}.dp.q{background:#222;border-color:#222}.dp.p{background:#5C5C5C;border-color:#5C5C5C}.dp.i{background:#8B8B8B;border-color:#8B8B8B}.dp.n{background:#D6D6D6;border-color:#D6D6D6}.dp.x{background:#fff}\n.dp:hover{transform:scale(1.18)}.dp:hover,.dp.sel{outline:2px solid var(--sk-orange);outline-offset:1px}.dp.off{opacity:.12}\n.xcount{font-size:11px;letter-spacing:.1em;font-weight:700;color:var(--d500);margin:2px 0 14px;text-transform:uppercase}\n.xd{background:var(--sk-offwhite);border:1px solid var(--ow300);border-radius:4px;margin-top:18px;padding:20px 24px;min-height:72px}.xd h4{font-size:20px;line-height:1.25;letter-spacing:-.01em;font-weight:600;margin:10px 0 10px;text-transform:none}\n.xd table{margin-top:10px}.xd td,.xd th{border-color:var(--ow300)}.xd .fw{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}\n.foot{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-top:96px;border-top:1px solid var(--sk-dark);padding-top:14px;font-size:11px;line-height:1.5;letter-spacing:.1em;font-weight:700;text-transform:uppercase;color:var(--d500)}\n.pe{pointer-events:none}\n@media (prefers-reduced-motion:no-preference){\n.js section .bx{transform-box:fill-box;transform-origin:left center;transform:scaleX(0)}.js section .by{transform-box:fill-box;transform-origin:center bottom;transform:scaleY(0)}\n.js section.in .bx,.js section.in .by{transform:none;transition:transform 640ms var(--ease)}.js section .fade{opacity:0}.js section.in .fade{opacity:1;transition:opacity 320ms var(--ease) 480ms}\n.js section .sh,.js section h2,.js section .sub,.js section .fig{opacity:0;transform:translateY(14px)}\n.js section.in .sh,.js section.in h2,.js section.in .sub,.js section.in .fig{opacity:1;transform:none;transition:opacity 320ms var(--ease),transform 320ms var(--ease),box-shadow 200ms var(--ease)}\n.js section.in h2{transition-delay:60ms}.js section.in .sub{transition-delay:120ms}.js section.in .fig{transition-delay:180ms}\n.js .dp{opacity:0}.js section.in .dp{opacity:1;transition:opacity 200ms var(--ease),transform 120ms var(--ease);transition-delay:calc(var(--d)*3ms),0ms}.js section.in .dp.off{opacity:.12}}\n@media (max-width:720px){h1{font-size:40px}h2{font-size:28px}.wrap{padding:28px 18px 64px}.fig{padding:18px 14px}}\n'
HEAD = HEAD + HEAD2
page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light only">
<title>DICV multi-framework map</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>'''+HEAD+''''''+CSS+f'''</style></head><body><div class="wrap">
{HERO}
{sec('01', 'ESRS E1-7 · ENERGY CONSUMPTION AND MIX', 'Two-Thirds of Energy Is Renewable; the Rest Is Fuel', 'Grid electricity stops after March 2024. From then on every purchased unit is under a renewable contract, and the fossil remainder is test-cell diesel, paint-shop propane and vehicles.',
  fig('E1-7 datapoints · MWh', c_e17, SW + legend([(AMB, 'EARLIER YEAR'), (SIG, 'LATER YEAR')])), fig('Energy by source, month by month · MWh', c_emo, legend([(c, t) for t, c in ES])))}
{sec('02', 'ESRS E1-8 · GROSS SCOPE 1, 2, 3', 'Scope 2 Is Zero or 20,800 Tonnes, Depending on the Method', 'Market-based Scope 2 counts the renewable contracts at zero, but no certificate number is on file. Location-based, which applies the grid factor to every purchased unit, is nearly four times Scope 1. It is not in the source system; the engine computed it.',
  fig('E1-8 datapoints · tCO2e', c_ghg, SW + legend([(PEACH, 'EARLIER YEAR'), (ROSE, 'LATER YEAR')])), fig('Scope 1 by source, month by month · tCO2e', c_s1, legend([(c, t) for t, c in SS])),
  fig('Refrigerant top-ups by gas · tCO2e', c_gas, legend([(PEACH, '2024'), (ROSE, '2025')])))}
{sec('03', 'ESRS E5-5 · RESOURCE OUTFLOWS', 'Hazardous Waste Fell 17%, but It Is the Only Waste on Record', 'Nine hazardous streams are recorded by shop. Non-hazardous waste and the recovery or disposal route are not in the data, so the total and the diverted share cannot be reported.',
  fig('Hazardous waste by stream · tonnes', c_ws, legend([(WASTE, '2024'), (MINT7, '2025')])), fig('Hazardous waste, month by month · tonnes', c_wm))}
{sec('04', 'ESRS E1-8 · SCOPE 3 INPUTS', 'Outside the Plant Gate: Deliveries and Suppliers', 'Three months of vehicle delivery emit about as much as a year of Scope 1. Supplier figures are whole-plant totals from 208 of 460 plants, not DICV’s allocated share.',
  fig('Road delivery emissions by destination state · Jan to Mar 2026 · tCO2e', c_st), fig('Supplier-reported Scope 1 + 2 · calendar 2024 · tCO2e', c_vc))}
{sec('05', 'COVERAGE', 'Where the 359 Datapoints Stand', 'Each square is one ESRS datapoint. Hover for its name; click to pin its DICV value, source and note. The filters show which datapoints are in scope on the group\u2019s materiality result and which feed another framework.', fig('All 359 datapoints · hue is the standard, shade is the DICV data held', explorer, legend([(c, t) for t, c in STS])),
   fig('Datapoints by standard · hue is the standard, shade is the DICV data held', c_cov, legend([(c, t) for t, c in STS])),
   fig('Group materiality result applied to DICV, by standard (provisional estimate)', c_mat, legend([(c, t) for t, c in MTS])),  fig('Disclosures in each framework, by the best DICV data behind them', c_fw, legend([(c, t) for t, c in FS])))}
{sec('06', 'FAN-OUT', 'Each Number and the Frameworks It Reaches', 'Filled dot: the crossmap maps this datapoint to the framework. Ring: a lead only, at disclosure-requirement level. The small code is the reference in that framework.', f'<div class="fig">{FXF}<div class="tw">{mx}</div></div>')}
{sec('07', 'EXPOSURE ANALYSIS', 'The 28 Risks, Placed in ESRS', 'Bar length is the register score. The code on the right is the ESRS topic and disclosure requirement each risk feeds first.', rk_tiles, fig('Risk score → ESRS · click a bar for the detail', rk_chips + c_rk + '<div class="xd" id="rkd"></div>', legend([(MINT7, 'Environmental'), (VIO, 'Social'), (SKY, 'Governance')])))}
{sec('08', 'DATA QUALITY', 'What an Assurer Would Raise', 'Nineteen issues found while loading the files.', dq_tiles + '<div class="sw" id="sevf"><button class="pillb on" data-sev="">ALL 19</button><button class="pillb" data-sev="High">HIGH</button><button class="pillb" data-sev="Medium">MEDIUM</button><button class="pillb" data-sev="Low">LOW</button></div>' + f'<div class="fig tw">{fl}</div>')}
{CLOSE}
<div class="foot"><span>SOURCE · ENGINE OUTPUTS 01 TO 12</span><span>MATERIALITY IS THE GROUP RESULT, NOT A DICV ASSESSMENT</span><span>MAPPING RULES ARE A JUDGEMENT TO REVIEW</span><span>SUPPLIER FIGURES UNALLOCATED</span></div>
</div>'''+JS.replace('__XD__',json.dumps(XD,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')).replace('__FK__',json.dumps([l for _,l in FK]))+'''</body></html>'''
open(dst, 'w', encoding='utf-8').write(page); print(len(page), num)
