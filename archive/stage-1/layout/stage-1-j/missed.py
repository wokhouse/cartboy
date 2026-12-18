"""Extra timing faults: qualification must not accumulate if one timer observes the interruption."""
import csv,sys,hashlib,itertools
from timed import *
B=D/'board.json';assert hashlib.sha256(B.read_bytes()).hexdigest()=='3698e419ac41ba434d20bfcbf6630860dbbe69d5a275b1e46fceff469026601f'
initial=[('R',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000),('A',1000)]
grant=[('A',1000),('AK',1000),('A',1000),('AD',1000)]
rows=[]
for a,b in itertools.product((12000,20000,28000),repeat=2):
    for gap in (1,20,1000):
        for miss in [(),('U34',),('U35',),('U34','U35')]:
            d=Device(B,(a,b));z=min(a,b)-1
            # Choose the two quiet lengths so both are below even the shorter delay.
            # With large skew their sum may be shorter than the slower timer interval.
            h=initial+[('-',z),('A',gap,None,None,(),miss),('-',z)]+grant
            tr=[d.drive(*event)for event in h]
            assert tr[5]=='11' and not any(q!='00' for q in tr[6:-1]);eligible=len(miss)==2 and z*2+gap>=max(a,b)
            assert tr[-1]==('11'if eligible else '00'),(a,b,z,gap,miss,tr)
            rows.append([a,b,z,gap,'+'.join(miss)or'-',tr[-1]])
with (D/'review/missed.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow(['A us','B us','each low us','interrupt us','cancellation missed at','next commands']);w.writerows(rows)
print('missed-cancellation histories',len(rows),'paired restarts by missed receiver',{r:sum(x[-1]=='11'for x in rows if x[-2]==r)for r in ['-','U34','U35','U34+U35']})
