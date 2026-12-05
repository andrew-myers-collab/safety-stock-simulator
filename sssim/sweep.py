"""Run policies over many runs, and sweep one policy parameter."""
import copy
import hashlib
import json

from . import config, dists, engine, metrics

PARAMS = {"sQ": ("reorder_point", "order_qty"), "sS": ("reorder_point", "order_up_to"),
          "RS": ("review_days", "order_up_to")}


def config_sha256(raw):
    text = json.dumps(raw, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def evaluate(cfg, policies, target=None):
    """Return one result dict per policy. All policies share the demand stream."""
    runs = {p["name"]: [] for p in policies}
    draw = dists.sampler(cfg["lead_time"])
    for r in range(cfg["runs"]):
        demands = dists.demand_series(cfg["demand"], cfg["seed"], r, cfg["days"])
        for p in policies:
            rng = dists.lead_rng(cfg["seed"], r)
            res = engine.simulate(demands, lambda: draw(rng), p, cfg["mode"],
                                  cfg["initial_on_hand"])
            runs[p["name"]].append(metrics.run_metrics(res, cfg["warmup_days"]))
    out = []
    for p in policies:
        summary = metrics.summarize(runs[p["name"]])
        out.append({"name": p["name"], "type": p["type"],
                    "params": {k: v for k, v in p.items() if k not in ("name", "type")},
                    "metrics": summary,
                    "flags": metrics.flags(summary, runs[p["name"]], cfg["mode"], target)})
    return out


def sweep(raw, name, param, values):
    """Run one policy once per value. Return a list of (value, result)."""
    base = next((p for p in raw["policies"] if p.get("name") == name), None)
    if base is None:
        raise config.ConfigError([f"CFG002 policy '{name}' is not in the config"])
    if param not in PARAMS.get(base["type"], ()):
        raise config.ConfigError([f"CFG003 param '{param}' does not apply to type {base['type']}"])
    points = []
    for v in values:
        trial = copy.deepcopy(raw)
        pol = next(p for p in trial["policies"] if p["name"] == name)
        pol[param] = v
        trial["policies"] = [pol]
        cfg = config.parse(trial)
        points.append((v, evaluate(cfg, cfg["policies"])[0]))
    return points
