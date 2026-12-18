"""Plot the actual drilled front copper. Compare exactly two former cut locations."""
import json,sys,hashlib,csv,math
from pathlib import Path
from copper import D,F,R,read,drills,sh,Point,box
from shapely.affinity import rotate,translate
from PIL import Image,ImageDraw,ImageFont
assert __debug__
region=box(60,-57.4,63,-54.85)
cu=sh.union_all([p for p in read('gtl') if p.intersects(region)]).intersection(region)
bores=sh.union_all([h for h in drills(True)if h.intersects(region)])
front=cu.difference(bores);src=Point(60.64,-56);tap=Point(62.5,-57.19)
via=Point(61.72,-56.5) if '--control'not in sys.argv else Point(61.8,-56.51)
active,=[c for c in sh.get_parts(front)if c.covers(src)]
assert active.covers(tap)and active.covers(via)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
if '--control'in sys.argv:
    assert sha(D/'routes.json')=='e7263c2b009f197d808663e8cf889e660ba9e1fe942b536f8698067ed2b8c403'
    print(json.dumps(dict(front=front.wkt,active=active.wkt,board=sha(D/'board.json'),route=sha(D/'routes.json'),artwork={x.name:sha(x)for x in sorted(F.glob('*'))if x.suffix in ('.gtl','.g1','.g2','.gbl','.drl')})))
    sys.exit(0)
assert sha(D/'routes.json')=='e5dc52eeb6ca7f2a945afd40dd7d398421863851e3138a90ca119cbfa5992191'
base=json.loads((D/'control/shared-clip.json').read_bytes());assert base['route']=='e7263c2b009f197d808663e8cf889e660ba9e1fe942b536f8698067ed2b8c403' and base['board']==sha(D/'control/board-1o.json')
# y up on the artwork. Trace direction is -45 degrees, blade transverse.
blades=[translate(rotate(box(-.025,-.13,.025,.13),-45),x,-y)for x,y in [(61.632,56.332),(61.55,56.25)]]
canvas=Image.new('RGB',(2000,1070),'#101922');draw=ImageDraw.Draw(canvas)
def font(size):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',size)
for i,(metal,run,name,testvia)in enumerate([(sh.from_wkt(base['front']),sh.from_wkt(base['active']),'before  /  shared trace',Point(61.8,-56.51)),(front,active,'1r  /  split at the pad',via)]):
    left=50+i*1000
    def xy(p):return (left+(p[0]-60)*300,130+(-p[1]-54.85)*300)
    def render(poly,color):
        for v in sh.get_parts(poly):
            if v.geom_type!='Polygon':continue
            draw.polygon([xy(p)for p in v.exterior.coords],fill=color)
            for h in v.interiors:draw.polygon([xy(p)for p in h.coords],fill='#101922')
    render(metal,'#415469');render(run,'#77e2bf')
    draw.text((left,42),name,font=font(44),fill='#e7edf3');draw.text(xy((60.12,-55.946)),'U23.11',font=font(28),fill='#092f31')
    for j,blade in enumerate(blades):
        net,=[v for v in sh.get_parts(run.difference(blade))if v.covers(src)]
        remaining=sum(net.covers(p)for p in [tap,testvia]);print(i,j+1,'local branches left',remaining,'loss mm2',round(run.intersection(blade).area,6));assert (remaining==0)==(i==0)
        render(blade,'#ff6258')
    if i:
        # Vertical copper section outside the land, before either diagonal.
        import shapely.geometry as geom
        q=geom.LineString([(61.25,-56.35),(61.25,-55.65)])
        a,b=sorted(sh.get_parts(active.intersection(q)),key=lambda p:p.bounds[1]);print('same-net opening at x=61.25 mm',round(a.distance(b),6));assert a.distance(b)>.0799
    draw.text((left,931),'each cut disconnects both readers' if i==0 else 'at least one reader stays connected',font=font(37),fill='#e7edf3')
draw.text((50,1001),'front copper   /   3.0 mm per panel   /   red: two simulated cuts, tested separately',font=font(29),fill='#9fb1c1')
canvas.resize((1400,749),Image.Resampling.LANCZOS).save(R/'split.png')