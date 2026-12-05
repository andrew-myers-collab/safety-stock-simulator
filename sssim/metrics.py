"""Metrics for one run, summary across runs, and flags."""
import math
import statistics

METRICS = ("csl", "fill_rate", "ready_rate", "avg_on_hand", "avg_backorder",
           "orders_per_year", "stockout_days")
CSL_HALF_WIDTH_LIMIT = 0.02


def run_metrics(res, warmup):
    """Compute the metrics of one run. Only days >= warmup count."""
    n = len(res["demand"])
    days = range(warmup, n)
    total = sum(res["demand"][warmup:])
    fill = sum(res["filled"][warmup:]) / total if total else 1.0
    short = res["short"]
    counted_orders = ok = 0
    orders = res["orders"]
    for i, (day, arrival, _qty) in enumerate(orders):
        if day < warmup:
            continue
        if res["type"] == "RS":
            if i + 1 >= len(orders):
                continue
            end = orders[i + 1][1]
        else:
            end = arrival
        if end > n - 1:
            continue
        counted_orders += 1
        if not any(short[day + 1:end + 1]):
            ok += 1
    placed = sum(1 for o in orders if o[0] >= warmup)
    tail = res["backorder"][-30:]
    return {
        "csl": ok / counted_orders if counted_orders else None,
        "fill_rate": fill,
        "ready_rate": sum(1 for t in days if short[t] == 0) / len(days),
        "avg_on_hand": sum(res["on_hand"][warmup:]) / len(days),
        "avg_backorder": sum(res["backorder"][warmup:]) / len(days),
        "orders_per_year": placed / len(days) * 365,
        "stockout_days": sum(1 for t in days if short[t] > 0),
        "counted_orders": counted_orders,
        "tail_backorder": sum(tail) / len(tail),
        "mean_demand": sum(res["demand"]) / n,
        "lost_units": res["lost"],
        "demand_units": total,
        "crossed": res["crossed"],
    }


def mean_half_width(values):
    """Return (mean, 1.96 * sample stdev / sqrt(n)). Half-width is 0 when n = 1."""
    n = len(values)
    mean = math.fsum(values) / n
    if n < 2:
        return mean, 0.0
    return mean, 1.96 * statistics.stdev(values) / math.sqrt(n)


def summarize(runs):
    """Combine the per-run dicts of one policy into mean and half-width per metric."""
    out = {}
    for name in METRICS:
        vals = [r[name] for r in runs if r[name] is not None]
        if vals:
            mean, hw = mean_half_width(vals)
        else:
            mean = hw = None
        out[name] = {"mean": mean, "half_width": hw}
    out["csl"]["n_runs_with_orders"] = sum(1 for r in runs if r["csl"] is not None)
    return out


def flags(summary, runs, mode, target=None):
    """Return the sorted flag codes for one policy."""
    found = []
    csl = summary["csl"]
    if target is not None and csl["mean"] is not None and csl["mean"] < target:
        found.append("SIM001")
    if csl["half_width"] is not None and csl["half_width"] > CSL_HALF_WIDTH_LIMIT:
        found.append("SIM002")
    if mode == "backorder":
        tail = math.fsum(r["tail_backorder"] for r in runs) / len(runs)
        demand = math.fsum(r["mean_demand"] for r in runs) / len(runs)
        unstable = tail > 10 * demand
    else:
        demand = sum(r["demand_units"] for r in runs)
        unstable = demand > 0 and sum(r["lost_units"] for r in runs) > 0.5 * demand
    if unstable:
        found.append("SIM003")
    if any(r["crossed"] for r in runs):
        found.append("SIM004")
    return found
