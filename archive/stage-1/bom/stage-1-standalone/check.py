"""Read-only stage 1 research replay. Checks costs and gross I/O, not a circuit."""
import csv
import hashlib
import json
import sys
from collections import Counter
from decimal import Decimal as D
from pathlib import Path

here = Path(__file__).resolve().parent
bom = Path(sys.argv[1]) if len(sys.argv) == 2 else here.parent
if not __debug__:
    raise SystemExit('assertions required: run without -O')
core = bom / 'mm510-v2-16-pouch/core-bom.csv'
stock = bom / 'assembly-stock.json'
catalog = here / 'catalog.json'
screen = here / 'screen.csv'
for path, digest in {
    core: '62c81a3d3005e316f28adb8a2eba862c2a061704ab2e610dc5f6042edfd5937b',
    stock: '907427c11bb0859a629a2a69ccd1be8dc0a21786b079977444d8c57211cc1cb7',
    catalog: 'e58970b5f60300f0ed6ffc81260bd4a818b7ee055ae9aee1feba9d9ba6becbd7',
    screen: '9b19168896259ecd4ddf54fac634cd708d06d6d77d46888c0cd2c9c8ff94ae30',
}.items():
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, f'review changed: {path}'


def rows(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def unit(tiers, n):
    price, = [D(r['usd_per_piece']) for r in tiers if r['start'] <= n and (r['end'] == -1 or r['end'] >= n)]
    return price


base = json.loads(stock.read_text())['records']
snapshot = json.loads(catalog.read_text())
parts, queries = snapshot['records'], snapshot['queries']
assert set(parts) == {r['code'] for r in rows(screen)} and len(rows(screen)) == len(parts)
for r in rows(screen):
    c = r['code']
    s = parts[c]
    assert s['search_usd'] == s['detail_usd']
    assert unit(s['search_usd'], 5) == D(r['usd_each_at_five'])
    assert min(s['search_stock'], s['detail_stock']) == s['stock'] == int(r['stock_lower'])
    assert (s['manufacturer'], s['mpn'], s['package'], s['page']) == (r['brand'], r['part'], r['case'], r['source'])
    assert (s['page_mount'], s['tier']) == (r['site_process'], r['service'])
    assert s['assemblyMode'] + '/' + s['assemblyProcess'] == r['detail_process']
    hit, = [v for v in queries[c]['first_page'] if v['componentCode'] == c]
    assert (hit['componentModelEn'], hit['stockCount']) == (s['mpn'], s['search_stock'])
    assert s['stock'] >= max(5 + s['lossNumber'], s['leastNumber'], s['leastPatchNumber'], s['minPurchaseNum'])
for q in ('JSC0850','JSC7850','AK1081','EC0051H','C42443494','C42443495'):
    assert queries[q]['total'] == 0 and not queries[q]['first_page']
print('validated catalog rows:', len(parts), 'saved queries:', len(queries))

pool, rp = Counter(), Counter()
source = rows(core)
for r in source:
    c = r['jlc_code']
    if not c:
        continue
    assert base[c]['mpn'] == r['mpn']
    qty = int(r['qty_per_board'])
    pool[c] += qty
    if r['block'] == 'control':
        rp[c] += qty
assert source[0]['mpn'] == 'RP2354A' and [i for i,r in enumerate(source,2) if r['block']=='control'] == list(range(2,10))
assert rp.total() == 23 and pool.total() == 119
assert not any(r['block'] == 'safety' and r['jlc_code'] in rp and r['jlc_code'] not in pool-rp for r in source)


def cost(counts):
    return sum(n*unit(base[c]['price_bands_usd'], n*5) for c,n in counts.items())


old, rest = cost(pool), cost(pool-rp)
assert old == sum(D(r['usd_per_board_at_5']) for r in source if r['jlc_code']) == D('15.6278')
assert rest == D('13.5483')
print('USD per board at five-board consumption tiers; price screen, NOT standalone BOM')
print('priced base', old, 'less control', old-rest, 'retained subtotal', rest)
for c in ['C49118551','C7437027','C41936040','C43650205']:
    assert c not in pool
    s = parts[c]
    each = unit(s['detail_usd'],5)
    print(f"{s['mpn']}: IC {each:.4f}; rest + IC {rest+each:.4f}; gross difference {old-rest-each:+.4f}; original + IC {old+each:.4f}")
assert unit(parts['C49118551']['detail_usd'],5) - unit(parts['C7437027']['detail_usd'],5) == D('0.0032')
# Deliberately conservative, unassigned feature budget. Count each shared physical pad once.
# Reserves do not prove USB or Type-C support, signal assignment, or fault independence.
reserved = dict(debug=2, usb_data_and_boot=2, cc_reserve=2, reset=1, unused_shared_PB_pad=1)
functions = dict(button=1, rgb=3, draw_observation=1, level_selection=2, normal_permission_and_request=2,
                 battery_and_output_observation=2, fault_summary=1, cable_sense=1, charger_status=2,
                 observer_tx=1, charger_mode_and_enable=3)
free = 26 - sum(reserved.values())
need = sum(functions.values())
assert free == 18 and need == 19
print('QSOP28: 26 GPIO; conservative reserved',sum(reserved.values()),'available',free,'full discretionary wish list',need,'margin',free-need)
print('if port hardware owns charger policy (3 fewer):',need-3,'requested; margin', free-(need-3))
print('physical pin routing, charger policy, extra support parts, fault tests and assembly approval remain open')