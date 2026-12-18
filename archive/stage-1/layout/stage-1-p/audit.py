"""1p post-build audit. Do not run in the frozen copy. No live battery test."""
import hashlib, json, sys, csv, itertools, collections
from pathlib import Path
from copper import read,drills
import shapely as sh
from shapely.geometry import box
D=Path(__file__).resolve().parent;R=D/'review'
load=lambda f:json.loads((D/f).read_bytes())
parts=load('board.json')['parts'];pads=load('board.json')['pads']
assert hashlib.sha256((D/'board.json').read_bytes()).hexdigest()=='eb7459a54dc4aa0dd034ad4bec626265801bd9828ae003bd0ab613427b24dfb6'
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
loadcases=rows('veto');assert len(loadcases)==1869
assert not any('11' in r['commands AB'].split()[4:] for r in loadcases)
assert sum(r['post-demand']=='ONE' for r in loadcases)==252
assert sum(r['commands AB'].split()[4]!='00' for r in loadcases)==252
omitted={r['Reference']for r in rows('omit')};assert omitted==set('J2 F1 Q2 Q3 U5 U6 U8 L2'.split())
assert {r for r,t in parts.items() if t['hold']}==omitted
native=load('dist/cart/circuit.json');assert not any(q['type'].endswith('_error')for q in native)
assert all(sum(q['type']==tag for q in native)==608 for tag in ['source_trace','pcb_trace'])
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

pop=rows('bench-population');tab={t['reference']:t for t in pop};assert len(tab)==len(pop)==161
assert set(tab)=={r for r,t in parts.items()if t['code'] and not t['hold']}
assert len({t['catalog code']for t in pop})==42
for r,t in tab.items():
    item=parts[r];assert item['mpn']==t['candidate part'] and item['code']==t['catalog code']
for r in ['R61','U32','U33','U34','U35','U36','U37','U38','U39','C53','U40','C54','U41','C55']:
    assert r in tab and not parts[r]['hold']
assert {'TP18','TP29','TP30','TP31'} <= {r['Ref']for r in rows('probes')}
assert len(rows('delay'))==108 and len(rows('cancel'))==48
assert all(r['after idle K']=='00' for r in rows('cancel'))
assert all(r['idle rearm']==('11' if int(r['quiet us'])>=max(int(r['A us']),int(r['B us'])) else '00')and r['no rearm']==r['held rearm']=='00'for r in rows('delay'))
assert len(rows('histories'))==48 and all(r['1h']==r['1p'] for r in rows('histories'))
split=rows('separated');assert len(split)==256 and all(r['1p']==r['1p K']=='00' for r in split)
assert sum(r['1h K']=='11' and '1111'not in (r['first mask'],r['second mask'])for r in split)==104
assert len(rows('compound'))==1540 and not any('11'in r['1p'] for r in rows('compound'))
assert len(rows('held'))==1484 and all('11' not in r['AB after stop'] for r in rows('held'))
assert len(rows('clocks'))==16 and len(rows('timing-faults'))==528
assert rows('graph')[0]['starts without completion']=='0' and int(rows('graph')[0]['start edges'])>0
limits={r['scenario']:r['last']for r in rows('limits')}
assert limits["miss MR cancellation: ('U34', 'U35')"]=='11' and limits['miss MR cancellation: ()']=='00'
print('bench inventory, sweeps, timer boundary and missed cancellation verified; no physical timing credit')