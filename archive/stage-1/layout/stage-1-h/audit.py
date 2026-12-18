"""1h post-build audit. Do not run in the frozen copy. No live battery test."""
import hashlib, json, sys, csv, itertools, collections
from pathlib import Path
from copper import read,drills
import shapely as sh
from shapely.geometry import box
D=Path(__file__).resolve().parent;R=D/'review'
load=lambda f:json.loads((D/f).read_bytes())
parts=load('board.json')['parts'];pads=load('board.json')['pads']
assert hashlib.sha256((D/'board.json').read_bytes()).hexdigest()=='433047c2acca86f1e40e0e580cb46a92f13526783dd02612acfcf6dba989faf4'
assert hashlib.sha256((D/'dist/cart/circuit.json').read_bytes()).hexdigest()==load('review/connectivity.json')['native_sha256']
def rows(s):
    with (R/(s+'.csv')).open() as f:return list(csv.DictReader(f))
inputs='HOT_OK COLD_OK HOT2_OK COLD2_OK RESET_N CHG_REQ'.split()
keys=lambda t:tuple(int(t[k])for k in inputs)
allin=set(itertools.product((0,1),repeat=6));healthy=rows('charge-control');faults=rows('charge-faults')
assert collections.Counter(map(keys,healthy))==collections.Counter(allin)
assert all(int(x['proposed sink'])==all(keys(x)) and x['bench sink']=='0' for x in healthy)
listings=set()
for group in ['U19','U20','U23','U24','U25']:
    listings.update(f'{group}.{n} high' for n in [3,6,8,11]);listings.update(f'{group} {v:04b}'for v in range(16))
listings.update(['Q2 D-S short','Q3 D-S short'])
assert collections.Counter((r['fault'],keys(r))for r in faults)==collections.Counter(itertools.product(listings,allin))
assert not any(x['proposed sink']=='1' and not all(keys(x)) for x in faults)
for label in ['U19.3 high','U20.6 high','U23.6 high','U25.3 high']:
    match=[r for r in faults if r['fault']==label and keys(r)[2:]==(1,1,1,1) and not all(keys(r))];assert len(match)==3 and {t['proposed sink']for t in match}=={'0'}
assert len(rows('charge-blind'))==6 and all(r['shared line stuck high sink']==r['CE short sink']=='1' for r in rows('charge-blind'))
loadcases=rows('veto');assert len(loadcases)==1309
assert not any('11' in r['commands AB'].split()[4:] for r in loadcases)
assert sum(r['post-demand']=='ONE' for r in loadcases)==252
assert sum(r['commands AB'].split()[4]!='00' for r in loadcases)==252
omitted={r['Reference']for r in rows('omit')};assert omitted==set('J2 F1 Q2 Q3 U5 U6 U8 L2'.split())
assert {r for r,t in parts.items() if t['hold']}==omitted
native=load('dist/cart/circuit.json');assert not any(q['type'].endswith('_error')for q in native)
assert all(sum(q['type']==tag for q in native)==504 for tag in ['source_trace','pcb_trace'])
paste=sh.union_all(list(read('gtp')));cu=sh.union_all(list(read('gtl')));mask=sh.union_all(list(read('gts')))
for ref in ('Q2','Q3'):
    assert parts[ref]['angle']==270
    for pin,(dx,dy) in enumerate([(1.2,.95),(1.2,-.95),(-1.2,0)],1):
        pad,=[p for p in pads if p['ref']==ref and p['pin']==pin];x,y=pad['x'],-pad['y']
        assert pad['w']==pad['h']==.8 and abs(x-parts[ref]['x']-dx)<1e-7 and abs(-y-parts[ref]['y']-dy)<1e-7
        square=box(x-.3999,y-.3999,x+.3999,y+.3999)
        assert cu.covers(square) and mask.covers(square) and not paste.intersects(square)
print('verified',len(healthy),'ordinary,',len(faults),'fault rows with',len(listings),'distinct injections. shared-input and CE short controls confirmed.')
print('four selected forced gates x three old veto vectors inhibited. no paired load requests after demand;',len(loadcases),'load rows, 252 one-sided.')
print('six AOS lands match nominal pad locations and openings; no paste. minimum paste gap to plated/nonplated bores (mm):',*(paste.distance(sh.union_all(drills(side))) for side in [True,False]))
clocks=rows('release-faults');assert len(clocks)==34
for i,z in enumerate(clocks):
    if i<32:
        s=z['scope'];assert z['1h AB'].split()[-1]==str(int(s[:2]=='11'))+str(int(s[2:]=='11'))
        assert z['1g AB'].split()[-1]==s[0]+s[2]
    else:assert z['1h AB'].split()[-1]==('11' if i==33 else '00')
shots=rows('release');assert len(shots)==8
assert shots[0]['1e AB'].split().count('11')==3 and shots[0]['1h AB'].split().count('11')==1
assert shots[-1]['1h AB'].split().count('11')==3
for name in ['U27','U28','U29','U30','C41','C42','C43','C44']:
    assert not parts[name]['hold'] and any(t['reference']==name for t in rows('bench-population'))
print('release sequence checks and fault controls agree with bench list')
assert all(k['repeat transitions']=='0' for k in rows('reach')[1:]) and len(rows('reach'))==3 and int(rows('reach')[0]['repeat transitions'])>0
assert len(rows('disarm'))==27 and len(rows('disarm-faults'))==12
assert all(v['1h starts']=='1' for v in rows('disarm') if v['case'] in ('busy then idle','rearm during draw','timeout'))
assert [r['command AB'].split()[-1]for r in rows('disarm-faults')]==['00']*3+['10']*3+['01']*3+['11']*3
print('disarm control, nominal, retained startup and asymmetric clear/clock failures confirmed')
assert all(r['1h no K']=='00' for r in rows('pulse')) and len(rows('pulse'))==16
assert [r['1h K'] for r in rows('pulse')].count('11')==3
assert all(r['no K']=='00' for r in rows('pulse-followup')) and len(rows('pulse-followup'))==96
assert len(rows('bias'))==8
for z in rows('bias'):
    if z['revision']=='1h':
        ref=z['ref'];pop,=[r for r in rows('bench-population')if r['reference']==ref]
        assert z['code']==pop['catalog code']=='C25804' and pop['candidate part']=='0603WAF1002T5E'
print('pulse, follow-up, memory branch and fitted bias checks passed')
checks=rows('compound');assert len(checks)==1092
assert len({(r['output high'],r['low signal'],r['clear propagated AB']) for r in checks})==1092
worse=lambda x:sum('1' in r[x] and any(a=='1' and b=='0'for a,b in zip(r[x],r['1g'])) for r in checks if r['1g']!='-')
assert worse('rejected')==40 and worse('1h')==0 and not any('11' in r['1h']for r in checks)
assert all(r['1h']=='00 00 00 00'for r in checks if r['output high'] in ('U31.3','U31.6'))
capture=rows('capture');assert len(capture)==64 and all(r['1h']=='00'for r in capture)
assert sum(r['1g']=='11'for r in capture)==7 and sum(r['1h K']=='11'for r in capture)==3
split=rows('separated');assert len(split)==256 and all(r['1h']=='00' for r in split)
assert sum(r['1h K']=='11' and '1111' not in [r['first low subset'],r['second low subset']]for r in split)==104
assert len(rows('bench-population'))==136
for key,code in [('U31','C5217079'),('C45','C1525')]:
    pop,=[r for r in rows('bench-population')if r['reference']==key];assert pop['catalog code']==code
print('compound stop controls: rejected trial 40 worse, final zero. cumulative partial-pulse limitation reproduced.')
