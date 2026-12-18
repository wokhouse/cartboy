"""Pair the original demand tests with their 1d equivalents and expose residual failures."""
import hashlib,sys,csv,subprocess,itertools
from pathlib import Path
from logic import pins,replay
D=Path(__file__).resolve().parent
B=D/'board.json'
prior=Path(sys.argv[1]) if len(sys.argv)>1 else D/'control/board-1c.json'
assert hashlib.sha256(prior.read_bytes()).hexdigest()=='c97db1e603be8399e276f70d33a7ac897a0b868e29c559528dcfa9b2eb62003f'
assert hashlib.sha256(B.read_bytes()).hexdigest()=='8776d96f15755134b103802ca3233c387ae2e2ba36cd5b2b2ce07176c77936b8'

def check(cmd,path,expected,need):
    res=subprocess.run([sys.executable,'-B',str(D/cmd),str(path)],capture_output=True,text=True)
    assert res.returncode==expected and all(m in res.stdout+res.stderr for m in need),(cmd,res.stdout,res.stderr)
    return res.stdout
check('veto.py',prior,1,['REJECT healthy - - ARM','original fault high U19 3 HOT_OK','original fault high U20 3 CABLE_FREE'])
check('logic.py',prior,1,['FAIL arm loss needs rearm even after release','FAIL arm absent at rearm'])
check('pincheck.py',prior,1,['REJECT:','A front-end independence','B front-end independence'])
rows=[];faults=[('U20',3,'U'),('U20',3,'R'),('U19',3,'H'),('U19',3,'C')]
# Repeat the old tester using the 1d switch model and every AND-input receiver.
for rev,path in [('1c',prior),('1d',B)]:
    for ref,pin,demand in faults+[('U20',6,'H'),('U20',6,'C'),('U23',3,'U'),('U23',3,'R'),('U23',6,'H'),('U23',6,'C')]:
        if rev=='1c' and (ref,pin,demand) not in faults:continue
        for force in [False,True]:
            p=pins(path);z=p[ref][pin];changed=[]
            if force:
                for r in ('U13','U14','U19','U20','U23','U24'):
                    if r not in p:continue
                    for i in (1,2,4,5,9,10,12,13):
                        if p[r][i]==z:p[r][i]='V33';changed.append(f'{r}.{i}')
                assert changed
            signals=replay(p,'AK A AD AD'+demand+' AD A AD A AK A AD')
            commands=[str(a)+str(b)for tok,timer,ready1,ready2,a,b,y in signals]
            target=['00','00','11']+(['11','11','00','11'] if rev=='1c' and force else ['00']*4)+['00','00','00','11']
            assert commands==target,(rev,z,commands)
            rows.append([rev,f'{ref}.{pin}',z,demand,'high' if force else 'normal',' '.join(changed),' '.join(commands)])
with (D/'review/before-after.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow(['board','pin','source','stop token','condition','forced receivers','commands AB']);w.writerows(rows)
# Bound the charge result independently of a low heater command. This observes logic,
# not the charger, CE voltage, USB permission, thermistor, or the omitted Q2.
p=pins(B);charge=[]
assert p['R37'][1]==p['U19'][11]=='ALLOW_CHG' and p['Q2'][1]==p['R37'][2]
for h,c,r,q in itertools.product([0,1],repeat=4):
    for stuck in (False,True):
        s={'HOT_OK':h,'COLD_OK':c,'RESET_N':r,'CHG_REQ':q}
        for a,b,y in [(1,2,3),(4,5,6),(12,13,11)]:
            s[p['U19'][y]]=1 if stuck and y==3 else s[p['U19'][a]]&s[p['U19'][b]]
        out=s['ALLOW_CHG'];unsafe=out and not (h and c)
        if not stuck:assert out==(h&c&r&q)
        charge.append([h,c,r,q,int(stuck),out,'HOLD' if unsafe else '-'])
with (D/'review/charge-control.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['HOT_OK','COLD_OK','RESET_N','CHG_REQ','U19.3 stuck high','ALLOW_CHG','unsafe thermal permission']);w.writerows(charge)
assert sum(row[-1]=='HOLD' for row in charge)==3
print('pass for expected controls only:',len(rows),'paired and local checks;',len(charge),'charge states; HOLD: thermal permission fails with stuck U19.3')