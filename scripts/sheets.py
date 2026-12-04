import sys, openpyxl
for p in sys.argv[1:]:
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    print("=====", p.split('/')[-1])
    for ws in wb.worksheets:
        n=0; hdr=None
        for i,row in enumerate(ws.iter_rows(values_only=True)):
            if i==0: hdr=[c for c in row if c is not None]
            if any(c is not None for c in row): n+=1
        print(f"  {ws.title!r}: rows={n} hdrcols={len(hdr) if hdr else 0}")
