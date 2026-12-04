# A chart form for every scope-of-work metric, chosen to fit its data. Executed inside client_section.py (shares its names).
#   yoy      same months, year on year (lines, one per year)
#   mix      share of the whole by month (100% stacked columns)
#   glide    baseline to the long-run goal
#   snap     snapshot bars with a target tick where the tracker has one
#   kpi      charted as a client KPI above; the card only points to it
#   gap      what the files do not hold yet
FW, FH = 340, 96
YC = {0: '#D0D0D0', 1: '#8B8B8B', 2: SIG}


def _clean(d):
    return {k: v for k, v in dict(d).items() if v is not None}


def _fv(v, unit=''):
    a = abs(v)
    s = f'{v:,.0f}' if a >= 100 else f'{v:,.1f}' if a >= 10 else f'{v:,.2f}'
    return (s + (' ' + unit if unit else '')).strip()


def _ser():
    """Monthly series keyed by (year, month)."""
    s = {}
    s['stat'] = _clean(s1[0]); s['aux'] = _clean(s1[1]); s['fug'] = _clean(s1[2])
    for src in ('On-site solar (DICV)', 'TNEB green (premium)', 'IEX green power', 'Wind (third party)', 'Solar (third party)', 'Co-gen (third party)', 'TNEB grid'):
        s[src] = _clean(pwm[src])
    s['ww'] = _clean(WWm); s['wh'] = _clean(WHm); s['wn'] = _clean(WNm)
    return s


SER = _ser()
FDIR = {2: 'lower', 3: 'lower', 4: 'lower', 6: 'higher', 8: 'higher', 9: 'higher', 19: 'lower', 21: 'lower', 22: 'lower'}


def yoy_verdict(ser, unit, direction):
    ys = sorted({y for y, _ in ser}); ly = ys[-1]; py = ly - 1
    cm = sorted(m for (y, m), v in ser.items() if y == ly)
    if not cm: return 'info', 'No months reported.'
    cur = sum(ser[(ly, m)] for m in cm); prev = sum(ser.get((py, m), 0) for m in cm)
    mn = lambda m: M[m - 1][:3]; per = mn(cm[0]) if cm[0] == cm[-1] else f'{mn(cm[0])} to {mn(cm[-1])}'
    if not any((py, m) in ser for m in cm): return 'info', f'{per} {ly}: {_fv(cur, unit)}. No records for the same months of {py} to compare.'
    if prev == 0 and cur == 0: return 'flat', f'Nothing recorded in {per} of {ly} or {py}.'
    if prev == 0: return 'info', f'{per} {ly}: {_fv(cur, unit)}, against none in the same months of {py}.'
    pc = (cur - prev) / prev * 100
    if abs(pc) < 2: return 'flat', f'{per} {ly}: {_fv(cur, unit)}, level with {py} ({_fv(prev, unit)}).'
    good = (pc < 0) if direction == 'lower' else (pc > 0)
    return ('better' if good else 'worse'), f'{per} {ly}: {_fv(cur, unit)}, {abs(pc):.0f}% {"below" if pc < 0 else "above"} the same months of {py} ({_fv(prev, unit)}).'


def yoy_chart(ser, unit, W=FW, h=FH):
    pl, pr, pt = 40, 44, 12; ys = sorted({y for y, _ in ser})[-3:]
    X = lambda m: pl + (W - pl - pr) * (m - 1) / 11
    mx = max(v for (y, m), v in ser.items() if y in ys) * 1.1 or 1; top, ticks = nice(mx); Y = lambda v: pt + h - v / top * h; b = ''
    for t in ticks: b += f'<line x1="{pl}" x2="{W-pr}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="#B7B7B7" stroke-width="{1 if t == 0 else .5}" stroke-dasharray="{"" if t == 0 else "2 4"}"/>' + T(pl - 5, Y(t) + 3.5, (f'{t:,.0f}' if t >= 1000 else f'{t:,.4g}'), 'end', 'num mut')
    for k, y in enumerate(ys):
        col = YC[k + (3 - len(ys))]; pts = [(m, ser[(y, m)]) for m in range(1, 13) if (y, m) in ser]
        if not pts: continue
        if len(pts) > 1: b += f'<path class="b" data-s="{k}" d="M' + ' L'.join(f'{X(m):.1f},{Y(v):.1f}' for m, v in pts) + f'" fill="none" stroke="{col}" stroke-width="{2.4 if y == ys[-1] else 1.6}" stroke-linejoin="round"/>'
        for m, v in pts: b += f'<circle class="b" data-s="{k}" cx="{X(m):.1f}" cy="{Y(v):.1f}" r="{3.6 if y == ys[-1] else 2.4}" fill="{col}" stroke="#fff" stroke-width="1" data-tip="{M[m-1]} {y}|{_fv(v, unit)}"/>'
        b += T(X(pts[-1][0]) + 8, Y(pts[-1][1]) + 3.5, str(y), 'start', 'num', f'style="fill:{col if y == ys[-1] else "#6B6B6B"};font-weight:{700 if y == ys[-1] else 400}"')
    for m in range(1, 13): b += T(X(m), pt + h + 15, M[m - 1][0], 'middle', 'num mut')
    return svg(W, pt + h + 22, b, f'Monthly values, one line per year, {unit}')


def mix_chart(parts, months, W=FW, h=FH, minshare=0):
    """parts: [(name, colour, {month: value})]. 100% stacked columns."""
    pl, pr, pt = 30, 6, 6; n = len(months); bw = (W - pl - pr) / n; b = ''
    for t in (0, 50, 100): b += f'<line x1="{pl}" x2="{W-pr}" y1="{pt + h - t / 100 * h:.1f}" y2="{pt + h - t / 100 * h:.1f}" stroke="#B7B7B7" stroke-width="{1 if t == 0 else .5}" stroke-dasharray="{"" if t == 0 else "2 4"}"/>' + T(pl - 4, pt + h - t / 100 * h + 3.5, f'{t}%', 'end', 'num mut')
    for i, m in enumerate(months):
        tot = sum(d.get(m, 0) for _, _, d in parts); y = pt + h
        if tot <= 0: continue
        for si, (nm, col, d) in enumerate(parts):
            v = d.get(m, 0); hh = v / tot * h
            if hh > .3: b += f'<rect class="b" data-s="{si}" x="{pl + bw * i + .6:.1f}" y="{y - hh:.1f}" width="{max(bw - 1.2, 1):.1f}" height="{hh:.1f}" fill="{col}" data-tip="{M[m[1]-1][:3]} {m[0]}|{E(nm)}|{v / tot * 100:.0f}% of the month|{_fv(v)}"/>'
            y -= hh
    last = None
    for i, m in enumerate(months):
        if m[1] in (1, 7) or i == 0: b += T(pl + bw * i, pt + h + 14, f'{M[m[1]-1][:3]} {str(m[0])[2:]}', 'start', 'num mut')
    return svg(W, pt + h + 22, b, 'Share of each source by month')


def snap_bars(rows, W=FW, lw=150, unit='', tick=None):
    """rows: [(label, value, colour, target or None)]; value and target in the same unit."""
    mx = max([v for _, v, _, _ in rows] + [t for *_, t in rows if t] + [1]) * 1.15; sc = (W - lw - 62) / mx; y = 4; b = ''
    for lab, v, col, t in rows:
        b += T(lw - 8, y + 12, lab if len(lab) <= 24 else lab[:23] + '…', 'end', 'lab') + f'<rect class="b bx" data-s="0" x="{lw}" y="{y}" width="{max(v * sc, 1.5):.1f}" height="14" rx="2" fill="{col}" data-tip="{E(lab)}|{_fv(v, unit)}' + (f'|Target {_fv(t, unit)}' if t else '') + '"/>' + T(lw + max(v, t or 0) * sc + 8, y + 12, _fv(v, unit), 'start', 'num')
        if t: b += f'<line x1="{lw + t * sc:.1f}" x2="{lw + t * sc:.1f}" y1="{y - 3}" y2="{y + 17}" stroke="{INK}" stroke-width="1.8" stroke-dasharray="3 2"/>'
        y += 26
    return svg(W, y + 2, b, 'Snapshot bars with the target as a dashed tick')


def glide_chart(W=FW, h=FH):
    base, tgt = CT['baseline_2021_total'], CT['target_2030_total']
    a24, a25 = L('GH31', 'CY2024'), L('GH31', 'CY2025')
    pl, pr, pt = 44, 70, 12; X = lambda y_: pl + (W - pl - pr) * (y_ - 2021) / 9
    top, ticks = nice(base * 1.08); Y = lambda v: pt + h - v / top * h; b = ''
    for t in ticks: b += f'<line x1="{pl}" x2="{W-pr}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="#B7B7B7" stroke-width="{1 if t == 0 else .5}" stroke-dasharray="{"" if t == 0 else "2 4"}"/>' + T(pl - 5, Y(t) + 3.5, f'{t:,.0f}', 'end', 'num mut')
    gl = lambda y_: base + (tgt - base) * (y_ - 2021) / 9
    b += f'<path d="M{X(2021):.1f},{Y(base):.1f} L{X(2024):.1f},{Y(a24):.1f} L{X(2025):.1f},{Y(a25):.1f} L{X(2025):.1f},{Y(gl(2025)):.1f} L{X(2024):.1f},{Y(gl(2024)):.1f}Z" fill="{C_OK}" fill-opacity=".14"/>'
    b += f'<path d="M{X(2021):.1f},{Y(base):.1f} L{X(2030):.1f},{Y(tgt):.1f}" fill="none" stroke="{INK}" stroke-width="1.6" stroke-dasharray="5 4"/>'
    b += f'<path class="b" data-s="0" d="M{X(2021):.1f},{Y(base):.1f} L{X(2024):.1f},{Y(a24):.1f} L{X(2025):.1f},{Y(a25):.1f}" fill="none" stroke="#6B6B6B" stroke-width="1.6"/>'
    for yr, v, col, lab in ((2021, base, '#B7B7B7', 'Baseline'), (2024, a24, C_OK, ''), (2025, a25, C_OK, 'Actual')):
        b += f'<circle class="b" data-s="0" cx="{X(yr):.1f}" cy="{Y(v):.1f}" r="4.5" fill="{col}" stroke="#fff" stroke-width="1.5" data-tip="{yr}|{v:,.0f} tCO₂e Scope 1+2 market-based"/>'
    b += f'<circle cx="{X(2030):.1f}" cy="{Y(tgt):.1f}" r="4.5" fill="#fff" stroke="{INK}" stroke-width="1.6" data-tip="2030 target|{tgt:,.0f} tCO₂e (42% below 2021)"/>'
    b += T(X(2025) + 9, Y(a25) + 3.5, f'2025 · {a25:,.0f}', 'start', 'num', 'style="font-weight:700"') + T(X(2030) + 9, Y(tgt) + 3.5, f'2030 · {tgt:,.0f}', 'start', 'num mut') + T(X(2021) + 8, Y(base) - 6, f'2021 · {base:,.0f}', 'start', 'num mut')
    for yr in (2021, 2024, 2025, 2030): b += T(X(yr), pt + h + 15, str(yr), 'middle', 'num mut')
    return svg(W, pt + h + 22, b, 'Scope 1 and 2 market-based emissions from the 2021 baseline to the 2030 target')


def glide_verdict():
    base, tgt, a25 = CT['baseline_2021_total'], CT['target_2030_total'], L('GH31', 'CY2025')
    path25 = base + (tgt - base) * 4 / 9
    return 'better', (f'{(1 - a25 / base) * 100:.1f}% below the 2021 baseline against a 42% goal for 2030. {a25:,.0f} t in 2025 is {path25 - a25:,.0f} t under the straight-line path ({path25:,.0f} t) and {a25 - tgt:,.0f} t above the 2030 target of {tgt:,.0f} t.')


def _share(parts, focus, months):
    num = sum(parts[focus][2].get(m, 0) for m in months); den = sum(sum(p[2].get(m, 0) for p in parts) for m in months)
    return num / den * 100 if den else None


def mix_verdict(parts, focus, label, months):
    """Share of one part, this year to date against the same months a year earlier."""
    ly = months[-1][0]; cm = [m for m in months if m[0] == ly]; pm = [(ly - 1, m[1]) for m in cm]
    cur = _share(parts, focus, cm); prev = _share(parts, focus, pm) if all(any(p[2].get(k) for p in parts) for k in pm) else None
    mn = lambda m: M[m - 1][:3]; per = f'{mn(cm[0][1])} to {mn(cm[-1][1])}' if len(cm) > 1 else mn(cm[0][1])
    if cur is None: return 'info', 'No records.'
    if prev is None: return 'info', f'{label} was {cur:.0f}% in {per} {ly}. No records for the same months of {ly - 1}.'
    d = cur - prev
    return ('flat' if abs(d) < 1 else 'info'), f'{label} was {cur:.0f}% in {per} {ly}, against {prev:.0f}% in the same months of {ly - 1} ({d:+.0f} pts).'


def _mixspec(n):
    pw_ = lambda nm: pwm[nm]
    if n == 5:
        parts = [(t, c, dict(pw_(t))) for t, c in PSRC]; months = [m for m in PWK if m >= (2024, 1)]
        return parts, months, 'TNEB grid'
    if n == 7:
        P3 = [('Wind (third party)', NAVY), ('Solar (third party)', AMB), ('Co-gen (third party)', SKY)]
        parts = [(t, c, dict(pw_(t))) for t, c in P3]; months = [m for m in PWK if m >= (2024, 1) and sum(d.get(m, 0) for _, _, d in parts) > 0]
        return parts, months, 'Wind (third party)'
    if n == 13:
        parts = [(nm, col, {m: dsp_m[nm][m] for m in GDM}) for nm, col in DM]; return parts, GDM, 'Recycled'
    if n == 16:
        rd_, rl_ = dict(AVVX['Road deliveries']), dict(AVVX['Rail deliveries']); ms = sorted(m for m in rd_ if rd_[m] or rl_.get(m))
        return [('Road', SIG, rd_), ('Rail', NAVY, rl_)], ms, 'Road'
    if n == 20:
        ru = {m: sum(ser.get(m, 0) for ser in BD['reuse'][2].values()) for m in WUm}
        rest = {m: max(WUm[m] - ru.get(m, 0), 0) for m in WUm}; ms = sorted(m for m in WUm if WUm[m] > 0)
        return [('Reused treated water', MINT7, ru), ('Other water used', '#D6D6D6', rest)], ms, 'Reused treated water'
    return None


MIXTXT = {5: 'Grid share of electricity', 7: 'Wind share of third-party power', 13: 'Recycled share of waste disposed', 16: 'Road share of delivery emissions', 20: 'Reused share of water used'}


def snap_spec(n):
    if n == 26:
        rows = [('Women, staff 2024', L('SO02', 'CY2024'), '#B7B7B7', None), ('Women, staff 2026', (KP[14]['act'] or 0) * 100, SIG, (KP[14]['tgt'] or 0) * 100),
                ('Women, managers 2024', L('SO03', 'CY2024'), '#B7B7B7', None), ('Women, managers 2026', (KP[13]['act'] or 0) * 100, SIG, (KP[13]['tgt'] or 0) * 100)]
        return snap_bars(rows, unit='%'), 'worse', f'Women are {rows[1][1]:.1f}% of the workforce against a {rows[1][3]:.1f}% target and {rows[3][1]:.1f}% of management against {rows[3][3]:.1f}%. Both are behind. No age bands were supplied.'
    if n == 27:
        hc_ = L('SO01', 'CY2024'); fe_ = float(Lr('SO01', 'CY2024', 'Female')['value']); ma_ = float(Lr('SO01', 'CY2024', 'Male')['value']); rows = [('Male employees', ma_, NAVY, None), ('Female employees', fe_, SIG, None)]
        return snap_bars(rows, unit=''), 'info', f'{hc_:,.0f} employees in India in 2024, {fe_ / hc_ * 100:.1f}% women. Only 2024 was supplied.'
    if n == 28:
        s24_ = sorted([r for r in SFR if r['year'] == '2024'], key=lambda r: int(r['month']))
        ch = lines([('TIFR', SIG, [(i, float(r['tifr_cumulative'])) for i, r in enumerate(s24_)]), ('LTIFR', NAVY, [(i, float(r['ltifr_cumulative'])) for i, r in enumerate(s24_)])], W=FW, h=FH, unit='per million hours', xl=[M[int(r['month']) - 1][0] for r in s24_])
        return ch, 'worse', f'2024 closed at an LTIFR of {float(s24_[-1]["ltifr_cumulative"]):.2f} and a TIFR of {float(s24_[-1]["tifr_cumulative"]):.2f}. In 2026 the rate is {KP[15]["act"]:.2f} against a target of 0. Rates only: no incident counts or hours.'
    if n == 31:
        trv_ = {d: float(Lr('SO05', 'CY2024', d)['value']) for d in ('Technical · female', 'Technical · male', 'Non-technical · female', 'Non-technical · male') if Lr('SO05', 'CY2024', d)}
        rows = [(k, v, SIG if 'female' in k else NAVY, None) for k, v in trv_.items()]
        return snap_bars(rows, unit='h'), 'worse', f'{L("SO05", "CY2024"):,.0f} hours in 2024, {L("SO06", "CY2024"):.0f} per employee. The tracker counts man-days: {KP[16]["act"]:.2f} against {KP[16]["tgt"]:.2f} to {M[KP[16]["rep"] - 1][:3]} 2026, behind.'
    if n == 32:
        rows = [('Trained 2024', L('GO01', 'CY2024'), '#B7B7B7', None), ('Trained 2026 to Aug', KP[18]['act'] * 100, SIG, KP[18]['tgt'] * 100)]
        return snap_bars(rows, unit='%'), 'worse', f'{rows[1][1]:.1f}% to {M[KP[18]["rep"] - 1][:3]} 2026 against a {rows[1][3]:.0f}% target, {rows[1][3] - rows[1][1]:.1f} pts short. Held as mandatory compliance training; the Code of Conduct is not split out.'
    return None


FSPEC = {1: 'glide', 2: ('yoy', 'stat', 'tCO₂e'), 3: ('yoy', 'aux', 'tCO₂e'), 4: ('yoy', 'fug', 'tCO₂e'), 5: 'mix', 6: ('yoy', 'On-site solar (DICV)', 'MWh'), 7: 'mix', 8: ('yoy', 'TNEB green (premium)', 'MWh'),
         9: ('yoy', 'IEX green power', 'MWh'), 13: 'mix', 16: 'mix', 19: ('yoy', 'ww', 'm³'), 20: 'mix', 21: ('yoy', 'wh', 't'), 22: ('yoy', 'wn', 't'), 26: 'snap', 27: 'snap', 28: 'snap', 31: 'snap', 32: 'snap',
         17: 'kpi', 23: 'kpi', 33: 'kpi'}
FTAG = {'yoy': 'Same months, year on year', 'mix': 'Share by month', 'glide': 'Path to the 2030 goal', 'snap': 'Snapshot', 'kpi': 'Charted as a KPI', 'gap': 'Data still needed'}
VCLS = {'better': ('Better', C_OK), 'worse': ('Worse', C_NO), 'flat': ('Level', '#D6D6D6'), 'info': ('Reading', '#E9E9E9')}


BMPH = {n_: f'<!--BM:{k_}-->' for n_, k_ in {1: 'sc12_veh', 5: 'ren', 19: 'water_veh', 21: 'waste_veh,divert', 22: 'waste_veh,divert'}.items()}


def tgt_strip(ks):
    """Target marked on a metric card: the tracker KPI's actual against its year-to-date target (dashed tick), one bar per KPI."""
    out = ''
    for k in ks:
        d = KP.get(k)
        if not d: continue
        col = C_OK if 'Achieved' in d['state'] else (C_NO if 'Not achieved' in d['state'] else C_NT)
        head = f'<div class="tgh"><b>KPI {d["no"]}</b> {E(d["name"])} {kstat_pill(d["state"])}</div>'
        if d['act'] is None: out += head + '<div class="small">Nothing reported in the tracker yet.</div>'
        elif d['tgt'] is None: out += head + f'<div class="small">{E(kfmt(d["unit"], d["act"]))}{"" if d["unit"] == "%" else " " + E(d["unit"])} reported. No target set in the tracker.</div>'
        else:
            u = d['unit']; a_, t_ = d['act'], d['tgt']
            un = '' if u == '%' else ' ' + u
            mx = max(a_, t_, 1e-9) * 1.1 if max(a_, t_) > 0 else 1; X = lambda v: 8 + v / mx * (FW - 16)
            sv = (f'<rect x="8" y="22" width="{FW - 16}" height="12" rx="2" fill="#F0F0F0"/><rect x="8" y="22" width="{max(X(a_) - 8, 1.5):.1f}" height="12" rx="2" fill="{col}"/>'
                  f'<line x1="{X(t_):.1f}" x2="{X(t_):.1f}" y1="14" y2="42" stroke="{INK}" stroke-width="2" stroke-dasharray="3 2"/>'
                  + (T(X(t_) + 4, 10, f'Target {kfmt(u, t_)}{un}', 'end', 'lab') if X(t_) > FW * 0.55 else T(X(t_) - 4, 10, f'Target {kfmt(u, t_)}{un}', 'start', 'lab')) + T(8, 54, f'Actual {kfmt(u, a_)}{un}', 'start', 'lab'))
            out += head + svg(FW, 60, sv, 'Actual against the year-to-date target')
    return f'<div class="tgs">{out}</div>' if out else ''


def metric_card(r):
    n = int(r['sow_no']); spec = FSPEC.get(n, 'gap'); form = spec[0] if isinstance(spec, tuple) else spec
    body = ''; vt = None
    if form == 'yoy':
        ser = SER[spec[1]]; body = yoy_chart(ser, spec[2]); vt = yoy_verdict(ser, spec[2], FDIR[n])
        if n == 4: vt = ('info', vt[1] + ' Top-ups come in lumps, so read it over a full year.')
        if n == 3: vt = ('info', vt[1] + ' Propane was replaced by piped natural gas in 2026, which the raw files do not carry, so this is a fuel switch, not a saving.')
    elif form == 'mix':
        parts, months, focus = _mixspec(n); fi = [p[0] for p in parts].index(focus)
        body = legend([(c, t) for t, c, _ in parts]) + mix_chart(parts, months); vt = mix_verdict(parts, fi, MIXTXT[n], months)
        if n == 5:
            g_ = lambda yr: _share(parts, fi, [m for m in months if m[0] == yr]); gz = [m for m in months if parts[fi][2].get(m, 0) == 0 and m[0] >= 2024]
            vt = ('better', f'Renewable energy was {L("EN31", "CY2025"):.0f}% of total energy in 2025, up from {L("EN31", "CY2024"):.0f}% in 2024. TNEB grid supplied {g_(2024):.0f}% of electricity in 2024 and none in 2025 or 2026.')
    elif form == 'glide': body = glide_chart(); vt = glide_verdict()
    elif form == 'snap':
        body, vc, vtxt = snap_spec(n); vt = (vc, vtxt)
    elif form == 'kpi':
        ks = [int(x) for x in r['client_kpis'].split(';') if x]; ds = [KP[k] for k in ks if k in KP]
        body = tgt_strip(ks)
        vt = ('info', kinf(ds[0]) if ds else 'No KPI.')
    else:
        held = r['values_held'] or 'Nothing in the files supplied.'
        body = (f'<div class="gapc"><div><b>Needs</b>{E(r["data_needed"])}</div><div><b>Held</b>{E(held)}</div><div><b>Missing</b>{E(r["gap"] or r["basis"] or "Everything: no data was supplied.")}</div></div>')
        vt = None
    if form in ('yoy', 'mix'):
        _ks = [int(x) for x in r['client_kpis'].split(';') if x]
        body += tgt_strip(_ks) if any(k in KP for k in _ks) else '<div class="tgs"><div class="small tnone">Target: none set in the KPI tracker for this metric.</div></div>'
    ver = ''
    if vt:
        lab, col = VCLS[vt[0]]; ver = f'<div class="kinf"><span class="pill" style="background:{col};border-color:{col};color:{ON(col)}">{lab}</span><span>{E(vt[1])}</span></div>'
    return (f'<div class="kcard mc" id="sowm-{n}"><div class="kct"><b>{n}</b>{E(r["metric"])}<small>{FTAG[form if form in FTAG else "gap"]} · {r["state"].lower()}</small></div>{body}{ver}{BMPH.get(n, "")}'
            f'<div class="mcf">{cov_pill(r)}</div></div>')


# ------------------------------------------------------------------ status map: all 33 on one screen
MAPC = collections.OrderedDict([('Achieved', C_OK), ('Behind target', C_NO), ('Tracked, no target', C_NT), ('Data held, not a KPI', MINT7), ('Data pending', PEACH), ('No data', '#FFFFFF')])


def tile_state(r):
    ks = [KP[int(x)] for x in r['client_kpis'].split(';') if x and int(x) in KP]
    if ks:
        st = [d['state'] for d in ks]
        if 'Not achieved' in st: return 'Behind target'
        if all(s_ == 'Achieved' for s_ in st): return 'Achieved'
        if 'No target' in st: return 'Tracked, no target'
    if r['coverage'] == 'Held': return 'Data held, not a KPI'
    if r['coverage'] == 'Partly held': return 'Data pending'
    return 'No data'


def tile_map():
    sts = {r['sow_no']: tile_state(r) for r in SWR}; cnt = collections.Counter(sts.values()); o = ''
    for sec, rs in SECS.items():
        o += f'<div class="tmg"><h5>{sec} · {len(rs)}</h5><div class="tms">'
        for r in rs:
            st = sts[r['sow_no']]; c = MAPC[st]; bd = ';border:1.5px dashed #B7B7B7' if st == 'No data' else ''
            o += f'<a href="#sowm-{r["sow_no"]}" class="tm" data-go="{sec}" style="background:{c};color:{ON(c)}{bd}" data-tip="{E(r["sow_no"] + " · " + r["metric"] + "|" + st + "|" + r["coverage"] + " · Snowkap said " + r["snowkap_availability"] + "|Click to open its chart")}">{r["sow_no"]}</a>'
        o += '</div></div>'
    key = '<div class="lg">' + ''.join(f'<span><i style="background:{c};border:1px solid #D6D6D6"></i>{k} · {cnt[k]}</span>' for k, c in MAPC.items()) + '</div>'
    return key + '<div class="tmw">' + o + '</div>'


def forms_for(sec, rs):
    cards = ''.join(metric_card(r) for r in rs)
    return f'<div class="kph" style="margin-top:18px">Every metric asked, charted by the form that fits its data · {len(rs)}</div><div class="kgrid">{cards}</div>'
