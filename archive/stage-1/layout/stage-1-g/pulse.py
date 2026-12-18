"""Differentiate a common ARM pulse from pulses which not all receivers see. Not a timing model."""
import itertools,copy,csv,hashlib
from pathlib import Path
from logic import pins,replay
D=Path(__file__).resolve().parent
B=D/'board.json';assert hashlib.sha256(B.read_bytes()).hexdigest()=='75dbc239df4da26152aa56ef6d94debc2ff33e40b905dbc884561784661f803a'
# REARM (K) starts low. On the samples marked Q below we borrow the CHG_REQ stimulus
# to encode a local ARM=high. Force it high at every sample EXCEPT the pulse sample.
# It is disconnected from its ordinary consumers so the charging path remains inert.
# Only this scratch *copy* of the graph uses that stimulus. Actual board does not.
terminals=[('U20',13),('U23',13),('U27',1),('U28',1)]
results=[]
for bits in itertools.product((0,1),repeat=4):
    p=pins(B)
    for r in p:
        for k,n in p[r].items():
            if n=='CHG_REQ':p[r][k]='GND'
    for (r,k),sees in zip(terminals,bits):
        assert p[r][k]=='ARM'
        if sees:p[r][k]='CHG_REQ'
    stages=[]
    for allow in (False,True):
        history='- AQ AKQ AQ ADQ AQ A AQ '+('AKQ AQ ' if allow else '')+'ADQ'
        t=replay(p,history);assert [r[6]for r in t[:6]]==[0,0,0,0,1,0]
        out='%d%d'%t[-1][4:6];stages.append(out)
        assert out==(''.join(map(str,bits[2:])) if allow or not any(bits[:2]) else '00'),(bits,allow,out)
    results.append([*bits,*stages])
assert [r[-2] for r in results if r[:4]==[0,0,1,1]]==['11']
assert results[-1][-2:]==['00','11']
with (D/'review/pulse.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow(['U20.13 low','U23.13 low','U27.1 low','U28.1 low','no rearm AB','idle rearm AB']);w.writerows(results)
print('ARM receiver subsets',len(results),'paired restart without rearm',sum(r[-2]=='11'for r in results),'paired after idle rearm',sum(r[-1]=='11'for r in results))
