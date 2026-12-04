import json, sys, os
dash, outp = sys.argv[1], sys.argv[2]
D = {n: json.load(open(f'{dash}/{n}.json'))['rows'] for n in ('ledger', 'coverage', 'fanout', 'frameworks', 'gaps', 'risks', 'flags')}
for r in D['gaps']: r.pop('needed', None)
tpl = open(os.path.join(os.path.dirname(__file__), 'dash_template.html'), encoding='utf-8').read()
open(outp, 'w', encoding='utf-8').write(tpl.replace('/*DATA*/', json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')))
print(os.path.getsize(outp))
