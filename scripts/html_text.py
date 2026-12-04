import sys, re, html
s=open(sys.argv[1],encoding='utf-8',errors='replace').read()
print(len(s))
s2=re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>','',s)
t=re.sub(r'(?s)<[^>]+>','\n',s2)
t=html.unescape(t)
lines=[l.strip() for l in t.split('\n')]
lines=[l for l in lines if l]
open(sys.argv[2],'w').write('\n'.join(lines))
print(len(lines), sum(len(l) for l in lines))
