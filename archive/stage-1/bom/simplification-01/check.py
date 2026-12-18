"""Desktop comparison only. Neither a pin model nor heater firmware. Run: python3 -B check.py"""
import csv
import hashlib
import itertools
import json
import sys
from collections import Counter
from decimal import Decimal as D
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOM = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent
if not __debug__:
    raise SystemExit('Run without -O: assertions implement the checks.')
PINS = {
    'mm510-v2-16-pouch/core-bom.csv':'62c81a3d3005e316f28adb8a2eba862c2a061704ab2e610dc5f6042edfd5937b',
    'mm510-v2-16-pouch/non-passive-bom.csv':'18ac7f7f1f7183bedba161a3e1566434bd6ea2062b99bb94a6e703d7732b0969',
    'assembly-stock.json':'907427c11bb0859a629a2a69ccd1be8dc0a21786b079977444d8c57211cc1cb7',
    'cutoff-screen.csv':'a08e3c317b3cb35249084287b4add5cfa84e02398a41713f3960db3d53efb108',
    'five-board-cost.csv':'542afc86763e6b35ca9542cd858472e8ccd851348c09dbebf9955cee56164171',
}
for filename, expected in PINS.items():
    assert hashlib.sha256((BOM/filename).read_bytes()).hexdigest()==expected, 'base changed: '+filename

def table(name):
    with (BOM/name).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))

def money(d):
    return format(d,'.4f')

# Exact consumption, not invoice cost. Reprice all pooled codes after each change.
core=table('mm510-v2-16-pouch/core-bom.csv')
board=table('mm510-v2-16-pouch/non-passive-bom.csv')
base=json.loads((BOM/'assembly-stock.json').read_text())['records']
new=json.loads((HERE/'alternates.json').read_text())['records']
assert not base.keys() & new.keys()
lib=base|new
non=Counter({r['jlc_code']:int(r['qty_per_board']) for r in board if r['jlc_code']})
safety={r['jlc_code'] for r in board if r['jlc_code'] and r['block']=='safety'}
full=Counter()
for r in core:
    if c:=r['jlc_code']:
        assert lib[c]['mpn']==r['mpn']
        full[c]+=int(r['qty_per_board'])
assert all(non[c]==full[c] for c in non)
assert len(full)==48 and full.total()==119 and non.total()==20

def tier(code,qty):
    match,=[D(s['usd_per_piece']) for s in lib[code]['price_bands_usd'] if s['start']<=qty and (s['end']==-1 or qty<=s['end'])]
    return match

def price(q,extra=False):
    total=D(0)
    for c,n in q.items():
        s=lib[c]; assert n>=0
        if not n: continue
        k=n*5
        if extra: k=max(s['leastNumber'],s['leastPatchNumber'],s['minPurchaseNum'],k+s['lossNumber'])
        assert k<=min(s['stock_search'],s['stock_detail'])
        total+=k*tier(c,k)
    return total
for r in table('five-board-cost.csv'):
    c=r['jlc_code'];assert price({c:full[c]})==D(r['consumed_usd_lot'])
    assert price({c:full[c]},True)==D(r['minimum_or_consumed_plus_loss_usd_lot'])
assert price(non)/5==sum(D(r['per_board_cost']) for r in board if r['jlc_code'])
assert sum(int(r['qty_per_board']) for r in board if r['group']=='ModMaker' and r['order_code']=='624')==1
swap={'C37361':-1,'C352973':-2,'C5217356':1,'C5217079':1}
assert {k:lib[k]['mpn'] for k in swap}=={'C37361':'SN74LVC2G14DCKR','C352973':'SN74LVC2G08DCTR','C5217356':'SN74HCS00DYYR','C5217079':'SN74HCS08DYYR'}
reprice={'C352973':-2,'C5217079':2}
profiles=[('working list',{}),('cost only; retain conditioner',reprice),('split logic candidate',swap),('no external timer - reject',{'C70288':-1})]
for label,changes in profiles:
    q=full.copy();q.update(changes)
    assert all(v>=0 for v in q.values())
    np=Counter({c:n for c,n in q.items() if n and (c in non or c in new)})
    sf=Counter({c:n for c,n in np.items() if c in safety or c in new})
    assert (q-np)==(full-non)  # no passive credit
    print(label, 'safety:',sf.total(),money(price(sf)/5),'non-passive:',np.total(),money(price(np)/5),'USD/board,',money(price(np)),'USD/five; with max(floor, use+loss):',money(price(np,True)), 'USD/five; catalog incl. passives:',q.total(),money(price(q)/5),'USD/board')
    if changes==reprice:
        assert price(non)-price(np)==D('2.4160') and sf.total()==9
    if changes==swap:
        assert sf.total()==8 and np.total()==19 and price(non)-price(np)==D('3.4140')
        assert all(q[c]==full[c] for c in set(full)-changes.keys())
        print('candidate priced difference:',money((price(non)-price(np))/5),'USD/board; if no other changes')

# One step is one ordered, stable input event, not a physical interval. Observe
# a release on startup; healthy, already-valid stop bus and timer pulse are inputs.
# The distinct FIRE request is granted throughout, i.e. the challenging case.
def reference(state, inputs):
    previous,grant=state
    draw,ok,arm=inputs
    new_grant=bool(ok and arm and (grant or (draw and previous==0)))
    return (draw,new_grant),int(new_grant and draw)

def nand(a,b): return int(not(a and b))
def dual(state,inputs,failure=None):
    previous,grant=state; draw,ok,arm=inputs
    # Two Schmitt packages, distinct final outputs. Boolean allocation only.
    pb_n=nand(draw,draw)
    clk=nand(pb_n,pb_n)
    clear_n=ok & arm
    if failure=='AND package permissive': clear_n=1
    q=0 if not clear_n else int(grant or (previous==0 and clk))
    if failure=='grant stuck': q=1
    neg=nand(draw,q); a=nand(neg,neg)
    b=(draw & q) & clear_n
    if failure in ('A stuck','both stuck'): a=1
    if failure in ('B stuck','both stuck'): b=1
    if failure=='AND package permissive': b=1
    return (clk,q),int(a and b)

# Explore all reachable states to a fixed point, not just chosen traces.
inputs=list(itertools.product((0,1),repeat=3))
start=(None,0);todo=[start];seen={start};transitions=0
while todo:
    st=todo.pop()
    for x in inputs:
        ref=reference(st,x); assert dual(st,x)==ref
        for fault in ('A stuck','B stuck'):
            assert dual(st,x,fault)[1]==ref[1]
        transitions+=1
        if ref[0] not in seen: seen.add(ref[0]); todo.append(ref[0])
print('stable input states:',len(seen),'transitions:',transitions,'normal and one forced-on final output at a time: matched')

def trace(text,mode='hybrid'):
    st=start; out=''
    for event in text.split():
        d,ok,arm=map(int,event)
        if mode=='level': out+=str(d & ok & arm);continue
        st,act=dual(st,(d,ok,arm),mode);out+=str(act)
    return out
rows=table('cutoff-screen.csv')
for r in rows:
    s=r['samples_drawOKarm'];assert trace(s)==r['edge_latch'] and trace(s,'level')==r['level_only']
print('baseline sequences replayed:',len(rows))
held='011 111 101 111 111'; no_pulse='011 111 111 111 111'; stopped='011 111 110 111 111'
assert trace(held)=='01000' and trace(no_pulse)=='01111' and trace(held,'level')=='01011'
assert trace(stopped)=='01000' and trace(stopped+' 011 111')=='0100001'
assert trace('011 111 011 111')=='0101' # false edges not distinguished
assert trace(held,'both stuck')=='11111' and trace(held,'grant stuck')=='01011'
assert trace(held,'AND package permissive')=='01111' # lost clear and forced-on final output together
assert trace('011 111 101 011 111 111')=='010011' # possible new event if OK returned; not fault memory
print('held draw with request high: no pulse',trace(no_pulse),'pulse only',trace(held,'level'),'pulse + memory',trace(held))
print('firmware withdrawal then request returns while held:',trace(stopped))
print('limits reproduced: false edges, loss of timer observation, stuck grant, common final drive, permissive AND package, fault not retained')
# Firmware expiry is a withdrawal of permission, not just an indicator event.
# For every possible continuation of one held draw, no request pattern may restore it.
held_histories=0
for pattern in itertools.product((0,1),repeat=8):
    suffix=' '.join('11'+str(b) for b in pattern)
    for start_of_stop in ('011 111 110','011 111 101'):
        assert trace(start_of_stop+' '+suffix)=='010'+'0'*len(pattern)
        held_histories+=1
print('held-draw continuations after firmware withdrawal or hardware trip:',held_histories)
print('DESK STUDY ONLY - no physical cutoff or fault independence established')
