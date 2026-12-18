"""Passive path continuity only. The MCU output is undriven, and no internal pull gets credit."""
from pathlib import Path
import csv,json,sys,collections,itertools
D=Path(__file__).resolve().parent;R=D/'review';assert __debug__
def rows(name):
    with (R/name).open()as f:return list(csv.DictReader(f))
terms={r['Ref']+'.'+r['Pin']:r for r in rows('terminals.csv')}
parts=json.loads((D/'board.json').read_bytes())['parts']
assert len(terms)==json.loads((R/'copper.json').read_bytes())['terminals']==781
opened=rows('arm-opens.csv');cuts=rows('ground-cuts.csv');out=[]
for signal,pull,device,source,probe in [('ARM_A','R61','U20','U1.16','TP31.1'),('ARM_B','R30','U23','U1.27','TP18.1')]:
    sig=pull+'.1';ret=pull+'.2';rx=device+'.13';ref=device+'.7'
    assert {k for k,t in terms.items()if t['Net']==signal}=={source,sig,rx,probe}
    assert all(terms[k]['Assembly']=='bench'for k in [sig,ret,rx,source,ref,'U1.7'])
    assert all(terms[k]['Net']=='GND'for k in [ref,ret,'U1.7'])
    assert parts[pull]['mpn']=='0603WAF1002T5E' and parts[device]['mpn']=='SN74HCS08DYYR'
    assert all(ret not in r['lost'].split()for r in cuts)
    nominal,=[r for r in opened if r['signal']==signal and r['removal']=='intact']
    assert set(nominal['partition'].split())=={source,sig,rx,probe}
    # Keep component terminals and copper pads distinct. Opening a joint removes just that edge.
    pins=[source,rx,sig,ret,ref,'U1.7'];links=[('pin:'+k,'pad:'+k,k)for k in pins]
    links+=[('pad:'+k,'cu:'+terms[k]['Net'],None)for k in pins]
    links+=[('pin:'+sig,'pin:'+ret,pull)]
    for missing in ['intact',*pins,pull]:
        def path(a,b):
            seen={a}
            for _ in range(len(links)):
                for i,j,tag in links:
                    if tag!=missing and (i in seen or j in seen):seen.update((i,j))
            return int(b in seen)
        results=[path('pin:'+rx,'cu:GND'),path('pad:'+rx,'cu:GND'),path('pin:'+ref,'cu:GND'),path('pin:U1.7','cu:GND')]
        assert results==[int(missing not in (rx,sig,ret,pull)),int(missing not in (sig,ret,pull)),int(missing!=ref),int(missing!='U1.7')]
        out.append([signal,missing,*results])
with (R/'contacts.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow('signal open input_to_ground pad_to_ground receiver_ground controller_ground'.split());w.writerows(out)
print('undriven source, no internal bias; external path missing',[(r[0],r[1])for r in out if not r[2]])
print('pad retains its pull while input loses it',[(r[0],r[1]) for r in out if not r[2] and r[3]])
print('no voltage, current, or restart inferred')
if '--gate' in sys.argv and any(not all(t[2:])for t in out):sys.exit('REJECT: a joint or resistor open can remove the external default or reference')
