# Section 13: every place the client files and the raw files disagree, with the sheets to check.
# Exec'd into build_dash.py's namespace. Reads the client OneDrive zip and the raw CSVs; builds marked copies of the source sheets as downloads.
import zipfile as _zf, io as _io, base64 as _b64, os as _os2, csv as _csv2, collections as _col2
import openpyxl as _ox
from openpyxl.styles import PatternFill as _PF, Font as _Fo
from openpyxl.comments import Comment as _Cm

_CZ = '/mnt/user-data/uploads/e89b8c5d-OneDrive_2026-12-03.zip'
_ZP = 'Daimler Project Data/'
_P_TRK = _ZP + "ESG KPI Tracker/Sustainability KPIs 2026 - Updated till Aug'26_0809.xlsx"
_P_CAL = _ZP + 'ESG KPI Tracker/Data for calculation of KPIs.xlsx'
_P_EIC = _ZP + 'Data Shared By Daimler/Data_040626/Energy Intensity calculation.xlsx'
_P_SPL = _ZP + 'Data Shared By Daimler/Power Consumption - Electricity Split-up Jan 2023 till Jul 2026.xlsx'
_P_HR = _ZP + 'Data Shared By Daimler/Social & Governance_consolidated 2024.xlsx'
_YEL = _PF('solid', fgColor='FFE066')
_zin = _zf.ZipFile(_CZ) if _os2.path.exists(_CZ) else None


def _wbx(path, data_only):
    return _ox.load_workbook(_io.BytesIO(_zin.read(path)), data_only=data_only)


def _val(path, sheet, cell):
    return _wbx(path, True)[sheet][cell].value


def _mark(wb, marks):
    for sh, rng, note in marks:
        ws = wb[sh]; cells = ws[rng]
        cells = [c for row in cells for c in row] if isinstance(cells, tuple) else [cells]
        for i, c in enumerate(cells):
            c.fill = _YEL; c.font = _Fo(bold=True)
            if i == 0: c.comment = _Cm(note, 'Snowkap')


def _xlsx_bytes(wb):
    b = _io.BytesIO(); wb.save(b); return b.getvalue()


VF = {}   # key -> (file name, bytes, what is marked)


def _client_copy(key, path, marks, nm):
    if not _zin: return
    wb = _wbx(path, False); _mark(wb, marks)
    VF[key] = (nm, _xlsx_bytes(wb), '; '.join(f'{s} {r}' for s, r, _ in marks))


def _csv_copy(key, rows, hdr, mark_rows, nm, note, sheet='Sheet1'):
    wb = _ox.Workbook(); ws = wb.active; ws.title = sheet; ws.append(hdr)
    for r in rows: ws.append(r)
    for rr in mark_rows:
        for c in ws[rr]: c.fill = _YEL
    ws[f'A{mark_rows[0]}'].comment = _Cm(note, 'Snowkap') if mark_rows else None
    for c in ws[1]: c.font = _Fo(bold=True)
    VF[key] = (nm, _xlsx_bytes(wb), note)


# ---- energy (KPI 6) ------------------------------------------------------------------------------------------------
_MN = ['January', 'February', 'March', 'April', 'May']
_cal = _wbx(_P_EIC, True)['Sheet1'] if _zin else None
_calrows = {}
if _cal:
    for r in range(2, _cal.max_row + 1):
        y, m, src = _cal.cell(r, 1).value, _cal.cell(r, 2).value, _cal.cell(r, 3).value
        if y == 2026 and m in _MN: _calrows[(m, src)] = (r, _cal.cell(r, 6).value)
_trk_e = _wbx(_P_CAL, True)['Energy intensity'] if _zin else None
_spl = _wbx(_P_SPL, True)['2026'] if _zin else None
_trkk = _wbx(_P_TRK, True)['Sheet1'] if _zin else None
EV = []   # one dict per month
for i, mn in enumerate(_MN):
    d = {'m': mn[:3]}
    d['veh'] = PRODm.get((2026, i + 1))
    d['trk'] = _trk_e.cell(i + 2, 2).value if i < 4 and _trk_e else None; d['trk_c'] = f'B{i + 2}'
    for k in ('Electricity', 'Propane', 'PNG', 'Diesel'): d[k] = _calrows.get((mn, k), (None, None))[1]; d[k + '_r'] = _calrows.get((mn, k), (None, None))[0]
    d['spl'] = _spl.cell(10, i + 2).value if _spl else None; d['spl_c'] = f'{"BCDEF"[i]}10'
    d['ours'] = EN[(2026, i + 1)] * 1000
    d['sum'] = sum(d[k] for k in ('Electricity', 'Propane', 'PNG', 'Diesel')) if d['PNG'] else None
    EV.append(d)
if _zin:
    _mk = [('Energy intensity', 'B2:B5', 'Tracker energy in kWh. The figure rebuilt from the raw files is 325 to 434 MWh a month lower; see section 13.')]
    _client_copy('trk_calc', _P_CAL, _mk + [('Scope 1 -2026', 'D24:D25', 'Propane and PNG emissions in t CO2e. PNG is in no raw fuel file.'), ('Scope 1 -2026', 'D30', 'Total Scope 1 in the client sheet.'),
                 ('Water intensity', 'B2:B5', 'Tracker water in kl. Matches neither raw water file.')], 'Data for calculation of KPIs - marked.xlsx')
    _client_copy('eic', _P_EIC, [('Sheet1', f'F{EV[0]["PNG_r"]}', 'PNG energy, January. No raw fuel file carries PNG.')] +
                 [('Sheet1', f'F{e["PNG_r"]}', 'PNG energy. Not in the raw fuel files.') for e in EV[1:]] +
                 [('Sheet1', f'F{e["Electricity_r"]}', 'Client electricity. About 1% above the split-up file.') for e in EV], 'Energy Intensity calculation - marked.xlsx')
    _client_copy('spl', _P_SPL, [('2026', 'B10:F10', 'Total electricity by month: what the engine uses. Lower than Energy Intensity calculation.xlsx (Sheet1, column F) by 22 to 35 MWh a month.')], 'Electricity Split-up - marked.xlsx')
    _client_copy('trk', _P_TRK, [('Sheet1', 'I3:Q3', 'KPI 2 Jan to May year to date (I3 Jan, K3 Feb, M3 Mar, O3 Apr, Q3 May).'), ('Sheet1', 'I7:Q7', 'KPI 6 year to date. S7, U7 and W7 repeat May for Jun to Aug.'),
                 ('Sheet1', 'I10:Q10', 'KPI 9 year to date.'), ('Sheet1', 'I15:W15', 'KPI 14 gender diversity. 10.4 to 11% against the 2024 HR sheet 9.9%.')], 'Sustainability KPIs 2026 - marked.xlsx')
    _client_copy('hr', _P_HR, [('Social-HR', 'D3:D4', 'Male 2,008 and female 221 give 9.9% women in 2024.')], 'Social and Governance 2024 - marked.xlsx')
# ---- raw fuel files, 2026 rows marked --------------------------------------------------------------------------------
def _raw_marked(fn, key, nm, note):
    h, b = rd(fn); yi = h.index('year'); mn = [m for m in _MN]
    rows, mk = [], []
    for n, r in enumerate(b, start=2):
        rows.append(r)
        if r[yi] == '2026' and r[h.index('month')] in mn: mk.append(n)
    if mk: _csv_copy(key, rows, h, mk, nm, note)
_raw_marked('FuelStationaryCombustion.csv', 'raw_stat', 'Raw fuel stationary combustion - marked.xlsx', 'January to May 2026 rows. Diesel only: there is no natural gas (PNG) line.')
_raw_marked('Fuel_Auxiliary.csv', 'raw_aux', 'Raw fuel auxiliary - marked.xlsx', 'January to May 2026 rows. Propane, argon-CO2 and acetylene only: there is no natural gas (PNG) line.')
# ---- water ----------------------------------------------------------------------------------------------------------
_UP = '/mnt/user-data/uploads/'
_WD = [r for r in _csv2.reader(open(_UP + 'ab82a086-Snowkap_Water_Withdrawal_02122026Water_Withdrawal.csv', encoding='utf-8-sig'))] if _os2.path.exists(_UP + 'ab82a086-Snowkap_Water_Withdrawal_02122026Water_Withdrawal.csv') else []
_WU = [r for r in _csv2.reader(open(_UP + '1af99487-Snowkap_Water_Use_and_Utilization_021226Water_Use__Utilization.csv', encoding='utf-8-sig'))] if _os2.path.exists(_UP + '1af99487-Snowkap_Water_Use_and_Utilization_021226Water_Use__Utilization.csv') else []
_wmark = lambda tab, ci, mi: [n for n, r in enumerate(tab, start=1) if n > 3 and r[ci] == '2026' and r[mi] in _MN[:4]]
if _WD:
    _csv_copy('wd', _WD[1:], _WD[0], [n - 0 for n in _wmark(_WD, 3, 4)], 'Raw water withdrawal - marked.xlsx', 'January to April 2026 rows: 21,897 / 24,756 / 25,433 / 21,855 kl in total. The tracker holds 16,507 / 18,975 / 22,133 / 19,278.')
    # the first row is the header, so spreadsheet row = csv row number
if _WU:
    _csv_copy('wu', _WU[1:], _WU[0], [n for n in _wmark(_WU, 3, 4)], 'Raw water use - marked.xlsx', 'January to April 2026 rows: 37,196 / 41,571 / 42,828 / 38,091 kl in total. The tracker holds 16,507 / 18,975 / 22,133 / 19,278.')
# pond water: withdrawn (Harvested water) against used (Harvested Water)
_W, _U = _col2.defaultdict(float), _col2.defaultdict(float)
if _WD:
    wh = _WD[0]
    for r in _WD[3:]:
        if r[wh.index('Water Source Sub-Type')] == 'Harvested water': _W[(r[3], r[4])] += float(r[wh.index('Total Water Withdrawal')] or 0)
if _WU:
    uh = _WU[0]
    for r in _WU[3:]:
        if r[uh.index('Water Type')] == 'Harvested Water': _U[(r[3], r[uh.index('Reporting Month')])] += float(r[uh.index('Quantity of Water Used')] or 0)
_MA = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
_PD = [(k, _W[k], _U.get(k)) for k in sorted(_W, key=lambda k: (k[0], _MA.index(k[1])))]
# ---- helpers for html -----------------------------------------------------------------------------------------------
def _n(v, d=0): return '' if v is None else f'{v:,.{d}f}'
def _dl(key, label=None):
    if key not in VF: return ''
    nm, by, note = VF[key]
    return f'<a class="btn sm vdl" download="{E(nm)}" href="data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,{_b64.b64encode(by).decode()}" data-tip="{E(nm + "|" + note)}">{E(label or nm)}</a>'
def _td(v, hl=False, cls='n'): return f'<td class="{cls}{" vh" if hl else ""}">{v}</td>'
_where = lambda s: f'<span class="vw">{E(s)}</span>'

# energy table
def _etab():
    hd = ['Month', 'Vehicles', 'Tracker kWh', 'Electricity', 'Propane', 'PNG', 'Diesel', 'Sum of the four lines', 'Electricity (split-up)', 'All energy, rebuilt by the engine', 'Tracker minus rebuilt']
    wh = ['', 'Production_Daimler.xlsx › monthly vehicles built', 'Data for calculation of KPIs.xlsx › Energy intensity › B2:B5', 'Energy Intensity calculation.xlsx › Sheet1 › F74, F78, F82, F86, F90', 'same file and sheet › propane rows 73 to 93', 'same file and sheet › PNG rows 76, 80, 84, 88, 92', 'same file and sheet › diesel rows 73 to 93', 'added up from the four lines to the left', 'Power Consumption - Electricity Split-up Jan 2023 till Jul 2026.xlsx › 2026 › B10:F10', 'Daimler_live_data_12_oct.xlsx › FuelStationaryCombustion, Fuel_Auxiliary, FuelMobileCombustion, with the split-up electricity', '']
    t = '<thead><tr>' + ''.join(f'<th>{E(h)}</th>' for h in hd) + '</tr><tr class="vwr">' + ''.join(f'<th>{E(w)}</th>' for w in wh) + '</tr></thead><tbody>'
    for e in EV:
        gap = (e['trk'] - e['ours']) if e['trk'] else None
        t += '<tr>' + f'<td>{e["m"]} 2026</td>' + _td(_n(e['veh'])) + _td(_n(e['trk']) if e['trk'] else 'not in the tracker yet') + _td(_n(e['Electricity']), True) + _td(_n(e['Propane'])) + _td(_n(e['PNG']), True) + _td(_n(e['Diesel'])) + \
             _td(_n(e['sum'])) + _td(_n(e['spl']), True) + _td(_n(e['ours'])) + _td(_n(gap) if gap else '', True) + '</tr>'
    return '<div class="tw"><table class="st vt">' + t + '</tbody></table></div>'

# emissions table: tracker running total against ours (cumulative)
_sc_m = {k: sum(d.get(k, 0) for d in s1) for k in [(2026, m) for m in range(1, 6)]}
_cum = 0; _etr = []
for i in range(5):
    _cum += _sc_m[(2026, i + 1)]; _etr.append(_cum)
_trk_s = [_trkk[f'{c}3'].value for c in ('I', 'K', 'M', 'O', 'Q')] if _trkk else [None] * 5
def _stab():
    t = '<thead><tr><th>Year to date</th><th>Tracker kt CO2e</th><th>Rebuilt by the engine, kt CO2e (Scope 1; Scope 2 market-based is zero)</th><th>Tracker minus rebuilt, t</th></tr><tr class="vwr"><th></th><th>Sustainability KPIs 2026 - Updated till Aug\'26_0809.xlsx › Sheet1 › row 3 (I3, K3, M3, O3, Q3)</th><th>Daimler_live_data_12_oct.xlsx › FuelStationaryCombustion, Fuel_Auxiliary, FuelMobileCombustion, Fugitive</th><th></th></tr></thead><tbody>'
    for i, (mn, a, b) in enumerate(zip(_MN, _trk_s, _etr)):
        t += f'<tr><td>to {mn[:3]} 2026 <span class="vw">{"IKMOQ"[i]}3</span></td>' + _td(f'{a:.2f}' if a is not None else '') + _td(f'{b / 1000:.3f}') + _td(_n((a * 1000 - b) if a is not None else None), True) + '</tr>'
    pn = _val(_P_CAL, 'Scope 1 -2026', 'D25') if _zin else None; pp = _val(_P_CAL, 'Scope 1 -2026', 'D24') if _zin else None; tt = _val(_P_CAL, 'Scope 1 -2026', 'D30') if _zin else None
    t += '</tbody></table></div>'
    t2 = ('<div class="tw"><table class="st vt"><thead><tr><th>Client Scope 1 sheet line</th><th>t CO2e</th><th>Where</th><th>In the raw files?</th></tr></thead><tbody>' +
          f'<tr><td>Piped natural gas (PNG)</td>{_td(_n(pn, 1), True)}<td>Data for calculation of KPIs.xlsx › Scope 1 -2026 › D25</td><td>No. No natural gas line in any raw fuel file.</td></tr>' +
          f'<tr><td>Propane</td>{_td(_n(pp, 1))}<td>Data for calculation of KPIs.xlsx › Scope 1 -2026 › D24</td><td>Yes, Fuel_Auxiliary (Jan to May 2026: 72.9 t of propane).</td></tr>' +
          f'<tr><td>Total Scope 1 in the client sheet</td>{_td(_n(tt, 1))}<td>Data for calculation of KPIs.xlsx › Scope 1 -2026 › D30</td><td>The figure rebuilt from the raw files is lower by about the PNG line.</td></tr></tbody></table></div>')
    return '<div class="tw"><table class="st vt">' + t + t2
# water table
_trw = _wbx(_P_CAL, True)['Water intensity'] if _zin else None
def _wtab():
    hd = ['Month', 'Tracker kl', 'Raw: water withdrawn kl', 'Raw: water used kl', 'Tracker as share of withdrawn', 'Tracker as share of used']
    wh = ['', 'Data for calculation of KPIs.xlsx › Water intensity › B2:B5', 'Snowkap_Water_Withdrawal_02122026Water_Withdrawal.csv › column K Total Water Withdrawal', 'Snowkap_Water_Use_and_Utilization_021226Water_Use__Utilization.csv › column I Quantity of Water Used', '', '']
    t = '<thead><tr>' + ''.join(f'<th>{h}</th>' for h in hd) + '</tr><tr class="vwr">' + ''.join(f'<th>{E(w)}</th>' for w in wh) + '</tr></thead><tbody>'
    for i in range(4):
        a = _trw.cell(i + 2, 2).value if _trw else None; w_, u_ = WWm.get((2026, i + 1)), WUm.get((2026, i + 1))
        t += f'<tr><td>{_MN[i][:3]} 2026</td>' + _td(_n(a), True) + _td(_n(w_), True) + _td(_n(u_), True) + _td(f'{a / w_ * 100:.0f}%') + _td(f'{a / u_ * 100:.0f}%') + '</tr>'
    t += '</tbody></table></div>'
    return '<div class="tw"><table class="st vt">' + t
# pond water table
def _ptab():
    bad = [(k, w_, u_) for k, w_, u_ in _PD if (u_ is not None and abs(w_ - u_) >= 1)]
    nouse = [k for k, w_, u_ in _PD if u_ is None]
    t = '<div class="tw"><table class="st vt"><thead><tr><th>Month</th><th>Pond water withdrawn kl</th><th>Pond water used kl</th><th>Difference kl</th></tr><tr class="vwr"><th></th><th>Snowkap_Water_Withdrawal_02122026Water_Withdrawal.csv › column K, rows with Harvested water</th><th>Snowkap_Water_Use_and_Utilization_021226Water_Use__Utilization.csv › column I, rows with Harvested Water</th><th></th></tr></thead><tbody>'
    for k, w_, u_ in bad: t += f'<tr><td>{k[1][:3]} {k[0]}</td>' + _td(_n(w_), True) + _td(_n(u_), True) + _td(_n(w_ - u_), True) + '</tr>'
    t += f'<tr><td>{len(nouse)} months, {nouse[0][1][:3]} {nouse[0][0]} to {nouse[-1][1][:3]} {nouse[-1][0]}</td><td class="n">{_n(sum(_W[k] for k in nouse))}</td><td class="n vh">no pond water use recorded</td><td class="n"></td></tr></tbody></table></div>' if nouse else '</tbody></table></div>'
    return t


# ---- the register -----------------------------------------------------------------------------------------------------
_hrw = _wbx(_P_HR, True)['Social-HR'] if _zin else None
_men, _wom = (_hrw['D3'].value, _hrw['D4'].value) if _hrw else (None, None)
_gap_e = [e['trk'] - e['ours'] for e in EV if e['trk']]
_pngk = sum(e['PNG'] for e in EV if e['PNG']) / 1000
_elg = [e['Electricity'] - e['spl'] for e in EV]
_wsum = lambda D: sum(D.get((2026, i + 1), 0) for i in range(4))
_t14 = [(_trkk[f'{c}15'].value) for c in ('I', 'K', 'M', 'O', 'Q')] if _trkk else []
_jan_x = EV[0]['sum'] - EV[0]['trk'] if EV[0]['sum'] and EV[0]['trk'] else None
_dqd = {r['flag_id']: r['detail'] for r in flags}
REG = [
 ('Energy intensity', 'KPI 6', 'All energy, Jan to Apr 2026', 'Tracker', f'{_n(EV[0]["trk"] / 1000)} to {_n(EV[2]["trk"] / 1000)} MWh a month', 'Rebuilt from raw files', f'{_n(EV[0]["ours"] / 1000)} to {_n(EV[2]["ours"] / 1000)} MWh a month',
  f'{_n(min(_gap_e) / 1000)} to {_n(max(_gap_e) / 1000)} MWh a month', 'Piped natural gas (PNG) is in the client sheets and in no raw fuel file. It is about {0} MWh a month.'.format(_n(_pngk / 5)), ('trk_calc', 'eic', 'raw_stat', 'raw_aux'), 'open'),
 ('Energy intensity', 'KPI 6', 'Electricity, Jan to Apr 2026', 'Client energy sheet', f'{_n(EV[0]["Electricity"] / 1000)} MWh in Jan', 'Split-up file', f'{_n(EV[0]["spl"] / 1000)} MWh in Jan',
  f'{_n(min(_elg[:4]) / 1000)} to {_n(max(_elg[:4]) / 1000)} MWh a month (about 1%)', 'Energy Intensity calculation.xlsx and the Electricity Split-up file give different electricity for the same months. The engine’s rebuild uses the split-up file. The client should say which is right.', ('eic', 'spl'), 'open'),
 ('Energy intensity', 'KPI 6', 'January: tracker against the client’s own lines', 'Client lines added', f'{_n(EV[0]["sum"])} kWh', 'Tracker', f'{_n(EV[0]["trk"])} kWh', f'{_n(_jan_x)} kWh', 'Feb to Apr add up to the tracker to the kWh. January does not. A small slip inside the client’s files.', ('eic', 'trk_calc'), 'open'),
 ('Energy intensity', 'KPI 6', 'Jun to Aug 2026', 'Tracker', 'repeats May’s 1,668 kWh per vehicle', 'Client energy sheet', 'holds June to September energy', 'May repeated for 3 months', 'The tracker has not been updated past May for this KPI. The line on the chart is carried forward, not measured.', ('trk',), 'open'),
 ('Emissions', 'KPI 2', 'Scope 1+2, Jan to May 2026', 'Tracker', f'{_trk_s[4]:.2f} kt CO2e', 'Rebuilt from raw files', f'{_etr[4] / 1000:.2f} kt CO2e', f'{(_trk_s[4] * 1000 - _etr[4]):,.0f} t', 'The Scope 1 -2026 sheet in Data for calculation of KPIs.xlsx books PNG (305.8 t) and the raw fuel files have none. Scope 2 market-based is zero on both sides.', ('trk_calc', 'trk', 'raw_stat'), 'open'),
 ('Water', 'KPI 9', 'Water, Jan to Apr 2026', 'Tracker', f'{_n(sum(_trw.cell(i, 2).value for i in range(2, 6)))} kl' if _trw else '', 'Raw files', f'{_n(_wsum(WWm))} kl withdrawn; {_n(_wsum(WUm))} kl used',
  'tracker below both', 'The tracker fits neither raw water file, and the share is not constant month to month, so the source of its figure is not found. The client should name the meter.', ('trk_calc', 'wd', 'wu'), 'open'),
 ('Gender', 'KPI 14', 'Women in the workforce', 'Tracker 2026', f'{min(v for v in _t14 if isinstance(v, (int, float))) * 100:.1f} to {max(v for v in _t14 if isinstance(v, (int, float))) * 100:.1f}%' if _t14 else '', 'HR sheet 2024', f'{_wom / (_wom + _men) * 100:.1f}% ({_wom} of {_wom + _men:,})' if _wom else '', 'about 1 point',
  'Different years, so part of the gap may be real change. The headcount behind the tracker is not in the files. The tracker also carries “TBC” for May on both gender KPIs.', ('trk', 'hr'), 'open'),
 ('Water', 'Pond water', 'Withdrawn against used', 'Withdrawal file', 'Jul 2025: 32,954 kl; Mar 2026: 25,433 kl', 'Use file', 'Jul 2025: 19,912 kl; Mar 2026: 25,453 kl', 'Jul 2025: 13,042 kl', 'Pond water should be the same on both sides. Thirteen months from 2024 and Jan 2025 have no use line at all.', ('wd', 'wu'), 'open'),
 ('Water', 'Third-party water', 'Jun to Sep 2026', 'Withdrawal file', '56,705 kl withdrawn', 'Use file', 'no line for it', '56,705 kl', 'Third-party water has no recorded use, so where it goes is unknown.', ('wd', 'wu'), 'open'),
 ('Waste', 'Hazardous waste', 'Generated against disposed', 'Generated', '2024: 408.0 t; 2025: 336.7 t', 'Disposed', '2024: 372.4 t; 2025: 339.6 t', '35.7 t on site in 2024', 'About 32.7 t generated since Jan 2024 is still not shown as disposed. Files: Waste Generated V3 and the 2024 and 2025 hazardous waste sheets in the zip. The totals are not marked.', (), 'open'),
 ('Scope 3', 'Inbound road', 'Scope 3.4 method', 'GLEC method', '2,135 t CO2e, Jan to Mar', 'Fuel method', '947 t CO2e, Jan and Feb', 'different months, different method', 'Three methods in one client workbook give different totals. The one behind the reported figure needs confirming. Not marked: Data_040626 / Scope 3.4 - Emission Calculation.', (), 'open'),
]
SHORT = {'trk_calc': 'Data for calculation of KPIs.xlsx', 'eic': 'Energy Intensity calculation.xlsx', 'spl': 'Electricity Split-up.xlsx', 'trk': 'Sustainability KPIs 2026.xlsx', 'hr': 'Social & Governance 2024.xlsx', 'raw_stat': 'Live data: FuelStationaryCombustion', 'raw_aux': 'Live data: Fuel_Auxiliary', 'wd': 'Water Withdrawal.csv', 'wu': 'Water Use.csv', 'qa': 'QA workbook'}

_SPL = ['https://snowkap-my.sharepoint.com/:f:/p/devu/IgD0Arv98zdaSIiJuwMCv7DBAQrGGxUkLCoDftXsJxq8URo?e=nbiAgQ', 'https://snowkap-my.sharepoint.com/:x:/p/devu/IQCzwDKNf-4VRr3kO5ZA8effAW7qbCTBsHLedWH3WlYGmR0', 'https://snowkap-my.sharepoint.com/:x:/p/devu/IQAdSLPMZg-HQ5S284QeVWzsATKHeGV-chU0W_FSlW7AIH4']
_PRE = 'Devu’s drive (OneDrive_2026-12-03.zip) › Daimler Project Data'
def _lk(t):
    h = E(t); pre = E(_PRE)
    return h.replace(pre, f'<a href="{_SPL[0]}" target="_blank" rel="noopener">{pre}</a>', 1) if h.startswith(pre) else h

from urllib.parse import quote as _q
_SB = 'https://snowkap-my.sharepoint.com/personal/devu_snowkap_com/_layouts/15/onedrive.aspx'
_RT = '/personal/devu_snowkap_com/Documents/Daimler Project Data'
_VID = '713bc1e0-9c56-4485-a138-c8d0af1e36f2'
def _fu(folder, fname=None):
    fp = _RT + '/' + folder.replace(' › ', '/')
    if fname is None:
        return f'{_SB}?id={_q(fp, safe="")}&viewid={_VID}&ga=1'
    return f'{_SB}?id={_q(fp + "/" + fname, safe="")}&parent={_q(fp, safe="")}&ga=1'
_FT = 'ESG KPI Tracker'
_FD = 'Data Shared By Daimler'
_FE = 'Data Shared By Daimler › Data_040626'
_FW = 'Waste'
_FS = 'Data Shared By Daimler › Data_040626 › Data Shared _040626'
_UP = 'uploaded in the chat, not in the zip'
_TRK = "Sustainability KPIs 2026 - Updated till Aug'26_0809.xlsx"
_DFC = 'Data for calculation of KPIs.xlsx'
_EIC = 'Energy Intensity calculation.xlsx'
_SPLF = 'Power Consumption - Electricity Split-up Jan 2023 till Jul 2026.xlsx'
_WDF = 'Snowkap_Water_Withdrawal_02122026Water_Withdrawal.csv'
_WUF = 'Snowkap_Water_Use_and_Utilization_021226Water_Use__Utilization.csv'
# each side: a list of (file, sheet and cells, folder)
SRC2 = [
 ([(_DFC, 'Energy intensity › B2:B5 (total kWh, Jan to Apr)', _FT)],
  [('Daimler_live_data_12_oct.xlsx', 'FuelStationaryCombustion, Fuel_Auxiliary, FuelMobileCombustion (fuel rows)', _UP), (_SPLF, '2026 › B10:E10 (electricity)', _FD), ('Production_Daimler.xlsx', 'vehicles built per month', _UP)]),
 ([(_EIC, 'Sheet1 › F74, F78, F82, F86, F90 (electricity, Jan to May)', _FE)],
  [(_SPLF, '2026 › B10:F10 (total electricity, Jan to May)', _FD)]),
 ([(_EIC, 'Sheet1 › rows 74 to 77 (January lines, added up)', _FE)],
  [(_DFC, 'Energy intensity › B2 (January total)', _FT)]),
 ([(_TRK, 'Sheet1 › S7, U7, W7 (KPI 6, Jun to Aug)', _FT)],
  [(_EIC, 'Sheet1 › row 94 onward (June to September lines)', _FE)]),
 ([(_TRK, 'Sheet1 › Q3 (KPI 2, May)', _FT), (_DFC, 'Scope 1 -2026 › D25 (natural gas, 305.8 t), D30 (total)', _FT)],
  [('Daimler_live_data_12_oct.xlsx', 'FuelStationaryCombustion, Fuel_Auxiliary, FuelMobileCombustion, Fugitive (emission rows)', _UP), (_SPLF, '2026 › B10:F10 (Scope 2)', _FD)]),
 ([(_DFC, 'Water intensity › B2:B5 (Jan to Apr)', _FT)],
  [(_WDF, 'no sheets (csv) › column K “Total Water Withdrawal”, 2026 rows for Jan to Apr', _UP), (_WUF, 'no sheets (csv) › column I “Quantity of Water Used”, 2026 rows for Jan to Apr', _UP)]),
 ([(_TRK, 'Sheet1 › I15, K15, M15, O15, Q15 (KPI 14, Jan to May)', _FT)],
  [('Social & Governance_consolidated 2024.xlsx', 'Social-HR › D3 (male 2,008), D4 (female 221)', _FD)]),
 ([(_WDF, 'no sheets (csv) › row 69 (Jul 2025) and row 95 (Mar 2026), column K, Harvested water', _UP)],
  [(_WUF, 'no sheets (csv) › row 9 (Jul 2025) and row 77 (Mar 2026), column I, Harvested Water', _UP)]),
 ([(_WDF, 'no sheets (csv) › column K, Third-party Water: rows 80 to 83 and 108 to 110 (Jun to Sep 2026)', _UP)],
  [(_WUF, 'no sheets (csv) › column G “Water Type”: no Third-party line for 2026', _UP)]),
 ([('S3.Waste_Generated_Daimler_V3.xlsx', 'Waste Generated › column G = Hazardous, column I “Quantity Generated”, 2024 and 2025', _UP)],
  [('WasteDataTracking_Daimler_Jan-Dec 2024_11 June.xlsx', 'Waste Produced Data (note the trailing space in the name) › column F quantity, hazardous codes in column C', _FW), ('WasteDataTracking_Daimler_Jan-Dec 2025_11 june.xlsx', 'Waste Produced Data › column F quantity, hazardous codes in column C', _FW)]),
 ([('Scope 3.4 - Emission Calculation- Jan - mar 2026.xlsx', 'Inbound_Road_GLEC › column W “Total W2W emissions”, summed over the numbered rows (about 1,000 rows)', _FS)],
  [('Scope 3.4 - Emission Calculation- Jan - mar 2026.xlsx', 'Inbound_Road_Fuel based › X1 (947.49) and AA6', _FS)]),
]
def _side(items):
    o = ''
    for f, sc, fo in items:
        if fo.startswith('uploaded'):
            fh = f'<b>{E(f)}</b>'; fl = E(fo)
        else:
            fh = f'<a href="{E(_fu(fo, f))}" target="_blank" rel="noopener"><b>{E(f)}</b></a>'
            fl = f'<a href="{E(_fu(fo))}" target="_blank" rel="noopener">{E(fo)}</a>'
        o += f'<div class="vsrc">{fh} › {E(sc)}<br><span class="vs">folder: {fl}</span></div>'
    return o
# the working rule from the review meeting: where two figures conflict, use the higher one, or the separately added total where one can be computed
USED = [
 'Tracker (higher). For Feb to Apr it equals the four client lines added up.',
 'Energy Intensity calculation.xlsx (higher). The engine’s rebuild still uses the split-up file; not changed.',
 'The four January lines added up, 3,648,005 kWh (higher, and the separately added total).',
 'Energy Intensity calculation.xlsx, row 94 onward: measured months, not the repeated 1,668.',
 'Tracker (higher). It includes natural gas, which no raw file carries.',
 'Raw files (higher): 93,941 kl withdrawn, 159,686 kl used. Which one the tracker should match is open.',
 'Tracker 2026 (higher). The 2024 HR sheet is a different year.',
 'Withdrawal file for Jul 2025 (32,954 kl); use file for Mar 2026 (25,453 kl).',
 'Withdrawal file (56,705 kl): the only figure.',
 'Generated (higher): 408.0 t in 2024, 336.7 t in 2025.',
 'GLEC method (higher): 2,135 t, Jan to Mar. The fuel method covers two months only.',
]
_rows = ''
for i, (area, kpi, what, la, lv, ra, rv, gap, why, files, _) in enumerate(REG, start=1):
    fl = ' '.join(_dl(k, SHORT[k]) for k in files) or '<span class="vw">No marked copy for this one.</span>'
    _rb = '<div class="vw">Rebuilt by the engine from these files:</div>' if i in (1, 5) else ''
    _rows += (f'<article class="dsc"><header class="dsch"><span class="dscn">{i}</span><div class="dsct"><b>{E(area)}</b> <span class="vw">{E(kpi)}</span><div>{E(what)}</div></div><div class="dscg"><small>Gap</small>{E(gap)}</div></header>'
              f'<div class="dsss"><div class="dss"><h6>One side · file › sheet › cells</h6>{_side(SRC2[i - 1][0])}<div class="dsv">{E(lv)}</div></div>'
              f'<div class="dss"><h6>Other side · file › sheet › cells</h6>{_rb}{_side(SRC2[i - 1][1])}<div class="dsv">{E(rv)}</div></div></div>'
              f'<div class="dsff"><div><h6>Figure used · the higher figure, or the added total</h6><b>{E(USED[i - 1])}</b></div><div><h6>Cause, or what is unknown</h6>{E(why)}</div></div>'
              f'<div class="dsd"><h6>Sheets, marked</h6>{fl}</div></article>')
REG_HTML = '<div class="dscs">' + _rows + '</div>'
CHK = [('Vehicles built', 'Jan to May 2026 match the production file and the tracker, month by month.'),
       ('KPI 11 hazardous waste to landfill', 'Zero on both sides.'),
       ('Electricity, engine against the split-up file', 'Identical for Jan to May 2026 (2,421,916 / 2,715,739 / 3,144,685 / 2,976,002 / 3,038,423 kWh).'),
       ('Diesel and propane', 'Client sheet and raw files agree within conversion factors: January diesel 52,702 L against 46,048 L stationary plus 6,713 L company-car diesel, and propane 16 t against 15.7 t.'),
       ('Feb to Apr energy', 'The client’s four lines add up to the tracker to the kWh.')]
CHK_HTML = '<ul class="kbul vchk">' + ''.join(f'<li><b>{E(a)}.</b> {E(b)}</li>' for a, b in CHK) + '</ul>'
if _os2.path.exists('/home/claude/work/DICV_data_QA_tracker_vs_raw.xlsx'): VF['qa'] = ('DICV data QA - tracker against raw.xlsx', open('/home/claude/work/DICV_data_QA_tracker_vs_raw.xlsx', 'rb').read(), 'The same checks in one workbook: file, sheet and cell for every figure.')
_allf = ''.join(f'<li>{_dl(k)} <span class="vw">{E(VF[k][2])}</span></li>' for k in VF)
FILES_HTML = f'<ul class="vfl">{_allf}</ul>'


_SPL = ['https://snowkap-my.sharepoint.com/:f:/p/devu/IgD0Arv98zdaSIiJuwMCv7DBAQrGGxUkLCoDftXsJxq8URo?e=nbiAgQ', 'https://snowkap-my.sharepoint.com/:x:/p/devu/IQCzwDKNf-4VRr3kO5ZA8effAW7qbCTBsHLedWH3WlYGmR0', 'https://snowkap-my.sharepoint.com/:x:/p/devu/IQAdSLPMZg-HQ5S284QeVWzsATKHeGV-chU0W_FSlW7AIH4']
_SRC = [
 ('KPI tracker (client)', "Sustainability KPIs 2026 - Updated till Aug'26_0809.xlsx", 'Devu’s drive', 'Daimler Project Data › ESG KPI Tracker', 'Sheet1: row 3 (KPI 2), 7 (KPI 6), 10 (KPI 9), 15 (KPI 14)', 'The tracker values on the KPI cards'),
 ('Tracker calculation sheets (client)', 'Data for calculation of KPIs.xlsx', 'Devu’s drive', 'Daimler Project Data › ESG KPI Tracker', 'Energy intensity, Scope 1 -2026, Water intensity', 'Where the tracker figures for energy, Scope 1 and water are built'),
 ('Energy build-up (client)', 'Energy Intensity calculation.xlsx', 'Devu’s drive', 'Daimler Project Data › Data Shared By Daimler › Data_040626', 'Sheet1', 'Monthly electricity, propane, natural gas (PNG) and diesel in kWh'),
 ('Electricity by source (client)', 'Power Consumption - Electricity Split-up Jan 2023 till Jul 2026.xlsx', 'Devu’s drive', 'Daimler Project Data › Data Shared By Daimler', '2026 (row 10 = total)', 'The electricity the engine uses'),
 ('HR headcount 2024 (client)', 'Social & Governance_consolidated 2024.xlsx', 'Devu’s drive', 'Daimler Project Data › Data Shared By Daimler', 'Social-HR (D3 male, D4 female)', 'Women in the workforce, 2024'),
 ('Waste disposal tracking (client)', 'WasteDataTracking_Daimler_Jan-Dec 2024_11 June.xlsx and …2025_11 june.xlsx', 'Devu’s drive', 'Daimler Project Data › Waste', 'monthly sheets', 'What was disposed, and by which route'),
 ('Scope 3.4 workbook (client)', 'Scope 3.4 - Emission Calculation- Jan - mar 2026.xlsx', 'Devu’s drive', 'Daimler Project Data › Data Shared By Daimler › Data_040626 › Data Shared _040626', 'GLEC and fuel-method sheets', 'The three inbound transport methods'),
 ('Raw fuel, fugitive, electricity and renewables', 'Daimler_live_data_12_oct.xlsx', 'Uploaded in the chat', 'not in Devu’s drive zip', 'FuelStationaryCombustion, Fuel_Auxiliary, FuelMobileCombustion, Fugitive, Grid electricity, ppa_renewable, Captive_Technology_Renewable', 'The raw fuel and emission rows the engine rebuilds energy and Scope 1 from'),
 ('Raw production', 'Production_Daimler.xlsx', 'Uploaded in the chat', 'not in Devu’s drive zip', 'monthly vehicles built', 'Vehicles built, the denominator of the per-vehicle KPIs'),
 ('Raw water withdrawal', 'Snowkap_Water_Withdrawal_02122026Water_Withdrawal.csv', 'Uploaded in the chat', 'not in Devu’s drive zip', 'one sheet; Total Water Withdrawal, Source of Water Withdrawal', 'Water taken in, by source'),
 ('Raw water use', 'Snowkap_Water_Use_and_Utilization_021226Water_Use__Utilization.csv', 'Uploaded in the chat', 'not in Devu’s drive zip', 'one sheet; Quantity of Water Used, Water Type', 'Water used on site, by type'),
 ('Raw waste generated', 'S3.Waste_Generated_Daimler_V3.xlsx and Waste_Generated_Non-hazardous_v3.xlsx', 'Uploaded in the chat', 'not in Devu’s drive zip', 'monthly tonnes', 'Hazardous and non-hazardous waste generated'),
]
def _srow(a_, b, c, d, e, f):
    fo = d.replace('Daimler Project Data › ', '')
    if c.startswith('Devu'):
        fn = b if ' and ' not in b else None
        fh = f'<a href="{E(_fu(fo, fn))}" target="_blank" rel="noopener">{E(b)}</a>' if fn else E(b)
        dh = f'<a href="{E(_fu(fo))}" target="_blank" rel="noopener">{E(d)}</a>'
    else:
        fh, dh = E(b), E(d)
    return f'<tr><td><b>{E(a_)}</b></td><td>{fh}</td><td>{E(c)}</td><td>{dh}</td><td>{E(e)}</td><td>{E(f)}</td></tr>'
SRC_HTML = ('<div class="tw"><table class="st vt vsr"><thead><tr><th>Called in this section</th><th>File</th><th>Where it came from</th><th>Folder</th><th>Sheets and cells used</th><th>Used for</th></tr></thead><tbody>' +
            ''.join(_srow(a_, b, c, d, e, f) for a_, b, c, d, e, f in _SRC) +
            '</tbody></table></div><p class="vw" style="margin-top:8px">All of Devu’s drive: <a href="' + _SB + '?id=' + _q(_RT, safe='') + '&viewid=' + _VID + '&ga=1' + '" target="_blank" rel="noopener">Daimler Project Data</a>. Also searched for natural gas (PNG) and found none: Data Shared By Daimler › Stationary Combustion_point of consump_Jan 2025 to May 2026.xlsx, Mobile Combustion_Jan 24 to Ma 26.xlsx and Prod. Volume Jan 24 to May 26.xlsx.</p>')


# ---- CSV downloads for the three review lists --------------------------------------------------------------------------
import io as _io
def _csvt(h, rows):
    o = _io.StringIO(); w = csv.writer(o, lineterminator='\n'); w.writerow(h); w.writerows(rows); return o.getvalue()
def _sd(items):
    f = ' | '.join(i[0] for i in items); sc = ' | '.join(f'{i[0]} › {i[1]}' for i in items); fo = ' | '.join(i[2] for i in items)
    lk = ' | '.join((_fu(i[2], i[0]) if not i[2].startswith('uploaded') else 'uploaded in the chat, not in the zip') for i in items)
    return f, sc, fo, lk
_pr = []
for _i, (area, kpi, what, la, lv, ra, rv, gap, why, files, _s) in enumerate(REG, start=1):
    lf, ls, lfo, llk = _sd(SRC2[_i - 1][0]); rf, rs, rfo, rlk = _sd(SRC2[_i - 1][1])
    _pr.append([_i, area, kpi, what, gap, lf, ls, lfo, llk, lv, rf, rs, rfo, rlk, rv, USED[_i - 1], why, ' | '.join(SHORT[k] for k in files) or 'no marked copy'])
_CSV_PROB = _csvt(['no', 'area', 'kpi', 'what_disagrees', 'gap', 'one_side_file', 'one_side_file_sheet_cells', 'one_side_folder', 'one_side_link', 'one_side_value', 'other_side_file', 'other_side_file_sheet_cells', 'other_side_folder', 'other_side_link', 'other_side_value', 'figure_used', 'cause_or_what_is_unknown', 'marked_copies_in_dashboard'], _pr)
_CSV_DEC = _csvt(['no', 'decision_needed', 'what_it_affects_and_why'], [[i + 1, t, d] for i, (t, d) in enumerate(NEXT)])
_CSV_REV = _csvt(['efrag_id', 'standard', 'disclosure_requirement', 'datapoint', 'dicv_status', 'group_materiality', 'basis_for_review'],
                 [[r['efrag_id'], r['standard'], r['dr'] + ' · ' + r['dr_title'], r['datapoint'], r['dicv_status'], r['materiality'], r['materiality_basis']] for r in cov if r['materiality'].startswith('Review')])
