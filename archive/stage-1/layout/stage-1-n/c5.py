"""Measure local gaps on the plotted films. Assumptions: mm; dimensions before fabrication."""
from copper import *
from shapely.ops import nearest_points
from itertools import combinations
import local
assert __debug__
b=json.loads((D/'board.json').read_bytes());local.placement(b)
byid={(p['ref'],p['pin']):p for p in b['pads']}
raw=g.GerberFile.open(next(F.glob('*.gtl')))
rects={(round(o.x,6),round(-o.y,6)):shape(o)for item in raw.objects for o in item.to_primitives(g.MM)if type(o).__name__=='Rectangle'}
def pad(p):return rects[p['x'],p['y']]
def body(r):
    x,y,w,h=json.loads((D/'envelopes.json').read_bytes())['bodies'][r];return box(x-w/2,-y-h/2,x+w/2,-y+h/2)
def extent(r):return sh.union_all([body(r)]+[pad(p)for p in b['pads']if p['ref']==r])
ux,cx=map(extent,['U2','C5']);gap=ux.distance(cx)
p1,p2=[pad(byid['C5',n])for n in [1,2]]
assert abs(gap-local.spacing(b))<1e-6 and gap>=1.20
print('nominal U2 to C5 distance on merged bodies and plotted lands, mm',round(gap,6))
print('closest endpoints (y up):',nearest_points(ux,cx))
# Additional stress, not a vendor tolerance: each envelope grows 0.10 in both axes.
def expanded(r):return sh.union_all([box(x-.1,y-.1,xx+.1,yy+.1)for x,y,xx,yy in [s.bounds for s in [body(r)]+[pad(p) for p in b['pads']if p['ref']==r]]])
stress=expanded('U2').distance(expanded('C5'));print('stress: +/-0.10 mm per component per axis, mm',round(stress,6));assert stress>=1.016
front=sh.union_all(list(read('gtl')));rear=sh.union_all(list(read('gbl')));planes=[sh.union_all(list(read(n)))for n in ('g1','g2')]
openings=list(read('gts'));paste=list(read('gtp'));holes=drills(True)+drills(False)
def touching(layer,p):
    island,=[c for c in layer.geoms if c.covers(p)];return island
for i,p in enumerate([p1,p2],1):
    mask,=[m for m in openings if m.covers(p.centroid)];cut,=[m for m in paste if m.covers(p.centroid)]
    assert mask.covers(p) and (cut.symmetric_difference(p)).area<1e-7
    conductor=touching(front,p.centroid);assert conductor.buffer(1e-7).covers(p)
    foreign=min((c for c in front.geoms if not c.covers(p.centroid)),key=p.distance)
    # All closest bores are round. Use center minus exact radius, not inscribed polygons.
    h=min(holes,key=mask.distance);assert abs(h.bounds[2]-h.bounds[0]-.25)<1e-6
    air=mask.distance(h.centroid)-.125;space=foreign.distance(p)
    print('C5.'+str(i),'other island / opening to bore (mm)',round(space,6),round(air,6),'hole at',round(h.centroid.x,4),round(-h.centroid.y,4))
    assert space>=.20 and air>=.35
    if i==2:
        # Identify the limiting island from the new artwork, including the two back-layer exits.
        assert {key for key,t in byid.items() if foreign.covers(Point(t['x'],-t['y']))}=={('U2',9)}
        assert byid['U2',9]['net']==byid['RN1',3]['net']=='PORT_OK'
        for start,end in [((17.6,-33.5),(18.4,-25)),((16.8,-42),(18.9,-44.8))]:
            assert foreign.covers(Point(start))
            for pt in [start,end]:assert sum(h.covers(Point(pt))for h in drills(True))==1
            assert touching(rear,Point(start)).covers(Point(end))
        q=byid['RN1',3];assert touching(front,Point(18.4,-25)).covers(Point(q['x'],-q['y']))
        print('limiting island: PORT_OK from U2.9 via two rear branches; confirmed RN1.3')
    else:assert conductor.covers(Point(12.85,-42.35))
# Test distinct top islands, same bottom connection, and both plane lands around each barrel.
for x,y,ref in [(14.5,37.5,'R3'),(16.35,38.55,'C5')]:
    at=Point(x,-y);h,=[q for q in holes if q.covers(at)]
    assert abs(h.centroid.distance(at))<1e-6 and abs(h.bounds[2]-h.bounds[0]-.25)<1e-6
    assert min(at.distance(m)for m in openings+paste)-.125>=.35
    assert not any(q.intersects(h)for q in read('gbs'))
    p=byid[ref,2];assert p['net']=='GND'
    r=touching(front,at);assert r.covers(Point(p['x'],-p['y']))
    for layer in [r,rear,*planes]:assert layer.covers(at.buffer(.279))
    for plane in planes:assert touching(plane,at).covers(Point(11.45,-43.15))
    print(ref,'ground drill',x,y,'to front mask opening, mm',round(min(at.distance(m)for m in openings)-.125,6))
assert touching(rear,Point(14.5,-37.5)).covers(Point(16.35,-38.55))
print('metal under the two new drills connects on rear and both planes; see copper.json for continuity after drilling')