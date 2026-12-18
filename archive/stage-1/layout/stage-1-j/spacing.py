"""Post-build assembly space and slot screen, not production limits or a yield model."""
from copper import *
from itertools import combinations
from collections import Counter
from decimal import Decimal as N
import math
b=json.loads((D/'board.json').read_bytes());env=json.loads((D/'envelopes.json').read_bytes())['bodies']
inv=json.loads((D/'inventory.json').read_bytes());case={k:inv[v['code']]['case'] for k,v in b['parts'].items()if v['code'] and not v['hold']}
qfn={k for k,t in case.items() if t.startswith('WQFN')};passive={k for k,t in case.items() if t in ('0402','0603','0805')}
assert qfn==set('U2 U10 U11 U27 U28 U38'.split())
# Use the union of individual pad rectangles and modeled body, not the empty corners of a combined box.
rects={}
for o in g.GerberFile.open(next(F.glob('*.gtl'))).objects:
    for q in o.to_primitives(g.MM):
        if type(q).__name__=='Rectangle':rects[round(q.x,6),round(-q.y,6)]=shape(q)
body={};land={};both={}
for k in qfn|passive:
    x,y,w,h=env[k];body[k]=box(x-w/2,-y-h/2,x+w/2,-y+h/2)
    land[k]=sh.union_all([rects[q['x'],q['y']]for q in b['pads'] if q['ref']==k]);both[k]=land[k].union(body[k])
items=[]
for u,p in combinations(sorted(both),2):
    if not {u,p}&qfn:continue
    if p in qfn and u not in qfn:u,p=p,u
    a,c,t=[round(pool[u].distance(pool[p]),6)for pool in (body,land,both)]
    items.append((t,u,p,a,c))
items.sort();assert len(items)==len(qfn)*len(passive)+math.comb(len(qfn),2)
with (R/'spacing.csv').open('w',newline='')as stream:
    w=csv.writer(stream);w.writerow(['body_or_land_mm','package','neighbor','body_only_mm','land_only_mm']);w.writerows(items)
print('WQFN, chip, compared pairs:',len(qfn),len(passive),len(items));print('under recommended 1 mm on body or land union:',[it for it in items if it[0]<1]);print('under 1 mm on bodies only:',sum(it[3]<1 for it in items))
print('also under 40 mil, not under 1 mm:',[it for it in items if 1<=it[0]<1.016])
pth=drills(True);npth=drills(False);paste=list(read('gtp'));mask=list(read('gts'))
print('nominal J1 locator to copper gap from axial dimensions (not polygon approx):', N('6.86')-N('1.14')/2-N('5.79')-N('0.60')/2)
for h in pth:
    if h.area<.06:continue
    slot,=[q for q in b['pads'] if q.get('slot') and h.covers(Point(q['x'],-q['y']))]
    d=slot['slot'];u,v=round((slot['w']-d[0])/2,6),round((slot['h']-d[1])/2,6)
    assert round(h.bounds[2]-h.bounds[0],5)==d[0] and round(h.bounds[3]-h.bounds[1],5)==d[1]
    assert (u,v)==(.19,.19) and d[1]>=.5 and d[0]>=2*d[1]
    assert not any(h.intersects(a)for a in paste)
    print('J1',slot['pin'],'PTH length x width, ring end/side, no paste:',*d,u,v)
f=Counter()
for q in paste:
    x,y,w,h=q.bounds;pair=tuple(sorted([round(w-x,5),round(h-y,5)]))
    if q.area/(.125*q.length)<.66:f[pair]+=1
print('cut groups below .66 at .125',sorted(f.items()))
print('minimum aspect at .125:',round(min(min(p.bounds[2]-p.bounds[0],p.bounds[3]-p.bounds[1])for p in paste)/.125,6))
for board in [False,True]:
    for phase,group in [('bores',drills(board))]:print('min paste to',phase,'plated',board,sh.union_all(group).distance(sh.union_all(paste)))
