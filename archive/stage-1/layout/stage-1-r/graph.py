"""Finite-state search with nondeterministic timer completions, perfect capture, separate physical ARM_A and ARM_B pins.
Zero-duration events represent a stable binary input change without completion. An expire
operation completes one/both eligible supervisors with unchanged inputs. Delay corners
and multiple physical observers are separate tests. No analog or intra-event hazards.
"""
import csv,itertools,collections,copy
from timed import *
B=D/'board.json';dev=Device(B);dev.drive('R',1);p=dev.p
names='X Y K D R U H C F B'.split();clocks=sorted(dev.last)
# Collapse hazards unrelated to rising clocks by caching relevant instantaneous pin signatures.
# Never merge different latch contents, timer outputs or rising-clock histories.
def freeze(d,spent):
    return (tuple(d.q.values()),tuple(d.last[c]for c in clocks),tuple(d.done),d.out,spent)
def restore(d,key):
    q,prev,done,out,_=key;d.q=dict(zip(d.q,q));d.last=dict(zip(clocks,prev));d.done=list(done);d.age=[0,0];d.trace=[];d.now=0
# All ten binary inputs, then any subset of eligible completions before another sample.
keys=[''.join(c for c,bit in zip(names,bits) if bit)for bits in itertools.product((0,1),repeat=10)]
assert len(set(keys))==1024
start=freeze(dev,True);queue=collections.deque([start]);seen={start:[]};choices=0;begins=0;done_count=0
while queue:
    key=queue.popleft();assert key[-2]in ('00','11')
    for token in keys:
        restore(dev,key);dev.drive(token,0)
        assert dev.v['ARM_A']==int('X' in token) and dev.v['ARM_B']==int('Y' in token)
        if set('XY')&set(token):assert not any(dev.done) and not (dev.v['WAIT_A'] or dev.v['WAIT_B'])
        drop=freeze(dev,key[-1]);allowed=[n for n,(mr,y,r)in enumerate(dev.timers)if dev.v[mr]and not dev.done[n]]
        for finish in itertools.product([0,1],repeat=len(allowed)):
            if any(finish):
                restore(dev,drop)
                for n,z in zip(allowed,finish):dev.done[n]=z
                dev.settle()
            y=dev.out;assert y in ('00','11')
            begun=key[-2]=='00' and y=='11'
            # The cutoff proof never relies on the credit net itself as the test oracle.
            complete=all(dev.done) and not set('XY')&set(token) and 'D'not in token and 'R'not in token
            spent=False if complete else key[-1]
            if y=='11':assert set('XY')<=set(token) and 'D'in token and not set(token)&set('RUHCFB')
            if begun:
                assert not spent and not key[1][clocks.index('DRAW')],(seen[key],token,finish)
                spent=True;begins+=1
            done_count+=int(complete);choices+=1
            node=freeze(dev,spent)
            if node not in seen:seen[node]=seen[key]+[(token,finish)];queue.append(node)
assert begins and done_count
print('timing-independent event screen: states, edges, start edges, fully qualified observations, unauthorized starts',len(seen),choices,begins,done_count,0)
with (D/'review/graph.csv').open('w',newline='')as fp:
    w=csv.writer(fp);w.writerow(['states','edges','start edges','qualified observations','starts without completion']);w.writerow([len(seen),choices,begins,done_count,0])