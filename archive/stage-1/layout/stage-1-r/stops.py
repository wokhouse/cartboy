"""Same run veto patterns as 1h plus the new gates. Time-qualified startup in every case."""
from timed import *
import collections,itertools,csv,re
B=D/'board.json';H=D/'control/board-1h.json'
def rows(f):
    with (D/'control'/f).open() as fh:return list(csv.DictReader(fh))
def save(name,h,table):
    with (D/'review'/(name+'.csv')).open('w',newline='')as f:
        w=csv.writer(f);w.writerow(h);w.writerows(table)
for f,sha in [('veto-1h.csv','61d4c35b280a86c6b1338f4cc03821f1a1bff597f89216634d944c288f02ee08'),('compound-1h.csv','9259c3999064242967694f50add723785337e26be94943c8dfcd1d600eda2496'),('logic-1h.csv','0defb97e38c5c3f3c593c709c470c40e05882fda84c35567fb3b9be4a8114491')]:assert hashlib.sha256((D/'control'/f).read_bytes()).hexdigest()==sha
prior={tuple(r.values())[:4]:r['commands AB'] for r in rows('veto-1h.csv')};assert len(prior)==1309
comp={tuple(r.values())[:3]:r['1h'] for r in rows('compound-1h.csv')};assert len(comp)==1092
parts=json.loads(B.read_bytes())['parts'];labels=decode(B)[-1];cases=[('healthy','-','-',{})]
for ref,t in parts.items():
    if t['mpn']!='SN74HCS08DYYR':continue
    pins=(3,6,8,11)
    for i in pins:
        z=t['pins'][str(i)]
        if z:cases.append(('high',ref,str(i),{z:1}))
    for values in itertools.product((0,1),repeat=4):
        nets=dict(zip([t['pins'][str(i)]for i in pins],values))
        if any(not t['pins'][str(i)]and v for i,v in zip(pins,values)):continue
        nets.pop('',None);cases.append(('package',ref,''.join(map(str,values)),nets))
# Never suppress the other shutdown line by comparing only the conjunction.
stop=[];combos=[];held=[];seen=set();seen2=set()
def worse(a,b):return any(z=='1' and y=='0' for z,y in zip(a,b,strict=True))
def exercise(demand,mode,hi,mask,hold=False):
    dev=Device(B,force=hi if mode=='high' else {})
    dev.drive('R',1000);dev.drive('-',40000)
    out=[];ready=[];skip=tuple(k for k,v in zip(('U10.13','U11.13'),mask)if v=='0')
    for j,s in enumerate(['A','AK','A','AD','AD','AD','A','AD']):
        faults=dict(hi)if (mode=='package' and (j==4 or hold and j>=4)) or (mode=='late high' and j>=4)else {}
        if j==4:faults[demand]=0
        out.append(dev.drive(s,1000,force=faults,skip=skip));ready.append('%d%d'%(dev.v['READY_A'],dev.v['READY_B']))
    return out,ready
for mode,r,k,hi in cases:
    for low in ('CABLE_FREE','RESET_N','HOT_OK','COLD_OK','ARM','OK','OK_B'):
        out,ready=exercise(low,mode,hi,'11');key=(mode,r,k,low)
        if mode=='high' and (r in ('U36','U37') or (r in ('U20','U23') and k=='11')):
            assert '11' not in out[:3]+out[4:],(key,out)
            if k=='8':assert out[3]==('01' if r=='U36' else '10')
            blocked=r in ('U20','U23')
            if blocked:assert out==['00']*8,(key,out)
            mode2='late high';out,ready=exercise(low,mode2,hi,'11');key=(mode2,r,k,low)
            if blocked:key=('high',r,k,low) # compare late-onset against original high; pre-existing fault prevented startup
        else:mode2=mode
        assert out[3]=='11' and '11' not in out[:3] and '11' not in out[4:],(key,out)
        text=' '.join(out)
        if key in prior:
            seen.add(key);assert not worse(text,prior[key]),(key,text,prior[key])
        stop.append([*key,text,' '.join(ready),'ONE' if '1'in text.split(' ',4)[4] else 'OFF'])
        if mode=='package':
            t,_=exercise(low,mode,hi,'11',True);assert '11' not in t[4:],(key,t);held.append([r,k,low,' '.join(t[4:])])
        else:
            for passing in ('00','01','10','11'):
                t,_=exercise(low,mode2,hi,passing);assert t[3]=='11' and '11' not in t[4:],(key,passing,t)
                label=('-'if r=='-'else r+'.'+k,low,passing);s=' '.join(t[4:])
                if label in comp:
                    seen2.add(label);assert not worse(s,comp[label]),(label,s,comp[label])
                combos.append([*label,comp.get(label,'-'),s])
assert seen==prior.keys() and seen2==comp.keys()
save('veto',list(rows('veto-1h.csv')[0]),stop);save('held',['package','vector','stop','AB after stop'],held);save('compound',['output high','low signal','clear propagated AB','1h','1r'],combos)
print('veto',len(stop),collections.Counter(x[-1] for x in stop),'package held',len(held),'one',sum('1'in x[-1]for x in held),'compound',len(combos),'one',sum('1'in x[-1]for x in combos),'zero new assertions across',len(seen),len(seen2))
# Timeout input is applied only to the asserted time channels, at a marked sample, not derived in microseconds.
results=[]
for case in rows('logic-1h.csv'):
    name=case['test'];dev=Device(B);dev.drive('R',1000);dev.drive('-',40000);out=[];last=[0,0]
    for s in case['samples'].split():
        override={}
        if 'X'in s:
            r,idx=name.split()[0].split('.');high=int('stuck 1' in name or ('denies request'in name and idx=='6'));override[labels[r+'.'+idx]]=high
        if '!'in s:
            for j,tm in enumerate(['U9','U22']):
                p=dev.p[tm];active=not override.get(p[3],int('D'not in s))
                if active and last[j] and ('skipped '+tm not in name):override[p[1]]=0
        out.append(dev.drive(s,40000 if s=='-'else 1000,force=override));last=[not dev.v[dev.p[r][3]] for r in ('U9','U22')]
    expected=' '.join(a+b for a,b in zip(case['A'],case['B']));actual=' '.join(out)
    assert actual==expected,(name,actual,expected);results.append([name,case['samples'],expected,actual])
save('histories',['scenario','samples','1h','1r'],results);print('matched normal/trigger/timer histories',len(results))