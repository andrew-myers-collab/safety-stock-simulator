"""Write the synthetic sample files. Deterministic, standard library only."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sssim import analytic, config, report, sweep  # noqa: E402


def write(name, obj):
    with open(os.path.join(ROOT, "samples", name), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(obj, indent=2) + "\n")


def item_a():
    cfg = {"item": "DEMO-1001", "days": 365, "warmup_days": 30, "runs": 200, "seed": 2026,
           "mode": "backorder", "initial_on_hand": 150,
           "demand": {"dist": "normal", "mean": 20, "sd": 6},
           "lead_time": {"dist": "uniform_int", "min": 4, "max": 8}, "policies": []}
    probe = {**cfg, "policies": [{"name": "P", "type": "sQ", "reorder_point": 0, "order_qty": 200}]}
    calc = analytic.compute(probe, 0.95)["policies"][0]["level"]
    cfg["policies"] = [
        {"name": "ROP-LOW", "type": "sQ", "reorder_point": 100, "order_qty": 200},
        {"name": "ROP-CALC", "type": "sQ", "reorder_point": calc, "order_qty": 200},
        {"name": "RS-7", "type": "RS", "review_days": 7, "order_up_to": 330},
        {"name": "SS-MINMAX", "type": "sS", "reorder_point": 120, "order_up_to": 320}]
    return cfg


def main():
    a = item_a()
    write("item_a.json", a)
    write("item_b.json", {
        "item": "DEMO-1002", "days": 365, "warmup_days": 30, "runs": 100, "seed": 7,
        "mode": "backorder", "initial_on_hand": 40,
        "demand": {"dist": "poisson", "mean": 4},
        "lead_time": {"dist": "empirical", "values": [3, 3, 4, 5, 9]},
        "policies": [{"name": "SQ-CROSS", "type": "sQ", "reorder_point": 30, "order_qty": 12}]})
    write("unstable.json", {
        "item": "DEMO-1003", "days": 365, "warmup_days": 30, "runs": 50, "seed": 11,
        "mode": "backorder", "initial_on_hand": 100,
        "demand": {"dist": "normal", "mean": 20, "sd": 6},
        "lead_time": {"dist": "fixed", "days": 14},
        "policies": [{"name": "RS-LOW", "type": "RS", "review_days": 7, "order_up_to": 50}]})
    write("bad_config.json", {
        "item": "DEMO-1004", "days": 365, "warmup_days": 30, "runs": 0, "seed": 1,
        "dmand": {"dist": "fixed", "value": 10},
        "lead_time": {"dist": "fixed", "days": 5},
        "policies": [{"name": "P1", "type": "sQ", "reorder_point": 20, "order_qty": 30}]})
    cfg = config.parse(a)
    res = sweep.evaluate(cfg, cfg["policies"])
    with open(os.path.join(ROOT, "samples", "expected_demo.json"), "w", encoding="utf-8",
              newline="\n") as fh:
        fh.write(report.to_json({"runs": cfg["runs"], "seed": cfg["seed"], "policies": res}))


if __name__ == "__main__":
    main()
