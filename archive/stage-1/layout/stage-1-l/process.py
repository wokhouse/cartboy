"""Evidence gates for the 1l trial assembly review. Never releases manufacturing data."""
import hashlib,json,sys,math,re,collections,itertools,copy
from pathlib import Path
from copper import D,R,F,box,Point,sh,g,read,drills
from pattern import pattern
from cuts import check
from legend import ink,legend

def mm(v):return round(float(v),7)
def nearest(source,other):
    tree=sh.STRtree(other)
    return min(q.distance(other[tree.nearest(q)])for q in source)
def gaps(s):
    tree=sh.STRtree(s)
    return min(q.distance(s[j])for i,q in enumerate(s)for j in tree.query(q,predicate='dwithin',distance=.75)if j>i)

def report():
    b=json.loads((D/'board.json').read_bytes());pattern(b)
    sil=legend();lines,dots,widths=ink();allink=lines+dots
    paste=list(read('gtp'));mask=list(read('gts'));back=list(read('gbs'));cu=list(read('gtl'))
    pth=drills(True);npth=drills(False);vias=[q for q in pth if q.area<.06];slots=[q for q in pth if q.area>.06]
    assert (len(paste),len(pth),len(vias),len(slots),len(npth))==(671,606,602,4,3)
    assert len(sh.get_parts(sh.union_all(paste)))==len(paste)
    assert (len(mask),len(back))==(744,7)
    thermal=check(b,paste)
    # Area/wall and volume use the actual per-cut shapes, not bounding rectangles of a group.
    masks=sh.union_all(mask);copper=sh.union_all(cu);stencil=sh.union_all(paste)
    assert stencil.difference(copper).area<1e-7 and stencil.difference(masks).area<1e-7
    assert nearest(paste,pth+npth)>.15 and gaps(mask)>=.10-1e-7 and gaps(back)>=.1-1e-7
    txt=(R/'cart.kicad_pcb').read_text().split('(gr_text "')[1:]
    labels={}
    for t in txt:
        name=t.split('"')[0];x,y=[float(z) for z in re.search(r'\(at ([^ ]+) ([^ ]+) ',t).groups()]
        font,pen=[float(z)for z in re.search(r'\(size [\d.]+ ([\d.]+)\)\s*\(thickness ([\d.]+)\)',t).groups()]
        assert (x,y) not in labels and font>=1.016 and pen>=.15
        labels[x,y]=(name,font,pen)
    assert len(labels)==31
    for i,s in enumerate('0V 3V3 DIO DCK RST BT 0V SYS BAT'.split()):assert labels[6+3*i,78.4+2*(i%2)][0]==s
    for pt,name in [((31,2),'-'),((34,2),'T'),((37,2),'+'),((20.5,4.2),'CE_N'),((53,78),'BENCH ONLY   /   NO CELL   /   NO HEATER')]:assert labels[pt][0]==name
    assert {x['x']:x['net']for x in b['pads']if x['ref']=='J2' and x['pin']<4}=={31:'GND',34:'NTC',37:'PACK_IN'}
    en=json.loads((D/'envelopes.json').read_text())['bodies']
    env={k:box(x-w/2,-y-h/2,x+w/2,-y+h/2)for k,(x,y,w,h)in en.items() if b['parts'][k]['code']}
    sil.update(text_objects=len(labels),minimum_font_mm=min(t[1]for t in labels.values()),drill_mm=mm(nearest(allink,pth+npth)),body_mm=mm(nearest(allink,list(env.values()))))
    assert min(sil['drill_mm'],sil['body_mm'])>=.15
    fids=[]
    for x,y in [(5,-5),(125,-5),(125,-79)]:
        z=Point(x,y);m,=[q for q in mask if q.covers(z)];c,=[q for q in copper.geoms if q.covers(z)]
        assert abs(c.area-math.pi/4)<.002 and abs(m.area-math.pi)<.04 and abs(2*m.centroid.distance(z))<1e-5
        assert m.covers(c) and not m.intersects(stencil) and not any(m.intersects(o)for o in pth+npth+allink)
        assert all(c.equals(q)or not q.intersects(m) for q in copper.geoms)
        fids.append([x,-y,mm(c.area),mm(m.area)])
    rectangles={};small=[]
    for obj in g.GerberFile.open(next(F.glob('*.gtl'))).objects:
        for p in obj.to_primitives(g.MM):
            if type(p).__name__!='Rectangle':continue
            key=mm(p.x),mm(-p.y);assert key not in rectangles
            rectangles[key]=(mm(p.w),mm(p.h))
    uts=set(thermal);names=set();fitted=[];owners={};net={};cuts=sh.STRtree(paste);flash=[]
    for p in b['pads']:
        r,n=p['ref'],p['pin'];key=(p['x'],p['y']);title=f'{r}.{n}'
        if 'slot' in p or 'ring' in p or (r=='U8' and n in (1,4,7,10)):continue
        assert rectangles[key]==(mm(p['w']),mm(p['h'])),title
        if not b['parts'][r]['code']or b['parts'][r]['hold']:continue
        a,h=rectangles[key];x,y=key;q=box(x-a/2,-y-h/2,x+a/2,-y+h/2);fitted.append(q);names.add(title);net[title]=p['net'] or title;flash.append(title)
        if min(a,h)<.25:small.append(title)
        if r in uts:
            o,=[s for s in mask if s.covers(Point(x,-y))]
            side=(r=='U2' and n<=20) or (r=='U3' and n<=10)
            assert max(abs(o.bounds[i]-w) for i,w in enumerate(q.buffer(.020 if side else .025).bounds))<.0002
            if side:
                z,=[s for s in paste if s.covers(Point(x,-y))]
                assert abs(z.area-.20*max(a,h))<1e-7 and abs(z.centroid.x-x)<1e-6 and abs(z.centroid.y+y)<1e-6
        for k in cuts.query(q,predicate='intersects'):
            assert k not in owners and q.buffer(1e-6).covers(paste[k]),title
            owners[k]=title
    assert len(owners)==len(paste) and len(names)==len(fitted)
    assert not small,small
    tree=sh.STRtree(fitted);sp=min((mm(fitted[i].distance(fitted[j])),flash[i],flash[j])for i,j in tree.query(fitted,predicate='dwithin',distance=.5).T if i<j and net[flash[i]]!=net[flash[j]])
    assert sp[0]>=.15
    # Do not infer plugging clearance from cam file hole identification.
    tree=sh.STRtree(mask);via_clear=[o.distance(mask[tree.nearest(o)])for o in vias]
    assert min(via_clear)>.09
    ratios={}
    for foil in (.100,.125):
        items=sorted((mm(q.area/(foil*q.length)),owners[i],mm(q.area*foil))for i,q in enumerate(paste))
        ratios[str(foil)]={'minimum_area_ratio':items[0][0],'limiting_cut':items[0][1],'volume_mm3':items[0][2],'below_0.66_trial':sum(i[0]<.66 for i in items)}
    return dict(status='HOLD: review only',front_legend=sil,alignment_xy_cu_mask_areas=fids,
        front_web=mm(gaps(mask)),rear_web=mm(gaps(back)),paste_gap=mm(gaps(paste)),paste_hole=mm(nearest(paste,pth+npth)),
        via_front_opening=mm(min(via_clear)),vias_below_ink_plug_distance=sum(q<.35-1e-7 for q in via_clear),
        fitted_rectangular_lands=len(fitted),min_different_net_mm=sp,below_025=sorted(small),thermal=thermal,stencil=ratios,
        cuts_linked=len(owners))
if __name__=='__main__':
    if not __debug__:raise SystemExit('requires assertions')
    data=report();print(json.dumps(data,indent=2));(R/'process.json').write_text(json.dumps(data,indent=2)+'\n')