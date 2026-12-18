"""Check every single fixed inverter package against actual ARM receiver lows.
Settled truth tables at real timer inputs, then exact two-interval counterexamples.
"""
from renewal import old,first
from timed import Device,decode,D
import itertools,csv,collections,hashlib
assert __debug__
current=D/'board.json';assert hashlib.sha256(current.read_bytes()).hexdigest()=='142199574d3f64b73886395f7bb1a597aa68ba33c8a265bb8f137e11308269dc'
# No active request, raw ARM source and safety vetoes allowed to vary. For each
# healthy input we resolve the raw input, not a fictitious post-inverter signal.
rows=[];hist=[]
for source,rev in [(old,'1n'),(current,'1s')]:
    p=decode(source)[0]
    assert (p['U20'][13],p['U23'][13])==(('ARM','ARM')if rev=='1n' else ('ARM_A','ARM_B'))
    assert (p['U32'][1],p['U33'][1])==(('ARM','ARM') if rev=='1n' else ('RUN_B','RUN_A'))
    for chip,levels,raw in itertools.product(('U32','U33'),itertools.product('-01',repeat=2),('00','01','10','11')):
        fault={p[chip][i]:int(c)for i,c in zip((4,6),levels)if c!='-'}
        if rev=='1n':masks=[raw+'11']
        else:masks=[raw]
        for mask,token in itertools.product(masks,('','D','R','U','H','C','F','B')):
            dev=Device(source);dev.drive('R',1);dev.drive(token,0,mask,force=fault)
            wait=''.join(str(dev.v[p[r][3]])for r in ['U34','U35'])
            # Independent polarity check: raw bits mark LOW, so a healthy input
            # produces the same bit on the corresponding inverter output.
            a,b=raw
            if token in ('D','R','U','H','C'):want='00'
            else:
                pins=[a,b]+(['1','1'] if rev=='1n'else [b,a])
                for n,value in enumerate(levels):
                    if value!='-':pins[2*n+(chip=='U33')]=value
                want='11' if all(x=='1'for x in pins)else '00'
            assert wait==want,(rev,chip,mask,levels,token,wait,want)
            rows.append([rev,chip,''.join(levels),mask,token or '-',wait])
            if rev=='1s' and raw!='11':assert wait=='00'
        if rev=='1n':continue
        # Follow the same stuck outputs through one direct transition or gap.
        for second,gap,req in itertools.product(('00','01','10','11'),(0,1,1000),('held','absent','new')):
            d=Device(current,(12000,28000));k='K' if req=='held'else ''
            assert [d.drive(t+(k if j>3 else ''),u)for j,(t,u) in enumerate(first)]==['00']*5+['11','00']
            d.trace.clear();d.force=fault
            d.drive('A'+k,15000,raw)
            if gap:d.drive('A'+k,gap)
            d.drive('A'+k,15000,second);d.drive('A'+k,1000)
            if req=='new':d.drive('AK',1000);d.drive('A',1000)
            out=d.drive('AD'+k,1000);assert not any(q[1]!='00'for q in d.trace[:-1])
            allowed=raw==second=='11' and gap==0 and req=='new'
            assert out==('11' if allowed and '0'not in levels else '00')
            hist.append([chip,''.join(levels),raw,second,gap,req,int(allowed),out])
for name,header,rs in [('raw-mr','rev ic pins4/6 low-mask event WAIT_AB',rows),('raw-history','ic pins4/6 first second gap_us rearm correct_interval_and_grant next',hist)]:
    with (D/'review'/(name+'.csv')).open('w',newline='')as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(rs)
    print(name,len(rs),collections.Counter((s[0],s[-1])for s in rs))
print('ineligible',collections.Counter(r[-1]for r in hist if not r[-2]),'eligible',collections.Counter(r[-1]for r in hist if r[-2]))