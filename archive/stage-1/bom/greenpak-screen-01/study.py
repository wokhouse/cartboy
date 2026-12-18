from pathlib import Path
from hashlib import sha256
from itertools import product
from collections import Counter
import sys,csv
D=Path(__file__).resolve().parent
S=D.parents[1]/'layout'/'stage-1-s'
sys.path.insert(0,str(S))
B=S/'board.json'
assert __debug__ and sha256(B.read_bytes()).hexdigest()=='142199574d3f64b73886395f7bb1a597aa68ba33c8a265bb8f137e11308269dc'
assert sha256((S/'timed.py').read_bytes()).hexdigest()=='aa84008622a3863dae700366cfd723181210a8504a5b6a83b8a7b2ddb5e4dba7'
from timed import Device,decode
p,ff,gates,*_=decode(B)
start=[('R',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000),('A',1000)]
# Partition by actual output, not whole shared U38/U40. Absorb RETAIN from U39/31.
for ch,ids,draw,idle in [('A',(10,13,27,29,36),'DRAW','IDLE'),('B',(11,14,28,30,37),'DRAW_B','IDLE_B')]:
 n=lambda x:x+'_'+ch
 refs={'U%d'%i for i in ids}
 local=[(y,x,z) for y,x,z,r in gates if r in refs or y in (n('KEEP'),n('RETAIN'))]
 states=[(y,inv,c,d,k) for y,inv,c,d,k,r,_ in ff if r in refs or y==n('CREDIT')]
 driven={g[0] for g in local+states}
 used={w for y,x,z in local for w in (x,z)}|{w for y,inv,c,d,k in states for w in (c,d,k)}
 external={w for y,x,z,r in gates if y not in driven for w in (x,z)}|{w for y,inv,c,d,k,r,_ in ff if y not in driven for w in (c,d,k)}|{w for r in p if r not in {a[-1] for a in gates}|{a[-2] for a in ff} for w in p[r].values()}
 inputs=['OK','OK_B',draw,idle,'REARM',n('PERMIT'),n('QUAL'),n('RUN'),n('SAFE'),n('STOPPED'),'DONE_A','DONE_B']
 assert used-driven-{None,'V33'}==set(inputs)
 assert driven&external=={n('STOP'),n('WAIT'),n('GUARD')},driven&external
 order=inputs+list(map(n,['READY','EDGE','GUARD','FRESH','CREDIT']))
 checks=0
 for bits in product((0,1),repeat=len(order)):
  v=dict(zip(order,bits),V33=1)
  for y,x,z in local:v[y]=1-v[x] if z is None else v[x]&v[z]
  ref={y:(v[c],v[d],v[k],inv) for y,inv,c,d,k in states}
  a,b,d,i,r,perm,q,run,safe,stopped,t1,t2,rd,e,g,f,cr=bits
  both=t1&t2; quiet=safe&i; ok=a&b
  proposed={n('READY'):(ok&perm&(1-both),cr&i,r,0),n('EDGE'):(ok&run&f&q&rd,rd,d,0),n('GUARD'):(rd,1,i,1),n('FRESH'):(1-both,1,i,1),n('CREDIT'):(quiet,1,both,0)}
  assert ref==proposed and (v[n('STOP')],v[n('WAIT')],v[n('GUARD')])==(d&e,quiet&stopped,g)
  checks+=1
 print(ch,'input count',len(inputs),'output count',len(driven&external),'static checks',checks)
# Negative tests: consumed grant; same valid clock and successful first draw for each test.
# A single dead chip's visible outputs held constant. No additional ARM read fault.
results=[]
for variant,nets in [('external wait',['STOP','GUARD']),('integrated wait',['STOP','GUARD','WAIT'])]:
 for ch,vals,delays,disarm,k in product('AB',product((0,1),repeat=len(nets)),[(12000,28000),(28000,12000)],(0,6000,15000,40000),[0,1]):
  dev=Device(B,delays);assert [dev.drive(*ev) for ev in start]==['00']*5+['11','00']
  dev.force={n+'_'+ch:v for n,v in zip(nets,vals)}
  before=dev.drive('A',40000);mid=dev.drive('-',disarm) if disarm else before
  done=''.join(map(str,dev.done)); credit=''.join(str(dev.v['CREDIT_'+c]) for c in 'AB')
  recover=dev.drive('A',1000)
  if k:dev.drive('AK',1000);dev.drive('A',1000)
  end=dev.drive('AD',1000); valid=disarm>=max(delays) and bool(k)
  results.append([variant,ch,''.join(map(str,vals)),*delays,disarm,k,before,mid,done,credit,recover,end,int(valid)])
with (D/'faults.csv').open('w') as f:
 w=csv.writer(f);w.writerow('variant failed fixed timerA_us timerB_us disarm_us grant before mid done credit recover next full_wait_and_grant'.split());w.writerows(results)
for var in ['external wait','integrated wait']:
 neg=[row for row in results if row[0]==var and not row[-1]]; print(var,'negative tests',len(neg),Counter(row[-2] for row in neg));print('unexpected pairs',[row for row in neg if row[-2]=='11'][:4]);assert all('11' not in (row[7],row[8],row[11]) for row in neg)
for delay in (0,6000,15000,40000):
 d=Device(B,(12000,28000));assert [d.drive(*ev) for ev in start]==['00']*5+['11','00'];d.drive('A',40000)
 if delay:d.drive('-',delay)
 d.drive('A',1000);d.drive('AK',1000);d.drive('A',1000);assert d.drive('AD',1000)==('11' if delay>=28000 else '00')
print('healthy controls OK')
# Third partition: retain WAIT and QUIET as external gates on U31/U39; move QUAL/RETAIN inside.
# Channel programming interfaces not connected to the application controller in this concept.
for ch,ids,draw,idle in [('A',(10,13,27,29,36),'DRAW','IDLE'),('B',(11,14,28,30,37),'DRAW_B','IDLE_B')]:
 n=lambda x:x+'_'+ch
 refs={'U%d'%i for i in ids}
 local=[(y,x,z) for y,x,z,r in gates if (r in refs or y in (n('KEEP'),n('RETAIN'),n('QUAL'))) and y not in (n('WAIT'),n('QUIET'))]
 states=[(y,inv,c,d,k) for y,inv,c,d,k,r,_ in ff if r in refs or y==n('CREDIT')]
 driven={g[0] for g in local+states}
 used={w for y,x,z in local for w in (x,z)}|{w for y,inv,c,d,k in states for w in (c,d,k)}
 external={w for y,x,z,r in gates if y not in driven for w in (x,z)}|{w for y,inv,c,d,k,r,_ in ff if y not in driven for w in (c,d,k)}|{w for r in p if r not in {a[-1] for a in gates}|{a[-2] for a in ff} for w in p[r].values()}
 inputs=['OK','OK_B',draw,idle,'REARM',n('PERMIT'),n('RUN'),n('QUIET'),'DONE_A','DONE_B']
 assert used-driven-{None,'V33'}==set(inputs);assert driven&external=={n('STOP')}
 order=inputs+list(map(n,['READY','EDGE','GUARD','FRESH','CREDIT']))
 checks=0
 for bits in product((0,1),repeat=len(order)):
  v=dict(zip(order,bits),V33=1)
  for y,x,z in local:v[y]=1-v[x] if z is None else v[x]&v[z]
  ref={y:(v[c],v[d],v[k],inv) for y,inv,c,d,k in states}
  a,b,d,i,r,perm,run,quiet,t1,t2,rd,e,g,f,cr=bits
  both=t1&t2;keep=1-both;ok=a&b;entry=cr&i;health=ok&perm&keep;live=ok&run&f;valid=rd&g&run;clear=valid&live;stop=d&e
  proposed={n('READY'):(health,entry,r,0),n('EDGE'):(clear,rd,d,0),n('GUARD'):(rd,1,i,1),n('FRESH'):(keep,1,i,1),n('CREDIT'):(quiet,1,both,0)}
  assert ref==proposed and v[n('STOP')]==stop
  checks+=1
 print('split',ch,'inputs',inputs,'outputs',sorted(driven&external),'static checks',checks)
# Force every output of one affected package throughout each test, including the original WAIT gates.
packages={'split.A':['STOP_A'],'split.B':['STOP_B'],'split.U31':['QUIET_A','WAIT_A','OBS_A','STOPPED_A'],'split.U39':['QUIET_B','WAIT_B','OFF_B','STOPPED_B']}
for r in ['U31','U39','U36','U37','U20','U23']:
 packages['1s.'+r]=[p[r][i] for i in (3,6,8,11)]
rows=[]
for key,nets in packages.items():
 for vals,delays,disarm,k in product(product((0,1),repeat=len(nets)),[(12000,28000),(28000,12000)],(0,6000,15000,40000),[0,1]):
  dev=Device(B,delays);assert [dev.drive(*ev) for ev in start]==['00']*5+['11','00']
  dev.force=dict(zip(nets,vals));before=dev.drive('A',40000);mid=dev.drive('-',disarm) if disarm else before
  done=''.join(map(str,dev.done));credit=''.join(str(dev.v['CREDIT_'+c]) for c in 'AB');recover=dev.drive('A',1000)
  if k:dev.drive('AK',1000);dev.drive('A',1000)
  end=dev.drive('AD',1000);valid=disarm>=max(delays) and bool(k)
  rows.append([key,','.join(nets),''.join(map(str,vals)),*delays,disarm,k,before,mid,done,credit,recover,end,int(valid)])
with (D/'split.csv').open('w') as f:
 w=csv.writer(f);w.writerow('package nets fixed timerA_us timerB_us disarm_us grant before mid done credit recover next full_wait_and_grant'.split());w.writerows(rows)
for key in packages:
 neg=[row for row in rows if row[0]==key and not row[-1]];print(key,len(neg),Counter(row[-2] for row in neg));assert all('11' not in (row[7],row[8],row[11]) for row in neg)
 for row in neg:
  if row[-2]=='11':print('example',row);break
# 10-to-2 conservative version: do not move any U31/U39/U36/U37 gates.
# U38 and U40 split by channel. Only four signals leave each programmable package.
for ch,ids,draw,idle in [('A',(10,13,27,29),'DRAW','IDLE'),('B',(11,14,28,30),'DRAW_B','IDLE_B')]:
 n=lambda x:x+'_'+ch
 refs={'U%d'%i for i in ids}
 local=[(y,x,z) for y,x,z,r in gates if (r in refs or y in (n('KEEP'),)) and y not in (n('WAIT'),n('QUIET'))]
 states=[(y,inv,c,d,k) for y,inv,c,d,k,r,_ in ff if r in refs or y==n('CREDIT')]
 driven={g[0] for g in local+states}
 used={w for y,x,z in local for w in (x,z)}|{w for y,inv,c,d,k in states for w in (c,d,k)}
 external={w for y,x,z,r in gates if y not in driven for w in (x,z)}|{w for y,inv,c,d,k,r,_ in ff if y not in driven for w in (c,d,k)}|{w for r in p if r not in {a[-1] for a in gates}|{a[-2] for a in ff} for w in p[r].values()}
 inputs=['OK','OK_B',draw,idle,'REARM',n('RETAIN'),n('QUAL'),n('RUN'),n('QUIET'),n('BOTH'),n('ENTRY')]
 assert used-driven-{None,'V33'}==set(inputs);assert driven&external==set(map(n,['STOP','CREDIT','KEEP','GUARD']))
 order=inputs+list(map(n,['READY','EDGE','GUARD','FRESH','CREDIT']))
 checks=0
 for bits in product((0,1),repeat=len(order)):
  v=dict(zip(order,bits),V33=1)
  for y,x,z in local:v[y]=1-v[x] if z is None else v[x]&v[z]
  ref={y:(v[c],v[d],v[k],inv) for y,inv,c,d,k in states}
  a,b,d,i,r,retain,qual,run,quiet,both,entry,rd,e,g,f,cr=bits
  keep=1-both;health=a&b&retain;live=a&b&run;valid=rd&qual&f;clear=valid&live;stop=d&e
  proposed={n('READY'):(health,entry,r,0),n('EDGE'):(clear,rd,d,0),n('GUARD'):(rd,1,i,1),n('FRESH'):(keep,1,i,1),n('CREDIT'):(quiet,1,both,0)}
  assert ref==proposed and tuple(v[n(o)] for o in ('STOP','CREDIT','KEEP','GUARD'))==(stop,cr,keep,g)
  checks+=1
 print('conservative',ch,'inputs',inputs,'outputs',sorted(driven&external),'static checks',checks)

# Compare post-release faults, held active until final sample, then transient faults that vanish before the draw.
# Frozen external values, not latent internal corruption. Healthy channels are unchanged by partition.
rows=[]
for ch,vals,delays,disarm,k,heal in product('AB',product((0,1),repeat=4),[(12000,28000),(28000,12000)],(0,6000,15000,40000),[0,1],[0,1]):
 nets=[s+'_'+ch for s in ('STOP','CREDIT','KEEP','GUARD')]
 dev=Device(B,delays);assert [dev.drive(*ev) for ev in start]==['00']*5+['11','00']
 dev.force=dict(zip(nets,vals));before=dev.drive('A',40000);mid=dev.drive('-',disarm) if disarm else before
 if heal:dev.force={}
 recover=dev.drive('A',1000)
 if k:dev.drive('AK',1000);dev.drive('A',1000)
 end=dev.drive('AD',1000);valid=disarm>=max(delays) and bool(k)
 rows.append([ch,''.join(map(str,vals)),*delays,disarm,k,heal,before,mid,recover,end,int(valid)])
with (D/'conservative.csv').open('w') as f:
 w=csv.writer(f);w.writerow('channel STOP_CREDIT_KEEP_GUARD timerA_us timerB_us disarm_us grant healed before mid recover next full_wait_and_grant'.split());w.writerows(rows)
neg=[r for r in rows if not r[-1]];print('conservative negatives',len(neg),Counter(r[-2] for r in neg));assert not any('11' in r[7:11] for r in neg)
# Look at the original receiver counterexample separately. The partition leaves U20/U23 intact.
fail=[];trials=0
for part,vec,mask,k,heal in product(['U20','U23'],product([0,1],repeat=4),['00','01','10','11'],[0,1],[0,1]):
 if k and mask=='11':continue
 trials+=1;dev=Device(B,(12000,28000)); assert [dev.drive(*ev) for ev in start]==['00']*5+['11','00']
 dev.force={p[part][pin]:val for pin,val in zip((3,6,8,11),vec)};dev.drive('A',40000,mask)
 if heal:dev.force={}
 dev.drive('A',1000)
 if k:dev.drive('AK',1000);dev.drive('A',1000)
 out=dev.drive('AD',1000)
 if out=='11':fail.append([part,vec,mask,k,heal,out])
print('unchanged receiver negative cases',trials,'both return',len(fail),fail[:1]);assert len(fail)==8