"""Read-only comparison to the stored external 1b board. Exit nonzero on any unexpected outcome."""
import json,hashlib,csv,sys,subprocess
from pathlib import Path
from logic import replay,pins
D=Path(__file__).resolve().parent
before=Path(sys.argv[1]);after=D/'board.json'
assert hashlib.sha256(before.read_bytes()).hexdigest()=='dae0d9e8ffd84dcd8f649f181bc7c4651497f9cee32b804070cfedaa050115d2'
controls=[('stuck U12.4 after arm','AK A AX AX! AX AX',('U12',4,1),None,'001111','000000'),
          ('lost U9 pulse','AK A AD AD! AD A AD A AK A AD',None,'U9','00111010001','00100000001'),
          ('healthy edge and release','AK A AD A',None,None,'0010','0010'),
          ('repeated common edges still accepted','AK A AD A AD',None,None,'00101','00101'),
          ('arm loss alone still retains ready','AK A AD D A AD',None,None,'001001','001001'),
          ('rearm held through plug clearance','AKU AK A AD',None,None,'0000','0000'),
          ('plug default throughout','AKU AU ADU ADU! AU',None,None,'00000','00000')]
results=[]
for i,f in enumerate([before,after]):
    p=pins(f)
    for test,seq,err,dead,b,c in controls:
        samples=replay(p,seq,err,dead);a1,b1,both=[''.join(str(q[j]) for q in samples) for j in [4,5,6]]
        assert both==(b,c)[i],(test,f,both)
        results.append((('1b','1c')[i],test,seq,a1,b1,both,' '.join(str(q[1])for q in samples)))
    for check in ['logic.py','pincheck.py']:
        z=subprocess.run([sys.executable,'-B',str(D/check),str(f)],text=True,capture_output=True)
        assert z.returncode==1-i,(f,z.stderr,z.stdout)
        if not i:
            for tag in (['FAIL U12.4 stuck 1 from idle','FAIL elapsed; skipped U9'] if check=='logic.py' else ['U2.16: mandatory GND tie','U2.17: mandatory GND tie','both clocks share']):
                assert tag in z.stdout+z.stderr,tag
with (D/'review/before-after.csv').open('w',newline='')as fp:
    w=csv.writer(fp);w.writerow(['revision','case','samples','A','B','both','timing']);w.writerows(results)
print('1b and 1c: 7 histories paired; old pin and logic rejections reproduced; current assertions passed')
