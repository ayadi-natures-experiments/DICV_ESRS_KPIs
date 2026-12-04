# Section 05: production, water and waste. Executed inside build_dash.py (shares its names).
GREY = '#8B8B8B'
TEAL = '#2B7A78'
CFG = '/home/claude/work/engine/config/'
routes = csvl(CFG + 'waste_routes.csv')


def nice(mx):
    mx = mx or 1; step = 10 ** math.floor(math.log10(mx))
    for k in (1, 2, 2.5, 5, 10):
        if mx / (step * k) <= 5: break
    st_ = step * k; top = math.ceil(mx / st_) * st_
    return top, [i * st_ for i in range(int(round(top / st_)) + 1)]


def mlabels(months, X, y, b_extra=''):
    o = ''
    for i, (yr, mo) in enumerate(months):
        o += T(X(i), y, M[mo - 1][0], 'middle', 'num mut')
        if mo == 1 or i == 0: o += T(X(i) - 6, y + 13, yr, 'start', 'lab')
    return o


def combo(months, stacks, line, lname, lunit, bunit, W=1100, h1=150, h2=105, line_fmt='{:,.0f}', note_total=True):
    """Stacked monthly bars above, one line below on its own axis (never a shared axis)."""
    pl, pr, pt = 54, 12, 8; n = len(months); bw = (W - pl - pr) / n; X = lambda i: pl + bw * (i + .5)
    tot = [sum(s[2].get(m, 0) for s in stacks) for m in months]; top, ticks = nice(max(tot))
    b = ''
    for t in ticks:
        y = pt + h1 - t / top * h1
        b += f'<line x1="{pl}" x2="{W-pr}" y1="{y:.1f}" y2="{y:.1f}" stroke="#B7B7B7" stroke-width="{1 if t == 0 else .5}" stroke-dasharray="{"" if t == 0 else "2 4"}"/>' + T(pl - 6, y + 3.5, f'{t:,.0f}', 'end', 'num mut')
    for i, m in enumerate(months):
        y = pt + h1
        for si, (nm, col, d) in enumerate(stacks):
            v = d.get(m, 0); hh = v / top * h1
            if hh > .4:
                b += f'<rect class="b by" data-s="{si}" data-tip="{M[m[1]-1][:3]} {m[0]}|{E(nm)}|{v:,.0f} {bunit}' + (f'|Total {tot[i]:,.0f}' if note_total and len(stacks) > 1 else '') + f'" x="{X(i)-bw/2+1.5:.1f}" y="{y-hh:.1f}" width="{bw-3:.1f}" height="{max(hh-1,.6):.1f}" fill="{col}"/>'
            y -= hh
        if m[1] == 1: b += f'<line x1="{X(i)-bw/2:.1f}" x2="{X(i)-bw/2:.1f}" y1="{pt}" y2="{pt+h1+h2+34}" stroke="#D6D6D6" stroke-width=".7" stroke-dasharray="2 3"/>'
    y0 = pt + h1 + 26; vals = [(i, line.get(m)) for i, m in enumerate(months) if line.get(m) is not None]
    lt, lticks = nice(max([v for _, v in vals] or [1]) * 1.05); LY = lambda v: y0 + h2 - v / lt * h2
    b += T(pl, y0 - 8, lname.upper() + ' · ' + lunit, 'start', 'num mut')
    for t in lticks:
        b += f'<line x1="{pl}" x2="{W-pr}" y1="{LY(t):.1f}" y2="{LY(t):.1f}" stroke="#B7B7B7" stroke-width="{1 if t == 0 else .5}" stroke-dasharray="{"" if t == 0 else "2 4"}"/>' + T(pl - 6, LY(t) + 3.5, f'{t:,.4g}', 'end', 'num mut')
    if vals:
        b += f'<path d="M' + ' L'.join(f'{X(i):.1f},{LY(v):.1f}' for i, v in vals) + f'" fill="none" stroke="{SIG}" stroke-width="2" stroke-linejoin="round"/>'
        for i, v in vals:
            m = months[i]; b += f'<circle cx="{X(i):.1f}" cy="{LY(v):.1f}" r="4" fill="{SIG}" stroke="#fff" stroke-width="1.5" data-tip="{M[m[1]-1][:3]} {m[0]}|{E(lname)}|{line_fmt.format(v)} {E(lunit)}|{tot[i]:,.0f} {bunit} in the bars above"/>'
    b += mlabels(months, X, y0 + h2 + 14)
    return svg(W, y0 + h2 + 32, b, f'Monthly {bunit} above and {lname} below')


def overlay(months, stacks, bunit, line, lname, lunit, W=1100, h=185, line_fmt='{:,.0f}', note=''):
    """Monthly (stacked) bars with a trend line drawn over them. Left axis is the bars, right axis is the line (both labelled)."""
    pl, pr, pt = 54, 62, 14; n = len(months); bw = (W - pl - pr) / n; X = lambda i: pl + bw * (i + .5)
    tot = [sum(st[2].get(m, 0) for st in stacks) for m in months]
    top, ticks = nice(max(tot)); vals = [(i, line.get(m)) for i, m in enumerate(months) if line.get(m) is not None]
    lt, lticks = nice(max([v for _, v in vals] or [1]) * 1.05); BY = lambda v: pt + h - v / top * h; LY = lambda v: pt + h - v / lt * h; bb = ''
    for t in ticks:
        bb += f'<line x1="{pl}" x2="{W-pr}" y1="{BY(t):.1f}" y2="{BY(t):.1f}" stroke="#B7B7B7" stroke-width="{1 if t == 0 else .5}" stroke-dasharray="{"" if t == 0 else "2 4"}"/>' + T(pl - 6, BY(t) + 3.5, f'{t:,.0f}', 'end', 'num mut')
    for t in lticks: bb += T(W - pr + 8, LY(t) + 3.5, f'{t:,.4g}', 'start', 'num', f'style="fill:{SIG}"')
    for i, m in enumerate(months):
        y = pt + h
        for si, (nm, col, d) in enumerate(stacks):
            v = d.get(m, 0); hh = v / top * h
            if hh > .4:
                bb += f'<rect class="b by" data-s="{si}" data-tip="{M[m[1]-1][:3]} {m[0]}|{E(nm)}|{v:,.0f} {bunit}' + (f'|Total {tot[i]:,.0f}' if len(stacks) > 1 else '') + f'" x="{X(i)-bw/2+1.5:.1f}" y="{y-hh:.1f}" width="{bw-3:.1f}" height="{max(hh-1,.6):.1f}" fill="{col}"/>'
            y -= hh
        if m[1] == 1: bb += f'<line x1="{X(i)-bw/2:.1f}" x2="{X(i)-bw/2:.1f}" y1="{pt}" y2="{pt+h+4}" stroke="#D6D6D6" stroke-width=".7" stroke-dasharray="2 3"/>'
    if vals:
        bb += f'<path class="b" data-s="{len(stacks)}" d="M' + ' L'.join(f'{X(i):.1f},{LY(v):.1f}' for i, v in vals) + f'" fill="none" stroke="{SIG}" stroke-width="2" stroke-linejoin="round"/>'
        for i, v in vals:
            m = months[i]; bb += f'<circle class="b" data-s="{len(stacks)}" cx="{X(i):.1f}" cy="{LY(v):.1f}" r="4" fill="{SIG}" stroke="#fff" stroke-width="1.5" data-tip="{M[m[1]-1][:3]} {m[0]}|{E(lname)}|{line_fmt.format(v)} {E(lunit)}|{tot[i]:,.0f} {bunit} in the bars"/>'
    bb += mlabels(months, X, pt + h + 14)
    return svg(W, pt + h + 36, bb, f'Monthly {bunit} as bars with {lname} as a line over them')


def flow(left, right, links, W=1100, H=300, gap=12):
    """Source-to-use flow. left/right: (name, colour). links: (li, ri, value, tip)."""
    lv = [sum(v for a, _, v, _ in links if a == i) for i in range(len(left))]; rv = [sum(v for _, c, v, _ in links if c == i) for i in range(len(right))]
    sc = (H - gap * (max(len(left), len(right)) - 1)) / max(sum(lv), sum(rv)); xl, xr, nw = 300, 800, 14
    def pos(vs):
        y = 0; o = []
        for v in vs: o.append(y); y += v * sc + gap
        return o
    ly, ry = pos(lv), pos(rv); lc = list(ly); rc = list(ry); b = ''
    for a, c, v, tip in links:
        h = v * sc; y0, y1 = lc[a], rc[c]; lc[a] += h; rc[c] += h; xm = (xl + nw + xr) / 2; x0 = xl + nw
        b += f'<path class="bnd" d="M{x0},{y0:.1f} C{xm},{y0:.1f} {xm},{y1:.1f} {xr},{y1:.1f} L{xr},{y1+h:.1f} C{xm},{y1+h:.1f} {xm},{y0+h:.1f} {x0},{y0+h:.1f}Z" fill="{left[a][1]}" fill-opacity=".38" stroke="{left[a][1]}" stroke-opacity=".5" stroke-width=".6" data-tip="{E(tip)}"/>'
    for i, (nm, col) in enumerate(left):
        b += f'<rect x="{xl}" y="{ly[i]:.1f}" width="{nw}" height="{max(lv[i]*sc,2):.1f}" fill="{col}" rx="2"/>' + T(xl - 8, ly[i] + max(lv[i] * sc, 2) / 2 + 4, f'{nm} · {lv[i]:,.0f}', 'end', 'lab')
    for i, (nm, col) in enumerate(right):
        b += f'<rect x="{xr}" y="{ry[i]:.1f}" width="{nw}" height="{max(rv[i]*sc,2):.1f}" fill="{col}" rx="2"/>' + T(xr + nw + 8, ry[i] + max(rv[i] * sc, 2) / 2 + 4, f'{nm} · {rv[i]:,.0f}', 'start', 'lab')
    return svg(W, H + 6, b, 'Where the water comes from and where it goes, calendar 2025')


def Lc(m, p):
    r = Lr(m, p)
    return float(r['value']) if r and float(r['completeness'] or 0) >= .99 else None


def kt(label, val, unit, cur, prev, pl, inf):
    d = ''
    if cur is not None and prev:
        p = (cur - prev) / prev * 100; d = f'<span class="d">{"▲" if p >= 0 else "▼"} {abs(p):.0f}% vs {pl}</span>'
    return f'<div class="kpi"><div class="l">{label}</div><div class="v">{val}<small>{unit}</small></div>{d}<p class="inf">{inf}</p></div>'


GW = {r['key']: float(r['value']) for r in csvl(CFG + 'benchmarks.csv') if r['key'] in ('water_veh', 'waste_veh', 'divert')}


def tiles(P, pl):
    a, b = P[1], P[0]
    f1 = lambda v, d=0: '—' if v is None else f'{v:,.{d}f}'
    wp = Lc('WA06', a); vv = Lc('PR01', a)
    return ('<div class="kpis" data-v="' + ('cy' if a == 'CY2025' else 'fy') + '">'
            + kt('Vehicles built', f1(vv), 'units', vv, Lc('PR01', b), pl, 'One monthly count from the production file; trucks, buses and cabs are not split.')
            + kt('Energy per vehicle', f1(Lc('IN01', a), 2), 'MWh', Lc('IN01', a), Lc('IN01', b), pl, f'Scope 1+2 location-based {f1(Lc("IN02", a), 2)} t per vehicle. Daimler Truck trucks: 6.8 MWh and 1.9 t.')
            + kt('Waste per vehicle', f1(Lc('IN04', a)), 'kg', Lc('IN04', a), Lc('IN04', b), pl, f'Hazardous {f1(Lc("IN05", a), 1)} kg of it. Daimler Truck trucks: {GW["waste_veh"]:,.0f} kg, with a wider plant scope.')
            + kt('Waste diverted from disposal', f1(Lc('WS09', a)), '%', Lc('WS09', a), None, pl, f'Every stream has a reuse, recycling or recovery route on record; none is landfilled. Daimler Truck recovery rate: {GW["divert"]:.1f}%.')
            + kt('Water withdrawn per vehicle', f1(Lc('IN06', a), 1), 'm³', Lc('IN06', a), Lc('IN06', b), pl, f'{f1(Lc("WA01", a))} m³ in total. Daimler Truck trucks: {GW["water_veh"]} m³ per vehicle.')
            + kt('Share of water used that is reused', f1(wp), '%', wp, None, pl, 'Treated sewage and effluent put back to use on site. The use file starts January 2025.' if wp else 'The use file starts January 2025, so this April–March year is not complete.')
            + '</div>')


# ---------------- monthly energy per vehicle
EN = {m: st[m] + ax[m] + mob[m] + grid[m] + ppa[m] + cap[m] for m in MONTHS}
chk = sum(EN[m] for m in MONTHS if m[0] == 2025); assert abs(chk - L('EN30', 'CY2025')) / L('EN30', 'CY2025') < .02, (chk, L('EN30', 'CY2025'))
EPV = {m: EN[m] * 1000 / PRODm[m] for m in MONTHS if PRODm.get(m)}
PM = [m for m in MONTHSF if m in PRODm]
c_prod = legend([(mix(NAVY, .4), 'Vehicles built · left axis, units'), (SIG, 'Energy per vehicle · right axis, kWh')]) + overlay(PM, [('Vehicles built', mix(NAVY, .4), PRODm)], 'vehicles', EPV, 'Energy per vehicle', 'kWh per vehicle')
lo = min(EPV, key=EPV.get); hi = max(EPV, key=EPV.get)
# ---------------- water charts
WS_ = [('Harvested rainwater (pond)', NAVY), ('Ground Water', SKY), ('SIPCOT treated water', TEAL), ('Third-party DWRO permeate', MINT7), ('Third-party water (other)', GREY)]
wsrc = collections.defaultdict(lambda: collections.defaultdict(float))
for r in TD:
    if r['dataset'] == 'water_withdrawal':
        from_ = {'Other Source': 'Harvested rainwater (pond)'}.get(r['group_1'])
        g = from_ or ('SIPCOT treated water' if r['group_2'] == 'SIPCOT TTRO' else 'Third-party DWRO permeate' if r['group_2'] == 'DWRO Permeate' else r['group_1'] if r['group_1'] == 'Ground Water' else 'Third-party water (other)')
        wsrc[g][(int(r['year']), int(r['month']))] += float(r['value'])
WSX = [x for x in WS_ if sum(wsrc[x[0]].values()) > 0]
c_wsrc = legend([(c, t) for t, c in WSX]) + columns([(k, [wsrc[t][k] for t, _ in WSX]) for k in MONTHSF], WSX, 'Monthly water withdrawn by source', 'm³', W=540, h=210)
UP = [('Domestic / Sanitation', NAVY), ('Landscaping / Gardening', MINT7), ('Cooling', SIG)]
wuse = collections.defaultdict(lambda: collections.defaultdict(float))
for r in TD:
    if r['dataset'] == 'water_use': wuse[r['group_2']][(int(r['year']), int(r['month']))] += float(r['value'])
UM = [k for k in MONTHSF if k in WUm]
c_wuse = legend([(c, t) for t, c in UP]) + columns([(k, [wuse[t][k] for t, _ in UP]) for k in UM], UP, 'Monthly water used on site by purpose', 'm³', W=540, h=210)
third_share = {k: sum(wsrc[t][k] for t in ('SIPCOT treated water', 'Third-party DWRO permeate', 'Third-party water (other)')) / WWm[k] * 100 for k in MONTHSF if WWm.get(k)}
last_k = max(third_share); sep_sh = third_share[last_k]
# ---------------- water flow, calendar 2025
y25 = lambda k: k[0] == 2025
pond_w = sum(v for k, v in wsrc['Harvested rainwater (pond)'].items() if y25(k))
use25 = collections.defaultdict(float)
for r in TD:
    if r['dataset'] == 'water_use' and r['year'] == '2025': use25[(r['group_3'], r['group_2'])] += float(r['value'])
pond_used = use25[('Pond Water', 'Domestic / Sanitation')]; unm = pond_w - pond_used
LS = [('Pond water withdrawn', NAVY), ('Sewage treatment (STP)', MINT7), ('Truck plant STP', MINT7), ('Bus plant STP', MINT7), ('Effluent plant RO reject', MINT7), ('Effluent plant RO permeate', MINT7)]
RS = [('Domestic / Sanitation', INK), ('Landscaping / Gardening', INK), ('Cooling', INK), ('No use recorded', '#B7B7B7')]
fl = [(0, 0, pond_used, f'Pond water to domestic and sanitation|{pond_used:,.0f} m³|All pond water in the use file is booked as domestic')]
if unm > 1: fl.append((0, 3, unm, f'Pond water with no use recorded|{unm:,.0f} m³|Withdrawn in the withdrawal file but missing from the use file, mostly July 2025'))
for i, (nm, key, pur) in enumerate((('Sewage treatment (STP)', 'STP Treated Water', 0), ('Truck plant STP', 'Truck STP Treated Water', 1), ('Bus plant STP', 'Bus STP Treated Water', 1), ('Effluent plant RO reject', 'ETP RO Reject', 1), ('Effluent plant RO permeate', 'ETP RO Permeate', 2)), 1):
    v = sum(x for (g3, g2), x in use25.items() if g3 == key)
    fl.append((i, pur, v, f'{nm} to {RS[pur][0]}|{v:,.0f} m³|Treated effluent reused on site'))
c_flow = flow(LS, RS, fl)
reuse25 = sum(v for (g3, _), v in use25.items() if g3 != 'Pond Water')
# ---------------- waste charts
WSTK = [('Hazardous', NAVY, WHm), ('Non-hazardous', MINT7, WNm)]
WM = [m for m in MONTHSF if m in WHm]
WPV = {m: (WHm[m] + WNm[m]) * 1000 / PRODm[m] for m in WM if PRODm.get(m)}
c_waste = overlay(WM, WSTK, 't', WPV, 'Waste per vehicle', 'kg per vehicle')
tr = dict(dims('WS10', 'CY2025')); trs = [('Preparation for reuse', MINT7), ('Recycling', NAVY), ('Other recovery', PEACH)]
c_route = hbar_html([(k, round(tr.get(k, 0)), c) for k, c in trs if tr.get(k, 0) > 0], 'sm') + '<div class="lg">' + ''.join(f'<span><i style="background:{c}"></i>{k} · {tr.get(k, 0):,.0f} t</span>' for k, c in trs) + '<span><i style="background:#fff"></i>Landfill or incineration · 0 t</span></div>'
lim25, lim24 = dict(dims('WS11', 'CY2025')), dict(dims('WS11', 'CY2024'))
LK = [r for r in routes if r['category'] == 'Hazardous']


def limit_chart():
    W = 540; lw = 215; x0 = lw + 8; x1 = W - 95; mx = max(list(lim24.values()) + list(lim25.values()) + [100]) * 1.08; X = lambda v: x0 + (x1 - x0) * v / mx; y = 6; b = ''
    rows = ''
    for r in LK:
        s = r['stream']; nm = s.replace('-', ' ', 1); nm = nm if len(nm) <= 34 else nm[:33] + '…'; a, c = lim24.get(s, 0), lim25.get(s, 0)
        b += T(lw, y + 15, nm, 'end', 'lab')
        for j, (v, col, yr) in enumerate(((a, '#B7B7B7', 2024), (c, SIG, 2025))):
            tip = E(f'{s} · {yr}|{v:.0f}% of the {r["limit_t_per_year"]} t annual limit|{v * float(r["limit_t_per_year"]) / 100:.1f} t generated|Vendor: {r["vendor"]}')
            b += f'<rect class="b bx" data-s="{j}" data-tip="{tip}" x="{x0}" y="{y + j * 13}" width="{max(X(v)-x0,1.5):.1f}" height="11" rx="2" fill="{col}"/>' + T(X(v) + 5, y + j * 13 + 9.5, f'{v:.0f}%' + (' · over limit' if v > 100 else ''), 'start', 'num' if v <= 100 else 'lab', '' if v <= 100 else 'style="font-weight:700"')
        y += 36
    b += f'<line x1="{X(100):.1f}" x2="{X(100):.1f}" y1="0" y2="{y}" stroke="{INK}" stroke-width="1.4" stroke-dasharray="4 3"/>' + T(X(100) + 4, y + 12, 'Statutory limit = 100%', 'start', 'num mut')
    return svg(W, y + 18, b, 'Hazardous waste by stream as a share of its statutory annual limit, 2024 and 2025')


c_limit = legend([(c, t) for t, c in Y1]) + limit_chart()
sf24, sf25 = dict(dims('WS06', 'CY2024')), dict(dims('WS06', 'CY2025'))
sfs = sorted(sf25, key=lambda k: -sf25[k]); top8 = sfs[:8]
sfg = [(k, [sf24.get(k), sf25.get(k)]) for k in top8] + [('All other shop floors', [sum(v for k, v in sf24.items() if k not in top8), sum(v for k, v in sf25.items() if k not in top8)], '#D6D6D6')]
c_shop = legend([(c, t) for t, c in Y1]) + hbars(sfg, Y1, 'Hazardous waste by shop floor', 't', 150, 540, fmt=lambda v: f'{v:,.1f}')
# ---------------- waste generated against disposed (tracking sheets, 2024 and 2025)
DM = [('Recycled', NAVY), ('Reused', MINT7), ('Co-processed', PEACH)]
dsp_m = collections.defaultdict(lambda: collections.defaultdict(float)); dsp_cat = collections.defaultdict(float); dsp_st = collections.defaultdict(float); gen_st = collections.defaultdict(float)
for r in TD:
    k_ = (int(r['year']), int(r['month']))
    if r['dataset'] == 'waste_disposed':
        dsp_m[r['group_2']][k_] += float(r['value']); dsp_cat[(r['group_3'], r['group_2'], int(r['year']))] += float(r['value']); dsp_st[r['group_1']] += float(r['value'])
    elif r['dataset'] in ('waste_haz', 'waste_nonhaz') and int(r['year']) in (2024, 2025):
        gen_st[r['group_1']] += float(r['value'])
GDM = [m for m in MONTHSF if m[0] in (2024, 2025)]
GEN_M = {m: WHm.get(m, 0) + WNm.get(m, 0) for m in GDM}


def gd_chart(W=1100, h=190):
    pl, pr, pt = 54, 12, 16; n = len(GDM); bw = (W - pl - pr) / n; X = lambda i: pl + bw * (i + .5)
    dtot = {m: sum(dsp_m[k][m] for k, _ in DM) for m in GDM}
    top, ticks = nice(max(list(GEN_M.values()) + list(dtot.values()))); Y = lambda v: pt + h - v / top * h; b = ''
    for t in ticks: b += f'<line x1="{pl}" x2="{W - pr}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="#B7B7B7" stroke-width="{1 if t == 0 else .5}" stroke-dasharray="{"" if t == 0 else "2 4"}"/>' + T(pl - 6, Y(t) + 3.5, f'{t:,.0f}', 'end', 'num mut')
    for i, m in enumerate(GDM):
        y = pt + h
        for si, (nm, col) in enumerate(DM):
            v = dsp_m[nm][m]; hh = v / top * h
            if hh > .4:
                b += f'<rect class="b by" data-s="{si}" data-tip="{M[m[1] - 1][:3]} {m[0]}|Disposed by {nm.lower()}|{v:,.0f} t|Disposed {dtot[m]:,.0f} t against {GEN_M[m]:,.0f} t generated ({GEN_M[m] - dtot[m]:+,.0f} t held)" x="{X(i) - bw / 2 + 1.5:.1f}" y="{y - hh:.1f}" width="{bw - 3:.1f}" height="{hh:.1f}" fill="{col}"/>'
            y -= hh
        if m[1] == 1: b += f'<line x1="{X(i) - bw / 2:.1f}" x2="{X(i) - bw / 2:.1f}" y1="{pt}" y2="{pt + h + 30}" stroke="#D6D6D6" stroke-width=".7" stroke-dasharray="2 3"/>'
    b += f'<path class="b" data-s="{len(DM)}" d="M' + ' L'.join(f'{X(i):.1f},{Y(GEN_M[m]):.1f}' for i, m in enumerate(GDM)) + f'" fill="none" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>'
    for i, m in enumerate(GDM): b += f'<circle class="b" data-s="{len(DM)}" cx="{X(i):.1f}" cy="{Y(GEN_M[m]):.1f}" r="4" fill="{INK}" stroke="#fff" stroke-width="1.5" data-tip="{M[m[1] - 1][:3]} {m[0]}|Generated|{GEN_M[m]:,.0f} t|Disposed {dtot[m]:,.0f} t ({GEN_M[m] - dtot[m]:+,.0f} t held on site)"/>'
    b += mlabels(GDM, X, pt + h + 14)
    return svg(W, pt + h + 32, b, 'Waste generated against waste disposed by month, 2024 and 2025')


c_gd = legend([(c, f'Disposed · {t.lower()}') for t, c in DM] + [(INK, 'Generated')]) + gd_chart() + '<p class="legend-note">Bars are tonnes disposed each month by mechanism (waste tracking sheets); the line is tonnes generated (V3 files). Where the line sits above the bars the difference stayed on site. 2026 has no disposal records yet.</p>'


def cat_mech(cat):
    return hbars([(mech, [dsp_cat.get((cat, mech, 2024), 0) or None, dsp_cat.get((cat, mech, 2025), 0) or None]) for mech, _ in DM if dsp_cat.get((cat, mech, 2024), 0) + dsp_cat.get((cat, mech, 2025), 0) > 0], Y1, f'{cat} waste disposed by mechanism', 't', 120, 540, fmt=lambda v: f'{v:,.0f}')


c_dh = legend([(c, t) for t, c in Y1]) + cat_mech('Hazardous') + f'<p class="legend-note">Hazardous: {dsp_cat[("Hazardous", "Recycled", 2025)] + dsp_cat[("Hazardous", "Co-processed", 2025)]:,.0f} t disposed in 2025, none by landfill or incineration. Co-processing (cement kilns) takes the paint sludge and similar streams.</p>'
c_dn = legend([(c, t) for t, c in Y1]) + cat_mech('Non-Hazardous') + f'<p class="legend-note">Non-hazardous: {dsp_cat[("Non-Hazardous", "Recycled", 2025)] + dsp_cat[("Non-Hazardous", "Reused", 2025)]:,.0f} t disposed in 2025, all recycled or reused as scrap and packaging.</p>'
gap_st = sorted([(k, gen_st[k], dsp_st.get(k, 0)) for k in gen_st if abs(gen_st[k] - dsp_st.get(k, 0)) > .5], key=lambda x: -abs(x[1] - x[2]))
c_gs = (legend([('#B7B7B7', 'Generated'), (SIG, 'Disposed')]) + hbars([(k.replace('-', ' ', 1)[:34], [g_, d_]) for k, g_, d_ in gap_st], [('Generated', '#B7B7B7'), ('Disposed', SIG)], 'Streams where generated and disposed differ', 't', 330, 1100, fmt=lambda v: f'{v:,.1f}')
        + '<p class="legend-note">' + (f'Over 2024 and 2025 together, {sum(g_ - d_ for _, g_, d_ in gap_st if g_ > d_):,.1f} t more was generated than disposed in {sum(1 for _, g_, d_ in gap_st if g_ > d_)} streams, mostly <b>{gap_st[0][0].split("-", 1)[-1].lower()}</b>; {sum(d_ - g_ for _, g_, d_ in gap_st if d_ > g_):,.1f} t more was disposed than generated in the rest, which is stock cleared from before 2024. All other streams match to within half a tonne.' if gap_st else 'Generated and disposed match for every stream.') + '</p>')
# ---------------- year and breakdown views: vertical bars and heatmaps (waste and water tabs)
YRS = (2024, 2025, 2026)
YLAB = {2024: '2024', 2025: '2025', 2026: '2026 · to Sep'}


def series_by(ds, key, cat=None):
    d = collections.defaultdict(lambda: collections.defaultdict(float))
    for r in TD:
        if r['dataset'] == ds and (cat is None or r['group_3'] == cat): d[r[key]][(int(r['year']), int(r['month']))] += float(r['value'])
    return d


def src_name(r):
    if r['group_1'] == 'Other Source': return 'Harvested rainwater (pond)'
    if r['group_2'] == 'SIPCOT TTRO': return 'SIPCOT treated water'
    if r['group_2'] == 'DWRO Permeate': return 'Third-party DWRO permeate'
    return r['group_1'] if r['group_1'] == 'Ground Water' else 'Third-party water (other)'


BD = {}
BD['haz'] = ('Hazardous stream', 't', series_by('waste_haz', 'group_1'), 'Hazardous waste by stream')
BD['nh'] = ('Non-hazardous stream', 't', series_by('waste_nonhaz', 'group_1'), 'Non-hazardous waste by stream')
BD['sf'] = ('Hazardous shop floor', 't', series_by('waste_haz', 'group_2'), 'Hazardous waste by shop floor')
BD['mech'] = ('Disposal mechanism', 't', series_by('waste_disposed', 'group_2'), 'Waste disposed by mechanism')
_w = collections.defaultdict(lambda: collections.defaultdict(float))
for r in TD:
    if r['dataset'] == 'water_withdrawal': _w[src_name(r)][(int(r['year']), int(r['month']))] += float(r['value'])
BD['src'] = ('Source withdrawn', 'm³', _w, 'Water withdrawn by source')
BD['use'] = ('Use on site', 'm³', series_by('water_use', 'group_2'), 'Water used on site by purpose')
_u = collections.defaultdict(lambda: collections.defaultdict(float))
for r in TD:
    if r['dataset'] == 'water_use' and r['group_3'] != 'Pond Water': _u[r['group_3']][(int(r['year']), int(r['month']))] += float(r['value'])
BD['reuse'] = ('Treated water reused', 'm³', _u, 'Treated water reused by stream')
BPAL = [SIG, NAVY, MINT7, PEACH, SKY, AMB, '#8B8B8B', '#D6D6D6']
NOTE0 = {('mech', 2026): 'The waste tracking sheets end in December 2025, so there are no disposal records for 2026.', ('use', 2024): 'The water use file starts in January 2025, so there is no 2024 use.', ('reuse', 2024): 'The water use file starts in January 2025, so there is no 2024 reuse.'}


FIXC = {**{t: c for t, c in WS_}, **{t: c for t, c in UP}, **{t: c for t, c in DM}}


def yr_bars(bd, yr, W=1100, h=230):
    ttl, un, ser, lab = BD[bd]; names = sorted(ser, key=lambda k: -sum(ser[k].values()))
    ms = [m for m in range(1, 13) if (yr, m) in WMK]
    use_ = [n for n in names if sum(ser[n].get((yr, m), 0) for m in range(1, 13)) > 0]
    if not use_: return f'<p class="small">{NOTE0.get((bd, yr), "No records for this year.")}</p>'
    top = use_[:6]; rest = use_[6:]; sr = [(n.replace('-', ' ', 1) if bd == 'haz' else n, FIXC.get(n, BPAL[i]) if bd in ('src', 'use', 'mech') else BPAL[i]) for i, n in enumerate(top)] + ([('All other', '#D6D6D6')] if rest else [])
    stacks = [((yr, m), [ser[n].get((yr, m), 0) for n in top] + ([sum(ser[n].get((yr, m), 0) for n in rest)] if rest else [])) for m in range(1, 13)]
    return legend([(c, t) for t, c in sr]) + columns(stacks, sr, f'{lab}, {yr}, by month', un, W=W, h=h)


def yr_comp(bd, yr, W=1100, h=230):
    """Composite trend chart for one year: the month total as pale bars, with the largest categories as lines on the same axis."""
    ttl, un, ser, lab = BD[bd]; names = sorted(ser, key=lambda k: -sum(ser[k].values()))
    ms = [m for m in range(1, 13) if (yr, m) in WMK]
    use_ = [n for n in names if sum(ser[n].get((yr, m), 0) for m in range(1, 13)) > 0]
    if not use_: return f'<p class="small">{NOTE0.get((bd, yr), "No records for this year.")}</p>'
    top = use_[:5]; rest = use_[5:]
    cat = [(n.replace('-', ' ', 1) if bd == 'haz' else n, FIXC.get(n, BPAL[i]) if bd in ('src', 'use', 'mech') else BPAL[i], {m: ser[n].get((yr, m), 0) for m in ms}) for i, n in enumerate(top)]
    if rest: cat.append(('All other', '#8B8B8B', {m: sum(ser[n].get((yr, m), 0) for n in rest) for m in ms}))
    tot = {m: sum(ser[n].get((yr, m), 0) for n in use_) for m in ms}
    pl, pr, pt = 54, 16, 12; n_ = len(ms); bw = (W - pl - pr) / n_; X = lambda i: pl + bw * (i + .5)
    tp_, ticks = nice(max(tot.values()) or 1); Y = lambda v: pt + h - v / tp_ * h; b = ''
    for t in ticks: b += f'<line x1="{pl}" x2="{W-pr}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="#B7B7B7" stroke-width="{1 if t == 0 else .5}" stroke-dasharray="{"" if t == 0 else "2 4"}"/>' + T(pl - 6, Y(t) + 3.5, f'{t:,.0f}', 'end', 'num mut')
    for i, m in enumerate(ms):
        hh = tot[m] / tp_ * h
        b += f'<rect class="b by" data-s="0" data-tip="{M[m-1]} {yr}|Total {E(lab.lower())}|{tot[m]:,.0f} {un}" x="{X(i)-bw/2+2:.1f}" y="{pt+h-hh:.1f}" width="{bw-4:.1f}" height="{hh:.1f}" fill="#ECECEC"/>'
    for si, (nm, col, d) in enumerate(cat, 1):
        b += f'<path class="b" data-s="{si}" d="M' + ' L'.join(f'{X(i):.1f},{Y(d[m]):.1f}' for i, m in enumerate(ms)) + f'" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"/>'
        for i, m in enumerate(ms):
            b += f'<circle class="b" data-s="{si}" cx="{X(i):.1f}" cy="{Y(d[m]):.1f}" r="3.5" fill="{col}" stroke="#fff" stroke-width="1.5" data-tip="{M[m-1]} {yr}|{E(nm)}|{d[m]:,.1f} {un}|Month total {tot[m]:,.0f} {un}"/>'
    b += mlabels([(yr, m) for m in ms], X, pt + h + 14)
    return legend([('#ECECEC', 'Month total')] + [(c, t) for t, c, _ in cat]) + svg(W, pt + h + 36, b, f'{lab}, {yr}: month total as bars with category trends as lines')


def yr_heat(bd, yr, W=1100):
    ttl, un, ser, lab = BD[bd]; names = sorted(ser, key=lambda k: -sum(ser[k].get((yr, m), 0) for m in range(1, 13)))
    names = [n for n in names if sum(ser[n].get((yr, m), 0) for m in range(1, 13)) > 0]
    if not names: return ''
    lw = 300; cw = (W - lw - 90) / 12; ch = 22; y = 20; b = ''
    for m in range(1, 13): b += T(lw + (m - 1) * cw + cw / 2, 13, M[m - 1][:3].upper(), 'middle', 'num mut')
    b += T(W - 6, 13, 'TOTAL', 'end', 'num mut')
    for n in names:
        vals = {m: ser[n].get((yr, m)) for m in range(1, 13)}; mx = max([v for v in vals.values() if v] or [1]); tot = sum(v for v in vals.values() if v)
        b += T(lw - 10, y + 15, (n.replace('-', ' ', 1) if bd == 'haz' else n)[:44], 'end', 'lab')
        for m in range(1, 13):
            v = vals[m]
            if v is None or (yr, m) not in WMK:
                b += f'<rect x="{lw + (m - 1) * cw + 1}" y="{y + 1}" width="{cw - 2:.1f}" height="{ch - 2}" rx="2" fill="#F6F6F6" data-tip="{E(n + " · " + M[m - 1] + " " + str(yr) + "|No records")}"/>'; continue
            p = .06 + .94 * v / mx; col = mix(SIG, p)
            b += f'<rect x="{lw + (m - 1) * cw + 1}" y="{y + 1}" width="{cw - 2:.1f}" height="{ch - 2}" rx="2" fill="{col}" data-tip="{E(n + " · " + M[m - 1] + " " + str(yr) + "|" + f"{v:,.1f} {un}" + "|" + f"{v / mx * 100:.0f}% of this row’s peak month")}"/>'
            if v > 0 and cw > 54: b += T(lw + (m - 1) * cw + cw / 2, y + 15, f'{v:,.0f}' if v >= 10 else f'{v:.1f}', 'middle', 'num', f'style="fill:{ON(col)};pointer-events:none"')
        b += T(W - 6, y + 15, f'{tot:,.0f}', 'end', 'num'); y += ch + 2
    return svg(W, y + 4, b, f'{lab}, {yr}: heatmap by month') + f'<p class="legend-note">Each row has its own scale: the darkest cell is that row’s peak month, so small streams show their pattern. Hover for the value. Grey cells have no record.</p>'


WMK = {(int(r['year']), int(r['month'])) for r in TD if r['dataset'] in ('waste_haz', 'waste_nonhaz', 'water_withdrawal')}


def yr_block(bds, title, title_heat=None):
    """Year and breakdown selectors with pre-rendered views. Returns (composite trend panel, heatmap panel or None)."""
    sw = ('<div class="sw yrs"><span class="swl">Year</span>' + ''.join(f'<button class="pillb{" on" if y_ == 2025 else ""}" data-yr="{y_}">{YLAB[y_]}</button>' for y_ in YRS)
          + '</div><div class="sw bds"><span class="swl">Break down by</span>' + ''.join(f'<button class="pillb{" on" if i == 0 else ""}" data-bd="{k}">{BD[k][0]}</button>' for i, k in enumerate(bds)) + '</div>')
    comp = ''.join(f'<div class="yv" data-y="{y_}" data-b="{k}">{yr_comp(k, y_)}</div>' for k in bds for y_ in YRS)
    heat_ = ''.join(f'<div class="yv" data-y="{y_}" data-b="{k}">{yr_heat(k, y_)}</div>' for k in bds for y_ in YRS)
    return (panel(title, sw + comp, True, inf='How to read this|Pick a year and a breakdown. The pale bars are the month total; each line is one of the five largest categories on the same scale, with the rest grouped as All other. 2026 runs to September.'),
            panel(title_heat, heat_, True, inf='How to read this|One row per category, one column per month. Colour runs from pale to orange against that row’s own peak; the number in the cell is the tonnes or cubic metres. It follows the year and breakdown picked above.') if title_heat else None)


YB_WS = yr_block(['haz', 'nh', 'sf', 'mech'], 'Waste by month and category · trends · pick a year and a breakdown', 'Know more · heatmap of every waste category by month')
YB_WA = yr_block(['src', 'use', 'reuse'], 'Water by month and category · trends · pick a year and a breakdown')
# ---------------- tab content (section 04)
a24, a25 = L('PR01', 'CY2024'), L('PR01', 'CY2025')
nh = sorted(dims('WS04', 'CY2025'), key=lambda x: -x[1]); nh24 = dict(dims('WS04', 'CY2024'))
c_nh = legend([(c, t) for t, c in Y1]) + hbars([(k, [nh24.get(k), v]) for k, v in nh[:8]] + [('All other streams', [sum(v for k, v in nh24.items() if k not in [x for x, _ in nh[:8]]), sum(v for _, v in nh[8:])], '#D6D6D6')], Y1, 'Non-hazardous waste by stream', 't', 150, 540, fmt=lambda v: f'{v:,.0f}')
INFO_T.update({
    'Vehicles built and energy per vehicle': 'Method|Bars are vehicles built each month (production file). The line is all energy that month (fuels, grid, purchased renewable, on-site solar) divided by vehicles built. Bars use the left scale and the line the right scale, on one time axis. The two scales are independent, so read each against its own axis, not the height of the line against the bars.',
    'Water withdrawn by source': 'Method|Kilolitres from the withdrawal file, shown as m³ (1 kL = 1 m³). Rows marked Duplicate are left out. SIPCOT treated water is the source labelled SIPCOT TTRO; DWRO permeate carries a remark that it comes from SIPCOT and third-party borewells.',
    'Water used on site': 'Method|Kilolitres from the use file by end use. All pond water is booked as Domestic / Sanitation and there is no process-water line, so shares by end use are not yet reliable.',
    'Where the water goes': 'Method|Calendar 2025. Left: water entering use. Right: where it was used. Green streams are treated sewage and effluent reused on site. Pond water not matched to a use is shown separately, not hidden.',
    'Waste generated and waste per vehicle': 'Method|Bars are tonnes per month, hazardous plus non-hazardous (V3 files), on the left scale. The line is kilograms of waste per vehicle built, on the right scale. The vehicle count mixes trucks, buses and cabs.',
    'Waste by treatment route': 'Method|Each stream is assigned reuse, recycling or other recovery from the tracking sheets and the category sheet, then applied to every month. No stream is recorded as landfilled or incinerated.',
    'Hazardous waste against statutory limits': 'Method|The number before each stream is its hazardous waste category code in DICV’s files. Annual tonnes of each hazardous stream divided by its statutory annual limit from the Waste Targets and Statutory Limits sheet. The dashed line is 100%.',
    'Hazardous waste by shop floor': 'Method|Tonnes by Facility Unit ID in the hazardous waste file. Shop floors count different units (cab, bus, vehicle), so only totals are shown, not a per-vehicle value by shop floor.',
    'Hazardous waste by stream': 'Method|Tonnes by hazardous waste stream from the V3 hazardous-waste sheet. The number before each stream (5.1, 21.1, 35.3 and so on) is its category code in DICV’s own files; it matches the category numbering of Schedule I of India’s Hazardous and Other Wastes Rules, 2016. Each stream also carries a treatment class and a statutory annual limit.',
    'Non-hazardous waste by stream': 'Method|Tonnes by non-hazardous stream from the V3 non-hazardous sheet. Sixteen streams; the largest eight are shown.',
    'E5-5 waste datapoints': 'Method|Each row fills an ESRS E5-5 datapoint. Total is hazardous plus non-hazardous. Diverted is the part whose stream has a recorded reuse, recycling or recovery route; directed to disposal is the rest.',
    'E3-4 water datapoints': 'Method|Withdrawal is the metered monthly kilolitres by source. Consumption is withdrawal minus discharge, with discharge taken as zero (stated zero liquid discharge, no meter). Reused is treated sewage and effluent put back to use on site.',
    'Per vehicle': 'Method|Calendar or April–March totals divided by vehicles built in the same months (production file). A year counts only if every month has a production figure.'})
WSEL = [('Total waste generated', 'WS05'), ('Hazardous', 'WS02'), ('Non-hazardous', 'WS03'), ('Disposed (tracking sheets)', 'WS14'), ('Diverted from disposal', 'WS07'), ('Directed to disposal', 'WS08')]
P_WS = (panel('E5-5 waste datapoints · tonnes', two(WSEL, Y1, Y1F, 't'))
        + panel('Waste by treatment route · calendar 2025', c_route + f'<p class="legend-note">{L("WS09", "CY2025"):.0f}% diverted from disposal against {GW["divert"]:.1f}% for Daimler Truck. The route is recorded each month for 2024 and 2025 in the tracking sheets; from January 2026 each stream keeps its 2025 route.</p>')
        + YB_WS[0]
        + panel('Waste generated against waste disposed · monthly · tonnes', c_gd, True, inf='Method|Disposed tonnes are the quantities in the 2024 and 2025 waste tracking sheets, by disposal mechanism (recycled, reused, co-processed). Generated tonnes are the V3 hazardous and non-hazardous files. The two come from different client sheets, so a gap is a real difference in the records, not a rounding error.')
        + panel('Waste generated and waste per vehicle · monthly', legend([(c, t + ' · left axis, t') for t, c, _ in WSTK] + [(SIG, 'Waste per vehicle · right axis, kg')]) + c_waste + '<p class="legend-note">The production file ends in May 2026, so waste per vehicle stops there; tonnes continue to September 2026.</p>', True))
WS_ANN = roll('Know more · annual waste breakdowns, 2024 and 2025', '<div class="hstrip">' + panel('Hazardous waste by stream · tonnes', p_ws) + panel('Non-hazardous waste by stream · tonnes', c_nh) + panel('Hazardous waste against statutory limits', c_limit) + panel('Hazardous waste by shop floor · tonnes', c_shop + '<p class="legend-note">Top eight of ' + str(len(sf25)) + ' shop floors in 2025.</p>') + panel('Hazardous waste disposed by mechanism · tonnes', c_dh) + panel('Non-hazardous waste disposed by mechanism · tonnes', c_dn) + panel('Generated against disposed by stream', c_gs, True, inf='Method|Tonnes generated and disposed by stream, 2024 and 2025 added together. Only streams that differ by more than half a tonne are listed.') + YB_WS[1] + '</div>', '8 charts · scroll across', True)
P_WS += WS_ANN
WAEL = [('Water withdrawn', 'WA01'), ('Water consumption', 'WA04'), ('Water used on site', 'WA02'), ('Reused treated water', 'WA03')]
ru = sorted(dims('WA03', 'CY2025'), key=lambda x: -x[1])
c_ru = hbars([(k, [v]) for k, v in ru], [('2025', SIG)], 'Reused treated water by stream', 'm³', 170, 540, fmt=lambda v: f'{v:,.0f}')
P_WA = (panel('E3-4 water datapoints · m³', two(WAEL, Y1, Y1F, 'm³'))
        + YB_WA[0]
        + panel('Where the water goes · calendar 2025 · m³', c_flow + f'<p class="legend-note">Reused treated water is {reuse25:,.0f} m³, {reuse25 / (reuse25 + pond_used) * 100:.0f}% of the water used in 2025. {unm:,.0f} m³ of withdrawn pond water has no use recorded.</p>', True))
WA_ANN = roll('Know more · monthly water by source and use, and reused treated water', '<div class="hstrip">' + panel('Reused treated water by stream · calendar 2025 · m³', c_ru + '<p class="legend-note">Treated sewage and effluent put back to use on site. The use file starts in January 2025, so there is no 2024 value.</p>') + panel('Water withdrawn by source · monthly · m³', c_wsrc + f'<p class="legend-note">Bought-in treated water is {sep_sh:.0f}% of withdrawal in {M[last_k[1]-1][:3]} {last_k[0]}; the pond supplied all of 2025 and all of 2024 except 1,170 m³ in June 2024.</p>') + panel('Water used on site · monthly · m³', c_wuse + '<p class="legend-note">Domestic includes all pond water. No process-water line is recorded.</p>') + '</div>', '3 charts · scroll across', True)
P_WA += WA_ANN
PWR = csvl(out + '/16_power_source_split.csv')
PSRC = [('On-site solar (DICV)', SIG), ('OPEX solar on site (third party)', PEACH), ('Solar (third party)', AMB), ('Wind (third party)', NAVY), ('Co-gen (third party)', SKY), ('IEX green power', MINT7), ('TNEB green (premium)', VIO), ('TNEB grid', '#8B8B8B')]
pwm = collections.defaultdict(lambda: collections.defaultdict(float))
for r in PWR: pwm[r['source']][(int(r['year']), int(r['month']))] += float(r['kwh']) / 1000
PWK = sorted({k for d in pwm.values() for k in d})
c_pw = legend([(c, t) for t, c in PSRC]) + columns([(k, [pwm[t].get(k, 0) for t, _ in PSRC]) for k in PWK], PSRC, 'Electricity by source and month', 'MWh', W=1100, h=230)
_y = lambda src, yr: sum(v for k, v in pwm[src].items() if k[0] == yr)
c_pw += (f'<p class="legend-note">From the client power split. Third-party solar rises from {_y("Solar (third party)", 2024):,.0f} MWh in 2024 to {_y("Solar (third party)", 2025):,.0f} MWh in 2025 as wind falls from {_y("Wind (third party)", 2024):,.0f} to {_y("Wind (third party)", 2025):,.0f} MWh. '
         f'TNEB premium green power is {_y("TNEB green (premium)", 2024):,.0f} MWh in 2024, none in 2025 and {_y("TNEB green (premium)", 2026):,.0f} MWh in 2026; IEX green power is {_y("IEX green power", 2024):,.0f}, {_y("IEX green power", 2025):,.0f} and {_y("IEX green power", 2026):,.0f} MWh (2026 is January to July). Grid power from TNEB ends in 2024.</p>')
PVEL = [('Vehicles built', 'PR01')]
P_EN = panel('Vehicles built and energy per vehicle · monthly', c_prod + f'<p class="legend-note">Energy per vehicle is lowest in {M[lo[1]-1][:3]} {lo[0]} ({EPV[lo]:,.0f} kWh) and highest in {M[hi[1]-1][:3]} {hi[0]} ({EPV[hi]:,.0f} kWh), when only {PRODm[hi]:,.0f} vehicles were built: much of the load does not fall with output.</p>', True) \
       + panel('Electricity by source and month · January 2023 to July 2026 · MWh', c_pw, True, inf='Source|Power Consumption, Electricity Split-up, January 2023 to July 2026, from the client. It covers every kWh by source, including the DICV rooftop solar and third-party solar on site, so it is the basis for the scope-of-work lines 5 to 9.')
P_GH = panel('Per vehicle built · tCO₂e', two([('Scope 1+2 location-based', 'IN02'), ('Scope 1+2 market-based', 'IN03')], Y1, Y1F, 'tCO₂e per vehicle', 170, fmt=lambda v: f'{v:,.2f}'))
CT = {r['key']: float(r['value']) for r in csvl(CFG + 'client_targets.csv')}
_bg = [('2021 baseline (client)', [CT['baseline_2021_total']], '#B7B7B7'), ('2024', [L('GH31', 'CY2024')], None), ('2025', [L('GH31', 'CY2025')], None), ('2030 target (42% below 2021)', [CT['target_2030_total']], NAVY)]
c_base = hbars([(n_, v_, *( [c_] if c_ else [])) for n_, v_, c_ in _bg], [('t', SIG)], 'Scope 1 and 2 against the 2021 baseline and the 2030 target', 'tCO₂e', 200, 1100, fmt=lambda v: f'{v:,.0f}')
_red = lambda v: (CT['baseline_2021_total'] - v) / CT['baseline_2021_total'] * 100
c_base += (f'<p class="legend-note">Scope 1 plus Scope 2 market-based was {L("GH31", "CY2025"):,.0f} t in 2025: <b>{_red(L("GH31", "CY2025")):.1f}% below</b> the 2021 baseline of {CT["baseline_2021_total"]:,.0f} t (Scope 1 {CT["baseline_2021_scope1"]:,.0f} t, Scope 2 {CT["baseline_2021_scope2"]:,.0f} t), against a 42% reduction target for 2030 ({CT["target_2030_total"]:,.0f} t). '
           f'That leaves {L("GH31", "CY2025") - CT["target_2030_total"]:,.0f} t to go. In 2024 it was {_red(L("GH31", "CY2024")):.1f}% below. The client baseline only works on a market basis: location-based Scope 2 alone is {L("GH10", "CY2025"):,.0f} t in 2025. The target covers Scope 1 and 2 only, with no split by scope.</p>')
P_GH = P_GH + panel('Scope 1 and 2 against the 2021 baseline · client target · tCO₂e', c_base, True, inf='Source|Baseline and 2030 target from the client dashboard requirements sheet (SK, 2 Sep). DICV figures are Scope 1 plus market-based Scope 2 from the ledger. The 2021 Scope 2 of 3,614 t implies a market basis.')
_dh, _dn = Lr('WS15', 'CY2025', 'Hazardous'), Lr('WS15', 'CY2025', 'Non-Hazardous'); _hl = Lr('WS16', 'CY2025', 'Hazardous')
INS_WS = pv(f'Waste generated was <b>{L("WS05","CY2025"):,.0f} t</b> in 2025 ({chg(L("WS05","CY2025"), L("WS05","CY2024"))}): <b>{L("WS02","CY2025"):,.0f} t</b> hazardous and <b>{L("WS03","CY2025"):,.0f} t</b> non-hazardous, or <b>{L("IN04","CY2025"):.0f} kg</b> per vehicle built. '
            f'The tracking sheets record <b>{L("WS14","CY2025"):,.0f} t disposed</b> ({float(_dh["value"]):,.0f} t hazardous, {float(_dn["value"]):,.0f} t non-hazardous), all by recycling, reuse or co-processing; nothing went to landfill or incineration. '
            f'Hazardous disposal ran {-float(_hl["value"]):.1f} t ahead of generation, clearing stock held from 2024 ({L("WS16", "CY2024"):.1f} t was left on site at the end of 2024).',
            f'Waste generated was <b>{L("WS05","FY2025-26"):,.0f} t</b> in FY2025-26 against {L("WS05","FY2024-25"):,.0f} t: <b>{L("WS02","FY2025-26"):,.0f} t</b> hazardous and <b>{L("WS03","FY2025-26"):,.0f} t</b> non-hazardous, or <b>{L("IN04","FY2025-26"):.0f} kg</b> per vehicle built. '
            f'Disposal records stop in December 2025, so generated against disposed can be compared for FY2024-25 only: <b>{L("WS14","FY2024-25"):,.0f} t</b> disposed against {L("WS05","FY2024-25"):,.0f} t generated.')
INS_WA = pv(f'<b>{L("WA01","CY2025"):,.0f} m³</b> of water was withdrawn in 2025 ({chg(L("WA01","CY2025"), L("WA01","CY2024"))}), all from the rainwater pond, or <b>{L("IN06","CY2025"):.1f} m³</b> per vehicle built. <b>{L("WA06","CY2025"):.0f}%</b> of the water used was treated sewage or effluent put back to use. From June 2026 bought-in treated water rises to <b>{sep_sh:.0f}%</b> of withdrawal by {M[last_k[1]-1][:3]} {last_k[0]}.',
            f'<b>{L("WA01","FY2025-26"):,.0f} m³</b> of water was withdrawn in FY2025-26 against {L("WA01","FY2024-25"):,.0f} m³, or <b>{L("IN06","FY2025-26"):.1f} m³</b> per vehicle built. Reuse share is <b>{L("WA06","FY2025-26"):.0f}%</b>.')
