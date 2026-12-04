# Materiality: pick a topic, see what is needed against what DICV holds. Executed inside build_dash.py before matcard.
NEED = ('Material (group)', 'Mandatory (ESRS 2)', 'Always reported (technical)')
HELD = STN[:3]
SHORT = {'ESRS 2': 'General', 'ESRS E1': 'Climate', 'ESRS E2': 'Pollution', 'ESRS E3': 'Water', 'ESRS E4': 'Biodiversity', 'ESRS E5': 'Circular economy', 'ESRS S1': 'Own workforce', 'ESRS S2': 'Value-chain workers', 'ESRS S3': 'Communities', 'ESRS S4': 'Consumers', 'ESRS G1': 'Conduct'}


def _split(rows):
    need = [r for r in rows if r['materiality'] in NEED]
    return dict(n=len(rows), need=need, rev=sum(1 for r in rows if r['materiality'] == 'Review: group not material, DICV risks found'), nn=sum(1 for r in rows if r['materiality'] == 'Not material (group)'),
                held=sum(1 for r in need if r['dicv_status'] in HELD), gap=sum(1 for r in need if r['dicv_status'] == STN[3]), by=[sum(1 for r in need if r['dicv_status'] == k) for k in STN])


def _row(label, sub, rows, mx):
    s = _split(rows); nd = len(s['need'])
    segs = ''.join(f'<i style="width:{v / mx * 100:.2f}%;background:{c}" data-tip="{E(label)}|{k}|{v} of {nd} needed datapoints"></i>' for (k, c), v in zip(STS, s['by']) if v)
    rev = f'<span class="mrv" data-tip="{E(label)}|Review: group says not material, DICV risks found|{s["rev"]} datapoints not counted as needed">+{s["rev"]} to review</span>' if s['rev'] else ''
    pc = f'{s["held"] / nd * 100:.0f}%' if nd else '–'
    return (f'<div class="mr2"><div class="mr2l"{stdtip(sub)}><b>{E(label)}</b><small>{E(sub)}</small></div><div class="mr2b">{segs or "<em>nothing needed</em>"}</div>'
            f'<div class="mr2n"><b>{s["held"]}</b> of {nd} with evidence<small>{pc}{" · " + str(s["gap"]) + " with no data" if nd else ""}</small>{rev}</div></div>')


def _stats(rows):
    s = _split(rows); nd = len(s['need'])
    cells = [('Needed', nd, 'Material, mandatory and always-reported datapoints', NAVY), ('With evidence', s['held'], 'Needed datapoints with a DICV figure or written evidence', SIG), ('No DICV data', s['gap'], 'Needed datapoints with nothing on file', '#8B8B8B'), ('To review', s['rev'], 'Group says not material but a DICV risk exists', PEACH), ('Not needed', s['nn'], 'Group says not material', '#D6D6D6')]
    return '<div class="mst">' + ''.join(f'<div data-tip="{E(l)}|{E(d)}"><b>{v}</b><span>{l}</span></div>' for l, v, d, c in cells) + '</div>'


def _view(key, rows, groups):
    mx = max(len(_split(rs)['need']) for _, _, rs in groups) or 1
    leg = '<div class="lg">' + ''.join(f'<span><i style="background:{c}"></i>{k}</span>' for k, c in STS) + '</div>'
    return (f'<div class="mv" data-m="{key}">{_stats(rows)}{leg}<div class="mr2g">' + ''.join(_row(l, s, rs, mx) for l, s, rs in groups) + '</div></div>')


_views = [_view('all', cov, [(SHORT[s], s.replace('ESRS ', ''), [r for r in cov if r['standard'] == s]) for s in stds])]
for s in stds:
    rs_ = [r for r in cov if r['standard'] == s]; drs = list(dict.fromkeys(r['dr'] for r in rs_))
    _views.append(_view(s.replace('ESRS ', ''), rs_, [(d, next(r['dr_title'] for r in rs_ if r['dr'] == d), [r for r in rs_ if r['dr'] == d]) for d in drs]))
_sw = ('<div class="mpills" role="group" aria-label="Pick a topic">' + '<button class="pillb on" data-mt="all" aria-pressed="true" data-tip="All topics|Total across all 11 ESRS standards">All topics · total</button>'
       + ''.join(f'<button class="pillb" data-mt="{s.replace("ESRS ", "")}" aria-pressed="false" data-tip="{E(s.replace("ESRS ", "") + " · " + _STDX[s][0])}|{E(_STDX[s][1])} {len(_split([r for r in cov if r["standard"] == s])["need"])} needed datapoints">{s.replace("ESRS ", "")} {SHORT[s]}</button>' for s in stds) + '</div>')
MAT_SEL = ('<div class="panel mtw" data-mt="all"><div class="pt"><span>Needed against held · pick a topic</span></div>'
           '<p class="legend-note" style="margin:0 0 8px">Each bar is the datapoints a topic needs (material, mandatory or always reported), coloured by what DICV holds. Pick a topic to see its disclosure requirements; All topics adds them up.</p>'
           + _sw + ''.join(_views) + '</div>')
