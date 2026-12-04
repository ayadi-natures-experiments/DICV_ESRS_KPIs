import csv, json, sys, collections, html
raw, out, dst = sys.argv[1], sys.argv[2], sys.argv[3]
E = html.escape
M = ['January','February','March','April','May','June','July','August','September','October','November','December']
INK, G1, G2, MK, PAPER, SIG = '#141414', '#5A5A58', '#8F8F8C', '#C8C8C5', '#E6E6E3', '#FF4F1F'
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
PAT = '<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#E6E6E3"/><rect width="2.5" height="6" fill="#141414"/></pattern></defs>'
def svg(h, body, label): return f'<svg viewBox="0 0 {W} {h:.0f}" role="img" aria-label="{E(label)}">{PAT}{body}</svg>'
def legend(items): return '<div class="lg">' + ''.join(f'<span data-s="{i}"><i style="background:{c}"></i>{E(t)}</span>' for i, (c, t) in enumerate(items)) + '</div>'
def hbars(groups, series, label, unit='', lw=330, fmt=n0):
    """groups=[(label,[v per series])]; series=[(name, fill)]"""
    mx = max([v for _, vs in groups for v in vs if v] or [1]); sc = (W - lw - 120) / mx; y = 6; b = ''
    for g, vs in groups:
        gh = len(vs) * 17
        b += T(lw - 12, y + gh / 2 + 4, g, 'end')
        for j, v in enumerate(vs):
            yy = y + j * 17
            if v is None: b += T(lw + 6, yy + 11, 'NO DATA', c='num mut'); continue
            w = max(v * sc, 1.5)
            b += f'<rect class="b bx s{j}" data-s="{j}" data-tip="{E(g)}|{E(series[j][0])}|{fmt(v)} {unit}" x="{lw}" y="{yy}" width="{w:.1f}" height="14" fill="{series[j][1]}" stroke="{INK}" stroke-width="{1 if series[j][1] in (PAPER, MK) else 0}"/>' + T(lw + w + 7, yy + 11.5, fmt(v) + (' ' + unit if unit else ''), c='num fade')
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
            if hh > 0.4: b += f'<rect class="b by s{j}" data-s="{j}" data-tip="{M[mo-1][:3].upper()} {yr}|{E(series[j][0])}|{v:,.0f} {unit}|TOTAL {sum(vs):,.0f}" x="{x:.1f}" y="{y-hh:.1f}" width="{bw-6:.1f}" height="{max(hh-1.5,0.6):.1f}" fill="{series[j][1]}" stroke="{INK}" stroke-width="{.75 if series[j][1] in (PAPER, MK) else 0}"/>'
            y -= hh
        b += T(x + (bw - 6) / 2, mt + ph + 14, M[mo - 1][0], 'middle', 'num mut')
        if mo == 1: b += T(x, mt + ph + 32, yr, c='lab') + f'<line x1="{x-3:.1f}" x2="{x-3:.1f}" y1="{mt+ph}" y2="{mt+ph+36}" stroke="{INK}" stroke-width=".5"/>'
    return svg(h, b, label)
def stack100(rows, series, label, lw=190):
    """rows=[(label,[counts],end)]"""
    b = ''; y = 4
    for lab, vs, end in rows:
        tot = sum(vs) or 1; x = lw; b += T(lw - 12, y + 14, lab, 'end')
        for j, v in enumerate(vs):
            w = v / tot * (W - lw - 150)
            if v:
                b += f'<rect class="b bx s{j}" data-s="{j}" data-tip="{E(lab)}|{E(series[j][0])}|{int(v)} of {int(tot)}" x="{x:.1f}" y="{y}" width="{max(w-2,1):.1f}" height="20" fill="{series[j][1]}" stroke="{INK}" stroke-width="{1 if series[j][1] == PAPER else 0}"/>'
                if w > 24: b += T(x + w / 2 - 1, y + 14, int(v), 'middle', 'num fade pe', f'style="fill:{PAPER if series[j][1] in (INK, G1) else INK}"')
            x += w
        b += T(x + 8, y + 14, end, c='num'); y += 28
    return svg(y, b, label)
# ------------------------------------------------------------------ data for charts
YS = [('2024', INK), ('2025', 'url(#hatch)')]
e17 = [('E1-7_01 · TOTAL ENERGY', 'EN30'), ('E1-7_02 · FROM FOSSIL SOURCES', 'EN13'), ('E1-7_04 · FROM RENEWABLE SOURCES', 'EN22'),
       ('E1-7_06 · CRUDE OIL AND PETROLEUM FUELS', 'EN10'), ('E1-7_09 · PURCHASED GRID ELECTRICITY', 'EN12'), ('E1-7_11 · RENEWABLE PRODUCTION (ON-SITE SOLAR)', 'EN40')]
FYS = [('FY2024-25', INK), ('FY2025-26', 'url(#hatch)')]
c_e17 = '<div data-v="cy">' + hbars([(l, [L(m, 'CY2024'), L(m, 'CY2025')]) for l, m in e17], YS, 'E1-7 energy datapoints, 2024 and 2025', 'MWh', lw=400) + '</div><div data-v="fy" hidden>' + hbars([(l, [L(m, 'FY2024-25'), L(m, 'FY2025-26')]) for l, m in e17], FYS, 'E1-7 energy datapoints by financial year', 'MWh', lw=400) + '</div>'
grid, ppa, cap = monthly('Grid_electricity.csv', 'Total_Grid_Electricity_Consumed_kWh', scale=.001), monthly('ppa_renewable.csv', 'Units_of_Power_Purchased', scale=.001), monthly('Captive_Technology_Renewable.csv', 'Energy_Consumed_kWh', scale=.001)
st = monthly('FuelStationaryCombustion.csv', 'kpi_Fuel_Quality_multiply_by_Quantity_energy', scale=1 / 3.6)
ax = monthly('Fuel_Auxiliary.csv', 'kpi_Fuel_Quality_multiply_by_Quantity_energy', scale=1 / 3.6)
h_, b_ = rd('FuelMobileCombustion.csv'); mob = collections.defaultdict(float)
for r in b_: mob[(int(r[3]), M.index(r[2]) + 1)] += f(r[last(h_, 'Fuel_Consumed')]) * ((0.84 * 43) if r[h_.index('Fuel_Type')] == 'Diesel' else (0.74 * 44.3)) / 1000 / 3.6
ES = [('Fuels (diesel, propane, gasoline)', INK), ('Grid electricity', G2), ('Purchased renewable electricity', MK), ('On-site solar', PAPER)]
c_emo = columns([(k, [st[k]['x'] + ax[k]['x'] + mob[k], grid[k]['x'], ppa[k]['x'], cap[k]['x']]) for k in MONTHS], ES, 'Monthly energy by source', 'MWH / MONTH')
ghg = [('E1-8_01 · SCOPE 1', 'GH01'), ('E1-8_04 · SCOPE 2, MARKET-BASED', 'GH11'), ('E1-8_03 · SCOPE 2, LOCATION-BASED', 'GH10')]
c_ghg = '<div data-v="cy">' + hbars([(l, [L(m, 'CY2024'), L(m, 'CY2025')]) for l, m in ghg], YS, 'E1-8 emissions datapoints, 2024 and 2025', 'tCO2e', lw=400) + '</div><div data-v="fy" hidden>' + hbars([(l, [L(m, 'FY2024-25'), L(m, 'FY2025-26')]) for l, m in ghg], FYS, 'E1-8 emissions datapoints by financial year', 'tCO2e', lw=400) + '</div>'
s1 = [monthly('FuelStationaryCombustion.csv', 'emission_Fuel_Stationary_Combustion'), monthly('Fuel_Auxiliary.csv', 'emission_Fuel_Auxiliary'), monthly('Fugitive.csv', 'emission_fugitive_tco2e'), monthly('FuelMobileCombustion.csv', 'Fuel_Mobile_Combustion')]
SS = [('Stationary diesel (engine and R&D testing, DG sets)', INK), ('Propane and process gases', G2), ('Refrigerant top-ups', MK), ('Company vehicles', PAPER)]
c_s1 = columns([(k, [d[k]['x'] for d in s1]) for k in MONTHS], SS, 'Monthly Scope 1 by source', 'TCO2E / MONTH')
gases = sorted({d for d, _ in dims('GH02', 'CY2024')} | {d for d, _ in dims('GH02', 'CY2025')}, key=lambda g: -(dict(dims('GH02', 'CY2025')).get(g, 0)))
c_gas = hbars([(g.upper() + (' · OZONE-DEPLETING' if g == 'R-22' else ''), [dict(dims('GH02', 'CY2024')).get(g), dict(dims('GH02', 'CY2025')).get(g)]) for g in gases if g != 'Carbon dioxide'], YS, 'Fugitive emissions by gas', 'tCO2e', lw=400, fmt=lambda v: f'{v:,.0f}')
ws = sorted(dims('WS01', 'CY2025'), key=lambda x: -x[1])
c_ws = hbars([(d.split('-', 1)[-1].strip().upper()[:44], [dict(dims('WS01', 'CY2024')).get(d), v]) for d, v in ws if v > 0 or dict(dims('WS01', 'CY2024')).get(d, 0) > 0], YS, 'Hazardous waste by stream', 't', lw=400, fmt=lambda v: f'{v:,.1f}')
wm = monthly('Waste_Generated.csv', 'Quantity_Generated')
c_wm = columns([(k, [wm[k]['x']]) for k in MONTHS if k[0] < 2026], [('Hazardous waste', INK)], 'Monthly hazardous waste', 'TONNES / MONTH', h=200)
stt = sorted(dims('GH21', 'FY2025-26'), key=lambda x: -x[1])
c_st = hbars([(d.upper(), [v]) for d, v in stt[:10]] + [('ALL OTHER STATES', [sum(v for _, v in stt[10:])])], [('Jan-Mar 2026', INK)], 'Road delivery emissions by destination state', 'tCO2e', lw=400)
c_vc = hbars([('SUPPLIERS · AS RECORDED', [L('VC11', 'CY2024')]), ('SUPPLIERS · AFTER SCREENING 25 MIS-KEYED ROWS', [L('VC10', 'CY2024')])], [('2024', INK)], 'Supplier Scope 1+2', 'tCO2e', lw=400)
STS = [('Quantified', INK), ('Partly quantified', G1), ('Input held, work needed', G2), ('Narrative evidence', MK), ('No DICV data', PAPER)]
stds = list(dict.fromkeys(r['standard'] for r in cov))
c_cov = stack100([(s.upper() + (' · GENERAL' if s == 'ESRS 2' else ''), [sum(1 for r in cov if r['standard'] == s and r['dicv_status'] == k) for k, _ in STS],
                  f"{sum(1 for r in cov if r['standard'] == s and r['dicv_status'] != 'No DICV data')} OF {sum(1 for r in cov if r['standard'] == s)}") for s in stds], STS, 'ESRS datapoints by standard and status')
MTS = [('Material (group)', INK), ('Mandatory (ESRS 2)', G1), ('Review: group not material, DICV risks found', SIG), ('Not material (group)', MK), ('Always reported (technical)', PAPER)]
MK_ = {'Material (group)': 'm', 'Mandatory (ESRS 2)': 'g', 'Review: group not material, DICV risks found': 'r', 'Not material (group)': 'n', 'Always reported (technical)': 't'}
c_mat = stack100([(s.upper() + (' · GENERAL' if s == 'ESRS 2' else ''), [sum(1 for r in cov if r['standard'] == s and r['materiality'] == k) for k, _ in MTS],
                  f"{sum(1 for r in cov if r['standard'] == s and r['materiality'] in ('Material (group)', 'Mandatory (ESRS 2)', 'Always reported (technical)'))} IN SCOPE" + (f" · {sum(1 for r in cov if r['standard'] == s and r['materiality'].startswith('Review'))} TO REVIEW" if any(r['standard'] == s and r['materiality'].startswith('Review') for r in cov) else '')) for s in stds], MTS, 'ESRS datapoints by standard and group materiality result')
FS = STS + [('No ESRS datapoint in the crossmap', '#F4F4F2')]
c_fw = stack100([(r['framework'].replace('Voluntary Standard (VSME)', 'VSME').replace('ESRS (2026)', 'ESRS DISCLOSURE REQS').upper(),
                 [float(r[k]) for k in ('Quantified', 'Partly quantified', 'Input held, work needed', 'Narrative evidence', 'No DICV data', 'No ESRS datapoint')],
                 f"{int(sum(float(r[k]) for k in ('Quantified','Partly quantified','Input held, work needed','Narrative evidence')))} OF {r['total']}") for r in fws], FS, 'Disclosures per framework by status', lw=210)
rk = sorted(risks, key=lambda r: -float(r['score']))
PF = {'E': INK, 'S': G2, 'G': PAPER}
b = ''; y = 4
for r in rk:
    sc = float(r['score']); w = sc * 34; nm = r['risk'].split(' (')[0]
    b += T(388, y + 12, (r['risk_id'] + ' · ' + nm[:44]).upper(), 'end') + f'<rect class="b bx s{"ESG".index(r["pillar"])}" data-s="{"ESG".index(r["pillar"])}" data-tip="{E(r["risk_id"]+" · "+r["risk"])}|SCORE {sc:g} = LIKELIHOOD {r["likelihood"]} × IMPACT {r["impact"]} × CERTAINTY {E(r["certainty"].upper())}|{E(r["esrs_topic"])} · {E(r["iro_type"])}|DATAPOINTS {E(r["esrs_datapoints"])}|{E(r["size_inr"][:140])}" x="400" y="{y}" width="{w:.1f}" height="14" fill="{PF[r["pillar"]]}" stroke="{INK}" stroke-width="{1 if r["pillar"]=="G" else 0}"/>' + T(400 + w + 8, y + 12, f"{sc:g}  →  {r['esrs_topic'].split(' / ')[0].split(' ')[0]} · {r['primary_dr']}", c='num'); y += 22
c_rk = svg(y, b, '28 risks by score with the ESRS disclosure requirement each feeds')
# matrix
FW = ['ESRS (2023)', 'GRI', 'IFRS S1 / S2', 'Voluntary Standard (VSME)', 'Value-chain cap', 'SFDR PAI', 'Pillar 3', 'EU Benchmark Regulation', 'EU Taxonomy Art. 8', 'ESRS-40a (non-EU groups)', 'EMAS']
FL = ['ESRS 2023', 'GRI', 'IFRS S2', 'VSME', 'VC CAP', 'SFDR', 'PILLAR 3', 'BENCH&shy;MARK', 'TAXO&shy;NOMY', 'ESRS-40A', 'EMAS']
mx = '<table class="mx"><thead><tr><th>ESRS DATAPOINT</th><th>DICV FIGURE</th><th class="r">2025</th>' + ''.join(f'<th class="c">{x}</th>' for x in FL) + '</tr></thead><tbody>'
for rid in dict.fromkeys(r['rule_id'] for r in fm):
    rs = [r for r in fm if r['rule_id'] == rid]; a = rs[0]
    v = a['value_CY2025'] or a['value_FY2025-26'] or a['value_CY2024']; per = '' if a['value_CY2025'] else (' · FY25-26' if a['value_FY2025-26'] else ' · 2024')
    cells = ''
    for fw in FW:
        r = next(x for x in rs if x['framework'] == fw); ref = ('Table 2 #3' if 'Table 2 #3' in r['framework_reference'] else r['framework_reference']).replace('GRI ', '').replace('IFRS ', '').replace('Table ', 'T').replace('Template ', 'T').split(';')[0][:14]
        tip = E(fw.upper() + '|' + r['link_status'] + ('|' + r['framework_reference'] if r['framework_reference'] else ''))
        cells += f'<td class="c" data-tip="{tip}">' + ('<span class="dot"></span>' + (f'<br><span class="ref">{E(ref)}</span>' if ref and fw in ('ESRS (2023)', 'GRI', 'IFRS S1 / S2', 'Voluntary Standard (VSME)', 'SFDR PAI', 'Pillar 3') else '') if r['link'] == 'Mapped' else '<span class="dot ring"></span>' if r['link'] == 'Lead only' else '<span class="dash">·</span>') + '</td>'
    mx += f"<tr><td class='id'>{E(a['efrag_id'].replace('ESRS26_', ''))}</td><td>{E(a['source'])}{' <span class=pill>' + a['fit'].upper() + '</span>' if a['fit'] in ('Partial', 'Input') else ''}</td><td class='r'>{float(v):,.0f} {E(a['unit'])}{per}</td>{cells}</tr>"
mx += '</tbody></table>'
fl = '<table><thead><tr><th>SEVERITY</th><th>WHERE</th><th>ISSUE</th><th>DETAIL</th></tr></thead><tbody>' + ''.join(
    f"<tr data-sev='{r['severity']}'><td><span class='pill{' inv' if r['severity'] == 'High' else ''}'>{r['severity'].upper()}</span></td><td class='id'>{E(r['area'].upper())}<br>{E(r['sheet'])}</td><td><b>{E(r['issue'])}</b></td><td>{E(r['detail'])}</td></tr>" for r in flags) + '</tbody></table>'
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
    ex += f'<div class="xr"><span class="xl">{E(s_.upper())}</span><div class="xc">{cells}</div></div>'
explorer = ('<div class="sw" id="xst"><span class="swl">STATUS</span><button class="pillb on" data-k="">ALL</button>' + ''.join(f'<button class="pillb" data-k="{SK[k]}">{E(k.upper())}</button>' for k, _ in STS) + '</div>'
            + '<div class="sw" id="xmt"><span class="swl">SCOPE</span><button class="pillb on" data-k="">ALL</button>' + ''.join(f'<button class="pillb" data-k="{MK_[k]}">{l}</button>' for k, l in [('Material (group)', 'MATERIAL'), ('Mandatory (ESRS 2)', 'MANDATORY'), ('Review: group not material, DICV risks found', 'REVIEW'), ('Not material (group)', 'NOT MATERIAL')]) + '</div>'
            + '<div class="sw" id="xfw"><span class="swl">FEEDS</span><button class="pillb on" data-k="">ANY</button>' + ''.join(f'<button class="pillb" data-k="{i}">{l}</button>' for i, (_, l) in enumerate(FK)) + '</div>'
            + '<div class="xcount" id="xcount"></div><div class="xg">' + ex + '</div><div class="xd" id="xd"><span class="lbl">CLICK A SQUARE TO PIN ITS DETAIL</span></div>')
cnt = lambda s: sum(1 for r in cov if r['dicv_status'] == s)
num = cnt('Quantified') + cnt('Partly quantified') + cnt('Input held, work needed') - 1
stats = [(f"{num}", 'OF 359 ESRS DATAPOINTS CARRY A NUMBER'), (n0(L('GH01', 'CY2025')), 'T CO2E · SCOPE 1 · 2025'), (n0(L('GH10', 'CY2025')), 'T CO2E · SCOPE 2 LOCATION-BASED · 2025'),
         (n0(L('EN30', 'CY2025')), 'MWH · TOTAL ENERGY · 2025'), (f"{L('EN31', 'CY2025'):.0f}%", 'RENEWABLE SHARE OF ENERGY · 2025'), (n0(L('WS02', 'CY2025')), 'T · HAZARDOUS WASTE · 2025')]
SW = '<div class="sw" role="group" aria-label="Period"><button class="pillb on" data-set="cy">CALENDAR YEAR</button><button class="pillb" data-set="fy">APRIL TO MARCH</button></div>'
def sec(no, tag, title, sub, *blocks): return f'<section><div class="sh"><span class="tag">{no}</span><span class="lbl">{tag}</span></div><h2>{title}</h2><p class="sub">{sub}</p>' + ''.join(blocks) + '</section>'
def fig(title, body, lg=''): return f'<div class="fig"><div class="ft">{title}</div>{lg}{body}</div>'
CSS = '\n.sw{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:0 0 12px}.swl{font:500 10.5px/1 var(--mono);letter-spacing:.08em;width:54px}\n.pillb{font:500 10.5px/1 var(--mono);letter-spacing:.07em;border:1px solid var(--ink);border-radius:999px;background:none;color:var(--ink);padding:6px 11px;cursor:pointer}\n.pillb:hover,.pillb.on{background:var(--ink);color:var(--paper)}.pillb:focus-visible{outline:1px solid var(--ink);outline-offset:2px}\n.b{cursor:crosshair}.b.hi{stroke:var(--signal)!important;stroke-width:2!important}.dim .b:not(.lit){opacity:.18}.lg span{cursor:default;padding:2px 4px}.lg span:hover{background:var(--ink);color:var(--paper)}\n.tip{position:fixed;z-index:9;pointer-events:none;background:var(--ink);color:var(--paper);font:500 11px/1.5 var(--mono);letter-spacing:.04em;padding:9px 11px;max-width:340px;display:none}.tip b{display:block;font-weight:500;border-bottom:1px solid var(--paper);padding-bottom:4px;margin-bottom:4px;text-transform:uppercase}\n.xg{border-top:1px solid var(--ink)}.xr{display:flex;gap:14px;align-items:flex-start;border-bottom:1px dashed var(--ink);padding:8px 0}.xl{font:500 11px/16px var(--mono);letter-spacing:.06em;width:74px;flex:none}.xc{display:flex;flex-wrap:wrap;gap:3px}\n.dp{width:16px;height:16px;box-sizing:border-box;border:1px solid var(--ink);cursor:pointer;display:block}.dp.q{background:#141414}.dp.p{background:#5A5A58}.dp.i{background:#8F8F8C}.dp.n{background:#C8C8C5}.dp.x{background:none}\n.dp:hover,.dp.sel{outline:2px solid var(--signal);outline-offset:1px}.dp.off{opacity:.12}\n.xcount{font:500 11px/1 var(--mono);letter-spacing:.07em;margin:2px 0 10px}.xd{border:1px solid var(--ink);margin-top:14px;padding:14px 16px;min-height:64px}.xd h4{font:700 18px/1.25 var(--display);text-transform:uppercase;margin:6px 0 4px}\n.xd table{margin-top:8px}.xd .fw{display:flex;flex-wrap:wrap;gap:5px;margin-top:10px}\n.mx tbody tr:hover{background:var(--ink);color:var(--paper)}.mx tbody tr:hover .dot{background:var(--paper)}.mx tbody tr:hover .dot.ring{background:none;border-color:var(--paper)}.mx tbody tr:hover .pill{border-color:var(--paper)}\n@media (prefers-reduced-motion:no-preference){\n.js section .bx{transform-box:fill-box;transform-origin:left center;transform:scaleX(0)}.js section .by{transform-box:fill-box;transform-origin:center bottom;transform:scaleY(0)}\n.js section.in .bx,.js section.in .by{transform:none;transition:transform .64s steps(8)}.js section .fade{opacity:0}.js section.in .fade{opacity:1;transition:opacity .16s steps(1) .66s}\n.js section h2{opacity:0;transform:scale(1.06);transform-origin:left center}.js section.in h2{opacity:1;transform:none;transition:transform .32s cubic-bezier(.2,.8,.2,1),opacity .08s steps(1)}\n.js .dp{opacity:0}.js section.in .dp{opacity:1;transition:opacity .08s steps(1);transition-delay:calc(var(--d)*4ms)}.js section.in .dp.off{opacity:.12}}\n.pe{pointer-events:none}\n'
JS = '<div class="tip" id="tip"></div><script>\n(function(){document.documentElement.classList.add(\'js\');const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)],tip=$(\'#tip\'),X=__XD__,FK=__FK__,PER=[\'CY2024\',\'CY2025\',\'2026 JAN-MAY\',\'FY2024-25\',\'FY2025-26\'];\nconst esc=s=>String(s).replace(/[&<>]/g,c=>({\'&\':\'&amp;\',\'<\':\'&lt;\',\'>\':\'&gt;\'}[c]));\nfunction show(e,parts){tip.innerHTML=\'<b>\'+esc(parts[0])+\'</b>\'+parts.slice(1).map(esc).join(\'<br>\');tip.style.display=\'block\';const w=tip.offsetWidth,h=tip.offsetHeight;let x=e.clientX+16,y=e.clientY+16;if(x+w>innerWidth-8)x=e.clientX-w-12;if(y+h>innerHeight-8)y=e.clientY-h-12;tip.style.left=Math.max(4,x)+\'px\';tip.style.top=Math.max(4,y)+\'px\'}\nconst hide=()=>tip.style.display=\'none\';\n$$(\'[data-tip]\').forEach(el=>{el.addEventListener(\'mousemove\',e=>{show(e,el.dataset.tip.split(\'|\'));el.classList.add(\'hi\')});el.addEventListener(\'mouseleave\',()=>{hide();el.classList.remove(\'hi\')})});\n$$(\'.lg span\').forEach(sp=>{const fig=sp.closest(\'.fig\');if(!fig)return;sp.addEventListener(\'mouseenter\',()=>{fig.classList.add(\'dim\');fig.querySelectorAll(\'.b\').forEach(b=>b.classList.toggle(\'lit\',b.dataset.s===sp.dataset.s));fig.querySelectorAll(\'.dp\').forEach((d,i)=>{})});sp.addEventListener(\'mouseleave\',()=>{fig.classList.remove(\'dim\')})});\n$$(\'.sw [data-set]\').forEach(bt=>bt.addEventListener(\'click\',()=>{const fig=bt.closest(\'.fig\');fig.querySelectorAll(\'[data-set]\').forEach(b=>b.classList.toggle(\'on\',b===bt));fig.querySelectorAll(\'[data-v]\').forEach(d=>d.hidden=d.dataset.v!==bt.dataset.set);const sec=bt.closest(\'section\');sec.classList.remove(\'in\');void sec.offsetWidth;sec.classList.add(\'in\')}));\n$$(\'#sevf button\').forEach(bt=>bt.addEventListener(\'click\',()=>{$$(\'#sevf button\').forEach(b=>b.classList.toggle(\'on\',b===bt));$$(\'tr[data-sev]\').forEach(tr=>tr.hidden=bt.dataset.sev&&tr.dataset.sev!==bt.dataset.sev)}));\n// explorer\nconst dps=$$(\'.dp\');dps.forEach((d,i)=>d.style.setProperty(\'--d\',i));let fs=\'\',ff=\'\',fm=\'\';const SK={Quantified:\'q\',\'Partly quantified\':\'p\',\'Input held, work needed\':\'i\',\'Narrative evidence\':\'n\',\'No DICV data\':\'x\'};\nfunction apply(){let n=0,wd=0;dps.forEach(d=>{const x=X[+d.dataset.i],ok=(!fs||SK[x.st]===fs)&&(!fm||x.m===fm)&&(ff===\'\'||x.f.includes(+ff));d.classList.toggle(\'off\',!ok);if(ok){n++;if(x.st!==\'No DICV data\')wd++}});$(\'#xcount\').textContent=n+\' DATAPOINTS SHOWN · \'+wd+\' WITH DICV DATA OR EVIDENCE\'+(fm?\' · SCOPE FILTER ON\':\'\')+(ff!==\'\'?\' · FEEDING \'+FK[+ff]:\'\')}\n[[\'#xst\',v=>fs=v],[\'#xmt\',v=>fm=v],[\'#xfw\',v=>ff=v]].forEach(([id,set])=>$$(id+\' button\').forEach(bt=>bt.addEventListener(\'click\',()=>{$$(id+\' button\').forEach(b=>b.classList.toggle(\'on\',b===bt));set(bt.dataset.k);apply()})));apply();\nfunction detail(x){const rows=x.h.map(h=>\'<tr><td>\'+esc(h.s)+\' <span class="pill">\'+esc(h.fit.toUpperCase())+\'</span></td>\'+h.v.map(v=>\'<td class="r">\'+(v===\'\'?\'—\':Number(v).toLocaleString(\'en-US\',{maximumFractionDigits:0})+\' \'+esc(h.u))+\'</td>\').join(\'\')+\'</tr><tr><td colspan="6" style="font-size:12.5px">\'+esc(h.note)+\'</td></tr>\').join(\'\');\n $(\'#xd\').innerHTML=\'<span class="tag">\'+esc(x.id)+\'</span> <span class="lbl">\'+esc(x.dr)+\'</span><h4>\'+esc(x.n)+\'</h4><span class="pill\'+(x.st===\'No DICV data\'?\'\':\' inv\')+\'">\'+esc(x.st.toUpperCase())+\'</span> <span class="pill">\'+esc(x.c.toUpperCase())+\'</span> <span class="pill">\'+esc(x.t.toUpperCase())+\'</span> <span class="pill\'+(x.m===\'r\'?\' inv\':\'\')+\'">\'+esc(x.mt.toUpperCase())+\'</span><p style="margin:8px 0 0;font-size:12.5px">\'+esc(x.mb)+\'</p>\'+(rows?\'<div class="tw"><table><thead><tr><th>DICV SOURCE</th>\'+PER.map(p=>\'<th class="r">\'+p+\'</th>\').join(\'\')+\'</tr></thead><tbody>\'+rows+\'</tbody></table></div>\':\'<p style="margin:10px 0 0">Nothing in the DICV files reaches this datapoint.</p>\')+\'<div class="fw"><span class="lbl" style="align-self:center">FEEDS</span>\'+(x.f.length?x.f.map(i=>\'<span class="pill">\'+FK[i]+\'</span>\').join(\'\'):\'<span class="lbl">NO OTHER FRAMEWORK</span>\')+\'</div>\'}\ndps.forEach(d=>{const x=X[+d.dataset.i];d.addEventListener(\'mousemove\',e=>show(e,[x.id,x.n,x.st.toUpperCase()].concat(x.h.length&&x.h[0].v[1]!==\'\'?[Number(x.h[0].v[1]).toLocaleString(\'en-US\',{maximumFractionDigits:0})+\' \'+x.h[0].u+\' · 2025\']:[])));d.addEventListener(\'mouseleave\',hide);d.addEventListener(\'click\',()=>{dps.forEach(o=>o.classList.remove(\'sel\'));d.classList.add(\'sel\');detail(x)})});\nconst first=dps.find(d=>X[+d.dataset.i].id===\'E1-8_01\');if(first){first.classList.add(\'sel\');detail(X[+first.dataset.i])}\n// reveal + count-up\nconst rm=matchMedia(\'(prefers-reduced-motion: reduce)\').matches;\nif(\'IntersectionObserver\' in window){const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add(\'in\');io.unobserve(e.target)}}),{threshold:.08});$$(\'section\').forEach(s=>io.observe(s))}else $$(\'section\').forEach(s=>s.classList.add(\'in\'));\nsetTimeout(()=>$$(\'section\').forEach(s=>{const r=s.getBoundingClientRect();if(r.top<innerHeight)s.classList.add(\'in\')}),50);\nif(!rm)$$(\'.stat .n\').forEach(el=>{const raw=el.dataset.n,pct=raw.endsWith(\'%\'),t=parseFloat(raw.replace(/[,%]/g,\'\'));let k=0;const id=setInterval(()=>{k++;el.textContent=Math.round(t*k/12).toLocaleString(\'en-US\')+(pct?\'%\':\'\');if(k>=12){clearInterval(id);el.textContent=raw}},40)});\n})();</script>'
page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light only">
<title>DICV multi-framework map</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Jura:wght@300;700&family=Geist:wght@400;600&family=Geist+Mono:wght@500&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light only;--paper:{PAPER};--ink:{INK};--marker:{MK};--signal:{SIG};--display:"Jura","Trebuchet MS",sans-serif;--mono:"Geist Mono",ui-monospace,"SF Mono",Menlo,Consolas,monospace;--body:"Geist",system-ui,-apple-system,"Segoe UI",sans-serif}}
html,body{{margin:0;background:var(--paper);color:var(--ink)}}
.wrap{{max-width:1120px;margin:0 auto;padding:48px 28px 72px;font:400 15px/1.55 var(--body)}}
.top{{display:flex;justify-content:space-between;gap:16px;font:500 11px/1.4 var(--mono);letter-spacing:.08em;text-transform:uppercase;border-bottom:1px solid var(--ink);padding-bottom:10px}}
h1{{font:700 46px/1.02 var(--display);text-transform:uppercase;margin:36px 0 0;letter-spacing:.01em}}h1 span{{font-weight:300;display:block}}
.lead{{font-size:17px;max-width:800px;margin:20px 0 0}}.lead b{{font-weight:600}}.sig{{color:var(--signal)}}
.stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));border-top:1px solid var(--ink);border-left:1px solid var(--ink);margin-top:34px}}
.stat{{border-right:1px solid var(--ink);border-bottom:1px solid var(--ink);padding:14px 14px 12px}}.stat .n{{font:700 32px/1 var(--display);font-variant-numeric:tabular-nums}}.stat .k{{font:500 10.5px/1.35 var(--mono);letter-spacing:.07em;margin-top:8px}}
section{{margin-top:64px}}.sh{{display:flex;align-items:center;gap:10px;border-top:1px solid var(--ink);padding-top:10px}}
.tag{{background:var(--ink);color:var(--paper);font:500 11px/1 var(--mono);padding:5px 7px;letter-spacing:.08em}}.lbl{{font:500 11px/1 var(--mono);letter-spacing:.1em;text-transform:uppercase}}
h2{{font:700 26px/1.15 var(--display);text-transform:uppercase;margin:16px 0 6px;max-width:860px}}.sub{{max-width:800px;margin:0 0 6px}}
.fig{{margin-top:26px}}.ft{{font:500 11.5px/1.4 var(--mono);letter-spacing:.08em;text-transform:uppercase;background:var(--marker);display:inline-block;padding:3px 8px;margin-bottom:10px}}
svg{{display:block;width:100%;height:auto}}svg text{{font-family:var(--mono);fill:var(--ink)}}text.lab{{font-size:11.5px;letter-spacing:.04em}}text.num{{font-size:11.5px}}text.mut{{fill:{G1}}}
.lg{{display:flex;flex-wrap:wrap;gap:4px 18px;font:500 10.5px/1.5 var(--mono);letter-spacing:.06em;text-transform:uppercase;margin:0 0 10px}}.lg i{{display:inline-block;width:11px;height:11px;margin-right:6px;vertical-align:-1px;border:1px solid var(--ink);box-sizing:border-box}}
.lg i[style*="hatch"]{{background:repeating-linear-gradient(45deg,var(--ink) 0 2px,var(--paper) 2px 5px)!important}}
.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:13px}}th{{font:500 10.5px/1.3 var(--mono);letter-spacing:.07em;text-align:left;padding:7px 8px;border-bottom:1px solid var(--ink);vertical-align:bottom}}
td{{padding:7px 8px;border-bottom:1px dashed var(--ink);vertical-align:top}}td.id,td.r,.ref{{font-family:var(--mono);font-size:11.5px}}th.r,td.r{{text-align:right;white-space:nowrap}}th.c,td.c{{text-align:center}}td.id{{white-space:nowrap}}
.mx th.c{{min-width:44px}}.dot{{display:inline-block;width:11px;height:11px;border-radius:50%;background:var(--ink)}}.dot.ring{{background:none;border:1.5px solid var(--ink);box-sizing:border-box}}.dash{{color:{G2}}}.ref{{font-size:9.5px;white-space:nowrap}}
.pill{{display:inline-block;border:1px solid var(--ink);border-radius:999px;font:500 9.5px/1 var(--mono);letter-spacing:.07em;padding:3px 7px;white-space:nowrap}}.pill.inv{{background:var(--ink);color:var(--paper)}}
.foot{{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-top:72px;border-top:1px solid var(--ink);padding-top:10px;font:500 10.5px/1.5 var(--mono);letter-spacing:.07em;text-transform:uppercase}}
'''+CSS+f'''</style></head><body><div class="wrap">
<div class="top"><span>DICV · ORAGADAM · DI001</span><span>ESRS CROSSMAP V158</span><span>03 DEC 2026</span></div>
<h1>Multi-framework map<span>what the data fills.</span></h1>
<p class="lead">The DICV files put a number on <b class="sig">{num}</b> of the <b>359</b> ESRS datapoints: energy, greenhouse gases and hazardous waste. Another <b>{cnt('Narrative evidence')}</b> have written evidence from the exposure analysis. The remaining <b>{cnt('No DICV data')}</b> have nothing behind them in the files supplied. Every chart below is one of the datapoints that does have a value.</p>
<div class="stats">{''.join(f'<div class="stat"><div class="n" data-n="{n}">{n}</div><div class="k">{k}</div></div>' for n, k in stats)}</div>
{sec('01', 'ESRS E1-7 · ENERGY CONSUMPTION AND MIX', 'Two-thirds of energy is renewable; what is left is fuel', 'Grid electricity stops after March 2024. From then on every purchased unit is under a renewable contract, and the fossil remainder is test-cell diesel, paint-shop propane and vehicles.',
  fig('E1-7 datapoints · MWh', c_e17, SW + legend([(INK, 'EARLIER YEAR'), ('url(#hatch)', 'LATER YEAR')])), fig('Energy by source, month by month · MWh', c_emo, legend([(c, t) for t, c in ES])))}
{sec('02', 'ESRS E1-8 · GROSS SCOPE 1, 2, 3', 'Scope 2 is zero or 20,800 tonnes, depending on the method', 'Market-based Scope 2 counts the renewable contracts at zero, but no certificate number is on file. Location-based, which applies the grid factor to every purchased unit, is nearly four times Scope 1. It is not in the source system; the engine computed it.',
  fig('E1-8 datapoints · tCO2e', c_ghg, SW + legend([(INK, 'EARLIER YEAR'), ('url(#hatch)', 'LATER YEAR')])), fig('Scope 1 by source, month by month · tCO2e', c_s1, legend([(c, t) for t, c in SS])),
  fig('Refrigerant top-ups by gas · tCO2e', c_gas, legend([(INK, '2024'), ('url(#hatch)', '2025')])))}
{sec('03', 'ESRS E5-5 · RESOURCE OUTFLOWS', 'Hazardous waste fell 17%, but it is the only waste on record', 'Nine hazardous streams are recorded by shop. Non-hazardous waste and the recovery or disposal route are not in the data, so the total and the diverted share cannot be reported.',
  fig('Hazardous waste by stream · tonnes', c_ws, legend([(INK, '2024'), ('url(#hatch)', '2025')])), fig('Hazardous waste, month by month · tonnes', c_wm))}
{sec('04', 'ESRS E1-8 · SCOPE 3 INPUTS', 'Outside the plant gate: deliveries and suppliers', 'Three months of vehicle delivery emit about as much as a year of Scope 1. Supplier figures are whole-plant totals from 208 of 460 plants, not DICV’s allocated share.',
  fig('Road delivery emissions by destination state · Jan to Mar 2026 · tCO2e', c_st), fig('Supplier-reported Scope 1 + 2 · calendar 2024 · tCO2e', c_vc))}
{sec('05', 'COVERAGE', 'Where the 359 datapoints stand', 'Each square is one ESRS datapoint. Hover for its name; click to pin its DICV value, source and note. The filters show which datapoints are in scope on the group\u2019s materiality result and which feed another framework.', fig('All 359 datapoints', explorer, legend([(c, t) for t, c in STS])),
   fig('Group materiality result applied to DICV, by standard (provisional estimate)', c_mat, legend([(c, t) for t, c in MTS])),  fig('Disclosures in each framework, by the best DICV data behind them', c_fw, legend([(c, t) for t, c in FS])))}
{sec('06', 'FAN-OUT', 'Each number, and the frameworks it reaches', 'Filled dot: the crossmap maps this datapoint to the framework. Ring: a lead only, at disclosure-requirement level. The small code is the reference in that framework.', f'<div class="fig tw">{mx}</div>')}
{sec('07', 'EXPOSURE ANALYSIS', 'The 28 risks, placed in ESRS', 'Bar length is the register score. The code on the right is the ESRS topic and disclosure requirement each risk feeds first.', fig('Risk score → ESRS', c_rk, legend([(INK, 'Environmental'), (G2, 'Social'), (PAPER, 'Governance')])))}
{sec('08', 'DATA QUALITY', 'What an assurer would raise', 'Nineteen issues found while loading the files.', '<div class="sw" id="sevf"><button class="pillb on" data-sev="">ALL 19</button><button class="pillb" data-sev="High">HIGH</button><button class="pillb" data-sev="Medium">MEDIUM</button><button class="pillb" data-sev="Low">LOW</button></div>' + f'<div class="fig tw">{fl}</div>')}
<div class="foot"><span>SOURCE · ENGINE OUTPUTS 01 TO 12</span><span>MATERIALITY IS THE GROUP RESULT, NOT A DICV ASSESSMENT</span><span>MAPPING RULES ARE A JUDGEMENT TO REVIEW</span><span>SUPPLIER FIGURES UNALLOCATED</span></div>
</div>'''+JS.replace('__XD__',json.dumps(XD,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')).replace('__FK__',json.dumps([l for _,l in FK]))+'''</body></html>'''
open(dst, 'w', encoding='utf-8').write(page); print(len(page), num)
