# safety-stock-simulator

[![ci](https://github.com/andrew-myers-collab/safety-stock-simulator/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/safety-stock-simulator/actions/workflows/ci.yml)

One textbook formula often sets safety stock. It assumes normal demand and a fixed lead time, so a planner does not see the service level and the stock a policy really gives. This tool runs a seeded Monte Carlo simulation of reorder point and periodic review policies. It uses random daily demand and random lead time. It reports service level against average stock for each policy. It does not find an optimal or a cost-minimal policy.

## Quick start

Python 3.12 or newer. Standard library only.

```
python tools/gen_samples.py
python -m sssim simulate --config samples/item_a.json --target-csl 0.95
python -m unittest discover -s tests -t .
```

Commands: `simulate`, `sweep`, `analytic`, `validate`. Run `python -m sssim <command> --help` for options.
Exit codes: 0 ok, 1 a policy mean csl is below `--target-csl` (SIM001), 2 config or usage error.

## Policies and the day loop

Policies: `sQ` (continuous review, reorder point s, order quantity Q), `sS` (reorder point s, order-up-to S), `RS` (review every R days, order-up-to S). Modes: `backorder` or `lost_sales`.

For each day t, in this order:

1. Receipts: add the orders that arrive on day t to on-hand. Serve backorder from on-hand.
2. Demand D: fill from on-hand. The rest is a backorder, or lost in lost-sales mode.
3. Inventory position IP = on-hand - backorder + quantity on order.
4. Review. `sQ`: if IP <= s, order the smallest multiple of Q that lifts IP above s. `sS`: if IP <= s, order S - IP. `RS`: on days where t mod R = 0, order S - IP if it is above 0.
5. Each order draws its own lead time. Orders can cross. The tool counts crossings.
6. Record end-of-day on-hand and backorder.

Run r uses `random.Random("seed:r:demand")` for demand and `random.Random("seed:r:lead")` for lead times. All policies see the same demand (common random numbers).

## Metrics

Only days at or after `warmup_days`, and orders placed on those days, count.

- fill_rate: units filled on the day of demand / units demanded. It is 1.0 when demand is 0. Backorders served later do not count as filled.
- ready_rate: share of counted days with no short unit.
- csl (cycle service level): share of counted orders whose risk window had no short unit. Window for `sQ` and `sS`: the day after the order to its arrival day. Window for `RS`: the day after the order to the arrival day of the next order. A window that ends after the last day is not counted. A run with no counted order adds nothing to csl. `n_runs_with_orders` gives the count of runs that do.
- avg_on_hand, avg_backorder: mean of end-of-day values. orders_per_year: orders / counted days x 365. stockout_days: counted days with a short unit.
- Across runs: mean and half-width 1.96 x sample stdev / sqrt(n).

## Analytic formulas

Textbook inventory theory, given as general knowledge and not as a standard. With daily demand mean d and sd s_d, lead time mean L and sd s_L, and z = inverse normal at the target:

- `sQ`, `sS`: SS = z x sqrt(L x s_d^2 + d^2 x s_L^2), s = d x L + SS
- `RS`: SS = z x sqrt((R + L) x s_d^2 + d^2 x s_L^2), S = d x (R + L) + SS

Results are rounded up to whole units. The simulation differs from the formula for three reasons. Demand is truncated at 0 and rounded, but the formula uses the configured mean and sd. Time moves in whole days. Orders can cross, so the lead time of one order is not independent of the next. The formula also targets a different measure than csl. The `simulate` text output puts the analytic level next to the configured level and the simulated csl so you can see the gap. The tool does not correct the formula.

## Sample output

`python -m sssim simulate --config samples/item_a.json --target-csl 0.95` (exit code 1):

```
item DEMO-1001  runs 200  days 365 (warm-up 30)  seed 2026  mode backorder
policy     csl             fill_rate       ready_rate      avg_on_hand   avg_backorder  orders_per_year  flags
ROP-LOW    0.409 +/-0.012  0.905 +/-0.003  0.878 +/-0.003  83.8 +/-0.7   3.1 +/-0.1     36.6 +/-0.1      SIM001
ROP-CALC   0.980 +/-0.003  0.999 +/-0.000  0.998 +/-0.000  153.7 +/-0.7  0.0 +/-0.0     36.4 +/-0.1
RS-7       0.995 +/-0.002  1.000 +/-0.000  1.000 +/-0.000  150.3 +/-0.7  0.0 +/-0.0     52.3 +/-0.0
SS-MINMAX  0.615 +/-0.011  0.956 +/-0.002  0.939 +/-0.002  107.1 +/-0.7  1.2 +/-0.1     34.9 +/-0.1      SIM001

analytic  target csl 0.95  z 1.6449
demand per day  mean 20.0000  sd 6.0000
lead time days  mean 6.0000  sd 1.4142
policy     type  safety_stock  level          analytic  configured  simulated_csl
ROP-LOW    sQ    53            reorder_point  173       100         0.409
ROP-CALC   sQ    53            reorder_point  173       173         0.980
RS-7       RS    59            order_up_to    319       330         0.995
SS-MINMAX  sS    53            reorder_point  173       120         0.615

SIM001 ROP-LOW csl 0.41 below target 0.95
SIM001 SS-MINMAX csl 0.61 below target 0.95
```

ROP-CALC reaches csl 0.980 against a 0.95 target. The textbook value is not exact for this demand.

## Sweep chart

`python -m sssim sweep --config samples/item_a.json --policy ROP-LOW --param reorder_point --values 80,100,120,140 --svg samples/sweep.svg`

![Sweep of reorder point for ROP-LOW](samples/sweep.svg)

## Flags

| Flag | Meaning |
| --- | --- |
| SIM001 | Mean csl is below `--target-csl`. |
| SIM002 | The csl half-width is above 0.02. Use more runs. |
| SIM003 | Unstable. Mean backorder over the last 30 days is above 10 times mean daily demand (backorder mode), or lost units are above 50 % of demand (lost-sales mode). |
| SIM004 | Information. Orders crossed in at least one run. |

Config errors: CFG001 not a JSON object, CFG002 missing key, CFG003 unknown key, CFG004 number out of range, CFG005 unknown `dist`, `type` or `mode`, CFG006 bad empirical list, CFG007 duplicate policy name, CFG008 `sS` with `order_up_to <= reorder_point`. Run `python -m sssim validate --config samples/bad_config.json` to see some.

## Limits

- One item per config. Daily buckets. No multi-echelon networks.
- No supplier capacity, minimum order or pack multiple rules. No partial shipments.
- No cost model. The tool reports simulated service and stock only.
- No forecasting or seasonality. Demand is stationary.
- Same seed and config give the same JSON bytes. Checked on Python 3.14 only on the build machine. CI runs 3.12 and 3.14.
- Sweep values must be integers. `sweep` does not take `--runs` or `--days`. Edit the config.

All data is synthetic.
