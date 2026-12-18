"""Offline consistency checks for the review package. No circuit or assembly approval."""
from collections import Counter
from decimal import Decimal as D
from pathlib import Path
import csv, json, sys, re, math, hashlib, zipfile
from openpyxl import load_workbook

if not __debug__: raise SystemExit('Run without -O')
p=Path(__file__).resolve().parent

def rows(n):
    with (p/n).open(encoding='utf8',newline='') as f: return list(csv.DictReader(f))

def js(n):return json.loads((p/n).read_text(encoding='utf8'))

def total(rs,k='board_amount',cc=None):return sum(D(r[k])for r in rs if r[k] and (cc is None or r['currency']==cc))
def close(a,b):assert a is not None and math.isclose(float(a),float(b),rel_tol=1e-10,abs_tol=1e-9),(a,b)
def rate(z,n):
    price,=[D(a['usd_per_piece']) for a in z['price_bands_usd'] if a['start']<=n and (a['end']==-1 or n<=a['end'])]
    return price

def accepts(z,n,mpn):
    return (z['mpn']==mpn and min(z['stock_search'],z['stock_detail'])>=n and z['page_service'] in ('Standard Only','Economic and Standard') and (z['assemblyMode'],z['assemblyProcess'],z['page_process'])==('smtWeld','SMT','SMT Assembly'))

allrows=rows('core-bom.csv');non=rows('non-passive-bom.csv');stock=js('assembly-stock.json')['records'];evidence=js('evidence.json');pool=rows('five-board-cost.csv');holds=rows('holds.csv');change=rows('comparison.csv')
assert len(allrows)==len({r['id'] for r in allrows})==87
assert non==[z for z in allrows if z['kind']in ('component','external','requirement')]
assert Counter(r['kind'] for r in allrows)==dict(component=23,passive=50,external=7,requirement=4,feature=2,reference=1)
assert len(evidence)==17 and all(v['url'].startswith('https://') and v['quotes'] for v in evidence)
assert all(z['disposition']=='HOLD' for z in holds) and len(holds)==9
assert Counter(v for h in holds for v in h['items'].split())==Counter(r['id'] for r in allrows)
for h in holds:assert h['items'].split()==[r['id'] for r in allrows if r['gate']==h['gate']]
refs={};qty=Counter();nc=Counter();exceptions=set()
for r in allrows:
    c=r['jlc_code'];n=int(r['qty_per_board']or 0);keys=r['refs'].split();assert n==len(keys)
    for key in keys:
        assert key not in refs;refs[key]=r
        if c:assert re.fullmatch('(RN|LED|SW|[CUDJQLR])\\d+',key)
    if r['kind'] in ('component','passive'):
        assert c and n>0 and r['fit']=='JLCPCB only';z=stock[c];qty[c]+=n;nc[r['kind']]+=n
        assert r['currency']=='USD' and r['jlc']==z['part_page'] and r['order_code']==c
        assert r['process']==z['page_process'] and r['page_service']==z['page_service']
        assert r['mpn']==z['mpn'] and r['manufacturer']==z['manufacturer'] and r['package']==z['case']
        assert r['price_usd_each_5board']==r['unit_price'] and r['usd_per_board_at_5']==r['board_amount']
    else:assert not c
    if r['kind']=='requirement':assert not r['qty_per_board'] and not r['qty_five'] and not keys
    else:assert int(r['qty_five'])==n*5
    if r['unit_price']:
        assert D(r['unit_price'])*n==D(r['board_amount'])==D(r['five_amount'])/5
    else:assert not any(r[k]for k in ('currency','board_amount','five_amount'))
assert nc==dict(component=25,passive=78) and len(qty)==len(pool)==len(stock)==47
assert set(qty)==set(stock)==set(r['jlc_code']for r in pool)
assert refs['U1']['mpn']=='CH32X035G8R6' and not any('RP235' in str(r) or 'ABM8-' in str(r) for r in allrows)
assert refs['X2']['mpn']=='CU-J484' and refs['X2']['unit_price']=='24.4800' and refs['X1']['order_code']=='624'
assert refs['C4']['jlc_code']=='C14663' and refs['C6']['jlc_code']=='C1779'
assert qty['C2919014']==qty['C5217079']==2 and qty['C70288']==1
assert refs['U5']['state']=='dry bench hold' and refs['U5']['jlc_code']=='C3253775' and refs['U19']['jlc_code']=='C2871502'
for t in pool:
    c=t['jlc_code'];z=stock[c];n=qty[c]*5;si=z['search_identity']
    assert (z['code'],z['mpn'],z['manufacturer'],z['case'],z['product_type'],z['library'])==tuple(si[k]for k in ('componentCode','componentModelEn','componentBrandEn','componentSpecificationEn','componentProductType','componentLibraryType'))
    assert z['code']==c and c in z['page_identity'] and z['mpn'] in z['page_identity'] and z['case'] in z['page_identity']
    assert z['detail_price_bands_usd']==z['price_bands_usd'] and t['mpn']==z['mpn']
    bands=z['price_bands_usd'];assert bands[0]['start']==1 and bands[-1]['end']==-1
    for a,b in zip(bands,bands[1:]):
        assert a['end']+1==b['start'] and rate(z,a['end'])==D(a['usd_per_piece']) and rate(z,b['start'])==D(b['usd_per_piece'])
    assert int(t['qty_five'])==n and int(t['qty_per_board'])==qty[c] and len(t['refs'].split())==qty[c]
    assert sorted(t['refs'].split())==sorted(k for k,r in refs.items() if r['jlc_code']==c)
    assert all(D(zr['unit_price'])==rate(z,n) for zr in allrows if zr['jlc_code']==c)
    assert rate(z,n)*n==D(t['five_usd'])==D(t['board_usd'])*5
    m=z['leastNumber'];loss=z['lossNumber'];A=max(m,n+loss);B=max(m,n)+loss;C=max(A,z['minPurchaseNum']);Dq=max(C,z['leastPatchNumber']);wanted=max(B,Dq)
    for letter,count in zip('ABCD',[A,B,C,Dq]):
        assert int(t['q_'+letter])==count and D(t['usd_'+letter])==count*rate(z,count)
    assert min(z['stock_search'],z['stock_detail'])==int(t['stock_screen'])==z['stock_screen']
    assert z['stock_screen']-wanted==int(t['stock_margin'])>=0
    if not accepts(z,wanted,t['mpn']):exceptions.add(c)
    assert not accepts(dict(z,stock_detail=wanted-1),wanted,t['mpn'])
    assert not accepts(dict(z,page_service='not offered'),wanted,t['mpn'])
    assert not accepts(z,wanted,t['mpn']+'!')
assert not exceptions and 'C49230424' not in stock
assert total(pool,'board_usd')==total([r for r in allrows if r['jlc_code']])==D('42.7555')
assert total(allrows,cc='USD')==D('68.2555') and total(allrows,cc='GBP')==D('7')
assert total(non,cc='USD')==D('67.5118') and total(non,cc='GBP')==D('7')
assert total(change,'delta_pcs')==7 and total(change,'delta_usd')==D('30.3829')
for g in change:
    v=[r for r in allrows if r['jlc_code'] and r['block']==g['block']];assert total(v)==D(g['r2_usd']) and sum(int(r['qty_per_board'])for r in v)==int(g['r2_pcs'])
# Direct TS/MR check only: published adapter bias in microamps, kΩ -> millivolts.
# No compensation or parasitics assumed. A failed screen is a hold, not qualification.
hot=(D('4.7480')*D('36.5'),D('5.2008')*D('39.5'))
cold=(D('25.531')*D('36.5'),D('28.606')*D('39.5'))
assert hot[0] > D('125') and cold[0]<D('1057.5')<cold[1]
assert next(g for g in holds if g['gate']=='G3')['disposition']=='HOLD'
assert refs['U3']['mpn']=='BQ25185DLHR' and refs['U18']['mpn']=='TMP390A2DRLR'
print('direct TS at 45 C:',hot[0],hot[1],'mV; stop cannot be credited (125 mV maximum hot entry).')
print('direct TS at 0 C:',cold[0],cold[1],'mV; cold stop not guaranteed.')
print('catalog: 47 identities and all price boundaries checked; 103 placements, 25 non-passive; lower stock covers four quantity scenarios')
print('non-SMT exceptions:',sorted(exceptions),' / 9 holds. Negative controls: wrong suffix, stock shortfall, unavailable service rejected.')
print('USD x5: consumption',total(pool,'five_usd'),'A/B/C/D',*[total(pool,'usd_'+k) for k in 'ABCD'])
print('USD/board incl. priced external items',total(allrows,cc='USD'),'plus GBP',total(allrows,cc='GBP'))
for name,rs in [('core-bom',allrows),('non-passive-bom',non)]:
    book=p/(name+'.xlsx');assert zipfile.ZipFile(book).testzip() is None
    calc=load_workbook(book,data_only=True);form=load_workbook(book,data_only=False)
    assert calc.sheetnames==form.sheetnames==['Review','Board','External','Stock','Holds','Sources']
    br=[z for z in rs if z['jlc_code']];ex=[z for z in rs if z['kind']=='external']
    for sh,data in [('Board',br),('External',ex)]:
        tab=calc[sh];assert tab.max_row==3+len(data)
        for i,r in enumerate(data,4):
            for j,key in [(1,'refs'),(4,'currency'),(7,'mpn'),(8,'order_code'),(9,'block'),(10,'role'),(11,'state'),(12,'gate'),(13,'id'),(14,'package'),(15,'engineering_note')]:assert (tab.cell(i,j).value or '')==r[key],(sh,i,key)
            for j,key in [(2,'qty_per_board'),(3,'unit_price'),(5,'board_amount'),(6,'five_amount')]:
                val=tab.cell(i,j).value
                if r[key]:close(val,r[key])
                else:assert val is None
            if r['unit_price']:assert form[sh][f'E{i}'].value==f'=B{i}*C{i}' and form[sh][f'F{i}'].value==f'=E{i}*5'
    grp=[t for t in pool if t['jlc_code']in {r['jlc_code']for r in br}]
    assert calc['Stock'].max_row==len(grp)+3
    for i,t in enumerate(grp,4):
        for j,k in enumerate(['jlc_code','mpn','refs','qty_per_board','qty_five','unit_usd','board_usd','five_usd','stock_search','stock_detail','stock_screen','loss','tier','process'],1):
            val=calc['Stock'].cell(i,j).value
            if j in range(4,13):close(val,t[k])
            else:assert val==t[k]
    for i,(items,ccy)in enumerate([(br,'USD'),(ex,'USD'),(ex,'GBP'),(rs,'USD')],5):
        for column,k in [('D','board_amount'),('E','five_amount')]:close(calc['Review'][column+str(i)].value,total(items,k,ccy))
        if i<8:close(calc['Review']['B'+str(i)].value,total(items,'qty_per_board',ccy))
    assert calc['Holds'].max_row==len(holds)+3 and calc['Sources'].max_row==len(evidence)+3
    count=0
    for sheet in form:
        for row in sheet:
            for cell in row:
                assert cell.data_type!='e'
                if cell.data_type=='f':
                    count+=1;assert isinstance(calc[sheet.title][cell.coordinate].value,(int,float))
    print(name,'6 sheets;',count,'formula caches and all BOM values checked')

original=p.parent/'stage-1-r1' if len(sys.argv)<2 or not sys.argv[1].startswith('--base=') else Path(sys.argv[1][7:])
for name,sha in [('core-bom.csv','1b11fa4e6569d58dba958a80e028df94ce21ee1cccb5879c84b981b9f83fee3f'),('assembly-stock.json','14a09ed388c33f66fa5308e84ccf14d78559eaed30adf2446f1d543d5d27a47a'),('holds.csv','49ec779fabc102611c90996f54fd5aaadc3ea2a0586c0e179d9d6fd1cb6b0f3d')]:
    assert hashlib.sha256((original/name).read_bytes()).hexdigest()==sha
with (original/'core-bom.csv').open(newline='') as f:base={r['id']:r for r in csv.DictReader(f)}
assert Counter(r['prior_rows'] for r in allrows if r['prior_rows'])==Counter(base.keys())
assert all(r['gate']=='G5' for r in allrows if not r['prior_rows'])
for r in allrows:
    if r['prior_rows']:
        prior=base[r['prior_rows']];assert prior['gate']==r['gate']
        if r['gate']!='G5':assert all(r[key]==prior[key] for key in r if key not in ('id','stock_screen','prior_rows'))
    if r['jlc_code']:assert int(r['stock_screen'])==stock[r['jlc_code']]['stock_screen']
with (original/'holds.csv').open(newline='') as f:
    for prev,cur in zip(csv.DictReader(f),holds,strict=True):
        if prev['gate']!='G5':assert all(prev[k]==cur[k]for k in prev if k!='items')
for gr in change:
    rs=[z for z in base.values()if z['jlc_code']and z['block']==gr['block']]
    assert total(rs)==D(gr['r1_usd']) and total(rs,'qty_per_board')==D(gr['previous_pcs'])
    assert D(gr['delta_usd'])==D(gr['r2_usd'])-total(rs)
    assert D(gr['delta_pcs'])==D(gr['r2_pcs'])-total(rs,'qty_per_board')
print('r1 pinned. Only G5 changed (except IDs and catalog stock). +7 placements; +30.3829 USD/board, unpriced pneumatic work excluded.')
import runpy
runpy.run_path(str(p/'sensor-screen.py'))
print('ENGINEERING DOCUMENTS ONLY • RELEASE BLOCKED • no factory acceptance, fit, electrical or physical tests')
if '--release' in sys.argv:raise SystemExit(2)
