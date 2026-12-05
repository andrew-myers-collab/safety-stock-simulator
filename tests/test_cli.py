import io
import json
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET

from sssim import cli

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "samples", "item_a.json")
B = os.path.join(ROOT, "samples", "item_b.json")
BAD = os.path.join(ROOT, "samples", "bad_config.json")
FAST = ["--runs", "10", "--days", "120"]


def run(*argv):
    out = io.StringIO()
    code = cli.main(list(argv), out)
    return code, out.getvalue()


class CliTest(unittest.TestCase):
    def test_exit_codes(self):
        self.assertEqual(run("simulate", "--config", A, *FAST)[0], 0)
        self.assertEqual(run("simulate", "--config", A, *FAST, "--target-csl", "0.99")[0], 1)
        self.assertEqual(run("simulate", "--config", BAD)[0], 2)
        self.assertEqual(run("simulate")[0], 2)
        self.assertEqual(run("simulate", "--config", A, "--policy", "NOPE")[0], 2)
        self.assertEqual(run("validate", "--config", BAD)[0], 2)
        self.assertEqual(run("validate", "--config", A), (0, "OK\n"))

    def test_json_sorted_and_parses(self):
        code, text = run("simulate", "--config", A, *FAST, "--format", "json")
        data = json.loads(text)
        self.assertEqual(text, json.dumps(data, sort_keys=True, indent=2) + "\n")
        self.assertEqual(len(data["policies"]), 4)
        self.assertEqual(data["runs"], 10)
        self.assertIn("n_runs_with_orders", data["policies"][0]["metrics"]["csl"])

    def test_csv_header(self):
        _, text = run("simulate", "--config", A, *FAST, "--format", "csv")
        self.assertTrue(text.startswith("policy,csl,csl_half_width,fill_rate,"))
        self.assertTrue(text.splitlines()[0].endswith(",flags"))
        self.assertEqual(len(text.splitlines()), 5)

    def test_identical_bytes(self):
        args = ("simulate", "--config", B, *FAST, "--format", "json")
        self.assertEqual(run(*args), run(*args))

    def test_svg_points(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "s.svg")
            code, _ = run("sweep", "--config", A, "--policy", "ROP-LOW", "--param",
                          "reorder_point", "--values", "80,100,120", "--svg", path, *[])
            self.assertEqual(code, 0)
            root = ET.parse(path).getroot()
        pts = [e for e in root.iter() if e.get("class") == "pt"]
        self.assertEqual(len([e for e in pts if e.get("data-series") == "fill_rate"]), 3)
        self.assertEqual(len([e for e in pts if e.get("data-series") == "csl"]), 3)
        self.assertEqual(root.get("viewBox"), "0 0 640 400")

    def test_analytic_and_sweep_errors(self):
        code, text = run("analytic", "--config", A, "--target-csl", "0.95", "--format", "json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(text)["policies"][1]["level"], 173)
        self.assertEqual(run("analytic", "--config", A, "--target-csl", "1.5")[0], 2)
        self.assertEqual(run("sweep", "--config", A, "--policy", "ROP-LOW", "--param",
                             "review_days", "--values", "7")[0], 2)
        self.assertEqual(run("sweep", "--config", A, "--policy", "ROP-LOW", "--param",
                             "order_qty", "--values", "0")[0], 2)

    def test_policy_filter_and_text_demo(self):
        code, text = run("simulate", "--config", A, *FAST, "--policy", "RS-7", "--target-csl", "0.5")
        self.assertEqual(code, 0)
        self.assertIn("item DEMO-1001  runs 10  days 120 (warm-up 30)  seed 2026  mode backorder", text)
        self.assertIn("RS-7", text)
        self.assertNotIn("ROP-LOW", text)

    def test_sweep_json_points(self):
        code, text = run("sweep", "--config", A, "--policy", "RS-7", "--param", "order_up_to",
                         "--values", "250,330", "--format", "json")
        self.assertEqual(code, 0)
        self.assertEqual([p["value"] for p in json.loads(text)["points"]], [250, 330])
