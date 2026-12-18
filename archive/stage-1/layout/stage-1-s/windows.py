"""Replay raw pulse combinations, time corners and negative controls. All durations in us."""
from timed import *
import itertools,csv,subprocess
assert not sys.flags.optimize
H=D/'control/board-1h.json';B=D/'board.json'
assert hashlib.sha256(B.read_bytes()).hexdigest()=='142199574d3f64b73886395f7bb1a597aa68ba33c8a265bb8f137e11308269dc'
assert hashlib.sha256(H.read_bytes()).hexdigest()=='433047c2acca86f1e40e0e580cb46a92f13526783dd02612acfcf6dba989faf4'
def save(n,header,table):
    with (D/'review'/(n+'.csv')).open('w',newline='')as fp:
        w=csv.writer(fp);w.writerow(header);w.writerows(table)
def play(dev,seq):return [dev.drive(*x)for x in seq]
reset=[('R',1000)];good=[('-',40000)];grant=[('A',1000),('AK',1000),('A',1000),('AD',1000)];rise=[('A',1000)]
prime=reset+good+grant+rise
# Authenticate the legacy failure rather than accepting a nonzero status from a broken checker.
r=subprocess.run([sys.executable,'-B',str(D/'interval.py'),str(H)],capture_output=True,text=True)
assert r.returncode==1 and r.stderr.strip()=='REJECT split pulse restart 11',r
masks=[format(j,'04b')for j in range(16)];splits=[]
for a,b in itertools.product(masks,repeat=2):
    s=prime+[('A',6000,a),('A',1000),('A',6000,b)]
    outputs=[]
    for f in (H,B):
        for end in [rise+[('AD',1000)],grant]:
            dev=Device(f);tr=play(dev,s+end);assert tr[5]=='11'
            if f==B:assert [x[1]for x in dev.trace if x[1]!='00']==['11'],(a,b,tr)
            outputs.append(tr[-1])
    splits.append([a,b,*outputs])
save('separated',['first mask','second mask','1h','1h K','1s','1s K'],splits)
for ix,n in [(3,104),(4,0),(5,0)]:
    subset=[x for x in splits if '1111'not in x[:2]];assert len(subset)==225 and sum(r[ix]=='11' for r in subset)==n
print('6ms + 1ms gap + 6ms, all',len(splits),'pairs, excluding full masks',len(subset),'paired starts with fresh K 1h/1s',*[sum(x[j]=='11'for x in subset)for j in (3,5)])
from collections import Counter
# Include rearm held through recovery. At exact expiry the digital model processes timer completion first.
edges=[]
for da,db in itertools.product((12000,20000,28000),repeat=2):
    for width in sorted({1,6000,11999,12000,12001,19999,20000,20001,27999,28000,28001,40000}):
        result=[]
        for on,after in [(0,grant),(0,rise+[('AD',1)]),(1,[('AK',1000),('A',1000),('AD',1000)])]:
            dev=Device(B,(da,db));t=play(dev,prime+[('K'if on else '-',width)]+after)
            assert t[5]=='11';result.append(t[-1]);assert set(t[6:-1])=={'00'}
        assert result==[('11' if width>=max(da,db) else '00'),'00','00'],(width,result)
        edges.append([da,db,width,*result])
save('delay',['A us','B us','quiet us','idle rearm','no rearm','held rearm'],edges)
boot=0
for q in range(1<<10):
    for delay,expect in [(0,'00'),(11999,'00'),(40000,'11')]:
        dev=Device(B,initial=q);t=play(dev,reset+([('-',delay)] if delay else [])+grant)
        assert t[-1]==expect and not any(s[1]!='00' for s in dev.trace[:-1]),(q,t)
        boot+=1
print('delay rows',len(edges),'startup with valid reset',boot)
# Require cancellation independently on each side when the other side remains low throughout the gap.
interrupt=[]
for delay in (12000,20000,28000):
    for gap in (1,10,1000,50000):
        for mask in ['0000','1100','1101','1110']:
            dev=Device(B,(delay,delay));t=play(dev,prime+[('-',delay-1),('A',gap,mask),('-',delay-1)]+grant)
            assert t[-1]=='00' and t[5]=='11' and not any(x[1]!='00' for x in dev.trace[dev.trace.index(next(z for z in dev.trace if z[1]=='11'))+1:]),(gap,mask,t)
            interrupt.append([delay,gap,mask,t[-1]])
save('cancel',['delay us','gap us','low mask at gap','after idle K'],interrupt)
# Each reset and draw interrupts qualification, not just arm. A dead timer must prevent a grant.
cases=[]
def example(name,body,expect,force=None,pre=prime,end=grant):
    dev=Device(B,force=force);trace=play(dev,pre+body+end);assert trace[-1]==expect,(name,trace)
    cases.append([name,' '.join(trace),expect]);return dev
for gap in ('A','R','D'):
    example('cancel with '+gap,[('-',7000),(gap,1000),('-',7000)],'00')
    example('recover after '+gap,[('-',7000),(gap,1000),('-',40000)],'11')
for miss in [(),('U34',),('U35',),('U34','U35')]:
    example('miss MR cancellation: '+str(miss),[('-',7000),('A',1000,None,None,(),miss),('-',7000)],'11'if len(miss)==2 else '00')
for ch in 'AB':
    example('DONE low '+ch,good,'00',{'DONE_'+ch:0},pre=reset)
    example('DONE high '+ch,[('-',5000)],'00',{'DONE_'+ch:1})
example('both QUAL high + old split',[('A',6000,'0011'),('A',1000),('A',6000,'1100')],'00',{'QUAL_A':1,'QUAL_B':1})
example('both QUAL high + partial, no K',[('A',6000,'0011')],'00',{'QUAL_A':1,'QUAL_B':1},end=rise+[('AD',1000)])
example('both observers see long low, no run receiver, no K',[('A',40000,'0011')],'00',end=rise+[('AD',1000)])
example('two false observer lows long enough then loss of run inputs',[('A',40000,'0011'),('A',1000),('A',1000,'1100')],'00')
example('only one witness survives',[('-',40000,None,{'BOTH_A':0})],'01')
example('held draw through disarm after use',[('D',40000)],'00')
example('held draw; then low at idle',[('D',40000),('-',40000)],'11')
example('idle grant interrupted before any draw',[('-',500)],'11',pre=prime[:5])
example('held request through reset', [('ADR',1000),('AD',1000),('A',1000)],'00',pre=prime[:6])
save('limits',['scenario','commands AB','last'],cases)
print('gap checks',len(interrupt),'examples including intentional counterexamples',len(cases))