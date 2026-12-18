"""Fresh-grant regression. Neither real RUN input may stay high through qualification."""
import csv, sys, itertools, collections, hashlib
from timed import D, Device, decode
assert __debug__
old = D/'control/board-1n.json'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='c5bfa2ea01ba504f2289d7fbf1a8e5471bc6bfef11c643edd54a2ce21f8fc9d9'
first=[('R',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000),('A',1000)]
def check(src):
    p=decode(src)[0]; out=[]
    for chip,high,raw,request,repair in itertools.product(('U32','U33'),('--','1-','-1','11'),('00','01','10','11'),('absent','held','new'),(False,True)):
        d=Device(src,(12000,28000)); k='K' if request=='held' else ''
        assert [d.drive(e+(k if i>3 else ''),t)for i,(e,t)in enumerate(first)]==['00']*5+['11','00']
        d.trace.clear()
        d.force={p[chip][pin]:1 for pin,f in zip((4,6),high) if f=='1'}
        # Drive every existing ARM receiver, leaving the two direct RUN gates independently overrideable.
        mask=raw+('11' if p['U32'][1]=='ARM' else '')
        assert d.drive('-'+k,40000,mask)=='00'
        during=[''.join(str(d.v[n+'_'+x])for x in 'AB')for n in 'RUN WAIT DONE CREDIT READY GUARD FRESH'.split()]
        if repair:d.force={}
        assert d.drive('A'+k,1000)=='00'
        if request=='new':assert d.drive('AK',1000)==d.drive('A',1000)=='00'
        last=d.drive('AD'+k,1000)
        assert all(t[1]=='00' for t in d.trace[:-1])
        if raw=='11':assert last==('11' if request=='new' else '00')
        out.append([chip,high,mask,request,int(repair),*during,last])
    return out
if __name__=='__main__':
    path=D/'board.json' if len(sys.argv)==1 else D/sys.argv[1]
    with (D/'review/renewal.csv').open('w',newline='')as fp:
        w=csv.writer(fp);w.writerow('rev package pins4/6 lowmask rearm repaired run wait done credit ready guard fresh next'.split())
        for rev,board in [('1n',old),('test',path)]:
            rows=check(board);w.writerows([[rev,*r] for r in rows]);assert len(rows)==192
            fails=[r for r in rows if r[2][:2]!='11' and r[-1]!='00']
            print(rev,len(fails),'unexpected commands',fails[:1])
            if rev=='1n':assert len(fails)==8 and ['U32','1-','0111','new',0] in [r[:5] for r in fails]
            elif fails: sys.exit('REJECT: a run input stayed high, yet the next draw was accepted')