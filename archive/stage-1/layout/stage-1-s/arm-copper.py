"""Trace ARM continuity on the drilled films. No net inference from route endpoints."""
from pathlib import Path
import csv,itertools,sys,json,collections,hashlib
from copper import read,drills
import shapely as sh
from shapely.geometry import box,Point
D=Path(__file__).resolve().parent
b=json.loads((D/'board.json').read_bytes());assert hashlib.sha256((D/'board.json').read_bytes()).hexdigest()=='142199574d3f64b73886395f7bb1a597aa68ba33c8a265bb8f137e11308269dc'
ph=drills(True);tools=sh.union_all(ph+drills(False)+[Point(111,-20).buffer(5.25,quad_segs=192)])
# Make copper island + plated collar graph, not a schematic graph.
metals=[sh.union_all(list(read(ext))).difference(tools) for ext in ('gtl','g1','g2','gbl')]
from timed import Device,decode
from renewal import first
src=D/'board.json';assert __debug__
assert dict((k,decode(src)[0][k][1])for k in ['R30','R42','R50','R61'])=={'R30':'ARM_B','R61':'ARM_A','R42':'RUN_A','R50':'RUN_B'}
for r in ['R30','R42','R50','R61']:assert decode(src)[0][r][2]=='GND' and not b['parts'][r]['hold']
import replay
rows=[];details=[]
def evaluate(net,driver,bias,taps):
    contacts={r['ref']+'.'+str(r['pin']):Point(r['x'],-r['y']) for r in b['pads'] if r['net']==net}
    assert set(taps)|{driver,bias}<=set(contacts)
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
    replay.measure(net,isolated,barrels,partition,driver,bias,taps)
    print(net,'plated barrels',len(armholes),'metal islands',len(arm_parts))
    def examine(name,separation):
        live,=[set(g) for g in separation if driver in g]
        unreachable=set(contacts)-live
        # Hold the real source high. Let every disconnected island resolve low as
        # a challenge; record which have an actual pull-down instead of floating.
        lost=sum(k in unreachable for k in taps)
        affected=[g for g in separation if set(g)&set(taps) and driver not in g]
        biased=sum(len(set(g)&set(taps))for g in affected if bias in g)
        text=' / '.join(' '.join(g) for g in separation)
        rows.append([net,name,text,lost,biased])
        if not lost:return
        for companion in (0,1):
            for restored in (0,1):
                for grant in (0,1):
                    dev=Device(src,(12000,28000));assert [dev.drive(*e)for e in first]==['00']*5+['11','00']
                    # In RUN tests the other channel either remains high, or sees low
                    # together with its intact feedback. Model every detached receiver,
                    # not just the two taps. A low substitute is not a valid float spec.
                    raw='00' if not companion else ('01' if net=='RUN_A' else '10')
                    mode='high' if not companion else 'other raw low'
                    if net.startswith('ARM_'):
                        if companion:continue
                        raw=None  # apply break to the wired receiver; no mask on healed step
                    original=dev.order;dev.order=[]
                    for y,a,bn,ic in original:
                        def input_at(v):
                            if v!=net:return v
                            pin,=[i for i,z in dev.p[ic].items()if z==v]
                            return 'GND' if f'{ic}.{pin}' in unreachable else v
                        dev.order.append((y,input_at(a),input_at(bn),ic))
                    assert dev.drive('A',40000,raw)=='00'
                    wait=''.join(str(dev.v['WAIT_'+x])for x in 'AB')
                    if restored:dev.order=original
                    assert dev.drive('A',1000)=='00'
                    if grant:assert dev.drive('AK',1000)==dev.drive('A',1000)=='00'
                    z=dev.drive('AD',1000)
                    details.append([net,name,lost,biased,mode,restored,grant,wait,z])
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
        if t['net']!=net:continue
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
    if net=='RUN_B':
        # Same two blades on both revisions. A zero-area hit is a valid replay.
        for k,(x,y) in enumerate(((61.632,-56.332),(61.550,-56.250))):
            blade=translate(rotate(box(-.025,-.13,.025,.13),-45),x,y)
            layer=isolated.copy();layer[0]=layer[0].difference(blade)
            examine('replay '+str(k+1),partition(layer,barrels))
            print('replay',k+1,'lost mm2',round(blade.intersection(isolated[0]).area,6),'lost readers',rows[-1][3])
        # One common failure: the U23.11 output joint opens, but the pad and its
        # entire copper network remain. Do not count it as a board cut.
        assert driver=='U23.11' and bias=='R50.1'
        examine('joint',[(driver,),tuple(sorted(set(contacts)-{driver}))])
    sub=[r for r in rows if r[0]==net and r[1].startswith(('barrel','strip'))]
    print(net,'cuts',len(sub),'detached readers',collections.Counter((r[3],r[4])for r in sub))

evaluate('ARM_A','U1.16','R61.1',('U20.13',))
evaluate('ARM_B','U1.27','R30.1',('U23.13',))
evaluate('RUN_A','U20.11','R42.1',('U32.3','U33.1'))
evaluate('RUN_B','U23.11','R50.1',('U33.3','U32.1'))
for n,head,data in [('arm-opens','signal removal partition detached-taps detached-with-bias',rows),('open-duration','signal removal detached-taps detached-with-bias drive restored grant wait next',details)]:
    with (D/'review'/(n+'.csv')).open('w',newline='')as out:
        w=csv.writer(out);w.writerow(head.split());w.writerows(data)
print('histories (incl. replays and joint)',len(details),'nonzero next commands',collections.Counter((z[0],z[4],z[5],z[6],z[-1])for z in details if z[-1]!='00'))
assert not any(z[0].startswith('ARM_') and z[3]==2 for z in rows)
assert not any(r[-1]!='00' for r in details if r[0].startswith('ARM_') or r[4]=='high' or r[6]==0)
replay.finish()
