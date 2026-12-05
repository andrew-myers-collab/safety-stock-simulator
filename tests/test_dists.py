import statistics
import unittest

from sssim import dists


def draws(spec, n=20000, seed=1):
    rng = dists.demand_rng(seed, 0)
    f = dists.sampler(spec)
    return [f(rng) for _ in range(n)]


class DistsTest(unittest.TestCase):
    def test_each_demand_kind(self):
        self.assertEqual(set(draws({"dist": "fixed", "value": 7}, 50)), {7})
        self.assertTrue(all(isinstance(x, int) for x in draws({"dist": "normal", "mean": 10, "sd": 3}, 50)))
        self.assertTrue(all(isinstance(x, int) for x in draws({"dist": "poisson", "mean": 4}, 50)))
        self.assertLessEqual(set(draws({"dist": "empirical", "values": [1, 2]}, 50)), {1, 2})

    def test_poisson_mean(self):
        for mean in (4, 80):
            got = statistics.mean(draws({"dist": "poisson", "mean": mean}))
            self.assertLess(abs(got - mean) / mean, 0.03)

    def test_uniform_int_bounds(self):
        v = draws({"dist": "uniform_int", "min": 4, "max": 8}, 2000)
        self.assertEqual((min(v), max(v)), (4, 8))

    def test_empirical_values_only(self):
        self.assertEqual(set(draws({"dist": "empirical", "values": [3, 9, 4]}, 500)), {3, 9, 4})

    def test_streams_repeat_for_same_seed(self):
        spec = {"dist": "normal", "mean": 20, "sd": 6}
        self.assertEqual(dists.demand_series(spec, 5, 2, 30), dists.demand_series(spec, 5, 2, 30))
        self.assertNotEqual(dists.demand_series(spec, 5, 2, 30), dists.demand_series(spec, 5, 3, 30))
        self.assertEqual(dists.lead_rng(5, 1).random(), dists.lead_rng(5, 1).random())

    def test_normal_never_negative(self):
        self.assertGreaterEqual(min(draws({"dist": "normal", "mean": 1, "sd": 5})), 0)
