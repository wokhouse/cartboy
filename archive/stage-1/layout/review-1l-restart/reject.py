from pathlib import Path
from collections import Counter
import csv,sys
rows=list(csv.DictReader(Path(sys.argv[1]).open()))
assert len(rows)==2160
for stage in ('h','k','l'):
    v=[r for r in rows if r['stage']==stage];assert len(v)==720
    assert len({tuple(r.values())[:6]for r in v})==720
    print(stage,Counter(r['next']for r in v))
    for r in v:
        assert r['trace'].split()[:2]==['11','00']
        assert r['trace'].split()[2:4]==['00','00']
        active=r['mask']=='0011' and (stage=='h' or int(r['us'])>=max(int(r[x])for x in ('a_us','b_us')))
        assert r['next']==(r['U31_3_6_high'].replace('-','0') if active else '00'),r
assert not [r for r in rows if r['next']=='11' and r['stage'] in ('k','l')], 'both drives can reassert without rearm'
