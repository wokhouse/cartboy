"""Compare numbered nets against 1f; a repeated command requires an electrical ARM-low interval."""
import csv,copy,hashlib,itertools,sys
from pathlib import Path
from logic import pins,replay
D=Path(__file__).resolve().parent
base=D/'control/board-1f.json';assert hashlib.sha256(base.read_bytes()).hexdigest()=='9c2bcfed0a25008bc4f94fff22ba7a0dabe59ada1ac20f4007fdd82ae57fd00f'
prior=pins(base);candidate=pins(Path(sys.argv[1]) if len(sys.argv)>1 else D/'board.json')
assert sys.flags.optimize==0
prefix='- A AK A AD A'
def run(p,h):return ['%d%d'%(x[4],x[5])for x in replay(p,h)]
# Counts are episodes, not samples high. Detect one-sided extra pulses too.
def starts(tr):return sum(x!='00' and (i==0 or tr[i-1]=='00')for i,x in enumerate(tr))
scenarios=[('busy then idle',prefix+' ADK A AK A AD',1,2),('rearm during draw','- A AK A AD ADK AD A AK A AD',1,2),('idle rearm',prefix+' AK A AD',1,1),('held K','- A AK AK ADK AK ADK',1,1),('cycle without pulse',prefix+' - A AD',1,1),('K held through cycle',prefix+' K AK A AD',1,1),('full cycle',prefix+' - A AK A AD',2,2),('twice',prefix+' - A AK A AD A - A AK A AD',3,3),('unarmed pressure','- D - A AK A AD',1,1),('long draw','- A AK A AD AD AD AD A',1,1)]
for key in 'UHCRF':
    scenarios.extend([('idle stop '+key,prefix+' A'+key+' A AK A AD',1,2),('stop during draw '+key,'- A AK A AD AD'+key+' AD A AK A AD',1,2),('stop and disarm '+key,'- A AK A AD AD'+key+' AD A - A AK A AD',2,2)])
scenarios.extend([('timeout','- A AK A AD AD! AD A AK A AD',1,2),('elapsed and reauthorized','- A AK A AD AD! AD A - A AK A AD',2,2)])
review=[];reject=[]
for name,h,want,orig in scenarios:
    a=run(prior,h);b=run(candidate,h);assert starts(a)==orig,(name,a)
    if starts(b)!=want or any(q not in ('00','11')for q in b):reject.append(name)
    review.append([name,h,' '.join(a),' '.join(b),starts(a),starts(b)])
assert run(candidate,'- A AK A AD AD AD AD A')==['00']*4+['11']*4+['00']
if reject:sys.exit('REJECT extra or absent commands: '+', '.join(reject))
# All six-sample suffixes after a completed draw with arm held, arbitrary K and D.
counts={}; paired=[]
for key,p in [('1f',prior),('1g',candidate)]:
    bad=0;single=0
    for suffix in itertools.product(('A','AD','AK','ADK'),repeat=6):
        h=prefix+' '+' '.join(suffix);tr=run(p,h);assert tr[:6]==['00']*4+['11','00']
        bad+=int('11' in tr[6:]);single+=int(any(q in ('10','01')for q in tr[6:]))
    counts[key]=[4**6,bad,single]
assert counts=={'1f':[4096,344,0],'1g':[4096,0,0]},counts
for mutation,expect in [((), '00'),(('U27',),'10'),(('U28',),'01'),(('U27','U28'),'11')]:
    for mode in ('old clear','clear held active','miss clock'):
        m=copy.deepcopy(candidate)
        for chip in mutation:
            if mode=='miss clock':m[chip][3]='GND'
            else:m[chip][1]=prior[chip][1] if mode=='old clear' else 'GND'
        h=prefix+' ADK A AK A AD';tr=run(m,h);assert tr[4]=='11' and tr[-1]==expect,(mode,mutation,tr)
        paired.append([mode,'+'.join(mutation) or 'none',h,' '.join(tr)])
print('disarm:',len(review),'examples, restart sweep [histories, paired, single]',counts,'controls',len(paired))
if len(sys.argv)==1:
    for name,cols,data in [('disarm',['case','history','1f AB','1g AB','1f starts','1g starts'],review),('disarm-faults',['mode','sensors','history','command AB'],paired)]:
        with (D/'review'/(name+'.csv')).open('w',newline='')as stream:
            w=csv.writer(stream);w.writerow(cols);w.writerows(data)
