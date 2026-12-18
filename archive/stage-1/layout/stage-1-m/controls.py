from pathlib import Path
import csv,sys,collections,hashlib
D=Path(__file__).resolve().parent
assert __debug__
with (D/'review/crossed.csv').open()as f:
    rows=list(csv.reader(f))[1:]
assert len(rows)==len({tuple(r[:8]) for r in rows})==34560
x,y=([r for r in rows if r[0]==b]for b in ('board-1k','board'))
assert (len(x),len(y))==(12960,21600)
def q(b,pattern,grant='new'):
    return [r for r in b if r[1]=='normal' and r[2]==pattern and r[6]=='released' and r[7]==grant and int(r[3])>=max(int(r[4]),int(r[5]))]
for b in (x,y):
    valid=q(b,'1111');assert len(valid)==7 and all(r[-1]=='11'for r in valid)
    no=[r for r in b if r[7]!='new'and r[8]=='11']
    print(len(b),'cases;',len(no),'first paired, no new grant:',collections.Counter(r[-1] for r in no))
    print('new grant, full observer-only interval, good gates:',collections.Counter(r[-1]for r in q(b,'0011')))
    for g in ['absent','held']:
        assert all(r[-1]=='00'for r in q(b,'1111',g))
assert all(r[-1]=='00'for r in y if r[7]!='new'and r[8]=='11')
assert {r[-1]for r in q(x,'0011')}=={'00'}
assert {r[-1]for r in q(y,'0011')}=={'11'},'unexpected change to 1m red control'
assert sum(r[-1]=='11' for r in x if r[7]=='absent'and r[8]=='11')==42
if '--gate' in sys.argv:
    assert not any(r[-1]!='00'for r in q(y,'0011')), 'REJECT: new grant accepted after observer-only disarm'
print('confirmed 1m rejection. No release.')
