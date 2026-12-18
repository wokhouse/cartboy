"""Limited ideal logic checks against the gate pin map, not device or timing simulation."""
import csv,json,itertools
from pathlib import Path
D=Path(__file__).resolve().parent
p={r:{int(i):n for i,n in q['pins'].items()}for r,q in json.loads((D/'board.json').read_text())['parts'].items()}
outs={}
for r in ['U13','U14','U19','U20']:
    assert p[r][14]=='V33' and p[r][7]=='GND'
    for a,b,c in [(1,2,3),(4,5,6),(9,10,8),(12,13,11)]:
        if p[r][c]:outs[p[r][c]]=(p[r][a],p[r][b])
def run(seq,hold=None):
    state={'V33':True,'GND':False,'REARM':False,'DRAW':True,'READY_A':False,'READY_B':False,'EDGE_A':False,'EDGE_B':False};result=[]
    for token in seq.split():
        prev=state.copy();draw='D' in token
        state.update(OK='F' not in token,HOT_OK='H' not in token,COLD_OK='C' not in token,RESET_N='R' not in token,CABLE_FREE='U' not in token,ARM='A' in token,REARM='K' in token,DRAW=draw,IDLE=not draw,CHG_REQ='Q' in token)
        def evaluate():
            for _ in range(6):
                for n,(a,b) in outs.items():state[n]=state.get(a,False) and state.get(b,False)
        evaluate()
        for r in ['U10','U11']:
            for clear,d,clk,pre,q in [(1,2,3,4,5),(13,12,11,10,9)]:
                pin=p[r];assert pin[pre]=='V33'
                if not state[pin[clear]]:state[pin[q]]=False
                elif state[pin[clk]] and not prev[pin[clk]]:state[pin[q]]=state[pin[d]]
        evaluate()
        for r in ['U10','U11']:
            if not state[p[r][1]]:state[p[r][5]]=False
        evaluate()
        a,b=state[p['U8'][1]],state[p['U6'][1]]
        if hold=='A':a=True
        if hold=='B':b=True
        if 'H' in token or 'C' in token or 'R' in token:assert not state['ALLOW_CHG']
        result.append('1' if (a and b) else '0')
    return ''.join(result)
cases=[('held at startup','AD ADK AD','000'),('normal edge','AK A AD A','0010'),('two separate false edges also pass','AK A AD A AD','00101'),('arm during draw','K D AD','000'),('arm interrupted','AK A AD D AD','00100'),('fresh event after rearm','AK A AD ADF AD A AK A AD','001000001')]
for k,name in [('F','shared fault or timeout pulse'),('H','hot'),('C','cold'),('U','plug insertion'),('R','reset')]:
    cases.append((name,'AK A AD AD'+k+' AD A AD','0010000'))
    cases.append((name+' during idle rearm','AK'+k+' A AD','000'))
for n,s,t in cases:
    for stuck in [None,'A','B']:
        assert run(s,stuck)==t,(n,s,t,run(s,stuck))
for h,c,r,q in itertools.product([0,1],repeat=4):run('A'+h*'H'+c*'C'+r*'R'+q*'Q')
with (D/'review/logic.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow(['case','tokens','expected','observed','A stuck high','B stuck high'])
    for n,s,t in cases:w.writerow([n,s,t,run(s),run(s,'A'),run(s,'B')])
print(len(cases),'sequences × 3 final-drive states; digital samples only. Two false edges still pass.')
