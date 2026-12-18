"""Screen same-net tracks on both outer films. A hit is an opening, not a second net.
The artwork includes the full-width tracks, lands and via rings before drilling. A bore is
not an etched channel. Pair observations can overlap; do not total them as unique defects.
"""
from collections import defaultdict,Counter
from pathlib import Path
import sys,math,json,csv,hashlib,itertools
from shapely.ops import nearest_points
from copper import sh,Point,box,g,shape,D,R,LineString
assert __debug__
BASE=D/'control/1r'

def compiled(path):
    data=json.loads(path.read_bytes());assert not any(t['type'].endswith('_error')for t in data)
    src={t['source_trace_id']:t['name']for t in data if t['type']=='source_trace'}
    rows={}
    for t in data:
        if t['type']!='pcb_trace':continue
        net,j=src[t['source_trace_id']].rsplit('_',1);i=int(j);assert i not in rows
        coords=[];last=None
        for v in t['route']:
            xy=(round(v['x']+65,5),round(v['y']-42,5))
            if v['route_type']=='via':
                assert xy==last; continue
            assert v['route_type']=='wire' and v['layer'] in ('top','bottom')
            if last!=xy and last is not None:
                coords.append([v['layer'],list(last),list(xy),round(v['width'],5)])
            last=xy
        assert coords;rows[i]=[net,coords]
    assert set(rows)==set(range(612)) and len(src)==612
    return [rows[i]for i in range(len(rows))]

def linekey(a,b,w):
    a,b=sorted((tuple(round(x,5)for x in a),tuple(round(x,5)for x in b)))
    return (a,b,round(w,5))

def length(record):return sum(math.dist(a,b)for l,a,b,w in record[1])

def probes(a,b):
    # Always test a nearest segment. For parallel runs probe several parts of the common span.
    first,second=nearest_points(a,b);yield first,second,'closest'
    x,y=a.coords[0];dx,dy=(a.coords[1][0]-x)/a.length,(a.coords[1][1]-y)/a.length
    ux,uy=b.coords[1][0]-b.coords[0][0],b.coords[1][1]-b.coords[0][1]
    if abs(dx*uy-dy*ux)>1e-7:return
    lo,hi=sorted((u-x)*dx+(v-y)*dy for u,v in b.coords)
    lo,hi=max(0,lo),min(a.length,hi)
    if hi-lo<1e-7:return
    count=max(3,math.ceil((hi-lo)/.05))
    for j in range(count):
        p=a.interpolate(lo+(hi-lo)*(j+.5)/count)
        yield p,b.interpolate(b.project(p)),'parallel'

def inspect(traces,layer,film):
    segment=defaultdict(set);names={}
    for i,(net,run)in enumerate(traces):
        for face,a,b,w in run:
            if face!=layer:continue
            key=linekey(a,b,w);segment[key].add(i);assert names.setdefault(key,net)==net
    plotted=Counter();items=[]
    for obj in g.GerberFile.from_string(film.read_text()).objects:
        for a in obj.to_primitives(g.MM):
            if type(a).__name__=='Line':plotted[linekey((a.x1,a.y1),(a.x2,a.y2),a.width)]+=1
            items.append(shape(a))
    assert all(plotted[k]==1 for k in segment),[(k,plotted[k])for k in segment if plotted[k]!=1][:4]
    keys=sorted(segment);lines=[LineString([a,b])for a,b,w in keys];tree=sh.STRtree(lines);maxw=max(t[2]for t in keys)
    copper=sh.union_all(items);sh.prepare(copper)
    pairs=0;samples=0;results={}
    for j,l in enumerate(lines):
        a=keys[j];net=names[a];w=a[2]
        for k in sorted(int(k) for k in tree.query(l,predicate='dwithin',distance=.25+(maxw+w)/2) if k>j):
            b=keys[k];m=lines[k]
            if names[b]!=net:continue
            gap=l.distance(m)-(w+b[2])/2
            if not 1e-7<gap<.25-1e-7:continue
            pairs+=1;best=None
            for p,q,kind in probes(l,m):
                scan=LineString([p,q]);samples+=1
                if copper.covers(scan):continue
                # Only retain a complete gap between the faces of these two strokes.
                # A third intervening feature makes this a different pairing.
                free=scan.difference(copper)
                if free.geom_type!='LineString' or abs(free.length-gap)>.00012:continue
                if not .000001<free.length<.25:continue
                if kind=='parallel' or best is None:best=(free,kind)
                if kind=='parallel':break
            if best is None:continue
            free,kind=best;center=free.centroid
            results[(layer,net,a,b)]=[layer,net,kind,round(gap,8),round(free.length,8),round(center.x,6),round(-center.y,6),
                '+'.join(map(str,sorted(segment[a]))),'+'.join(map(str,sorted(segment[b]))),str(a),str(b)]
    print(layer,'plotted segments',len(keys),'close separated pairs',pairs,'scans',samples,'open samples',len(results),dict(Counter(r[2]for r in results.values())))
    return results

def check(traces,front,back):
    return inspect(traces,'top',front)|inspect(traces,'bottom',back)

def save(path,results):
    with path.open('w',newline='')as f:
        w=csv.writer(f);w.writerow('face net method gap_mm measured_mm x_mm y_down_mm route_a route_b stroke_a stroke_b'.split());w.writerows(results[k]for k in sorted(results))

if __name__=='__main__':
    new=compiled(D/'dist/cart/circuit.json');live=check(new,R/'film/cart-F_Cu.gtl',R/'film/cart-B_Cu.gbl')
    save(R/'channels.csv',live)
    if '--control' in sys.argv:
        (R/'wires.json').write_text(json.dumps(new,separators=(',',':'))+'\n')
    focus=[r for key,r in live.items()if r[0]=='top' and r[1]=='V33' and 91.5<=r[5]<=95 and 44.6<=r[6]<=47.1]
    print('V33 near U12.5',focus)
    if focus:sys.exit('REJECT: open V33 track channel near U12.5')
    prev=json.loads((BASE/'wires.json').read_bytes());assert len(prev)==len(new)
    edits=[i for i in range(len(new))if new[i]!=prev[i]];assert edits==[34,92]
    for i in edits+[284,342]:
        assert prev[i][0]==new[i][0] and length(new[i])<=length(prev[i])
        print(i,new[i][0],'compiled planar mm %.8f -> %.8f'%(length(prev[i]),length(new[i])))
    assert all(s[-1]==.32 and s[0]=='top'for i in edits for s in new[i][1])
    assert abs(length(new[34])-1.634)<1e-7
    # Back film is checked against 1r separately in delta.py.
    prior=check(prev,BASE/'cart-F_Cu.gtl.ref',R/'film/cart-B_Cu.gbl');save(R/'channels-1r.csv',prior)
    assert (R/'channels-1r.csv').read_bytes()==(BASE/'channels.csv').read_bytes()
    removed,=set(prior)-set(live);print('removed',prior[removed]);assert prior[removed][1:4]==['V33','parallel',.03355339]
    assert len(prior)==72 and len(live)==71 and all(prior[k]==v for k,v in live.items())
    print('unchanged pair observations',len(live),'nets',len(set(r[1] for r in live.values())),'added 0')
    for name,count in Counter(r[1] for r in live.values()).most_common():
        cases=[r for r in live.values()if r[1]==name];pair=min(cases,key=lambda r:r[3]);print(name,count,'smallest sampled gap mm',pair[3],'at',*pair[5:7])
    if '--gate' in sys.argv and live:sys.exit('REJECT: other same-net track openings below 0.25 mm remain')
