"""Fixed-route sensitivity around C5. No copper change. Never edits project files."""
from copper import *
from shapely.affinity import translate
from shapely.ops import nearest_points
b=json.loads((D/'board.json').read_bytes());contacts={q['pin']:q for q in b['pads'] if q['ref']=='C5'}
assert contacts[1]['net']=='V33' and contacts[2]['net']=='GND'
x,y,w,h=json.loads((D/'envelopes.json').read_bytes())['bodies']['U2']
body=box(x-w/2,-y-h/2,x+w/2,-y+h/2)
cu=sh.union_all(list(read('gtl')));pl=drills(True)
p=contacts[1];x,y=p['x'],-p['y'];a,h=p['w']/2,p['h']/2
r=box(x-a,y-h,x+a,y+h);island,=[q for q in cu.geoms if q.covers(Point(x,y))]
others=cu.difference(island)
assert r.buffer(1e-7).covers(r) and island.buffer(1e-7).covers(r)
# Identify the facing conductor independently using numbered ground contacts.
q=contacts[2];gnd,=[k for k in cu.geoms if k.covers(Point(q['x'],-q['y']))]
assert not gnd.intersects(island)
print('x right, y down; C5.1 shift, to U2 nominal body, to C5.2 ground island, to nearest plated bore, bore center, mm')
for dx,dy in [(0,0),(0,-.15),(0,-.20),(-.1,-.22)]:
    move=translate(r,dx,-dy);near=min(pl,key=move.distance);lo,go,dr=[move.distance(o)for o in (body,gnd,near)];print((dx,dy),*(round(i,6) for i in (lo,go,dr)),(round(near.centroid.x,4),round(-near.centroid.y,4)))
    assert abs(go-move.distance(others))<1e-6
    if dy==0: assert lo<1 and go>.15
    if dy==-.20:assert lo>1 and go<.15
    if dx<0:assert dr<.20
