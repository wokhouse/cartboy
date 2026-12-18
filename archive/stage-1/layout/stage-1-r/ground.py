"""Check ground returns on the drilled artwork. No connectivity from net labels or components.
Use per-layer union islands as vertices. Each plated tool joins four surviving collars.
Recompute only the island actually cut. Both internal planes must remain accessible.
"""
import hashlib,sys,json,csv,itertools,math,collections
from copper import D,R,Point,LineString,box,sh,drills,read
from shapely.affinity import rotate,translate
assert __debug__
board=(D/'board.json').read_bytes();assert hashlib.sha256(board).hexdigest()=='142199574d3f64b73886395f7bb1a597aa68ba33c8a265bb8f137e11308269dc'
raw=(D/'routes.json').read_bytes();digest=hashlib.sha256(raw).hexdigest()
rev={'e5dc52eeb6ca7f2a945afd40dd7d398421863851e3138a90ca119cbfa5992191':'1r','96a8bf9d5009e02e95d5d787d7f73291ac95a1b4b65ba19265e23c4e6314355f':'1q'}[digest]
routes=json.loads(raw);pads=json.loads(board)['pads'];ground={p['ref']+'.'+str(p['pin']):p for p in pads if p['net']=='GND'}
focus=['R61.2','R30.2'];observed=focus+['U20.7','U23.7','U1.7','J1.1','J1.12','TP1.1','TP7.1','J2.3']
assert len(ground)==179 and set(observed)<=ground.keys()
plated=drills(True);assert len(plated)==675
void=sh.union_all(plated+drills(False)+[Point(111,-20).buffer(5.25,quad_segs=192)])
cu=[list(sh.get_parts(sh.union_all(list(read(e))).difference(void))) for e in ('gtl','g1','g2','gbl')]
index=[sh.STRtree(g)for g in cu]
def pick(z,g):
    i,=index[z].query(g,predicate='intersects');assert cu[z][i].covers(g)
    return z,int(i)
# Each through hole is one four-way link. Remove the link, not the annuli.
probes={};site={};lookup=collections.defaultdict(list)
def add(k,z,p):
    probes[k]=p;site[k]=pick(z,p);lookup[site[k]].append(k)
for i,h in enumerate(plated):
    collar=h.buffer(.012).difference(h.buffer(.003))
    for l in range(4):add((i,l),l,collar)
for key,p in ground.items():
    add(key,0,Point(p['x'],-p['y']-(.39 if p.get('slot')else 0)).buffer(.008))
planes=[]
for l in (1,2):
    top=max(range(len(cu[l])),key=lambda j:cu[l][j].area);plane=cu[l][top];assert plane.area>5000
    planes.append((l,top))
# Plane area alone is insufficient: check against controller and service returns when intact.
def reachable(cuts=(),dead=None,inner=True):
    replacements={}
    for u,g in cuts:
        z,i=u;assert z in (0,3)
        parts=sh.get_parts(cu[z][i].difference(g))
        if len(parts)==1:continue
        sub=sh.STRtree(parts)
        for k in lookup[u]:
            j,=sub.query(probes[k],predicate='intersects');assert parts[j].covers(probes[k]);replacements[k]=(z,i,int(j))
    def node(k):return replacements.get(k,site[k])
    parent={}
    def root(k):
        while k in parent:k=parent[k]
        return k
    for i in links:
        if i==dead:continue
        first=root(node((i,0)))
        for z in ((1,2,3)if inner else (3,)):
            other=root(node((i,z)))
            if other!=first:parent[other]=first
    if inner:
        target=root(planes[0]);assert root(planes[1])==target
    else:target=root(node('U1.7'))
    lost={k for k in ground if root(node(k))!=target}
    return lost,{i for i in links if i!=dead and root(node((i,0)))==target}
links=range(len(plated));lost,actual=reachable();assert not lost and len(actual)>1
links=sorted(actual);assert not reachable()[0]
metal={site[k]for k in ground}|{site[(i,z)] for i in links for z in range(4)}
print(rev,'ground pads',len(ground),'ground barrels',len(links),'inner plane areas mm2',[round(cu[l][i].area,3)for l,i in planes])
print('outer layers only, missing from controller ground:',sorted(set(observed)&reachable(inner=False)[0]))
lands=sh.union_all([box(p['x']-p['w']/2,-p['y']-p['h']/2,p['x']+p['w']/2,-p['y']+p['h']/2)for p in pads]);keep=void.buffer(.175)
sh.prepare(lands);sh.prepare(keep)
old={'R61.2':box(51.69,-50.355,52.01,-50.305),'R30.2':box(57.675,-59.82,57.725,-59.50)}
new={'R61.2':translate(rotate(box(-.025,-.16,.025,.16),45),52.6,-50.60),'R30.2':box(58.05,-60.23,58.37,-60.18)}
rows=[];fail=[];outer=[]
def note(what,z,g,lost,area='',where='',**args):
    alt=reachable(inner=False,**args)[0]
    outer.append(' '.join(sorted(set(observed)&alt)))
    x,y=g.centroid.coords[0];left,bottom,right,top=g.bounds
    rows.append([what,z,round(x,6),round(-y,6),*(round(q,7)for q in (left,-top,right,-bottom)),area,where,' '.join(sorted(lost)),*map(int,[k in lost for k in observed])])
    if set(focus)&lost:fail.append((what,round(x,4),round(-y,4),sorted(lost)))
for key in focus:
    u=site[key];z,i=u;g=cu[z][i];assert z==0
    for typ,blade in [('old',old[key]),('new',new[key])]:
        hits=index[z].query(blade,predicate='intersects');area=g.intersection(blade).area
        if rev=='1q'and typ=='new':assert area<1e-8;continue
        width=.16 if key=='R61.2' and typ=='old' else .22
        assert len(hits)==1 and hits[0]==i and not keep.intersects(blade) and not lands.intersects(blade)
        assert abs(area-width*.05)<1e-6 and len(sh.get_parts(g.intersection(blade.buffer(.015)).difference(blade)))==2
        lost,_=reachable([(u,blade)]);note(typ,0,blade,lost,round(area,8),key,cuts=[(u,blade)])
        print(key,typ,'cut area mm2',round(area,6),'lost',sorted(lost))
    if rev=='1r':
        lost,_=reachable([(u,old[key].union(new[key]))]);print(key,'dual-cut control lost',sorted(lost));assert lost=={key}
# Count a barrel once regardless of how many branches use it. Non-ground plating cannot add a ground edge.
for dead in links:
    lost,_=reachable(dead=dead);note('plating','all',plated[dead],lost,where=str(dead),dead=dead)
# One clean transverse sample per eligible routed straight. Test strips on both outer faces.
# Demand a local split, not a global polygon count: a loop can keep both stubs in one island.
samples={};skipped=[];segments=0
for n,t in enumerate(routes):
    if t['net']!='GND':continue
    w=t['width']
    for j,((x,y,z),(u,v,m)) in enumerate(itertools.pairwise(t['path'])):
        if z!=m:continue
        segments+=1;assert z in (0,3)
        theta=math.degrees(math.atan2(y-v,u-x))%180
        for s in (.5,.33,.67,.2,.8):
            a=x+s*(u-x);b=-y+s*(y-v);ident=(z,round(a,6),round(-b,6),round(theta,6))
            if ident in samples:
                samples[ident][-1].append((n,j));break
            blade=translate(rotate(box(-.025,-w/2-.04,.025,w/2+.04),theta),a,b)
            if keep.intersects(blade)or(z==0 and lands.intersects(blade)):continue
            ids=index[z].query(blade,predicate='intersects')
            if len(ids)!=1:continue
            idx=int(ids[0]);g=cu[z][idx];local=g.intersection(blade.buffer(.015));loss=g.intersection(blade)
            if loss.geom_type!='Polygon' or abs(loss.area-.05*w)>1e-5 or len(sh.get_parts(local.difference(blade)))!=2:continue
            assert (z,idx) in metal
            samples[ident]=[(z,idx),blade,loss.area,[(n,j)]];break
        else:skipped.append((n,j))
for key,(island,blade,area,owners)in sorted(samples.items()):
    lost,_=reachable([(island,blade)]);note('strip',key[0],blade,lost,round(area,8),' '.join('%s:%s'%t for t in owners),cuts=[(island,blade)])
assert sum(len(v[-1]) for v in samples.values())+len(skipped)==segments
print('GND planar segments',segments,'skipped',len(skipped),'unique samples by layer',dict(collections.Counter(k[0]for k in samples)))
for category in ('old','new','strip','plating'):
    events=[r for r in rows if r[0]==category]
    print(category,'total',len(events),'disconnects by contact',dict(zip(observed,map(sum,zip(*(r[-len(observed):]for r in events))))))
print('without inner layers, disconnected from U1.7 by any single test',dict(collections.Counter(v for s in outer for v in s.split())))
assert len(samples)>500 and len(links)>100
if '--save' in sys.argv:
    with (R/'ground-cuts.csv').open('w',newline='')as f:
        w=csv.writer(f);w.writerow('test layer x_mm y_down_mm left top right bottom area_mm2 locator lost'.split()+observed+['outer_only_missing_from_U1.7']);w.writerows(r+[s] for r,s in zip(rows,outer,strict=True))
    (R/'ground-skipped.json').write_text(json.dumps(skipped)+'\n')
print('ground pad failures',len(fail),fail[:6])
if fail:sys.exit('REJECT: a single break separates a pull-down pad from the ground planes')
