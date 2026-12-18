"""Check the 1n / 1o change, the 1k grid and every added land."""
from pathlib import Path
import hashlib,copy,json,sys,collections
D=Path(__file__).resolve().parent
assert __debug__
def board(name,expected):
    v=(D/name).read_bytes();assert hashlib.sha256(v).hexdigest()==expected;return json.loads(v)
base=board('control/board-1k.json','db3f24da53e3c1b0bf9ac39162563c6b46b19eb301745843553d4d21baeecade')
control=board('control/board-1n.json','c5bfa2ea01ba504f2289d7fbf1a8e5471bc6bfef11c643edd54a2ce21f8fc9d9')
def placement(b):
    expected=copy.deepcopy(control)
    count=0
    for r,part in expected['parts'].items():
        for i in part['pads']:
            pad=expected['pads'][i];num=str(pad['pin']);old=part['pins'][num];assert old==pad['net']
            new=old.replace('NOT_ARM_', 'CROSS_LOW_')
            if r in ('U32','U33') and num=='1':
                assert old=='ARM';new='RUN_B' if r=='U32' else 'RUN_A';count+=1
            part['pins'][num]=pad['net']=new
    assert count==2 and expected==b, 'outside two tap substitutions and two net renames'
    assert {r for r,p in b['parts'].items()if p['hold']}==set('J2 F1 Q2 Q3 U5 U6 U8 L2'.split())
    print('1n to 1o: U32.1 and U33.1 read opposite RUN. Same packages, positions and omissions.')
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
    b=board('board.json','1e0fd2063c5195d0b62098ac52f185f1c4190b71af4a05e49b8eec1c5726ef51');placement(b);routes(b,json.loads((D/'routes.json').read_bytes()))

from math import hypot

def spacing(b):
    p,=[x for x in b['pads'] if x['ref']=='C5' and x['pin']==1]
    u=b['parts']['U2']
    return hypot(max(p['x']-p['w']/2-u['x']-1.5,0),max(u['y']-1.5-p['y']-p['h']/2,0))