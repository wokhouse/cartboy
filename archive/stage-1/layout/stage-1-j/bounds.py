"""Scope-limited margins only. No worst-case charge-path approval."""
from pathlib import Path
import json,csv,hashlib,itertools
D=Path(__file__).resolve().parent
b=D/'board.json';assert hashlib.sha256(b.read_bytes()).hexdigest()=='3698e419ac41ba434d20bfcbf6630860dbbe69d5a275b1e46fceff469026601f'
p=json.loads(b.read_text())['parts']
assert all(p[r]['mpn']=='0603WAF1002T5E' for r in ['R8','R37','R51'])
assert all(p[r]['mpn']=='0603WAF2203T5E' for r in ['R38','R52'])
assert all(p[r]['mpn']=='AO3400A' for r in ['Q2','Q3'])
# Initial 1% tolerances only; not lifetime, environment, switching or a leakage guarantee.
rows=[]
for vcc in [3.0,3.3,3.6]:
    for rseries,rdown,ileak in itertools.product([9900,10100],[217800,222200],[-100e-9,100e-9]):
        i=(vcc+ileak*rdown)/(rseries+rdown)
        vlo=(vcc-.1-ileak*rseries)*rdown/(rseries+rdown)
        assert i<20e-6
        rows.append([vcc,rseries,rdown,ileak*1e9,i*1e6,vlo,vlo-2.5])
# SYS at this listed condition only. CE thresholds are quoted at a *different* pull-up voltage.
# Use 1.3 and .4 as test targets to bound future sweeps, not as qualified limits at SYS.
vsyslo,vsysmax=4.5*.98,4.5*1.02
max_off=(vsyslo-1.3)/10100
max_ron=9900*.4/(vsysmax-.4)
print('conditional calculations only; no physical or guaranteed system margin')
print('gate static demand max (uA), grounded-source min V, upper source allowance at 2.5 V (V):',max(r[4] for r in rows),min(r[5] for r in rows),min(r[6] for r in rows))
print('SYS indicated range (V), max leakage for test high (uA), max path R for test low (ohm):',vsyslo,vsysmax,max_off*1e6,max_ron)
print('10k failed gate-drain pull-down vs R8, nominal divider at 4.5 V:',4.5*10000/(10000+10000))
print('TMP390A2 die trips only (deg C), static tolerance interval:',(40-1.5,40+1.5),(10-1.5,10+1.5))
with (D/'review/charge-margins.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow(['VCC V','series ohm','down ohm','leak sensitivity nA','DC demand uA','low estimate gate V','source allowance V']);w.writerows(rows)
