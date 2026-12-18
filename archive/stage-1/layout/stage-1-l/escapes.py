from copper import *
import sys,collections
orig=json.loads((D/'control/board-1k.json').read_bytes());old=json.loads((Path(sys.argv[1])/'routes.json').read_bytes());cur=json.loads((D/'routes.json').read_bytes());new=json.loads((D/'board.json').read_bytes())
def check(b,routes):
    shapes=[];labels=[];nets=[];interest=[]
    def add(s,net,label,scope=False):
        if scope:interest.append(len(shapes))
        shapes.append(s);labels.append(label);nets.append(net or label)
    for p in b['pads']:
        x,y,w,h=p['x'],p['y'],p['w'],p['h'];add(box(x-w/2,y-h/2,x+w/2,y+h/2),p['net'],p['ref']+'.'+str(p['pin']),p['ref'] in ('U2','U3'))
    for i,t in enumerate(routes):
        pts=list(t['path']);a,c=(b['pads'][t[k]]for k in ('a','b'));pts=[[a['x'],a['y'],0]]+pts+[[c['x'],c['y'],0]]
        for (x,y,l),(xx,yy,m) in zip(pts,pts[1:]):
            if l!=m:add(Point(x,y).buffer(.28,quad_segs=72),t['net'],'via'+str(i))
            elif l==0 and (x,y)!=(xx,yy):add(LineString([(x,y),(xx,yy)]).buffer(t['width']/2,quad_segs=72),t['net'],'r'+str(i),old[i]!=cur[i])
    tree=sh.STRtree(shapes);bad=set()
    for i in interest:
        for j in tree.query(shapes[i],predicate='dwithin',distance=.15):
            if nets[i]!=nets[j] and shapes[i].distance(shapes[j])<.15-1e-7: bad.add((labels[i],labels[j],round(shapes[i].distance(shapes[j]),6)))
    return sorted(bad)
def pairs(hits):
    return {(a,b)for a,b,gap in hits if a.startswith('U') and b.startswith('r')}
base,overlay,edited=check(orig,old),check(new,old),check(new,cur)
assert not base and not edited and overlay and ('U2.4','r112')in pairs(overlay)
keys=sorted(pairs(overlay));print('1k clearance failures',len(base));print('trial without adapting escapes:',len(keys),'distinct pad/route failures')
for a,c in keys:print(a,c,min(d for p,q,d in overlay if p==a and q==c))
print('trial after centering escapes',len(edited),'failures')
