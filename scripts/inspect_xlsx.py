import sys, openpyxl
for p in sys.argv[1:]:
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    print("=====", p)
    for ws in wb.worksheets:
        print("--- sheet:", ws.title, ws.max_row, ws.max_column)
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if i >= 6: break
            print([ (str(c)[:60] if c is not None else None) for c in row][:40])
