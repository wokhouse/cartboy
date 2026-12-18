import sys,csv
from pathlib import Path
R=Path(__file__).resolve().parent/'review'
with (R/'arm-opens.csv').open()as f:cuts=list(csv.DictReader(f))
with (R/'open-duration.csv').open()as f:history=list(csv.DictReader(f))
assert {r['signal']for r in cuts}=={'ARM_A','ARM_B','RUN_A','RUN_B'}
assert len(history)>0 and len(cuts)>3
physical=[r for r in cuts if r['removal'].startswith(('strip','barrel'))]
shared=[r for r in physical if int(r['detached-taps'])>1]
print('shared cuts',len(shared),[(r['signal'],r['removal'])for r in shared]);print('nonzero',sum(r['next']!='00'for r in history if r['removal']!='joint'))
if shared:sys.exit('REJECT: one open detaches both readers')
if any(r['next']!='00'for r in history if r['removal']!='joint'):sys.exit('REJECT: command came back')
replay=[r for r in cuts if r['removal'].startswith('replay')]
assert len(replay)==2 and all(int(r['detached-taps'])<=1 for r in replay)
joint=[r for r in history if r['removal']=='joint' and r['next']!='00']
assert [(r['drive'],r['restored'],r['grant'],r['next']) for r in joint]==[('other raw low','1','1','11')]
print('matched open-joint counterexample; no hardware safety credit; cuts checked',len(physical))