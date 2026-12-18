"""Read back plotted layers, not CAD previews. Requires gerbonara, cairosvg, pillow."""
import json,csv,math,collections,io,hashlib
from pathlib import Path
import gerbonara as g,cairosvg
from PIL import Image,ImageDraw,ImageOps,ImageChops,ImageFont
D=Path(__file__).resolve().parent; O=D/'review';F=O/'film'
B=json.loads((D/'board.json').read_text());parts=B['parts'];pads=B['pads']
def gerb(ext):
    path,=F.glob('*.'+ext)
    return g.GerberFile.open(path)
films={ext:gerb(ext)for ext in ['gtl','g1','g2','gbl','gts','gbs','gtp','gto','gm1']}
edge=films['gm1']; arcs=[a for a in edge.objects if hasattr(a,'cx')];assert len(arcs)==2
for a in arcs:
    assert math.dist((a.x1+a.cx,a.y1+a.cy),(111,-20))<.001
    assert abs(math.hypot(a.cx,a.cy)-5.25)<.001
assert { (a.x1,-a.y1)for a in edge.objects if not hasattr(a,'cx')}=={(0,0),(130,0),(0,84),(130,84)}
np=g.ExcellonFile.open(F/'cart-NPTH.drl',plated=False);pl=g.ExcellonFile.open(F/'cart-PTH.drl',plated=True)
def pt(p):return (round(p.x,5),round(-p.y,5))
assert sorted([(*pt(z),z.aperture.diameter)for z in np.objects])==sorted([tuple(x)for x in B['holes'][:3]])
slots=[a for a in pl.objects if hasattr(a,'x1')];holes=[a for a in pl.objects if not hasattr(a,'x1')]
assert len(slots)==4 and all(abs(e.aperture.diameter-.25)<1e-6 for e in holes)
for p in pads:
    if not p.get('slot'):continue
    s,=[s for s in slots if math.dist(((s.x1+s.x2)/2,-(s.y1+s.y2)/2),(p['x'],p['y']))<.001]
    assert abs(s.aperture.diameter-p['slot'][1])<.001 and abs(math.dist((s.x1,s.y1),(s.x2,s.y2))+s.aperture.diameter-p['slot'][0])<.001
native=json.loads((D/'dist/cart/circuit.json').read_text());vias=[(round(q['x']+65,5),round(42-q['y'],5))for q in native if q['type']=='pcb_via'];assert sorted(vias)==sorted(pt(z) for z in holes)
# Require every aperture to fall in exactly one fitted land. No printed paste
# on test contacts, held parts or through slots. Four windows per exposed pad.
placed={r['Designator']for r in csv.DictReader((O/'bench-cpl.csv').open())}
want=collections.Counter();got=collections.Counter()
for i,p in enumerate(pads):
    if p['ref'] in placed and 'slot' not in p:
        want[i]=4 if (p['ref'],p['pin']) in [('U2',21),('U3',11),('U4',11),('U10',15),('U11',15),('U27',15),('U28',15),('U38',15)] else 1
for a in films['gtp'].objects:
    (x1,y1),(x2,y2)=a.bounding_box();mid=((x1+x2)/2,-(y1+y2)/2)
    match=[i for i,p in enumerate(pads)if abs(mid[0]-p['x'])<=p['w']/2+.0001 and abs(mid[1]-p['y'])<=p['h']/2+.0001];assert len(match)==1,(mid,match)
    got[match[0]]+=1
assert got==want,(want-got,got-want)
scale=26;size=(130*scale,84*scale)
def raster(key):
    s=str(films[key].to_svg(force_bounds=((0,-84),(130,0)),fg='black',bg='white'))
    return ImageOps.invert(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(),output_width=size[0],output_height=size[1],background_color='white'))).convert('L'))
def on(mask,x,y):return mask.getpixel((int(scale*x),int(scale*y)))>126
cu=raster('gtl');mask=raster('gts');silk=raster('gto');bot=raster('gbl')
hit=0
for p in pads:
    targets=[(p['x'],p['y'])]
    if p['ref']=='U8' and p['pin'] in (1,4,7,10):
        # Each of the four L pads has two rectangles. The bounding box centre
        # is outside the actual TI copper. Check each leg, not the empty notch.
        sx=1 if p['x']>60 else -1;sy=1 if p['y']>18 else -1
        targets=[(60+sx*.90,18+sy*.70),(60+sx*.725,18+sy*1.0125)]
    for x,y in targets:
        assert on(cu,x,y) and on(mask,x,y),(p['ref'],p['pin'],x,y)
        hit+=1
for layer in (cu,bot,raster('g1'),raster('g2')):
    for x,y in vias:assert on(layer,x,y),(x,y)
    clear=Image.new('L',size);ImageDraw.Draw(clear).ellipse((95.1*scale,4.1*scale,126.9*scale,35.9*scale),fill=255)
    assert ImageChops.multiply(layer,clear).getextrema()[1]<10
assert not on(cu,108,43.41)
for i in range(24):assert on(cu,108+.60*math.cos(math.pi*i/12),43.41+.60*math.sin(math.pi*i/12))
for x,y in [(3,3),(126,3),(126,81)]:assert on(cu,x,y) and on(mask,x,y)
# Board preview from actual top plots; no fake population or decorative traces.
out=Image.new('RGB',size,'#123b37');out.paste('#206659',mask=cu);out.paste('#e4b976',mask=ImageChops.multiply(cu,mask));out.paste('#ebf4ea',mask=silk)
for x,y,d in [*B['holes'],*[(x,y,.25)for x,y in vias]]:
    ImageDraw.Draw(out).ellipse(((x-d/2)*scale,(y-d/2)*scale,(x+d/2)*scale,(y+d/2)*scale),fill='#081820')
for s in slots:ImageDraw.Draw(out).line((s.x1*scale,-s.y1*scale,s.x2*scale,-s.y2*scale),fill='#081820',width=round(.6*scale))
out.save(O/'top.png')
bodies=json.loads((D/'envelopes.json').read_text())['bodies'];d=ImageDraw.Draw(out)
for r in parts:
    p=parts[r];x,y,w,h=bodies[r];a,b,u,v=[round(i*scale) for i in [x-w/2,y-h/2,x+w/2,y+h/2]]
    if not p['code']:continue
    if p['hold']:
        d.rectangle((a,b,u,v),outline='#f59679',width=3);d.line((a,b,u,v),fill='#f59679',width=2);continue
    dark='#2c3236' if not r.startswith('C') else '#885e38';d.rounded_rectangle((a,b,u,v),radius=2,fill=dark,outline='#121f26',width=1)
    if r.startswith(('U','Q','D','LED')):
        pin=next(q for q in pads if q['pin']==1 and q['ref']==r);px,py=pin['x']*scale,pin['y']*scale;d.ellipse((px-3,py-3,px+3,py+3),fill='#ffe3a3')
    if r.startswith('SW'):d.ellipse((a+20,b+20,u-20,v-20),fill='#727d85')
    if r=='J1':d.rectangle((a+1,b+4,u-5,v-4),fill='#657881')
    if r=='J1' or r=='U1' or r.startswith('SW') or min(w,h)>=1.35:
        f=ImageFont.truetype('DejaVuSans.ttf',max(9,min(28,int(1.25*(u-a)/len(r)),int(.60*(v-b)))));d.text(((a+u)/2,(b+v)/2),r,font=f,anchor='mm',fill='#fcf4e5')
out.save(O/'assembly.png');out.thumbnail((1200,900));out.save(O/'preview.png')
report={'gerber_layers':len(films),'plated_vias':len(holes),'plated_slots':len(slots),'npth':len(np.objects),'apertures':len(films['gtp'].objects),'placed':len(placed),'terminal_features_checked':hit,'status':'fixture review only; no release'}
(O/'readback.json').write_text(json.dumps(report,indent=2)+'\n');print(report)