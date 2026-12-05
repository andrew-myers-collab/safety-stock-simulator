"""Format results as text, JSON or CSV."""
import csv
import io
import json

from .metrics import METRICS

TABLE = ("csl", "fill_rate", "ready_rate", "avg_on_hand", "avg_backorder", "orders_per_year")
DECIMALS = {"avg_on_hand": 1, "avg_backorder": 1, "orders_per_year": 1}


def rounded(obj):
    if isinstance(obj, float):
        return round(obj, 6)
    if isinstance(obj, dict):
        return {k: rounded(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [rounded(v) for v in obj]
    return obj


def to_json(obj):
    return json.dumps(rounded(obj), sort_keys=True, indent=2) + "\n"


def envelope(cfg, sha):
    return {"config_sha256": sha, "seed": cfg["seed"], "runs": cfg["runs"],
            "days": cfg["days"], "warmup_days": cfg["warmup_days"]}


def _cell(m, name):
    if m["mean"] is None:
        return "n/a"
    d = DECIMALS.get(name, 3)
    return f"{m['mean']:.{d}f} +/-{m['half_width']:.{d}f}"


def _grid(header, rows):
    widths = [max(len(str(r[i])) for r in [header] + rows) for i in range(len(header))]
    return ["  ".join(str(c).ljust(w) for c, w in zip(r, widths)).rstrip()
            for r in [header] + rows]


def text_table(label, items):
    """items: list of (label value, result dict)."""
    header = [label, *TABLE, "flags"]
    rows = [[lab, *[_cell(r["metrics"][m], m) for m in TABLE], ",".join(r["flags"])]
            for lab, r in items]
    return "\n".join(_grid(header, rows))


def csv_table(label, items):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    cols = [label]
    for m in METRICS:
        cols += [m, m + "_half_width"]
    w.writerow(cols + ["flags"])
    for lab, r in items:
        row = [lab]
        for m in METRICS:
            v = rounded(r["metrics"][m])
            row += ["" if v["mean"] is None else v["mean"],
                    "" if v["half_width"] is None else v["half_width"]]
        w.writerow(row + [";".join(r["flags"])])
    return buf.getvalue()


def header_line(cfg):
    return (f"item {cfg['item']}  runs {cfg['runs']}  days {cfg['days']} "
            f"(warm-up {cfg['warmup_days']})  seed {cfg['seed']}  mode {cfg['mode']}")


def analytic_text(a, sim=None):
    """Text block for the analytic result. sim maps policy name to simulated mean csl."""
    lines = [f"analytic  target csl {a['target_csl']:g}  z {a['z']:.4f}",
             f"demand per day  mean {a['demand']['mean']:.4f}  sd {a['demand']['sd']:.4f}",
             f"lead time days  mean {a['lead_time']['mean']:.4f}  sd {a['lead_time']['sd']:.4f}"]
    header = ["policy", "type", "safety_stock", "level", "analytic", "configured"]
    if sim is not None:
        header.append("simulated_csl")
    rows = []
    for r in a["policies"]:
        row = [r["name"], r["type"], r["safety_stock"], r["level_name"], r["level"],
               r["configured"]]
        if sim is not None:
            c = sim.get(r["name"])
            row.append("n/a" if c is None else f"{c:.3f}")
        rows.append(row)
    return "\n".join(lines + _grid(header, rows))


def flag_lines(results, target):
    out = []
    for r in results:
        m = r["metrics"]["csl"]
        for f in r["flags"]:
            if f == "SIM001":
                out.append(f"SIM001 {r['name']} csl {m['mean']:.2f} below target {target:g}")
            elif f == "SIM002":
                out.append(f"SIM002 {r['name']} csl half-width {m['half_width']:.3f} "
                           "above 0.020, more runs needed")
            elif f == "SIM003":
                out.append(f"SIM003 {r['name']} unstable, backorder or lost sales grow")
            else:
                out.append(f"SIM004 {r['name']} info, orders crossed in at least one run")
    return out
