from pathlib import Path
import csv,json,math,subprocess,sys
p=Path(__file__).resolve().parent;s=p.parent/'prepcb-01';root=p.parents[2]
def rows(f):
 with f.open(newline='')as h:return list(csv.DictReader(h,strict=True))
bom=rows(s/'bom.csv');parts={x['Reference']:x['JLC'] for x in bom};assert parts['R12']=='C22795' and parts['R13']=='C23228'
assert {x['Reference'] for x in bom if x['Qty']=='?'}=={'X'+str(i) for i in range(1,8)}
assert sum(x['Qty']=='1' and x['JLC']=='?' for x in bom)==11
print('voltage reserve mV',1000*(4.2-4.1*1.005));peak=330000/(680*.99)
for k,lo,hi in [(130,450,498),(100,995,1100)]:print(k,'k at 5V: current setting headroom before SYS mA',lo-peak,'outside charger at 1.5A mA',1500-hi)
for t,bound,k in [(10,777.5,1),(45,145,-1)]:
 r=1e4*math.exp(3435*(1/(273.15+t)-1/298.15));margin=k*(r*(.0395*1.01 if k==1 else .0365*.99)-bound);assert margin<0;print('entry already failed; recovery margin mV',margin)
f=rows(s/'load.csv');print('maximum upper-corner dummy W',max(float(r['high_V'])**2/float(r['dummy_ohm']) for r in f));assert len(f)==36
for cmd in [['sha256sum','--quiet','-c',str(s/'sources.sha256')],[sys.executable,'-B',str(p.parent/'prepcb-02/permission.py')],[sys.executable,'-B','bom/architecture-02/check.py']]:subprocess.run(cmd,cwd=root,check=True)
