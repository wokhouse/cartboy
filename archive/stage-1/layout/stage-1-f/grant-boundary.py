"""Additional counterexamples and bounded sweep. Run in scratch after the design build."""
import hashlib, itertools, collections, csv
from pathlib import Path
from logic import pins,replay
D=Path(__file__).resolve().parent
assert hashlib.sha256((D/'board.json').read_bytes()).hexdigest()=='9c2bcfed0a25008bc4f94fff22ba7a0dabe59ada1ac20f4007fdd82ae57fd00f'
p=pins(D/'board.json')
# ARM is held. Start with both receivers ready and one complete ended request.
lead='A AK A AD A'
counts=collections.Counter();reports=[]
for tail in itertools.product(['A','AK','AD','ADK'],repeat=6):
    seq=lead+' '+' '.join(tail);v=replay(p,seq);assert [r[6] for r in v[:5]]==[0,0,0,1,0]
    # A subsequent start requires first revoking grant by K while busy,
    # then a later positive K edge sampled idle. Those two edges do not prove intent.
    was_k=False;revoked=False;renewed=False;again=False
    for token,_,a,b,x,y,both in v[5:]:
        assert x==y and a==b
        if 'K' in token and not was_k:
            if 'D' in token:revoked=True
            elif revoked:renewed=True
        was_k='K' in token
        if both:
            assert renewed,seq
            again=True
    counts[('renewed' if renewed else 'not renewed','restart' if again else 'off')]+=1
assert sum(counts.values())==4096 and counts['renewed','restart']>0 and not counts['not renewed','restart']
for case,seq,end in [('normal idle pulse only',lead+' AK A AD',0),('busy pulse then idle pulse',lead+' ADK A AK A AD',1),('pulse during initial draw then idle pulse','A AK A AD ADK AD A AK A AD',1),('loss and restoration of cable permission',lead+' AU A AK A AD',1),('arm cycle only',lead+' - A AD',0),('fresh idle grant',lead+' - A AK A AD',1)]:
    v=replay(p,seq);assert v[-1][6]==end
    reports.append([case,seq,' '.join(str(i[2])+str(i[3]) for i in v),' '.join(str(i[4])+str(i[5]) for i in v)])
with (D/'review/grant-boundary.csv').open('w',newline='')as f:
    out=csv.writer(f);out.writerow(['case','samples','ready AB','command AB']);out.writerows(reports)
print('six-sample suffixes after release, ARM held, healthy inputs, no timer events:',sum(counts.values()))
for k in ['not renewed','renewed']:
    for flag in ['off','restart']:print(k,flag,counts[k,flag])
