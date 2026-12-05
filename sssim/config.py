"""Load and validate the config. Errors are lines of the form 'CFGnnn message'."""
import copy
import json
import math

DEFAULTS = {"days": 365, "warmup_days": 30, "runs": 200, "seed": 2026,
            "mode": "backorder", "initial_on_hand": 0}
REQUIRED = ("item", "demand", "lead_time", "policies")
MODES = ("backorder", "lost_sales")
DEMAND_KINDS = ("fixed", "normal", "poisson", "empirical")
LEAD_KINDS = ("fixed", "uniform_int", "empirical")
POLICY_FIELDS = {"sQ": ("reorder_point", "order_qty"),
                 "sS": ("reorder_point", "order_up_to"),
                 "RS": ("review_days", "order_up_to")}
MIN_ONE = ("order_qty", "review_days")


class ConfigError(Exception):
    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = errors


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _keys(obj, required, optional, path, errs):
    for k in required:
        if k not in obj:
            errs.append(f"CFG002 {path}: missing required key '{k}'")
    for k in obj:
        if k not in required and k not in optional:
            errs.append(f"CFG003 {path}: unknown key '{k}'")


def _bounded(obj, key, path, errs, low, integer=False):
    """Check one number key. Return True when the value is usable."""
    if key not in obj:
        return False
    v = obj[key]
    ok = _int(v) if integer else _num(v)
    if not ok:
        errs.append(f"CFG004 {path}.{key}: must be {'an integer' if integer else 'a number'}")
        return False
    if v < low:
        errs.append(f"CFG004 {path}.{key}: {v} is below the minimum {low}")
        return False
    return True


def _empirical(spec, path, errs, low):
    vals = spec.get("values")
    if not isinstance(vals, list) or not vals:
        errs.append(f"CFG006 {path}.values: must be a non-empty list")
        return
    if not all(_int(v) for v in vals):
        errs.append(f"CFG006 {path}.values: every value must be an integer")
        return
    if min(vals) < low:
        errs.append(f"CFG004 {path}.values: a value is below the minimum {low}")


def _dist(spec, kinds, path, errs, low):
    if not isinstance(spec, dict):
        errs.append(f"CFG004 {path}: must be an object")
        return
    if "dist" not in spec:
        errs.append(f"CFG002 {path}: missing required key 'dist'")
        return
    kind = spec["dist"]
    if kind not in kinds:
        errs.append(f"CFG005 {path}.dist: unknown value '{kind}'")
        return
    fields = {"fixed": ("value",) if low == 0 else ("days",), "normal": ("mean", "sd"),
              "poisson": ("mean",), "uniform_int": ("min", "max"),
              "empirical": ("values",)}[kind]
    _keys(spec, ("dist",) + fields, (), path, errs)
    if kind == "empirical":
        if "values" in spec:
            _empirical(spec, path, errs, low)
    elif kind in ("fixed", "uniform_int"):
        ok = [_bounded(spec, f, path, errs, low, integer=True) for f in fields]
        if kind == "uniform_int" and all(ok) and spec["max"] < spec["min"]:
            errs.append(f"CFG004 {path}.max: below min")
    else:
        for f in fields:
            _bounded(spec, f, path, errs, 0)


def _policy(p, i, errs):
    path = f"policies[{i}]"
    if not isinstance(p, dict):
        errs.append(f"CFG004 {path}: must be an object")
        return
    for k in ("name", "type"):
        if k not in p:
            errs.append(f"CFG002 {path}: missing required key '{k}'")
    if "name" in p and not (isinstance(p["name"], str) and p["name"]):
        errs.append(f"CFG004 {path}.name: must be non-empty text")
    kind = p.get("type")
    if "type" in p and kind not in POLICY_FIELDS:
        errs.append(f"CFG005 {path}.type: unknown value '{kind}'")
        return
    if kind is None:
        return
    fields = POLICY_FIELDS[kind]
    _keys(p, ("name", "type") + fields, (), path, errs)
    for f in fields:
        _bounded(p, f, path, errs, 1 if f in MIN_ONE else -(10 ** 12), integer=True)
    if kind == "sS" and _int(p.get("reorder_point")) and _int(p.get("order_up_to")) \
            and p["order_up_to"] <= p["reorder_point"]:
        errs.append(f"CFG008 {path}: order_up_to must be above reorder_point")


def check(raw):
    """Return the list of error lines for a parsed config."""
    errs = []
    if not isinstance(raw, dict):
        return ["CFG001 config: must be a JSON object"]
    _keys(raw, REQUIRED, DEFAULTS, "config", errs)
    if "item" in raw and not (isinstance(raw["item"], str) and raw["item"]):
        errs.append("CFG004 config.item: must be non-empty text")
    for k in ("days", "runs", "seed", "warmup_days"):
        if k in raw:
            low = {"days": 1, "runs": 1, "warmup_days": 0, "seed": -(10 ** 18)}[k]
            _bounded(raw, k, "config", errs, low, integer=True)
    if _int(raw.get("runs")) and raw["runs"] > 100000:
        errs.append("CFG004 config.runs: above the maximum 100000")
    days = raw.get("days", DEFAULTS["days"])
    warm = raw.get("warmup_days", DEFAULTS["warmup_days"])
    if _int(days) and _int(warm) and days >= 1 and warm >= days:
        errs.append("CFG004 config.warmup_days: must be below days")
    if "initial_on_hand" in raw:
        _bounded(raw, "initial_on_hand", "config", errs, 0, integer=True)
    if "mode" in raw and raw["mode"] not in MODES:
        errs.append(f"CFG005 config.mode: unknown value '{raw['mode']}'")
    if "demand" in raw:
        _dist(raw["demand"], DEMAND_KINDS, "demand", errs, 0)
    if "lead_time" in raw:
        _dist(raw["lead_time"], LEAD_KINDS, "lead_time", errs, 1)
    if "policies" in raw:
        pols = raw["policies"]
        if not isinstance(pols, list) or not pols:
            errs.append("CFG002 config.policies: needs a non-empty list")
        else:
            seen = set()
            for i, p in enumerate(pols):
                _policy(p, i, errs)
                name = p.get("name") if isinstance(p, dict) else None
                if isinstance(name, str):
                    if name in seen:
                        errs.append(f"CFG007 policies[{i}].name: duplicate name '{name}'")
                    seen.add(name)
    return errs


def parse(raw):
    """Validate a parsed config. Return a copy with defaults filled in."""
    errs = check(raw)
    if errs:
        raise ConfigError(errs)
    cfg = copy.deepcopy(raw)
    for k, v in DEFAULTS.items():
        cfg.setdefault(k, v)
    return cfg


def load(path):
    """Read a config file and return the raw parsed JSON (not yet validated)."""
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except OSError as exc:
        raise ConfigError([f"CFG001 config: cannot read file ({exc.strerror})"])
    except ValueError:
        raise ConfigError(["CFG001 config: not valid JSON"])
