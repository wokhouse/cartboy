"""1p ECO. Start only from the hash-bound 1o reference, not a cached candidate route."""
from pathlib import Path
import sys,collections,math,itertools,subprocess,json
import local
D=Path(__file__).resolve().parent;B=json.loads((D/'board.json').read_bytes());local.placement(B)
old=local.board('control/routes-1o.json','f92f70bbc6ec79e485d8d79af624d2ba294a86b9e689ab78f2523b6c2489251a');local.routes(local.control,old)
pads=B['pads'];ids={n:i+1 for i,n in enumerate(sorted({p['net']for p in pads if p['net']}))};assert max(ids.values())<250
assert len(old)==605 and (old[571]['a'],old[571]['b'])==(69,554)
replan={571:(80,554),605:(779,780),607:(778,736)}
old.extend(dict(width=.16,target=.16)for _ in range(3))
# Break the retained A trace inside the new probe, preserving both physical ends.
assert old[556]['path'][3]==[42.0,49.9,0]
old[606].update(a=780,b=538,net='ARM_A',path=[[41.8,50.2,0],[42.1,49.9,0]]+old[556]['path'][4:])
old[556].update(b=780,path=old[556]['path'][:3]+[[41.5,49.9,0],[41.8,50.2,0]])
extra=[]
plans={**replan,**{i:(old[i]['a'],old[i]['b'])for i in extra}}
obs=[]
for p in pads:
    if p.get('ring'):
        obs.append([ids['GND'],0,1080,434.1,0,0,7.25]);continue
    obs.append([ids.get(p['net'],255),-1 if p.get('slot') else 0,10*p['x'],10*(p['y']+(.6 if p.get('ring') else 0)),5*p['w'],5*p['h'],0])
for n,side,low,high in [('DM',5.75,43.25,44.25),('DP',8.00,43.75,44.75)]:
    for y in [low,high]:obs.append([ids[n],0,5*(6.86+side),10*y,abs(6.86-side)*5,0,.8])
    obs.append([ids[n],0,side*10,5*(low+high),0,5*(high-low),.8])
for x,y,d in B['holes']:
    obs.append([255,-1,10*x,10*y,0,0,160 if d>5 else d*5+1])

# Sweep retained planar strokes on a fine grid. Use the full hole collar on every face.
for i,t in enumerate(old):
    if i in plans and i!=571:continue
    if i==571:t={**t,'a':80,'path':t['path'][4:]}
    n=pads[t['a']]['net'];assert n==t['net'] or t['net']=='ARM' and n in ('ARM_A','ARM_B');t['net']=n;code=ids[n]
    assert n==pads[t['a']]['net']==pads[t['b']]['net']
    for (x,y,l),(u,v,k) in itertools.pairwise(t['path']):
        if l!=k:
            assert (x,y)==(u,v);obs.append([255,-1,10*x,10*y,0,0,2.8]);continue
        c=code
        steps=max(1,math.ceil(math.hypot(u-x,v-y)*10))
        if x==u or y==v:obs.append([c,l,5*(x+u),5*(y+v),5*abs(x-u),5*abs(y-v),t['width']*5])
        else:
            for a in range(steps+1):obs.append([c,l,10*(x+(u-x)*a/steps),10*(y+(v-y)*a/steps),0,0,t['width']*5])
# Broader exclusion for via centres at U1, all layers still usable by tracks.
for pad in pads:
    if pad['ref']=='U1':obs.append([255,4,pad['x']*10,pad['y']*10,pad['w']*5+.95,pad['h']*5+.95,0])
lines=[]
for i,(a,b) in plans.items():
    n=pads[a]['net'];assert n==pads[b]['net'] and old[i]['width']==old[i]['target']==.16
    coord=[round(pads[j][q]*10) for j in (a,b)for q in ('x','y')]
    if i==571:coord[2:]=[262,528]
    lines.append([i,ids[n],*coord,0,int(n=='GND'),0])
query='\n'.join(' '.join(map(str,x))for x in [[len(obs),len(lines)]]+obs+lines)+'\n'
subprocess.run([str(D/'route')],cwd=D,text=True,input=query,check=True)
paths=(D/'paths.tmp').read_text().splitlines();assert len(paths)==len(plans)
for row in paths:
    ii,width,*steps=row.split();i=int(ii);a,b=plans.pop(i);assert int(width)==0
    path=[]
    for pt in steps[::-1]:
        x,y,l=map(int,pt.split(','));path.append([x/10,y/10,l])
    if i==571:
        assert path[-1]==old[571]['path'][4];path+=old[571]['path'][5:]
    # Straighten the two escapes. Do not leave the pull running beside
    # the same net or the B trace hugging the A pad edge.
    if i==571:
        assert path[7:12]==[[24.2,47.1,0],[24.5,47.4,0],[24.5,51,0],[26.2,52.7,0],[26.2,52.8,0]]
        path[8:11]=[[24.2,50.8,0]]
    if i==605:
        assert path[-3:]==[[36.6,50.5,0],[36.9,50.2,0],[41.8,50.2,0]]
        path[-2:]=[[37.2,49.9,0],[41.5,49.9,0],[41.8,50.2,0]]
        old[556]['path'].insert(3,[37.2,49.9,0])
    n=pads[a]['net'];old[i].update(a=a,b=b,net=n,path=path)
    print(i,n,a,b,len(path),round(sum(math.dist(p[:2],q[:2])for p,q in itertools.pairwise(path)),3))
assert not plans
local.routes(B,old)
(D/'routes.json').write_text(json.dumps(old,separators=(',',':'))+'\n');(D/'unrouted.json').write_text('[]')
