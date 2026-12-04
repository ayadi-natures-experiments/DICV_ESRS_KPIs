import sys, csv
csv.field_size_limit(10**9)
fn=sys.argv[1]; n=int(sys.argv[2]) if len(sys.argv)>2 else 3; w=int(sys.argv[3]) if len(sys.argv)>3 else 300
rows=list(csv.reader(open(fn)))
print(len(rows),'rows')
hdr=rows[0]
for i,h in enumerate(hdr): print(i,repr(h[:200]))
for r in rows[1:1+n]:
    print('-----')
    for h,c in zip(hdr,r): print('  ',h[:40],'=>',c[:w])
