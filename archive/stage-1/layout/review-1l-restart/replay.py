from pathlib import Path
import sys,itertools,csv,collections,json,hashlib
assert __debug__
root=Path(__file__).resolve().parent.parent
k,l=(root/('stage-1-'+s)for s in 'kl')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for d,pin in [(k,'5b77cf4a8817d01c5827bc0065bd78e5b431c8b929016bef23829ab6b08914dc'),(l,'e9b2c7461a74bb3cfa7bbb0cf9eeafc8a91509dabf4be9ef7278d4c08a4bb23f')]:
 assert digest(d/'SHA256SUMS')==pin
 import subprocess
 subprocess.run(['sha256sum','-c','--strict','--quiet','SHA256SUMS'],cwd=d,check=True)
assert digest(k/'timed.py')==digest(l/'timed.py')
assert digest(l/'control/board-1h.json')=='433047c2acca86f1e40e0e580cb46a92f13526783dd02612acfcf6dba989faf4'
sys.path.insert(0,str(l))
from timed import Device,decode
start=[('R',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000),('A',1000)]
end=[('A',1000),('AD',1000)]
rows=[]
for letter,src in zip('hkl',[l/'control/board-1h.json',k/'board.json',l/'board.json']):
 p=decode(src)[0];print(letter,hashlib.sha256(src.read_bytes()).hexdigest(),p['U27'][1],p['U28'][1],p['U31'][3],p['U31'][6])
 for da,db in itertools.product([12000,20000,28000],repeat=2):
  for mask in ('0000','0011','1100','1111'):
   for dur in sorted(set([6000,max(da,db)-1,max(da,db),max(da,db)+1,40000])):
    for a,b in itertools.product([None,1],repeat=2):
     d=Device(src,(da,db));z=[d.drive(*e)for e in start];assert z[5:]==['11','00']
     d.force={p['U31'][i]:f for i,f in [(3,a),(6,b)]if f is not None}
     z.append(d.drive('A',dur,mask));z.extend([d.drive(*e)for e in end]);assert d.v['BOTH_DRAW']==d.v['BOTH_OK']==1;rows.append((letter,da,db,mask,dur,''.join('1'if f else '-'for f in (a,b)),' '.join(z[5:]),z[-1]))
 for dur in [6000,40000]:print('0011',dur,[(r[5],r[-2])for r in rows if r[:5]==(letter,12000,12000,'0011',dur)])
with open(sys.argv[1],'x',newline='')as f:
 w=csv.writer(f);w.writerow(['stage','a_us','b_us','mask','us','U31_3_6_high','trace','next']);w.writerows(rows)
print(len(rows));assert [r[1:]for r in rows if r[0]=='k']==[r[1:]for r in rows if r[0]=='l']