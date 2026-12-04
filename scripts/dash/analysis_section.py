# Section 06 analysis: computed insights and a data pulse by family. Executed inside build_dash.py after trend() (shares its names).
import math
import re as _re3
_tag = lambda t: _re3.sub(r'<[^>]+>', '', t).replace('|', ';')


def _ols(xs, ys):
    n = len(xs); mx_ = sum(xs) / n; my_ = sum(ys) / n
    sxx = sum((x - mx_) ** 2 for x in xs); sxy = sum((x - mx_) * (y - my_) for x, y in zip(xs, ys)); syy = sum((y - my_) ** 2 for y in ys)
    b_ = sxy / sxx if sxx else 0; a_ = my_ - b_ * mx_; r_ = sxy / math.sqrt(sxx * syy) if sxx and syy else 0
    return a_, b_, r_


def _pearson(xs, ys):
    return _ols(xs, ys)[2] if len(xs) >= 10 else None


# ------------------------------------------------------------------ insights
_m = [m for m in MONTHS if PRODm.get(m) and m in EN]
_x = [PRODm[m] for m in _m]; _y = [EN[m] for m in _m]
_a, _b, _r = _ols(_x, _y)
_mean_x = sum(_x) / len(_x); _mean_y = sum(_y) / len(_y)
_fixed = _a / _mean_y * 100
_epv_now = _a / _mean_x + _b; _epv_up = _a / (_mean_x * 1.1) + _b
_lo_m, _hi_m = min(EPV, key=EPV.get), max(EPV, key=EPV.get)
_mw = [m for m in WM if PRODm.get(m)]
_rw = _pearson([PRODm[m] for m in _mw], [WHm[m] + WNm[m] for m in _mw])
_rh = _pearson([PRODm[m] for m in _mw], [WHm[m] for m in _mw])

_a25, _a24 = L('GH31', 'CY2025'), L('GH31', 'CY2024'); _loc25 = L('GH30', 'CY2025'); _base, _tgt = CT['baseline_2021_total'], CT['target_2030_total']
_s1s = [('Stationary diesel', sum(v for m, v in s1[0].items() if m[0] == 2025)), ('Propane and process gases', sum(v for m, v in s1[1].items() if m[0] == 2025)),
        ('Refrigerant top-ups', sum(v for m, v in s1[2].items() if m[0] == 2025)), ('Company vehicles', sum(v for m, v in s1[3].items() if m[0] == 2025))]
_s1s.sort(key=lambda x: -x[1]); _s1t = sum(v for _, v in _s1s)
_pw25 = collections.defaultdict(float)
for _src, _d in pwm.items():
    for _k, _v in _d.items():
        if _k[0] == 2025: _pw25[_src] += _v
_pwt = sum(_pw25.values()); _iex = _pw25.get('IEX green power', 0) / _pwt * 100 if _pwt else 0
_ws = lambda d: max(d.items(), key=lambda kv: kv[1]) if d else ('', 0)
_l24, _l25 = _ws(lim24), _ws(lim25)
_over24 = [(k, v) for k, v in lim24.items() if v > 100]; _over25 = [(k, v) for k, v in lim25.items() if v > 100]
_nm = lambda s: s.replace('-', ' ', 1) if s[:1].isdigit() else s
_held24 = L('WS16', 'CY2024', 'Hazardous'); _held25 = L('WS16', 'CY2025', 'Hazardous')
_pil = {p: collections.Counter(d['state'] for d in KP.values() if d['pillar'] == p) for p in PILC}
_wr = L('WA06', 'CY2025'); _wd = L('IN06', 'CY2025')


INS_BY = collections.defaultdict(list)
INS_KPI = {'Energy': 6, 'Climate': 2, 'Power': 1, 'Hazardous': 11, 'Water': 9, 'Waste · where': 11}


def ins_card(eye, big, unit, head, body, so):
    k = next((v for kk, v in INS_KPI.items() if eye.startswith(kk)), None)
    if k:
        tip = f'{_tag(eye)}|{_tag(head)}|{_tag(body)}|So what: {_tag(so)}'
        INS_BY[k].append(f'<div class="kin"><span class="kix">Data says</span><b>{big}<small>{unit}</small></b><span class="kit">{head}</span>{info(tip)}</div>')
    return ''


def ins_fill(html):
    return _re3.sub(r'<!--INS:(\d+)-->', lambda m: ''.join(INS_BY.get(int(m.group(1)), [])), html)




INS6 = [
    ins_card('Energy · what moves with output', f'{_fixed:.0f}', '% base load',
             f'Energy follows output only weakly, so most of it behaves like a fixed base.',
             f'Over {len(_m)} months, a straight-line fit gives a base load of {_a:,.0f} MWh a month plus {_b * 1000:,.0f} kWh per extra vehicle, but it explains little (R² {_r ** 2:.2f}). 2026 months leave out piped natural gas (about 450 MWh a month), which the raw files do not carry. Energy per vehicle ran from {EPV[_lo_m]:,.0f} kWh in {M[_lo_m[1] - 1][:3]} {_lo_m[0]} to {EPV[_hi_m]:,.0f} kWh in {M[_hi_m[1] - 1][:3]} {_hi_m[0]}.',
             f'On this fit a 10% rise in output would cut energy per vehicle by about {(1 - _epv_up / _epv_now) * 100:.0f}% without any efficiency work, so volume swings can hide or fake progress on the intensity KPI.'),
    ins_card('Climate · what is left to cut', f'{_a25 - _tgt:,.0f}', 't to go',
             f'Scope 2 is already zero on the market basis, so the remaining {_a25:,.0f} t is all Scope 1.',
             f'{_s1s[0][0]} is {_s1s[0][1] / _s1t * 100:.0f}% of Scope 1 and {_s1s[1][0].lower()} {_s1s[1][1] / _s1t * 100:.0f}%. Scope 1+2 is {(1 - _a25 / _base) * 100:.1f}% below the 2021 baseline against a 42% goal for 2030. On the location basis the same year would be {_loc25:,.0f} t, {_loc25 / _a25:.1f} times higher.',
             f'The last {(_a25 - _tgt) / _a25 * 100:.0f}% has to come from fuels. 2026 Scope 1 is understated: piped natural gas, about 0.3 kt a year to date in the client’s sheet, is not in the raw files. The power result depends on the green supply continuing: without it the footprint is {_loc25 / _a25:.1f} times larger.'),
    ins_card('Power · supply concentration', f'{_pw25.get("Solar (third party)", 0) / _pwt * 100:.0f}', '% third-party solar',
             f'Over half of 2025 electricity came from third-party solar.',
             f'IEX green power supplied {_iex:.0f}%, third-party wind {_pw25.get("Wind (third party)", 0) / _pwt * 100:.0f}%, DICV on-site solar {_pw25.get("On-site solar (DICV)", 0) / _pwt * 100:.0f}% and on-site third-party solar {_pw25.get("OPEX solar on site (third party)", 0) / _pwt * 100:.0f}%. TNEB grid power ended in 2024. Renewables were {L("EN31", "CY2025"):.0f}% of total energy in 2025, up from {L("EN31", "CY2024"):.0f}% in 2024.',
             'The zero Scope 2 result rests on these supply contracts continuing. Solar output also fell 17% on the same months of 2025, so the mix needs watching.'),
    ins_card('Waste · does it follow production?', f'{_rw:.2f}', 'r with output',
             ('Waste does not follow output, so waste per vehicle swings with production.' if abs(_rw) < .4 else 'Waste follows output closely.'),
             f'Monthly waste against vehicles built over {len(_mw)} months gives r = {_rw:.2f} ({"hazardous alone" if True else ""} {_rh:.2f}). Waste per vehicle spans {min(WPV.values()):,.0f} to {max(WPV.values()):,.0f} kg.',
             'A per-vehicle waste target would reward low-volume months. Tonnes by stream are the better control.' if abs(_rw) < .4 else 'Per-vehicle waste is a fair measure of efficiency here.'),
    ins_card('Hazardous waste · closest to its limit', f'{_l25[1]:.0f}', '% of limit',
             f'{_nm(_l25[0])} runs closest to its statutory limit in 2025.',
             (f'In 2024 {len(_over24)} stream{"s" if len(_over24) != 1 else ""} went over ({"; ".join(f"{_nm(k)} at {v:.0f}%" for k, v in _over24)}); in 2025 {"none did" if not _over25 else f"{len(_over25)} did"}. ' if _over24 or _over25 else '') +
             f'{_held24 + _held25:,.0f} t of hazardous waste generated since 2024 has no disposal record yet.',
             'Watch the streams above 70% of their limit before volumes rise, and confirm the disposal of the stock still on site.'),
    ins_card('Water · reliance and reuse', f'{_wr:.0f}', '% reused',
             f'Treated water reuse covers {_wr:.0f}% of water used on site.',
             f'Withdrawal per vehicle was {_wd:.1f} m³ in 2025 on the raw files. The tracker reports a lower 2026 figure against its 9.9 m³ target because it counts a different water total; that definition needs confirming. Reuse records start in January 2025.',
             'Reuse is the lever on withdrawal. The use file has no process-water line, so the split by end use is not yet reliable.'),
    ins_card('Pillars · where the gap is', f'{_pil["Social"]["Not achieved"]}/6', 'social behind',
             f'The shortfall is in people, not in the environment pillar.',
             f'Environment: {_pil["Environment"]["Achieved"]} of 12 KPIs on target. Social: {_pil["Social"]["Not achieved"]} of 6 behind. Governance: {_pil["Governance"]["Achieved"]} of 5 on target and {_pil["Governance"]["Not achieved"]} behind.',
             'Gender shares, injury rate and training hours are where the 2026 targets are being missed.'),
]
INS6_HTML = ''

_ytd = lambda ser, valid: None


def _chg(ser, months):
    ly = max(m[0] for m in months); cm = [m for m in months if m[0] == ly]; pm = [(ly - 1, m[1]) for m in cm]
    if not all(p in ser for p in pm): return None
    c_ = sum(ser.get(m, 0) for m in cm); p_ = sum(ser.get(m, 0) for m in pm)
    return (c_ - p_) / p_ * 100 if p_ else None


_cv = _chg(PRODm, [m for m in MONTHS if PRODm.get(m)]); _ce = _chg(EN, [m for m in MONTHS if m in EN]); _cw = _chg(dict(WWm), [m for m in MONTHSF if WWm.get(m)])
_chz = _chg(dict(WHm), [m for m in MONTHSF if WHm.get(m)]); _cnh = _chg(dict(WNm), [m for m in MONTHSF if WNm.get(m)])
_cv_m = max(m for m in MONTHS if PRODm.get(m))
INS6 += [
    ins_card('Waste · where it goes', f'{L("WS09", "CY2025"):.0f}', '% diverted',
             f'Every tonne disposed in 2025 was reused, recycled or co-processed.',
             f'{L("WS14", "CY2025"):,.0f} t was disposed in 2025 and none went to landfill or incineration, against {GW["divert"]:.1f}% diverted for Daimler Truck. Disposal location, mode and distance are blank in every record.',
             'Diversion is a strength to report. Scope 3.5 cannot be calculated until the haul distances are filled in.'),
    ins_card('Decoupling · resources against output', f'{_cv:+.0f}%' if _cv is not None else '–', 'vehicles built',
             'Water is falling while output rises; waste is rising faster than output.',
             f'Year to date against the same months of the year before, vehicles built are {_cv:+.0f}%. Energy is {_ce:+.0f}%, water withdrawn {_cw:+.0f}%, hazardous waste {_chz:+.0f}% and non-hazardous waste {_cnh:+.0f}%.' if None not in (_cv, _ce, _cw, _chz, _cnh) else 'Not enough matching months.',
             'The two waste streams are the ones moving the wrong way; water is the clearest decoupling.'),
]
INS6_HTML = '<div class="igrid">' + ''.join(INS6) + '</div>'


# ------------------------------------------------------------------ data pulse by family
PK = {'Grid electricity': 1, 'Purchased renewable power': 1, 'On-site solar': 1, 'Stationary fuels': 2, 'Auxiliary fuels': 2, 'Vehicle fuels': 2, 'Refrigerant top-ups': 2,
      'Road deliveries': 3, 'Rail deliveries': 3, 'Hazardous waste': 11, 'Water withdrawn': 9, 'Water used': 9}
PL = [('Vehicles built', None)] + [(nm, PK.get(nm)) for nm, _, _ in FAMS_ALL if nm != 'Vehicles built']


def _win(ser, valid, lm, back):
    i1 = MONTHSF.index(lm) - back
    out_ = []
    for i in range(i1 - 11, i1 + 1):
        out_.append(ser.get(MONTHSF[i]) if 0 <= i and MONTHSF[i] in valid else None)
    return out_


def spark(cur, prv, W=250, h=40):
    vals = [v for v in cur + prv if v is not None]
    if not vals: return ''
    mx_ = max(vals) or 1; pl, pr, pt = 4, 44, 4; X = lambda i: pl + (W - pl - pr) * i / 11; Y = lambda v: pt + h - v / mx_ * h; b = ''
    def path(arr, col, w):
        segs = []; curr = []
        for i, v in enumerate(arr):
            if v is None:
                if curr: segs.append(curr); curr = []
            else: curr.append((i, v))
        if curr: segs.append(curr)
        o = ''
        for sg in segs:
            if len(sg) > 1: o += f'<path d="M' + ' L'.join(f'{X(i):.1f},{Y(v):.1f}' for i, v in sg) + f'" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'
            else: o += f'<circle cx="{X(sg[0][0]):.1f}" cy="{Y(sg[0][1]):.1f}" r="2.5" fill="{col}"/>'
        return o
    b += f'<line x1="{pl}" x2="{W - pr}" y1="{pt + h}" y2="{pt + h}" stroke="#D6D6D6"/>' + path(prv, '#C9C9C9', 1.6) + path(cur, SIG, 2.2)
    lv = [(i, v) for i, v in enumerate(cur) if v is not None]
    if lv: b += f'<circle cx="{X(lv[-1][0]):.1f}" cy="{Y(lv[-1][1]):.1f}" r="3.5" fill="{SIG}" stroke="#fff" stroke-width="1.2"/>'
    return svg(W, pt + h + 6, b, 'Last 12 months (orange) against the 12 before (grey)')


def pulse_row(nm, kpi):
    ser, unit = SR_FAM[nm]; valid = {m for m in MONTHSF if AVX[nm][m]}
    if not valid: return ''
    lm = max(valid); ly = lm[0]
    nz = [m for m in valid if ser.get(m, 0) > 0]
    cm = [m for m in MONTHSF if m[0] == ly and m <= lm and m in valid]; pm = [(ly - 1, m[1]) for m in cm]
    ok = cm and all(p in valid for p in pm)
    c_ = sum(ser.get(m, 0) for m in cm); p_ = sum(ser.get(m, 0) for m in pm) if ok else None
    chg = f'{(c_ - p_) / p_ * 100:+.0f}% <span class="small">{M[cm[0][1] - 1][:3]}–{M[cm[-1][1] - 1][:3]} {ly} on {ly - 1}</span>' if ok and p_ else '<span class="small">no same months last year</span>'
    if nm in ('Auxiliary fuels', 'Stationary fuels') and ly == 2026: chg += '<div class="small">Piped natural gas started in 2026 and is not in the raw files, so this fall is a fuel switch.</div>'
    both = [m for m in valid if PRODm.get(m) and m in ser]
    r_ = _pearson([PRODm[m] for m in both], [ser[m] for m in both]) if nm != 'Vehicles built' else None
    link = '' if r_ is None else ('Moves with output' if r_ >= .6 else 'Partly with output' if r_ >= .3 else 'Independent of output' if r_ > -.3 else 'Falls as output rises')
    lk = f'{link} <span class="small">r {r_:.2f}</span>' if r_ is not None else '<span class="small">context</span>'
    if kpi and kpi in KP:
        d = KP[kpi]; kc = SCOL[d['state']] if d['state'] != 'No target' else C_NT
        kc_ = f'<a data-jump="kpi:{kpi}" class="pk">KPI {kpi}</a> <span class="pill" style="background:{kc};border-color:{kc};color:{ON(kc)}">{d["state"]}</span>'
    else: kc_ = '<span class="small">none</span>'
    last = f'{ser.get(lm, 0):,.0f} <span class="small">{unit} · {M[lm[1] - 1][:3]} {lm[0]}</span>' if nz else '<span class="small">none in the last 12 months</span>'
    return f'<tr><td><b>{E(nm)}</b></td><td>{last}</td><td>{chg}</td><td>{lk}</td><td>{kc_}</td></tr>'


PULSE_HTML = ('<div class="tw"><table class="st"><thead><tr><th>Data family</th><th>Latest month</th><th>Year to date, on the same months last year</th><th>Link to output</th><th>KPI it feeds</th></tr></thead><tbody>'
              + ''.join(pulse_row(nm, k) for nm, k in PL) + '</tbody></table></div>')
