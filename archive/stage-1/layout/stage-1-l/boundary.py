"""1h to 1i logic; 1i to 1j land reduction; 1j to 1k C5 move, without treating old command tests as new timing evidence."""
import sys,hashlib,json,copy
from pathlib import Path
D=Path(__file__).resolve().parent
f=D/'control/board-1h.json';assert hashlib.sha256(f.read_bytes()).hexdigest()=='433047c2acca86f1e40e0e580cb46a92f13526783dd02612acfcf6dba989faf4'
a=json.loads(f.read_bytes());b=json.loads((Path(sys.argv[1]) if len(sys.argv)>1 else D/'board.json').read_bytes());p=b['parts']
assert not sys.flags.optimize
assert a['height']==b['height'] and a['width']==b['width'] and a['holes']==b['holes']
from pattern import pattern
import local
from trial import trial
local.placement(trial(b))
pattern(b)
b=local.base
p=b['parts']
old=(D/'control/board-1i.json').read_bytes();assert hashlib.sha256(old).hexdigest()=='8b51ce3f37288905c26b745309c8be2f878f38a3327b4187737c7daf2cc2bc3d'
prev=json.loads(old)
assert prev.keys()==b.keys() and all(prev[k]==b[k] for k in prev if k!='pads')
changed=[]
for i,(q,v) in enumerate(zip(prev['pads'],b['pads'],strict=True)):
    if q==v:continue
    assert {k for k in set(q)|set(v) if q.get(k)!=v.get(k)} <= {'x','y','w','h'}
    assert abs(q['x']-v['x'])+v['w']/2 <= q['w']/2+1e-7 and abs(q['y']-v['y'])+v['h']/2<=q['h']/2+1e-7
    changed.append((v['ref'],v['pin']))
assert sorted(changed)==[('U2',i)for i in range(1,21)]+[('U4',i)for i in range(1,11)]
pattern(b,alternate=False)
print('1i to 1j: 30 land reductions only, previous copper rectangles contain new lands')
b=prev
changes={('U10',12):('IDLE','ENTRY_A'),('U11',12):('IDLE_B','ENTRY_B'),('U27',1):('ARM','KEEP_A'),('U28',1):('ARM','KEEP_B')}
for (r,i),(orig,net)in changes.items():
    q=a['parts'][r];assert q['pins'][str(i)]==orig
    item,=[z for z in a['pads']if z['ref']==r and z['pin']==i];assert item['net']==orig
    q['pins'][str(i)]=item['net']=net
for r,q in a['parts'].items():assert p[r]==q,'unexpected change '+r
assert a['pads']==b['pads'][:len(a['pads'])]
extra={}
for n,ch,idle in ((0,'A','IDLE'),(1,'B','IDLE_B')):
    extra['U'+str(32+n)]=('U12',f'ARM GND BOTH_{ch} KEEP_{ch} V33 NOT_ARM_{ch}')
    extra['U'+str(34+n)]=('U17',f'DONE_{ch} GND WAIT_{ch} - V33 V33')
    extra['U'+str(36+n)]=('U13',f'{idle} RESET_N QUIET_{ch} QUIET_{ch} NOT_ARM_{ch} WAIT_{ch} GND BOTH_{ch} DONE_A DONE_B ENTRY_{ch} {idle} CREDIT_{ch} V33')
    extra['R'+str(57+n)]=('R32',f'V33 DONE_{ch}')
    extra['R'+str(59+n)]=('R40',f'WAIT_{ch} GND')
    extra['TP'+str(29+n)]=('TP11',f'DONE_{ch}')
extra['U38']=('U10','QUIET_A V33 BOTH_A V33 CREDIT_A - GND - CREDIT_B V33 BOTH_B V33 QUIET_B V33 GND')
for n in range(46,53):extra['C'+str(n)]=('C25','V33 GND')
assert set(p)==set(a['parts'])|set(extra)
for r,(alias,netstr)in extra.items():
    q=p[r];orig=a['parts'][alias]
    for k in ('code','mpn','hold','angle'):assert q[k]==orig[k] and not q['hold'],(r,k)
    assert q['pins']=={str(i):(''if n=='-' else n)for i,n in enumerate(netstr.split(),1)},r
    for i,j in zip(q['pads'],orig['pads'],strict=True):
        land=copy.deepcopy(a['pads'][j]);land.update(ref=r,x=round(land['x']-orig['x']+q['x'],4),y=round(land['y']-orig['y']+q['y'],4),net=q['pins'][str(land['pin'])]);assert land==b['pads'][i],(r,i)
assert sorted(i for r in p.values()for i in r['pads'])==list(range(len(b['pads'])))
assert {r for r,t in p.items()if t['hold']}==set('J2 F1 Q2 Q3 U5 U6 U8 L2'.split())
print('exact inherited layout & isolation, four terminal changes, additions',len(extra),'including two bare contacts')