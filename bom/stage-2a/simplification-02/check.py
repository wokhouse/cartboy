#!/usr/bin/env python3
"""Offline position arithmetic. No electrical or assembly qualification."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import csv
from itertools import product

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
INPUTS = """bom/commercial-510-01/product-decisions.md
bom/architecture-02/README.md
bom/stage-2a/selection.csv
bom/stage-2a/screen-01/usb/notes.md
bom/stage-2a/screen-01/thermal/notes.md
bom/stage-2a/screen-01/pack/notes.md
bom/stage-2a/screen-01/protection/notes.md
bom/stage-2a/screen-01/control/notes.md
bom/stage-2a/screen-01/puff/notes.md
bom/stage-2a/screen-01/regulator/notes.md
bom/stage-2a/screen-01/logic/notes.md
bom/stage-2a/screen-01/catalog/notes.md
bom/stage-2a/simplification-01/decisions.csv
bom/stage-2a/screen-01/register.csv
bom/stage-2a/simplification-01/README.md
bom/component-screen-01/audit/positions.csv
bom/component-screen-01/thermal/findings.md
bom/component-screen-01/switch/findings.md
bom/component-screen-01/power/findings.md
bom/stage-2a/screen-01/usb/parts.csv
bom/stage-2a/screen-01/thermal/parts.csv
bom/stage-1-r2/core-bom.csv""".splitlines()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(p):
    with p.open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def index(rows, fields):
    result = {}
    for r in rows:
        k = tuple(r[f] for f in fields)
        require(None not in r and all(r.values()) and k not in result, ('bad row', k))
        result[k] = r
    return result


manifest = ''.join(f'{sha256((ROOT / ('archive/path-snapshots' if p=='bom/architecture-02/README.md' else 'archive/stage-1' if p=='bom/stage-1-r2/core-bom.csv' else '.') / p).read_bytes()).hexdigest()}  {p}\n' for p in INPUTS)
require(sha256(manifest.encode()).hexdigest() == '82400d886795a1298c913f8fd2bd5fb5fdebdf86744921ab87393d6154ad9cf9', 'evidence drift')
key = ('lane', 'role')
src = index(read(HERE.parent/'screen-01/register.csv'), key)
old = index(read(HERE.parent/'simplification-01/decisions.csv'), key)
require(len(src) == 101 and src.keys() == old.keys(), 'role coverage')
unknown = {n:f'U{i}' for i,n in enumerate([5,28,59,89,90,99,100,101],1)}
expected = {}
for n,(k,r) in enumerate(src.items(),2):
    b = old[k]
    require(all(r[f] == b[f] for f in ('qty','status')), k)
    require((r['qty']=='?') == (n in unknown), k)
    for j in range(1, 1+(1 if n in unknown else int(r['qty']))):
        name = unknown.get(n, f'S{n:03}.{j}')
        action = ('defer' if b['scope']=='final' else 'open' if n in unknown else
                  {'pad':'access','external':'external'}.get(r['status'],'retain'))
        expected[name] = (*k,str(j),r['mpn'],r['status'],'?' if n in unknown else '1',
                          b['scope'],b['bundle'],b['dependencies'],action,f'register.csv:{n}')

swaps = {
    'rd': ('S003.1 S003.2','RD'),
    'direct': ('S008.1 S008.2 S009.1 S009.2 S010.1 S010.2','RA RB'),
    'pairs': ('S067.1 S067.2 S067.3 S067.4','RP RC'),
    'ladder': ('S073.1 S073.2 S073.3','RL')}
support = set('VA VB CA CB JT RTH RTL MON BU BL OU OL CM RM'.split())


def audit(rows):
    d = {k[0]:v for k,v in index(rows, ('id',)).items()}
    def ids(action):
        return {i for i,r in d.items() if r['disposition']==action}
    source = {i for i,r in d.items() if r['prior']!='new'}
    require(source == expected.keys(), 'expanded coverage')
    for i,r in d.items():
        if i in source:
            require(tuple(r[f] for f in 'lane role unit mpn status qty prior bundle depends disposition evidence'.split()) == expected[i], i)
        else:
            require((r['status'],r['qty']) == {'pads':('pad','1'),'external':('external','1'),
                     'gap':('hold','?'),'replacement':('hold','1'),'support':('hold','1')}[r['disposition']],i)
    def counts(group,field):
        return Counter(d[i][field] if d[i]['qty']!='?' else '?' for i in group)
    require(counts(source,'status') == {'candidate':65,'hold':42,'pad':16,'external':13,'?':8},'screen')
    core = ids('retain')
    require(counts(core,'status') == {'candidate':59,'hold':41},'standalone')
    require(counts(core,'prior') == {'core':14,'fixture':6,'later':80},'scope')
    require(counts(ids('defer'),'status') == {'candidate':6,'hold':1,'pad':4},'peer')
    require(ids('support')==support and ids('gap')=={'IX'} and ids('open')==set(unknown.values()),'support')
    require(len(ids('access'))==12 and len(ids('pads'))==27 and ids('external')-source=={'XT'},'access')
    require(counts(core,'lane')==dict(usb=14,pack=15,control=11,logic=9,puff=3,thermal=21,
                                      regulator=19,protection=8),'lane budgets')
    require(counts(ids('pads'),'lane')==dict(usb=5,thermal=8,pack=3,puff=1,regulator=10),'probe allocation')
    require(counts(support,'bundle')==dict(vote=4,contact=3,absolute=7),'support allocation')
    used = set()
    for tag,(before,after) in swaps.items():
        group = (before+' '+after).split()
        require(len(group)==len(set(group)) and not used.intersection(group),tag)
        require(set(before.split())<=core and set(after.split())<=ids('replacement'), tag)
        require({i for i,r in d.items() if r['swap']==tag}==set(group),tag)
        used.update(group)
    require(used-core==ids('replacement') and all(d[i]['swap']=='-' for i in d.keys()-used),'extra swap')
    cases = {}
    for flags in product((False,True),repeat=len(swaps)):
        chosen = [t for t,on in zip(swaps,flags) if on]
        drop,add = [{i for t in chosen for i in swaps[t][j].split()} for j in (0,1)]
        live = (d.keys()-ids('defer')-ids('replacement')-drop)|add
        bundles = {d[i]['bundle'] for i in live}
        for i in live:
            require(set(d[i]['depends'].split()) <= bundles, ('missing bundle',i))
        require('peer' not in bundles and support<=live and ids('open')|{'IX'}<=live,'scope leak')
        board = {i for i in live if d[i]['status'] in ('candidate','hold') and d[i]['qty']!='?'}
        require(board == (core-drop)|add|support, 'unowned position')
        local = counts(board-support,'lane')
        require(local['usb']==14-4*flags[1]-flags[0] and local['thermal']==21-2*sum(flags[2:]),'local')
        # Reserve both receivers and their bypasses even in the direct case.
        required = {'vote','contact','current','absolute','trip','charge_gate','deadline','window'}
        require(required <= bundles, 'missing safety bundle')
        for lane,group,amount in [('usb','vote',4),('thermal','contact',3)]:
            extra = {i for i in board if d[i]['bundle']==group}
            require(len(extra)==amount and extra<=support, ('boundary',lane))
        cases['+'.join(chosen) or 'control'] = (len(drop),len(add),local['usb'],local['thermal'],len(board-support),len(board))
    return cases


inventory = HERE/'inventory.csv'
rows = read(inventory)
cases = audit(rows)
require(sha256(inventory.read_bytes()).hexdigest()=='459bf4d34d8db9ab9410b7c863cca6e8035c664af1ceae3974760731220adefc','inventory drift')
for name,change in [('U1',{'qty':'0'}),('VA',None),('RP',{'swap':'rd'}),('S041.1',{'disposition':'retain'}),
                    ('JT',{'depends':'peer'}),('S067.5',{'id':'S067.4'}),('CA',{'qty':'2'})]:
    broken = [r if r['id']!=name else {**r,**change} for r in rows if r['id']!=name or change is not None]
    try:
        audit(broken)
    except ValueError:
        continue
    raise ValueError(('mutation escaped',name))
print('101 source roles: 65+42; peer deferred 6+1 and 4 pads; standalone 59+41; verified equivalent reduction 0')
print('8 source unknowns + IX; pads 12+27; external units 13+1; conditional support 14')
print('case: replaced, new, usb, thermal, comparable, with support (all incomplete)')
for case,values in cases.items():
    if case in ('control','rd','direct','pairs','ladder','rd+direct+pairs','rd+direct+pairs+ladder'):
        print(case,values)
receiver_cost = len({r['id'] for r in rows if r['bundle']=='vote'})
gross = cases['control'][4] - cases['direct'][4]
require(gross == receiver_cost, 'receiver sensitivity')
print('direct net if receivers incremental:',gross-receiver_cost,'; if common:',gross)
print(f'PASS: {len(cases)} accounting combinations; 7 negative controls rejected; no build approval')
