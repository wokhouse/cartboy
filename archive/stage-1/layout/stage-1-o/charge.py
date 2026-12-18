"""Extract the active-low charger command from numbered terminals. Logic only, never cell current."""
from pathlib import Path
import sys,itertools,hashlib,json,csv,collections,copy
D=Path(__file__).resolve().parent
old=D/'control/board-1d.json'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='8776d96f15755134b103802ca3233c387ae2e2ba36cd5b2b2ce07176c77936b8'
levels=('HOT_OK','COLD_OK','HOT2_OK','COLD2_OK','RESET_N','CHG_REQ')
full=(1,)*6

def read(path):return json.loads(path.read_bytes())['parts']

def network(parts):
    p={r:{int(k):v for k,v in obj['pins'].items()} for r,obj in parts.items()}
    assert p['U3'][4]==p['R8'][2]=='CE_N' and p['U3'][1]==p['R8'][1]=='SYS'
    drivers={}; chips={}
    for r,t in parts.items():
        if t['mpn']!='SN74HCS08DYYR':continue
        chips[r]=[]
        for a,b,q in [(1,2,3),(4,5,6),(9,10,8),(12,13,11)]:
            z=p[r][q]
            if not z:assert r in ('U31','U39','U41') and q in (8,11) and p[r][a]==p[r][b]=='GND';continue
            assert z not in drivers
            drivers[z]=(p[r][a],p[r][b]);chips[r].append(z)
    switches=[]
    for ref,rs,rp in [('Q2','R37','R38'),('Q3','R51','R52')]:
        if ref not in p:continue
        assert p[ref][1]==p[rs][2]==p[rp][1] and p[rp][2]=='GND'
        switches.append((ref,p[rs][1],p[ref][3],p[ref][2]))
    # transistor pin 3 is collector/drain; pin 2 emitter/source. Traverse only the actual branch.
    def screen(values,force=None,short=(),bench=False,bridges=()):
        value=dict(zip(levels,values));value.update(GND=0,V33=1);value.update(force or {})
        def find(k):
            if k not in value:
                a,b=drivers[k];value[k]=find(a)&find(b)
            return value[k]
        graph=collections.defaultdict(set);cmd=[]
        for ref,gate,drain,source in switches:
            on=find(gate);cmd.append(str(on))
            if bench and parts[ref]['hold']:continue
            if on or ref in short:graph[drain].add(source);graph[source].add(drain)
            if parts[ref]['mpn']=='AO3400A':graph[source].add(drain) # pessimistic ideal body diode
        for a,b in bridges:graph[a].add(b);graph[b].add(a)
        nodes={p['U3'][4]}
        for i in range(len(graph)+2):
            more=nodes.union(*(graph[n] for n in list(nodes)))
            if more==nodes:break
            nodes=more
        return ''.join(cmd),int('GND' in nodes)
    return p,chips,switches,screen

def onset(p):
    _,_,_,drive=network(p)
    return [(*bits,*drive(bits,{'TEMP_OK':1})) for bits in itertools.product([0,1],repeat=6) if bits[2:]==(1,1,1,1) and not all(bits) and drive(bits,{'TEMP_OK':1})[1]]

# Keep a failing control and the healthy reachable case. An all-off variant cannot pass.
before=read(old); assert before['U19']['pins']['3']=='TEMP_OK' and len(onset(before))==3
part=read(Path(sys.argv[1]) if len(sys.argv)>1 else D/'board.json')
p,chips,sw,drive=network(part)
for h,c in ((0,1),(1,0),(0,0)):
    bits=(h,c,1,1,1,1);cmd,active=drive(bits,{p['U19'][3]:1})
    if active:sys.exit(f'REJECT U19.3 high; HOT_OK={h}, COLD_OK={c}: CE_N still pulled low')
assert sw==[('Q2','ALLOW_CHG','CE_N','CE_MID'),('Q3','ALLOW_AUX','CE_MID','GND')]
assert set((r,i)for r,obj in p.items() for i,v in obj.items() if v=='CE_MID')=={('Q2',2),('Q3',3)}
for r in ['Q2','Q3']:assert part[r]['code']=='C20917' and part[r]['hold'] and part[r]['mpn']=='AO3400A'
assert p['U18'][6]==levels[0] and p['U18'][4]==levels[1] and p['U26'][6]==levels[2] and p['U26'][4]==levels[3]
for r in ('U19','U20','U23','U24','U25'):assert len(chips[r])==4
states=list(itertools.product([0,1],repeat=6))
rows=[]; matrix=[]
for bits in states:
    cmd,active=drive(bits);assert active==int(all(bits)) and cmd==str(int(all(bits)))*2,(bits,cmd)
    assert not drive(bits,bench=True)[1]
    rows.append([*bits,cmd,active,drive(bits,bench=True)[1]])
assert drive(full)==('11',1)
for name in ['Q2','Q3']:
    q=copy.deepcopy(part);q[name]['pins']['2'],q[name]['pins']['3']=q[name]['pins']['3'],q[name]['pins']['2']
    other='Q3' if name=='Q2' else 'Q2'; assert network(q)[3]((0,1,1,1,1,1),short=[other])[1],name
for r in ('U19','U20','U23','U24','U25'):
    for pin,net in zip((3,6,8,11),chips[r]):
        matrix.append((r+'.'+str(pin)+' high',{net:1},[]))
    for pattern in itertools.product([0,1],repeat=4):
        matrix.append((r+' '+''.join(map(str,pattern)),dict(zip(chips[r],pattern)),[]))
for ref in ('Q2','Q3'):matrix.append((ref+' D-S short',{},[ref]))
report=[]
for err,force,short in matrix:
    for bits in states:
        cmd,actual=drive(bits,force,short);assert not(actual and not all(bits)),(err,bits,cmd)
        report.append([err,*bits,cmd,actual])
# True stops are not the same thing as the electrical levels seen by the gates.
blind=[]
for i,name in enumerate(levels):
    values=list(full);values[i]=0
    assert drive(values)[1]==0
    assert drive(values,{name:1})[1]==1
    assert drive(values,bridges=[('CE_N','GND')])[1]==1
    blind.append([name,0,1,1])
# Correlated thermal trip; loss of either one detector still leaves the other veto.
paired=[]
for axis in [0,1]:
    for sensor in (0,2):
        b=list(full);b[axis]=b[axis+2]=0
        cmd,active=drive(b,{levels[sensor+axis]:1});assert not active
        paired.append([levels[axis],levels[sensor+axis],cmd,active])
# Tie both drives to one package: the old failure must return, even with two switches.
mut=copy.deepcopy(part);mut['R51']['pins']['1']=p['R37'][1]
assert network(mut)[3]((0,1,1,1,1,1),{'ALLOW_CHG':1})[1]
print('1d false permits:',len(onset(before)), '1o healthy states:',len(rows),'fault/state pairs:',len(report),'unsafe sinks: 0; shared input and CE shorts: HOLD')
if len(sys.argv)==1:
    for key,labels,data in [('charge-control',list(levels)+['commands AB','proposed sink','bench sink'],rows),('charge-faults',['fault',*levels,'logic AB','proposed sink'],report),('charge-blind',['true stop','healthy sink','shared line stuck high sink','CE short sink'],blind),('thermal-pair',['paired demand','lost signal','logic AB','proposed sink'],paired)]:
        with (D/'review'/(key+'.csv')).open('w',newline='') as f:
            w=csv.writer(f);w.writerow(labels);w.writerows(data)