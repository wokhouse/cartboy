"""Audit one moved site and remeasure its assembled clearance. No order files."""
import csv,hashlib,json,copy,math
from pathlib import Path
from decimal import Decimal as N
D=Path(__file__).resolve().parent; R=D/'review'
assert __debug__
def raw(q,sha):
    f=(D/q).read_bytes();assert hashlib.sha256(f).hexdigest()==sha;return f
base=json.loads(raw('control/board-1n-gap.json','828e8a003c0e15922988f286aa0759b635a818b9b2f5a187a7dd7e0b1e848c51'))
b=json.loads(raw('board.json','c5bfa2ea01ba504f2289d7fbf1a8e5471bc6bfef11c643edd54a2ce21f8fc9d9'))
a=json.loads(raw('control/routes-1n-gap.json','1ad386cd57f0c9851b1e558a781f29d0eebd1f3f8bae6694b14e6602fac625f8'))
c=json.loads(raw('routes.json','b2410774dfc72f815333050ed6e481ba234adcb84489b706cc3b6a9fa332e643'))
p=base['parts']['U41'];assert p['y']==58.5 and len(p['pads'])==14
p['y']=58.3
for i in p['pads']:
    pad=base['pads'][i];assert pad['ref']=='U41';pad['y']=round(pad['y']-.2,4)
assert base==b
changes=[]
def barrels(t):return [(x,y)for (x,y,s),(xx,yy,z)in zip(t,t[1:])if s!=z]
for j,(old,now)in enumerate(zip(a,c,strict=True)):
    own=any(k in p['pads']for k in (old['a'],old['b']))
    if not own:assert old==now;continue
    f,l=old.pop('path'),now.pop('path');assert old==now
    assert barrels(f)==barrels(l) and f!=l
    assert [q for q in f if q[-1]]==[q for q in l if q[-1]]
    assert all(81.35<=x<=86.4 and 56<=y<=60.25 and z==0 for x,y,z in set(map(tuple,f))^set(map(tuple,l)))
    changes.append(j)
print('changed only U41 y coordinate and its leads. No net, pin, via or rear routing change. Front rows:',changes)
assert len(changes)==15
if __import__('sys').argv[1:]==['--geometry-only']:raise SystemExit(0)
prior=raw('control/family-1n-gap.csv','d5bbb2f3c49c53fb672fbe99092516f684889aa224a9f722249f0bd5a7a45c4c')
def table(src):
    rows=list(csv.DictReader(src.decode().splitlines()));idx={(t['a'],t['b']):t for t in rows}
    assert len(rows)==len(idx)==11026;return idx
bad=table(prior);fitted=table((R/'family-spacing.csv').read_bytes());assert bad.keys()==fitted.keys()
assert [k for k,r in bad.items() if N(r['margin_mm'])<0]==[('U28','U41')]
for k,t in fitted.items():
    assert N(t['margin_mm'])>=0
    if 'U41'not in k:assert t==bad[k]
for before,t in [(True,bad),(False,fitted)]:
    row=t['U28','U41'];assert N(row['gap_mm'])==(N('0.95')if before else N('1.15'))
    assert N(row['stricter_mm'])==N('1.016')
    print('trial'if before else '1n','U28-U41 gap / stricter recommendation / nominal margin mm',row['gap_mm'],row['stricter_mm'],row['margin_mm'])
