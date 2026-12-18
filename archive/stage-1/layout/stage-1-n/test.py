from pathlib import Path
import json, sys, csv, collections
root=Path(__file__).resolve().parent
rows=list(csv.DictReader((root/'core-bom.csv').open()))
refs={r for row in rows if row['fit']=='JLCPCB only' for r in row['refs'].split()}
b=json.loads((root/'board.json').read_text())
parts=b['parts'];pads=b['pads'];expected=collections.defaultdict(set)
assert refs<=parts.keys() and len(refs)==96
for r,p in parts.items():
    assert p['pins'] and p['pads']
    assert {str(pads[t]['pin']) for t in p['pads']}==set(p['pins']),r
for p in pads:
    assert 0<p['x']<130 and 0<p['y']<84
    n=p['net']
    assert n==parts[p['ref']]['pins'][str(p['pin'])]
    if n: expected[n].add((p['ref'],p['pin']))
assert all(len(v)>1 for v in expected.values()), [k for k,v in expected.items() if len(v)<2]
assert parts['U1']['pins']['2']=='DM' and parts['U1']['pins']['3']=='DP'
assert parts['U2']['pins']['4']!=parts['U2']['pins']['5']
assert parts['U5']['pins']['1']=='' and parts['U5']['pins']['4']=='GND'
assert parts['U6']['pins']['1']!=parts['U8']['pins']['1']
assert parts['U3']['pins']['4']!='GND' and parts['U9']['pins']['5']=='GND'
assert parts['U10']['pins']['1']!=parts['U11']['pins']['1']
for ref in ['J2','U5','U6','U8']:assert parts[ref]['hold']
print('validated references, inhibit defaults and endpoint checks:',len(parts),len(pads),len(expected))
