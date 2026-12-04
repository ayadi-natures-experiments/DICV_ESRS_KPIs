import sys, csv, collections, os
csv.field_size_limit(10**9)
d=sys.argv[1]
for fn in sorted(os.listdir(d)):
    rows=list(csv.reader(open(os.path.join(d,fn))))
    if not rows: continue
    h=rows[0]; body=rows[1:]
    print('\n=====',fn,len(body),'rows')
    for i,name in enumerate(h):
        vals=[r[i] for r in body if i<len(r) and r[i]!='']
        if not vals: print(f'  [{i}] {name}: EMPTY'); continue
        c=collections.Counter(vals)
        nums=[]
        try: nums=[float(v) for v in vals]
        except: pass
        if nums and len(c)>12:
            print(f'  [{i}] {name}: n={len(vals)} num sum={sum(nums):.4g} min={min(nums):.4g} max={max(nums):.4g}')
        elif len(c)<=12:
            print(f'  [{i}] {name}: n={len(vals)} {dict(c.most_common(12))}')
        else:
            print(f'  [{i}] {name}: n={len(vals)} distinct={len(c)} e.g. {[k[:40] for k,_ in c.most_common(4)]}')
