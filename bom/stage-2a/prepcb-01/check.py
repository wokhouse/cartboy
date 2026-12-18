#!/usr/bin/env python3
import csv, json, collections, math, sys, hashlib, subprocess
from decimal import Decimal as D
from pathlib import Path
p=Path(__file__).resolve().parent;root=p.parent;project=root.parents[1]; inputs=set()
def text(f):inputs.add(f);return f.read_text()
def j(f):return json.loads(text(f))
def export(name,cols,rows):
 with (p/name).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(cols.split());w.writerows(rows)
 with (p/name).open(newline='') as f:
  data=list(csv.reader(f));assert data[1:]==[list(map(str,r)) for r in rows] and all(len(x)==len(data[0]) for x in data)
 return data
arch=j(project/'archive/stage-1/bom/stage-1-r1/assembly-stock.json')['records']
def source(c):
 for folder in [p,root/'interfaces-01',root/'core-01',root/'kutou04-reference']:
  e=folder/'evidence'
  if not (e/(c+'.json')).is_file():continue
  a,b=[j(e/(prefix+c+'.json')) for prefix in ('','detail-')]; x,=a['rows'];y,=b['rows'];page=text(e/('page-'+c+'.txt'));assert c==x['componentCode']==y['componentCode']
  for k in ['componentModelEn','componentProductType','componentLibraryType','componentSpecificationEn','componentBrandEn']:assert x[k]==y[k],(k,c)
  model=y['componentModelEn'];assert 'MFR.Part # '+model+' JLCPCB Part # '+c in page,c
  process='SMT Assembly' if y['assemblyProcess']=='SMT' else 'Wave Soldering';assert 'Assembly Type '+process in page,c
  bands=lambda t:[(r['startNumber'],r['endNumber'],D(str(r['productPrice']))) for r in t]
  t=bands(x['componentPrices']);assert t==bands(y['prices'])
  return [model,y['componentBrandEn'],y['componentSpecificationEn'],y['componentLibraryType'],x['stockCount'],y['stockCount'],a['timestamp'],b['timestamp'],page.split()[0],process,('Standard Only' if 'PCBA Type Standard Only' in page else 'Economic and Standard' if 'PCBA Type Economic and Standard' in page else 'unknown'),y,t,folder.name]
 z=arch[c];assert z['price_bands_usd']==z['detail_price_bands_usd'] and z['mpn'] in z['page_identity'] and c in z['page_identity'],c
 return [z[k] for k in ('mpn','manufacturer','case','library','stock_search','stock_detail','checked_search_PT','checked_detail_PT','checked_page_PT','page_process','page_service')]+[z,[(v['start'],v['end'],D(v['usd_per_piece'])) for v in z['price_bands_usd']],'stage-1-r1']
def band(t,n):
 v,=[v for a,b,v in t if a<=n and (b==-1 or n<=b)];return v
counts=collections.Counter();B=[];stock={};pools=collections.defaultdict(list)
for line in text(p/'allocation.txt').splitlines():
 if not line or line.startswith('#'):continue
 block,c,n,k,desc=line.split(' ',4);assert n=='?' or int(n)>0
 if c!='?' and c not in stock:stock[c]=source(c)
 for _ in range(1 if n=='?' else int(n)):
  counts[k]+=1;ref=k+str(counts[k]);qty='?' if n=='?' else '1';mpn,maker,case=stock[c][:3] if c in stock else ['?']*3
  B.append([ref,qty,block,desc,mpn,maker,c,case,'passive' if k in ('R','RN','C','L') else 'unallocated' if k=='X' else 'non-passive','hold' if c=='?' or block not in ('ui','control','logic') else 'candidate'])
  if c!='?':pools[c].append(ref)
def validate(rows):
 assert len(rows)==len({v[0] for v in rows});assert rows==B and all(r[1] in ('1','?') and r[2]!='game' for r in rows)
validate(B);bad=[B+B[:1],B[1:],[[v[0],'0',*v[2:]] if v[1]=='?' else v for v in B],[[*v[:2],'game',*v[3:]] if v[0]=='U1' else v for v in B]]
for x in bad:
 try:validate(x)
 except AssertionError:continue
 raise RuntimeError('negative test failed')
cols='Reference Qty block role MPN maker JLC package class status';export('bom.csv',cols,B);non=[r for r in B if r[-2]=='non-passive'];nd=export('non-passive-bom.csv',cols,non)
S=[];C=[];tot=collections.Counter();N={r[0] for r in non};lossissues=[]
for c,refs in pools.items():
 *basic,y,t,rev=stock[c];a,b=basic[4:6];minimum,patch,loss,purchase=[int(y.get(k) or 0) for k in ('leastNumber','leastPatchNumber','lossNumber','minPurchaseNum')];q=5*len(refs);m=max(minimum,patch)
 S.append([c,*basic,minimum,patch,loss,purchase,rev,'https://jlcpcb.com/partdetail/'+c]);
 for mode,n in [('consumed',q),('pooled',max(m,q+loss)),('after_min',max(m,q)+loss),('purchase',max(m,purchase,q+loss))]:
  rate=band(t,n);assert rate>0;amt=n*rate;ok=min(a,b)>=n
  if not ok:lossissues.append((mode,c,n,min(a,b)))
  C.append([mode,c,' '.join(refs),n,rate,amt,amt/5,ok]);tot[mode]+=amt
  if refs[0] in N:tot[mode+'_non']+=amt
  if c=='C49230424':tot[mode+'_sensor']=amt
export('cost.csv','scenario code refs pieces price usd5 usd_per_board stock_ok',C);export('sourcing.csv','code mpn maker package library stock_search stock_detail time_search time_detail time_page process tier minimum patch loss purchase archive url',S)
print('qty',counts,'allocated',len(B)-counts['X'],'priced',sum(map(len,pools.values())),'lines',len(S),'non',len(non),'extended',sum(r[4]=='expand' for r in S),'shortfalls',lossissues);print('USD per board',{k:str(v/5) for k,v in tot.items()});print('non-passives missing',[(r[0],r[3])for r in non if r[6]=='?']);print('negative tests',len(bad))
# Capability check. IDs are provisional, not schematic assertions.
assignment=['SWCLK', 'reserved PD/alias', 'boot bias PC17', 'vacancy flags PA12/PC14', 'aggregate charge feedback', 'VDD', 'GND', 'reset PC3', 'ADC0 BAT', 'ADC1 OUT', 'red', 'green', 'blue', 'button', 'select A', 'select B', 'request A', 'request B', 'fresh rearm', 'draw', 'charge request', 'pouch OK', 'board OK', 'fault', 'USART1 TX', 'USART1 RX', 'ready', 'SWDIO']
assert len(assignment)==len(set(assignment))==28
export('pin-budget.csv','pin provisional_use',list(enumerate(assignment,1)))
trials=[]
for sel in ('00','01','10','11'):
 n=sel.count('1');ratio=30*(1/10+n/45.3);v=.6*(1+ratio);lo=.594*(1+ratio*.99/1.01);hi=.606*(1+ratio*1.01/.99)
 for ohm in (1.3,1.4,1.5):
  for bat in (3.3,3.6,4.1):
   path=(bat-hi)/(hi/ohm);min_in=max(2.5,hi+hi/ohm*.051)
   trials.append([sel,ohm,bat,round(v,5),round(lo,5),round(hi,5),round(hi/ohm,4),round(path*1000,2),round(bat-min_in,5),round(12*(1/10+n/45.3),3)])
export('load.csv','selector dummy_ohm loaded_pack_V nominal_V low_V high_V high_A total_loss_budget_mohm illustrative_remaining_V feedforward_nF',trials)
print('high',trials[-9]);assert trials[-9][8]<0 and trials[0][8]>0
thermal=[]
for c in (10,15,25,40,45):
 r=10000*math.exp(3435*(1/(273.15+c)-1/298.15));thermal.append([c,round(r,2),round(r*.99*.0365,2),round(r*.038,2),round(r*1.01*.0395,2)])
export('thermistor.csv','degC nominal_ohm low_mV nominal_mV high_mV',thermal);print(thermal);assert thermal[0][-1]<957.5 and thermal[-1][2]>125
print('steady reset margin',3.267-3.07*1.015*1.025,'ideal h',2/(300/680),'thermal example W',(5-3.1)*300/680,'charge max screen',330/(680*.99),'residual example',3.3*math.exp(-100/(225*4.7)))
print('USD consumed ex sensor',(tot['consumed']-tot['consumed_sensor'])/5,'total five',tot['consumed'],'over',len(B)-counts['X']-50,len(non)-15,(tot['consumed']/5)-8)
assert all(r[1]=='?' for r in B if r[0].startswith('X'))
ids={x[0] for x in B};rows=list(csv.DictReader(text(root/'commercial-delta-01/coverage.csv').splitlines()))
decisions=[('J1 D2 D3 X1','controlled 5V source only; no PD; input containment remains unallocated'),('SW2 SW3 U18 U20','positive blocked-port proofs; verify separate movement and vetoes'),('U4 U7 U8 U9 U10 X3','board monitoring plus independent pouch input; no direct TS credit'),('J2 F1','pack protector and separate board lead fault coordination'),('U4 U5 Q1 X2','CE and independent default-off feed break'),('U13 RN1','divided side isolation and bleeds; verify skew and clamp currents'),('U11 U12 U14 X4','compare against accepted intent not PG; dynamic selection while active forbidden'),('U15 R49 R50 X5','downstream monitor, no reliance on input breaker'),('U16 X5','one maintained timer plus captured stop for either mode'),('U17 U11 X7','separate feed and converter vetoes; reject retry until decay proof'),('U18 U19 U20 U21 U22 U23 X6','volatile permission not persistent severe lock'),('U3','assumed SMT; deterministic GATE and TM separately required')]
assert len(rows)==len(decisions)==12 and all(set(k.split())<=ids for k,v in decisions)
export('requirements.csv','gap requirement allocation decision closure_evidence state',[[r['gap'],r['requirement'],k,v,r['remaining'],'HOLD'] for r,(k,v) in zip(rows,decisions)])
links=['J1','D1','SW1','D1','U4','U11','U1','pack','pack','U6','U3','J2'];delta=list(csv.DictReader(text(root/'commercial-delta-01/commercial-delta.csv').splitlines()));assert len(links)==len(delta) and all(k in ids|{'pack'} for k in links)
export('commercial-delta.csv','site action allocation reason',[[r['site'],r['action'],k,r['rationale']] for r,k in zip(delta,links)])
for pos in [1,2,3]:
 assert len({r[3] for r in trials if r[2]==(3.3,3.6,4.1)[pos-1]})==3
assert band([(1,9,D(2)),(10,-1,D(1))],9)==2 and band([(1,9,D(2)),(10,-1,D(1))],10)==1
assert len({x[0] for x in C})==4 and sum(len(v) for v in pools.values())==sum(x[6]!='?' for x in B)
for f in ['acceptance-01/README.md','requirements-01/matrix.csv','core-01/support.csv','interfaces-01/evidence/pack.pdf','../commercial-510-01/product-decisions.md','../architecture-02/README.md','../../references/cartridge/reference.json']:inputs.add((root/f).resolve())
inputs.update((p/'evidence').glob('*'));inputs.add(p/'check.py');inputs.update(p.glob('*.md'))
(p/'sources.sha256').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+str(f.relative_to(project))+'\n' for f in sorted(inputs)))
