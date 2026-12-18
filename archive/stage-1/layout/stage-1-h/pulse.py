"""One completed draw, disarm receiver subsets and release-clock controls. Not pulse timing."""
import sys,itertools,copy,csv,hashlib,json
from pathlib import Path
from logic import pins,replay
D=Path(__file__).resolve().parent
G=D/'control/board-1g.json';assert hashlib.sha256(G.read_bytes()).hexdigest()=='75dbc239df4da26152aa56ef6d94debc2ff33e40b905dbc884561784661f803a'
old=pins(G);new=pins(Path(sys.argv[1]) if len(sys.argv)>1 else D/'board.json')
receivers=[('U20',13),('U23',13),('U27',1),('U28',1)]
def commands(p,h):return ['%d%d'%r[4:6]for r in replay(p,h)]
def test(p,mask,allow,interruption=''):
    # Use a private stimulus for just these ARM receivers. 1 means the receiver sees low.
    q=copy.deepcopy(p)
    for (r,i),sees in zip(receivers,mask):
        assert p[r][i]=='ARM'
        if sees:q[r][i]='LOCAL_ARM'
    h='- A AK A AD A AX A '+interruption+('AK A ' if allow else '')+'AD'
    tr=commands(q,h);assert tr[:6]==['00']*4+['11','00']
    assert all(x=='00'for x in tr[6:-1]);return tr[-1]
summary=[];misses=[]
for bits in itertools.product((0,1),repeat=4):
    a,b=[test(old,bits,allow)for allow in (False,True)]
    c,d=[test(new,bits,allow)for allow in (False,True)]
    visible=''.join(map(str,bits[2:]))
    assert (a,b)==(('00' if any(bits[:2]) else visible),visible)
    summary.append([*bits,a,b,c,d]);
    if c!='00' or d!=('00' if not any(bits[:2]) else visible):misses.append(summary[-1])
assert summary[-1][-2:]==['00','11']
if misses:sys.exit('REJECT stale permission at receiver mask: '+str(misses))
# Reconnect only the former redundant RUN input(s) to the legacy pin, proving sensitivity to either channel.
for mask,expected in [((), '00'),(('U13',),'10'),(('U14',),'01'),(('U13','U14'),'11')]:
    m=copy.deepcopy(new)
    for r in mask:m[r][9]=old[r][9]
    for allow in (False,True):assert test(m,(0,0,1,1),allow)==expected
# A loss of READY coincident with or following a partial renewal defeats this distinction with a NEW K.
extra=[]
for key in ('U','R','H','C','F','DK'):
    for mask in itertools.product((0,1),repeat=4):
        without,again=(test(new,mask,k,'A'+key+' A ')for k in [False,True])
        assert without=='00'
        if key!='DK':assert again==''.join(map(str,mask[2:]))
        extra.append([key,*mask,without,again])
for name,header,data in [('pulse',['U20.13 low','U23.13 low','U27.1 low','U28.1 low','1g no K','1g K','1h no K','1h K'],summary),('pulse-followup',['intervening','U20.13 low','U23.13 low','U27.1 low','U28.1 low','no K','fresh K'],extra)]:
    with (D/'review'/(name+'.csv')).open('w',newline='')as fp:
        w=csv.writer(fp);w.writerow(header);w.writerows(data)
print('receiver masks',len(summary),'1g/1h repeats w/o new K',*(sum(r[i]=='11' for r in summary)for i in [-4,-2]),'with new K',*(sum(r[i]=='11' for r in summary)for i in [-3,-1]),'extra stop cases',len(extra))