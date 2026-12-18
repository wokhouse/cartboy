"""A tscircuit route may follow a shared branch. Validate repeated barrel references before comparing to drill coordinates."""
from pathlib import Path
import collections,itertools,json
D=Path(__file__).resolve().parent
allowed={(48.6,49.5):('ARM_A',{605,606}),(56.03,56.18):('ARM_B',{571,609}),(59.25,58.74):('ARM_B',{571,609}),(61.7,57.5):('ARM_B',{256,465}),(66.6,51.8):('ARM_B',{256,465})}
allowed.update({(53.1,50.1):('GND',{384,610}),(54.2,46.0):('GND',{384,610})})
def physical(native):
    routes=json.loads((D/'routes.json').read_bytes())
    src={e['source_trace_id']:e for e in native if e['type']=='source_trace'}
    names={e['pcb_trace_id']:src[e['source_trace_id']]['name'] for e in native if e['type']=='pcb_trace'}
    expected=collections.defaultdict(list);seen=collections.defaultdict(list);keys={}
    for i,t in enumerate(routes):
        for a,b in itertools.pairwise(t['path']):
            if a[2]==b[2]:continue
            assert a[:2]==b[:2] and {a[2],b[2]}=={0,3}
            expected[tuple(a[:2])].append(i)
    for v in native:
        if v['type']!='pcb_via':continue
        xy=round(v['x']+65,5),round(42-v['y'],5)
        assert (v['hole_diameter'],v['outer_diameter'])==(.25,.56)
        assert v['layers'] in (['bottom','inner2','inner1','top'],['top','inner1','inner2','bottom']) and {v['from_layer'],v['to_layer']}=={'top','bottom'}
        name,j=names[v['pcb_trace_id']].rsplit('_',1);i=int(j)
        assert name==routes[i]['net']
        key=v['subcircuit_connectivity_map_key'];assert key and keys.setdefault(xy,key)==key
        seen[xy].append(i)
    assert {k:sorted(v)for k,v in seen.items()}==dict(expected)
    assert {k:(routes[v[0]]['net'],set(v)) for k,v in seen.items() if len(v)>1}==allowed
    assert all(len(set(v))==len(v) and len({routes[j]['net']for j in v})==1 for v in seen.values())
    assert len(seen)==671 and sum(map(len,seen.values()))==678
    return sorted(seen)
if __name__=='__main__':
    import copy
    doc=json.loads((D/'dist/cart/circuit.json').read_bytes());print('physical vias',len(physical(doc)))
    pos=next(i for i,r in enumerate(doc)if r['type']=='pcb_via'and (round(r['x']+65,5),round(42-r['y'],5))in allowed)
    for case in ('missing','duplicate','different net','wrong hole'):
        d=list(doc);d[pos]=copy.deepcopy(doc[pos])
        if case=='missing':d.pop(pos)
        elif case=='duplicate':d.append(d[pos])
        elif case=='different net':d[pos]['subcircuit_connectivity_map_key']='deliberate fault'
        else:d[pos]['hole_diameter']=.3
        try:physical(d)
        except AssertionError:print('rejected',case)
        else:raise AssertionError(case)