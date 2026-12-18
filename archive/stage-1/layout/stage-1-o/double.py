"""Two-interval mask sequences. All timing here is idealized, in microseconds."""
from timed import D,Device,itertools,hashlib
import csv,collections
assert __debug__
inputs=[('1m',D/'control/board-1m.json','eef65944588efb0b32bfc4090f3aea4e6c6277dd88a78ece424637a8a5ff5490'),('1o',D/'board.json','1e0fd2063c5195d0b62098ac52f185f1c4190b71af4a05e49b8eec1c5726ef51')]
for _,p,h in inputs:assert hashlib.sha256(p.read_bytes()).hexdigest()==h
start=[('R',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000),('A',1000)]
msk=['{:04b}'.format(i)for i in range(16)]
counts=collections.defaultdict(collections.Counter);seen=set();fails=[]
with (D/'review/double.csv').open('w',newline='')as f:
    writer=csv.writer(f);writer.writerow(['first','second','interval us','high gap us','A us','B us','new edge','one long complete low','1m','1o'])
    for a,b,duration,gap,delay,k in itertools.product(msk,msk,(6000,27999,40000),(0,1,1000),[(12000,28000),(28000,12000),(20000,20000)],(0,1)):
        continuous=2*duration if a==b=='1111' and not gap else (duration if '1111'in (a,b)else 0)
        eligible=continuous>=max(delay)
        outputs=[]
        for name,p,_ in inputs:
            d=Device(p,delay)
            assert [d.drive(*e)for e in start]==['00']*5+['11','00']
            assert d.drive('A',duration,a)=='00'
            if gap:assert d.drive('A',gap)=='00'
            assert d.drive('A',duration,b)=='00'
            assert d.drive('A',1000)=='00'
            if k:assert d.drive('AK',1000)==d.drive('A',1000)=='00'
            final=d.drive('AD',1000);outputs.append(final)
            counts[name,'ineligible' if not eligible else 'with edge' if k else 'no edge'][final]+=1
            if name=='1o' and (not k or not eligible)and final!='00':fails.append((a,b,duration,gap,*delay,k,final))
            if name=='1o' and eligible and k:assert final=='11'
        writer.writerow([a,b,duration,gap,*delay,k,int(eligible),*outputs]);seen.add((a,b,duration,gap,*delay,k))
print(len(seen),'distinct input histories per model')
for key in sorted(counts):print(key,dict(counts[key]))
print('invalid 1o starts',len(fails),fails[:3]);assert not fails
assert counts['1m','ineligible']['11']>0 and counts['1o','with edge']['11']>0