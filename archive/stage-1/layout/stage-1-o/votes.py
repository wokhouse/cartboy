"""Electrical-only additional screen. Also retain expected failures as controls, never as approvals."""
from timed import D,Device,decode,itertools,hashlib,sys
from collections import Counter
import csv,json
assert __debug__
b=D/'board.json';assert hashlib.sha256(b.read_bytes()).hexdigest()=='1e0fd2063c5195d0b62098ac52f185f1c4190b71af4a05e49b8eec1c5726ef51'
p=decode(b)[0]
prime=[('R',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000),('A',1000)]
partial=[('A',40000,'0011')]
new=[('A',1000),('AK',1000),('A',1000),('AD',1000)]
examples=[]
def case(tag,pulse,grant=True,fail=None,expect='00'):
    d=Device(b);z=[d.drive(*e) for e in prime];assert z==['00']*5+['11','00']
    d.force=fail or {};t=[d.drive(*e) for e in pulse]
    snap=[''.join(str(d.v[r+'_'+c])for c in 'AB')for r in ('RUN','WAIT','DONE','FRESH','GUARD','READY','CREDIT')]
    u=[d.drive(*e)for e in (new if grant else (new[0],new[-1]))]
    assert all(y=='00'for y in t+u[:-1]) and u[-1]==expect,(tag,z,t,u,snap)
    examples.append([tag,grant,*snap,u[-1]])
case('observers alone',partial)
case('observers alone then run only',partial+[('A',1000),('A',1000,'1100')])
case('correct full low', [('-',40000)],expect='11')
case('full low but no new request',[('-',40000)],False)
for pin in 'UHCRFB':
    ev=[('A'+pin,40000,'0011')]
    case('observers plus veto '+pin,ev,expect='00')
    case('observers plus veto '+pin+' no rearm',ev,False)
for pair in ['U32','U33','U40']:
    for val in itertools.product([0,1],repeat=2):
        case(pair+' forced '+str(val),partial,fail={p[pair][i]:x for i,x in zip([4,6],val)})
case('both observers plus two false run returns',partial,fail={'NOT_RUN_A':1,'NOT_RUN_B':1},expect='11')
with (D/'review/votes.csv').open('w',newline='')as fp:
    w=csv.writer(fp);w.writerow(['after release','new rearm','run','wait','done','fresh','guard','ready','credit','next']);w.writerows(examples)
print(len(examples),'sequences. Observer-only under separate stop sources:',[r[0]for r in examples if r[-1]=='11'])