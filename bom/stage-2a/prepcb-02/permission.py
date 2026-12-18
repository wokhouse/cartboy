"""Validation-only permission contract. Not firmware, timing, or a physical capture proof."""
from pathlib import Path
import runpy,csv,itertools
root=Path(__file__).resolve().parent.parent
base=runpy.run_path(str(root.parent/'architecture-02/check.py'))
step=base['step']
with (root/'requirements-01/matrix.csv').open(newline='') as f:
    rows=list(csv.DictReader(f,strict=True));assert len(rows)==5 and {x['id'] for x in rows}=={'USB','TEMP','LEVEL','FAULT','CHARGE'}
# No service event via either normal button or serial. The fixture is NOT a permissive jumper.
# Require release then deliberate local rising edge with both power paths quiescent.
def advance(state,cmd,puff,cable,trip,deadline,power_ok,local,quiescent,charge_ok,mutation=''):
    s,ready=state
    if not power_ok or trip or cmd=='reset':
        return ('locked' if mutation=='forget' and not power_ok else 'fault',False),False,False
    if s=='fault':
        rest=not (puff or cable or deadline) and quiescent and cmd=='none'
        accept=(rest and local and (ready or mutation=='level')) or (mutation=='remote' and cmd=='service')
        return ('locked' if accept else 'fault',rest and not local),False,mutation=='leak' and cable
    mode=step(s,cmd if cmd!='service' else 'none',puff,cable,False,deadline,True,True)
    return (mode,False),mode in base['active'],cable and charge_ok and not deadline

def check(mut=''):
    start=('fault',False);count=0
    for s,cmd,b in itertools.product([start,('fault',True)],base['commands'],itertools.product([False,True],repeat=8)):
        puff,cable,trip,deadline,power,local,quiet,charge=b
        n,load,cell=advance(s,cmd,*b,mutation=mut);count+=1
        authorized=all((s[1],power,local,quiet,cmd=='none',not any((trip,deadline,cable,puff))))
        assert not load and not cell and n[0]==('locked' if authorized else 'fault')
    for mode,cmd,b in itertools.product(base['states'],base['commands'],itertools.product([False,True],repeat=8)):
        n,load,cell=advance((mode,False),cmd,*b,mutation=mut);count+=1
        assert not (load and cell)
        if b[2] or not b[4] or cmd=='reset':assert (n,load,cell)==(start,False,False)
        if b[1] or b[3]:assert not load
    def go(s,cmd='none',puff=False,cable=False,trip=False,deadline=False,power=True,local=False):
        return advance(s,cmd,puff,cable,trip,deadline,power,local,True,True,mutation=mut)
    s=start
    for _ in range(2):
        s,h,c=go(s,local=True);assert s==start and not(h or c)
    s=go(s)[0];s,h,c=go(s,local=True);assert s==('locked',False) and not(h or c)
    assert go(s,cable=True)[2]
    idle=go(go(s,'unlock')[0])[0];assert idle[0]=='idle'
    for mode in [go(idle,puff=True),go(idle,'preheat')]:
        assert mode[1] and not mode[2]
        assert go(mode[0],deadline=True)[0][0]=='locked'
        s=go(mode[0],trip=True)[0]
        for args in [dict(puff=True),dict(power=False),dict(cable=True),dict(cmd='unlock'),dict(cmd='preheat'),dict(cmd='service'),dict(puff=True)]:
            s,h,c=go(s,**args);assert s[0]=='fault' and not(h or c)
    return count
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    print('Requirement rows:',len(rows),'policy cases incl overlapping checks:',check())
    for m in ('forget','level','remote','leak'):
        try:check(m)
        except AssertionError:print('rejected',m)
        else:raise RuntimeError(m)
