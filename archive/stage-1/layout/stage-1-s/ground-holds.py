"""Do not qualify the ground network just because the two resistor lands survived."""
from pathlib import Path
import collections,csv,sys,hashlib
D=Path(__file__).resolve().parent;R=D/'review';assert __debug__
def rows(f):
    with f.open() as s:return list(csv.DictReader(s))
def h(path):return hashlib.sha256(path.read_bytes()).hexdigest()
assert h(R/'terminals.csv')=='5eb6db3a4c31855ad6a715f84eb1a3b34a590cb2efc49396a3e38451614c7e9a'
assert h(R/'arm-opens.csv')=='0643e9f2b837879226223f9459ab80f201dc93f8adb143f94f8ce2bcbb7efe3f'
assert h(R/'open-duration.csv')=='be2d3a273cbc81a0e8f6def1dd3489bc1bc8631f354fa52f2aee0033952c39ad'
terms={r['Ref']+'.'+r['Pin']:r for r in rows(R/'terminals.csv')}
ground={p:r for p,r in terms.items()if r['Net']=='GND'}
assert len(ground)==179
assert terms['U16.3']['Net']==terms['U13.1']['Net']==terms['U14.2']['Net']=='OK'
assert terms['U22.1']['Net']==terms['U13.2']['Net']==terms['U14.1']['Net']=='OK_B'
assert all(terms[k]['Assembly']=='bench'for k in ('U1.7','U20.7','U23.7','U16.3','U22.1'))
assert ground['X1.2']['Assembly']=='land'and ground['J2.3']['Assembly']=='omit'
prior=rows(D/'control/1q/ground.csv');tests=rows(R/'ground-cuts.csv')
def coord(t):return t['test'],t['layer'],t['x_mm'],t['y_down_mm']
previous={coord(t):set(t['lost'].split())for t in prior}
index=collections.defaultdict(list)
for t in tests:
    loss=set(t['lost'].split());assert loss<=set(ground)
    if loss:assert loss<=previous[coord(t)]
    for p in loss:index[p].append(t)
assert not set(index)&{'R30.2','R61.2'}
print('single cases losing any ground land',sum(bool(t['lost'])for t in tests),'distinct lands',len(index))
for category in ('bench','land','omit'):
    affected={p for p in index if ground[p]['Assembly']==category}
    print(category,'distinct lands',len(affected),'cases',len({coord(t)for p in affected for t in index[p]}))
with (R/'ground-exposure.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow(['terminal','assembly','part','strip','plating','first test','first x','first y','first lost group'])
    for key,entry in sorted(ground.items()):
        events=index.get(key,[]);typ=collections.Counter(t['test'] for t in events)
        w.writerow([key,entry['Assembly'],entry['Part'],typ['strip'],typ['plating']]+([events[0][s]for s in ('test','x_mm','y_down_mm','lost')]if events else ['']*4))
for part in ('U1','U20','U23','U16','U22'):
    group={k for k in ground if k.startswith(part+'.')};assert group
    failures=[t for t in tests if group<=set(t['lost'].split())]
    print(part,'cases that disconnect all ground-assigned pads:',len(failures))
    for t in failures[:3]:print(' ',coord(t),'lost',t['lost'])
print('Ground assignment includes straps. Do not infer chip outputs or load energy from disconnected copper.')
if '--gate'in sys.argv and any(ground[p]['Assembly']=='bench'for p in index):sys.exit('REJECT: one break can remove a ground connection at a fitted device')
