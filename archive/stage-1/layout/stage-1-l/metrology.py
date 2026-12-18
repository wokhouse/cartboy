"""Check both trial sites on decoded artwork. Run delta.py first to bind the control."""
from copper import *
from trial import finger
from itertools import combinations
from shapely.ops import nearest_points
from decimal import Decimal as Q
import hashlib,subprocess
assert __debug__
old=Path(sys.argv[1]).resolve()
assert hashlib.sha256((old/'SHA256SUMS').read_bytes()).hexdigest()=='5b77cf4a8817d01c5827bc0065bd78e5b431c8b929016bef23829ab6b08914dc'
subprocess.run(['sha256sum','--strict','--quiet','-c','SHA256SUMS'],cwd=old,check=True)
def out(name,header,rows):
    with (R/(name+'.csv')).open('w',newline='')as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(rows)
def fmt(z):return f'{z:.6f}'
def measure(board,tag):
    def load(ext):
        film=board/'review/film';f,=film.glob('*.'+ext);a=g.GerberFile.open(f)
        for obj in a.objects:
            for v in obj.to_primitives(g.MM):yield v,shape(v)
    obj=list(load('gtl'));copper=sh.union_all([v for o,v in obj]);masks=[m for o,m in load('gts')];paste=[p for o,p in load('gtp')]
    metal={(round(v.x,6),round(-v.y,6)):z for v,z in obj if type(v).__name__=='Rectangle'}
    traces=[s for v,s in obj if type(v).__name__=='Line'];tree=sh.STRtree(traces)
    holes=[p for o in g.ExcellonFile.open(board/'review/film/cart-PTH.drl',plated=True).objects for p in o.to_primitives(g.MM)if type(p).__name__=='Circle'];assert len(holes)==602 and all(abs(p.r-.125)<1e-9 for p in holes)
    bore=[Point(p.x,p.y)for p in holes];ht=sh.STRtree(bore)
    pads=[p for p in json.loads((board/'board.json').read_bytes())['pads']if p['ref']in ('U2','U3')]
    def land(p):return metal[p['x'],p['y']]
    def proj(z):return [float(fmt(i))for i in (z.bounds[2]-z.bounds[0],z.bounds[3]-z.bounds[1])]
    def name(p):return p['ref']+'.'+str(p['pin'])
    data=[];pairs=[];limit=[]
    for a,b in combinations(pads,2):
        if a['ref']!=b['ref']:continue
        ca,cb=land(a),land(b);assert abs(ca.area-a['w']*a['h'])<1e-8 and abs(cb.area-b['w']*b['h'])<1e-8
        gap=ca.distance(cb);same=bool(a['net'])and a['net']==b['net']
        dx,dy=[max(Q(0),abs(Q(str(a[u]))-Q(str(b[u])))-(Q(str(a[d]))+Q(str(b[d])))/2) for u,d in [('x','w'),('y','h')]]
        assert abs(float((dx*dx+dy*dy).sqrt())-gap)<1e-8 and dx*dx+dy*dy>=Q('.15')**2
        pairs.append((tag,name(a),name(b),'yes'if same else 'no',fmt(gap),fmt(gap-.15)if not same else ''))
    for p in sorted(filter(finger,pads),key=lambda t:(t['ref'],t['pin'])):
        z=land(p);a=z.centroid;w,h=proj(z);m,=[s for s in masks if s.covers(a)];t,=[s for s in paste if s.covers(a)]
        width=.2 if tag=='1k' else .25;e=.025 if tag=='1k'else .02
        assert min(w,h)==width and max(w,h)==(.60 if p['ref']=='U2'else .50)
        assert m.centroid.distance(a)<1e-6 and m.covers(z) and t.centroid.distance(a)<1e-6 and z.buffer(1e-7).covers(t)
        assert proj(m)==[round(v+2*e,6)for v in (w,h)] and proj(t)==[min(v,.2)if v==width else v for v in (w,h)]
        assert abs(t.area-.20*max(w,h))<1e-7
        web=min(m.distance(s) for s in masks if s is not m)
        separate=min(m.distance(s)for s in copper.geoms if not s.covers(a))
        # Analyze only distinct channels. A segmented conductor can enter the opening through another stroke.
        gaps=[]
        for i in tree.query(m,predicate='dwithin',distance=1.):
            s=traces[i];d=m.distance(s)
            if d<1e-8:continue
            mid=LineString(nearest_points(m,s));void=mid.difference(copper).length
            if void>1e-6:gaps.append((d,void))
        tr=min(gaps,default=(math.inf,0.))[0]
        assert separate>=.09-1e-7 and web>=.10-1e-7
        # The 1k control has a short notch alongside the entering SBU2 elbow. Keep that witness.
        if tag=='1k' and name(p)=='U2.2':
            assert abs(tr-.045)<1e-6
            print('1k U2.2 closest stroke lies on its own entry. Opening-to-stroke / void portion mm:',min(gaps))
        else:assert tr>=.09-1e-7,(tag,name(p),tr)
        l=bore[ht.nearest(z)];j=bore[ht.nearest(m)];padgap=z.distance(l)-.125;maskgap=m.distance(j)-.125
        lateral=(min(proj(m))-.20)/2;other=(max(proj(m))-max(proj(t)))/2
        data.append((tag,name(p),fmt(min(w,h)),fmt(max(w,h)),fmt(min(proj(t))),fmt(t.area/z.area),fmt(e),fmt(web),fmt(separate),fmt(tr),fmt(padgap),fmt(maskgap),fmt(j.x),fmt(-j.y),fmt(lateral),fmt(other)))
        limit.append((maskgap,name(p),padgap))
    assert len(pairs)==265 and len(data)==30
    print(tag,'pairs',len(pairs),'at .150:',sum(t[4]=='0.150000' for t in pairs),'isolated or different nets:',sum(t[4]=='0.150000'and t[3]=='no'for t in pairs))
    print(tag,'mask web, separate copper gap, track screening, via-to-copper, via-to-opening minima:',[min((float(t[i]),t[1]) for t in data)for i in (7,8,9,10,11)])
    print(tag,'local openings with bore clearance under .35:',[(n,fmt(d),fmt(c)) for d,n,c in sorted(limit)if d<.35-1e-7])
    return data,pairs
x,y=measure(old,'1k');a,b=measure(D,'1l')
out('pad-trial','revision site cu_width_mm cu_length_mm paste_width_mm paste_area_over_cu mask_expansion_mm mask_web_mm opening_to_separate_copper_mm opening_to_nearby_stroke_mm land_to_via_bore_mm opening_to_via_bore_mm closest_via_to_mask_x_mm closest_via_to_mask_y_down_mm transverse_paste_to_mask_mm axial_paste_to_mask_mm',x+a)
out('land-pairs','revision first second same_net gap_mm margin_to_015_mm',y+b)
# Numerical thresholds in micrometers. Exposure checks use ideal aligned rectangles and no scale errors.
rows=[]
for w,e in [(200,25),(249,20),(250,20),(250,25),(250,26),(251,20),(300,-50)]:
    gap=400-w;web=gap-2*e
    rows.append((w,e,gap,web,w-250,gap-150,web-100,w>=250 and gap>=150 and web>=100))
out('tolerance','copper_um mask_expansion_um copper_gap_um mask_web_um copper_width_margin_um gap_margin_um web_margin_um passes_three_nominal_limits',rows)
assert [r[0:2]for r in rows if r[-1]]==[(250,20),(250,25)]
print('width, expansion, nominal three-rule pass:',[(w,e,p)for w,e,*_,p in rows])
print('These are geometry checks, not evidence of an approved stencil or accepted board.')
