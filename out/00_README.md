# DICV multi-framework mapping — engine outputs

Run: `sh run.sh <folder with the six input files> <output folder>` (Python 3 + openpyxl).

| File | What it holds |
|---|---|
| 01_metric_ledger.csv | Every DICV metric the engine computes, by period (CY2024, CY2025, CY2026 Jan-May, FY2024-25, FY2025-26), with months of data behind it |
| 02_metric_to_esrs.csv | Each metric or analysis finding → the ESRS (2026) datapoint it answers, with fit (Direct / Derived / Partial / Input / Evidence) |
| 03_multi_framework_map.csv | The same links fanned out to 13 frameworks (ESRS 2026 and 2023, GRI, IFRS S1/S2, VSME and its value-chain cap, SFDR PAI, Pillar 3, Benchmark Regulation, Climate Law, Taxonomy Art. 8, ESRS-40a, EMAS) |
| 04_esrs_datapoint_coverage.csv | All 359 ESRS datapoints with DICV's status and every framework link |
| 05_framework_index.csv | Framework-first view: each GRI / IFRS / VSME / SFDR / Pillar 3 / Taxonomy / EMAS / ESRS disclosure and what DICV holds for it |
| 06_framework_coverage_summary.csv | Counts per framework |
| 07_gap_register.csv | Datapoints not yet quantified, ranked by how many frameworks they feed |
| 08_risk_register_to_esrs.csv | The 28 risks from the exposure analysis mapped to ESRS topics and datapoints |
| 09_data_quality_flags.csv | 19 issues found in the data |
| 10_supplier_rollup.csv | One row per supplier plant (460), calendar 2024 |
| 11_supplier_fields_vs_value_chain_cap.csv | What DICV collects from suppliers vs what the VSME value-chain cap allows |
| 12_dr_code_warnings.csv | ESRS identifiers that changed meaning between 2023 and 2026 |

Mapping judgement lives in `engine/config/` (mapping_rules.csv, risk_rules.csv, framework_overrides.csv, factors.json). Framework links are read from the crossmap, not typed in.

## Materiality (added 3 Dec 2026)
`04_esrs_datapoint_coverage.csv`, `07_gap_register.csv` and the filled datapoint CSV now carry a `materiality` column.
This is the Daimler Truck group's published double materiality result applied to DICV as a provisional estimate (`engine/config/materiality.csv`). It is not a DICV assessment.
- Material (group): the group reports the topic as material.
- Mandatory (ESRS 2) and Always reported (technical): apply whatever the topic result.
- Not material (group): E4, E2-4 and E2-5 (no DICV risk found), G1-5 and G1-6. These are left out of the gap register.
- Review: E3 and S3, and E2-4 where the DICV risk register has a risk pointing at it. The group calls these below its materiality threshold; DICV's own register disagrees.
Group sources: Daimler Truck integrated annual reports FY2024 and FY2025, chapter E (Double materiality assessment). E5, S1, S2, S4, G1-5 and G1-6 come from a third-party summary and should be confirmed against the group report.
