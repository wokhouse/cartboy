"""Restrict physical edits to two ground additions on F.Cu plus the revision legend.
For the control, characterize every immutable primitive by its decoded dimensions, not creation time.
"""
import collections,hashlib,sys,json,subprocess,csv
from pathlib import Path
from copper import sh,box,Point,g,shape,D,R,F
assert __debug__
base=D/'control'/'1q';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
changed=['cart-F_Cu.gtl','cart-F_Silkscreen.gto']
def digest(path):
    cls=g.ExcellonFile if path.suffix=='.drl'else g.GerberFile
    obj=cls.open(path);data=sorted(str(list(e.to_primitives(g.MM)))+' '+str(e.bounding_box(g.MM))+' '+type(e).__name__ for e in obj.objects)
    return [len(data),hashlib.sha256(json.dumps(data,ensure_ascii=True).encode()).hexdigest()]
def stable(f):
    table={p.name:digest(p)for p in sorted(f.iterdir())if p.name not in changed and p.suffix!='.gbrjob'}
    assert len(table)==9
    return table
if __name__=='__main__' and '--capture' in sys.argv:
    original=Path(sys.argv[2]).resolve();assert sha(original/'SHA256SUMS')=='7b554bb8a35d51b77d7d122eac10fd571942af33d37d402fa9d969be972ffc19'
    subprocess.run(['sha256sum','--strict','--quiet','-c','SHA256SUMS'],cwd=original,check=True)
    assert sha(original/'routes.json')=='96a8bf9d5009e02e95d5d787d7f73291ac95a1b4b65ba19265e23c4e6314355f' and sha(original/'board.json')=='142199574d3f64b73886395f7bb1a597aa68ba33c8a265bb8f137e11308269dc'
    source=original/'review/film';base.mkdir(exist_ok=False)
    for f in changed:(base/(f+'.ref')).write_bytes((source/f).read_bytes())
    (base/'other.json').write_text(json.dumps(stable(source),indent=2)+'\n');sys.exit(0)

def film(p):
    # Reference suffix is deliberate: these controls are not candidate plots.
    data=g.GerberFile.from_string(p.read_text())
    if '.gto' in p.name:
        # Legend dots are two half arcs. They are not the copper fiducials.
        from math import dist,hypot
        from collections import Counter
        obj=data.objects
        lines=[];marks=Counter();widths=[]
        for item in obj:
            p,=item.to_primitives(g.MM);assert p.polarity_dark
            widths.append(p.width)
            if type(p).__name__=='Arc':
                r=hypot(p.x1-p.cx,p.y1-p.cy)
                assert dist((p.cx*2-p.x1,p.cy*2-p.y1),(p.x2,p.y2))<1e-6 and abs(2*r-p.width)<1e-6
                marks[round(p.cx,6),round(p.cy,6),round(r+p.width/2,6)]+=1
            else:assert type(p).__name__=='Line';lines.append(shape(p))
        assert set(marks.values())=={2} and len(marks)==47
        dots=[Point(x,y).buffer(r,quad_segs=128) for x,y,r in marks]
        return sh.union_all(lines+dots)
    return sh.union_all([shape(a)for obj in data.objects for a in obj.to_primitives(g.MM)])
def films(n):
    name=changed[n];ref=base/(name+'.ref');return film(ref),film(F/name)
if __name__=='__main__':
    for f,h in {'cart-F_Cu.gtl.ref': 'ef157e35f8478762c2463d514a8c9a6b075e27d77f679441afd3fff6f936dceb', 'cart-F_Silkscreen.gto.ref': '9c28c4b2a3a413182dd59c998b5d8fe124cbffe3c1e8f21859e887793dd5d7fb', 'other.json': '5b19b66e5a87e2dbc61f7a6e362fa56ae67b167f589fb093a4629784d0188616', 'ground.csv': '358ae56759b6bf407ac15dcbbbda7d6b344d785002bca7911b211bd632443eb5'}.items():assert sha(base/f)==h,f
    old=json.loads((base/'other.json').read_bytes());new=stable(F);assert new==old
    for file,match in new.items():print(file,match[0],'identical decoded primitives; outside change 0 mm2')
    for n,window in enumerate([box(49,-63,61,-48),box(30,-77,77,-71)]):
        a,b=films(n);cut=a.difference(b);extra=b.difference(a)
        difference=cut.union(extra);outside=difference.difference(window).area
        print(changed[n],'added / removed / outside mm2',extra.area,cut.area,outside,'bounds of regions over 1e-9 mm2',sh.union_all([c for c in sh.get_parts(difference) if c.area>1e-9]).bounds)
        assert outside<1e-6 and difference.area>.01
        if n==0:
            assert cut.area<1e-6
            masks=[box(52.25,-51.1,53.4,-49.9),box(56.25,-60.9,58.4,-60.05)]
            assert extra.difference(sh.union_all(masks)).area<1e-6
            for mask,label in zip(masks,['R61','R30']):
                part=extra.intersection(mask);print(label,'added mm2',part.area);assert part.area>.1
    def cases(f):
        with f.open()as s:rows=list(csv.DictReader(s))
        result={tuple(r[k]for k in ['test','layer','x_mm','y_down_mm','left','top','right','bottom','area_mm2']):set(r['lost'].split())for r in rows}
        assert len(rows)==len(result);return result
    before=cases(base/'ground.csv');now=cases(R/'ground-cuts.csv');assert before.keys()<=now.keys()
    assert len(before)==769 and len(now)==777
    assert all(now[k]<=v for k,v in before.items()) and not any(now[k]for k in now.keys()-before.keys())
    assert not any(s&{'R61.2','R30.2'}for s in now.values())
    fixed=[(k[:4],v-now[k])for k,v in before.items() if v!=now[k]]
    assert len(fixed)==5 and set.union(*(v for k,v in fixed))=={'R61.2','R30.2'}
    print('matched ground cases',len(before),'no new disconnected ground pads; added cases',len(now)-len(before))
    print('improved cases',fixed)
    print('remaining cases with any ground pad lost',sum(bool(v)for v in now.values()))
