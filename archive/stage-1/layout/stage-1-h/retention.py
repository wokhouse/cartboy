from pathlib import Path
import csv,sys,hashlib
D=Path(__file__).resolve().parent
old=D/'control/veto-1e.csv'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='8c30a1053a07cb50bc107a22a9477f23c3428bfbd83d74f7899f95538e509077'
def load(p):
    with p.open()as f:
        x=list(csv.reader(f))[1:]; data={tuple(q[:4]):q[4].split() for q in x}
        assert len(x)==len(data) and all(len(t)==8 for t in data.values());return data
base=load(old); rows=load(D/'review/veto.csv');assert len(base)==987 and base.keys()<=rows.keys()
reg=[]
for i in (4,5,6,7):
    worse=[k for k in base for chan in (0,1) if rows[k][i][chan]=='1' and base[k][i][chan]=='0']
    print('sample',i,'new assertions',len(worse),'example',worse[:1]);reg+=worse
last=D/'control/veto-1f.csv'
assert hashlib.sha256(last.read_bytes()).hexdigest()=='bcf21e2cbafe6f6a4e047ecc36e541941a39fe756f988810d3af0d44f32d3b23'
prev=load(last);assert len(prev)==1267 and prev.keys()<=rows.keys() and len(rows)==1309 and all(k[1]=='U31' for k in rows.keys()-prev.keys())
for i in (4,5,6,7):
    added=[(k,channel) for k in prev for channel in (0,1) if rows[k][i][channel]=='1' and prev[k][i][channel]=='0']
    print('1f sample',i,'new assertions',len(added));reg+=added
if reg:sys.exit('REJECT: new one-sided assertion in an inherited stop test')