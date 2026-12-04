# Section 01 tiles: seven numbers, the explanation in an info icon, each tile jumps to its figure. Executed inside build_dash.py after kpi_patch.py.
import re as _re2
_tag = lambda s: _re2.sub(r'<[^>]+>', '', s)


def _kt(label, val, unit, tip, jump, chip=''):
    d = f'<span class="d">{chip}</span>' if chip else ''
    return (f'<div class="kt" tabindex="0" role="link" data-jump="{jump}" aria-label="{E(label)}: {E(val)} {E(unit)}. Opens the figure."><div class="l"><span>{label}</span>{info(tip)}</div>'
            f'<div class="v">{val}<small>{unit}</small></div>{d}</div>')


def _chg(a, b, plabel, pts=False):
    if a is None or b is None: return ''
    if pts:
        dd = a - b; return f'{"▲" if dd >= 0 else "▼"} {abs(dd):.0f} pts vs {plabel}'
    p = pct(a, b); return '' if p is None else f'{"▲" if p >= 0 else "▼"} {abs(p):.0f}% vs {plabel}'


def _dlt(m, P, f=None):
    a, b = L(m, P[1]), L(m, P[0]); return a, b


def _headline(P, pl):
    c, p = P[1], P[0]
    g = lambda m, q: L(m, q)
    s12, s12p = g('GH30', c), g('GH30', p)
    t1 = _kt('Scope 1+2 · location-based', f'{s12:,.0f}', 'tCO₂e',
             f'Scope 1+2 emissions|Scope 1 is {g("GH01", c):,.0f} t ({'down' if g("GH01", c) < g("GH01", p) else 'up'} {abs(pct(g("GH01", c), g("GH01", p))):.0f}% on {pl}) and Scope 2 location-based is {g("GH10", c):,.0f} t.|Market-based Scope 2 is {g("GH11", c):,.0f} t because all purchased power is claimed as renewable; with no certificates on file the location-based figure is the one an assurer can test. Scope 1+2 market-based is {g("GH31", c):,.0f} t.|Period {c}. Click to open the Scope 1+2 chart.', 'sow:1', _chg(s12, s12p, pl))
    e, ep = g('EN30', c), g('EN30', p)
    fo, fop = g('EN13', c), g('EN13', p); rn, rnp = g('EN22', c), g('EN22', p)
    t2 = _kt('Total energy', f'{e:,.0f}', 'MWh',
             f'Total energy|Fossil fuel burn moved {fo - fop:+,.0f} MWh ({pct(fo, fop):+.0f}%) and renewable energy {rn - rnp:+,.0f} MWh ({pct(rn, rnp):+.0f}%).|Fuels are {g("EN33", c):.0f}% of energy but drive the market-based footprint, since purchased power is claimed as renewable.|Period {c}. Click to open the energy charts.', 'mt:en', _chg(e, ep, pl))
    r, rp = g('EN31', c), g('EN31', p)
    t3 = _kt('Renewable share of energy', f'{r:.0f}', '%',
             f'Renewable share|It rose because fossil energy fell ({fop:,.0f} to {fo:,.0f} MWh) while renewable energy held near {rn:,.0f} MWh.|Electricity alone is {g("EN32", c):.0f}% renewable; the remaining gap is fuel, which a power contract cannot change.|Period {c}. Click to open the renewable energy chart.', 'sow:5', _chg(r, rp, pl, True))
    w, wp = g('WS05', c), g('WS05', p)
    t4 = _kt('Waste generated', f'{w:,.0f}', 't',
             f'Waste generated|Hazardous {g("WS02", c):,.0f} t and non-hazardous {g("WS03", c):,.0f} t. Per vehicle built that is {g("IN04", c):,.0f} kg.|Every stream has a reuse, recycling or recovery route on record, so the diverted share is {g("WS09", c):.0f}%.|Period {c}. Click to open the waste charts.', 'mt:ws', _chg(w, wp, pl))
    return t1 + t2 + t3 + t4


_stat = (_kt('ESG KPIs on target', f'{KCNT["Achieved"]}', f'of {len(KP)}',
             f'ESG KPIs on target|Daimler’s own tracker, updated to {M[LASTM - 1]} 2026.|{KCNT["Achieved"]} achieved, {KCNT["Not achieved"]} not achieved, {KCNT["No target"]} report a value with no target, {KCNT["No data"]} have no value yet.|Click to see which KPIs are behind.', '#kpi-stand')
         + _kt('Scope-of-work metrics delivered', f'{SCN["Delivered"]}', 'of 33',
               f'Scope-of-work metrics delivered|{SCN["Delivered"]} delivered with the data held, {SCN["Data pending"]} waiting on data from the client, {SCN["Not delivered"]} not delivered (nothing in the files, never listed as available).|{len(SOW_OVER)} metrics marked available by Snowkap have no data: ' + ', '.join(r['metric'].lower() for r in SOW_OVER) + '.|Click to see all 33.', '#sow-cov')
         + _kt('ESRS datapoints with a number', f'{num}', 'of 359',
               f'ESRS datapoints with a number|{ev} more have written evidence or a raw input held; {none} have no DICV data.|Most are policies, targets and narrative that no meter fills: {_top} hold the most empty ones.|Click to open the ESRS view.', '#overview-c'))
kpis_html = ('<div class="kts st">' + _stat + '</div><div class="kph">Headline numbers · change on the year before</div>'
             + f'<div class="kts" data-v="cy">{_headline(CP, "CY2024")}</div><div class="kts" data-v="fy">{_headline(FP, "FY 2024-25")}</div>')
