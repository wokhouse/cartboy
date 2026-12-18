"""Check the 1m / 1n change, the 1k grid and every added land."""
from pathlib import Path
import hashlib,copy,json,sys,collections
D=Path(__file__).resolve().parent
assert __debug__
def board(name,expected):
    v=(D/name).read_bytes();assert hashlib.sha256(v).hexdigest()==expected;return json.loads(v)
base=board('control/board-1k.json','db3f24da53e3c1b0bf9ac39162563c6b46b19eb301745843553d4d21baeecade')
control=board('control/board-1m.json','eef65944588efb0b32bfc4090f3aea4e6c6277dd88a78ece424637a8a5ff5490')
changes={('U31', 8): ('', 'OBS_A'), ('U31', 9): ('GND', 'NOT_ARM_A'), ('U31', 10): ('GND', 'NOT_ARM_B'), ('U31', 11): ('', 'STOPPED_A'), ('U31', 12): ('GND', 'OFF_A'), ('U31', 13): ('GND', 'OBS_A'), ('U32', 3): ('BOTH_A', 'RUN_A'), ('U32', 4): ('KEEP_A', 'NOT_RUN_A'), ('U36', 2): ('RESET_N', 'SAFE_A'), ('U36', 5): ('NOT_ARM_A', 'STOPPED_A'), ('U33', 3): ('BOTH_B', 'RUN_B'), ('U33', 4): ('KEEP_B', 'NOT_RUN_B'), ('U37', 2): ('RESET_N', 'SAFE_B'), ('U37', 5): ('NOT_ARM_B', 'STOPPED_B'), ('U39', 8): ('', 'OFF_B'), ('U39', 9): ('GND', 'NOT_RUN_A'), ('U39', 10): ('GND', 'NOT_RUN_B'), ('U39', 11): ('', 'STOPPED_B'), ('U39', 12): ('GND', 'OFF_B'), ('U39', 13): ('GND', 'OBS_B')}
def placement(b):
    expected=copy.deepcopy(control)
    for (r,i),(old,new) in changes.items():
        part=expected['parts'][r];pad,=[t for t in expected['pads']if t['ref']==r and t['pin']==i]
        assert part['pins'][str(i)]==pad['net']==old
        part['pins'][str(i)]=pad['net']=new
    for r,src,x,y,signals in [('U40','U12',47,43,'BOTH_A GND BOTH_B KEEP_B V33 KEEP_A'),('C54','C45',49.5,43,'V33 GND'),('U41','U31',84,58.3,'NOT_RUN_A NOT_RUN_B OFF_A NOT_ARM_A NOT_ARM_B OBS_B GND - GND GND - GND GND V33'),('C55','C45',81,60,'V33 GND')]:
        org=base['parts'][src];add=copy.deepcopy(org);add.update(x=x,y=y,pads=[],pins={str(i):(''if n=='-'else n)for i,n in enumerate(signals.split(),1)})
        for i in org['pads']:
            pad=copy.deepcopy(base['pads'][i]);pad.update(ref=r,x=round(x+pad['x']-org['x'],4),y=round(y+pad['y']-org['y'],4),net=add['pins'][str(pad['pin'])]);add['pads'].append(len(expected['pads']));expected['pads'].append(pad)
        expected['parts'][r]=add
    assert expected==b, 'unapproved change outside 1n'
    assert {r for r,p in b['parts'].items()if p['hold']}==set('J2 F1 Q2 Q3 U5 U6 U8 L2'.split())
    print('1m to 1n: 20 terminal changes plus U40 U41 C54 C55. All old sites and omissions unchanged.')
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
    b=board('board.json','c5bfa2ea01ba504f2289d7fbf1a8e5471bc6bfef11c643edd54a2ce21f8fc9d9');placement(b);routes(b,json.loads((D/'routes.json').read_bytes()))

from math import hypot

def spacing(b):
    p,=[x for x in b['pads'] if x['ref']=='C5' and x['pin']==1]
    u=b['parts']['U2']
    return hypot(max(p['x']-p['w']/2-u['x']-1.5,0),max(u['y']-1.5-p['y']-p['h']/2,0))