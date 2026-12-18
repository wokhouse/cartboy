"""Bound the physical changes against a checksum-verified 1j control. Geometry in mm."""
from pathlib import Path
import hashlib, json, csv, sys, collections, math, subprocess
from copper import g,sh,Point,box,shape,D,R,F
import local
old=Path(sys.argv[1]).resolve()
assert __debug__ and old!=D
def authenticate():
    assert hashlib.sha256((old/'SHA256SUMS').read_bytes()).hexdigest()=='73e0fc273ba19d33ab4b4d622053597a258f6c082f707f4cc09724b8303beb7c'
    subprocess.run(['sha256sum','--strict','--quiet','-c','SHA256SUMS'],cwd=old,check=True)
authenticate()
assert hashlib.sha256((D/'contract.txt').read_bytes()).hexdigest()=='586c2a193e5ffaf11229a94189e07aec372f793ec2a92d1901325661272cdc5c'
b=json.loads((D/'board.json').read_bytes());local.placement(b);local.routes(b,json.loads((D/'routes.json').read_bytes()))
assert (D/'control/board-1j.json').read_bytes()==(old/'board.json').read_bytes()
assert (D/'control/routes-1j.json').read_bytes()==(old/'routes.json').read_bytes()
for f in ('probes.csv','omit.csv','graph.csv','histories.csv','charge-control.csv','charge-faults.csv','charge-blind.csv','thermal-pair.csv','veto.csv','compound.csv','held.csv','separated.csv','timing-faults.csv','missed.csv','arm-opens.csv'):
    assert (old/'review'/f).read_bytes()==(R/f).read_bytes(),f
# Retain every previous minimum. Require all five previously omitted checks to run.
control=json.loads((old/'review/cart.kicad_pro').read_bytes())
previous=json.loads((old/'review/all.json').read_bytes())['ignored_checks']
assert len(previous)==5
control['board']['design_settings']['rule_severities']={key['key']:'warning'for key in previous}
assert json.loads((R/'cart.kicad_pro').read_bytes())==control
assert not json.loads((R/'all.json').read_bytes())['ignored_checks']
print('project minima unchanged; enabled five extra checks')
for name in ['bench-population' ,'terminals']:
    a,c=[list(csv.reader((root/'review'/(name+'.csv')).open()))for root in (old,D)]
    if name=='bench-population':
        for row in a[1:]:
            assert row[0]=='1j · review only';row[0]='1k · review only'
            if row[1]=='C5':
                assert row[5:7]==['15.1000mm','-40.2000mm'];row[5:7]=['15.3500mm','-39.8500mm']
    else:
        for row in a[1:]:
            if row[0]=='C5':
                assert row[4]=='40.2';row[3:5]=[str(round(float(row[3])+.25,4)),'39.85']
    assert a==c,name
print('fit, package, pins, data nets, probes, ARM cuts and sampled fault cases unchanged')
# Compare actual native paths in world coordinates, not merely the router intent.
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
assert keys=={(('U2',10),('C5',1)),(('C5',1),('TP23',1)),(('R3',2),('C5',2))},keys
print('compiled terminal pairs',len(v),'changed native routes',len(keys))
# Verify each local segment directly against the compiled path, ignoring only repeated same-position points.
for r in json.loads((D/'routes.json').read_bytes()):
    key=tuple((b['pads'][r[k]]['ref'],b['pads'][r[k]]['pin']) for k in ('a','b'))
    if key not in keys:continue
    actual=[]
    for t,x,y,l,w,fr,to in v[key]:
        if t=='wire':
            assert abs(w-r['width'])<1e-6
            p=[x,y,{'top':0,'bottom':3}[l]]
            if not actual or actual[-1]!=p:actual.append(p)
    def length(path):return sum(math.dist(a[1:3],z[1:3])for a,z in zip(path,path[1:]))
    print(key,'center-to-center excluding barrels, mm:',length(u[key]),'to',length(v[key]))
    if key[0]==('U2',10):assert length(v[key])<=3.,('compiled route above 3 mm',length(v[key]))
    expected=list(r['path'])
    for kind,loc in [('a',0),('b',-1)]:
        land=b['pads'][r[kind]]; center=[land['x'],land['y'],0]
        if center!=expected[loc]:
            if loc==0:expected.insert(0,center)
            else:expected.append(center)
    assert actual==expected,(key,actual,expected)
window=box(12.45,-42.60,17.35,-36.90);legend=box(37,-76,67,-72)
oldf=old/'review/film'
def objects(f):
    data=(g.ExcellonFile if f.suffix=='.drl' else g.GerberFile).open(f)
    return [p for e in data.objects for p in e.to_primitives(g.MM)]
def keyed(items):return collections.Counter(map(str,items))
films=lambda root:{p.name for p in root.iterdir() if p.suffix!='.gbrjob'}
assert films(oldf)==films(F)and len(films(F))==11
print('file, dropped, added, symmetric difference / outside window in mm^2')
for name in sorted(films(F)):
    a,c=[objects(p/name)for p in (oldf,F)]
    na,nc=keyed(a),keyed(c);left,right=na-nc,nc-na
    ext=Path(name).suffix
    if ext in ('.gbs','.gm1')or 'NPTH' in name:assert not left and not right
    if name=='cart-PTH.drl':
        holes=[p for p in c if str(p)in right]
        assert not left and len(holes)==2 and {(p.x,round(-p.y,5),p.r)for p in holes}=={(14.5,37.5,.125),(16.35,38.55,.125)}
    if ext in ('.g1','.g2'):
        assert not left and sum(right.values())==2
        assert {(p.x,round(-p.y,5),p.r)for p in c if str(p)in right}=={(14.5,37.5,.28),(16.35,38.55,.28)}
    if ext in ('.gts','.gtp'):assert sum(left.values())==sum(right.values())==2
    if left or right:
        region=legend if ext=='.gto' else window
        assert all(region.covers(shape(p))for items,delta in ((a,left),(c,right))for p in items if str(p) in delta),name
        def union(items):
            # All round silk dots match exactly; their locations are outside the changed label.
            return sh.union_all([shape(p) for p in items if not(ext=='.gto'and type(p).__name__=='Arc')])
        d=union(a).symmetric_difference(union(c));area=d.area;outside=d.difference(region).area
        assert outside<1e-7,(name,outside)
    else:area=outside=0
    print(name,sum(left.values()),sum(right.values()),round(area,8),outside)
authenticate()
print('1j manifest intact. The plated drill set includes two new ground holes. No removed holes.')
