# Rebuilds the two KPI tiles whose numbers change with the data (ESRS datapoint coverage, waste). Executed inside build_dash.py.
import re as _re


def _tile(label, val, unit, cur, prev, plabel, rows, inf, note):
    p = pct(cur, prev); mxv = max(cur, prev or 0) or 1
    d = '' if p is None else f'<span class="d">{"▲" if p >= 0 else "▼"} {abs(p):.0f}% vs {plabel}</span>'
    bars = ''.join(f'<div><i class="{"p" if i == 0 else ""}" style="width:{v / mxv * 100:.0f}%"></i><em>{E(l)} · {v:,.0f}</em></div>' for i, (l, v) in enumerate(rows))
    return f'<div class="kpi"><div class="l">{label}</div><div class="v">{val}<small>{unit}</small></div>{d}<div class="cmp">{bars}</div><p class="inf">{inf}</p><div class="n">{note}</div></div>'


_t = collections.Counter(r['standard'] for r in cov); _e = collections.Counter(r['standard'] for r in cov if r['dicv_status'] == 'No DICV data')
_top = ', '.join(f'{s} ({n} of {_t[s]})' for s, n in _e.most_common(3))
_dp = (f'<div class="kpi st"><div class="l">ESRS datapoints with a number</div><div class="v">{num}<small>of 359</small></div><span class="d">{ev} more with evidence or an input held</span>'
       f'<div class="cmp"><div><i style="width:{num / 359 * 100:.0f}%"></i><em>numbers · {num}</em></div><div><i class="p" style="width:{(359 - none) / 359 * 100:.0f}%"></i><em>number or evidence · {359 - none}</em></div></div>'
       f'<p class="inf">The second lens. Most ESRS datapoints are policies, targets and narrative, which no meter fills: {_top} hold the most empty ones. The client files moved the count from 31 to {num}: production, waste, water, head count, training and compliance.</p>'
       f'<div class="n">{none} ESRS datapoints have no DICV data behind them yet.</div></div>')


def _ctile(label, val, unit, d, rows, inf, note, big):
    bars = ''.join(f'<div><i class="{"" if i == 0 else "p"}" style="width:{v / big * 100:.0f}%"></i><em>{E(l)} · {v}</em></div>' for i, (l, v) in enumerate(rows))
    return f'<div class="kpi st"><div class="l">{label}</div><div class="v">{val}<small>{unit}</small></div><span class="d">{d}</span><div class="cmp">{bars}</div><p class="inf">{inf}</p><div class="n">{note}</div></div>'


def _disp(P, pl):
    a, b = (P[1], P[0]) if L('WS14', P[1]) is not None else (P[0], None)
    cur = L('WS14', a); prev = L('WS14', b) if b else None
    rec, reu, cop = (Lr('WS14', a, d) for d in ('Recycled', 'Reused', 'Co-processed'))
    g = lambda r_: float(r_['value']) if r_ else 0.0
    held = L('WS16', a) or 0
    gap = (f'{held:,.1f} t generated in the period was not yet disposed at its end.' if held > 0 else f'{-held:,.1f} t of earlier stock was cleared on top of the period’s waste.')
    note = f'Full period held · {a}' + ('' if b else ' · disposal records end December 2025')
    return _tile('Waste disposed', f'{cur:,.0f}', 't', cur, prev, pl, ([(b, prev)] if b else []) + [(a, cur)],
                 f'By recycling {g(rec):,.0f} t, reuse {g(reu):,.0f} t and co-processing {g(cop):,.0f} t, as the tracking sheets record. Nothing went to landfill or incineration. {gap}', note)


def _waste(P, pl):
    a, b = P[1], P[0]
    return _tile('Waste generated', f'{L("WS05", a):,.0f}', 't', L('WS05', a), L('WS05', b), pl, [(b, L('WS05', b)), (a, L('WS05', a))],
                 f'<b>Hazardous {L("WS02", a):,.0f} t</b> and non-hazardous {L("WS03", a):,.0f} t. Per vehicle built that is {L("IN04", a):,.0f} kg. Every stream has a reuse, recycling or recovery route on record, so the diverted share is {L("WS09", a):.0f}%.',
                 f'Full period held · {a}')


_snap = open('/home/claude/work/scripts/dash/kpis.snapshot.html', encoding='utf-8').read()
_blocks = _re.split(r'(?=<div class="kpis")', _snap)[1:]
_out = ''
for _b, (_P, _pl) in zip(_blocks, ((CP, 'CY2024'), (FP, 'FY 2024-25'))):
    _ti = _re.split(r'(?=<div class="kpi[ "])', _b)
    assert len(_ti) == 7, len(_ti)
    _ti[1] = _disp(_P, _pl); _ti[6] = _waste(_P, _pl) + '</div>'
    _out += ''.join(_ti)
kpis_html = _out


_kt = _ctile('ESG KPIs on target', f'{KCNT["Achieved"]}', f'of {len(KP)} client KPIs', f'{KCNT["Not achieved"]} behind target · {KCNT["No target"]} without a target',
             [('Achieved', KCNT['Achieved']), ('Not achieved', KCNT['Not achieved']), ('No target', KCNT['No target']), ('No value yet', KCNT['No data'])],
             f'Daimler’s own tracker, updated to {M[LASTM - 1]} 2026. {KCNT["Not achieved"]} KPIs are behind: gender diversity, injury rate, training hours, compliance training, water neutrality and supplier baselining.',
             'Client ESG KPI tracker · first lens', len(KP))
_st = _ctile('Scope-of-work metrics delivered', f'{SCN["Delivered"]}', 'of 33', f'{SCN["Data pending"]} data pending · {SCN["Not delivered"]} not delivered',
             [('Delivered', SCN['Delivered']), ('Data pending', SCN['Data pending']), ('Not delivered', SCN['Not delivered'])],
             f'{len(SOW_OVER)} metrics marked available have no data in the files: ' + ', '.join(r['metric'].lower() for r in SOW_OVER) + '.',
             'Snowkap scope of work · first lens', 33)
kpis_html = '<div class="kpis">' + _kt + _st + _dp + '</div><div class="kph">Headline numbers from the DICV files</div>' + kpis_html
