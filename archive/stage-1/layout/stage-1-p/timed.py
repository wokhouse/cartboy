"""Pin replay through 1p: settle numbered terminals at transitions and timer completions.
Time in microseconds. Fully valid rail and perfect recognition unless deliberately overridden.
No propagation delay, analog threshold, metastability, real load or thermal model.
"""
import json,functools,itertools,sys,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
assert sys.flags.optimize==0
@functools.cache
def decode(path):
    b=json.loads(path.read_bytes());p={r:{int(i):z for i,z in t['pins'].items()}for r,t in b['parts'].items()}
    ff=[];comb=[];timers=[];labels={}
    for r,t in b['parts'].items():
        if t['hold']:continue
        n=p[r];code=t['mpn']
        if code=='SN74HCS08DYYR':
            for i,j,y in [(1,2,3),(4,5,6),(9,10,8),(12,13,11)]:
                if n[y]:comb.append((n[y],n[i],n[j],r));labels[r+'.'+str(y)]=n[y]
                else:assert n[i]==n[j]=='GND'
        if code=='SN74LVC2G14DCKR':
            for i,y in ((1,6),(3,4)):
                comb.append((n[y],n[i],None,r));labels[r+'.'+str(y)]=n[y]
        if code=='SN74HCS74BQAR':
            for idx in [(1,2,3,4,5,6),(13,12,11,10,9,8)]:
                cl,d,k,pr,q,qn=map(n.get,idx);assert bool(q)^bool(qn) and pr=='V33'
                ff.append((q or qn,int(bool(qn)),cl,d,k,r,idx[0]))
        if code=='TPS3808G33DBVR' and r!='U17':
            assert n[2]=='GND' and n[4]=='' and n[5]==n[6]=='V33'
            timers.append((n[3],n[1],r))
    assert len(ff)==(10 if timers else 8) and len(timers)in(0,2)
    targets={out for out,*_ in comb};assert len(targets)==len(comb)
    ordered=[]
    while comb:
        ok=[g for g in comb if not(set(g[1:3])&targets)];assert ok
        for g in ok:ordered.append(g);targets.remove(g[0]);comb.remove(g)
    receivers=['U20','U23']+(['U32','U33']if timers else ['U27','U28'])
    if timers and p['U32'][1]!='ARM':
        assert [p[r][i] for r in receivers[2:] for i in (1,3)]==['RUN_B','RUN_A','RUN_A','RUN_B']
        receivers=receivers[:2]
    assert p['U8'][1]=='STOP_A' and p['U6'][1]=='STOP_B'
    return p,ff,ordered,tuple(sorted(timers,key=lambda z:z[2])),receivers,labels
class Device:
    def __init__(self,path,delay=(12000,12000),force=None,initial=0):
        self.p,self.ff,self.order,self.timers,self.rx,self.labels=decode(path)
        self.limit=delay;self.force=force or {};self.age=[0,0];self.done=[0,0]
        self.q={q:inv^((initial>>i)&1)for i,(q,inv,*_)in enumerate(self.ff)}
        self.last={k:int(k in ('IDLE','IDLE_B'))for q,inv,c,d,k,r,pin in self.ff};self.now=0;self.trace=[]
    def logic(self):
        v=self.inp.copy();v.update(self.q)
        for i,(_,y,r)in enumerate(self.timers):v[y]=self.done[i]
        v.update(self.fault)
        for y,a,b,r in self.order:
            if y in self.fault:continue
            x=self.masked[r] if a in ('ARM','ARM_A','ARM_B') and r in self.masked else v[a]
            if (r,y) in self.taps:x=self.taps[r,y]
            v[y]=1-x if b is None else x&(self.masked[r]if b in ('ARM','ARM_A','ARM_B') and r in self.masked else v[b])
        return v
    def settle(self):
        v=self.logic()
        for i,(mr,y,r)in enumerate(self.timers):
            if not v[mr] and r not in self.miss:self.age[i]=self.done[i]=0
        v=self.logic()
        def clear(r,pin,n):
            if f'{r}.{pin}' in self.skip:return False
            return not(self.masked[r]if n=='ARM'and r in self.masked else v[n])
        for q,inv,cl,d,k,r,pin in self.ff:
            if clear(r,pin,cl):self.q[q]=inv
            elif v[k] and not self.last[k] and f'{r}.{pin+2 if pin==1 else 11}' not in self.skip:self.q[q]=v[d]^inv
        for _ in range(len(self.ff)+1):
            v=self.logic();reset={q:inv for q,inv,cl,_,_,r,pin in self.ff if self.q[q]!=inv and clear(r,pin,cl)}
            if not reset:break
            self.q.update(reset)
        else:raise ValueError('unstable asynchronous clears')
        for k in self.last:self.last[k]=v[k]
        self.v=v;self.out=''.join(str(v[self.p[r][1]])for r in ('U8','U6'))
        self.trace.append((self.now,self.out,''.join(str(v.get(k+'_'+ch,0)) for k in ['WAIT','DONE','CREDIT','READY','FRESH','EDGE']for ch in 'AB')))
    def drive(self,s,us,mask=None,force=None,skip=(),miss=()):
        # For 1o and 1p, two bits inject just the actual ARM inputs. Four bits also
        # override U32.1/U33.1, now on RUN_B/A. Six override .3 as well.
        self.taps={};self.masked={}
        assert us>=0
        if mask is not None:
            assert len(mask) in ((2,4,6) if len(self.rx)==2 else (4,)) and set(mask)<=set('01')
            self.masked={r:1-int(b) for r,b in zip(self.rx,mask)}
            for (r,pin),bit in zip([('U32',6),('U33',6),('U32',4),('U33',4)],mask[len(self.rx):]):
                self.taps[r,self.p[r][pin]]=1-int(bit)
        self.fault={**self.force,**(force or {})};self.skip=skip;self.miss=miss
        self.inp=dict(GND=0,V33=1,ARM=int('A'in s),REARM=int('K'in s),RAW=int('D'in s),CHG_REQ=0,HOT2_OK=1,COLD2_OK=1)
        if self.p['U20'][13]=='ARM_A':
            assert self.p['U23'][13]=='ARM_B'
            # Legacy A is a coordinated request, not an electrical connection.
            # X and Y assert A or B only, respectively. An ARM stop demands both low.
            common=self.fault.pop('ARM',None)
            for net,token in [('ARM_A','X'),('ARM_B','Y')]:
                self.inp[net]=int('A' in s or token in s) if common is None else common
            self.inp.pop('ARM')
        for c,n in zip('RUHCFB',['RESET_N','CABLE_FREE','HOT_OK','COLD_OK','OK','OK_B']):self.inp[n]=int(c not in s)
        self.settle()
        while us:
            active=[i for i,(mr,y,r) in enumerate(self.timers) if (self.v[mr] or r in miss) and not self.done[i]]
            dt=min([us]+[self.limit[i]-self.age[i] for i in active]);assert dt>0
            us-=dt;self.now+=dt;edge=False
            for i in active:
                self.age[i]+=dt
                if self.age[i]>=self.limit[i]:self.done[i]=1;edge=True
            if edge:self.settle()
        return self.out