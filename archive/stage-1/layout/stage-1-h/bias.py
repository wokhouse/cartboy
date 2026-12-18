"""Conditional pull-down screen, not a guaranteed input voltage or loading limit."""
from pathlib import Path
import json,csv,sys
D=Path(__file__).resolve().parent
parts=json.loads((D/'board.json').read_bytes())['parts']
prior=json.loads((D/'control/board-1g.json').read_bytes())['parts']
# Positive 2 uA controller leakage when high-Z, 1 uA per HCS input, 5 uA per LVC input.
# Different maker test points, for sensitivity only. Never treat as guaranteed at 3.3 V.
checks=[('ARM','R30',6),('REARM','R31',4),('RAW','R9',10),('CABLE_FREE','R44',2)]
expected={'ARM':'U1.16 U20.13 U23.13 U27.1 U28.1 TP18.1 R30.1','REARM':'U1.15 U10.11 U11.11 R31.1 TP17.1','RAW':'U5.2 R9.1 U12.1 U21.1 TP10.1','CABLE_FREE':'R44.1 U20.2 U23.2 TP24.1'}
rows=[];reject=[]
for tag,p in [('1g',prior),('1h',parts)]:
    for net,r,ua in checks:
        nodes={ref+'.'+pin for ref,item in p.items()for pin,z in item['pins'].items()if z==net}
        assert nodes==set(expected[net].split()),(net,nodes)
        assert p[r]['pins']=={'1':net,'2':'GND'} and not p[r]['hold']
        code=p[r]['code'];mpn,ohms={'C25803':('0603WAF1003T5E',100000),'C25804':('0603WAF1002T5E',10000)}[code]
        assert p[r]['mpn']==mpn
        v=ua*ohms*1.01/1e6;high=3.3/(.99*ohms)*1e6
        rows.append([tag,net,r,code,ohms,ua,round(v,6),round(high,3)])
        # Internal screening goal, not a vendor requirement. No credit for weak pull-ups.
        if tag=='1h' and not(v<.15 and high<400):reject.append((r,net,v,high))
if reject:sys.exit('REJECT bias sensitivity: '+str(reject))
with (D/'review/bias.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow(['revision','net','ref','code','ohms','assumed uA','model V at +1%','3.3 V high load uA at -1%']);w.writerows(rows)
print('bias screen',rows[4:],'exclude internal pulls, fixture and sensor drive; no qualification')
