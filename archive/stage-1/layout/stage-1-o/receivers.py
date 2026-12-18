"""Receiver-level comparison. Intervals in us. This is a digital screen, not a risk rate."""
from timed import D,Device,decode
from renewal import old,first
import csv,collections,itertools,hashlib,sys
B=D/'board.json';R=D/'review'
assert hashlib.sha256(B.read_bytes()).hexdigest()=='1e0fd2063c5195d0b62098ac52f185f1c4190b71af4a05e49b8eec1c5726ef51'
assert __debug__
def save(n,header,rows):
    with (R/(n+'.csv')).open('w',newline='')as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(rows)
for f,h in [('veto','7fec8e658eedddb964c7f536e87baffa668f05818b6fbe1eb91a54a58bdfd276'),('vectors','f4a9265e25614a92a6160d92dc0f49c961db35fac4038c28d22cd02d73facdc5')]:
    a=(D/'control'/(f+'-1n.csv')).read_bytes();assert hashlib.sha256(a).hexdigest()==h
    assert a==(R/(f+'.csv')).read_bytes(),f
print('identical fixed-pin vectors and veto records. Physical inputs differ: do not conflate these with ARM faults.')
# A single fixed-output fault begins after release. Compare every physical ARM input pattern.
# No independent errors at the four RUN readback pins in this first screen.
rows=[];mask2=['00','01','10','11'];normal={};problems=[]
for rev,path in [('1n',old),('1o',B)]:
    p=decode(path)[0]
    masks=[f'{i:04b}'for i in range(16)] if rev=='1n' else mask2
    for r in ['healthy','U32','U33','U40','U31','U39','U41','U20','U23']:
        pins=[] if r=='healthy' else [4,6] if r in ('U32','U33','U40') else [i for i in (3,6,8,11) if p[r][i]]
        for v in itertools.product(('0','1'),repeat=len(pins)):
            force={p[r][pin]:int(x)for pin,x in zip(pins,v)}
            for m,k,heal in itertools.product(masks,(0,1),(0,1)):
                dev=Device(path,(12000,28000))
                assert [dev.drive(*q)for q in first]==['00']*5+['11','00']
                dev.trace.clear();dev.force=force;dev.drive('A',40000,m)
                mid=[''.join(str(dev.v[g+'_'+ch])for ch in 'AB')for g in ('RUN','WAIT','CREDIT','FRESH','GUARD','READY')]
                if heal:dev.force={}
                dev.drive('A',1000)
                if k:dev.drive('AK',1000);dev.drive('A',1000)
                z=dev.drive('AD',1000);assert all(x[1]=='00' for x in dev.trace[:-1])
                row=[rev,r,'/'.join(map(str,pins))or'-',''.join(v)or'-',m,k,heal,*mid,z];rows.append(row)
                if r=='healthy':assert z==('11'if k and '0'not in m else '00')
                if ('0'in m or not k) and z!='00':problems.append(row)
                if rev=='1o' and r in ('U32','U33','U40','U31','U39','U41') and ('0'in m or not k):assert z=='00',row
save('receivers','rev package pins vector ARM-low grant healed run wait credit fresh guard ready next',rows)
for rev in ('1n','1o'):
    subset=[r for r in rows if r[0]==rev and ('0'in r[4] or not r[5])]
    print(rev,len(subset),'no full interval or no grant',collections.Counter(r[-1]for r in subset))
    print('unexpected',collections.Counter((r[1],r[4],r[-1]) for r in problems if r[0]==rev))
    for role in [('U32','U33'),('U20','U23')]:
        s=[r for r in subset if r[1]in role];print(role,len(s),collections.Counter(r[-1]for r in s))
assert any(r[0]=='1n' and r[1]=='U32' and r[-1]=='11'for r in problems)
# At most one bad read of the four RUN taps; then all independent tap errors.
# The control level is a real low applied to either, neither or both raw receivers.
p=decode(B)[0];feedback=[]
for raw,taps,chip,forced,k in itertools.product(mask2,[f'{i:04b}'for i in range(16)],('U32','U33'),('--','1-','-1','11'),(0,1)):
    correct=raw[::-1]+raw;errors=sum(i!=j for i,j in zip(correct,taps))
    d=Device(B);assert [d.drive(*e)for e in first]==['00']*5+['11','00']
    d.force={p[chip][j]:1 for j,c in zip((4,6),forced)if c=='1'}
    assert d.drive('A',40000,raw+taps)=='00';assert d.drive('A',1000)=='00'
    if k:assert d.drive('AK',1000)==d.drive('A',1000)=='00'
    last=d.drive('AD',1000)
    if not k or (raw!='11' and not errors):assert last=='00'
    feedback.append([raw,taps,correct,errors,chip,forced,k,last])
save('feedback','raw-low received-low expected-low mismatches package high4/6 fresh next',feedback)
miss=[r for r in feedback if r[0]!='11' and r[-1]!='00'];assert miss
print('incorrect readback cases with actual partial/disallowed restart',collections.Counter((r[3],r[-1])for r in miss))
print('first single tap + single output example',next(r for r in miss if r[3]==1 and r[5].count('1')==1))
if '--gate' in sys.argv and (miss or any(r[0]=='1o'for r in problems)):
    sys.exit('REJECT: an incorrect run report can still enable a restart')
