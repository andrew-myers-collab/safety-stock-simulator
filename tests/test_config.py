import copy
import unittest

from sssim import config

BASE = {"item": "DEMO-1", "demand": {"dist": "fixed", "value": 5},
        "lead_time": {"dist": "fixed", "days": 3},
        "policies": [{"name": "A", "type": "sQ", "reorder_point": 10, "order_qty": 20}]}


def codes(raw):
    return [e[:6] for e in config.check(raw)]


def mod(**kw):
    c = copy.deepcopy(BASE)
    c.update(kw)
    return c


class ConfigTest(unittest.TestCase):
    def test_base_is_valid(self):
        self.assertEqual(config.check(BASE), [])
        self.assertEqual(config.parse(BASE)["runs"], 200)

    def test_cfg001_to_cfg002(self):
        self.assertEqual(codes([1]), ["CFG001"])
        with self.assertRaises(config.ConfigError):
            config.parse(["x"])
        c = copy.deepcopy(BASE)
        del c["item"]
        self.assertIn("CFG002", codes(c))
        self.assertIn("CFG002", codes(mod(demand={"mean": 1})))

    def test_cfg003_unknown_key(self):
        self.assertIn("CFG003", codes(mod(runz=5)))
        self.assertIn("CFG003", codes(mod(demand={"dist": "fixed", "value": 1, "x": 2})))

    def test_cfg004_ranges(self):
        for bad in (mod(days=0), mod(warmup_days=365), mod(runs=0), mod(runs=100001),
                    mod(demand={"dist": "normal", "mean": 5, "sd": -1}),
                    mod(demand={"dist": "poisson", "mean": -1}),
                    mod(lead_time={"dist": "fixed", "days": 0}),
                    mod(policies=[{"name": "A", "type": "sQ", "reorder_point": 1, "order_qty": 0}]),
                    mod(policies=[{"name": "A", "type": "RS", "review_days": 0, "order_up_to": 9}])):
            self.assertIn("CFG004", codes(bad))

    def test_cfg005_unknown_names(self):
        self.assertIn("CFG005", codes(mod(mode="x")))
        self.assertIn("CFG005", codes(mod(demand={"dist": "gamma"})))
        self.assertIn("CFG005", codes(mod(policies=[{"name": "A", "type": "zz"}])))

    def test_cfg006_to_cfg008(self):
        self.assertIn("CFG006", codes(mod(demand={"dist": "empirical", "values": []})))
        self.assertIn("CFG006", codes(mod(lead_time={"dist": "empirical", "values": [2, 1.5]})))
        p = BASE["policies"][0]
        self.assertIn("CFG007", codes(mod(policies=[p, dict(p)])))
        ss = {"name": "S", "type": "sS", "reorder_point": 50, "order_up_to": 50}
        self.assertIn("CFG008", codes(mod(policies=[ss])))
