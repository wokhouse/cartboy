"""Require a new grant after a completed use. Control rows are pinned, not regenerated."""
from timed import Device,decode,D
from pathlib import Path
from collections import Counter
import sys,csv,hashlib,itertools
assert __debug__
b=Path(sys.argv[1]) if len(sys.argv)>1 else D/'board.json'
p=decode(b)[0]
old=D/'control/restart.csv'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='5564d4a79abd5ccc1c5af6c5028461c750c72b8793a37d9de2472a3833e38fcb'
with old.open() as fp:control=[r for r in csv.DictReader(fp) if r['stage']=='k']
assert len(control)==len({tuple(r.values())[1:6]for r in control})==720
start=[('R',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000),('A',1000)]
end=[('A',1000),('AD',1000)]
def prime(delay):
    d=Device(b,delay);t=[d.drive(*e)for e in start];assert t==['00']*5+['11','00'];return d
results=[]
for role in ['QUAL','U31']+(['U39']if 'U39'in p else []):
    for r in control:
        delay=tuple(int(r[k])for k in ('a_us','b_us'));d=prime(delay)
        pins=['QUAL_A','QUAL_B']if role=='QUAL'else [p[role][i]for i in (3,6)]
        d.force={n:1 for n,f in zip(pins,r['U31_3_6_high']) if f=='1'}
        partial=d.drive('A',int(r['us']),r['mask']);ready=''.join(str(d.v['READY_'+c])for c in 'AB')
        if role=='QUAL' and r['mask']=='0011':
            assert {d.v[n+'_'+c] for n in ('WAIT','DONE','CREDIT','GUARD','FRESH') for c in 'AB'}=={0}
        idle,final=[d.drive(*e)for e in end];assert partial==idle=='00' and d.v['BOTH_OK']==d.v['BOTH_DRAW']==1
        results.append([role,*delay,r['mask'],r['us'],r['U31_3_6_high'],r['next'],ready,final])
    print(role,Counter(x[-1] for x in results if x[0]==role))
# A permanent lockout cannot pass. The valid path must work repeatedly and held rearm must not count.
for delay in itertools.product((12000,20000,28000),repeat=2):
    d=prime(delay)
    for _ in range(3):
        t=[d.drive(*e)for e in [('-',40000),*start[2:]]];assert t==['00']*4+['11','00']
    assert [d.drive(e,40000)for e in ['K','AK','ADK','A','AD']]==['00']*5
if len(sys.argv)==1:
    with (D/'review/restart.csv').open('w',newline='')as f:
        w=csv.writer(f);w.writerow(['forced pair','a us','b us','mask','us','high','1k QUAL next','ready during low','next']);w.writerows(results)
if any(r[-1]!='00'for r in results):sys.exit('REJECT: command returned without rearm')
assert len(results)==2160
# Block timer completion upstream; old readiness alone cannot regenerate spent memories.
assert all(r[-2]=='11'for r in results if r[0]=='QUAL' and r[3]=='0011' and int(r[4])>=max(r[1:3]))
print('no reuse, qualified recovery and held rearm checked')
