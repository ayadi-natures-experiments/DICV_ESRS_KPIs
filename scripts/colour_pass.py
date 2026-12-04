"""Colour pass for the Snowkap dashboard: build_snowkap.orig -> build_snowkap.py, splicing in scripts/parts/*."""
import re, os
D = os.path.dirname(os.path.abspath(__file__))
part = lambda n: open(os.path.join(D, 'parts', n), encoding='utf-8').read()
s = open(os.path.join(D, 'build_snowkap.orig'), encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    assert a in s, 'missing: ' + a[:90]
    s = s.replace(a, b, n)

# palette and helpers
rep("YA, YB = '#B7B7B7', '#222222'", part('palette.py.txt'))
rep("YS = [('2024', YA), ('2025', YB)]\n", ""); rep("FYS = [('FY2024-25', YA), ('FY2025-26', YB)]\n", "")
i = s.index("def stack100"); j = s.index("# ------------------------------------------------------------------ data for charts")
s = s[:i] + part('stack100.py.txt') + s[j + len("# ------------------------------------------------------------------ data for charts\n"):]
s = s.replace("in (PAPER, MK)", "in LF")
rep("mx = max([v for _, vs in groups for v in vs if v] or [1])", "mx = max([v for grp in groups for v in grp[1] if v] or [1])")
s = s.replace('stroke="{INK}" stroke-width="{1 if series[j][1] in LF else 0}"', 'stroke="#B7B7B7" stroke-width="{1 if series[j][1] in (PAPER, OW) else 0}"')
s = s.replace('stroke="{INK}" stroke-width="{.75 if series[j][1] in LF else 0}"', 'stroke="#B7B7B7" stroke-width="{.75 if series[j][1] in (PAPER, OW) else 0}"')
rep("    for g, vs in groups:\n        gh = len(vs) * 17", "    for grp in groups:\n        g, vs = grp[0], grp[1]; gc = grp[2] if len(grp) > 2 else None\n        gh = len(vs) * 17")
rep('fill="{series[j][1]}" stroke="#B7B7B7" stroke-width="{1 if series[j][1] in (PAPER, OW) else 0}"/>\' + T(lw + w + 7',
    'fill="{gc or series[j][1]}" stroke="#B7B7B7" stroke-width="{1 if (gc or series[j][1]) in (PAPER, OW) else 0}"/>\' + T(lw + w + 7')

# series colours per chart
rep("], YS, 'E1-7 energy", "], Y1S, 'E1-7 energy"); rep("], FYS, 'E1-7 energy", "], Y1F, 'E1-7 energy")
rep("], YS, 'E1-8 emissions", "], Y2S, 'E1-8 emissions"); rep("], FYS, 'E1-8 emissions", "], Y2F, 'E1-8 emissions")
rep("], YS, 'Fugitive", "], Y2S, 'Fugitive"); rep("], YS, 'Hazardous waste by stream'", "], Y3S, 'Hazardous waste by stream'")
rep("ES = [('Fuels (diesel, propane, gasoline)', INK), ('Grid electricity', G2), ('Purchased renewable electricity', SIG), ('On-site solar', MK)]",
    "ES = [('Fuels (diesel, propane, gasoline)', ROSE), ('Grid electricity', PLUM), ('Purchased renewable electricity', MINT7), ('On-site solar', AMB)]")
rep("SS = [('Stationary diesel (engine and R&D testing, DG sets)', INK), ('Propane and process gases', G2), ('Refrigerant top-ups', MK), ('Company vehicles', PAPER)]",
    "SS = [('Stationary diesel (engine and R&D testing, DG sets)', ROSE), ('Propane and process gases', PEACH), ('Refrigerant top-ups', VIO), ('Company vehicles', SKY)]")
rep("[('Hazardous waste', INK)]", "[('Hazardous waste', MINT7)]")
rep("+ [('ALL OTHER STATES', [sum(v for _, v in stt[10:])])], [('Jan-Mar 2026', INK)]", "+ [('ALL OTHER STATES', [sum(v for _, v in stt[10:])], SKY2)], [('Jan-Mar 2026', SKY)]")
rep("[('SUPPLIERS · AS RECORDED', [L('VC11', 'CY2024')]), ('SUPPLIERS · AFTER SCREENING 25 MIS-KEYED ROWS', [L('VC10', 'CY2024')])], [('2024', INK)]",
    "[('SUPPLIERS · AS RECORDED', [L('VC11', 'CY2024')], AMB), ('SUPPLIERS · AFTER SCREENING 25 MIS-KEYED ROWS', [L('VC10', 'CY2024')], MINT7)], [('2024', SKY)]")
rep("STS = [('Quantified', INK), ('Partly quantified', G1), ('Input held, work needed', G2), ('Narrative evidence', MK), ('No DICV data', PAPER)]",
    "STS = [(k, mix(SIG, p)) for k, p in zip(('Quantified', 'Partly quantified', 'Input held, work needed', 'Narrative evidence', 'No DICV data'), STP)]")
rep("MTS = [('Material (group)', INK), ('Mandatory (ESRS 2)', G1), ('Review: group not material, DICV risks found', SIG), ('Not material (group)', MK), ('Always reported (technical)', PAPER)]",
    "MTS = [('Material (group)', MINT7), ('Mandatory (ESRS 2)', SKY), ('Review: group not material, DICV risks found', SIG), ('Not material (group)', PEACH), ('Always reported (technical)', VIO)]")
rep("('No ESRS datapoint in the crossmap', '#FFF4E0')", "('No ESRS datapoint in the crossmap', OW)")
rep("OF {sum(1 for r in cov if r['standard'] == s)}\") for s in stds], STS,", "OF {sum(1 for r in cov if r['standard'] == s)}\", STH[s]) for s in stds], STS,")
rep("OF {r['total']}\") for r in fws], FS,", "OF {r['total']}\", FWH[fi % len(FWH)]) for fi, r in enumerate(fws)], FS,")
rep("c_fw = stack100(", "FWH = [SIG, NAVY, MINT7, SKY, AMB, ROSE, VIO, PLUM, PEACH, RED, WASTE, OR7, MINT]\nc_fw = stack100(")
rep("PF = {'E': INK, 'S': G2, 'G': PAPER}", "PF = {'E': MINT7, 'S': VIO, 'G': SKY}")
a1 = "legend([(YA, 'EARLIER YEAR'), (YB, 'LATER YEAR')])"
rep(a1, "legend([(AMB, 'EARLIER YEAR'), (SIG, 'LATER YEAR')])"); rep(a1, "legend([(PEACH, 'EARLIER YEAR'), (ROSE, 'LATER YEAR')])")
a2 = "legend([(YA, '2024'), (YB, '2025')])"
rep(a2, "legend([(PEACH, '2024'), (ROSE, '2025')])"); rep(a2, "legend([(WASTE, '2024'), (MINT7, '2025')])")

# explorer
rep("""ex += f'<div class="xr"><span""", """ex += f'<div class="xr" style="{rowvars(s_)}"><span""")
rep("""f'<button class="pillb" data-k="{SK[k]}">{E(k.upper())}</button>' for k, _ in STS""", """f'<button class="pillb" data-k="{SK[k]}"><i class="dotc" style="background:{c}"></i>{E(k.upper())}</button>' for k, c in STS""")
rep("""f'<button class="pillb" data-k="{MK_[k]}">{l}</button>'""", """f'<button class="pillb" data-k="{MK_[k]}"><i class="dotc" style="background:{dict(MTS)[k]}"></i>{l}</button>'""")
rep("'ESRS datapoints by standard and group materiality result')", "'ESRS datapoints by standard and group materiality result', rm=250)")
rep("fig('All 359 datapoints', explorer,", "fig('All 359 datapoints · hue is the standard, shade is the DICV data held', explorer,")
rep("   fig('Group materiality result applied to DICV", "   fig('Datapoints by standard · hue is the standard, shade is the DICV data held', c_cov, legend([(c, t) for t, c in STS])),\n   fig('Group materiality result applied to DICV")

# risks
rep("for r in rk:\n    sc = float(r['score']); w = sc * 34; nm = r['risk'].split(' (')[0]\n    b += T(388, y + 12, (r['risk_id'] + ' · ' + nm[:44]).upper(), 'end')",
    "for ri, r in enumerate(rk):\n    sc = float(r['score']); w = sc * 34; nm = r['risk'].split(' (')[0]; nm = nm[:42] + ('…' if len(nm) > 42 else ''); pd = 'data-p=\"' + r['pillar'] + '\"'\n    b += T(388, y + 12, (r['risk_id'] + ' · ' + nm).upper(), 'end', 'lab', pd)")
rep("""f'<rect class="b bx s{"ESG".index(r["pillar"])}" data-s=""", """f'<rect class="b bx rb s{"ESG".index(r["pillar"])}" data-r="{ri}" {pd} data-s=""")
rep("""fill="{PF[r["pillar"]]}" stroke="{INK}" stroke-width="{1 if r["pillar"]=="G" else 0}"/>' + T(400 + w + 8, y + 12, f"{sc:g}  →  {r['esrs_topic'].split(' / ')[0].split(' ')[0]} · {r['primary_dr']}", c='num')""",
    """rx="2" fill="{PF[r["pillar"]]}"/>' + T(400 + w + 8, y + 12, f"{sc:g}  →  {r['esrs_topic'].split(' / ')[0].split(' ')[0]} · {r['primary_dr']}", c='num', extra=pd)""")
rep("c_rk = svg(y, b,", """RD = [dict(id=r['risk_id'], n=r['risk'], p=r['pillar'], lv=r['level'], cat=r['category'], h=r['horizon'], s=r['score'], l=r['likelihood'], i=r['impact'], c=r['certainty'], size=r['size_inr'], topic=r['esrs_topic'], iro=r['iro_type'],
           dr=r['primary_dr'], dps=r['esrs_datapoints'], gri=r['gri'], ifrs=r['ifrs'], fw=r['frameworks_reached'], need=r['dicv_data_needed'], cm=r['comment']) for r in rk]
c_rk = svg(y, b,""")

# fan-out and data-quality builders
i = s.index("mx = '<table class=\"mx\">"); j = s.index("mx += '</tbody></table>'") + len("mx += '</tbody></table>'")
s = s[:i] + part('fanout.py.txt') + s[j:]
i = s.index("fl = '<table><thead>"); j = s.index("filled = collections.defaultdict(list)")
s = s[:i] + part('dq.py.txt') + s[j:]

# page structure
rep("def sec(no, tag, title, sub, *blocks): return f'<section><div", """def sec(no, tag, title, sub, *blocks):
    a, t, tc = ACC[no]
    return f'<section style="--acc:{a};--tint:{t};--tc:{tc}"><div""")
rep("def fig(title, body, lg=''):", part('hero.py.txt') + "def fig(title, body, lg=''):")
i = s.rindex('<div class="top ov">'); j = s.index("for n, k in stats)}</div>", i) + len("for n, k in stats)}</div>")
s = s[:i] + "{HERO}" + s[j:]
rep("""f'<div class="fig tw">{mx}</div>')}""", """f'<div class="fig">{FXF}<div class="tw">{mx}</div></div>')}""")
rep("fig('Risk score → ESRS', c_rk, legend([(INK, 'Environmental'), (G2, 'Social'), (PAPER, 'Governance')])))}",
    "rk_tiles, fig('Risk score → ESRS · click a bar for the detail', rk_chips + c_rk + '<div class=\"xd\" id=\"rkd\"></div>', legend([(MINT7, 'Environmental'), (VIO, 'Social'), (SKY, 'Governance')])))}")
rep("""'<div class="sw" id="sevf"><button class="pillb on" data-sev="">ALL 19</button>""", """dq_tiles + '<div class="sw" id="sevf"><button class="pillb on" data-sev="">ALL 19</button>""")
rep('<div class="foot">', '{CLOSE}\n<div class="foot">')
rep("\nHEAD = ", "\n" + part('jspost.py.txt') + "\nHEAD = ")
rep("\npage = f'''", "\nHEAD = HEAD + HEAD2\npage = f'''")
open(os.path.join(D, 'build_snowkap.py'), 'w', encoding='utf-8').write(s)
print('ok', len(s))
