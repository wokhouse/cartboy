"""Compare the compiled circuit, every decoded plot and both drill sets to stage 1k."""
from pathlib import Path
import hashlib, json, csv, sys, collections, math, subprocess,itertools
from copper import g,sh,Point,box,shape,D,R,F
from trial import initial,trial,center
old=Path(sys.argv[1]).resolve()
assert __debug__ and old!=D
def authenticate():
    assert hashlib.sha256((old/'SHA256SUMS').read_bytes()).hexdigest()=='5b77cf4a8817d01c5827bc0065bd78e5b431c8b929016bef23829ab6b08914dc'
    subprocess.run(['sha256sum','--strict','--quiet','-c','SHA256SUMS'],cwd=old,check=True)
authenticate()
assert hashlib.sha256((D/'contract.txt').read_bytes()).hexdigest()=='cf89ad8bd545ffc57abf271d138cf6465e2016a23ec9724b328af08b3848fce1'
board=json.loads((D/'board.json').read_bytes());trial(board)
assert (D/'control/board-1k.json').read_bytes()==(old/'board.json').read_bytes()
raw=[json.loads((p/'routes.json').read_bytes()) for p in (old,D)]
assert center(raw[0])==raw[1]
for f in ('terminals.csv','probes.csv','omit.csv','cart.kicad_pro','graph.csv','histories.csv','charge-control.csv','charge-faults.csv','charge-blind.csv','thermal-pair.csv','veto.csv','compound.csv','held.csv','separated.csv','timing-faults.csv','missed.csv','arm-opens.csv'):
    assert (old/'review'/f).read_bytes()==(R/f).read_bytes(),f
pops=[list(csv.reader((p/'review/bench-population.csv').open()))for p in (old,D)]
assert len(pops[0])==len(pops[1])==155
for a,c in zip(pops[0][1:],pops[1][1:]):assert a[0]=='1k · review only' and c[0]=='1l · review only' and a[1:]==c[1:]
print('154 population rows match apart from revision. Same rule profile, terminal table, dispositions, probes, arm cuts and sampled command cases.')
def extract(root):
    d=json.loads((root/'dist/cart/circuit.json').read_bytes());take=lambda typ:[p for p in d if p['type']==typ]
    name={c['source_component_id']:c['name'] for c in take('source_component')}
    pin={p['source_port_id']:(name[p['source_component_id']],p['pin_number'])for p in take('source_port')}
    src={s['source_trace_id']:tuple(pin[i]for i in s['connected_source_port_ids'])for s in take('source_trace')}
    tracks={src[t['source_trace_id']]:[(p['route_type'],round(65+p['x'],6),round(42-p['y'],6),p.get('layer'),p.get('width'),p.get('from_layer'),p.get('to_layer')) for p in t['route']] for t in take('pcb_trace')}
    assert len(tracks)==len(src)==575
    return tracks
u,v=extract(old),extract(D);assert u.keys()==v.keys()
keys={p for p in u if u[p]!=v[p]}
def pair(t):return tuple((board['pads'][t[k]]['ref'],board['pads'][t[k]]['pin'])for k in ('a','b'))
assert keys=={pair(t)for t,y in zip(raw[0],raw[1],strict=True)if t!=y} and len(keys)==18
assert all(any(r=='U2'for r,i in p)for p in keys)
print('compiled terminal pairs',len(v),'changed native routes',len(keys))
rows=[]
for t in raw[1]:
    key=pair(t)
    if key not in keys:continue
    actual=[]
    for typ,x,y,l,w,fr,to in v[key]:
        if typ=='wire':
            assert abs(w-t['width'])<1e-6
            p=[x,y,{'top':0,'bottom':3}[l]]
            if not actual or actual[-1]!=p:actual.append(p)
    expect=list(t['path'])
    for kind,loc in [('a',0),('b',-1)]:
        land=board['pads'][t[kind]];mid=[land['x'],land['y'],0]
        if mid!=expect[loc]:
            if loc==0:expect.insert(0,mid)
            else:expect.append(mid)
    assert actual==expect,(key,actual,expect)
    def length(path):return sum(math.dist(a[1:3],z[1:3]) for a,z in zip(path,path[1:]))
    rows.append([*(r+'.'+str(n)for r,n in key),t['net'],t['width'],round(length(u[key]),6),round(length(v[key]),6)])
with (R/'terminal-routes.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow(['a','b','signal','width_mm','old_xy_mm','trial_xy_mm']);w.writerows(rows)
window=sh.union_all([box(9.25,-45.35,13.95,-40.85),box(14.8,-14.45,17.2,-11.55)])
legend=box(37,-76,67,-72).union(window)
oldf=old/'review/film'
def objects(f):
    data=(g.ExcellonFile if f.suffix=='.drl' else g.GerberFile).open(f)
    return [p for e in data.objects for p in e.to_primitives(g.MM)]
def keyed(items):return collections.Counter(map(str,items))
films=lambda root:{p.name for p in root.iterdir() if p.suffix!='.gbrjob'}
assert films(oldf)==films(F)and len(films(F))==11
print('file, dropped and new primitive counts, symmetric difference / outside window in mm^2')
for name in sorted(films(F)):
    a,c=[objects(p/name)for p in (oldf,F)]
    na,nc=keyed(a),keyed(c);left,right=na-nc,nc-na
    ext=Path(name).suffix
    if ext not in ('.gto','.gtl','.gts','.gtp'):assert not left and not right,name
    if ext=='.gts':
        # The aperture count is a placement constraint. The contour constraint is geometric.
        # Re-exporting the untouched U5 annulus may change a submicron outline segment.
        assert len(a)==len(c)==744
        def apertures(items):
            openings=list(map(shape,items));assert len(openings)==744
            return openings
        oldmask,newmask=map(apertures,(a,c));tree=sh.STRtree(newmask);hits=set();touched=set()
        for o in oldmask:
            i=tree.nearest(o);assert i not in hits;hits.add(i);n=newmask[i]
            change=o.symmetric_difference(n).area
            if change==0:continue
            if window.covers(o) and window.covers(n):
                pins=[(q['ref'],q['pin'])for q in board['pads']if n.covers(Point(q['x'],-q['y']))]
                assert len(pins)==1 and o.covers(n.centroid);touched.add(pins[0]);continue
            assert box(107,-44.3,109,-42.5).covers(o.union(n)) and change<1e-7
            print('outside local windows U5 opening residual mm^2',change,'Hausdorff mm',o.hausdorff_distance(n))
        assert touched=={('U2',n)for n in range(1,21)}|{('U3',n)for n in range(1,11)}
    if ext=='.gtl':
        for items,diff in ((a,left),(c,right)):
            assert sum(type(o).__name__=='Rectangle' for o in items if str(o)in diff)==30
    if left or right:
        region=legend if ext=='.gto' else window
        def union(items):return sh.union_all([shape(p) for p in items if not(ext=='.gto'and type(p).__name__=='Arc')])
        d=union(a).symmetric_difference(union(c));area=d.area;outside=d.difference(region).area
        print(name,sum(left.values()),sum(right.values()),round(area,8),outside,flush=True)
        assert outside<1e-7,(name,outside,d.difference(region).bounds)
        if ext=='.gtp':
            assert area<1e-7
            def cuts(data):return sorted(tuple(round(i,6)for i in (*s.bounds,s.area))for s in map(shape,data))
            assert cuts(a)==cuts(c)
    else:print(name,0,0,0,0)
authenticate()
print('1k manifest intact. No change to paste geometry, rear or inner copper, holes or outline.')
