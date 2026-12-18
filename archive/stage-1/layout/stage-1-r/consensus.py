"""Require valid recovery without accepting a disagreement. Raw states, not heater current."""
from timed import D,Device,decode,itertools,hashlib,sys
from collections import Counter
import csv
assert __debug__
b= D/'board.json'if len(sys.argv)==1 else D/sys.argv[1]
p=decode(b)[0]
start=[('R',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000),('A',1000)]
masks=[''.join(s)for s in itertools.product('01',repeat=4)]
rows=[]
for mask,delays,t,request,force in itertools.product(masks,itertools.product((12000,20000,28000),repeat=2),(6000,12000,20000,28000,40000),('absent','held','new'),('clean','QUAL','U31','U39','U41')):
    d=Device(b,delays);held='K'if request=='held'else ''
    assert [d.drive(e+(held if i>=4 else ''),u) for i,(e,u) in enumerate(start)]==['00']*5+['11','00']
    if force=='QUAL':d.force={'QUAL_A':1,'QUAL_B':1}
    if force.startswith('U'):d.force={p[force][i]:1 for i in (3,6,8,11)if force in p and p[force][i]}
    assert d.drive('A'+held,t,mask)=='00'
    snapshot=[''.join(str(d.v[n+'_'+k]) for k in 'AB') for n in ('RUN','WAIT','DONE','READY','CREDIT')]
    assert d.drive('A'+held,1000)=='00'
    if request=='new':assert d.drive('AK',1000)==d.drive('A',1000)=='00'
    final=d.drive('AD'+held,1000)
    required=mask=='1111' and t>=max(delays) and request=='new'
    rows.append([mask,*delays,t,request,force,*snapshot,final,required])
assert len(rows)==10800
for f in ['clean','QUAL','U31','U39','U41']:
    v=[r for r in rows if r[5]==f]
    print(f,'invalid interval or no new edge:',Counter(r[-2]for r in v if not r[-1]),'good interval and new edge:',Counter(r[-2] for r in v if r[-1]))
if len(sys.argv)==1:
    with (D/'review/consensus.csv').open('w',newline='')as f:
        w=csv.writer(f);w.writerow(['mask','A us','B us','low us','rearm','forced high','run','wait','done','ready','credit','next','valid recovery input']);w.writerows(rows)
assert all(r[-2]=='11'for r in rows if r[-1]and r[5]=='clean')
bad=[r for r in rows if not r[-1] and r[-2]!='00']
if bad:print('first hidden restart',bad[0]);sys.exit('REJECT: incomplete disarm or no new edge')
