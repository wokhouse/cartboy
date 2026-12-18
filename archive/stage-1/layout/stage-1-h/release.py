"""Separate release tests with the real numbered netlist. Test old defect, candidate and intentional faults."""
import copy,csv,hashlib,itertools,json,sys
from pathlib import Path
from logic import pins,replay
D=Path(__file__).resolve().parent
old=D/'control/board-1e.json'; b=D/'board.json'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='094adf6418409abd013fa8ab09cb02f457b7b69eae20d253cab4ba89c2bbf4bb'
assert hashlib.sha256(b.read_bytes()).hexdigest()=='433047c2acca86f1e40e0e580cb46a92f13526783dd02612acfcf6dba989faf4'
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
# Retain both 1g and 1h controls. Suppress specific clock branches, not the conditioner's other loads.
oldg=pins(D/'control/board-1g.json');seq='A AK A AD A AD A AD';faults=[]
def record(mode,scope,old,new,expect1,expect2):
    a,b=run(old,seq),run(new,seq)
    for tr,last in [(a,expect1),(b,expect2)]:
        assert tr[3]=='11' and tr[4]=='00' and tr[5]==tr[7]==last,(mode,scope,tr,last)
    faults.append([mode,scope,seq,' '.join(a),' '.join(b)])
for bits in itertools.product((0,1),repeat=4):
    oq,q=copy.deepcopy(oldg),copy.deepcopy(p)
    for (chip,pin),lost in zip([('U27',3),('U27',11),('U28',3),('U28',11)],bits):
        if lost:
            q[chip][pin]='GND'
            if pin==3:oq[chip][pin]='GND'
    record('miss release clocks',''.join(map(str,bits)),oq,q,'%d%d'%(bits[0],bits[2]),'%d%d'%(bits[0]&bits[1],bits[2]&bits[3]))
for bits in itertools.product((0,1),repeat=4):
    oq,q=copy.deepcopy(oldg),copy.deepcopy(p)
    for (chip,pin),high in zip([('U29',10),('U31',2),('U30',10),('U31',5)],bits):
        if high:
            q[chip][pin]='V33'
            if pin==10:oq[chip][pin]='V33'
    record('veto receivers high',''.join(map(str,bits)),oq,q,'%d%d'%(bits[0],bits[2]),'%d%d'%(bits[0]&bits[1],bits[2]&bits[3]))
# Negative architecture controls: join one and then both memory outputs across channels.
for both in (False,True):
    q=copy.deepcopy(p);oq=copy.deepcopy(oldg)
    for m in [oq,q]:m['U30'][10]=m['U27'][6];m['U27'][3]='GND'
    if both:q['U31'][5]=q['U27'][8];q['U27'][11]='GND'
    record('common fanout + missed clock','both' if both else 'first',oq,q,'11','11' if both else '00')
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
for name,header,data in [('release',['case','samples','1e AB','1h AB'],out),('release-faults',['injection','scope','samples','1g AB','1h AB'],faults)]:
    with (D/'review'/(name+'.csv')).open('w',newline='')as f:
        w=csv.writer(f);w.writerow(header);w.writerows(data)
print('8-sample histories',checks,'1e repeated',oldmulti,'1h repeated 0. Clock-loss controls',len(faults))