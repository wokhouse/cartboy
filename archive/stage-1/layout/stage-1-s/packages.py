"""Transient and sustained fault controls for the new timing path. Commands only."""
import csv,itertools,collections
from timed import *
B=D/'board.json';H=D/'control/board-1h.json'
start=[('R',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000),('A',1000)]
obs=[('A',6000,'0011'),('A',1000),('A',6000,'1100'),('A',1000)]
end=[('AK',1000),('A',1000),('AD',1000)]
results=[];last=[];p=decode(B)[0]
for r,pins in [('U31',[3,6,8,11]),('U39',[3,6,8,11]),('U41',[3,6]),('U40',[4,6]),('U32',[4,6]),('U33',[4,6]),('U34',[1]),('U35',[1]),('U36',[3,6,8,11]),('U37',[3,6,8,11]),('U38',[5,9])]:
    for mask in itertools.product([0,1],repeat=len(pins)):
        fault={p[r][i]:x for i,x in zip(pins,mask)};z=[]
        for pos in ('after release','active','before'):
            for suffix in [[('AD',1000)],end]:
                dev=Device(B);cut={'after release':len(start),'active':len(start)-1,'before':0}[pos];states=[]
                for j,ev in enumerate(start+obs+suffix):
                    if j==cut:dev.force=fault
                    states.append(dev.drive(*ev))
                if pos!='before':assert states[5]=='11'
                assert '11' not in states[6:],(r,fault,pos,states)
                assert '11' not in states[:5]
                results.append([r,'/'.join(map(str,pins)),''.join(map(str,mask)),pos,len(suffix)>1,' '.join(states)])
# Try a suppressed release clock branch; then both branches, per channel and common.
for mask in itertools.product((0,1),repeat=4):
    f=tuple(v for v,k in zip(('U27.3','U27.11','U28.3','U28.11'),mask)if k);tr=[]
    for board in (H,B):
        x=Device(board);y=[x.drive(*ev,skip=f)for ev in start+[('AD',1000)]];tr.append(y[-1]);assert y[5]=='11'
    assert tr[0]==tr[1]=='%d%d'%(mask[0]&mask[1],mask[2]&mask[3])
    last.append([''.join(map(str,mask)),*tr])
for name,cols,table in [('timing-faults',['part','pins','forced','onset','fresh rearm','commands'],results),('clocks',['miss U27.3/11 U28.3/11','1h','1s'],last)]:
    with (D/'review'/(name+'.csv')).open('w',newline='')as fp:
        w=csv.writer(fp);w.writerow(cols);w.writerows(table)
print('fixed timing package cases',len(results),'restart distribution',dict(collections.Counter(x[-1].split()[-1]for x in results)),'missed release masks',len(last))