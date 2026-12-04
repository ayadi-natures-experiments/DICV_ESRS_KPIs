# Client-first content: Daimler's own ESG KPI tracker, the scope-of-work coverage, social and governance numbers.
# Executed inside build_dash.py just before tabs_html (shares its names). The cards are wrapped later, once card() exists.
import re as _re2

KT = csvl(out + '/14_client_kpi_tracker.csv')
SWR = csvl(out + '/15_sow_metric_coverage.csv')
RCR = csvl(out + '/17_kpi_reconciliation.csv')
SFR = csvl(out + '/18_safety_monthly.csv')
PWR = csvl(out + '/16_power_source_split.csv')
KMON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug']
C_OK, C_NO, C_NT, C_ND = NAVY, SIG, '#B7B7B7', '#E9E9E9'
SCOL = collections.OrderedDict([('Achieved', C_OK), ('Not achieved', C_NO), ('No target', C_NT), ('No data', C_ND)])
PILC = ('Environment', 'Social', 'Governance')


def num_(v):
    try:
        return float(str(v).strip().rstrip('*'))
    except ValueError:
        return None


def kfmt(unit, v):
    if v is None: return '–'
    if unit == '%': return f'{v * 100:.1f}%'
    if abs(v) >= 100: return f'{v:,.0f}'
    if abs(v) >= 10: return f'{v:,.1f}'
    return f'{v:,.2f}'.rstrip('0').rstrip('.') if '.' in f'{v:,.2f}' else f'{v:,.2f}'


KP = collections.OrderedDict()
for r in KT:
    k = int(r['kpi_no'])
    d = KP.setdefault(k, dict(no=k, name=_re2.sub(r'\s+', ' ', r['kpi']).replace('( ', '(').replace(' )', ')').strip(), pillar=r['pillar'], unit=r['unit'].strip(), owner=r['owner'], freq=r['frequency'],
                              dirn=r['direction'], target=r['target_2026'], months={}))
    d['months'][int(r['month'][-2:])] = r
for d in KP.values():
    rep = [m for m in range(1, 9) if num_(d['months'][m]['ytd_actual']) is not None]
    d['rep'] = rep[-1] if rep else None
    d['state'] = d['months'][d['rep']]['status'] if rep else 'No data'
    d['act'] = num_(d['months'][d['rep']]['ytd_actual']) if rep else None
    d['tgt'] = num_(d['months'][d['rep']]['ytd_target']) if rep else None
    d['prov'] = bool(rep and d['months'][d['rep']].get('provisional'))
    d['carried'] = bool(rep and d['months'][d['rep']].get('target_carried'))
    d['t26'] = num_(d['target'])
KCNT = collections.Counter(d['state'] for d in KP.values())
NREP = sum(1 for d in KP.values() if d['rep'])
K2S = collections.defaultdict(list); K2E = collections.defaultdict(set)
for s_ in SWR:
    for kk in [x for x in s_['client_kpis'].split(';') if x]:
        K2S[int(kk)].append(s_['sow_no']); K2E[int(kk)].update(x for x in s_['esrs_datapoints'].split(';') if x)
RCK = {int(r['kpi_no']): r for r in RCR}
LASTM = max(d['rep'] for d in KP.values() if d['rep'])


def kstat_pill(st):
    c = SCOL[st]; return f'<span class="pill" style="background:{c};border-color:{c};color:{ON(c)}">{st}</span>'


def kpi_tip(d, m=None):
    r = d['months'][m or d['rep']] if (m or d['rep']) else None
    if not r: return E(f'{d["name"]}|No value reported in 2026')
    a, t = num_(r['ytd_actual']), num_(r['ytd_target'])
    parts = [f'{d["name"]} · {M[int(r["month"][-2:]) - 1]} 2026', f'Year to date: {kfmt(d["unit"], a)} against {kfmt(d["unit"], t) if t is not None else "no target"} {d["unit"] if d["unit"] != "%" else ""}'.strip(), d['dirn']]
    if r.get('provisional'): parts.append('Marked provisional (asterisk) in the tracker')
    if r.get('target_carried'): parts.append('Target after its last period is carried forward')
    return E('|'.join(parts))


# ------------------------------------------------------------------ heat map (Know more): month by month status, compact for the drawer
def heat():
    W = 560; lw = 230; cw = 38; ch = 18; y = 24; b = ''
    for i, mo in enumerate(KMON): b += T(lw + i * cw + cw / 2, 14, mo.upper(), 'middle', 'num mut')
    for p in PILC:
        ks = [d for d in KP.values() if d['pillar'] == p]
        b += T(4, y + 12, f'{p.upper()} · {len(ks)}', 'start', 'num mut', 'style="font-weight:700"'); y += 18
        for d in ks:
            nm = d["name"] if len(d["name"]) <= 32 else d["name"][:31] + "…"
            b += T(4, y + 13, f'{d["no"]} · {nm}', 'start', 'lab', f'data-tip="{kpi_tip(d)}"')
            for m in range(1, 9):
                r = d['months'][m]; a = num_(r['ytd_actual'])
                st = r['status'] if a is not None else 'No data'
                b += f'<rect class="b" x="{lw + (m - 1) * cw + 1.5}" y="{y + 1}" width="{cw - 3}" height="{ch - 2}" rx="2" fill="{SCOL[st]}" data-tip="{kpi_tip(d, m) if a is not None else E(d["name"] + " · " + M[m - 1] + " 2026|No value reported this month")}"/>'
            y += ch + 2
        y += 6
    return svg(W, y, b, 'Month-by-month status of the 23 client ESG KPIs, January to August 2026')


c_heat = '<div class="lg" style="margin-bottom:6px">' + ''.join(f'<span><i style="background:{c}"></i>{k}</span>' for k, c in SCOL.items()) + '</div>' + heat() + '<p class="legend-note">Each cell is a KPI&#8217;s year-to-date actual against its year-to-date target for that month. Quarterly, half-yearly and annual KPIs report only in some months, so a blank cell is not always a miss. Hover a cell for the values.</p>'


# ------------------------------------------------------------------ scorecard rows
def krow(d):
    u = d['unit']; a, t = d['act'], d['tgt']
    if a is None:
        bar = '<div class="kbar"></div>'; vtxt = '<b>No value yet</b>'
    else:
        sc_ = max(a, t or 0) * 1.12 or 1; wA = min(a / sc_ * 100, 100)
        tick = f'<u style="left:{min((t or 0) / sc_ * 100, 100):.1f}%"></u>' if t is not None else ''
        bar = f'<div class="kbar" data-tip="{kpi_tip(d)}"><i style="width:{max(wA, .8):.1f}%;background:{SCOL[d["state"]] if d["state"] != "No target" else C_NT}"></i>{tick}</div>'
        vtxt = f'<b>{kfmt(u, a)}{"*" if d["prov"] else ""}</b> <span class="small">of {kfmt(u, t)}</span>' if t is not None else f'<b>{kfmt(u, a)}</b> <span class="small">no target</span>'
    chips = ''
    if K2S.get(d['no']): chips += f'<span class="chip" data-tip="{E("Scope-of-work metric|SOW " + ", ".join(K2S[d["no"]]) + "|This KPI is also a metric in the Snowkap scope of work")}">SOW {", ".join(K2S[d["no"]])}</span>'
    if K2E.get(d['no']): chips += f'<span class="chip" data-tip="{E("ESRS datapoints fed|" + ", ".join(sorted(K2E[d["no"]])) + "|Through the DICV figure that sits behind this KPI")}">ESRS {len(K2E[d["no"]])}</span>'
    if d['no'] in RCK:
        rc = RCK[d['no']]; dp_ = rc['difference_pct']
        chips += f'<span class="chip warn" data-tip="{E("Engine check · Jan to May 2026|Tracker " + rc["tracker_value"] + " " + rc["unit"] + "|Engine " + rc["engine_value"] + " " + rc["unit"] + "|" + rc["engine_basis"] + "|" + rc["comment"])}">Engine {"+" if dp_ and float(dp_) > 0 else ""}{dp_ + "%" if dp_ else "= 0"}</span>'
    when = f'to {M[d["rep"] - 1][:3]}' if d['rep'] else 'not reported'
    sub = f'{E(d["owner"].strip())} · {d["freq"]} · {d["dirn"].lower()} · {when}'
    return (f'<div class="kr" data-p="{d["pillar"]}"><div class="kn"><b>{d["no"]}</b>{E(d["name"])}<small>{sub}</small></div>{bar}'
            f'<div class="kv">{vtxt}<small>{E(u) if u != "%" else "of target"}</small></div><div class="ks">{kstat_pill(d["state"])}<div class="kc">{chips}</div></div></div>')


def klist():
    o = ''
    for p in PILC:
        ks = [d for d in KP.values() if d['pillar'] == p]; c = collections.Counter(d['state'] for d in ks)
        o += f'<div class="kh" data-p="{p}"><span>{p} · {len(ks)} KPIs</span><span>{c["Achieved"]} achieved · {c["Not achieved"]} not achieved</span></div>' + ''.join(krow(d) for d in ks)
    return o


kfilt = '<div class="sw kfs"><span class="swl">Show</span><button class="pillb on" data-kf="">All 23</button>' + ''.join(f'<button class="pillb" data-kf="{p}">{p}</button>' for p in PILC) + '</div>'
c_klist = f'<div class="kfw" data-f="">{kfilt}{klist()}</div>'

# ------------------------------------------------------------------ scorecard summary
sc_parts = [(k, KCNT[k], c) for k, c in SCOL.items()]
c_ksum = hbar_html(sc_parts, 'sm') + '<div class="lg">' + ''.join(f'<span><i style="background:{c}"></i>{k} · {KCNT[k]}</span>' for k, c in SCOL.items()) + '</div>'
c_kpil = ''.join(f'<div class="kp"><span class="small">{p}</span>' + hbar_html([(k, sum(1 for d in KP.values() if d["pillar"] == p and d["state"] == k), c) for k, c in SCOL.items()], 'sm') + '</div>' for p in PILC)
FQ = collections.Counter(d['freq'] for d in KP.values())
c_kfq = '<div class="kfq">' + ''.join(f'<div><b>{n}</b><span>{k}</span></div>' for k, n in FQ.most_common()) + '</div>'
KMISS = [d for d in KP.values() if d['state'] == 'Not achieved']
KMISS_TXT = '; '.join(f'{d["name"]} ({kfmt(d["unit"], d["act"])} against {kfmt(d["unit"], d["tgt"])})' for d in sorted(KMISS, key=lambda x: x['no']))
rc_rows = ''.join(f'<tr><td>{E(r["kpi"])}</td><td class="r">{float(r["tracker_value"]):,.2f}</td><td class="r">{float(r["engine_value"]):,.2f}</td><td class="r">{r["difference_pct"] + "%" if r["difference_pct"] else "equal"}</td><td>{E(r["engine_basis"])}<div class="small">{E(r["comment"])}</div></td></tr>' for r in RCR)
c_krc = ('<div class="tw"><table><thead><tr><th>KPI · January to May 2026</th><th class="r">Client tracker</th><th class="r">Engine</th><th class="r">Gap</th><th>Engine basis and why it may differ</th></tr></thead><tbody>' + rc_rows + '</tbody></table></div>'
         '<p class="small" style="margin-top:8px">Vehicles built match the production file month by month (1,921, 2,593, 2,752, 2,220). The gaps are in the energy and water totals the tracker uses.</p>')

KPI_INS = (f'<b>{len(KP)} KPIs tracked</b> to {M[LASTM - 1]} 2026 · {KCNT["Achieved"]} on target · {KCNT["Not achieved"]} behind · {KCNT["No target"]} with no target · {KCNT["No data"]} with no value')


def _krow(d, val):
    return f'<li><a data-jump="kpi:{d["no"]}" tabindex="0">{E(d["name"])}</a><em>{val}</em></li>'


_kb = sorted(KP.values(), key=lambda x: x['no'])
_beh = ''.join(_krow(d, f'{kfmt(d["unit"], d["act"])} vs {kfmt(d["unit"], d["tgt"])}') for d in _kb if d['state'] == 'Not achieved')
_nt = ''.join(_krow(d, f'{kfmt(d["unit"], d["act"])}') for d in _kb if d['state'] == 'No target')
_nd = ''.join(_krow(d, 'no value yet') for d in _kb if d['state'] == 'No data')
_ok = ''.join(_krow(d, f'{kfmt(d["unit"], d["act"])} vs {kfmt(d["unit"], d["tgt"])}') for d in _kb if d['state'] == 'Achieved')
KPI_BODY = ('<div class="kgrid2" id="kpi-stand"><div class="panel"><div class="pt"><span>Where the 23 KPIs stand' + info('Status rule|Each KPI is judged on its latest year-to-date value against its year-to-date target, lower being better for emissions, intensities, waste to landfill, injuries and violations. Where a target period has ended, the last target is carried forward. No target means the tracker gives a value but no year-to-date target. No data means the tracker has no value yet. The four add up: ' + str(KCNT['Achieved']) + ' achieved + ' + str(KCNT['Not achieved']) + ' not achieved + ' + str(KCNT['No target']) + ' no target + ' + str(KCNT['No data']) + ' no data = ' + str(len(KP)) + '. Values marked with an asterisk are provisional in the tracker. Latest month reported: ' + M[LASTM - 1] + ' 2026.') + '</span></div>'
            + '<div class="lg">' + ''.join(f'<span><i style="background:{c}"></i>{k}</span>' for k, c in SCOL.items()) + '</div>' + c_kpil + '</div>'
            + '<div class="panel"><div class="pt"><span>Behind target · click one to open its chart</span></div><ul class="kbul bad">' + _beh + '</ul>'
            + '<div class="kb2"><div><div class="kbh">No target to judge · ' + str(KCNT['No target']) + '</div><ul class="kbul">' + _nt + '</ul></div><div><div class="kbh">No value yet · ' + str(KCNT['No data']) + '</div><ul class="kbul">' + _nd + '</ul></div></div>'
            + '<details class="kok"><summary>On target · ' + str(KCNT['Achieved']) + '</summary><ul class="kbul">' + _ok + '</ul></details></div></div>')

# ------------------------------------------------------------------ scope of work coverage
COVC = collections.OrderedDict([('Delivered', NAVY), ('Data pending', PEACH), ('Not delivered', '#E2E2E2')])
def _sstate(r):
    # Delivered: a figure for the whole metric is in the files. Data pending: part or all of it is still to come from the client
    # and Snowkap listed it as available, or part of it is already held. Not delivered: nothing in the files and never listed as available.
    if r['coverage'] == 'Held': return 'Delivered'
    if r['coverage'] == 'Partly held' or r['snowkap_availability'] == 'Yes': return 'Data pending'
    return 'Not delivered'
for _r in SWR: _r['state'] = _sstate(_r)
SCN = collections.Counter(r['state'] for r in SWR)
SGR = collections.OrderedDict()
for r in SWR: SGR.setdefault(r['group'], []).append(r)


def sow_tip(r):
    parts = [f'{r["sow_no"]} · {r["metric"]}', f'{r["state"]} · files: {r["coverage"].lower()} · Snowkap said: {r["snowkap_availability"]}']
    if r['values_held']: parts.append(r['values_held'])
    parts.append(r['basis'] or 'No data in the files supplied')
    if r['gap']: parts.append('Missing: ' + r['gap'])
    return E('|'.join(parts))


SOW_OVER = [r for r in SWR if r['snowkap_availability'] == 'Yes' and r['coverage'] == 'Not held']
SOW_PART = [r for r in SWR if r['snowkap_availability'] == 'Yes' and r['coverage'] == 'Partly held']
SOW_SURP = [r for r in SWR if r['snowkap_availability'] in ('No', 'Not stated') and r['coverage'] != 'Not held']
SECS = collections.OrderedDict()
for r in SWR: SECS.setdefault(r['section'], []).append(r)


def cov_bar(rs):
    c = collections.Counter(r['state'] for r in rs)
    return hbar_html([(k, c[k], col) for k, col in COVC.items()], 'sm') + '<div class="lg">' + ''.join(f'<span><i style="background:{col}"></i>{k} · {c[k]}</span>' for k, col in COVC.items()) + '</div>'


def cov_pill(r):
    c = COVC[r['state']]
    return f'<span class="pill" style="background:{c};border-color:{c};color:{ON(c)}" data-tip="{sow_tip(r)}">{r["state"]}</span>'


def kpi_cell(r):
    o = ''
    for n in [int(x) for x in r['client_kpis'].split(';') if x]:
        d = KP.get(n)
        if not d: continue
        o += f'<div class="sk" data-tip="{kpi_tip(d)}"><b>KPI {n}</b> {E(d["name"])}{kstat_pill(d["state"])}</div>'
    return o or '<span class="small">Not a client KPI</span>'


def kruns(d):
    """Run-length of month statuses for the months with a value: [(status, first_month, last_month)]."""
    runs = []
    for m in range(1, 9):
        r = d['months'][m]
        if num_(r['ytd_actual']) is None: continue
        st = r['status']
        if runs and runs[-1][0] == st: runs[-1][2] = m
        else: runs.append([st, m, m])
    return runs


def kwhen(d):
    """When the KPI was on target or fell behind, in one phrase."""
    runs = kruns(d)
    if not runs: return ''
    mn = lambda m: M[m - 1][:3]; rng = lambda a_, b_: mn(a_) if a_ == b_ else f'{mn(a_)} to {mn(b_)}'
    last = runs[-1]; first_m = runs[0][1]
    word = {'Achieved': 'on target', 'Not achieved': 'behind target', 'No target': 'reported without a target'}[last[0]]
    if len(runs) == 1: return f'{word.capitalize()} in every reported month, {rng(last[1], last[2])}.'
    prev = [r for r in runs[:-1] if r[0] in ('Achieved', 'Not achieved')]
    pv_ = '; '.join(f'{"on target" if r[0] == "Achieved" else "behind"} {rng(r[1], r[2])}' for r in prev[-2:])
    return f'{word.capitalize()} since {mn(last[1])}' + (f' ({pv_}).' if pv_ else '.')


# ------------------------------------------------------------------ peer figures for the KPI cards (engine/config/benchmarks_kpi.csv)
import os as _os
KPEER = collections.defaultdict(list)
_kpf = '/home/claude/work/engine/config/benchmarks_kpi.csv'
if _os.path.exists(_kpf):
    for _r in csvl(_kpf):
        if _r['kpi_no'] and _r['value'] and _r['group'] in ('India peers', 'Global truck makers'): KPEER[int(_r['kpi_no'])].append(_r)
PCOL = {'India peers': NAVY, 'Global truck makers': '#E0803F'}
PGK = {'India peers': 'in', 'Global truck makers': 'gl'}


def _pstat(rows, g):
    vs = [(float(r['kpi_value'] if r.get('kpi_value') else r['value']), r['entity'], r['year']) for r in rows if r['group'] == g and r['mode'] == 'line']
    return vs


def kpeer_lines(d, X0, X1, Y, tipf):
    """Chart overlay: peer range and average across the plot, one hidden group per peer set."""
    o = ''
    for g in ('India peers', 'Global truck makers'):
        vs = _pstat(KPEER.get(d['no'], []), g)
        if not vs: continue
        col = PCOL[g]; lo = min(v for v, _, _ in vs); hi = max(v for v, _, _ in vs); av = sum(v for v, _, _ in vs) / len(vs)
        scale = 100 if d['unit'] == '%' else 1; fmt = lambda v: (f'{v:.1f}%' if d['unit'] == '%' else kfmt(d['unit'], v))
        tip = E(f'{g} · {len(vs)} compan{"y" if len(vs) == 1 else "ies"}|' + '|'.join(f'{e} {yr}: {fmt(v / scale)}' for v, e, yr in sorted(vs)) + f'|Average {fmt(av / scale)}|Annual figures drawn as a reference line, not a month-by-month series.')
        a, l_, h_ = av / scale, lo / scale, hi / scale
        o += f'<g class="bmo" data-g="{PGK[g]}">'
        if len(vs) > 1: o += f'<rect x="{X0}" y="{Y(h_):.1f}" width="{X1 - X0}" height="{max(Y(l_) - Y(h_), 2):.1f}" fill="{col}" fill-opacity=".14" data-tip="{tip}"/>'
        o += f'<line x1="{X0}" x2="{X1}" y1="{Y(a):.1f}" y2="{Y(a):.1f}" stroke="{col}" stroke-width="2.2" data-tip="{tip}"/></g>'
    return o


def kchart(d, W=340, h=96):
    """One KPI: year-to-date actual by month against its year-to-date target (dashed). Each month's dot is coloured by whether that month was on target."""
    pl, pr, pt = 38, 98, 14; X = lambda i: pl + (W - pl - pr) * i / 7; u = d['unit']
    act = [(i, num_(d['months'][i + 1]['ytd_actual'])) for i in range(8)]; act = [(i, v) for i, v in act if v is not None]
    tg = [(i, num_(d['months'][i + 1]['ytd_target'])) for i in range(8)]; tg = [(i, v) for i, v in tg if v is not None]
    _pv = [v / (100 if u == '%' else 1) for g_ in ('India peers', 'Global truck makers') for v, _, _ in _pstat(KPEER.get(d['no'], []), g_)]
    mx = max([v for _, v in act + tg] + _pv or [1]) * 1.12 or 1; top, ticks = nice(mx); Y = lambda v: pt + h - v / top * h; b = ''
    stc = lambda i: SCOL[d['months'][i + 1]['status']] if d['months'][i + 1]['status'] != 'No target' else C_NT
    sv = lambda v: (f'{v * 100:.1f}%' if u == '%' else kfmt(u, v))
    for t in ticks: b += f'<line x1="{pl}" x2="{W-pr}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="#B7B7B7" stroke-width="{1 if t == 0 else .5}" stroke-dasharray="{"" if t == 0 else "2 4"}"/>' + T(pl - 5, Y(t) + 3.5, (f'{t * 100:.0f}%' if u == '%' else f'{t:,.4g}'), 'end', 'num mut')
    tgd = dict(tg); acd = dict(act)
    both = [i for i in range(7) if i in acd and i + 1 in acd and i in tgd and i + 1 in tgd]
    for i in both:   # shaded gap between actual and target, coloured by the later month's status
        b += f'<path d="M{X(i):.1f},{Y(acd[i]):.1f} L{X(i+1):.1f},{Y(acd[i+1]):.1f} L{X(i+1):.1f},{Y(tgd[i+1]):.1f} L{X(i):.1f},{Y(tgd[i]):.1f}Z" fill="{stc(i + 1)}" fill-opacity=".16"/>'
    if len(tg) > 1: b += f'<path d="M' + ' L'.join(f'{X(i):.1f},{Y(v):.1f}' for i, v in tg) + f'" fill="none" stroke="{INK}" stroke-width="1.6" stroke-dasharray="5 4"/>'
    elif tg: b += f'<line x1="{pl}" x2="{X(7):.1f}" y1="{Y(tg[0][1]):.1f}" y2="{Y(tg[0][1]):.1f}" stroke="{INK}" stroke-width="1.6" stroke-dasharray="5 4"/>'
    if len(act) > 1: b += f'<path d="M' + ' L'.join(f'{X(i):.1f},{Y(v):.1f}' for i, v in act) + '" fill="none" stroke="#6B6B6B" stroke-width="1.6" stroke-linejoin="round"/>'
    for i, v in tg: b += f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="2.6" fill="#fff" stroke="{INK}" stroke-width="1.3" data-tip="{kpi_tip(d, i + 1)}"/>'
    for i, v in act: b += f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="4.5" fill="{stc(i)}" stroke="#fff" stroke-width="1.5" data-tip="{kpi_tip(d, i + 1)}"/>'
    if act: b += f'<circle cx="{X(act[-1][0]):.1f}" cy="{Y(act[-1][1]):.1f}" r="8" fill="none" stroke="{INK}" stroke-width="1.2"/>'
    # end labels: what was reached and what was asked
    ya = Y(act[-1][1]) if act else None; yt = Y(tg[-1][1]) if tg else None
    if ya is not None and yt is not None and abs(ya - yt) < 13:
        up = ya <= yt; ya_l, yt_l = (ya - 6, yt + 9) if up else (ya + 9, yt - 6)
    else: ya_l, yt_l = ya, yt
    if act: b += T(X(act[-1][0]) + 12, (ya_l if ya_l is not None else 0) + 3.5, f'Actual {sv(act[-1][1])}', 'start', 'num', 'style="font-weight:700"')
    if tg: b += T(X(tg[-1][0]) + 12 if tg[-1][0] != (act[-1][0] if act else -1) else X(tg[-1][0]) + 12, yt_l + 3.5, f'Target {sv(tg[-1][1])}', 'start', 'num mut')
    b += kpeer_lines(d, pl, W - pr, Y, None)
    for i, mo in enumerate(KMON): b += T(X(i), pt + h + 15, mo[0], 'middle', 'num mut')
    return svg(W, pt + h + 22, b, f'{d["name"]}: year-to-date actual against its target, January to August 2026')


def kinf(d):
    """One line: achieved or not, how far from the target, and since when."""
    u = d['unit']; a, t, st = d['act'], d['tgt'], d['state']; un = '' if u == '%' else f' {u}'
    val = lambda v: f'{kfmt(u, v)}{un}'
    if st == 'No data': return 'Nothing reported in the tracker yet.'
    star = ' Provisional in the tracker.' if d['prov'] else ''
    carry = ' Target carried forward from its last period.' if d['carried'] else ''
    when = ' ' + kwhen(d)
    if st == 'No target': return f'{val(a)} reported to {M[d["rep"] - 1][:3]}, with no year-to-date target to judge it by.{star}'
    low = d['dirn'].lower().startswith('lower')
    if st == 'Achieved':
        if t == 0: return f'Target met: {val(a)} against a target of 0.{when}{star}{carry}'
        mg = abs(a - t); pc = mg / abs(t) * 100 if t else 0
        return f'Target met: {val(a)} against {val(t)}' + (f', {pc:.0f}% {"under" if low else "ahead"}.' if mg > 1e-9 else '.') + when + star + carry
    g = abs(a - t); gap = f'{g * 100:.1f} pts' if u == '%' else val(g)
    pc = f' ({g / abs(t) * 100:.0f}% of the target)' if t else ''
    return f'Target missed by {gap}{pc}: {val(a)} against {val(t)}.{when}{star}{carry}'


def kcard(d):
    if d['rep']: body = kchart(d)
    else: body = '<div class="knd">No value reported yet</div>'
    eng = ''
    if d['no'] in RCK:
        rc = RCK[d['no']]; dp_ = float(rc['difference_pct']) if rc['difference_pct'] else 0
        eng = (f'<div class="keng">Tracker is {abs(dp_):.1f}% {"above" if dp_ > 0 else "below"} the plant’s raw data' + info(
               'Tracker against raw data · January to May 2026|The tracker is the client’s own monthly sheet. “Raw data” is the same figure rebuilt here from the plant’s meter and fuel files.|'
               + f'Tracker {rc["tracker_value"]} {rc["unit"]}; raw data {rc["engine_value"]} {rc["unit"]} ({rc["engine_basis"]}).|' + rc['comment']) + '</div>') if dp_ else ''
    return (f'<div class="kcard" id="kc-{d["no"]}"><div class="kct"><b>{d["no"]}</b>{E(d["name"])}<small>{E(d["owner"].strip())} · {d["freq"]} · {d["dirn"].lower()} · {E(d["unit"])}</small></div>{body}'
            f'<div class="kinf">{kstat_pill(d["state"])}<span>{E(kinf(d))}</span></div>{eng}<!--INS:' + str(d['no']) + '-->' + '<!--KS:' + str(d['no']) + '-->' + '</div>')


KKEY = ('<div class="kkey"><span><svg width="26" height="8"><line x1="1" x2="25" y1="4" y2="4" stroke="#222" stroke-width="1.6" stroke-dasharray="5 4"/></svg>Target, year to date</span>'
        f'<span><svg width="12" height="12"><circle cx="6" cy="6" r="4.5" fill="{C_OK}"/></svg>Month on target</span><span><svg width="12" height="12"><circle cx="6" cy="6" r="4.5" fill="{C_NO}"/></svg>Month behind target</span>'
        f'<span><svg width="12" height="12"><circle cx="6" cy="6" r="4.5" fill="{C_NT}"/></svg>No target that month</span><span><svg width="18" height="18"><circle cx="9" cy="9" r="7" fill="none" stroke="#222" stroke-width="1.2"/></svg>Latest month</span>'
        '<span>Shading is the gap between actual and target</span></div>')


def _kpis_of(sec):
    return [d for d in KP.values() if d['pillar'] == sec]


def kpi_pane(sec):
    ks = _kpis_of(sec); kc = collections.Counter(d['state'] for d in ks)
    head = (f'<div class="kph">{sec} · {len(ks)} KPIs · {kc["Achieved"]} achieved · {kc["Not achieved"]} behind target' + (f' · {kc["No target"]} without a target' if kc["No target"] else '') + (f' · {kc["No data"]} without data' if kc["No data"] else '') + '</div>')
    return f'<div class="sp" data-s="{sec}">' + head + KKEY + '<div class="kgrid">' + ''.join(kcard(d) for d in ks) + '</div></div>'


def sow_tab(sec, rs):
    body = ''; last = None
    for r in rs:
        if r['subgroup'] and r['subgroup'] != last:
            n = sum(1 for x in rs if x['subgroup'] == r['subgroup'])
            body += f'<tr class="sgh"><td colspan="6">{r["subgroup"]} · {n}</td></tr>'
        last = r['subgroup']
        body += (f'<tr><td class="id">{r["sow_no"]}</td><td><b>{E(r["metric"])}</b></td><td class="small">{E(r["data_needed"])}</td><td>{r["snowkap_availability"]}</td>'
                 f'<td>{cov_pill(r)}{"<div class=small>" + E(r["gap"]) + "</div>" if r["gap"] and r["coverage"] != "Held" else ""}</td><td>{kpi_cell(r)}</td></tr>')
    tbl = roll(f'Know more · the metrics asked · {sec}', '<div class="tw"><table class="st"><thead><tr><th>#</th><th>Metric asked</th><th>Data it takes</th><th>Snowkap said</th><th>In the files</th><th>Client KPI tracked</th></tr></thead><tbody>' + body + '</tbody></table></div>',
               f'{len(rs)} metrics · hover a status for the value, source and gap', False)
    return (f'<div class="sp" data-s="{sec}">' + forms_for(sec, rs) + tbl + '</div>')


# ------------------------------------------------------------------ social and governance tab
ID_SG = [i for i in ids if i[:2] in ('SO', 'GO')]
hc = L('SO01', 'CY2024'); fe = Lr('SO01', 'CY2024', 'Female'); ma = Lr('SO01', 'CY2024', 'Male')
fem = float(fe['value']) if fe else 0; mal = float(ma['value']) if ma else 0
c_hc = hbar_html([('Male employees', mal, NAVY), ('Female employees', fem, SIG)], 'sm') + f'<div class="lg"><span><i style="background:{NAVY}"></i>Male · {mal:,.0f}</span><span><i style="background:{SIG}"></i>Female · {fem:,.0f}</span></div>'
WOM = [('Women in the workforce', L('SO02', 'CY2024'), KP[14]['t26'] * 100 if 14 in KP and KP[14]['t26'] else None, KP[14]['act'] * 100 if KP[14]['act'] else None),
       ('Women in senior management', L('SO03', 'CY2024'), KP[13]['t26'] * 100 if KP[13]['t26'] else None, KP[13]['act'] * 100 if KP[13]['act'] else None),
       ('Women on the board', L('SO04', 'CY2024'), None, None)]


def women_chart():
    W = 560; lw = 190; x0 = lw + 8; x1 = W - 80; mx = 16; X = lambda v: x0 + (x1 - x0) * v / mx; y = 6; b = ''
    for nm, v24, t26, a26 in WOM:
        b += T(lw, y + 22, nm if len(nm) < 36 else nm[:35] + '…', 'end', 'lab')
        for j, (v, col, lab) in enumerate(((v24, '#B7B7B7', '2024 HR sheet'), (a26, SIG, 'Tracker · latest 2026'))):
            if v is None: continue
            b += f'<rect class="b bx" data-s="{j}" data-tip="{E(nm + " · " + lab + "|" + f"{v:.1f}%")}" x="{x0}" y="{y + j * 15}" width="{max(X(v) - x0, 1.5):.1f}" height="12" rx="2" fill="{col}"/>' + T(max(X(v), X(t26 or 0)) + 8, y + j * 15 + 10, f'{v:.1f}%', 'start', 'num')
        if t26: b += f'<line x1="{X(t26):.1f}" x2="{X(t26):.1f}" y1="{y - 3}" y2="{y + 33}" stroke="{INK}" stroke-width="2"/>' + T(x0, y + 44, f'2026 target {t26:.1f}% (black tick)', 'start', 'num mut')
        y += 58
    return svg(W, y, b, 'Women in the workforce, in senior management and on the board, 2024 and 2026')


c_women = legend([('#B7B7B7', '2024 HR sheet'), (SIG, 'Tracker · latest 2026')]) + women_chart() + '<p class="legend-note">The HR sheet gives 9.9% women in the workforce for 2024; the tracker gives 10.4% for 2026 against a 13% target. Women in senior management is 5.0% in 2024 and 3.3% in the tracker, below a 5.5% target. There are no women on the board.</p>'
TR = [('Technical · female', 'SO05'), ('Technical · male', 'SO05'), ('Non-technical · female', 'SO05'), ('Non-technical · male', 'SO05')]
trv = {d: float(Lr('SO05', 'CY2024', d)['value']) for d in ('Technical · female', 'Technical · male', 'Non-technical · female', 'Non-technical · male') if Lr('SO05', 'CY2024', d)}
c_trn = hbars([(k, [v]) for k, v in sorted(trv.items(), key=lambda x: -x[1])], [('2024', SIG)], 'Training hours 2024 by type and gender', 'hours', 170, 540, fmt=lambda v: f'{v:,.0f}')
avf, avm = Lr('SO06', 'CY2024', 'Female'), Lr('SO06', 'CY2024', 'Male')
c_trn += f'<p class="legend-note">{L("SO05", "CY2024"):,.0f} hours in 2024, or <b>{L("SO06", "CY2024"):.0f} hours per employee</b>: {float(avf["value"]):.0f} hours per woman and {float(avm["value"]):.0f} per man. The tracker counts man-days ({KP[16]["act"]:.2f} per person to {M[KP[16]["rep"] - 1][:3]} against a target of {KP[16]["t26"]:.0f}); at 8 hours a day the 2024 sheet is about {L("SO06", "CY2024") / 8:.1f} days, so the two are not on the same basis.</p>'


def lines(series, W=540, h=170, unit='', fmtv=lambda v: f'{v:.2f}', xl=None):
    """series: [(name, colour, [(x_index, value)])]; x labels xl."""
    pl, pr, pt = 44, 14, 10; n = len(xl); X = lambda i: pl + (W - pl - pr) * i / max(n - 1, 1)
    mx = max(v for _, _, pts in series for _, v in pts) * 1.1 or 1; top, ticks = nice(mx); Y = lambda v: pt + h - v / top * h; b = ''
    for t in ticks: b += f'<line x1="{pl}" x2="{W - pr}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="#B7B7B7" stroke-width="{1 if t == 0 else .5}" stroke-dasharray="{"" if t == 0 else "2 4"}"/>' + T(pl - 6, Y(t) + 3.5, f'{t:,.4g}', 'end', 'num mut')
    for si, (nm, col, pts) in enumerate(series):
        b += f'<path class="b" data-s="{si}" d="M' + ' L'.join(f'{X(i):.1f},{Y(v):.1f}' for i, v in pts) + f'" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"/>'
        for i, v in pts: b += f'<circle class="b" data-s="{si}" cx="{X(i):.1f}" cy="{Y(v):.1f}" r="4" fill="{col}" stroke="#fff" stroke-width="1.5" data-tip="{E(xl[i] + "|" + nm + "|" + fmtv(v) + " " + unit)}"/>'
    for i, lab in enumerate(xl): b += T(X(i), pt + h + 16, lab, 'middle', 'num mut')
    return svg(W, pt + h + 24, b, ', '.join(s[0] for s in series) + ' by month')


s24 = sorted([r for r in SFR if r['year'] == '2024'], key=lambda r: int(r['month'])); s26 = sorted([r for r in SFR if r['year'] == '2026'], key=lambda r: int(r['month']))
c_lt = (legend([(SIG, 'Total injury frequency (TIFR)'), (NAVY, 'Lost-time injury frequency (LTIFR)')]) + lines([('TIFR, cumulative', SIG, [(i, float(r['tifr_cumulative'])) for i, r in enumerate(s24)]), ('LTIFR, cumulative', NAVY, [(i, float(r['ltifr_cumulative'])) for i, r in enumerate(s24)])],
        unit='per million hours', xl=[M[int(r['month']) - 1][:3] for r in s24], fmtv=lambda v: f'{v:.2f}')
        + f'<p class="legend-note">2024, cumulative month on month as supplied. December 2024 closed at an LTIFR of {float(s24[-1]["ltifr_cumulative"]):.2f} and a TIFR of {float(s24[-1]["tifr_cumulative"]):.2f}. For 2026 the tracker shows one lost-time case in March: {float(s26[-1]["ltifr_cumulative"]):.2f} to April and {KP[15]["act"]:.2f} to August against a target of zero.</p>')
c_gov = (hbars([('Mandatory compliance training', [L('GO01', 'CY2024'), KP[18]['act'] * 100 if KP[18]['act'] else None]), ('Functions at risk covered by training', [L('GO02', 'CY2024'), None])], [('2024 governance sheet', '#B7B7B7'), ('Tracker · to Aug 2026', SIG)], 'Compliance training', '%', 200, 540, fmt=lambda v: f'{v:.1f}%')
         .replace('No data', 'not tracked'))
c_gov = legend([('#B7B7B7', '2024 governance sheet'), (SIG, 'Tracker · to Aug 2026')]) + c_gov + f'<p class="legend-note">Participation is {L("GO01", "CY2024"):.0f}% in 2024 and {KP[18]["act"] * 100:.1f}% to August 2026 against a {KP[18]["t26"] * 100:.0f}% target. Compliance violations are zero to August (KPI 19).</p>'
P_SG = (panel('Employees · 2024 head count', c_hc + f'<p class="legend-note">{hc:,.0f} employees in India: {fem / hc * 100:.1f}% women. The same file gives DEI shares of 9.8% overall and 2.6% in management.</p>', inf='Source|Social and governance sheet, 2024, S1-6. Head count is male plus female employees in India. FN10 holds the group-reported figure at 31 March 2024 for comparison.')
        + panel('Women in the workforce, senior management and on the board', c_women)
        + panel('Training hours · 2024 · hours', c_trn, inf='Method|Total technical and non-technical training hours from the HR sheet (S1-11), by gender. The average divides by head count of the same gender.')
        + panel('Injury frequency · 2024 · per million hours', c_lt, inf='Method|Cumulative month on month, as supplied. The unit is assumed to be per million hours worked; the 2026 case and hours are in the tracker calculation sheet.')
        + panel('Compliance training', c_gov))
INS['sg'] = pv(f'The 2024 HR and governance sheets give <b>{hc:,.0f} employees</b> ({fem / hc * 100:.1f}% women), <b>{L("SO05", "CY2024"):,.0f} training hours</b> ({L("SO06", "CY2024"):.0f} per employee), a lost-time injury rate of <b>{L("SO08", "CY2024"):.2f}</b> and compliance training at <b>{L("GO01", "CY2024"):.0f}%</b>. Only 2024 was supplied; the 2026 view comes from the client KPI tracker.',
               'The social and governance sheets cover calendar 2024 only. No April–March view is possible until a 2025 sheet is supplied. The 2026 position is in the client KPI tracker above.')

# ------------------------------------------------------------------ scope of work body (needs the social figures above)
exec(open(HERE + '/sow_forms.py', encoding='utf-8').read())
c_stabs = ('<div class="sfw" data-f="Environment"><div class="sw kfs"><span class="swl">Topic</span>'
           + ''.join(f'<button class="pillb{" on" if i == 0 else ""}" data-kf="{k}">{k} · {len(v)}</button>' for i, (k, v) in enumerate(SECS.items())) + '</div>'
           + ''.join(sow_tab(k, v) for k, v in SECS.items()) + '</div>')
c_ktabs = ('<div class="sfw" data-f="Environment"><div class="sw kfs"><span class="swl">Pillar</span>'
           + ''.join(f'<button class="pillb{" on" if i == 0 else ""}" data-kf="{k}">{k} · {len(_kpis_of(k))}</button>' for i, k in enumerate(SECS)) + '</div>'
           + ''.join(kpi_pane(k) for k in SECS) + '</div>')
SOW_INS = (f'<b>33 metrics asked</b> · {SCN["Delivered"]} delivered · {SCN["Data pending"]} data pending · {SCN["Not delivered"]} not delivered' + info(
    f'What the scope of work asks|Delivered: a figure for the whole metric is in the files. Data pending: part or all of the data is still to come from the client, and Snowkap listed the metric as available or part of it is held. Not delivered: nothing in the files and Snowkap never listed it as available.|{", ".join(f"{len(v)} on {k.lower()}" for k, v in SECS.items())}.|{len(SOW_OVER)} metrics Snowkap marked as available have no data in the files ({"; ".join(r["metric"].lower() for r in SOW_OVER)}), and {len(SOW_PART)} more are only partly there.|{len(SOW_SURP)} metrics marked No or left blank are partly or fully held, from the client KPI tracker and the 2024 HR and governance sheets.'))
BM_TOG = ('<div class="bmt" role="group" aria-label="Industry average"><span class="swl">Industry average</span>'
          '<button class="pillb on" data-bmt="off" aria-pressed="true">Off</button><button class="pillb" data-bmt="in" aria-pressed="false">India peers</button><button class="pillb" data-bmt="gl" aria-pressed="false">Global truck makers</button>'
          + info('Industry average · how it is built|The average is the simple mean of the companies shown, not a sector statistic: India peers are Tata Motors, Ashok Leyland, Mahindra, Eicher, Bajaj and TVS where they publish the measure; global truck makers are Daimler Truck, Traton, Volvo, Scania and Iveco. Each reports its own year (FY2024-25, FY2025-26 or 2025) and boundary.|Daimler Truck and Traton include engine, axle and bus plants that DICV does not run at Oragadam, and Indian peers build wider vehicle mixes, so read the gap as direction, not rank.|Only measures that a peer publishes appear; a card with no like-for-like peer figure says why. Every figure, its basis and its source link is in Peer comparison.')
          + '<a class="bml" data-jump="#peers">Sources and method</a></div>')
SOW_BODY = ('<div class="grid2">' + panel('Coverage of the 33 metrics', '<div id="sow-cov">' + cov_bar(SWR) + '</div>', True,
                inf=f'Scope of work|The scope of work lists 33 metrics: {", ".join(f"{len(v)} on {k.lower()}" for k, v in SECS.items())}. {len(SOW_OVER)} metrics Snowkap marked as available have no data in the files ({"; ".join(r["metric"].lower() for r in SOW_OVER)}), and {len(SOW_PART)} more are only partly there. {len(SOW_SURP)} metrics marked No or left blank are partly or fully held.|Coverage rule|Held: a figure is in the ledger or the client tracker for the whole metric. Partly held: some of it is, for example gender but not age, or a rate but not the incident counts. Not held: nothing in the files.')
            + '<div class="wide bmw">' + panel('The metrics asked · each charted by the form that fits its data', BM_TOG + c_stabs, True) + '</div>'
            + '</div>')
KPIT_BODY = BM_TOG + c_ktabs

