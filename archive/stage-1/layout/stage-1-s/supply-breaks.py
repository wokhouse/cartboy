"""Does a local opening separate a supply pad from U4 on all four drilled layers?"""
import json,math
from copper import D,R,sh,drills,read,box,Point
from delta import films,film,sha
assert __debug__
pads={p['ref']+'.'+str(p['pin']):Point(p['x'],-p['y']) for p in json.loads((D/'board.json').read_bytes())['pads'] if p['net']=='V33'}
assert len(pads)==114
plated=drills(True);holes=sh.union_all(plated+drills(False)+[Point(111,-20).buffer(5.25,quad_segs=192)])
collars=[p.buffer(.015).difference(p.buffer(.002)) for p in plated]
def index(metal):
    parts=list(sh.get_parts(metal.difference(holes)));tree=sh.STRtree(parts)
    def locate(p):
        i,=tree.query(p,predicate='intersects');assert parts[i].covers(p)
        return int(i)
    return [locate(t)for t in collars],locate
inners=[index(sh.union_all(list(read(s))))[0]for s in ('g1','g2','gbl')]
def test(front):
    top,locate=index(front);parent={}
    def root(a):
        while a!=parent.setdefault(a,a):a=parent[a]
        return a
    for a,*tail in zip(top,*inners,strict=True):
        for l,j in enumerate(tail,1):parent[root((l,j))]=root((0,a))
    owners={p:root((0,locate(pt.buffer(.008))))for p,pt in pads.items()}
    assert owners['U4.1']==owners['U4.10']
    return sorted(k for k in pads if owners[k]!=owners['U4.1'])
blades={'intact':None,'west':box(92.875,-46.18,92.925,-45.82),'east':box(93.455,-46.18,93.505,-45.82),
        'west tall':box(92.875,-46.3,92.925,-45.30),'east tall':box(93.455,-46.3,93.505,-45.55)}
results={}
reject=D/'control/rejected';assert sha(reject/'tee.gtl.ref')=='a8f085dc0498fe73339252295ba3e3e834deaf85bb3ca7771253b3c4ea67b0fa'
assert sha(reject/'tee-routes.json')=='4d0747c5b11d4e203aabf7b12b5f8ff7456e36575f782fcba53796482eea631f'
assert sha(reject/'tee-breaks.txt')=='fce0ab7ffb8120e1cbb517a46dd0e2df8b56013580df959c677a37d854bb1706'
for rev,metal in zip(['1r','1s','rejected tee'],[*films(0),film(reject/'tee.gtl.ref')]):
    for site,blade in blades.items():
        if blade is not None:
            assert all(not blade.intersects(pt) for pt in pads.values()) and not blade.intersects(holes)
        lost=test(metal if blade is None else metal.difference(blade))
        print(rev,site,'loss vs U4',len(lost),lost)
        if site=='intact':assert not lost
        results[rev,site]=lost
assert len(results['rejected tee','west'])==55 and results['rejected tee','east']==['U12.5']
for site in blades:
    assert results['1r',site]==(['U12.5']if site=='east tall'else [])
    if results['1s',site]!=results['1r',site]:raise SystemExit('REJECT: changed supply isolation at '+site)
print('matched local damage cases; full-height east cut still separates U12.5')
