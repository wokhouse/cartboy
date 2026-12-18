"""Explore the finite settled-state graph directly from terminals. No propagation time or power model."""
import hashlib,collections,json,itertools,csv,sys,copy
from pathlib import Path
D=Path(__file__).resolve().parent
F=D/'control/board-1f.json';G=D/'control/board-1g.json';H=D/'board.json'
assert sys.flags.optimize==0
assert hashlib.sha256(F.read_bytes()).hexdigest()=='9c2bcfed0a25008bc4f94fff22ba7a0dabe59ada1ac20f4007fdd82ae57fd00f'
assert hashlib.sha256(G.read_bytes()).hexdigest()=='75dbc239df4da26152aa56ef6d94debc2ff33e40b905dbc884561784661f803a'
assert hashlib.sha256(H.read_bytes()).hexdigest()=='433047c2acca86f1e40e0e580cb46a92f13526783dd02612acfcf6dba989faf4'
a,b,c=(json.loads(f.read_bytes())for f in (F,G,H))
expected=copy.deepcopy(b)
for r in ('R9','R30','R31','R44'):
    assert expected['parts'][r]['code']=='C25803'
    expected['parts'][r].update(code='C25804',mpn='0603WAF1002T5E')
for ch,ff,gate,idle in [('A','U27','U13','IDLE'),('B','U28','U14','IDLE_B')]:
    for ref,pin,old,new in [(ff,8,'','GUARD_'+ch),(ff,11,'GND',idle),(ff,12,'GND','V33'),(ff,13,'GND','READY_'+ch),(gate,9,'RUN_'+ch,'QUAL_'+ch)]:
        assert expected['parts'][ref]['pins'][str(pin)]==old
        expected['parts'][ref]['pins'][str(pin)]=new
        z,=[p for p in expected['pads'] if (p['ref'],p['pin'])==(ref,pin)]
        assert z['net']==old;z['net']=new
for r,orig,x,y,text in [('U31','U13',70,56,'RUN_A GUARD_A QUAL_A RUN_B GUARD_B QUAL_B GND - GND GND - GND GND V33'),('C45','C25',67,57.5,'V33 GND')]:
    obj=copy.deepcopy(expected['parts'][orig]);source=obj['pads']
    ix=len(expected['pads']);obj.update(x=x,y=y,pads=list(range(ix,ix+len(source))),pins={str(i):z if z!='-' else '' for i,z in enumerate(text.split(),1)})
    expected['parts'][r]=obj
    for i in source:
        p=copy.deepcopy(expected['pads'][i]);other=expected['parts'][orig]
        p.update(ref=r,net=obj['pins'][str(p['pin'])],x=round(p['x']-other['x']+x,4),y=round(p['y']-other['y']+y,4))
        expected['pads'].append(p)
assert c==expected,'unapproved change outside ten pins, four bias values and U31/C45' 
# Includes arbitrary, independent states on both timer outputs; no assumptions about their period.
signals='ARM REARM RAW CABLE_FREE HOT_OK COLD_OK RESET_N OK OK_B'.split()
alphabet=list(itertools.product((0,1),repeat=len(signals)))

def machine(board):
    nodes={};flops=[]
    for r,x in board['parts'].items():
        if x['hold']:continue
        p={int(k):v for k,v in x['pins'].items()}
        if x['mpn']=='SN74HCS08DYYR':
            for i,j,y in [(1,2,3),(4,5,6),(9,10,8),(12,13,11)]:
                if not p[y]:assert r=='U31' and p[i]==p[j]=='GND';continue
                assert p[y] not in nodes;nodes[p[y]]=(p[i],p[j])
        if x['mpn']=='SN74LVC2G14DCKR':
            for i,y in [(1,6),(3,4)]:assert p[y] not in nodes;nodes[p[y]]=(p[i],)
        if x['mpn']=='SN74HCS74BQAR':
            for cl,dat,clk,pr,q,inv in [(1,2,3,4,5,6),(13,12,11,10,9,8)]:
                assert p[pr]=='V33'
                if not(p[q] or p[inv]):assert p[cl]==p[clk]==p[dat]=='GND';continue
                flops.append((p[cl],p[dat],p[clk],p[q],p[inv]))
    assert len(flops)==(8 if board is c else 6)
    outputs=[board['parts'][r]['pins']['1']for r in ('U8','U6')];assert outputs==['STOP_A','STOP_B']
    def step(state,bits):
        q,lastk,lastd,lastout,spent=state
        vals=dict(zip(signals,bits));vals.update(GND=0,V33=1,HOT2_OK=1,COLD2_OK=1,CHG_REQ=0)
        def settle(memory):
            v=vals.copy()
            for n,(_,_,_,yes,no)in zip(memory,flops):
                if yes:v[yes]=n
                if no:v[no]=1-n
            def at(net):
                if net not in v:
                    args=nodes[net]
                    v[net]=1-at(args[0]) if len(args)==1 else at(args[0])&at(args[1])
                return v[net]
            return at
        # Inputs propagate before simultaneous clock capture. A clear dominates a clock.
        oldclock={'REARM':lastk,'DRAW':lastd,'DRAW_B':lastd,'IDLE':1-lastd,'IDLE_B':1-lastd}
        at=settle(q)
        tmp=tuple(0 if not at(cl) else at(dat) if at(clk) and not oldclock[clk] else was for was,(cl,dat,clk,_,_)in zip(q,flops))
        for _ in range(len(q)+1):
            at=settle(tmp);post=tuple(n&at(f[0])for n,f in zip(tmp,flops))
            if tmp==post:break
            tmp=post
        else:raise ValueError('clear did not converge')
        out=tuple(at(y)for y in outputs)
        assert out[0]==out[1] and (not any(out) or all([bits[0],*bits[2:]])),(state,bits,out)
        start=any(out) and not any(lastout)
        if start:assert not lastd and bits[2]
        again=start and spent
        return (tmp,bits[1],bits[2],out,bool(bits[0] and (spent or start))),again
    return step,len(flops)

def explore(board):
    # Begin with power valid, ARM low, no rearm or draw. Check convergence from all stored bits.
    step,n=machine(board);reset=((0,)*n,0,0,(0,0),False)
    for q in itertools.product((0,1),repeat=n):
        assert step((q,0,0,(0,0),False),(0,0,0,1,1,1,1,1,1))[0]==reset
    paths={reset:[]};todo=collections.deque([reset]);bad=[];edges=on=0
    while todo:
        node=todo.popleft()
        for bits in alphabet:
            nxt,violation=step(node,bits);edges+=1;on+=int(any(nxt[3]))
            if violation:bad.append(paths[node]+[bits])
            if nxt not in paths:paths[nxt]=paths[node]+[bits];todo.append(nxt)
    assert on>0 and len(paths)*len(alphabet)==edges
    return len(paths),edges,on,len(bad),' '.join(''.join(map(str,x))for x in bad[0]) if bad else '-'
summary=[]
for tag,board in [('1f',a),('1g',b),('1h',c)]:
    result=explore(board);print('state graph',tag,result)
    assert (result[3]>0)==(tag=='1f')
    summary.append([tag,*result])
with (D/'review/reach.csv').open('w',newline='')as file:
    wr=csv.writer(file);wr.writerow(['revision','reachable states','transitions','output high transitions','repeat transitions','shortest repeat in '+' '.join(signals)+' order']);wr.writerows(summary)