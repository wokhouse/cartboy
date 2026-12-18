"""Check actual islands; count a driver only when enabled. Ignore probe location for the verdict."""
from pathlib import Path
import collections,csv,sys
D=Path(__file__).resolve().parent
pins={'ARM_A':('U1.16','U20.13','R61.1','TP31.1'),'ARM_B':('U1.27','U23.13','R30.1','TP18.1')}
def classify(r):
    driver,rx,bias,probe=pins[r['signal']]
    groups=[set(g.split()) for g in r['partition'].split(' / ')]
    assert sorted(v for g in groups for v in g)==sorted((driver,rx,bias,probe))
    here,=[g for g in groups if rx in g]
    assert int(r['detached-taps'])==int(driver not in here)
    assert int(r['detached-with-bias'])==int(driver not in here and bias in here)
    return (driver in here,bias in here,probe in here)
def screen(f):
    with f.open() as stream: rows=[r for r in csv.DictReader(stream)if r['signal'] in pins and r['removal'].startswith(('strip','barrel'))]
    assert len({(r['signal'],r['removal'])for r in rows})==len(rows)>0 and set(r['signal'] for r in rows)==set(pins)
    states=collections.Counter((r['signal'],*classify(r))for r in rows)
    unpowered=sum(n for (_,d,b,p),n in states.items()if not b)
    floating=sum(n for (_,d,b,p),n in states.items()if not (b or d))
    print(f.name,'total',len(rows),'neither driver nor pull',floating,'no pull during high impedance',unpowered)
    for k,n in sorted(states.items()):print('signal / driven / bias / test point on receiver island',*k,n)
    return len(rows),floating,unpowered
if __name__=='__main__':
    result=screen(Path(sys.argv[1]) if len(sys.argv)>1 else D/'review/arm-opens.csv')
    if any(result[1:]):sys.exit('REJECT: disconnect between bias and input')
