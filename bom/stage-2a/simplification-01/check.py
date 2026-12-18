"""Offline ledger checks only. No imports from board or firmware projects."""
import csv
from collections import Counter
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCREEN = HERE.parent / 'screen-01'
ROOT = HERE.parents[2]
inputs = [SCREEN / 'README.md', SCREEN / 'register.csv', *sorted(SCREEN.glob('*/notes.md')),
          ROOT / 'bom/architecture-02/README.md', ROOT / 'bom/commercial-510-01/product-decisions.md']
manifest = ''.join(f'{sha256((ROOT/'archive/path-snapshots'/p.relative_to(ROOT) if p==ROOT/'bom/architecture-02/README.md' else p).read_bytes()).hexdigest()}  {p.relative_to(ROOT)}\n' for p in inputs)
if sha256(manifest.encode()).hexdigest() != 'f1e6d0cf2613bcba018f8f85a6859d2ec9e463b7f554d9a411ae018e0b59a96d':
    raise ValueError('screen or decision evidence changed')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    with path.open(newline='', encoding='utf8') as stream:
        return list(csv.DictReader(stream))


def index(rows):
    result = {}
    for r in rows:
        key = (r['lane'], r['role'])
        require(all(key) and key not in result and None not in r, ('duplicate or malformed', key))
        result[key] = r
    return result


source = index(read(SCREEN / 'register.csv'))
keys = list(source)
# One-based data row numbers in the pinned register, not physical designators.
plan = {
    'core': {'mcu': '28-32', 'service': '33-34', 'button': '35-36', 'rgb': '37-39',
             'supervisor': '49-51 53-54'},
    'fixture': {'supply': '44-48'},
    'final': {'peer': '40-43'},
    'later': {'port': '1-4', 'occupancy': '5-9', 'battery': '10-15', 'charger': '16-20',
              'status': '21', 'ce': '22-24', 'input_stop': '25-26', 'charge_gate': '27',
              'sys': '52', 'sensor': '55-58', 'air': '59-60', 'zones': '61-66', 'pouch': '67-72',
              'buck': '73-76', 'select': '77-79', 'enable': '80', 'pg': '81', 'feedback': '82-85',
              'measure': '86-88', 'window': '89', 'deadline': '90-92', 'breaker': '93-97', 'trip': '98-101'}
}
bundles = {}
expected = {}
for scope, groups in plan.items():
    for name, spans in groups.items():
        require(name not in bundles, name)
        bundles[name] = set()
        for span in spans.split():
            limits = list(map(int, span.split('-')))
            for n in range(limits[0], limits[-1] + 1):
                key = keys[n - 1]
                require(key not in expected, key)
                expected[key] = (scope, name)
                bundles[name].add(key)
require(expected.keys() == source.keys(), 'incomplete plan')


def validate(rows):
    ledger = index(rows)
    require(ledger.keys() == source.keys(), 'source mismatch')
    for k, row in ledger.items():
        scope, name = expected[k]
        s = source[k]
        require((row['scope'], row['bundle']) == (scope, name), ('split bundle', k))
        require((row['status'], row['qty']) == (s['status'], s['qty']), ('quantity/status', k))
        action = {'core': {'pad': 'retain_access', 'external': 'fixture'}.get(s['status'], 'retain'),
                  'fixture': 'fixture_rail', 'final': 'defer_peer',
                  'later': 'unresolved' if s['qty'] == '?' else 'later_required'}[scope]
        require(row['decision'] == action and row['reason'].strip(), ('decision', k))
        deps = row['dependencies'].split()
        require(deps and len(set(deps)) == len(deps) and set(deps) <= bundles.keys(), ('dependencies', k))
    for name, members in bundles.items():
        require(len({ledger[k]['dependencies'] for k in members}) == 1, ('inconsistent bundle', name))
    return ledger


rows = read(HERE / 'decisions.csv')
ledger = validate(rows)


def closed(selection):
    for k in selection:
        for name in [ledger[k]['bundle'], *ledger[k]['dependencies'].split()]:
            require(bundles[name] <= selection, ('incomplete dependency', k, name))


def tally(selection):
    counts = Counter()
    positions = set()
    for key in selection:
        r = ledger[key]
        if r['qty'] == '?':
            require(r['status'] == 'hold', key)
            counts['unknown'] += 1
            continue
        qty = int(r['qty'])
        counts[r['status']] += qty
        if r['status'] in ('candidate', 'hold'):
            positions.update((key, i) for i in range(qty))
    require(len(positions) == counts['candidate'] + counts['hold'], 'position collision')
    return (len(selection), len(positions), counts['candidate'], counts['hold'],
            counts['unknown'], counts['pad'], counts['external'])


sets = {s: {k for k in keys if ledger[k]['scope'] == s} for s in plan}
sets['standalone'] = set(keys) - sets['final']
sets['all'] = set(keys)
print('scope rows board candidate held unknown pads external')
for name, target in {'core': (17,14,11,3,0,7,1), 'fixture': (5,6,6,0,0,0,0),
                     'later': (75,80,42,38,8,5,12), 'final': (4,7,6,1,0,4,0),
                     'standalone': (97,100,59,41,8,12,13), 'all': (101,107,65,42,8,16,13)}.items():
    got = tally(sets[name])
    require(got == target, (name, got))
    print(name, *got)
for name in ('core', 'standalone', 'all'):
    closed(sets[name])
for lane, target in {'usb':14, 'thermal':21, 'control':18, 'logic':9, 'pack':15,
                     'puff':3, 'regulator':19, 'protection':8}.items():
    require(tally({k for k in keys if k[0] == lane})[1] == target, lane)
for name, qty in {'occupancy':8, 'port':6, 'zones':15, 'pouch':6, 'peer':7, 'supervisor':3}.items():
    require(tally(bundles[name])[1] == qty, name)

# Each scenario starts over. The replacements are not released components.
def option(base, removals, additions, fixture_parts, new_pads, target):
    before = sets[base]
    removed = set(removals)
    require(len(removed) == len(removals) and removed <= before, 'duplicate or absent removal')
    require(tally(removed)[4:] == (0,0,0), 'cannot convert unknown or non-board item')
    after = tally(before - removed)
    got = (after[1] + additions, after[4], after[5] + new_pads, fixture_parts)
    require(got == target, ('support or substitution mismatch', got))
    return got


cc = [('usb', 'CC1 and CC2 Rd')]
led = [('control', 'green and blue limits')]
diag = [('pack', 'STAT1 and STAT2 pulls'), ('regulator', 'PG_pullup')]
print('scenario known-board unknown pads added-fixture-parts (excludes unpriced fixture system)')
print('logic + dedicated feed', *option('core', [], 0, 0, 2, (14,0,9,0)))
print('conditional LED pair', *option('core', led, 1, 0, 2, (13,0,9,0)))
print('conditional CC pair', *option('standalone', cc, 1, 0, 0, (99,8,12,0)))
print('conditional diagnostic transfer', *option('standalone', diag, 0, 3, 3, (97,8,15,3)))


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise ValueError('faulty ledger accepted')


reject(validate, rows + rows[:1])
reject(validate, rows[:-1])
for i, change in [(4, {'qty':'0'}), (41, {'scope':'core'}), (50, {'dependencies':'peer'})]:
    bad = [r.copy() for r in rows]
    key = keys[i-1]
    index(bad)[key].update(change)
    reject(validate, bad)
for i in (9, 26, 41, 51, 65, 70, 99):
    reject(closed, sets['all'] - {keys[i-1]})
reject(option, 'standalone', cc+cc, 1, 0, 0, (99,8,12,0))
reject(option, 'standalone', cc, 0, 0, 0, (99,8,12,0))
reject(option, 'standalone', diag, 0, 0, 3, (97,8,15,3))
require(sha256((HERE / 'decisions.csv').read_bytes()).hexdigest() ==
        'e5a5cc25c1361d7085d6efdb42e5f7c14f0e3821cfe62b979e795353cf9a196f', 'review decisions changed')
print('PASS: accounting, bundle closure, conditional additions and rejection controls only')
