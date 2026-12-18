"""Check the reopened films, not just the DRC rule fields. Gerber geometry in mm."""
from pathlib import Path
from collections import Counter
from math import hypot, dist, isclose
import json,sys,re
from copper import sh,shape,g,read,drills,Point,box,F,R,D

def ink():
    obj=g.GerberFile.open(next(F.glob('*.gto'))).objects
    lines=[];marks=Counter();widths=[]
    for item in obj:
        p,=item.to_primitives(g.MM);assert p.polarity_dark
        widths.append(p.width)
        if type(p).__name__=='Arc':
            r=hypot(p.x1-p.cx,p.y1-p.cy)
            assert dist((p.cx*2-p.x1,p.cy*2-p.y1),(p.x2,p.y2))<1e-6 and abs(2*r-p.width)<1e-6
            marks[round(p.cx,6),round(p.cy,6),round(r+p.width/2,6)]+=1
        else:assert type(p).__name__=='Line';lines.append(shape(p))
    assert set(marks.values())=={2} and len(marks)==44
    dots=[Point(x,y).buffer(r,quad_segs=128) for x,y,r in marks]
    return lines,dots,widths

def legend():
    lines,dots,widths=ink();S=lines+dots;mask=list(read('gts'));holes=drills(True)+drills(False)
    panel=box(0,-84,130,0);mt=sh.STRtree(mask);ht=sh.STRtree(holes)
    gap=min(q.distance(mask[mt.nearest(q)]) for q in S)
    it=sh.STRtree(S);cross=[q for q in holes if len(it.query(q,predicate='intersects'))]
    fids=[q for q in mask if q.area>2.9 and (q.centroid.x<7 or q.centroid.x>123) and (q.centroid.y>-7 or q.centroid.y<-77)]
    assert len(fids)==3
    gaps=sorted(round(panel.boundary.distance(a),6)for a in fids)
    report=dict(front_features=len(S),marks=len(dots),minimum_pen_mm=min(widths),thin_strokes=sum(w<.15 for w in widths),ink_over_drills=len(cross),mask_gap_mm=round(gap,6),fiducial_keepout_edge_mm=gaps)
    print(report)
    assert min(widths)>=.15 and not cross and gap>=.15 and min(gaps)>=3.35, 'line width, ink over drills, mask or fiducial clearance'
    return report
if __name__=='__main__':legend()
