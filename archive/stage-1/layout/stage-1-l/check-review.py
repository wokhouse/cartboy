from pathlib import Path
import json,sys,collections
w=Path(__file__).resolve().parent; r=w/'review'
for f in ['drc','reopen','all']:
 d=json.loads((r/(f+'.json')).read_bytes()); assert not d['violations'] and not d['unconnected_items'] and not d.get('ignored_checks'), (f,len(d['violations']),d.get('ignored_checks'))
 assert not d.get('exclusions')
 print(f,'no violations, unconnected items or ignored classes')
board=(r/'cart.kicad_pcb').read_text();files=list((r/'Cart.pretty').glob('*.kicad_mod'))
assert len(files)==193
for p in files:
 t=p.read_text();assert '"F.CrtYd"' in t,p
 if p.stem=='J1':
  assert '(attr through_hole)' in t and t.count(' thru_hole ')==4 and t.count(' smd ')==12 and t.count(' np_thru_hole ')==2
print('193 front courtyards. J1 shell: 4 plated slots, 12 SMT contacts and 2 locating holes.')
