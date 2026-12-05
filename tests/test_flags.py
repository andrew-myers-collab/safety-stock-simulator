import unittest

from sssim import config, sweep

BASE = {"item": "DEMO-F", "days": 200, "warmup_days": 10, "runs": 20, "seed": 3,
        "demand": {"dist": "normal", "mean": 20, "sd": 6},
        "lead_time": {"dist": "fixed", "days": 5},
        "policies": [{"name": "P", "type": "sQ", "reorder_point": 100, "order_qty": 100}]}


class FlagsTest(unittest.TestCase):
    def test_sim001_below_target(self):
        cfg = config.parse({**BASE, "policies": [
            {"name": "P", "type": "sQ", "reorder_point": 60, "order_qty": 100}]})
        self.assertIn("SIM001", sweep.evaluate(cfg, cfg["policies"], 0.99)[0]["flags"])
        self.assertNotIn("SIM001", sweep.evaluate(cfg, cfg["policies"], None)[0]["flags"])

    def test_sim002_wide_half_width(self):
        cfg = config.parse({**BASE, "runs": 4, "days": 120, "policies": [
            {"name": "P", "type": "sQ", "reorder_point": 100, "order_qty": 40}],
            "demand": {"dist": "normal", "mean": 20, "sd": 15}})
        self.assertIn("SIM002", sweep.evaluate(cfg, cfg["policies"])[0]["flags"])

    def test_sim003_unstable_both_modes(self):
        pol = [{"name": "P", "type": "RS", "review_days": 7, "order_up_to": 20}]
        lead = {"dist": "fixed", "days": 14}
        for mode in ("backorder", "lost_sales"):
            cfg = config.parse({**BASE, "policies": pol, "lead_time": lead, "mode": mode,
                                "initial_on_hand": 0})
            self.assertIn("SIM003", sweep.evaluate(cfg, cfg["policies"])[0]["flags"], mode)

    def test_sim004_crossing(self):
        cfg = config.parse({**BASE, "demand": {"dist": "poisson", "mean": 4},
                            "lead_time": {"dist": "empirical", "values": [3, 3, 4, 5, 9]},
                            "policies": [{"name": "P", "type": "sQ", "reorder_point": 30,
                                          "order_qty": 12}]})
        self.assertIn("SIM004", sweep.evaluate(cfg, cfg["policies"])[0]["flags"])
