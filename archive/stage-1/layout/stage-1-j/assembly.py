"""Bench assembly projection only. No energized assembly option exists here."""
import csv,json,math,collections
from pathlib import Path
D=Path(__file__).resolve().parent;root=D/'review'
B=json.loads((D/'board.json').read_text());parts=B['parts'];pads=B['pads']
P=json.loads((D/'inventory.json').read_text()); geo=json.loads((D/'envelopes.json').read_text())['bodies']
orig={row['jlc_code']:row['package'] for row in csv.DictReader((D/'core-bom.csv').open()) if row['jlc_code']}
orig.update({'C22961':'0603','C20917':'SOT-23'})
fit={r:p for r,p in parts.items()if p['code'] and not p['hold']}
held={r:p for r,p in parts.items()if p['hold']}
assert set(held)=={'J2','Q2','Q3','F1','U5','U6','U8','L2'}
jlc=collections.defaultdict(list);pick=[];pins=[];skip=[];probes=[]
poses={q['Ref']:q for q in csv.DictReader((root/'placement-kicad.csv').open())};assert set(poses)==set(fit)
for r,p in parts.items():
    code=p['code'];mpn=p['mpn'];x,y,w,h=geo[r];angle=(-p['angle'])%360
    if code:assert mpn==P[code]['mpn'] and code in orig
    if r in fit:
        assert P[code]['page_process']=='SMT Assembly'
        assert abs(float(poses[r]['PosX'])-p['x'])<.0001 and abs(float(poses[r]['PosY'])+p['y'])<.0001
        assert poses[r]['Val']==mpn
        jlc[code].append(r);pick.append([r,f'{x:.4f}mm',f'{-y:.4f}mm','Top',angle])
    if r in held:skip.append([r,mpn,code,'DO NOT FIT'])
    for idx in p['pads']:
        q=pads[idx];pins.append([r,q['pin'],q['net'] or 'NC',q['x'],q['y'],mpn,code,'bench' if r in fit else 'omit' if r in held else 'land'])
        if r.startswith('TP') or r=='X1':probes.append([r,q['pin'],q['net'],q['x'],q['y']])
for k,v in jlc.items():assert P[k]['stock_screen']>=len(v)
def save(name,labels,rows):
    with (root/(name+'.csv')).open('w',newline='')as fp:
        w=csv.writer(fp);w.writerow(labels.split('|'));w.writerows(rows)
save('bench-bom','Comment|Designator|Footprint|LCSC Part #',[[P[k]['mpn'],','.join(rs),orig[k],k] for k,rs in sorted(jlc.items())])
save('bench-cpl','Designator|Mid X|Mid Y|Layer|Rotation',pick)
save('omit','Reference|Part|Catalog|Action',skip)
save('terminals','Ref|Pin|Net|X_mm|Y_down_mm|Part|Catalog|Assembly',pins)
save('probes','Ref|Pin|Net|X_mm|Y_down_mm',probes)
# Round-trip both exported lists rather than only comparing input dictionaries.
raw=list(csv.DictReader((root/'bench-bom.csv').open()));rl=[r for row in raw for r in row['Designator'].split(',')]
assert collections.Counter(rl)==collections.Counter(fit.keys())
cp=list(csv.DictReader((root/'bench-cpl.csv').open()));assert collections.Counter(row['Designator']for row in cp)==collections.Counter(rl)
assert not set(held).intersection(rl)
print('bench only:',len(rl),'placements;',len(raw),'codes;',len(skip),'omissions;',len(pins),'terminal rows')
# Non-upload review list; used by post-build consistency checks.
save('bench-population','review variant|reference|candidate part|catalog code|land pattern|nominal x mm|nominal y mm (up positive)|face|library angle',
     [['1j · review only',r,fit[r]['mpn'],fit[r]['code'],orig[fit[r]['code']],x,y,side,angle] for r,x,y,side,angle in pick])
