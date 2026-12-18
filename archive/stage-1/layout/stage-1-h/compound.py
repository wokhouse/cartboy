"""Exercise the receiver of each readiness clear separately from the gate driving it.
Static, digital fault injection only. No assumption of deliberate use or physical shutdown.
"""
import json,csv,hashlib,itertools,sys,collections
from pathlib import Path
D=Path(__file__).resolve().parent
G=D/'control/board-1g.json'; R=D/'control/board-1h-rejected.json'; B=Path(sys.argv[1]) if len(sys.argv)>1 else D/'board.json'
assert not sys.flags.optimize
assert hashlib.sha256(G.read_bytes()).hexdigest()=='75dbc239df4da26152aa56ef6d94debc2ff33e40b905dbc884561784661f803a'
assert hashlib.sha256(R.read_bytes()).hexdigest()=='7728886f13e26706e33be328cfca478f787af4f97551c76cef7a7d646cab0ea2'
load=lambda f:json.loads(f.read_bytes())['parts']
low='ARM RESET_N HOT_OK COLD_OK CABLE_FREE OK OK_B'.split()
front='U20 U23 U27 U28'.split()
stop='U8 U6'.split()

def machine(f):
    data=load(f);p={r:{int(i):v for i,v in t['pins'].items()} for r,t in data.items()}
    gates={};storage=[]
    for r,t in data.items():
        if t['hold']:continue
        if t['mpn']=='SN74HCS08DYYR':
            for i,j,o in [(1,2,3),(4,5,6),(9,10,8),(12,13,11)]:
                if p[r][o]:gates[r+'.'+str(o)]=(p[r][i],p[r][j],p[r][o])
        if t['mpn']=='SN74HCS74BQAR':
            for row in ((1,2,3,4,5,6),(13,12,11,10,9,8)):
                cl,d,ck,pr,q,qb=[p[r][z] for z in row]
                if q or qb:
                    assert pr=='V33' and not(q and qb)
                    storage.append((r+'.'+str(row[0]),cl,d,ck,q or qb,int(bool(qb))))
    assert len(storage) in (6,8)
    def walk(seq,passed='11',stuck='-',masks=None):
        # A pulse is injected on four individual pin receivers before propagation, not the controller pin.
        prev={'REARM':0,'IDLE':1,'IDLE_B':1,'DRAW':0,'DRAW_B':0};states={q:inv for r,c,d,k,q,inv in storage};trace=[]
        for i,(arm,k,d,kill) in enumerate(seq):
            inp=dict.fromkeys(low,1);inp.update(V33=1,GND=0,ARM=arm,RAW=d,REARM=k,CHG_REQ=0,HOT2_OK=1,COLD2_OK=1)
            if kill:inp[kill]=0
            for r in ('U12','U21'):
                for a,b in ((1,6),(3,4)):inp[p[r][b]]=1-inp[p[r][a]]
            patch={} if not masks or i not in masks else dict(zip(front,masks[i]))
            def evaluate():
                vals={**inp,**states};pending=set(gates)
                while pending:
                    before=len(pending)
                    for label in sorted(pending):
                        a,b,z=gates[label]
                        if a not in vals or b not in vals:continue
                        y=vals[b]
                        if label in ('U20.11','U23.11') and label[:3] in patch:
                            assert b=='ARM';y=1-int(patch[label[:3]])
                        vals[z]=1 if label==stuck else vals[a]&y;pending.remove(label)
                    assert len(pending)<before
                return vals
            def clval(t,a):
                if t in ('U10.13','U11.13') and passed[int(t=='U11.13')]=='0':return 1
                if t in ('U27.1','U28.1') and t[:3] in patch:
                    assert a=='ARM';return 1-int(patch[t[:3]])
                return vals[a]
            vals=evaluate()
            for r,cl,dat,clk,q,inv in storage:
                if not clval(r,cl):states[q]=inv
                elif vals[clk] and not prev[clk]:states[q]=vals[dat]^inv
            for _ in range(10):
                vals=evaluate();clear={q:inv for r,c,_,_,q,inv in storage if not clval(r,c) and states[q]!=inv}
                if not clear:break
                states.update(clear)
            else:raise ValueError('unstable clear')
            prev=vals;trace.append(''.join(str(vals[p[r][1]])for r in stop))
        assert trace[4]=='11'
        return trace
    return gates,walk

def masks(n):return [''.join(b)for b in itertools.product('01',repeat=n)]
idle=(1,0,0,'');grant=(1,1,0,'');draw=(1,0,1,'');start=[(0,0,0,''),idle,grant,idle,draw]
boards=list(map(machine,[G,R,B]));examples=[];errors=[]
for high in ['-']+sorted(boards[-1][0]):
    for signal,passing in itertools.product(low,masks(2)):
        seq=start+[(1,0,1,signal),draw,idle,draw]
        tr=[fn(seq,passing,high)[5:] if high in gates or high=='-' else None for gates,fn in boards]
        a,rej,b=tr
        examples.append([high,signal,passing]+[' '.join(t) if t else '-'for t in tr]);
        if '11' in b or (a and any(q=='1' and z=='0' for q,z in zip(''.join(b),''.join(a)))):errors.append(examples[-1])
for s,stuck,passage,expected in [('ARM','U29.6','01','10'),('ARM','U30.6','10','01')]:
    line,=[row for row in examples if row[:3]==[stuck,s,passage]]
    assert line[3].startswith('00') and line[4].startswith(expected),line
if errors:sys.exit('REJECT compounded veto regression '+str(len(errors))+' '+str(errors[:2]))
print('veto and missed clear cases',len(examples),'new assertions vs 1g',len(errors),'one-sided',sum('1' in r[-1]for r in examples))
subsets=[]
for pat,passing in itertools.product(masks(4),masks(2)):
    out=[]
    for gates,fn in boards:
        for k in (0,1):
            seq=start+[idle,idle,idle]+([grant,idle] if k else [])+[draw]
            out.append(fn(seq,passing,masks={6:pat})[-1])
    assert out[4]=='00' and out[5]==''.join(str(int(a=='1' and b=='1' and '1' in pat[:2]))for a,b in zip(pat[2:],passing)),(pat,passing,out)
    subsets.append([pat,passing,*out])
print('post-release masks x readiness clear masks',len(subsets),'paired by revision, each without then with K',*[sum(row[i]=='11'for row in subsets)for i in range(2,8)])
assert [sum(row[i]=='11'for row in subsets)for i in (2,6,7)]==[7,0,3]
# A separate low at each set of receivers can accumulate before the next K.
seq=start+[idle,idle,idle,idle,idle,grant,idle,draw]
split=[]
for first,second in itertools.product(masks(4),repeat=2):
    zs=[]
    for k in (0,1):
        hist=list(seq);hist[10]=grant if k else idle
        zs.append(boards[-1][1](hist,masks={6:first,8:second})[-1])
    assert zs[0]=='00';split.append([first,second,*zs])
assert ['0011','1100','00','11'] in split
print('two-pulse tests',len(split),'paired following K without either sample a full pulse',sum('1111'not in row[:2] and row[-1]=='11' for row in split))
for name,fields,rows in [('compound',['output high','low signal','clear propagated AB','1g','rejected','1h'],examples),('capture',['arm low subset','clear propagated AB','1g','1g K','rejected','rejected K','1h','1h K'],subsets),('separated',['first low subset','second low subset','1h','1h K'],split)]:
    with (D/'review'/(name+'.csv')).open('w',newline='')as fp:
        w=csv.writer(fp);w.writerow(fields);w.writerows(rows)
