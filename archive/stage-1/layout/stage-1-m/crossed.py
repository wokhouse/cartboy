"""Crossed guards: actual output pins, all ARM receiver masks, full and interrupted intervals.
A high recovered arm is not a fresh grant. The final two cases also test other grant histories.
"""
from timed import D,Device,decode,itertools,hashlib
import collections,csv
assert __debug__
src=[D/'control/board-1k.json',D/'board.json']
assert [hashlib.sha256(p.read_bytes()).hexdigest()for p in src]==['db3f24da53e3c1b0bf9ac39162563c6b46b19eb301745843553d4d21baeecade','eef65944588efb0b32bfc4090f3aea4e6c6277dd88a78ece424637a8a5ff5490']
start=[('R',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000),('A',1000)]
def test(b):
    pins=decode(b)[0];pairs={'normal':(), 'both QUAL high':('QUAL_A','QUAL_B')}
    for r in ['U31','U39']:
        if r in pins:
            for mask in ('00','01','10','11'):
                pairs[r+'='+mask]=(pins[r][3],pins[r][6])
    for pair,nets in pairs.items():
        values='11'if '='not in pair else pair[-2:]
        for low in map(''.join,itertools.product('01',repeat=4)):
            for t in (6000,12000,20000,28000,40000):
                for delays in [(12000,28000),(28000,12000),(20000,20000)]:
                    for when in ('idle','draw','released'):
                        for grant in ('absent','held','new'):
                            d=Device(b,delays);seen=[]
                            for i,(s,u) in enumerate(start):
                                if i=={'idle':4,'draw':5,'released':6}[when]:d.force=dict(zip(nets,map(int,values)))
                                seen.append(d.drive(s+('K'if grant=='held' and i>=4 else ''),u))
                            assert seen[:5]==['00']*5 and seen[6]=='00'
                            if when=='released':assert seen[5]=='11'
                            hold='K' if grant=='held' else ''
                            assert d.drive('A'+hold,t,low)=='00'
                            ready=''.join(str(d.v['READY_'+c])for c in 'AB')
                            assert d.drive('A'+hold,1000)=='00'
                            if grant=='new':assert d.drive('AK',1000)==d.drive('A',1000)=='00'
                            yield [b.stem,pair,low,t,*delays,when,grant,seen[5],ready,d.drive('AD'+hold,1000)]
rows=[r for b in src for r in test(b)]
for b in src:
    v=[r for r in rows if r[0]==b.stem]
    for gr in ['absent','held','new']:
        g=[r for r in v if r[7]==gr and r[8]=='11'];print(b.stem,gr,len(g),collections.Counter(r[-1] for r in g))
        bad=[r for r in g if r[-1]!='00' and gr!='new'];print('examples',bad[:1])
    print('observer only after new K',next(r for r in v if r[1:4]==['normal','0011',40000] and r[6:8]==['released','new']))
    print('total',len(v))
with (D/'review/crossed.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow(['board','force','mask','us','delay A','delay B','onset','rearm','first','ready after pulse','next']);w.writerows(rows)
