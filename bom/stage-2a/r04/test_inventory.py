import unittest
from pathlib import Path


class Count(unittest.TestCase):
    def test_comparison(self):
        self.assertTrue(Path('audit.py').exists(), 'need a matched source and cost replay')
        import audit as a
        old, rows, data = a.read_inputs()
        self.assertEqual((len(old), len(rows)), (143, 138))
        self.assertEqual(len({v['code'] for v in rows}), 65)
        self.assertEqual(len(a.compare(old,rows)),171)
        for bad in (rows + [rows[0]], rows[:-1],
                    [r for r in rows if r['id']!='CfB'],
                    [dict(r,quantity='?') if r['id']=='DrB' else r for r in rows],
                    [dict(r,code='C5218924') if r['id']=='U2' else r for r in rows],
                    [dict(r,mpn='AO6800-HXY') if r['id']=='QNA' else r for r in rows]):
            with self.assertRaises(AssertionError): a.validate(bad,data)
        q = a.quote(rows,data,'consumed')
        self.assertTrue(all(r['enough'] for r in q))
        self.assertEqual(str(a.cost(q)), '45.0628')
        self.assertEqual(a.scenarios(old,rows,data)[0]['all_USD'],a.cost(q))

    def test_artifacts(self):
        import audit as a
        self.assertTrue(hasattr(a,'render'), 'need reproducible commands, challenges and counts')
        results=a.render()
        self.assertIn('results.json', results)
        self.assertIn('timing.csv', results)
        self.assertIn('sequences.csv', results)
        self.assertIn('disposition.csv',results)
        self.assertIn('HOLD',results['results.json'])

    def test_boundary_before_safety_allocations(self):
        import audit as a
        self.assertTrue(hasattr(a,'allowance'), 'need a reproducible entry test on original parts')
        old,_,data=a.read_inputs()
        checks=a.allowance(old,data)
        self.assertEqual(checks[3]['placement_room'],24)
        self.assertEqual(checks[3]['nonpassive_room'],3)
        self.assertEqual(str(checks[3]['non_USD_room']),'1.2165')
        self.assertLess(checks[4]['non_USD_room'],0)
        self.assertLess(checks[5]['non_USD_room'],0)
