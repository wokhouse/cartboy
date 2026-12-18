"""Dry-bench sensor and catalog regressions. Not a circuit or production acceptance test."""
from pathlib import Path
from decimal import Decimal as D
import csv, json, math, itertools, sys
P=Path(__file__).resolve().parent
if not __debug__:raise SystemExit('Do not use -O')
def load(k):return json.loads((P/k).read_text())
def rows(k):
    with (P/k).open(newline='')as f:return list(csv.DictReader(f))
old,alt,interface='C49230424','C3253775','C2871502'
inv=load('assembly-stock.json')['records'];snap=load('search-evidence.json');screen=snap['records']
refs={r:t for t in rows('core-bom.csv')for r in t['refs'].split()}
def can_print(v,mpn,need=5):
    return (v['mpn']==mpn and v['page_service'] in ('Economic and Standard','Standard Only') and
            min(v['stock_search'],v['stock_detail'])>=need and (v['assemblyMode'],v['assembly_batch'],v['assemblyProcess'],v['page_process'])==('smtWeld','smtWeld','SMT','SMT Assembly'))
for t in rows('candidates.csv'):
    v=screen[t['code']];assert v['mpn']==v['search_identity']['componentModelEn']==t['mpn']
    assert v['code']==v['search_identity']['componentCode']==t['code'] and v['price_bands_usd']==v['detail_price_bands_usd']
    assert t['api']==v['assemblyProcess'] and t['service']==v['page_service'] and t['page']==v['page_process']
    assert int(t['screen_stock'])==min(v['stock_search'],v['stock_detail'])
    rate,=[D(b['usd_per_piece'])for b in v['price_bands_usd']if b['start']<=5 and (b['end']==-1 or 5<=b['end'])];assert rate==D(t['usd_unit_5'])
assert len(screen)==len(rows('candidates.csv'))==18
assert snap['queries'][old]['total']==1 and snap['queries'][interface]['total']==1
assert all(snap['queries'][key]['total']==0 for key in ['FS01-2718','MAFS01-2718-DA1','MAFS01A-2718-DA1','ML-2718-K01'])
assert not can_print(screen[old],screen[old]['mpn'])
assert not can_print(dict(screen[old],page_process='SMT Assembly'),screen[old]['mpn'])
for k,mpn in [(alt,'SDP36-500PA-TR-250PCS'),(interface,'TLV7012DDFR')]:
    assert inv[k]==screen[k] and can_print(inv[k],mpn)
    assert not can_print(dict(inv[k],assemblyProcess='THT'),mpn)
    assert not can_print(dict(inv[k],assembly_batch='manualWeld'),mpn)
    assert not can_print(dict(inv[k],page_process='Wave Soldering'),mpn)
    assert not can_print(dict(inv[k],stock_detail=4),mpn)
    assert not can_print(inv[k],mpn+'A')
assert screen[alt]['moisture_level']=='MSL 3'
assert all(v['page_process']=='SMT Assembly'and v['assemblyProcess']=='SMT'and v['assemblyMode']=='smtWeld'for v in inv.values())
assert set(r for r,t in refs.items()if t['gate']=='G5')==set('U5 C13 R9 U19 C33 R37 R38 R39 R40 R41 X8'.split())
assert [refs[r]['jlc_code']for r in 'C13 C33 R9 R37 R38 R39 R40 R41'.split()]==['C1525','C1525','C22795','C23162','C22984','C23103','C25803','C25803']
assert refs['X8']['unit_price']=='' and refs['U9']['mpn']=='TPS3422EGDRYR'
print('18 exact catalog rows checked. r1 blocked: manualWeld / THT / wave. r2 U5 and U19 catalog route: SMT. No shop release.')
print('published upper peak only: economic margin',260-(255+5),'C; standard margin',260-(240+5),'C. No instrument trace supplied.')
# R37 (top), R38, R39 (bottom). Nominal square-root output at positive High-minus-Low pressure.
def bench(dp):return .5+math.copysign(.4*math.sqrt(abs(dp)/525),dp)
def inverse(x):return math.copysign(525*((x-.5)/.4)**2,x-.5)
limits=[]
for factors in itertools.product([.99,1.01],repeat=3):
    a,b,c=[p*x for p,x in zip([4.7,30,71.5],factors)]
    lo,hi=c/(a+b+c),(b+c)/(a+b+c)
    limits.append((lo,hi)); assert 0<lo<hi<1 and .9<hi
    assert lo<bench(140)<hi and not any(lo<x<hi for x in [0,1,.5,bench(-100)])
lo=71.5/106.2;hi=101.5/106.2
print('dry-air signal model only: ratio thresholds %.5f and %.5f; lower edge %.2f Pa, resistor-only range %.2f..%.2f Pa'%(lo,hi,inverse(lo),min(inverse(x)for x,y in limits),max(inverse(x)for x,y in limits)))
print('sensor alone at 3.3 V: %.2f mW typical, %.2f mW max current case. Voltages and current not measured.'%(3.3*3.8,3.3*5.5))
# Guard against treating a static comparator window as fault isolation or a ready indication.
assert lo<.75<hi and lo<.5+(1-.5)*.5<hi
print('counterexample retained: rising fault from half rail to rail traverses window; in-range stuck output is indistinguishable. No trip or safety credit.')
