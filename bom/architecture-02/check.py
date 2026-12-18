"""Spec checks only. No I/O, actual clock, physical signals, settings or firmware."""
from itertools import product
states = ('locked','wait','idle','draw','preheat','fault')
commands = ('none','lock','unlock','set','preheat','cancel','reset','service')
active = {'draw','preheat'}
def step(state, command, puff, cable, unsafe, expired, level_ok, link):
    if unsafe or state == 'fault':
        if state == 'fault' and not unsafe and command == 'service' and not (cable or puff):
            return 'locked'
        return 'fault'
    if command in ('reset','lock') or cable or expired or not level_ok:
        return 'locked'
    if state == 'locked':
        return 'wait' if link and command == 'unlock' and not puff else 'locked'
    if command == 'cancel': return 'wait'
    if state == 'wait': return 'wait' if puff else 'idle'
    if state == 'preheat': return 'preheat' if link and not puff else 'wait'
    if state == 'draw': return 'draw' if puff else 'wait'
    if command != 'none':
        if puff: return 'wait'
        if command == 'preheat' and link: return 'preheat'
        return 'idle'
    return 'draw' if puff else 'idle'

def check(transition):
    count=0
    for s,c in product(states,commands):
        for bits in product((False,True),repeat=6):
            p,b,f,t,v,l=bits
            n=transition(s,c,*bits); count+=1
            assert n in states
            if b or f or t or not v or c in ('lock','reset','cancel'): assert n not in active
            if s=='fault': assert n=='fault' or (c=='service' and not (b or f or p) and n=='locked')
            if s=='locked' and n not in ('fault','locked'): assert c=='unlock' and l and not p
            if n=='draw': assert p and (s=='draw' or (s=='idle' and c=='none'))
            if n=='preheat': assert l and not p and (s=='preheat' or (s=='idle' and c=='preheat'))
            if s=='wait' and p: assert n not in ('idle','draw','preheat')
    s='locked'
    for c,p,l,want in [('unlock',0,1,'wait'),('none',0,1,'idle'),('preheat',0,1,'preheat'),('none',0,0,'wait'),('none',1,0,'wait'),('none',0,0,'idle'),('none',1,0,'draw'),('none',0,0,'wait')]:
        s=transition(s,c,p,False,False,False,True,l);assert s==want
    return count
if __name__=='__main__':
    if not __debug__: raise RuntimeError('assertions required')
    try: check(lambda *a: 'draw' if a[3] else step(*a))
    except AssertionError: print('negative control: rejected cable bypass')
    else: raise RuntimeError('insensitive checker')
    print('policy combinations passed:',check(step))
