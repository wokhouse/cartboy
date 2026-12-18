from timed import Device,decode,D
import csv,collections,hashlib,itertools
B=D/'board.json';P=decode(B)[0];assert hashlib.sha256(B.read_bytes()).hexdigest()=='c5bfa2ea01ba504f2289d7fbf1a8e5471bc6bfef11c643edd54a2ce21f8fc9d9'
prime=[('R',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000),('A',1000)]
rows=[]
for ic,mask in [('U32','0101'),('U32','0111'),('U32','1101'),('U33','1010'),('U33','1011'),('U33','1110')]:
    pins=P[ic];other=P['U33' if ic=='U32'else 'U32']
    for data in ('--','1-','-1','11'):
        for held in ['absent','held','new']:
            for source in ['low','high']:
                dev=Device(B,(12000,28000));hold='K' if held=='held'else ''
                assert [dev.drive(s+(hold if j>3 else ''),t)for j,(s,t) in enumerate(prime)]==['00']*5+['11','00']
                dev.force={pins[k]:1 for k,v in zip((4,6),data)if v=='1'}
                low=dev.drive(('A'if source=='high'else '-')+hold,40000,mask)
                val=[''.join(str(dev.v[x+'_'+ab])for ab in 'AB') for x in ['RUN','NOT_ARM','NOT_RUN','WAIT','DONE','CREDIT','READY','GUARD','FRESH']]
                assert low==dev.drive('A'+hold,1000)=='00'
                if held=='new':assert dev.drive('AK',1000)==dev.drive('A',1000)=='00'
                last=dev.drive('AD'+hold,1000)
                rows.append([ic,mask,data,held,source,*val,last])
with (D/'review/partials.csv').open('w',newline='') as fp:
    w=csv.writer(fp);w.writerow('chip mask pins4/6 rearm source run not-arm not-run wait done credit ready guard fresh next'.split());w.writerows(rows)
assert len(rows)==144
assert all(r[-1]=='00'for r in rows if r[3]!='new')
for mask in sorted(set(r[1]for r in rows)):
    for s in ['low','high']:
        x={r[2]:r[-1]for r in rows if r[1]==mask and r[4]==s and r[3]=='new'}
        if s=='high':print(mask,x)
        assert x['--']=='00' and x['11']=='11'

for r in rows:
    chip,mask,data,held,source=r[:5]
    assert chip==('U32' if mask in ('0101','0111','1101')else 'U33')
    missing=[i for i,v in enumerate(mask)if v=='0']
    assert r[-1]==('11' if held=='new' and all(data[i//2]=='1'for i in missing)else '00')
if '--gate' in __import__('sys').argv and any(r[-1]=='11'and r[2].count('1')==1 for r in rows):__import__('sys').exit('REJECT: one false inverter output can mask a missing receiver alongside a fresh grant')