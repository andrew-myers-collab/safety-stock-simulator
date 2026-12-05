import math
import unittest

from sssim import analytic


class AnalyticTest(unittest.TestCase):
    def test_fixed_lead_reduces(self):
        ss, level = analytic.safety_stock("sQ", 10, 3, 4, 0, 1.5)
        self.assertAlmostEqual(ss, 1.5 * 3 * math.sqrt(4))
        self.assertAlmostEqual(level, 40 + ss)

    def test_uniform_int_variance(self):
        mean, sd = analytic.lead_stats({"dist": "uniform_int", "min": 4, "max": 8})
        self.assertEqual(mean, 6)
        self.assertAlmostEqual(sd ** 2, 2.0)

    def test_poisson_sd(self):
        self.assertAlmostEqual(analytic.demand_stats({"dist": "poisson", "mean": 9})[1], 3.0)

    def test_rs_uses_review_plus_lead(self):
        ss, level = analytic.safety_stock("RS", 10, 3, 4, 0, 1.0, review=6)
        self.assertAlmostEqual(ss, 3 * math.sqrt(10))
        self.assertAlmostEqual(level, 100 + ss)

    def test_z_at_95(self):
        self.assertAlmostEqual(analytic.z_value(0.95), 1.6449, delta=1e-4)
