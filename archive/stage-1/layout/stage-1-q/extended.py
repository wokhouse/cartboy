"""Pin-based checks of sustained, transient and simultaneous state changes.
Model scope: healthy supply, instantaneous cancellation, and no logic delay.
"""
import json,csv,hashlib,collections,itertools,sys
from timed import D,decode,Device
assert __debug__
R=D/'review';C=D/'control'
K=C/'board-1k.json';M=C/'board-1m.json';N=D/'board.json';T=C/'board-1n-trial.json'
for q,h in [(K,'db3f24da53e3c1b0bf9ac39162563c6b46b19eb301745843553d4d21baeecade'),(M,'eef65944588efb0b32bfc4090f3aea4e6c6277dd88a78ece424637a8a5ff5490'),(N,'142199574d3f64b73886395f7bb1a597aa68ba33c8a265bb8f137e11308269dc'),(T,'20b1aab8051cb569571550e3e6390f854087b094f4cc8fd1cf807fff50541d0a')]:
    assert hashlib.sha256(q.read_bytes()).hexdigest()==h
pin=decode(N)[0]
def event(d,s):
    d.drive(*s)
    return [''.join(str(d.v[k+'_'+ch])for ch in 'AB')for k in ('RUN','WAIT','DONE','CREDIT','READY','FRESH','GUARD','EDGE')]+[d.out]
first=[('R',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000),('A',1000)]
trace=[];rc=[]
for src,typ in [(K,'1k'),(M,'1m'),(T,'trial'),(N,'1q')]:
    for hold in ('','U','H','C'):
        for grant,stuck in itertools.product((0,1),repeat=2):
            dev=Device(src);events=[event(dev,s)for s in first];assert [x[-1]for x in events]==['00']*5+['11','00']
            if stuck:dev.force={'QUAL_A':1,'QUAL_B':1}
            seq=[('A'+hold,40000,'0011'),('A',1000)]+([('AK',1000),('A',1000)]if grant else [])+[('AD',1000)]
            for s in seq:events.append(event(dev,s))
            trace.extend([[typ,hold or '-',grant,stuck,i,token[0],*v]for i,(token,v)in enumerate(zip(first+seq,events,strict=True))]);final=events[-1][-1]
            assert not any(v[-1]!='00'for v in events[6:-1])
            if typ=='1k'and not hold:assert final==('11'if stuck else '00')
            if typ=='1m':assert final==('11'if grant else '00')
            if typ=='trial':assert final==('11'if hold and grant else '00')
            if typ=='1q':assert final=='00'
            rc.append([typ,hold or '-',grant,stuck,final])
for name,col,rows in [('pin-history','phase,input,run,wait,done,credit,ready,fresh,guard,edge,commands',trace),('differences','next',rc)]:
    with (R/(name+'.csv')).open('w',newline='')as f:
        w=csv.writer(f);w.writerow(('revision,veto,new request,both QUAL high,'+col).split(','));w.writerows(rows)
print('targeted comparison',len(rc),'scenarios and',len(trace),'observations')
# Original package outputs still involved in renewal. Check every fixed output vector, including those that assert only part of a package.
regs={'U31':[3,6,8,11],'U39':[3,6,8,11],'U41':[3,6],'U32':[4,6],'U33':[4,6],'U40':[4,6]}
results=[]
for part,outputs in regs.items():
    for vals in itertools.product('01',repeat=len(outputs)):
        fault={pin[part][i]:int(x)for i,x in zip(outputs,vals,strict=True)}
        for mask,onset,grant,restored in itertools.product(map('{:04b}'.format,range(16)),(4,5,6,7),(0,1),(0,1)):
            d=Device(N);w=[]
            seq=first+[('A',40000,mask),('A',1000)]+([('AK',1000),('A',1000)]if grant else [])+[('AD',1000)]
            for i,s in enumerate(seq):
                if i==onset:d.force=fault
                if restored and i==8:d.force={}
                w.append(d.drive(*s))
            assert not any(v!='00' for v in w[:5]+w[6:-1]);assert w[5]=='11' or onset in (4,5)
            results.append([part,''.join(vals),mask,onset,grant,restored,w[5],w[-1]])
with (R/'vectors.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow(['chip','fixed pins','mask','onset','new request','fault gone before rearm','first','next']);w.writerows(results)
print('sweep',len(results))
for tag,cond in [('no K',lambda r:not r[4]),('observer only new K',lambda r:r[4]and r[2]=='0011'),('other partial new K',lambda r:r[4]and r[2]not in ('0011','1111')),('full new K',lambda r:r[4]and r[2]=='1111')]:
    rows=[r for r in results if r[-2]=='11' and cond(r)]
    print(tag,len(rows),collections.Counter(r[-1]for r in rows),collections.Counter(r[0] for r in rows if r[-1]!='00'))
    print('examples',next((r for r in rows if r[-1]=='11'),None)if tag!='full new K'else '-')

assert len(results)==12288
paired=[r for r in results if r[-2]=='11' and (r[2]!='1111' or not r[4])]
assert len(paired)==8556
failed=[r for r in paired if r[-1]!='00']
assert len(failed)==48 and all(r[4]and r[-1]=='11'for r in failed)
assert {(r[0],r[2],r[1])for r in failed}=={('U32',mask,'11')for mask in ('0101','0111','1101')}|{('U33',mask,'11')for mask in ('1010','1011','1110')}
assert all(r[-1]=='00'for r in results if r[-2]=='11' and (not r[4]or r[2]=='0011'))
print('confirmed partial-stop counterexamples',collections.Counter((r[0],r[2])for r in failed))
if '--gate'in sys.argv and failed:sys.exit('REJECT: an inconsistent feedback input or a masked tap can restore both commands after rearm')