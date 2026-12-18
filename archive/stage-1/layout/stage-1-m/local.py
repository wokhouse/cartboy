"""Only the crossed permission change is authorized on the frozen 1k reference."""
from pathlib import Path
import hashlib,copy,json,sys,collections
D=Path(__file__).resolve().parent
assert __debug__
def board(name,expected):
    v=(D/name).read_bytes();assert hashlib.sha256(v).hexdigest()==expected;return json.loads(v)
base=board('control/board-1k.json','db3f24da53e3c1b0bf9ac39162563c6b46b19eb301745843553d4d21baeecade')
changes={('U13',5):('PERMIT_A','RETAIN_A'),('U14',5):('PERMIT_B','RETAIN_B'),('U31',4):('RUN_B','PERMIT_B'),('U31',5):('GUARD_B','KEEP_B'),('U31',6):('QUAL_B','RETAIN_B')}
def placement(b):
    expected=copy.deepcopy(base)
    for (r,i),(old,new) in changes.items():
        part=expected['parts'][r];pad,=[t for t in expected['pads']if t['ref']==r and t['pin']==i]
        assert part['pins'][str(i)]==pad['net']==old
        part['pins'][str(i)]=pad['net']=new
    for r,src,x,y,signals in [('U39','U31',78,56,'PERMIT_A KEEP_A RETAIN_A RUN_B GUARD_B QUAL_B GND - GND GND - GND GND V33'),('C53','C45',75,57.5,'V33 GND')]:
        old=base['parts'][src];add=copy.deepcopy(old);add.update(x=x,y=y,pads=[],pins={str(i):(''if n=='-'else n)for i,n in enumerate(signals.split(),1)})
        for i in old['pads']:
            pad=copy.deepcopy(base['pads'][i]);pad.update(ref=r,x=round(x+pad['x']-old['x'],4),y=round(y+pad['y']-old['y'],4),net=add['pins'][str(pad['pin'])]);add['pads'].append(len(expected['pads']));expected['pads'].append(pad)
        expected['parts'][r]=add
    assert expected==b, 'unapproved change outside 1m'
    assert {r for r,p in b['parts'].items()if p['hold']}==set('J2 F1 Q2 Q3 U5 U6 U8 L2'.split())
    print('1k to 1m: five terminal changes plus U39 and C53. All old sites and omissions unchanged.')
def routes(b,r):
    pads=b['pads'];ns=collections.defaultdict(set);edges=collections.defaultdict(list)
    for i,t in enumerate(pads):
        if t['net']:ns[t['net']].add(i)
    for t in r:
        a,z=t['a'],t['b'];assert pads[a]['net']==pads[z]['net']==t['net'] and t['net'];edges[t['net']].append((a,z))
        for i,pt in [(a,t['path'][0]),(z,t['path'][-1])]:
            q=pads[i];assert pt[2]==0 and abs(q['x']-pt[0])<=q['w']/2+1e-6 and abs(q['y']-pt[1])<=q['h']/2+1e-6,(q,pt)
    assert ns.keys()==edges.keys()
    for name,group in ns.items():
        tree=edges[name];assert len(tree)==len(group)-1
        seen={min(group)}
        while True:
            prev=len(seen)
            for a,z in tree:
                if a in seen or z in seen:seen.update((a,z))
            if len(seen)==prev:break
        assert seen==group,name
    print(len(r),'trace pairs across',len(ns),'nets')
if __name__=='__main__':
    b=board('board.json','eef65944588efb0b32bfc4090f3aea4e6c6277dd88a78ece424637a8a5ff5490');placement(b);routes(b,json.loads((D/'routes.json').read_bytes()))

from math import hypot

def spacing(b):
    p,=[x for x in b['pads'] if x['ref']=='C5' and x['pin']==1]
    u=b['parts']['U2']
    return hypot(max(p['x']-p['w']/2-u['x']-1.5,0),max(u['y']-1.5-p['y']-p['h']/2,0))

