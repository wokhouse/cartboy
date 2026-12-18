from pathlib import Path
import collections,math,subprocess,json,sys,itertools
D=Path(__file__).resolve().parent
B=json.loads((D/'board.json').read_text())
# Rebuild a full tree. As on 1k use larger 1i keepouts at U2/U4; reapply the C5 escape below.
import local
local.placement(B)
from hashlib import sha256
legacy=(D/'control/board-1i.json').read_bytes()
assert sha256(legacy).hexdigest()=='8b51ce3f37288905c26b745309c8be2f878f38a3327b4187737c7daf2cc2bc3d'
pads=json.loads(legacy)['pads']
for old,new in zip(pads,local.base['pads'],strict=True):
    assert all(old[k]==new[k] for k in ('ref','net','pin'))
    if old!=new and new['ref']!='C5':
        assert all(abs(old[key]-new[key])+new[span]/2<=old[span]/2+1e-7 for key,span in [('x','w'),('y','h')])
for i,p in enumerate(pads):p['net']=B['pads'][i]['net']
pads.extend(B['pads'][len(pads):])
nets=collections.defaultdict(list)
for i,p in enumerate(pads):
    if p['net']: nets[p['net']].append(i)
ids={n:k+1 for k,n in enumerate(nets)}
assert max(ids.values())<255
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
def dist(i,j):return math.hypot(pads[i]['x']-pads[j]['x'],pads[i]['y']-pads[j]['y'])
def label(i):return pads[i]['ref']+'.'+str(pads[i]['pin'])
plans=[]
for n,idx in nets.items():
    parent={i:i for i in idx}
    def root(i):
        while parent[i]!=i:i=parent[i]
        return i
    def metric(pair):
        aa,bb=pair
        if pads[aa]['ref']=='J1' and pads[bb]['ref']=='U2' and n in ('DP','DM'):
            return 2 if pads[aa]['pin'] in (5,8) else 1000
        if n=='ARM':
            # Two opposite exits from U1.16. Verify on drilled films afterwards.
            pair={label(aa),label(bb)}
            if pair in ({'U1.16','U20.13'},{'U1.16','U23.13'},{'U23.13','TP18.1'},{'TP18.1','R30.1'}):return -1
        if n in ('RUN_A','RUN_B'):
            pair={label(aa),label(bb)};a,b=('U20.11','U33.1') if n=='RUN_A' else ('U23.11','U32.1')
            if b in pair:return -1 if a in pair else 1000
        return dist(aa,bb)
    for a,b in sorted(itertools.combinations(idx,2),key=metric):
        if root(a)==root(b):continue
        parent[root(a)]=root(b)
        band=0
        if n in ('V33','SYS','VBUS'):band=2
        if n in ('BAT','SW','OUT','BUCK_IN','PACK_IN','L1A','L1B'):band=4
        if n=='GND':band=1
        if n=='V33' and any(pads[q]['ref'] in ('U10','U11','U27','U28','U38','U2','U3') for q in (a,b)):band=0
        d=dist(a,b)
        pri=(0 if n in ('DP','DM') else 1 if band>=2 and d<9 else 2 if d<3.2 else 3 if band>=2 else 4 if n=='GND' and d<7 else 5 if n!='GND' else 6)
        plans.append((pri,d,a,b,n,band))
plans.sort();weights={};best=1000
for attempt in range(1):
    order=sorted(range(len(plans)),key=lambda i:(-weights.get(i,0),i));lines=[]
    for i in order:
        _,d,a,b,n,band=plans[i]; co=[round(pads[j][q]*10) for j in [a,b]for q in ('x','y')]
        lane=0
        if n=='ARM':
            pair={label(a),label(b)}
            if pair=={'U1.16','U20.13'}:lane=-1
            if pair=={'U1.16','U23.13'}:lane=1
            if pair in ({'R30.1','TP18.1'},{'TP18.1','U23.13'}):lane=2
        lines.append([i,ids[n],*co,band,int(n=='GND'),lane])
    assert collections.Counter(x[-1]for x in lines if x[-1])=={-1:1,1:1,2:2}
    query='\n'.join(' '.join(map(str,x)) for x in [[len(obs),len(lines)]]+obs+lines)+'\n'
    (D/'problem.tmp').write_text(query)
    # The coarse solve stops with two competing paths. Never publish this intermediate.
    if '--read' not in sys.argv:
        run=subprocess.run([str(D/'route')],cwd=D,text=True,input=query)
        assert run.returncode==4,run.returncode
    assert sha256((D/'paths.tmp').read_bytes()).hexdigest()=='7ac684d5b0349555a110a136b1d56d9671596704b600e2e6b700e20ad3dd270e'
    results=(D/'paths.tmp').read_text().splitlines()
    routes=[];missing=[]
    assert len(results)==len(plans)
    for line in results:
        i,bw,*steps=line.split();i=int(i);bw=int(bw);_,d,a,b,n,band=plans[i]
        if bw<0:
            missing.append((i,label(a),label(b),n));weights[i]=weights.get(i,0)+1;continue
        path=[]
        for pt in steps[::-1]:
            x,y,l=map(int,pt.split(','));path.append([x/10,y/10,l])
        # Flatten the ground approach between U8.8 and its existing ground fanout.
        if n=='GND' and [61.0,18.3,0] in path and [61.7,18.3,0] in path:
            path[path.index([61.0,18.3,0])]=[61.6,18.2,0]
        routes.append(dict(a=a,b=b,net=n,width=[.16,.22,.32,.52,.8][bw],target=[.16,.22,.32,.52,.8][band],path=path))
    if not missing:
        # C5 local return and front input lead use the reviewed 1k escape.
        # Keep the incoming V33 via and all rear V33 segments in place.
        # Connect both returns to the planes. Stay north of the USB pair.
        edit={
            ('U2.10','C5.1'):[[12.85,42.35,0],[14.35,39.85,0]],
            ('C5.1','TP23.1'):[[14.35,39.85,0],[13.85,39.85,0],[13.1,39.1,0]],
            ('R3.2','C5.2'):[[13.3,37.5,0],[14.5,37.5,0],[14.5,37.5,3],
                             [15.3,37.5,3],[16.35,38.55,3],[16.35,38.55,0],[16.35,39.85,0]]}
        for t in routes:
            contact=label(t['a']),label(t['b'])
            if contact not in edit:continue
            tail=t['path'][3:] if contact[1]=='TP23.1' else []
            t['path']=edit.pop(contact)+tail
        assert not edit
        # Cross the area at U41.4 instead of approaching U32.6 from U31.9.
        # Explicit final escape from a second solve with retained metal blocked.
        raw=json.dumps(routes,separators=(',',':'))+'\n'
        assert sha256(raw.encode()).hexdigest()=='a022e55e37a67d39ce399eace313d704e1c007c5dd30991fce257ddc2ce89b24'
        assert routes[530]['a']==636 and routes[530]['b']==652 and routes[530]['net']=='CROSS_LOW_A'
        assert label(772)=='U41.4' and label(652)=='U32.6'
        routes[530].update(a=772,path=[[85.4, 58.3, 0], [86.0, 58.3, 0], [87.7, 56.6, 0], [88.1, 56.6, 0], [88.1, 56.6, 3], [88.1, 48.4, 3], [88.4, 48.1, 3], [88.4, 48.1, 0], [87.2, 46.9, 0], [87.2, 46.9, 3], [88.7, 45.4, 3], [89.1, 45.4, 3], [90.6, 43.9, 3], [90.6, 43.9, 0], [90.8, 43.7, 0], [90.8, 42.7, 0], [90.8, 42.7, 3], [79.7, 31.6, 3], [79.7, 31.6, 0], [78.2, 31.6, 0], [76.8, 33.0, 0], [74.4, 33.0, 0], [71.7, 35.7, 0], [71.7, 36.4, 0], [70.9, 37.2, 0], [70.6, 37.2, 0], [69.6, 36.2, 0], [67.0, 36.2, 0], [67.0, 36.2, 3], [67.0, 36.7, 3], [67.1, 36.8, 3], [67.1, 37.1, 3], [66.7, 37.5, 3], [64.4, 37.5, 3], [63.9, 37.0, 3], [63.9, 37.0, 0], [63.5, 37.0, 0], [63.1, 36.6, 0]])
        local.routes(B,routes)
        assert sha256((json.dumps(routes,separators=(',',':'))+'\n').encode()).hexdigest()=='e7263c2b009f197d808663e8cf889e660ba9e1fe942b536f8698067ed2b8c403' 

        # Two coincident RUN_B approaches left both readers vulnerable at U23.
        # Take the exit branches from opposite halves of pad 11 and shift the via.
        # Keep ACCESS_B between that pair and the cold input. Units: mm.
        assert [(routes[i]['a'],routes[i]['b'])for i in [254,422,534]]==[(557,564),(556,586),(556,647)]
        routes[254]['path']=[[60.6, 55.5, 0], [61.65, 55.5, 0], [62.65, 56.5, 0], [63.4, 56.5, 0]]
        routes[422]['path']=[[60.6, 56, 0], [60.93, 56, 0], [61.05, 55.88, 0], [61.57, 55.88, 0], [62.5, 56.81, 0], [62.5, 59.6, 0], [62.2, 59.9, 0], [62.1, 59.9, 0], [61.2, 60.8, 0], [61.2, 61.0, 0]]
        routes[534]['path']=[[60.6, 56, 0], [60.93, 56, 0], [61.05, 56.12, 0], [61.33, 56.12, 0], [61.72, 56.51, 0], [61.72, 56.76, 0], [61.72, 56.76, 3], [61.94, 56.76, 3], [62.9, 55.8, 3], [62.9, 53.6, 3], [62.8, 53.5, 3], [64.4, 51.9, 3], [64.4, 51.8, 3], [64.8, 51.4, 3], [65.0, 51.4, 3], [65.3, 51.1, 3], [65.3, 46.6, 3], [65.2, 46.5, 3], [65.2, 46.2, 3], [65.7, 45.7, 3], [65.2, 45.2, 3], [65.2, 40.1, 3], [65.1, 40.0, 3], [65.1, 40.0, 0], [65.1, 38.5, 0], [64.4, 37.8, 0], [64.4, 37.3, 0], [64.9, 36.8, 0], [64.9, 36.6, 0]]
        local.routes(B,routes)
        assert sha256((json.dumps(routes,separators=(',',':'))+'\n').encode()).hexdigest()=='f92f70bbc6ec79e485d8d79af624d2ba294a86b9e689ab78f2523b6c2489251a'
    print(attempt,len(routes),'missing',len(missing),missing[:5],flush=True)
    if len(missing)<best:
        best=len(missing);(D/'routes.json').write_text(json.dumps(routes,separators=(',',':'))+'\n');(D/'unrouted.json').write_text(json.dumps(missing))
    if best==0:break
sys.exit(int(best!=0))