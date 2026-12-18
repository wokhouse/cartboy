from pathlib import Path
import json,csv,collections,decimal
p=Path(__file__).resolve().parent;e=p/'evidence';counts=collections.Counter()
for r in csv.DictReader((p/'support.csv').open()):
 if r['class']=='reference': counts[r['mpn']]+=int(r['quantity'])
lookup={'C49118551': 'CH32X035G8R6', 'C19725033': 'BQ25185DLHR', 'C15516': 'TPS63031DSKR', 'C3189972': 'TPS62827ADMQR', 'C49230424': 'YLLCGQ-01-2718-DA1'}
rows=[]; total=decimal.Decimal(0)
for c,m in lookup.items():
 s,d=[json.loads((e/(prefix+c+'.json')).read_text()) for prefix in ('','detail-')];page=(e/('page-'+c+'.txt')).read_text()
 a,=s['rows'];b,=d['rows'];assert a['componentCode']==b['componentCode']==c and a['componentModelEn']==b['componentModelEn']==m
 for k in ['componentBrandEn','componentSpecificationEn','componentLibraryType']:assert a[k]==b[k]
 def tiers(x):return [(v['startNumber'],v['endNumber'],v['productPrice']) for v in x]
 rates=tiers(b['prices']);assert rates==tiers(a['componentPrices']);price,=[v for l,h,v in rates if l<=5 and (h==-1 or h>=5)];total+=decimal.Decimal(str(price))
 process='SMT Assembly' if b['assemblyProcess']=='SMT' else 'Wave Soldering'
 assert 'MFR.Part # '+m+' JLCPCB Part # '+c in page and 'Assembly Type '+process+' PCBA Type Economic and Standard' in page
 assert counts[m]>0 and min(a['stockCount'],b['stockCount'])>=5
 rows.append([m,c,b['componentSpecificationEn'],b['componentLibraryType'],a['stockCount'],b['stockCount'],price,process,b['assemblyMode'],s['timestamp'],d['timestamp'],page.split()[0],counts[m],'https://jlcpcb.com/partdetail/'+c])
with (p/'sourcing.csv').open('w',newline='') as h:
 w=csv.writer(h);w.writerow('mpn jlc package library search_stock detail_stock price_at_5 process mode search_pt detail_pt page_pt support_qty url'.split());w.writerows(rows)
print(len(rows),counts,sum(counts.values()),sum(counts.values())+len(rows),total,5-total,50-sum(counts.values())-len(rows))
