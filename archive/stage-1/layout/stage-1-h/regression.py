"""Pair the original demand tests with their 1h load paths."""
import hashlib,sys,csv,subprocess,itertools
from pathlib import Path
from logic import pins,replay
D=Path(__file__).resolve().parent
B=D/'board.json'
prior=Path(sys.argv[1]) if len(sys.argv)>1 else D/'control/board-1c.json'
assert hashlib.sha256(prior.read_bytes()).hexdigest()=='c97db1e603be8399e276f70d33a7ac897a0b868e29c559528dcfa9b2eb62003f'
assert hashlib.sha256(B.read_bytes()).hexdigest()=='433047c2acca86f1e40e0e580cb46a92f13526783dd02612acfcf6dba989faf4'

def check(cmd,path,expected,need):
    res=subprocess.run([sys.executable,'-B',str(D/cmd),str(path)],capture_output=True,text=True)
    assert res.returncode==expected and all(m in res.stdout+res.stderr for m in need),(cmd,res.stdout,res.stderr)
    return res.stdout
check('veto.py',prior,1,['REJECT healthy - - ARM','original fault high U19 3 HOT_OK','original fault high U20 3 CABLE_FREE'])
check('logic.py',prior,1,['FAIL arm loss needs rearm even after release','FAIL arm absent at rearm'])
check('pincheck.py',prior,1,['REJECT:','A front-end independence','B front-end independence'])
old=D/'control/board-1e.json'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='094adf6418409abd013fa8ab09cb02f457b7b69eae20d253cab4ba89c2bbf4bb'
check('logic.py',old,1,['FAIL one use per grant AK A AD A AD 00100 00101','FAIL held high rearm','FAIL repeating draw pulses'])
check('pincheck.py',old,1,['REJECT:','A independent release memory','B independent release memory'])
fboard=D/'control/board-1f.json'
assert hashlib.sha256(fboard.read_bytes()).hexdigest()=='9c2bcfed0a25008bc4f94fff22ba7a0dabe59ada1ac20f4007fdd82ae57fd00f'
check('logic.py',fboard,1,['FAIL busy then idle rearm','FAIL release before grant locks out'])
check('pincheck.py',fboard,1,['REJECT:','A independent release memory','B independent release memory','ARM clear fanout'])
check('disarm.py',fboard,1,['REJECT extra or absent commands: busy then idle','stop during draw U','timeout'])
gboard=D/'control/board-1g.json'
assert hashlib.sha256(gboard.read_bytes()).hexdigest()=='75dbc239df4da26152aa56ef6d94debc2ff33e40b905dbc884561784661f803a'
check('pincheck.py',gboard,1,['REJECT:','A second release veto','B second release veto','R9 10k bench bias','R30 10k bench bias'])
check('pulse.py',gboard,1,['REJECT stale permission at receiver mask',"0, 0, 1, 1, '11', '11', '11', '11'"])
bad=D/'control/board-1h-rejected.json'
check('compound.py',bad,1,['REJECT compounded veto regression 40',"'U29.6', 'ARM'",'10 10 00 00'])
rows=[];faults=[('U20',3,'U'),('U20',3,'R'),('U19',3,'H'),('U19',3,'C')]
# Repeat the old tester using the 1h switch model and every AND-input receiver.
for rev,path in [('1c',prior),('1h',B)]:
    for ref,pin,demand in faults+[('U20',6,'H'),('U20',6,'C'),('U23',3,'U'),('U23',3,'R'),('U23',6,'H'),('U23',6,'C')]:
        if rev=='1c' and (ref,pin,demand) not in faults:continue
        for force in [False,True]:
            p=pins(path);z=p[ref][pin];changed=[]
            if force:
                for r in ('U13','U14','U19','U20','U23','U24','U25','U29','U30','U31'):
                    if r not in p:continue
                    for i in (1,2,4,5,9,10,12,13):
                        if p[r][i]==z:p[r][i]='V33';changed.append(f'{r}.{i}')
                assert changed
            signals=replay(p,'AK A AD AD'+demand+' AD A AD A AK A AD')
            commands=[str(a)+str(b)for tok,timer,ready1,ready2,a,b,y in signals]
            target=['00','00','11']+(['11','11','00','11'] if rev=='1c' and force else ['00']*4)+['00','00','00','11']
            if rev=='1h':
                # Original history ends with K alone; that is no longer authorization.
                target[-1]='00'
                recovered=replay(p,'AK A AD AD'+demand+' AD A AD A - A AK A AD')
                assert [t[4:6] for t in recovered]==[(0,0)]*2+[(1,1)]+[(0,0)]*9+[(1,1)],(rev,z,recovered)
            assert commands==target,(rev,z,commands)
            rows.append([rev,f'{ref}.{pin}',z,demand,'high' if force else 'normal',' '.join(changed),' '.join(commands)])
with (D/'review/before-after.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow(['board','pin','source','stop token','condition','forced receivers','commands AB']);w.writerows(rows)
check('charge.py',D/'control/board-1d.json',1,['REJECT U19.3 high','CE_N still pulled low'])
print('load control comparisons',len(rows),'and prior charge rejection reproduced')