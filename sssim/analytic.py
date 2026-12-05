"""Textbook safety stock formulas (general inventory theory, not a standard)."""
import math
import statistics
from statistics import NormalDist


def demand_stats(spec):
    kind = spec["dist"]
    if kind == "fixed":
        return float(spec["value"]), 0.0
    if kind == "poisson":
        return float(spec["mean"]), math.sqrt(spec["mean"])
    if kind == "empirical":
        return statistics.mean(spec["values"]), statistics.pstdev(spec["values"])
    return float(spec["mean"]), float(spec["sd"])


def lead_stats(spec):
    kind = spec["dist"]
    if kind == "fixed":
        return float(spec["days"]), 0.0
    if kind == "uniform_int":
        a, b = spec["min"], spec["max"]
        return (a + b) / 2, math.sqrt(((b - a + 1) ** 2 - 1) / 12)
    return statistics.mean(spec["values"]), statistics.pstdev(spec["values"])


def z_value(target):
    return NormalDist().inv_cdf(target)


def up(x):
    """Round up to whole units. The inner round removes float noise."""
    return math.ceil(round(x, 9))


def safety_stock(kind, d, sd_d, lead, sd_l, z, review=0):
    """Return (safety stock, level) before rounding. Level is s or S."""
    span = lead + (review if kind == "RS" else 0)
    ss = z * math.sqrt(span * sd_d ** 2 + d ** 2 * sd_l ** 2)
    return ss, d * span + ss


def compute(cfg, target):
    d, sd_d = demand_stats(cfg["demand"])
    lead, sd_l = lead_stats(cfg["lead_time"])
    z = z_value(target)
    rows = []
    for p in cfg["policies"]:
        ss, level = safety_stock(p["type"], d, sd_d, lead, sd_l, z, p.get("review_days", 0))
        key = "order_up_to" if p["type"] == "RS" else "reorder_point"
        rows.append({"name": p["name"], "type": p["type"], "safety_stock": up(ss),
                     "level_name": key, "level": up(level), "configured": p[key]})
    return {"target_csl": target, "z": z, "demand": {"mean": d, "sd": sd_d},
            "lead_time": {"mean": lead, "sd": sd_l}, "policies": rows}
