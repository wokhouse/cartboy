"""Check pin openings before, during, after use. No inferred physical current."""
from timed import Device,decode,D
from renewal import first
import csv,collections,itertools,hashlib,sys
assert __debug__
B=D/'board.json';R=D/'review';assert hashlib.sha256(B.read_bytes()).hexdigest()=='eb7459a54dc4aa0dd034ad4bec626265801bd9828ae003bd0ab613427b24dfb6'
p=decode(B)[0]
with (R/'terminals.csv').open()as f:rows=list(csv.DictReader(f))
for net,ends in [('ARM_A',{'U1.16','R61.1','TP31.1','U20.13'}),('ARM_B',{'U1.27','R30.1','TP18.1','U23.13'})]:
    assert {r['Ref']+'.'+r['Pin'] for r in rows if r['Net']==net}==ends
    assert {r+'.'+str(i) for r in p for i,n in p[r].items() if n==net}==ends
with (R/'source-joints.csv').open()as f:s=list(csv.DictReader(f))
for rev,pin,total,hit in [('1o','U1.16',144,10),('test','U1.16',144,0),('test','U1.27',144,0),('test','both low',144,10)]:
    z=[r for r in s if r['rev']==rev and r['contact']==pin]; keys=[(int(t['A_us']),int(t['B_us']),int(t['interval_us']),t['restored'],t['grant'])for t in z]
    assert len(set(keys))==len(keys)==total and sum(t['commands']=='11'for t in z)==hit
    for t,(a,b,us,h,g)in zip(z,keys):
        eligible=hit>0 and us>=max(a,b) and h=='1'and g=='new'
        assert t['commands']==('11'if eligible else '00')
    print(rev,pin,total,'post-use next draw',collections.Counter(r['commands']for r in z))
# New input method: command the actual surviving output, no force dict or receiver mask.
out=[]
for (state,n),(pin,raw),grant,delays in itertools.product([('unused',5),('active',6),('spent',7)],[(16,'Y'),(27,'X')],['none','held','fresh'],[(12000,28000),(28000,12000)]):
    d=Device(B,delays);k='K' if grant=='held' else ''
    assert [d.drive(s+(k if i>=4 else ''),t) for i,(s,t) in enumerate(first[:n])]==(['00']*5+['11','00'])[:n]
    held='D' if n==6 else '';d.trace.clear()
    loss=d.drive(raw+held+k,40000);assert d.v[p['U1'][pin]]==0
    keep=[''.join(str(d.v[g+'_'+ch])for ch in 'AB')for g in ('WAIT','READY','CREDIT')]
    healed=d.drive('A'+held+k,1000);idle=d.drive('A'+k,1000)
    if grant=='fresh':d.drive('AK',1000);d.drive('A',1000)
    z=d.drive('AD'+k,1000)
    assert loss==healed==idle=='00'and keep[:2]==['00','00']and all(e[1]=='00'for e in d.trace[:-1])
    assert z==('11' if state=='unused'and grant=='fresh' else '00')
    # A real low interval after release, with a new idle grant, must work on both sides.
    assert [d.drive(s,t) for s,t in [('A',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000)]]==['00']*5+['11']
    out.append([state,pin,grant,*delays,loss,*keep,healed,idle,z,d.out])
with (R/'phases.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow('state open_pin grant A_us B_us at_loss wait ready credit restored idle next after_full_cycle'.split());w.writerows(out)
print('phase tests',len(out),'next draw by state',collections.Counter((t[0],t[-2])for t in out),'healthy recovery',collections.Counter(t[-1]for t in out))
with (R/'arm-opens.csv').open()as f:cuts=[r for r in csv.DictReader(f)if r['removal'].startswith(('barrel','strip'))]
floating=[t for t in cuts if t['signal'].startswith('ARM_') and t['detached-taps']=='1' and t['detached-with-bias']=='0']
print('unbiased arm inputs',collections.Counter(t['signal']for t in floating),'out of',sum(t['signal'].startswith('ARM_')for t in cuts),'arm cuts')
for t in floating:print(t['signal'],t['removal'],t['partition'])
assert any(t['removal']=='barrel 48.6000 49.5000'and t['partition'].endswith('/ U20.13')for t in floating)
if '--gate' in sys.argv and floating:sys.exit('REJECT: a break can leave an arm input without a defined voltage')
