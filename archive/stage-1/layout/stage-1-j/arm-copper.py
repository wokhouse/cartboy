"""Trace ARM continuity on the drilled films. No net inference from route endpoints."""
from pathlib import Path
import csv,itertools,sys,json,collections,hashlib
from copper import read,drills
import shapely as sh
from shapely.geometry import box,Point
D=Path(__file__).resolve().parent
b=json.loads((D/'board.json').read_bytes());assert hashlib.sha256((D/'board.json').read_bytes()).hexdigest()=='3698e419ac41ba434d20bfcbf6630860dbbe69d5a275b1e46fceff469026601f'
contacts={r['ref']+'.'+str(r['pin']):Point(r['x'],-r['y']) for r in b['pads'] if r['net']=='ARM'}
run={'U20.13','U23.13'};mem={'U32.1','U33.1'};mcu='U1.16';pull='R30.1';assert set(contacts)==run|mem|{mcu,pull,'TP18.1'}
ph=drills(True);tools=sh.union_all(ph+drills(False)+[Point(111,-20).buffer(5.25,quad_segs=192)])
# Make copper island + plated collar graph, not a schematic graph.
metals=[sh.union_all(list(read(ext))).difference(tools) for ext in ('gtl','g1','g2','gbl')]
arm_parts=set();armholes=set()
def partition(layers,holes,record=False):
    parent={};maps=[]
    def root(a):
        while a in parent:a=parent[a]
        return a
    def get(i,probe):
        hits=maps[i].query(probe,predicate='intersects');assert len(hits)==1,(i,probe.bounds,hits)
        return (i,int(hits[0]))
    for i,plane in enumerate(layers):maps.append(sh.STRtree(list(plane.geoms)))
    groups=collections.defaultdict(set);barrels={}
    for h,drill in holes:
        rim=drill.buffer(.012).difference(drill.buffer(.003));nodes=[get(i,rim) for i in range(4)]
        for n in nodes:
            assert maps[n[0]].geometries[n[1]].covers(rim)
            if root(n)!=root(nodes[0]):parent[root(n)]=root(nodes[0])
        barrels[h]=nodes[0]
    for k,point in contacts.items():groups[root(get(0,point))].add(k)
    if record:
        for i,index in enumerate(maps):
            for j in range(len(index.geometries)):
                if root((i,j)) in groups:arm_parts.add((i,j))
        armholes.update(h for h,n in barrels.items() if root(n) in groups)
    return sorted(tuple(sorted(v))for v in groups.values())
nom=partition(metals,list(enumerate(ph)),True);assert len(nom)==1 and set(nom[0])==set(contacts)
isolated=[sh.MultiPolygon([plane.geoms[j] for i,j in sorted(arm_parts) if i==l])for l,plane in enumerate(metals)]
barrels=[(h,ph[h])for h in sorted(armholes)]
assert partition(isolated,barrels)==nom
print('ARM plated barrels',len(armholes),'metal islands',len(arm_parts))
rows=[]
def examine(name,separation):
    # Reject any detached island enabling both run inputs at high while both observers see low.
    # Unbiased groups can take either level. The driven group follows the high MCU in this test.
    forced={mcu:1,**dict.fromkeys(run,1),**dict.fromkeys(mem,0)}
    bypass=all(len({forced[k] for k in group if k in forced})<=1 for group in separation)
    rows.append([name,' / '.join(' '.join(group)for group in separation),int(bypass)])
examine('intact',nom)
for h,via in barrels:
    # Remove the plating connection only; retain all outer and inner copper.
    center=via.centroid;examine('barrel %.4f %.4f'%(center.x,-center.y),partition(isolated,[(j,k)for j,k in barrels if j!=h]))
# Sample one transverse interruption per routed planar run. Reject samples near barrels or pad copper.
# Require the removed metal to cut a single isolated 0.16 mm wide strip on one face only.
import math
from shapely.geometry import LineString
from shapely.affinity import rotate,translate
pads=sh.union_all([box(p['x']-p['w']/2,-p['y']-p['h']/2,p['x']+p['w']/2,-p['y']+p['h']/2)for p in b['pads']])
blocked=pads.union(tools.buffer(.19))
sampled=set(); planar=0;skips=0;arms=[]
for t in json.loads((D/'routes.json').read_bytes()):
    if t['net']!='ARM':continue
    assert t['width']==.16
    for (x,y,l),(u,v,m) in itertools.pairwise(t['path']):
        if l!=m:continue
        planar+=1;theta=math.degrees(math.atan2(y-v,u-x));ok=False
        for s in (.5,.33,.67,.2,.8):
            xx=x*(1-s)+u*s;yy=-y*(1-s)-v*s
            blade=translate(rotate(box(-.025,-.13,.025,.13),theta),xx,yy)
            if blocked.intersects(blade):continue
            loss=blade.intersection(isolated[l])
            if loss.geom_type!='Polygon' or abs(loss.area-.16*.05)>.00001:continue
            layer=isolated.copy();layer[l]=layer[l].difference(blade)
            if layer[l].geom_type!='MultiPolygon':continue
            name='strip L%d %.4f %.4f'%(l,xx,-yy)
            if name not in sampled:
                sampled.add(name);examine(name,partition(layer,barrels))
            ok=True;break
        if not ok:skips+=1
assert len(sampled)>0
print('planar runs',planar,'runs without eligible sample',skips,'distinct strip cuts',len(sampled))
for mode in ('barrel','strip'):
    subset=[r for r in rows if r[0].startswith(mode)];print(mode,'screened',len(subset),'shared breaks',sum(r[2]for r in subset))
with (D/'review/arm-opens.csv').open('w',newline='')as stream:
    w=csv.writer(stream);w.writerow(['single removal (layer 0 top, 3 back; x y mm, y down)','remaining groups','both run high with both observers low possible']);w.writerows(rows)
if any(q[-1] for q in rows):sys.exit('REJECT shared timer observer break: '+str(next(q for q in rows if q[-1])))
# Restrict the actual drilled geometry to nonoverlapping strips, keeping only complete barrel rims.
def corridor(key1,key2,rect):
    global contacts
    previous=contacts
    try:
        contacts={k:previous[k]for k in [key1,key2]}
        clipped=[]
        for layer in isolated:
            result=layer.intersection(rect)
            clipped.append(sh.MultiPolygon([result]) if result.geom_type=='Polygon' else result)
        holes=[(j,h)for j,h in barrels if rect.covers(h.buffer(.017))]
        assert len(partition(clipped,holes))==1,(key1,key2)
        print('connected inside y-down mm',-rect.bounds[3],-rect.bounds[1],key1,key2)
    finally:contacts=previous
corridor('U20.13','U32.1',box(-1,-49.5,131,1))
corridor('U23.13','U33.1',box(-1,-85,131,-50.5))
