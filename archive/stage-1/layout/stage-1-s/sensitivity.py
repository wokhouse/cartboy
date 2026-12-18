"""Bounds that can be computed from the pinned sheets. Illustrations are not limits at 3.3 V."""
import json,hashlib,csv,math
from pathlib import Path
D=Path(__file__).resolve().parent
b=json.loads((D/'board.json').read_bytes());p=b['parts']
assert not __import__('sys').flags.optimize
for r in ['R57','R58']:assert p[r]['mpn']=='0603WAF1003T5E'
for r in ['R59','R60']:assert p[r]['mpn']=='0603WAF1872T5E'
for r in ['U34','U35']:assert p[r]['mpn']=='TPS3808G33DBVR' and p[r]['pins']['4']==''
for r in ['U32','U33']:assert p[r]['mpn']=='SN74LVC2G14DCKR'
assert p['R30']['mpn']=='0603WAF1002T5E'
assert p['R61']['mpn']==p['R30']['mpn']
for net,contacts in [('ARM_A',{'U1.16','U20.13','R61.1','TP31.1'}),('ARM_B',{'U1.27','U23.13','R30.1','TP18.1'})]:
    assert {r+'.'+k for r,t in p.items()for k,v in t['pins'].items() if v==net}==contacts
# TPS3808 SBVS050N 4-1, 5-1, 6.5/6.6: threshold +1.5%, then +2.5% hysteresis.
print('conditional only; no bench guarantee')
print('SENSE worst rising V; nominal 3.3 V headroom V',3.07*1.015*1.025,3.3-3.07*1.015*1.025)
print('RESET pull range ohm',100000*.99,100000*1.01,'floor margin ohm',100000*.99-10000)
print('MR open-driver example using 70k internal and high R59: V, 0.3VDD margin V',3.3*18887/(70000+18887),.3*3.3-3.3*18887/(70000+18887))
print('required MR output at high nominal mA, ignoring internal pull',3300/(18700*.99),'exceeds 0.020 mA high-test condition')
print('per ARM: assumed leakage uA; V at 10k+1%',2+1,(2+1)*10100e-6)
print('pulldown at 3.3V each max mA assuming 1% resistors',3300/9900)
print('MR to RESET assert typical ns only 150; cancellation pulse typical us only 0.001; CT open release 12000/20000/28000 us at table load')
# Rounding only for report, never used as a gate. HCS data use 6 V input leakage and an illustrative receiver threshold.
for cl in (10,50,100):
    for load in (0,2.3,7.3):
        r=101000;v=3.3-r*load*1e-6;target=.7*3.3
        print('DONE assumed pF, sink uA, final V, time from 0 to assumed 0.7 rail us',cl,load,round(v,6),round(-r*cl*1e-6*math.log(1-target/v),4)if v>target else 'unreachable')