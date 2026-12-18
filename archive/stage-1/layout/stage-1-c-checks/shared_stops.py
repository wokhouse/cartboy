"""Reproduce specific shared-stop failures without altering the frozen 1c board.
Exit 1 for failed stop requirements. No simulated fabrication or energy claims.
"""
import csv, sys, hashlib, runpy
from pathlib import Path
from copy import deepcopy
base=Path(sys.argv[1]).resolve()
for name,digest in [('board.json','c97db1e603be8399e276f70d33a7ac897a0b868e29c559528dcfa9b2eb62003f'),('logic.py','567a20fe4a2f9f31dd383eff51178b19e36ece3fd2845a019210f7654934fbd9')]:
    if hashlib.sha256((base/name).read_bytes()).hexdigest()!=digest:raise ValueError(name+' drift')
logic=runpy.run_path(str(base/'logic.py'));pins=logic['pins'](base/'board.json')
# Force exactly one output high at all digital fanouts. Preserve other gates in its package.
# The input becoming unsafe is a demand, not an additional device fault.
gates=['U13','U14','U19','U20'];inputs=[1,2,4,5,9,10,12,13]
rows=[]
for part,net,demands,expected in [('U20','ACCESS',[('plug sense','U'),('external reset','R')],{'U19.9','U20.9','U20.12'}),('U19','TEMP_OK',[('hot','H'),('cold','C')],{'U19.4','U13.5','U14.5'})]:
    if pins[part][3]!=net:raise ValueError(part)
    receivers={(r,k) for r in gates for k in inputs if pins[r][k]==net}
    if {f'{r}.{k}' for r,k in receivers}!=expected:raise ValueError(receivers)
    for name,token in demands:
        history='AK A AD AD'+token+' AD'
        for faulty in (False,True):
            p=deepcopy(pins)
            if faulty:
                for r,k in receivers:p[r][k]='V33'
            samples=logic['replay'](p,history)
            drives=['%d%d'%(q[4],q[5]) for q in samples]
            if drives[:3]!=['00','00','11']:raise ValueError('positive control not reachable')
            status='PASS' if drives[3:]==['00','00'] else 'FAIL'
            if not faulty and status!='PASS':raise ValueError('healthy control failed')
            rows.append([name,part+'.3 high' if faulty else 'healthy',history,' '.join(drives),status])
w=csv.writer(sys.stdout,lineterminator='\n');w.writerow(['demand','fault','tokens','STOP_A/STOP_B by sample','stop and stay off']);w.writerows(rows)
sys.exit(int(any(row[-1]=='FAIL' for row in rows)))
