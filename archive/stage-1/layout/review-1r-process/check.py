"""Recheck reported front-film features on frozen controls and 1r. No board writes."""
from pathlib import Path
import collections, csv, hashlib, itertools, json, subprocess, sys
import gerbonara as g
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

assert __debug__
P = Path(__file__).resolve().parent.parent if len(sys.argv)==1 else Path(sys.argv[1]).resolve()
PINS = {'i': 'e186d374e7113a24b65d75997a4f255db6458098486793ab4cfeaa981865e0eb', 'k': '5b77cf4a8817d01c5827bc0065bd78e5b431c8b929016bef23829ab6b08914dc', 'r': '244a91362734156422e6e1711c5584c2b114dfdaac710e8f605e77602462e2a0'}
TARGETS = [{(92.5,46),(93,45.5)}, {(92.6,46.4),(93.3,45.7)}]

def verify(root, pin):
    assert hashlib.sha256((root/'SHA256SUMS').read_bytes()).hexdigest()==pin
    subprocess.run(['sha256sum','--strict','--quiet','-c','SHA256SUMS'],cwd=root,check=True)


def measure(root):
    board=json.loads((root/'board.json').read_bytes())
    routes=json.loads((root/'routes.json').read_bytes())
    owners=[]
    for ends in TARGETS:
        ids=[i for i,t in enumerate(routes) if any({tuple(p[:2]),tuple(q[:2])}==ends and p[2]==q[2]==0
             for p,q in itertools.pairwise(t['path']))]
        assert ids
        for i in ids:
            t=routes[i]
            assert t['net']=='V33' and t['width']==.32
            assert all(board['pads'][t[k]]['net']=='V33'for k in ('a','b'))
        owners.append(ids)
    film=g.GerberFile.open(root/'review/film/cart-F_Cu.gtl')
    cuts=[]; tracks=[]; lands={}; window=Point(92.775,-45.975).buffer(.55)
    for obj in film.objects:
        for a in obj.to_primitives(g.MM):
            assert a.polarity_dark
            typ=type(a).__name__
            if typ=='Rectangle':
                assert not a.rotation
                lands[round(a.x,5),round(-a.y,5)]=tuple(sorted((round(a.w,5),round(a.h,5))))
                geom=box(a.x-a.w/2,a.y-a.h/2,a.x+a.w/2,a.y+a.h/2)
            elif typ=='Line':
                line=LineString([(a.x1,a.y1),(a.x2,a.y2)])
                geom=line.buffer(a.width/2,quad_segs=100)
                if {(round(x,5),round(-y,5))for x,y in line.coords} in TARGETS:
                    tracks.append((line,a.width))
            elif typ=='Circle':geom=Point(a.x,a.y).buffer(a.r,quad_segs=100)
            elif typ=='ArcPoly':
                assert not any(c is not None for c in a.arc_centers)
                poly=Polygon(a.outline);geom=poly.buffer(0);assert abs(poly.area-geom.area)<1e-7
            elif typ=='Arc':
                assert (a.cx,-a.cy) in ([(3,3),(126,3),(126,81)] if root.name=='stage-1-i' else [(5,5),(125,5),(125,79)])
                assert Point(a.cx,a.cy).distance(Point(a.x1,a.y1))+a.width/2<1
                continue
            else:raise ValueError(typ)
            if geom.intersects(window):cuts.append(geom)
    (l,w),(m,t)=tracks;assert w==t==.32
    gap=l.distance(m)-(w+t)/2
    copper=unary_union(cuts)
    # Scan perpendicular to both diagonals. Confirm an actual open channel, not just two close primitives.
    samples=[]
    for x in [92.71,92.74,92.775,92.81,92.85]:
        y=x-46.8;scan=LineString([(x-.11,-y+.11),(x+.11,-y-.11)])
        assert window.covers(scan) and all(copper.covers(Point(c)) for c in scan.coords)
        opening=scan.difference(copper);assert opening.geom_type=='LineString'
        samples.append(opening.length);assert abs(opening.length-gap)<1e-6
    sizes=collections.Counter((p['ref'],*lands[(p['x'],p['y'])]) for p in board['pads']
        if p['ref'] in ('U2','U3') and int(p['pin'])<=dict(U2=20,U3=10)[p['ref']])
    assert sum(sizes.values())==30
    print(root.name,'V33 route indices',owners,'cross sections mm',[round(v,8) for v in samples])
    print('channel mm %.8f; margin vs 0.25 mm %+.8f'%(gap,gap-.25))
    print('peripheral lands (ref, width, length):',sorted(sizes.items()))
    return gap, sizes

for rev,pin in PINS.items():
    root=P/('stage-1-'+rev);verify(root,pin)
    gap,sizes=measure(root)
    assert 0<gap<.25 and sum(v for (part,w,h),v in sizes.items() if w<.25)==30
    verify(root,pin)
print('HOLD: reproduced both dimensional conflicts on all frozen revisions. Not a release check.')
