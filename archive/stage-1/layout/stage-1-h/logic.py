"""Sampled digital fault replay. The timers see their physical PB1 nets, not a test oracle.
Not a timing model. Observed and forced nodes are at nominal digital levels.
"""
import csv, json, sys, itertools
from pathlib import Path
D=Path(__file__).resolve().parent

def pins(path):
    return {r:{int(i):n for i,n in part['pins'].items()} for r,part in json.loads(path.read_text())['parts'].items()}

def replay(p,seq,forced=None,dead=None):
    # Each sample settles gate levels before clocks. Asynchronous clear dominates.
    # '!' is an elapsed timer interval, not an externally forced fault pulse.
    # To use it, PB1 must have been continuously low since the preceding sample.
    state={'GND':0,'V33':1,'REARM':0}; seen={}; record=[]
    gates=[(p[r][a],p[r][b],p[r][c]) for r in ['U13','U14','U19','U20','U23','U24','U25','U29','U30','U31'] if r in p
           for a,b,c in [(1,2,3),(4,5,6),(9,10,8),(12,13,11)] if p[r][c]]
    ffs=[tuple(p[r][j] for j in row) for r in ['U10','U11'] for row in [(1,2,3,4,5),(13,12,11,10,9)]]
    # Represent inverted-only outputs using private Q state, not a fictitious physical pad.
    used={}
    for r in ['U27','U28']:
        if r not in p:continue
        assert p[r][5]==p[r][9]=='' and p[r][6]
        if p[r][8]:
            q=r+'.guard';used[q]=p[r][8];ffs.append(tuple(p[r][j] for j in (13,12,11,10))+(q,))
        else:assert [p[r][i]for i in [10,11,12,13]]==['V33','GND','GND','GND']
        q=r+'.stored';used[q]=p[r][6];ffs.append(tuple(p[r][j] for j in (1,2,3,4))+(q,))
    for clear,d,clk,pre,q in ffs:
        assert pre=='V33';state[q]=0;state[clk]=int(clk!='REARM')
    def propagate():
        for q,n in used.items():state[n]=1-state[q]
        for _ in range(len(gates)+1):
            prior=state.copy()
            for a,b,y in gates:state[y]=state.get(a,0)&state.get(b,0)
            if prior==state:return
        raise AssertionError('unstable gate evaluation')
    for token in seq.split():
        prev=state.copy(); f=forced if 'X' in token else None
        for name,c in [('REARM','K'),('ARM','A'),('RAW','D'),('CHG_REQ','Q')]:state[name]=int(c in token)
        state['LOCAL_ARM']=int('A' in token and 'X' not in token)
        for name,c in [('OK','F'),('HOT_OK','H'),('COLD_OK','C'),('CABLE_FREE','U'),('RESET_N','R')]:state[name]=int(c not in token)
        state['HOT2_OK']=int('J' not in token);state['COLD2_OK']=int('L' not in token)
        for r in ['U12','U21']:
            if r not in p:continue
            for a,y in [(1,6),(3,4)]:
                state[p[r][y]]=int(not state[p[r][a]]) if f is None or f[:2]!=(r,y) else f[2]
        timing=[]
        for r in ['U9','U22']:
            if r not in p:continue
            line=p[r][1]; active=not state[p[r][3]]; timing.append(str(int(active)))
            pulse=active and seen.get(r,False) and '!' in token and dead!=r
            if line!='OK':state[line]=1
            if pulse:state[line]=0
            seen[r]=active
        propagate(); nxt={}
        for clear,d,clk,pre,q in ffs:
            if not state[clear]:nxt[q]=0
            elif state[clk] and not prev[clk]:nxt[q]=state[d]
        state.update(nxt)
        for _ in range(len(ffs)+1):
            propagate();reset=[q for clear,d,clk,pre,q in ffs if not state[clear] and state[q]]
            if not reset:break
            for q in reset:state[q]=0
        else:raise AssertionError('asynchronous clears did not settle')
        for stop in 'HCR':
            if stop in token:assert not state['ALLOW_CHG'] and not state.get('ALLOW_AUX',0)
        a,b=(state[p[r][1]] for r in ('U8','U6'))
        record.append((token,''.join(timing),state['READY_A'],state['READY_B'],a,b,a&b))
    return record

def main():
    p=pins(Path(sys.argv[1]) if len(sys.argv)>1 else D/'board.json')
    checks=[]; failures=[]
    def trial(name,tokens,want,forced=None,dead=None,single=False):
        v=replay(p,tokens,forced,dead)
        traces=[''.join(str(row[i]) for row in v) for i in [4,5,6]]
        checks.append([name,tokens,want,*traces,' '.join(row[1] for row in v),''.join(str(row[2]) for row in v),''.join(str(row[3]) for row in v)])
        if traces[2]!=want or (single and traces[:2]!=[want,want]):failures.append(checks[-1])
    trial('held at boot','AD ADK AD','000',single=True)
    trial('eligible, draw, release','AK A AD A','0010',single=True)
    trial('one use per grant','AK A AD A AD','00100',single=True)
    trial('repeating draw pulses','AK A AD A AD A AD A AD','001000000',single=True)
    trial('held high rearm','AK AK ADK AK ADK','00100',single=True)
    trial('ordinary release then rearm pulse only','AK A AD A AK A AD','0010000',single=True)
    trial('fresh arm cycle and rearm','AK A AD A - A AK A AD','001000001',single=True)
    trial('arm cycle no new rearm','AK A AD A - A AD','0010000',single=True)
    trial('rearm coincident with release','AK A AD AK A AD','001000',single=True)
    trial('held across release of inhibit','AK A AD ADU ADK AD A AD','00100000',single=True)
    trial('held draw no early stop','AK A AD AD AD AD A AD','00111100',single=True)
    trial('arm inside draw','K D AD','000',single=True)
    trial('arm drops then returns','AK A AD D AD','00100',single=True)
    trial('arm loss needs rearm even after release','AK A AD D A AD A AK A AD','0010000000',single=True)
    trial('disarm again after ungranted pulse','AK A AD D A AD A - A AK A AD','001000000001',single=True)
    trial('busy then idle rearm','A AK A AD A ADK A AK A AD','0001000000',single=True)
    trial('release before grant locks out','A AD A AK A AD','000000',single=True)
    trial('release while disarmed permits rearm','A AD - A AK A AD','0000001',single=True)
    trial('arm absent at rearm','K A AD A AK A AD','0000000',single=True)
    trial('arm rising into held rearm','K AK A AD','0000',single=True)
    for key,name in [('F','common veto'),('H','hot'),('C','cold'),('U','occupied'),('R','reset')]:
        trial(name,'AK A AD AD'+key+' AD A AD','0010000',single=True)
        trial(name+' over rearm','AK'+key+' A AD','000',single=True)
    for dead in [None,'U9','U22']:
        trial('elapsed, no cycle; skipped '+str(dead),'AK A AD AD! AD A AD A AK A AD','00100000000',dead=dead,single=True)
        trial('elapsed; skipped '+str(dead),'AK A AD AD! AD A AD A - A AK A AD','0010000000001',dead=dead,single=True)
        if any(s[3:8]!='00000' for s in checks[-1][-2:]) and checks[-1] not in failures:failures.append(checks[-1])
    for r in ['U12','U21']:
        if r not in p:continue
        for pin,level in [(4,1),(6,0)]:
            trial(f'{r}.{pin} stuck {level} from idle','AK A AX AX! AX AX','000000',(r,pin,level))
            trial(f'{r}.{pin} stuck {level} through release','AK A AD ADX AX AX','001100',(r,pin,level))
        for pin,level in [(4,0),(6,1)]:
            trial(f'{r}.{pin} denies request','AK A ADX ADX! ADX','00000',(r,pin,level))
    for h,c,r,q in itertools.product([0,1],repeat=4):replay(p,'A'+h*'H'+c*'C'+r*'R'+q*'Q')
    if failures:
        for row in failures:print('FAIL',*row)
        return 1
    if len(sys.argv)==1:
        with (D/'review/logic.csv').open('w',newline='') as fp:
            w=csv.writer(fp);w.writerow(['test','samples','expected both','A','B','both','timing AB','ready A','ready B']);w.writerows(checks)
    print(len(checks),'sampled histories, 16 charge inputs. No analog, propagation, or energy model.')
    return 0
if __name__=='__main__':sys.exit(main())