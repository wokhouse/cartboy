from pathlib import Path
import gerbonara as g, collections,hashlib,sys,json
D=Path(__file__).resolve().parent; B=Path(sys.argv[1]).resolve()
assert D!=B
for file in ['board.json','routes.json','envelopes.json','review/terminals.csv','review/bench-cpl.csv','review/bench-bom.csv','review/omit.csv','review/probes.csv','review/logic.csv','review/veto.csv','review/release.csv','review/disarm.csv','review/pulse.csv','review/pulse-followup.csv','review/bias.csv','review/compound.csv','review/capture.csv','review/separated.csv','review/disarm-faults.csv','review/reach.csv','review/release-faults.csv','review/before-after.csv','review/charge-control.csv','review/charge-blind.csv','review/charge-faults.csv','review/thermal-pair.csv','review/copper.json','review/readback.json']:
    data=(D/file).read_bytes();assert data==(B/file).read_bytes(),file
    print('identical',file,hashlib.sha256(data).hexdigest())
def native(path):
    ignore={'source_part_not_found_warning','source_component_availability_warning'}
    data=json.loads((path/'dist/cart/circuit.json').read_text())
    return ([q for q in data if q['type'] not in ignore],
            sorted(json.dumps({k:t for k,t in q.items() if k!=q['type']+'_id'},sort_keys=True) for q in data if q['type'] in ignore))
u=native(D);assert u==native(B)
print(len(u[0]),'native records identical;',len(u[1]),'lookup warnings match excluding IDs and order')
paths=lambda base:{p.relative_to(base)for p in (base/'review/film').iterdir() if p.suffix!='.gbrjob'}
assert paths(D)==paths(B) and len(paths(D))==11
for a in sorted(paths(D)):
    def load(f):
        k=g.ExcellonFile if f.suffix=='.drl' else g.GerberFile
        obj=k.open(f);return collections.Counter(str(list(e.to_primitives(g.MM)))+' '+str(e.bounding_box(g.MM))+' '+str(type(e).__name__) for e in obj.objects)
    u,v=load(D/a),load(B/a);print(a.name,sum(u.values()),sum((u-v).values()),sum((v-u).values()));assert u==v
print('decoded films and drill primitives match')