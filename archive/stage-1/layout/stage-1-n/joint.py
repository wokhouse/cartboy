from pathlib import Path
import csv,itertools,collections,sys,hashlib
D=Path(__file__).resolve().parent;R=D/'review'
assert __debug__
keys=['U20.13','U23.13','U32.1','U33.1'];mcu='U1.16';bias='R30.1'
with (R/'arm-opens.csv').open() as fp: cuts=list(csv.reader(fp))[1:]
with (R/'vectors.csv').open() as fp: cases=list(csv.reader(fp))[1:]
bad=collections.Counter((c[0],c[2]) for c in cases if c[-2:]==['11','11']and c[2]!='1111')
assert sum(bad.values())==48
hits=[]
for label,parts,prior in cuts:
    groups=[t.split() for t in parts.split(' / ')]
    assert {x for g in groups for x in g}==set(keys+[mcu,bias,'TP18.1'])
    def mask(bits):return ''.join(str(1-bits[next(i for i,g in enumerate(groups)if x in g)])for x in keys)
    for a in (0,1):
        possible=set();pulled=set()
        for z in itertools.product((0,1),repeat=len(groups)):
            v={p:y for group,y in zip(groups,z)for p in group}
            if v[mcu]!=a:continue
            possible.add(mask(z))
            if any(mcu in g and bias in g for g in groups) or not v[bias]:pulled.add(mask(z))
        assert a==0 or ('0011'in possible)==bool(int(prior))
        for chip,m in sorted(bad):
            if m in possible:hits.append([a,label,parts,chip,m,int(m in pulled)])
print('Cuts consider one sampling instant; disconnected groups may float. Same mask does not imply a permanent break can restore high at the next draw.')
with (R/'joint.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow(['arm source','cut','groups','additional failed package','mask','compatible with ideal pull']);w.writerows(hits)
for a in (1,0):
    subset=[r for r in hits if r[0]==a];print('ARM',a,'of',len(cuts)-1,'cuts: freely floating matches',len(set(r[1]for r in subset)),'with ideal bias',len(set(r[1]for r in subset if r[-1])),collections.Counter(r[4]for r in subset if r[-1]))
    print('example',next((r for r in subset if r[-1]),None))

# Replay one break with the steering output continuously high. Distinguish a maintained open
# from one which heals after the full timer interval but before any fresh request.
from timed import Device,decode
B=D/'board.json';assert hashlib.sha256(B.read_bytes()).hexdigest()=='c5bfa2ea01ba504f2289d7fbf1a8e5471bc6bfef11c643edd54a2ce21f8fc9d9'
pin=decode(B)[0];details=[]
for a,label,parts,ref,mask,pull_ok in hits:
    if not (a and pull_ok):continue
    assert mask=='0101' and ref=='U32'
    for heals,grant,force in itertools.product((0,1),(0,1),('--','1-','-1','11')):
        d=Device(B,(12000,28000))
        pre=[('R',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000),('A',1000)]
        assert [d.drive(*e)for e in pre]==['00']*5+['11','00']
        d.force={pin[ref][k]:1 for k,v in zip((4,6),force) if v=='1'}
        assert d.drive('A',40000,mask)=='00'
        after='0000'if heals else mask
        seq=['A']+(['AK','A']if grant else [])+['AD'];out=[d.drive(s,1000,after)for s in seq]
        assert all(s=='00'for s in out[:-1])
        assert out[-1]==('11'if heals and grant and force=='11'else '00')
        details.append([label,ref,mask,force,heals,grant,out[-1]])
with (R/'open-duration.csv').open('w',newline='')as fp:
    w=csv.writer(fp);w.writerow(['cut','chip','mask','forced outputs 4/6','arm restored','fresh request','next']);w.writerows(details)
print('cut histories',len(details),collections.Counter((r[4],r[-1])for r in details))
assert len(details)==272 and sum(r[-1]=='11'for r in details)==17