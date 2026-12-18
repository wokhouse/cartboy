"""Separate release tests with the real numbered netlist. Test old defect, candidate and intentional faults."""
import copy,csv,hashlib,itertools,json,sys
from pathlib import Path
from logic import pins,replay
D=Path(__file__).resolve().parent
old=D/'control/board-1e.json'; b=D/'board.json'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='094adf6418409abd013fa8ab09cb02f457b7b69eae20d253cab4ba89c2bbf4bb'
assert hashlib.sha256(b.read_bytes()).hexdigest()=='9c2bcfed0a25008bc4f94fff22ba7a0dabe59ada1ac20f4007fdd82ae57fd00f'
assert sys.flags.optimize==0
prior=pins(old);p=pins(b); out=[]
# Inputs settle between samples. Fast signals are outside this model.
def run(net,seq):return ['%d%d'%(r[4],r[5])for r in replay(net,seq)]
for r in ('U27','U28'):
    assert p[r][6] and p[r][3] not in ['V33','GND']
for tag,history in [('prior','A AK A AD A AD A AD'),('held K','A AK AK ADK AK ADK'),('pulse only','A AK A AD A AK A AD'),('real cycle','A AK A AD A - A AK A AD'),('arm only','A AK A AD A - A AD'),('timeout','A AK A AD AD! AD A AD'),('renewed on held draw','A AK A AD ADK AD A AD'),('repeat authorization','A AK A AD A - A AK A AD A - A AK A AD')]:
    left=run(prior,history);right=run(p,history)
    actual=[t for t in right if t!='00'];assert all(t=='11' for t in actual)
    if tag in ('prior','held K','pulse only'):assert left[-1]=='11' and right[-1]=='00'
    if tag in ('real cycle','repeat authorization'):assert right==left and right[-1]=='11'
    else:assert actual==['11'],(tag,actual)
    out.append([tag,history,' '.join(left),' '.join(right)])
# Force a missed edge at the release flip-flop pin only. The upstream timer still works.
seq='A AK A AD A AD A AD';faults=[]
for missing,last in [((), '00'),(('U27',),'10'),(('U28',),'01'),(('U27','U28'),'11')]:
    q=copy.deepcopy(p)
    for r in missing:q[r][3]='GND'
    trace=run(q,seq);assert trace[3]=='11' and trace[4]=='00' and trace[5]==trace[7]==last,(missing,trace)
    faults.append(['miss clock','+'.join(missing) or 'none',seq,' '.join(trace)])
# Simulate stuck-permissive release memory at one receiver or both, and shorted common fanout.
for bypass,last in [(('U29',),'10'),(('U30',),'01'),(('U29','U30'),'11')]:
    q=copy.deepcopy(p)
    for r in bypass:q[r][10]='V33'
    trace=run(q,seq);assert trace[5]==trace[7]==last
    faults.append(['stuck fresh','+'.join(bypass),seq,' '.join(trace)])
# Mutating B to A's grant output makes a single lost clock defeat both channels.
q=copy.deepcopy(p);q['U30'][10]=q['U27'][6];q['U27'][3]='GND';trace=run(q,seq);assert trace[-1]=='11'
faults.append(['common fanout + missed clock','U27',seq,' '.join(trace)])
# Exercise all raw patterns, both stable states of K, and both states of K on the first pulse.
checks=0;oldmulti=0
for bits in itertools.product([0,1],repeat=8):
    for ks in (0,1):
        for k1 in (0,1):
            h='A AK A'+k1*'K'+' '+' '.join('A'+d*'D'+ks*'K' for d in bits)
            before=run(prior,h)[3:];result=run(p,h)[3:]
            fresh=True;expect=[];prior_d=0
            for d in bits:
                if prior_d and not d:fresh=False
                expect.append('11' if fresh and d else '00');prior_d=d
            # A second K edge at the first high sample cancels READY, granting nothing in this history.
            if ks and not k1 and bits[0]:expect=['00']*len(bits)
            assert result==expect,(h,result,expect)
            oldmulti+=sum(v=='11' and (i==0 or before[i-1]=='00')for i,v in enumerate(before))>1
            checks+=1
assert oldmulti>0
for name,header,data in [('release',['case','samples','1e AB','1f AB'],out),('release-faults',['injection','scope','samples','1f AB'],faults)]:
    with (D/'review'/(name+'.csv')).open('w',newline='')as f:
        w=csv.writer(f);w.writerow(header);w.writerows(data)
print('8-sample histories',checks,'1e repeated',oldmulti,'1f repeated 0. Clock-loss controls',len(faults))
