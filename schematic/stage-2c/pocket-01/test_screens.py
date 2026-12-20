"""Explicit electrical and throughput assumptions, including the losing controls."""

import unittest

from screens import predict, schedule


class Cases(unittest.TestCase):
    def test_rail_requires_panel_decision(self):
        rail = predict()["rail"]
        self.assertGreater(rail["pwm_min_V"], 3.135)
        self.assertLess(rail["pwm_max_V"], 3.3)
        self.assertGreater(rail["pwm_max_V"], 3.2)
        self.assertLess(rail["strict_gain_span"], 0)
        self.assertGreater(rail["led_margin_at_45_mA_mV"], 0)

    def test_two_power_sources_not_added(self):
        work = predict()
        self.assertGreater(work["pack"]["combined_peak_A"], work["pack"]["play_A"])
        self.assertGreater(work["pack"]["headroom_to_5A_A"], 0)
        self.assertGreater(work["usb"]["high_source_margin_mA"], 0)
        self.assertLess(work["usb"]["suspend_active_margin_mA"], 0)
        self.assertLess(work["usb"]["play_fast_charge_net_floor_mA"], 0)
        self.assertGreater(work["usb"]["quiet_fast_charge_net_floor_mA"], 0)
        self.assertGreater(work["usb"]["default_active_margin_mA"], 0)

    def test_display_and_sound(self):
        self.assertTrue(schedule(8, 288, 60, 1024)["fits"])
        self.assertFalse(schedule(1, 288, 60, 1024)["fits"])
        self.assertFalse(schedule(8, 320, 60, 0)["fits"])
        self.assertTrue(schedule(8, 320, 30, 4096)["fits"])
        self.assertFalse(schedule(8, 288, 60, 8192)["fits"])
        self.assertEqual(schedule(8, 288, 60, 1024)["audio_frames"], 800)

    def test_data_during_suspend(self):
        self.assertLess(predict()["usb"]["suspend_controller_budget_mA"], 2.5)
        self.assertFalse(predict()["release"])

    def test_wider_charge_limit(self):
        usb = predict()["usb"]
        self.assertLess(usb["charge_headroom_mA"], 16)
        self.assertGreater(usb["charge_headroom_mA"], 0)
        self.assertLess(usb["termination_example_mA"], 0)
