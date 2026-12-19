"""Acceptance tests for a planning study, not for any hardware."""
import unittest
import review as r

class Planning(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(r.counts(r.subset(1)),(5,9,29))
        self.assertEqual(r.counts(r.subset(0)),(5,9,28))
        self.assertEqual(len(r.read('pins.csv')),28)
        self.assertEqual(len(r.read('coverage.csv')),12)

    def test_inventory_fails_closed(self):
        a=r.read('inventory.csv')
        r.validate(a)
        for change in (a+[a[0]],a[1:],[dict(x,quantity='0') if x['quantity']=='?' else x for x in a],
                       [dict(x,mpn='other') if x['id']=='U1' else x for x in a],
                       [x for x in a if x['id']!='C20']):
            with self.assertRaises(AssertionError):r.validate(change)

    def test_price_cross_checks(self):
        p=r.catalog('C49118551')
        for key in ('componentCode','componentModelEn','componentLibraryType','tiers'):
            with self.assertRaises(AssertionError):r.validate_quote(dict(p,detail=dict(p['detail'],**{key:'wrong'})))

    def test_no_pass_by_missing_evidence(self):
        self.assertFalse(r.can_start(65,False))
        self.assertFalse(r.can_start(66,True))
        self.assertTrue(r.can_start(65,True))
        self.assertTrue(r.screen()['ov_recovery_upper_V'] < 5)
        self.assertEqual(len(r.load()),36)
        self.assertTrue(all(x['decision']=='REFUSE' for x in r.load() if x['code']=='10'))
        self.assertTrue(all(x['decision']=='REFUSE' for x in r.load() if x['code']=='11' and x['pack']==3.3))

    def test_fault_cases(self):
        a=r.exercise()
        self.assertTrue(all(row['expected']==row['observed'] for row in a))
        self.assertTrue({'draw','preheat','charge'} <= {row['observed'] for row in a})
        for bug in ['restore','transfer','contact','arm','forget','retry','remote','timeout','cc']:
            self.assertTrue(any(row['observed']!=row['expected'] for row in r.exercise(bug)),bug)

    def test_marker_before_power(self):
        for bad in (False,True):
            v=r.marker_trials(early_enable=bad)
            self.assertGreater(v['possible_cut_states'],0)
            self.assertEqual(v['unsafe_reboots']>0,bad)
        self.assertGreater(r.marker_trials(early_clean=True)['unsafe_reboots'],0)

    def test_failures_are_not_erased(self):
        from contract import Policy
        for action,level in [('draw','01'),('preheat','00')]:
            p=Policy()
            for e in ('clear','contact','idle','unlock','idle','arm',action):p.event(e)
            self.assertEqual(p.demand,level)
            for e in ('dead','cable','held','release','arm',action):
                p.event(e); self.assertFalse(p.clean); self.assertEqual(p.demand,'off')
            self.assertEqual(p.event('boot'),'service')

if __name__=='__main__':unittest.main()
