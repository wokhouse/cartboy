"""Conditional sensitivity; no timing or guaranteed fault-current claims."""
from pathlib import Path
import json,hashlib,csv
D=Path(__file__).resolve().parent
assert hashlib.sha256((D/'board.json').read_bytes()).hexdigest()=='75dbc239df4da26152aa56ef6d94debc2ff33e40b905dbc884561784661f803a'
parts=json.loads((D/'board.json').read_bytes())['parts']
assert parts['R30']['mpn']=='0603WAF1003T5E' and parts['R30']['pins']=={'1':'ARM','2':'GND'}
assert parts['U1']['mpn']=='CH32X035G8R6' and parts['U1']['pins']['16']=='ARM'
for q in ('U27','U28'):assert parts[q]['mpn']=='SN74HCS74BQAR' and parts[q]['pins']['1']=='ARM'
for q in ('U20','U23'):assert parts[q]['mpn']=='SN74HCS08DYYR' and parts[q]['pins']['13']=='ARM'
# Deliberately extrapolates data at 6 V and input at a rail, NOT a limit for V33.
# No board, contamination or probe leakage in this sensitivity check.
max_r=100000*1.01
print('sensitivity only; valid low at 3.3 V NOT qualified')
for tag,hcs in [('1f',2),('1g',4)]:
    nominal_uA=hcs*1+2
    print(tag,'hypothetical leakage uA',nominal_uA,'volts at 101 kohm',round(nominal_uA*1e-6*max_r,4),'typical HCS input pF only',hcs*5)
# WCH PA5 high-Z assumed, not output-high drive or a pull-up. See electrical.md.
print('1g nominal high at 3.3 V across 99 kohm, uA excluding input current',round(3.3/99000*1e6,3))
print('ideal terminal at 0.3 V: allowable TOTAL positive current through 101 kohm, uA',round(.3/max_r*1e6,3))
assert parts['R9']['mpn']=='0603WAF1003T5E' and parts['R9']['pins']=={'1':'RAW','2':'GND'}
assert all(parts[q]['mpn']=='SN74LVC2G14DCKR' and parts[q]['pins']['1']=='RAW' for q in ('U12','U21'))
print('RAW nominal resistance, two 5 uA contributions V',round(2*5e-6*100000,4),'at +1 percent V',round(2*5e-6*max_r,4))
