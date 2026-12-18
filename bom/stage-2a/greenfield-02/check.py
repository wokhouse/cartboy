from pathlib import Path
import csv,collections
p=Path(__file__).resolve().parent
def read(f):
    with (p/f).open(newline='') as fp: return list(csv.DictReader(fp,strict=True))
base=read('../greenfield-01/bom.csv')
orig={r['role']:r for r in base if r['status']!='open'}
assert len(orig)+12==len(base)
merged=[]; seen=set(); hold=set(); qty=collections.Counter()
for lane in 'usb thermal charge level detect stop draw'.split():
    for r in read(lane+'/parts.csv'):
        a=r['action'];role=r['role']; seen.add(int(r['gap']))
        if a=='reuse':
            assert orig[role]['mpn']==r['mpn'] and int(orig[role]['qty'])>=int(r['qty'])
            if r['status']=='hold': hold.add(role)
            continue
        if a=='replace':
            assert role=='VBUS and CC1/CC2 ESD' and r['qty']=='1' and orig[role]['qty']=='3'
            orig[role]['qty']='2';orig[role]['role']='CC1/CC2 ESD only'; r['role']='VBUS shunt replacement'
        elif a=='gap':assert r['qty']=='?'
        else:assert a=='add'
        if a=='add' and r['status']=='hold':qty[lane]+=int(r['qty'])
        merged.append(dict(lane=lane,**r))
assert seen==set(range(1,13))
for key,r in orig.items():
    merged.append(dict(lane='base',gap='',action='base',role=r['role'],mpn=r['mpn'],jlc=r['jlc'],qty=r['qty'],status='hold' if key in hold else r['status'],source=r['basis']))
t=collections.Counter()
for r in merged:
    if r['qty']=='?':t['unquantified rows']+=1
    else:t[r['status']]+=int(r['qty'])
assert sum(t[k] for k in ('candidate','hold','selected'))==72+sum(qty.values())
with (p/'proposal.csv').open('w',newline='') as fp:
    w=csv.DictWriter(fp,fieldnames=list(merged[0]));w.writeheader();w.writerows(merged)
assert read('proposal.csv')==merged
print(qty,t,72+sum(qty.values()),'unknown MPN positions',sum(int(r['qty']) for r in merged if r['mpn']=='?' and r['qty'].isdigit() and r['status']=='hold'))
