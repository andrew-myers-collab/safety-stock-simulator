import json
import os
import unittest

from sssim import config, sweep

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def close(a, b, path=""):
    if isinstance(a, dict):
        assert a.keys() == b.keys(), path
        for k in a:
            close(a[k], b[k], path + "/" + k)
    elif isinstance(a, list):
        assert len(a) == len(b), path
        for i, (x, y) in enumerate(zip(a, b)):
            close(x, y, f"{path}[{i}]")
    elif isinstance(a, float) or isinstance(b, float):
        assert abs(a - b) < 5e-7, (path, a, b)
    else:
        assert a == b, (path, a, b)


class SamplesTest(unittest.TestCase):
    def test_demo_matches_expected(self):
        with open(os.path.join(ROOT, "samples", "item_a.json"), encoding="utf-8") as fh:
            cfg = config.parse(json.load(fh))
        with open(os.path.join(ROOT, "samples", "expected_demo.json"), encoding="utf-8") as fh:
            expected = json.load(fh)
        got = sweep.evaluate(cfg, cfg["policies"])
        got = json.loads(json.dumps({"runs": cfg["runs"], "seed": cfg["seed"], "policies": got}))
        close(got, expected)
