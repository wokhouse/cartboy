import csv,json,math,itertools
from pathlib import Path
root=Path(__file__).resolve().parent
b=json.loads((root/'board.json').read_text()); parts=b['parts']; pads=b['pads']
bycode={row['jlc_code']:row['package']for row in csv.DictReader((root/'core-bom.csv').open())if row['jlc_code']}
bycode.update({'C22961':'0603','C20917':'SOT-23'})
models={'U1':(9.9,3.9),'U2':(3,3),'U3':(2,2.2),'U4':(2.5,2.5),'U5':(1.85,2.75),'U6':(1.5,1.5),'U7':(2.8,3),'U8':(2,2),'U9':(1.5,1),'U10':(3,2.5),'U11':(3,2.5),'U12':(1.3,2.2),'U15':(2.9,1.6),'U16':(1.6,1.2),'U17':(1.6,2.9),'U18':(1.6,1.2),'J1':(8.94,7.35),'J2':(12.65,5.5),'D1':(1,.6),'RN1':(3.2,1.6),'RN2':(3.2,1.6),'Q1':(1.3,2.9),'Q2':(1.6,2.9),'Q3':(1.6,2.9),'U26':(1.6,1.2),'L1':(7,6.6),'L2':(2,1.6),'SW1':(5.1,5.1),'LED1':(1.6,1.6)}
for r in ['U13','U14','U19','U20','U23','U24','U25','U29','U30','U31','U39','U41']:models[r]=(2,4.2)
models['U38']=models['U27']=models['U28']=models['U10']
models['U40']=models['U32']=models['U33']=models['U12'];models['U34']=models['U35']=models['U17'];models['U36']=models['U37']=models['U13']
models['U21']=models['U12'];models['U22']=models['U9']
sizes={'0603':(1.6,.8),'0402':(1,.5),'0805':(2,1.25),'1206':(3.2,1.6)}
boxes={};styles={}
for r,p in parts.items():
    w,h=models[r] if r in models else sizes[bycode[p['code']]] if p['code'] else (0,0)
    if p['angle']%180:w,h=h,w
    x,y=p['x'],p['y']
    if r=='J1':x=3.11
    pts=[pads[k] for k in p['pads']];styles[r]=[x,y,w,h]
    boxes[r]=[min([x-w/2]+[a['x']-a['w']/2 for a in pts]),min([y-h/2]+[a['y']-a['h']/2 for a in pts]),max([x+w/2]+[a['x']+a['w']/2 for a in pts]),max([y+h/2]+[a['y']+a['h']/2 for a in pts])]
def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))
near=sorted((round(gap(boxes[a],boxes[c]),4),a,c)for a,c in itertools.combinations(boxes,2))
print('closest nominal envelope pairs',near[:6]);print('socket reserve',min((round(gap(bx,[111,20,111,20])-16,3),r)for r,bx in boxes.items()))
assert near[0][0] >= .3, near[:3]
assert min(gap(a,[111,20,111,20]) for a in boxes.values())>16
(root/'envelopes.json').write_text(json.dumps({'bounds':boxes,'bodies':styles},indent=1)+'\n')