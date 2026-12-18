"""Independent tabulation of the receiver tests; no drive or delay model reused."""
import csv,json,hashlib,collections,itertools
from pathlib import Path
D=Path(__file__).resolve().parent;R=D/'review';C=D/'control';assert __debug__
def read(f):
    with f.open()as fp:return list(csv.reader(fp))[1:]
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
assert digest(D/'board.json')=='142199574d3f64b73886395f7bb1a597aa68ba33c8a265bb8f137e11308269dc' and digest(D/'routes.json')=='96a8bf9d5009e02e95d5d787d7f73291ac95a1b4b65ba19265e23c4e6314355f'
assert digest(C/'shared-cuts.csv')=='7a6426eb68198320b7b55e4e3ea0af07f1c0d40b6c566d4ce4f246933bf4f682' and digest(C/'shared-duration.csv')=='bc02847dc4ed37995d7beb5688d33afb3dd6d06181d120997b9f626fd3b1036b'
assert digest(C/'shared-clip.json')=='7d265af24f8b53385f19ffce5d3ff768aca4d84e0a40e482e32399c39475d1ee'
assert digest(C/'partials-1n.csv')=='a421721ce6f4061225fb9e69b85268ff9f3bb2294692372fc245274f55d5d7db'
rows=read(R/'renewal.csv');assert len(rows)==384
for rev in ('1n','test'):
    block=[r for r in rows if r[0]==rev];assert len({tuple(r[1:6])for r in block})==len(block)==192
    invalid=[r for r in block if '0'in r[3][:2] or r[4]!='new']
    valid=[r for r in block if '0'not in r[3][:2] and r[4]=='new']
    assert len(valid)==16 and {r[-1] for r in valid}=={'11'}
    print(rev,'invalid or no fresh grant',len(invalid),collections.Counter(r[-1] for r in invalid),'valid',len(valid))
    assert sum(r[-1]!='00'for r in invalid)==(8 if rev=='1n' else 0)
    assert all(r[-1]=='00'for r in invalid if r[4]!='new')
    row,=[r for r in block if r[1:6]==['U32','1-','0111'if rev=='1n'else'01','new','0']]
    assert row[6]=='10' and row[7]==row[8]==row[9]==row[-1]==('11'if rev=='1n' else '00')
    print('A high, B low, U32.4 forced high:',row)
assert read(C/'partials-1n.csv')==read(R/'partials.csv')
print('raw device pin overrides reproduced; not equivalent to an ARM-only fault')
cases=read(R/'receivers.csv');fresh=[r for r in cases if r[0]=='1q' and r[4]!='11' and r[-1]!='00']
assert len(fresh)==8 and {tuple(r[1:7])for r in fresh}=={(p,'3/6/8/11',v,m,'1','1')for p,m in [('U20','01'),('U23','10')]for v in ('0010','0110','1010','1110')}
assert {r[-1]for r in fresh}=={'11'}
for key in ['ARM','ARM_A','ARM_B','RUN_A','RUN_B']:
    for tag,f in [('shared',C/'shared-cuts.csv'),('split',R/'arm-opens.csv')]:
        if key.startswith('ARM') and (key=='ARM')!=(tag=='shared'):continue
        rs=[r for r in read(f)if r[0]==key and r[1].startswith(('barrel','strip'))]
        assert len({r[1]for r in rs})==len(rs)>0
        both=[r for r in rs if r[-2]=='2'];print(tag,key,'total',len(rs),'plating',sum(r[1].startswith('barrel') for r in rs),'both lost',len(both))
        assert len(both)==(2 if key=='RUN_B' and tag=='shared' else 0)
for desc,f in [('shared',C/'shared-duration.csv'),('split',R/'open-duration.csv')]:
    table=read(f);base=[r for r in table if r[1].startswith(('strip','barrel'))];print(desc,'cut histories',len(base),collections.Counter(r[-1] for r in base))
    for y in ('replay 1','replay 2'):
        pair=[r for r in table if r[1]==y and r[4]=='other raw low' and r[6]=='1']
        if desc=='shared':assert [(r[5],r[-1])for r in pair]==[('0','10'),('1','11')]
        else:assert all(r[-1]=='00'for r in pair)
        print(y,'affected histories (no row if no reader detached)',[(r[5],r[-1])for r in pair])
print('hold: joint, receiver, shared-source and timing faults remain')