"""Restrict physical edits to the U12 supply intersection on F.Cu plus the revision legend.
For the control, characterize every immutable primitive by its decoded dimensions, not creation time.
"""
import collections,hashlib,sys,json,subprocess,csv
from pathlib import Path
from copper import sh,box,Point,g,shape,D,R,F
assert __debug__
base=D/'control'/'1r';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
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
    original=Path(sys.argv[2]).resolve();assert sha(original/'SHA256SUMS')=='244a91362734156422e6e1711c5584c2b114dfdaac710e8f605e77602462e2a0'
    subprocess.run(['sha256sum','--strict','--quiet','-c','SHA256SUMS'],cwd=original,check=True)
    assert sha(original/'routes.json')=='e5dc52eeb6ca7f2a945afd40dd7d398421863851e3138a90ca119cbfa5992191' and sha(original/'board.json')=='142199574d3f64b73886395f7bb1a597aa68ba33c8a265bb8f137e11308269dc'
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
    for f,h in {'cart-F_Cu.gtl.ref': '59c980f922ddebafbb37dff97fe7f746d6fd9d70454848617873a663652f3348', 'cart-F_Silkscreen.gto.ref': '99d84860fac0dcc38e7b0a6b608af06508e3e19576223a9e317b1594ea90afa5', 'channels.csv': '246c58ecf0a0aca6b7e6ceb1634f5af7dd414264013f7b6ca4737be4fbf2fa3d', 'ground.csv': 'ee510321cc35af2cd1c7906a00b70621bfa33c8cf11d808e0ed9be9930fde809', 'other.json': '5b19b66e5a87e2dbc61f7a6e362fa56ae67b167f589fb093a4629784d0188616', 'wires.json': '8569a2f20a44d0c16bda9e90077bba9988a80ce34083eea1bc22cdbe99a362a2'}.items():assert sha(base/f)==h,f
    old=json.loads((base/'other.json').read_bytes());new=stable(F);assert new==old
    for file,match in new.items():print(file,match[0],'identical decoded primitives; outside change 0 mm2')
    for n,window in enumerate([box(91.5,-47.1,95,-44.6),box(30,-77,77,-71)]):
        a,b=films(n);cut=a.difference(b);extra=b.difference(a)
        difference=cut.union(extra);outside=difference.difference(window).area
        print(changed[n],'added / removed / outside mm2',extra.area,cut.area,outside,'bounds of regions over 1e-9 mm2',sh.union_all([c for c in sh.get_parts(difference) if c.area>1e-9]).bounds)
        assert outside<1e-6 and difference.area>.01
        if n==0:
            assert cut.area>.01 and extra.area>.01
            from junction import check,spans
            assert spans(a)==[[.03355339]]*5
            try:check(a)
            except ValueError as exc:assert str(exc)=='sub-0.25 mm supply channel still present'
            else:raise AssertionError('missed original opening')
            assert check(b)==[[]]*5
    assert sha(R/'ground-cuts.csv')==sha(base/'ground.csv')
    assert sha(R/'ground-exposure.csv')=='0f2daacbb175fdd411f27dadbb8cc984b2e750c24f157ed358bff9ffe6e8940d'
    with (R/'ground-cuts.csv').open()as f:cases=list(csv.DictReader(f))
    assert len(cases)==777 and sum(bool(r['lost'])for r in cases)==127
    print('matched ground cases',len(cases),'unchanged including all losses')
