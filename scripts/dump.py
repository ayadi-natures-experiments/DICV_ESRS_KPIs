import sys, openpyxl, csv, os, re
src, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
for ws in wb.worksheets:
    fn = os.path.join(outdir, re.sub(r'[^A-Za-z0-9]+','_',ws.title)+'.csv')
    with open(fn,'w',newline='') as f:
        w = csv.writer(f)
        for row in ws.iter_rows(values_only=True):
            row=list(row)
            while row and row[-1] is None: row.pop()
            if row: w.writerow(['' if c is None else c for c in row])
