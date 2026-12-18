"""Guard the 1k C5 rework before translation or production of review films."""
from math import hypot, dist
from pathlib import Path
import json, sys, hashlib, copy
D=Path(__file__).resolve().parent
if not __debug__: raise SystemExit('requires assertions')
def frozen(file,sha):
    blob=(D/'control'/file).read_bytes()
    assert hashlib.sha256(blob).hexdigest()==sha
    return json.loads(blob)
base=frozen('board-1j.json','3698e419ac41ba434d20bfcbf6630860dbbe69d5a275b1e46fceff469026601f')
prior=frozen('routes-1j.json','791297f0ec0523b1a932cfb2613f79ad30647de4f6c33655545b94e9e0e2a946')

def spacing(b):
    p,=[x for x in b['pads'] if x['ref']=='C5' and x['pin']==1]
    u=b['parts']['U2']
    return hypot(max(p['x']-p['w']/2-u['x']-1.5,0),max(u['y']-1.5-p['y']-p['h']/2,0))

def placement(b):
    gap=spacing(b)
    assert gap>=1.20,('U2 to C5.1 nominal mm',gap)
    expected=copy.deepcopy(base)
    for q in [expected['parts']['C5']]+[p for p in expected['pads'] if p['ref']=='C5']:
        q.update(x=round(q['x']+.25,5),y=round(q['y']-.35,5))
    assert b==expected,'only C5 and its two numbered lands may move'
    print('1j to 1k: C5 only; U2 gap, mm:',spacing(base),'to',gap)

def routes(b,r):
    pads=b['pads']
    def pins(t):return tuple((pads[t[k]]['ref'],pads[t[k]]['pin']) for k in ('a','b'))
    changed=[]
    for t,u in zip(prior,r,strict=True):
        if t==u:continue
        assert {**t,'path':u['path']}==u, pins(t)
        changed.append(pins(t))
        pts=u['path']
        for term,v in zip(('a','b'),(pts[0],pts[-1])):
            p=pads[u[term]]
            assert v[2]==0 and abs(v[0]-p['x'])<=p['w']/2 and abs(v[1]-p['y'])<=p['h']/2
        for (x,y,l),(xx,yy,m) in zip(pts,pts[1:]):
            assert (l==m) != ((x,y)==(xx,yy))
            if pins(t)==(('U2',10),('C5',1)):
                # Straight terminal-to-terminal segment. The compiler adds any missing center links.
                assert pts==[[12.85,42.35,0],[14.35,39.85,0]]
            else:assert x==xx or y==yy or abs(abs(x-xx)-abs(y-yy))<1e-8
    assert changed==[(('U2',10),('C5',1)),(('C5',1),('TP23',1)),(('R3',2),('C5',2))],changed
    def vias(routes):return [(t['net'],x,y)for t in routes for (x,y,l),(_,_,m) in zip(t['path'],t['path'][1:])if l!=m]
    old,new=map(vias,(prior,r))
    assert len(new)==len(set(new))==len(old)+2 and set(new)>set(old)
    assert set(new)-set(old)=={('GND',14.5,37.5),('GND',16.35,38.55)}
    def length(t):return sum(dist(a[:2],c[:2])for a,c in zip(t['path'],t['path'][1:]))
    assert length(r[205])<=3 and r[268]['path'][-5:]==prior[268]['path'][-5:]
    print('changes',changed,'added ground vias',sorted(set(new)-set(old)))
    for i in (205,268,314):print(pins(r[i]),'router path mm excluding pad-center extensions and barrels:',length(prior[i]),'to',length(r[i]))
if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else D
    b=json.loads((root/'board.json').read_bytes());from trial import trial as check;placement(check(b))
    import trial
    trial.trial(b)
    current=json.loads((root/'routes.json').read_bytes());assert len(current)==len(prior)
    assert hashlib.sha256((root/'routes.json').read_bytes()).hexdigest()=='6bd0b9f4d17123181786f018ddc68bbc4c161739c6ed999fd6c94a6658d412c7'
    print('trial route file matches pinned escapes')