"""Guard the trial footprint against the pinned 1k board. No supplier approval implied."""
from pathlib import Path
import hashlib,json,sys,copy
D=Path(__file__).resolve().parent
assert __debug__
old=D/'control/board-1k.json'
assert hashlib.sha256(old.read_bytes()).hexdigest()=="db3f24da53e3c1b0bf9ac39162563c6b46b19eb301745843553d4d21baeecade"
initial=json.loads(old.read_bytes())
def finger(p): return 0<p['pin']<={'U2':20,'U3':10}.get(p['ref'],0)
def trial(b):
    ref=copy.deepcopy(initial);changes=[]
    for q in ref['pads']:
        if not finger(q):continue
        fields=[k for k in ('w','h')if q[k]==.2];k,=fields
        q[k]=.25;changes.append((q['ref'],q['pin']))
    diff=[(a['ref'],a['pin'])for a,c in zip(ref['pads'],b['pads'],strict=True)if a!=c]
    assert not diff,('wrong copper on trial',len(diff),diff[:4])
    assert len(changes)==30 and ref==b
    print('1k to 1l: exactly 30 wider lands; sites, centers, terminal assignments and all other geometry match')
    return initial
if __name__=='__main__':trial(json.loads(Path(sys.argv[1]).read_bytes()))

# Recreate 1k before adapting the short U2 escapes to centered terminals.
# The common .1 mm grid misses several pad axes by .05 mm. Keep every via fixed.
def center(routes):
    from copy import deepcopy
    out=deepcopy(routes)
    def adjust(i,ref,n,xy):
        t=out[i]; p=t['path'];pad=initial['pads'][t['a' if n>0 else 'b']]
        assert (pad['ref'],pad['pin'])==('U2',ref)
        old=p[:n] if n>0 else p[n:]
        assert all(l==0 for x,y,l in old)
        new=[[x,y,0] for x,y in xy]
        t['path']=new+p[n:] if n>0 else p[:n]+new
    adjust(4,19,-3,[(9.45,43.55),(10.05,43.55)])
    adjust(5,19,3,[(10.05,43.55),(9.45,43.55)])
    adjust(91,18,2,[(10.05,43.15),(10.05,42.75)])
    adjust(143,18,-2,[(11.45,43.15),(10.05,43.15)])
    adjust(144,13,-2,[(11.45,43.15),(11.45,41.75)])
    adjust(145,8,-2,[(11.45,43.15),(12.85,43.15)])
    adjust(147,7,2,[(12.85,43.55),(13.45,43.55)])
    adjust(147,4,-3,[(11.9,45.05),(11.85,45),(11.85,44.55)])
    adjust(179,3,3,[(11.45,44.55),(11.45,45),(11.5,45.05)])
    adjust(201,13,1,[(11.45,41.75),(11.45,41.15)])
    adjust(239,12,1,[(11.85,41.75),(11.85,41.05),(11.8,41)])
    adjust(388,10,1,[(12.85,42.35),(13.05,42.35)])
    adjust(394,11,1,[(12.25,41.75),(12.25,41.55)])
    adjust(403,2,-2,[(11.05,44.95),(11.05,44.55)])
    adjust(410,4,-3,[(11.9,45.05),(11.85,45),(11.85,44.55)])
    adjust(412,5,-2,[(12.30,44.5),(12.25,44.55)])
    adjust(112,5,-3,[(12.85,43.95),(12.25,44.55)])
    for i in (433,507):adjust(i,9,1,[(12.85,42.75),(13.45,42.75),(13.5,42.8)])
    for orig,t in zip(routes,out,strict=True):
        if orig==t:continue
        for (x,y,l),(xx,yy,m) in zip(t['path'],t['path'][1:]):
            assert (l==m)!=((x,y)==(xx,yy))
            assert x==xx or y==yy or abs(abs(x-xx)-abs(y-yy))<1e-7
    return out
