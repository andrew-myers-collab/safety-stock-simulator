import unittest

from sssim import engine

SQ = {"type": "sQ", "reorder_point": 15, "order_qty": 30}


def run(policy, lead, demands, mode="backorder", initial=30):
    return engine.simulate(demands, lambda: lead, policy, mode, initial)


class EngineTest(unittest.TestCase):
    def test_trace_lead2(self):
        from sssim import metrics
        res = run(SQ, 2, [10] * 6)
        self.assertEqual(res["on_hand"], [20, 10, 0, 20, 10, 0])
        self.assertEqual(len(res["orders"]), 2)
        m = metrics.run_metrics(res, 0)
        self.assertEqual(m["fill_rate"], 1.0)
        self.assertEqual((m["csl"], m["counted_orders"]), (1.0, 1))

    def test_trace_lead3(self):
        from sssim import metrics
        res = run(SQ, 3, [10] * 6)
        self.assertEqual(res["on_hand"], [20, 10, 0, 0, 10, 0])
        m = metrics.run_metrics(res, 0)
        self.assertAlmostEqual(m["fill_rate"], 50 / 60)
        self.assertAlmostEqual(m["ready_rate"], 5 / 6)
        self.assertEqual((m["csl"], m["counted_orders"]), (0.0, 1))

    def test_ss_order_size(self):
        res = run({"type": "sS", "reorder_point": 15, "order_up_to": 60}, 2, [10] * 3)
        self.assertEqual(res["orders"][0], (1, 3, 50))

    def test_rs_orders_only_on_review_days(self):
        res = run({"type": "RS", "review_days": 3, "order_up_to": 40}, 1, [10] * 10, initial=40)
        self.assertTrue(res["orders"])
        self.assertTrue(all(day % 3 == 0 for day, _, _ in res["orders"]))
        self.assertEqual(res["orders"][0][2], 10)

    def test_lost_sales_mode(self):
        res = run(SQ, 3, [10] * 6, mode="lost_sales")
        self.assertEqual(res["lost"], 10)
        self.assertEqual(res["backorder"], [0] * 6)
        self.assertEqual(res["on_hand"][4], 20)

    def test_backorder_served_before_new_demand(self):
        res = run(SQ, 3, [10] * 6)
        # day 4: receipt 30, backorder 10 served first, then demand 10 -> 10 left
        self.assertEqual(res["backorder"][3], 10)
        self.assertEqual(res["backorder"][4], 0)
        self.assertEqual(res["on_hand"][4], 10)
        self.assertEqual(res["filled"][4], 10)
