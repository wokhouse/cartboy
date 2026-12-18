"""Explore the finite settled-state graph directly from terminals. No propagation time or power model."""
import hashlib,collections,json,itertools,csv,sys,copy
from pathlib import Path
D=Path(__file__).resolve().parent
F=D/'control/board-1f.json';G=D/'board.json'
assert sys.flags.optimize==0
assert hashlib.sha256(F.read_bytes()).hexdigest()=='9c2bcfed0a25008bc4f94fff22ba7a0dabe59ada1ac20f4007fdd82ae57fd00f'
assert hashlib.sha256(G.read_bytes()).hexdigest()=='75dbc239df4da26152aa56ef6d94debc2ff33e40b905dbc884561784661f803a'
a,b=(json.loads(f.read_bytes())for f in (F,G))
expected=copy.deepcopy(a)
for r,old in [('U27','READY_A'),('U28','READY_B')]:
    assert expected['parts'][r]['pins']['1']==old
    expected['parts'][r]['pins']['1']='ARM'
    z,=[p for p in expected['pads'] if (p['ref'],p['pin'])==(r,1)]
    assert z['net']==old;z['net']='ARM'
assert b==expected,'unapproved change outside two release clear pins'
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
                assert p[y] not in nodes;nodes[p[y]]=(p[i],p[j])
        if x['mpn']=='SN74LVC2G14DCKR':
            for i,y in [(1,6),(3,4)]:assert p[y] not in nodes;nodes[p[y]]=(p[i],)
        if x['mpn']=='SN74HCS74BQAR':
            for cl,dat,clk,pr,q,inv in [(1,2,3,4,5,6),(13,12,11,10,9,8)]:
                assert p[pr]=='V33'
                if not(p[q] or p[inv]):assert p[cl]==p[clk]==p[dat]=='GND';continue
                flops.append((p[cl],p[dat],p[clk],p[q],p[inv]))
    assert len(flops)==6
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
    return step

def explore(board):
    # Begin with power valid, ARM low, no rearm or draw. Check convergence from all stored bits.
    step=machine(board);reset=((0,)*6,0,0,(0,0),False)
    for q in itertools.product((0,1),repeat=6):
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
for tag,board in [('1f',a),('1g',b)]:
    result=explore(board);print('state graph',tag,result)
    assert (result[3]>0)==(tag=='1f')
    summary.append([tag,*result])
with (D/'review/reach.csv').open('w',newline='')as file:
    wr=csv.writer(file);wr.writerow(['revision','reachable states','transitions','output high transitions','repeat transitions','shortest repeat in '+' '.join(signals)+' order']);wr.writerows(summary)
