"""Nominal distances and local continuity on drilled top film. Not a load test."""
from copper import sh,R,F,D,read,drills,Point,box
from delta import films
from shapely.ops import nearest_points
import json
assert __debug__
local=box(91.5,-47.1,95,-44.6);halo=local.buffer(2)
pads={p['ref']+'.'+str(p['pin']):Point(p['x'],-p['y']) for p in json.loads((D/'board.json').read_bytes())['pads']}
ends=['C24.1','U12.5'];holes=sh.union_all(drills(True)+drills(False));mask=[m for m in read('gts') if m.intersects(halo)]
foreign=sh.union_all([m for m in mask if not any(m.covers(pads[e]) for e in ends)])
old,new=[raw.intersection(halo).difference(holes) for raw in films(0)]
extra=new.difference(old);lost=old.difference(new)
assert extra.difference(local).area<1e-6 and lost.difference(local).area<1e-6

def clearance(label,a,b,minimum):
    p,q=nearest_points(a,b);v=p.distance(q);assert v>=minimum-1e-7
    print(label,'mm %.7f; compared to %.3f, margin %+.7f'%(v,minimum,v-minimum),'from / to (mm, y down)',[(round(t.x,6),round(-t.y,6)) for t in [p,q]])
for id,cu,changed in [('1r',old,lost),('1s',new,extra)]:
    rail,=[a for a in sh.get_parts(cu)if a.covers(pads['U12.5'])];assert rail.covers(pads['C24.1'])
    rest=sh.union_all([a for a in sh.get_parts(cu) if not a.covers(pads['U12.5'])]);assert changed.difference(rail).area<1e-7
    # Boolean overlays of identical arcs can leave numerical fragments on foreign pads.
    # Isolate the local V33 island and account for all excluded area before distances.
    onrail=changed.intersection(rail).intersection(local)
    res=sh.union_all([a for a in sh.get_parts(onrail) if a.area>1e-9]);excluded=changed.area-res.area
    print(id,'excluded overlay dust mm2',excluded)
    assert abs(excluded)<1e-10 and res.area>.01
    changed=res
    for feature,geom in [('rail in window',rail.intersection(local)),('changed copper',changed)]:
        print(id,feature)
        clearance('other local copper',geom,rest,.15)
        clearance('other mask openings',geom,foreign,.09)
        print('nearest drill mm %.7f'%geom.distance(holes))
    # No layer jumps in this local check. The cuts are applied one at a time.
    for x in [92.9,93.48]:
        blade=box(x-.025,-46.18,x+.025,-45.82)
        broken=rail.difference(blade)
        tied=any(a.covers(pads['U12.5'])and a.covers(pads['C24.1']) for a in sh.get_parts(broken))
        print(id,'blade x',x,'removed mm2 %.7f'%rail.intersection(blade).area,'U12.5 to C24.1 locally joined',tied)
        assert tied, 'a short cut separated the local feed'
exposed=sh.union_all(mask);diff=new.symmetric_difference(old)
print('exposed area changed mm2',diff.intersection(exposed).area)
for k in ends:
    land,=[p for p in json.loads((D/'board.json').read_bytes())['pads'] if p['ref']+'.'+str(p['pin'])==k]
    x,y=pads[k].coords[0];w,h=land['w'],land['h'];rect=box(x-w/2,y-h/2,x+w/2,y+h/2)
    op,=[g for g in mask if g.covers(pads[k])]
    print(k,'land mm2',rect.area,'exposed area mm2',old.intersection(op).area,'->',new.intersection(op).area,'exposed delta outside land mm2',diff.intersection(op).difference(rect).area)
    assert rect.difference(old).area<1e-7 and rect.difference(new).area<1e-7 and rect.difference(op).area<1e-7
assert diff.intersection(foreign).area<1e-7
