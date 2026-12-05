import math
import statistics
import unittest

from sssim import metrics


def res(kind, short, orders, demand=None, on_hand=None):
    n = len(short)
    demand = demand or [10] * n
    return {"type": kind, "demand": demand, "short": short,
            "filled": [d - s for d, s in zip(demand, short)],
            "on_hand": on_hand or [5] * n, "backorder": [0] * n,
            "orders": orders, "lost": 0, "crossed": 0}


class MetricsTest(unittest.TestCase):
    def test_warmup_excluded(self):
        r = res("sQ", [10, 0, 0, 0], [(0, 2, 5), (1, 3, 5)], on_hand=[100, 1, 2, 3])
        m = metrics.run_metrics(r, 1)
        self.assertEqual(m["fill_rate"], 1.0)
        self.assertEqual(m["avg_on_hand"], 2.0)
        self.assertEqual(m["counted_orders"], 1)

    def test_rs_window_uses_next_order(self):
        # shortage on day 4 lies between order 1 arrival (2) and next order arrival (6)
        r = res("RS", [0, 0, 0, 0, 5, 0, 0, 0], [(0, 2, 5), (3, 6, 5)])
        m = metrics.run_metrics(r, 0)
        self.assertEqual((m["csl"], m["counted_orders"]), (0.0, 1))
        r["type"] = "sQ"
        # as sQ the first window (1..2) is clean and the second (4..6) is not
        self.assertEqual(metrics.run_metrics(r, 0)["csl"], 0.5)

    def test_uncounted_order_at_horizon(self):
        r = res("sQ", [0] * 5, [(3, 9, 5)])
        m = metrics.run_metrics(r, 0)
        self.assertEqual((m["csl"], m["counted_orders"]), (None, 0))

    def test_zero_demand_fill_one(self):
        r = res("sQ", [0] * 4, [], demand=[0] * 4)
        self.assertEqual(metrics.run_metrics(r, 0)["fill_rate"], 1.0)

    def test_half_width_formula(self):
        mean, hw = metrics.mean_half_width([1.0, 2.0, 3.0])
        self.assertEqual(mean, 2.0)
        self.assertAlmostEqual(hw, 1.96 * statistics.stdev([1, 2, 3]) / math.sqrt(3))

    def test_single_run_half_width_zero(self):
        self.assertEqual(metrics.mean_half_width([0.7]), (0.7, 0.0))
