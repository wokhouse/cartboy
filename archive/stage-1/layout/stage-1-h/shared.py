"""Check shared qualification package separately from the 1h nominal pulse claim."""
import csv,hashlib,itertools,copy,sys
from pathlib import Path
from logic import pins,replay
D=Path(__file__).resolve().parent;B=D/'board.json'
assert not sys.flags.optimize and hashlib.sha256(B.read_bytes()).hexdigest()=='433047c2acca86f1e40e0e580cb46a92f13526783dd02612acfcf6dba989faf4'
p=pins(B);data=[]
for q in ('00','01','10','11','healthy'):
    u=copy.deepcopy(p)
    if q!='healthy':
        for gate,out,val in zip(('U13','U14'),(3,6),q):
            assert u[gate][9]==u['U31'][out]
            assert [(r,i)for r,z in u.items()for i,v in z.items()if v==u[gate][9]and r!='U31']==[(gate,9)]
            u[gate][9]='V33' if val=='1' else 'GND'
    for bits in itertools.product((0,1),repeat=4):
        m=copy.deepcopy(u)
        for r,pin,low in zip(['U20','U23','U27','U28'],[13,13,1,1],bits):
            assert m[r][pin]=='ARM'
            if low:m[r][pin]='LOCAL_ARM'
        seq='- A AK A AD A AX A AD';tr=['%d%d'%x[4:6]for x in replay(m,seq)]
        assert tr[4]==('11' if q=='healthy' else q) and tr[5:8]==['00']*3
        expected='00' if q=='healthy' or any(bits[:2]) else ''.join(str(int(v=='1')&w)for v,w in zip(q,bits[2:]))
        assert tr[-1]==expected,(q,bits,tr)
        data.append([q,''.join(map(str,bits)),seq,' '.join(tr)])
bad=[r[:2]for r in data if r[-1].split()[-1]=='11']
assert bad==[['11','0011']]
with (D/'review/shared.csv').open('w',newline='')as fp:
    w=csv.writer(fp);w.writerow(['U31.3/.6 forced throughout','arm receivers seeing low','samples','commands AB']);w.writerows(data)
print('U31 package and pulse combinations',len(data),'paired restarts without rearm',bad)
