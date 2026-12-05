"""Command line entry. Exit codes: 0 ok, 1 target missed (SIM001), 2 config or usage error."""
import argparse
import sys

from . import analytic, config, report, svg, sweep


class UsageError(Exception):
    pass


def _target(text):
    try:
        v = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError("must be a number")
    if not 0 < v < 1:
        raise argparse.ArgumentTypeError("must be between 0 and 1")
    return v


def _parser():
    p = argparse.ArgumentParser(prog="sssim", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("simulate", "sweep", "analytic", "validate"):
        s = sub.add_parser(name)
        s.add_argument("--config", required=True)
        if name == "simulate":
            s.add_argument("--policy", action="append")
            s.add_argument("--runs", type=int)
            s.add_argument("--days", type=int)
            s.add_argument("--seed", type=int)
            s.add_argument("--target-csl", type=_target)
        if name == "sweep":
            s.add_argument("--policy", required=True)
            s.add_argument("--param", required=True, choices=sorted({
                x for v in sweep.PARAMS.values() for x in v}))
            s.add_argument("--values", required=True)
            s.add_argument("--svg")
        if name == "analytic":
            s.add_argument("--target-csl", required=True, type=_target)
        if name != "validate":
            fmts = ("text", "json", "csv") if name in ("simulate", "sweep") else ("text", "json")
            s.add_argument("--format", choices=fmts, default="text")
    return p


def _simulate(a, out):
    raw = config.load(a.config)
    if isinstance(raw, dict):
        for key in ("runs", "days", "seed"):
            if getattr(a, key) is not None:
                raw[key] = getattr(a, key)
    cfg = config.parse(raw)
    chosen = cfg["policies"]
    if a.policy:
        names = [p["name"] for p in chosen]
        missing = [n for n in a.policy if n not in names]
        if missing:
            raise UsageError(f"unknown policy '{missing[0]}'")
        chosen = [p for p in chosen if p["name"] in a.policy]
    results = sweep.evaluate(cfg, chosen, a.target_csl)
    sha = sweep.config_sha256(raw)
    if a.format == "json":
        out.write(report.to_json({**report.envelope(cfg, sha), "policies": results}))
    elif a.format == "csv":
        out.write(report.csv_table("policy", [(r["name"], r) for r in results]))
    else:
        out.write(report.header_line(cfg) + "\n")
        out.write(report.text_table("policy", [(r["name"], r) for r in results]) + "\n")
        if a.target_csl is not None:
            ana = analytic.compute({**cfg, "policies": chosen}, a.target_csl)
            sim = {r["name"]: r["metrics"]["csl"]["mean"] for r in results}
            out.write("\n" + report.analytic_text(ana, sim) + "\n")
        lines = report.flag_lines(results, a.target_csl)
        if lines:
            out.write("\n" + "\n".join(lines) + "\n")
    return 1 if any("SIM001" in r["flags"] for r in results) else 0


def _sweep(a, out):
    raw = config.load(a.config)
    try:
        values = [int(v) for v in a.values.split(",")]
    except ValueError:
        raise UsageError("--values must be a comma list of integers")
    cfg = config.parse(raw)
    points = sweep.sweep(raw, a.policy, a.param, values)
    if a.svg:
        chart = [(v, r["metrics"]["avg_on_hand"]["mean"], r["metrics"]["fill_rate"]["mean"],
                  r["metrics"]["csl"]["mean"]) for v, r in points]
        with open(a.svg, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(svg.sweep_chart(chart, f"{cfg['item']} {a.policy}: sweep of {a.param}"))
    items = [(str(v), r) for v, r in points]
    if a.format == "json":
        pts = [{"value": v, "metrics": r["metrics"], "flags": r["flags"]} for v, r in points]
        out.write(report.to_json({**report.envelope(cfg, sweep.config_sha256(raw)),
                                  "policy": a.policy, "param": a.param, "points": pts}))
    elif a.format == "csv":
        out.write(report.csv_table(a.param, items))
    else:
        out.write(report.header_line(cfg) + f"\npolicy {a.policy}\n")
        out.write(report.text_table(a.param, items) + "\n")
    return 0


def _analytic(a, out):
    cfg = config.parse(config.load(a.config))
    res = analytic.compute(cfg, a.target_csl)
    out.write(report.to_json(res) if a.format == "json" else report.analytic_text(res) + "\n")
    return 0


def _validate(a, out):
    errs = config.check(config.load(a.config))
    out.write("\n".join(errs) + "\n" if errs else "OK\n")
    return 2 if errs else 0


def main(argv=None, out=None):
    out = out or sys.stdout
    try:
        a = _parser().parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    run = {"simulate": _simulate, "sweep": _sweep, "analytic": _analytic,
           "validate": _validate}[a.cmd]
    try:
        return run(a, out)
    except config.ConfigError as exc:
        if a.cmd == "validate":
            out.write("\n".join(exc.errors) + "\n")
        else:
            print("\n".join(exc.errors), file=sys.stderr)
        return 2
    except UsageError as exc:
        print(f"usage error: {exc}", file=sys.stderr)
        return 2
