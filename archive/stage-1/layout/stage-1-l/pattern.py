"""Independent 1l trial pattern dimensions, legend and alignment gates. Run in the work copy."""
from pathlib import Path
import json, sys, re, math
D=Path(__file__).resolve().parent
if not __debug__: raise SystemExit('requires asserts')
def pattern(b,alternate=True):
    # Local center, size; TI RUK0020B, DLH0010A, DSK0010A, BQA0014A rotated as fitted.
    assert all(b['parts'][r]['angle']==0 for r in ['U2','U3','U4','U10','U11','U27','U28','U38'])
    expected={}
    for i in range(5):
        a=(i-2)*.4;h=(i-2)*.5
        for t,v in [(1+i,(a,1.4,.2,.6)),(6+i,(1.4,-a,.6,.2)),(11+i,(-a,-1.4,.2,.6)),(16+i,(-1.4,a,.6,.2))]: expected['U2',t]=v
        expected['U3',1+i]=(a,1.05,.2,.5);expected['U3',6+i]=(-a,-1.05,.2,.5)
        expected['U4',1+i]=(-1.15,h,.6,.25);expected['U4',6+i]=(1.15,-h,.6,.25)
    expected['U2',21]=(0,0,1.7,1.7);expected['U3',11]=(0,0,1.5,.9);expected['U4',11]=(0,0,1.2,2)
    for r in ['U10','U11','U27','U28','U38']:
        expected[r,15]=(0,0,1.5,1)
        for i in range(5):
            expected[r,2+i]=((i-2)*.5,1.15,.25,.6);expected[r,9+i]=((2-i)*.5,-1.15,.25,.6)
        for pin,x,y in [(1,-1.4,.25),(7,1.4,.25),(8,1.4,-.25),(14,-1.4,-.25)]: expected[r,pin]=(x,y,.6,.25)
    if alternate:
        # Trial dimensions, not TI examples. Keep centers and the reference lengths.
        for (r,n),(x,y,w,h) in tuple(expected.items()):
            if (r=='U2' and n<=20) or (r=='U3' and n<=10):
                expected[r,n]=(x,y,max(w,.25),max(h,.25))
    found={}
    for q in b['pads']:
        k=q['ref'],q['pin'];c=b['parts'][k[0]]
        if k in expected: found[k]=(q['x']-c['x'],q['y']-c['y'],q['w'],q['h'])
    assert found.keys()==expected.keys()
    fail=[k for k in expected if math.dist(expected[k],found[k])>1e-7]
    assert not fail,('pattern span/center error',len(fail),fail[:3],fail[-3:])
    print('1l trial' if alternate else 'TI control','rectangles checked',len(expected))
if __name__=='__main__': pattern(json.loads((D/'board.json').read_bytes()))