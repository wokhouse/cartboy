"""Review checks for the 1l widening. No data from electronic or thermal tests."""
import csv,json,sys,hashlib,collections
from pathlib import Path
D=Path(__file__).resolve().parent;R=D/'review'
assert __debug__
read=lambda f:json.loads((R/f).read_bytes())
rows=lambda f:list(csv.DictReader((R/f).open()))
for n in ('drc','reopen','all','errors-only','final-full'):
    v=read(n+'.json');assert v['ignored_checks']==v['unconnected_items']==v['violations']==[]
b=read('connectivity.json');assert [b[q]for q in ['pads','nets','traces','vias']]==[738,139,575,602]
f=D/'dist/cart/circuit.json';assert b['native_sha256']==hashlib.sha256(f.read_bytes()).hexdigest()
n=collections.Counter(p['type']for p in json.loads(f.read_bytes()))
assert n['pcb_trace']==n['source_trace']==575 and not sum(v for k,v in n.items()if k.endswith('_error'))
assert len(rows('bench-population.csv'))==154 and len(rows('omit.csv'))==8 and len(rows('terminal-routes.csv'))==18
assert read('process.json')['below_025']==[] and read('process.json')['front_web']>=.10
assert read('copper.json')['drilled_barrels']==606 and read('copper.json')['U2_16_17_same_ground']
assert 'decoded films and drill primitives match'in (R/'rebuild.txt').read_text()
assert '1k manifest intact' in (R/'delta.txt').read_text()
assert len(rows('family-spacing.csv'))==10153 and min(float(r['margin_mm'])for r in rows('family-spacing.csv'))>=0
assert (R/'pad-trial.csv').exists(),'missing two-revision aperture proof'
p=rows('pad-trial.csv');assert len(p)==60
for rev,dim in [('1k',.2),('1l',.25)]:
    a=[t for t in p if t['revision']==rev];assert len(a)==30 and {float(t['cu_width_mm'])for t in a}=={dim}
    assert {float(t['paste_width_mm'])for t in a}=={.2}
    assert min(float(t['mask_web_mm'])for t in a)>=.10
    assert min(float(t['opening_to_separate_copper_mm'])for t in a)>=.09
assert (R/'land-pairs.csv').exists(),'missing land pair measurements'
p=rows('land-pairs.csv');assert len(p)==530
assert sum(t['revision']=='1l' and t['same_net']=='no' and t['gap_mm']=='0.150000' for t in p)==22
assert all(float(t['gap_mm'])>=.15 for t in p)
print('1l: native routes, both DRC modes, change window, population, 60 aperture records and 530 land pairs match. HOLD.')
