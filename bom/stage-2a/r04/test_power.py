"""Requirements for the power-only design study. No hardware I/O."""
import unittest
from itertools import product
from pathlib import Path


class Power(unittest.TestCase):
    def test_rail_must_boot_and_preserve_the_record(self):
        self.assertTrue(Path("power.py").exists(), "need a numeric cold-start and record check")
        import power as p
        original = p.rail(150, 30, 1.2)
        self.assertLess(original["original_release_mV"], 0)
        self.assertLess(original["por_reserve_mA"], 0)
        self.assertFalse(original["conditional"])
        self.assertLess(p.rail(150, 20, 1.2)["abort_slack_us"], 0)
        self.assertLess(p.rail(20, 4, 1.2)["abort_slack_us"], 0)
        self.assertLess(p.rail(20, 20, .5)["por_reserve_mA"], 0)
        for c in (10, 20):
            r = p.rail(20, c, 1.2)
            self.assertGreater(r["release_mV"], 0)
            self.assertGreater(r["abort_slack_us"], 0)
            self.assertGreater(r["por_reserve_mA"], 0)
            self.assertTrue(r["conditional"])
        self.assertFalse(p.rail(20, 21, 1.2)["conditional"])
    def test_bus_guard(self):
        import power as p
        self.assertTrue(hasattr(p, "window"), "need a real VBUS detector on the two commands")
        w = p.window()
        self.assertEqual(w["corners"], 32)
        self.assertLess(w["uv_rise"][1], 4.75)
        self.assertGreater(w["uv_fall"][0], 4.0)
        self.assertGreater(w["ov_rise"][0], 5.05)
        self.assertGreater(w["ov_fall"][0], 5.05)
        self.assertLess(w["ov_rise"][1], 5.4)
        self.assertFalse(p.window(tol=.01)["ok"])
        self.assertFalse(p.window(load=1e-6)["ok"])
        self.assertFalse(p.window(top=118000)["ok"])
        self.assertTrue(w["ok"])

    def test_retention_and_positive_control(self):
        import power as p
        self.assertTrue(hasattr(p, "trace"), "must check the actual returning power command")
        for reason in ("uv", "ov", "cc", "reset", "thermal"):
            for fault in ("ok", "weldA", "weldB", "proofA", "proofB", "ce", "missA", "missB", "A_high", "B_high"):
                with self.subTest(reason=reason, fault=fault):
                    t = p.trace(reason, fault)
                    self.assertEqual(t["start"].gates, "11")
                    self.assertTrue(t["start"].can_charge)
                    self.assertFalse(t["trip"].can_charge)
                    self.assertFalse(t["held"].can_charge)
                    self.assertFalse(t["idle"].can_charge)
                    self.assertTrue(t["fresh"].can_charge)
        self.assertEqual(p.trace("ov", "weldA")["trip"].gates, "10")
        self.assertEqual(p.trace("cc", "weldB")["held"].gates, "01")
        for fault in ("wire_only", "shared_q_high", "shared_clear_high"):
            t = p.trace("ov", fault)
            self.assertTrue(t["held"].can_charge)
        self.assertFalse(p.trace("ov", "wire_only")["trip"].can_charge)

    def test_entry_and_absent_power(self):
        import power as p
        self.assertTrue(hasattr(p, "sample"), "missing contact path")
        for fault in ("ok", "weldA", "weldB", "ce", "proofA", "proofB"):
            q = p.Memory()
            for s in (p.Input(bus=0, clock_a=False, clock_b=False, live=False, ok=False),
                      p.Input(ok=False), p.Input()):
                self.assertFalse(p.sample(q, s, fault).can_charge, fault)
        self.assertTrue(p.sample(p.Memory(), p.Input(empty_a=True, empty_b=True,
                        ok=False, live=False), "mechanical").can_charge)
        q = p.Memory()
        self.assertTrue(p.sample(q, p.Input(), "ok").can_charge)
        self.assertEqual(p.sample(q, p.Input(clock_a=False), "ok").gates, "01")

    def test_mechanical_bypass_must_not_bridge_either_pole(self):
        import power as p
        # A closed cover is not permission to deliver charging current.
        for fault, want in [('ce', '00'), ('weldA','10'), ('weldB','01')]:
            z = p.sample(p.Memory(), p.Input(live=False, empty_a=True, empty_b=True), fault)
            self.assertEqual(z.gates, want)
            self.assertFalse(z.can_charge)
        self.assertTrue(p.sample(p.Memory(), p.Input(live=False, empty_a=True, empty_b=True),
                                 'mechanical').can_charge)

    def test_cc_cross_check(self):
        import power as p
        self.assertTrue(hasattr(p,'grant'), 'missing cold CC and measured voltage cross-check')
        for a, b, code in product((0,.4,.9,1.65), (0,.4,.9,1.65), range(16)):
            self.assertEqual(p.grant(a,b,code,5),
                             (a,b,code) in ((.9,0,2),(1.65,0,3),(0,.9,8),(0,1.65,12)))
        self.assertFalse(p.grant(.9,0,2,4.77))
        self.assertFalse(p.grant(.9,0,2,5.04))
        for v in (4.80, 5.):
            self.assertTrue(p.grant(.9,0,2,v))
        with self.assertRaises(ValueError):
            p.sample(p.Memory(), p.Input(bus=5.3))

    def test_energy_and_depletion(self):
        import power as p
        self.assertTrue(hasattr(p,'budget'), 'missing voltage, charge curve and restart bounds')
        r=p.budget()
        self.assertAlmostEqual(r['cell_margin_mV'],59)
        self.assertAlmostEqual(r['input_margin_mA'],4)
        self.assertGreater(r['cv_headroom_mV'],0)
        self.assertLess(r['held_5h_mAh'], 2000)
        self.assertLess(r['return_mV']['3.6'],0)
        self.assertGreater(r['return_mV']['4.1'],0)
        self.assertGreater(r['cap_peak_A_at_100mOhm'],10)
        self.assertLess(r['crossover_us'],10)
        self.assertGreater(r['dropout_needed_V'], 3.6)

    def test_never_close_onto_a_precharged_terminal(self):
        import power as p
        self.assertTrue(hasattr(p,'enter'), 'missing preclosure energy gate')
        self.assertTrue(p.enter(pack=3, terminal=2.9))
        for patch in [dict(terminal=4.141),dict(terminal=3.0),dict(pack=0),
                      dict(stale=True),dict(any_empty=True),dict(source=False),
                      dict(denial=False),dict(verified_off=False),dict(temps=False),
                      dict(terminal=2.1),dict(readback=False),dict(busy=True)]:
            self.assertFalse(p.enter(**patch),patch)
        self.assertFalse(p.enter(pack=float('nan')))

    def test_reboot_and_source_history(self):
        import power as p
        self.assertTrue(hasattr(p, 'history'), 'missing policy to switch replay')
        t=p.history()
        self.assertEqual(t['admit'],'11')
        self.assertEqual(t['detach'],'00')
        self.assertEqual(t['false_return'],'00')
        self.assertEqual(t['power_lost'],'00')
        self.assertEqual(t['dirty_boot'],'service')
        self.assertEqual(t['clean_boot'],'locked')
        self.assertEqual(t['after_local'],'locked')
        self.assertFalse(t['remote'] or t['strap'])

    def test_path_audit_exposes_shared_failure(self):
        import power as p
        self.assertTrue(hasattr(p,'challenge'), 'missing fault inventory')
        cases = {(r['cause'],r['fault']):r for r in p.challenge()}
        for cause in p.TRIPS:
            for fault in p.SINGLES:
                self.assertTrue(cases[cause,fault]['blocked'])
                self.assertEqual(cases[cause,fault]['fresh'],'11')
        self.assertFalse(cases['cc','live_high']['blocked'])
        self.assertFalse(cases['ov','window_high']['blocked'])
        self.assertFalse(cases['thermal','shared_q_high']['blocked'])
        self.assertTrue(cases['thermal','window_high']['blocked'])
        self.assertEqual(cases['uv','wire_only']['held'],'11')
        self.assertEqual(cases['uv','weldA']['held'],'10')

    def test_reassertion_without_observed_loss_is_not_covered(self):
        import power as p
        self.assertTrue(hasattr(p,'reassert'), 'test command alone and withdrawal of live')
        self.assertEqual(p.reassert(clear=False), ['11','01','11'])
        # In the one-stage comparison A receives a fresh edge as live returns.
        self.assertEqual(p.reassert(clear=True), ['11','00','10'])

    def test_second_store_blocks_local_restart_without_guard_reaction(self):
        import power as p
        self.assertTrue(hasattr(p,'staged'), 'consume each raw release with second store')
        for lane in ('A','B','AB'):
            for stop in (True,False):
                t=p.staged(lane, stop)
                self.assertEqual(t['before'],'00')
                self.assertEqual(t['admit'],'11')
                self.assertNotEqual(t['loss'],'11')
                self.assertEqual(t['return'],t['loss'] if not stop else '00')
                self.assertEqual(t['again'],'11')
        self.assertEqual(p.staged('A', False, fault='weldB')['return'],'01')
        self.assertEqual(p.staged('B', False, fault='weldA')['return'],'10')
        self.assertEqual(p.staged('A', False, fault='miss_release_A')['return'],'11')
        self.assertEqual(p.staged('A', False, fault='repeat_commit')['return'],'11')
        self.assertEqual(p.staged('A', False, fault='commit_stuck')['admit'],'00')

    def test_power_veto_after_second_store(self):
        import power as p
        self.assertTrue(hasattr(p,'staged'), 'exercise the corrected allocation')
        for cause, fault in product(p.TRIPS,p.SINGLES):
            t=p.trace(cause, fault, second=True)
            self.assertEqual(t['start'].gates,'11')
            self.assertFalse(t['trip'].can_charge or t['held'].can_charge)
            self.assertTrue(t['fresh'].can_charge)

    def test_replay_from_both_physical_first_outputs(self):
        import power as p
        self.assertTrue(hasattr(p, 'chain'), 'compute the second clock, do not supply the answer')
        for a,b in product(('A','B','AB'),repeat=2):
            r=p.chain(a,b)
            self.assertEqual(r['start'],'11')
            self.assertNotEqual(r['lost'],'11')
            self.assertEqual(r['back'],r['lost'])
            self.assertNotEqual(r['back2'],'11')
            self.assertEqual(r['new'],'11')
        self.assertEqual(p.chain('A','B',fault='clock_glitch')['back'],'11')
        self.assertEqual(p.chain('B','A',fault='miss_release_B')['back'],'11')
        self.assertEqual(p.chain('A','B',fault='commit_stuck')['start'],'00')
        self.assertEqual(p.chain('A','A',fault='weldB')['back'],'01')
        for cause,fault in product(p.TRIPS,p.SINGLES):
            r=p.chain('A','B',fault=fault,cause=cause)
            self.assertEqual(r['start'],'11')
            self.assertNotEqual(r['trip'],'11')
            self.assertNotEqual(r['held'],'11')
            self.assertEqual(r['new'],'11')

    def test_two_power_phases(self):
        import power as p
        self.assertTrue(hasattr(p,'phase'), 'include the enabled gate pulls and a separate live budget')
        f = p.phase()
        self.assertGreater(f['raw_and_store_mA'],20)
        self.assertGreater(f['abort_slack_us'],0)
        self.assertLess(p.phase(cap=10)['abort_slack_us'],0)
        self.assertLess(f['bus_mA'],495)
        self.assertGreater(f['settle_us'][0], 1)
        self.assertLess(f['settle_us'][1], 500)

    def test_phased_release_and_clock_reversal(self):
        import power as p
        self.assertTrue(hasattr(p,'elapsed'), 'test real intervals, not only settled clocks')
        x=p.elapsed()
        self.assertTrue(x)
        for case in x:
            self.assertEqual(case['before'],'11')
            self.assertNotEqual(case['during'],'11')
            self.assertNotEqual(case['returned'],'11')
            self.assertEqual(case['fresh'],'11')
            self.assertEqual(case['glitch'],'11')
        self.assertEqual(p.chain('A','B','qB','uv',persistent=True)['start'],'10')
        self.assertEqual(p.chain('A','B','qA','uv',persistent=True)['new'],'01')

    def test_history_observes_the_actual_two_stage_commands(self):
        import power as p
        r=p.history()
        self.assertEqual(r.get('first'), '00', 'no conducting pole before BOTH registered')
        self.assertEqual(r['both_before_enable'], '11')
        self.assertFalse(r['bias_cell_path'])
