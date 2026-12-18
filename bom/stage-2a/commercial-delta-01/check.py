from pathlib import Path
import csv,decimal
D=decimal.Decimal
p=Path(__file__).resolve().parent
def read(f):
 with (p.parent/f).open(newline='') as h:return list(csv.DictReader(h))
def save(f,header,rows):
 with (p/f).open('w',newline='') as h:
  w=csv.writer(h);w.writerow(header.split());w.writerows(rows)
 with (p/f).open(newline='') as h:assert list(csv.reader(h))[1:]==[list(map(str,row)) for row in rows]
ref=read('kutou04-reference/reference.csv');core=read('core-01/sourcing.csv');it=read('interfaces-01/sourcing.csv');both=it+core
assert {r['jlc'] for r in core}&{r['jlc'] for r in it}=={'C49230424'}
a={r['mpn']:r for r in both};assert len(a)==len(set(r['jlc'] for r in both))==9
mapping={
'USB1':('TYPE-C-31-M-12','substitute','Power only; no evidence of dead-plug sensing.'),
'LED1':('','combine','Use LED2 for status; check charge indication with MCU asleep or reset.'),
'SW1':('TS-1187A-B-A-B','substitute','Prototype input for settings and deliberate commands; no manual continuous fire.'),
'LED2':('19-337/R6GHBHC-A01/2T','substitute','One RGB package; output drive and current limit still needed.'),
'U1':('BQ25185DLHR','substitute','Power path and thermistor input; not independent charge interruption.'),
'Q1':('TPS62827ADMQR','change topology','Buck rather than presumed transistor. Not a drop-in. One fixed divider is not three presets.'),
'U4':('CH32X035G8R6','substitute','Firmware policy, ADC, timer and debug; not an independent hardware stop.'),
'U10':('','externalize','Require documented pack protection; do not assume board protection.'),
'Q4':('','externalize','Same pack allocation as U10; not a second independent safeguard.'),
'+logic':('TPS63031DSKR','add','Regulated logic supply; qualify startup, load and reset margin.'),
'+draw':('YLLCGQ-01-2718-DA1','add','Assume SMD per operator. Defer factory process only, not TM/GATE qualification.'),
'+pack':('436500324','add','Keyed temperature lead and replaceable pack. Harness and cell external.')}
refs={r['photo_ref']:r for r in ref};assert len(refs)==len(ref)==9 and set(refs)=={k for k in mapping if not k.startswith('+')}
assert sorted(m for m,_,_ in mapping.values() if m)==sorted(a)
rows=[]
for k,(m,how,note) in mapping.items():
 r=refs.get(k,{});z=a.get(m,{});old=D(r.get('usd_each_at_5','0'));new=D(z.get('price_at_5','0'));rows.append([k,r.get('proxy_mpn',''),how,m,z.get('jlc',''),old,new,new-old,note])
save('commercial-delta.csv','site proxy action proposed jlc proxy_usd allocated_usd delta_usd rationale',rows)
old,new,delta=[sum(r[i] for r in rows) for i in (5,6,7)];assert old+delta==new
print(old,new,delta,'remaining vs review',8-new);print(sorted([(r[0],r[7]) for r in rows],key=lambda x:-x[1]))
gaps=[r for r in read('greenfield-01/bom.csv') if r['status']=='open']
review=[('USB','Receptacle and charger input limits','Source grant, transient limits, clearing and startup headroom'),('USB','Bus voltage present indication at most','Prove plug presence when unpowered and during withdrawal'),('TEMP','Pack NTC and charger TS input','Direct trip check fails. Bound cell, board, port and output temperatures and sensor faults.'),('CHARGE','Pack PCM documented for one reference','Check harness faults, actual limits and coordination with pack protection.'),('CHARGE','Charger enable and thermal regulation','Prove current stops on failed command and cannot resume unsafely.'),('LEVEL','MCU ADC','Bound leakage and back-power when the logic rail is absent.'),('LEVEL','Adjustable buck and ADC','Define three settings, loaded tolerance, preheat and unavailable refusal. Distinguish hazardous limits from accuracy.'),('FAULT','Converter limit and reference pack protection','Bound downstream fault current and energy through first retry.'),('FAULT','Firmware timers','Separate enforceable limits for draw and preheat even if the MCU stalls.'),('FAULT','Buck enable','Demonstrate physical off despite failed control and stored energy.'),('FAULT','Firmware lock policy possible','Show maintained severe fault, safe startup and no held-request restart.'),('DRAW','Logic output sensor','Check TM, drive, reset, release, dry path and blockage.')]
assert len(review)==len(gaps)==12 and all(g['block']==r[0] for g,r in zip(gaps,review))
save('coverage.csv','gap block requirement allocated remaining status',[[i,g['block'],g['role'],r[1],r[2],'open'] for i,(g,r) in enumerate(zip(gaps,review),1)])
print('sites',len(refs),'2a',len(a),'open',len(gaps),'positions',len(a)+sum(int(r['support_qty']) for r in core))
