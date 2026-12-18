from pathlib import Path
import collections,math,subprocess,json,sys,itertools
D=Path(__file__).resolve().parent
def align(B,routes):
    import hashlib,json
    legacy=local.board('control/routes-1n-gap.json','1ad386cd57f0c9851b1e558a781f29d0eebd1f3f8bae6694b14e6602fac625f8');assert routes==legacy
    delta=round(B['parts']['U41']['y']-58.5,3)
    for t in routes:
        pads=B['pads'];u,v=pads[t['a']],pads[t['b']]
        if 'U41' not in (u['ref'],v['ref']):continue
        reverse=u['ref']!='U41';a,z=(v,u)if reverse else(u,v)
        path=t['path'][::-1]if reverse else t['path']
        if z['ref']=='U41':idx=range(len(path))
        else:idx=range({14:1 if z['ref']=='C55'else 2,13:1,7:2,9:3,6:2,2:3,1:2,3:2,5:2,4:2}[a['pin']])
        for i in idx:
            assert path[i][2]==0
            path[i][1]=round(path[i][1]+delta,4)
        if a['pin'] in (2,3,6):
            land={2:[[85.4,59.3,0],[84.8,59.3,0],[84.3,59.8,0]],
                  3:[[85.4,58.8,0],[84.5,58.8,0]],
                  6:[[85.4,57.3,0],[84.68,57.3,0],[83.7,58.28,0]]}
            via=next(i for i,q in enumerate(path)if q[2]==3)-1
            assert path[via]=={2:[84.3,60.1,0],3:[83.9,59.4,0],6:[83.7,58.7,0]}[a['pin']]
            path=land[a['pin']]+path[via:]
        t['path']=path[::-1]if reverse else path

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
# Reproduce the original trial grid, then apply a local U41 escape correction.
# Do not claim containment at U41. Require both original data pins and test full artwork separately.
trial=local.board('control/board-1n-gap.json','828e8a003c0e15922988f286aa0759b635a818b9b2f5a187a7dd7e0b1e848c51')
assert all(o['net']==n['net']and o['ref']==n['ref'] and o['pin']==n['pin'] for o,n in zip(trial['pads'],B['pads'],strict=True))
pads.extend(trial['pads'][len(pads):])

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
            # Independent paths: do not let both latch clears hang from a common stub.
            # Pair the ARM observers with the local run gate. Verify actual metal, not this tree alone.
            pair={label(aa),label(bb)}
            if pair in ({'U32.1','U20.13'},{'U33.1','U23.13'},{'U23.13','TP18.1'},{'TP18.1','R30.1'}):return -1
            if 'U32.1' in pair or 'U33.1' in pair:return 1000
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
        # Keep the two run-to-release paths in physically separated strips.
        lane=0
        if n=='ARM':
            pair={label(a),label(b)}
            if pair=={'U32.1','U20.13'}:lane=-1
            if pair in ({'U33.1','U23.13'},{'R30.1','TP18.1'},{'TP18.1','U23.13'}):lane=1
        lines.append([i,ids[n],*co,band,int(n=='GND'),lane])
    assert collections.Counter(x[-1]for x in lines if x[-1])=={-1:1,1:3}
    query='\n'.join(' '.join(map(str,x)) for x in [[len(obs),len(lines)]]+obs+lines)+'\n'
    (D/'problem.tmp').write_text(query)
    if '--read' not in sys.argv:subprocess.run([str(D/'route')],cwd=D,text=True,input=query,check=True)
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
        align(B,routes)
        local.routes(B,routes)
    print(attempt,len(routes),'missing',len(missing),missing[:5],flush=True)
    if len(missing)<best:
        best=len(missing);(D/'routes.json').write_text(json.dumps(routes,separators=(',',':'))+'\n');(D/'unrouted.json').write_text(json.dumps(missing))
    if best==0:break
sys.exit(int(best!=0))