import csv,json,pathlib,decimal,collections
root=pathlib.Path(__file__).resolve().parent
e=root/'evidence'
items=[('USB1', 1, 'C709355', 'USB-C receptacle', 'verify anchors and CC pinout'), ('LED1', 2, 'C2286', 'single indicator', 'red chosen; original color unknown'), ('SW1', 3, 'C455278', 'tactile input', 'check actuator height and pattern'), ('LED2', 4, 'C965840', 'RGB indicator', 'verify common polarity and pin order'), ('U1', 5, 'C32574', 'single-cell charger?', '5 leads near USB and indicator; charge profile unknown'), ('Q1', 14, 'C20917', 'load transistor?', '3 leads near P+; polarity and routing unknown'), ('U4', 15, 'C5291740', 'programmable controller?', 'four contacts per side and debug labels; not firmware-compatible by assumption'), ('U10', 32, 'C351410', 'cell protection IC?', '6 leads near battery; trip behavior unconfirmed'), ('Q4', 34, 'C2830320', 'paired protection FETs?', 'compact package near battery; pads and topology uncertain')]
rows=[];cost=decimal.Decimal(0)
for ref,site,c,role,caution in items:
 s,d=[json.loads((e/(k+'.json')).read_text()) for k in (c,'detail-'+c)]
 a,=[r for r in s['rows'] if r['componentCode']==c];b,=d['rows'];page=(e/('page-'+c+'.txt')).read_text()
 for key in ['componentModelEn','componentCode','componentBrandEn','componentSpecificationEn','componentLibraryType']: assert a[key]==b[key]
 model=b['componentModelEn'];assert f'MFR.Part # {model} JLCPCB Part # {c}' in page and 'SMT Assembly' in page and 'Economic and Standard' in page and b['assemblyProcess']=='SMT' and min(a['stockCount'],b['stockCount'])>0,c
 def tiers(x):return [(t['startNumber'],t['endNumber'],t['productPrice']) for t in x]
 rates=tiers(a['componentPrices']);assert rates==tiers(b['prices']),c
 v,=[price for start,end,price in rates if start<=5 and (end==-1 or end>=5)];cost+=decimal.Decimal(str(v))
 rows.append([ref,site,1,role,model,b['componentBrandEn'],b['componentSpecificationEn'],c,b['componentLibraryType'],v,a['stockCount'],b['stockCount'],s['timestamp'],d['timestamp'],page.split()[0],caution,'https://jlcpcb.com/partdetail/'+c])
assert len(set(t[1] for t in rows))==len(rows)==9
with (root/'reference.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow('photo_ref site qty proposed_role proxy_mpn brand package jlc library usd_each_at_5 search_stock detail_stock search_pt detail_pt page_pt uncertainty url'.split());w.writerows(rows)
print(len(rows),cost,cost*5,collections.Counter(x[8] for x in rows));print([(x[0],x[9],x[11]) for x in rows])
