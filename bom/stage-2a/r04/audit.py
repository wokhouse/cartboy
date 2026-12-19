"""Reproduce the power comparison, no writing by default. Use python3 -B."""
import csv
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
import sys

import power

P = Path(__file__).resolve().parent
R = P.parent / 'r03'
sys.path.insert(0, str(R))
from review import cost, quote, read, table
sys.path.pop(0)
if not __debug__:
    raise SystemExit('use Python without -O')

REMOVE = set(('C10 C11 C12 C13 C6 C7 C8 C9 Ccc Cin Cmid Cslow L1 Q1 R12 R13 Rce '
              'Rceb Rilim Rov Rovb Rpg Rpgb Ruv Ruvb Rvbus U4 U5 U5A U6 Ucc Uin Umux').split())
NEW = {
    'Upm':'C25346894', 'Cbus':'C5673', 'Csys':'C96446', 'Cpv':'C96446',
    'Clog':'C96446', 'Cterm':'C57895', 'Cio':'C1525', 'Cx1':'C5673',
    'Cx2':'C5673', 'Lpm':'C5128251', 'Rboot':'C23137', 'U2':'C1852114',
    'Uwin':'C132788', 'Cwin':'C1525', 'Rt':'C705720', 'Rm':'C728588', 'Rl':'C95204',
}
for side in 'AB':
    NEW.update({'QP'+side:'C2872850','QN'+side:'C112133','Rgs'+side:'C25804',
                'Uf'+side:'C2919014','Cf'+side:'C1525','Dr'+side:'C193668',
                'U'+side.lower():'C4471174'})


def index(rows):
    out = {r['id']:r for r in rows}
    assert len(out) == len(rows) and all(i['quantity']=='1' and i['id'] for i in rows)
    return out


def validate(rows, data):
    ref = index(rows)
    old = index(read(R/'inventory.csv'))
    assert REMOVE <= old.keys() and not REMOVE & NEW.keys()
    expect = {k:v['code'] for k,v in old.items() if k not in REMOVE}
    expect.update(NEW)
    assert {k:v['code'] for k,v in ref.items()} == expect
    for k,r in ref.items():
        o = data[r['code']]
        a, = o['rows']
        d = o['detail']
        assert o['page_model'] and o['service'] and d['componentCode']==r['code']
        for field in ('componentCode','componentModelEn','componentProductType',
                      'componentLibraryType','tiers'):
            assert a[field] == d[field]
        assert (d['componentModelEn'],d['componentBrandEn'],d['componentSpecificationEn']) == (
            r['mpn'],r['manufacturer'],r['package'])
        assert k=='U3' or (d['assemblyProcess']=='SMT' and 'SMT Assembly' in o['service'])
        family = ('S' if k.startswith(('U','Q','D')) else 'P') if k in NEW else old[k]['family']
        assert family == r['family']


def read_inputs():
    old, rows = read(R/'inventory.csv'), read(P/'inventory.csv')
    data = {}
    for f in (P.parent/'r02/evidence/catalog.jsonl', R/'evidence/added.jsonl', P/'evidence/added.jsonl'):
        for ln in f.read_text().splitlines():
            o = json.loads(ln)
            assert o['query'] not in data
            data[o['query']] = o
    validate(rows,data)
    assert [int(r['pin']) for r in read(P/'controller.csv')]==list(range(1,29))
    return old,rows,data


def compare(old, rows):
    a,b = index(old),index(rows)
    out = []
    for ref in sorted(a.keys()|b.keys()):
        x, y = a.get(ref,{}), b.get(ref,{})
        what = ('add' if not x else 'retire' if not y else 'replace' if x['code']!=y['code']
                else 'reassign' if x['purpose']!=y['purpose'] else 'same')
        out.append(dict(id=ref,decision=what,old=x.get('code',''),new=y.get('code',''),
                        before=x.get('purpose',''),after=y.get('purpose','')))
    return out


def tally(label, rows, data, mode='consumed'):
    prices = quote(rows, data, mode)
    return dict(scope=label,case=mode,placements=len(rows),chips=sum(r['family']=='S' for r in rows),
                nonpassive=sum(r['family']!='P' for r in rows),codes=len(prices),
                non_USD=cost([r for r in prices if r['family']!='P']),all_USD=cost(prices),
                five_USD=5*cost(prices),short=' '.join(r['code'] for r in prices if not r['enough']))


def scenarios(old, rows, data):
    out=[tally('integrated trial',rows,data,m) for m in ('consumed','pooled','after_min','purchase')]
    out.append(tally('r03',old,data))
    for name,rev in (('r03',old),('trial',rows)):
        keep=set('D2 D3 Fusb D4 RNsrc F1 Ubat Rbat Cbat'.split())
        out.append(tally(name+' power only',[r for r in rev if r['id'] in keep|REMOVE|NEW.keys()],data))
    for g in sorted({r['group'] for r in rows}):
        out.append(tally('through '+g,[r for r in rows if r['group']<=g],data))
    def trade(label, remove, add):
        assert remove <= index(rows).keys()
        test=[r for r in rows if r['id'] not in remove]
        for i,(fam,c) in enumerate(add):
            test.append(dict(id='only_in_trade_'+str(i),family=fam,code=c,quantity='1'))
        out.append(tally(label,test,data))
    trade('bypass failure: vacancy controls both charge poles', {'DrA','DrB'},
          [('S','C37704'),('P','C25804'),('S','C7835'),('P','C1525')]*2)
    trade('higher reverse current spec',{'DrA','DrB'},[('S','C133633')]*2)
    trade('shared storage counterexample', {'UfB','CfB'},[])
    trade('no retained stop counterexample',{'UfA','CfA','UfB','CfB'},[])
    trade('zero-cost sensing and guard except local actuator gates: not functional',
          {r['id'] for r in rows if r['group'][:2] in ('06','08') and r['id'] not in ('Ua','Ub','Uc','CA6')},[])
    return out


def allowance(old, data):
    """A price/count sensitivity on named r03 subsets. No invented replacements."""
    subsets = [
        ('controller and interfaces', 'U1 U3 SW1 D1 J1 J2 C1 C2 C5 R1 C3 RNled U2 C4 R2'),
        ('plus mechanical, sensing sites, fuses', 'SW2 SW3 SW4 R7 F1 Fusb TH1 TH2 TH3 TH4 RNt'),
        ('plus port clamps', 'D2 D3 D4'),
        ('plus converter and selection', 'U11 L2 C18 C19 C20 C22 R35 R36 U12 C21 R37 R38'),
        ('plus original charger alone', 'U4 C6 C7 C8 R12 R13'),
        ('plus original logic supply', 'U6 L1 C10 C11 C12 C13'),
    ]
    seen, result = set(), []
    for name, ids in subsets:
        assert not seen.intersection(ids.split())
        seen.update(ids.split())
        assert seen <= index(old).keys()
        t = tally(name,[r for r in old if r['id'] in seen], data)
        result.append(dict(added=ids,**t,placement_room=65-t['placements'],
                           nonpassive_room=20-t['nonpassive'],chip_room=15-t['chips'],
                           non_USD_room=8-t['non_USD'], all_USD_room=12-t['all_USD']))
    return result


def render():
    old,rows,data=read_inputs()
    names=set(index(rows))
    roles=read(P/'capture.csv')
    assert all(set(r['references'].split()) <= names for r in roles)
    assert set('Uc UfA UfB RNled RNsel RNvac CA5 QNA QNB'.split()) <= set(
        ' '.join(r['references'] for r in roles).split())
    for ref, code in {'RNled':'C425239','RNsel':'C425239','RNvac':'C425239',
                      'CA5':'C541605','Uc':'C5217079'}.items():
        assert index(rows)[ref]['code']==code
    seq=[]
    for persistent in (False,True):
        for cause in power.TRIPS:
            for f in power.SINGLES+power.CONTROLS:
                t=power.chain('A','B',f,cause,persistent=persistent)
                seq.append(dict(injection='preexisting' if persistent else 'at_trip', cause=cause,
                                fault=f, kind='local_or_control' if f in power.SINGLES else 'negative',
                                **t, started=t['start']=='11',
                                blocked=t['trip']!='11' and t['held']!='11'))
    active=[x for x in seq if x['injection']=='at_trip' and x['kind']=='local_or_control']
    assert all(x['started'] and x['blocked'] and x['new']=='11' for x in active)
    neg=[x for x in seq if x['injection']=='at_trip' and x['kind']=='negative']
    assert any(not x['blocked'] for x in neg)
    timing=power.elapsed()
    hold=power.history()
    assert hold['dirty_boot']=='service' and hold['after_local']=='locked'
    delta=compare(old,rows)
    counts=scenarios(old,rows,data)
    result=dict(verdict='HOLD', differences=Counter(r['decision'] for r in delta),
                comparison_only=True, source_window=power.window(),
                wrong_1pct=power.window(tol=.01), excess_load=power.window(load=1e-6),
                power=power.budget(), previous_rail=power.rail(150,30,1.2),
                cold=[power.rail(20,c,1.2) for c in (14,16)],
                charging=[power.phase(c) for c in (14,16)],
                grant_history=hold, original_reassert=power.reassert(),
                corrected=power.chain('A','B'),clock_glitch=power.chain('A','B','clock_glitch'),
                trials_at_trip=len(active), preexisting_start_denied=sum(
                    1 for x in seq if x['injection']=='preexisting' and not x['started']
                    and x['kind']=='local_or_control'),
                negative_controls=len(neg), exposed=sum(not x['blocked'] for x in neg),
                raw_releases=len(timing), immediate_reconnects=sum(x['returned']=='11' for x in timing),
                reconnects_extra_clock=sum(x['glitch']=='11' for x in timing))
    return {'results.json':json.dumps(result,sort_keys=True,indent=2)+'\n',
            'allowance.csv':table(allowance(old,data)), 'counts.csv':table(counts),'prices.csv':table([r for m in
                  ('consumed','pooled','after_min','purchase') for r in quote(rows,data,m)]),
            'disposition.csv':table(delta),'sequences.csv':table(seq),'timing.csv':table(timing)}


if __name__=='__main__':
    for filename,expected in render().items():
        assert (P/filename).read_bytes()==expected.encode(), filename
    r=json.loads((P/'results.json').read_text())
    print('reproduced:', dict(read(P/'counts.csv')[0]))
    print('at-trip controls and local cases:',r['trials_at_trip'],
          'release cases:',r['raw_releases'],'exposed controls:',r['exposed'],'of',r['negative_controls'])
    print('HOLD. No charge, layout, or fabrication release.')
