"""Review-only views. Millimetres, component side, +x right, +y down. No production files."""
import csv,itertools,math,sys,json,html
from pathlib import Path
from shapely import Point,Polygon,box,affinity
from shapely.ops import unary_union
from xml.etree import ElementTree as ET
P=Path(__file__).resolve().parent
if not __debug__:raise SystemExit('Do not use -O')

def rect(x,y,w,h,ch=0):
    a,b=x-w/2,y-h/2
    return Polygon([(a+ch,b),(a+w,b),(a+w,b+h),(a,b+h),(a,b+ch)]) if ch else box(a,b,a+w,b+h)
def disk(x,y,d):return Point(x,y).buffer(d/2,quad_segs=256)
def gaps(v):return min((round(v[i].distance(v[j]),7),i,j)for i,j in itertools.combinations(v,2))
def cross(a,b):return min((round(x.distance(y),7),i,j)for i,x in a.items()for j,y in b.items())
def ratios(s,t):return s.area/(s.length*t)

def old():
    # Do not assign hidden terminals by copying a bottom view. Land drawing only.
    xy={s:rect(x,1.575,w,.6) for s,x,w in [('L',-.65,.4),('M',0,.3),('R',.65,.4)]}
    ring=disk(0,0,1.45)-disk(0,0,.95)
    webs=unary_union([affinity.rotate(rect(0,0,3,.2),angle) for angle in (45,-45)])
    four=(ring-webs).geoms
    return dict(xy,annulus=ring),dict(xy,**{f'S{i}':s for i,s in enumerate(four,1)}),{'bore':disk(0,0,.5)}

def new():
    # qfn as mounted: reflect table 1 bottom view vertically; check the absent NW peg.
    copper={}
    for i in range(3):
        copper[str(i+1)]=rect(-2.825,i-1,.75,.4)
        copper[str(11-i)]=rect(2.825,i-1,.75,.4)
    for i in range(5):
        copper[str(16-i)]=rect(i-2,-2.075,.4,.75)
        copper[str(4+i)]=rect(i-2,2.075,.4,.75)
    paste=copper.copy()
    for k,sgn in [('N',-1),('S',1)]:
        copper[k]=rect(0,sgn*.85,1.8,.9,.30 if sgn<0 else 0)
        # upper cut bevel is pictured but not dimensioned; .25 is a review assumption
        paste[k]=rect(0,sgn*.85,1.6,.7,.25 if sgn<0 else 0)
    return copper,paste,{k:disk(x,y,.7) for k,x,y in [('SW',-3.65,2.15),('SE',3.65,2.15),('NE',3.65,-2.15)]}

def validate(cu,pa,h):
    assert len(cu)==len(pa)==18 and set(h)=={'SW','SE','NE'}
    for pin,pt in {'NE':(3.65,-2.15),'SE':(3.65,2.15),'SW':(-3.65,2.15)}.items():
        assert h[pin].centroid.distance(Point(*pt))<1e-7 and abs(h[pin].bounds[2]-h[pin].bounds[0]-.7)<1e-7
    centers={'1':(-2.825,-1),'3':(-2.825,1),'4':(-2,2.075),'7':(1,2.075),'8':(2,2.075),'9':(2.825,1),'11':(2.825,-1),'12':(2,-2.075),'16':(-2,-2.075)}
    assert all(cu[k].centroid.distance(Point(x,y))<1e-6 for k,(x,y)in centers.items())
    for i in cu:
        assert cu[i].buffer(1e-8).covers(pa[i])
        if i.isdigit():assert math.isclose(pa[i].area,.30)
    assert cu['N'].distance(cu['S'])>=.79999 and pa['N'].distance(pa['S'])>=.99999
    assert gaps(cu)[0]>=.15 and gaps(pa)[0]>=.1 and cross(h,cu)[0]>=.2
    assert all(v.distance(Point(0,0))>.39 for v in list(cu.values())+list(pa.values())+list(h.values()))
    assert all(ratios(v,.125)>.66 for v in pa.values())
    assert all(abs(abs(s.centroid.x)-3.65)<1e-6 and abs(abs(s.centroid.y)-2.15)<1e-6 for s in h.values())

def fit(holes,diam):
    # Conservative sensitivity, not a production tolerance guarantee. Size and independent x/y registration.
    off=math.hypot(.075,.075);r_peg=(.59+.05)/2
    smallest=(diam-.08)/2;largest=(diam+.08)/2
    radius=smallest-r_peg-off
    edge=min(z.centroid.distance(g)for z in holes.values()for g in pads.values())-largest-off
    return radius,edge

oc,op,oh=old();pads,openings,loc=new();validate(pads,openings,loc)
assert len(op)==7 and len(oc)==4 and len(oh)==1 and cross(oh,oc)[0]>.2249
for c,p,h in [(pads,dict(openings,N=rect(0,0,1.8,2.6)),loc),({**pads,'1':pads['3'],'3':pads['1']},openings,loc),(pads,openings,{**loc,'NE':disk(-3.65,-2.15,.7)}),(pads,{},loc)]:
    try:validate(c,p,h)
    except AssertionError:pass
    else:raise AssertionError('bad geometry accepted')
assert fit(loc,.7)[0]<0 and min(fit(loc,1.)[0],fit(loc,1.)[1]-.2)>0
assert ratios(rect(0,0,.25,.25),.125)<.66
print('drawing screen, mm; +x right, +y down, zero at YTL bore or SDP36 body center')
for nm,cu,pa,h in [('YTL',oc,op,oh),('SDP36',pads,openings,loc)]:
    print(nm,'copper/cuts/holes',len(cu),len(pa),len(h),'min copper gap',gaps(cu),'cut gap',gaps(pa),'hole to copper',cross(h,cu))
    for f in [.100,.125]:
        print(' foil',f,'worst ideal area ratio %.4f'%min(ratios(p,f) for p in pa.values()),'min width/foil %.3f'%((.25 if nm=='YTL' else .4)/f))
print('YTL nominal radial metal setback %.3f; after .075 offset and .08 diameter growth %.3f (not a guaranteed NPTH clearance)'%(.475-.25,.475-.25-.075-.04))
print('sensor locator sensitivity: assumed ±.08 diameter, .075 independent x/y, max peg .64, no package pattern or machine error')
for d in [.7,1.]:
    r,e=fit(loc,d);print(' diameter %.2f: residual radial fit %+.4f, minimum hole-to-copper %.4f'%(d,r,e))
print('SDP36 center copper gap %.3f; center paste gap %.3f; area coverage %.2f%%'%(pads['N'].distance(pads['S']),openings['N'].distance(openings['S']),100*sum(openings[v].area for v in 'NS')/sum(pads[v].area for v in 'NS')))
print('rejected bridged center, pin swap, mirrored locator, missing stencil and undersized aperture. No qualification or fab output.')

def svg_view():
    navy='#132f40';ink='#19394a';teal='#007d70';gold='#e1af55';red='#b34725';grey='#536b73'
    art=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 900" width="1440" height="900"><rect width="1440" height="900" fill="#f5f6f3"/>']
    def label(x,y,s,size=20,color=ink,bold=False,align='start'):
        art.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans,sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}" text-anchor="{align}">'+html.escape(str(s))+'</text>')
    label(50,49,'gameyboy-cart    /    U5     •     assembly review',19,teal,True)
    label(50,103,'sensor lands and stencil cuts',41,navy,True)
    label(1390,96,'review only   /   not to common scale',20,red,True,'end')
    for x,w in [(46,468),(534,860)]:art.append(f'<rect x="{x}" y="139" width="{w}" height="625" rx="10" fill="white"/>')
    label(75,187,'r1    /    YTL    C49230424',24,navy,True);label(75,221,'catalog says wave • hold',20,red,True)
    label(565,187,'r2    /    Sensirion SDP36    C3253775',24,navy,True);label(565,221,'catalog says SMT • dry bench only',20,teal,True)
    def path(obj,x,y,k,col,stroke='none'):
        d=' '.join('M'+' '.join('%.3f,%.3f'%(x+k*u,y+k*v)for u,v in r.coords)+'Z' for r in [obj.exterior,*obj.interiors]);art.append(f'<path fill-rule="evenodd" d="{d}" fill="{col}" stroke="{stroke}" stroke-width="1.6"/>')
    for cu,pa,h,x,y,m in [(oc,op,oh,278,386,128),(pads,openings,loc,967,452,68)]:
        if cu==pads:art.append(f'<rect x="{x-4.25*m}" y="{y-2.75*m}" width="{8.5*m}" height="{5.5*m}" fill="none" stroke="#87989c" stroke-width="2" stroke-dasharray="7 5"/>')
        for obj in cu.values():path(obj,x,y,m,gold,'#ad7824')
        for obj in pa.values():path(obj,x,y,m,teal,'#165c56')
        for obj in h.values():path(obj,x,y,m,'#fff0de',red)
        if cu==pads:
            for i,obj in cu.items():
                if i.isdigit():label(x+m*obj.centroid.x,y+5+m*obj.centroid.y,i,14,'white',True,'middle')
            label(x,y+5,'leave clear',15,red,True,'middle')
        else: label(x,y+5,'ø0.5',15,red,True,'middle')
    label(75,682,'four ring cuts, not a solid disk',19,ink,True);label(75,718,'test pin 1: ground vs open unresolved',17,grey)
    label(565,682,'two top ports • split center • three locator holes, not air bores',19,ink,True)
    label(565,718,'shown: ø0.70 maker pattern. check locator fit before releasing any drill.',18,grey)
    for x,c,t in [(55,teal,'paste on copper'),(331,gold,'copper only'),(547,'#fff0de','unplated hole')]:
        art.append(f'<rect x="{x}" y="803" width="23" height="23" fill="{c}" stroke="{red if x==547 else c}"/>');label(x+35,822,t,18)
    label(1380,822,'top view   /   mm   /   mask not shown',18,grey,False,'end');label(55,866,'YTL p. 4   •   SDP3x analog v1.2 pp. 4, 6–7   •   upper center paste bevel is a review assumption.',17,grey)
    return ''.join(art)+'</svg>\n'
svg=svg_view();ET.fromstring(svg)
if '--export' in sys.argv:
    (P/'lands.svg').write_text(svg)
    with (P/'land-review.csv').open('w',newline='')as f:
        w=csv.writer(f);w.writerow(['study_only','layer','feature','xmin_mm','ymin_mm','xmax_mm','ymax_mm','area_mm2','perimeter_mm','area_ratio_0.125'])
        for nm,cu,pa,holes in [('YTL',oc,op,oh),('SDP36',pads,openings,loc)]:
            for layer,sh in [('land',cu),('aperture',pa),('locator'if nm=='SDP36'else 'bore',holes)]:
                for k,g in sh.items():w.writerow([nm,layer,k,*[round(t,6) for t in (*g.bounds,g.area,g.length)],round(ratios(g,.125),5) if layer=='aperture' else ''])
else:
    assert svg==(P/'lands.svg').read_text()
    with (P/'land-review.csv').open(newline='')as f:
        rows=list(csv.DictReader(f));assert len(rows)==51
        for r in rows:
            v={'YTL':(oc,op,oh),'SDP36':(pads,openings,loc)}[r['study_only']][{'land':0,'aperture':1,'locator':2,'bore':2}[r['layer']]][r['feature']]
            for k,n in zip(['xmin_mm','ymin_mm','xmax_mm','ymax_mm','area_mm2','perimeter_mm'],[*v.bounds,v.area,v.length]):assert math.isclose(float(r[k]),n,abs_tol=1e-6)
            if r['layer']=='aperture':assert abs(float(r['area_ratio_0.125'])-ratios(v,.125))<1e-5
