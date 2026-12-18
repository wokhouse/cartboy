"""Recover the 1p strips from frozen paths. Replay on the same named signal, counting empty hits separately."""
import hashlib,csv,math,collections,itertools,json
from shapely.affinity import rotate,translate
from shapely.geometry import box
from pathlib import Path
D=Path(__file__).resolve().parent
C=D/'control'
def guarded(file,expect):
    data=(C/file).read_bytes();assert hashlib.sha256(data).hexdigest()==expect
    return data
paths=json.loads(guarded('routes-1p.json','9b62bb50072f29edfaa48ef206156a928f186e6e5aa2e470e6089be20302bb1d'))
history=guarded('cuts-1p.csv','12876da6dcb8a0736ef85e40c705b0b77125b41adf806196186ef897dfb45eac')
prior=[e for e in csv.DictReader(history.decode().splitlines()) if e['removal'].startswith(('strip','barrel'))]
assert len(prior)==len({(e['signal'],e['removal'])for e in prior})==274
points=collections.defaultdict(set)
for t in paths:
    if t['net'] not in {'ARM_A','ARM_B','RUN_A','RUN_B'}:continue
    for (x,y,l),(u,v,m) in itertools.pairwise(t['path']):
        if l!=m:continue
        for s in (.5,.33,.67,.2,.8):
            xx=x*(1-s)+u*s;yy=-y*(1-s)-v*s
            name='strip L%d %.4f %.4f'%(l,xx,-yy)
            points[t['net'],name].add((l,xx,yy,round(math.degrees(math.atan2(y-v,u-x))%180,6)))
rows=[]
def measure(net,isolated,barrels,partition,driver,bias,taps):
    for case in prior:
        if case['signal']!=net:continue
        name=case['removal'];layers=isolated.copy();plated=barrels;area=''
        if name.startswith('barrel'):
            def same(p):return name=='barrel %.4f %.4f'%(p.centroid.x,-p.centroid.y)
            plated=[(j,h)for j,h in barrels if not same(h)]
            hit=len(barrels)-len(plated);assert hit in (0,1)
        else:
            (l,xx,yy,angle),=points[net,name]
            blade=translate(rotate(box(-.025,-.13,.025,.13),angle),xx,yy)
            area=round(isolated[l].intersection(blade).area,9);hit=int(area>0)
            if hit:layers[l]=isolated[l].difference(blade)
        groups=partition(layers,plated)
        detached=[p for p in groups if driver not in p for t in taps if t in p]
        pull=sum(bias in p for p in groups for t in taps if t in p)
        oldlost=int(case['detached-taps'])-int(case['detached-with-bias'])
        rows.append([net,name,case['partition'],oldlost,hit,area,' / '.join(' '.join(p)for p in groups),len(detached),sum(bias not in p for p in detached),pull])
def finish():
    assert len(rows)==len(prior)
    with (D/'review/replay-1p.csv').open('w',newline='')as f:
        w=csv.writer(f);w.writerow('signal removal prior_partition prior_without_drive_or_pull hit lost_mm2 partition detached without_drive_or_pull taps_with_bias'.split());w.writerows(rows)
    for label in ['ARM_A','ARM_B','ARM','RUN']:
        a=[r for r in rows if r[0].startswith(label)]
        print(label,'sites',len(a),'metal or plating hit',sum(r[4]for r in a),'empty',sum(not r[4] for r in a),'detached counts',dict(collections.Counter(r[7] for r in a)))
        if label=='ARM':
            broken=[r for r in a if r[3]]
            print('previously without source and bias',len(broken),'metal or plating hit',sum(r[4] for r in broken),'now without bias',sum(r[-1]!=1 for r in broken))
            assert len(a)==62 and len(broken)==11 and all(r[-1]==1 and r[8]==0 for r in a)
            site,=[r for r in a if r[1]=='barrel 48.6000 49.5000']
            assert site[4] and site[7]==1 and 'R61.1 U20.13' in site[6]
            print('same barrel',site[1],site[2],'->',site[6])
        if label=='RUN':assert len(a)==212 and max(r[7]for r in a)<=1
