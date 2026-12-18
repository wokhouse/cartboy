"""Freeze the 1r circuit and allow exactly two V33 branch changes."""
from pathlib import Path
import hashlib,copy,json,sys,collections
D=Path(__file__).resolve().parent
assert __debug__
def board(name,expected):
    v=(D/name).read_bytes();assert hashlib.sha256(v).hexdigest()==expected;return json.loads(v)
base=board('control/board-1k.json','db3f24da53e3c1b0bf9ac39162563c6b46b19eb301745843553d4d21baeecade')
control=board('control/board-1o.json','1e0fd2063c5195d0b62098ac52f185f1c4190b71af4a05e49b8eec1c5726ef51')
def placement(b):
    p=board('control/board-1p.json','eb7459a54dc4aa0dd034ad4bec626265801bd9828ae003bd0ab613427b24dfb6')
    expected=copy.deepcopy(control)
    for ref,pin,was,net in [('U1',16,'ARM','ARM_A'),('U1',27,'','ARM_B'),('U20',13,'ARM','ARM_A'),('U23',13,'ARM','ARM_B'),('R30',1,'ARM','ARM_B'),('TP18',1,'ARM','ARM_B')]:
        q=expected['parts'][ref];pad,=[expected['pads'][i]for i in q['pads'] if expected['pads'][i]['pin']==pin]
        assert pad['net']==q['pins'][str(pin)]==was
        pad['net']=q['pins'][str(pin)]=net
    for ref,orig,x,y,sgn in [('R61','R30',35.2,48.3,-1),('TP31','TP18',41.8,50.2,1)]:
        t=copy.deepcopy(expected['parts'][orig]);t['pins']['1']='ARM_A';ids=[]
        for i in t['pads']:
            z=copy.deepcopy(expected['pads'][i]);z.update(ref=ref,x=round(x+sgn*(z['x']-t['x']),4),y=y,net=t['pins'][str(z['pin'])]);ids.append(len(expected['pads']));expected['pads'].append(z)
        t.update(x=x,y=y,angle=180 if sgn<0 else 0,pads=ids);expected['parts'][ref]=t
    assert p==expected
    for ref,x,y,ang in [('R61',51.1,50.85,0),('R30',58.96,59.66,180)]:
        t=expected['parts'][ref]
        for i in t['pads']:
            z=expected['pads'][i];z.update(x=round(x+t['x']-z['x'],4),y=y)
        t.update(x=x,y=y,angle=ang)
    assert b==expected, 'unexpected changes beyond the two pull-downs'
    assert {r for r,p in b['parts'].items()if p['hold']}==set('J2 F1 Q2 Q3 U5 U6 U8 L2'.split())
    print('1r to 1s: all terminals, positions, parts and holds retained.')
def routes(b,r):
    base=board('control/routes-1r.json','e5dc52eeb6ca7f2a945afd40dd7d398421863851e3138a90ca119cbfa5992191')
    assert len(r)==len(base)==612
    assert [i for i,t in enumerate(r)if base[i]!=t]==[34,92]
    for i in (34,92):
        t=r[i]; assert t['net']=='V33' and t['width']==.32
        assert dict(t,path=base[i]['path'])==base[i]
        assert all(pt[2]==0 for pt in t['path'])
        for a,z in zip(t['path'],t['path'][1:]):
            dx,dy=abs(a[0]-z[0]),abs(a[1]-z[1]); assert dx+dy>0
            assert not dx or not dy or abs(dx-dy)<1e-7
    assert r[342]==base[342]  # C24 return
    assert [(t['net'],t['a'],t['b'],t['width'])for t in r[-2:]]==[('GND',778,544,.22),('GND',591,332,.22)]
    pads=b['pads'];ns=collections.defaultdict(set);edges=collections.defaultdict(list)
    for i,t in enumerate(pads):
        if t['net']:ns[t['net']].add(i)
    for t in r:
        a,z=t['a'],t['b'];assert pads[a]['net']==pads[z]['net']==t['net'] and t['net'];edges[t['net']].append((a,z))
        for i,pt in [(a,t['path'][0]),(z,t['path'][-1])]:
            q=pads[i];assert pt[2]==0 and abs(q['x']-pt[0])<=q['w']/2+1e-6 and abs(q['y']-pt[1])<=q['h']/2+1e-6,(q,pt)
    assert ns.keys()==edges.keys()
    for name,group in ns.items():
        tree=edges[name]
        extra={'ARM_A':[(538,779)],'ARM_B':[(554,592)],'GND':[(778,544),(591,332)]}.get(name,[])
        assert len(tree)==len(group)-1+len(extra)
        assert all(tree.count(pair)==1 for pair in extra) and len({tuple(sorted(t)) for t in tree})==len(tree)
        if name=='GND':tree=tree[:-2]  # The original tree must remain complete on its own.
        seen={min(group)}
        while True:
            prev=len(seen)
            for a,z in tree:
                if a in seen or z in seen:seen.update((a,z))
            if len(seen)==prev:break
        assert seen==group,name
    print(len(r),'trace pairs across',len(ns),'nets')
if __name__=='__main__':
    b=board('board.json','142199574d3f64b73886395f7bb1a597aa68ba33c8a265bb8f137e11308269dc');placement(b);routes(b,json.loads((D/'routes.json').read_bytes()))

from math import hypot

def spacing(b):
    p,=[x for x in b['pads'] if x['ref']=='C5' and x['pin']==1]
    u=b['parts']['U2']
    return hypot(max(p['x']-p['w']/2-u['x']-1.5,0),max(u['y']-1.5-p['y']-p['h']/2,0))