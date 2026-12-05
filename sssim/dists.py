"""Random draws. Every stream is a seeded random.Random instance."""
import math
import random


def demand_rng(seed, run):
    return random.Random(f"{seed}:{run}:demand")


def lead_rng(seed, run):
    return random.Random(f"{seed}:{run}:lead")


def _poisson(rng, mean):
    # Knuth product method; split large means into parts of at most 30.
    if mean <= 0:
        return 0
    parts = math.ceil(mean / 30) if mean > 30 else 1
    limit = math.exp(-mean / parts)
    total = 0
    for _ in range(parts):
        k, p = 0, rng.random()
        while p > limit:
            k += 1
            p *= rng.random()
        total += k
    return total


def sampler(spec):
    """Return a function rng -> int for a demand or lead time spec."""
    kind = spec["dist"]
    if kind == "fixed":
        value = spec["value"] if "value" in spec else spec["days"]
        return lambda rng: value
    if kind == "normal":
        return lambda rng: max(0, round(rng.gauss(spec["mean"], spec["sd"])))
    if kind == "poisson":
        return lambda rng: _poisson(rng, spec["mean"])
    if kind == "uniform_int":
        return lambda rng: rng.randint(spec["min"], spec["max"])
    values = list(spec["values"])
    return lambda rng: rng.choice(values)


def demand_series(spec, seed, run, days):
    rng = demand_rng(seed, run)
    draw = sampler(spec)
    return [draw(rng) for _ in range(days)]
