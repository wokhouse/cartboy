"""Translate the compiled tscircuit board for independent KiCad DRC/plots.
The source-of-truth for connected copper is dist/cart/circuit.json. This stage
adds internal ground planes and process geometry not supported by the generic exporter.
"""
import json, math, csv, hashlib, itertools, collections
from pathlib import Path
D=Path(__file__).resolve().parent
O=D/'review';O.mkdir(exist_ok=True)
B=json.loads((D/'board.json').read_text());fp=B['parts'];pads=B['pads']
source=D/'dist/cart/circuit.json'
doc=json.loads(source.read_text()); index=collections.defaultdict(list)
for e in doc:index[e['type']].append(e)
assert not [e for e in doc if e['type'].endswith('_error')]
parts={c['source_component_id']:c['name'] for c in index['source_component']}
assert set(parts.values())==set(fp)
board,=index['pcb_board'];assert (board['width'],board['height'],board['num_layers'])==(130,84,4)
port={p['source_port_id']:(parts[p['source_component_id']],p['pin_number']) for p in index['source_port']}
phys={p['pcb_port_id']:port[p['source_port_id']] for p in index['pcb_port']}
def net(id):
    r,k=port[id];return fp[r]['pins'][str(k)]
def xy(a):return round(a['x']+65,5),round(42-a['y'],5)
padkey={(p['ref'],p['pin']):p for p in pads};found=set()
for v in index['pcb_smtpad']+index['pcb_plated_hole']:
    key=phys[v['pcb_port_id']];p=padkey[key];assert key not in found;found.add(key)
    assert math.dist(xy(v),(p['x'],p['y']))<.0001,(key,xy(v),p)
    assert abs(v.get('outer_height',v.get('height'))-p['h'])<.0001 and abs(v.get('outer_width',v.get('width'))-p['w'])<.0001
    if p.get('slot'):assert [v['hole_width'],v['hole_height']]==p['slot']
assert found==set(padkey)
ns={n:i+1 for i,n in enumerate(sorted({p['net']for p in pads if p['net']}))}
src={t['source_trace_id']:t for t in index['source_trace']}
pcb={t['source_trace_id']:t for t in index['pcb_trace']}
assert len(src)==len(pcb)==len(index['pcb_trace'])==len(index['source_trace']) and src.keys()==pcb.keys()
keys={};links=collections.defaultdict(set);segs=set();vias=set();widths=collections.defaultdict(set)
for id,t in src.items():
    a,b=t['connected_source_port_ids'];n=net(a);assert n and n==net(b) and t['name'].startswith(n+'_')
    assert keys.setdefault(n,t['subcircuit_connectivity_map_key'])==t['subcircuit_connectivity_map_key']
    links[port[a]].add(port[b]);links[port[b]].add(port[a]);route=pcb[id]['route']
    assert phys[route[0]['start_pcb_port_id']]==port[a] and phys[route[-1]['end_pcb_port_id']]==port[b]
    last=None
    for v in route:
        here=xy(v)
        if v['route_type']=='via':
            assert {v['from_layer'],v['to_layer']}=={'top','bottom'}
            vias.add((here,n));last=here;continue
        assert v['route_type']=='wire';w=round(v['width'],5);layer={'top':'F.Cu','bottom':'B.Cu'}[v['layer']]
        if last and last!=here:
            segs.add((min(here,last),max(here,last),w,n,layer));widths[n].add(w)
        last=here
assert {xy(v) for v in index['pcb_via']}=={p for p,n in vias}
assert all(v['outer_diameter']==.56 and v['hole_diameter']==.25 for v in index['pcb_via'])
assert len(set(keys.values()))==len(ns)==len(keys)
for name in ns:
    nodes={k for k,p in padkey.items()if p['net']==name};seen=set();queue=[min(nodes)]
    while queue:
        k=queue.pop()
        if k not in seen:queue+=list(links[k]);seen.add(k)
    assert seen==nodes,(name,nodes-seen)
lines=['(kicad_pcb (version 20240108) (generator "cart-review") (general (thickness 1.6)) (paper "A4")',
 '(layers (0 "F.Cu" signal) (1 "In1.Cu" power) (2 "In2.Cu" power) (31 "B.Cu" signal) (34 "B.Paste" user "b.paste") (35 "F.Paste" user "f.paste") (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (46 "B.CrtYd" user "B.Courtyard") (47 "F.CrtYd" user "F.Courtyard") (49 "F.Fab" user))',
 '(setup (pad_to_mask_clearance 0.025) (solder_mask_min_width 0.10) (aux_axis_origin 0 0))', '(net 0 "")']
put=lines.append
def nt(n):return f'(net {ns[n]} "{n}")' if n else ''
for n in ns:put(nt(n))
def xp(pt):return ' '.join(f'{a:.5f}' for a in pt)
def stroke(w=.13):return f'(stroke (width {w}) (type default))'
def silk(text,x,y,h=1):
    h=max(h,1.05)
    put(f'(gr_text "{text}" (at {x} {y}) (layer "F.SilkS") (effects (font (size {h} {h}) (thickness {round(h*.16,3)}))))')
put(f'(gr_rect (start 0 0) (end 130 84) {stroke(.05)} (fill none) (layer "Edge.Cuts"))')
cut,=index['pcb_cutout'];assert xy(cut['center'])==(111,20)and cut['radius']==5.25
put(f'(gr_circle (center 111 20) (end 116.25 20) {stroke(.05)} (fill none) (layer "Edge.Cuts"))')
for i,h in enumerate(index['pcb_hole']):
    x,y=xy(h);d=h['hole_diameter'];assert [x,y,d]==B['holes'][i]
# Board text and marks. No silkscreen on the socket contact footprint.
for x,y in [(5,5),(125,5),(125,79)]:
    for l,rad in [('F.Cu',.495),('F.Mask',.995)]:put(f'(gr_circle (center {x} {y}) (end {x+rad} {y}) {stroke(.01)} (fill yes) (layer "{l}"))')
for s,x,y,z in [('GAMEYBOY  /  1L',52,74,1.6),('BENCH ONLY   /   NO CELL   /   NO HEATER',53,78,1.05),('USB',4,52,1),('SERVICE',15,70,1.1),('PACK',26.5,2,1.05),('-',31,2,1.05),('T',34,2,1.05),('+',37,2,1.05),('F1  OPEN',38,12,.82),('SENSE',108,39,.95),('OUTPUT',89,27,.86),('MODE',118,80,.95),('CABLE',8,36,.83),('LOCKOUT  A',85,39,1.05),('LOCKOUT  B',85,71,1.05),('MONITOR',50,30,.88),('DONE A',51.5,23.4,.82),('DONE B',40.5,62.4,.82),('LOAD',77,5,.98),('CTRL',23,36,.95),('SENSE ONLY',34,73,.85),('CE_N',20.5,4.2,1.05)]:silk(s,x,y,z)
for i,t in enumerate(['0V','3V3','DIO','DCK','RST','BT','0V','SYS','BAT']):silk(t,6+3*i,78.4+2*(i%2),1.05)
for i,j in [(1,.45),(-1,-.45)]:
    for k in range(24):
        a=math.radians(15*k+4);b=math.radians(15*k+11)
        if i==1:put(f'(gr_line (start {xp([111+16*math.cos(a),20+16*math.sin(a)])}) (end {xp([111+16*math.cos(b),20+16*math.sin(b)])}) {stroke(.15)} (layer "F.SilkS"))')

def polygon(pts,l):
    put('(fp_poly (pts '+' '.join('(xy '+xp(p)+')'for p in pts)+') (stroke (width 0) (type solid)) (fill solid) (layer "'+l+'"))')
bbox=json.loads((D/'envelopes.json').read_text())['bounds']
# Split large thermal apertures. For held parts, leave copper and mask but no paste.
placed_marks=[]
for r,p in fp.items():
    x,y=p['x'],p['y'];c=p['code'];hold=p['hold'];values=json.dumps(p['mpn'])
    attr='smd'+(' dnp exclude_from_pos_files'if hold else '') if c else 'exclude_from_bom exclude_from_pos_files'
    # Hybrid USB connector: 12 surface contacts, 4 plated hold-downs. Keep on front placement list.
    if r=='J1':attr='through_hole'
    put(f'(footprint "Cart:{r}" (layer "F.Cu") (at {x} {y}) (attr {attr})')
    put(f'(property "Reference" "{r}" (at 0 0) (layer "F.Fab") (effects (font (size .7 .7) (thickness .12))))')
    put(f'(property "Value" {values} (at 0 1.2) (layer "F.Fab") hide (effects (font (size .65 .65) (thickness .1))))')
    for hole in index['pcb_hole']:
        hx,hy=xy(hole);dia=hole['hole_diameter']
        if r==('J1' if dia==.6 else 'U5'):
            put(f'(pad "" np_thru_hole circle (at {xp((hx-x,hy-y))}) (size {dia} {dia}) (drill {dia}) (layers "*.Cu" "*.Mask"))')
    # For bare contacts this is the copper keep-clear, not a probe or fuse body model.
    a,b,u,v=bbox[r]
    put(f'(fp_rect (start {xp((a-x-.13,b-y-.13))}) (end {xp((u-x+.13,v-y+.13))}) {stroke(.05)} (fill none) (layer "F.CrtYd"))')
    if c:
        if r.startswith(('U','Q','LED','RN')):
            first=next(pads[k]for k in p['pads']if pads[k]['pin']==1)
            cx,cy=first['x'],first['y']
            # Settled pin-1 cues must clear neighboring copper openings, bodies and drilled vias.
            spots=[]
            for u0,v0 in [(a-.42,cy),(u+.42,cy),(cx,b-.42),(cx,v+.42)]:
                for steps in [0,-1,1,-2,2,-3,3,-4,4,-5,5,-6,6]:
                    spots.append((u0+(steps*.1 if u0==cx else 0),v0+(steps*.1 if v0==cy else 0)))
            def free(site):
                m,n=site
                if any(math.dist(site,o)<.47 for o,_ in vias):return False
                if any(math.hypot(max(aa-m,m-uu,0), max(bb-n,n-vv,0))<.35 for aa,bb,uu,vv in bbox.values()):return False
                if any(math.dist(site,o)<.52 for o in placed_marks):return False
                # Physical pin 1 is nearest among this package's contacts.
                if any(math.dist(site,(pads[j]['x'],pads[j]['y']))<math.dist(site,(cx,cy))+.04 for j in p['pads'] if pads[j]['pin']!=1):return False
                return True
            opts=[s for s in spots if math.dist(s,[cx,cy])<1.95 and free(s)]
            if not opts:
                # Fine search around congested corners. Keep at least 0.35 mm to the conservative envelopes.
                for i in range(6,19):
                    opts=[(round(cx+i*.1*math.cos(t*math.pi/36),3),round(cy+i*.1*math.sin(t*math.pi/36),3))for t in range(72)]
                    opts=[s for s in opts if free(s)]
                    if opts:break
            assert opts, ('no clear pin one mark',r)
            m,n=min(opts,key=lambda s: math.dist(s,[cx,cy]));placed_marks.append((m,n));m-=x;n-=y
            put(f'(fp_circle (center {xp([m,n])}) (end {xp([m+.09,n])}) {stroke(.16)} (fill solid) (layer "F.SilkS"))')
    for k in p['pads']:
        v=pads[k];dx,dy=v['x']-x,v['y']-y;w,h=v['w'],v['h'];pin=v['pin'];n=v['net'];tex=nt(n);drill='';lt='"F.Cu" "F.Mask"';kind='smd rect'
        thermal=(r,pin) in {('U2',21),('U3',11),('U4',11),('U10',15),('U11',15),('U27',15),('U28',15),('U38',15)}
        if v.get('slot'):
            kind='thru_hole oval';lt='"*.Cu" "*.Mask"';drill='(drill oval '+xp(v['slot'])+')'
        elif v.get('ring'):
            # Continuous annulus around NPTH. No stencil without process approval.
            # Build a real net-bearing custom pad, not an unassigned copper graphic.
            put(f'(pad "4" smd custom (at {xp([dx,dy])}) (size .18 .18) (layers "F.Cu" "F.Mask") {tex} (options (clearance outline) (anchor circle)) (primitives (gr_circle (center 0 .6) (end .6 .6) (width .25) (fill no))))')
            continue
        elif thermal:
            # TI stencil figure bounding sizes, rotated to board axes. See process.md.
            assert not hold
            if r=='U2':
                holes=[(i*.47,j*.47,.75,.75) for i in (-1,1)for j in (-1,1)]
            elif r=='U3':holes=[(0,0,1.38,.85)]
            elif r=='U4':holes=[(0,i*.54,1.13,.89) for i in (-1,1)]
            else:
                assert r in ('U10','U11','U27','U28','U38')
                holes=[(0,0,1.38,.95)]
            for hx,hy,ww,hh in holes:
                polygon([(dx+hx+i*ww/2,dy+hy+j*hh/2)for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],'F.Paste')
        elif (r=='U2' and pin<=20) or (r=='U3' and pin<=10):
            assert min(w,h)==.25 and not hold
            # Keep the 1k paste dimensions. The solder mask and the stencil are independent.
            tex+=' (solder_mask_margin 0.020)'
            pw,ph=(.20,h) if w==.25 else (w,.20)
            polygon([(dx+i*pw/2,dy+j*ph/2)for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],'F.Paste')
        elif c and not hold:lt+=' "F.Paste"'
        if r=='U8' and pin in (1,4,7,10):
            sx=1 if dx>0 else -1;sy=1 if dy>0 else -1
            dx,dy,w,h=.9*sx,.7*sy,.6,.30
            put(f'(pad "{pin}" smd rect (at {sx*.725} {sy*1.0125}) (size .25 .375) (layers {lt}) {tex})')
        put(f'(pad "{pin}" {kind} (at {xp([dx,dy])}) (size {w} {h}) {drill} (layers {lt}) {tex})')
    put(')')
for a,b,w,n,l in sorted(segs):put(f'(segment (start {xp(a)}) (end {xp(b)}) (width {w}) (layer "{l}") (net {ns[n]}))')
for v,n in sorted(vias):put(f'(via (at {xp(v)}) (size .56) (drill .25) (layers "F.Cu" "B.Cu") (net {ns[n]}))')
for layer in ['In1.Cu','In2.Cu']:
    ring=' '.join('(xy '+xp([111+16.15*math.cos(i*math.pi/48),20+16.15*math.sin(i*math.pi/48)])+')' for i in range(96))
    put(f'(zone (net {ns["GND"]}) (net_name "GND") (layer "{layer}") (hatch edge .5) (connect_pads yes (clearance .2)) (min_thickness .16) (fill yes (thermal_gap .3) (thermal_bridge_width .3)) (polygon (pts (xy .5 .5) (xy 129.5 .5) (xy 129.5 83.5) (xy .5 83.5))) (polygon (pts {ring})))')
put(')');(O/'cart.kicad_pcb').write_text('\n'.join(lines)+'\n')
rules=dict(min_clearance=.15,min_track_width=.16,min_via_diameter=.55,min_through_hole_diameter=.25,min_via_annular_width=.13,min_hole_clearance=.2,min_hole_to_hole=.25,min_copper_edge_clearance=.3,min_silk_text_height=1.016,min_silk_text_thickness=.15,min_silk_clearance=.15)
(O/'cart.kicad_pro').write_text(json.dumps(dict(board=dict(design_settings=dict(rules=rules,rule_severities={'missing_courtyard': 'warning', 'track_not_centered_on_via': 'warning', 'tuning_profile_track_geometries': 'warning', 'footprint_filters_mismatch': 'warning', 'footprint_type_mismatch': 'warning'})),net_settings=dict(classes=[dict(name='Default',clearance=.15,track_width=.16,via_diameter=.56,via_drill=.25)])),indent=2))
summary=dict(native_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),nets=len(ns),pads=len(found),traces=len(pcb),segments=len(segs),vias=len(vias),widths={n:sorted(v)for n,v in widths.items()},warnings={k:len(v)for k,v in index.items()if k.endswith('_warning')})
(O/'connectivity.json').write_text(json.dumps(summary,indent=2)+'\n');print({k:v for k,v in summary.items()if k not in ['widths','warnings']})