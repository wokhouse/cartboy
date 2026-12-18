from pathlib import Path
import hashlib, json, csv, sys,collections,math
from copper import g,sh,Point,box,shape,drills,read,D,R,F
import subprocess
old=Path(sys.argv[1]);assert hashlib.sha256((old/'SHA256SUMS').read_bytes()).hexdigest()=='e186d374e7113a24b65d75997a4f255db6458098486793ab4cfeaa981865e0eb'
assert hashlib.sha256((D/'routes.json').read_bytes()).digest()==hashlib.sha256((old/'routes.json').read_bytes()).digest()
for n in ('bench-population','probes','omit'):
    a,b=[list(csv.reader((k/'review'/(n+'.csv')).open())) for k in (old,D)]
    if n=='bench-population':
        for row in a[1:]:assert row[0]=='1i · review only';row[0]='1j · review only'
    assert a==b,n
print('same fit, library poses, probes, omissions and routes')
subprocess.run(['sha256sum','--strict','--quiet','-c','SHA256SUMS'],cwd=old,check=True)
oldf=old/'review/film'
changes={}
def obj(f):
    data=(g.ExcellonFile if f.suffix=='.drl' else g.GerberFile).open(f)
    return collections.Counter(str(list(q.to_primitives(g.MM)))+' '+str(q.bounding_box(g.MM))+' '+str(type(q).__name__) for q in data.objects)
for f in sorted(F.glob('*')):
    if f.suffix=='.gbrjob':continue
    before,after=obj(oldf/f.name),obj(f);changes[f.name]=sum((before-after).values()),sum((after-before).values());print(f.name,*changes[f.name])
    if f.suffix not in {'.gtl','.gtp','.gts','.gto','.gbs'}: assert before==after
assert sum(any(v) for v in changes.values())==5
# A strictly local change window. Only the top of U2 and U4 and six alignment sites may change conductor or mask.
allowed=sh.union_all([box(9.48,-45.12,13.42,-41.18),box(31.46,-30.31,34.54,-27.69)]+[Point(x,-y).buffer(1.02)for x,y in [(3,3),(126,3),(126,81),(5,5),(125,5),(125,79)]])
extra=sh.union_all([box(x-w,-y-h,x+w,-y+h)for x,y,w,h in [(16,13,.8,.5),(77,44,.8,.55),(77,63,.8,.55),(85,44,.8,.55),(85,63,.8,.55),(42,43,.8,.55)]])
for ext in ['gtl','gtp']:
    def union(folder):
        layers=g.GerberFile.open(next(folder.glob('*.'+ext)))
        def parts():
            for item in layers.objects:
                for q in item.to_primitives(g.MM):
                    if type(q).__name__=='Arc':
                        # A fiducial is two half-arcs of width twice the path radius.
                        assert (q.cx,-q.cy) in [(3,3),(126,3),(126,81),(5,5),(125,5),(125,79)]
                        assert abs(q.width/2-math.hypot(q.x1-q.cx,q.y1-q.cy))<1e-7
                        yield Point(q.cx,q.cy).buffer(q.width,quad_segs=128)
                    else:yield shape(q)
        return sh.union_all(list(parts()))
    a=union(oldf);b=union(F);delta=a.symmetric_difference(b);out=delta.difference(allowed.union(extra)if ext=='gtp' else allowed).area
    print(ext,'symmetric difference mm2',round(delta.area,7),'outside change regions',out);assert out<1e-7
import os,shutil,subprocess,tempfile
from pathlib import Path
# Replot 1i changing only the web-minimum filter. Compare with 1i before
# attributing an out-of-window mask contour to the process setting.
with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR'],prefix='cart-mask-')as td:
    isolate=Path(td);pcb=old/'review/cart.kicad_pcb'
    txt=pcb.read_bytes();assert txt.count(b'(solder_mask_min_width 0.075)')==1
    (isolate/pcb.name).write_bytes(txt.replace(b'(solder_mask_min_width 0.075)',b'(solder_mask_min_width 0.1)'))
    shutil.copy2(old/'review/cart.kicad_pro',isolate)
    subprocess.run(['kicad-cli','pcb','export','gerbers','--layers','F.Mask,B.Mask','-o','same/','cart.kicad_pcb'],check=True,cwd=isolate,stdout=subprocess.DEVNULL)
    for ext in ['gts','gbs']:
        def readmask(location):
            return sh.union_all([shape(q)for item in g.GerberFile.open(next(location.glob('*.'+ext))).objects for q in item.to_primitives(g.MM)])
        a,c,b=map(readmask,[oldf,isolate/'same',F]);rule=a.symmetric_difference(c);residual=c.symmetric_difference(b)
        print(ext,'mask rule only mm2',round(rule.area,10),'same-rule old vs new outside window',residual.difference(allowed).area)
        assert rule.difference(sh.union_all([box(58.7,-19.3,61.3,-16.7),box(107,-44.3,109,-42.5)])).area<1e-9
        assert residual.difference(allowed).area<1e-9
        if ext=='gbs':assert residual.area<1e-9
subprocess.run(['sha256sum','--strict','--quiet','-c','SHA256SUMS'],cwd=old,check=True)
print('previous manifest intact; filtered artwork differences contained')
