import csv, json, sys, os
out, dst = sys.argv[1], sys.argv[2]
INPUTS = 'ESRS_Crossmap_v158.xlsx; Daimler_live_data_12_oct.xlsx; Supplier_data_2-Dec-2026.xlsx; Daimler_location_data.xlsx; DICV_value_chain_page_v25.zip'
def rd(fn): return list(csv.DictReader(open(os.path.join(out, fn), encoding='utf-8-sig')))
def n(v):
    try: return float(v)
    except (TypeError, ValueError): return None
def save(name, rows, src):
    json.dump({'rows': rows, 'meta': [{'label': 'Made by', 'value': 'run_engine.py (DICV multi-framework mapping engine)'},
              {'label': 'Engine output', 'value': src}, {'label': 'Inputs', 'value': INPUTS}]},
              open(os.path.join(dst, name + '.json'), 'w'), ensure_ascii=False, allow_nan=False)
    print(name, len(rows), os.path.getsize(os.path.join(dst, name + '.json')))
save('ledger', [dict(metric_id=r['metric_id'], metric=r['metric'], dimension=r['dimension'], period=r['period'], value=n(r['value']), unit=r['unit'],
     boundary=r['boundary'], completeness=n(r['completeness']), key=f"{r['metric_id']}|{r['dimension']}|{r['period']}") for r in rd('01_metric_ledger.csv') if r['value'] != ''], '01_metric_ledger.csv')
save('coverage', [dict(efrag_id=r['efrag_id'].replace('ESRS26_', ''), standard=r['standard'], dr=r['dr'], datapoint=r['datapoint'], status=r['dicv_status'],
     frameworks_fed=n(r['frameworks_fed']), value=n(r['value_CY2025']), unit=r['unit']) for r in rd('04_esrs_datapoint_coverage.csv')], '04_esrs_datapoint_coverage.csv')
save('fanout', [dict(key=r['rule_id'] + '|' + r['framework'], rule_id=r['rule_id'], source=r['source'], fit=r['fit'], efrag_id=r['efrag_id'].replace('ESRS26_', ''),
     datapoint=r['esrs_datapoint'], framework=r['framework'], link=r['link'], link_status=r['link_status'], reference=r['framework_reference'],
     value=n(r['value_CY2025']) if r['value_CY2025'] != '' else (n(r['value_FY2025-26']) if r['value_FY2025-26'] != '' else n(r['value_CY2024'])),
     value_period='CY2025' if r['value_CY2025'] != '' else ('FY2025-26' if r['value_FY2025-26'] != '' else 'CY2024'), unit=r['unit'])
     for r in rd('03_multi_framework_map.csv') if r['source_type'] == 'metric' and r['fit'] in ('Direct', 'Derived', 'Partial', 'Input')], '03_multi_framework_map.csv')
save('frameworks', [dict(framework=r['framework'], quantified=n(r['Quantified']), partly=n(r['Partly quantified']), input=n(r['Input held, work needed']),
     narrative=n(r['Narrative evidence']), none=n(r['No DICV data']), no_esrs=n(r['No ESRS datapoint']), total=n(r['total']))
     for r in rd('06_framework_coverage_summary.csv') if r['unit_counted'] == 'disclosures'], '06_framework_coverage_summary.csv')
save('gaps', [dict(efrag_id=r['efrag_id'].replace('ESRS26_', ''), standard=r['standard'], dr=r['dr'], datapoint=r['datapoint'], score=n(r['priority_score']),
     status=r['dicv_status'], needed=r['what_is_needed'], finance=r['feeds_sustainable_finance'], also=r['also_maps_to']) for r in rd('07_gap_register.csv')], '07_gap_register.csv')
save('risks', [dict(risk_id=r['risk_id'], risk=r['risk'], pillar=r['pillar'], level=r['level'], score=n(r['score']), likelihood=n(r['likelihood']), impact=n(r['impact']),
     certainty=r['certainty'], topic=r['esrs_topic'], iro_type=r['iro_type'], primary_dr=r['primary_dr'], datapoints=r['esrs_datapoints'], size=r['size_inr'])
     for r in rd('08_risk_register_to_esrs.csv')], '08_risk_register_to_esrs.csv')
save('flags', [dict(flag_id=r['flag_id'], area=r['area'], sheet=r['sheet'], severity=r['severity'], issue=r['issue'], detail=r['detail']) for r in rd('09_data_quality_flags.csv')], '09_data_quality_flags.csv')
