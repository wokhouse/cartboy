from pathlib import Path
import json,csv,collections,decimal
p=Path(__file__).resolve().parent;e=p/'evidence'
lookup={'C165948': 'TYPE-C-31-M-12', 'C318884': 'TS-1187A-B-A-B', 'C264519': '19-337/R6GHBHC-A01/2T', 'C587667': '436500324', 'C49230424': 'YLLCGQ-01-2718-DA1'}
rows=[]; total=decimal.Decimal(0)
for c,m in lookup.items():
 s,d=[json.loads((e/(prefix+c+'.json')).read_text()) for prefix in ('','detail-')];page=(e/('page-'+c+'.txt')).read_text()
 a,=s['rows'];b,=d['rows'];assert a['componentCode']==b['componentCode']==c and a['componentModelEn']==b['componentModelEn']==m
 for k in ['componentBrandEn','componentSpecificationEn','componentLibraryType']:assert a[k]==b[k]
 def tiers(x):return [(v['startNumber'],v['endNumber'],v['productPrice']) for v in x]
 rates=tiers(b['prices']);assert rates==tiers(a['componentPrices']);price,=[v for l,h,v in rates if l<=5 and (h==-1 or h>=5)];total+=decimal.Decimal(str(price))
 process='SMT Assembly' if b['assemblyProcess']=='SMT' else 'Wave Soldering'
 assert 'MFR.Part # '+m+' JLCPCB Part # '+c in page and 'Assembly Type '+process+' PCBA Type Economic and Standard' in page
 assert min(a['stockCount'],b['stockCount'])>=5
 rows.append([m,c,b['componentSpecificationEn'],b['componentLibraryType'],a['stockCount'],b['stockCount'],price,process,b['assemblyMode'],s['timestamp'],d['timestamp'],page.split()[0],b["lossNumber"],b["leastPatchNumber"],'https://jlcpcb.com/partdetail/'+c])
with (p/'sourcing.csv').open('w',newline='') as h:
 w=csv.writer(h);w.writerow('mpn jlc package library search_stock detail_stock price_at_5 process mode search_pt detail_pt page_pt loss_field least_patch_field url'.split());w.writerows(rows)
import math,hashlib
assert hashlib.sha256((e/'pack.pdf').read_bytes()).hexdigest()=='b10f912efec77ec6cea2d5266880173206173edbcc7ee3fe02552ec801563a30'
core=list(csv.DictReader((p.parent/'core-01/sourcing.csv').open())); assert {r['jlc'] for r in core}&set(lookup)=={'C49230424'}
add=sum(decimal.Decimal(str(r[6])) for r in rows if r[1]!='C49230424');full=add+sum(decimal.Decimal(r['price_at_5']) for r in core)
print('four additional lines',add,'combined',full,'over 5',full-5,'below 8',8-full,'positions',len(core)+sum(int(r['support_qty']) for r in core)+4)
for c in (10,45):
 r=10000*math.exp(3435*(1/(273.15+c)-1/298.15));print(c,'C nominal',round(r,1),'ohm',round(r*0.038,1),'mV versus cold 1007.5 and hot 115 mV')
print([(r[0],r[4],r[5],r[6],r[7])for r in rows])
