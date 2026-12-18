"""Independent settled-logic test. Actual part pin maps; never a timing or safety proof."""
from pathlib import Path
from itertools import product
import sys, json, csv, hashlib
from collections import Counter
D=Path(__file__).resolve().parent
B=Path(sys.argv[1]) if len(sys.argv)>1 else D/'board.json'
p={r:{int(i):n for i,n in a['pins'].items()} for r,a in json.loads(B.read_bytes())['parts'].items()}
chips=sorted(r for r,a in json.loads(B.read_bytes())['parts'].items() if a['mpn']=='SN74HCS08DYYR')
gates={r:[(p[r][z],p[r][x],p[r][y]) for x,y,z in [(1,2,3),(4,5,6),(9,10,8),(12,13,11)]] for r in chips}
assert len({q for gs in gates.values() for q,a,b in gs if q})==4*len(chips)-(2 if 'U31' in p else 0)
assert all(q or (r=='U31' and a==b=='GND')for r,gs in gates.items() for q,a,b in gs)
# The clock for each readiness bit and the asynchronous clears come from the actual leads.
ffs=[tuple(p[r][j] for j in idx) for r in ('U10','U11') for idx in ((13,12,11,10,9),(1,2,3,4,5))]
assert all(pre=='V33' for cl,d,clk,pre,q in ffs)
# Independent implementation: keep the physical Q-bar level as the state variable.
inverted=set()
for r in ('U27','U28'):
    if r in p:
        for idx in ((1,2,3,4,6),(13,12,11,10,8)):
            if not p[r][idx[-1]]:continue
            assert p[r][idx[3]]=='V33'
            ffs.append(tuple(p[r][j] for j in idx));inverted.add(p[r][idx[-1]])
inputs=('CABLE_FREE','RESET_N','HOT_OK','COLD_OK','ARM','OK','OK_B')
outputs=[p[r][1] for r in ('U8','U6')]
assert outputs==['STOP_A','STOP_B']

def settle(s,stuck):
    # Resolve from scratch so open and cyclic nets are errors, not implicit lows.
    todo=[g for group in gates.values() for g in group if g[0]]
    while todo:
        prev=len(todo);nxt=[]
        for z,x,y in todo:
            if x in s and y in s:s[z]=stuck.get(z,s[x]&s[y])
            else:nxt.append((z,x,y))
        assert len(nxt)<prev,('unresolved',nxt);todo=nxt

def replay(low,stuck,when):
    # Start disarmed and idle; IDLE is already high, not a phantom release clock.
    # arm, rearm, draw, demand, recover while held, release, new draw without rearm
    history=[(0,0),(1,0),(0,0),(0,1),(0,1),(0,1),(0,0),(0,1)]
    mem={q:int(q in inverted) for _,_,_,_,q in ffs};old={clk:int(clk in ('IDLE','IDLE_B')) for _,_,clk,_,_ in ffs};traces=[]
    for t,(k,d) in enumerate(history):
        s=dict.fromkeys(inputs,1);s.update(GND=0,V33=1,CHG_REQ=0,REARM=k,RAW=d,HOT2_OK=1,COLD2_OK=1)
        if t==4:s[low]=0
        for ic in ['U12','U21']:
            for i,o in [(1,6),(3,4)]:s[p[ic][o]]=1-s[p[ic][i]]
        f=stuck if (when=='always' or t==4) else {}
        s.update(mem);settle(s,f)
        for cl,data,clk,_,q in ffs:
            if not s[cl]:mem[q]=int(q in inverted)
            elif s[clk] and not old[clk]:mem[q]=s[data]^int(q in inverted)
        old=s.copy()
        for i in range(5):
            s.update(mem);settle(s,f)
            clr=[q for cl,_,_,_,q in ffs if mem[q]!=int(q in inverted) and not s[cl]]
            if not clr:break
            for q in clr:mem[q]=int(q in inverted)
        else:raise ValueError('unstable memory')
        traces.append((''.join(str(s[x]) for x in outputs),str(s['READY_A'])+str(s['READY_B'])))
    return [a for a,b in traces],[b for a,b in traces]

# Single demand + single gate / single package. A mixed package forces all four
# outputs, regardless of their ordinary truth values. No power, supply or bridge faults.
cases=[('healthy','-','-',{},'always')]
for r,group in gates.items():
    for (q,a,b),pin in zip(group,(3,6,8,11)):
        if not q:continue
        cases.append(('high',r,str(pin),{q:1},'always'))
    for pattern in product([0,1],repeat=4):
        if any(not q and v for (q,a,b),v in zip(group,pattern)):continue
        cases.append(('package',r,''.join(map(str,pattern)),{q:v for (q,a,b),v in zip(group,pattern) if q},'demand'))
rows=[];bad=[];paired=[]
for mode,r,label,forced,when in cases:
    for low in inputs:
        v,m=replay(low,forced,when)
        # A stuck-high final command may precede a valid draw. Never count it as an all-off pass.
        assert v[3]=='11',(mode,r,label,low,v)
        assert '11' not in v[:3],(mode,r,label,low,v)
        if mode=='healthy':assert v[:3]==['00']*3
        joint='11' in v[4:];single=any(w!='00' for w in v[4:])
        obs='BOTH' if joint else 'ONE' if single else 'OFF'
        row=[mode,r,label,low,' '.join(v),' '.join(m),obs]
        rows.append(row)
        if joint or (mode=='healthy' and (single or set(m[4:])!={'00'})):bad.append(row)
        if mode=='high' and ((r=='U20' and label=='3' and low in inputs[:2]) or (r=='U19' and label=='3' and low in inputs[2:4])):paired.append(row)
        if r in ('U20','U23') and low in inputs[:5] and (single or set(m[4:])!={'00'}):bad.append(row)
print('gates',chips,'cases',len(rows),'outcomes',Counter((row[0],row[-1])for row in rows))
for row in paired:print('original fault',*row)
if len(sys.argv)==1:
    with (D/'review/veto.csv').open('w',newline='') as fp:
        w=csv.writer(fp);w.writerow(['scope','package','pin or 3/6/8/11','low input','commands AB','ready AB','post-demand']);w.writerows(rows)
if bad:
    for b in bad[:5]:print('REJECT',*b)
    sys.exit(1)
assert len(paired)==4 and all(row[-1]=='OFF' and set(row[-3].split()[4:])=={'00'} for row in paired)
assert set(chips)=={'U13','U14','U19','U20','U23','U24','U25','U29','U30','U31'}
print('no paired command after any modeled demand; check one-sided results separately')